
"""
Admin configuration for the custom user model.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User
from .permissions import can_change_role, can_change_status, is_last_active_admin


# Unregister the default UserAdmin.
# admin.site.unregister(User)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """Admin configuration for the custom user model."""

    list_display = [
        'id',
        'username',
        'email',
        'first_name',
        'last_name',
        'is_staff',
        'is_active',
    ]

    list_display_links = [
        'id',
        'username',
    ]

    list_filter = [
        'is_staff',
        'is_active',
        'is_superuser',
        'groups',
    ]

    search_fields = [
        'username',
        'first_name',
        'last_name',
        'email',
    ]

    ordering = ['id']

    def has_change_permission(self, request, obj=None):
        """Keep staff with change_user from editing privileged accounts here."""
        return super().has_change_permission(request, obj) and (
            obj is None or can_change_status(request.user, obj)
        )

    def get_readonly_fields(self, request, obj=None):
        """Only administrators can change roles or grant user permissions."""
        fields = super().get_readonly_fields(request, obj)
        if obj is not None and is_last_active_admin(obj, lock=request.method == 'POST'):
            fields = (*fields, 'is_active')
        if obj is None or can_change_role(request.user, obj):
            return fields
        return (*fields, 'is_staff', 'is_superuser', 'groups', 'user_permissions')
