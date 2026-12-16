import logging

from src.controllers.authorization import ensure_admin, ensure_self_or_admin
from src.controllers.task_controller import task_summary
from src.middlewares.error_handler import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError
from src.models.task_model import Task
from src.models.user_model import Role, User
from src.validators.user_validator import validate_login, validate_user

logger = logging.getLogger(__name__)

USER_NOT_FOUND = "Usuário não encontrado"
ADMIN_ONLY_FIELDS = ("role", "active")


class UserController:
    def __init__(self, token_service):
        self._token_service = token_service

    @staticmethod
    def _get_or_404(user_id):
        user = User.find_by_id(user_id)
        if not user:
            raise NotFoundError(USER_NOT_FOUND)
        return user

    @staticmethod
    def _ensure_email_available(email, user_id=None):
        existing = User.find_by_email(email)
        if existing and existing.id != user_id:
            raise ConflictError("Email já cadastrado")

    def list_users(self):
        result = []
        for user, task_count in User.list_with_task_counts():
            data = user.to_dict()
            data["task_count"] = task_count
            result.append(data)
        return result

    def get_user(self, user_id, current_user):
        user = self._get_or_404(user_id)
        ensure_self_or_admin(current_user, user.id)
        data = user.to_dict()
        data["tasks"] = [task.to_dict() for task in Task.list_by_user(user.id)]
        return data

    def create_user(self, data, current_user):
        fields = validate_user(data)
        self._ensure_email_available(fields["email"])
        if fields["role"] != Role.DEFAULT:
            ensure_admin(current_user, "Apenas administradores podem definir o role")

        user = User(name=fields["name"], email=fields["email"], role=fields["role"])
        user.set_password(fields["password"])
        user.add().commit()
        logger.info("Usuário criado: %s", user.id)
        return user.to_dict()

    def update_user(self, user_id, data, current_user):
        user = self._get_or_404(user_id)
        ensure_self_or_admin(current_user, user.id)
        fields = validate_user(data, partial=True)

        if any(field in fields for field in ADMIN_ONLY_FIELDS):
            ensure_admin(current_user, "Apenas administradores podem alterar role ou active")
        if "email" in fields:
            self._ensure_email_available(fields["email"], user.id)

        for field in ("name", "email", "role", "active"):
            if field in fields:
                setattr(user, field, fields[field])
        if "password" in fields:
            user.set_password(fields["password"])
        user.commit()
        return user.to_dict()

    def delete_user(self, user_id, current_user):
        user = self._get_or_404(user_id)
        ensure_self_or_admin(current_user, user.id)
        for task in Task.list_by_user(user.id):
            task.remove()
        user.remove()
        user.commit()
        logger.info("Usuário deletado: %s", user_id)
        return {"message": "Usuário deletado com sucesso"}

    def get_user_tasks(self, user_id, current_user):
        user = self._get_or_404(user_id)
        ensure_self_or_admin(current_user, user.id)
        return [task_summary(task) for task in Task.list_by_user(user.id)]

    def login(self, data):
        email, password = validate_login(data)
        user = User.find_by_email(email)
        if not user or not user.check_password(password):
            raise UnauthorizedError("Credenciais inválidas")
        if not user.active:
            raise ForbiddenError("Usuário inativo")
        if user.has_legacy_password_hash():
            user.set_password(password)
            user.commit()
            logger.info("Hash de senha legado migrado para o usuário %s", user.id)
        return {
            "message": "Login realizado com sucesso",
            "user": user.to_dict(),
            "token": self._token_service.generate(user),
        }
