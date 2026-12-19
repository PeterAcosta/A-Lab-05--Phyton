"""Tests for profile generation and persistence."""

from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import identify_hasher
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.utils import timezone
from faker import Faker

from . import services
from .services import generate_users, sample_profiles


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class GenerationTests(TestCase):
    """Check the service independently of the HTTP interface."""

    def test_samples_use_the_requested_provider_without_saving(self):
        for locale in ('es_AR', 'pt_BR', 'en_US', 'fr_FR', 'de_DE'):
            with self.subTest(locale=locale), patch.object(services, 'Faker', wraps=Faker) as factory:
                with self.assertNumQueries(0):
                    profiles = sample_profiles(locale)
                factory.assert_called_once_with(locale)
                self.assertEqual(len(profiles), 3)
                for profile in profiles:
                    self.assertEqual(set(profile), {'first_name', 'last_name', 'username', 'email'})
                    self.assertTrue(all(profile.values()))

    def test_rejects_invalid_parameters_before_writing(self):
        for count in (0, -1, 11, True, 1.5, '2', None):
            with self.subTest(count=count), self.assertRaises(ValueError):
                generate_users(count, 'es_AR')
        with self.assertRaises(ValueError):
            generate_users(1, 'es_ES')
        with self.assertRaises(ValueError):
            sample_profiles('en_GB')
        self.assertFalse(get_user_model().objects.exists())

    def test_complete_accounts_for_multiple_batches(self):
        start = timezone.now() - timedelta(days=30)
        users = generate_users(10, 'fr_FR') + generate_users(1, 'pt_BR')
        self.assertEqual(len(users), 11)
        self.assertEqual(get_user_model().objects.count(), 11)
        self.assertEqual(len({user.username for user in users}), 11)
        self.assertEqual(len({user.email for user in users}), 11)
        for user in users:
            user.refresh_from_db()
            self.assertTrue(user.first_name and user.last_name)
            self.assertTrue(user.username.isascii())
            self.assertEqual(user.email, f'{user.username}@example.com')
            self.assertTrue(user.is_active)
            self.assertFalse(user.is_staff or user.is_superuser)
            self.assertTrue(user.has_usable_password())
            self.assertTrue(identify_hasher(user.password))
            self.assertLessEqual(start, user.date_joined)
            self.assertLessEqual(user.date_joined, user.last_login)
            self.assertLessEqual(user.last_login, timezone.now())

    def test_repeated_collisions_leave_existing_users_intact(self):
        profile = sample_profiles('de_DE')[0]
        existing = get_user_model().objects.create_user(
            username='existing', email=profile['email'].upper(),
        )
        with patch.object(services, '_profile', return_value=profile):
            with self.assertRaises(ValidationError):
                generate_users(1, 'de_DE')
        self.assertEqual(get_user_model().objects.get(), existing)

    def test_failed_save_rolls_back_the_batch(self):
        model = get_user_model()
        save = model.save

        def fail_on_second_save(user):
            if model.objects.exists():
                raise ValidationError('Save failed')
            save(user)

        with patch.object(model, 'save', fail_on_second_save), self.assertRaises(ValidationError):
            generate_users(2, 'en_US')
        self.assertFalse(model.objects.exists())
