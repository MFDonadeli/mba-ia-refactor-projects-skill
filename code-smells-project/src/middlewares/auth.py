"""Autenticação (token Bearer) e autorização por papel."""
from functools import wraps

from flask import current_app, g, request

from src.middlewares.error_handler import ForbiddenError, UnauthorizedError
from src.models.usuario_model import TIPO_ADMIN
from src.services.token_service import TokenInvalidoError

PREFIXO_BEARER = "Bearer "
EXTENSAO_TOKEN = "token_service"


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith(PREFIXO_BEARER):
            raise UnauthorizedError("Token ausente")
        token_service = current_app.extensions[EXTENSAO_TOKEN]
        try:
            g.current_user = token_service.verificar(header[len(PREFIXO_BEARER):])
        except TokenInvalidoError:
            raise UnauthorizedError("Token inválido ou expirado")
        return view(*args, **kwargs)
    return wrapper


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapper(*args, **kwargs):
        if g.current_user.get("tipo") != TIPO_ADMIN:
            raise ForbiddenError("Acesso restrito a administradores")
        return view(*args, **kwargs)
    return wrapper
