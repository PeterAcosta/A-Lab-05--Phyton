"""Integration tests for account status changes in the user directory."""

from django.contrib.auth import SESSION_KEY
from django.contrib.auth.models import Permission
from django.test import Client, TestCase
from django.urls import reverse

from .models import User


class UserStatusTests(TestCase):
    """Check the same role boundaries in the interface and on the server."""

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(username='admin')
        cls.other_admin = User.objects.create_user(username='other-admin', is_superuser=True, is_staff=False)
        cls.staff = User.objects.create_user(username='staff', is_staff=True)
        cls.colleague = User.objects.create_user(username='colleague', is_staff=True)
        cls.member = User.objects.create_user(username='member', email='member@example.org')
        cls.other_member = User.objects.create_user(username='other-member')
        cls.directory = reverse('users:user_list')

    def test_directory_and_profile_show_read_only_status_for_every_role(self):
        self.other_member.is_active = False
        self.other_member.save(update_fields=['is_active'])
        for operator in (self.admin, self.staff, self.member):
            self.client.force_login(operator)
            directory = self.client.get(self.directory)
            for target, status in ((self.member, 'active'), (self.other_member, 'inactive')):
                with self.subTest(operator=operator, status=status):
                    profile = self.client.get(reverse('users:user_detail', args=[target.pk]))
                    badge = f'<span class="status {status}">{status.title()}</span>'
                    for page in (directory, profile):
                        self.assertContains(page, badge, html=True)
                        self.assertNotContains(page, 'popovertarget="status-')
                        self.assertNotContains(page, '/status/')
                        self.assertNotRegex(page.text, r'<input\b[^>]*\bname="status"')

    def test_retired_status_endpoint_cannot_change_accounts(self):
        self.client.force_login(self.admin)
        response = self.client.post(f'/users/{self.member.pk}/status/', {'status': 'inactive'})
        self.assertEqual(response.status_code, 404)
        self.member.refresh_from_db()
        self.assertTrue(self.member.is_active)

    def test_admin_can_edit_status_for_all_roles(self):
        self.client.force_login(self.admin)
        for target in (self.other_admin, self.staff, self.member):
            edit = reverse('users:user_update', args=[target.pk])
            profile = reverse('users:user_detail', args=[target.pk])
            for status in ('inactive', 'active'):
                with self.subTest(target=target, status=status):
                    data = {'username': target.username, 'email': f'{target.username}@example.org', 'status': status}
                    self.assertRedirects(self.client.post(edit, data), profile)
                    target.refresh_from_db()
                    self.assertEqual(target.is_active, status == 'active')

    def test_repeated_requests_set_only_the_requested_status(self):
        self.client.force_login(self.staff)
        account = User.objects.filter(pk=self.member.pk)
        expected = account.values().get()
        expected['is_active'] = False
        data = {'status': 'inactive', 'username': 'renamed', 'email': '', 'is_staff': True, 'is_superuser': True}
        edit = reverse('users:user_update', args=[self.member.pk])
        for _ in range(2):
            self.client.post(edit, data)
            self.assertEqual(account.values().get(), expected)

    def test_staff_cannot_reactivate_another_staff_account(self):
        self.colleague.is_active = False
        self.colleague.save(update_fields=['is_active'])
        self.client.force_login(self.staff)
        response = self.client.post(reverse('users:user_update', args=[self.colleague.pk]), {'status': 'active'})
        self.assertEqual(response.status_code, 403)
        self.colleague.refresh_from_db()
        self.assertFalse(self.colleague.is_active)

    def test_django_admin_respects_the_same_staff_boundary(self):
        permission = Permission.objects.get_by_natural_key('change_user', 'users', 'user')
        self.staff.user_permissions.add(permission)
        self.client.force_login(self.staff)
        for target in (self.admin, self.colleague, self.staff):
            url = reverse('admin:users_user_change', args=[target.pk])
            self.assertEqual(self.client.post(url, {'username': target.username}).status_code, 403)
            target.refresh_from_db()
            self.assertTrue(target.is_active)

        url = reverse('admin:users_user_change', args=[self.member.pk])
        form = self.client.get(url).context['adminform'].form
        self.assertIn('is_active', form.fields)
        self.assertNotIn('is_staff', form.fields)
        self.assertNotIn('is_superuser', form.fields)

    def test_last_active_admin_cannot_be_deactivated_from_edit_user(self):
        self.other_admin.is_active = False
        self.other_admin.save(update_fields=['is_active'])
        self.client.force_login(self.admin)
        url = reverse('users:user_update', args=[self.admin.pk])
        page = self.client.get(url)
        self.assertContains(page, 'last active administrator')
        self.assertNotContains(page, 'value="inactive"')
        data = {'username': self.admin.username, 'email': 'admin@example.org', 'status': 'inactive'}
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].has_error('status', 'last_active_admin'))
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)
        self.assertIn(SESSION_KEY, self.client.session)
        del data['status']
        self.assertRedirects(self.client.post(url, data), reverse('users:user_detail', args=[self.admin.pk]))
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.email, data['email'])
        self.assertTrue(self.admin.is_active)

    def test_django_admin_protects_the_last_account_with_admin_site_access(self):
        self.client.force_login(self.admin)
        url = reverse('admin:users_user_change', args=[self.admin.pk])
        form = self.client.get(url).context['adminform'].form
        self.assertNotIn('is_active', form.fields)
        self.assertIn('email', form.fields)
        # An unchecked checkbox is omitted in the native admin POST.
        data = {
            'username': self.admin.username,
            'email': 'updated@example.org',
            'date_joined_0': self.admin.date_joined.strftime('%Y-%m-%d'),
            'date_joined_1': self.admin.date_joined.strftime('%H:%M:%S'),
            '_save': 'Save',
        }
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.email, data['email'])
        self.assertTrue(self.admin.is_active)

    def test_an_open_form_cannot_disable_the_last_admin_after_another_is_deactivated(self):
        backup = User.objects.create_superuser(username='backup')
        self.client.force_login(self.admin)
        url = reverse('users:user_update', args=[self.admin.pk])
        self.assertContains(self.client.get(url), 'value="inactive"')
        backup.is_active = False
        backup.save(update_fields=['is_active'])
        data = {'username': self.admin.username, 'email': 'admin@example.org', 'status': 'inactive'}
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 200)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_admin_self_deactivation_ends_the_session(self):
        User.objects.create_superuser(username='backup')
        self.client.force_login(self.admin)
        url = reverse('users:user_update', args=[self.admin.pk])
        data = {'username': self.admin.username, 'email': 'admin@example.org', 'status': 'inactive'}
        self.assertRedirects(self.client.post(url, data), reverse('home'))
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.admin.refresh_from_db()
        self.assertFalse(self.admin.is_active)

    def test_account_disabled_during_a_session_can_no_longer_browse(self):
        member_client = Client()
        member_client.force_login(self.member)
        self.client.force_login(self.staff)
        self.client.post(reverse('users:user_update', args=[self.member.pk]), {'status': 'inactive'})
        login = reverse('accounts:login', query={'next': self.directory})
        self.assertRedirects(member_client.get(self.directory), login)

    def test_edit_returns_to_profile_and_preserves_filters_without_stale_page(self):
        self.client.force_login(self.staff)
        edit = reverse('users:user_update', args=[self.member.pk])
        profile = reverse('users:user_detail', args=[self.member.pk])
        query = '?status=active&role=member&sort=id_desc'
        response = self.client.post(edit + query + '&page=2', {'status': 'inactive'})
        self.assertRedirects(response, profile + query)

    def test_changes_require_login_csrf_and_a_valid_post(self):
        url = reverse('users:user_update', args=[self.member.pk])
        data = {'status': 'inactive'}
        login = reverse('accounts:login', query={'next': url})
        self.assertRedirects(self.client.post(url, data), login, fetch_redirect_response=False)
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.staff)
        self.assertEqual(client.post(url, data).status_code, 403)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(url, data).status_code, 200)
        for payload in ({}, {'status': 'unknown'}):
            self.assertTrue(self.client.post(url, payload).context['form'].has_error('status'))
        self.member.refresh_from_db()
        self.assertTrue(self.member.is_active)

    def test_admin_can_edit_status_and_profile_together(self):
        self.client.force_login(self.admin)
        self.assertNotContains(self.client.get(reverse('users:user_create')), 'name="status"')
        url = reverse('users:user_update', args=[self.staff.pk])
        page = self.client.get(url)
        self.assertContains(page, 'name="status"', count=2)
        self.assertEqual(page.context['form']['status'].value(), 'active')
        data = {'username': self.staff.username, 'email': 'staff@example.org', 'first_name': 'Eva', 'status': 'inactive'}
        self.assertRedirects(self.client.post(url, data), reverse('users:user_detail', args=[self.staff.pk]))
        self.staff.refresh_from_db()
        self.assertEqual(self.staff.first_name, 'Eva')
        self.assertFalse(self.staff.is_active)
        self.assertEqual(self.client.get(url).context['form']['status'].value(), 'inactive')

    def test_invalid_edit_saves_neither_status_nor_profile(self):
        self.client.force_login(self.admin)
        url = reverse('users:user_update', args=[self.member.pk])
        data = {'username': 'renamed', 'email': self.member.email, 'status': 'inactive'}
        for field, value in [('email', ''), ('status', 'invalid')]:
            with self.subTest(field=field):
                response = self.client.post(url, {**data, field: value})
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context['form'].has_error(field))
                self.member.refresh_from_db()
                self.assertEqual(self.member.username, 'member')
                self.assertTrue(self.member.is_active)

    def test_staff_can_edit_only_member_status_without_profile_permission(self):
        self.client.force_login(self.staff)
        url = reverse('users:user_update', args=[self.other_member.pk])
        profile = reverse('users:user_detail', args=[self.other_member.pk])
        for page in (self.directory, profile):
            self.assertContains(self.client.get(page), f'href="{url}"')
        self.assertEqual(list(self.client.get(url).context['form'].fields), ['status'])
        data = {'status': 'inactive', 'username': 'renamed', 'email': 'changed@example.org', 'is_superuser': True}
        self.assertRedirects(self.client.post(url, data), profile)
        self.other_member.refresh_from_db()
        self.assertFalse(self.other_member.is_active)
        self.assertEqual(self.other_member.username, 'other-member')
        self.assertEqual(self.other_member.email, '')
        self.assertFalse(self.other_member.is_superuser)
        self.assertRedirects(self.client.post(url, {'status': 'active'}), profile)
        self.other_member.refresh_from_db()
        self.assertTrue(self.other_member.is_active)

    def test_staff_cannot_open_or_submit_a_privileged_status_edit(self):
        self.client.force_login(self.staff)
        for target in (self.admin, self.colleague, self.staff):
            with self.subTest(target=target):
                url = reverse('users:user_update', args=[target.pk])
                page = self.client.get(url)
                if target == self.staff:
                    self.assertNotContains(page, 'name="status"')
                else:
                    self.assertEqual(page.status_code, 403)
                self.assertEqual(self.client.post(url, {'status': 'inactive'}).status_code, 403)
                target.refresh_from_db()
                self.assertTrue(target.is_active)

    def test_staff_cannot_use_a_form_opened_before_a_promotion(self):
        self.client.force_login(self.staff)
        url = reverse('users:user_update', args=[self.member.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.member.is_staff = True
        self.member.save(update_fields=['is_staff'])
        self.assertEqual(self.client.post(url, {'status': 'inactive'}).status_code, 403)
        self.member.refresh_from_db()
        self.assertTrue(self.member.is_active)

    def test_profile_edit_permission_does_not_grant_status_changes(self):
        permission = Permission.objects.get_by_natural_key('change_user', 'users', 'user')
        for operator, targets in (
            (self.staff, [self.staff, self.colleague, self.admin, self.other_admin]),
            (self.member, [self.member, self.other_member, self.staff, self.admin]),
        ):
            operator.user_permissions.add(permission)
            self.client.force_login(operator)
            for target in targets:
                with self.subTest(operator=operator, target=target):
                    url = reverse('users:user_update', args=[target.pk])
                    self.assertNotContains(self.client.get(url), 'name="status"')
                    data = {'username': target.username, 'email': 'valid@example.org', 'status': 'inactive', 'is_active': False}
                    self.client.post(url, data)
                    target.refresh_from_db()
                    self.assertTrue(target.is_active)
