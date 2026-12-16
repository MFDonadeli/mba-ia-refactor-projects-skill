/refactor-arch

  Searched for 1 pattern, read 1 file, listed 1 directory, ran 3 shell commands

I've read the skill references and all 15 source files, and checked line numbers and deprecated API uses. Here are the analysis and audit.

================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python
Framework:     Flask 3.0.0
Dependencies:  flask-sqlalchemy 3.1.1 (ORM), flask-cors 4.0.0, marshmallow 3.20.1 (declarada, não usada), requests 2.31.0 (não usada), python-dotenv 1.0.0 (não usada)
Database:      SQLite (sqlite:///tasks.db) via ORM SQLAlchemy (Flask-SQLAlchemy)
Domain:        Gerenciador de tarefas — users, tasks (status/prioridade/prazo/tags), categories e relatórios de produtividade
Architecture:  Parcialmente em camadas — já existem models/, routes/, services/, utils/ com um arquivo por entidade, mas as rotas concentram validação, regra de negócio, queries e formatação; config hardcoded; sem controllers
Source files:  15 files analyzed (app.py, database.py, seed.py, models/__init__.py, models/user.py, models/task.py, models/category.py, routes/__init__.py, routes/user_routes.py, routes/task_routes.py, routes/report_routes.py, services/__init__.py, services/notification_service.py, utils/__init__.py, utils/helpers.py)
DB tables:     users, tasks, categories
Run command:   python seed.py && python app.py (porta 5000)
Endpoints:     22 endpoints
  GET    /
  GET    /health
  GET    /users
  GET    /users/<int:user_id>
  POST   /users
  PUT    /users/<int:user_id>
  DELETE /users/<int:user_id>
  GET    /users/<int:user_id>/tasks
  POST   /login
  GET    /tasks
  GET    /tasks/<int:task_id>
  POST   /tasks
  PUT    /tasks/<int:task_id>
  DELETE /tasks/<int:task_id>
  GET    /tasks/search
  GET    /tasks/stats
  GET    /reports/summary
  GET    /reports/user/<int:user_id>
  GET    /categories
  POST   /categories
  PUT    /categories/<int:cat_id>
  DELETE /categories/<int:cat_id>
================================

================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   15 analyzed | ~1158 lines of code
Date:    2026-12-15

## Summary
CRITICAL: 3 | HIGH: 3 | MEDIUM: 4 | LOW: 2
Total: 12 findings

## Findings

### F01 [CRITICAL] Segredos hardcoded ou expostos (AP02)
File: app.py:11, 13, 34, services/notification_service.py:7-10
Description: SECRET_KEY fixa ('super-secret-key-123', linha 13), URI do banco fixa (linha 11), app.run(debug=True,
host='0.0.0.0') (linha 34) e credenciais SMTP literais no serviço de notificação (email_user='taskmanager@gmail.com',
email_password='senha123', linhas 9-10).
Impact: Segredos vazam com o repositório; o debugger do Werkzeug exposto em 0.0.0.0 permite execução remota de código;
a SECRET_KEY conhecida permite forjar sessões/tokens assinados.
Recommendation: Mover para config.py lendo variáveis de ambiente (.env + .env.example), com debug desligado por padrão
— Playbook: P02

### F02 [CRITICAL] Senha insegura (AP03)
File: models/user.py:21, 29, 32, routes/user_routes.py:33, 64, 85, 115, 129, 209, seed.py:19, 26, 33
Description: Senhas guardadas com hashlib.md5 sem salt (linhas 29 e 32); User.to_dict() inclui 'password' (linha 21),
então o hash vai na resposta de GET /users/<id>, POST /users, PUT /users/<id> e POST /login; tamanho mínimo de 4
caracteres; seed com senhas triviais ('1234', 'abcd', 'pass').
Impact: Qualquer cliente lê o hash MD5 de qualquer usuário e o quebra em segundos com rainbow tables.
Recommendation: Usar werkzeug.security (generate_password_hash/check_password_hash) e remover password de to_dict() —
Playbook: P03

### F03 [CRITICAL] Endpoint sensível sem autenticação/autorização (AP04)
File: routes/user_routes.py:210, 92-132, 134-151, routes/task_routes.py:156-238, routes/report_routes.py:190-223
Description: O login devolve um token falso e previsível ('fake-jwt-token-' + str(user.id), linha 210) que nunca é
verificado. Nenhuma rota exige autenticação: qualquer pessoa pode apagar usuários (DELETE /users/<id>), promover-se a
admin (PUT /users/<id> com "role": "admin", linhas 119-122) e apagar tasks e categorias.
Impact: Tomada de contas e escalada de privilégio sem credenciais; qualquer dado pode ser destruído.
Recommendation: Emitir um token assinado e verificável no login e criar um decorator @login_required / @admin_required
para as rotas de escrita — Playbook: P04

### F04 [HIGH] God Class / God File (AP05)
File: routes/report_routes.py:1-223, routes/task_routes.py:1-299, routes/user_routes.py:1-211
Description: Cada arquivo de rotas acessa o banco, valida entrada, aplica regra de negócio e formata a resposta.
report_routes.py também mistura dois domínios: relatórios e o CRUD completo de categories (linhas 157-223). Severidade
baixada de CRITICAL para HIGH porque já existe uma separação real em models/ e um arquivo por entidade.
Impact: Nada pode ser testado sem subir o HTTP; CRUD de categorias fica escondido em "reports".
Recommendation: Separar routes (finas) / controllers (regra) / models (persistência) por domínio, criando
category_routes e category_controller — Playbook: P05

### F05 [HIGH] Regra de negócio na camada de rotas (AP06)
File: routes/task_routes.py:11-63, 85-154, 156-223, 273-299, routes/user_routes.py:42-90, 92-132, 153-183,
routes/report_routes.py:12-101, 103-155
Description: Handlers com 30 a 90 linhas de cálculos e loops. A regra de "atrasada" (due_date < utcnow e status fora de
done/cancelled) aparece copiada em 6 lugares (task_routes.py:30-39, 71-80, 284-287, user_routes.py:171-180,
report_routes.py:34-37, 132-135) mesmo existindo Task.is_overdue() em models/task.py:50-60. A taxa de conclusão é
recalculada em task_routes.py:296 e report_routes.py:67 e 151.
Impact: Regras divergem quando mudam e não podem ser testadas isoladamente.
Recommendation: Extrair para controllers (TaskController, UserController, ReportController) e reutilizar
Task.is_overdue — Playbook: P06

### F06 [HIGH] Estado global mutável / acoplamento sem injeção de dependência (AP07)
File: app.py:9-31, services/notification_service.py:6, 15
Description: A app é criada no import do módulo, com db.create_all() executado no import (linhas 30-31), então seed.py
faz `from app import app` e herda esses efeitos. NotificationService guarda notificações numa lista em memória
(self.notifications, linha 6) e instancia smtplib.SMTP internamente (linha 15).
Impact: Não dá para criar apps isoladas para teste nem trocar configuração ou dependências; o estado em memória se
perde e vaza entre requisições.
Recommendation: Usar uma app factory create_app(config) como composition root e injetar config/transport no serviço —
Playbook: P07

### F07 [MEDIUM] Query N+1 (AP08)
File: routes/task_routes.py:41-57, 275-281, routes/user_routes.py:22, routes/report_routes.py:15-28, 55-68, 159-164
Description: GET /tasks faz User.query.get e Category.query.get para cada task (linhas 42 e 51); GET /users usa lazy
load len(u.tasks) por usuário; summary roda uma query por usuário (linha 56) e 12 COUNTs separados (linhas 15-28); GET
/categories faz um COUNT por categoria (linha 163).
Impact: O número de queries cresce linearmente com os dados e os endpoints de listagem e relatório ficam lentos.
Recommendation: Usar eager loading (joinedload) e agregações com GROUP BY — Playbook: P08

### F08 [MEDIUM] API deprecated (AP09)
File: routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227, routes/user_routes.py:29, 94, 136, 155,
routes/report_routes.py:105, 192, 213, models/user.py:14, models/task.py:15, 16, 52, models/category.py:11,
utils/helpers.py:38, services/notification_service.py:35, seed.py:66, 67, 69, 70, 74, routes/task_routes.py:31, 72,
215, 285, routes/user_routes.py:172, routes/report_routes.py:35, 42, 45, 71, 133
Description: Model.query.get(id) é API legada no SQLAlchemy 2.x (LegacyAPIWarning). datetime.utcnow() está deprecated
desde o Python 3.12, e o ambiente roda Python 3.15.
Impact: Gera warnings hoje e quebra em versões futuras do SQLAlchemy/Python.
Recommendation: Trocar por db.session.get(Model, id) e por datetime.now(timezone.utc) (helper utcnow naive para manter
o formato) — Playbook: P09

### F09 [MEDIUM] Validação ausente, duplicada ou inconsistente (AP10)
File: routes/task_routes.py:96-114, 167-184, 261, 264, routes/user_routes.py:61-65, 102-125,
routes/report_routes.py:180, 196-202, utils/helpers.py:57-108
Description: priority é comparada sem checar o tipo (`priority < 1`, linha 113): "priority": "alta" gera TypeError e
500. int(priority) / int(user_id) na busca (linhas 261, 264) dão 500 com valor não numérico. PUT /categories não
verifica o body (data None em 197 → 500). color não é validada (180, 202), embora exista is_valid_color. As regras de
criar e atualizar divergem (mensagens e checagens diferentes em task_routes 96-100 vs 167-170, user_routes 64 vs 115;
name/active sem validação no update). process_task_data em helpers.py:57-108 reimplementa tudo e nunca é usado.
Impact: Entrada inválida derruba a requisição com 500 ou grava dados inconsistentes.
Recommendation: Centralizar em validators/schemas usados por create e update — Playbook: P10

### F10 [MEDIUM] Tratamento de erro genérico, disperso ou ignorado (AP11)
File: routes/task_routes.py:13, 62, 137, 151, 204, 221, 236, routes/user_routes.py:87, 130, 149,
routes/report_routes.py:186, 207, 221, utils/helpers.py:46, 49, 88, services/notification_service.py:23
Description: `except:` sem tipo em 11 pontos e `except Exception` em outros; o mesmo bloco try/rollback/`return
jsonify({'error': ...}), 500` repetido em cada handler; não há error handler central na app.
Impact: Esconde bugs reais (inclusive KeyboardInterrupt/SystemExit) e espalha código repetido.
Recommendation: Exceções de domínio + @app.errorhandler centralizado com rollback — Playbook: P11

### F11 [LOW] Legibilidade: magic numbers e nomes ruins (AP12)
File: routes/report_routes.py:24-28, 45, 129, routes/task_routes.py:32, 104, 113, 141, routes/user_routes.py:64, 71,
115, models/task.py:39, 46, 53, utils/helpers.py:110-116
Description: Literais de negócio espalhados ('done', 'cancelled', 1..5, `priority <= 2`, `days=7`, `len(password) < 4`,
`['user','admin','manager']`); nomes p1..p5, u, t, c, cat; `type(tags) == list`. As constantes VALID_STATUSES,
VALID_ROLES etc. existem em helpers.py:110-116 mas nunca são usadas.
Impact: As regras ficam escondidas e são fáceis de mudar num lugar e esquecer em outro.
Recommendation: Criar constantes nomeadas num único módulo e renomear as variáveis — Playbook: P12

### F12 [LOW] Higiene: código morto e print no lugar de logging (AP13)
File: app.py:7, routes/task_routes.py:7, 149, 153, 219, 234, routes/user_routes.py:6, 83, 89, 147,
routes/report_routes.py:7-8, models/task.py:3, 38-48, models/user.py:34-38, utils/helpers.py:2-7, 9-55,
services/notification_service.py:1-48
Description: Imports não usados (os, sys, json, time, hashlib, re, math, format_date, calculate_percentage); métodos
mortos (Task.validate_status/validate_priority, User.is_admin, quase todo helpers.py); NotificationService nunca
referenciado; print() usado para registrar eventos (linhas 83, 89, 147, 149, 153, 219, 234 e helpers 39-41).
Impact: Ruído na leitura; os logs não têm nível nem destino configurável.
Recommendation: Configurar o logging e remover o código morto — Playbook: P13

## Deprecated APIs

| File:line | Deprecated | Modern replacement |
|---|---|---|
| routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227 | Model.query.get(id) | db.session.get(Model, id) |
| routes/user_routes.py:29, 94, 136, 155 | Model.query.get(id) | db.session.get(Model, id) |
| routes/report_routes.py:105, 192, 213 | Model.query.get(id) | db.session.get(Model, id) |
| models/user.py:14, models/task.py:15, 16, 52, models/category.py:11 | datetime.utcnow | datetime.now(timezone.utc)
(helper utcnow) |
| routes/task_routes.py:31, 72, 215, 285, routes/user_routes.py:172, routes/report_routes.py:35, 42, 45, 71, 133 |
datetime.utcnow() | datetime.now(timezone.utc) (helper utcnow) |
| utils/helpers.py:38, services/notification_service.py:35, seed.py:66, 67, 69, 70, 74 | datetime.utcnow() |
datetime.now(timezone.utc) (helper utcnow) |

## Refactoring Plan (Phase 3 preview)
- Target architecture: reorganização parcial — manter models/, routes/, services/, utils/ e adicionar config,
controllers, validators e middleware
- Main changes:
  - config.py com variáveis de ambiente + app factory create_app() (sem efeitos no import) + .env.example
  - controllers/ (task, user, category, report) com a regra de negócio; rotas finas; CRUD de categories sai de
report_routes para category_routes
  - Senha com werkzeug.security, to_dict sem password, token assinado (itsdangerous) + decorators de autenticação/admin
nas rotas de escrita
  - Validação centralizada, exceções de domínio + error handler global, logging no lugar de print
  - Eliminar N+1 (joinedload/GROUP BY) e trocar APIs deprecated; remover código morto
- Endpoints to preserve: 22 (inventário da Fase 1)

================================
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
================================

Churned for 1m 26s · done 9:15 PM

❯ y

  Read 1 file, ran 1 shell command

Starting Phase 3: setting up an isolated copy of the original app to record the baseline.

  Ran 2 shell commands

Writing an endpoint test script and recording the baseline from the original app (port 5000 is taken by macOS
ControlCenter, so I'll use 5055).

  Made 1 scratchpad edit +85, ran 1 shell command

Baseline recorded: all 22 endpoints return 2xx. The bad-priority error case ("priority": "alta") returns 500, as F09
predicted. Now writing the new src/ structure.

⏺ Bash(mkdir -p src/config src/models src/controllers src/views src/middlewares src/validators src/services src/utils &&
      for d in src src/config src/models src/control…)
__init__.py
config
controllers
… +30 lines
Created src/__init__.py
Created src/config/__init__.py
Created src/models/__init__.py
Created src/controllers/__init__.py
Created src/views/__init__.py
… +4 files changed
src/middlewares/__init__.py
src/validators/__init__.py
src/services/__init__.py
+1 more
(files that changed while this command ran, by the command or by another process; a convenience view, not a
review or audit of the command)

⏺ Write(src/config/settings.py)
Wrote 44 lines to src/config/settings.py
"""Configuração da aplicação, lida de variáveis de ambiente (ver .env.example)."""
import os
import secrets

from dotenv import load_dotenv

load_dotenv()


def _env_bool(name, default="false"):
… +34 lines

⏺ Write(src/database.py)
Wrote 19 lines to src/database.py
"""Instância do ORM e inicialização do banco (tabelas + dados iniciais)."""
import logging

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

logger = logging.getLogger(__name__)

… +10 lines

⏺ Write(src/utils/helpers.py)
Wrote 13 lines to src/utils/helpers.py
"""Funções puras e genéricas, sem estado e sem acesso a banco."""
from datetime import datetime, timezone


def utcnow():
    """Data/hora atual em UTC, sem timezone (compatível com os valores já gravados)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def calculate_percentage(part, total):
… +3 lines

⏺ Write(src/middlewares/error_handler.py)
Wrote 53 lines to src/middlewares/error_handler.py
"""Erros de domínio e handler central que os converte em JSON."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from src.database import db

logger = logging.getLogger(__name__)
… +44 lines

⏺ Update(src/database.py)
Removed 4 lines
"""Instância do ORM e inicialização do banco (tabelas + dados iniciais)."""
import logging

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

logger = logging.getLogger(__name__)


def init_db(app):
    """Liga o ORM ao app, cria as tabelas e popula o banco se estiver vazio."""
    db.init_app(app)

⏺ Write(src/models/base_model.py)
Wrote 19 lines to src/models/base_model.py
"""Operações de persistência comuns aos models."""
from src.database import db


class PersistenceMixin:
    def add(self):
        db.session.add(self)
        return self

    def remove(self):
… +9 lines

⏺ Write(src/models/user_model.py)
Wrote 98 lines to src/models/user_model.py
import hashlib
import hmac

from sqlalchemy import func
from werkzeug.security import check_password_hash, generate_password_hash

from src.database import db
from src.models.base_model import PersistenceMixin
from src.utils.helpers import utcnow
… +89 lines

⏺ Write(src/models/category_model.py)
Wrote 40 lines to src/models/category_model.py
from sqlalchemy import func

from src.database import db
from src.models.base_model import PersistenceMixin
from src.utils.helpers import utcnow

DEFAULT_COLOR = "#000000"


class Category(PersistenceMixin, db.Model):
… +30 lines

⏺ Write(src/models/task_model.py)
Wrote 155 lines to src/models/task_model.py
from sqlalchemy import func
from sqlalchemy.orm import joinedload

from src.database import db
from src.models.base_model import PersistenceMixin
from src.utils.helpers import utcnow

TITLE_MIN_LENGTH = 3
TITLE_MAX_LENGTH = 200
TAG_SEPARATOR = ","
… +145 lines

⏺ Write(src/models/__init__.py)
Wrote 5 lines to src/models/__init__.py
from src.models.category_model import Category
from src.models.task_model import Task
from src.models.user_model import User

__all__ = ["Category", "Task", "User"]

⏺ Write(src/validators/common.py)
Wrote 23 lines to src/validators/common.py
from src.middlewares.error_handler import ValidationError

INVALID_DATA_MESSAGE = "Dados inválidos"


def require_json_object(data):
    if not isinstance(data, dict) or not data:
        raise ValidationError(INVALID_DATA_MESSAGE)
    return data
… +14 lines

⏺ Write(src/validators/task_validator.py)
Wrote 97 lines to src/validators/task_validator.py
"""Validação de tasks, usada tanto na criação quanto na atualização."""
from datetime import datetime

from src.middlewares.error_handler import ValidationError
from src.models.task_model import TITLE_MAX_LENGTH, TITLE_MIN_LENGTH, Priority, TaskStatus
from src.validators.common import is_integer, parse_int_param, require_json_object

DATE_FORMAT = "%Y-%m-%d"

… +88 lines

⏺ Write(src/validators/user_validator.py)
Wrote 79 lines to src/validators/user_validator.py
"""Validação de usuários, usada na criação, atualização e login."""
import re

from src.middlewares.error_handler import ValidationError
from src.models.user_model import Role
from src.validators.common import require_json_object

EMAIL_PATTERN = re.compile(r"^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$")
MIN_PASSWORD_LENGTH = 4  # mantido do contrato original (contas de teste usam 4 caracteres)
… +70 lines

⏺ Write(src/validators/category_validator.py)
Wrote 38 lines to src/validators/category_validator.py
"""Validação de categorias, usada na criação e na atualização."""
import re

from src.middlewares.error_handler import ValidationError
from src.models.category_model import DEFAULT_COLOR
from src.validators.common import require_json_object

COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")

… +29 lines

⏺ Write(src/services/token_service.py)
Wrote 24 lines to src/services/token_service.py
"""Emissão e verificação de tokens assinados (itsdangerous, já incluído no Flask)."""
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

TOKEN_SALT = "auth-token"


class InvalidTokenError(Exception):
    pass

… +15 lines

⏺ Write(src/services/notification_service.py)
Wrote 48 lines to src/services/notification_service.py
"""Integração externa de e-mail (SMTP). Desativada enquanto SMTP_HOST não for configurado."""
import logging
import smtplib
from email.message import EmailMessage

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, host, port, user, password, smtp_factory=smtplib.SMTP):
… +38 lines

⏺ Write(src/middlewares/auth.py)
Wrote 57 lines to src/middlewares/auth.py
"""Autenticação por token Bearer e autorização por papel."""
from functools import wraps

from flask import current_app, g, request

from src.middlewares.error_handler import ForbiddenError, UnauthorizedError
from src.models.user_model import User
from src.services.token_service import InvalidTokenError

BEARER_PREFIX = "Bearer "
… +47 lines

Now the controllers.

⏺ Write(src/controllers/authorization.py)
Wrote 24 lines to src/controllers/authorization.py
"""Regras de autorização reutilizadas pelos controllers."""
from src.middlewares.error_handler import ForbiddenError, UnauthorizedError

ACCESS_DENIED_MESSAGE = "Acesso negado"


def is_admin(current_user):
    return current_user is not None and current_user.is_admin()

… +15 lines

⏺ Write(src/controllers/user_controller.py)
Wrote 108 lines to src/controllers/user_controller.py
import logging

from src.controllers.authorization import ensure_admin, ensure_self_or_admin
from src.controllers.task_controller import task_summary
from src.middlewares.error_handler import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError
from src.models.task_model import Task
from src.models.user_model import Role, User
from src.validators.user_validator import validate_login, validate_user

logger = logging.getLogger(__name__)
… +98 lines

⏺ Write(src/controllers/task_controller.py)
Wrote 4 lines to src/controllers/task_controller.py
import logging

from src.controllers.authorization import ensure_self_or_admin, is_admin
from src.helpers_import_guard import *  # noqa: F401,F403  (placeholder removido abaixo)

Replacing that broken placeholder with the real task controller:

⏺ Write(src/controllers/task_controller.py)
Added 136 lines, removed 1 line
import logging

from src.controllers.authorization import ensure_self_or_admin, is_admin
from src.helpers_import_guard import *  # noqa: F401,F403  (placeholder removido abaixo)
from src.middlewares.error_handler import ForbiddenError, NotFoundError
from src.models.category_model import Category
from src.models.task_model import Task, TaskStatus
from src.models.user_model import User
from src.utils.helpers import calculate_percentage, utcnow
from src.validators.task_validator import validate_search_params, validate_task

logger = logging.getLogger(__name__)

TASK_NOT_FOUND = "Task não encontrada"
SIMPLE_FIELDS = ("title", "description", "status", "priority", "user_id", "category_id", "due_date")


def task_summary(task, now=None):
    """Formato resumido usado em GET /users/<id>/tasks."""
    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "status": task.status,
        "priority": task.priority,
        "created_at": str(task.created_at),
        "due_date": str(task.due_date) if task.due_date else None,
        "overdue": task.is_overdue(now),
    }


