"""Sign-in views for the workspace."""

from urllib.parse import urlsplit

from django.contrib.auth.views import LoginView
from django.urls import reverse

from .forms import SignInForm


class SignInView(LoginView):
    """Return to the requested page after signing in."""

    template_name = 'accounts/login.html'
    authentication_form = SignInForm
    redirect_authenticated_user = True

    def get_redirect_url(self, request=None):
        destination = super().get_redirect_url(request)
        # A login page would redirect back to itself and logout is POST-only.
        if urlsplit(destination).path in ('', self.request.path, reverse('accounts:logout')):
            return ''
        return destination
