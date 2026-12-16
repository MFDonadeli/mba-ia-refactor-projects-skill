/refactor-arch

  Read 1 file, ran 2 shell commands

================================
PHASE 1: PROJECT ANALYSIS

Language:      Python
Framework:     Flask 3.1.1
Dependencies:  flask-cors 5.0.1, sqlite3 (stdlib)
Database:      SQLite (loja.db) via SQL puro (sqlite3.connect), sem ORM; schema e seed criados automaticamente em get_db()
Domain:        E-commerce / loja virtual — produtos, usuários, pedidos e itens de pedido, com relatório de vendas
Architecture:  Monolito sem camadas — os nomes models.py/controllers.py não separam camadas: cada arquivo cobre todos os domínios; controllers.py mistura validação, regras, notificações e SQL (health); models.py mistura SQL, regras de negócio (estoque, desconto) e formatação; app.py tem rotas com SQL direto
Source files:  4 files analyzed (app.py, controllers.py, database.py, models.py)
DB tables:     produtos, usuarios, pedidos, itens_pedido
Run command:   python app.py (porta 5000) — seed automático no primeiro boot
Endpoints:     19 endpoints
  GET    /
  GET    /health
  GET    /produtos
  GET    /produtos/busca            (query: q, categoria, preco_min, preco_max)
  GET    /produtos/int:id
  POST   /produtos                  (body: nome, descricao, preco, estoque, categoria)
  PUT    /produtos/int:id         (body: nome, descricao, preco, estoque, categoria)
  DELETE /produtos/int:id
  GET    /usuarios
  GET    /usuarios/int:id
  POST   /usuarios                  (body: nome, email, senha)
  POST   /login                     (body: email, senha)
  POST   /pedidos                   (body: usuario_id, itens[{produto_id, quantidade}])
  GET    /pedidos
  GET    /pedidos/usuario/int:usuario_id
  PUT    /pedidos/int:pedido_id/status   (body: status)
  GET    /relatorios/vendas
  POST   /admin/reset-db
  POST   /admin/query               (body: sql)

================================
ARCHITECTURE AUDIT REPORT

Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code                                                                  Date:    2026-12-15
                                                                                                          Summary
                                                                                                          CRITICAL: 5 | HIGH: 2 | MEDIUM: 3 | LOW: 2
Total: 12 findings                                                                                        
Findings                                                                                                  
F01 [CRITICAL] SQL Injection / execução de SQL arbitrário (AP01)                                          
File: app.py:59-78, models.py:28, 48-49, 58-60, 68, 92, 110, 127-128, 140, 149-150, 155, 158-160, 164-165,192, 220, 224, 280, 289-299
Description: Quase todas as queries montam a string concatenando dados do cliente, ex: "SELECT * FROM usuaemail = '" + email + "' AND senha = '" + senha + "'" (models.py:110) e " AND (nome LIKE '%" + termo + "%' ..."
(models.py:291). Além disso, POST /admin/query (app.py:59-78) executa qualquer SQL vindo do body          (cursor.execute(query), linha 69).
Impact: Dá para entrar como qualquer usuário com ' OR '1'='1' -- no login, ler a tabela usuarios inteira pprodutos, e apagar ou alterar qualquer tabela pelo /admin/query.
Recommendation: Usar placeholders ? com parâmetros em todas as queries e remover a execução de SQL arbitrárestringi-la a admin autenticado) — Playbook: P01
                                                                                                          F02 [CRITICAL] Segredos hardcoded ou expostos (AP02)
                                                                                                          File: app.py:7, 8, 88, controllers.py:285-289
