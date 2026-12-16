from src.middlewares.error_handler import NotFoundError
from src.models.category_model import Category
from src.models.task_model import Task
from src.validators.category_validator import validate_category

CATEGORY_NOT_FOUND = "Categoria não encontrada"


class CategoryController:
    @staticmethod
    def _get_or_404(category_id):
        category = Category.find_by_id(category_id)
        if not category:
            raise NotFoundError(CATEGORY_NOT_FOUND)
        return category

    def list_categories(self):
        task_counts = Task.count_by_category()
        result = []
        for category in Category.list_all():
            data = category.to_dict()
            data["task_count"] = task_counts.get(category.id, 0)
            result.append(data)
        return result

    def create_category(self, data):
        fields = validate_category(data)
        category = Category(**fields)
        category.add().commit()
        return category.to_dict()

    def update_category(self, category_id, data):
        category = self._get_or_404(category_id)
        fields = validate_category(data, partial=True)
        for field, value in fields.items():
            setattr(category, field, value)
        category.commit()
        return category.to_dict()

    def delete_category(self, category_id):
        category = self._get_or_404(category_id)
        category.remove()
        category.commit()
        return {"message": "Categoria deletada"}
