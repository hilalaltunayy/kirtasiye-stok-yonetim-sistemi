"""Route'larda ortak kullanılan küçük yardımcılar."""
from __future__ import annotations

from flask import abort, request

from ..validators.forms import parse_id


def int_arg(name: str, default: int | None = None) -> int | None:
    """Sorgu parametresinden pozitif tam sayı; geçersizse varsayılan."""
    value = request.args.get(name, "")
    try:
        return parse_id(value)
    except ValueError:
        return default


def text_arg(name: str, max_len: int = 100) -> str:
    return (request.args.get(name) or "").strip()[:max_len]


def wants_partial() -> bool:
    """JS'in debounce'lu araması yalnızca tablo parçasını ister (ADR-013)."""
    return request.headers.get("X-Partial") == "1"


def sort_args(allowed: dict, default_desc: bool = False) -> tuple[str | None, bool]:
    sort = request.args.get("sirala")
    if sort not in allowed:
        sort = None
    direction = request.args.get("yon")
    descending = default_desc if direction not in ("artan", "azalan") else direction == "azalan"
    return sort, descending


def form_id(value) -> int:
    try:
        return parse_id(value)
    except ValueError:
        abort(404)
