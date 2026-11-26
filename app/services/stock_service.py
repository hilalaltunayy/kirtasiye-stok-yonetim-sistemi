"""Stok hareketleri: giriş, çıkış ve hareket geçmişi.

Bir hareketin kaydı iki yazma işleminden oluşur:
  1) urunler.stok_miktari güncellenir
  2) stok_hareketleri tablosuna satır eklenir
İkisi TEK transaction içinde yapılır; biri başarısız olursa ikisi de geri alınır.
"""
from __future__ import annotations

import sqlite3
from datetime import date, timedelta

from ..database import transaction
from ..formatting import MOVEMENT_LABELS, number, tr_date
from . import search
from .common import Page, paginate, sort_items
from .errors import ConflictError, InsufficientStockError, NotFoundError

SORT_KEYS = {
    "tarih": lambda r: (r["islem_tarihi"], r["id"]),
    "urun": lambda r: r["urun_adi"],
    "tip": lambda r: r["hareket_tipi"],
    "miktar": lambda r: r["miktar"],
}
TEXT_SORT_KEYS = {"urun"}
TYPE_FILTERS = {"giris": ("GIRIS",), "cikis": ("CIKIS",), "acilis": ("ACILIS",)}

_LIST_SQL = """
SELECT h.*, u.ad AS urun_adi, u.urun_kodu, u.aktif AS urun_aktif, k.ad AS kategori_adi
FROM stok_hareketleri h
JOIN urunler u ON u.id = h.urun_id
JOIN kategoriler k ON k.id = u.kategori_id
"""