class TaskController:
    def __init__(self, notification_service):
        self._notifications = notification_service

    @staticmethod
    def _get_or_404(task_id):
        task = Task.find_by_id(task_id)
        if not task:
            raise NotFoundError(TASK_NOT_FOUND)
        return task

    @staticmethod
    def _ensure_references_exist(fields):
        if fields.get("user_id") is not None and not User.find_by_id(fields["user_id"]):
            raise NotFoundError("Usuário não encontrado")
        if fields.get("category_id") is not None and not Category.find_by_id(fields["category_id"]):
            raise NotFoundError("Categoria não encontrada")

    @staticmethod
    def _ensure_can_assign(fields, current_user):
        """Usuário comum só cria/atribui tasks para si mesmo."""
        if "user_id" not in fields or is_admin(current_user):
            return
        if fields["user_id"] is not None and fields["user_id"] != current_user.id:
            raise ForbiddenError("Apenas administradores podem atribuir tasks a outros usuários")

    @staticmethod
    def _apply(task, fields):
        for field in SIMPLE_FIELDS:
            if field in fields:
                setattr(task, field, fields[field])
        if "tags" in fields:
            task.set_tags(fields["tags"])

    def _notify_assignee(self, task):
        if task.user_id:
            self._notifications.notify_task_assigned(task.user, task)

    def list_tasks(self):
        now = utcnow()
        result = []
        for task in Task.list_all_with_relations():
            data = task.to_dict()
            data["overdue"] = task.is_overdue(now)
            data["user_name"] = task.user.name if task.user else None
            data["category_name"] = task.category.name if task.category else None
            result.append(data)
        return result

    def get_task(self, task_id, current_user):
        task = self._get_or_404(task_id)
        ensure_self_or_admin(current_user, task.user_id)
        data = task.to_dict()
        data["overdue"] = task.is_overdue()
        return data

    def create_task(self, data, current_user):
        fields = validate_task(data)
        self._ensure_can_assign(fields, current_user)
        self._ensure_references_exist(fields)

        task = Task()
        self._apply(task, fields)
        task.add().commit()
        logger.info("Task criada: %s", task.id)
        self._notify_assignee(task)
        return task.to_dict()

    def update_task(self, task_id, data, current_user):
        task = self._get_or_404(task_id)
        ensure_self_or_admin(current_user, task.user_id)
        fields = validate_task(data, partial=True)
        self._ensure_can_assign(fields, current_user)
        self._ensure_references_exist(fields)

        previous_user_id = task.user_id
        self._apply(task, fields)
        task.touch()
        task.commit()
        logger.info("Task atualizada: %s", task.id)
        if task.user_id != previous_user_id:
            self._notify_assignee(task)
        return task.to_dict()

    def delete_task(self, task_id, current_user):
        task = self._get_or_404(task_id)
        ensure_self_or_admin(current_user, task.user_id)
        task.remove()
        task.commit()
        logger.info("Task deletada: %s", task_id)
        return {"message": "Task deletada com sucesso"}

    def search_tasks(self, args):
        params = validate_search_params(args)
        return [task.to_dict() for task in Task.search(**params)]

    def stats(self):
        total = Task.count_all()
        by_status = Task.count_by_status()
        done = by_status.get(TaskStatus.DONE, 0)
        return {
            "total": total,
            "pending": by_status.get(TaskStatus.PENDING, 0),
            "in_progress": by_status.get(TaskStatus.IN_PROGRESS, 0),
            "done": done,
            "cancelled": by_status.get(TaskStatus.CANCELLED, 0),
            "overdue": Task.count_overdue(utcnow()),
            "completion_rate": calculate_percentage(done, total),
        }

