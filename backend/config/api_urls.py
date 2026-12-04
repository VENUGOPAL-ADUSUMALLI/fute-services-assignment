"""All REST endpoints live under /api/."""
from django.urls import include, path

from config.health import health_check

urlpatterns = [
    path("health/", health_check, name="health"),
    path("auth/", include("accounts.urls")),
    path("", include("projects.urls")),
    path("", include("documents.urls")),
    path("", include("changes.urls")),
    path("", include("notifications.urls")),
]
