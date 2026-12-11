"""Вспомогательные DB-операции: чанкованный IN-поиск."""

from ..depot import search
from ..depot.objects import Criteria


def search_in(obj_type, field, values, chunk=500, actual=False):
    """Поиск по `field IN values` с разбиением на чанки (лимит SQLite ~999)."""
    vals = list(values)
    out = []
    for i in range(0, len(vals), chunk):
        out.extend(search(obj_type, Criteria(field, "in", vals[i:i + chunk]), actual=actual))
    return out
