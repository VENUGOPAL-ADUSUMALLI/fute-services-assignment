from django.db import models


class Organisation(models.Model):
    """
    A tenant. Every other business record is linked to exactly one organisation,
    directly or through a validated foreign key chain (project -> organisation).
    Onboarding a new organisation = inserting a row here (see seed_demo), no code changes.
    """

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=60, unique=True)
    primary_colour = models.CharField(max_length=7, default="#1d4ed8", help_text="Hex colour used for branding.")
    logo_initials = models.CharField(max_length=3, default="PC")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name
