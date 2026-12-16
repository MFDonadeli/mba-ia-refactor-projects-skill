"""Dados iniciais (mesmos produtos e contas de teste do projeto original, senhas em hash)."""
import logging

from werkzeug.security import generate_password_hash

from src.models.usuario_model import TIPO_ADMIN, TIPO_CLIENTE

logger = logging.getLogger(__name__)

PRODUTOS_INICIAIS = [
    ("Notebook Gamer", "Notebook potente para jogos", 5999.99, 10, "informatica"),
    ("Mouse Wireless", "Mouse sem fio ergonômico", 89.90, 50, "informatica"),
    ("Teclado Mecânico", "Teclado mecânico RGB", 299.90, 30, "informatica"),
    ("Monitor 27''", "Monitor 27 polegadas 144hz", 1899.90, 15, "informatica"),
    ("Headset Gamer", "Headset com microfone", 199.90, 25, "informatica"),
    ("Cadeira Gamer", "Cadeira ergonômica", 1299.90, 8, "moveis"),
    ("Webcam HD", "Webcam 1080p", 249.90, 20, "informatica"),
    ("Hub USB", "Hub USB 3.0 7 portas", 79.90, 40, "informatica"),
    ("SSD 1TB", "SSD NVMe 1TB", 449.90, 35, "informatica"),
    ("Camiseta Dev", "Camiseta estampa código", 59.90, 100, "vestuario"),
]

# Contas de teste para desenvolvimento local (não criadas quando APP_ENV=producao).
USUARIOS_INICIAIS = [
    ("Admin", "admin@loja.com", "admin123", TIPO_ADMIN),
    ("João Silva", "joao@email.com", "123456", TIPO_CLIENTE),
    ("Maria Santos", "maria@email.com", "senha123", TIPO_CLIENTE),
]

PREFIXOS_HASH = ("scrypt:", "pbkdf2:")


def seed(conexao, incluir_contas_teste=True):
    """Popula o banco vazio. Mesma condição do original: só se não houver produtos.

    As contas de teste só são criadas fora de produção.
    """
    total_produtos = conexao.execute("SELECT COUNT(*) FROM produtos").fetchone()[0]
    if total_produtos == 0:
        conexao.executemany(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            PRODUTOS_INICIAIS,
        )
        if incluir_contas_teste:
            conexao.executemany(
                "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                [(nome, email, generate_password_hash(senha), tipo) for nome, email, senha, tipo in USUARIOS_INICIAIS],
            )
        conexao.commit()
        logger.info("Banco populado com dados iniciais")
    _migrar_senhas_em_texto_puro(conexao)


def _migrar_senhas_em_texto_puro(conexao):
    """Converte senhas gravadas em texto puro por versões antigas em hash."""
    usuarios = conexao.execute("SELECT id, senha FROM usuarios").fetchall()
    pendentes = [
        (generate_password_hash(usuario["senha"]), usuario["id"])
        for usuario in usuarios
        if usuario["senha"] and not usuario["senha"].startswith(PREFIXOS_HASH)
    ]
    if pendentes:
        conexao.executemany("UPDATE usuarios SET senha = ? WHERE id = ?", pendentes)
        conexao.commit()
        logger.warning("%d senha(s) em texto puro convertida(s) para hash", len(pendentes))
