"""Autenticação por token Bearer e autorização por papel."""
from functools import wraps

from flask import current_app, g, request

from src.middlewares.error_handler import ForbiddenError, UnauthorizedError
from src.models.user_model import User
from src.services.token_service import InvalidTokenError

BEARER_PREFIX = "Bearer "


def _token_service():
    return current_app.extensions["token_service"]


def _user_from_request():
    """Usuário do token enviado, None se não houver token; 401 se o token for inválido."""
    header = request.headers.get("Authorization", "")
    if not header:
        return None
    if not header.startswith(BEARER_PREFIX):
        raise UnauthorizedError("Token inválido")
    try:
        user_id = _token_service().read_user_id(header[len(BEARER_PREFIX):])
    except InvalidTokenError:
        raise UnauthorizedError("Token inválido") from None
    user = User.find_by_id(user_id) if user_id else None
    if not user or not user.active:
        raise UnauthorizedError("Token inválido")
    return user


def load_optional_user():
    g.current_user = _user_from_request()
    return g.current_user


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if load_optional_user() is None:
            raise UnauthorizedError("Token ausente")
        return view(*args, **kwargs)

    return wrapper


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapper(*args, **kwargs):
        if not g.current_user.is_admin():
            raise ForbiddenError("Acesso restrito a administradores")
        return view(*args, **kwargs)

    return wrapper
