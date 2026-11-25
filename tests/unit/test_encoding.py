"""Karakter kodlaması: depo dosyaları, Türkçe dönüşümler, JSON/CSV çıktıları."""
import csv
import io
import json

from scripts.check_encoding import MOJIBAKE, REPLACEMENT_CHAR, check_file, tracked_files


def test_repository_files_are_clean_utf8():
    problems = {str(p): check_file(p) for p in tracked_files()}
    problems = {k: v for k, v in problems.items() if v}
    assert problems == {}


def test_mojibake_detector_catches_common_patterns():
    samples = ["kÃ¢ÄŸÄ±t", "ÅŸeker", "Ã¼rÃ¼n", "Ä°stanbul", "12,50 â‚º"]  # encoding-check: ignore
    for broken in samples:
        assert MOJIBAKE.search(broken), broken
    for clean in ["kâğıt", "şeker", "ürün", "İstanbul", "12,50 ₺", "Résumé"]:
        assert not MOJIBAKE.search(clean), clean


def test_mojibake_roundtrip_simulation():
    # UTF-8 metnin cp1252 ile yanlış okunması tam olarak bu dedektörün yakaladığı şeydir
    broken = "Çıkış Şişe Öğün".encode("utf-8").decode("cp1252", errors="replace")
    assert MOJIBAKE.search(broken)


def test_seed_csv_files_are_utf8_and_turkish(tmp_path):
    from manage import SEED_DIR
    for name in ("kategoriler.csv", "urunler.csv", "hareketler.csv"):
        text = (SEED_DIR / name).read_text(encoding="utf-8")
        assert REPLACEMENT_CHAR not in text and not MOJIBAKE.search(text)
    names = [r["ad"] for r in csv.DictReader(io.StringIO(
        (SEED_DIR / "urunler.csv").read_text(encoding="utf-8")))]
    assert any(ch in "".join(names) for ch in "ğışçöüİ")


def test_json_dumps_keep_turkish():
    assert json.dumps({"ad": "Kâğıt"}, ensure_ascii=False) == '{"ad": "Kâğıt"}'
