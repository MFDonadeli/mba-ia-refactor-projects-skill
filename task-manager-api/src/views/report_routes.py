from flask import Blueprint, g, jsonify

from src.middlewares.auth import admin_required, login_required


def create_report_routes(report_controller):
    bp = Blueprint("reports", __name__)

    @bp.route("/reports/summary", methods=["GET"])
    @admin_required
    def summary_report():
        return jsonify(report_controller.summary()), 200

    @bp.route("/reports/user/<int:user_id>", methods=["GET"])
    @login_required
    def user_report(user_id):
        return jsonify(report_controller.user_report(user_id, g.current_user)), 200

    return bp
