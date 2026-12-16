"""Operações de manutenção do banco (uso administrativo)."""

# Ordem respeita as dependências entre as tabelas.
TABELAS_RESET = ("itens_pedido", "pedidos", "produtos", "usuarios")


class ManutencaoModel:
    def __init__(self, get_connection):
        self._conn = get_connection

    def apagar_todos_os_dados(self):
        conexao = self._conn()
        with conexao:
            for tabela in TABELAS_RESET:
                conexao.execute(f"DELETE FROM {tabela}")  # nomes fixos, sem entrada externa
