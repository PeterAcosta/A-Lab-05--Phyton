"""Rules for managing individual directory accounts."""


def can_change_status(operator, account):
    """Administrators manage every account. Staff manage members only."""
    if not operator.is_authenticated or not operator.is_active:
        return False
    return operator.is_superuser or (
        operator.is_staff and not account.is_staff and not account.is_superuser
    )


def can_change_role(operator, account):
    """Only an active administrator can assign another account's role."""
    return operator.is_authenticated and operator.is_active and operator.is_superuser and operator.pk != account.pk


def can_edit_user(operator, account):
    """Allow status-only edits without granting permission to edit profiles."""
    return operator.has_perm('users.change_user') or can_change_status(operator, account)
