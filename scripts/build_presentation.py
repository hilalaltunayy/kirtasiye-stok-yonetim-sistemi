"""Akademik proje sunumu (Web_Proje_Sunumu.pptx), 16:9, düzenlenebilir.

- Metinler düzenlenebilir metin kutularıdır; ERD, mimari ve kritik stok akışı PowerPoint
  şekilleriyle çizilir (görüntü değil). Ekran görüntüleri gerçek uygulamadandır
  (scripts/capture_presentation_shots.py).
- Sayılar elle yazılmaz: test sayıları/kapsam docs/audit/junit.xml + coverage.json,
  veri sayıları data/seed/seed_meta.json ve CSV dosyalarından okunur.
- Her slaytta konuşmacı notu vardır. Öğrencinin dolduracağı alanlar [köşeli parantez] ve sarı.

Kullanım: python scripts/build_presentation.py [çıktı.pptx]
PDF: scripts/pptx_to_pdf.ps1 (Microsoft PowerPoint gerekir)
"""
from __future__ import annotations

import csv
import io
import sys
import zipfile
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
SHOTS = ROOT / "docs" / "screenshots" / "sunum"

# Web uygulamasının renk token'ları (app/static/css/tokens.css)
BG = RGBColor(0x08, 0x10, 0x1F)
SURFACE = RGBColor(0x0E, 0x19, 0x30)
SURFACE2 = RGBColor(0x13, 0x22, 0x3F)
LINE = RGBColor(0x2A, 0x3B, 0x5E)
TEXT = RGBColor(0xE9, 0xEE, 0xF8)
MUTED = RGBColor(0xA8, 0xB5, 0xCC)
ACCENT = RGBColor(0xF5, 0xC8, 0x4C)
CYAN = RGBColor(0x4C, 0xC3, 0xFF)
GREEN = RGBColor(0x3F, 0xD0, 0x8F)
AMBER = RGBColor(0xF5, 0xA5, 0x24)
RED = RGBColor(0xFF, 0x7A, 0x7A)
FONT = "Segoe UI"
FONT_SEMI = "Segoe UI Semibold"
W, H = Inches(13.333), Inches(7.5)


class Deck:
    def __init__(self, total: int):
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = W, H
        self.total = total
        self.count = 0

    # ----------------------------------------------------------- temel öğeler
    def slide(self, kicker: str | None = None, title: str | None = None, notes: str = ""):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        fill = s.background.fill
        fill.solid()
        fill.fore_color.rgb = BG
        self.count += 1
        if kicker:
            self.text(s, 0.6, 0.38, 9, 0.4, kicker.upper(), 14, ACCENT, bold=True, spacing=2)
        if title:
            self.text(s, 0.6, 0.72, 12.1, 0.9, title, 34, TEXT, font=FONT_SEMI)
        if self.count > 1:
            self.text(s, 0.6, 7.0, 8, 0.3, "Küçük İşletmeler İçin Stok Yönetim Sistemi · Web Programlama",
                      12, MUTED)
            self.text(s, 11.7, 7.0, 1.0, 0.3, f"{self.count} / {self.total}", 12, MUTED, align="right")
        if notes:
            s.notes_slide.notes_text_frame.text = notes.strip()
        return s

    def text(self, slide, x, y, w, h, content, size=20, color=TEXT, bold=False, align="left",
             anchor="top", font=FONT, spacing=0, line=1.1):
        box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Emu(0)
        tf.vertical_anchor = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE,
                              "bottom": MSO_ANCHOR.BOTTOM}[anchor]
        paragraphs = content if isinstance(content, list) else [content]
        for i, para in enumerate(paragraphs):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}[align]
            p.line_spacing = line
            runs = para if isinstance(para, list) else [(para, {})] if isinstance(para, str) else [para]
            for run_text, opts in runs:
                r = p.add_run()
                r.text = run_text
                f = r.font
                f.name = opts.get("font", font)
                f.size = Pt(opts.get("size", size))
                f.bold = opts.get("bold", bold)
                f.color.rgb = opts.get("color", color)
                if spacing:
                    rPr = r._r.get_or_add_rPr()
                    rPr.set("spc", str(spacing * 100))
            if isinstance(para, list) or isinstance(para, tuple):
                pass
        return box

    def bullets(self, slide, x, y, w, h, items, size=20, color=TEXT, gap=10, marker="—"):
        paras = [[(f"{marker}  ", {"color": ACCENT, "bold": True}), (item, {})] if isinstance(item, str)
                 else [(f"{marker}  ", {"color": ACCENT, "bold": True})] + item for item in items]
        box = self.text(slide, x, y, w, h, paras, size, color)
        for p in box.text_frame.paragraphs:
            p.space_after = Pt(gap)
        return box

    def rect(self, slide, x, y, w, h, fill=SURFACE, line=LINE, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08):
        shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
        if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
            shp.adjustments[0] = radius
        if fill is None:
            shp.fill.background()
        else:
            shp.fill.solid()
            shp.fill.fore_color.rgb = fill
        if line is None:
            shp.line.fill.background()
        else:
            shp.line.color.rgb = line
            shp.line.width = Pt(1.25)
        shp.shadow.inherit = False
        shp.text_frame.margin_left = shp.text_frame.margin_right = Inches(0.12)
        return shp

    def label(self, shp, content, size=18, color=TEXT, bold=False, align="center"):
        tf = shp.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        lines = content if isinstance(content, list) else [content]
        for i, line_text in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER}[align]
            r = p.add_run()
            r.text = line_text
            r.font.name, r.font.size, r.font.color.rgb = FONT, Pt(size), color
            r.font.bold = bold if i == 0 else False
        return shp

    def arrow(self, slide, x1, y1, x2, y2, color=MUTED, width=2.0):
        c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
        c.line.color.rgb = color
        c.line.width = Pt(width)
        ln = c.line._get_or_add_ln()
        from pptx.oxml.ns import qn
        tail = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
        ln.append(tail)
        return c

    def picture(self, slide, path: Path, x, y, w=None, h=None, border=True):
        pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y),
                                       width=Inches(w) if w else None, height=Inches(h) if h else None)
        if border:
            pic.line.color.rgb = LINE
            pic.line.width = Pt(1)
        return pic

    def stat(self, slide, x, y, w, value, caption, color=ACCENT, size=48):
        self.text(slide, x, y, w, 0.85, value, size, color, bold=True, font=FONT_SEMI)
        self.text(slide, x, y + 0.85, w, 0.5, caption, 16, MUTED)

    def save(self, path: Path):
        cp = self.prs.core_properties
        cp.author, cp.last_modified_by = "[Öğrenci adı]", ""
        cp.title = "Küçük İşletmeler İçin Stok Yönetim Sistemi — Proje Sunumu"
        cp.comments = "Taslak — yapay zekâ destekli hazırlandı; öğrenci tarafından gözden geçirilmelidir."
        path.parent.mkdir(parents=True, exist_ok=True)
        self.prs.save(str(path))


