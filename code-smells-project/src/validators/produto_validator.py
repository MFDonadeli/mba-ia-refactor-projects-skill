"""Validação de produtos, usada igualmente na criação e na atualização."""
from src.middlewares.error_handler import ValidationError
from src.models.produto_model import CATEGORIA_PADRAO, CATEGORIAS_VALIDAS
from src.validators.common import exigir_objeto, is_int, is_number

NOME_MIN_CARACTERES = 2
NOME_MAX_CARACTERES = 200
CAMPOS_OBRIGATORIOS = (
    ("nome", "Nome é obrigatório"),
    ("preco", "Preço é obrigatório"),
    ("estoque", "Estoque é obrigatório"),
)


def validar_produto(dados):
    """Valida o body e devolve os campos normalizados."""
    exigir_objeto(dados)
    for campo, mensagem in CAMPOS_OBRIGATORIOS:
        if campo not in dados:
            raise ValidationError(mensagem)

    nome = dados["nome"]
    descricao = dados.get("descricao", "")
    preco = dados["preco"]
    estoque = dados["estoque"]
    categoria = dados.get("categoria", CATEGORIA_PADRAO)

    if not is_number(preco):
        raise ValidationError("Preço deve ser numérico")
    if preco < 0:
        raise ValidationError("Preço não pode ser negativo")
    if not is_int(estoque):
        raise ValidationError("Estoque deve ser um número inteiro")
    if estoque < 0:
        raise ValidationError("Estoque não pode ser negativo")
    if not isinstance(nome, str):
        raise ValidationError("Nome deve ser texto")
    if len(nome) < NOME_MIN_CARACTERES:
        raise ValidationError("Nome muito curto")
    if len(nome) > NOME_MAX_CARACTERES:
        raise ValidationError("Nome muito longo")
    if descricao is None:
        descricao = ""
    if not isinstance(descricao, str):
        raise ValidationError("Descrição deve ser texto")
    if categoria not in CATEGORIAS_VALIDAS:
        raise ValidationError("Categoria inválida. Válidas: " + str(list(CATEGORIAS_VALIDAS)))

    return {
        "nome": nome,
        "descricao": descricao,
        "preco": preco,
        "estoque": estoque,
        "categoria": categoria,
    }


def validar_filtros_busca(args):
    """Converte os filtros da query string; valores inválidos geram 400."""
    return {
        "termo": args.get("q", ""),
        "categoria": args.get("categoria") or None,
        "preco_min": _parse_preco(args.get("preco_min"), "preco_min"),
        "preco_max": _parse_preco(args.get("preco_max"), "preco_max"),
    }


def _parse_preco(valor, nome_campo):
    if valor is None or valor == "":
        return None
    try:
        return float(valor)
    except ValueError:
        raise ValidationError(f"{nome_campo} deve ser numérico")
