"""Servis katmanı: CRUD, stok hareketleri, transaction/rollback, eş zamanlılık, panel."""
import threading
from datetime import date, timedelta

import pytest

from app.database import connect, transaction
from app.services import (category_service, dashboard_service, product_service,
                          stock_service)
from app.services.errors import ConflictError, InsufficientStockError, NotFoundError


def movement(urun_id, tip, miktar, tarih=None, aciklama=""):
    return {"urun_id": urun_id, "hareket_tipi": tip, "miktar": miktar,
            "islem_tarihi": tarih or date.today().isoformat(), "aciklama": aciklama}


def stock_of(conn, pid):
    return conn.execute("SELECT stok_miktari FROM urunler WHERE id = ?", (pid,)).fetchone()[0]


# --- Kategoriler ----------------------------------------------------------------
def test_category_crud(conn):
    cid = category_service.create_category(conn, {"ad": "Yapıştırıcılar", "aciklama": ""})
    category_service.update_category(conn, cid, {"ad": "Yapıştırıcı ve Bantlar",
                                                 "aciklama": "Tutkal, bant"})
    assert category_service.get_category(conn, cid)["ad"] == "Yapıştırıcı ve Bantlar"
    assert category_service.delete_category(conn, cid) == "Yapıştırıcı ve Bantlar"
    with pytest.raises(NotFoundError):
        category_service.get_category(conn, cid)


def test_category_name_unique_with_turkish_case(conn):
    category_service.create_category(conn, {"ad": "Kâğıt Ürünleri", "aciklama": ""})
    with pytest.raises(ConflictError):
        category_service.create_category(conn, {"ad": "KAĞIT ürünleri", "aciklama": ""})


def test_category_with_archived_product_cannot_be_deleted(conn, make_category, make_product):
    cid = make_category()
    pid = make_product(kategori_id=cid, acilis_stogu=3)
    product_service.delete_or_archive(conn, pid)        # arşivlenir
    with pytest.raises(ConflictError, match="1 ürün"):
        category_service.delete_category(conn, cid)


def test_category_summary_counts(conn, make_category, make_product):
    cid = make_category()
    make_product(kategori_id=cid, acilis_stogu=10, birim_fiyat_kurus=200, kritik_esik=5)
    make_product(kategori_id=cid, acilis_stogu=2, birim_fiyat_kurus=100, kritik_esik=5)
    cat = category_service.get_category(conn, cid)
    assert (cat["urun_sayisi"], cat["toplam_stok"], cat["stok_degeri_kurus"],
            cat["kritik_urun_sayisi"]) == (2, 12, 2200, 1)


# --- Ürünler ------------------------------------------------------------------
def test_create_product_records_opening_movement(conn, make_product):
    pid = make_product(acilis_stogu=40)
    product = product_service.get_product(conn, pid)
    assert product["stok_miktari"] == 40 and product["hareket_sayisi"] == 1
    row = conn.execute("SELECT * FROM stok_hareketleri WHERE urun_id = ?", (pid,)).fetchone()
    assert (row["hareket_tipi"], row["miktar"], row["onceki_stok"], row["sonraki_stok"]) == \
        ("ACILIS", 40, 0, 40)


def test_create_product_without_opening_has_no_movement(conn, make_product):
    pid = make_product(acilis_stogu=0)
    assert product_service.get_product(conn, pid)["hareket_sayisi"] == 0


def test_duplicate_code_rejected_even_if_archived(conn, make_product):
    pid = make_product(urun_kodu="DUP-001", acilis_stogu=1)
    product_service.delete_or_archive(conn, pid)
    with pytest.raises(ConflictError, match="arşivde"):
        make_product(urun_kodu="DUP-001")


def test_invalid_category_rejected_and_nothing_written(conn):
    before = conn.execute("SELECT COUNT(*) FROM urunler").fetchone()[0]
    with pytest.raises(ConflictError):
        product_service.create_product(conn, {
            "urun_kodu": "X-001", "ad": "Hayalet", "kategori_id": 999,
            "birim_fiyat_kurus": 100, "kritik_esik": 1, "acilis_stogu": 5})
    assert conn.execute("SELECT COUNT(*) FROM urunler").fetchone()[0] == before


