"""Arama normalizasyonu, Türkçe dönüşümler ve ilgililik sıralaması."""
import pytest

from app.services import search


@pytest.mark.parametrize("raw,expected", [
    ("KÂĞIT", "kagit"), ("kâğıt", "kagit"), ("Kağıt", "kagit"), ("kagit", "kagit"),
    ("İSTANBUL", "istanbul"), ("ISPARTA", "isparta"), ("ışık", "isik"),
    ("ŞÖĞÜÇ", "soguc"), ("Résumé", "resume"), ("  çok   boşluk ", "cok bosluk"),
    ("Zarf (No:10)", "zarf no:10"), (None, ""),
])
def test_normalize(raw, expected):
    assert search.normalize(raw) == expected


def test_turkish_case_mapping():
    assert search.turkish_lower("IŞIK İĞNE") == "ışık iğne"
    assert search.turkish_upper("ışık iğne") == "IŞIK İĞNE"
    # Python'un varsayılanı Türkçe için yanlıştır — bu yüzden özel fonksiyon var
    assert "I".lower() == "i" and search.turkish_lower("I") == "ı"


def test_tokenize_dedupes_and_limits():
    assert search.tokenize("Kalem kalem KALEM defter") == ["kalem", "defter"]
    assert len(search.tokenize(" ".join(f"t{i}" for i in range(20)))) == search.MAX_TOKENS
    assert search.tokenize("   ") == []
    assert search.tokenize("12,50.") == ["12,50"]


RECORDS = [
    {"ad": "Fotokopi Kâğıdı", "kod": "PA-001", "kategori": "Defter ve Kâğıt"},
    {"ad": "Kâğıt Ataş", "kod": "FA-002", "kategori": "Ofis Gereçleri"},
    {"ad": "Kurşun Kalem", "kod": "AR-003", "kategori": "Kalem ve Yazım Araçları"},
    {"ad": "Elektrikli Kalemtıraş", "kod": "AR-004", "kategori": "Kalem ve Yazım Araçları"},
    {"ad": "Spiralli Defter", "kod": "PA-005", "kategori": "Defter ve Kâğıt"},
]


def fields(r):
    return [(search.normalize(r["ad"]), 3.0), (search.normalize(r["kod"]), 3.0),
            (search.normalize(r["kategori"]), 1.0)]


def names(query):
    return [r["ad"] for r in search.rank(RECORDS, query, fields)]


def test_accent_insensitive_both_ways():
    assert names("kagit") == names("kâğıt") == names("KAĞIT")


def test_exact_word_ranks_above_partial_and_category():
    result = names("kagit")
    # "Kâğıt Ataş" adında tam kelime (3×3); "Fotokopi Kâğıdı" adda yumuşamalı önek (3×2)
    assert result[0] == "Kâğıt Ataş"
    assert result[1] == "Fotokopi Kâğıdı"
    assert set(result) == {"Kâğıt Ataş", "Fotokopi Kâğıdı", "Spiralli Defter"}


def test_prefix_beats_substring():
    result = names("kalem")
    assert result[0] == "Kurşun Kalem"            # tam kelime
    assert result[1] == "Elektrikli Kalemtıraş"   # kelime başı


def test_consonant_softening():
    # "kağıt" → "Kâğıdı" (t→d), kelime başı eşleşmesi sayılır
    assert "Fotokopi Kâğıdı" in names("kagit")
    assert search._soft_stem("kitap") == "kitab" and search._soft_stem("renk") == "reng"
    assert search._soft_stem("kat") is None          # çok kısa kelimelerde uygulanmaz


def test_multi_word_query_requires_all_tokens():
    assert names("kalem kursun") == ["Kurşun Kalem"]
    assert names("kalem defter") == []


def test_exact_code_match_first():
    assert names("ar-004")[0] == "Elektrikli Kalemtıraş"


def test_fuzzy_fallback_only_when_no_exact_results():
    assert names("kalemtras") == ["Elektrikli Kalemtıraş"]   # 'ı' ve 'ş' eksik yazım
    assert names("spirali")[0] == "Spiralli Defter"          # tek harf eksik


def test_no_results_and_empty_query():
    assert names("zımba") == []
    assert names("") == [r["ad"] for r in RECORDS]   # boş sorgu filtrelemez


def test_turkish_sort_key_orders_alphabet():
    words = ["Zarf", "Çanta", "Cetvel", "Şerit", "Silgi", "Ünlü", "Uç", "ıhlamur", "İğne", "1. Defter"]
    ordered = sorted(words, key=search.turkish_sort_key)
    assert ordered == ["1. Defter", "Cetvel", "Çanta", "ıhlamur", "İğne", "Silgi", "Şerit",
                       "Uç", "Ünlü", "Zarf"]
