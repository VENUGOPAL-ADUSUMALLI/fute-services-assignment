"""
Role-based permission classes. Organisation scoping is done in querysets
(see each app's views), these classes only answer "may this role do this?".
"""
from rest_framework.permissions import BasePermission

from .models import Role


class RolePermission(BasePermission):
    allowed_roles: tuple = ()
    message = "Your role is not allowed to perform this action."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.organisation_id and user.role in self.allowed_roles)


class IsDesigner(RolePermission):
    allowed_roles = (Role.DESIGNER,)


class IsReviewer(RolePermission):
    allowed_roles = (Role.REVIEWER,)


class IsDesignerOrReviewer(RolePermission):
    allowed_roles = (Role.DESIGNER, Role.REVIEWER)


class IsDepartmentUser(RolePermission):
    """Marketing and Sales: read-only consumers of approved changes and alerts."""

    allowed_roles = (Role.MARKETING, Role.SALES)


class IsOrganisationMember(RolePermission):
    allowed_roles = tuple(Role.values)
