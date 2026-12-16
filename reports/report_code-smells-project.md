/refactor-arch

  Read 1 file, listed 1 directory, ran 3 shell commands

Fases 1 e 2 concluídas. Ainda não modifiquei nenhum arquivo.

================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python (3.15 local)
Framework:     Flask 3.1.1
Dependencies:  flask-cors 5.0.1 (sem ORM, sem lib de validação, sem lib de auth)
Database:      SQLite (loja.db), SQL puro via sqlite3, schema + seed criados em database.get_db()
Domain:        E-commerce / loja virtual: produtos, usuários, pedidos (com itens) e relatório de vendas
Architecture:  Monolito sem camadas: os nomes models/controllers não separam responsabilidades; cada arquivo cobre todos os domínios e mistura SQL, regra de negócio, validação e formatação; app.py também executa SQL
Source files:  4 files analyzed (app.py, controllers.py, database.py, models.py)
DB tables:     produtos, usuarios, pedidos, itens_pedido
Run command:   python app.py (porta 5000)
Endpoints:     18 endpoints
  GET    /
  GET    /health
  GET    /produtos
  GET    /produtos/busca          (?q, categoria, preco_min, preco_max)
  GET    /produtos/<int:id>
  POST   /produtos                {nome, preco, estoque, descricao?, categoria?}
  PUT    /produtos/<int:id>       {nome, preco, estoque, descricao?, categoria?}
  DELETE /produtos/<int:id>
  GET    /usuarios
  GET    /usuarios/<int:id>
  POST   /usuarios                {nome, email, senha}
  POST   /login                   {email, senha}
  POST   /pedidos                 {usuario_id, itens:[{produto_id, quantidade}]}
  GET    /pedidos
  GET    /pedidos/usuario/<int:usuario_id>
  PUT    /pedidos/<int:pedido_id>/status   {status}
  GET    /relatorios/vendas
  POST   /admin/reset-db
  POST   /admin/query             {sql}
================================

(Contagem corrigida: são 19 rotas, contando /admin/query. O inventário completo está acima.)

================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code
Date:    2026-12-15

## Summary
CRITICAL: 5 | HIGH: 2 | MEDIUM: 3 | LOW: 2
Total: 12 findings

## Findings

### F01 [CRITICAL] SQL Injection / execução de SQL arbitrário (AP01)
File: models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140, 148-151, 155, 157-161, 163-166, 174, 188, 192, 220, 224, 279-281, 289-299, app.py:59-78
Description: Praticamente todas as queries são montadas por concatenação, ex: "SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'" (models.py:110) e "... nome LIKE '%" + termo + "%'" (models.py:291). Além disso, POST /admin/query (app.py:59-78) executa qualquer SQL enviado no body.
Impact: Dá para burlar o login com ' OR '1'='1, ler a tabela de senhas pela busca e apagar ou alterar qualquer tabela via /admin/query.
Recommendation: Usar placeholders (?) em todas as queries e remover o endpoint de SQL arbitrário — Playbook: P01

### F02 [CRITICAL] Segredos hardcoded ou expostos (AP02)
File: app.py:7, 8, 88, controllers.py:284-289
Description: SECRET_KEY literal "minha-chave-super-secreta-123" (app.py:7), DEBUG=True e debug=True fixos (app.py:8, 88), e GET /health devolve "secret_key", "debug" e "db_path" na resposta (controllers.py:284-289).
Impact: Qualquer cliente lê a chave de assinatura pelo /health; o debugger do Werkzeug exposto em 0.0.0.0 permite execução remota de código.
Recommendation: Ler SECRET_KEY, DEBUG, DB_PATH e PORT de variáveis de ambiente e tirar os campos sensíveis do /health — Playbook: P02

