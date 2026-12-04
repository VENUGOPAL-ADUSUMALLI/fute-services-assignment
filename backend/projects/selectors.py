"""Organisation-scoped lookups. Every view goes through these, never through Project.objects directly."""
from django.shortcuts import get_object_or_404

from .models import Project


def projects_for_user(user):
    return Project.objects.filter(organisation_id=user.organisation_id)


def get_project_for_user(user, project_id):
    """404 (not 403) for other organisations' projects so IDs are not enumerable."""
    return get_object_or_404(projects_for_user(user), pk=project_id)
