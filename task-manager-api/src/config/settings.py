"""Configuração da aplicação, lida de variáveis de ambiente (ver .env.example)."""
import os
import secrets

from dotenv import load_dotenv

load_dotenv()


def _env_bool(name, default="false"):
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes")


APP_ENV = os.environ.get("APP_ENV", "development")
IS_PRODUCTION = APP_ENV == "production"

_secret_key = os.environ.get("SECRET_KEY")
if not _secret_key:
    if IS_PRODUCTION:
        raise RuntimeError("SECRET_KEY é obrigatória em produção")
    # Chave aleatória só para desenvolvimento: tokens deixam de valer ao reiniciar.
    _secret_key = secrets.token_hex(32)


class Settings:
    APP_ENV = APP_ENV
    SECRET_KEY = _secret_key
    SECRET_KEY_FROM_ENV = bool(os.environ.get("SECRET_KEY"))
    DEBUG = _env_bool("FLASK_DEBUG")
    HOST = os.environ.get("HOST", "0.0.0.0")
    PORT = int(os.environ.get("PORT", "5000"))
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "DEBUG" if DEBUG else "INFO").upper()

    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///tasks.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SEED_ON_EMPTY_DB = _env_bool("SEED_ON_EMPTY_DB", "true")

    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*")
    TOKEN_MAX_AGE_SECONDS = int(os.environ.get("TOKEN_MAX_AGE_SECONDS", "3600"))

    SMTP_HOST = os.environ.get("SMTP_HOST", "")
    SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
    SMTP_USER = os.environ.get("SMTP_USER", "")
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
