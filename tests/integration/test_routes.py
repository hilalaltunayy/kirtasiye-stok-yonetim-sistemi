"""HTTP katmanı: sayfalar, formlar, güvenlik, hata kodları (Flask test istemcisi)."""
import pytest

from app.services import product_service

PAGES = ["/", "/urunler", "/urunler/yeni", "/kategoriler", "/kategoriler/yeni",
         "/stok-hareketleri", "/stok-hareketleri/yeni"]


@pytest.mark.parametrize("url", PAGES)
def test_pages_render_in_turkish_utf8(client, seeded, url):
    response = client.get(url)
    assert response.status_code == 200
    assert response.headers["Content-Type"] == "text/html; charset=utf-8"
    html = response.get_data(as_text=True)
    assert '<html lang="tr">' in html and '<meta charset="utf-8">' in html
    assert "Gösterge Paneli" in html and "Stok Hareketleri" in html
    assert chr(0xFFFD) not in html


def test_security_headers(client):
    headers = client.get("/").headers
    assert "default-src 'self'" in headers["Content-Security-Policy"]
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"


def test_post_without_csrf_rejected(client, make_category):
    response = client.post("/kategoriler/yeni", data={"ad": "Yeni"})
    assert response.status_code == 400
    assert "Oturum doğrulaması" in response.get_data(as_text=True)


def test_wrong_method_returns_405(client, make_product):
    pid = make_product()
    assert client.get(f"/urunler/{pid}/sil").status_code == 405


def test_unknown_record_returns_404(client):
    assert client.get("/urunler/999/duzenle").status_code == 404
    assert client.get("/kategoriler/999/duzenle").status_code == 404
    assert client.get("/urunler/abc/duzenle").status_code == 404


# --- Ürün akışları --------------------------------------------------------------
def product_form(category_id, **overrides):
    data = {"urun_kodu": "klm-100", "ad": "Kurşun Kalem HB", "kategori_id": str(category_id),
            "birim_fiyat": "12,50", "kritik_esik": "5", "acilis_stogu": "30", "aciklama": ""}
    data.update(overrides)
    return data


def test_create_product_success(client, post, conn, make_category):
    cid = make_category("Kalemler")
    response = post("/urunler/yeni", product_form(cid), follow_redirects=True)
    html = response.get_data(as_text=True)
    assert response.status_code == 200 and "“Kurşun Kalem HB” eklendi." in html
    row = conn.execute("SELECT * FROM urunler WHERE urun_kodu = 'KLM-100'").fetchone()
    assert row["birim_fiyat_kurus"] == 1250 and row["stok_miktari"] == 30


@pytest.mark.parametrize("field,value,message", [
    ("birim_fiyat", "-5", "Birim fiyat negatif olamaz."),
    ("birim_fiyat", "on iki", "geçerli bir tutar"),
    ("acilis_stogu", "-1", "Açılış stoğu negatif olamaz."),
    ("kritik_esik", "2.5", "Kritik eşik tam sayı olmalıdır."),
    ("urun_kodu", "KL", "3–20 karakter"),
    ("ad", "", "Ürün adı zorunludur."),
    ("kategori_id", "", "Bir kategori seçin."),
])
def test_create_product_validation_errors(client, post, conn, make_category, field, value, message):
    response = post("/urunler/yeni", product_form(make_category(), **{field: value}))
    html = response.get_data(as_text=True)
    assert response.status_code == 422
    assert message in html
    assert f'id="{field}-error"' in html and 'aria-invalid="true"' in html
    assert conn.execute("SELECT COUNT(*) FROM urunler").fetchone()[0] == 0


def test_duplicate_code_shows_field_error(client, post, make_category, make_product):
    cid = make_category()
    make_product(urun_kodu="KLM-100")
    response = post("/urunler/yeni", product_form(cid, urun_kodu="klm-100"))
    assert response.status_code == 422
    assert "KLM-100 kodu" in response.get_data(as_text=True)


def test_edit_product(client, post, conn, make_product):
    pid = make_product(acilis_stogu=9)
    product = product_service.get_product(conn, pid)
    form = product_form(product["kategori_id"], urun_kodu=product["urun_kodu"], ad="Yeni Ad",
                        birim_fiyat="1.234,50")
    response = post(f"/urunler/{pid}/duzenle", form, follow_redirects=True)
    assert "“Yeni Ad” güncellendi." in response.get_data(as_text=True)
    updated = product_service.get_product(conn, pid)
    assert updated["birim_fiyat_kurus"] == 123450 and updated["stok_miktari"] == 9


