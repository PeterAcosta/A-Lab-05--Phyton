"""Integration tests for changing a password from the directory."""

from secrets import token_urlsafe

from django.contrib.auth import SESSION_KEY
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import User


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class UserPasswordTests(TestCase):
    """Keep password changes separate from profile and access permissions."""

    @classmethod
    def setUpTestData(cls):
        current = token_urlsafe(24)
        new = token_urlsafe(24)
        cls.data = {'old_password': current, 'new_password1': new, 'new_password2': new}
        cls.member = User.objects.create_user(username='member', email='member@example.org', password=current)
        cls.staff = User.objects.create_user(username='staff', password=current, is_staff=True)
        cls.admin = User.objects.create_superuser(username='admin', password=current)
        cls.edit_member = reverse('users:user_update', args=[cls.member.pk])

    def test_each_role_can_change_own_password_and_stay_signed_in(self):
        for account in (self.member, self.staff, self.admin):
            with self.subTest(account=account):
                self.client.force_login(account)
                edit = reverse('users:user_update', args=[account.pk])
                page = self.client.get(edit)
                for field in self.data:
                    self.assertContains(page, f'name="{field}"')

                profile = User.objects.filter(pk=account.pk).values('username', 'email', 'is_active', 'is_staff', 'is_superuser')
                before = profile.get()
                response = self.client.post(edit, self.data)
                self.assertRedirects(response, reverse('users:user_detail', args=[account.pk]))
                self.assertEqual(self.client.session[SESSION_KEY], str(account.pk))
                self.assertEqual(profile.get(), before)
                account.refresh_from_db()
                self.assertTrue(account.check_password(self.data['new_password1']))
                self.assertFalse(account.check_password(self.data['old_password']))

    def test_even_an_admin_cannot_change_another_users_password(self):
        self.client.force_login(self.admin)
        page = self.client.get(self.edit_member)
        self.assertNotContains(page, 'name="old_password"')
        self.assertEqual(self.client.post(self.edit_member, self.data).status_code, 403)
        for account in (self.member, self.admin):
            account.refresh_from_db()
            self.assertTrue(account.check_password(self.data['old_password']))

    def test_password_submission_does_not_apply_profile_or_role_changes(self):
        self.client.force_login(self.member)
        data = {**self.data, 'username': 'renamed', 'role': 'admin', 'status': 'inactive'}
        response = self.client.post(self.edit_member, data)
        self.assertRedirects(response, reverse('users:user_detail', args=[self.member.pk]))
        self.member.refresh_from_db()
        self.assertEqual(self.member.username, 'member')
        self.assertTrue(self.member.is_active)
        self.assertFalse(self.member.is_superuser)
        self.assertFalse(self.member.is_staff)
        self.assertTrue(self.member.check_password(self.data['new_password1']))

    def test_admin_can_reach_password_settings_without_submitting_profile_fields(self):
        self.client.force_login(self.admin)
        url = reverse('users:user_update', args=[self.admin.pk])
        self.assertContains(self.client.get(url), 'href="#change-password"')
        response = self.client.post(url, {**self.data, 'old_password': token_urlsafe(24)})
        self.assertFalse(response.context['form'].is_bound)
        self.assertTrue(response.context['password_form'].has_error('old_password', 'password_incorrect'))
        self.assertNotContains(response, self.data['new_password1'])

    def test_invalid_passwords_preserve_the_current_password(self):
        self.client.force_login(self.member)
        short = token_urlsafe(3)
        for changes, field, code in (
            ({'old_password': token_urlsafe(24)}, 'old_password', 'password_incorrect'),
            ({'new_password2': token_urlsafe(24)}, 'new_password2', 'password_mismatch'),
            ({'new_password1': short, 'new_password2': short}, 'new_password2', 'password_too_short'),
        ):
            with self.subTest(code=code):
                response = self.client.post(self.edit_member, {**self.data, **changes})
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context['password_form'].has_error(field, code))
                self.member.refresh_from_db()
                self.assertTrue(self.member.check_password(self.data['old_password']))

    def test_password_change_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.member)
        self.assertEqual(client.post(self.edit_member, self.data).status_code, 403)
        self.member.refresh_from_db()
        self.assertTrue(self.member.check_password(self.data['old_password']))
