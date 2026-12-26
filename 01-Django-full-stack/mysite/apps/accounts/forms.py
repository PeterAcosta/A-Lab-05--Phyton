"""Public account forms for the existing user model."""

from django.contrib.auth.forms import AuthenticationForm

from apps.users.forms import CustomUserCreationForm


class SignUpForm(CustomUserCreationForm):
    """Use the directory's member creation rules and support browser autofill."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update(autocomplete='username', spellcheck='false')
        self.fields['email'].widget.attrs['autocomplete'] = 'email'
        self.fields['first_name'].widget.attrs['autocomplete'] = 'given-name'
        self.fields['last_name'].widget.attrs['autocomplete'] = 'family-name'
        self.fields['username'].help_text = ''
        self.fields['password2'].help_text = ''


class SignInForm(AuthenticationForm):
    """Keep Django's credential checks and give one message for failed sign-ins."""

    error_messages = dict.fromkeys(
        ('invalid_login', 'inactive'),
        'Could not sign in. Check your username and password and try again.',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs['spellcheck'] = 'false'
