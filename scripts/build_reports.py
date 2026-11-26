"""Akademik rapor taslaklarını (DOCX) üretir.

- Kapak, teslim edilmiş Web proje önerisinin kurumsal kapağından (logo, üniversite/bölüm
  başlıkları, öğrenci/ders tabloları) alınır; öneri metni çıkarılır. Web dersine ait resmî
  nihai rapor şablonu bulunmadığı için bu GEÇİCİ bir düzendir (docs/ACADEMIC_COMPLIANCE.md).
- Sayılar elle yazılmaz: test sayıları docs/audit/junit.xml, kapsam docs/audit/coverage.json,
  veri istatistikleri data/seed + örnek veritabanından hesaplanır.
- Öğrencinin doldurması gereken yerler sarı vurguyla [ … ] olarak bırakılır.

Kullanım:  python scripts/build_reports.py [çıktı_klasörü]   (varsayılan dist/Raporlar)
PDF: scripts/docx_to_pdf.ps1 (Microsoft Word gerekir)
Gereksinim: python-docx (requirements-dev.txt)
"""
from __future__ import annotations

import copy
import json
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

FONT = "Times New Roman"
TODAY = date.today().strftime("%d.%m.%Y")


# --------------------------------------------------------------------------- veriler
def load_facts() -> dict:
    """Rapordaki tüm sayılar buradan gelir (tekrar üretilebilir)."""
    from app.database import connect, init_schema
    from app.services import dashboard_service, product_service
    from manage import load_seed

    junit = ET.parse(ROOT / "docs/audit/junit.xml").getroot()
    per_layer, failed, cases = Counter(), 0, {}
    for case in junit.iter("testcase"):
        layer = case.get("classname").split(".")[1]
        per_layer[layer] += 1
        bad = case.find("failure") is not None or case.find("error") is not None
        failed += bad
        cases[f"{case.get('classname').split('.')[-1]}::{case.get('name')}"] = not bad
    cov = json.loads((ROOT / "docs/audit/coverage.json").read_text(encoding="utf-8"))["totals"]
    meta = json.loads((ROOT / "data/seed/seed_meta.json").read_text(encoding="utf-8"))

    with tempfile.TemporaryDirectory() as tmp:
        conn = connect(Path(tmp) / "r.db")
        init_schema(conn)
        load_seed(conn)
        metrics = dashboard_service.metrics(conn)
        moves = conn.execute("SELECT COUNT(*) FROM stok_hareketleri").fetchone()[0]
        reconcile = product_service.reconcile(conn)
        conn.close()
    return {"layers": per_layer, "total": sum(per_layer.values()), "failed": failed, "cases": cases,
            "coverage": round(cov["percent_covered"]), "statements": cov["num_statements"],
            "meta": meta, "metrics": metrics, "moves": moves, "reconcile_ok": not reconcile}


def case_ok(facts: dict, key: str) -> str:
    """JUnit sonucundan gerçekleşen durum. Test bulunamazsa NOT VERIFIED."""
    matches = [v for k, v in facts["cases"].items() if k.endswith(key) or key in k]
    if not matches:
        return "NOT VERIFIED"
    return "PASS" if all(matches) else "FAIL"


def n(value: int) -> str:
    """Türkçe binlik ayırıcı: 10194 → 10.194 (yalnızca sayıya uygulanır, cümleye değil)."""
    return f"{value:,}".replace(",", ".")


def money(kurus: int) -> str:
    lira, kr = divmod(kurus, 100)
    return f"{lira:,}".replace(",", ".") + f",{kr:02d} ₺"


# --------------------------------------------------------------------------- belge
def find_template() -> Path:
    found = sorted((ROOT / "Dosyalar").rglob("Web_Proje_Onerisi.docx"))
    if not found:
        raise SystemExit("Web proje önerisi (Web_Proje_Onerisi.docx) Dosyalar/ altında bulunamadı.")
    return found[0]


W14 = "http://schemas.microsoft.com/office/word/2010/wordml"


def no_compress(doc) -> None:
    """Word: "Dosyadaki resimleri sıkıştırma" + varsayılan çözünürlük "Yüksek kalite".

    Bu ayarlar olmadan Word, kayıtta ve PDF dışa aktarımında görselleri ~200 ppi'ye düşürür
    (denetimde PDF içinde ölçüldü)."""
    settings = doc.settings.element
    if settings.find(qn("w:doNotAutoCompressPictures")) is None:
        settings.append(OxmlElement("w:doNotAutoCompressPictures"))
    tag = f"{{{W14}}}defaultImageDpi"
    el = settings.find(tag)
    if el is None:
        from lxml import etree
        el = etree.SubElement(settings, tag)
    el.set(f"{{{W14}}}val", "32767")


