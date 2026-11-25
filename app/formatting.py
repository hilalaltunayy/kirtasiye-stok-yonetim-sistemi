"""Türkiye biçimleri: para (1.234,50 ₺), sayı (1.234), tarih (26.11.2026)."""
from __future__ import annotations

from datetime import date, datetime

STATUS_LABELS = {"TUKENDI": "Tükendi", "KRITIK": "Kritik", "YETERLI": "Yeterli"}
MOVEMENT_LABELS = {"ACILIS": "Açılış", "GIRIS": "Giriş", "CIKIS": "Çıkış"}
MONTHS = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]


def number(value: int | float | None, decimals: int = 0) -> str:
    """1234567.5 → '1.234.567,50' (decimals=2)."""
    if value is None:
        return "–"
    text = f"{value:,.{decimals}f}"
    return text.replace(",", "§").replace(".", ",").replace("§", ".")


def money(kurus: int | None) -> str:
    """Kuruş → '1.234,50 ₺'. Tam sayı aritmetiğiyle (yuvarlama hatası yok)."""
    if kurus is None:
        return "–"
    sign = "-" if kurus < 0 else ""
    lira, kr = divmod(abs(int(kurus)), 100)
    return f"{sign}{number(lira)},{kr:02d} ₺"


def money_input(kurus: int | None) -> str:
    """Form alanı için: 123450 → '1234,50'."""
    if kurus is None:
        return ""
    lira, kr = divmod(int(kurus), 100)
    return f"{lira},{kr:02d}"


def tr_date(value: str | date | None) -> str:
    if not value:
        return "–"
    if isinstance(value, str):
        value = date.fromisoformat(value[:10])
    return value.strftime("%d.%m.%Y")


def tr_datetime(value: str | None) -> str:
    if not value:
        return "–"
    parsed = datetime.fromisoformat(value)
    return parsed.strftime("%d.%m.%Y %H:%M")


def short_date(value: str | date) -> str:
    """'2026-11-26' → '26 Kas'."""
    if isinstance(value, str):
        value = date.fromisoformat(value[:10])
    return f"{value.day} {MONTHS[value.month - 1]}"


def register(app) -> None:
    app.add_template_filter(money, "para")
    app.add_template_filter(number, "sayi")
    app.add_template_filter(tr_date, "tarih")
    app.add_template_filter(tr_datetime, "zaman")
    app.add_template_filter(money_input, "para_girdi")
    app.add_template_filter(lambda s: STATUS_LABELS.get(s, s), "durum")
    app.add_template_filter(lambda s: MOVEMENT_LABELS.get(s, s), "hareket")
