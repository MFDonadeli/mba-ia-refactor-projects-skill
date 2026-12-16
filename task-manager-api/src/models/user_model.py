import hashlib
import hmac

from sqlalchemy import func
from werkzeug.security import check_password_hash, generate_password_hash

from src.database import db
from src.models.base_model import PersistenceMixin
from src.utils.helpers import utcnow

LEGACY_MD5_HEX_LENGTH = 32


class Role:
    USER = "user"
    ADMIN = "admin"
    MANAGER = "manager"
    ALL = (USER, ADMIN, MANAGER)
    DEFAULT = USER


class User(PersistenceMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=Role.DEFAULT)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    tasks = db.relationship("Task", back_populates="user")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "active": self.active,
            "created_at": str(self.created_at),
        }

    def set_password(self, raw_password):
        self.password = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        if self.has_legacy_password_hash():
            legacy_hash = hashlib.md5(raw_password.encode()).hexdigest()
            return hmac.compare_digest(self.password, legacy_hash)
        return check_password_hash(self.password, raw_password)

    def has_legacy_password_hash(self):
        """Hash MD5 gravado pela versão antiga: deve ser substituído no próximo login."""
        return "$" not in self.password and len(self.password) == LEGACY_MD5_HEX_LENGTH

    def is_admin(self):
        return self.role == Role.ADMIN

    @classmethod
    def find_by_id(cls, user_id):
        return db.session.get(cls, user_id)

    @classmethod
    def find_by_email(cls, email):
        return db.session.scalars(db.select(cls).filter_by(email=email)).first()

    @classmethod
    def count_all(cls):
        return db.session.scalar(db.select(func.count(cls.id)))

    @classmethod
    def list_with_task_counts(cls):
        """[(user, task_count)] em uma única query."""
        from src.models.task_model import Task

        query = (
            db.select(cls, func.count(Task.id))
            .outerjoin(Task, Task.user_id == cls.id)
            .group_by(cls.id)
            .order_by(cls.id)
        )
        return db.session.execute(query).all()

    @classmethod
    def productivity_stats(cls, done_status):
        """[(id, name, total_tasks, completed_tasks)] em uma única query."""
        from src.models.task_model import Task

        completed = func.coalesce(func.sum(db.case((Task.status == done_status, 1), else_=0)), 0)
        query = (
            db.select(cls.id, cls.name, func.count(Task.id), completed)
            .outerjoin(Task, Task.user_id == cls.id)
            .group_by(cls.id)
            .order_by(cls.id)
        )
        return db.session.execute(query).all()
