import logging

from src.controllers.authorization import ensure_self_or_admin, is_admin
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
