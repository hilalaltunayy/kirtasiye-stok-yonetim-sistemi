"""docs/diagrams/*.mmd dosyalarını SVG ve yüksek çözünürlüklü PNG'ye çevirir.

Mermaid (MIT) çevrimdışı kullanılır; repoya eklenmez. Bir kez indirin:
    npm pack mermaid@11 && tar -xzf mermaid-*.tgz      → package/dist/mermaid.min.js
Kullanım:
    python scripts/render_diagrams.py <mermaid.min.js yolu> [çıktı klasörü]
Varsayılan çıktı: docs/diagrams/rendered/
"""
from __future__ import annotations

import html
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "docs" / "diagrams"
PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
body{margin:0;background:#fff;font-family:'Segoe UI',Arial,sans-serif}
#d{display:inline-block;padding:24px}
</style></head><body><div id="d"><pre class="mermaid">%s</pre></div></body></html>"""


def main(mermaid_js: Path, out_dir: Path) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(SOURCE.glob("*.mmd"))
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(device_scale_factor=2.5, viewport={"width": 1800, "height": 1200})
        for src in files:
            text = src.read_text(encoding="utf-8")
            page.set_content(PAGE % html.escape(text))
            page.add_script_tag(path=str(mermaid_js))
            page.evaluate("""async () => {
                mermaid.initialize({startOnLoad: false, theme: 'neutral',
                    fontFamily: 'Segoe UI, Arial, sans-serif',
                    flowchart: {htmlLabels: true, curve: 'basis'}, er: {layoutDirection: 'LR'}});
                await mermaid.run({querySelector: '.mermaid'});
            }""")
            svg = page.locator("#d svg")
            (out_dir / f"{src.stem}.svg").write_text(svg.evaluate("e => e.outerHTML"), encoding="utf-8")
            page.locator("#d").screenshot(path=str(out_dir / f"{src.stem}.png"))
            print(f"{src.name} → {src.stem}.svg / .png")
        browser.close()
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else SOURCE / "rendered"))
