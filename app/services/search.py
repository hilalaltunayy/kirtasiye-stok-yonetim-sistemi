"""Türkçe duyarlı, çok alanlı arama ve sıralama yardımcıları.

Algoritma (docs/ARCHITECTURE.md §4):
1. normalize(): Türkçe büyük/küçük harf + aksan katlama  →  "KÂĞIT" == "kağıt" == "kagit"
2. tokenize(): sorguyu kelimelere böl; her kelime bir "token"
   (ünsüz yumuşaması desteklenir: "kağıt" araması "kâğıdı" kelimesini de bulur)
3. Her token kaydın EN AZ BİR alanında geçmeli (VE mantığı)
4. Skor = Σ (alan ağırlığı × eşleşme kalitesi); tam kelime > kelime başı > kelime içi
5. Hiç sonuç yoksa yaklaşık (fuzzy) eşleşme denenir: "kalemtras" → "kalemtıraş"
"""
from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher
from typing import Callable, Iterable, Sequence, TypeVar

T = TypeVar("T")

# Türkçe'ye özgü harfleri ASCII karşılığına indir
_FOLD_TABLE = str.maketrans({
    "ı": "i", "ğ": "g", "ü": "u", "ş": "s", "ö": "o", "ç": "c",
    "â": "a", "î": "i", "û": "u",
})
_NON_WORD = re.compile(r"[^\w.,:/-]+", re.UNICODE)
_SPLIT = re.compile(r"[\s/:-]+")

MAX_QUERY_LENGTH = 100
MAX_TOKENS = 8
FUZZY_MIN_RATIO = 0.8
FUZZY_MIN_LENGTH = 4

# Eşleşme kaliteleri
EXACT_WORD, WORD_PREFIX, SUBSTRING, FUZZY = 3.0, 2.0, 1.0, 0.6


def turkish_lower(text: str) -> str:
    """Python'un lower() fonksiyonu 'I' → 'i' yapar; Türkçe'de 'I' → 'ı', 'İ' → 'i' olmalıdır."""
    return text.replace("İ", "i").replace("I", "ı").lower()


def turkish_upper(text: str) -> str:
    return text.replace("i", "İ").replace("ı", "I").upper()


def normalize(text: str | None) -> str:
    """Arama için katlanmış metin: küçük harf, aksansız, tek boşluklu."""
    if not text:
        return ""
    folded = turkish_lower(str(text)).translate(_FOLD_TABLE)
    # Diğer aksanlı harfler (é, à …) → temel harf
    folded = "".join(ch for ch in unicodedata.normalize("NFKD", folded)
                     if not unicodedata.combining(ch))
    folded = _NON_WORD.sub(" ", folded)
    return " ".join(folded.split())


def tokenize(query: str | None) -> list[str]:
    """Sorguyu benzersiz token listesine çevirir (sırayı korur)."""
    tokens: list[str] = []
    for token in normalize((query or "")[:MAX_QUERY_LENGTH]).split():
        token = token.strip(".,")
        if token and token not in tokens:
            tokens.append(token)
    return tokens[:MAX_TOKENS]


# Türkçe ünsüz yumuşaması: "kâğıt" → "kâğıdı", "kitap" → "kitabı", "renk" → "rengi"
_SOFTENING = {"t": "d", "p": "b", "k": "g", "c": "c"}


def _soft_stem(token: str) -> str | None:
    if len(token) >= 4 and token[-1] in _SOFTENING and token[-1] != _SOFTENING[token[-1]]:
        return token[:-1] + _SOFTENING[token[-1]]
    return None


def _token_quality(token: str, field: str, words: Sequence[str]) -> float:
    if token in words:
        return EXACT_WORD
    if any(w.startswith(token) for w in words):
        return WORD_PREFIX
    soft = _soft_stem(token)
    if soft and any(w.startswith(soft) for w in words):
        return WORD_PREFIX
    if token in field and not _is_number(token):
        # "8" araması "181,00" içinde eşleşmesin: sayılar yalnızca tam/önek eşleşir
        return SUBSTRING
    return 0.0


def _is_number(token: str) -> bool:
    return token.replace(",", "").replace(".", "").isdigit()


def _fuzzy_quality(token: str, words: Sequence[str]) -> float:
    if len(token) < FUZZY_MIN_LENGTH:
        return 0.0
    for word in words:
        if abs(len(word) - len(token)) <= 2 and \
                SequenceMatcher(None, token, word).ratio() >= FUZZY_MIN_RATIO:
            return FUZZY
    return 0.0


def score(tokens: Sequence[str], fields: Sequence[tuple[str, float]], *,
          fuzzy: bool = False, phrase: str = "") -> float | None:
    """Kaydın skorunu döndürür; bir token hiçbir alanda yoksa None.

    fields: [(normalize edilmiş alan metni, ağırlık), ...]
    """
    prepared = [(text, weight, _SPLIT.split(text)) for text, weight in fields if text]
    total = 0.0
    for token in tokens:
        best = 0.0
        for text, weight, words in prepared:
            quality = _token_quality(token, text, words)
            if not quality and fuzzy:
                quality = _fuzzy_quality(token, words)
            best = max(best, quality * weight)
        if best == 0.0:
            return None
        total += best
    # Sorgunun tamamı bir alanla birebir aynıysa (ör. ürün kodu) en üste taşı
    if phrase and any(text == phrase for text, _, _ in prepared):
        total += 100.0
    return total


def rank(records: Iterable[T], query: str | None,
         fields_of: Callable[[T], Sequence[tuple[str, float]]]) -> list[T]:
    """Kayıtları sorguya göre filtreler ve ilgililiğe göre sıralar.

    Boş sorguda kayıtlar olduğu gibi döner. Eşit skorda orijinal sıra korunur.
    """
    items = list(records)
    tokens = tokenize(query)
    if not tokens:
        return items
    phrase = " ".join(tokens)
    for fuzzy in (False, True):
        scored = []
        for index, item in enumerate(items):
            s = score(tokens, fields_of(item), fuzzy=fuzzy, phrase=phrase)
            if s is not None:
                scored.append((-s, index, item))
        if scored:
            scored.sort(key=lambda t: (t[0], t[1]))
            return [item for _, _, item in scored]
    return []


# --- Türkçe alfabetik sıralama ----------------------------------------------
_TR_ALPHABET = "abcçdefgğhıijklmnoöprsştuüvwxyz"
_TR_ORDER = {ch: i for i, ch in enumerate(_TR_ALPHABET)}


def turkish_sort_key(text: str | None) -> tuple:
    """SQLite ve Python varsayılan sıralaması 'Ç', 'Ş', 'Ü' harflerini Z'den sonra koyar.
    Bu anahtar Türk alfabesi sırasını uygular (rakamlar harflerden önce)."""
    key = []
    for ch in turkish_lower(text or ""):
        if ch in _TR_ORDER:
            key.append((1, _TR_ORDER[ch]))
        elif ch.isdigit():
            key.append((0, ord(ch)))
        else:
            base = normalize(ch)
            key.append((1, _TR_ORDER[base]) if base in _TR_ORDER else (2, ord(ch)))
    return tuple(key)
