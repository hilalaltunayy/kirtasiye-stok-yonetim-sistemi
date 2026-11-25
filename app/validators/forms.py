"""Sunucu tarafı form doğrulama.

Buradaki fonksiyonlar veritabanına dokunmaz: ham metni alır, tipli değere çevirir
veya alan adına bağlı Türkçe hata mesajı üretir. JavaScript doğrulaması yalnızca
kullanıcı deneyimi içindir; asıl güvence bu modüldür.
"""
from __future__ import annotations

import re
from datetime import date

MAX_PRICE_KURUS = 100_000_000          # 1.000.000,00 ₺
MAX_QUANTITY = 1_000_000
MAX_THRESHOLD = 100_000
MOVEMENT_TYPES = {"GIRIS": "Stok girişi", "CIKIS": "Stok çıkışı"}

_CODE_RE = re.compile(r"^[A-Z0-9]+(?:-[A-Z0-9]+)*$")
_PRICE_RE = re.compile(r"^\d+(?:[.,]\d{1,2})?$")
_PRICE_THOUSANDS_RE = re.compile(r"^\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?$")
_INT_RE = re.compile(r"^\d+$")


class ValidationError(Exception):
    """Bir veya daha fazla alanda hata. `errors` = {alan_adı: mesaj}."""

    def __init__(self, errors: dict[str, str]):
        super().__init__("; ".join(f"{k}: {v}" for k, v in errors.items()))
        self.errors = errors


