"""Funções puras e genéricas, sem estado e sem acesso a banco."""
from datetime import datetime, timezone


def utcnow():
    """Data/hora atual em UTC, sem timezone (compatível com os valores já gravados)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def calculate_percentage(part, total):
    if total == 0:
        return 0
    return round((part / total) * 100, 2)
