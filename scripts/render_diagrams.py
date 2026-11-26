"""docs/diagrams/*.mmd → SVG (taşınabilir) ve yüksek çözünürlüklü PNG.

- htmlLabels kapalı: etiketler <foreignObject> yerine standart SVG <text> olur; Word,
  PowerPoint, Inkscape ve tarayıcılarda aynı görünür.
- SVG'ye width/height (viewBox'tan) eklenir, max-width stili kaldırılır; harici kaynak yoktur.
- PNG genişliği en az MIN_PNG_WIDTH piksel olacak şekilde ölçeklenir (yazı küçültülmeden).

Mermaid (MIT) repoya eklenmez. Bir kez indirin:
    npm pack mermaid@11 && tar -xzf mermaid-*.tgz      → package/dist/mermaid.min.js
Kullanım:
    python scripts/render_diagrams.py <mermaid.min.js> [çıktı klasörü]
"""
from __future__ import annotations

import html
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "docs" / "diagrams"
MIN_PNG_WIDTH = 2600
FONT = "Segoe UI, Arial, sans-serif"

CONFIG = {
    "startOnLoad": False,
    "theme": "base",
    "htmlLabels": False,
    "fontFamily": FONT,
    "themeVariables": {
        "fontFamily": FONT, "fontSize": "20px",
        "primaryColor": "#EEF2FA", "primaryBorderColor": "#1F3A6B", "primaryTextColor": "#0E1930",
        "lineColor": "#1F2937", "secondaryColor": "#FFF6DC", "tertiaryColor": "#F7F8FB",
        "clusterBkg": "#F7F8FB", "clusterBorder": "#8A97B1", "edgeLabelBackground": "#FFFFFF",
        "actorBkg": "#EEF2FA", "actorBorder": "#1F3A6B", "signalColor": "#1F2937",
        "signalTextColor": "#0E1930", "noteBkgColor": "#FFF6DC",
        "attributeBackgroundColorOdd": "#FFFFFF", "attributeBackgroundColorEven": "#F3F5F9",
    },
    "flowchart": {"htmlLabels": False, "curve": "basis", "nodeSpacing": 45, "rankSpacing": 60,
                  "padding": 12, "useMaxWidth": False},
    "sequence": {"useMaxWidth": False, "actorFontSize": 20, "messageFontSize": 19, "noteFontSize": 18,
                 "boxMargin": 8, "messageMargin": 34, "mirrorActors": False, "wrap": False},
    "er": {"useMaxWidth": False, "fontSize": 20, "layoutDirection": "LR"},
    "class": {"useMaxWidth": False, "htmlLabels": False},
}
PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
body{margin:0;background:#fff} #d{display:inline-block;padding:16px}
svg .flowchart-link, svg .relationshipLine, svg .messageLine0, svg .messageLine1 {stroke-width:2.4px !important}
</style></head><body><div id="d"><pre class="mermaid">%s</pre></div></body></html>"""


def make_portable(svg: str) -> str:
    """Bağımsız SVG: kök öğeye sabit genişlik/yükseklik, max-width stilini kaldır."""
    root_tag = re.search(r"<svg[^>]*>", svg).group(0)
    vb = re.search(r'viewBox="([\d.\-]+) ([\d.\-]+) ([\d.]+) ([\d.]+)"', root_tag)
    w, h = float(vb.group(3)), float(vb.group(4))
    new_tag = re.sub(r'\s(width|height)="[^"]*"', "", root_tag)
    new_tag = re.sub(r'\sstyle="[^"]*"', "", new_tag)
    new_tag = new_tag.replace("<svg", f'<svg width="{w:.0f}" height="{h:.0f}"', 1)
    if 'xmlns="http://www.w3.org/2000/svg"' not in new_tag:
        new_tag = new_tag.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
    out = svg.replace(root_tag, new_tag, 1)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + out


def render(mermaid_js: Path, out_dir: Path) -> list[dict]:
    import json
    out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for src in sorted(SOURCE.glob("*.mmd")):
            page = browser.new_page(viewport={"width": 3000, "height": 2000})
            page.set_content(PAGE % html.escape(src.read_text(encoding="utf-8")))
            page.add_script_tag(path=str(mermaid_js))
            page.evaluate("async (cfg) => { mermaid.initialize(cfg); await mermaid.run({querySelector: '.mermaid'}); }",
                          CONFIG)
            svg = make_portable(page.locator("#d svg").evaluate("e => e.outerHTML"))
            ET.fromstring(svg.split("\n", 1)[1])                       # XML geçerliliği
            (out_dir / f"{src.stem}.svg").write_text(svg, encoding="utf-8")
            box = page.locator("#d").bounding_box()
            scale = max(2.0, MIN_PNG_WIDTH / box["width"])
            page.close()
            hi = browser.new_page(viewport={"width": 3000, "height": 2000}, device_scale_factor=scale)
            hi.set_content(PAGE % html.escape(src.read_text(encoding="utf-8")))
            hi.add_script_tag(path=str(mermaid_js))
            hi.evaluate("async (cfg) => { mermaid.initialize(cfg); await mermaid.run({querySelector: '.mermaid'}); }",
                        CONFIG)
            hi.locator("#d").screenshot(path=str(out_dir / f"{src.stem}.png"))
            hi.close()
            results.append({"ad": src.stem, "css_genislik": round(box["width"]), "olcek": round(scale, 2),
                            "foreignObject": svg.count("<foreignObject")})
            print(json.dumps(results[-1], ensure_ascii=False))
        browser.close()
    return results


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    render(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else SOURCE / "rendered")