# --------------------------------------------------------------------------- veriler
def facts() -> dict:
    from scripts.build_reports import load_facts
    f = load_facts()
    counts = {}
    for name in ("hareketler", "kategoriler", "urun_secimi", "urunler"):
        with (ROOT / "data/seed" / f"{name}.csv").open(encoding="utf-8", newline="") as fh:
            rows = list(csv.reader(fh))
        counts[name] = (len(rows) - 1, len(rows[0]))
    f["csv"] = counts
    return f


def logo_png() -> bytes | None:
    """Üniversite logosu: teslim edilmiş Web önerisinin kurumsal kapağından (yalnızca geliştirici makinesinde)."""
    found = sorted((ROOT / "Dosyalar").rglob("Web_Proje_Onerisi.docx"))
    if not found:
        return None
    with zipfile.ZipFile(found[0]) as z:
        return z.read("word/media/image1.png")


def crop(path: Path) -> Path:
    """Ekran görüntüsünden sol kenar çubuğunu kırpar (içerik daha büyük görünsün); görüntü gerçek kalır."""
    from PIL import Image
    import tempfile
    im = Image.open(path)
    left = round(im.width * 248 / 1440)            # kenar çubuğu 248 CSS px (1440 px genişlikte)
    out = Path(tempfile.gettempdir()) / f"sunum_kirp_{path.name}"
    im.crop((left, 0, im.width, im.height)).save(out)
    return out


def n(value: int) -> str:
    return f"{value:,}".replace(",", ".")


