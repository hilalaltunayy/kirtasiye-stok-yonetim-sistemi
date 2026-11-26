"""Teknik_Diyagramlar.pdf: tüm diyagramlar, vektörel SVG olarak, her biri ayrı sayfada.

Word'ün PDF dışa aktarımı görselleri ~200 dpi'ye düşürdüğü için (DOCX'te tam çözünürlük
korunur) bu kitapçık Chromium ile üretilir: SVG'ler vektörel kalır, yakınlaştırmada bulanıklaşmaz.
Geniş diyagramlar yatay, uzun diyagramlar dikey A4 sayfaya yerleştirilir.

Kullanım: python scripts/build_diagram_book.py [çıktı.pdf]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
RENDERED = ROOT / "docs" / "diagrams" / "rendered"

DIAGRAMS = [
    ("architecture", "Sistem mimarisi", "İstemci (HTML/CSS/JS), Flask katmanları ve SQLite arasındaki istek akışı."),
    ("ERD", "Varlık-ilişki diyagramı (ERD)", "Üç tablo, PK/FK/UK alanları, kısıtlar ve 1—N kardinaliteler (app/schema.sql)."),
    ("use_case", "UML kullanım durumu diyagramı", "İşletme sahibi/stok sorumlusunun sistemle gerçekleştirdiği işler."),
    ("sequence_stok_cikisi_1_istek", "UML sıralama (sequence) diyagramı — stok çıkışı, Bölüm 1: istek ve doğrulama",
     "Tarayıcıdan route ve doğrulayıcıya; alan hatası ve geçerli istek dalları."),
    ("sequence_stok_cikisi_2_transaction", "UML sıralama (sequence) diyagramı — stok çıkışı, Bölüm 2: transaction",
     "stock_service ile SQLite arasında BEGIN IMMEDIATE, koşullu UPDATE, ROLLBACK/COMMIT dalları."),
    ("sequence_stok_cikisi", "UML sıralama (sequence) diyagramı — stok çıkışı, tam akış (başvuru)",
     "Bölüm 1 ve 2'nin tek diyagramda birleşik hali."),
    ("activity_stok_hareketi", "UML etkinlik (activity) diyagramı — stok giriş/çıkış",
     "Karar noktaları: istemci/sunucu doğrulaması, form token, ürün durumu, tarih kuralı, stok yeterliliği."),
    ("UML_moduller", "UML modül bağımlılık diyagramı", "Kenarlar app/ içindeki gerçek import satırlarından türetilmiştir."),
    ("UML_siniflar", "UML sınıf diyagramı", "Yalnızca kodda bulunan sınıflar: hata hiyerarşisi ve Page veri sınıfı."),
]

CSS = """
@page { size: A4 portrait; margin: 14mm; }
@page yatay { size: A4 landscape; margin: 12mm; }
body { font-family: "Segoe UI", Arial, sans-serif; color: #0e1930; margin: 0; }
section { break-after: page; display: flex; flex-direction: column; }
section.yatay { page: yatay; height: 184mm; }
section.dikey { height: 268mm; }
section:last-child { break-after: auto; }
h1 { font-size: 26pt; margin: 70mm 0 4mm; text-align: center; }
h2 { font-size: 15pt; margin: 0 0 2mm; }
.fig { flex: 1; min-height: 0; display: flex; align-items: center; justify-content: center; }
.fig svg { width: 100%; height: 100%; }
.note { font-size: 9.5pt; color: #475066; margin-top: 2mm; }
.cover p { text-align: center; color: #475066; }
"""


def svg_inline(stem: str) -> tuple[str, float]:
    svg = (RENDERED / f"{stem}.svg").read_text(encoding="utf-8")
    svg = re.sub(r"^<\?xml[^>]*>\s*", "", svg)
    w, h = map(float, re.search(r'viewBox="[\d.\-]+ [\d.\-]+ ([\d.]+) ([\d.]+)"', svg).groups())
    # sabit width/height yerine sayfaya sığdırma (oran korunur)
    svg = re.sub(r'<svg([^>]*?) width="[\d.]+" height="[\d.]+"', r'<svg\1 preserveAspectRatio="xMidYMid meet"', svg, count=1)
    return svg, w / h


def build(out: Path) -> Path:
    parts = ["<section class='dikey cover'><h1>Küçük İşletmeler İçin Stok Yönetim Sistemi</h1>",
             "<p style='font-size:15pt'>Teknik Diyagramlar — Web Programlama Dönem Projesi</p>",
             "<p>Kaynak dosyalar: docs/diagrams/*.mmd (Mermaid). Diyagramlar uygulamanın gerçek kodu ve "
             "veritabanı şemasıyla uyumludur. Bu belgedeki çizimler vektöreldir; yakınlaştırıldığında "
             "bulanıklaşmaz.</p></section>"]
    for i, (stem, title, note) in enumerate(DIAGRAMS, start=1):
        svg, ratio = svg_inline(stem)
        cls = "yatay" if ratio > 1.15 else "dikey"
        parts.append(f"<section class='{cls}'><h2>Diyagram {i}. {title}</h2><div class='fig'>{svg}</div>"
                     f"<p class='note'>{note} Kaynak: docs/diagrams/{stem}.mmd</p></section>")
    html = f"<!doctype html><html lang='tr'><head><meta charset='utf-8'><title>Teknik Diyagramlar</title>" \
           f"<style>{CSS}</style></head><body>{''.join(parts)}</body></html>"
    out.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content(html)
        page.pdf(path=str(out), prefer_css_page_size=True, print_background=True)
        browser.close()
    return out


if __name__ == "__main__":
    print(build(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist" / "Teknik_Diyagramlar.pdf"))
