from rest_framework import serializers

from .models import Change, Comparison, DepartmentImpact, ReviewDecision


class DepartmentImpactSerializer(serializers.ModelSerializer):
    class Meta:
        model = DepartmentImpact
        fields = ["id", "department", "impact_description", "suggested_action", "is_inferred", "is_uncertain"]


class ReviewDecisionSerializer(serializers.ModelSerializer):
    reviewed_by_name = serializers.CharField(source="reviewed_by.full_name", read_only=True)

    class Meta:
        model = ReviewDecision
        fields = ["id", "decision", "comment", "reviewed_by_name", "created_at"]


class ChangeSerializer(serializers.ModelSerializer):
    impacts = DepartmentImpactSerializer(many=True, read_only=True)
    decision = ReviewDecisionSerializer(read_only=True)
    project_id = serializers.IntegerField(source="comparison.project_id", read_only=True)
    project_name = serializers.CharField(source="comparison.project.name", read_only=True)
    old_version = serializers.IntegerField(source="comparison.old_document.version_number", read_only=True)
    new_version = serializers.IntegerField(source="comparison.new_document.version_number", read_only=True)

    class Meta:
        model = Change
        fields = [
            "id", "comparison", "project_id", "project_name", "old_version", "new_version",
            "field_name", "old_value", "new_value", "old_evidence", "new_evidence", "suggested_action",
            "status", "evidence_verified", "verification_note", "impacts", "decision", "created_at",
        ]
        read_only_fields = fields  # status is only changed through approve/reject services


class ComparisonSerializer(serializers.ModelSerializer):
    changes = ChangeSerializer(many=True, read_only=True)
    old_version = serializers.IntegerField(source="old_document.version_number", read_only=True)
    new_version = serializers.IntegerField(source="new_document.version_number", read_only=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True)
    is_mock = serializers.SerializerMethodField()

    class Meta:
        model = Comparison
        fields = [
            "id", "project", "old_document", "new_document", "old_version", "new_version", "status",
            "error_message", "retry_count", "model_name", "input_tokens", "output_tokens", "is_mock",
            "created_by_name", "created_at", "updated_at", "changes",
        ]
        read_only_fields = fields

    def get_is_mock(self, obj):
        return obj.model_name == "mock-mode"


class ComparisonCreateSerializer(serializers.Serializer):
    old_document = serializers.IntegerField()
    new_document = serializers.IntegerField()


class ReviewCommentSerializer(serializers.Serializer):
    comment = serializers.CharField(trim_whitespace=True, allow_blank=False, max_length=2000)
