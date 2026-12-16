from datetime import timedelta

from src.controllers.authorization import ensure_self_or_admin
from src.middlewares.error_handler import NotFoundError
from src.models.category_model import Category
from src.models.task_model import Priority, Task, TaskStatus
from src.models.user_model import User
from src.utils.helpers import calculate_percentage, utcnow

RECENT_ACTIVITY_DAYS = 7


class ReportController:
    def summary(self):
        now = utcnow()
        since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
        by_status = Task.count_by_status()
        by_priority = Task.count_by_priority()
        overdue_tasks = Task.list_overdue(now)

        return {
            "generated_at": str(now),
            "overview": {
                "total_tasks": Task.count_all(),
                "total_users": User.count_all(),
                "total_categories": Category.count_all(),
            },
            "tasks_by_status": {status: by_status.get(status, 0) for status in TaskStatus.ALL},
            "tasks_by_priority": {
                label: by_priority.get(priority, 0) for priority, label in Priority.LABELS.items()
            },
            "overdue": {
                "count": len(overdue_tasks),
                "tasks": [
                    {
                        "id": task.id,
                        "title": task.title,
                        "due_date": str(task.due_date),
                        "days_overdue": (now - task.due_date).days,
                    }
                    for task in overdue_tasks
                ],
            },
            "recent_activity": {
                "tasks_created_last_7_days": Task.count_created_since(since),
                "tasks_completed_last_7_days": Task.count_completed_since(since),
            },
            "user_productivity": [
                {
                    "user_id": user_id,
                    "user_name": user_name,
                    "total_tasks": total,
                    "completed_tasks": completed,
                    "completion_rate": calculate_percentage(completed, total),
                }
                for user_id, user_name, total, completed in User.productivity_stats(TaskStatus.DONE)
            ],
        }

    def user_report(self, user_id, current_user):
        user = User.find_by_id(user_id)
        if not user:
            raise NotFoundError("Usuário não encontrado")
        ensure_self_or_admin(current_user, user.id)

        now = utcnow()
        tasks = Task.list_by_user(user.id)
        by_status = {status: 0 for status in TaskStatus.ALL}
        for task in tasks:
            if task.status in by_status:
                by_status[task.status] += 1
        done = by_status[TaskStatus.DONE]

        return {
            "user": {"id": user.id, "name": user.name, "email": user.email},
            "statistics": {
                "total_tasks": len(tasks),
                "done": done,
                "pending": by_status[TaskStatus.PENDING],
                "in_progress": by_status[TaskStatus.IN_PROGRESS],
                "cancelled": by_status[TaskStatus.CANCELLED],
                "overdue": sum(1 for task in tasks if task.is_overdue(now)),
                "high_priority": sum(1 for task in tasks if task.priority <= Priority.HIGH_THRESHOLD),
                "completion_rate": calculate_percentage(done, len(tasks)),
            },
        }
