"""Validação de cadastro e login de usuários."""
import re

from src.middlewares.error_handler import ValidationError
from src.validators.common import exigir_objeto, is_non_empty_str

SENHA_MIN_CARACTERES = 6
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validar_cadastro(dados):
    exigir_objeto(dados)
    nome = dados.get("nome", "")
    email = dados.get("email", "")
    senha = dados.get("senha", "")

    if not (is_non_empty_str(nome) and is_non_empty_str(email) and is_non_empty_str(senha)):
        raise ValidationError("Nome, email e senha são obrigatórios")
    email = email.strip().lower()
    if not EMAIL_REGEX.match(email):
        raise ValidationError("Email inválido")
    if len(senha) < SENHA_MIN_CARACTERES:
        raise ValidationError(f"Senha deve ter pelo menos {SENHA_MIN_CARACTERES} caracteres")
    return {"nome": nome.strip(), "email": email, "senha": senha}


def validar_login(dados):
    mensagem = "Email e senha são obrigatórios"
    exigir_objeto(dados, mensagem)
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not (is_non_empty_str(email) and is_non_empty_str(senha)):
        raise ValidationError(mensagem)
    return {"email": email.strip().lower(), "senha": senha}
