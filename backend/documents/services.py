from django.db import IntegrityError, transaction
from django.db.models import Max

from projects.models import Project

from .extraction import DocumentValidationError, extract_text
from .models import DocumentVersion


def create_document_version(*, project, uploaded_file, user, version_number=None):
    """
    Store a new immutable version. The project row is locked so two concurrent
    uploads cannot both claim the same auto-assigned version number.
    """
    content_type, raw, text = extract_text(uploaded_file)

    try:
        with transaction.atomic():
            Project.objects.select_for_update().get(pk=project.pk)
            latest = DocumentVersion.objects.filter(project=project).aggregate(m=Max("version_number"))["m"] or 0
            if version_number is None:
                version_number = latest + 1
            elif DocumentVersion.objects.filter(project=project, version_number=version_number).exists():
                raise DocumentValidationError(f"Version {version_number} already exists for this project.")
            return DocumentVersion.objects.create(
                project=project,
                version_number=version_number,
                original_filename=uploaded_file.name[:255],
                content_type=content_type,
                original_file=raw,
                extracted_content=text,
                uploaded_by=user,
            )
    except IntegrityError as exc:
        raise DocumentValidationError("That version number was just taken, please retry.") from exc
