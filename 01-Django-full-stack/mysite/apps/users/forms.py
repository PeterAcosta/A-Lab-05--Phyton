
"""
Forms for the users application.
"""

from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import User


class CustomUserCreationForm(UserCreationForm):
    """Form for creating new users."""
    class Meta(UserCreationForm.Meta):  # pylint: disable=too-few-public-methods
        """Metadata for the custom user creation form."""
        model = User
        fields = [
            'username',
            'email',
            'first_name',
            'last_name',
        ]


class CustomUserChangeForm(UserChangeForm):
    """Form for updating existing users."""
    class Meta(UserChangeForm.Meta):  # pylint: disable=too-few-public-methods
        """Metadata for the custom user change form."""
        model = User
        fields = [
            'username',
            'email',
            'first_name',
            'last_name',
        ]
