"""Fluxo e regras de produtos."""
import logging

from src.middlewares.error_handler import NotFoundError
from src.validators.produto_validator import validar_filtros_busca, validar_produto

logger = logging.getLogger(__name__)

MENSAGEM_NAO_ENCONTRADO = "Produto não encontrado"


class ProdutoController:
    def __init__(self, produto_model):
        self._produtos = produto_model

    def listar(self):
        produtos = self._produtos.listar()
        logger.debug("Listando %d produtos", len(produtos))
        return {"dados": produtos, "sucesso": True}, 200

    def buscar(self, produto_id):
        return {"dados": self._obter(produto_id), "sucesso": True}, 200

    def pesquisar(self, query_args):
        filtros = validar_filtros_busca(query_args)
        resultados = self._produtos.pesquisar(**filtros)
        return {"dados": resultados, "total": len(resultados), "sucesso": True}, 200

    def criar(self, dados):
        produto = validar_produto(dados)
        produto_id = self._produtos.criar(**produto)
        logger.info("Produto criado com ID %s", produto_id)
        return {"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}, 201

    def atualizar(self, produto_id, dados):
        self._obter(produto_id)
        produto = validar_produto(dados)
        self._produtos.atualizar(produto_id, **produto)
        return {"sucesso": True, "mensagem": "Produto atualizado"}, 200

    def deletar(self, produto_id):
        self._obter(produto_id)
        self._produtos.deletar(produto_id)
        logger.info("Produto %s deletado", produto_id)
        return {"sucesso": True, "mensagem": "Produto deletado"}, 200

    def _obter(self, produto_id):
        produto = self._produtos.buscar_por_id(produto_id)
        if not produto:
            raise NotFoundError(MENSAGEM_NAO_ENCONTRADO)
        return produto
