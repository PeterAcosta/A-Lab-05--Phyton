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

The public home page at `/` shows role counts. Visitors can choose
**Create account** on the home page or register at `/accounts/signup/`.
Registration creates an active Member account and signs the user in.
Anyone who registers can view the directory, including email addresses.

Existing users can choose **Sign in** or open `/accounts/login/`.
After registration or sign-in, Django opens the requested page or defaults to `/users/`.
**Sign out** posts to `/accounts/logout/` and returns to the home page.

For a new development database, create the first administrator from
`01-Django-full-stack/` with `uv run python mysite/manage.py createsuperuser`.

Signed-in users can browse the directory and view profiles. Creating an
account for someone else requires `users.add_user`. Deleting an account
requires `users.delete_user`.
The `users.change_user` permission allows editing profiles across the directory.
All signed-in users can edit their own username, email, first name and
last name without that permission. Select your name in the top bar, then
**Edit user**. Your role is read-only.

To change your password, select **Change password** on the **Edit user**
page. Enter your current password, then enter and confirm the new password.
Changing your password keeps this session signed in and saves no other
profile changes.

The directory and profile show read-only status labels. To activate or
deactivate an account, open **Edit user**, choose **Active** or **Inactive**
under **Account access**, and select **Save changes**.

Administrators can change account status, including their own. The last
active administrator cannot be deactivated in Edit user or Django admin.
Another active superuser with staff access must remain to use Django admin.
Staff can change the status of members only. When editing a member, staff
without `users.change_user` see a status-only form.
Members can see statuses but cannot change them.

Under **Edit user → Account access**, administrators can assign another
account the Member, Staff or Administrator role. Administrator grants full
Django superuser access. Changing a role preserves group memberships and
individually assigned permissions.

### Template structure

- `mysite/templates/layout.html` shares the document and theme across the
  home page, sign-in page and workspace.
- `mysite/templates/base.html` defines the workspace shell and navigation.
- `mysite/apps/accounts/templates/accounts/` contains the sign-in and registration
  forms and their shared layout. The app uses the existing `users.User` model.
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
roles reflect Django's existing superuser and staff flags. Profile fields
are limited to username, email, first name and last name.

### Local checks

Run from `01-Django-full-stack/` after syncing with uv.

```bash
uv run python mysite/manage.py test apps.accounts apps.users apps.faker
uv run python mysite/manage.py makemigrations --check --dry-run
uv run python mysite/manage.py migrate --check
uv run djlint mysite/templates mysite/apps/users/templates mysite/apps/accounts/templates --lint
```

## Test user generator

Sign in to open the development-only [Faker app](mysite/apps/faker/README.md)
at `/faker/`. Select a locale and 1–10 accounts per batch. Previewing the
examples does not save anything. Generating accounts requires permission
to add users. Use only a development database.

```bash
uv run python mysite/manage.py test apps.faker
```
