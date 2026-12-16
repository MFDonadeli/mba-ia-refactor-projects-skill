"""Validação de usuários, usada na criação, atualização e login."""
import re

from src.middlewares.error_handler import ValidationError
from src.models.user_model import Role
from src.validators.common import require_json_object

EMAIL_PATTERN = re.compile(r"^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$")
MIN_PASSWORD_LENGTH = 4  # mantido do contrato original (contas de teste usam 4 caracteres)

REQUIRED_ON_CREATE = (
    ("name", "Nome é obrigatório"),
    ("email", "Email é obrigatório"),
    ("password", "Senha é obrigatória"),
)


def _validate_name(name):
    if not isinstance(name, str) or not name.strip():
        raise ValidationError("Nome é obrigatório")
    return name


def _validate_email(email):
    if not isinstance(email, str) or not EMAIL_PATTERN.match(email):
        raise ValidationError("Email inválido")
    return email


def _validate_password(password):
    if not isinstance(password, str):
        raise ValidationError("Senha inválida")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(f"Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres")
    return password


def _validate_role(role):
    if role not in Role.ALL:
        raise ValidationError("Role inválido")
    return role


def _validate_active(active):
    if not isinstance(active, bool):
        raise ValidationError("Campo active inválido")
    return active


def validate_user(data, partial=False):
    """Retorna os campos validados. Em `partial` (update), só valida os campos enviados."""
    data = require_json_object(data)

    if not partial:
        for field, message in REQUIRED_ON_CREATE:
            if not data.get(field):
                raise ValidationError(message)

    cleaned = {}
    if not partial or "name" in data:
        cleaned["name"] = _validate_name(data.get("name"))
    if not partial or "email" in data:
        cleaned["email"] = _validate_email(data.get("email"))
    if not partial or "password" in data:
        cleaned["password"] = _validate_password(data.get("password"))
    if not partial or "role" in data:
        cleaned["role"] = _validate_role(data.get("role", Role.DEFAULT))
    if partial and "active" in data:
        cleaned["active"] = _validate_active(data["active"])
    return cleaned


def validate_login(data):
    data = require_json_object(data)
    email = data.get("email")
    password = data.get("password")
    if not email or not password or not isinstance(email, str) or not isinstance(password, str):
        raise ValidationError("Email e senha são obrigatórios")
    return email, password