### F03 [CRITICAL] Senha insegura (AP03)
File: database.py:31, 76-78, models.py:83, 99, 109-111, 126-129
Description: As senhas ficam em texto puro (models.py:127-128) e são comparadas em texto puro no SQL (models.py:110). O seed tem senhas fixas "admin123", "123456" e "senha123" (database.py:76-78). O campo "senha" vai na resposta de GET /usuarios e GET /usuarios/<id> (models.py:83, 99).
Impact: Qualquer pessoa obtém as senhas de todos os usuários com um GET; um vazamento do banco compromete as contas na hora.
Recommendation: Hash com werkzeug.security (pbkdf2/scrypt) ao gravar, check_password_hash no login, remover "senha" dos serializers e trocar as senhas fixas do seed por valores de ambiente — Playbook: P03

### F04 [CRITICAL] Endpoint sensível sem autenticação/autorização (AP04)
File: app.py:16, 18, 24, 26, 28, 47-57, 59-78, controllers.py:167-186
Description: POST /admin/reset-db apaga todas as tabelas sem nenhuma checagem (app.py:47-57). /admin/query, DELETE /produtos/<id>, GET /usuarios, GET /pedidos, PUT /pedidos/<id>/status e GET /relatorios/vendas são abertos a qualquer um. O login (controllers.py:167-186) não emite nenhuma credencial verificável.
Impact: Um usuário anônimo pode apagar o banco, mudar o status de qualquer pedido e listar todos os clientes.
Recommendation: Emitir um token assinado no /login e proteger rotas administrativas e de escrita com decorators @login_required / @admin_required — Playbook: P04

### F05 [CRITICAL] God Class / God File (AP05)
File: models.py:1-314, controllers.py:1-292, app.py:1-88
Description: models.py (314 linhas) cobre produtos, usuários, pedidos e relatórios. Ele junta SQL, regra de negócio (estoque em 139-146, desconto em 256-262) e formatação de resposta. controllers.py (292 linhas) faz validação, formatação, notificações e SQL direto (health_check, 266-274) para todos os domínios. app.py junta config, rotas e SQL (47-78).
Impact: Não dá para testar nenhum domínio isolado; qualquer mudança mexe em arquivos compartilhados por todos.
Recommendation: Dividir por domínio em models/ (acesso a dados), controllers/ (regras), routes/ (blueprints) e config — Playbook: P05

### F06 [HIGH] Regra de negócio na camada de rotas (AP06)
File: app.py:47-78, controllers.py:52-54, 188-220, 237-255, 264-292
Description: Os handlers de rota (funções ligadas via add_url_rule que leem request) concentram regras de domínio: lista de categorias válidas (52-54), "envio" de e-mail/SMS/push após o pedido (208-210), notificações por status (247-250) e várias queries no health_check (264-292). As rotas /admin executam SQL dentro do handler (app.py:47-78).
Impact: As regras não são reutilizáveis nem testáveis sem subir o servidor HTTP.
Recommendation: Rotas só fazem parse e resposta; regras vão para controllers/services — Playbook: P06

### F07 [HIGH] Estado global mutável / acoplamento sem injeção de dependência (AP07)
File: database.py:4-5, 7-10, models.py:1, controllers.py:3, app.py:4
Description: Uma única conexão global db_connection, alterada via `global` e aberta com check_same_thread=False (database.py:8-10), é compartilhada por todas as requisições e importada diretamente por todos os módulos.
Impact: Requisições concorrentes dividem o mesmo cursor/transação (race conditions) e não dá para trocar o banco em testes.
Recommendation: Conexão por requisição via flask.g + teardown, criada pela app factory (composition root) a partir da config — Playbook: P07

### F08 [MEDIUM] Query N+1 (AP08)
File: models.py:177-200, 209-232, 154-156, 239-254, controllers.py:268-274
Description: Para cada pedido roda uma query de itens (cursor2) e, para cada item, outra de produto (cursor3) (models.py:187-193, 219-225). criar_pedido busca de novo o preço de cada produto (155-156). O relatório faz 5 queries separadas de COUNT/SUM (239-254) e o health faz 4 (controllers.py:268-274).
Impact: Com P pedidos e I itens, GET /pedidos dispara 1 + P + P·I queries.
Recommendation: Um JOIN itens_pedido ⋈ produtos com agrupamento em memória e uma agregação única com SUM(CASE ...) — Playbook: P08

