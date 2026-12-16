"""Fluxo e regras de pedidos."""
import logging
from collections import defaultdict

from src.controllers.autorizacao import garantir_proprio_usuario_ou_admin
from src.middlewares.error_handler import NotFoundError, ValidationError
from src.models.pedido_model import STATUS_APROVADO, STATUS_CANCELADO, EstoqueInsuficienteError
from src.validators.pedido_validator import validar_pedido, validar_status

logger = logging.getLogger(__name__)


class PedidoController:
    def __init__(self, pedido_model, produto_model, notification_service):
        self._pedidos = pedido_model
        self._produtos = produto_model
        self._notificacoes = notification_service

    def criar(self, dados, usuario_atual):
        pedido = validar_pedido(dados)
        usuario_id = pedido["usuario_id"]
        garantir_proprio_usuario_ou_admin(usuario_atual, usuario_id)

        itens = self._precificar_itens(pedido["itens"])
        total = 0
        for item in itens:
            total = total + item["preco_unitario"] * item["quantidade"]

        try:
            pedido_id = self._pedidos.criar(usuario_id, total, itens)
        except EstoqueInsuficienteError as err:
            nome = next(item["nome"] for item in itens if item["produto_id"] == err.produto_id)
            raise ValidationError("Estoque insuficiente para " + nome)

        self._notificacoes.pedido_criado(pedido_id, usuario_id)
        return {
            "dados": {"pedido_id": pedido_id, "total": total},
            "sucesso": True,
            "mensagem": "Pedido criado com sucesso",
        }, 201

    def listar(self):
        return {"dados": self._pedidos.listar(), "sucesso": True}, 200

    def listar_por_usuario(self, usuario_id, usuario_atual):
        garantir_proprio_usuario_ou_admin(usuario_atual, usuario_id)
        return {"dados": self._pedidos.listar_por_usuario(usuario_id), "sucesso": True}, 200

    def atualizar_status(self, pedido_id, dados):
        novo_status = validar_status(dados)
        if not self._pedidos.atualizar_status(pedido_id, novo_status):
            raise NotFoundError("Pedido não encontrado")

        if novo_status == STATUS_APROVADO:
            self._notificacoes.pedido_aprovado(pedido_id)
        elif novo_status == STATUS_CANCELADO:
            self._notificacoes.pedido_cancelado(pedido_id)
        return {"sucesso": True, "mensagem": "Status atualizado"}, 200

    def _precificar_itens(self, itens):
        """Confere existência e estoque (somando itens repetidos) e anexa o preço atual."""
        produtos = self._produtos.buscar_por_ids([item["produto_id"] for item in itens])
        quantidade_pedida = defaultdict(int)
        precificados = []
        for item in itens:
            produto = produtos.get(item["produto_id"])
            if produto is None:
                raise ValidationError("Produto " + str(item["produto_id"]) + " não encontrado")
            quantidade_pedida[produto["id"]] += item["quantidade"]
            if produto["estoque"] < quantidade_pedida[produto["id"]]:
                raise ValidationError("Estoque insuficiente para " + produto["nome"])
            precificados.append({
                "produto_id": produto["id"],
                "nome": produto["nome"],
                "quantidade": item["quantidade"],
                "preco_unitario": produto["preco"],
            })
        return precificados
