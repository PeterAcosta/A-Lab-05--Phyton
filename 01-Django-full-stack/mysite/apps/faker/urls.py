"""Routes for generating test users."""

from django.urls import path

from .views import GenerateUsersView

app_name = 'faker'

urlpatterns = [
    path('', GenerateUsersView.as_view(), name='generate'),
]
