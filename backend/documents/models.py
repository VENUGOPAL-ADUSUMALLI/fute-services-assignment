from django.conf import settings
from django.db import models


class DocumentVersion(models.Model):
    """
    An immutable uploaded brief. Versions are never updated or deleted by the
    application; a new upload always creates a new row with the next version number.
    File bytes are stored in PostgreSQL so they survive ephemeral deployments.
    """

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="documents")
    version_number = models.PositiveIntegerField()
    original_filename = models.CharField(max_length=255)
    content_type = models.CharField(max_length=100)
    original_file = models.BinaryField()
    extracted_content = models.TextField()
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="uploaded_documents")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["project", "version_number"]
        constraints = [
            models.UniqueConstraint(fields=["project", "version_number"], name="unique_version_per_project"),
        ]
        indexes = [models.Index(fields=["project", "-created_at"])]

    def __str__(self):
        return f"{self.project.name} v{self.version_number}"
