"""Instância do ORM e inicialização do banco (tabelas + dados iniciais)."""
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def init_db(app):
    """Liga o ORM ao app, cria as tabelas e popula o banco se estiver vazio."""
    db.init_app(app)
    with app.app_context():
        db.create_all()
        if app.config.get("SEED_ON_EMPTY_DB"):
            from src.seed import seed_if_empty

            seed_if_empty()