def test_update_product_does_not_change_stock(conn, make_product):
    pid = make_product(acilis_stogu=7)
    product = product_service.get_product(conn, pid)
    product_service.update_product(conn, pid, {
        "urun_kodu": "YENI-1", "ad": "Yeni Ad", "kategori_id": product["kategori_id"],
        "birim_fiyat_kurus": 999, "kritik_esik": 2, "aciklama": "x",
        "stok_miktari": 999})                      # yok sayılmalı
    updated = product_service.get_product(conn, pid)
    assert (updated["urun_kodu"], updated["birim_fiyat_kurus"], updated["stok_miktari"]) == \
        ("YENI-1", 999, 7)


def test_delete_without_history_removes_product(conn, make_product):
    pid = make_product(acilis_stogu=0)
    assert product_service.delete_or_archive(conn, pid) == "silindi"
    with pytest.raises(NotFoundError):
        product_service.get_product(conn, pid)


def test_delete_with_history_archives_and_restore(conn, make_product):
    pid = make_product(acilis_stogu=5)
    assert product_service.delete_or_archive(conn, pid) == "arsivlendi"
    assert product_service.get_product(conn, pid)["aktif"] == 0
    assert pid not in [p["id"] for p in product_service.list_products(conn).items]
    assert pid in [p["id"] for p in product_service.list_products(conn, archived=True).items]
    with pytest.raises(ConflictError):
        stock_service.record_movement(conn, movement(pid, "GIRIS", 1))
    product_service.restore_product(conn, pid)
    assert product_service.get_product(conn, pid)["aktif"] == 1


# --- Stok hareketleri ---------------------------------------------------------
def test_stock_in_and_out_update_quantity_and_ledger(conn, make_product):
    pid = make_product(acilis_stogu=10)
    stock_service.record_movement(conn, movement(pid, "GIRIS", 5))
    out = stock_service.record_movement(conn, movement(pid, "CIKIS", 12))
    assert (out["onceki_stok"], out["sonraki_stok"]) == (15, 3)
    assert stock_of(conn, pid) == 3
    assert product_service.reconcile(conn) == []


def test_stock_out_exactly_all_is_allowed(conn, make_product):
    pid = make_product(acilis_stogu=4)
    stock_service.record_movement(conn, movement(pid, "CIKIS", 4))
    assert stock_of(conn, pid) == 0
    assert product_service.get_product(conn, pid)["stok_durumu"] == "TUKENDI"


def test_insufficient_stock_rejected_without_side_effects(conn, make_product):
    pid = make_product(acilis_stogu=4)
    count = conn.execute("SELECT COUNT(*) FROM stok_hareketleri").fetchone()[0]
    with pytest.raises(InsufficientStockError) as info:
        stock_service.record_movement(conn, movement(pid, "CIKIS", 5))
    assert (info.value.available, info.value.requested) == (4, 5)
    assert stock_of(conn, pid) == 4
    assert conn.execute("SELECT COUNT(*) FROM stok_hareketleri").fetchone()[0] == count


def test_unknown_product_rejected(conn):
    with pytest.raises(NotFoundError):
        stock_service.record_movement(conn, movement(12345, "GIRIS", 1))


def test_opening_type_not_allowed_after_creation(conn, make_product):
    pid = make_product()
    with pytest.raises(ConflictError):
        stock_service.record_movement(conn, movement(pid, "ACILIS", 1))


def test_rollback_when_ledger_insert_fails(conn, make_product):
    """Stok güncellendikten SONRA hareket kaydı başarısız olursa stok da geri alınmalı."""
    pid = make_product(acilis_stogu=10)
    with pytest.raises(Exception):
        with transaction(conn):
            conn.execute("UPDATE urunler SET stok_miktari = stok_miktari - 3 WHERE id = ?",
                         (pid,))
            conn.execute(  # geçersiz tarih → CHECK hatası
                "INSERT INTO stok_hareketleri (urun_id, hareket_tipi, miktar, onceki_stok,"
                " sonraki_stok, islem_tarihi) VALUES (?, 'CIKIS', 3, 10, 7, 'yanlış')", (pid,))
    assert stock_of(conn, pid) == 10
    assert product_service.reconcile(conn) == []


