"""Uçtan uca kullanıcı akışları (gerçek tarayıcı)."""
import re

from playwright.sync_api import expect


def test_dashboard_shows_live_metrics(page):
    page.goto("/")
    expect(page.locator("h1")).to_have_text("Stok durumu")
    expect(page.locator('[data-metric="urun_cesidi"]')).to_have_text("48")
    expect(page.locator(".critical__item")).to_have_count(8)
    expect(page.locator("[data-flow-chart] svg rect.bar")).to_have_count(60)   # 30 gün × 2
    expect(page.locator("[data-critical-chip] [data-critical-count]")).to_have_text("8")
    expect(page.locator(".integrity")).to_contain_text("tutarlı")


def test_navigation_links(page):
    page.goto("/")
    for label, heading in [("Ürünler", "Ürünler"), ("Kategoriler", "Kategoriler"),
                           ("Stok Hareketleri", "Hareket geçmişi"), ("Gösterge Paneli", "Stok durumu")]:
        page.get_by_role("navigation", name="Sayfalar").get_by_role("link", name=label).click()
        expect(page.locator("h1")).to_have_text(heading)
        expect(page.get_by_role("link", name=label, exact=True)).to_have_attribute("aria-current", "page")


def test_create_update_and_delete_product(page):
    page.goto("/urunler/yeni")
    page.fill("#urun_kodu", "cz-901")
    page.fill("#ad", "Çizim Defteri İğne Şişe Özel")
    page.select_option("#kategori_id", label="Defter ve Kâğıt")
    page.fill("#birim_fiyat", "1.249,90")
    page.fill("#kritik_esik", "4")
    page.fill("#acilis_stogu", "0")
    page.get_by_role("button", name="Ürünü ekle").click()
    expect(page.locator(".toast--success")).to_contain_text("“Çizim Defteri İğne Şişe Özel” eklendi.")

    # Türkçe karakter içermeyen arama ile bulunur
    page.fill("#urun-ara", "cizim igne")
    row = page.locator("tbody tr", has_text="CZ-901")
    expect(row).to_have_count(1)
    expect(row).to_contain_text("1.249,90 ₺")

    row.get_by_role("link", name=re.compile("düzenle")).click()
    page.fill("#ad", "Çizim Defteri A4")
    page.get_by_role("button", name="Değişiklikleri kaydet").click()
    expect(page.locator(".toast--success")).to_contain_text("“Çizim Defteri A4” güncellendi.")

    # Silme onayı: önce vazgeç, sonra onayla
    page.fill("#urun-ara", "CZ-901")
    row = page.locator("tbody tr", has_text="CZ-901")
    expect(row).to_have_count(1)
    row.get_by_role("button", name=re.compile("sil veya arşivle")).click()
    dialog = page.locator("#onay-diyalogu")
    expect(dialog).to_be_visible()
    page.get_by_role("button", name="Vazgeç").click()
    expect(dialog).to_be_hidden()
    expect(row).to_have_count(1)
    row.get_by_role("button", name=re.compile("sil veya arşivle")).click()
    dialog.get_by_role("button", name="Kaldır").click()
    expect(page.locator(".toast--success")).to_contain_text("silindi")


def test_archive_and_restore_product_with_history(page):
    page.goto("/urunler?q=EN-04459")
    page.locator("tbody tr").first.get_by_role("button", name=re.compile("sil veya arşivle")).click()
    page.locator("#onay-diyalogu").get_by_role("button", name="Kaldır").click()
    expect(page.locator(".toast--info")).to_contain_text("arşivlendi")
    page.goto("/urunler?arsiv=1")
    row = page.locator("tbody tr", has_text="EN-04459")
    expect(row).to_contain_text("Arşivde")
    row.get_by_role("button", name=re.compile("arşivden çıkar")).click()
    page.locator("#onay-diyalogu").get_by_role("button", name="Geri al").click()
    expect(page.locator(".toast--success")).to_contain_text("yeniden aktif")


def test_client_side_validation_messages(page):
    page.goto("/urunler/yeni")
    page.get_by_role("button", name="Ürünü ekle").click()
    expect(page).to_have_url(re.compile(r"/urunler/yeni$"))        # gönderilmedi
    expect(page.locator("#urun_kodu-error")).to_have_text("Ürün kodu zorunludur.")
    expect(page.locator("#kategori_id-error")).to_have_text("Kategori seçin.")
    expect(page.locator("#urun_kodu")).to_be_focused()               # ilk hatalı alana odak
    page.fill("#birim_fiyat", "-3")
    page.locator("#birim_fiyat").blur()
    expect(page.locator("#birim_fiyat-error")).to_have_text("Birim fiyat negatif olamaz.")
    expect(page.locator("#birim_fiyat")).to_have_attribute("aria-invalid", "true")