def insert_movement(conn: sqlite3.Connection, product_id: int, kind: str, quantity: int,
                    movement_date: str, note: str = "") -> dict:
    """Açık bir transaction İÇİNDE çağrılmalıdır (record_movement veya create_product)."""
    product = conn.execute("SELECT id, ad, stok_miktari, aktif FROM urunler WHERE id = ?",
                           (product_id,)).fetchone()
    if product is None:
        raise NotFoundError("Ürün bulunamadı.", field="urun_id")
    if not product["aktif"]:
        raise ConflictError("Arşivdeki ürün için stok hareketi kaydedilemez.", field="urun_id")

    # Hareket geçmişi tarih sırasıyla da tutarlı kalsın: önceki/sonraki stok anlık görüntüsü
    # kayıt sırasına göre tutulduğundan, ürünün son hareketinden daha eski tarihli kayıt
    # zinciri tarih sıralamasında bozar (bkz. ADR-018).
    last = conn.execute("SELECT MAX(islem_tarihi) FROM stok_hareketleri WHERE urun_id = ?",
                        (product_id,)).fetchone()[0]
    if last and movement_date < last:
        raise ConflictError(
            f"İşlem tarihi bu ürünün son hareket tarihinden ({tr_date(last)}) önce olamaz. "
            "Geçmişe dönük düzeltme için bugünün tarihiyle ters hareket girin.", field="islem_tarihi")

    before = product["stok_miktari"]
    if kind == "CIKIS":
        # Koşullu UPDATE: stok yetmiyorsa hiçbir satır değişmez (eş zamanlı isteklerde de güvenli)
        cur = conn.execute(
            "UPDATE urunler SET stok_miktari = stok_miktari - ? "
            "WHERE id = ? AND stok_miktari >= ?", (quantity, product_id, quantity))
        if cur.rowcount != 1:
            raise InsufficientStockError(before, quantity, product["ad"])
        after = before - quantity
    else:
        conn.execute("UPDATE urunler SET stok_miktari = stok_miktari + ? WHERE id = ?",
                     (quantity, product_id))
        after = before + quantity

    cur = conn.execute(
        """INSERT INTO stok_hareketleri
               (urun_id, hareket_tipi, miktar, onceki_stok, sonraki_stok, islem_tarihi, aciklama)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (product_id, kind, quantity, before, after, movement_date, note or ""))
    return {"id": cur.lastrowid, "urun_id": product_id, "urun_adi": product["ad"],
            "hareket_tipi": kind, "miktar": quantity, "onceki_stok": before,
            "sonraki_stok": after, "islem_tarihi": movement_date, "aciklama": note or ""}


def record_movement(conn: sqlite3.Connection, data: dict) -> dict:
    """Doğrulanmış form verisiyle GIRIS/CIKIS hareketini atomik olarak kaydeder."""
    if data["hareket_tipi"] not in ("GIRIS", "CIKIS"):
        raise ConflictError("Yalnızca giriş veya çıkış hareketi kaydedilebilir.",
                            field="hareket_tipi")
    with transaction(conn):
        return insert_movement(conn, data["urun_id"], data["hareket_tipi"], data["miktar"],
                               data["islem_tarihi"], data.get("aciklama") or "")


def _fields(row: dict):
    return [
        (search.normalize(row["urun_adi"]), 3.0),
        (search.normalize(row["urun_kodu"]), 3.0),
        (search.normalize(MOVEMENT_LABELS[row["hareket_tipi"]]), 2.0),
        (search.normalize(f"{tr_date(row['islem_tarihi'])} {row['islem_tarihi']}"), 2.0),
        (search.normalize(row["kategori_adi"]), 1.0),
        (search.normalize(row["aciklama"]), 1.0),
        (search.normalize(str(row["miktar"])), 1.0),
    ]


def _all(conn: sqlite3.Connection, product_id: int | None = None) -> list[dict]:
    sql, params = _LIST_SQL, ()
    if product_id:
        sql, params = sql + " WHERE h.urun_id = ?", (product_id,)
    sql += " ORDER BY h.islem_tarihi DESC, h.id DESC"
    return [dict(r) for r in conn.execute(sql, params)]


def list_movements(conn: sqlite3.Connection, *, query: str | None = None,
                   kind: str | None = None, product_id: int | None = None,
                   sort: str | None = None, descending: bool = True,
                   page: int = 1, per_page: int = 25) -> Page:
    items = _all(conn, product_id)
    if kind in TYPE_FILTERS:
        items = [r for r in items if r["hareket_tipi"] in TYPE_FILTERS[kind]]
    items = search.rank(items, query, _fields)
    if sort in SORT_KEYS:
        items = sort_items(items, sort, descending, SORT_KEYS, TEXT_SORT_KEYS)
    return paginate(items, page, per_page)


def search_movements(conn: sqlite3.Connection, query: str, limit: int = 5) -> list[dict]:
    return search.rank(_all(conn), query, _fields)[:limit]


def recent_movements(conn: sqlite3.Connection, limit: int = 8) -> list[dict]:
    rows = conn.execute(_LIST_SQL + " ORDER BY h.islem_tarihi DESC, h.id DESC LIMIT ?", (limit,))
    return [dict(r) for r in rows]


def daily_flow(conn: sqlite3.Connection, days: int = 30, today: date | None = None) -> list[dict]:
    """Son `days` gün için günlük giriş/çıkış adetleri (açılış hareketleri hariç).

    Hareket olmayan günler 0 ile doldurulur; grafik ekseni kesintisiz olur.
    """
    today = today or date.today()
    start = today - timedelta(days=days - 1)
    rows = conn.execute(
        """SELECT islem_tarihi,
                  SUM(CASE WHEN hareket_tipi = 'GIRIS' THEN miktar ELSE 0 END) AS giris,
                  SUM(CASE WHEN hareket_tipi = 'CIKIS' THEN miktar ELSE 0 END) AS cikis
           FROM stok_hareketleri
           WHERE islem_tarihi BETWEEN ? AND ? AND hareket_tipi IN ('GIRIS', 'CIKIS')
           GROUP BY islem_tarihi""", (start.isoformat(), today.isoformat()))
    by_day = {r["islem_tarihi"]: r for r in rows}
    series = []
    for offset in range(days):
        day = (start + timedelta(days=offset)).isoformat()
        row = by_day.get(day)
        series.append({"tarih": day, "giris": row["giris"] if row else 0,
                       "cikis": row["cikis"] if row else 0})
    return series


def describe(movement: dict) -> str:
    """Flash mesajı için kısa açıklama."""
    label = MOVEMENT_LABELS[movement["hareket_tipi"]].lower()
    return (f"{movement['urun_adi']}: {number(movement['miktar'])} adet {label} kaydedildi. "
            f"Yeni stok {number(movement['sonraki_stok'])}.")
