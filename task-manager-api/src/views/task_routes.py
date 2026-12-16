from flask import Blueprint, g, jsonify, request

from src.middlewares.auth import admin_required, login_required


def create_task_routes(task_controller):
    bp = Blueprint("tasks", __name__)

    @bp.route("/tasks", methods=["GET"])
    @admin_required
    def get_tasks():
        return jsonify(task_controller.list_tasks()), 200

    @bp.route("/tasks/<int:task_id>", methods=["GET"])
    @login_required
    def get_task(task_id):
        return jsonify(task_controller.get_task(task_id, g.current_user)), 200

    @bp.route("/tasks", methods=["POST"])
    @login_required
    def create_task():
        data = request.get_json(silent=True)
        return jsonify(task_controller.create_task(data, g.current_user)), 201

    @bp.route("/tasks/<int:task_id>", methods=["PUT"])
    @login_required
    def update_task(task_id):
        data = request.get_json(silent=True)
        return jsonify(task_controller.update_task(task_id, data, g.current_user)), 200

    @bp.route("/tasks/<int:task_id>", methods=["DELETE"])
    @login_required
    def delete_task(task_id):
        return jsonify(task_controller.delete_task(task_id, g.current_user)), 200

    @bp.route("/tasks/search", methods=["GET"])
    @admin_required
    def search_tasks():
        return jsonify(task_controller.search_tasks(request.args)), 200

    @bp.route("/tasks/stats", methods=["GET"])
    @admin_required
    def task_stats():
        return jsonify(task_controller.stats()), 200

    return bp
