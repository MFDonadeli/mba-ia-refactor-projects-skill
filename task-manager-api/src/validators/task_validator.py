"""Validação de tasks, usada tanto na criação quanto na atualização."""
from datetime import datetime

from src.middlewares.error_handler import ValidationError
from src.models.task_model import TITLE_MAX_LENGTH, TITLE_MIN_LENGTH, Priority, TaskStatus
from src.validators.common import is_integer, parse_int_param, require_json_object

DATE_FORMAT = "%Y-%m-%d"


def _validate_title(title):
    if not title:
        raise ValidationError("Título é obrigatório")
    if not isinstance(title, str):
        raise ValidationError("Título inválido")
    if len(title) < TITLE_MIN_LENGTH:
        raise ValidationError("Título muito curto")
    if len(title) > TITLE_MAX_LENGTH:
        raise ValidationError("Título muito longo")
    return title


def _validate_description(description):
    if description is not None and not isinstance(description, str):
        raise ValidationError("Descrição inválida")
    return description


def _validate_status(status):
    if status not in TaskStatus.ALL:
        raise ValidationError("Status inválido")
    return status


def _validate_priority(priority):
    if not is_integer(priority):
        raise ValidationError("Prioridade inválida")
    if priority < Priority.MIN or priority > Priority.MAX:
        raise ValidationError(f"Prioridade deve ser entre {Priority.MIN} e {Priority.MAX}")
    return priority


def _validate_reference_id(value, field):
    if value is not None and not is_integer(value):
        raise ValidationError(f"{field} inválido")
    return value


def _validate_due_date(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except (TypeError, ValueError):
        raise ValidationError("Formato de data inválido. Use YYYY-MM-DD") from None


def _validate_tags(tags):
    if tags is None or isinstance(tags, str):
        return tags
    if isinstance(tags, list) and all(isinstance(tag, str) for tag in tags):
        return tags
    raise ValidationError("Tags inválidas")


def validate_task(data, partial=False):
    """Retorna os campos validados. Em `partial` (update), só valida os campos enviados."""
    data = require_json_object(data)
    cleaned = {}

    if not partial or "title" in data:
        cleaned["title"] = _validate_title(data.get("title"))
    if not partial or "description" in data:
        cleaned["description"] = _validate_description(data.get("description", ""))
    if not partial or "status" in data:
        cleaned["status"] = _validate_status(data.get("status", TaskStatus.DEFAULT))
    if not partial or "priority" in data:
        cleaned["priority"] = _validate_priority(data.get("priority", Priority.DEFAULT))
    if not partial or "user_id" in data:
        cleaned["user_id"] = _validate_reference_id(data.get("user_id"), "user_id")
    if not partial or "category_id" in data:
        cleaned["category_id"] = _validate_reference_id(data.get("category_id"), "category_id")
    if "due_date" in data:
        cleaned["due_date"] = _validate_due_date(data["due_date"])
    if "tags" in data:
        cleaned["tags"] = _validate_tags(data["tags"])

    return cleaned


def validate_search_params(args):
    return {
        "text": args.get("q", ""),
        "status": args.get("status", ""),
        "priority": parse_int_param(args.get("priority"), "priority"),
        "user_id": parse_int_param(args.get("user_id"), "user_id"),
    }
