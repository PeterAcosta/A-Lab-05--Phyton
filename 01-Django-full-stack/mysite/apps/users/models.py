"""
Models for the users application.
This module defines the models for the users application in the Django project.

- User: Represents a person's identity and authentication.
- Profile: Represents additional information about that person.

NOTE: If, in the future, an application requires profile pictures,
biographies, phone numbers, and addresses, a Profile model
can be created and related to User.

This avoids cluttering the authentication model with information
that not all projects need.
"""

from django.contrib.auth.models import AbstractUser
# from django.db import models

# Create your models here.


class User(AbstractUser):
    """Peter says: Custom user model extending Django's AbstractUser.

    Allows adding extra fields or methods while keeping all the
    authentication features of the default user.

    https://docs.djangoproject.com/en/6.1/ref/contrib/auth/#fields
    AbstractUser includes the following fields:
        - username
        - first_name
        - last_name
        - email
        - password
        - groups
        - user_permissions
        - is_staff
        - is_active
        - is_superuser
        - last_login
        - date_joined
    """

    @property
    def display_name(self):
        """Show the username when the account has no full name."""
        return self.get_full_name() or self.username