def test_server_side_validation_when_js_bypassed(page):
    """JS doğrulaması atlansa bile (novalidate + doğrudan POST) sunucu reddeder."""
    page.goto("/urunler/yeni")
    page.evaluate("document.querySelector('form[data-validate]').removeAttribute('data-validate')")
    page.evaluate("document.querySelectorAll('script').forEach(s => s.remove())")
    page.fill("#urun_kodu", "NEG-1")
    page.fill("#ad", "Negatif Fiyat")
    page.select_option("#kategori_id", index=1)
    page.fill("#birim_fiyat", "-5")
    page.fill("#kritik_esik", "1")
    page.evaluate("document.querySelector('form.form-card').submit()")
    expect(page.locator("#birim_fiyat-error")).to_contain_text("Birim fiyat negatif olamaz.")
    expect(page.locator(".form-alert")).to_contain_text("Kayıt yapılamadı.")


def test_category_management(page):
    page.goto("/kategoriler/yeni")
    page.fill("#ad", "Yapıştırıcılar")
    page.fill("#aciklama", "Tutkal, sıvı yapıştırıcı")
    page.get_by_role("button", name="Kategoriyi ekle").click()
    expect(page.locator(".toast--success")).to_contain_text("“Yapıştırıcılar” kategorisi eklendi.")
    row = page.locator("tbody tr", has_text="Yapıştırıcılar")
    row.get_by_role("link", name=re.compile("düzenle")).click()
    page.fill("#ad", "Yapıştırıcı ve Bantlar")
    page.get_by_role("button", name="Değişiklikleri kaydet").click()
    row = page.locator("tbody tr", has_text="Yapıştırıcı ve Bantlar")
    expect(row).to_have_count(1)
    # Ürünü olan kategorinin silme düğmesi devre dışı
    expect(page.locator("tbody tr", has_text="Ofis Gereçleri").get_by_role("button")).to_be_disabled()
    row.get_by_role("button", name=re.compile(" sil$")).click()
    page.locator("#onay-diyalogu").get_by_role("button", name="Sil").click()
    expect(page.locator(".toast--success")).to_contain_text("kategorisi silindi")


def select_product(page, code):
    value = page.locator("#urun_id option", has_text=code).get_attribute("value")
    page.select_option("#urun_id", value=value)


def test_stock_in_and_out_with_insufficient_warning(page):
    page.goto("/stok-hareketleri/yeni")
    select_product(page, "FA-02780")
    current = int(page.locator("[data-preview-current]").inner_text())
    page.locator("label[for=tip-cikis]").click()
    page.fill("#miktar", str(current + 5))
    expect(page.locator("[data-stock-warning]")).to_contain_text("Yetersiz stok")
    expect(page.locator("[data-preview-after]")).to_have_text("Yetersiz")
    page.get_by_role("button", name="Hareketi kaydet").click()
    expect(page.locator("#miktar-error")).to_contain_text("Yetersiz stok")
    expect(page).to_have_url(re.compile(r"/stok-hareketleri/yeni"))

    page.fill("#miktar", "2")
    page.fill("#aciklama", "Okul siparişi")
    page.get_by_role("button", name="Hareketi kaydet").click()
    expect(page.locator(".toast--success")).to_contain_text(f"2 adet çıkış kaydedildi. Yeni stok {current - 2}.")

    page.goto("/stok-hareketleri/yeni?tip=GIRIS")
    select_product(page, "FA-02780")
    page.fill("#miktar", "10")
    page.get_by_role("button", name="Hareketi kaydet").click()
    expect(page.locator(".toast--success")).to_contain_text(f"Yeni stok {current + 8}.")

    # Sayfa yenilendikten sonra veri kalıcı
    page.goto("/urunler?q=FA-02780")
    page.reload()
    expect(page.locator("tbody tr").first).to_contain_text(str(current + 8))