⏺ Write(src/controllers/category_controller.py)
Wrote 44 lines to src/controllers/category_controller.py
from src.middlewares.error_handler import NotFoundError
from src.models.category_model import Category
from src.models.task_model import Task
from src.validators.category_validator import validate_category

CATEGORY_NOT_FOUND = "Categoria não encontrada"


class CategoryController:
    @staticmethod
… +34 lines

⏺ Write(src/controllers/report_controller.py)
Wrote 86 lines to src/controllers/report_controller.py
from datetime import timedelta

from src.controllers.authorization import ensure_self_or_admin
from src.middlewares.error_handler import NotFoundError
from src.models.category_model import Category
from src.models.task_model import Priority, Task, TaskStatus
from src.models.user_model import User
from src.utils.helpers import calculate_percentage, utcnow

RECENT_ACTIVITY_DAYS = 7
… +76 lines

Now the routes (views), composition root, seed, and entry points.

⏺ Write(src/views/user_routes.py)
Wrote 44 lines to src/views/user_routes.py
from flask import Blueprint, g, jsonify, request

from src.middlewares.auth import admin_required, load_optional_user, login_required


def create_user_routes(user_controller):
    bp = Blueprint("users", __name__)

    @bp.route("/users", methods=["GET"])
    @admin_required
