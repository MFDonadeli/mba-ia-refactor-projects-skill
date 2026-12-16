"""Rotas de relatórios."""
from flask import Blueprint, jsonify

from src.middlewares.auth import admin_required


def create_relatorio_blueprint(controller):
    bp = Blueprint("relatorios", __name__)

    @bp.get("/relatorios/vendas")
    @admin_required
    def relatorio_vendas():
        body, status = controller.vendas()
        return jsonify(body), status

    return bp
