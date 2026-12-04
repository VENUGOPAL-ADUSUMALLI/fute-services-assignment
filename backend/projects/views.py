from django.db.models import Count, Q
from rest_framework import viewsets

from accounts.permissions import IsOrganisationMember

from .selectors import projects_for_user
from .serializers import ProjectSerializer


class ProjectViewSet(viewsets.ReadOnlyModelViewSet):
    """GET /api/projects/ and /api/projects/{id}/ - always scoped to the caller's organisation."""

    serializer_class = ProjectSerializer
    permission_classes = [IsOrganisationMember]

    def get_queryset(self):
        return projects_for_user(self.request.user).annotate(
            document_count=Count("documents", distinct=True),
            pending_change_count=Count(
                "comparisons__changes", filter=Q(comparisons__changes__status="PENDING"), distinct=True
            ),
        )