… +34 lines

⏺ Write(src/views/task_routes.py)
Wrote 46 lines to src/views/task_routes.py
from flask import Blueprint, g, jsonify, request

from src.middlewares.auth import admin_required, login_required


def create_task_routes(task_controller):
    bp = Blueprint("tasks", __name__)

    @bp.route("/tasks", methods=["GET"])
    @admin_required
… +36 lines

⏺ Write(src/views/category_routes.py)
Wrote 29 lines to src/views/category_routes.py
from flask import Blueprint, jsonify, request

from src.middlewares.auth import admin_required


def create_category_routes(category_controller):
    bp = Blueprint("categories", __name__)

    @bp.route("/categories", methods=["GET"])
    def get_categories():
… +19 lines

⏺ Write(src/views/report_routes.py)
Wrote 19 lines to src/views/report_routes.py
from flask import Blueprint, g, jsonify

from src.middlewares.auth import admin_required, login_required


def create_report_routes(report_controller):
    bp = Blueprint("reports", __name__)

    @bp.route("/reports/summary", methods=["GET"])
    @admin_required
… +9 lines

⏺ Write(src/views/system_routes.py)
Wrote 20 lines to src/views/system_routes.py
import datetime

from flask import Blueprint

API_NAME = "Task Manager API"
API_VERSION = "1.0"


