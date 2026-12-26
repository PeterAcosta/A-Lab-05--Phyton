"""Integration tests for the test user generator."""

from django.conf import settings
from django.contrib.auth import get_permission_codename, get_user_model
from django.contrib.auth.models import Permission
from django.shortcuts import resolve_url
from django.test import Client, TestCase, override_settings
from django.urls import reverse

User = get_user_model()


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class GeneratorViewTests(TestCase):
    """Exercise the generator through Django's request and form handling."""

    @classmethod
    def setUpTestData(cls):
        cls.url = reverse('faker:generate')
        cls.operator = User.objects.create_user(username='operator', email='operator@example.org')
        options = User._meta
        cls.operator.user_permissions.add(Permission.objects.get_by_natural_key(
            get_permission_codename('add', options), options.app_label, options.model_name,
        ))

    def test_anonymous_requests_redirect_to_sign_in_and_return_to_faker(self):
        login_url = getattr(settings, 'FAKER_LOGIN_URL', settings.LOGIN_URL)
        expected = f'{resolve_url(login_url)}?next={self.url}'
        self.assertRedirects(self.client.get(self.url), expected, fetch_redirect_response=False)
        response = self.client.post(self.url, {'count': 1, 'locale': 'en_US'})
        self.assertRedirects(response, expected, fetch_redirect_response=False)
        self.assertEqual(User.objects.count(), 1)

    def test_member_can_preview_all_locales_without_add_permission(self):
        member = User.objects.create_user(username='member', email='member@example.org')
        self.client.force_login(member)
        response = self.client.get(self.url, {'count': 10, 'locale': 'es_AR'})
        self.assertContains(response, 'Sample profiles')
        self.assertNotContains(response, 'data-generate')
        fields = response.context['form'].fields
        self.assertEqual([int(key) for key, _ in fields['count'].choices], list(range(1, 11)))
        self.assertEqual({key for key, _ in fields['locale'].choices}, {'es_AR', 'pt_BR', 'en_US', 'fr_FR', 'de_DE'})
        self.assertEqual(User.objects.count(), 2)

    def test_generation_requires_add_permission_even_for_staff(self):
        data = {'count': 1, 'locale': 'en_US'}
        staff = User.objects.create_user(username='staff', email='staff@example.org', is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.post(self.url, data).status_code, 403)
        self.assertEqual(User.objects.count(), 2)

    def test_generation_requires_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.operator)
        self.assertContains(client.get(self.url), 'csrfmiddlewaretoken')
        response = client.post(self.url, {'count': 1, 'locale': 'de_DE'})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(User.objects.count(), 1)

    def test_invalid_submissions_leave_accounts_unchanged(self):
        self.client.force_login(self.operator)
        cases = [('count', 0), ('count', 11), ('count', '2.5'), ('count', ''), ('locale', 'es_ES'), ('locale', '')]
        for field, value in cases:
            with self.subTest(field=field, value=value):
                data = {'count': 2, 'locale': 'pt_BR', field: value}
                response = self.client.post(self.url, data)
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context['form'].has_error(field))
                self.assertEqual(User.objects.count(), 1)

    def test_limit_applies_per_submission_and_refresh_does_not_repeat_it(self):
        self.client.force_login(self.operator)
        for count, locale in [(10, 'es_AR'), (1, 'fr_FR')]:
            with self.subTest(count=count, locale=locale):
                existing = list(User.objects.values_list('pk', flat=True))
                response = self.client.post(self.url, {'count': count, 'locale': locale}, follow=True)
                self.assertRedirects(response, self.url)
                created = User.objects.exclude(pk__in=existing)
                self.assertEqual(created.count(), count)
                for account in created:
                    self.assertContains(response, account.username)
                self.assertEqual(self.client.get(self.url).status_code, 200)
                self.assertEqual(User.objects.count(), len(existing) + count)
