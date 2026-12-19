"""App configuration for the test user generator."""

from django.apps import AppConfig


class FakerConfig(AppConfig):
    """Keep the Django package distinct from the third-party faker module."""

    name = 'apps.faker'
    verbose_name = 'Test user generator'