Description: SECRET_KEY = "minha-chave-super-secreta-123" fixo no código (app.py:7), DEBUG = True (app.py:app.run(..., debug=True) com host="0.0.0.0" (app.py:88). O GET /health devolve a própria secret_key, debug: True e
db_path na resposta (controllers.py:286-289).                                                             Impact: Qualquer cliente lê a chave secreta pelo health check e pode forjar sessões e tokens. O debugger do Werkzeug
exposto na rede permite execução remota de código.                                                        Recommendation: Ler SECRET_KEY, DEBUG, porta e caminho do banco de variáveis de ambiente (módulo de config) e tirar os
dados sensíveis da resposta do /health — Playbook: P02                                                    
F03 [CRITICAL] Senha insegura (AP03)                                                                      
File: database.py:31, 75-79, models.py:83, 99, 110, 127-128                                               Description: As senhas são gravadas em texto puro (models.py:127-128) e comparadas em texto puro no SQL
(models.py:110). O seed cria senhas fixas e fracas ("admin123", "123456", database.py:76-78). get_todos_usget_usuario_por_id incluem "senha": row["senha"] no retorno (models.py:83, 99), então GET /usuarios devolve as senhas.
Impact: Qualquer cliente obtém as senhas de todos os usuários, inclusive a do admin. Um vazamento do bancocredenciais na hora.
Recommendation: Gerar hash com werkzeug.security.generate_password_hash/check_password_hash, migrar o seedtirar senha de toda serialização — Playbook: P03
                                                                                                          F04 [CRITICAL] Endpoint sensível sem autenticação/autorização (AP04)
                                                                                                          File: app.py:14-16, 18-19, 24, 26, 28, 47-57, 59-78, controllers.py:176-180
Description: POST /admin/reset-db (apaga todas as tabelas) e POST /admin/query não têm nenhuma checagem. Ce apagar produtos, listar usuários e todos os pedidos, mudar status de pedido e ver o relatório de vendas também são
públicos. O login (controllers.py:176-180) não emite nenhuma credencial verificável: só devolve os dados dImpact: Qualquer pessoa pode apagar o banco inteiro, executar SQL, mudar preços e status de pedidos e ler dados de
todos os clientes.                                                                                        Recommendation: O login passa a emitir um token assinado (com expiração); um decorator @login_required/@admin_required
protege as rotas administrativas e de escrita — Playbook: P04                                             
F05 [CRITICAL] God Class / God File (AP05)                                                                
File: models.py:1-314, controllers.py:1-292, app.py:1-88                                                  Description: models.py (314 linhas) cobre produtos, usuários, pedidos e relatórios, e mistura acesso a banco, regra de
negócio (checagem de estoque em 139-146, faixas de desconto em 256-262) e formatação de resposta (dicts morepetidos em 12-21, 31-40, 304-313). controllers.py (292 linhas) concentra os handlers de todos os domínios, com
validação, notificações, formatação JSON e SQL direto (264-292). app.py define rotas e também contém handl(47-78).
Impact: Não é possível testar nenhuma regra em isolamento, e qualquer mudança em um domínio mexe em arquivcompartilhados por todos.
Recommendation: Separar por domínio em models (dados), controllers (regras), routes (blueprints), com um capp factory — Playbook: P05
                                                                                                          F06 [HIGH] Regra de negócio na camada de rotas (AP06)
                                                                                                          File: app.py:47-57, 59-78, controllers.py:24-62, 188-220, 237-255, 264-292
Description: Os handlers registrados como rotas executam SQL direto (reset-db, admin/query, health_check cqueries). criar_produto tem 39 linhas de validação e regra. criar_pedido dispara as "notificações" de email, SMS e push
(208-210). atualizar_status_pedido decide as ações de cada status (247-250).                              Impact: As regras (notificar, validar categoria, resetar banco) não podem ser reutilizadas nem testadas sem subir o
servidor HTTP.                                                                                            Recommendation: Deixar as rotas finas (parse do request → controller → resposta) e mover regras e acesso a dados para
controllers/models — Playbook: P06                                                                        
F07 [HIGH] Estado global mutável / acoplamento sem injeção de dependência (AP07)                          
File: database.py:4-5, 7-10, models.py:1, 5, 25, 44, 55, 66, 73, 90, 106, 123, 134, 172, 204, 236, 276, 28controllers.py:3, 266, app.py:4, 49, 66
Description: A conexão é uma variável global (db_connection = None) alterada com global db_connection e abcheck_same_thread=False (database.py:10). Ela é compartilhada entre todas as threads e requisições. Todas as funções
chamam get_db() diretamente, e o caminho "loja.db" está fixo (database.py:5).                             Impact: Requisições concorrentes dividem a mesma conexão e as mesmas transações, o que pode gerar commits parciais e
race conditions. Também não dá para trocar o banco nos testes.                                            Recommendation: Usar uma conexão por requisição (flask.g + teardown_appcontext), com o caminho do banco vindo do
config, injetada pelo app factory — Playbook: P07                                                         
F08 [MEDIUM] Query N+1 (AP08)                                                                             
File: models.py:139-146, 154-166, 177-200, 209-232, 239-254, controllers.py:269-274                       Description: get_pedidos_usuario e get_todos_pedidos fazem uma query de itens por pedido (linhas 188 e 220) e uma query
de produto por item (192 e 224), usando cursor2 e cursor3. criar_pedido busca o mesmo produto duas vezes pe 155). relatorio_vendas faz 5 queries COUNT/SUM separadas, e o health check faz mais 3.
Impact: Listar N pedidos com M itens custa 1 + N + N·M queries, então o endpoint fica mais lento conforme crescem.
Recommendation: Usar JOIN entre pedidos, itens_pedido e produtos agrupado em memória, buscar os produtos dlote (WHERE id IN (...)) e trocar os COUNTs por um SUM(CASE ...)/GROUP BY status — Playbook: P08
                                                                                                          F09 [MEDIUM] Validação ausente, duplicada ou inconsistente (AP10)
                                                                                                          File: controllers.py:26-54, 66-90, 118-121, 148-158, 169-171, 195-201, 239-242, app.py:61-62
Description: As validações de produto são copiadas entre criar e atualizar, e a cópia de atualizar não chenome nem categoria (66-90 vs 26-54). preco < 0 não confere o tipo, então uma string gera TypeError e 500. login e
atualizar_status_pedido chamam dados.get sem checar se dados é None (170, 240), e o mesmo vale para app.pydo pedido não são validados (produto_id ausente vira KeyError; quantidade negativa ou zero é aceita e aumenta o
estoque). float(preco_min) sem tratamento gera 500 (119). Não há checagem de email duplicado nem de formatImpact: Entrada inválida derruba a requisição com 500 ou grava dados inconsistentes, como estoque inflado por
quantidade negativa.                                                                                      Recommendation: Criar um módulo de validação único por entidade, usado em criar e atualizar, que devolve 400 com
mensagem clara — Playbook: P10                                                                            
F10 [MEDIUM] Tratamento de erro genérico, disperso ou ignorado (AP11)                                     
File: controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186, 218226-227, 234-235, 254-255, 261-262, 291-292, app.py:77-78
Description: Todas as funções repetem except Exception as e: return jsonify({"erro": str(e)}), 500, devolvmensagem interna da exceção para o cliente. Isso aparece 16 vezes em controllers.py e mais uma em app.py.
Impact: Detalhes internos (SQL, nomes de tabelas, stack) vazam para o cliente, o código repetido se espalhlado e as falhas não são registradas de forma adequada.
Recommendation: Registrar um error handler central (@app.errorhandler) com exceções de domínio (NotFound, ValidationError) e uma resposta 500 genérica com log — Playbook: P11

