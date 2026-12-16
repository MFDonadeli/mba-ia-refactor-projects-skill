"""Operações de persistência comuns aos models."""
from src.database import db


class PersistenceMixin:
    def add(self):
        db.session.add(self)
        return self

    def remove(self):
        db.session.delete(self)

    @staticmethod
    def commit():
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
