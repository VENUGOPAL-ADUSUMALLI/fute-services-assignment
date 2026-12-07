from django.db.models import Count, Q
from rest_framework import mixins, viewsets

from accounts.permissions import IsDesigner, IsOrganisationMember

from .selectors import projects_for_user
from .serializers import ProjectSerializer


class ProjectViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    """GET /api/projects/ and /api/projects/{id}/ for every member; POST /api/projects/ for designers.
    Always scoped to the caller's organisation: the organisation comes from the user, never from the request body."""

    serializer_class = ProjectSerializer

    def get_permissions(self):
        return [IsDesigner()] if self.request.method == "POST" else [IsOrganisationMember()]

    def get_queryset(self):
        return projects_for_user(self.request.user).annotate(
            document_count=Count("documents", distinct=True),
            pending_change_count=Count(
                "comparisons__changes", filter=Q(comparisons__changes__status="PENDING"), distinct=True
            ),
        )

    def perform_create(self, serializer):
        project = serializer.save(organisation=self.request.user.organisation)
        # A brand-new project has no documents or changes; set the counts the list view normally annotates.
        project.document_count = 0
        project.pending_change_count = 0