F11 [LOW] Legibilidade: magic numbers e nomes ruins (AP12)                                                             
File: models.py:187, 191, 193, 219, 223, 225, 257-262, controllers.py:14, 47-50, 52, 56, 64, 98, 136, 160, 242, 247,   249
Description: As faixas de desconto (> 10000, * 0.1, > 5000, * 0.05, > 1000, * 0.02) estão soltas no código. Os limites 2/200 do nome e as listas literais de categorias e de status também. Há nomes sem significado (cursor2, cursor3, prod)
e o built-in id usado como parâmetro e variável.
Impact: As regras de negócio ficam escondidas no meio do código e são fáceis de divergir entre arquivos.
Recommendation: Criar constantes nomeadas (CATEGORIAS_VALIDAS, STATUS_PEDIDO, FAIXAS_DESCONTO) e renomear as variáveis
— Playbook: P12

F12 [LOW] Higiene: código morto e print no lugar de logging (AP13)

File: models.py:2, database.py:2, app.py:56, 83-86, controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219,
248, 250, 268
Description: Há imports nunca usados (import sqlite3 em models.py:2, import os em database.py:2). Eventos e erros são
registrados com print, incluindo o email do usuário em login e cadastro (161, 179, 182). O SELECT 1 em
controllers.py:268 é redundante.
Impact: Os logs saem sem nível nem destino configurável e com dados pessoais, e o código morto atrapalha a leitura.
Recommendation: Configurar o logging com níveis, tirar dados pessoais das mensagens e remover os imports e o código
mortos — Playbook: P13

Deprecated APIs

Nenhuma API deprecated detectada.

┌───────────┬────────────┬────────────────────┐
│ File:line │ Deprecated │ Modern replacement │
├───────────┼────────────┼────────────────────┤
│ —         │ —          │ —                  │
└───────────┴────────────┴────────────────────┘

Refactoring Plan (Phase 3 preview)

- Target architecture: MVC completo (o projeto é um monolito sem camadas)
- Main changes:
  - App factory com config.py lendo variáveis de ambiente (SECRET_KEY, DEBUG, DATABASE_PATH, PORT) e conexão por
    requisição via flask.g
  - Models por domínio (produto, usuario, pedido) só com SQL parametrizado; pedidos com JOIN e relatório com agregação
    única
  - Controllers por domínio com as regras (estoque, desconto, notificações) e validadores centralizados
  - Routes em blueprints finos, mantendo os mesmos paths e o mesmo formato {"dados", "sucesso", ...}
  - Senhas com hash, senha removida das respostas, login emitindo token assinado e decorators
    login_required/admin_required nas rotas sensíveis
  - Error handler central, logging no lugar de print, e remoção de app.py/controllers.py/models.py/database.py antigos
    (o comando continua python app.py)
- Endpoints to preserve: 19 (inventário da Fase 1)

================================
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]

Cogitated for 1m 15s · done 9:00 PM

❯ y

  Read 1 file, ran 2 shell commands

Now I'll write a probe script that hits every endpoint, then run it against the original app as the baseline.

  Made 1 scratchpad edit +79, ran 2 shell commands

Baseline captured: with the original code running on port 5050 (5000 is taken by macOS AirPlay), all 19 endpoints
respond. Now writing the new structure.

⏺ Bash(mkdir -p src/config src/models src/controllers src/views src/middlewares src/validators src/services && touch
      src/__init__.py src/config/__init__.py src/models/…)
Created src/__init__.py
Created src/config/__init__.py
Created src/models/__init__.py
Created src/controllers/__init__.py
Created src/views/__init__.py
… +3 files changed
src/middlewares/__init__.py
src/validators/__init__.py
src/services/__init__.py
(files that changed while this command ran, by the command or by another process; a convenience view, not a
review or audit of the command)

⏺ Write(src/config/settings.py)
Wrote 26 lines to src/config/settings.py
"""Configuração da aplicação, lida de variáveis de ambiente.

Os valores padrão servem apenas para desenvolvimento local e reproduzem o
comportamento original (porta 5000, banco loja.db).
"""
import os

AMBIENTE_PRODUCAO = "producao"

… +17 lines

⏺ Write(src/database.py)
Wrote 71 lines to src/database.py
"""Conexão SQLite por requisição e criação do schema."""
import sqlite3

from flask import current_app, g

SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS produtos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
… +61 lines

⏺ Write(src/seed.py)
Wrote 61 lines to src/seed.py
"""Dados iniciais (mesmos produtos e contas de teste do projeto original, senhas em hash)."""
import logging