def test_quick_movement_updates_dashboard_via_api(page):
    page.goto("/")
    first = page.locator(".critical__item").first
    name = first.locator(".critical__name").inner_text()
    first.get_by_role("button", name="Stok gir").click()
    dialog = page.locator("#hizli-hareket")
    expect(dialog).to_be_visible()
    expect(dialog.locator("[data-quick-product]")).to_contain_text(name)
    page.fill("#hizli-miktar", "0")
    dialog.get_by_role("button", name="Kaydet").click()
    expect(page.locator("#hizli-miktar-error")).to_contain_text("1 veya daha büyük")
    page.fill("#hizli-miktar", "40")
    with page.expect_response("**/api/stok-hareketleri") as response_info:
        dialog.get_by_role("button", name="Kaydet").click()
    assert response_info.value.status == 201
    expect(page.locator(".toast--success")).to_contain_text(name)
    expect(page.locator(".critical__name", has_text=name)).to_have_count(0)    # DOM güncellendi
    expect(page.locator("[data-critical-total]")).to_have_text("7")
    expect(page.locator("[data-critical-chip] [data-critical-count]")).to_have_text("7")
    expect(page.locator('[data-metric="kritik_sayisi"]')).to_have_text("7")


def test_global_search_turkish_and_keyboard(page):
    page.goto("/")
    page.keyboard.press("Control+k")
    search = page.locator("#genel-arama")
    expect(search).to_be_focused()
    search.fill("kâğıt")
    panel = page.locator("#genel-arama-sonuc")
    options = panel.locator("[role=option]")
    expect(options.first).to_contain_text("adet")           # ürün sonuçları geldi
    accented = options.all_text_contents()                  # innerText yerleşime bağlı; textContent değil
    assert len(accented) > 1
    search.fill("KAGIT")
    expect(options).to_have_text(accented)                  # aynı sonuç listesi (yeniden denemeli)
    search.press("ArrowDown")
    expect(panel.locator("[role=option]").first).to_have_attribute("aria-selected", "true")
    search.press("Enter")
    expect(page).to_have_url(re.compile(r"/urunler/\d+/duzenle"))
    # URL değişimi betik yüklenmeden görünür; dinleyici bağlanmadan yazılırsa olay kaybolur.
    page.wait_for_load_state("load")

    page.locator("#genel-arama").fill("qwxzy")
    expect(page.locator(".gsearch__empty")).to_contain_text("sonuç bulunamadı")
    page.keyboard.press("Escape")
    expect(page.locator("#genel-arama-sonuc")).to_be_hidden()


def test_table_search_is_live_and_sortable(page):
    page.goto("/urunler")
    page.evaluate("window.__noReload = true")
    page.fill("#urun-ara", "zarf")
    # 5 ürünün adında "Zarf" geçer + "Etiket ve Zarflar" kategorisindeki 4 etiket = 9
    expect(page.locator("tbody tr")).to_have_count(9)
    names = page.locator("tbody tr .cell-title").all_inner_texts()
    assert all("Zarf" in n for n in names[:5]) and not any("Zarf" in n for n in names[5:])
    assert page.evaluate("window.__noReload") is True                 # sayfa yenilenmedi
    expect(page).to_have_url(re.compile(r"q=zarf"))
    page.get_by_role("link", name=re.compile("^Birim fiyat")).click()
    expect(page.locator("th[aria-sort]")).to_contain_text("Birim fiyat")
    prices = page.locator("tbody tr td:nth-child(3)").all_inner_texts()
    values = [float(p.replace(".", "").replace(",", ".").replace(" ₺", "")) for p in prices]
    assert values == sorted(values, reverse=True)
    page.fill("#urun-ara", "bulunmayan-urun-xyz")
    expect(page.locator(".empty")).to_contain_text("Sonuç bulunamadı")


def test_status_filter_and_movement_search(page):
    page.goto("/urunler")
    page.get_by_role("link", name="Kritik", exact=True).click()
    expect(page.locator("tbody tr .badge--YETERLI")).to_have_count(0)
    page.goto("/stok-hareketleri")
    page.fill("#hareket-ara", "çıkış")
    expect(page.locator("tbody tr").first).to_contain_text("Çıkış")
    expect(page.locator("tbody .mv--GIRIS")).to_have_count(0)


def test_modal_escape_returns_focus(page):
    page.goto("/urunler")
    button = page.locator("[data-quick-move]").first
    button.click()
    expect(page.locator("#hizli-hareket")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator("#hizli-hareket")).to_be_hidden()
    expect(button).to_be_focused()


def test_404_page(page):
    response = page.goto("/urunler/99999/duzenle")
    assert response.status == 404
    expect(page.locator(".empty h2")).to_have_text("Kayıt bulunamadı")
