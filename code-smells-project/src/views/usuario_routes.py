"""Rotas de usuários e login."""
from flask import Blueprint, g, jsonify, request

from src.middlewares.auth import admin_required, login_required


def create_usuario_blueprint(controller):
    bp = Blueprint("usuarios", __name__)

    @bp.get("/usuarios")
    @admin_required
    def listar_usuarios():
        body, status = controller.listar()
        return jsonify(body), status

    @bp.get("/usuarios/<int:usuario_id>")
    @login_required
    def buscar_usuario(usuario_id):
        body, status = controller.buscar(usuario_id, g.current_user)
        return jsonify(body), status

    @bp.post("/usuarios")
    def criar_usuario():
        body, status = controller.criar(request.get_json(silent=True))
        return jsonify(body), status

    @bp.post("/login")
    def login():
        body, status = controller.login(request.get_json(silent=True))
        return jsonify(body), status

    return bp
