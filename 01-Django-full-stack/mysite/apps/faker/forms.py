"""Options accepted by the test user generator."""

from django import forms

from .constants import LOCALES, MAX_USERS


class GenerateUsersForm(forms.Form):
    """Accept only whole batch sizes and the supported regional providers."""

    count = forms.TypedChoiceField(
        label='Number of users',
        choices=[(number, str(number)) for number in range(1, MAX_USERS + 1)],
        coerce=int,
        initial=5,
        widget=forms.RadioSelect,
        error_messages={'invalid_choice': f'Choose a number from 1 to {MAX_USERS}.'},
    )
    locale = forms.ChoiceField(
        label='Language and region',
        choices=LOCALES,
        initial='es_AR',
        widget=forms.RadioSelect,
        error_messages={'invalid_choice': 'Choose one of the available regions.'},
    )
