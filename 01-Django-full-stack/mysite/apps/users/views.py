"""User directory and profile management views."""

import re
from datetime import timedelta
from functools import cached_property
from urllib.parse import urlencode

from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Count, Q, Value
from django.db.models.functions import Coalesce, Concat, Lower, NullIf, Trim
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import CustomUserChangeForm, CustomUserCreationForm
from .models import User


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


class UserListView(DirectoryNavigationMixin, ListView):
    """Display the filtered directory alongside counts for all accounts."""

    model = User
    template_name = 'users/user_list.html'
    context_object_name = 'users'
    paginate_by = 10

    statuses = {'active': True, 'inactive': False}
    roles = {
        'admin': Q(is_superuser=True),
        'staff': Q(is_staff=True, is_superuser=False),
        'member': Q(is_staff=False, is_superuser=False),
    }
    sort_options = {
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
            'sort': sort if sort in self.sort_options else 'username',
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


class UserDetailView(DirectoryNavigationMixin, DetailView):
    """Display the details of a user."""
    model = User
    template_name = 'users/user_detail.html'
    context_object_name = 'target_user'


class UserCreateView(SuccessMessageMixin, CreateView):
    """Create a new user."""
    model = User
    form_class = CustomUserCreationForm
    template_name = 'users/user_form.html'
    success_url = reverse_lazy('users:user_list')
    success_message = 'Usuario %(username)s creado correctamente.'


class UserUpdateView(DirectoryNavigationMixin, SuccessMessageMixin, UpdateView):
    """Update an existing user."""
    model = User
    form_class = CustomUserChangeForm
    template_name = 'users/user_form.html'
    context_object_name = 'target_user'
    success_message = 'Usuario %(username)s actualizado correctamente.'

    def get_success_url(self):
        """Redirect to the updated user's detail page."""
        return reverse('users:user_detail', args=[self.object.pk]) + self.directory_query


class UserDeleteView(DirectoryNavigationMixin, SuccessMessageMixin, DeleteView):
    """Delete an existing user."""
    model = User
    template_name = 'users/user_confirm_delete.html'
    context_object_name = 'target_user'
    success_message = 'Usuario eliminado correctamente.'

    def get_success_url(self):
        return reverse('users:user_list') + self.directory_query
