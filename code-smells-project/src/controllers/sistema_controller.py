"""Índice da API, health check e operações administrativas."""
import logging

logger = logging.getLogger(__name__)

ENDPOINTS_PUBLICADOS = {
    "produtos": "/produtos",
    "usuarios": "/usuarios",
    "pedidos": "/pedidos",
    "login": "/login",
    "relatorios": "/relatorios/vendas",
    "health": "/health",
}


class SistemaController:
    def __init__(self, produto_model, usuario_model, pedido_model, manutencao_model, info_app):
        self._produtos = produto_model
        self._usuarios = usuario_model
        self._pedidos = pedido_model
        self._manutencao = manutencao_model
        self._info = info_app  # {"versao", "ambiente", "debug"}

    def index(self):
        return {
            "mensagem": "Bem-vindo à API da Loja",
            "versao": self._info["versao"],
            "endpoints": ENDPOINTS_PUBLICADOS,
        }, 200

    def health(self):
        try:
            contagens = {
                "produtos": self._produtos.contar(),
                "usuarios": self._usuarios.contar(),
                "pedidos": self._pedidos.contar(),
            }
        except Exception:
            logger.exception("Health check: falha ao acessar o banco")
            return {"status": "erro", "detalhes": "Banco de dados indisponível"}, 500

        return {
            "status": "ok",
            "database": "connected",
            "counts": contagens,
            "versao": self._info["versao"],
            "ambiente": self._info["ambiente"],
            "debug": self._info["debug"],
        }, 200

    def resetar_banco(self, usuario_atual):
        self._manutencao.apagar_todos_os_dados()
        logger.warning("Banco de dados resetado pelo usuário %s", usuario_atual.get("id"))
        return {"mensagem": "Banco de dados resetado", "sucesso": True}, 200
