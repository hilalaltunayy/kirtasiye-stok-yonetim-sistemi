"""Form doğrulama: normal, sınır ve hatalı girdiler."""
from datetime import date

import pytest

from app.validators import forms as v


# --- Fiyat ------------------------------------------------------------------
@pytest.mark.parametrize("text,kurus", [
    ("12,50", 1250), ("12.50", 1250), ("12", 1200), ("0", 0), ("0,5", 50),
    ("1.234,56", 123456), ("1.234", 123400), ("12.500", 1250000), ("₺ 7,90", 790),
    ("7,90 TL", 790), ("1000000", 100_000_000),
])
def test_parse_price_valid(text, kurus):
    assert v.parse_price(text) == kurus


@pytest.mark.parametrize("text,message", [
    ("", "zorunlu"), ("-5", "negatif"), ("abc", "geçerli"), ("12,345", "geçerli"),
    ("1,2,3", "geçerli"), ("1000000,01", "aşamaz"), ("1e3", "geçerli"),
])
def test_parse_price_invalid(text, message):
    with pytest.raises(ValueError, match=message):
        v.parse_price(text)


def test_price_has_no_float_rounding_error():
    # 0.1 + 0.2 sorununa düşmemek için tam sayı kuruş kullanılır
    assert v.parse_price("0,10") + v.parse_price("0,20") == v.parse_price("0,30")


# --- Tam sayılar / miktar -----------------------------------------------------
@pytest.mark.parametrize("text,expected", [("1", 1), ("  25 ", 25), ("1000000", 1_000_000)])
def test_parse_quantity_valid(text, expected):
    assert v.parse_int(text, "Miktar", minimum=1, maximum=v.MAX_QUANTITY) == expected


@pytest.mark.parametrize("text,message", [
    ("0", "en az 1"), ("-3", "negatif"), ("2.5", "tam sayı"), ("2,5", "tam sayı"),
    ("on", "tam sayı"), ("", "zorunlu"), ("1000001", "en fazla"),
])
def test_parse_quantity_invalid(text, message):
    with pytest.raises(ValueError, match=message):
        v.parse_int(text, "Miktar", minimum=1, maximum=v.MAX_QUANTITY)


def test_optional_int_uses_default():
    assert v.parse_int("", "Açılış stoğu", maximum=10, required=False, default=0) == 0


# --- Ürün kodu ----------------------------------------------------------------
@pytest.mark.parametrize("text,expected", [
    ("klm-001", "KLM-001"), (" ab1 ", "AB1"), ("A-B-C", "A-B-C"), ("X" * 20, "X" * 20),
])
def test_normalize_code_valid(text, expected):
    assert v.normalize_code(text) == expected


@pytest.mark.parametrize("text", ["", "AB", "X" * 21, "KLM 001", "KLM_001", "-KLM", "KLM-",
                                  "KLM--1", "ÇNT-001", "kalem!"])
def test_normalize_code_invalid(text):
    with pytest.raises(ValueError):
        v.normalize_code(text)


# --- Metin --------------------------------------------------------------------
def test_clean_text_collapses_whitespace():
    assert v.clean_text("  Kurşun   kalem \n", "Ad", max_len=50) == "Kurşun kalem"


def test_clean_text_limits():
    with pytest.raises(ValueError, match="zorunlu"):
        v.clean_text("   ", "Ad", max_len=10)
    with pytest.raises(ValueError, match="en az 2"):
        v.clean_text("a", "Ad", min_len=2, max_len=10)
    with pytest.raises(ValueError, match="en fazla 10"):
        v.clean_text("a" * 11, "Ad", max_len=10)
    assert v.clean_text("", "Açıklama", max_len=10, required=False) == ""


# --- Tarih --------------------------------------------------------------------
TODAY = date(2026, 11, 26)


@pytest.mark.parametrize("text,expected", [
    ("2026-11-26", "2026-11-26"), ("26.11.2026", "2026-11-26"), ("1.2.2026", "2026-02-01"),
    ("", "2026-11-26"),
])
def test_parse_date_valid(text, expected):
    assert v.parse_date(text, today=TODAY) == expected


@pytest.mark.parametrize("text,message", [
    ("2026-11-27", "ileri"), ("31.02.2026", "geçerli"), ("dün", "geçerli"),
    ("1999-12-31", "2000"),
])
def test_parse_date_invalid(text, message):
    with pytest.raises(ValueError, match=message):
        v.parse_date(text, today=TODAY)


@pytest.mark.parametrize("value", ["0", "-1", "abc", "", None, "1.5", str(2**63)])
def test_parse_id_invalid(value):
    with pytest.raises(ValueError):
        v.parse_id(value)


# --- Form bütünü --------------------------------------------------------------
def test_product_form_collects_all_errors():
    with pytest.raises(v.ValidationError) as info:
        v.validate_product_form({"urun_kodu": "a", "ad": "", "kategori_id": "x",
                                 "birim_fiyat": "-1", "kritik_esik": "-2"}, creating=True)
    assert set(info.value.errors) == {"urun_kodu", "ad", "kategori_id", "birim_fiyat",
                                      "kritik_esik"}


def test_product_form_valid():
    data = v.validate_product_form({"urun_kodu": "klm-01", "ad": " Kurşun Kalem ",
                                    "kategori_id": "3", "birim_fiyat": "12,50",
                                    "kritik_esik": "5", "acilis_stogu": "40"}, creating=True)
    assert data == {"urun_kodu": "KLM-01", "ad": "Kurşun Kalem", "kategori_id": 3,
                    "birim_fiyat_kurus": 1250, "kritik_esik": 5, "aciklama": "",
                    "acilis_stogu": 40}


def test_movement_form_rejects_opening_type():
    with pytest.raises(v.ValidationError) as info:
        v.validate_movement_form({"urun_id": "1", "hareket_tipi": "ACILIS", "miktar": "1"},
                                 today=TODAY)
    assert "hareket_tipi" in info.value.errors


def test_movement_form_valid():
    data = v.validate_movement_form({"urun_id": "4", "hareket_tipi": "cikis", "miktar": "3",
                                     "islem_tarihi": "25.11.2026", "aciklama": "Satış"},
                                    today=TODAY)
    assert data == {"urun_id": 4, "hareket_tipi": "CIKIS", "miktar": 3,
                    "islem_tarihi": "2026-11-25", "aciklama": "Satış"}
