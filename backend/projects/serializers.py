from rest_framework import serializers

from .models import Project


class ProjectSerializer(serializers.ModelSerializer):
    document_count = serializers.IntegerField(read_only=True)
    pending_change_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Project
        fields = ["id", "name", "description", "created_at", "document_count", "pending_change_count"]
        read_only_fields = fields
