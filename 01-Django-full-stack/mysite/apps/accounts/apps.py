"""Configuration for account authentication."""

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Use the project's configured user model."""

    name = 'apps.accounts'