from werkzeug.security import generate_password_hash

from src.models.usuario_model import TIPO_ADMIN, TIPO_CLIENTE

logger = logging.getLogger(__name__)

PRODUTOS_INICIAIS = [
… +51 lines

⏺ Write(src/models/produto_model.py)
Wrote 88 lines to src/models/produto_model.py
"""Acesso a dados de produtos."""

CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")
CATEGORIA_PADRAO = "geral"

COLUNAS = "id, nome, descricao, preco, estoque, categoria, ativo, criado_em"


def _para_dict(row):
    return {
… +78 lines

⏺ Write(src/models/usuario_model.py)
Wrote 52 lines to src/models/usuario_model.py
"""Acesso a dados de usuários. A senha (hash) nunca sai deste módulo em respostas."""

TIPO_ADMIN = "admin"
TIPO_CLIENTE = "cliente"


def _para_dict(row):
    return {
        "id": row["id"],
        "nome": row["nome"],
… +42 lines

⏺ Write(src/models/pedido_model.py)
Wrote 122 lines to src/models/pedido_model.py
"""Acesso a dados de pedidos e itens de pedido."""

STATUS_PENDENTE = "pendente"
STATUS_APROVADO = "aprovado"
STATUS_ENVIADO = "enviado"
STATUS_ENTREGUE = "entregue"
STATUS_CANCELADO = "cancelado"
STATUS_VALIDOS = (STATUS_PENDENTE, STATUS_APROVADO, STATUS_ENVIADO, STATUS_ENTREGUE, STATUS_CANCELADO)

PRODUTO_DESCONHECIDO = "Desconhecido"
… +112 lines

⏺ Bash(python3 - <<'EOF'
      p='src/models/pedido_model.py'…)
        ).fetchone()
        return dict(row)
… +2 lines
Updated src/models/pedido_model.py -7

    def contar(self):
        return self._conn().execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]

    def apagar_tudo(self):
        """Apaga pedidos, itens, produtos e usuários (reset administrativo)."""
        conexao = self._conn()
        with conexao:
            for tabela in ("itens_pedido", "pedidos", "produtos", "usuarios"):
                conexao.execute(f"DELETE FROM {tabela}")  # nomes fixos, sem entrada externa
Created src/models/manutencao_model.py +15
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

Next: the error handler, the auth middleware, and the services.

⏺ Write(src/middlewares/error_handler.py)
Wrote 53 lines to src/middlewares/error_handler.py
"""Erros de domínio e tratamento centralizado de exceções."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

logger = logging.getLogger(__name__)

MENSAGEM_ERRO_INTERNO = "Erro interno do servidor"
… +44 lines

⏺ Write(src/services/token_service.py)
Wrote 23 lines to src/services/token_service.py
"""Emissão e verificação de tokens assinados (itsdangerous, já incluído no Flask)."""
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

SALT_TOKEN = "auth-token"


class TokenInvalidoError(Exception):
    pass

… +14 lines

⏺ Write(src/services/notification_service.py)
Wrote 21 lines to src/services/notification_service.py
"""Integração de notificações (e-mail, SMS, push).

O projeto original apenas simulava os envios com print; aqui a simulação é
registrada em log. Trocar por um provedor real só exige mudar esta classe.
"""
import logging

logger = logging.getLogger(__name__)

… +12 lines

⏺ Write(src/middlewares/auth.py)
Wrote 36 lines to src/middlewares/auth.py
"""Autenticação (token Bearer) e autorização por papel."""
from functools import wraps

from flask import current_app, g, request

from src.middlewares.error_handler import ForbiddenError, UnauthorizedError
from src.models.usuario_model import TIPO_ADMIN
from src.services.token_service import TokenInvalidoError

PREFIXO_BEARER = "Bearer "
… +26 lines

⏺ Write(src/validators/common.py)
Wrote 24 lines to src/validators/common.py
"""Checagens de tipo reutilizadas pelos validators."""
from src.middlewares.error_handler import ValidationError


def is_number(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def is_int(valor):
    return isinstance(valor, int) and not isinstance(valor, bool)
… +14 lines

⏺ Write(src/validators/produto_validator.py)
Wrote 74 lines to src/validators/produto_validator.py
"""Validação de produtos, usada igualmente na criação e na atualização."""
from src.middlewares.error_handler import ValidationError
from src.models.produto_model import CATEGORIA_PADRAO, CATEGORIAS_VALIDAS
from src.validators.common import exigir_objeto, is_int, is_number

NOME_MIN_CARACTERES = 2
NOME_MAX_CARACTERES = 200
CAMPOS_OBRIGATORIOS = (
    ("nome", "Nome é obrigatório"),
    ("preco", "Preço é obrigatório"),
… +64 lines

⏺ Write(src/validators/usuario_validator.py)
Wrote 34 lines to src/validators/usuario_validator.py
"""Validação de cadastro e login de usuários."""
import re

from src.middlewares.error_handler import ValidationError
from src.validators.common import exigir_objeto, is_non_empty_str

SENHA_MIN_CARACTERES = 6
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

… +25 lines

⏺ Write(src/validators/pedido_validator.py)
Wrote 36 lines to src/validators/pedido_validator.py
"""Validação de pedidos e de mudança de status."""
from src.middlewares.error_handler import ValidationError
from src.models.pedido_model import STATUS_VALIDOS
from src.validators.common import exigir_objeto, is_positive_int


def validar_pedido(dados):
    exigir_objeto(dados)
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])
… +26 lines

⏺ Write(src/controllers/autorizacao.py)
Wrote 12 lines to src/controllers/autorizacao.py
"""Regra de acesso a dados de um usuário específico: o próprio usuário ou um admin."""
from src.middlewares.error_handler import ForbiddenError
from src.models.usuario_model import TIPO_ADMIN


def is_admin(usuario_atual):
    return usuario_atual.get("tipo") == TIPO_ADMIN


def garantir_proprio_usuario_ou_admin(usuario_atual, usuario_id):
… +2 lines

⏺ Write(src/controllers/produto_controller.py)
Wrote 51 lines to src/controllers/produto_controller.py
"""Fluxo e regras de produtos."""
import logging

from src.middlewares.error_handler import NotFoundError
from src.validators.produto_validator import validar_filtros_busca, validar_produto

logger = logging.getLogger(__name__)

MENSAGEM_NAO_ENCONTRADO = "Produto não encontrado"
… +42 lines

⏺ Write(src/controllers/usuario_controller.py)
Wrote 53 lines to src/controllers/usuario_controller.py
"""Fluxo e regras de usuários e autenticação."""
import logging

from werkzeug.security import check_password_hash, generate_password_hash

from src.controllers.autorizacao import garantir_proprio_usuario_ou_admin
from src.middlewares.error_handler import NotFoundError, UnauthorizedError, ValidationError
from src.validators.usuario_validator import validar_cadastro, validar_login

logger = logging.getLogger(__name__)
… +43 lines

⏺ Write(src/controllers/pedido_controller.py)
Wrote 78 lines to src/controllers/pedido_controller.py
"""Fluxo e regras de pedidos."""
import logging
from collections import defaultdict

from src.controllers.autorizacao import garantir_proprio_usuario_ou_admin
from src.middlewares.error_handler import NotFoundError, ValidationError
from src.models.pedido_model import STATUS_APROVADO, STATUS_CANCELADO, EstoqueInsuficienteError
from src.validators.pedido_validator import validar_pedido, validar_status

logger = logging.getLogger(__name__)
… +68 lines

⏺ Write(src/controllers/relatorio_controller.py)
Wrote 40 lines to src/controllers/relatorio_controller.py
"""Relatório de vendas e regra de desconto por faturamento."""

# Faturamento mínimo (exclusivo) → percentual de desconto, da maior faixa para a menor.
FAIXAS_DESCONTO = (
    (10000, 0.10),
    (5000, 0.05),
    (1000, 0.02),
)
CASAS_DECIMAIS = 2
… +31 lines

⏺ Write(src/controllers/sistema_controller.py)
Wrote 54 lines to src/controllers/sistema_controller.py
"""Índice da API, health check e operações administrativas."""
import logging

logger = logging.getLogger(__name__)

ENDPOINTS_PUBLICADOS = {
    "produtos": "/produtos",
    "usuarios": "/usuarios",
    "pedidos": "/pedidos",
    "login": "/login",
… +44 lines

Now the routes (one blueprint per resource), the composition root, and the entry point.

⏺ Bash(cd /Users/mfdonadeli/projects/MBA/mba-ia-refactor-projects-skill/code-smells-project/src/views && cat >
      produto_routes.py <<'EOF'
      """Rotas de produtos."""…)
 M app.py
D  controllers.py
D  database.py
… +3 lines
Created src/views/produto_routes.py +43
"""Rotas de produtos."""
from flask import Blueprint, jsonify, request

from src.middlewares.auth import admin_required


def create_produto_blueprint(controller):
    bp = Blueprint("produtos", __name__)

    @bp.get("/produtos")
    def listar_produtos():                                                                                          body, status = controller.listar()
        return jsonify(body), status                                                                        
    @bp.get("/produtos/busca")                                                                                  def buscar_produtos():
        body, status = controller.pesquisar(request.args)                                                           return jsonify(body), status
                                                                                                                @bp.get("/produtos/<int:produto_id>")
    def buscar_produto(produto_id):                                                                                 body, status = controller.buscar(produto_id)
        return jsonify(body), status                                                                        
    @bp.post("/produtos")                                                                                       @admin_required
    def criar_produto():                                                                                            body, status = controller.criar(request.get_json(silent=True))
        return jsonify(body), status                                                                        
    @bp.put("/produtos/<int:produto_id>")                                                                       @admin_required
    def atualizar_produto(produto_id):                                                                              body, status = controller.atualizar(produto_id, request.get_json(silent=True))
        return jsonify(body), status                                                                        
    @bp.delete("/produtos/<int:produto_id>")                                                                    @admin_required
    def deletar_produto(produto_id):                                                                                body, status = controller.deletar(produto_id)
… +3 lines                                                                                                       reated src/views/usuario_routes.py +32
"""Rotas de usuários e login."""                                                                            from flask import Blueprint, g, jsonify, request
                                                                                                            from src.middlewares.auth import admin_required, login_required
                                                                                                            
def create_usuario_blueprint(controller):                                                                       bp = Blueprint("usuarios", __name__)
                                                                                                                @bp.get("/usuarios")
    @admin_required                                                                                             def listar_usuarios():
        body, status = controller.listar()                                                                          return jsonify(body), status
                                                                                                                @bp.get("/usuarios/<int:usuario_id>")
    @login_required                                                                                             def buscar_usuario(usuario_id):
        body, status = controller.buscar(usuario_id, g.current_user)                                                return jsonify(body), status
                                                                                                                @bp.post("/usuarios")
    def criar_usuario():                                                                                            body, status = controller.criar(request.get_json(silent=True))
        return jsonify(body), status                                                                        
    @bp.post("/login")                                                                                          def login():
        body, status = controller.login(request.get_json(silent=True))                                              return jsonify(body), status
                                                                                                                return bp
Created src/views/pedido_routes.py +34                                                                           """Rotas de pedidos."""
from flask import Blueprint, g, jsonify, request                                                            
from src.middlewares.auth import admin_required, login_required                                             
                                                                                                            def create_pedido_blueprint(controller):
    bp = Blueprint("pedidos", __name__)                                                                     
    @bp.post("/pedidos")                                                                                        @login_required
    def criar_pedido():                                                                                             body, status = controller.criar(request.get_json(silent=True), g.current_user)
        return jsonify(body), status                                                                        
    @bp.get("/pedidos")                                                                                         @admin_required
    def listar_todos_pedidos():                                                                                     body, status = controller.listar()
        return jsonify(body), status                                                                        
    @bp.get("/pedidos/usuario/<int:usuario_id>")                                                                @login_required
    def listar_pedidos_usuario(usuario_id):                                                                         body, status = controller.listar_por_usuario(usuario_id, g.current_user)
        return jsonify(body), status                                                                        
    @bp.put("/pedidos/<int:pedido_id>/status")                                                                  @admin_required
    def atualizar_status_pedido(pedido_id):                                                                         body, status = controller.atualizar_status(pedido_id, request.get_json(silent=True))
        return jsonify(body), status                                                                        
    return bp                                                                                               reated src/views/relatorio_routes.py +16
"""Rotas de relatórios."""                                                                                  from flask import Blueprint, jsonify
                                                                                                            from src.middlewares.auth import admin_required
                                                                                                            
def create_relatorio_blueprint(controller):                                                                     bp = Blueprint("relatorios", __name__)
                                                                                                                @bp.get("/relatorios/vendas")
    @admin_required                                                                                             def relatorio_vendas():
        body, status = controller.vendas()                                                                          return jsonify(body), status
                                                                                                                return bp
Created src/views/sistema_routes.py +26                                                                          """Rotas de sistema: índice, health check e administração."""
from flask import Blueprint, g, jsonify                                                                     
from src.middlewares.auth import admin_required                                                             
                                                                                                            def create_sistema_blueprint(controller):
    bp = Blueprint("sistema", __name__)                                                                     
    @bp.get("/")                                                                                                def index():
        body, status = controller.index()                                                                           return jsonify(body), status
                                                                                                                @bp.get("/health")
    def health_check():                                                                                             body, status = controller.health()
        return jsonify(body), status                                                                        
    @bp.post("/admin/reset-db")                                                                                 @admin_required
    def reset_database():                                                                                           body, status = controller.resetar_banco(g.current_user)
        return jsonify(body), status                                                                        
    return bp                                                                                                +6 files changed
src/app.py                                                                                                       pp.py
.env.example                                                                                                     3 more
                                                                                                                      1 shell command
                                                                                                                      endpoints match the baseline's status codes and response shape, apart from the intended changes. Next I'm checking
access control, values, and edge cases. · summary                                                                   
  Made 1 scratchpad edit +112, ran 1 shell command                                                                    
No failures. I'll stop the server, then check the migration of an old database with plaintext passwords and grep forover anti-patterns.
                                                                                                                      1 shell command
                                                                                                                      migration checks out: plaintext passwords from the old database are now hashed with scrypt on boot. The grep hits
are false positives, apart from the deliberate except Exception in the health check; next I'll skip test accounts inuction and run a lint pass. · summary
                                                                                                                      (python3 - <<'EOF'
      import re…)                                                                                                     yflakes ok
Updated src/seed.py +11 -7                                                                                           ("Camiseta Dev", "Camiseta estampa código", 59.90, 100, "vestuario"),
]                                                                                                           
# Contas de teste para desenvolvimento local.                                                               # Contas de teste para desenvolvimento local (não criadas quando APP_ENV=producao).
USUARIOS_INICIAIS = [                                                                                           ("Admin", "admin@loja.com", "admin123", TIPO_ADMIN),
    ("João Silva", "joao@email.com", "123456", TIPO_CLIENTE),                                               
PREFIXOS_HASH = ("scrypt:", "pbkdf2:")                                                                      
                                                                                                            def seed(conexao):
    """Popula o banco vazio. Mesma condição do original: só se não houver produtos."""                      def seed(conexao, incluir_contas_teste=True):
    """Popula o banco vazio. Mesma condição do original: só se não houver produtos.                         
    As contas de teste só são criadas fora de produção.                                                         """
    total_produtos = conexao.execute("SELECT COUNT(*) FROM produtos").fetchone()[0]                             if total_produtos == 0:
        conexao.executemany(                                                                                            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            PRODUTOS_INICIAIS,                                                                                      )
        conexao.executemany(                                                                                            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            [(nome, email, generate_password_hash(senha), tipo) for nome, email, senha, tipo in USUARIOS    _INICIAIS],
        )                                                                                                           if incluir_contas_teste:
            conexao.executemany(                                                                                            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                [(nome, email, generate_password_hash(senha), tipo) for nome, email, senha, tipo in USUA    RIOS_INICIAIS],
            )                                                                                                       conexao.commit()
        logger.info("Banco populado com dados iniciais")                                                        _migrar_senhas_em_texto_puro(conexao)
Updated src/app.py +1 -1                                                                                             with app.app_context():
        conexao = database.get_db()                                                                                 database.create_schema(conexao)
        seed(conexao)                                                                                               seed(conexao, incluir_contas_teste=settings.APP_ENV != AMBIENTE_PRODUCAO)
                                                                                                                token_service = TokenService(app.config["SECRET_KEY"], settings.TOKEN_MAX_AGE_SECONDS)
    app.extensions[EXTENSAO_TOKEN] = token_service                                                          llowed by auto mode
                                                                                                                      the README, followed by a final full run with the default command, starting from a fresh database.
                                                                                                                      e(README.md)
Added 45 lines, removed 2 lines                                                                                  # code-smells-project
                                                                                                             API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.
API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`, reorganizada em MVC.        
## Como rodar                                                                                                
    python app.py
```                                                                                                         
A aplicação sobe em `http://localhost:5000`. O banco SQLite (`loja.db`) é criado automaticamente no prim    eiro boot, já com produtos e usuários de exemplo.
A aplicação sobe em `http://localhost:5000` (altere com `PORT`). O banco SQLite (`loja.db`) é criado aut    omaticamente no primeiro boot, já com produtos e usuários de exemplo.
                                                                                                            ## Configuração
                                                                                                            Todas as variáveis estão em `.env.example` (exporte-as no ambiente). Principais:
                                                                                                            | Variável | Padrão | Observação |
|---|---|---|                                                                                               | `PORT` | `5000` | |
| `DATABASE_PATH` | `loja.db` | |                                                                           | `FLASK_DEBUG` | `false` | |
| `SECRET_KEY` | aleatória a cada boot | **Obrigatória** com `APP_ENV=producao`; sem ela os tokens deixa    m de valer ao reiniciar |
| `APP_ENV` | `desenvolvimento` | Em `producao` as contas de teste não são criadas |                        | `TOKEN_MAX_AGE_SECONDS` | `3600` | Validade do token |
                                                                                                            Contas de teste (desenvolvimento): `admin@loja.com / admin123` (admin), `joao@email.com / 123456`, `mari
a@email.com / senha123`.                                                                                    
## Autenticação                                                                                             
`POST /login` devolve `dados.token`. Envie-o em `Authorization: Bearer <token>`.                            
| Acesso | Endpoints |                                                                                      |---|---|
| Público | `GET /`, `GET /health`, `GET /produtos`, `GET /produtos/busca`, `GET /produtos/<id>`, `POST     /usuarios`, `POST /login` |
| Próprio usuário ou admin | `GET /usuarios/<id>`, `GET /pedidos/usuario/<id>`, `POST /pedidos` (o `usua    rio_id` deve ser o do token) |
| Admin | `POST/PUT/DELETE /produtos`, `GET /usuarios`, `GET /pedidos`, `PUT /pedidos/<id>/status`, `GET     /relatorios/vendas`, `POST /admin/reset-db` |
                                                                                                            Sem token → `401`; sem permissão → `403`. O endpoint `POST /admin/query` (execução de SQL arbitrário) fo
i removido.                                                                                                 
## Estrutura                                                                                                
```                                                                                                         app.py                 entry point (python app.py)
src/app.py             create_app(): composition root                                                       src/config/settings.py configuração via ambiente
src/database.py        conexão por requisição + schema                                                      src/seed.py            dados iniciais
src/models/            acesso a dados (SQL parametrizado)                                                   src/controllers/       regras de negócio e fluxo
src/views/             blueprints (rotas)                                                                   src/middlewares/       error handler e autenticação
src/validators/        validação de entrada                                                                 src/services/          tokens e notificações
```                                                                                                         
  Ran 1 shell command                                                                                                 
================================                                                                                    E 3: REFACTORING COMPLETE
                                                                                                                    Project Structure
                                                                                                                    -smells-project/
├── app.py                         # entry point fino: create_app() + app.run (python app.py)                       requirements.txt               # sem mudanças (flask, flask-cors)
├── .env.example                                                                                                    README.md                      # atualizado: config, autenticação, estrutura
└── src/                                                                                                            ├── app.py                     # create_app(): composition root (config, DB, DI, blueprints, error handler)
    ├── database.py                # conexão por requisição (flask.g) + schema                                      ├── seed.py                    # dados iniciais (senhas em hash) + migração de senhas em texto puro
    ├── config/settings.py                                                                                          ├── models/
    │   ├── produto_model.py                                                                                        │   ├── usuario_model.py
    │   ├── pedido_model.py                                                                                         │   └── manutencao_model.py
    ├── controllers/                                                                                                │   ├── produto_controller.py
    │   ├── usuario_controller.py                                                                                   │   ├── pedido_controller.py
    │   ├── relatorio_controller.py                                                                                 │   ├── sistema_controller.py
    │   └── autorizacao.py                                                                                          ├── views/
    │   ├── produto_routes.py                                                                                       │   ├── usuario_routes.py
    │   ├── pedido_routes.py                                                                                        │   ├── relatorio_routes.py
    │   └── sistema_routes.py                                                                                       ├── middlewares/
    │   ├── error_handler.py                                                                                        │   └── auth.py
    ├── validators/                                                                                                 │   ├── common.py
    │   ├── produto_validator.py                                                                                    │   ├── usuario_validator.py
    │   └── pedido_validator.py                                                                                     └── services/
        ├── token_service.py                                                                                            └── notification_service.py
Removed: controllers.py, models.py, database.py (e o conteúdo antigo de app.py)                                     
Validation                                                                                                          
  ✓ Application boots without errors                                                                                All endpoints respond correctly (18/19 do inventário). O 19º, POST /admin/query, foi removido de propósito e agora
responde 404.                                                                                                       Zero anti-patterns remaining
  ✓ Checklist de conformidade (mvc-guidelines.md, seção 6)                                                          
Como validei:                                                                                                       nha de base com o código original e depois com o refatorado. Mesmos status e mesmas chaves de resposta em todos os
  endpoints, exceto as mudanças intencionais listadas abaixo.                                                        checagens extras, todas OK: 401 sem token, 403 para cliente em rota de admin, regra de dono ou admin, injeções de
  SQL que antes funcionavam agora falham, entradas que antes davam 500 agora dão 400, total e itens dos pedidos     rretos, desconto do relatório correto.
- Um banco criado pelo código original, com senhas em texto puro, foi convertido para hash no boot e o login continuncionando.
- pyflakes sem nenhum aviso.                                                                                        
Contract changes                                                                                                    
- POST /admin/query removido. Executava SQL enviado pelo cliente e não existe versão segura.                        dpoints que agora exigem Authorization: Bearer <token>:
  - Só admin: POST/PUT/DELETE /produtos, GET /usuarios, GET /pedidos, PUT /pedidos/<id>/status, GET /relatorios/vendPOST /admin/reset-db.
  - O próprio usuário ou admin: GET /usuarios/<id>, GET /pedidos/usuario/<id>, POST /pedidos (o usuario_id do body  precisa ser o do token).
  - Sem token a resposta é 401; sem permissão, 403.                                                                 ST /login: a resposta ganhou dados.token (assinado, expira em 1h). Os outros campos continuam iguais.
- Removido das respostas: senha em /usuarios e /usuarios/<id>; secret_key e db_path em /health. O campo ambiente agom de APP_ENV.
- Formato de erro: todo erro segue {"erro": ..., "sucesso": false}. Alguns 400 antes vinham sem sucesso; a mudança srescenta o campo. Erros 500 não mostram mais str(e).
- Validações novas (casos que antes davam 500 ou gravavam dados ruins):                                             Tipos de preço e estoque conferidos.
  - Atualizar produto agora aplica as mesmas regras de criar (tamanho do nome, categoria).                          Itens do pedido precisam ter produto_id e quantidade inteiros positivos (antes uma quantidade negativa aumentava o
    estoque).                                                                                                       Cadastro de usuário: email válido e não duplicado, senha com pelo menos 6 caracteres.
  - Body ausente em /login e /pedidos/<id>/status agora dá 400.                                                     T /pedidos/<id>/status com pedido inexistente agora dá 404. Antes respondia 200 sem fazer nada.
                                                                                                                    s
                                                                                                                    rta da validação: usei a 5050, porque a 5000 está ocupada pelo AirPlay do macOS. O padrão continua 5000; dá para
  mudar com PORT=5050 python app.py.                                                                                riáveis de ambiente: veja .env.example.
  - SECRET_KEY é obrigatória com APP_ENV=producao. Em desenvolvimento, sem ela, é gerada uma chave aleatória a cada boot e os tokens deixam de valer ao reiniciar.                                                                   FLASK_DEBUG é false por padrão.
  - Com APP_ENV=producao, as contas de teste não são criadas.                                                        ntas de teste: são as mesmas de antes (admin@loja.com/admin123 é a de admin), agora com senha em hash scrypt.
  Bancos antigos com senha em texto puro são convertidos sozinhos no boot.                                           cisões tomadas:
  - Injeção de dependência: os models recebem get_db e os controllers recebem os models e serviços, tudo montado em  create_app().
  - Criar pedido roda em uma única transação, e a baixa de estoque só acontece se houver estoque suficiente (evita   vender mais que o disponível com pedidos simultâneos).
  - As listagens de pedidos usam um JOIN e o relatório usa uma única query agregada, eliminando as consultas repetidaAs "notificações" (email, SMS, push) continuam simuladas, agora em log, dentro de NotificationService.
  - O reset do banco ficou só para admin, como o original. Ele também apaga o próprio admin, mas os dados de exemplo voltam no próximo boot.
- Ambiente local: criei um .venv/ no projeto, que já está no .gitignore. Apaguei o loja.db gerado nos testes e parei todos os servidores que iniciei.
- Nada foi commitado. Os arquivos antigos aparecem como deletados no git status, prontos para você revisar.

Cogitated for 5m 58s · done 9:08 PM