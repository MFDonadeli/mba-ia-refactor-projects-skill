"""Configuração da aplicação, lida de variáveis de ambiente.

Os valores padrão servem apenas para desenvolvimento local e reproduzem o
comportamento original (porta 5000, banco loja.db).
"""
import os

AMBIENTE_PRODUCAO = "producao"


def _bool_env(nome, padrao="false"):
    return os.environ.get(nome, padrao).strip().lower() in ("1", "true", "yes", "on")


class Settings:
    APP_ENV = os.environ.get("APP_ENV", "desenvolvimento")
    DEBUG = _bool_env("FLASK_DEBUG")
    HOST = os.environ.get("HOST", "0.0.0.0")
    PORT = int(os.environ.get("PORT", "5000"))
    DATABASE_PATH = os.environ.get("DATABASE_PATH", "loja.db")
    # Vazio = gerado aleatoriamente no boot (ver src/app.py); obrigatório em produção.
    SECRET_KEY = os.environ.get("SECRET_KEY", "")
    TOKEN_MAX_AGE_SECONDS = int(os.environ.get("TOKEN_MAX_AGE_SECONDS", "3600"))
    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*")
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "DEBUG" if DEBUG else "INFO")
    API_VERSION = "1.0.0"
