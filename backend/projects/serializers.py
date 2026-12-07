from rest_framework import serializers

from .models import Project
from .selectors import projects_for_user


class ProjectSerializer(serializers.ModelSerializer):
    document_count = serializers.IntegerField(read_only=True)
    pending_change_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Project
        fields = ["id", "name", "description", "created_at", "document_count", "pending_change_count"]
        read_only_fields = ["id", "created_at", "document_count", "pending_change_count"]

    def validate_name(self, value):
        """Friendly 400 instead of a database IntegrityError; the DB constraint remains the safety net."""
        name = value.strip()
        if not name:
            raise serializers.ValidationError("Project name cannot be blank.")
        if projects_for_user(self.context["request"].user).filter(name__iexact=name).exists():
            raise serializers.ValidationError("A project with this name already exists in your organisation.")
        return name
