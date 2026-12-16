"""Rotas de sistema: índice, health check e administração."""
from flask import Blueprint, g, jsonify

from src.middlewares.auth import admin_required


def create_sistema_blueprint(controller):
    bp = Blueprint("sistema", __name__)

    @bp.get("/")
    def index():
        body, status = controller.index()
        return jsonify(body), status

    @bp.get("/health")
    def health_check():
        body, status = controller.health()
        return jsonify(body), status

    @bp.post("/admin/reset-db")
    @admin_required
    def reset_database():
        body, status = controller.resetar_banco(g.current_user)
        return jsonify(body), status

    return bp
