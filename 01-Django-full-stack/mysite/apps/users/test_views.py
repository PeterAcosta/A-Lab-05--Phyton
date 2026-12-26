"""Integration tests for the user directory and its forms."""

import re
from datetime import timedelta
from html import unescape
from secrets import token_urlsafe
from urllib.parse import parse_qsl, urlsplit

from django.contrib import messages
from django.contrib.auth.models import Permission
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone
from django.utils.html import escape

from .models import User


class UserDirectoryTests(TestCase):
    """Check directory results, counts and navigation together."""

    @classmethod
    def setUpTestData(cls):
        now = timezone.now()
        cls.admin = User.objects.create_superuser(
            username='zoe', first_name='Ana', last_name='Costa', date_joined=now - timedelta(days=2),
        )
        cls.staff = User.objects.create_user(
            username='ben', first_name='Carla', last_name='Paz', is_staff=True, date_joined=now,
        )
        cls.member = User.objects.create_user(
            username='alex', first_name='Bruno', last_name='Luna', email='contact@example.org',
            is_active=False, date_joined=now - timedelta(days=45),
        )

    def setUp(self):
        self.client.force_login(self.admin)
        self.url = reverse('users:user_list')

    def test_home_links_to_the_directory_and_account_creation(self):
        self.assertEqual(reverse('home'), '/')
        response = self.client.get('/')
        self.assertTemplateUsed(response, 'home.html')
        self.assertContains(response, 'Django')
        self.assertContains(response, f'href="{self.url}"')
        self.assertContains(response, f'href="{reverse("users:user_create")}"')

    def test_public_home_shows_role_totals_without_account_details(self):
        User.objects.create_user(username='another-member')
        with self.assertNumQueries(1):
            response = Client().get(reverse('home'))
        self.assertNotContains(response, 'class="avatar"')
        for role, count in {'admin': 1, 'staff': 1, 'member': 2}.items():
            self.assertContains(response, f'href="{self.url}?role={role}"')
            self.assertEqual(response.context[f'{role}_count'], count)
        self.assertNotContains(response, self.member.email)

    def test_header_shows_the_signed_in_user_even_on_another_profile(self):
        own_profile = reverse('users:user_detail', args=[self.admin.pk])
        other_profile = reverse('users:user_detail', args=[self.staff.pk])
        for page in (reverse('home'), self.url, other_profile):
            with self.subTest(page=page):
                response = self.client.get(page)
                header = response.text.partition('</header>')[0]
                account = header.partition('id="theme"')[2].partition('class="session-action"')[0]
                self.assertIn(f'href="{own_profile}"', account)
                self.assertRegex(account, r'class="avatar"[^>]*>\s*AC\s*</span>')
                self.assertIn('<strong>Ana Costa</strong>', account)
                self.assertIn('<span>@zoe</span>', account)

    def test_directory_highlights_only_the_signed_in_users_row(self):
        self.client.force_login(self.staff)
        response = self.client.get(self.url)
        self.assertContains(response, 'class="current-user"', count=1)
        row = response.text.partition('class="current-user"')[2].partition('</tr>')[0]
        self.assertIn(f'@{self.staff.username}', row)
        filtered = self.client.get(self.url, {'role': 'admin'})
        self.assertNotContains(filtered, 'class="current-user"')

    def test_search_by_username_name_and_email(self):
        for term in ('alex', 'BRUNO', 'Luna', 'Bruno Luna', 'contact@'):
            with self.subTest(term=term):
                response = self.client.get(self.url, {'q': term})
                self.assertEqual(list(response.context['users']), [self.member])

    def test_search_treats_unicode_and_punctuation_as_literal_text(self):
        user = User.objects.create_user(username='oscar', first_name='Óscar', last_name='Muñoz')
        for term in ('óscar', 'MUÑOZ'):
            response = self.client.get(self.url, {'q': term})
            self.assertEqual(list(response.context['users']), [user])
        self.assertEqual(list(self.client.get(self.url, {'q': 'ó.*'}).context['users']), [])

    def test_detail_links_back_to_the_filtered_directory(self):
        options = '?status=inactive&role=member&page=1'
        url = reverse('users:user_detail', args=[self.member.pk])
        self.assertContains(self.client.get(self.url + options), escape(url + options))
        self.assertContains(self.client.get(url + options), escape(self.url + options))

    def test_filters_are_combined_and_counts_remain_global(self):
        response = self.client.get(self.url, {'status': 'active', 'role': 'staff'})
        self.assertEqual(list(response.context['users']), [self.staff])
        for key, count in {'total_count': 3, 'active_count': 2, 'inactive_count': 1, 'new_count': 2}.items():
            self.assertEqual(response.context[key], count)

        response = self.client.get(self.url, {'status': 'inactive', 'role': 'admin'})
        self.assertEqual(list(response.context['users']), [])
        response = self.client.get(self.url, {'role': 'admin'})
        self.assertEqual(list(response.context['users']), [self.admin])

    def test_ordering_and_invalid_parameters(self):
        cases = [
            ({}, [self.admin, self.staff, self.member]),
            ({'sort': 'id_asc'}, [self.admin, self.staff, self.member]),
            ({'sort': 'id_desc'}, [self.member, self.staff, self.admin]),
            ({'sort': 'username'}, [self.member, self.staff, self.admin]),
            ({'sort': 'name'}, [self.admin, self.member, self.staff]),
            ({'sort': 'newest'}, [self.staff, self.admin, self.member]),
            ({'sort': 'oldest'}, [self.member, self.admin, self.staff]),
            ({'sort': 'unknown', 'role': 'unknown', 'status': 'unknown'}, [self.admin, self.staff, self.member]),
        ]
        for params, expected in cases:
            with self.subTest(params=params):
                response = self.client.get(self.url, params)
                self.assertEqual(list(response.context['users']), expected)

    def test_user_id_sort_selection(self):
        for params, direction in [({}, 'asc'), ({'sort': 'unknown'}, 'asc'), ({'sort': 'id_desc'}, 'desc')]:
            with self.subTest(params=params):
                response = self.client.get(self.url, params)
                option = f'<option value="id_{direction}" selected>User ID ({direction})</option>'
                self.assertContains(response, option, html=True)

    def test_pagination_keeps_search_filters_and_sort(self):
        people = User.objects.bulk_create([User(username=f'person{i:02}', first_name='A & B') for i in range(11)])
        params = {'q': 'A & B', 'status': 'active', 'role': 'member', 'sort': 'id_desc'}
        response = self.client.get(self.url, params)
        self.assertEqual(list(response.context['users']), list(reversed(people[1:])))
        links = re.findall(r'''href=["']([^"']+)["']''', response.content.decode())
        queries = [dict(parse_qsl(urlsplit(unescape(url)).query)) for url in links]
        self.assertIn({**params, 'page': '2'}, queries)
        second_page = self.client.get(self.url, {**params, 'page': 2})
        self.assertEqual(list(second_page.context['users']), [people[0]])


