"""AI comparison: structured output parsing, evidence verification, failure handling and retry (OpenAI mocked)."""
from unittest import mock

import pytest
from pydantic import ValidationError

from changes.ai_service import AIComparisonError, AIResult
from changes.evidence import evidence_supported, verify_change
from changes.models import Comparison, ComparisonStatus
from changes.schemas import AffectedDepartment, ComparisonResult, DetectedChange
from documents.models import DocumentVersion

pytestmark = pytest.mark.django_db

GOOD_RESULT = ComparisonResult(
    changes=[
        DetectedChange(
            field_name="Entrance facade", old_value="limestone", new_value="terracotta",
            old_evidence="Entrance facade: limestone.", new_evidence="Entrance facade: terracotta.",
            suggested_action="Update brochure visuals.",
            affected_departments=[AffectedDepartment(
                department="MARKETING", impact_description="Brochure visuals outdated.",
                suggested_action="Update visuals.", is_inferred=True, is_uncertain=False,
            )],
        ),
        DetectedChange(  # hallucinated: this sentence is not in the new document
            field_name="Car parking", old_value="200 bays", new_value="250 bays",
            old_evidence="Car parking: 200 bays.", new_evidence="Car parking: 250 bays.",
            suggested_action="Update plans.", affected_departments=[],
        ),
    ]
)


def ai_ok(*args, **kwargs):
    return AIResult(result=GOOD_RESULT, model_name="gpt-test", input_tokens=120, output_tokens=80)


def compare_url(docs):
    v1, v2 = docs
    return f"/api/projects/{v1.project_id}/comparisons/", {"old_document": v1.id, "new_document": v2.id}


def test_valid_ai_output_is_persisted_and_evidence_verified(api, alpha_designer, alpha_docs):
    url, payload = compare_url(alpha_docs)
    with mock.patch("changes.services.compare_documents", side_effect=ai_ok) as mocked:
        response = api(alpha_designer).post(url, payload)
    assert mocked.call_count == 1
    assert response.status_code == 201, response.data
    assert response.data["status"] == "COMPLETED"
    assert response.data["model_name"] == "gpt-test" and response.data["input_tokens"] == 120
    changes = {c["field_name"]: c for c in response.data["changes"]}
    assert all(c["status"] == "PENDING" for c in changes.values())  # AI never approves
    assert changes["Entrance facade"]["evidence_verified"] is True
    assert changes["Entrance facade"]["impacts"][0]["department"] == "MARKETING"
    assert changes["Car parking"]["evidence_verified"] is False
    assert "not found" in changes["Car parking"]["verification_note"]


def test_duplicate_comparison_for_same_versions_is_rejected(api, alpha_designer, alpha_docs):
    url, payload = compare_url(alpha_docs)
    with mock.patch("changes.services.compare_documents", side_effect=ai_ok):
        assert api(alpha_designer).post(url, payload).status_code == 201
        assert api(alpha_designer).post(url, payload).status_code == 409
    assert Comparison.objects.count() == 1


def test_invalid_ai_output_is_rejected_safely(api, alpha_designer, alpha_docs):
    """Schema validation failures surface as a FAILED comparison with a safe message, never a 500."""
    def bad_schema(*a, **k):
        raise AIComparisonError("malformed", "The AI response did not match the expected schema.")

    url, payload = compare_url(alpha_docs)
    with mock.patch("changes.services.compare_documents", side_effect=bad_schema):
        response = api(alpha_designer).post(url, payload)
    assert response.status_code == 201
    assert response.data["status"] == "FAILED" and "[malformed]" in response.data["error_message"]
    assert response.data["changes"] == []


def test_pydantic_rejects_unknown_department():
    with pytest.raises(ValidationError):
        AffectedDepartment(department="FINANCE", impact_description="x", suggested_action="y", is_inferred=True, is_uncertain=False)
    with pytest.raises(ValidationError):
        ComparisonResult.model_validate({"changes": [{"field_name": "x"}]})


