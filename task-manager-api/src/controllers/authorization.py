"""Regras de autorização reutilizadas pelos controllers."""
from src.middlewares.error_handler import ForbiddenError, UnauthorizedError

ACCESS_DENIED_MESSAGE = "Acesso negado"


def is_admin(current_user):
    return current_user is not None and current_user.is_admin()


def ensure_admin(current_user, message=ACCESS_DENIED_MESSAGE):
    if current_user is None:
        raise UnauthorizedError("Token ausente")
    if not current_user.is_admin():
        raise ForbiddenError(message)


def ensure_self_or_admin(current_user, owner_id):
    if is_admin(current_user):
        return
    if current_user is None:
        raise UnauthorizedError("Token ausente")
    if current_user.id != owner_id:
        raise ForbiddenError(ACCESS_DENIED_MESSAGE)
