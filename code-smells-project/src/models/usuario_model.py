"""Acesso a dados de usuários. A senha (hash) nunca sai deste módulo em respostas."""

TIPO_ADMIN = "admin"
TIPO_CLIENTE = "cliente"


def _para_dict(row):
    return {
        "id": row["id"],
        "nome": row["nome"],
        "email": row["email"],
        "tipo": row["tipo"],
        "criado_em": row["criado_em"],
    }


class UsuarioModel:
    def __init__(self, get_connection):
        self._conn = get_connection

    def listar(self):
        rows = self._conn().execute("SELECT id, nome, email, tipo, criado_em FROM usuarios").fetchall()
        return [_para_dict(row) for row in rows]

    def buscar_por_id(self, usuario_id):
        row = self._conn().execute(
            "SELECT id, nome, email, tipo, criado_em FROM usuarios WHERE id = ?", (usuario_id,)
        ).fetchone()
        return _para_dict(row) if row else None

    def buscar_credenciais_por_email(self, email):
        """Uso interno da autenticação: inclui o hash da senha."""
        row = self._conn().execute(
            "SELECT id, nome, email, tipo, senha FROM usuarios WHERE email = ?", (email,)
        ).fetchone()
        return dict(row) if row else None

    def email_existe(self, email):
        row = self._conn().execute("SELECT 1 FROM usuarios WHERE email = ?", (email,)).fetchone()
        return row is not None

    def criar(self, nome, email, senha_hash, tipo=TIPO_CLIENTE):
        conexao = self._conn()
        with conexao:
            cursor = conexao.execute(
                "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                (nome, email, senha_hash, tipo),
            )
        return cursor.lastrowid

    def contar(self):
        return self._conn().execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
