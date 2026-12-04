from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsDesigner, IsDesignerOrReviewer
from projects.selectors import get_project_for_user

from .extraction import DocumentValidationError
from .models import DocumentVersion
from .serializers import DocumentUploadSerializer, DocumentVersionSerializer
from .services import create_document_version


class ProjectDocumentsView(APIView):
    """GET (designers and reviewers) lists version history; POST (designers only) uploads a new version.
    Marketing and Sales work from the approved-change feed and alerts, not from the raw briefs."""

    parser_classes = [MultiPartParser, FormParser]

    def get_permissions(self):
        return [IsDesigner()] if self.request.method == "POST" else [IsDesignerOrReviewer()]

    def get(self, request, project_id):
        project = get_project_for_user(request.user, project_id)
        docs = DocumentVersion.objects.filter(project=project).select_related("uploaded_by").order_by("-version_number")
        return Response(DocumentVersionSerializer(docs, many=True).data)

    def post(self, request, project_id):
        project = get_project_for_user(request.user, project_id)
        serializer = DocumentUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            document = create_document_version(
                project=project,
                uploaded_file=serializer.validated_data["file"],
                user=request.user,
                version_number=serializer.validated_data.get("version_number"),
            )
        except DocumentValidationError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(DocumentVersionSerializer(document).data, status=status.HTTP_201_CREATED)
