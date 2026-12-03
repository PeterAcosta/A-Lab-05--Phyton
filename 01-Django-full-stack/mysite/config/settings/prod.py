"""
Production settings.

Extends 'base.py' with hardened options for live deployments:
debug mode disabled, HTTPS enforcement, secure cookies, HSTS, and
persistent database connections. Secrets and host configuration are
read from environment variables, so the application fails fast at
startup if any required variable is missing.

Required environment variables: DJANGO_SECRET_KEY
"""

import os

from .base import *  # pylint: disable=W0614,W0401

DEBUG = False
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
ALLOWED_HOSTS = ['example.com','www.example.com',]

SECURE_SSL_REDIRECT = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000

DATABASES["default"]["CONN_MAX_AGE"] = 60
