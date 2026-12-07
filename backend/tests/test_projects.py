"""Project creation: designers only, always in the caller's organisation."""
import pytest

from projects.models import Project

pytestmark = pytest.mark.django_db


def test_designer_creates_project_in_own_organisation(api, alpha_designer, beta_reviewer):
    response = api(alpha_designer).post("/api/projects/", {"name": "Project C: Oak Lane", "description": "Townhouses."})
    assert response.status_code == 201
    assert response.data["name"] == "Project C: Oak Lane"
    assert response.data["document_count"] == 0 and response.data["pending_change_count"] == 0

    project = Project.objects.get(pk=response.data["id"])
    assert project.organisation_id == alpha_designer.organisation_id
    assert [p["id"] for p in api(alpha_designer).get("/api/projects/").data] == [project.id]
    # Beta cannot see it
    assert api(beta_reviewer).get(f"/api/projects/{project.id}/").status_code == 404


def test_only_designers_can_create_projects(api, alpha_reviewer, alpha_marketing):
    for user in (alpha_reviewer, alpha_marketing):
        assert api(user).post("/api/projects/", {"name": "Not allowed"}).status_code == 403
    assert api().post("/api/projects/", {"name": "Anonymous"}).status_code == 401
    assert not Project.objects.exists()


def test_duplicate_or_blank_project_name_is_rejected(api, alpha_designer, alpha_project):
    client = api(alpha_designer)
    duplicate = client.post("/api/projects/", {"name": alpha_project.name.upper()})
    assert duplicate.status_code == 400 and "already exists" in str(duplicate.data["name"])
    assert client.post("/api/projects/", {"name": "   "}).status_code == 400
    assert Project.objects.count() == 1


def test_project_cannot_be_created_for_another_organisation(api, alpha_designer, beta):
    """The organisation in the body is ignored; the project lands in the caller's organisation."""
    response = api(alpha_designer).post("/api/projects/", {"name": "Sneaky", "organisation": beta.id})
    assert response.status_code == 201
    assert Project.objects.get(pk=response.data["id"]).organisation_id == alpha_designer.organisation_id