### F09 [MEDIUM] Validação ausente, duplicada ou inconsistente (AP10)
File: controllers.py:24-54, 64-90, 118-121, 150-158, 169-170, 195-201, 239-240, models.py:139-146, app.py:61-62
Description: As validações de produto foram copiadas entre criar e atualizar com diferenças: o update não valida tamanho do nome nem categoria. Tipo nunca é checado (preco "abc" < 0 gera TypeError e 500). login, atualizar_status e admin/query chamam dados.get sem checar se o JSON existe (169-170, 239-240, app.py:61-62). Itens do pedido não são validados (KeyError e quantidade negativa em models.py:139-146). float(preco_min) inválido gera 500 (118-121). E-mail sem formato nem unicidade (153-158).
Impact: Entrada inválida vira erro 500 ou dado inconsistente; quantidade negativa aumenta o estoque.
Recommendation: Validadores centralizados por entidade, usados em create e update — Playbook: P10

### F10 [MEDIUM] Tratamento de erro genérico, disperso ou ignorado (AP11)
File: controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186, 218-220, 226-227, 234-235, 254-255, 261-262, 291-292, app.py:77-78, models.py:143, 145
Description: Os 16 handlers repetem o mesmo try/except Exception com return jsonify({"erro": str(e)}), 500. models.criar_pedido sinaliza erro com dicts {"erro": ...} em vez de exceções. Não há error handler central.
Impact: Mensagens internas (SQL, stack) vazam para o cliente e há código repetido em todo lugar.
Recommendation: Exceções de domínio (NotFound/Validation/Auth) + @app.errorhandler central que devolve o formato {"erro": ...} — Playbook: P11

### F11 [LOW] Legibilidade: magic numbers e nomes ruins (AP12)
File: models.py:257-262, 247, 250, 253, 187, 191, 219, 223, 24, 54, 65, 89, controllers.py:47-50, 52, 242, 247, 249, 285-286, 14, 64, 98, 136
Description: Faixas de desconto 10000/0.1, 5000/0.05 e 1000/0.02 (models.py:257-262), limites de nome 2/200 (controllers.py:47-50) e listas de status e categorias inline. Nomes cursor2/cursor3 e o parâmetro `id` sobrescrevendo o built-in.
Impact: As regras de negócio ficam escondidas no código e duplicadas.
Recommendation: Constantes nomeadas (DISCOUNT_TIERS, VALID_CATEGORIES, ORDER_STATUSES) e renomeação — Playbook: P12

### F12 [LOW] Higiene: código morto e print no lugar de logging (AP13)
File: models.py:2, database.py:2, controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250, 268, app.py:56, 83-86
Description: Imports não usados: sqlite3 (models.py:2) e os (database.py:2). Eventos são registrados com print, inclusive e-mails de usuários (controllers.py:161, 179, 182). Há um "SELECT 1" sem uso (controllers.py:268).
Impact: Logs sem nível nem destino configurável, com dados pessoais.
Recommendation: Usar o módulo logging configurado, sem PII, e remover código morto — Playbook: P13

## Deprecated APIs
Nenhuma API deprecated detectada.

## Refactoring Plan (Phase 3 preview)
- Target architecture: MVC completo (monolito → estrutura em camadas)
- Main changes:
  - config.py com variáveis de ambiente + app factory (create_app) como composition root; app.py continua sendo o ponto de entrada (`python app.py`)
  - models/ por entidade (produto, usuario, pedido) com SQL parametrizado e conexão por requisição (flask.g)
  - controllers/ com regras de negócio (estoque, desconto, notificações) e validators centralizados
  - routes/ com Blueprints mantendo os mesmos paths; error handler central e exceções de domínio
  - Senhas com hash, "senha" removida das respostas, token assinado no /login e decorators de auth/admin nas rotas sensíveis; /admin/query removido (ou restrito a admin, a confirmar)
  - logging no lugar de print; /health sem segredos
- Endpoints to preserve: 19 (inventário da Fase 1)

================================
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
================================

Cogitated for 1m 9s · done 6:15 PM

❯ y

  Read 1 file, ran 1 shell command

