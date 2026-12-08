
"""
Admin configuration for the custom user model.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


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

    ordering = ['id',]