def test_concurrent_stock_outs_never_oversell(app, conn, make_product):
    """20 eş zamanlı bağlantı, stoğu 10 olan üründen 1'er adet çıkış yapar."""
    pid = make_product(acilis_stogu=10)
    results, barrier = [], threading.Barrier(20)

    def worker():
        own = connect(app.config["DATABASE"])
        barrier.wait()
        try:
            stock_service.record_movement(own, movement(pid, "CIKIS", 1))
            results.append("ok")
        except InsufficientStockError:
            results.append("yetersiz")
        finally:
            own.close()

    threads = [threading.Thread(target=worker) for _ in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results.count("ok") == 10 and results.count("yetersiz") == 10
    assert stock_of(conn, pid) == 0
    assert product_service.reconcile(conn) == []


def test_critical_threshold_boundaries(conn, make_product):
    at = make_product(acilis_stogu=5, kritik_esik=5)
    above = make_product(acilis_stogu=6, kritik_esik=5)
    zero_threshold = make_product(acilis_stogu=0, kritik_esik=0)
    critical_ids = [p["id"] for p in product_service.critical_products(conn)]
    assert at in critical_ids and zero_threshold in critical_ids and above not in critical_ids
    assert critical_ids[0] == zero_threshold          # tükenen en üstte
    stock_service.record_movement(conn, movement(above, "CIKIS", 1))
    assert above in [p["id"] for p in product_service.critical_products(conn)]


# --- Listeleme / arama --------------------------------------------------------
def test_list_products_search_filter_sort_paginate(seeded):
    page = product_service.list_products(seeded, query="kagit")
    assert page.total >= 3 and all("kâğıt" in (p["ad"] + p["kategori_adi"]).lower()
                                   or "kağıt" in (p["ad"] + p["kategori_adi"]).lower()
                                   for p in page.items)
    critical = product_service.list_products(seeded, status="kritik", per_page=100)
    assert critical.total == 8
    by_price = product_service.list_products(seeded, sort="fiyat", descending=True)
    prices = [p["birim_fiyat_kurus"] for p in by_price.items]
    assert prices == sorted(prices, reverse=True)
    last = product_service.list_products(seeded, page=99, per_page=20)
    assert last.page == 3 and len(last.items) == 8         # 48 ürün → 3. sayfa 8 kayıt


def test_movement_search_by_type_and_date(seeded):
    today_tr = date.today().strftime("%d.%m.%Y")
    page = stock_service.list_movements(seeded, query=f"çıkış {today_tr}", per_page=500)
    assert page.items and all(m["hareket_tipi"] == "CIKIS" and
                              m["islem_tarihi"] == date.today().isoformat() for m in page.items)


# --- Panel ------------------------------------------------------------------
def test_dashboard_metrics_match_raw_sql(seeded):
    m = dashboard_service.metrics(seeded)
    raw = seeded.execute("SELECT COUNT(*), SUM(stok_miktari), SUM(stok_miktari*birim_fiyat_kurus)"
                         " FROM urunler WHERE aktif = 1").fetchone()
    assert (m["urun_cesidi"], m["toplam_stok"], m["stok_degeri_kurus"]) == tuple(raw)
    assert (m["kritik_sayisi"], m["tukenen_sayisi"]) == (8, 1)   # seed_meta.json ile aynı


def test_daily_flow_fills_gaps_and_sums(seeded):
    flow = stock_service.daily_flow(seeded, 30)
    assert len(flow) == 30 and flow[-1]["tarih"] == date.today().isoformat()
    start = (date.today() - timedelta(days=29)).isoformat()
    total_out = seeded.execute("SELECT SUM(miktar) FROM stok_hareketleri WHERE hareket_tipi ="
                               " 'CIKIS' AND islem_tarihi >= ?", (start,)).fetchone()[0]
    assert sum(d["cikis"] for d in flow) == total_out


def test_seed_is_consistent_and_idempotent(seeded):
    from manage import cmd_seed  # noqa: F401  (yükleyici zaten çalıştı)
    assert product_service.reconcile(seeded) == []
    counts = [seeded.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ("kategoriler", "urunler", "stok_hareketleri")]
    assert counts == [6, 48, 964]