# --------------------------------------------------------------------------- slaytlar
def build(out: Path) -> Path:
    f = facts()
    meta, L = f["meta"], f["layers"]
    d = Deck(total=15)

    # 1 — Kapak
    s = d.slide(notes="""
Mesaj: Projenin adı, dersi ve kim tarafından sunulduğu.
Söylenecek: Proje, küçük bir kırtasiye işletmesinin ürün, kategori ve stok hareketlerini yöneten bir web uygulamasıdır.
Süre: ~20 sn. Not: Kapaktaki köşeli parantezli alanları kendi bilgilerinle doldur.""")
    logo = logo_png()
    if logo:
        plate = d.rect(s, 0.75, 0.75, 1.5, 1.5, fill=RGBColor(0xFF, 0xFF, 0xFF), line=None, radius=0.18)
        s.shapes.add_picture(io.BytesIO(logo), Inches(0.9), Inches(0.9), width=Inches(1.2))
    d.text(s, 2.55, 0.95, 9, 1.2, ["İstanbul Esenyurt Üniversitesi",
                                   [("Yönetim Bilişim Sistemleri · Web Programlama Dersi", {"size": 18, "color": MUTED})]],
           22, TEXT, font=FONT_SEMI)
    d.text(s, 0.75, 2.75, 11.8, 2.2, ["Küçük İşletmeler İçin", "Stok Yönetim Sistemi"], 54, TEXT, font=FONT_SEMI,
           line=1.0)
    d.text(s, 0.75, 4.85, 11, 0.5, "Inventory Management System for Small Businesses · Dönem projesi sunumu", 20, ACCENT)
    s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(0.75), Inches(5.6), Inches(12.6), Inches(5.6)).line.color.rgb = LINE
    d.text(s, 0.75, 5.85, 12, 1.2, [
        [("Öğrenci: ", {"color": MUTED}), ("[Ad Soyad — doldurulacak]", {"color": ACCENT})],
        [("Öğrenci no: ", {"color": MUTED}), ("[doldurulacak]", {"color": ACCENT}),
         ("     Danışman: ", {"color": MUTED}), ("[doldurulacak]", {"color": ACCENT}),
         ("     Tarih: ", {"color": MUTED}), ("[doldurulacak]", {"color": ACCENT})]], 18)

    # 2 — Problem
    s = d.slide("01 · Problem", "Kırtasiyede stok takibi defterde kalınca", notes="""
Mesaj: Küçük işletmede manuel stok takibinin üç somut sonucu var.
Kavramlar: veri tutarlılığı, gecikmeli bilgi, karar desteği eksikliği.
Uygulamayla bağlantı: her sorun bir ekrana karşılık geliyor (stok hareketleri, kritik stok paneli, gösterge paneli).
Süre: ~45 sn. Demo yok.""")
    d.text(s, 0.6, 1.95, 5.0, 3.6, ["Ürün, kategori ve her giriş-çıkış ayrı bir yerde tutulunca",
                                    [("“elimizde kaç tane var?”", {"color": ACCENT, "bold": True})],
                                    "sorusu güvenilir bir cevaptan çıkar."], 26, TEXT, line=1.15)
    problems = [("1", "Güncel miktar belirsizleşir", "Defter ve dağınık tablolarda giriş-çıkış geç işlenir, sayım farkları oluşur."),
                ("2", "Kritik stok geç fark edilir", "Tükenmek üzere olan ürün raf boşalınca anlaşılır; satış kaçar."),
                ("3", "Karar için veri yoktur", "Stok değeri, hangi kategoride sermaye bağlandığı ve hareket eğilimi görülemez.")]
    for i, (num, head, body) in enumerate(problems):
        y = 1.95 + i * 1.6
        d.text(s, 6.3, y, 0.7, 0.8, num, 44, ACCENT, bold=True, font=FONT_SEMI)
        d.text(s, 7.1, y + 0.05, 5.6, 1.5, [[(head, {"bold": True, "size": 22})], [(body, {"color": MUTED, "size": 18})]], 20)

    # 3 — Amaç ve kapsam
    s = d.slide("02 · Amaç ve kapsam", "Ürünü, kategoriyi ve her stok hareketini tek yerde", notes="""
Mesaj: Öneride verilen dört sayfa ve amaçlar uygulamada karşılandı.
Kavramlar: CRUD, istemci–sunucu uygulaması, responsive tasarım.
Uygulamayla bağlantı: sol menüdeki dört sayfa (Gösterge Paneli, Ürünler, Kategoriler, Stok Hareketleri).
Süre: ~40 sn. Kapsam dışı olanları açıkça söyle: kullanıcı girişi, e-ticaret, ödeme.""")
    pages = [("Gösterge Paneli", "Stok değeri, kritik ürünler, 30 günlük giriş-çıkış"),
             ("Ürünler", "Ekle, düzenle, sil/arşivle, ara, sırala"),
             ("Kategoriler", "Ekle, düzenle, sil; kategori başına değer"),
             ("Stok Hareketleri", "Açılış, giriş, çıkış; değiştirilemez geçmiş")]
    for i, (head, body) in enumerate(pages):
        x = 0.6 + i * 3.1
        box = d.rect(s, x, 2.05, 2.9, 2.6, fill=SURFACE)
        d.text(s, x + 0.25, 2.3, 2.45, 0.5, f"0{i + 1}", 18, ACCENT, bold=True)
        d.text(s, x + 0.25, 2.8, 2.45, 1.8, [[(head, {"bold": True, "size": 22})], [(body, {"color": MUTED, "size": 17})]], 20)
    d.bullets(s, 0.6, 5.0, 12.2, 1.8, [
        "Hedefler (öneri §4): doğru CRUD · doğru miktar güncelleme · zamanında kritik stok uyarısı · tutarlı veri · mobilde kullanım",
        [("Kapsam dışı: ", {"bold": True}), ("kullanıcı girişi, e-ticaret, ödeme, çok kullanıcılı bulut kurulum", {"color": MUTED})]], 19)

    # 4 — Senaryo ve veri kaynağı
    s = d.slide("03 · İşletme senaryosu ve veri kaynağı", "Gerçek ürün adları, sentetik işletme verisi", notes=f"""
Mesaj: Ürün adları gerçek bir örnek veri setinden türetildi; stok ve fiyat verisi sentetik.
Kavramlar: veri kaynağı, türetilmiş alan, sentetik veri, tekrar üretilebilirlik (sabit tohum {meta['parametreler']['rng_seed']}).
Uygulamayla bağlantı: Ürünler sayfasındaki 48 ürün bu süreçle oluşturuldu.
Süre: ~60 sn. Vurgula: Superstore'daki satış tutarları TL fiyat olarak KULLANILMADI; fiyatlar sentetiktir.
Lisans: Ham veri setinin yeniden dağıtım lisansı doğrulanamadı; ham dosya teslim paketine eklenmedi.""")
    funnel = [(n(meta["kaynak_satir_sayisi"]), "sipariş satırı (Orders)"),
              (n(meta["office_supplies_satir"]), "Office Supplies satırı"),
              (n(meta["office_supplies_benzersiz_urun"]), "benzersiz ürün kimliği"),
              (str(meta["secilen_urun"]), "seçilen kırtasiye ürünü")]
    for i, (value, cap) in enumerate(funnel):
        y = 1.95 + i * 1.2
        bar = d.rect(s, 0.6, y, 5.8 - i * 0.4, 1.0, fill=SURFACE2 if i < 3 else RGBColor(0x2B, 0x26, 0x10),
                     line=LINE if i < 3 else ACCENT)
        d.text(s, 0.85, y + 0.12, 1.9, 0.8, value, 30, ACCENT if i == 3 else TEXT, bold=True, anchor="middle")
        d.text(s, 2.6, y + 0.3, 3.0, 0.5, cap, 16, MUTED)
    d.text(s, 0.6, 6.6, 6.2, 0.3, "Kaynak: Tableau “Sample - Superstore” (Tableau Public örnek veri, erişim 26.11.2026)", 12, MUTED)
    d.text(s, 7.0, 1.95, 2.8, 0.5, "Kaynaktan", 20, CYAN, bold=True)
    d.bullets(s, 7.0, 2.5, 2.8, 3.5, ["Ürün kimliği ve adı", "Alt kategori → 6 kategori", "Türkçe ad (çeviri)",
                                      "Satış adedi → talep ağırlığı"], 17, gap=6)
    d.text(s, 10.0, 1.95, 2.8, 0.5, "Sentetik", 20, AMBER, bold=True)
    d.bullets(s, 10.0, 2.5, 2.8, 3.5, ["TL birim fiyat", "Açılış stoğu", "Kritik eşik",
                                       f"{n(meta['uretilen_hareket'])} stok hareketi (60 gün)"], 17, gap=6)

    # 5 — Veri hazırlama
    s = d.slide("04 · Veri hazırlama ve dönüşüm", "Ham dosyadan uygulama veritabanına", notes="""
Mesaj: Veri hazırlama tekrar üretilebilir bir boru hattı; uygulama yalnızca CSV'leri okur.
Kavramlar: ETL (çıkar-dönüştür-yükle), UTF-8 CSV, idempotent yükleme (veri varsa tekrar yüklenmez).
Uygulamayla bağlantı: KURULUM.bat ilk çalıştırmada manage.py seed ile veriyi yükler.
Süre: ~50 sn. Excel notu: CSV'ler Excel'de çift tıkla açılınca Türkçe karakter/sütun bozulabilir; inceleme için Raporlar/Veri_Setleri/Ornek_Isletme_Verileri.xlsx hazırlandı.""")
    steps = [("Superstore .xls", "ham veri (pakette yok)"), ("prepare_seed_data.py", "seçim · çeviri · sentetik alanlar"),
             ("4 CSV dosyası", "data/seed (UTF-8)"), ("manage.py seed", "iş kurallarından geçerek yükler"),
             ("SQLite", "instance/stok.db")]
    for i, (head, body) in enumerate(steps):
        x = 0.6 + i * 2.5
        box = d.rect(s, x, 2.0, 2.15, 1.5, fill=SURFACE2 if i != 2 else RGBColor(0x2B, 0x26, 0x10),
                     line=LINE if i != 2 else ACCENT)
        d.label(box, [head, body], 14, TEXT, bold=True)
        if i < len(steps) - 1:
            d.arrow(s, x + 2.17, 2.75, x + 2.48, 2.75, ACCENT, 2.5)
    d.text(s, 0.6, 3.95, 6, 0.5, "CSV dosyaları (gerçek sayımlar)", 20, TEXT, bold=True)
    rows = [("hareketler.csv", "Sentetik stok hareketleri"), ("kategoriler.csv", "6 uygulama kategorisi"),
            ("urun_secimi.csv", "Seçim, çeviri, fiyat aralığı"), ("urunler.csv", "Kaynak + sentetik ürün alanları")]
    for i, (name, desc) in enumerate(rows):
        r, c = f["csv"][name.replace(".csv", "")]
        y = 4.5 + i * 0.5
        d.text(s, 0.6, y, 2.6, 0.45, name, 17, CYAN)
        d.text(s, 3.0, y, 2.5, 0.45, f"{n(r)} satır · {c} sütun", 17, TEXT)
        d.text(s, 5.6, y, 3.8, 0.45, desc, 16, MUTED)
    d.bullets(s, 9.6, 4.0, 3.2, 2.6, ["Aynı girdi → aynı çıktı (sabit tohum)",
                                      "Hatalı seed yarıda kalmaz: önce bellekte doğrulanır",
                                      "Excel için ayrı .xlsx"], 16, gap=6)

    # 6 — Teknolojiler ve mimari
    s = d.slide("05 · Teknolojiler ve sistem mimarisi", "Tarayıcı → Flask → SQLite", notes="""
Mesaj: Klasik istemci–sunucu mimarisi; katmanlar sorumluluklarına göre ayrıldı.
Kavramlar: HTML5/CSS3/JS, Flask route (GET/POST), Jinja2 şablon kalıtımı, JSON API, servis katmanı, parametreli SQL.
Uygulamayla bağlantı: app/routes (HTTP), app/validators (doğrulama), app/services (iş kuralları + SQL), app/database.py (bağlantı + transaction).
Süre: ~60 sn. Canlı gösterim önerisi: tarayıcıda /api/kritik-stok adresini açıp JSON'u göster.""")
    client = d.rect(s, 0.6, 2.0, 3.3, 3.9, fill=SURFACE)
    d.text(s, 0.85, 2.15, 2.9, 0.5, "Tarayıcı", 22, CYAN, bold=True)
    d.bullets(s, 0.85, 2.75, 2.9, 3.0, ["HTML5 + Jinja2 şablonları", "CSS3: Grid, Flexbox, media query",
                                       "JavaScript: fetch, DOM, debounce, form doğrulama"], 16, gap=6)
    server = d.rect(s, 4.7, 2.0, 4.6, 3.9, fill=SURFACE)
    d.text(s, 4.95, 2.15, 4.1, 0.5, "Flask uygulaması (127.0.0.1)", 22, ACCENT, bold=True)
    layers = [("routes/", "sayfalar · JSON API"), ("validators/", "sunucu doğrulaması"),
              ("services/", "iş kuralları · SQL"), ("database.py", "FK açık · transaction")]
    for i, (head, body) in enumerate(layers):
        y = 2.75 + i * 0.75
        b = d.rect(s, 4.95, y, 4.1, 0.6, fill=SURFACE2)
        d.text(s, 5.1, y + 0.12, 1.55, 0.4, head, 16, TEXT, bold=True)
        d.text(s, 6.65, y + 0.14, 2.35, 0.4, body, 14, MUTED)
    db = d.rect(s, 10.1, 2.0, 2.6, 3.9, fill=SURFACE, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    d.text(s, 10.3, 2.15, 2.2, 0.5, "SQLite", 22, GREEN, bold=True)
    d.bullets(s, 10.3, 2.75, 2.3, 3.0, ["kategoriler", "urunler", "stok_hareketleri"], 17, gap=6)
    d.arrow(s, 3.95, 3.6, 4.65, 3.6, ACCENT, 2.5)
    d.text(s, 3.85, 3.0, 1.0, 0.5, "GET/POST\nfetch JSON", 12, MUTED, align="center")
    d.arrow(s, 9.35, 3.6, 10.05, 3.6, ACCENT, 2.5)
    d.text(s, 9.25, 3.0, 1.0, 0.5, "parametreli\nSQL", 12, MUTED, align="center")
    d.text(s, 0.6, 6.15, 12.1, 0.6, "Python 3.13 · Flask 3.1 · Jinja2 · SQLite (sqlite3) · Waitress · Pytest · Playwright — "
           "yazı tipleri ve ikonlar yerel, internet bağlantısı gerekmez.", 16, MUTED)

    # 7 — ERD
    s = d.slide("06 · İlişkisel veritabanı", "Üç tablo, iki 1—N ilişki", notes="""
Mesaj: Veri modeli normalize edilmiş üç tablo; bütünlük veritabanı düzeyinde de korunuyor.
Kavramlar: Primary Key (PK), Foreign Key (FK), UNIQUE, CHECK, ON DELETE RESTRICT, 1—N kardinalite, normalizasyon.
Uygulamayla bağlantı: app/schema.sql. Ürünü olan kategori silinemez; hareketi olan ürün silinmez, arşivlenir.
Süre: ~75 sn. Soru gelirse: fiyat neden kuruş (INTEGER)? → ondalık yuvarlama hatası olmasın diye.""")
    tables = [("kategoriler", 0.6, ["PK  id", "UK  ad", "aciklama", "olusturma_zamani"]),
              ("urunler", 4.75, ["PK  id", "UK  urun_kodu", "FK  kategori_id", "birim_fiyat_kurus  ≥ 0",
                                 "stok_miktari  ≥ 0", "kritik_esik", "aktif  (arşiv: 0)"]),
              ("stok_hareketleri", 8.9, ["PK  id", "FK  urun_id", "hareket_tipi  (açılış/giriş/çıkış)",
                                         "miktar  > 0", "onceki_stok / sonraki_stok", "islem_tarihi"])]
    for name, x, cols in tables:
        head = d.rect(s, x, 1.95, 3.8, 0.6, fill=RGBColor(0x1F, 0x3A, 0x6B), line=None, radius=0.1)
        d.label(head, name, 20, TEXT, bold=True)
        body = d.rect(s, x, 2.55, 3.8, 0.42 * len(cols) + 0.25, fill=SURFACE, radius=0.03)
        for i, col in enumerate(cols):
            key = col[:2] if col[:2] in ("PK", "FK", "UK") else ""
            rest = col[4:] if key else col
            color = {"PK": ACCENT, "FK": CYAN, "UK": GREEN}.get(key, MUTED)
            d.text(s, x + 0.2, 2.68 + i * 0.42, 3.5, 0.4,
                   [[(f"{key:<3}" if key else "     ", {"color": color, "bold": True, "font": "Consolas"}),
                     (rest, {"color": TEXT if key else MUTED})]], 16)
    for x1, x2 in ((4.4, 4.75), (8.55, 8.9)):
        d.arrow(s, x1, 3.35, x2, 3.35, ACCENT, 2.5)
        d.text(s, x1 - 0.05, 2.95, 0.3, 0.35, "1", 16, ACCENT, bold=True)
        d.text(s, x2 - 0.25, 3.45, 0.3, 0.35, "N", 16, ACCENT, bold=True)
    d.bullets(s, 0.6, 5.85, 12.2, 1.1, [
        "Her bağlantıda PRAGMA foreign_keys = ON · ürünü olan kategori ve hareketi olan ürün silinemez (RESTRICT)",
        "Hareket defteri trigger ile değiştirilemez · stok = açılış + giriş − çıkış (mutabakat sorgusuyla doğrulanır)"], 16, gap=4)

    # 8 — Gösterge paneli
    s = d.slide("07 · Gösterge paneli", "İşletmenin durumu tek bakışta", notes="""
Mesaj: Panel karar desteği sağlar; tüm sayılar canlı veritabanı sorgularından gelir, sabit değer yok.
Kavramlar: SQL toplama (SUM, COUNT), JSON API, DOM güncelleme.
Uygulamayla bağlantı: dashboard_service.summary(); kritik liste /api/kritik-stok ile sayfa yenilenmeden güncellenir.
Süre: ~60 sn. Canlı demo: Gösterge panelini aç; kritik listede bir ürüne “Stok gir” ile 20 adet giriş yap, sayaçların değiştiğini göster.
Not: Ekran görüntüsündeki değerler örnek (sentetik) veridir.""")
    d.picture(s, SHOTS / "panel.png", 0.6, 1.8, w=8.6)
    d.bullets(s, 9.55, 1.95, 3.3, 4.8, [
        [("Toplam stok değeri", {"bold": True}), ("\nstok × birim fiyat (kuruş hassasiyeti)", {"color": MUTED, "size": 16})],
        [("Kritik stok uyarıları", {"bold": True}), ("\nen acil ürün önce; “Stok gir” ile hızlı giriş", {"color": MUTED, "size": 16})],
        [("Giriş/çıkış grafiği", {"bold": True}), ("\nson 30 gün, kütüphanesiz SVG", {"color": MUTED, "size": 16})],
        [("Mutabakat göstergesi", {"bold": True}), ("\nstoklar hareket geçmişiyle tutarlı mı?", {"color": MUTED, "size": 16})]],
        19, gap=12)

    # 9 — Ürün ve kategori yönetimi
    s = d.slide("08 · Ürün ve kategori yönetimi", "CRUD, birleşik arama ve doğrulama", notes="""
Mesaj: Ürün ve kategori işlemleri tam CRUD; arama Türkçe karakterlere duyarsız; hatalı veri sunucuda reddedilir.
Kavramlar: CRUD, GET/POST, sunucu tarafı doğrulama, XSS/SQL injection koruması, Türkçe büyük-küçük harf (I/ı, İ/i).
Uygulamayla bağlantı: sol görsel “kagit” araması (Kâğıt ürünlerini bulur); sağ görsel negatif fiyatın reddi.
Süre: ~70 sn. Canlı demo: Ürünler sayfasında “kagit” yaz; yeni ürün formunda fiyat -5 gir ve hatayı göster.""")
    d.picture(s, crop(SHOTS / "urunler_arama.png"), 0.6, 1.8, w=6.0)
    d.picture(s, crop(SHOTS / "urun_formu_hata.png"), 6.75, 1.8, w=6.0)
    d.text(s, 0.6, 5.95, 6.0, 0.4, "“kagit” araması Kâğıt ürünlerini bulur (aksan duyarsız)", 15, MUTED)
    d.text(s, 6.75, 5.95, 6.0, 0.4, "Negatif fiyat sunucuda reddedilir; hata ilgili alanın altında", 15, MUTED)
    d.bullets(s, 0.6, 6.45, 12.2, 0.5, [
        "Hareket geçmişi olan ürün silinmez, arşivlenir ve geri alınabilir · ürünü olan kategori silinemez"], 17)

    # 10 — Stok hareketleri
    s = d.slide("09 · Stok hareketleri", "Bir hareket = iki yazma, tek transaction", notes="""
Mesaj: Stok güncellemesi ve hareket kaydı aynı transaction içinde; biri başarısızsa ikisi de geri alınır.
Kavramlar: transaction, BEGIN IMMEDIATE (yazma kilidi), ROLLBACK/COMMIT, koşullu UPDATE, eş zamanlılık.
Uygulamayla bağlantı: stock_service.insert_movement(). Formda yetersiz stok uyarısı gönderimden önce görünür; sunucu yine de kontrol eder.
Süre: ~75 sn. Canlı demo: Stok çıkışında mevcut stoktan fazla miktar gir → “Yetersiz” uyarısı. Sonra geçerli bir çıkış kaydet.""")
    d.picture(s, crop(SHOTS / "hareket_yetersiz.png"), 0.6, 1.8, h=4.9)
    flow = ["BEGIN IMMEDIATE — yazma kilidi alınır",
            "Ürün aktif mi, tarih son hareketten eski mi?",
            "UPDATE … SET stok = stok − ? WHERE stok ≥ ?",
            "Satır değişmediyse → ROLLBACK (yetersiz stok)",
            "Hareket satırı: önceki ve sonraki stok",
            "COMMIT"]
    for i, step in enumerate(flow):
        y = 1.85 + i * 0.68
        circle = d.rect(s, 8.35, y, 0.48, 0.48, fill=ACCENT if i in (0, 5) else SURFACE2, line=None,
                        shape=MSO_SHAPE.OVAL)
        d.label(circle, str(i + 1), 14, BG if i in (0, 5) else TEXT, bold=True)
        d.text(s, 9.0, y + 0.06, 3.9, 0.6, step, 16, TEXT)
    d.text(s, 8.35, 6.05, 4.5, 0.8, "Testte 20 eş zamanlı çıkış: stoğu 10 olan ürüne tam 10 çıkış kabul edildi.",
           15, GREEN)

    # 11 — Kritik stok algoritması
    s = d.slide("10 · Kritik stok algoritması", "İki karşılaştırma, tek tanım", notes="""
Mesaj: Kritik stok kuralı basit ve tek bir yerde tanımlı; tüm ekranlar aynı kuralı kullanır.
Kavramlar: karar yapısı (if/elif/else), sınır değer (stok = eşik → kritik), SQL görünümü (v_urun_durum).
Uygulamayla bağlantı: panel, kenar çubuğu sayacı, “Kritik” filtresi, kategori sayımı ve /api/kritik-stok aynı sonucu verir (testle doğrulandı).
Süre: ~60 sn. Canlı demo: Bir ürünü 20'den 5'e düşür (Kritik), 0'a düşür (Tükendi), 10 giriş yap (Yeterli).""")
    start = d.rect(s, 0.6, 2.45, 2.2, 0.9, fill=SURFACE2)
    d.label(start, ["Aktif ürün", "stok, eşik"], 16, TEXT, bold=True)
    q1 = d.rect(s, 3.2, 2.15, 2.6, 1.5, fill=SURFACE, shape=MSO_SHAPE.DIAMOND)
    d.label(q1, "stok = 0?", 16, TEXT, bold=True)
    q2 = d.rect(s, 6.2, 2.15, 2.6, 1.5, fill=SURFACE, shape=MSO_SHAPE.DIAMOND)
    d.label(q2, "stok ≤ eşik?", 16, TEXT, bold=True)
    out_t = d.rect(s, 3.5, 4.35, 2.0, 0.8, fill=RGBColor(0x3A, 0x18, 0x1C), line=RED)
    d.label(out_t, "Tükendi", 20, RED, bold=True)
    out_k = d.rect(s, 6.5, 4.35, 2.0, 0.8, fill=RGBColor(0x3A, 0x2A, 0x10), line=AMBER)
    d.label(out_k, "Kritik", 20, AMBER, bold=True)
    out_y = d.rect(s, 9.3, 2.5, 2.0, 0.8, fill=RGBColor(0x12, 0x33, 0x29), line=GREEN)
    d.label(out_y, "Yeterli", 20, GREEN, bold=True)
    d.arrow(s, 2.85, 2.9, 3.18, 2.9, ACCENT)
    d.arrow(s, 5.82, 2.9, 6.18, 2.9, ACCENT)
    d.text(s, 5.75, 2.45, 0.6, 0.4, "hayır", 13, MUTED)
    d.arrow(s, 8.82, 2.9, 9.28, 2.9, ACCENT)
    d.text(s, 8.75, 2.45, 0.6, 0.4, "hayır", 13, MUTED)
    d.arrow(s, 4.5, 3.67, 4.5, 4.33, ACCENT)
    d.text(s, 4.6, 3.8, 0.6, 0.4, "evet", 13, MUTED)
    d.arrow(s, 7.5, 3.67, 7.5, 4.33, ACCENT)
    d.text(s, 7.6, 3.8, 0.6, 0.4, "evet", 13, MUTED)
    d.text(s, 9.3, 3.55, 3.5, 2.0, [[("Örnekler (eşik 5)", {"bold": True})],
                                    [("stok 20 → ", {"color": MUTED}), ("Yeterli", {"color": GREEN, "bold": True})],
                                    [("stok 5 → ", {"color": MUTED}), ("Kritik", {"color": AMBER, "bold": True})],
                                    [("stok 0 → ", {"color": MUTED}), ("Tükendi", {"color": RED, "bold": True})]], 18)
    d.bullets(s, 0.6, 5.6, 12.2, 1.2, [
        "Tükenen ürünler kritik sayısına dahildir; arşivdeki ürünler hiçbir göstergeye girmez",
        "Liste sıralaması: önce tükenenler, sonra stok/eşik oranı en düşük olanlar"], 17, gap=4)

    # 12 — Testler
    s = d.slide("11 · Testler ve doğrulama", "Otomatik testlerle kanıtlanan davranış", notes=f"""
Mesaj: Uygulamanın davranışı {f['total']} otomatik testle doğrulandı; testler gerçek tarayıcıyı da kullanıyor.
Kavramlar: unit (tek fonksiyon), integration (veritabanı + HTTP), uçtan uca/E2E (Playwright ile gerçek Chromium), kod kapsamı (coverage).
Uygulamayla bağlantı: TEST_ET.bat hepsini çalıştırır; testler geçici veritabanı kullanır, kullanıcı verisine dokunmaz.
Süre: ~60 sn. Sayılar docs/audit/junit.xml ve coverage.json dosyalarından otomatik alınmıştır.""")
    for i, (value, cap, color) in enumerate([(str(L["unit"]), "unit test", TEXT), (str(L["integration"]), "integration test", TEXT),
                                             (str(L["e2e"]), "E2E (Chromium)", TEXT), (str(f["total"]), "toplam · başarısız 0", ACCENT),
                                             (f"%{f['coverage']}", "kod kapsamı", GREEN)]):
        d.stat(s, 0.6 + i * 2.5, 1.95, 2.3, value, cap, color, 50)
    rows = [("Normal", "Geçerli ürün: KLM-100, 12,50 ₺, açılış 30", "Kayıt + açılış hareketi"),
            ("Sınır", "Stok = eşik (5/5) · stok 0, eşik 0", "Kritik · Tükendi"),
            ("Hatalı", "Fiyat −5 · miktar 2,5 · stok 2 iken 3 çıkış", "Reddedilir, kayıt oluşmaz"),
            ("Eş zamanlı", "20 bağlantı, stok 10, her biri 1 çıkış", "10 kabul, 10 red")]
    d.text(s, 0.6, 3.6, 1.8, 0.4, "Tür", 15, MUTED, bold=True)
    d.text(s, 2.4, 3.6, 6.2, 0.4, "Girdi", 15, MUTED, bold=True)
    d.text(s, 8.8, 3.6, 4.0, 0.4, "Sonuç (geçti)", 15, MUTED, bold=True)
    for i, (kind, inp, res) in enumerate(rows):
        y = 4.05 + i * 0.62
        bar = d.rect(s, 0.6, y - 0.06, 12.2, 0.54, fill=SURFACE if i % 2 == 0 else BG, line=None, radius=0.1)
        d.text(s, 0.75, y + 0.02, 1.6, 0.4, kind, 17, ACCENT, bold=True)
        d.text(s, 2.4, y + 0.02, 6.3, 0.4, inp, 17, TEXT)
        d.text(s, 8.8, y + 0.02, 4.0, 0.4, res, 17, GREEN)

    # 13 — Katkılar
    s = d.slide("12 · Katkılar", "Yönetim Bilişim Sistemleri açısından", notes="""
Mesaj: Uygulama bir işlem işleme sistemi ile basit bir karar destek panosunu birleştiriyor.
Kavramlar: veri bütünlüğü, iş sürecinin dijitalleştirilmesi, karar desteği, denetim izi.
Uygulamayla bağlantı: kısıtlar ve transaction'lar (bütünlük), hareket geçmişi (denetim izi), panel (karar desteği).
Süre: ~50 sn. “Zaman tasarrufu” bir potansiyeldir; gerçek bir işletmede ölçülmedi — böyle söyle.""")
    gains = [("Veri bütünlüğü", "Negatif stok, tekrarlı kod ve kayıp hareket veritabanı düzeyinde engellenir.", CYAN),
             ("Süreç dijitalleşmesi", "Giriş-çıkış anında kaydedilir; defter ve tablo arasında aktarma kalmaz.", GREEN),
             ("Karar desteği", "Stok değeri, kategori dağılımı ve kritik liste tedarik kararını hızlandırır.", ACCENT),
             ("Denetim izi", "Her hareket önceki/sonraki stokla saklanır; geçmiş değiştirilemez.", AMBER)]
    for i, (head, body, color) in enumerate(gains):
        x, y = 0.6 + (i % 2) * 6.2, 1.95 + (i // 2) * 2.3
        s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x), Inches(y), Inches(x), Inches(y + 1.9)).line.color.rgb = color
        d.text(s, x + 0.3, y, 5.6, 2.0, [[(head, {"bold": True, "size": 24, "color": color})], [(body, {"color": TEXT})]], 19)
    d.text(s, 0.6, 6.4, 12.2, 0.4, "Zaman tasarrufu bir potansiyeldir; gerçek bir işletmede ölçülmemiştir.", 15, MUTED)

    # 14 — Sonuç
    s = d.slide("13 · Sonuç", "Gerçekleşenler, sınırlılıklar, sonraki adımlar", notes="""
Mesaj: Önerideki taahhütler gerçekleşti; sınırlılıklar açıkça biliniyor.
Kavramlar: kapsam, sınırlılık, gelecek çalışma.
Süre: ~50 sn. Sınırlılıkları savunmaya dönüştürme; dürüstçe söyle.""")
    cols = [("Gerçekleşenler", GREEN, ["Dört sayfa ve üç ilişkili tablo", "JSON API + DOM ile kritik stok uyarısı",
                                        "Türkçe karakter duyarsız arama", "6 ekran boyutunda responsive arayüz",
                                        "Windows'ta tek tıkla kurulum"]),
            ("Sınırlılıklar", AMBER, ["Tek kullanıcılı, yalnızca yerel bilgisayar", "Kullanıcı girişi yok",
                                       "Örnek fiyat ve stoklar sentetik", "Arama Türkçe ekleri sınırlı çözer"]),
            ("Geliştirme önerileri", CYAN, ["Kullanıcı rolleri ve giriş", "Tedarikçi ve sipariş kaydı",
                                             "CSV/Excel dışa aktarma", "Otomatik yedekleme"])]
    for i, (head, color, items) in enumerate(cols):
        x = 0.6 + i * 4.15
        d.text(s, x, 1.95, 3.9, 0.5, head, 24, color, bold=True)
        d.bullets(s, x, 2.6, 3.9, 4.2, items, 18, gap=8)

    # 15 — Kaynakça ve beyan
    s = d.slide("14 · Kaynakça ve beyan", "Kaynaklar ve yapay zekâ kullanımı", notes="""
Mesaj: Kullanılan kaynaklar ve yapay zekâ desteği açıkça beyan edilir.
Söylenecek: Kod, testler ve belgeler Anthropic Claude (yapay zekâ) desteğiyle hazırlandı; kendi katkın neyse onu somut olarak anlat.
Süre: ~30 sn. Sonra soru-cevaba geç. Sarı alanı kendi gerçek katkınla doldur; yapmadığın bir işi yazma.""")
    from scripts.build_reports import REFERENCES
    refs = [r.split(" (Erişim")[0] for r in REFERENCES[:7]]
    d.text(s, 0.6, 1.95, 7.4, 4.6, [[(r, {})] for r in refs], 14, MUTED, line=1.05)
    box = d.rect(s, 8.35, 1.95, 4.4, 4.3, fill=SURFACE)
    d.text(s, 8.6, 2.15, 3.9, 4.0, [
        [("Yapay zekâ ve teknik destek", {"bold": True, "color": TEXT, "size": 18})],
        [("Kod, testler, belgeler ve bu sunum Anthropic Claude (Claude Code) desteğiyle hazırlanmıştır. "
          "Ayrıntı: docs/AI_ASSISTANCE.md", {"color": MUTED, "size": 15})],
        [("Öğrencinin katkısı:", {"bold": True, "color": TEXT, "size": 16})],
        [("[doldurulacak — yalnızca gerçekten yapılan çalışmalar]", {"color": ACCENT, "size": 15})]], 15)
    for p in box.text_frame.paragraphs:
        pass
    d.text(s, 0.6, 6.45, 12.2, 0.4, "Teşekkürler — sorular?", 20, ACCENT, bold=True)

    assert d.count == d.total, (d.count, d.total)
    d.save(out)
    return out


if __name__ == "__main__":
    print(build(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist" / "Web_Proje_Sunumu.pptx"))
