"""Final kalite denetiminde bulunan hatalar ve denetim senaryoları (docs/audit/AUDIT_REPORT.md).

Her hata için önce bu dosyada başarısız olan bir test yazıldı, sonra kod düzeltildi.
"""
import os
import subprocess
import sys
from datetime import date, timedelta

import pytest

from app import create_app
from app.database import connect
from app.services import category_service, dashboard_service, product_service, stock_service
from app.services.errors import ConflictError, InsufficientStockError, NotFoundError
from tests.conftest import CSRF, ROOT

TODAY = date.today()


def mv(urun_id, tip, miktar, tarih=None, aciklama=""):
    return {"urun_id": urun_id, "hareket_tipi": tip, "miktar": miktar,
            "islem_tarihi": (tarih or TODAY).isoformat(), "aciklama": aciklama}


def stock(conn, pid):
    return conn.execute("SELECT stok_miktari FROM urunler WHERE id = ?", (pid,)).fetchone()[0]


def movement_count(conn, pid=None):
    if pid:
        return conn.execute("SELECT COUNT(*) FROM stok_hareketleri WHERE urun_id = ?", (pid,)).fetchone()[0]
    return conn.execute("SELECT COUNT(*) FROM stok_hareketleri").fetchone()[0]


# --- HATA-01: çift form gönderimi ---------------------------------------------------
def test_duplicate_form_submission_records_once(client, conn, make_product):
    pid = make_product(acilis_stogu=10)
    page = client.get("/stok-hareketleri/yeni").get_data(as_text=True)
    token = page.split('name="form_token" value="')[1].split('"')[0]
    form = {"csrf_token": CSRF, "form_token": token, "urun_id": pid, "hareket_tipi": "CIKIS",
            "miktar": "1"}
    first = client.post("/stok-hareketleri/yeni", data=form)
    second = client.post("/stok-hareketleri/yeni", data=form, follow_redirects=True)
    assert first.status_code == 302
    assert "zaten kaydedildi" in second.get_data(as_text=True)
    assert movement_count(conn, pid) == 2          # açılış + tek çıkış
    assert stock(conn, pid) == 9


def test_form_token_survives_validation_error(client, conn, make_product):
    """Doğrulama hatasında aynı form tekrar gönderilebilmeli (token tüketilmez)."""
    pid = make_product(acilis_stogu=5)
    page = client.get("/stok-hareketleri/yeni").get_data(as_text=True)
    token = page.split('name="form_token" value="')[1].split('"')[0]
    bad = client.post("/stok-hareketleri/yeni", data={"csrf_token": CSRF, "form_token": token,
                                                       "urun_id": pid, "hareket_tipi": "CIKIS", "miktar": "99"})
    assert bad.status_code == 422 and f'value="{token}"' in bad.get_data(as_text=True)
    ok = client.post("/stok-hareketleri/yeni", data={"csrf_token": CSRF, "form_token": token,
                                                      "urun_id": pid, "hareket_tipi": "CIKIS", "miktar": "2"})
    assert ok.status_code == 302 and stock(conn, pid) == 3


# --- HATA-02: geri tarihli hareket stok geçmişini bozuyordu ---------------------------
def test_backdated_movement_before_last_movement_rejected(conn, make_product):
    pid = make_product(acilis_stogu=10)                      # açılış bugün
    stock_service.record_movement(conn, mv(pid, "CIKIS", 2))
    with pytest.raises(ConflictError, match="son hareket tarihinden"):
        stock_service.record_movement(conn, mv(pid, "GIRIS", 5, TODAY - timedelta(days=3)))
    assert stock(conn, pid) == 8 and movement_count(conn, pid) == 2


def test_same_day_and_chronological_movements_allowed(conn, make_product):
    pid = make_product(acilis_stogu=0)                       # hareketsiz ürün: tarih serbest
    stock_service.record_movement(conn, mv(pid, "GIRIS", 5, TODAY - timedelta(days=10)))
    stock_service.record_movement(conn, mv(pid, "GIRIS", 5, TODAY - timedelta(days=10)))  # aynı gün
    stock_service.record_movement(conn, mv(pid, "CIKIS", 3, TODAY))
    assert stock(conn, pid) == 7


