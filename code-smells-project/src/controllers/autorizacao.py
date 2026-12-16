"""Regra de acesso a dados de um usuário específico: o próprio usuário ou um admin."""
from src.middlewares.error_handler import ForbiddenError
from src.models.usuario_model import TIPO_ADMIN


def is_admin(usuario_atual):
    return usuario_atual.get("tipo") == TIPO_ADMIN


def garantir_proprio_usuario_ou_admin(usuario_atual, usuario_id):
    if not is_admin(usuario_atual) and usuario_atual.get("id") != usuario_id:
        raise ForbiddenError("Acesso negado")
