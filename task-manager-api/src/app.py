"""Composition root: monta a aplicação, suas dependências e rotas."""
import logging

from flask import Flask
from flask_cors import CORS

from src.config.settings import Settings
from src.controllers.category_controller import CategoryController
from src.controllers.report_controller import ReportController
from src.controllers.task_controller import TaskController
from src.controllers.user_controller import UserController
from src.database import init_db
from src.middlewares.error_handler import register_error_handlers
from src.services.notification_service import NotificationService
from src.services.token_service import TokenService
from src.views.category_routes import create_category_routes
from src.views.report_routes import create_report_routes
from src.views.system_routes import create_system_routes
from src.views.task_routes import create_task_routes
from src.views.user_routes import create_user_routes

logger = logging.getLogger(__name__)


def configure_logging(level):
    logging.basicConfig(level=level, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")


def create_app(config_object=Settings):
    app = Flask(__name__)
    app.config.from_object(config_object)
    configure_logging(app.config["LOG_LEVEL"])
    if not app.config.get("SECRET_KEY_FROM_ENV"):
        logger.warning("SECRET_KEY não definida: usando chave aleatória (tokens expiram ao reiniciar)")

    CORS(app, origins=app.config["CORS_ORIGINS"])
    register_error_handlers(app)

    token_service = TokenService(app.config["SECRET_KEY"], app.config["TOKEN_MAX_AGE_SECONDS"])
    notification_service = NotificationService(
        host=app.config["SMTP_HOST"],
        port=app.config["SMTP_PORT"],
        user=app.config["SMTP_USER"],
        password=app.config["SMTP_PASSWORD"],
    )
    app.extensions["token_service"] = token_service

    app.register_blueprint(create_system_routes())
    app.register_blueprint(create_task_routes(TaskController(notification_service)))
    app.register_blueprint(create_user_routes(UserController(token_service)))
    app.register_blueprint(create_report_routes(ReportController()))
    app.register_blueprint(create_category_routes(CategoryController()))

    init_db(app)
    return app
