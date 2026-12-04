from django.contrib import admin

from .models import DocumentVersion


@admin.register(DocumentVersion)
class DocumentVersionAdmin(admin.ModelAdmin):
    list_display = ["project", "version_number", "original_filename", "uploaded_by", "created_at"]
    readonly_fields = ["original_file"]
