"""Composition root: monta a aplicação, injeta dependências e registra rotas."""
import logging
import secrets

from flask import Flask
from flask_cors import CORS

from src import database
from src.config.settings import AMBIENTE_PRODUCAO, Settings
from src.controllers.pedido_controller import PedidoController
from src.controllers.produto_controller import ProdutoController
from src.controllers.relatorio_controller import RelatorioController
from src.controllers.sistema_controller import SistemaController
from src.controllers.usuario_controller import UsuarioController
from src.middlewares.auth import EXTENSAO_TOKEN
from src.middlewares.error_handler import register_error_handlers
from src.models.manutencao_model import ManutencaoModel
from src.models.pedido_model import PedidoModel
from src.models.produto_model import ProdutoModel
from src.models.usuario_model import UsuarioModel
from src.seed import seed
from src.services.notification_service import NotificationService
from src.services.token_service import TokenService
from src.views.pedido_routes import create_pedido_blueprint
from src.views.produto_routes import create_produto_blueprint
from src.views.relatorio_routes import create_relatorio_blueprint
from src.views.sistema_routes import create_sistema_blueprint
from src.views.usuario_routes import create_usuario_blueprint

logger = logging.getLogger(__name__)


def _configurar_logging(settings):
    logging.basicConfig(
        level=settings.LOG_LEVEL,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def _resolver_secret_key(settings):
    if settings.SECRET_KEY:
        return settings.SECRET_KEY
    if settings.APP_ENV == AMBIENTE_PRODUCAO:
        raise RuntimeError("SECRET_KEY é obrigatória em produção")
    logger.warning("SECRET_KEY não definida: usando chave aleatória (tokens expiram ao reiniciar)")
    return secrets.token_hex(32)


def create_app(settings=Settings):
    _configurar_logging(settings)

    app = Flask(__name__)
    app.config.from_object(settings)
    app.config["SECRET_KEY"] = _resolver_secret_key(settings)
    CORS(app, origins=settings.CORS_ORIGINS)

    database.init_app(app)
    register_error_handlers(app)

    with app.app_context():
        conexao = database.get_db()
        database.create_schema(conexao)
        seed(conexao, incluir_contas_teste=settings.APP_ENV != AMBIENTE_PRODUCAO)

    token_service = TokenService(app.config["SECRET_KEY"], settings.TOKEN_MAX_AGE_SECONDS)
    app.extensions[EXTENSAO_TOKEN] = token_service

    produto_model = ProdutoModel(database.get_db)
    usuario_model = UsuarioModel(database.get_db)
    pedido_model = PedidoModel(database.get_db)
    manutencao_model = ManutencaoModel(database.get_db)

    info_app = {"versao": settings.API_VERSION, "ambiente": settings.APP_ENV, "debug": settings.DEBUG}

    app.register_blueprint(create_sistema_blueprint(
        SistemaController(produto_model, usuario_model, pedido_model, manutencao_model, info_app)
    ))
    app.register_blueprint(create_produto_blueprint(ProdutoController(produto_model)))
    app.register_blueprint(create_usuario_blueprint(UsuarioController(usuario_model, token_service)))
    app.register_blueprint(create_pedido_blueprint(
        PedidoController(pedido_model, produto_model, NotificationService())
    ))
    app.register_blueprint(create_relatorio_blueprint(RelatorioController(pedido_model)))
    return app
