from django.db.models import Count, Q
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsDesigner, IsDesignerOrReviewer, IsOrganisationMember, IsReviewer
from projects.selectors import get_project_for_user

from .models import Change, ChangeStatus, Comparison
from .serializers import (
    ChangeSerializer, ComparisonCreateSerializer, ComparisonSerializer, ReviewCommentSerializer,
    ReviewDecisionSerializer,
)
from .services import WorkflowError, approve_change, create_comparison, reject_change, retry_comparison, run_comparison


def comparisons_for_user(user):
    return Comparison.objects.filter(project__organisation_id=user.organisation_id).select_related(
        "old_document", "new_document", "created_by", "project"
    )


def changes_for_user(user):
    return (
        Change.objects.filter(comparison__project__organisation_id=user.organisation_id)
        .select_related("comparison__project", "comparison__old_document", "comparison__new_document", "decision__reviewed_by")
        .prefetch_related("impacts")
    )


def workflow_error_response(exc):
    return Response({"detail": exc.message}, status=exc.status_code)


class ProjectComparisonsView(APIView):
    """Designers and reviewers read comparison history; only designers run a new comparison.
    Marketing and Sales never see pending changes here, only approved ones via the feed."""

    def get_permissions(self):
        return [IsDesigner()] if self.request.method == "POST" else [IsDesignerOrReviewer()]

    def get(self, request, project_id):
        project = get_project_for_user(request.user, project_id)
        qs = comparisons_for_user(request.user).filter(project=project).prefetch_related("changes__impacts")
        return Response(ComparisonSerializer(qs, many=True).data)

    def post(self, request, project_id):
        """Create the comparison row, then run OpenAI synchronously (bounded timeout)."""
        project = get_project_for_user(request.user, project_id)
        serializer = ComparisonCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            comparison = create_comparison(
                project=project,
                old_document_id=serializer.validated_data["old_document"],
                new_document_id=serializer.validated_data["new_document"],
                user=request.user,
            )
            comparison = run_comparison(comparison)
        except WorkflowError as exc:
            return workflow_error_response(exc)
        return Response(ComparisonSerializer(comparison).data, status=status.HTTP_201_CREATED)


class ComparisonDetailView(APIView):
    permission_classes = [IsDesignerOrReviewer]  # includes pending changes, so not for Marketing/Sales

    def get(self, request, pk):
        qs = comparisons_for_user(request.user).prefetch_related("changes__impacts", "changes__decision__reviewed_by")
        comparison = qs.filter(pk=pk).first()
        if comparison is None:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(ComparisonSerializer(comparison).data)


class ComparisonRetryView(APIView):
    permission_classes = [IsDesigner]

    def post(self, request, pk):
        comparison = comparisons_for_user(request.user).filter(pk=pk).first()
        if comparison is None:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        try:
            comparison = retry_comparison(comparison)
        except WorkflowError as exc:
            return workflow_error_response(exc)
        return Response(ComparisonSerializer(comparison).data)


class ChangeListView(APIView):
    """Designers and reviewers see all changes of their organisation. Filters: ?status= &project=."""

    permission_classes = [IsDesignerOrReviewer]

    def get(self, request):
        qs = changes_for_user(request.user)
        status_filter = request.query_params.get("status")
        if status_filter:
            if status_filter not in ChangeStatus.values:
                return Response({"detail": f"Invalid status. Use one of {ChangeStatus.values}."}, status=400)
            qs = qs.filter(status=status_filter)
        if project_id := request.query_params.get("project"):
            if not project_id.isdigit():
                return Response({"detail": "Invalid project. Use a numeric project ID."}, status=400)
            qs = qs.filter(comparison__project_id=project_id)
        counts = changes_for_user(request.user).aggregate(
            pending=Count("id", filter=Q(status=ChangeStatus.PENDING)),
            approved=Count("id", filter=Q(status=ChangeStatus.APPROVED)),
            rejected=Count("id", filter=Q(status=ChangeStatus.REJECTED)),
        )
        return Response({"counts": counts, "results": ChangeSerializer(qs.order_by("-created_at"), many=True).data})


class ApprovedChangeFeedView(APIView):
    """Approved-change feed: every member of the organisation can read it. Filter: ?project=."""

    permission_classes = [IsOrganisationMember]

    def get(self, request):
        qs = changes_for_user(request.user).filter(status=ChangeStatus.APPROVED)
        if project_id := request.query_params.get("project"):
            if not project_id.isdigit():
                return Response({"detail": "Invalid project. Use a numeric project ID."}, status=400)
            qs = qs.filter(comparison__project_id=project_id)
        return Response(ChangeSerializer(qs.order_by("-decision__created_at"), many=True).data)


class ChangeDetailView(APIView):
    permission_classes = [IsDesignerOrReviewer]

    def get(self, request, pk):
        change = changes_for_user(request.user).filter(pk=pk).first()
        if change is None:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(ChangeSerializer(change).data)


class ChangeHistoryView(APIView):
    permission_classes = [IsDesignerOrReviewer]

    def get(self, request, pk):
        change = changes_for_user(request.user).filter(pk=pk).first()
        if change is None:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        decision = getattr(change, "decision", None)
        return Response(ReviewDecisionSerializer([decision] if decision else [], many=True).data)


class ChangeDecisionView(APIView):
    """Base for approve / reject: reviewers only, comment required."""

    permission_classes = [IsReviewer]
    action = None

    def post(self, request, pk):
        serializer = ReviewCommentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            change = self.action(change_id=pk, reviewer=request.user, comment=serializer.validated_data["comment"])
        except WorkflowError as exc:
            return workflow_error_response(exc)
        return Response(ChangeSerializer(changes_for_user(request.user).get(pk=change.pk)).data)


class ChangeApproveView(ChangeDecisionView):
    action = staticmethod(approve_change)


class ChangeRejectView(ChangeDecisionView):
    action = staticmethod(reject_change)
