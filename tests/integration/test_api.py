"""JSON API sözleşmesi (docs/API.md)."""
from app.services import product_service
from tests.conftest import CSRF


def test_critical_stock_endpoint(client, seeded):
    response = client.get("/api/kritik-stok")
    assert response.status_code == 200 and response.is_json
    data = response.get_json()
    assert data["sayi"] == 8 and data["tukenen"] == 1 and len(data["urunler"]) == 8
    first = data["urunler"][0]
    assert first["stok_durumu"] == "TUKENDI"              # en acil olan önce
    assert set(first) >= {"id", "urun_kodu", "ad", "kategori", "stok_miktari", "kritik_esik",
                          "stok_durumu_etiket", "birim_fiyat", "url"}
    assert all(p["stok_miktari"] <= p["kritik_esik"] for p in data["urunler"])


def test_json_keeps_turkish_characters(client, seeded):
    raw = client.get("/api/kritik-stok").get_data()
    assert "Tükendi".encode("utf-8") in raw and b"\\u" not in raw


def test_dashboard_endpoint(client, seeded):
    data = client.get("/api/panel").get_json()
    assert data["metrikler"]["urun_cesidi"] == 48
    assert data["metrikler"]["stok_degeri"].endswith(" ₺")
    assert len(data["gunluk_akis"]) == 30 and data["mutabakat_hata_sayisi"] == 0
    assert len(data["kategori_dagilimi"]) == 6


def test_global_search_endpoint(client, seeded):
    data = client.get("/api/arama", query_string={"q": "zarf"}).get_json()
    assert data["urunler"] and all("Zarf" in p["ad"] or "Zarf" in p["kategori"] for p in data["urunler"])
    assert data["kategoriler"][0]["ad"] == "Etiket ve Zarflar"
    assert client.get("/api/arama?q=").get_json()["urunler"] == []


def test_product_detail_and_404(client, make_product):
    pid = make_product(acilis_stogu=3)
    assert client.get(f"/api/urunler/{pid}").get_json()["stok_miktari"] == 3
    response = client.get("/api/urunler/999")
    assert response.status_code == 404 and response.get_json()["hata"] == "Ürün bulunamadı."


def test_post_movement_success(client, post_json, conn, make_product):
    pid = make_product(acilis_stogu=5, kritik_esik=5)
    response = post_json("/api/stok-hareketleri", {"urun_id": pid, "hareket_tipi": "GIRIS", "miktar": 10})
    assert response.status_code == 201
    body = response.get_json()
    assert body["hareket"]["sonraki_stok"] == 15 and body["urun"]["stok_durumu"] == "YETERLI"
    assert product_service.get_product(conn, pid)["stok_miktari"] == 15


def test_post_movement_insufficient_stock(client, post_json, make_product):
    pid = make_product(acilis_stogu=1)
    response = post_json("/api/stok-hareketleri", {"urun_id": pid, "hareket_tipi": "CIKIS", "miktar": 2})
    assert response.status_code == 409
    assert "Yetersiz stok" in response.get_json()["alanlar"]["miktar"]


def test_post_movement_validation_error(client, post_json, make_product):
    pid = make_product()
    response = post_json("/api/stok-hareketleri", {"urun_id": pid, "hareket_tipi": "GIRIS", "miktar": -4})
    assert response.status_code == 422
    assert response.get_json()["alanlar"]["miktar"] == "Miktar negatif olamaz."


def test_post_movement_unknown_product(client, post_json):
    response = post_json("/api/stok-hareketleri", {"urun_id": 999, "hareket_tipi": "GIRIS", "miktar": 1})
    assert response.status_code == 404


def test_post_movement_malformed_json(client):
    response = client.post("/api/stok-hareketleri", data="{bozuk", content_type="application/json",
                           headers={"X-CSRF-Token": CSRF})
    assert response.status_code == 400 and "JSON" in response.get_json()["hata"]
    response = client.post("/api/stok-hareketleri", json=[1, 2], headers={"X-CSRF-Token": CSRF})
    assert response.status_code == 400


def test_post_movement_requires_csrf(client, make_product):
    pid = make_product()
    response = client.post("/api/stok-hareketleri", json={"urun_id": pid, "hareket_tipi": "GIRIS", "miktar": 1})
    assert response.status_code == 400 and response.is_json


def test_api_wrong_method(client):
    assert client.post("/api/kritik-stok", headers={"X-CSRF-Token": CSRF}).status_code == 405
    assert client.get("/api/stok-hareketleri").status_code == 405
