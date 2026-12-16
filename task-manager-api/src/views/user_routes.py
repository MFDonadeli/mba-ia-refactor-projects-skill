from flask import Blueprint, g, jsonify, request

from src.middlewares.auth import admin_required, load_optional_user, login_required


def create_user_routes(user_controller):
    bp = Blueprint("users", __name__)

    @bp.route("/users", methods=["GET"])
    @admin_required
    def get_users():
        return jsonify(user_controller.list_users()), 200

    @bp.route("/users/<int:user_id>", methods=["GET"])
    @login_required
    def get_user(user_id):
        return jsonify(user_controller.get_user(user_id, g.current_user)), 200

    @bp.route("/users", methods=["POST"])
    def create_user():
        current_user = load_optional_user()
        return jsonify(user_controller.create_user(request.get_json(silent=True), current_user)), 201

    @bp.route("/users/<int:user_id>", methods=["PUT"])
    @login_required
    def update_user(user_id):
        data = request.get_json(silent=True)
        return jsonify(user_controller.update_user(user_id, data, g.current_user)), 200

    @bp.route("/users/<int:user_id>", methods=["DELETE"])
    @login_required
    def delete_user(user_id):
        return jsonify(user_controller.delete_user(user_id, g.current_user)), 200

    @bp.route("/users/<int:user_id>/tasks", methods=["GET"])
    @login_required
    def get_user_tasks(user_id):
        return jsonify(user_controller.get_user_tasks(user_id, g.current_user)), 200

    @bp.route("/login", methods=["POST"])
    def login():
        return jsonify(user_controller.login(request.get_json(silent=True))), 200

    return bp
