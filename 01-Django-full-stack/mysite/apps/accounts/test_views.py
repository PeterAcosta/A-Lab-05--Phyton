"""Integration tests for registration, sign-in, sign-out and directory access."""

from secrets import token_urlsafe
from unittest import skipUnless

from django.apps import apps
from django.contrib.auth import SESSION_KEY, get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils.html import escape


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class SignUpTests(TestCase):
    """Check public registration separately from the privileged user creation form."""

    @classmethod
    def setUpTestData(cls):
        cls.signup = reverse('accounts:signup')
        cls.directory = reverse('users:user_list')
        password = token_urlsafe(24)
        cls.data = {
            'username': 'alex', 'email': 'alex@example.org', 'first_name': 'Alex', 'last_name': 'Diaz',
            'password1': password, 'password2': password,
        }

    def test_guests_can_reach_signup_from_home_and_login(self):
        for source in (reverse('home'), reverse('accounts:login')):
            self.assertContains(self.client.get(source), f'href="{self.signup}"')
        page = self.client.get(self.signup)
        for name in (*self.data, 'csrfmiddlewaretoken'):
            self.assertContains(page, f'name="{name}"')
        for name in ('role', 'is_staff', 'is_superuser', 'user_permissions', 'groups'):
            self.assertNotContains(page, f'name="{name}"')

    def test_signup_highlights_home_unless_a_section_was_requested(self):
        sections = [self.directory]
        if apps.is_installed('apps.faker'):
            sections.append(reverse('faker:generate'))
        for section in sections:
            with self.subTest(section=section):
                page = self.client.get(self.signup, {'next': section})
                self.assertContains(page, f'href="{section}" aria-current="page"')
        for page in (self.client.get(self.signup), self.client.post(self.signup, {})):
            self.assertContains(page, 'aria-current="page"', count=1)
            self.assertContains(page, f'href="{reverse("home")}" aria-current="page"')

    def test_signup_signs_in_an_active_member_without_privileges(self):
        data = {**self.data, 'role': 'admin', 'is_staff': True, 'is_superuser': True, 'is_active': False}
        response = self.client.post(self.signup, data)
        self.assertRedirects(response, self.directory)
        account = get_user_model().objects.get()
        self.assertEqual(self.client.session[SESSION_KEY], str(account.pk))
        self.assertTrue(account.check_password(self.data['password1']))
        for field in ('username', 'email', 'first_name', 'last_name'):
            self.assertEqual(getattr(account, field), self.data[field])
        self.assertTrue(account.is_active)
        self.assertFalse(account.is_staff)
        self.assertFalse(account.is_superuser)
        self.assertFalse(account.get_all_permissions())
        self.assertEqual(self.client.get(reverse('users:user_create')).status_code, 403)

    def test_invalid_registration_preserves_existing_accounts(self):
        existing = get_user_model().objects.create_user(username='existing')
        for field, value in [('username', 'Existing'), ('email', 'invalid'), ('email', ''), ('password2', token_urlsafe(24))]:
            with self.subTest(field=field, value=value):
                response = self.client.post(self.signup, {**self.data, field: value})
                self.assertTrue(response.context['form'].has_error(field))
                self.assertNotContains(response, self.data['password1'])
        short = token_urlsafe(3)
        response = self.client.post(self.signup, {**self.data, 'password1': short, 'password2': short})
        self.assertTrue(response.context['form'].has_error('password2', 'password_too_short'))
        self.assertEqual(get_user_model().objects.get().username, existing.username)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_signup_requires_csrf_and_a_signed_out_visitor(self):
        self.assertEqual(Client(enforce_csrf_checks=True).post(self.signup, self.data).status_code, 403)
        existing = get_user_model().objects.create_user(username='existing')
        self.client.force_login(existing)
        self.assertNotContains(self.client.get(reverse('home')), self.signup)
        self.assertRedirects(self.client.get(self.signup), self.directory)
        self.assertRedirects(self.client.post(self.signup, self.data), self.directory)
        self.assertEqual(get_user_model().objects.get(), existing)
        self.assertEqual(self.client.session[SESSION_KEY], str(existing.pk))

    def test_signup_preserves_the_requested_page_and_ignores_external_urls(self):
        destination = self.directory + '?role=member&sort=id_desc'
        login = self.client.get(destination, follow=True)
        signup = reverse('accounts:signup', query={'next': destination})
        self.assertContains(login, f'href="{signup}"')
        self.assertContains(self.client.get(signup), f'value="{escape(destination)}"')
        self.assertRedirects(self.client.post(self.signup, {**self.data, 'next': destination}), destination)
        other = {**self.data, 'username': 'sam', 'email': 'sam@example.org', 'next': 'https://example.org/'}
        self.assertRedirects(Client().post(self.signup, other), self.directory)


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
        home = reverse('home')
        landing = self.client.get(home)
        self.assertContains(landing, f'href="{self.login}"')
        self.assertContains(landing, f'href="{home}" aria-current="page"')
        response = self.client.get(self.login)
        self.assertContains(response, f'href="{home}"')
        self.assertContains(response, f'href="{self.directory}" aria-current="page"')
        self.assertContains(response, 'id="theme"', count=1)
        self.assertContains(response, 'class="session-divider"', count=1)
        self.assertContains(response, 'href="#id_username"', count=1)
        for name in ('username', 'password', 'csrfmiddlewaretoken'):
            self.assertContains(response, f'name="{name}"')

    @skipUnless(apps.is_installed('apps.faker'), 'Faker is only available in development.')
    def test_sign_in_navigation_highlights_the_requested_section(self):
        generator = reverse('faker:generate')
        profile = reverse('users:user_detail', args=[self.member.pk])
        for path, active in [(self.directory, self.directory), (profile, self.directory), (generator, generator)]:
            with self.subTest(path=path):
                response = self.client.get(path, follow=True)
                self.assertContains(response, f'href="{self.directory}"')
                self.assertContains(response, f'href="{generator}"')
                self.assertContains(response, 'aria-current="page"', count=1)
                self.assertContains(response, f'href="{active}" aria-current="page"')
                self.assertContains(response, 'aria-label="Sign in"', count=1)
                self.assertContains(response, f'name="next" value="{path}"')
        response = self.client.post(self.login, {'next': generator})
        self.assertContains(response, f'href="{generator}" aria-current="page"')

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
        self.assertContains(response, f'href="{self.directory}" aria-current="page"')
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
