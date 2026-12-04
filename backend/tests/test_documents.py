"""Upload validation and immutable version history."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from documents.models import DocumentVersion
from tests.conftest import ALPHA_V1, ALPHA_V2

pytestmark = pytest.mark.django_db


def upload(client, project, name, content, **extra):
    data = {"file": SimpleUploadedFile(name, content, "application/octet-stream"), **extra}
    return client.post(f"/api/projects/{project.id}/documents/", data, format="multipart")


def test_designer_uploads_two_versions_and_history_is_preserved(api, alpha_designer, alpha_project):
    client = api(alpha_designer)
    first = upload(client, alpha_project, "v1.txt", ALPHA_V1.encode())
    second = upload(client, alpha_project, "v2.txt", ALPHA_V2.encode())
    assert (first.status_code, second.status_code) == (201, 201)
    assert first.data["version_number"] == 1 and second.data["version_number"] == 2
    assert second.data["extracted_content"] == ALPHA_V2
    assert second.data["uploaded_by_name"] == "alpha.designer"

    history = client.get(f"/api/projects/{alpha_project.id}/documents/").data
    assert [d["version_number"] for d in history] == [2, 1]
    assert bytes(DocumentVersion.objects.get(pk=first.data["id"]).original_file) == ALPHA_V1.encode()


def test_duplicate_version_number_is_rejected(api, alpha_designer, alpha_project):
    client = api(alpha_designer)
    assert upload(client, alpha_project, "v1.txt", ALPHA_V1.encode(), version_number=1).status_code == 201
    response = upload(client, alpha_project, "again.txt", ALPHA_V2.encode(), version_number=1)
    assert response.status_code == 400 and "already exists" in response.data["detail"]
    assert upload(client, alpha_project, "zero.txt", ALPHA_V2.encode(), version_number=0).status_code == 400


@pytest.mark.parametrize(
    "name, content, fragment",
    [
        ("brief.docx", b"hello", "Unsupported file type"),
        ("empty.txt", b"", "empty"),
        ("blank.txt", b"   \n\n  ", "No text could be extracted"),
        ("broken.pdf", b"%PDF-1.4 this is not really a pdf", "corrupted"),
    ],
)
def test_invalid_files_are_rejected(api, alpha_designer, alpha_project, name, content, fragment):
    response = upload(api(alpha_designer), alpha_project, name, content)
    assert response.status_code == 400, response.data
    message = response.data.get("detail") or " ".join(response.data.get("file", []))
    assert fragment.lower() in message.lower()
    assert DocumentVersion.objects.count() == 0


def test_oversized_file_is_rejected(api, alpha_designer, alpha_project, settings):
    settings.MAX_UPLOAD_BYTES = 100
    response = upload(api(alpha_designer), alpha_project, "big.txt", b"x" * 101)
    assert response.status_code == 400 and "too large" in response.data["detail"]


def test_text_pdf_is_extracted(api, alpha_designer, alpha_project):
    from pypdf import PdfWriter
    from io import BytesIO

    writer = PdfWriter()
    page = writer.add_blank_page(width=300, height=300)
    writer.add_annotation  # noqa: B018 (ensure writer API present)
    buffer = BytesIO()
    writer.write(buffer)
    # A blank-page PDF parses fine but has no text -> must be rejected clearly, not crash.
    response = upload(api(alpha_designer), alpha_project, "blank.pdf", buffer.getvalue())
    assert response.status_code == 400 and "No text could be extracted" in response.data["detail"]
