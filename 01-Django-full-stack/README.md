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

Open http://127.0.0.1:8000/



## Migrations
It is essential to create the initial migration for the `users` application **before** applying the initial migrations of any applications that depend on the user model, especially `admin`.


```bash
python manage.py makemigrations users
python manage.py makemigrations   # el resto de tus apps (company, etc.)
python manage.py migrate
```