"""Generate localized sample profiles and save test accounts as a single batch."""

from datetime import timedelta
from secrets import token_hex, token_urlsafe

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.text import slugify
from faker import Faker

from .constants import LOCALES, MAX_USERS


def _provider(locale: str) -> Faker:
    if not isinstance(locale, str) or locale not in LOCALES:
        raise ValueError('Unsupported locale.')
    return Faker(locale)


def _profile(fake: Faker) -> dict[str, str]:
    first_name = fake.first_name()
    last_name = fake.last_name()
    # Keep accents in display names and use a safe ASCII email local part.
    stem = f'{slugify(first_name)}.{slugify(last_name)}'.strip('.') or 'user'
    username = f'{stem[:55]}.{token_hex(4)}'
    return {
        'first_name': first_name,
        'last_name': last_name,
        'username': username,
        'email': f'{username}@example.com',
    }


def sample_profiles(locale: str) -> list[dict[str, str]]:
    """Return three illustrative profiles without accessing the database."""
    fake = _provider(locale)
    return [_profile(fake) for _ in range(3)]


def _unique_profile(fake: Faker, used: set[str]) -> dict[str, str]:
    for _ in range(5):
        profile = _profile(fake)
        username = profile['username']
        taken = Q(username__iexact=username) | Q(email__iexact=profile['email'])
        if username not in used and not get_user_model().objects.filter(taken).exists():
            used.add(username)
            return profile
    raise ValidationError('Could not generate a unique username and email. Please try again.')


def generate_users(count: int, locale: str) -> list[AbstractUser]:
    """Create a batch of active, unprivileged users with simulated account history."""
    if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= MAX_USERS:
        raise ValueError(f'Choose between 1 and {MAX_USERS} users.')

    fake = _provider(locale)
    model = get_user_model()
    now = timezone.now()
    used = set()
    users = []
    for _ in range(count):
        age_minutes = fake.random_int(min=1, max=30 * 24 * 60)
        user = model(
            **_unique_profile(fake, used),
            date_joined=now - timedelta(minutes=age_minutes),
            last_login=now - timedelta(minutes=fake.random_int(max=age_minutes)),
            is_active=True,
            is_staff=False,
            is_superuser=False,
        )
        user.set_password(token_urlsafe(32))
        user.full_clean()
        users.append(user)

    # Keep expensive password hashing outside the write transaction.
    with transaction.atomic():
        for user in users:
            user.save()
    return users