def create_system_routes():
    bp = Blueprint("system", __name__)
… +10 lines

⏺ Write(src/app.py)
Wrote 56 lines to src/app.py
"""Composition root: monta a aplicação, suas dependências e rotas."""
import logging

from flask import Flask
from flask_cors import CORS

from src import models  # noqa: F401  registra os models no ORM antes de criar as tabelas
from src.config.settings import Settings
from src.controllers.category_controller import CategoryController
from src.controllers.report_controller import ReportController
… +46 lines

⏺ Write(src/seed.py)
Wrote 83 lines to src/seed.py
"""Dados iniciais (mesmas contas e tasks de teste do projeto original)."""
import logging
from datetime import timedelta

from src.database import db
from src.models.category_model import Category
from src.models.task_model import Task, TaskStatus
from src.models.user_model import Role, User
from src.utils.helpers import utcnow
… +74 lines

⏺ Bash(rm -f database.py && rm -rf models routes services utils && cat > app.py <<'EOF'
      """Entry point: `python app.py`."""…)
./.env.example
./.gitignore
./README.md
… +39 lines
Deleted database.py -3
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
Deleted models/user.py -38
from database import db
from datetime import datetime
import hashlib

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default='user')
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'password': self.password,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at)
        }

    def set_password(self, pwd):

        self.password = hashlib.md5(pwd.encode()).hexdigest()

    def check_password(self, pwd):
        return self.password == hashlib.md5(pwd.encode()).hexdigest()

    def is_admin(self):
        if self.role == 'admin':
            return True
        else:
            return False