def test_history_is_chronological_and_chained(seeded):
    """Tarih sırası ile kayıt sırası aynı olduğundan önceki→sonraki zinciri tarih sırasında da kopmaz."""
    for (pid,) in seeded.execute("SELECT id FROM urunler"):
        prev, prev_date = 0, ""
        for o, n, d in seeded.execute("SELECT onceki_stok, sonraki_stok, islem_tarihi FROM stok_hareketleri"
                                      " WHERE urun_id = ? ORDER BY islem_tarihi, id", (pid,)):
            assert o == prev and d >= prev_date
            prev, prev_date = n, d


def test_movement_form_exposes_last_movement_date(client, conn, make_product):
    pid = make_product(acilis_stogu=3)
    html = client.get("/stok-hareketleri/yeni").get_data(as_text=True)
    assert f'data-last-date="{TODAY.isoformat()}"' in html and f'value="{pid}"' in html


# --- HATA-03: "kritik" araması tükenenleri içermiyordu -------------------------------
def test_search_kritik_matches_status_filter(seeded):
    by_search = {p["id"] for p in product_service.list_products(seeded, query="kritik", per_page=100).items}
    by_filter = {p["id"] for p in product_service.list_products(seeded, status="kritik", per_page=100).items}
    assert by_search == by_filter and len(by_filter) == 8


# --- HATA-04: sayısal aramada kelime ortası gürültüsü ---------------------------------
def test_numeric_query_does_not_match_inside_other_numbers(conn, make_product):
    a = make_product(ad="Silgi", birim_fiyat_kurus=18100, acilis_stogu=3)    # 181,00 ₺
    b = make_product(ad="Cetvel", birim_fiyat_kurus=800, acilis_stogu=8)     # 8,00 ₺ / stok 8
    ids = [p["id"] for p in product_service.list_products(conn, query="8", per_page=100).items]
    assert b in ids and a not in ids


def test_numeric_prefix_and_price_search(conn, make_product):
    pid = make_product(ad="Defter", birim_fiyat_kurus=3450, acilis_stogu=2)   # 34,50 ₺
    for q in ("34,50", "34.50", "34"):
        assert pid in [p["id"] for p in product_service.list_products(conn, query=q).items], q


# --- Kritik stok iş mantığının tutarlılığı ---------------------------------------------
def test_critical_logic_is_consistent_everywhere(client, seeded):
    archived = seeded.execute("SELECT id FROM urunler WHERE stok_miktari <= kritik_esik LIMIT 1").fetchone()[0]
    product_service.delete_or_archive(seeded, archived)                    # arşivlenen kritik ürün
    metrics = dashboard_service.metrics(seeded)
    api = client.get("/api/kritik-stok").get_json()
    categories = sum(c["kritik_urun_sayisi"] for c in category_service.list_categories(seeded))
    filtered = product_service.list_products(seeded, status="kritik", per_page=100).total
    sidebar = client.get("/urunler").get_data(as_text=True).split("data-critical-count>")[1].split("<")[0]
    assert metrics["kritik_sayisi"] == api["sayi"] == categories == filtered == int(sidebar) == 7
    assert archived not in [p["id"] for p in api["urunler"]]


@pytest.mark.parametrize("stok,esik,durum", [(6, 5, "YETERLI"), (5, 5, "KRITIK"), (4, 5, "KRITIK"),
                                             (0, 5, "TUKENDI"), (0, 0, "TUKENDI"), (1, 0, "YETERLI")])
def test_critical_boundaries(conn, make_product, stok, esik, durum):
    pid = make_product(acilis_stogu=stok, kritik_esik=esik)
    assert product_service.get_product(conn, pid)["stok_durumu"] == durum
    in_critical = pid in [p["id"] for p in product_service.critical_products(conn)]
    assert in_critical == (durum != "YETERLI")


