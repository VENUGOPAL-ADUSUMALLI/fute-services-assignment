from django.db.models import Exists, OuterRef
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsDepartmentUser

from .models import Alert, AlertRead
from .serializers import AlertSerializer


def alerts_for_user(user):
    """Alerts for the caller's organisation AND department (Marketing sees Marketing, Sales sees Sales)."""
    return (
        Alert.objects.filter(organisation_id=user.organisation_id, department=user.department)
        .select_related("change__comparison__project")
        .annotate(is_read=Exists(AlertRead.objects.filter(alert=OuterRef("pk"), user=user)))
    )


class AlertListView(APIView):
    permission_classes = [IsDepartmentUser]

    def get(self, request):
        qs = alerts_for_user(request.user)
        if request.query_params.get("unread") == "true":
            qs = qs.filter(is_read=False)
        data = AlertSerializer(qs, many=True).data
        return Response({"unread_count": sum(1 for a in data if not a["is_read"]), "results": data})


class AlertMarkReadView(APIView):
    permission_classes = [IsDepartmentUser]

    def patch(self, request, pk):
        alert = alerts_for_user(request.user).filter(pk=pk).first()
        if alert is None:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        AlertRead.objects.get_or_create(alert=alert, user=request.user)
        alert.is_read = True
        return Response(AlertSerializer(alert).data)
