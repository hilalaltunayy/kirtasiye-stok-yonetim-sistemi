"""docs/guide/baslangic_rehberi.html → BASLANGIC_REHBERI.pdf (Chromium ile yazdırma).

Kullanım: python scripts/build_guide.py [çıktı.pdf]   (varsayılan dist/BASLANGIC_REHBERI.pdf)
"""
from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "docs" / "guide" / "baslangic_rehberi.html"


def main(out: Path) -> int:
    out.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(SOURCE.as_uri())
        page.wait_for_load_state("networkidle")
        page.pdf(path=str(out), format="A4", print_background=True, display_header_footer=True,
                 header_template="<span></span>",
                 footer_template='<div style="font-size:8px;width:100%;text-align:center;color:#777">'
                                 'Başlangıç Rehberi — <span class="pageNumber"></span>/<span class="totalPages"></span></div>',
                 margin={"top": "16mm", "bottom": "18mm", "left": "16mm", "right": "16mm"})
        browser.close()
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist" / "BASLANGIC_REHBERI.pdf"))
