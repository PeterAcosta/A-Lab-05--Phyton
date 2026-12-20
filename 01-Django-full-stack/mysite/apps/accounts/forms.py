"""Sign-in form for the existing user model."""

from django.contrib.auth.forms import AuthenticationForm


class SignInForm(AuthenticationForm):
    """Keep Django's credential checks and give one message for failed sign-ins."""

    error_messages = dict.fromkeys(
        ('invalid_login', 'inactive'),
        'Could not sign in. Check your username and password and try again.',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs['spellcheck'] = 'false'
