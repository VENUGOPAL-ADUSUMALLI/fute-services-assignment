"""Approval workflow: decisions, alerts, duplicate prevention."""
import threading

import pytest

from changes.models import ReviewDecision
from notifications.models import Alert

pytestmark = pytest.mark.django_db


def test_reviewer_can_approve_pending_change_and_alerts_are_created(api, alpha_reviewer, alpha_marketing, pending_change):
    response = api(alpha_reviewer).post(f"/api/changes/{pending_change.id}/approve/", {"comment": "Confirmed with design."})
    assert response.status_code == 200
    assert response.data["status"] == "APPROVED"
    assert response.data["decision"]["comment"] == "Confirmed with design."

    assert ReviewDecision.objects.filter(change=pending_change, decision="APPROVED").count() == 1
    assert set(Alert.objects.filter(change=pending_change).values_list("department", flat=True)) == {"MARKETING", "SALES"}
    assert Alert.objects.filter(change=pending_change, organisation=alpha_reviewer.organisation).count() == 2

    # Marketing sees only its own department's alert and the approved feed entry
    alerts = api(alpha_marketing).get("/api/alerts/").data
    assert alerts["unread_count"] == 1 and alerts["results"][0]["department"] == "MARKETING"
    feed = api(alpha_marketing).get("/api/changes/approved/").data
    assert [c["id"] for c in feed] == [pending_change.id]

    # mark as read
    alert_id = alerts["results"][0]["id"]
    assert api(alpha_marketing).patch(f"/api/alerts/{alert_id}/read/").data["is_read"] is True
    assert api(alpha_marketing).get("/api/alerts/").data["unread_count"] == 0


def test_rejected_change_creates_no_alerts_but_keeps_history(api, alpha_reviewer, pending_change):
    response = api(alpha_reviewer).post(f"/api/changes/{pending_change.id}/reject/", {"comment": "Not confirmed."})
    assert response.status_code == 200 and response.data["status"] == "REJECTED"
    assert Alert.objects.count() == 0
    history = api(alpha_reviewer).get(f"/api/changes/{pending_change.id}/history/").data
    assert history[0]["decision"] == "REJECTED" and history[0]["reviewed_by_name"] == "alpha.reviewer"
    assert api(alpha_reviewer).get("/api/changes/approved/").data == []


def test_duplicate_approval_is_prevented(api, alpha_reviewer, pending_change):
    client = api(alpha_reviewer)
    assert client.post(f"/api/changes/{pending_change.id}/approve/", {"comment": "ok"}).status_code == 200
    assert client.post(f"/api/changes/{pending_change.id}/approve/", {"comment": "again"}).status_code == 409
    assert client.post(f"/api/changes/{pending_change.id}/reject/", {"comment": "flip"}).status_code == 409
    assert ReviewDecision.objects.filter(change=pending_change).count() == 1
    assert Alert.objects.filter(change=pending_change).count() == 2


def test_review_comment_is_required(api, alpha_reviewer, pending_change):
    assert api(alpha_reviewer).post(f"/api/changes/{pending_change.id}/approve/", {"comment": "   "}).status_code == 400
    assert api(alpha_reviewer).post(f"/api/changes/{pending_change.id}/reject/", {}).status_code == 400
    pending_change.refresh_from_db()
    assert pending_change.status == "PENDING"


def test_unverified_evidence_cannot_be_approved(api, alpha_reviewer, pending_change):
    pending_change.evidence_verified = False
    pending_change.verification_note = "new evidence not found in new document"
    pending_change.save()
    response = api(alpha_reviewer).post(f"/api/changes/{pending_change.id}/approve/", {"comment": "ok"})
    assert response.status_code == 400 and "evidence" in response.data["detail"]
    assert api(alpha_reviewer).post(f"/api/changes/{pending_change.id}/reject/", {"comment": "hallucinated"}).status_code == 200


def test_change_status_cannot_be_edited_through_crud(api, alpha_reviewer, pending_change):
    for method in (api(alpha_reviewer).patch, api(alpha_reviewer).put, api(alpha_reviewer).delete):
        assert method(f"/api/changes/{pending_change.id}/", {"status": "APPROVED"}).status_code == 405


def test_change_list_filters_and_counts(api, alpha_reviewer, pending_change):
    data = api(alpha_reviewer).get("/api/changes/?status=PENDING").data
    assert data["counts"] == {"pending": 1, "approved": 0, "rejected": 0}
    assert len(data["results"]) == 1
    assert api(alpha_reviewer).get("/api/changes/?status=APPROVED").data["results"] == []
    assert api(alpha_reviewer).get("/api/changes/?status=BOGUS").status_code == 400


def test_invalid_project_filter_is_rejected(api, alpha_reviewer, alpha_marketing, pending_change):
    assert api(alpha_reviewer).get("/api/changes/?project=abc").status_code == 400
    assert api(alpha_marketing).get("/api/changes/approved/?project=abc").status_code == 400
    assert api(alpha_reviewer).get(f"/api/changes/?project={pending_change.comparison.project_id}").status_code == 200


@pytest.mark.django_db(transaction=True)
def test_concurrent_approvals_produce_exactly_one_decision(alpha_reviewer, pending_change):
    """Two reviewers click approve at the same instant: the row lock serialises them, the second gets 409."""
    from django.db import connection

    from changes.services import WorkflowError, approve_change

    results = []
    barrier = threading.Barrier(2)

    def worker():
        try:
            barrier.wait()
            approve_change(change_id=pending_change.id, reviewer=alpha_reviewer, comment="race")
            results.append("ok")
        except WorkflowError as exc:
            results.append(exc.status_code)
        finally:
            connection.close()

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(results, key=str) == [409, "ok"]
    assert ReviewDecision.objects.filter(change=pending_change).count() == 1
    assert Alert.objects.filter(change=pending_change).count() == 2
