
"""
Views for the users application.

This module defines the class-based views used to manage users,
including listing, displaying details, creating, and updating users.
"""

from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, UpdateView, DeleteView

from .forms import CustomUserChangeForm, CustomUserCreationForm
from .models import User


class UserListView(ListView):
    """Display a list of users."""
    model = User
    template_name = 'users/user_list.html'
    context_object_name = 'users'
    ordering = ['username']
    paginate_by = 10


class UserDetailView(DetailView):
    """Display the details of a user."""
    model = User
    template_name = 'users/user_detail.html'
    context_object_name = 'user'


class UserCreateView(CreateView):
    """Create a new user."""
    model = User
    form_class = CustomUserCreationForm
    template_name = 'users/user_form.html'
    success_url = reverse_lazy('users:user_list')


class UserUpdateView(UpdateView):
    """Update an existing user."""
    model = User
    form_class = CustomUserChangeForm
    template_name = 'users/user_form.html'

    def get_success_url(self):
        """Redirect to the updated user's detail page."""
        return reverse(
            'users:user_detail',
            kwargs={'pk': self.object.pk},
        )


class UserDeleteView(DeleteView):  # pylint: disable=too-many-ancestors
    """Delete an existing user."""

    model = User
    template_name = 'users/user_confirm_delete.html'
    success_url = reverse_lazy('users:user_list')
    context_object_name = 'user'
