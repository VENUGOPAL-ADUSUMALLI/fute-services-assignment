"""Organisation isolation and role-based access control, enforced on the server."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from tests.conftest import ALPHA_V1, PASSWORD

pytestmark = pytest.mark.django_db


def test_login_returns_tokens_and_profile(api, alpha_designer):
    response = api().post("/api/auth/login/", {"email": alpha_designer.email, "password": PASSWORD})
    assert response.status_code == 200
    assert set(response.data) >= {"access", "refresh", "user"}
    assert response.data["user"]["role"] == "DESIGNER"
    assert response.data["user"]["organisation"]["slug"] == "alpha"


def test_unauthenticated_requests_are_rejected(api, alpha_project):
    assert api().get("/api/projects/").status_code == 401
    assert api().get(f"/api/projects/{alpha_project.id}/").status_code == 401


def test_beta_reviewer_cannot_access_alpha_project(api, beta_reviewer, alpha_project, beta_project):
    client = api(beta_reviewer)
    listed = client.get("/api/projects/")
    assert [p["id"] for p in listed.data] == [beta_project.id]
    assert client.get(f"/api/projects/{alpha_project.id}/").status_code == 404
    assert client.get(f"/api/projects/{alpha_project.id}/documents/").status_code == 404
    assert client.get(f"/api/projects/{alpha_project.id}/comparisons/").status_code == 404


def test_beta_reviewer_cannot_approve_alpha_change(api, beta_reviewer, pending_change):
    response = api(beta_reviewer).post(f"/api/changes/{pending_change.id}/approve/", {"comment": "Trying."})
    assert response.status_code == 404
    pending_change.refresh_from_db()
    assert pending_change.status == "PENDING"
    assert api(beta_reviewer).get(f"/api/changes/{pending_change.id}/").status_code == 404
    assert api(beta_reviewer).get("/api/changes/").data["results"] == []


def test_alpha_designer_cannot_approve_changes(api, alpha_designer, pending_change):
    response = api(alpha_designer).post(f"/api/changes/{pending_change.id}/approve/", {"comment": "Looks good."})
    assert response.status_code == 403
    pending_change.refresh_from_db()
    assert pending_change.status == "PENDING"


def test_alpha_marketing_cannot_upload_documents(api, alpha_marketing, alpha_project):
    file = SimpleUploadedFile("v1.txt", ALPHA_V1.encode(), "text/plain")
    response = api(alpha_marketing).post(f"/api/projects/{alpha_project.id}/documents/", {"file": file}, format="multipart")
    assert response.status_code == 403


def test_marketing_cannot_access_pending_changes(api, alpha_marketing, pending_change):
    client = api(alpha_marketing)
    assert client.get("/api/changes/?status=PENDING").status_code == 403
    assert client.get(f"/api/changes/{pending_change.id}/").status_code == 403
    assert client.post(f"/api/changes/{pending_change.id}/approve/", {"comment": "x"}).status_code == 403
    # the approved feed is allowed but does not include pending changes
    assert client.get("/api/changes/approved/").data == []


def test_cross_organisation_document_cannot_be_used_in_comparison(api, alpha_designer, alpha_docs, beta_project, beta_reviewer):
    from tests.conftest import upload_text

    beta_doc = upload_text(beta_project, beta_reviewer, "Project: Maple Court (fictional). Entrance facade: brick.")
    alpha_v1, _ = alpha_docs
    response = api(alpha_designer).post(
        f"/api/projects/{alpha_v1.project_id}/comparisons/",
        {"old_document": alpha_v1.id, "new_document": beta_doc.id},
    )
    assert response.status_code == 404
    # ...and a designer cannot even target Beta's project
    response = api(alpha_designer).post(
        f"/api/projects/{beta_project.id}/comparisons/", {"old_document": alpha_v1.id, "new_document": beta_doc.id}
    )
    assert response.status_code == 404


def test_me_endpoint_never_exposes_role_changes(api, alpha_marketing):
    client = api(alpha_marketing)
    assert client.get("/api/auth/me/").data["role"] == "MARKETING"
    for method in (client.patch, client.put, client.post):
        assert method("/api/auth/me/", {"role": "REVIEWER"}).status_code == 405
    alpha_marketing.refresh_from_db()
    assert alpha_marketing.role == "MARKETING"


def test_department_users_cannot_read_comparisons_or_documents(api, alpha_marketing, pending_change):
    """Comparison and document endpoints include pending changes and raw briefs: designers and reviewers only."""
    client = api(alpha_marketing)
    project_id = pending_change.comparison.project_id
    assert client.get(f"/api/comparisons/{pending_change.comparison_id}/").status_code == 403
    assert client.get(f"/api/projects/{project_id}/comparisons/").status_code == 403
    assert client.get(f"/api/projects/{project_id}/documents/").status_code == 403
    # what Marketing legitimately needs still works
    assert client.get("/api/projects/").status_code == 200
    assert client.get("/api/changes/approved/").status_code == 200
