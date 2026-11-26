"""Final denetim: tarayıcıda işletme senaryoları ve denetimde bulunan hataların regresyonları."""
import re
import sqlite3
from contextlib import closing

from playwright.sync_api import expect


def movement_count(live_server, code):
    with closing(sqlite3.connect(live_server["db"])) as conn:   # with tek başına kapatmaz
        return conn.execute("SELECT COUNT(*) FROM stok_hareketleri h JOIN urunler u ON u.id = h.urun_id"
                            " WHERE u.urun_kodu = ?", (code,)).fetchone()[0]


def select_product(page, code):
    value = page.locator("#urun_id option", has_text=code).get_attribute("value")
    page.select_option("#urun_id", value=value)


def create_product(page, code, name, threshold, opening):
    page.goto("/urunler/yeni")
    page.fill("#urun_kodu", code)
    page.fill("#ad", name)
    page.select_option("#kategori_id", index=1)
    page.fill("#birim_fiyat", "10,00")
    page.fill("#kritik_esik", str(threshold))
    page.fill("#acilis_stogu", str(opening))
    page.get_by_role("button", name="Ürünü ekle").click()
    expect(page.locator(".toast--success")).to_contain_text("eklendi")


def move(page, code, kind, qty):
    page.goto(f"/stok-hareketleri/yeni?tip={kind}")
    select_product(page, code)
    page.fill("#miktar", str(qty))
    page.get_by_role("button", name="Hareketi kaydet").click()


def status_of(page, code):
    page.goto(f"/urunler?q={code}")
    return page.locator("tbody tr", has_text=code).locator(".badge").inner_text()


def test_double_click_records_single_movement(page, live_server):
    create_product(page, "DBL-1", "Çift Tıklama Testi", 1, 10)
    page.goto("/stok-hareketleri/yeni?tip=CIKIS")
    select_product(page, "DBL-1")
    page.fill("#miktar", "1")
    page.get_by_role("button", name="Hareketi kaydet").dblclick()
    expect(page.locator(".toast").first).to_be_visible()
    assert movement_count(live_server, "DBL-1") == 2        # açılış + tek çıkış


def test_backdated_entry_is_blocked_in_form(page):
    create_product(page, "TRH-1", "Tarih Testi", 1, 5)
    page.goto("/stok-hareketleri/yeni?tip=GIRIS")
    select_product(page, "TRH-1")
    assert page.locator("#islem_tarihi").get_attribute("min") == page.locator("#islem_tarihi").input_value()
    page.fill("#miktar", "1")
    page.evaluate("document.querySelector('#islem_tarihi').value = '2020-01-01'")
    page.get_by_role("button", name="Hareketi kaydet").click()
    expect(page.locator("#islem_tarihi-error")).to_contain_text("son hareket tarihinden")


def test_scenario_b_critical_flow_in_browser(page):
    create_product(page, "SNB-9", "Senaryo B Kalemi", 5, 20)
    chip = page.locator("[data-critical-chip] [data-critical-count]")
    before = int(chip.inner_text())
    assert status_of(page, "SNB-9") == "Yeterli"
    move(page, "SNB-9", "CIKIS", 15)
    assert status_of(page, "SNB-9") == "Kritik"
    expect(chip).to_have_text(str(before + 1))
    move(page, "SNB-9", "CIKIS", 5)
    assert status_of(page, "SNB-9") == "Tükendi"
    move(page, "SNB-9", "CIKIS", 1)
    expect(page.locator("#miktar-error")).to_contain_text("Yetersiz stok")
    move(page, "SNB-9", "GIRIS", 10)
    assert status_of(page, "SNB-9") == "Yeterli"
    expect(chip).to_have_text(str(before))
    page.goto("/urunler?q=kritik")
    expect(page.locator("tbody tr", has_text="SNB-9")).to_have_count(0)


def test_scenario_d_turkish_search_with_filter_and_sort(page):
    create_product(page, "ŞİŞ-1".replace("Ş", "S").replace("İ", "I"), "Şişe Yapıştırıcı Özel", 10, 3)
    for query in ("şişe", "SISE", "  sise yapistirici  ", "sis-1"):
        page.goto("/urunler")
        page.fill("#urun-ara", query)
        expect(page.locator("tbody tr", has_text="SIS-1")).to_have_count(1)
    page.get_by_role("link", name="Kritik", exact=True).click()
    expect(page.locator("tbody tr", has_text="SIS-1")).to_have_count(1)
    page.locator("thead").get_by_role("link", name="Stok", exact=True).click()
    expect(page.locator("th[aria-sort]")).to_contain_text("Stok")


