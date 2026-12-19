"""HTTP interface for previewing and generating test accounts."""

from django.conf import settings
from django.contrib.auth import get_permission_codename, get_user_model
from django.contrib.auth.mixins import AccessMixin
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.http import HttpResponseRedirect
from django.shortcuts import resolve_url
from django.views.generic import FormView

from .constants import LOCALES, MAX_USERS
from .forms import GenerateUsersForm
from .services import generate_users, sample_profiles


class GenerateUsersView(AccessMixin, FormView):
    """Allow visitors to sample the locales, but restrict writes to authorized users."""

    form_class = GenerateUsersForm
    template_name = 'faker/generate.html'
    http_method_names = ['get', 'head', 'post', 'options']

    def get_login_url(self):
        return getattr(settings, 'FAKER_LOGIN_URL', settings.LOGIN_URL)

    def can_generate(self):
        """Check the add permission of the installed user model."""
        options = get_user_model()._meta
        permission = f"{options.app_label}.{get_permission_codename('add', options)}"
        return self.request.user.is_authenticated and self.request.user.has_perm(permission)

    def get_initial(self):
        return self.request.session.get('faker_options', {})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        directory = getattr(settings, 'FAKER_DIRECTORY_URL', None)
        context.update(
            directory_url=resolve_url(directory) if directory else None,
            max_users=MAX_USERS,
            samples={locale: sample_profiles(locale) for locale in LOCALES},
            can_generate=self.can_generate(),
        )
        if context['can_generate'] and self.request.method == 'GET':
            # Display only the batch just created, not the full user directory.
            ids = self.request.session.pop('faker_created_ids', [])
            if ids:
                context['created_users'] = get_user_model().objects.filter(pk__in=ids).order_by('pk')
        return context

    def post(self, request, *args, **kwargs):
        if not self.can_generate():
            # Keep the choices through sign-in, but never auto-submit after it.
            if not request.user.is_authenticated:
                form = self.get_form()
                if form.is_valid():
                    request.session['faker_options'] = form.cleaned_data
            return self.handle_no_permission()
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        try:
            users = generate_users(**form.cleaned_data)
        except (ValidationError, IntegrityError):
            form.add_error(None, 'Could not create this batch. No users were added. Please try again.')
            return self.form_invalid(form)
        self.request.session['faker_options'] = form.cleaned_data
        self.request.session['faker_created_ids'] = [str(user.pk) for user in users]
        return HttpResponseRedirect(self.request.path)
