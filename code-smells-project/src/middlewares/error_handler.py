"""Erros de domínio e tratamento centralizado de exceções."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

logger = logging.getLogger(__name__)

MENSAGEM_ERRO_INTERNO = "Erro interno do servidor"


class AppError(Exception):
    status_code = 400

    def __init__(self, message):
        super().__init__(message)
        self.message = message


class ValidationError(AppError):
    status_code = 400


class UnauthorizedError(AppError):
    status_code = 401


class ForbiddenError(AppError):
    status_code = 403


class NotFoundError(AppError):
    status_code = 404


def _resposta_erro(mensagem, status_code):
    # Mesmo formato de erro usado pela API: {"erro": ..., "sucesso": false}
    return jsonify({"erro": mensagem, "sucesso": False}), status_code


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        return _resposta_erro(err.message, err.status_code)

    @app.errorhandler(HTTPException)
    def handle_http_error(err):
        return _resposta_erro(err.description or err.name, err.code)

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        logger.exception("Erro inesperado")
        return _resposta_erro(MENSAGEM_ERRO_INTERNO, 500)