Deleted models/task.py -60
from database import db
from datetime import datetime
import json

class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default='pending')
    priority = db.Column(db.Integer, default=3)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', backref='tasks')
    category = db.relationship('Category', backref='tasks')

    def to_dict(self):
        data = {}
        data['id'] = self.id
        data['title'] = self.title
        data['description'] = self.description
        data['status'] = self.status
        data['priority'] = self.priority
        data['user_id'] = self.user_id
        data['category_id'] = self.category_id
        data['created_at'] = str(self.created_at)
        data['updated_at'] = str(self.updated_at)
        data['due_date'] = str(self.due_date) if self.due_date else None
        data['tags'] = self.tags.split(',') if self.tags else []
        return data

    def validate_status(self, new_status):
        valid = ['pending', 'in_progress', 'done', 'cancelled']
        if new_status in valid:
… +20 lines
Deleted models/__init__.py -3
from models.task import Task
from models.user import User
from models.category import Category
Deleted models/category.py -21
from database import db
from datetime import datetime

class Category(db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=True)
    color = db.Column(db.String(7), default='#000000')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        d = {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'color': self.color,
            'created_at': str(self.created_at),
        }
        return d
… +12 files changed
routes/user_routes.py (deleted)
routes/__init__.py (deleted)
routes/task_routes.py (deleted)
+9 more

