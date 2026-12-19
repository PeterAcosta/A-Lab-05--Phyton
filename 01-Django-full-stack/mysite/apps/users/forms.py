"""Forms for creating users and editing their public profile fields."""

from django import forms
from django.contrib.auth.forms import UserCreationForm, UsernameField

from .models import User

PROFILE_FIELDS = ('username', 'email', 'first_name', 'last_name')


class RequiredEmailMixin:
    """Require the model's email field in both directory forms."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].required = True


class CustomUserCreationForm(RequiredEmailMixin, UserCreationForm):
    """Form for creating new users."""
    class Meta(UserCreationForm.Meta):  # pylint: disable=too-few-public-methods
        """Metadata for the custom user creation form."""
        model = User
        fields = PROFILE_FIELDS


class CustomUserChangeForm(RequiredEmailMixin, forms.ModelForm):
    """Form for updating existing users."""
    class Meta:
        """Metadata for the custom user change form."""
        model = User
        fields = PROFILE_FIELDS
        field_classes = {'username': UsernameField}

    def clean_username(self):
        """Apply the same case-insensitive uniqueness rule as user creation."""
        username = self.cleaned_data['username']
        if User.objects.exclude(pk=self.instance.pk).filter(username__iexact=username).exists():
            raise self.instance.unique_error_message(User, ['username'])
        return username