# --- Finansal hesaplamalar ------------------------------------------------------------
def test_total_value_matches_independent_sql_and_categories(seeded, client):
    m = dashboard_service.metrics(seeded)
    raw = seeded.execute("SELECT SUM(u.stok_miktari * u.birim_fiyat_kurus) FROM urunler u WHERE u.aktif = 1").fetchone()[0]
    cats = sum(c["stok_degeri_kurus"] for c in category_service.list_categories(seeded))
    assert m["stok_degeri_kurus"] == raw == cats
    panel = client.get("/api/panel").get_json()["metrikler"]["stok_degeri"]
    lira, kurus = divmod(raw, 100)
    assert panel == f"{lira:,}".replace(",", ".") + f",{kurus:02d} ₺"


def test_large_values_do_not_overflow(conn, make_product):
    make_product(birim_fiyat_kurus=100_000_000, acilis_stogu=1_000_000)       # 1.000.000 ₺ × 1.000.000
    assert dashboard_service.metrics(conn)["stok_degeri_kurus"] == 100_000_000 * 1_000_000


# --- Stok hareketi uç durumları (API üzerinden) ----------------------------------------
@pytest.mark.parametrize("miktar,status", [("0", 422), ("-1", 422), ("2.5", 422), ("2,5", 422),
                                            ("", 422), ("abc", 422), ("1000001", 422)])
def test_invalid_quantities_leave_no_trace(post_json, conn, make_product, miktar, status):
    pid = make_product(acilis_stogu=5)
    before = movement_count(conn)
    response = post_json("/api/stok-hareketleri", {"urun_id": pid, "hareket_tipi": "CIKIS", "miktar": miktar})
    assert response.status_code == status
    assert movement_count(conn) == before and stock(conn, pid) == 5


def test_exact_stock_out_then_zero_then_blocked(conn, make_product):
    pid = make_product(acilis_stogu=3)
    stock_service.record_movement(conn, mv(pid, "CIKIS", 3))
    with pytest.raises(InsufficientStockError):
        stock_service.record_movement(conn, mv(pid, "CIKIS", 1))
    assert stock(conn, pid) == 0


def test_invalid_product_ids(post_json):
    for value in (0, -1, "abc", 10**30):
        response = post_json("/api/stok-hareketleri", {"urun_id": value, "hareket_tipi": "GIRIS", "miktar": 1})
        assert response.status_code == 422
    assert post_json("/api/stok-hareketleri", {"urun_id": 99999, "hareket_tipi": "GIRIS",
                                               "miktar": 1}).status_code == 404


def test_rapid_sequential_requests_stay_consistent(post_json, conn, make_product):
    pid = make_product(acilis_stogu=5)
    codes = [post_json("/api/stok-hareketleri", {"urun_id": pid, "hareket_tipi": "CIKIS", "miktar": 1}).status_code
             for _ in range(8)]
    assert codes.count(201) == 5 and codes.count(409) == 3
    assert stock(conn, pid) == 0 and product_service.reconcile(conn) == []


def test_unexpected_db_error_rolls_back(conn, make_product, monkeypatch):
    pid = make_product(acilis_stogu=10)
    original = conn.execute

    class Boom(Exception):
        pass

    def failing(sql, *args):
        if sql.strip().startswith("INSERT INTO stok_hareketleri"):
            raise Boom("disk hatası benzetimi")
        return original(sql, *args)

    class Proxy:
        def __getattr__(self, name):
            return failing if name == "execute" else getattr(conn, name)

    with pytest.raises(Boom):
        stock_service.record_movement(Proxy(), mv(pid, "CIKIS", 4))
    assert stock(conn, pid) == 10 and product_service.reconcile(conn) == []


