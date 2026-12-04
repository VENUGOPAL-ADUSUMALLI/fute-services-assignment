from rest_framework import serializers

from .models import Alert


class AlertSerializer(serializers.ModelSerializer):
    is_read = serializers.BooleanField(read_only=True)
    project_name = serializers.CharField(source="change.comparison.project.name", read_only=True)
    field_name = serializers.CharField(source="change.field_name", read_only=True)
    change_status = serializers.CharField(source="change.status", read_only=True)

    class Meta:
        model = Alert
        fields = ["id", "change", "department", "message", "project_name", "field_name", "change_status", "is_read", "created_at"]
