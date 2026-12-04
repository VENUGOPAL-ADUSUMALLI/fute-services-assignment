from django.contrib import admin

from .models import Change, Comparison, DepartmentImpact, ReviewDecision


class ImpactInline(admin.TabularInline):
    model = DepartmentImpact
    extra = 0


@admin.register(Comparison)
class ComparisonAdmin(admin.ModelAdmin):
    list_display = ["id", "project", "status", "model_name", "retry_count", "created_at"]


@admin.register(Change)
class ChangeAdmin(admin.ModelAdmin):
    list_display = ["id", "field_name", "old_value", "new_value", "status", "evidence_verified"]
    inlines = [ImpactInline]


admin.site.register(ReviewDecision)
