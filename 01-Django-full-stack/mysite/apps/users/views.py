
"""
Views for the users application.
"""

from django.views.generic import DetailView, ListView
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
