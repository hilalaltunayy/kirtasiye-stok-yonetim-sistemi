"""Servisler arasında paylaşılan küçük yardımcılar: sayfalama ve sıralama."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Callable, Sequence

from .search import turkish_sort_key


@dataclass
class Page:
    items: list
    total: int
    page: int
    per_page: int

    @property
    def pages(self) -> int:
        return max(1, math.ceil(self.total / self.per_page))

    @property
    def first_index(self) -> int:
        return 0 if self.total == 0 else (self.page - 1) * self.per_page + 1

    @property
    def last_index(self) -> int:
        return min(self.total, self.page * self.per_page)


def paginate(items: Sequence, page: int, per_page: int) -> Page:
    total = len(items)
    pages = max(1, math.ceil(total / per_page))
    page = min(max(1, page), pages)
    start = (page - 1) * per_page
    return Page(list(items[start:start + per_page]), total, page, per_page)


def sort_items(items: list, key_name: str, descending: bool,
               keys: dict[str, Callable[[Any], Any]], text_keys: set[str]) -> list:
    """Beyaz listedeki bir anahtara göre sıralar. Metin sütunları Türkçe alfabeyle."""
    getter = keys[key_name]
    if key_name in text_keys:
        return sorted(items, key=lambda r: turkish_sort_key(getter(r)), reverse=descending)
    return sorted(items, key=getter, reverse=descending)


def to_dict(row) -> dict:
    return dict(row) if row is not None else None
