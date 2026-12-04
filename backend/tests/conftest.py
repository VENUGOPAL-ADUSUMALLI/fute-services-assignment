import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from accounts.models import Role, User
from changes.models import Change, Comparison, ComparisonStatus, DepartmentImpact
from documents.services import create_document_version
from organisations.models import Organisation
from projects.models import Project

ALPHA_V1 = "Project: Cedar Heights (fictional). Entrance facade: limestone. Clubhouse area: 1,200 sqm. Sales gallery opening: 15 March 2027. Apartment mix: 2 and 3 BHK."
ALPHA_V2 = "Project: Cedar Heights (fictional). Entrance facade: terracotta. Clubhouse area: 1,350 sqm. Sales gallery opening: 22 March 2027. Apartment mix: 2 and 3 BHK."
PASSWORD = "TestPass123!"


@pytest.fixture
def alpha(db):
    return Organisation.objects.create(name="Alpha", slug="alpha", logo_initials="AL")


@pytest.fixture
def beta(db):
    return Organisation.objects.create(name="Beta", slug="beta", logo_initials="BE")


@pytest.fixture
def alpha_project(alpha):
    return Project.objects.create(organisation=alpha, name="Project A: Cedar Heights")


@pytest.fixture
def beta_project(beta):
    return Project.objects.create(organisation=beta, name="Project B: Maple Court")


def make_user(org, role, email):
    return User.objects.create_user(email=email, password=PASSWORD, full_name=email.split("@")[0], organisation=org, role=role)


@pytest.fixture
def alpha_designer(alpha):
    return make_user(alpha, Role.DESIGNER, "alpha.designer@example.com")


@pytest.fixture
def alpha_reviewer(alpha):
    return make_user(alpha, Role.REVIEWER, "alpha.reviewer@example.com")


@pytest.fixture
def alpha_marketing(alpha):
    return make_user(alpha, Role.MARKETING, "alpha.marketing@example.com")


@pytest.fixture
def beta_reviewer(beta):
    return make_user(beta, Role.REVIEWER, "beta.reviewer@example.com")


@pytest.fixture
def api():
    """Factory: api(user) returns an authenticated client; api() an anonymous one."""

    def _client(user=None):
        client = APIClient()
        if user:
            client.force_authenticate(user)
        return client

    return _client


def upload_text(project, user, text, name="brief.txt"):
    return create_document_version(
        project=project, uploaded_file=SimpleUploadedFile(name, text.encode(), "text/plain"), user=user
    )


@pytest.fixture
def alpha_docs(alpha_project, alpha_designer):
    return upload_text(alpha_project, alpha_designer, ALPHA_V1), upload_text(alpha_project, alpha_designer, ALPHA_V2)


@pytest.fixture
def pending_change(alpha_docs, alpha_designer):
    """A completed comparison with one verified pending change impacting Marketing and Sales."""
    v1, v2 = alpha_docs
    comparison = Comparison.objects.create(
        project=alpha_docs[0].project, old_document=v1, new_document=v2, created_by=alpha_designer,
        status=ComparisonStatus.COMPLETED, model_name="test",
    )
    change = Change.objects.create(
        comparison=comparison, field_name="Entrance facade", old_value="limestone", new_value="terracotta",
        old_evidence="Entrance facade: limestone.", new_evidence="Entrance facade: terracotta.",
        suggested_action="Update visuals.", evidence_verified=True,
    )
    DepartmentImpact.objects.create(change=change, department="MARKETING", impact_description="Brochures outdated.", suggested_action="Update brochure.")
    DepartmentImpact.objects.create(change=change, department="SALES", impact_description="Sales script outdated.", suggested_action="Brief sales team.")
    return change
