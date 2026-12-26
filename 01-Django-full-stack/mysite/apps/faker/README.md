# Faker test user generator

Create 1–10 test accounts in a single batch. Available locales are Spanish
(Argentina), Portuguese (Brazil), English (US), French (France) and German
(Germany). The sample panel illustrates the selected locale. The saved users
are generated separately and listed after the redirect.

## Use in A-Lab-05

Run `uv sync` from `01-Django-full-stack`, then
`uv run python mysite/manage.py runserver`. Open `/faker/` or select **Faker**
in the sidebar. If prompted, sign in to return to the generator. Any signed-in
user can preview sample profiles. Only superusers and accounts with the
**Can add user** permission can save a batch with **Generate users**.

The generator writes to the active development database. Refreshing the
results page does not create more accounts. Select **View directory** to
manage the saved users. There is no separate table for generated users.

## Move the app to another Django project

Tested with Django 6.1, Python 3.14 and Faker 40.83.0.

1. Copy the entire `apps/faker/` directory under the new project's Python
   package `apps/`. Keep `apps/__init__.py` and put the directory containing
   `apps/` on the Python path. A top-level package named `faker` would shadow
   the Python dependency.
2. Run `uv add --dev Faker`. Enable Django auth, sessions, staticfiles,
   CSRF protection, authentication middleware and the request context
   processor. Use Django templates with `APP_DIRS=True`.
3. Append this app in **development settings only**. Set the optional login
   and directory links to routes provided by the host project.

```python
INSTALLED_APPS = [*INSTALLED_APPS, 'apps.faker.apps.FakerConfig']

# Optional. Defaults to the project's LOGIN_URL.
FAKER_LOGIN_URL = 'admin:login'
# Optional. Omit to hide the directory link.
FAKER_DIRECTORY_URL = 'users:user_list'
```

4. In the root URL configuration, include the app only when installed.

```python
from django.apps import apps
from django.urls import include, path

if apps.is_installed('apps.faker'):
    urlpatterns.append(path('faker/', include('apps.faker.urls')))
```

5. Apply the host project's normal migrations. This app has no migrations.
   Add a link with `{% url 'faker:generate' as generator %}` and show it only
   when `generator` is nonempty. Run `uv run python manage.py test apps.faker`
   from the directory containing `manage.py`.

The app includes its own standalone layout and static assets. To use a
project layout, override `templates/faker/base.html` in a project template
directory. Provide the blocks `title`, `styles`, `scripts` and `content`. The
A-Lab-05 layout adapter lives outside this package.

## Account data and extension points

- The service uses `get_user_model()` and expects Django's default user or an
  `AbstractUser`-compatible model with the standard fields. Adapt
  `services.py` if your model requires extra fields or uses email alone.
- Names come from the selected Faker provider. Usernames include a random
  suffix. Email addresses use the reserved domain `example.com`.
- Accounts are active, with no staff or superuser flags, groups or direct
  permissions. A random password is hashed per account. Plaintext passwords
  are never stored or displayed. Join and last login timestamps are simulated
  within the last 30 days. Existing accounts are never overwritten.
- `constants.py` defines the limits and locales. For another locale, add its
  matching SVG in `static/faker/`. The form and service each enforce the limits.
- `sample_profiles(locale)` does not write to the database.
  `generate_users(count, locale)` saves the entire batch atomically. Permission
  checks are in the view, so restrict direct service calls to trusted callers.
