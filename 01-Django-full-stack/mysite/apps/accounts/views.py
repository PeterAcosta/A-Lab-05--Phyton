"""Registration and sign-in views for the workspace."""

from urllib.parse import urlsplit

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, RedirectURLMixin
from django.shortcuts import redirect
from django.urls import Resolver404, resolve, reverse
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.generic import FormView

from .forms import SignInForm, SignUpForm


class AccountNavigationMixin:
    """Keep a safe destination when switching between sign-in and registration."""

    def get_redirect_url(self, request=None):
        destination = super().get_redirect_url(request)
        if urlsplit(destination).path in ('', reverse('accounts:login'), reverse('accounts:signup'), reverse('accounts:logout')):
            return ''
        return destination

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.redirect_field_name not in context:
            context[self.redirect_field_name] = self.get_redirect_url()
        requested = context[self.redirect_field_name]
        query = {self.redirect_field_name: requested} if requested else None
        context['alternate_url'] = reverse(self.alternate_view, query=query)
        if not requested and 'active_section' in context:
            return context
        destination = requested or self.get_default_redirect_url()
        try:
            match = resolve(urlsplit(destination).path)
        except Resolver404:
            return context
        context['active_section'] = match.namespace or match.url_name
        return context


class SignInView(AccountNavigationMixin, LoginView):
    """Return to the requested page after signing in."""

    template_name = 'accounts/login.html'
    authentication_form = SignInForm
    redirect_authenticated_user = True
    alternate_view = 'accounts:signup'


@method_decorator([sensitive_post_parameters('password1', 'password2'), never_cache], name='dispatch')
class SignUpView(AccountNavigationMixin, RedirectURLMixin, FormView):
    """Let a visitor register a member account and start a session."""

    template_name = 'accounts/signup.html'
    form_class = SignUpForm
    extra_context = {'active_section': 'home'}
    next_page = settings.LOGIN_REDIRECT_URL
    alternate_view = 'accounts:login'

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(self.get_default_redirect_url())
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        account = form.save()
        login(self.request, account)
        messages.success(self.request, 'Your account has been created.')
        return super().form_valid(form)