Começando a Fase 3. Primeiro registro a linha de base da aplicação original. A porta 5000 está ocupada pelo AirPlay/ControlCenter do macOS, então rodo uma cópia do original numa porta livre.

  Made 1 scratchpad edit +89, ran 2 shell commands

Linha de base registrada (19 endpoints; o login com SQL injection é aceito no original). Agora crio a nova estrutura.

  Ran 2 shell commands

⏺ Write(src/config/settings.py)
Wrote 40 lines to src/config/settings.py
"""Configuração da aplicação, lida de variáveis de ambiente.

Os valores padrão servem só para desenvolvimento local e não são credenciais reais.
"""
import os
import secrets


def _env_bool(name, default="false"):
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes", "on")
… +30 lines

⏺ Write(src/database.py)
Wrote 63 lines to src/database.py
"""Conexão SQLite por requisição e criação do schema."""
import sqlite3

from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS produtos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT,
    descricao TEXT,
… +53 lines

⏺ Write(src/models/produto_model.py)
Wrote 87 lines to src/models/produto_model.py
"""Acesso a dados da entidade Produto."""
from src.database import get_db

CATEGORIAS_VALIDAS = ["informatica", "moveis", "vestuario", "geral", "eletronicos", "livros"]
CATEGORIA_PADRAO = "geral"


