"""Validação de pedidos e de mudança de status."""
from src.middlewares.error_handler import ValidationError
from src.models.pedido_model import STATUS_VALIDOS
from src.validators.common import exigir_objeto, is_positive_int


def validar_pedido(dados):
    exigir_objeto(dados)
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])

    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    if not is_positive_int(usuario_id):
        raise ValidationError("Usuario ID inválido")
    if not isinstance(itens, list) or len(itens) == 0:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    for item in itens:
        if not (
            isinstance(item, dict)
            and is_positive_int(item.get("produto_id"))
            and is_positive_int(item.get("quantidade"))
        ):
            raise ValidationError("Cada item deve ter produto_id e quantidade (inteiros positivos)")

    return {
        "usuario_id": usuario_id,
        "itens": [{"produto_id": item["produto_id"], "quantidade": item["quantidade"]} for item in itens],
    }


def validar_status(dados):
    status = dados.get("status", "") if isinstance(dados, dict) else ""
    if status not in STATUS_VALIDOS:
        raise ValidationError("Status inválido")
    return status
