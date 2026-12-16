"""Fluxo e regras de usuários e autenticação."""
import logging

from werkzeug.security import check_password_hash, generate_password_hash

from src.controllers.autorizacao import garantir_proprio_usuario_ou_admin
from src.middlewares.error_handler import NotFoundError, UnauthorizedError, ValidationError
from src.validators.usuario_validator import validar_cadastro, validar_login

logger = logging.getLogger(__name__)


class UsuarioController:
    def __init__(self, usuario_model, token_service):
        self._usuarios = usuario_model
        self._tokens = token_service

    def listar(self):
        return {"dados": self._usuarios.listar(), "sucesso": True}, 200

    def buscar(self, usuario_id, usuario_atual):
        garantir_proprio_usuario_ou_admin(usuario_atual, usuario_id)
        usuario = self._usuarios.buscar_por_id(usuario_id)
        if not usuario:
            raise NotFoundError("Usuário não encontrado")
        return {"dados": usuario, "sucesso": True}, 200

    def criar(self, dados):
        cadastro = validar_cadastro(dados)
        if self._usuarios.email_existe(cadastro["email"]):
            raise ValidationError("Email já cadastrado")
        usuario_id = self._usuarios.criar(
            cadastro["nome"], cadastro["email"], generate_password_hash(cadastro["senha"])
        )
        logger.info("Usuário criado com ID %s", usuario_id)
        return {"dados": {"id": usuario_id}, "sucesso": True}, 201

    def login(self, dados):
        credenciais = validar_login(dados)
        usuario = self._usuarios.buscar_credenciais_por_email(credenciais["email"])
        if not usuario or not check_password_hash(usuario["senha"], credenciais["senha"]):
            logger.info("Tentativa de login falhou")
            raise UnauthorizedError("Email ou senha inválidos")

        logger.info("Login bem-sucedido do usuário %s", usuario["id"])
        dados_usuario = {
            "id": usuario["id"],
            "nome": usuario["nome"],
            "email": usuario["email"],
            "tipo": usuario["tipo"],
            "token": self._tokens.gerar(usuario),
        }
        return {"dados": dados_usuario, "sucesso": True, "mensagem": "Login OK"}, 200