# --- Ürün / kategori CRUD uç durumları -------------------------------------------------
def test_overlong_inputs_rejected_without_partial_record(post, conn, make_category):
    cid = make_category()
    response = post("/urunler/yeni", {"urun_kodu": "UZN-1", "ad": "x" * 10_000, "kategori_id": cid,
                                      "birim_fiyat": "1", "kritik_esik": "1"})
    assert response.status_code in (413, 422)
    assert conn.execute("SELECT COUNT(*) FROM urunler").fetchone()[0] == 0
    response = post("/urunler/yeni", {"urun_kodu": "UZN-1", "ad": "x" * 121, "kategori_id": cid,
                                      "birim_fiyat": "1", "kritik_esik": "1"})
    assert response.status_code == 422 and "en fazla 120" in response.get_data(as_text=True)


def test_edit_changes_category_and_threshold(post, conn, make_category, make_product):
    pid = make_product(acilis_stogu=6, kritik_esik=5)
    other = make_category("Başka")
    product = product_service.get_product(conn, pid)
    post(f"/urunler/{pid}/duzenle", {"urun_kodu": product["urun_kodu"], "ad": product["ad"],
                                     "kategori_id": other, "birim_fiyat": "12,50", "kritik_esik": "6"})
    updated = product_service.get_product(conn, pid)
    assert updated["kategori_id"] == other and updated["stok_durumu"] == "KRITIK"
    assert category_service.get_category(conn, other)["urun_sayisi"] == 1


def test_empty_and_duplicate_category_names(post, make_category):
    assert "Kategori adı zorunludur." in post("/kategoriler/yeni", {"ad": "   "}).get_data(as_text=True)
    make_category("Kırtasiye")
    assert "zaten var" in post("/kategoriler/yeni", {"ad": "KIRTASİYE"}).get_data(as_text=True)


def test_archived_product_cannot_move_or_lose_history(conn, make_product):
    pid = make_product(acilis_stogu=4)
    product_service.delete_or_archive(conn, pid)
    with pytest.raises(ConflictError):
        stock_service.record_movement(conn, mv(pid, "GIRIS", 1))
    assert movement_count(conn, pid) == 1
    with pytest.raises(NotFoundError):
        product_service.get_product(conn, 987654)


# --- İşletme senaryoları (MP2 §14) ------------------------------------------------------
def test_scenario_a_new_product_lifecycle(conn, client):
    cid = category_service.create_category(conn, {"ad": "Senaryo A", "aciklama": ""})
    pid = product_service.create_product(conn, {"urun_kodu": "SNA-1", "ad": "Senaryo Defteri",
                                                "kategori_id": cid, "birim_fiyat_kurus": 2500,
                                                "kritik_esik": 3, "acilis_stogu": 10})
    stock_service.record_movement(conn, mv(pid, "CIKIS", 4))
    stock_service.record_movement(conn, mv(pid, "GIRIS", 6))
    assert stock(conn, pid) == 12
    history = [(r["hareket_tipi"], r["onceki_stok"], r["sonraki_stok"]) for r in
               stock_service.list_movements(conn, product_id=pid, sort="tarih", descending=False).items]
    assert history == [("ACILIS", 0, 10), ("CIKIS", 10, 6), ("GIRIS", 6, 12)]
    metrics = client.get("/api/panel").get_json()["metrikler"]
    assert metrics["urun_cesidi"] == 1 and metrics["toplam_stok"] == 12 and metrics["stok_degeri"] == "300,00 ₺"


def test_scenario_b_critical_transitions(conn, client):
    cid = category_service.create_category(conn, {"ad": "Senaryo B", "aciklama": ""})
    pid = product_service.create_product(conn, {"urun_kodu": "SNB-1", "ad": "Eşik Kalemi",
                                                "kategori_id": cid, "birim_fiyat_kurus": 100,
                                                "kritik_esik": 5, "acilis_stogu": 20})
    status = lambda: product_service.get_product(conn, pid)["stok_durumu"]  # noqa: E731
    assert status() == "YETERLI"
    stock_service.record_movement(conn, mv(pid, "CIKIS", 15))
    assert status() == "KRITIK" and client.get("/api/kritik-stok").get_json()["sayi"] == 1
    stock_service.record_movement(conn, mv(pid, "CIKIS", 5))
    assert status() == "TUKENDI"
    with pytest.raises(InsufficientStockError):
        stock_service.record_movement(conn, mv(pid, "CIKIS", 1))
    stock_service.record_movement(conn, mv(pid, "GIRIS", 10))
    assert status() == "YETERLI" and client.get("/api/kritik-stok").get_json()["sayi"] == 0


