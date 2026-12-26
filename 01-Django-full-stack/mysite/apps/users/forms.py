"""Forms for creating accounts and editing authorized user fields."""

from django import forms
from django.contrib.auth.forms import UserCreationForm, UsernameField

from .models import User
from .permissions import can_change_role, can_change_status, can_edit_profile, is_last_active_admin

PROFILE_FIELDS = ('username', 'email', 'first_name', 'last_name')
ACCOUNT_STATUSES = {'active': True, 'inactive': False}
ROLE_CHOICES = [('member', 'Member'), ('staff', 'Staff'), ('admin', 'Administrator')]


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
    """Expose only the fields that the operator can update."""
    class Meta:
        """Metadata for the custom user change form."""
        model = User
        fields = PROFILE_FIELDS
        field_classes = {'username': UsernameField}

    def __init__(self, *args, operator=None, **kwargs):
        super().__init__(*args, **kwargs)
        if operator is None:
            return
        profile_editable = can_edit_profile(operator, self.instance)
        if not profile_editable:
            self.fields.clear()
        if can_change_status(operator, self.instance):
            self.status_locked = is_last_active_admin(self.instance, lock=self.is_bound)
            self.fields['status'] = forms.ChoiceField(
                choices=[(key, key.title()) for key in ACCOUNT_STATUSES],
                initial='active' if self.instance.is_active else 'inactive',
                widget=forms.RadioSelect,
                required=not profile_editable,
            )
        if can_change_role(operator, self.instance):
            role = 'staff' if self.instance.is_staff else 'member'
            self.fields['role'] = forms.ChoiceField(
                choices=ROLE_CHOICES,
                initial='admin' if self.instance.is_superuser else role,
                required=False,
            )

    def clean_status(self):
        """Check the current admin count even if the form was opened earlier."""
        status = self.cleaned_data['status']
        if status == 'inactive' and self.status_locked:
            raise forms.ValidationError(
                'Activate another administrator before deactivating this account.',
                code='last_active_admin',
            )
        return status

    def clean_username(self):
        """Apply the same case-insensitive uniqueness rule as user creation."""
        username = self.cleaned_data['username']
        if User.objects.exclude(pk=self.instance.pk).filter(username__iexact=username).exists():
            raise self.instance.unique_error_message(User, ['username'])
        return username

    def save(self, commit=True):
        """Map validated selections to Django flags, preserving omitted values."""
        if status := self.cleaned_data.get('status'):
            self.instance.is_active = ACCOUNT_STATUSES[status]
        if role := self.cleaned_data.get('role'):
            self.instance.is_staff = role in ('staff', 'admin')
            self.instance.is_superuser = role == 'admin'
        return super().save(commit=commit)