class _Collector:
    """Birden fazla alan hatasını toplayıp tek seferde fırlatmak için yardımcı."""

    def __init__(self) -> None:
        self.errors: dict[str, str] = {}

    def run(self, field: str, func, *args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as exc:
            self.errors[field] = str(exc)
            return None

    def raise_if_any(self) -> None:
        if self.errors:
            raise ValidationError(self.errors)


# --- Tekil alan doğrulayıcıları (ValueError fırlatır) -----------------------

def clean_text(value: str | None, label: str, *, min_len: int = 0, max_len: int,
               required: bool = True) -> str:
    text = " ".join((value or "").split())  # baştaki/sondaki ve çoklu boşlukları temizle
    if required and not text:
        raise ValueError(f"{label} zorunludur.")
    if text and len(text) < min_len:
        raise ValueError(f"{label} en az {min_len} karakter olmalıdır.")
    if len(text) > max_len:
        raise ValueError(f"{label} en fazla {max_len} karakter olabilir.")
    return text


def parse_price(value: str | None) -> int:
    """'12,50' / '12.50' / '1.234,50' / '1234' → kuruş (int).

    Nokta, 3 haneli gruplar halindeyse (1.234 / 1.234,50) binlik ayırıcıdır;
    aksi halde tek ayırıcı (virgül ya da nokta) ondalık kabul edilir.
    """
    text = (value or "").replace("₺", "").replace("TL", "").replace(" ", "").strip()
    if not text:
        raise ValueError("Birim fiyat zorunludur.")
    if text.startswith("-"):
        raise ValueError("Birim fiyat negatif olamaz.")
    if _PRICE_THOUSANDS_RE.match(text):
        text = text.replace(".", "").replace(",", ".")
    elif _PRICE_RE.match(text):
        text = text.replace(",", ".")
    else:
        raise ValueError("Birim fiyat geçerli bir tutar olmalıdır (ör. 12,50).")
    whole, _, frac = text.partition(".")
    kurus = int(whole) * 100 + int((frac + "00")[:2])
    if kurus > MAX_PRICE_KURUS:
        raise ValueError("Birim fiyat 1.000.000 ₺'yi aşamaz.")
    return kurus


def parse_int(value: str | None, label: str, *, minimum: int = 0, maximum: int,
              required: bool = True, default: int | None = None) -> int:
    text = (value or "").strip()
    if not text:
        if required:
            raise ValueError(f"{label} zorunludur.")
        return default if default is not None else 0
    if text.startswith("-") and _INT_RE.match(text[1:]):
        raise ValueError(f"{label} negatif olamaz.")
    if not _INT_RE.match(text):
        raise ValueError(f"{label} tam sayı olmalıdır.")
    number = int(text)
    if number < minimum:
        raise ValueError(f"{label} en az {minimum} olmalıdır.")
    if number > maximum:
        raise ValueError(f"{label} en fazla {maximum:,} olabilir.".replace(",", "."))
    return number


def normalize_code(value: str | None) -> str:
    code = (value or "").strip().upper()
    if not code:
        raise ValueError("Ürün kodu zorunludur.")
    if not 3 <= len(code) <= 20:
        raise ValueError("Ürün kodu 3–20 karakter olmalıdır.")
    if not _CODE_RE.match(code):
        raise ValueError("Ürün kodu yalnızca A–Z harf, rakam ve tire içerebilir (ör. KLM-001).")
    return code


def parse_date(value: str | None, *, today: date | None = None) -> str:
    text = (value or "").strip()
    today = today or date.today()
    if not text:
        return today.isoformat()
    try:
        parsed = date.fromisoformat(text)
    except ValueError:
        # Kullanıcı GG.AA.YYYY yazmış olabilir
        match = re.match(r"^(\d{1,2})\.(\d{1,2})\.(\d{4})$", text)
        if not match:
            raise ValueError("İşlem tarihi geçerli bir tarih olmalıdır.") from None
        try:
            parsed = date(int(match[3]), int(match[2]), int(match[1]))
        except ValueError:
            raise ValueError("İşlem tarihi geçerli bir tarih olmalıdır.") from None
    if parsed > today:
        raise ValueError("İşlem tarihi ileri bir tarih olamaz.")
    if parsed.year < 2000:
        raise ValueError("İşlem tarihi 2000 yılından önce olamaz.")
    return parsed.isoformat()


def parse_id(value) -> int:
    """URL/form kaynaklı kimliği doğrular (pozitif tam sayı)."""
    text = str(value if value is not None else "").strip()
    if not _INT_RE.match(text) or int(text) <= 0 or int(text) > 2**62:
        raise ValueError("Geçersiz kayıt seçimi.")
    return int(text)


# --- Form doğrulayıcıları (ValidationError fırlatır) ------------------------

def validate_category_form(form) -> dict:
    c = _Collector()
    data = {
        "ad": c.run("ad", clean_text, form.get("ad"), "Kategori adı", min_len=2, max_len=60),
        "aciklama": c.run("aciklama", clean_text, form.get("aciklama"), "Açıklama",
                          max_len=200, required=False),
    }
    c.raise_if_any()
    return data


def validate_product_form(form, *, creating: bool) -> dict:
    c = _Collector()
    data = {
        "urun_kodu": c.run("urun_kodu", normalize_code, form.get("urun_kodu")),
        "ad": c.run("ad", clean_text, form.get("ad"), "Ürün adı", min_len=2, max_len=120),
        "kategori_id": c.run("kategori_id", _category_id, form.get("kategori_id")),
        "birim_fiyat_kurus": c.run("birim_fiyat", parse_price, form.get("birim_fiyat")),
        "kritik_esik": c.run("kritik_esik", parse_int, form.get("kritik_esik"), "Kritik eşik",
                             maximum=MAX_THRESHOLD),
        "aciklama": c.run("aciklama", clean_text, form.get("aciklama"), "Açıklama",
                          max_len=500, required=False),
    }
    if creating:
        data["acilis_stogu"] = c.run("acilis_stogu", parse_int, form.get("acilis_stogu"),
                                     "Açılış stoğu", maximum=MAX_QUANTITY, required=False,
                                     default=0)
    c.raise_if_any()
    return data


def validate_movement_form(form, *, today: date | None = None) -> dict:
    c = _Collector()
    data = {
        "urun_id": c.run("urun_id", _product_id, form.get("urun_id")),
        "hareket_tipi": c.run("hareket_tipi", _movement_type, form.get("hareket_tipi")),
        "miktar": c.run("miktar", parse_int, form.get("miktar"), "Miktar", minimum=1,
                        maximum=MAX_QUANTITY),
        "islem_tarihi": c.run("islem_tarihi", parse_date, form.get("islem_tarihi"), today=today),
        "aciklama": c.run("aciklama", clean_text, form.get("aciklama"), "Açıklama",
                          max_len=200, required=False),
    }
    c.raise_if_any()
    return data


def _category_id(value) -> int:
    try:
        return parse_id(value)
    except ValueError:
        raise ValueError("Bir kategori seçin.") from None


def _product_id(value) -> int:
    try:
        return parse_id(value)
    except ValueError:
        raise ValueError("Bir ürün seçin.") from None


def _movement_type(value) -> str:
    text = (value or "").strip().upper()
    if text not in MOVEMENT_TYPES:
        raise ValueError("Hareket tipi 'Giriş' veya 'Çıkış' olmalıdır.")
    return text
