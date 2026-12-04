from django.conf import settings
from django.db import models


class Department(models.TextChoices):
    """Departments that can be impacted by a change and receive alerts.
    Adding a department = add a value here, a role in accounts.Role if it needs a login, then migrate."""

    MARKETING = "MARKETING", "Marketing"
    SALES = "SALES", "Sales"


class ComparisonStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    PROCESSING = "PROCESSING", "Processing"
    COMPLETED = "COMPLETED", "Completed"
    FAILED = "FAILED", "Failed"


class ChangeStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    APPROVED = "APPROVED", "Approved"
    REJECTED = "REJECTED", "Rejected"


class Comparison(models.Model):
    """One AI comparison run between two versions of the same project."""

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="comparisons")
    old_document = models.ForeignKey("documents.DocumentVersion", on_delete=models.PROTECT, related_name="+")
    new_document = models.ForeignKey("documents.DocumentVersion", on_delete=models.PROTECT, related_name="+")
    status = models.CharField(max_length=20, choices=ComparisonStatus.choices, default=ComparisonStatus.PENDING)
    error_message = models.TextField(blank=True)
    retry_count = models.PositiveIntegerField(default=0)
    model_name = models.CharField(max_length=100, blank=True)
    input_tokens = models.PositiveIntegerField(null=True, blank=True)
    output_tokens = models.PositiveIntegerField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="comparisons")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            # Only one non-failed comparison per document pair: prevents duplicate change sets.
            models.UniqueConstraint(
                fields=["old_document", "new_document"],
                condition=~models.Q(status="FAILED"),
                name="unique_active_comparison_per_pair",
            ),
        ]
        indexes = [models.Index(fields=["project", "status"])]

    def __str__(self):
        return f"Comparison #{self.pk} v{self.old_document.version_number} -> v{self.new_document.version_number}"


class Change(models.Model):
    """A single AI-detected difference. Starts PENDING; only a reviewer can move it on."""

    comparison = models.ForeignKey(Comparison, on_delete=models.CASCADE, related_name="changes")
    field_name = models.CharField(max_length=200)
    old_value = models.TextField(blank=True)  # empty when the field was added
    new_value = models.TextField(blank=True)  # empty when the field was removed
    old_evidence = models.TextField(blank=True)
    new_evidence = models.TextField(blank=True)
    suggested_action = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=ChangeStatus.choices, default=ChangeStatus.PENDING)
    evidence_verified = models.BooleanField(default=False)
    verification_note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
        indexes = [models.Index(fields=["status"])]

    def __str__(self):
        return f"{self.field_name}: {self.old_value!r} -> {self.new_value!r}"

    @property
    def organisation_id(self):
        return self.comparison.project.organisation_id


class DepartmentImpact(models.Model):
    change = models.ForeignKey(Change, on_delete=models.CASCADE, related_name="impacts")
    department = models.CharField(max_length=20, choices=Department.choices)
    impact_description = models.TextField()
    suggested_action = models.TextField(blank=True)
    is_inferred = models.BooleanField(default=True)
    is_uncertain = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["change", "department"], name="unique_department_per_change")]


class ReviewDecision(models.Model):
    """Immutable record of a reviewer's decision. OneToOne = at most one decision per change (DB-enforced)."""

    change = models.OneToOneField(Change, on_delete=models.CASCADE, related_name="decision")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="decisions")
    decision = models.CharField(max_length=20, choices=[("APPROVED", "Approved"), ("REJECTED", "Rejected")])
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
