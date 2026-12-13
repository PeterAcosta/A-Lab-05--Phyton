
"""
Tests for the users application.

RUN: `python manage.py test apps.users`



five tests:

Test: test_valid_data_creates_user
Behavior: Successful user creation.

Test: test_passwords_must_match
Behavior: Password validation.

Test: test_username_must_be_unique
Behavior: Prevent duplicate usernames.

Test: test_valid_data_updates_user
Behavior: User modification.

Test: test_password_remains_unchanged
Behavior: Preserve the password when updating other user data.

"""

from django.test import TestCase
from .forms import CustomUserChangeForm, CustomUserCreationForm
from .models import User


class UserCreationFormTests(TestCase):
    """Tests for the CustomUserCreationForm."""

    def test_valid_data_creates_user(self):
        """Test that valid data creates a new user."""
        data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'first_name': 'Test',
            'last_name': 'User',
            'password1': 'Strong-Test-Pass-2026!',
            'password2': 'Strong-Test-Pass-2026!',
        }
        form = CustomUserCreationForm(data=data)
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        self.assertEqual(user.username, 'testuser')
        self.assertEqual(user.email, 'test@example.com')
        self.assertTrue(
            user.check_password('Strong-Test-Pass-2026!')
        )

    def test_passwords_must_match(self):
        """Test that passwords must match."""
        data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'password1': 'Strong-Test-Pass-2026!',
            'password2': 'Different-Test-Pass-2026!',
        }
        form = CustomUserCreationForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('password2', form.errors)

    def test_username_must_be_unique(self):
        """Test that duplicate usernames are rejected."""
        User.objects.create_user(
            username='existinguser',
            password='Existing-Test-Pass-2026!',
        )
        data = {
            'username': 'existinguser',
            'email': 'another@example.com',
            'password1': 'Strong-Test-Pass-2026!',
            'password2': 'Strong-Test-Pass-2026!',
        }
        form = CustomUserCreationForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('username', form.errors)


class UserChangeFormTests(TestCase):
    """Tests for the CustomUserChangeForm."""

    def setUp(self):
        """Create a user for the tests."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='Strong-Test-Pass-2026!',
        )

    def test_valid_data_updates_user(self):
        """Test that valid data updates an existing user."""
        data = {
            'username': 'testuser',
            'email': 'updated@example.com',
            'first_name': 'Updated',
            'last_name': 'User',
        }
        form = CustomUserChangeForm(
            data=data,
            instance=self.user,
        )
        self.assertTrue(form.is_valid(), form.errors)
        updated_user = form.save()
        self.assertEqual(
            updated_user.email,
            'updated@example.com',
        )
        self.assertEqual(updated_user.first_name, 'Updated')
        self.assertEqual(updated_user.last_name, 'User')

    def test_password_remains_unchanged(self):
        """Test that updating a user does not change the password."""
        original_password = self.user.password
        data = {
            'username': 'testuser',
            'email': 'updated@example.com',
            'first_name': 'Updated',
            'last_name': 'User',
        }
        form = CustomUserChangeForm(
            data=data,
            instance=self.user,
        )
        self.assertTrue(form.is_valid(), form.errors)
        updated_user = form.save()
        self.assertEqual(
            updated_user.password,
            original_password,
        )
