from sqlalchemy import func
from sqlalchemy.orm import joinedload

from src.database import db
from src.models.base_model import PersistenceMixin
from src.utils.helpers import utcnow

TITLE_MIN_LENGTH = 3
TITLE_MAX_LENGTH = 200
TAG_SEPARATOR = ","


class TaskStatus:
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    CANCELLED = "cancelled"
    ALL = (PENDING, IN_PROGRESS, DONE, CANCELLED)
    CLOSED = (DONE, CANCELLED)
    DEFAULT = PENDING


class Priority:
    MIN = 1
    MAX = 5
    DEFAULT = 3
    HIGH_THRESHOLD = 2  # prioridades 1 e 2 contam como "alta prioridade"
    LABELS = {1: "critical", 2: "high", 3: "medium", 4: "low", 5: "minimal"}


class Task(PersistenceMixin, db.Model):
    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=TaskStatus.DEFAULT)
    priority = db.Column(db.Integer, default=Priority.DEFAULT)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship("User", back_populates="tasks")
    category = db.relationship("Category", back_populates="tasks")

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "priority": self.priority,
            "user_id": self.user_id,
            "category_id": self.category_id,
            "created_at": str(self.created_at),
            "updated_at": str(self.updated_at),
            "due_date": str(self.due_date) if self.due_date else None,
            "tags": self.tags.split(TAG_SEPARATOR) if self.tags else [],
        }

    def is_overdue(self, now=None):
        if not self.due_date or self.status in TaskStatus.CLOSED:
            return False
        return self.due_date < (now or utcnow())

    def set_tags(self, tags):
        self.tags = TAG_SEPARATOR.join(tags) if isinstance(tags, list) else tags

    def touch(self):
        self.updated_at = utcnow()

    # ---- consultas ----

    @classmethod
    def find_by_id(cls, task_id):
        return db.session.get(cls, task_id)

    @classmethod
    def list_all_with_relations(cls):
        query = (
            db.select(cls)
            .options(joinedload(cls.user), joinedload(cls.category))
            .order_by(cls.id)
        )
        return db.session.scalars(query).unique().all()

    @classmethod
    def list_by_user(cls, user_id):
        return db.session.scalars(db.select(cls).filter_by(user_id=user_id).order_by(cls.id)).all()

    @classmethod
    def search(cls, text=None, status=None, priority=None, user_id=None):
        query = db.select(cls)
        if text:
            pattern = f"%{text}%"
            query = query.where(db.or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            query = query.where(cls.status == status)
        if priority is not None:
            query = query.where(cls.priority == priority)
        if user_id is not None:
            query = query.where(cls.user_id == user_id)
        return db.session.scalars(query.order_by(cls.id)).all()

    @classmethod
    def count_all(cls):
        return db.session.scalar(db.select(func.count(cls.id)))

    @classmethod
    def _count_grouped_by(cls, column):
        rows = db.session.execute(db.select(column, func.count(cls.id)).group_by(column)).all()
        return {key: count for key, count in rows}

    @classmethod
    def count_by_status(cls):
        return cls._count_grouped_by(cls.status)

    @classmethod
    def count_by_priority(cls):
        return cls._count_grouped_by(cls.priority)

    @classmethod
    def count_by_category(cls):
        return cls._count_grouped_by(cls.category_id)

    @classmethod
    def _overdue_filter(cls, now):
        return (
            cls.due_date.isnot(None),
            cls.due_date < now,
            cls.status.notin_(TaskStatus.CLOSED),
        )

    @classmethod
    def count_overdue(cls, now):
        return db.session.scalar(db.select(func.count(cls.id)).where(*cls._overdue_filter(now)))

    @classmethod
    def list_overdue(cls, now):
        query = db.select(cls).where(*cls._overdue_filter(now)).order_by(cls.id)
        return db.session.scalars(query).all()

    @classmethod
    def count_created_since(cls, since):
        return db.session.scalar(db.select(func.count(cls.id)).where(cls.created_at >= since))

    @classmethod
    def count_completed_since(cls, since):
        query = db.select(func.count(cls.id)).where(
            cls.status == TaskStatus.DONE, cls.updated_at >= since
        )
        return db.session.scalar(query)
