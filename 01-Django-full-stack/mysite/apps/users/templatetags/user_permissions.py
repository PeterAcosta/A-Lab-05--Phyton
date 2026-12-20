"""Expose the server-side access rules to user templates."""

from django import template

from ..permissions import can_change_status, can_edit_user

register = template.Library()
register.filter('can_change_status', can_change_status)
register.filter('can_edit_user', can_edit_user)
