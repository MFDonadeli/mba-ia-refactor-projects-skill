"""Checagens de tipo reutilizadas pelos validators."""
from src.middlewares.error_handler import ValidationError


def is_number(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def is_int(valor):
    return isinstance(valor, int) and not isinstance(valor, bool)


def is_positive_int(valor):
    return is_int(valor) and valor > 0


def is_non_empty_str(valor):
    return isinstance(valor, str) and valor.strip() != ""


def exigir_objeto(dados, mensagem="Dados inválidos"):
    if not isinstance(dados, dict) or not dados:
        raise ValidationError(mensagem)
    return dados
