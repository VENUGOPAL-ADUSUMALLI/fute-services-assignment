from django.conf import settings
from django.db import models


class Alert(models.Model):
    """In-app alert for one department of one organisation, created when a change is approved."""

    change = models.ForeignKey("changes.Change", on_delete=models.CASCADE, related_name="alerts")
    organisation = models.ForeignKey("organisations.Organisation", on_delete=models.CASCADE, related_name="alerts")
    department = models.CharField(max_length=20)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["change", "department"], name="unique_alert_per_change_department")]
        indexes = [models.Index(fields=["organisation", "department"])]


class AlertRead(models.Model):
    """Per-user read tracking: one department can have many users."""

    alert = models.ForeignKey(Alert, on_delete=models.CASCADE, related_name="reads")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="alert_reads")
    read_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["alert", "user"], name="unique_alert_read_per_user")]
