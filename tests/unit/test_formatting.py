"""Türkiye para, sayı ve tarih biçimleri."""
import pytest

from app import formatting as f


@pytest.mark.parametrize("kurus,text", [
    (0, "0,00 ₺"), (5, "0,05 ₺"), (1250, "12,50 ₺"), (123456, "1.234,56 ₺"),
    (100_000_000, "1.000.000,00 ₺"), (-1250, "-12,50 ₺"), (None, "–"),
])
def test_money(kurus, text):
    assert f.money(kurus) == text


def test_number_and_inputs():
    assert f.number(1234567) == "1.234.567"
    assert f.number(1234.5, 2) == "1.234,50"
    assert f.money_input(123450) == "1234,50"
    assert f.money_input(None) == ""


def test_dates():
    assert f.tr_date("2026-11-26") == "26.11.2026"
    assert f.tr_date("") == "–"
    assert f.tr_datetime("2026-11-26 09:05:00") == "26.11.2026 09:05"
    assert f.short_date("2026-02-03") == "3 Şub"
