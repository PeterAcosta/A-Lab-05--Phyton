
"""
URL configuration for the users application.
"""

from django.urls import path
from . import views


app_name = 'users'      # pylint: disable=C0103
urlpatterns = [
    path('', views.UserListView.as_view(), name='user_list'),
    path('<int:pk>/', views.UserDetailView.as_view(), name='user_detail'),
]