class Report:
    def __init__(self, cover_title: str, page_title: str):
        self.doc = Document(str(find_template()))
        body = list(self.doc.element.body.iterchildren())
        # 0–13 kapak (13 sayfa sonu), 14 "WEB PROGRAMLAMA DERSİ", 15+ öneri metni → çıkar
        for el in body[15:]:
            if not el.tag.endswith("sectPr"):
                self.doc.element.body.remove(el)
        paras = {p._p: p for p in self.doc.paragraphs}
        self._set_text(paras[body[5]], cover_title)
        for run in paras[body[12]].runs:
            run.text = run.text.replace("30.10.2026", "........................")
        title = self.doc.add_paragraph()
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._run(title, page_title, bold=True, size=11.5)
        title.paragraph_format.space_after = Pt(6)
        self._styles()
        self._footer_page_numbers()

    # --- yardımcılar
    @staticmethod
    def _set_text(paragraph, text):
        runs = paragraph.runs
        runs[0].text = text
        for r in runs[1:]:
            r._r.getparent().remove(r._r)

    @staticmethod
    def _run(paragraph, text, bold=False, italic=False, size=10.0, highlight=False, color=None):
        run = paragraph.add_run(text)
        run.bold, run.italic = bold, italic
        run.font.size = Pt(size)
        run.font.name = FONT
        run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        if highlight:
            run.font.highlight_color = WD_COLOR_INDEX.YELLOW
        if color:
            run.font.color.rgb = RGBColor.from_string(color)
        return run

    def _styles(self):
        for name, size, before in (("Heading 1", 11, 6), ("Heading 2", 10.5, 4), ("Heading 3", 10, 3)):
            st = self.doc.styles[name]
            st.font.name, st.font.size, st.font.bold = FONT, Pt(size), True
            st.font.italic = False
            st.font.color.rgb = RGBColor(0, 0, 0)
            st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
            st.element.rPr.rFonts.set(qn("w:ascii"), FONT)
            st.element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
            pf = st.paragraph_format
            pf.space_before, pf.space_after, pf.keep_with_next = Pt(before), Pt(2), True

    def _footer_page_numbers(self):
        section = self.doc.sections[0]
        section.different_first_page_header_footer = True     # kapakta numara yok
        p = section.footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._field(p, "PAGE")

    def _field(self, paragraph, code):
        run = paragraph.add_run()
        for tag, text in (("begin", None), (None, code), ("separate", None), (None, "1"), ("end", None)):
            if tag:
                el = OxmlElement("w:fldChar")
                el.set(qn("w:fldCharType"), tag)
            else:
                el = OxmlElement("w:instrText" if text == code else "w:t")
                el.set(qn("xml:space"), "preserve")
                el.text = text
            run._r.append(el)
        run.font.size = Pt(9)
        run.font.name = FONT

    # --- içerik API'si
    def heading(self, text, level=1):
        h = self.doc.add_paragraph(style=f"Heading {level}")
        self._run(h, text, bold=True, size={1: 11, 2: 10.5, 3: 10}[level])
        return h

    def para(self, text, size=10.0, align="justify", after=2, italic=False):
        """Metin; **kalın** ve [[doldurulacak]] işaretlerini destekler."""
        p = self.doc.add_paragraph()
        p.alignment = {"justify": WD_ALIGN_PARAGRAPH.JUSTIFY, "left": WD_ALIGN_PARAGRAPH.LEFT,
                       "center": WD_ALIGN_PARAGRAPH.CENTER}[align]
        pf = p.paragraph_format
        pf.space_after, pf.space_before, pf.line_spacing = Pt(after), Pt(0), 1.0
        for part in re.split(r"(\*\*.+?\*\*|\[\[.+?\]\])", text):
            if part.startswith("**"):
                self._run(p, part[2:-2], bold=True, size=size, italic=italic)
            elif part.startswith("[["):
                self._run(p, f"[{part[2:-2]}]", size=size, highlight=True)
            elif part:
                self._run(p, part, size=size, italic=italic)
        return p

    def bullets(self, items, size=10.0):
        for item in items:
            p = self.para("", size=size, after=0)
            p.style = self.doc.styles["List Bullet"]
            p.paragraph_format.left_indent = Cm(0.6)
            p.paragraph_format.space_after = Pt(0)
            for part in re.split(r"(\*\*.+?\*\*|\[\[.+?\]\])", item):
                if part.startswith("**"):
                    self._run(p, part[2:-2], bold=True, size=size)
                elif part.startswith("[["):
                    self._run(p, f"[{part[2:-2]}]", size=size, highlight=True)
                elif part:
                    self._run(p, part, size=size)

    def table(self, headers, rows, widths_cm, size=9.0):
        t = self.doc.add_table(rows=1, cols=len(headers))
        t.style = self.doc.styles["Table Grid"]
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        for i, h in enumerate(headers):
            cell = t.rows[0].cells[i]
            cell.text = ""
            self._run(cell.paragraphs[0], h, bold=True, size=size)
            shade = OxmlElement("w:shd")
            shade.set(qn("w:val"), "clear")
            shade.set(qn("w:fill"), "E7E9EE")
            cell._tc.get_or_add_tcPr().append(shade)
        for row in rows:
            cells = t.add_row().cells
            for i, value in enumerate(row):
                cells[i].text = ""
                text = str(value)
                if text.startswith("[[") and text.endswith("]]"):      # öğrencinin dolduracağı hücre
                    self._run(cells[i].paragraphs[0], f"[{text[2:-2]}]", size=size, highlight=True)
                    continue
                bold = text.startswith("**")
                self._run(cells[i].paragraphs[0], text.strip("*"), bold=bold, size=size,
                          color={"PASS": "1F7A3E", "FAIL": "B42318"}.get(text))
        for row in t.rows:
            for i, w in enumerate(widths_cm):
                row.cells[i].width = Cm(w)
            trpr = row._tr.get_or_add_trPr()
            cant = OxmlElement("w:cantSplit")
            trpr.append(cant)
        # başlık satırı her sayfada tekrar
        hdr = OxmlElement("w:tblHeader")
        t.rows[0]._tr.get_or_add_trPr().append(hdr)
        self.para("", after=2, size=4)
        return t

    def image(self, path: Path, width_cm: float, caption: str):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(str(path), width=Cm(width_cm))
        c = self.para(caption, size=9, align="center", after=6, italic=True)
        return c

    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def orientation(self, landscape: bool):
        """Yeni bölüm (yeni sayfa) başlatır: geniş diyagramlar için yatay A4."""
        first = self.doc.sections[0]
        sec = self.doc.add_section(WD_SECTION.NEW_PAGE)
        sec.orientation = WD_ORIENT.LANDSCAPE if landscape else WD_ORIENT.PORTRAIT
        short, long_ = sorted((first.page_width, first.page_height))
        sec.page_width, sec.page_height = (long_, short) if landscape else (short, long_)
        for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
            setattr(sec, side, getattr(first, side))
        sec.different_first_page_header_footer = False
        return sec

    def keep_full_resolution(self):
        """Word'ün kayıt/PDF sırasında görselleri 220 ppi'ye sıkıştırmasını kapatır."""
        no_compress(self.doc)

    def toc(self):
        title = self.para("**İçindekiler**", size=11, align="left", after=4)   # başlık stili değil: TOC'ye girmez
        p = self.doc.add_paragraph()
        self._field(p, 'TOC \\o "1-2" \\h \\z \\u')

    def save(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.doc.core_properties.title = path.stem.replace("_", " ")
        self.doc.core_properties.author = "[Öğrenci adı]"
        self.doc.core_properties.comments = "Taslak — yapay zekâ destekli hazırlandı, öğrenci tarafından doğrulanmalıdır."
        self.doc.save(str(path))


# --------------------------------------------------------------------------- ortak metin
REFERENCES = [
    "MDN Web Docs. HTML, CSS ve JavaScript başvuru belgeleri. https://developer.mozilla.org (Erişim: 26.11.2026).",
    "Pallets. Flask 3.1 Documentation. https://flask.palletsprojects.com (Erişim: 26.11.2026).",
    "Pallets. Jinja Documentation. https://jinja.palletsprojects.com (Erişim: 26.11.2026).",
    "Python Software Foundation. sqlite3 — DB-API 2.0 interface for SQLite databases. https://docs.python.org/3/library/sqlite3.html (Erişim: 26.11.2026).",
    "SQLite. SQL As Understood By SQLite; Foreign Key Support; Transactions. https://www.sqlite.org/docs.html (Erişim: 26.11.2026).",
    "Tableau. Sample Data — Sample - Superstore. https://public.tableau.com/app/learn/sample-data (Erişim: 26.11.2026).",
    "W3C. Web Content Accessibility Guidelines (WCAG) 2.1. https://www.w3.org/TR/WCAG21/ (Erişim: 26.11.2026).",
    "Microsoft. Playwright for Python Documentation. https://playwright.dev/python (Erişim: 26.11.2026).",
    "Deque Systems. axe-core 4.14 Rules. https://github.com/dequelabs/axe-core (Erişim: 26.11.2026).",
]

AI_STATEMENT = ("Uygulamanın kodu, testleri, belgeleri ve bu rapor taslağı Anthropic Claude (Claude Code) yapay zekâ "
                "aracının desteğiyle hazırlanmıştır. Kullanılan açık kaynak kütüphaneler ve veri seti kaynakçada ve "
                "docs/AI_ASSISTANCE.md dosyasında belirtilmiştir. Öğrencinin kendi katkısı: "
                "[[öğrenci tarafından doldurulacak — yalnızca gerçekten yapılan çalışmalar]].")


def short_report(f: dict) -> Report:
    r = Report("DÖNEM PROJESİ NİHAİ RAPORU", "DÖNEM PROJESİ NİHAİ RAPORU (TASLAK)")
    m, meta = f["metrics"], f["meta"]
    L = f["layers"]
    r.heading("1- PROJE ADI")
    r.para("**Küçük İşletmeler İçin Stok Yönetim Sistemi** (Inventory Management System for Small Businesses). "
           "Kırtasiye işletmesinin ürün, kategori ve stok hareketlerini tek merkezden yöneten; HTML5, CSS, "
           "JavaScript, Python/Flask, Jinja2 ve SQLite ile geliştirilmiş web uygulamasıdır. Öneride belirtilen başlık değiştirilmemiştir.")
    r.heading("2- PROBLEM TANIMI")
    r.para("Küçük işletmelerde stokların defter veya dağınık tablolarla izlenmesi güncel miktarların karışmasına, "
           "giriş-çıkışların geç işlenmesine ve kritik seviyedeki ürünlerin geç fark edilmesine yol açar. "
           "**Girdiler:** ürün adı, kodu, kategori, birim fiyat, açılış stoğu, kritik eşik, hareket türü/adedi/tarihi. "
           "**İşlemler:** doğrulama, CRUD, transaction içinde stok güncelleme, eşik kontrolü, hareket geçmişi. "
           "**Çıktılar:** güncel ürün listesi, hareket geçmişi, kritik stok uyarıları ve özet panel.")
    r.heading("3- PROJENİN KONUSU VE KAPSAMI")
    r.para("Uygulama Gösterge Paneli, Ürünler, Kategoriler ve Stok Hareketleri sayfalarından oluşur. Hedef kullanıcı "
           "işletme sahibi veya stok sorumlusudur. Ürün ve kategori ekleme, güncelleme, silme; stok girişi/çıkışı; "
           "Türkçe karakter duyarsız arama; kritik stok uyarıları sunulur. Hareket geçmişi olan ürün veri bütünlüğü "
           "için silinmez, arşivlenir. Kullanıcı girişi, e-ticaret ve ödeme kapsam dışıdır.")
    r.heading("4- AMAÇ VE GERÇEKLEŞTİRİLEN HEDEFLER")
    r.bullets([
        "**CRUD işlemleri:** ürün ve kategori ekleme/güncelleme/silme çalışıyor; otomatik testlerle doğrulandı.",
        "**Doğru miktar güncelleme:** stok değişimi ve hareket kaydı aynı transaction'da; mevcut stok hareketlerden "
        f"yeniden hesaplanarak doğrulanıyor (örnek veride {'tüm ürünler tutarlı' if f['reconcile_ok'] else 'TUTARSIZLIK VAR'}).",
        "**Kritik stok uyarısı:** JSON API (/api/kritik-stok) ve sayfa yenilenmeden DOM güncellemesi.",
        "**Mobilde kullanılabilirlik:** 6 ekran boyutunda (1920–390 px) yatay taşma olmadığı test edildi.",
    ])
    r.heading("5- ÖNEMİ VE SAĞLADIĞI KATKILAR")
    r.para("Proje Yönetim Bilişim Sistemleri açısından veri toplamayı, iş sürecinin dijitalleştirilmesini ve karar "
           "desteğini birleştirir: toplam stok değeri, kategori bazında değer, son 30 günlük giriş-çıkış grafiği ve "
           "kritik ürün listesi tedarik kararlarını destekler. İlişkisel kısıtlar ve transaction'lar insan kaynaklı "
           "hataları (negatif stok, tekrarlı ürün kodu, kayıp hareket) veritabanı düzeyinde engeller.")
    r.heading("6- KULLANILAN YÖNTEMLER VE UYGULAMANIN GELİŞTİRİLMESİ")
    r.para("**6.1. Web teknolojileri:** HTML5 semantik öğeler ve etiketli formlar; CSS custom properties, Flexbox, "
           "Grid ve media query ile koyu temalı duyarlı arayüz; JavaScript ile fetch, DOM güncelleme, istemci tarafı "
           "doğrulama, silme onayı (dialog) ve gecikmeli (debounce) arama. Flask blueprint'leri GET/POST isteklerini, "
           "Jinja2 ise ortak şablon kalıtımını (base.html) sağlar.")
    r.para(f"**6.2. Veri ve veritabanı:** Ürün adları Tableau \"Sample - Superstore\" veri setinin Office Supplies "
           f"kategorisinden ({n(meta['office_supplies_satir'])} satır, {n(meta['office_supplies_benzersiz_urun'])} ürün) "
           f"seçilen {meta['secilen_urun']} ürünle Türkçeleştirilerek türetilmiştir. **TL fiyatlar, stoklar, kritik "
           "eşikler ve hareketler sentetiktir** (sabit tohumlu, tekrar üretilebilir). Veritabanı üç tablodan oluşur: "
           "kategoriler (1) — (N) urunler (1) — (N) stok_hareketleri. PK/FK, UNIQUE, NOT NULL ve CHECK kısıtları, "
           "değiştirilemez hareket defteri (trigger), kuruş cinsinden fiyat ve BEGIN IMMEDIATE transaction kullanılır.")
    r.para("**6.3. Temel algoritmalar:** Stok çıkışı koşullu UPDATE ile yapılır (stok ≥ miktar değilse hiçbir satır "
           "değişmez). Kritik stok: aktif ürün ve stok ≤ kritik eşik (tükenenler dahil). Arama: Türkçe büyük/küçük harf "
           "ve aksan katlama (kâğıt = kagit), çok kelimeli VE mantığı, alan ağırlıklı skorla sıralama.")
    r.heading("7- TEST SONUÇLARI")
    r.table(["Test katmanı", "Kapsam", "Test", "Sonuç"], [
        ["Unit", "Doğrulama, arama, biçimlendirme, kodlama, sunucu", L["unit"], "PASS" if not f["failed"] else "FAIL"],
        ["Integration", "Şema kısıtları, servisler, route, JSON API, senaryolar", L["integration"], "PASS" if not f["failed"] else "FAIL"],
        ["E2E (Chromium)", "Kullanıcı akışları, 6 ekran boyutu, erişilebilirlik", L["e2e"], "PASS" if not f["failed"] else "FAIL"],
        ["**Toplam**", f"Kod kapsamı %{f['coverage']}", f["total"], "PASS" if not f["failed"] else "FAIL"],
    ], [3.0, 8.6, 1.6, 1.8])
    r.para(f"Öneride belirtilen senaryolar: geçerli ürün ekleme-güncelleme ({case_ok(f, 'test_create_product_success')}), "
           f"kritik stok uyarısı sınır değerleri ({case_ok(f, 'test_critical_boundaries')}), negatif fiyat/adet ve stoğu "
           f"aşan çıkışın reddi ({case_ok(f, 'test_movement_form_insufficient_stock')}). 20 eş zamanlı çıkışta stok eksiye "
           f"düşmedi ({case_ok(f, 'test_concurrent_stock_outs_never_oversell')}). Geliştirme ve son denetimde bulunan "
           "gerçek hatalar (ör. aynı formun çift gönderiminde iki hareket kaydı, geri tarihli hareketin stok geçmişini "
           "bozması) önce test ile yeniden üretilip düzeltilmiştir.")
    r.heading("8- GENEL DEĞERLENDİRME")
    r.para("Öneride taahhüt edilen sayfalar, üç ilişkili tablo, parametreli SQL ile CRUD, negatif değer ve aşırı çıkış "
           "engeli ile JSON API + DOM güncellemesi gerçekleştirilmiştir. Sınırlılıklar: tek kullanıcılı yerel kullanım "
           "(kullanıcı girişi yok), örnek verinin sentetik olması, aramanın Türkçe ekleri sınırlı çözmesi. "
           "Geliştirme önerileri: kullanıcı rolleri, tedarikçi kaydı, CSV dışa aktarma.")
    r.heading("9- KAYNAKÇA")
    for ref in REFERENCES[:6]:
        r.para(ref, size=9, align="left", after=0)
    r.para(AI_STATEMENT, size=9, align="justify", after=0)
    return r


def detailed_report(f: dict) -> Report:
    from app.formatting import money as fmt_money  # noqa: F401
    shots = ROOT / "docs/screenshots"
    diagrams = ROOT / "docs/diagrams/rendered"
    m, meta, L = f["metrics"], f["meta"], f["layers"]
    r = Report("DÖNEM PROJESİ AYRINTILI TEKNİK RAPORU", "AYRINTILI TEKNİK RAPOR VE EKLER (TASLAK)")
    r.keep_full_resolution()
    r.toc()
    r.page_break()

    r.heading("1. Proje Tanımı, Problem ve İşletme Senaryosu")
    r.para("Küçük bir kırtasiye işletmesi yüzlerce kalem ürünü (kalem, defter, klasör, zarf…) satmaktadır. Stokların "
           "defterle izlenmesi; hangi ürünün tükenmek üzere olduğunun geç fark edilmesine, sayım farklarına ve "
           "tedarik kararlarının sezgiyle verilmesine neden olur. Sistem, ürün ve kategori ana verisini, her stok "
           "girişini/çıkışını değiştirilemez bir hareket defterinde tutar ve özet panel ile karar desteği sağlar.")
    r.para("**Amaç:** CRUD işlemlerinin doğru çalışması, stok hareketlerinin miktarları doğru güncellemesi, kritik stok "
           "uyarılarının zamanında görünmesi ve verinin tutarlı korunması (öneri §4).")
    r.para("**YBS açısından:** uygulama işlem işleme sistemi (TPS) ile basit bir karar destek panosunu birleştirir. "
           "İlişkisel model veri tekrarını önler; kısıtlar veri kalitesini güvenceye alır; stok değeri, kategori "
           "dağılımı ve giriş/çıkış eğilimi yöneticinin tedarik ve sermaye kararlarını destekler.")

    r.heading("2. Gereksinimler")
    r.heading("2.1. Fonksiyonel gereksinimler", 2)
    r.table(["ID", "Gereksinim (kaynak: Web proje önerisi)", "Durum"], [
        ["AK-02", "Gösterge Paneli, Ürünler, Kategoriler, Stok Hareketleri sayfaları (§3)", case_ok(f, "test_navigation_links")],
        ["AK-03", "Ürün/kategori ekleme, güncelleme, uygun kayıtları silme (§3)", case_ok(f, "test_delete_and_archive_flow")],
        ["AK-04", "Stok giriş-çıkış hareketleri (§3)", case_ok(f, "test_stock_in_and_out_update_quantity_and_ledger")],
        ["AK-07", "JS ile DOM etkileşimi, form doğrulama, silme onayı (§6.2)", case_ok(f, "test_client_side_validation_messages")],
        ["AK-12", "Negatif fiyat/adet ve stoğu aşan çıkış engeli (§6.3)", case_ok(f, "test_invalid_quantities_leave_no_trace")],
        ["AK-13", "Kritik stok için JSON API ve DOM güncellemesi (Teknik Özet)", case_ok(f, "test_quick_movement_updates_dashboard_via_api")],
        ["AK-16", "Çıktılar: ürün listesi, hareket geçmişi, uyarılar, özet panel", case_ok(f, "test_dashboard_shows_live_metrics")],
    ], [1.6, 11.6, 2.0])
    r.heading("2.2. Fonksiyonel olmayan gereksinimler", 2)
    r.bullets([
        "Veri bütünlüğü: FK her bağlantıda açık; CHECK/UNIQUE; stok ve hareket tek transaction'da.",
        "Güvenlik: CSRF token, Jinja otomatik kaçışlama (XSS), parametreli SQL, CSP başlığı, yalnızca 127.0.0.1.",
        "Yerelleştirme: arayüz Türkçe; UTF-8; 1.234,50 ₺ ve GG.AA.YYYY biçimleri; mojibake denetimi.",
        "Erişilebilirlik ve duyarlılık: WCAG AA kontrast, klavye erişimi, azaltılmış hareket; 390 px'e kadar taşmasız.",
        "Taşınabilirlik: Windows'ta KURULUM.bat / BASLAT.bat / TEST_ET.bat; internet bağlantısı olmadan çalışma.",
    ])

    r.heading("3. Kullanılan Teknolojiler ve Sistem Mimarisi")
    r.table(["Katman", "Teknoloji", "Kullanım"], [
        ["Sunum", "HTML5, CSS3, Jinja2", "Semantik şablonlar, base.html kalıtımı, makrolar; Grid/Flexbox/media query"],
        ["İstemci davranışı", "Vanilla JavaScript (ES modülleri)", "fetch + JSON, DOM güncelleme, debounce arama, dialog, doğrulama"],
        ["Uygulama", "Python 3.13, Flask 3.1, Waitress", "Blueprint route'lar, servis katmanı, doğrulayıcılar"],
        ["Veri", "SQLite 3, sqlite3 modülü", "Üç ilişkili tablo, görünüm, trigger, parametreli SQL"],
        ["Test", "Pytest, Playwright, axe-core", "Unit, integration, uçtan uca, erişilebilirlik"],
    ], [2.6, 4.6, 8.0])
    r.orientation(landscape=True)
    r.image(diagrams / "architecture.png", 25.5, "Şekil 1. Sistem mimarisi: istemci, Flask katmanları ve SQLite (kaynak: docs/diagrams/architecture.mmd)")
    r.orientation(landscape=False)

    r.heading("4. Veri Kaynağı, Seçim ve Dönüştürme")
    r.para(f"Kaynak: Tableau \"Sample - Superstore\" (Tableau Public örnek veri sayfası, erişim 26.11.2026; dosya SHA-256 "
           f"{meta['kaynak_sha256'][:16]}…). Orders sayfası {n(meta['kaynak_satir_sayisi'])} satır içerir. Office Supplies "
           f"kategorisi {n(meta['office_supplies_satir'])} satır ve {n(meta['office_supplies_benzersiz_urun'])} benzersiz ürün "
           f"kimliğidir; bunlardan kırtasiye dükkânına uygun, adı ürünü tanımlayan {meta['secilen_urun']} ürün seçilmiştir. "
           f"Kaynakta {meta['birden_fazla_ada_bagli_urun_id']} ürün kimliğinin birden fazla ada bağlı olduğu bulunmuş; "
           "seçim (kimlik, ad) çiftiyle yapılmıştır. Açık bir yeniden dağıtım lisansı bulunamadığından ham dosya teslim "
           "paketine eklenmemiştir.")
    r.table(["Alan", "Kaynak mı?", "Kural"], [
        ["Ürün kimliği, kaynak adı, alt kategori", "Kaynak", "Superstore'dan; izlenebilirlik için seed dosyasında tutulur"],
        ["Türkçe ürün adı, kategori eşleştirmesi", "Türetilmiş", "Elle çeviri (yapay zekâ), 8 alt kategori → 6 kategori"],
        ["Ürün kodu", "Türetilmiş", "Alt kategori kodu + kimliğin son 5 hanesi (OFF-AR-10003514 → AR-03514)"],
        ["Birim fiyat (₺)", "**Sentetik**", "Ürün türüne göre TL aralığından, tohum 20261126; Superstore satış tutarı kullanılmadı"],
        ["Açılış stoğu, kritik eşik", "**Sentetik**", "Kaynaktaki toplam satış adedinden ölçeklenen günlük talebe göre"],
        ["Stok hareketleri", "**Sentetik**", f"60 günlük simülasyon, {meta['uretilen_hareket']} hareket + açılışlar"],
    ], [5.2, 2.4, 7.6])

    r.heading("5. İlişkisel Veritabanı Tasarımı")
    r.para("Model üçüncü normal forma uygundur: kategori adı ürün satırında, ürün adı hareket satırında tekrarlanmaz; stok "
           "değeri ve stok durumu saklanmaz, v_urun_durum görünümünde hesaplanır. urunler.stok_miktari bilinçli bir "
           "tekrar (performans) olup hareketlerle tutarlılığı transaction, CHECK ve mutabakat sorgusu ile korunur.")
    r.orientation(landscape=True)
    r.image(diagrams / "ERD.png", 25.5, "Şekil 2. Varlık-ilişki diyagramı (kardinalite: kategori 1—N ürün 1—N hareket)")
    r.table(["İş kuralı", "Uygulama (Python)", "Veritabanı"], [
        ["Negatif fiyat/stok yok", "parse_price, parse_int", "CHECK (… >= 0)"],
        ["Çıkış stoğu aşamaz", "Koşullu UPDATE, InsufficientStockError", "CHECK (stok_miktari >= 0)"],
        ["Ürün kodu benzersiz", "Ön kontrol + anlaşılır mesaj", "UNIQUE + biçim CHECK"],
        ["Geçersiz kategori yok", "_check_category", "FOREIGN KEY … RESTRICT"],
        ["Hareket aritmetiği", "insert_movement", "CHECK (sonraki = önceki ± miktar)"],
        ["Hareket defteri değişmez", "Arayüzde düzenleme yok", "BEFORE UPDATE/DELETE trigger"],
        ["Geçmişi olan ürün silinmez", "Arşivleme (aktif = 0)", "ON DELETE RESTRICT"],
    ], [4.4, 5.4, 5.4])

    r.orientation(landscape=False)
    r.heading("6. UML Diyagramları")
    r.para("Diyagramlar koddaki gerçek modül, fonksiyon ve sınıf adlarıyla çizilmiştir; düzenlenebilir Mermaid "
           "kaynakları docs/diagrams/ altındadır. Tüm diyagramlar ayrıca Raporlar/Diyagramlar/Teknik_Diyagramlar.pdf "
           "dosyasında tam sayfa olarak yer alır.")
    r.image(diagrams / "use_case.png", 11.5, "Şekil 3. Kullanım durumu diyagramı")
    r.image(diagrams / "UML_siniflar.png", 13.0, "Şekil 4. Sınıf diyagramı: koddaki gerçek sınıflar (hata hiyerarşisi ve Page)")
    r.page_break()
    r.image(diagrams / "activity_stok_hareketi.png", 7.6, "Şekil 5. Stok giriş/çıkış etkinlik (activity) diyagramı")
    r.page_break()
    r.image(diagrams / "sequence_stok_cikisi_1_istek.png", 16.5,
            "Şekil 6a. Stok çıkışı sıralama (sequence) diyagramı — Bölüm 1: istek ve doğrulama")
    r.page_break()
    r.image(diagrams / "sequence_stok_cikisi_2_transaction.png", 14.0,
            "Şekil 6b. Stok çıkışı sıralama (sequence) diyagramı — Bölüm 2: transaction ve veritabanı")
    r.orientation(landscape=True)
    r.image(diagrams / "UML_moduller.png", 25.0, "Şekil 7. Modül bağımlılıkları (kenarlar gerçek import satırlarından türetilmiştir)")
    r.orientation(landscape=False)

    r.heading("7. Uygulamanın Çalışma Mantığı")
    r.heading("7.1. Backend", 2)
    r.para("İstek önce CSRF denetiminden geçer; route parametreleri okur, validators/forms.py ham metni tipli değere "
           "çevirir (12,50 → 1250 kuruş), servis katmanı iş kuralını ve SQL'i yürütür. Hata durumunda alan bazlı Türkçe "
           "mesajla 422, kayıt bulunamazsa 404, çakışmada (yetersiz stok, bağlı kayıt) 409 döner. Başarılı form "
           "gönderiminden sonra yönlendirme (Post/Redirect/Get) ile çift kayıt riski azaltılır; stok hareketi formu "
           "ayrıca tek kullanımlık form token'ı taşır.")
    r.heading("7.2. Frontend ve JSON API", 2)
    r.table(["Uç nokta", "Kullanan JavaScript", "Etki"], [
        ["GET /api/kritik-stok", "app.js, dashboard.js", "Kenar çubuğu uyarısı ve kritik liste sayfa yenilenmeden güncellenir"],
        ["GET /api/panel", "dashboard.js", "Hızlı hareketten sonra metrikler ve grafik yeniden çizilir"],
        ["GET /api/arama?q=", "app.js (Ctrl+K)", "Ürün, kategori ve hareket sonuçları açılır panelde"],
        ["POST /api/stok-hareketleri", "app.js (hızlı hareket)", "Diyalogdan giriş/çıkış; 201/409/422 yanıtları"],
    ], [4.2, 3.8, 7.2])
    r.heading("7.3. Kritik stok ve arama algoritmaları", 2)
    r.para("**Kritik stok:** aktif ve stok ≤ eşik olan ürün kritik, stok = 0 olan tükenmiştir; tükenenler kritik sayıma "
           "dahildir. Panel, kenar çubuğu, kategori sayımı, durum filtresi, API ve arama aynı tanımı kullanır; liste en "
           "acil ürünü (tükenen, sonra stok/eşik oranı en düşük) önce gösterir.")
    r.para("**Arama:** sorgu Türkçe kurallarla küçük harfe çevrilir (I→ı, İ→i), aksanlar katlanır (ğ→g, ş→s, â→a), kelimelere "
           "bölünür. Her kelime kaydın en az bir alanında geçmelidir. Eşleşme kalitesi (tam kelime 3, kelime başı 2, kelime "
           "içi 1) alan ağırlığıyla (ad/kod 3, kategori 1,5, durum 1,2) çarpılıp toplanır. Ünsüz yumuşaması (kâğıt → kâğıdı) "
           "desteklenir; sayılar yalnızca tam/önek eşleşir; hiç sonuç yoksa yaklaşık eşleşme denenir.")
    r.heading("7.4. Stok giriş ve çıkış işlemi", 2)
    r.para("BEGIN IMMEDIATE ile yazma kilidi alınır; ürünün aktifliği ve son hareket tarihi kontrol edilir; çıkışta "
           "UPDATE … WHERE stok_miktari >= ? çalıştırılır ve etkilenen satır yoksa işlem geri alınır; ardından önceki/"
           "sonraki stokla hareket satırı eklenir ve COMMIT yapılır. 20 eş zamanlı bağlantı ile yapılan testte stoğu 10 "
           f"olan üründen tam 10 çıkış kabul edilmiştir ({case_ok(f, 'test_concurrent_stock_outs_never_oversell')}).")

    r.heading("8. Kullanıcı Arayüzü ve Ekran Görüntüleri")
    r.para("Koyu lacivert katmanlı yüzeyler, tek kontrollü sarı vurgu ve yalnızca durum bildiren anlamlı renkler "
           "(yeşil yeterli, amber kritik, kırmızı tükendi) kullanılmıştır. Tüm renk çiftleri WCAG AA (≥ 4,5:1) kontrastı "
           "sağlar. Görüntüler örnek (sentetik) veriyle çalışan sistemden otomatik alınmıştır.")
    for name, cap in (("1440x900-panel.jpg", "Şekil 8. Gösterge paneli (1440×900)"),
                      ("1440x900-urunler.jpg", "Şekil 9. Ürünler listesi"),
                      ("1440x900-hareket-formu.jpg", "Şekil 10. Stok çıkışı formu ve stok önizlemesi")):
        r.image(shots / name, 15.0, cap)
    r.image(shots / "390x844-urunler.jpg", 5.0, "Şekil 11. Mobil görünüm (390×844): tablolar etiketli kartlara dönüşür")

    r.heading("9. Güvenlik ve Veri Doğrulama")
    r.bullets([
        "Sunucu tarafı doğrulama her alanda zorunludur; JavaScript yalnızca kullanıcı deneyimi içindir (JS kaldırılarak test edildi).",
        "SQL injection: tüm sorgular ? parametreli; sıralama sütunları beyaz listeden.",
        "XSS: Jinja otomatik kaçışlama; JavaScript kullanıcı verisini yalnızca textContent ile yazar.",
        "CSRF: oturum token'ı form alanı veya X-CSRF-Token başlığında zorunlu; eksikse 400.",
        "Teslim sunucusu Waitress, debug kapalı, yalnızca 127.0.0.1; güvenlik başlıkları (CSP, nosniff, X-Frame-Options).",
    ])

    r.heading("10. Test Metodolojisi ve Gerçek Sonuçlar")
    r.para(f"Testler her çalıştırmada geçici bir veritabanı kullanır. Toplam {f['total']} otomatik test çalıştırılmış, "
           f"{f['total'] - f['failed']} test geçmiştir; uygulama kodu kapsamı %{f['coverage']} ({f['statements']} ifade, dal kapsamı dahil). "
           f"Katmanlar: unit {L['unit']}, integration {L['integration']}, uçtan uca (Chromium) {L['e2e']}.")
    tests = [
        ("T01", "Geçerli ürün ekleme", "KLM-100, 12,50 ₺, açılış 30", "Kayıt + açılış hareketi", "test_create_product_success"),
        ("T02", "Negatif fiyat", "-5", "422, alan hatası, kayıt yok", "test_create_product_validation_errors"),
        ("T03", "Tekrarlı kod (harf farkıyla)", "klm-100 (KLM-100 var)", "422, kod hatası", "test_duplicate_code_shows_field_error"),
        ("T04", "Stoğu aşan çıkış", "Stok 2, çıkış 3", "Reddedilir, stok 2", "test_movement_form_insufficient_stock"),
        ("T05", "Geçersiz miktarlar", "0, -1, 2,5, abc", "422, iz bırakmaz", "test_invalid_quantities_leave_no_trace"),
        ("T06", "Kritik eşik sınırları", "6/5, 5/5, 4/5, 0/5, 0/0", "Yeterli/Kritik/Tükendi", "test_critical_boundaries"),
        ("T07", "Eş zamanlı çıkış", "20 bağlantı, stok 10", "10 başarılı, 10 red", "test_concurrent_stock_outs_never_oversell"),
        ("T08", "Rollback", "Hareket kaydı hatası", "Stok değişmez", "test_unexpected_db_error_rolls_back"),
        ("T09", "Çift form gönderimi", "Aynı form iki kez", "Tek hareket", "test_duplicate_form_submission_records_once"),
        ("T10", "Geri tarihli hareket", "Son hareketten 3 gün önce", "409, kayıt yok", "test_backdated_movement_before_last_movement_rejected"),
        ("T11", "Ürünü olan kategori silme", "1 ürünlü kategori", "Reddedilir", "test_category_with_products_delete_refused"),
        ("T12", "Türkçe arama", "kâğıt / KAGIT / kagit", "Aynı sonuçlar", "test_turkish_search_variants_return_same_products"),
        ("T13", "Senaryo B: kritik geçişleri", "Eşik 5, açılış 20, −15, −5, +10", "Yeterli→Kritik→Tükendi→Yeterli", "test_scenario_b_critical_transitions"),
        ("T14", "Kalıcılık ve yeniden kurulum", "Yeni oturum + seed tekrar", "Veri aynı kalır", "test_scenario_e_persistence_across_restart_and_reinstall"),
        ("T15", "Hızlı hareket (JSON API)", "Kritik üründe +40", "201, liste ve sayaç güncellenir", "test_quick_movement_updates_dashboard_via_api"),
        ("T16", "Duyarlı tasarım", "6 ekran boyutu × 6 sayfa", "Taşma yok", "test_responsive_layout"),
        ("T17", "Erişilebilirlik (axe)", "6 sayfa", "Ciddi ihlal yok", "test_accessibility_axe"),
        ("T18", "XSS", "<script> ürün adı", "Kaçışlanır", "test_xss_is_escaped"),
    ]
    rows = []
    for tid, scen, inp, exp, key in tests:
        status = case_ok(f, key)
        rows.append([tid, scen, inp, exp, "Beklendiği gibi" if status == "PASS" else "Bkz. test çıktısı", status])
    r.table(["ID", "Senaryo", "Girdi", "Beklenen", "Gerçekleşen", "Durum"], rows, [1.0, 3.4, 3.6, 3.4, 2.4, 1.4], size=8.5)

    r.heading("11. Karşılaşılan Gerçek Hatalar ve Çözümleri")
    r.table(["Hata", "Neden", "Çözüm"], [
        ["Örnek veri yüklemesi yetersiz stok hatasıyla durdu", "Aynı gün hareketleri alfabetik sıralanınca çıkış girişten önce geldi", "Güne göre kararlı sıralama + yükleme öncesi bellek içi doğrulama"],
        ["Kaynakta yanlış ürün eşleşmesi", "Aynı ürün kimliği iki farklı ada bağlı", "Seçim (kimlik, ad) çiftiyle"],
        ["\"kagit\" araması \"Kâğıdı\"nı bulmuyordu", "Türkçe ünsüz yumuşaması (t→d)", "Yumuşamalı önek eşleşmesi"],
        ["Kaydırılabilir tablo klavyeyle erişilemiyordu (axe)", "Odaklanamayan kaydırma alanı", "role=region, tabindex=0"],
        ["TEST_ET.bat çalışmadı", "Parantezli blokta \"(…)\" içeren echo", "Etiketlerle dallanma"],
        ["Çift gönderimde iki hareket", "Aynı form iki kez işlendi", "Tek kullanımlık form token + düğme kilidi"],
        ["Geri tarihli hareket geçmişi bozuyordu", "Anlık stok kayıt sırasına göre tutuluyordu", "Son hareketten eski tarih reddedilir"],
        ["\"kritik\" araması 8 yerine 7 ürün", "Tükenen ürün aramada kritik sayılmıyordu", "Tek kritik tanımı, eşitlik testi"],
    ], [5.0, 5.2, 5.0], size=8.5)

    r.heading("12. Kurulum ve Çalıştırma")
    r.bullets([
        "Ön koşul: Windows, Python 3.10 veya üstü; ilk kurulumda internet (bağımlılıklar için).",
        "KURULUM.bat: sanal ortam, bağımlılıklar, veritabanı ve (yalnızca boşsa) örnek veri. Tekrar çalıştırmak veriyi silmez.",
        "BASLAT.bat: http://127.0.0.1:5050 adresinde başlatır, tarayıcıyı açar; port doluysa sıradakini seçer.",
        "TEST_ET.bat: kodlama denetimi ve tüm testler (--hizli: tarayıcı testleri hariç).",
    ])

    r.heading("13. Sınırlılıklar ve Gelecek Çalışmalar")
    r.bullets([
        "Tek kullanıcılı yerel uygulama; kullanıcı girişi ve rol yönetimi yok.",
        "Örnek fiyat, stok ve hareketler sentetik; ürün adlarının çevirisi gözden geçirilmeli.",
        "Arama Türkçe ekleri sınırlı çözer (\"defterler\" sorgusu \"Defter\"i bulmaz).",
        "Ürünün son hareketinden eski tarihli kayıt girilemez; düzeltme ters hareketle yapılır.",
        "Öneriler: tedarikçi ve sipariş kaydı, CSV/Excel dışa aktarma, kullanıcı rolleri, otomatik yedekleme.",
    ])

    r.heading("14. Genel Değerlendirme")
    r.para("Önerideki tüm teknik taahhütler gerçekleştirilmiş ve otomatik testlerle doğrulanmıştır (bkz. Ek: gereksinim "
           "izlenebilirliği, docs/ACADEMIC_COMPLIANCE.md). Web dersine ait resmî nihai rapor şablonu, rubrik ve şartlı "
           "kabul ayrıntıları proje belgelerinde bulunmadığından akademik uyum bu belgeler üzerinden doğrulanamamıştır.")

    r.heading("15. Kaynakça")
    for ref in REFERENCES:
        r.para(ref, size=9, align="left", after=1)

    r.heading("16. Yapay Zekâ ve Teknik Destek Beyanı")
    r.para(AI_STATEMENT)
    r.para("**Grup üyeleri ve katkıları** (bireysel projede yalnızca ilk satır doldurulur; yalnızca gerçekten "
           "yapılan çalışmalar yazılmalıdır):")
    r.table(["Ad Soyad", "Gerçekleştirdiği görevler", "Katkı oranı (%)"],
            [["[[doldurulacak]]", "[[doldurulacak]]", "[[ ]]"],
             ["[[varsa doldurulacak]]", "[[varsa doldurulacak]]", "[[ ]]"],
             ["**TOPLAM**", "", "100"]], [4.5, 8.7, 2.5])
    return r


def main(out_dir: Path) -> int:
    facts = load_facts()
    short = out_dir / "Web_Proje_Nihai_Rapor_Kisa.docx"
    detailed = out_dir / "Web_Proje_Detayli_Teknik_Rapor.docx"
    short_report(facts).save(short)
    detailed_report(facts).save(detailed)
    print(f"Testler: {facts['total']} ({dict(facts['layers'])}), başarısız {facts['failed']}, kapsam %{facts['coverage']}")
    print(short)
    print(detailed)
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist" / "Raporlar"))
