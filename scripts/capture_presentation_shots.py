"""Sunum için gerçek uygulama ekran görüntüleri (örnek veriyle, geçici veritabanında).

Tarayıcı çerçevesi, kullanıcı adı veya yerel yol içermez: Playwright yalnızca sayfa içeriğini çeker.
Kullanım: python scripts/capture_presentation_shots.py [çıktı klasörü]  (varsayılan docs/screenshots/sunum)
"""
from __future__ import annotations

import sys
import tempfile
import threading
from datetime import date
from pathlib import Path

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402
from app.database import connect  # noqa: E402
from manage import load_seed  # noqa: E402


def main(out: Path) -> int:
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "sunum.db"
        app = create_app({"DATABASE": str(db), "SECRET_KEY": "sunum"})
        conn = connect(db)
        load_seed(conn, today=date.today())
        conn.close()
        server = make_server("127.0.0.1", 0, app, threaded=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}"
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1440, "height": 810}, device_scale_factor=1.5,
                                    reduced_motion="reduce", locale="tr-TR")

            def shot(name, full=False):
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(300)
                page.screenshot(path=str(out / f"{name}.png"), full_page=full)
                print(name)

            page.goto(base + "/")
            shot("panel")
            page.goto(base + "/urunler?q=kagit")
            shot("urunler_arama")
            page.goto(base + "/urunler/yeni")
            page.fill("#urun_kodu", "KLM-200")
            page.fill("#ad", "Kurşun Kalem HB")
            page.fill("#birim_fiyat", "-5")
            page.get_by_role("button", name="Ürünü ekle").click()
            shot("urun_formu_hata")
            page.goto(base + "/kategoriler")
            shot("kategoriler")
            page.goto(base + "/stok-hareketleri/yeni?tip=CIKIS")
            value = page.locator("#urun_id option", has_text="PA-02479").get_attribute("value")
            page.select_option("#urun_id", value=value)
            page.fill("#miktar", "50")
            page.locator("#miktar").blur()
            shot("hareket_yetersiz")
            page.goto(base + "/stok-hareketleri")
            shot("hareket_gecmisi")
            page.goto(base + "/")
            page.keyboard.press("Control+k")
            page.fill("#genel-arama", "zarf")
            page.wait_for_selector("#genel-arama-sonuc [role=option]")
            shot("global_arama")
            browser.close()
        server.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "screenshots" / "sunum"))
