"""User directory and profile management views."""

import re
from datetime import timedelta
from functools import cached_property
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import logout, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Q, Value
from django.db.models.functions import Coalesce, Concat, Lower, NullIf, Trim
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.debug import sensitive_post_parameters
from django.views.generic import CreateView, DeleteView, DetailView, ListView, TemplateView, UpdateView

from .forms import ACCOUNT_STATUSES, PROFILE_FIELDS, CustomUserChangeForm, CustomUserCreationForm
from .models import User
from .permissions import can_change_status, can_edit_user

ROLE_FILTERS = {
    'admin': Q(is_superuser=True),
    'staff': Q(is_staff=True, is_superuser=False),
    'member': Q(is_staff=False, is_superuser=False),
}


class HomeView(TemplateView):
    """Show the public landing page with counts for each directory role."""

    template_name = 'home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        counts = User.objects.aggregate(
            **{f'{role}_count': Count('pk', filter=condition) for role, condition in ROLE_FILTERS.items()}
        )
        return {**context, **counts}


class DirectoryNavigationMixin:
    """Carry only directory options between local profile pages."""

    @cached_property
    def directory_query(self):
        """After a change the previous result page may no longer exist."""
        keys = ['q', 'status', 'role', 'sort']
        if self.request.method == 'GET':
            keys.append('page')
        params = {key: self.request.GET[key] for key in keys if self.request.GET.get(key)}
        return f'?{urlencode(params)}' if params else ''


class UserListView(LoginRequiredMixin, DirectoryNavigationMixin, ListView):
    """Display the filtered directory alongside counts for all accounts."""

    model = User
    context_object_name = 'users'
    paginate_by = 10

    statuses = ACCOUNT_STATUSES
    roles = ROLE_FILTERS
    sort_options = {
        'id_asc': ('pk',),
        'id_desc': ('-pk',),
        'username': (Lower('username'), 'pk'),
        'name': (Lower(Coalesce(NullIf('full_name', Value('')), 'username')), 'username'),
        'newest': ('-date_joined', '-pk'),
        'oldest': ('date_joined', 'pk'),
    }

    @cached_property
    def filters(self):
        """Keep query parameters and selected controls in sync."""
        params = self.request.GET
        status = params.get('status')
        role = params.get('role')
        sort = params.get('sort')
        return {
            'q': params.get('q', '').strip(),
            'status': status if status in self.statuses else '',
            'role': role if role in self.roles else '',
            'sort': sort if sort in self.sort_options else 'id_asc',
        }

    def get_queryset(self):
        users = super().get_queryset().alias(
            full_name=Trim(Concat('first_name', Value(' '), 'last_name')),
        )
        query = self.filters['q']
        if query:
            # SQLite LIKE only folds ASCII. Django's regex lookup handles
            # Unicode case pairs, and escaping keeps the search literal.
            if query.isascii():
                users = users.filter(
                    Q(username__icontains=query) | Q(email__icontains=query) | Q(full_name__icontains=query)
                )
            else:
                term = re.escape(query)
                users = users.filter(
                    Q(username__iregex=term) | Q(email__iregex=term) | Q(full_name__iregex=term)
                )
        if self.filters['status']:
            users = users.filter(is_active=self.statuses[self.filters['status']])
        if self.filters['role']:
            users = users.filter(self.roles[self.filters['role']])
        return users.order_by(*self.sort_options[self.filters['sort']])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        counts = User.objects.aggregate(
            total_count=Count('pk'),
            active_count=Count('pk', filter=Q(is_active=True)),
            inactive_count=Count('pk', filter=Q(is_active=False)),
            new_count=Count('pk', filter=Q(date_joined__gte=timezone.now() - timedelta(days=30))),
        )
        return {**context, **self.filters, **counts}


class UserDetailView(LoginRequiredMixin, DirectoryNavigationMixin, DetailView):
    """Display the details of a user."""
    model = User
    context_object_name = 'target_user'


class UserCreateView(LoginRequiredMixin, PermissionRequiredMixin, SuccessMessageMixin, CreateView):
    """Create a new user."""
    permission_required = 'users.add_user'
    model = User
    form_class = CustomUserCreationForm
    success_url = reverse_lazy('users:user_list')
    success_message = 'User %(username)s created.'


@method_decorator(sensitive_post_parameters(), name='dispatch')
class UserUpdateView(LoginRequiredMixin, DirectoryNavigationMixin, UpdateView):
    """Handle profile edits and personal password changes independently."""
    model = User
    object: User
    form_class = CustomUserChangeForm
    context_object_name = 'target_user'

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        # Check current roles and save the changes under the same row lock.
        self.queryset = User.objects.select_for_update()
        if {'old_password', 'new_password1', 'new_password2'} & request.POST.keys():
            self.object = self.get_object()
            return self.change_password()
        return super().post(request, *args, **kwargs)

    def change_password(self):
        """Only the account owner can submit the password form."""
        if self.object.pk != self.request.user.pk or not self.object.is_active:
            raise PermissionDenied
        password_form = PasswordChangeForm(self.object, self.request.POST)
        if not password_form.is_valid():
            # Never bind password data to the profile form.
            profile_form = self.form_class(instance=self.object, operator=self.request.user)
            context = self.get_context_data(form=profile_form, password_form=password_form)
            return self.render_to_response(context)
        account = password_form.save()
        update_session_auth_hash(self.request, account)
        messages.success(self.request, 'Your password has been changed.')
        return redirect(self.get_success_url())

    def get_context_data(self, **kwargs):
        if self.object.pk == self.request.user.pk and 'password_form' not in kwargs:
            password_form = PasswordChangeForm(self.object)
            password_form.fields['old_password'].widget.attrs.pop('autofocus', None)
            kwargs['password_form'] = password_form
        return super().get_context_data(**kwargs)

    def get_form_kwargs(self):
        data = self.request.POST
        status_only = 'status' in data and not data.keys() & PROFILE_FIELDS
        check_permission = can_change_status if status_only else can_edit_user
        if not check_permission(self.request.user, self.object):
            raise PermissionDenied
        return {**super().get_form_kwargs(), 'operator': self.request.user}

    def form_valid(self, form):
        account = form.save()
        if account.pk == self.request.user.pk and not account.is_active:
            logout(self.request)
            return redirect('home')
        messages.success(self.request, f'User {account.username} updated.')
        return redirect(self.get_success_url())

    def get_success_url(self):
        return reverse('users:user_detail', args=[self.object.pk]) + self.directory_query


class UserDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DirectoryNavigationMixin, SuccessMessageMixin, DeleteView):
    """Delete an existing user."""
    permission_required = 'users.delete_user'
    model = User
    context_object_name = 'target_user'
    success_message = 'User deleted.'

    def get_success_url(self):
        return reverse('users:user_list') + self.directory_query
