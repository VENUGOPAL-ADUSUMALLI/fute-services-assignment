from rest_framework import serializers

from .models import DocumentVersion


class DocumentVersionSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source="uploaded_by.full_name", read_only=True)
    size_bytes = serializers.SerializerMethodField()

    class Meta:
        model = DocumentVersion
        fields = [
            "id", "project", "version_number", "original_filename", "content_type",
            "extracted_content", "uploaded_by_name", "size_bytes", "created_at",
        ]
        read_only_fields = fields

    def get_size_bytes(self, obj):
        return len(obj.original_file) if obj.original_file else 0


class DocumentUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    version_number = serializers.IntegerField(required=False, min_value=1)
