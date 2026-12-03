"""
Development settings:

Extends 'base.py' with options intended for local development only:
Never use this module in staging or production.
"""

from .base import *  # pylint: disable=W0614,W0401

DEBUG = True
SECRET_KEY = "clave-insegura-solo-para-desarrollo"
ALLOWED_HOSTS = ["localhost", "127.0.0.1"]

# EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