def test_reduced_motion_disables_animations(make_page):
    page = make_page(reduced_motion="reduce")
    page.goto("/")
    durations = page.evaluate("""() => [document.querySelector('.content'),
        document.querySelector('.critical__item')].map(e => getComputedStyle(e).animationDuration)""")
    assert all(d in ("0s", "0ms") for d in durations), durations


def test_long_names_are_truncated_with_tooltip(page):
    page.goto("/")
    name = page.locator(".critical__name").first
    assert name.get_attribute("title") == name.inner_text()
    assert name.evaluate("e => getComputedStyle(e).textOverflow") == "ellipsis"


def test_global_search_panel_is_opaque_enough(page):
    """RC2 denetimi (D-12): panel, backdrop-filter kullanan üst çubuğun içinde olduğu için arka plan
    bulanıklığı alttaki sayfaya uygulanmıyor; saydam zemin arkadaki metni sonuçların üzerine bindiriyordu."""
    page.goto("/")
    page.keyboard.press("Control+k")
    page.fill("#genel-arama", "zarf")
    page.wait_for_selector("#genel-arama-sonuc [role=option]")
    alpha = page.evaluate(r"""() => {
        const bg = getComputedStyle(document.querySelector('.gsearch__panel')).backgroundColor;
        const m = bg.match(/rgba?\(([^)]+)\)/)[1].split(',').map(Number);
        return m.length === 4 ? m[3] : 1;
    }""")
    assert alpha >= 0.95, alpha


def test_presentation_demo_flow_as_documented(page):
    """Sunum_Anlatim_ve_Demo_Rehberi §3'teki adımlar, aynı girdilerle (RC2)."""
    page.goto("/")
    page.fill("#genel-arama", "kagit")
    expect(page.locator("#genel-arama-sonuc [role=option]").first).to_contain_text("Kâğıd")
    page.goto("/kategoriler/yeni")
    page.fill("#ad", "Sunum Ürünleri")
    page.get_by_role("button", name="Kategoriyi ekle").click()
    expect(page.locator(".toast--success")).to_contain_text("eklendi")
    page.goto("/urunler/yeni")
    page.fill("#urun_kodu", "SNM-001")
    page.fill("#ad", "Sunum Defteri")
    page.select_option("#kategori_id", label="Sunum Ürünleri")
    page.fill("#birim_fiyat", "45,00")
    page.fill("#kritik_esik", "5")
    page.fill("#acilis_stogu", "20")
    page.get_by_role("button", name="Ürünü ekle").click()
    expect(page.locator(".toast--success")).to_contain_text("eklendi")
    move(page, "SNM-001", "CIKIS", 25)
    expect(page.locator("#miktar-error")).to_contain_text("Yetersiz stok")
    chip = page.locator("[data-critical-chip] [data-critical-count]")
    before = int(chip.inner_text())
    move(page, "SNM-001", "CIKIS", 16)
    assert status_of(page, "SNM-001") == "Kritik"
    expect(chip).to_have_text(str(before + 1))
    page.goto("/")
    item = page.locator(".critical__item", has_text="Sunum Defteri")
    item.get_by_role("button", name="Stok gir").click()
    page.fill("#hizli-miktar", "10")
    page.locator("#hizli-hareket").get_by_role("button", name="Kaydet").click()
    expect(page.locator(".critical__name", has_text="Sunum Defteri")).to_have_count(0)
    expect(chip).to_have_text(str(before))
    page.goto("/urunler?durum=kritik")
    expect(page.locator("tbody tr", has_text="SNM-001")).to_have_count(0)
    page.goto("/stok-hareketleri?q=SNM-001")
    rows = page.locator("tbody tr")
    expect(rows).to_have_count(3)
    body = page.locator("tbody").inner_text()
    assert all(chain in body for chain in ("0 → 20", "20 → 4", "4 → 14"))   # açılış, çıkış, giriş
