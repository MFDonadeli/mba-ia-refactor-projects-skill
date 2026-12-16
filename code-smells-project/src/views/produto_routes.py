"""Rotas de produtos."""
from flask import Blueprint, jsonify, request

from src.middlewares.auth import admin_required


def create_produto_blueprint(controller):
    bp = Blueprint("produtos", __name__)

    @bp.get("/produtos")
    def listar_produtos():
        body, status = controller.listar()
        return jsonify(body), status

    @bp.get("/produtos/busca")
    def buscar_produtos():
        body, status = controller.pesquisar(request.args)
        return jsonify(body), status

    @bp.get("/produtos/<int:produto_id>")
    def buscar_produto(produto_id):
        body, status = controller.buscar(produto_id)
        return jsonify(body), status

    @bp.post("/produtos")
    @admin_required
    def criar_produto():
        body, status = controller.criar(request.get_json(silent=True))
        return jsonify(body), status

    @bp.put("/produtos/<int:produto_id>")
    @admin_required
    def atualizar_produto(produto_id):
        body, status = controller.atualizar(produto_id, request.get_json(silent=True))
        return jsonify(body), status

    @bp.delete("/produtos/<int:produto_id>")
    @admin_required
    def deletar_produto(produto_id):
        body, status = controller.deletar(produto_id)
        return jsonify(body), status

    return bp
