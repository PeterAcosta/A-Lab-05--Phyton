"""
Configuration for the users application.
This module defines the configuration for the users application in the Django project.
It specifies the default auto field type and the name of the application.
"""

from django.apps import AppConfig


class UsersConfig(AppConfig):
    """Configuration for the users application."""

    # name = 'users'
    default_auto_field = "django.db.models.BigAutoField"
    name = 'apps.users'
    label = 'users'
