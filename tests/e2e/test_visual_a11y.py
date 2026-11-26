"""Duyarlı tasarım, erişilebilirlik (axe-core) ve karakter kodlaması denetimleri.

STOK_SCREENSHOTS=1 ortam değişkeniyle çalıştırılırsa ekran görüntüleri
docs/screenshots/ klasörüne kaydedilir (aksi halde geçici klasöre).
"""
import os
import re
from pathlib import Path

import pytest
from playwright.sync_api import expect

from scripts.check_encoding import MOJIBAKE, REPLACEMENT_CHAR

from .conftest import AXE_PATH, ROOT

VIEWPORTS = {
    "1920x1080": (1920, 1080), "1440x900": (1440, 900), "1366x768": (1366, 768), "1280x720": (1280, 720),
    "768x1024": (768, 1024), "390x844": (390, 844),
}
PAGES = {
    "panel": "/", "urunler": "/urunler", "urun-formu": "/urunler/yeni",
    "kategoriler": "/kategoriler", "hareketler": "/stok-hareketleri",
    "hareket-formu": "/stok-hareketleri/yeni?tip=CIKIS",
}


def screenshot_dir(tmp_path):
    if os.environ.get("STOK_SCREENSHOTS") == "1":
        target = ROOT / "docs" / "screenshots"
        target.mkdir(parents=True, exist_ok=True)
        return target
    return tmp_path


@pytest.mark.parametrize("viewport", VIEWPORTS)
def test_responsive_layout(make_page, viewport, tmp_path):
    width, height = VIEWPORTS[viewport]
    page = make_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
    out = screenshot_dir(tmp_path)
    for name, url in PAGES.items():
        page.goto(url)
        page.wait_for_load_state("networkidle")
        page.evaluate("document.fonts.ready")
        metrics = page.evaluate("""() => ({
            scroll: document.documentElement.scrollWidth,
            client: document.documentElement.clientWidth,
            tables: [...document.querySelectorAll('.table-wrap')].map(e => e.scrollWidth - e.clientWidth),
            offenders: [...document.querySelectorAll('main *')]
                .filter(e => e.getBoundingClientRect().right > document.documentElement.clientWidth + 1
                             && !e.closest('.table-wrap, .critical__list, .segmented'))
                .slice(0, 5).map(e => e.tagName + '.' + e.className)
        })""")
        assert metrics["scroll"] <= metrics["client"], f"{viewport} {name}: yatay taşma {metrics}"
        assert metrics["offenders"] == [], f"{viewport} {name}: taşan öğeler {metrics['offenders']}"
        assert all(d <= 1 for d in metrics["tables"]), f"{viewport} {name}: tablo yatay kaydırma {metrics['tables']}"
        # Kesilmiş/çakışan başlık kontrolü: h1 görünür ve tek satıra sığmasa da taşmıyor
        h1 = page.locator("h1").bounding_box()
        assert h1 and h1["width"] <= width
        text = page.locator("body").inner_text()
        assert REPLACEMENT_CHAR not in text and not MOJIBAKE.search(text), f"{viewport} {name}: bozuk karakter"
        page.screenshot(path=str(out / f"{viewport}-{name}.jpg"), type="jpeg", quality=82,
                        full_page=(name == "panel"))


def test_mobile_menu_and_table_cards(make_page):
    page = make_page(viewport={"width": 390, "height": 844})
    page.goto("/urunler")
    assert page.locator("#kenar-cubugu").evaluate("e => e.getBoundingClientRect().right") <= 0
    page.locator("[data-menu-toggle]").click()
    expect(page.locator("#kenar-cubugu")).to_have_class(re.compile("is-open"))
    expect(page.locator("[data-menu-toggle]")).to_have_attribute("aria-expanded", "true")
    page.get_by_role("link", name="Kategoriler").click()
    assert page.locator("h1").inner_text() == "Kategoriler"
    # Mobilde tablo başlığı gizli, hücreler etiketli kart biçiminde
    assert page.locator("thead").first.is_hidden()
    assert page.locator("td[data-label='Stok değeri']").first.is_visible()


@pytest.mark.parametrize("name", list(PAGES))
def test_accessibility_axe(make_page, name):
    # bypass_csp: axe betiğini enjekte edebilmek için (yalnızca testte).
    # reduced_motion: giriş animasyonları bitmeden ölçülen yarı saydam metin yanlış
    # kontrast ihlali üretmesin.
    page = make_page(bypass_csp=True, reduced_motion="reduce")
    page.goto(PAGES[name])
    page.add_script_tag(path=str(AXE_PATH))
    result = page.evaluate("""async () => {
        const r = await axe.run(document, {resultTypes: ['violations']});
        return r.violations.map(v => ({id: v.id, impact: v.impact, nodes: v.nodes.length,
                                       target: v.nodes[0].target.join(' ')}));
    }""")
    serious = [v for v in result if v["impact"] in ("serious", "critical")]
    assert serious == [], serious


def test_keyboard_navigation_reaches_main_controls(page):
    page.goto("/")
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.textContent.trim()") == "İçeriğe geç"
    seen = set()
    for _ in range(12):
        page.keyboard.press("Tab")
        seen.add(page.evaluate("document.activeElement.textContent.trim() || document.activeElement.id"))
    assert {"Gösterge Paneli", "Ürünler", "Kategoriler", "Stok Hareketleri"} <= seen
    assert "genel-arama" in seen
    # Odak görünür halkası tanımlı
    page.locator("#genel-arama").focus()
    assert page.evaluate("getComputedStyle(document.activeElement).boxShadow") != "none"


def test_offline_assets_only(page, live_server):
    """Uygulama yalnızca kendi sunucusundan dosya yükler (CDN yok)."""
    hosts = set()
    page.on("request", lambda r: hosts.add(re.sub(r"^https?://([^/]+).*", r"\1", r.url)))
    for url in ("/", "/urunler", "/stok-hareketleri/yeni"):
        page.goto(url)
        page.wait_for_load_state("networkidle")
    assert hosts == {live_server["url"].split("//")[1]}
    fonts = page.evaluate("[...document.fonts].filter(f => f.status === 'loaded').map(f => f.family)")
    assert "Manrope" in fonts


def test_diagram_svgs_render_in_browser(make_page):
    """SVG dosyaları bağımsız açıldığında tarayıcıda çizilir (RC2 SVG uyumluluğu)."""
    page = make_page()
    rendered = ROOT / "docs" / "diagrams" / "rendered"
    for svg in sorted(rendered.glob("*.svg")):
        page.goto(svg.as_uri())
        box = page.locator("svg").first.bounding_box()
        assert box and box["width"] > 100 and box["height"] > 50, svg.name
        assert page.locator("text").count() > 3, svg.name          # etiketler gerçek SVG metni
