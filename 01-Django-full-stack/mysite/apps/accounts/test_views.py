"""Integration tests for sign-in, sign-out and directory access."""

from secrets import token_urlsafe

from django.contrib.auth import SESSION_KEY, get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils.html import escape


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class AccountViewTests(TestCase):
    """Exercise the authentication flow with ordinary user accounts."""

    @classmethod
    def setUpTestData(cls):
        cls.credentials = {'username': 'alex', 'password': token_urlsafe(24)}
        cls.member = get_user_model().objects.create_user(**cls.credentials)
        cls.login = reverse('accounts:login')
        cls.logout = reverse('accounts:logout')
        cls.directory = reverse('users:user_list')

    def test_public_home_and_login_form(self):
        self.assertContains(self.client.get(reverse('home')), f'href="{self.login}"')
        response = self.client.get(self.login)
        for name in ('username', 'password', 'csrfmiddlewaretoken'):
            self.assertContains(response, f'name="{name}"')

    def test_anonymous_directory_requests_require_login(self):
        paths = [
            self.directory,
            reverse('users:user_create'),
            reverse('users:user_detail', args=[self.member.pk]),
            reverse('users:user_update', args=[self.member.pk]),
            reverse('users:user_delete', args=[self.member.pk]),
        ]
        for path in paths:
            with self.subTest(path=path):
                expected = reverse('accounts:login', query={'next': path})
                self.assertRedirects(self.client.get(path), expected, fetch_redirect_response=False)
                self.assertRedirects(self.client.post(path), expected, fetch_redirect_response=False)

    def test_member_can_sign_in_and_reopen_the_directory(self):
        response = self.client.post(self.login, self.credentials)
        self.assertRedirects(response, self.directory)
        self.assertEqual(self.client.session[SESSION_KEY], str(self.member.pk))
        self.assertRedirects(self.client.get(self.login), self.directory)

    def test_sign_in_preserves_directory_filters(self):
        destination = self.directory + '?role=member&sort=id_desc'
        response = self.client.get(destination, follow=True)
        self.assertContains(response, f'value="{escape(destination)}"')
        response = self.client.post(self.login, {**self.credentials, 'next': destination})
        self.assertRedirects(response, destination)

    def test_sign_in_ignores_external_destinations(self):
        response = self.client.post(self.login, {**self.credentials, 'next': 'https://example.org/'})
        self.assertRedirects(response, self.directory)

    def test_sign_in_does_not_redirect_back_to_a_session_endpoint(self):
        self.client.force_login(self.member)
        for destination in (self.login, self.logout):
            with self.subTest(destination=destination):
                response = self.client.get(self.login, {'next': destination})
                self.assertRedirects(response, self.directory)

    def test_invalid_credentials_and_inactive_accounts_are_rejected(self):
        wrong_password = {**self.credentials, 'password': token_urlsafe(24)}
        for active, data in [(True, wrong_password), (False, self.credentials)]:
            with self.subTest(active=active):
                self.member.is_active = active
                self.member.save(update_fields=['is_active'])
                response = self.client.post(self.login, data)
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context['form'].non_field_errors())
                self.assertNotContains(response, data['password'])
                self.assertNotIn(SESSION_KEY, self.client.session)

    def test_login_and_logout_require_csrf_tokens(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post(self.login, self.credentials).status_code, 403)
        client.force_login(self.member)
        self.assertEqual(client.post(self.logout).status_code, 403)
        self.assertIn(SESSION_KEY, client.session)

    def test_only_post_signs_out_and_revokes_directory_access(self):
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(self.logout).status_code, 405)
        self.assertContains(self.client.get(self.directory), f'action="{self.logout}"')
        self.assertRedirects(self.client.post(self.logout), reverse('home'))
        self.assertNotIn(SESSION_KEY, self.client.session)
        expected = reverse('accounts:login', query={'next': self.directory})
        self.assertRedirects(self.client.get(self.directory), expected)
