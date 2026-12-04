"""Business logic for comparisons and the approval workflow."""
import logging

from django.db import IntegrityError, transaction
from django.utils import timezone

from documents.models import DocumentVersion
from notifications.models import Alert

from .ai_service import AIComparisonError, compare_documents
from .evidence import verify_change
from .models import Change, ChangeStatus, Comparison, ComparisonStatus, DepartmentImpact, ReviewDecision

logger = logging.getLogger(__name__)


class WorkflowError(Exception):
    """User-facing workflow problem. `status_code` maps to the HTTP response."""

    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


# ---------------------------------------------------------------- comparisons

def create_comparison(*, project, old_document_id, new_document_id, user):
    """
    Create the PENDING comparison row (before any OpenAI call).
    Both documents must belong to this project, which already belongs to the user's organisation,
    so a document ID from another organisation can never be used here.
    """
    docs = {d.pk: d for d in DocumentVersion.objects.filter(project=project, pk__in=[old_document_id, new_document_id])}
    old_doc, new_doc = docs.get(old_document_id), docs.get(new_document_id)
    if old_doc is None or new_doc is None:
        raise WorkflowError("Both documents must exist and belong to this project.", 404)
    if old_doc.pk == new_doc.pk:
        raise WorkflowError("Choose two different versions to compare.")
    if old_doc.version_number >= new_doc.version_number:
        raise WorkflowError("The old document must be an earlier version than the new document.")

    existing = Comparison.objects.filter(old_document=old_doc, new_document=new_doc).exclude(
        status=ComparisonStatus.FAILED
    ).first()
    if existing:
        raise WorkflowError(f"A comparison for these versions already exists (#{existing.pk}). Open it instead.", 409)
    try:
        return Comparison.objects.create(project=project, old_document=old_doc, new_document=new_doc, created_by=user)
    except IntegrityError as exc:  # concurrent duplicate request lost the race on the unique constraint
        raise WorkflowError("A comparison for these versions is already in progress.", 409) from exc


def run_comparison(comparison):
    """
    Synchronously run the AI comparison. Three short transactions:
      1. claim the row (PENDING/FAILED -> PROCESSING) under a row lock
      2. (no transaction) call OpenAI with a bounded timeout
      3. persist changes + COMPLETED, or FAILED with a safe error message
    """
    try:
        with transaction.atomic():
            locked = Comparison.objects.select_for_update().get(pk=comparison.pk)
            if locked.status == ComparisonStatus.PROCESSING:
                raise WorkflowError("This comparison is already being processed.", 409)
            if locked.status == ComparisonStatus.COMPLETED:
                raise WorkflowError("This comparison has already completed.", 409)
            locked.status = ComparisonStatus.PROCESSING
            locked.error_message = ""
            locked.save(update_fields=["status", "error_message", "updated_at"])
    except IntegrityError as exc:  # another non-failed comparison for this pair won the race
        raise WorkflowError("A comparison for these versions is already in progress.", 409) from exc

    old_text = comparison.old_document.extracted_content
    new_text = comparison.new_document.extracted_content
    try:
        ai = compare_documents(old_text, new_text)
    except AIComparisonError as exc:
        logger.warning("Comparison %s failed: %s - %s", comparison.pk, exc.code, exc.message)
        Comparison.objects.filter(pk=comparison.pk).update(
            status=ComparisonStatus.FAILED, error_message=f"[{exc.code}] {exc.message}", updated_at=timezone.now()
        )
        comparison.refresh_from_db()
        return comparison

    with transaction.atomic():
        locked = Comparison.objects.select_for_update().get(pk=comparison.pk)
        locked.changes.all().delete()  # defensive: PROCESSING rows never have changes
        for detected in ai.result.changes:
            verified, note = verify_change(detected, old_text, new_text)
            change = Change.objects.create(
                comparison=locked,
                field_name=detected.field_name[:200],
                old_value=detected.old_value or "",
                new_value=detected.new_value or "",
                old_evidence=detected.old_evidence or "",
                new_evidence=detected.new_evidence or "",
                suggested_action=detected.suggested_action,
                evidence_verified=verified,
                verification_note=note[:255],
            )
            seen = set()
            for impact in detected.affected_departments:
                if impact.department in seen:
                    continue
                seen.add(impact.department)
                DepartmentImpact.objects.create(
                    change=change,
                    department=impact.department,
                    impact_description=impact.impact_description,
                    suggested_action=impact.suggested_action,
                    is_inferred=impact.is_inferred,
                    is_uncertain=impact.is_uncertain,
                )
        locked.status = ComparisonStatus.COMPLETED
        locked.model_name = ai.model_name[:100]
        locked.input_tokens = ai.input_tokens
        locked.output_tokens = ai.output_tokens
        locked.save()
    comparison.refresh_from_db()
    return comparison


def retry_comparison(comparison):
    if comparison.status != ComparisonStatus.FAILED:
        raise WorkflowError("Only failed comparisons can be retried.", 409)
    # A failed row does not block a fresh comparison for the same pair. If one was created since,
    # retrying the old row would violate the unique constraint, so point the user to the newer one.
    newer = (
        Comparison.objects.filter(old_document_id=comparison.old_document_id, new_document_id=comparison.new_document_id)
        .exclude(status=ComparisonStatus.FAILED)
        .first()
    )
    if newer:
        raise WorkflowError(f"A newer comparison for these versions already exists (#{newer.pk}). Open it instead.", 409)
    Comparison.objects.filter(pk=comparison.pk).update(retry_count=comparison.retry_count + 1)
    comparison.refresh_from_db()
    return run_comparison(comparison)


# ---------------------------------------------------------------- review workflow

def _lock_pending_change(change_id, reviewer):
    """Row-locked, organisation-scoped fetch. 404 for other organisations, 409 if already decided."""
    change = (
        Change.objects.select_for_update()
        .filter(pk=change_id, comparison__project__organisation_id=reviewer.organisation_id)
        .first()
    )
    if change is None:
        raise WorkflowError("Change not found.", 404)
    if change.status != ChangeStatus.PENDING:
        raise WorkflowError(f"This change has already been {change.status.lower()}.", 409)
    return change


def approve_change(*, change_id, reviewer, comment):
    with transaction.atomic():
        change = _lock_pending_change(change_id, reviewer)
        if not change.evidence_verified:
            raise WorkflowError(
                "This change cannot be approved because its evidence was not found in the documents. "
                "Reject it or ask the designer to re-run the comparison.",
                400,
            )
        change.status = ChangeStatus.APPROVED
        change.save(update_fields=["status"])
        ReviewDecision.objects.create(change=change, reviewed_by=reviewer, decision="APPROVED", comment=comment)
        organisation_id = change.comparison.project.organisation_id
        for impact in change.impacts.all():
            # unique (change, department) constraint + get_or_create: alerts are never duplicated
            Alert.objects.get_or_create(
                change=change,
                department=impact.department,
                defaults={
                    "organisation_id": organisation_id,
                    "message": (
                        f"Approved: {change.field_name} changed from "
                        f"'{change.old_value or '-'}' to '{change.new_value or '-'}'. "
                        f"{impact.suggested_action or change.suggested_action}"
                    ).strip(),
                },
            )
    return change


def reject_change(*, change_id, reviewer, comment):
    with transaction.atomic():
        change = _lock_pending_change(change_id, reviewer)
        change.status = ChangeStatus.REJECTED
        change.save(update_fields=["status"])
        ReviewDecision.objects.create(change=change, reviewed_by=reviewer, decision="REJECTED", comment=comment)
    return change
