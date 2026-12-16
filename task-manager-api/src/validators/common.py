from src.middlewares.error_handler import ValidationError

INVALID_DATA_MESSAGE = "Dados inválidos"


def require_json_object(data):
    if not isinstance(data, dict) or not data:
        raise ValidationError(INVALID_DATA_MESSAGE)
    return data


def is_integer(value):
    return isinstance(value, int) and not isinstance(value, bool)


def parse_int_param(value, name):
    """Converte um parâmetro de query string em int; vazio vira None."""
    if value in (None, ""):
        return None
    try:
        return int(value)
    except ValueError:
        raise ValidationError(f"Parâmetro {name} inválido") from None
