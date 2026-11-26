"""Excel çalışma kitabı ile CSV dosyalarının eşdeğerliği ve CSV'lerin değişmediği."""
import csv
import hashlib

import pytest

openpyxl = pytest.importorskip("openpyxl")

from scripts.build_dataset_workbook import SEED, SHEETS, build  # noqa: E402


@pytest.fixture(scope="module")
def workbook(tmp_path_factory):
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in SEED.glob("*.csv")}
    path = build(tmp_path_factory.mktemp("xlsx") / "veri.xlsx")
    after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in SEED.glob("*.csv")}
    assert before == after, "Çalışma kitabı üretimi CSV dosyalarını değiştirmemeli"
    return openpyxl.load_workbook(path)


def test_sheet_names(workbook):
    assert workbook.sheetnames == ["Hareketler", "Kategoriler", "Ürün Seçimi", "Ürünler", "Veri Açıklamaları"]


@pytest.mark.parametrize("title,filename,types", SHEETS)
def test_sheet_matches_csv_exactly(workbook, title, filename, types):
    with (SEED / filename).open(encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    ws = workbook[title]
    values = [list(r) for r in ws.iter_rows(values_only=True)]
    assert values[0] == rows[0]                                   # başlık
    assert len(values) == len(rows)                               # satır sayısı
    for csv_row, xl_row in zip(rows[1:], values[1:]):
        for header, raw, cell in zip(rows[0], csv_row, xl_row):
            kind = types.get(header)
            if kind == "int":
                assert isinstance(cell, int) and cell == int(raw)
            elif kind == "tl":
                # Excel 34.0'ı 34 olarak saklar; kuruş düzeyinde eşitlik aranır
                assert isinstance(cell, (int, float)) and round(cell * 100) == round(float(raw) * 100)
            elif raw == "":
                assert cell is None                                   # Excel'de boş metin hücresi yoktur
            else:
                assert isinstance(cell, str) and cell == raw          # ürün kodu metin kalır


def test_expected_record_counts(workbook):
    counts = {t: workbook[t].max_row - 1 for t, _, _ in SHEETS}
    assert counts == {"Hareketler": 916, "Kategoriler": 6, "Ürün Seçimi": 48, "Ürünler": 48}
    assert workbook["Ürünler"].max_column == 13 and workbook["Hareketler"].max_column == 5


def test_formatting_frozen_filter_and_types(workbook):
    for title, _, _ in SHEETS:
        ws = workbook[title]
        assert ws.freeze_panes == "A2"
        assert ws.tables, f"{title}: otomatik filtreli tablo yok"
    products = workbook["Ürünler"]
    header = [c.value for c in products[1]]
    code = products.cell(row=2, column=header.index("urun_kodu") + 1)
    price = products.cell(row=2, column=header.index("birim_fiyat") + 1)
    assert code.number_format == "@" and isinstance(code.value, str)
    assert "₺" in price.number_format


def test_turkish_characters_preserved(workbook):
    names = [r[0] for r in workbook["Kategoriler"].iter_rows(min_row=2, values_only=True)]
    assert "Defter ve Kâğıt" in names and "Kalem ve Yazım Araçları" in names
    notes = " ".join(str(c.value) for row in workbook["Veri Açıklamaları"].iter_rows() for c in row if c.value)
    assert "SENTETİK" in notes and "Metinden/CSV'den" in notes
