"""Validação de categorias, usada na criação e na atualização."""
import re

from src.middlewares.error_handler import ValidationError
from src.models.category_model import DEFAULT_COLOR
from src.validators.common import require_json_object

COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")


def _validate_name(name):
    if not isinstance(name, str) or not name.strip():
        raise ValidationError("Nome é obrigatório")
    return name


def _validate_description(description):
    if description is not None and not isinstance(description, str):
        raise ValidationError("Descrição inválida")
    return description


def _validate_color(color):
    if not isinstance(color, str) or not COLOR_PATTERN.match(color):
        raise ValidationError("Cor inválida. Use o formato #RRGGBB")
    return color


def validate_category(data, partial=False):
    data = require_json_object(data)
    cleaned = {}
    if not partial or "name" in data:
        cleaned["name"] = _validate_name(data.get("name"))
    if not partial or "description" in data:
        cleaned["description"] = _validate_description(data.get("description", ""))
    if not partial or "color" in data:
        cleaned["color"] = _validate_color(data.get("color", DEFAULT_COLOR))
    return cleaned
