"""
URL configuration for the users application.

This module defines the URL patterns that map requests to the
corresponding views for listing, displaying details, creating,
updating users, and deleting users.
"""

from django.urls import path

from .views import (
    UserCreateView,
    UserDeleteView,
    UserDetailView,
    UserListView,
    UserStatusView,
    UserUpdateView,
)


app_name = 'users'  # pylint: disable=C0103

urlpatterns = [
    path('', UserListView.as_view(), name='user_list'),
    path('create/', UserCreateView.as_view(), name='user_create'),
    path('<int:pk>/', UserDetailView.as_view(), name='user_detail'),
    path('<int:pk>/status/', UserStatusView.as_view(), name='user_status'),
    path('<int:pk>/update/', UserUpdateView.as_view(), name='user_update'),
    path('<int:pk>/delete/', UserDeleteView.as_view(), name='user_delete'),
]
