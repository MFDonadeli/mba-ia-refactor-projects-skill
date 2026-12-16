"""Rotas de pedidos."""
from flask import Blueprint, g, jsonify, request

from src.middlewares.auth import admin_required, login_required


def create_pedido_blueprint(controller):
    bp = Blueprint("pedidos", __name__)

    @bp.post("/pedidos")
    @login_required
    def criar_pedido():
        body, status = controller.criar(request.get_json(silent=True), g.current_user)
        return jsonify(body), status

    @bp.get("/pedidos")
    @admin_required
    def listar_todos_pedidos():
        body, status = controller.listar()
        return jsonify(body), status

    @bp.get("/pedidos/usuario/<int:usuario_id>")
    @login_required
    def listar_pedidos_usuario(usuario_id):
        body, status = controller.listar_por_usuario(usuario_id, g.current_user)
        return jsonify(body), status

    @bp.put("/pedidos/<int:pedido_id>/status")
    @admin_required
    def atualizar_status_pedido(pedido_id):
        body, status = controller.atualizar_status(pedido_id, request.get_json(silent=True))
        return jsonify(body), status

    return bp
