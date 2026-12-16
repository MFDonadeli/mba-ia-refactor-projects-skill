"""Acesso a dados de produtos."""

CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")
CATEGORIA_PADRAO = "geral"

COLUNAS = "id, nome, descricao, preco, estoque, categoria, ativo, criado_em"


def _para_dict(row):
    return {
        "id": row["id"],
        "nome": row["nome"],
        "descricao": row["descricao"],
        "preco": row["preco"],
        "estoque": row["estoque"],
        "categoria": row["categoria"],
        "ativo": row["ativo"],
        "criado_em": row["criado_em"],
    }


class ProdutoModel:
    def __init__(self, get_connection):
        self._conn = get_connection

    def listar(self):
        rows = self._conn().execute(f"SELECT {COLUNAS} FROM produtos").fetchall()
        return [_para_dict(row) for row in rows]

    def buscar_por_id(self, produto_id):
        row = self._conn().execute(f"SELECT {COLUNAS} FROM produtos WHERE id = ?", (produto_id,)).fetchone()
        return _para_dict(row) if row else None

    def buscar_por_ids(self, produto_ids):
        """Devolve {id: produto} em uma única query."""
        ids = list(set(produto_ids))
        if not ids:
            return {}
        marcadores = ", ".join("?" for _ in ids)
        rows = self._conn().execute(
            f"SELECT {COLUNAS} FROM produtos WHERE id IN ({marcadores})", ids
        ).fetchall()
        return {row["id"]: _para_dict(row) for row in rows}

    def pesquisar(self, termo=None, categoria=None, preco_min=None, preco_max=None):
        query = f"SELECT {COLUNAS} FROM produtos WHERE 1=1"
        params = []
        if termo:
            query += " AND (nome LIKE ? OR descricao LIKE ?)"
            params.extend([f"%{termo}%", f"%{termo}%"])
        if categoria:
            query += " AND categoria = ?"
            params.append(categoria)
        if preco_min is not None:
            query += " AND preco >= ?"
            params.append(preco_min)
        if preco_max is not None:
            query += " AND preco <= ?"
            params.append(preco_max)
        rows = self._conn().execute(query, params).fetchall()
        return [_para_dict(row) for row in rows]

    def criar(self, nome, descricao, preco, estoque, categoria):
        conexao = self._conn()
        with conexao:
            cursor = conexao.execute(
                "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
                (nome, descricao, preco, estoque, categoria),
            )
        return cursor.lastrowid

    def atualizar(self, produto_id, nome, descricao, preco, estoque, categoria):
        conexao = self._conn()
        with conexao:
            cursor = conexao.execute(
                "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
                (nome, descricao, preco, estoque, categoria, produto_id),
            )
        return cursor.rowcount > 0

    def deletar(self, produto_id):
        conexao = self._conn()
        with conexao:
            cursor = conexao.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
        return cursor.rowcount > 0

    def contar(self):
        return self._conn().execute("SELECT COUNT(*) FROM produtos").fetchone()[0]