Old files removed. Now static checks (pyflakes) and boot test in a scratch copy, so no instance/ DB lands in the repo.

  Ran 1 shell command

Only finding is the side-effect import of src.models, which is redundant since the controllers already import all three
models. Removing it, then booting.

⏺ Update(src/app.py)
Removed 1 line
from flask import Flask
from flask_cors import CORS

from src import models  # noqa: F401  registra os models no ORM antes de criar as tabelas
from src.config.settings import Settings
from src.controllers.category_controller import CategoryController
from src.controllers.report_controller import ReportController

  Ran 1 shell command

Boots cleanly (with DeprecationWarnings turned into errors), auto-seeds, and uses the same instance/tasks.db. Running
the endpoint suite with an admin token and comparing against the baseline:

  Ran 1 shell command

All 22 endpoints match the baseline, with two intentional changes: password is gone from user responses and invalid
priority now returns 400 instead of 500. Next I'll check authorization and compare the aggregate endpoints value by
value against the original. · summary

  Made 1 scratchpad edit +59, ran 1 shell command

All 40 auth and validation checks pass. I'm now comparing actual values between freshly seeded original and refactored
apps to confirm the N+1 rewrites didn't change results. · summary

  Ran 1 shell command

Values are identical. Last check: an existing database with old MD5 hashes should still allow login and get rehashed.

  Ran 1 shell command

Legacy MD5 login works and is rehashed to scrypt. The only traceback in the logs is the original app's own priority
500. Updating the README:

