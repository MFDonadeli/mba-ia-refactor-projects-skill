"""Dados iniciais (mesmas contas e tasks de teste do projeto original)."""
import logging
from datetime import timedelta

from src.database import db
from src.models.category_model import Category
from src.models.task_model import Task, TaskStatus
from src.models.user_model import Role, User
from src.utils.helpers import utcnow

logger = logging.getLogger(__name__)

# Senhas de teste mantidas do projeto original (gravadas com hash seguro).
USERS = [
    {"name": "João Silva", "email": "joao@email.com", "password": "1234", "role": Role.ADMIN},
    {"name": "Maria Santos", "email": "maria@email.com", "password": "abcd", "role": Role.USER},
    {"name": "Pedro Oliveira", "email": "pedro@email.com", "password": "pass", "role": Role.MANAGER},
]

CATEGORIES = [
    {"name": "Backend", "description": "Tarefas de backend", "color": "#3498db"},
    {"name": "Frontend", "description": "Tarefas de frontend", "color": "#2ecc71"},
    {"name": "DevOps", "description": "Tarefas de infraestrutura", "color": "#e74c3c"},
    {"name": "Bug", "description": "Correção de bugs", "color": "#e67e22"},
]

# (título, descrição, status, prioridade, índice do usuário, índice da categoria, dias até o prazo, tags)
TASKS = [
    ("Implementar autenticação JWT", "Adicionar autenticação real com JWT", TaskStatus.PENDING, 1, 0, 0, -3, None),
    ("Criar tela de login", "Tela de login responsiva", TaskStatus.IN_PROGRESS, 2, 1, 1, 5, None),
    ("Configurar CI/CD", "Pipeline com GitHub Actions", TaskStatus.DONE, 2, 2, 2, None, "devops,ci,github"),
    ("Corrigir bug no filtro de busca", "Filtro não funciona com caracteres especiais", TaskStatus.PENDING, 1, 0, 3, -1, None),
    ("Adicionar paginação na API", "Endpoints retornam todos os registros", TaskStatus.PENDING, 3, 0, 0, 10, None),
    ("Escrever testes unitários", "Cobertura mínima de 80%", TaskStatus.PENDING, 2, 1, 0, None, None),
    ("Documentar API com Swagger", "Gerar documentação automática", TaskStatus.CANCELLED, 4, 2, 0, None, None),
    ("Refatorar models", "Melhorar organização dos models", TaskStatus.IN_PROGRESS, 3, 1, 0, None, "refactor,tech-debt"),
    ("Configurar monitoramento", "Prometheus + Grafana", TaskStatus.PENDING, 4, 2, 2, 20, None),
    ("Melhorar validações de input", "Usar marshmallow ou pydantic", TaskStatus.PENDING, 3, 0, 0, None, "improvement,validation"),
]


def _clear():
    db.session.execute(db.delete(Task))
    db.session.execute(db.delete(User))
    db.session.execute(db.delete(Category))
    db.session.commit()


def seed_data(reset=True):
    if reset:
        _clear()

    users = []
    for data in USERS:
        user = User(name=data["name"], email=data["email"], role=data["role"])
        user.set_password(data["password"])
        users.append(user.add())
    categories = [Category(**data).add() for data in CATEGORIES]
    db.session.flush()

    now = utcnow()
    for title, description, status, priority, user_index, category_index, due_in_days, tags in TASKS:
        Task(
            title=title,
            description=description,
            status=status,
            priority=priority,
            user_id=users[user_index].id,
            category_id=categories[category_index].id,
            due_date=now + timedelta(days=due_in_days) if due_in_days is not None else None,
            tags=tags,
        ).add()
    db.session.commit()

    logger.info(
        "Seed concluído: %s usuários, %s categorias, %s tasks",
        User.count_all(), Category.count_all(), Task.count_all(),
    )


def seed_if_empty():
    if User.count_all() == 0:
        seed_data(reset=False)
