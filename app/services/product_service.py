"""Ürün iş kuralları ve sorguları.

Kurallar:
- Ürün kodu benzersizdir (arşivdeki ürünler dahil).
- Stok miktarı ürün formundan DEĞİŞTİRİLEMEZ; açılış stoğu bir ACILIS hareketiyle kaydedilir.
- Hareket geçmişi olan ürün silinmez, arşivlenir (ADR-008).
"""
from __future__ import annotations

import sqlite3
from datetime import date

from ..database import transaction
from ..formatting import STATUS_LABELS, money_input
from . import search
from .common import Page, paginate, sort_items, to_dict
from .errors import ConflictError, NotFoundError

SORT_KEYS = {
    "ad": lambda r: r["ad"],
    "kod": lambda r: r["urun_kodu"],
    "kategori": lambda r: r["kategori_adi"],
    "fiyat": lambda r: r["birim_fiyat_kurus"],
    "stok": lambda r: r["stok_miktari"],
    "esik": lambda r: r["kritik_esik"],
    "deger": lambda r: r["stok_degeri_kurus"],
    "durum": lambda r: {"TUKENDI": 0, "KRITIK": 1, "YETERLI": 2}[r["stok_durumu"]],
}
TEXT_SORT_KEYS = {"ad", "kod", "kategori"}
STATUS_FILTERS = {"kritik": ("KRITIK", "TUKENDI"), "tukendi": ("TUKENDI",),
                  "yeterli": ("YETERLI",)}


def _fields(row: dict):
    """Arama yapılacak alanlar ve ağırlıkları."""
    price = money_input(row["birim_fiyat_kurus"])          # "1234,50"
    status = STATUS_LABELS[row["stok_durumu"]]
    if row["stok_durumu"] == "TUKENDI":
        status += " kritik"        # tükenen ürün kritik stok sayımına dahildir (tek tanım)
    if not row["aktif"]:
        status += " arşiv arşivlenmiş"
    return [
        (search.normalize(row["ad"]), 3.0),
        (search.normalize(row["urun_kodu"]), 3.0),
        (search.normalize(row["kategori_adi"]), 1.5),
        (search.normalize(status), 1.2),
        (search.normalize(f"{price} {price.replace(',', '.')} {row['stok_miktari']}"), 1.0),
        (search.normalize(row["aciklama"]), 0.5),
    ]


def _all(conn: sqlite3.Connection, *, archived: bool = False) -> list[dict]:
    rows = conn.execute("SELECT * FROM v_urun_durum WHERE aktif = ?", (0 if archived else 1,))
    items = [dict(r) for r in rows]
    items.sort(key=lambda r: search.turkish_sort_key(r["ad"]))
    return items


def list_products(conn: sqlite3.Connection, *, query: str | None = None,
                  category_id: int | None = None, status: str | None = None,
                  sort: str | None = None, descending: bool = False, archived: bool = False,
                  page: int = 1, per_page: int = 20) -> Page:
    items = _all(conn, archived=archived)
    if category_id:
        items = [r for r in items if r["kategori_id"] == category_id]
    if status in STATUS_FILTERS:
        items = [r for r in items if r["stok_durumu"] in STATUS_FILTERS[status]]
    items = search.rank(items, query, _fields)
    if sort in SORT_KEYS:          # sıralama seçilmediyse arama ilgililiği korunur
        items = sort_items(items, sort, descending, SORT_KEYS, TEXT_SORT_KEYS)
    return paginate(items, page, per_page)


def search_products(conn: sqlite3.Connection, query: str, limit: int = 6) -> list[dict]:
    return search.rank(_all(conn), query, _fields)[:limit]


def choices(conn: sqlite3.Connection) -> list[dict]:
    """Stok hareketi formundaki ürün listesi (yalnızca aktif ürünler)."""
    last_dates = dict(conn.execute(
        "SELECT urun_id, MAX(islem_tarihi) FROM stok_hareketleri GROUP BY urun_id").fetchall())
    return [{"id": r["id"], "ad": r["ad"], "urun_kodu": r["urun_kodu"],
             "stok_miktari": r["stok_miktari"], "kritik_esik": r["kritik_esik"],
             "son_hareket_tarihi": last_dates.get(r["id"])}
            for r in _all(conn)]


def get_product(conn: sqlite3.Connection, product_id: int) -> dict:
    row = conn.execute("SELECT * FROM v_urun_durum WHERE id = ?", (product_id,)).fetchone()
    if row is None:
        raise NotFoundError("Ürün bulunamadı.")
    product = to_dict(row)
    product["hareket_sayisi"] = conn.execute(
        "SELECT COUNT(*) FROM stok_hareketleri WHERE urun_id = ?", (product_id,)).fetchone()[0]
    return product


