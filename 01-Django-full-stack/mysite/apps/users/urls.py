
"""
URL configuration for the users application.

This module defines the URL patterns that map requests to the
corresponding views for listing, displaying details, creating,
and updating users.
"""

from django.urls import path
from . import views


app_name = 'users'      # pylint: disable=C0103
urlpatterns = [
    path('', views.UserListView.as_view(), name='user_list'),
    path('create/', views.UserCreateView.as_view(), name='user_create'),
    path('<int:pk>/', views.UserDetailView.as_view(), name='user_detail'),
    path('<int:pk>/update/', views.UserUpdateView.as_view(), name='user_update'),
]