def test_scenario_c_integrity(conn, post, make_category, make_product):
    cid = make_category("Bağlı Kategori")
    pid = make_product(kategori_id=cid, acilis_stogu=2)
    html = post(f"/kategoriler/{cid}/sil", follow_redirects=True).get_data(as_text=True)
    assert "silinemez" in html or "ürün kayıtlı" in html
    assert product_service.delete_or_archive(conn, pid) == "arsivlendi"
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
    assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert product_service.reconcile(conn) == []


def test_scenario_d_search_sort_filter_together(seeded):
    category_id = seeded.execute("SELECT id FROM kategoriler WHERE ad = 'Defter ve Kâğıt'").fetchone()[0]
    pid = product_service.create_product(seeded, {"urun_kodu": "ÇZM-1".replace("Ç", "C"), "ad": "Çizgili Kâğıt Defter",
                                                   "kategori_id": category_id, "birim_fiyat_kurus": 4500,
                                                   "kritik_esik": 10, "acilis_stogu": 4})
    for q in ("çizgili kâğıt", "CIZGILI KAGIT", "  cizgili  ", "czm-1"):
        assert pid in [p["id"] for p in product_service.list_products(seeded, query=q, per_page=100).items], q
    page = product_service.list_products(seeded, query="kagit", status="kritik", sort="fiyat",
                                         descending=True, per_page=100)
    assert pid in [p["id"] for p in page.items]
    assert all(p["stok_durumu"] in ("KRITIK", "TUKENDI") for p in page.items)
    prices = [p["birim_fiyat_kurus"] for p in page.items]
    assert prices == sorted(prices, reverse=True)


def test_scenario_e_persistence_across_restart_and_reinstall(tmp_path):
    db = tmp_path / "kalici.db"
    env = {**os.environ, "STOK_DB_PATH": str(db), "PYTHONUTF8": "1"}
    run = lambda *args: subprocess.run([sys.executable, "manage.py", *args], cwd=ROOT, env=env,  # noqa: E731
                                       capture_output=True, text=True, encoding="utf-8")
    assert run("init-db").returncode == 0 and run("seed").returncode == 0
    app = create_app({"DATABASE": str(db), "SECRET_KEY": "x"})            # 1. oturum
    conn = connect(db)
    cid = category_service.create_category(conn, {"ad": "Kalıcı", "aciklama": ""})
    pid = product_service.create_product(conn, {"urun_kodu": "KLC-1", "ad": "Kalıcı Ürün", "kategori_id": cid,
                                                "birim_fiyat_kurus": 100, "kritik_esik": 1, "acilis_stogu": 5})
    stock_service.record_movement(conn, mv(pid, "CIKIS", 2))
    conn.close()
    del app
    snapshot = lambda c: [c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]  # noqa: E731
                          for t in ("kategoriler", "urunler", "stok_hareketleri")]
    conn = connect(db)
    before = snapshot(conn)
    conn.close()
    reinstall = run("init-db"), run("seed"), run("check")                   # kurulum tekrar
    assert all(r.returncode == 0 for r in reinstall)
    assert "mevcut veri korundu" in reinstall[1].stdout
    restarted = create_app({"DATABASE": str(db), "SECRET_KEY": "x"})        # 2. oturum
    conn = connect(db)
    assert snapshot(conn) == before
    assert product_service.get_product(conn, pid)["stok_miktari"] == 3
    assert restarted.test_client().get("/urunler?q=KLC-1").status_code == 200
    conn.close()
