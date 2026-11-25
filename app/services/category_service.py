"""Kategori iş kuralları ve sorguları."""
from __future__ import annotations

import sqlite3

from ..database import transaction
from . import search
from .common import to_dict
from .errors import ConflictError, NotFoundError

_LIST_SQL = """
SELECT k.id, k.ad, k.aciklama, k.olusturma_zamani,
       COUNT(u.id)                                             AS urun_sayisi,
       COALESCE(SUM(CASE WHEN u.aktif = 1 THEN 1 ELSE 0 END), 0) AS aktif_urun_sayisi,
       COALESCE(SUM(CASE WHEN u.aktif = 1 THEN u.stok_miktari ELSE 0 END), 0) AS toplam_stok,
       COALESCE(SUM(CASE WHEN u.aktif = 1 THEN u.stok_miktari * u.birim_fiyat_kurus
                         ELSE 0 END), 0)                          AS stok_degeri_kurus,
       COALESCE(SUM(CASE WHEN u.aktif = 1 AND u.stok_miktari <= u.kritik_esik
                         THEN 1 ELSE 0 END), 0)                   AS kritik_urun_sayisi
FROM kategoriler k
LEFT JOIN urunler u ON u.kategori_id = k.id
GROUP BY k.id
"""


def _fields(row: dict):
    return [(search.normalize(row["ad"]), 3.0), (search.normalize(row["aciklama"]), 1.0)]


def list_categories(conn: sqlite3.Connection, query: str | None = None) -> list[dict]:
    rows = [dict(r) for r in conn.execute(_LIST_SQL)]
    rows.sort(key=lambda r: search.turkish_sort_key(r["ad"]))
    return search.rank(rows, query, _fields)


def choices(conn: sqlite3.Connection) -> list[dict]:
    rows = [dict(r) for r in conn.execute("SELECT id, ad FROM kategoriler")]
    return sorted(rows, key=lambda r: search.turkish_sort_key(r["ad"]))


def get_category(conn: sqlite3.Connection, category_id: int) -> dict:
    row = conn.execute(_LIST_SQL.replace("GROUP BY", "WHERE k.id = ? GROUP BY"),
                       (category_id,)).fetchone()
    if row is None:
        raise NotFoundError("Kategori bulunamadı.")
    return to_dict(row)


def _ensure_unique_name(conn, name: str, exclude_id: int | None = None) -> None:
    # COLLATE NOCASE yalnızca ASCII harfleri katlar; Türkçe harfler için normalize ile karşılaştır
    target = search.normalize(name)
    for row in conn.execute("SELECT id, ad FROM kategoriler"):
        if row["id"] != exclude_id and search.normalize(row["ad"]) == target:
            raise ConflictError(f"“{row['ad']}” adında bir kategori zaten var.", field="ad")


def create_category(conn: sqlite3.Connection, data: dict) -> int:
    with transaction(conn):
        _ensure_unique_name(conn, data["ad"])
        cur = conn.execute("INSERT INTO kategoriler (ad, aciklama) VALUES (?, ?)",
                           (data["ad"], data["aciklama"] or ""))
        return cur.lastrowid


def update_category(conn: sqlite3.Connection, category_id: int, data: dict) -> None:
    with transaction(conn):
        get_category(conn, category_id)
        _ensure_unique_name(conn, data["ad"], exclude_id=category_id)
        conn.execute("UPDATE kategoriler SET ad = ?, aciklama = ? WHERE id = ?",
                     (data["ad"], data["aciklama"] or "", category_id))


def delete_category(conn: sqlite3.Connection, category_id: int) -> str:
    with transaction(conn):
        category = get_category(conn, category_id)
        if category["urun_sayisi"]:
            raise ConflictError(
                f"“{category['ad']}” kategorisinde {category['urun_sayisi']} ürün kayıtlı "
                "(arşivdekiler dahil). Önce ürünleri başka kategoriye taşıyın.")
        conn.execute("DELETE FROM kategoriler WHERE id = ?", (category_id,))
        return category["ad"]