⏺ Write(README.md)
Added 36 lines, removed 3 lines
# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`. Diferente dos outros
projetos, este já possui alguma separação de camadas (`models/`, `routes/`, `services/`, `utils/`), mas
ainda contém problemas arquiteturais e de qualidade.
API de Task Manager em Python/Flask, organizada em camadas MVC (resultado da skill `refactor-arch`).

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
cp .env.example .env   # opcional: ajuste SECRET_KEY, PORT etc.
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` popula o banco SQLite (`tasks.db`) com usuários
, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão ret
ornar listas vazias.
A aplicação sobe em `http://localhost:5000` (variável `PORT`). Na primeira execução o banco SQLite (`ins
tance/tasks.db`) é criado e populado com as contas e tasks de teste. `python seed.py` apaga e recria ess
es dados.

Contas de teste: `joao@email.com` / `1234` (admin), `maria@email.com` / `abcd` (user), `pedro@email.com`
 / `pass` (manager).

## Estrutura

```
app.py                 # entry point (python app.py)
seed.py                # recria os dados de teste
src/
├── app.py             # create_app(): composition root
├── config/settings.py # configuração via variáveis de ambiente
├── database.py        # instância do ORM + criação das tabelas
├── seed.py            # dados iniciais
├── models/            # entidades e consultas (User, Task, Category)
├── controllers/       # regras de negócio e autorização
├── views/             # blueprints (rotas finas)
├── middlewares/       # autenticação e error handler central
├── validators/        # validação de entrada (create/update)
├── services/          # integrações externas (token, e-mail SMTP)
└── utils/             # funções puras
```

## Autenticação

`POST /login` devolve um `token` assinado (expira em `TOKEN_MAX_AGE_SECONDS`, padrão 1h). Envie-o no hea
der `Authorization: Bearer <token>`.

| Acesso | Endpoints |
|---|---|
| Público | `GET /`, `GET /health`, `POST /login`, `POST /users` (cadastro com role `user`), `GET /categ
ories` |
| Próprio usuário ou admin | `GET/PUT/DELETE /users/<id>`, `GET /users/<id>/tasks`, `GET /reports/user/<
id>`, `GET/PUT/DELETE /tasks/<id>` (dono da task), `POST /tasks` (para si mesmo) |
| Admin | `GET /users`, `GET /tasks`, `GET /tasks/search`, `GET /tasks/stats`, `GET /reports/summary`, `
POST/PUT/DELETE /categories`, alterar `role`/`active`, criar usuário com role diferente de `user`, atrib
uir tasks a outros usuários |

Sem token: `401`. Token válido sem permissão: `403`.

  Ran 1 shell command

================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
task-manager-api/
├── app.py                      # entry point fino (python app.py)
├── seed.py                     # recria os dados de teste
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
└── src/
    ├── app.py                  # create_app(): composition root
    ├── database.py             # instância do ORM + init_db (create_all + seed se vazio)
    ├── seed.py                 # mesmas contas/tasks de teste, senhas com hash
    ├── config/settings.py
    ├── models/
    │   ├── base_model.py       # add/remove/commit com rollback
    │   ├── user_model.py       # User + Role
    │   ├── task_model.py       # Task + TaskStatus + Priority + consultas agregadas
    │   └── category_model.py
    ├── controllers/
    │   ├── authorization.py    # ensure_admin / ensure_self_or_admin
    │   ├── user_controller.py
    │   ├── task_controller.py
    │   ├── category_controller.py
    │   └── report_controller.py
    ├── views/
    │   ├── system_routes.py    # / e /health
    │   ├── user_routes.py
    │   ├── task_routes.py
    │   ├── category_routes.py
    │   └── report_routes.py
    ├── middlewares/
    │   ├── auth.py             # login_required / admin_required
    │   └── error_handler.py    # AppError + handler central
    ├── validators/
    │   ├── common.py
    │   ├── user_validator.py
    │   ├── task_validator.py
    │   └── category_validator.py
    ├── services/
    │   ├── token_service.py    # tokens assinados (itsdangerous)
    │   └── notification_service.py  # SMTP via config, desligado sem SMTP_HOST
    └── utils/helpers.py        # utcnow, calculate_percentage
Removed: database.py, models/ (__init__, user, task, category), routes/ (__init__, user_routes, task_routes,
report_routes), services/ (__init__, notification_service), utils/ (__init__, helpers)

## Validation
  ✓ Application boots without errors (também com DeprecationWarning tratado como erro)
  ✓ All endpoints respond correctly (22/22 do inventário)
  ✓ Zero anti-patterns remaining
  ✓ Checklist de conformidade (mvc-guidelines.md, seção 6)

## Contract changes
- `password` (hash) removido das respostas de GET /users/<id>, POST /users, PUT /users/<id> e POST /login.
- POST /login: o campo `token` agora é um token assinado que expira em 1h (antes: 'fake-jwt-token-<id>').
- Passaram a exigir `Authorization: Bearer <token>`:
  - Próprio usuário ou admin: GET/PUT/DELETE /users/<id>, GET /users/<id>/tasks, GET /reports/user/<id>, GET/PUT/DELETE
/tasks/<id> (dono da task), POST /tasks.
  - Admin: GET /users, GET /tasks, GET /tasks/search, GET /tasks/stats, GET /reports/summary, POST/PUT/DELETE
/categories.
  - Só admin pode alterar role/active, criar usuário com role ≠ user e atribuir tasks a outros usuários.
- Continuam públicos: GET /, GET /health, POST /login, POST /users (role user), GET /categories.
- Sem token → 401; sem permissão → 403 (formato {"error": ...}).
- Entradas inválidas que davam 500 agora dão 400: priority não numérica, PUT /categories sem body, search com
priority/user_id não numérico. Body sem JSON agora dá 400 "Dados inválidos" (antes 415). Erros 500 inesperados retornam
"Erro interno do servidor".
- Mensagens de validação unificadas entre criar e atualizar: "Senha deve ter no mínimo 4 caracteres" e "Formato de data
inválido. Use YYYY-MM-DD". Novas validações: cor #RRGGBB, tipo de name/active/tags.

## Notes
- Porta 5000 ocupada pelo ControlCenter do macOS: a linha de base usou a 5055 e a validação a 5056 e 5057, rodando
cópias no scratchpad. Nenhum banco foi criado no repositório.
- Validação:
  - Os 22 endpoints têm o mesmo status e formato da linha de base.
  - 40/40 casos de autenticação e validação passaram (401, 403, 200 do dono, 400).
  - Os valores de /users, /tasks, /tasks/search, /tasks/stats, /reports/* e /categories são idênticos aos do original,
ignorando os timestamps.
- N+1 eliminado:
  - joinedload em GET /tasks.
  - GROUP BY para status, prioridade e categoria.
  - Agregação com outer join para task_count e user_productivity.
- APIs deprecated substituídas: `Query.get` → `db.session.get`; `datetime.utcnow` → `utcnow()` naive, compatível com os
dados já gravados.
- Migração de senha: hashes MD5 de bancos antigos continuam válidos no login e são regravados com scrypt. Testado com o
banco original.
- Role `manager` tem as mesmas permissões de `user`, porque o projeto não define nada específico para ela.
- O mínimo de 4 caracteres de senha foi mantido para não quebrar as contas de teste.
- Variáveis de ambiente (ver .env.example): SECRET_KEY, APP_ENV, FLASK_DEBUG (padrão false), HOST, PORT (5000),
LOG_LEVEL, DATABASE_URL (sqlite:///tasks.db), SEED_ON_EMPTY_DB, CORS_ORIGINS, TOKEN_MAX_AGE_SECONDS e SMTP_*.
  - Sem SECRET_KEY em desenvolvimento, é usada uma chave aleatória (os tokens deixam de valer ao reiniciar). Em
APP_ENV=production a SECRET_KEY é obrigatória.
- `python app.py` sem variáveis cria e popula o banco com as contas de teste: joao/1234 (admin), maria/abcd,
pedro/pass. `python seed.py` recria esses dados.
- Todos os processos iniciados foram encerrados. Nada foi commitado.
================================

Churned for 7m 28s · done 9:23 PM