def test_delete_and_archive_flow(client, post, conn, make_product):
    fresh = make_product(acilis_stogu=0)
    used = make_product(acilis_stogu=3)
    html = post(f"/urunler/{fresh}/sil", follow_redirects=True).get_data(as_text=True)
    assert "silindi." in html
    html = post(f"/urunler/{used}/sil", follow_redirects=True).get_data(as_text=True)
    assert "arşivlendi" in html
    assert "Arşivde" in client.get("/urunler?arsiv=1").get_data(as_text=True)
    html = post(f"/urunler/{used}/geri-al", follow_redirects=True).get_data(as_text=True)
    assert "yeniden aktif" in html and product_service.get_product(conn, used)["aktif"] == 1


def test_xss_is_escaped(client, post, make_category):
    cid = make_category()
    post("/urunler/yeni", product_form(cid, ad='<script>alert("x")</script>'))
    html = client.get("/urunler").get_data(as_text=True)
    assert '<script>alert("x")</script>' not in html
    assert "&lt;script&gt;" in html


def test_sql_injection_in_search_is_harmless(client, seeded):
    response = client.get("/urunler", query_string={"q": "' OR 1=1; DROP TABLE urunler; --"})
    assert response.status_code == 200
    assert seeded.execute("SELECT COUNT(*) FROM urunler").fetchone()[0] == 48


def test_partial_returns_fragment_only(client, seeded):
    response = client.get("/urunler?q=kalem", headers={"X-Partial": "1"})
    html = response.get_data(as_text=True)
    assert "<html" not in html and "<table" in html and "Kurşun Kalem" in html


def test_invalid_sort_and_page_are_ignored(client, seeded):
    response = client.get("/urunler?sirala=ad;DROP&yon=x&sayfa=-3")
    assert response.status_code == 200


def test_turkish_search_variants_return_same_products(client, seeded):
    def codes(q):
        html = client.get("/urunler", query_string={"q": q}, headers={"X-Partial": "1"}).get_data(as_text=True)
        return sorted(set(part.split("<")[0] for part in html.split('class="mono">')[1:]))
    assert codes("kâğıt") == codes("KAGIT") == codes("kagit") and codes("kagit")


# --- Kategori akışları ----------------------------------------------------------
def test_category_crud_via_http(client, post, conn):
    html = post("/kategoriler/yeni", {"ad": "Yapıştırıcılar", "aciklama": "Tutkal"},
                follow_redirects=True).get_data(as_text=True)
    assert "“Yapıştırıcılar” kategorisi eklendi." in html
    cid = conn.execute("SELECT id FROM kategoriler WHERE ad = 'Yapıştırıcılar'").fetchone()[0]
    post(f"/kategoriler/{cid}/duzenle", {"ad": "Yapıştırıcı", "aciklama": ""})
    html = post(f"/kategoriler/{cid}/sil", follow_redirects=True).get_data(as_text=True)
    assert "“Yapıştırıcı” kategorisi silindi." in html


def test_category_with_products_delete_refused(client, post, make_category, make_product):
    cid = make_category("Dolu")
    make_product(kategori_id=cid)
    html = post(f"/kategoriler/{cid}/sil", follow_redirects=True).get_data(as_text=True)
    assert "kategorisinde 1 ürün kayıtlı" in html


def test_category_duplicate_name(client, post, make_category):
    make_category("Kâğıt")
    response = post("/kategoriler/yeni", {"ad": "KAĞIT"})
    assert response.status_code == 422 and "zaten var" in response.get_data(as_text=True)


# --- Stok hareketi formu --------------------------------------------------------
def test_movement_form_success(client, post, conn, make_product):
    pid = make_product(acilis_stogu=10)
    html = post("/stok-hareketleri/yeni", {"urun_id": pid, "hareket_tipi": "CIKIS",
                                           "miktar": "4", "aciklama": "Satış"},
                follow_redirects=True).get_data(as_text=True)
    assert "4 adet çıkış kaydedildi. Yeni stok 6." in html


def test_movement_form_insufficient_stock(client, post, conn, make_product):
    pid = make_product(acilis_stogu=2)
    response = post("/stok-hareketleri/yeni", {"urun_id": pid, "hareket_tipi": "CIKIS", "miktar": "3"})
    html = response.get_data(as_text=True)
    assert response.status_code == 422
    assert "Yetersiz stok" in html and "mevcut 2 adet" in html
    assert product_service.get_product(conn, pid)["stok_miktari"] == 2


def test_movement_form_continue_redirects_to_new_form(client, post, make_product):
    pid = make_product(acilis_stogu=2)
    response = post("/stok-hareketleri/yeni", {"urun_id": pid, "hareket_tipi": "GIRIS",
                                               "miktar": "1", "devam": "1"})
    assert response.status_code == 302 and "/stok-hareketleri/yeni" in response.headers["Location"]


def test_movement_list_filters(client, seeded):
    html = client.get("/stok-hareketleri?tip=acilis", headers={"X-Partial": "1"}).get_data(as_text=True)
    assert "48 hareket" in html and "Çıkış" not in html