def test_failed_comparison_preserves_documents_and_can_be_retried(api, alpha_designer, alpha_docs):
    def timeout(*a, **k):
        raise AIComparisonError("timeout", "The AI request timed out. Please retry.")

    url, payload = compare_url(alpha_docs)
    with mock.patch("changes.services.compare_documents", side_effect=timeout):
        response = api(alpha_designer).post(url, payload)
    assert response.data["status"] == "FAILED" and "timed out" in response.data["error_message"]
    assert DocumentVersion.objects.filter(project=alpha_docs[0].project).count() == 2
    comparison_id = response.data["id"]

    with mock.patch("changes.services.compare_documents", side_effect=ai_ok):
        retried = api(alpha_designer).post(f"/api/comparisons/{comparison_id}/retry/")
    assert retried.status_code == 200
    assert retried.data["status"] == "COMPLETED" and retried.data["retry_count"] == 1
    assert len(retried.data["changes"]) == 2
    # a completed comparison cannot be retried again
    assert api(alpha_designer).post(f"/api/comparisons/{comparison_id}/retry/").status_code == 409


def test_openai_exceptions_are_mapped_to_safe_errors(settings):
    import openai

    settings.OPENAI_API_KEY = "sk-test-not-real"
    settings.AI_MOCK_MODE = False
    from changes import ai_service

    fake_client = mock.MagicMock()
    fake_client.chat.completions.parse.side_effect = openai.APITimeoutError(request=mock.MagicMock())
    with mock.patch.object(ai_service.openai, "OpenAI", return_value=fake_client):
        with pytest.raises(AIComparisonError) as info:
            ai_service.compare_documents("old text", "new text")
    assert info.value.code == "timeout"
    assert "sk-test" not in str(info.value)


def test_missing_credentials_are_reported(settings):
    settings.OPENAI_API_KEY = ""
    settings.AI_MOCK_MODE = False
    from changes.ai_service import compare_documents

    with pytest.raises(AIComparisonError) as info:
        compare_documents("a", "b")
    assert info.value.code == "config"


def test_evidence_normalisation_is_conservative():
    doc = "Entrance facade:   limestone.\nClubhouse area: 1,200 sqm."
    assert evidence_supported("Entrance facade: limestone.", doc)
    assert evidence_supported("  Clubhouse area:\n1,200 sqm. ", doc)
    assert not evidence_supported("Entrance facade: Limestone.", doc)  # case matters
    assert not evidence_supported("", doc)
    added = DetectedChange(field_name="Pool", old_value=None, new_value="25 m", old_evidence=None,
                           new_evidence="Pool: 25 m.", suggested_action="", affected_departments=[])
    assert verify_change(added, "no pool here", "Pool: 25 m.") == (True, "")


def test_retry_is_refused_when_a_newer_comparison_exists(api, alpha_designer, alpha_docs):
    """A failed row does not block a fresh comparison; retrying the stale failed row must be a 409, not a 500."""
    v1, v2 = alpha_docs
    failed = Comparison.objects.create(
        project=v1.project, old_document=v1, new_document=v2, created_by=alpha_designer,
        status=ComparisonStatus.FAILED, error_message="[timeout] The AI request timed out.",
    )
    newer = Comparison.objects.create(
        project=v1.project, old_document=v1, new_document=v2, created_by=alpha_designer,
        status=ComparisonStatus.COMPLETED, model_name="test",
    )
    response = api(alpha_designer).post(f"/api/comparisons/{failed.id}/retry/")
    assert response.status_code == 409 and f"#{newer.id}" in response.data["detail"]


def test_claimed_value_must_appear_in_quoted_evidence():
    """A real sentence quoted as evidence for an invented value is still a hallucination."""
    old_text, new_text = "Entrance facade: limestone.", "Entrance facade: terracotta."
    fabricated = DetectedChange(
        field_name="Entrance facade", old_value="marble", new_value="glass",
        old_evidence=old_text, new_evidence=new_text, suggested_action="", affected_departments=[],
    )
    verified, note = verify_change(fabricated, old_text, new_text)
    assert verified is False and "old value does not appear" in note and "new value does not appear" in note
    # formatting differences in the value are tolerated: case, commas, spacing
    genuine = DetectedChange(
        field_name="Clubhouse area", old_value="1200 SQM", new_value="1,350 sqm",
        old_evidence="Clubhouse area: 1,200 sqm.", new_evidence="Clubhouse area: 1,350 sqm.",
        suggested_action="", affected_departments=[],
    )
    assert verify_change(genuine, "Clubhouse area: 1,200 sqm.", "Clubhouse area: 1,350 sqm.") == (True, "")
