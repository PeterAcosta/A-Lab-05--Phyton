# Django Development Setup


## First-time setup
```bash
cd 01-Django-full-stack
uv sync						# NOTE: Run this only the first time, or whenever dependencies change.
source .venv/bin/activate
cd mysite
python manage.py migrate 	# NOTE: First time, or whenever migrations change
python manage.py runserver
```

## Start the development server
```bash
cd 01-Django-full-stack
source .venv/bin/activate
cd mysite
python manage.py runserver
```


## Migrations
It is essential to create the initial migration for the `users` application **before** applying the initial migrations of any applications that depend on the user model, especially `admin`.


```bash
python manage.py makemigrations users
python manage.py makemigrations   # el resto de tus apps (company, etc.)
python manage.py migrate
```

Open http://127.0.0.1:8000/

## User directory

The home page redirects to `/users/`. Keep this project on localhost with
test data until authentication and permissions are implemented. The directory
currently allows visitors to view, create, edit and delete accounts.

### Template structure

- `mysite/templates/base.html` defines the page shell and the navigation,
  breadcrumb, content, tools, dialogs, stylesheet and script blocks.
- `mysite/templates/components/` contains shared field, message, icon and
  pagination templates.
- `mysite/apps/users/templates/users/base.html` extends the shell with the
  user navigation and help dialog. Each user page extends this layout.
- `mysite/apps/users/templates/users/includes/` contains the directory
  toolbar, metrics, rows and profile fragments.
- `mysite/static/` contains the shared styles, scripts and SVGs. The icon
  sprite uses Lucide icons under the bundled license in `static/images/`.
- `mysite/apps/users/static/users/` contains directory styles, illustrations
  and progressive enhancements. No frontend build or CDN is required.

Search, filters, ordering and pagination use GET parameters. The displayed
roles reflect Django's existing superuser and staff flags. Editing a profile
only changes the username, email, first name and last name.

### Local checks

Run from `01-Django-full-stack/` after syncing with uv.

```bash
uv run python mysite/manage.py test apps.users
uv run python mysite/manage.py makemigrations --check --dry-run
uv run python mysite/manage.py migrate --check
uv run djlint mysite/templates mysite/apps/users/templates --lint
```

## Test user generator

The development-only [Faker app](mysite/apps/faker/README.md) is available
at `/faker/`. Select a locale and 1–10 accounts per batch. Previewing the
examples does not save anything. To generate users, sign in through Django
Admin with an account that can add users. Use only a development database.

```bash
uv run python mysite/manage.py test apps.faker
```