def critical_products(conn: sqlite3.Connection) -> list[dict]:
    """Stoğu kritik eşiğe eşit veya altında olan aktif ürünler (en acil önce)."""
    rows = conn.execute(
        """SELECT * FROM v_urun_durum
           WHERE aktif = 1 AND stok_miktari <= kritik_esik
           ORDER BY stok_miktari = 0 DESC,
                    CAST(stok_miktari AS REAL) / MAX(kritik_esik, 1) ASC,
                    ad""")
    return [dict(r) for r in rows]


def _check_code_free(conn, code: str, exclude_id: int | None = None) -> None:
    row = conn.execute("SELECT id, ad, aktif FROM urunler WHERE urun_kodu = ?", (code,)).fetchone()
    if row and row["id"] != exclude_id:
        where = " (arşivde)" if not row["aktif"] else ""
        raise ConflictError(f"{code} kodu “{row['ad']}”{where} ürününde kullanılıyor.",
                            field="urun_kodu")


def _check_category(conn, category_id: int) -> None:
    if conn.execute("SELECT 1 FROM kategoriler WHERE id = ?", (category_id,)).fetchone() is None:
        raise ConflictError("Seçilen kategori bulunamadı.", field="kategori_id")


def create_product(conn: sqlite3.Connection, data: dict, *, opening_date: str | None = None,
                   opening_note: str = "Açılış stoğu") -> int:
    """Ürünü ve (varsa) açılış stoğu hareketini TEK transaction içinde kaydeder."""
    from .stock_service import insert_movement  # döngüsel içe aktarmayı önler

    with transaction(conn):
        _check_code_free(conn, data["urun_kodu"])
        _check_category(conn, data["kategori_id"])
        try:
            cur = conn.execute(
                """INSERT INTO urunler (urun_kodu, ad, kategori_id, birim_fiyat_kurus,
                                        kritik_esik, aciklama)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (data["urun_kodu"], data["ad"], data["kategori_id"], data["birim_fiyat_kurus"],
                 data["kritik_esik"], data.get("aciklama") or ""))
        except sqlite3.IntegrityError as exc:
            raise ConflictError(f"Ürün kaydedilemedi: {exc}") from None
        product_id = cur.lastrowid
        opening = data.get("acilis_stogu") or 0
        if opening > 0:
            insert_movement(conn, product_id, "ACILIS", opening,
                            opening_date or date.today().isoformat(), opening_note)
    return product_id


def update_product(conn: sqlite3.Connection, product_id: int, data: dict) -> None:
    with transaction(conn):
        get_product(conn, product_id)
        _check_code_free(conn, data["urun_kodu"], exclude_id=product_id)
        _check_category(conn, data["kategori_id"])
        conn.execute(
            """UPDATE urunler SET urun_kodu = ?, ad = ?, kategori_id = ?,
                      birim_fiyat_kurus = ?, kritik_esik = ?, aciklama = ?
               WHERE id = ?""",
            (data["urun_kodu"], data["ad"], data["kategori_id"], data["birim_fiyat_kurus"],
             data["kritik_esik"], data.get("aciklama") or "", product_id))


def delete_or_archive(conn: sqlite3.Connection, product_id: int) -> str:
    """Geçmişi yoksa siler ('silindi'), varsa arşivler ('arsivlendi')."""
    with transaction(conn):
        product = get_product(conn, product_id)
        if product["hareket_sayisi"] == 0:
            conn.execute("DELETE FROM urunler WHERE id = ?", (product_id,))
            return "silindi"
        if not product["aktif"]:
            raise ConflictError("Ürün zaten arşivde.")
        conn.execute("UPDATE urunler SET aktif = 0 WHERE id = ?", (product_id,))
        return "arsivlendi"


def restore_product(conn: sqlite3.Connection, product_id: int) -> None:
    with transaction(conn):
        product = get_product(conn, product_id)
        if product["aktif"]:
            raise ConflictError("Ürün zaten aktif.")
        conn.execute("UPDATE urunler SET aktif = 1 WHERE id = ?", (product_id,))


def reconcile(conn: sqlite3.Connection) -> list[dict]:
    """Mutabakat: stok_miktari, hareketlerden yeniden hesaplanan değerle aynı mı?

    Boş liste = tüm ürünler tutarlı.
    """
    rows = conn.execute(
        """SELECT u.id, u.urun_kodu, u.ad, u.stok_miktari,
                  COALESCE(SUM(CASE WHEN h.hareket_tipi = 'CIKIS' THEN -h.miktar
                                    ELSE h.miktar END), 0) AS hesaplanan
           FROM urunler u LEFT JOIN stok_hareketleri h ON h.urun_id = u.id
           GROUP BY u.id
           HAVING u.stok_miktari <> hesaplanan""")
    return [dict(r) for r in rows]

