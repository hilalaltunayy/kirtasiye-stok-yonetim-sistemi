"""data/seed/*.csv → Excel çalışma kitabı (Ornek_Isletme_Verileri.xlsx).

Neden: CSV dosyaları geçerli UTF-8 (BOM'suz) ve virgülle ayrılmıştır; uygulama bunları bu
biçimde okur. Türkçe bölge ayarlı Excel ise çift tıklanınca dosyayı ANSI (cp1254) ve noktalı
virgül ayırıcıyla yorumlar: Türkçe karakterler bozulur, veriler tek sütunda görünür.
Orijinal CSV'ler DEĞİŞTİRİLMEZ; inceleme için ayrı bir .xlsx üretilir.

Kullanım: python scripts/build_dataset_workbook.py [çıktı.xlsx]
Gereksinim: openpyxl (requirements-dev.txt)
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parent.parent
SEED = ROOT / "data" / "seed"

# Sekme → (CSV dosyası, sütun tipleri). "text": metin, "int": tam sayı, "tl": TL tutarı
SHEETS = [
    ("Hareketler", "hareketler.csv", {"miktar": "int", "gun_once": "int"}),
    ("Kategoriler", "kategoriler.csv", {}),
    ("Ürün Seçimi", "urun_secimi.csv", {"fiyat_min_tl": "tl", "fiyat_max_tl": "tl"}),
    ("Ürünler", "urunler.csv", {"birim_fiyat": "tl", "kritik_esik": "int", "acilis_stogu": "int",
                                "acilis_gun_once": "int", "kaynak_toplam_adet": "int",
                                "kaynak_siparis_sayisi": "int", "son_stok_beklenen": "int"}),
]

# Sütun açıklamaları: (sekme, sütun, kaynak türü, açıklama)
DICTIONARY = [
    ("Kategoriler", "ad", "Elle tanımlı", "Uygulamadaki kategori adı"),
    ("Kategoriler", "aciklama", "Elle tanımlı", "Kategori açıklaması"),
    ("Kategoriler", "kaynak_alt_kategoriler", "Kaynak eşleştirmesi", "Superstore Office Supplies alt kategorileri (Art, Paper…)"),
    ("Ürün Seçimi", "kaynak_urun_id", "Kaynak (Superstore)", "Superstore Product ID"),
    ("Ürün Seçimi", "kaynak_ad_ipucu", "Elle", "Aynı kimlik birden fazla ada bağlıysa doğru adı seçen ipucu"),
    ("Ürün Seçimi", "kategori", "Türetilmiş", "Ürünün eşlendiği uygulama kategorisi"),
    ("Ürün Seçimi", "urun_adi_tr", "Türetilmiş (çeviri)", "Türkçe ürün adı (yapay zekâ ile elle çevrildi, gözden geçirilmeli)"),
    ("Ürün Seçimi", "fiyat_min_tl / fiyat_max_tl", "Sentetik", "Sentetik fiyatın üretildiği TL aralığı (piyasa verisi değildir)"),
    ("Ürünler", "urun_kodu", "Türetilmiş", "Alt kategori kodu + Product ID son 5 hane (ör. AR-03514); metin"),
    ("Ürünler", "ad, kategori", "Türetilmiş", "Ürün Seçimi sekmesinden"),
    ("Ürünler", "birim_fiyat", "Sentetik", "TL birim fiyat; sabit tohum 20261126 ile aralıktan üretildi. Superstore satış tutarı kullanılmadı"),
    ("Ürünler", "kritik_esik", "Sentetik", "Yaklaşık 10 günlük talep (kaynak satış adedinden ölçeklenmiş)"),
    ("Ürünler", "acilis_stogu", "Sentetik", "Simülasyon başlangıç stoğu"),
    ("Ürünler", "acilis_gun_once", "Sentetik", "Açılış hareketinin bugünden kaç gün önce olduğu"),
    ("Ürünler", "kaynak_urun_id, kaynak_urun_adi, kaynak_alt_kategori", "Kaynak (Superstore)", "İzlenebilirlik için; uygulama veritabanına yazılmaz"),
    ("Ürünler", "kaynak_toplam_adet, kaynak_siparis_sayisi", "Kaynaktan hesaplanmış", "Kaynakta (kimlik, ad) çiftinin toplam satış adedi ve sipariş satırı sayısı (2023–2026)"),
    ("Ürünler", "son_stok_beklenen", "Sentetik", "Simülasyon sonunda beklenen stok (testlerde doğrulanır)"),
    ("Hareketler", "urun_kodu", "Türetilmiş", "Ürünler sekmesindeki kod"),
    ("Hareketler", "hareket_tipi", "Sentetik", "GIRIS (tedarik) veya CIKIS (satış)"),
    ("Hareketler", "miktar", "Sentetik", "Pozitif adet"),
    ("Hareketler", "gun_once", "Sentetik", "Hareketin bugünden kaç gün önce olduğu; yüklemede gerçek tarihe çevrilir"),
    ("Hareketler", "aciklama", "Sentetik", "Tedarikçi teslimatı / Perakende satış / Kurumsal sipariş"),
]

NAVY = "0E1930"
HEADER_FILL = PatternFill("solid", fgColor=NAVY)
HEADER_FONT = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
BODY_FONT = Font(name="Calibri", size=11)
THIN = Side(style="thin", color="D5DAE4")
TL_FORMAT = '#,##0.00 "₺"'


def read_csv(name: str) -> tuple[list[str], list[list[str]]]:
    with (SEED / name).open(encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    return rows[0], rows[1:]


def convert(value: str, kind: str | None):
    if kind == "int":
        return int(value)
    if kind == "tl":
        return float(value)        # CSV'de "123.50" biçiminde (nokta ondalık)
    return value                     # metin olarak korunur (ürün kodları dahil)


def add_sheet(wb: Workbook, title: str, filename: str, types: dict) -> None:
    ws = wb.create_sheet(title)
    header, rows = read_csv(filename)
    ws.append(header)
    for row in rows:
        ws.append([convert(v, types.get(h)) for h, v in zip(header, row)])
    for col, name in enumerate(header, start=1):
        cell = ws.cell(row=1, column=col)
        cell.font, cell.fill = HEADER_FONT, HEADER_FILL
        cell.alignment = Alignment(vertical="center")
        kind = types.get(name)
        for r in range(2, len(rows) + 2):
            c = ws.cell(row=r, column=col)
            c.font = BODY_FONT
            if kind == "tl":
                c.number_format = TL_FORMAT
            elif kind == "int":
                c.number_format = "0"
            else:
                c.number_format = "@"          # metin (ör. ürün kodu "AR-03514")
        width = max(len(str(name)), *(len(str(r[col - 1])) for r in rows)) if rows else len(name)
        ws.column_dimensions[get_column_letter(col)].width = min(max(10, width + 3), 70)
    ref = f"A1:{get_column_letter(len(header))}{len(rows) + 1}"
    table = Table(displayName=filename.split(".")[0].capitalize(), ref=ref)
    table.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
    ws.add_table(table)                       # tablo: otomatik filtre + şerit satırlar
    ws.freeze_panes = "A2"                    # başlık satırı sabit
    ws.sheet_view.zoomScale = 110


def add_dictionary(wb: Workbook) -> None:
    ws = wb.create_sheet("Veri Açıklamaları")
    ws["A1"] = "Örnek İşletme Verileri — Açıklamalar"
    ws["A1"].font = Font(name="Calibri", bold=True, size=14, color=NAVY)
    notes = [
        "Kaynak: Tableau \"Sample - Superstore\" (Tableau Public örnek veri sayfası, erişim 26.11.2026), Office Supplies kategorisinden 48 ürün.",
        "Fiyatlar (₺), stok miktarları, kritik eşikler ve stok hareketleri SENTETİKTİR; gerçek bir işletmenin verisi değildir.",
        "Uygulama data/seed klasöründeki UTF-8 CSV dosyalarını kullanır; bu çalışma kitabı yalnızca inceleme içindir ve o dosyalardan otomatik üretilmiştir.",
        "Ham CSV'yi Excel'de açmak için: Veri > Metinden/CSV'den > Dosya kaynağı: 65001 Unicode (UTF-8) > Sınırlayıcı: Virgül > Yükle.",
    ]
    for i, text in enumerate(notes, start=3):
        ws.cell(row=i, column=1, value=text).alignment = Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=4)
        ws.row_dimensions[i].height = 32
    start = len(notes) + 4
    header = ["Sekme", "Sütun", "Kaynak türü", "Açıklama"]
    for col, text in enumerate(header, start=1):
        cell = ws.cell(row=start, column=col, value=text)
        cell.font, cell.fill = HEADER_FONT, HEADER_FILL
    for r, entry in enumerate(DICTIONARY, start=start + 1):
        for c, text in enumerate(entry, start=1):
            cell = ws.cell(row=r, column=c, value=text)
            cell.font = Font(name="Calibri", size=11, bold=(c == 3 and text == "Sentetik"),
                             color=("B45309" if text == "Sentetik" else "000000"))
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            cell.border = Border(bottom=THIN)
    for col, width in zip("ABCD", (14, 34, 22, 80)):
        ws.column_dimensions[col].width = width
    ws.freeze_panes = ws.cell(row=start + 1, column=1)
    ws.auto_filter.ref = f"A{start}:D{start + len(DICTIONARY)}"


def build(out: Path) -> Path:
    wb = Workbook()
    wb.remove(wb.active)
    for title, filename, types in SHEETS:
        add_sheet(wb, title, filename, types)
    add_dictionary(wb)
    wb.properties.creator = "Kırtasiye Stok Yönetim Sistemi (otomatik)"
    wb.properties.lastModifiedBy = ""
    wb.properties.title = "Örnek İşletme Verileri"
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    return out


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist" / "Ornek_Isletme_Verileri.xlsx"
    print(build(target))