def _to_dict(row):
    return {
        "id": row["id"],
… +77 lines

⏺ Write(src/models/usuario_model.py)
Wrote 72 lines to src/models/usuario_model.py
"""Acesso a dados da entidade Usuário. A senha nunca sai deste módulo."""
from werkzeug.security import check_password_hash, generate_password_hash

from src.database import get_db

TIPO_ADMIN = "admin"
TIPO_CLIENTE = "cliente"

# Prefixos dos hashes gerados pelo werkzeug; o que não começa com eles é senha legada em texto puro.
_HASH_PREFIXES = ("scrypt:", "pbkdf2:")
… +62 lines

⏺ Write(src/models/pedido_model.py)
Wrote 119 lines to src/models/pedido_model.py
"""Acesso a dados das entidades Pedido e ItemPedido."""
from src.database import get_db

STATUS_PENDENTE = "pendente"
STATUS_APROVADO = "aprovado"
STATUS_ENVIADO = "enviado"
STATUS_ENTREGUE = "entregue"
STATUS_CANCELADO = "cancelado"
STATUS_VALIDOS = [STATUS_PENDENTE, STATUS_APROVADO, STATUS_ENVIADO, STATUS_ENTREGUE, STATUS_CANCELADO]
… +110 lines

⏺ Write(src/models/sistema_model.py)
Wrote 27 lines to src/models/sistema_model.py
"""Operações de dados de sistema: contagens do health check e reset do banco."""
from src.database import get_db


def counts():
    """Contagem das entidades principais em uma única query."""
    row = get_db().execute(
        """
        SELECT (SELECT COUNT(*) FROM produtos) AS produtos,
               (SELECT COUNT(*) FROM usuarios) AS usuarios,
… +17 lines

⏺ Write(src/seed.py)
Wrote 41 lines to src/seed.py
"""Dados iniciais: produtos e contas de teste (senhas gravadas com hash)."""
import logging

from src.database import get_db
from src.models import produto_model, usuario_model

logger = logging.getLogger(__name__)

PRODUTOS_INICIAIS = [
    ("Notebook Gamer", "Notebook potente para jogos", 5999.99, 10, "informatica"),
… +31 lines

⏺ Write(src/middlewares/error_handler.py)
Wrote 74 lines to src/middlewares/error_handler.py
"""Exceções de domínio e handler central de erros."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

logger = logging.getLogger(__name__)

ERROR_KEY = "erro"
… +65 lines

⏺ Write(src/middlewares/auth.py)
Wrote 58 lines to src/middlewares/auth.py
"""Autenticação por token assinado (itsdangerous) e autorização por tipo de usuário."""
from functools import wraps

from flask import current_app, g, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from src.middlewares.error_handler import ForbiddenError, UnauthorizedError
from src.models.usuario_model import TIPO_ADMIN

_TOKEN_SALT = "auth-token"
… +48 lines

⏺ Write(src/validators/common.py)
Wrote 13 lines to src/validators/common.py
"""Checagens de tipo reutilizadas pelos validators."""


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)
… +4 lines

⏺ Write(src/validators/produto_validator.py)
Wrote 59 lines to src/validators/produto_validator.py
"""Validação de produto, usada tanto na criação quanto na atualização."""
from src.middlewares.error_handler import ValidationError
from src.models.produto_model import CATEGORIA_PADRAO, CATEGORIAS_VALIDAS
from src.validators.common import is_int, is_number

NOME_MIN_LEN = 2
NOME_MAX_LEN = 200


def validate_produto(dados):
… +49 lines

⏺ Write(src/validators/usuario_validator.py)
Wrote 37 lines to src/validators/usuario_validator.py
"""Validação de cadastro de usuário e de login."""
import re

from src.middlewares.error_handler import ValidationError

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_novo_usuario(dados):
    if not isinstance(dados, dict) or not dados:
… +27 lines

⏺ Write(src/validators/pedido_validator.py)
Wrote 40 lines to src/validators/pedido_validator.py
"""Validação de criação de pedido e de mudança de status."""
from src.middlewares.error_handler import ValidationError
from src.models.pedido_model import STATUS_VALIDOS
from src.validators.common import is_int


def validate_novo_pedido(dados):
    if not isinstance(dados, dict) or not dados:
        raise ValidationError("Dados inválidos")
… +31 lines

⏺ Write(src/services/notification_service.py)
Wrote 19 lines to src/services/notification_service.py
"""Integração de notificações (e-mail, SMS, push).

Ainda não há provedor real: os envios são registrados no log, sem dados pessoais.
"""
import logging

logger = logging.getLogger(__name__)


def notify_order_created(pedido_id, usuario_id):
… +9 lines

⏺ Write(src/controllers/produto_controller.py)
Wrote 46 lines to src/controllers/produto_controller.py
"""Fluxo dos casos de uso de produto."""
import logging

from src.middlewares.error_handler import NotFoundError
from src.models import produto_model
from src.validators.produto_validator import parse_preco_filter, validate_produto

logger = logging.getLogger(__name__)

… +37 lines

⏺ Write(src/controllers/usuario_controller.py)
Wrote 40 lines to src/controllers/usuario_controller.py
"""Fluxo dos casos de uso de usuário e login."""
import logging

from src.middlewares.auth import ensure_owner_or_admin, generate_token
from src.middlewares.error_handler import NotFoundError, UnauthorizedError, ValidationError
from src.models import usuario_model
from src.validators.usuario_validator import validate_login, validate_novo_usuario

logger = logging.getLogger(__name__)
… +31 lines

⏺ Write(src/controllers/pedido_controller.py)
Wrote 71 lines to src/controllers/pedido_controller.py
"""Fluxo dos casos de uso de pedido: criação com baixa de estoque e mudança de status."""
import logging

from src.middlewares.auth import ensure_owner_or_admin
from src.middlewares.error_handler import NotFoundError, AppError
from src.models import pedido_model, produto_model, usuario_model
from src.services import notification_service
from src.validators.pedido_validator import validate_novo_pedido, validate_status

logger = logging.getLogger(__name__)
… +61 lines

⏺ Write(src/controllers/relatorio_controller.py)
Wrote 30 lines to src/controllers/relatorio_controller.py
"""Relatório de vendas e regra de desconto por faixa de faturamento."""
from src.models import pedido_model

# (faturamento mínimo exclusivo, percentual de desconto), da maior faixa para a menor
FAIXAS_DESCONTO = [(10000, 0.10), (5000, 0.05), (1000, 0.02)]


def calcular_desconto(faturamento):
    for faturamento_minimo, percentual in FAIXAS_DESCONTO:
        if faturamento > faturamento_minimo:
… +20 lines

⏺ Write(src/controllers/sistema_controller.py)
Wrote 46 lines to src/controllers/sistema_controller.py
"""Índice da API, health check e operações administrativas."""
import logging

from flask import current_app

from src.middlewares.error_handler import ServiceUnavailableError
from src.models import sistema_model

logger = logging.getLogger(__name__)
… +37 lines

Models, controllers, validators e middlewares já estão prontos. Agora escrevo as rotas, o composition root e o entry point.

  Ran 1 shell command

⏺ Write(src/views/produto_routes.py)
Wrote 48 lines to src/views/produto_routes.py
from flask import Blueprint, jsonify, request

from src.controllers import produto_controller
from src.middlewares.auth import admin_required

bp = Blueprint("produtos", __name__)


@bp.route("/produtos", methods=["GET"])
def listar_produtos():
… +38 lines

⏺ Write(src/views/usuario_routes.py)
Wrote 31 lines to src/views/usuario_routes.py
from flask import Blueprint, g, jsonify, request

from src.controllers import usuario_controller
from src.middlewares.auth import admin_required, login_required

bp = Blueprint("usuarios", __name__)


@bp.route("/usuarios", methods=["GET"])
@admin_required
… +21 lines

⏺ Write(src/views/pedido_routes.py)
Wrote 33 lines to src/views/pedido_routes.py
from flask import Blueprint, g, jsonify, request

from src.controllers import pedido_controller
from src.middlewares.auth import admin_required, login_required

bp = Blueprint("pedidos", __name__)


@bp.route("/pedidos", methods=["POST"])
@login_required
… +23 lines

⏺ Write(src/views/relatorio_routes.py)
Wrote 12 lines to src/views/relatorio_routes.py
from flask import Blueprint, jsonify

from src.controllers import relatorio_controller
from src.middlewares.auth import admin_required

bp = Blueprint("relatorios", __name__)


@bp.route("/relatorios/vendas", methods=["GET"])
@admin_required
… +2 lines

⏺ Write(src/views/sistema_routes.py)
Wrote 23 lines to src/views/sistema_routes.py
from flask import Blueprint, g, jsonify

from src.controllers import sistema_controller
from src.middlewares.auth import admin_required

bp = Blueprint("sistema", __name__)


@bp.route("/", methods=["GET"])
def index():
… +13 lines

⏺ Write(src/app.py)
Wrote 46 lines to src/app.py
"""Composition root: monta a aplicação a partir da configuração."""
import logging

from flask import Flask
from flask_cors import CORS

from src import database, seed
from src.config.settings import Settings
from src.middlewares.error_handler import register_error_handlers
from src.views import pedido_routes, produto_routes, relatorio_routes, sistema_routes, usuario_routes
… +36 lines

  Ran 2 shell commands

Agora valido: subo a aplicação refatorada com python app.py na porta 5056 e chamo o inventário inteiro com tokens.

  Ran 1 shell command

Os 18 endpoints mantidos estão respondendo como na linha de base, e as rotas protegidas retornam 401/403 sem credencial. Agora vou testar os casos de borda que causavam 500 no original e a migração do banco legado com senhas em texto puro. · summary

  Ran 2 shell commands

Os valores batem com o cálculo original (5999,99 + 2×89,90 = 6179,79, com desconto de 5%). Por fim, varro o código novo atrás de anti-patterns restantes e encerro os processos.

  Ran 1 shell command

Nada restou: o print( casou só com blueprint(, e o f-string em produto_model.py:37 monta apenas os placeholders ?. Vou deixar isso comentado e atualizar o README.

  Ran 1 shell command

A refatoração está concluída e validada: o app sobe, os 18 endpoints mantidos respondem como antes, e nada foi commitado. O projeto nem é um repositório git.

================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
code-smells-project/
├── app.py                       # entry point fino (python app.py)
├── requirements.txt             # inalterado (flask, flask-cors)
├── .env.example
├── README.md                    # atualizado com config e autenticação
└── src/
    ├── app.py                   # create_app(): composition root
    ├── database.py              # conexão por requisição (flask.g) + schema
    ├── seed.py                  # dados iniciais + migração de senhas legadas
    ├── config/settings.py
    ├── models/        produto_model.py, usuario_model.py, pedido_model.py, sistema_model.py
    ├── controllers/   produto_, usuario_, pedido_, relatorio_, sistema_controller.py
    ├── views/         produto_, usuario_, pedido_, relatorio_, sistema_routes.py (Blueprints)
    ├── validators/    common.py, produto_, usuario_, pedido_validator.py
    ├── middlewares/   auth.py, error_handler.py
    └── services/      notification_service.py
Removed: controllers.py, models.py, database.py (o app.py da raiz foi reescrito)

## Validation
  ✓ Application boots without errors
  ✓ All endpoints respond correctly (18/18 mantidos; /admin/query removido de propósito → 404)
  ✓ Zero anti-patterns remaining
  ✓ Checklist de conformidade (mvc-guidelines.md, seção 6)

## Contract changes
- Senhas: "senha" saiu das respostas de GET /usuarios e GET /usuarios/<id>. As senhas agora são gravadas com hash scrypt. Bancos antigos com senha em texto puro são convertidos no boot (testado).
- POST /login: a resposta ganhou dados.token (o resto do formato é o mesmo). O SQL injection no login agora devolve 401.
- Endpoints que agora exigem `Authorization: Bearer <token>`:
  - Próprio usuário ou admin: GET /usuarios/<id>, POST /pedidos, GET /pedidos/usuario/<id>
  - Só admin: POST, PUT e DELETE /produtos, GET /usuarios, GET /pedidos,
    PUT /pedidos/<id>/status, GET /relatorios/vendas, POST /admin/reset-db
  - Sem token ou com token inválido: 401. Sem permissão: 403. O formato do erro é o mesmo: {"erro", "sucesso": false}.
- POST /admin/query foi removido: não há versão segura de executar SQL enviado pelo cliente.
- GET /health não devolve mais secret_key, db_path nem debug. "ambiente" agora vem de APP_ENV (padrão "desenvolvimento" em vez do "producao" fixo).
- Entradas que antes davam 500 agora dão 400 com mensagem (tipos inválidos, body ausente, quantidade negativa, preco_min inválido). Novas validações em POST /usuarios: e-mail inválido ou já cadastrado devolve 400.
- PUT /pedidos/<id>/status com pedido inexistente agora dá 404 (antes dava 200 sem alterar nada).
- PUT /produtos agora aplica as mesmas regras do POST (tamanho do nome e categoria).

## Notes
- Linha de base e validação nas portas 5055 (original) e 5056 (refatorado): a 5000 está ocupada pelo ControlCenter do macOS (Receptor AirPlay). Para rodar localmente, use `PORT=5001 python app.py` ou desligue o Receptor AirPlay.
- Variáveis de ambiente (todas opcionais, ver .env.example): SECRET_KEY (obrigatória em produção; sem ela, uma chave aleatória é gerada a cada boot), FLASK_DEBUG (false), APP_ENV, HOST, PORT (5000), DATABASE_PATH (loja.db), TOKEN_MAX_AGE (3600), CORS_ORIGINS (*), SEED_ADMIN/JOAO/MARIA_PASSWORD.
- As contas de teste continuam as mesmas: admin@loja.com/admin123, joao@email.com/123456, maria@email.com/senha123.
- Decisões:
  - POST /admin/reset-db foi mantido, mas só para admin.
  - O pedido é gravado numa transação única, com baixa de estoque condicional (sem estoque negativo em concorrência).
  - Os N+1 viraram JOIN e as contagens viraram agregação única.
  - As notificações foram para services/ como log, sem e-mail do usuário.
  - Faixas de desconto viraram a constante FAIXAS_DESCONTO.
- Nenhuma dependência nova: werkzeug.security e itsdangerous já vêm com o Flask.
- Verificado a mais: SQL injection na busca agora não retorna nada, o total do pedido e o desconto do relatório batem com o cálculo original, e não houve nenhum traceback nos logs.
- A instalação e os bancos de teste ficaram no scratchpad (/private/tmp/claude-501/s/613983190148/scratchpad). Nenhum loja.db foi criado no projeto, e todos os processos que iniciei foram encerrados.
================================

Crunched for 5m 20s · done 6:20 PM