class UserViewTests(TestCase):
    """Exercise the full form cycle including redirects and feedback."""

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(username='manager')
        cls.viewer = User.objects.create_user(username='viewer')
        cls.member = User.objects.create_user(username='alex', email='alex@example.org')
        cls.directory = reverse('users:user_list')
        cls.create = reverse('users:user_create')
        cls.detail = reverse('users:user_detail', args=[cls.member.pk])
        cls.update = reverse('users:user_update', args=[cls.member.pk])
        cls.delete = reverse('users:user_delete', args=[cls.member.pk])

    def setUp(self):
        self.client.force_login(self.admin)

    def assert_success(self, response, destination):
        self.assertRedirects(response, destination)
        feedback = [msg for msg in response.context['messages'] if msg.level == messages.SUCCESS]
        self.assertTrue(feedback)
        self.assertContains(response, escape(str(feedback[0])))

    def test_member_can_read_but_cannot_modify_other_users(self):
        self.client.force_login(self.viewer)
        for url in (self.directory, self.detail):
            response = self.client.get(url)
            self.assertContains(response, self.member.email)
            for action in (self.create, self.update, self.delete):
                self.assertNotContains(response, f'href="{action}"')
        for url in (self.create, self.update, self.delete):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.post(url).status_code, 403)

    def test_member_can_edit_their_own_profile_without_changing_access(self):
        self.client.force_login(self.member)
        self.assertContains(self.client.get(self.directory), f'aria-label="Edit {self.member.username}"')
        self.assertContains(self.client.get(self.detail), 'Edit user')
        page = self.client.get(self.update)
        self.assertContains(page, 'href="#change-password"')
        profile = {'username': 'alexandra', 'email': 'alexandra@example.org', 'first_name': 'Alexandra', 'last_name': 'Diaz'}
        for field in profile:
            self.assertContains(page, f'name="{field}"')
        for field in ('status', 'role'):
            self.assertNotContains(page, f'name="{field}"')

        data = {**profile, 'role': 'admin', 'status': 'inactive', 'is_staff': True, 'is_superuser': True, 'is_active': False}
        self.assert_success(self.client.post(self.update, data, follow=True), self.detail)
        self.member.refresh_from_db()
        for field, value in profile.items():
            self.assertEqual(getattr(self.member, field), value)
        self.assertTrue(self.member.is_active)
        self.assertFalse(self.member.is_staff)
        self.assertFalse(self.member.is_superuser)

    def test_each_user_permission_unlocks_only_its_own_action(self):
        self.client.force_login(self.viewer)
        actions = {'add': self.create, 'change': self.update, 'delete': self.delete}
        for action, url in actions.items():
            with self.subTest(action=action):
                permission = Permission.objects.get_by_natural_key(f'{action}_user', 'users', 'user')
                self.viewer.user_permissions.set([permission])
                self.assertEqual(self.client.get(url).status_code, 200)
                for page in (self.directory, self.detail):
                    response = self.client.get(page)
                    for link in actions.values():
                        self.assertEqual(f'href="{link}"' in response.text, link == url)

    def test_user_pages_have_english_titles_and_language(self):
        pages = (
            (self.directory, 'Users'),
            (self.create, 'New user'),
            (self.detail, 'Profile'),
            (self.update, 'Edit user'),
            (self.delete, 'Delete user'),
        )
        for url, title in pages:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, 'lang="en-US"')
                self.assertRegex(response.text, rf'<title>[^<]*{title}[^<]*</title>')

    def test_create_user(self):
        password = token_urlsafe(24)
        data = {'username': 'new-user', 'email': 'new@example.org', 'password1': password, 'password2': password}
        response = self.client.post(self.create, data, follow=True)
        self.assert_success(response, self.directory)
        user = User.objects.get(username='new-user')
        self.assertEqual(user.email, data['email'])
        self.assertTrue(user.check_password(password))

    def test_creation_requires_a_valid_email(self):
        password = token_urlsafe(24)
        data = {'username': 'new-user', 'password1': password, 'password2': password}
        for fields, code in [({}, 'required'), ({'email': '   '}, 'required'), ({'email': 'invalid'}, 'invalid')]:
            with self.subTest(fields=fields):
                response = self.client.post(self.create, {**data, **fields})
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context['form'].has_error('email', code))
                self.assertFalse(User.objects.filter(username='new-user').exists())

    def test_edit_cannot_clear_or_invalidate_email(self):
        for email, code in [('', 'required'), ('   ', 'required'), ('invalid', 'invalid')]:
            with self.subTest(email=email):
                response = self.client.post(self.update, {'username': self.member.username, 'email': email})
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context['form'].has_error('email', code))
                self.member.refresh_from_db()
                self.assertEqual(self.member.email, 'alex@example.org')

    def test_invalid_submission_displays_errors_without_creating_user(self):
        response = self.client.post(self.create, {'username': 'new-user'})
        form = response.context['form']
        self.assertContains(response, escape(form.errors['password1'][0]))
        self.assertFalse(User.objects.filter(username='new-user').exists())

    def test_detail_and_edit_refer_to_the_selected_account(self):
        detail = self.client.get(self.detail)
        edit = self.client.get(self.update)
        for response in (detail, edit):
            self.assertEqual(response.context['target_user'], self.member)
            self.assertContains(response, self.member.email)
        self.assertNotIn('password', edit.context['form'].fields)

    def test_edit_rejects_another_username_even_with_different_case(self):
        response = self.client.post(self.update, {'username': self.admin.username.upper(), 'email': self.member.email})
        self.assertIn('username', response.context['form'].errors)
        self.member.refresh_from_db()
        self.assertEqual(self.member.username, 'alex')

    def test_edit_only_changes_profile_fields(self):
        original_password = self.member.password
        data = {
            'username': 'renamed', 'email': 'new@example.org', 'password': token_urlsafe(24),
            'is_staff': True, 'is_superuser': True, 'is_active': False,
        }
        response = self.client.post(self.update, data, follow=True)
        self.assert_success(response, self.detail)
        self.member.refresh_from_db()
        self.assertEqual(self.member.username, 'renamed')
        self.assertEqual(self.member.email, 'new@example.org')
        self.assertEqual(self.member.password, original_password)
        self.assertFalse(self.member.is_superuser)
        self.assertFalse(self.member.is_staff)
        self.assertTrue(self.member.is_active)

    def test_delete_requires_confirmation_and_only_removes_selected_user(self):
        response = self.client.get(self.delete)
        self.assertContains(response, self.member.username)
        self.assertTrue(User.objects.filter(pk=self.member.pk).exists())
        self.assert_success(self.client.post(self.delete, follow=True), self.directory)
        self.assertFalse(User.objects.filter(pk=self.member.pk).exists())
        self.assertTrue(User.objects.filter(pk=self.admin.pk).exists())
        for url in (self.detail, self.update, self.delete):
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_forms_include_and_require_csrf_tokens(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        for url in (self.create, self.update, self.delete):
            with self.subTest(url=url):
                self.assertContains(client.get(url), 'csrfmiddlewaretoken')
                self.assertEqual(client.post(url).status_code, 403)
