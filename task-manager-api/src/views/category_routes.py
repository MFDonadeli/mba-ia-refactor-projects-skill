from flask import Blueprint, jsonify, request

from src.middlewares.auth import admin_required


def create_category_routes(category_controller):
    bp = Blueprint("categories", __name__)

    @bp.route("/categories", methods=["GET"])
    def get_categories():
        return jsonify(category_controller.list_categories()), 200

    @bp.route("/categories", methods=["POST"])
    @admin_required
    def create_category():
        return jsonify(category_controller.create_category(request.get_json(silent=True))), 201

    @bp.route("/categories/<int:cat_id>", methods=["PUT"])
    @admin_required
    def update_category(cat_id):
        data = request.get_json(silent=True)
        return jsonify(category_controller.update_category(cat_id, data)), 200

    @bp.route("/categories/<int:cat_id>", methods=["DELETE"])
    @admin_required
    def delete_category(cat_id):
        return jsonify(category_controller.delete_category(cat_id)), 200

    return bp
