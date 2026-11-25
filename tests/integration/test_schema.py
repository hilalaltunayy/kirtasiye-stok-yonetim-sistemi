"""Veritabanı şeması: kısıtlar, ilişkiler, trigger'lar doğrudan SQL ile denenir.

Bu testler uygulama katmanını atlayarak "DB kendi başına da bütünlüğü koruyor mu?"
sorusunu yanıtlar (savunma derinliği).
"""
import sqlite3

import pytest

from app.database import connect, init_schema


def insert_category(conn, ad="Kalemler"):
    return conn.execute("INSERT INTO kategoriler (ad) VALUES (?)", (ad,)).lastrowid


def insert_product(conn, kategori_id, kod="KLM-001", fiyat=1000, stok=0, esik=5):
    return conn.execute(
        "INSERT INTO urunler (urun_kodu, ad, kategori_id, birim_fiyat_kurus, stok_miktari,"
        " kritik_esik) VALUES (?, ?, ?, ?, ?, ?)",
        (kod, "Tükenmez Kalem", kategori_id, fiyat, stok, esik)).lastrowid


def test_tables_and_view_exist(conn):
    names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master")}
    assert {"kategoriler", "urunler", "stok_hareketleri", "v_urun_durum",
            "trg_hareket_guncellenemez", "trg_hareket_silinemez"} <= names


def test_foreign_keys_enabled_on_every_connection(app):
    fresh = connect(app.config["DATABASE"])
    assert fresh.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    fresh.close()


def test_schema_is_idempotent_and_keeps_data(conn):
    insert_category(conn)
    init_schema(conn)                      # ikinci kez çalıştır
    init_schema(conn)
    assert conn.execute("SELECT COUNT(*) FROM kategoriler").fetchone()[0] == 1


def test_product_requires_existing_category(conn):
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        insert_product(conn, kategori_id=999)


def test_category_with_products_cannot_be_deleted(conn):
    cid = insert_category(conn)
    insert_product(conn, cid)
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        conn.execute("DELETE FROM kategoriler WHERE id = ?", (cid,))


@pytest.mark.parametrize("column,value", [("birim_fiyat_kurus", -1), ("stok_miktari", -1),
                                          ("kritik_esik", -1)])
def test_negative_values_rejected(conn, column, value):
    pid = insert_product(conn, insert_category(conn))
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        conn.execute(f"UPDATE urunler SET {column} = ? WHERE id = ?", (value, pid))


def test_product_code_unique(conn):
    cid = insert_category(conn)
    insert_product(conn, cid, kod="KLM-001")
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        insert_product(conn, cid, kod="KLM-001")


@pytest.mark.parametrize("bad_code", ["klm-001", "KL", "KLM 001", "KLM_001", "ÇNT-01"])
def test_product_code_format_checked(conn, bad_code):
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        insert_product(conn, insert_category(conn), kod=bad_code)


def test_category_name_unique_case_insensitive(conn):
    insert_category(conn, "Kalemler")
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        insert_category(conn, "KALEMLER")


def _movement(conn, pid, tip, miktar, onceki, sonraki, tarih="2026-11-01"):
    return conn.execute(
        "INSERT INTO stok_hareketleri (urun_id, hareket_tipi, miktar, onceki_stok,"
        " sonraki_stok, islem_tarihi) VALUES (?, ?, ?, ?, ?, ?)",
        (pid, tip, miktar, onceki, sonraki, tarih)).lastrowid


def test_movement_arithmetic_check(conn):
    pid = insert_product(conn, insert_category(conn))
    _movement(conn, pid, "GIRIS", 5, 0, 5)
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        _movement(conn, pid, "CIKIS", 2, 5, 4)     # 5 - 2 ≠ 4


@pytest.mark.parametrize("tip,miktar", [("GIRIS", 0), ("GIRIS", -3), ("IADE", 1)])
def test_movement_type_and_quantity_checked(conn, tip, miktar):
    pid = insert_product(conn, insert_category(conn))
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        _movement(conn, pid, tip, miktar, 0, max(miktar, 0))


def test_movement_date_format_checked(conn):
    pid = insert_product(conn, insert_category(conn))
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        _movement(conn, pid, "GIRIS", 1, 0, 1, tarih="26.11.2026")


def test_only_one_opening_movement_per_product(conn):
    pid = insert_product(conn, insert_category(conn))
    _movement(conn, pid, "ACILIS", 3, 0, 3)
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        _movement(conn, pid, "ACILIS", 3, 3, 6)


def test_movements_are_immutable(conn):
    pid = insert_product(conn, insert_category(conn))
    mid = _movement(conn, pid, "GIRIS", 5, 0, 5)
    with pytest.raises(sqlite3.IntegrityError, match="değiştirilemez"):
        conn.execute("UPDATE stok_hareketleri SET miktar = 50 WHERE id = ?", (mid,))
    with pytest.raises(sqlite3.IntegrityError, match="silinemez"):
        conn.execute("DELETE FROM stok_hareketleri WHERE id = ?", (mid,))


def test_product_with_movements_cannot_be_deleted(conn):
    pid = insert_product(conn, insert_category(conn))
    _movement(conn, pid, "GIRIS", 5, 0, 5)
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        conn.execute("DELETE FROM urunler WHERE id = ?", (pid,))


def test_view_computes_status_and_value(conn):
    cid = insert_category(conn)
    insert_product(conn, cid, kod="A-001", fiyat=250, stok=0, esik=3)
    insert_product(conn, cid, kod="A-002", fiyat=250, stok=3, esik=3)
    insert_product(conn, cid, kod="A-003", fiyat=250, stok=4, esik=3)
    rows = {r["urun_kodu"]: r for r in conn.execute("SELECT * FROM v_urun_durum")}
    assert rows["A-001"]["stok_durumu"] == "TUKENDI"
    assert rows["A-002"]["stok_durumu"] == "KRITIK"          # eşik dahil kritik
    assert rows["A-003"]["stok_durumu"] == "YETERLI"
    assert rows["A-003"]["stok_degeri_kurus"] == 1000


def test_turkish_text_roundtrip(conn):
    name = "Kâğıt, Defter & Çizim — İŞÖĞÜÇ ışöğüç"
    cid = insert_category(conn, name)
    assert conn.execute("SELECT ad FROM kategoriler WHERE id = ?", (cid,)).fetchone()[0] == name
