"""Depodaki metin dosyalarında karakter kodlaması denetimi.

Kontroller:
- Dosya geçerli UTF-8 mi?  (BAT dosyaları da UTF-8, BOM'suz olmalı)
- UTF-8 BOM var mı?        (Windows araçları bazen ekler; Python/Jinja'da sorun çıkarabilir)
- Mojibake var mı?         (Türkçe harflerin UTF-8 baytlarının cp1252 ile yanlış okunmuş hali)
- Replacement character (U+FFFD) var mı?

Bilinçli örnek içeren satırlar "encoding-check: ignore" işaretiyle hariç tutulur.

Kullanım: python scripts/check_encoding.py   (çıkış kodu 0 = temiz)
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT_SUFFIXES = {".py", ".html", ".css", ".js", ".md", ".sql", ".csv", ".json", ".txt",
                 ".bat", ".ini", ".yml", ".yaml", ".mmd", ".svg", ".gitignore", ".gitattributes"}
SKIP_PARTS = {".venv", ".git", "node_modules", "Dosyalar", "instance", "data/raw", "vendor"}

# Türkçe harflerin UTF-8 baytlarının cp1252/Latin-1 olarak okunmasıyla oluşan diziler
MOJIBAKE = re.compile(  # encoding-check: ignore
    "Ã[\u0080-¿‘-›]"    # ç ö ü Ç Ö Ü â î û …  encoding-check: ignore
    "|Ä[°±Ÿž\u009f\u009e]"   # İ ı Ğ ğ  encoding-check: ignore
    "|Å[Ÿž\u009e\u009f ]"         # Ş ş  encoding-check: ignore
    "|â‚º|â€[\u0099\u009c\u009d“”™]"  # ₺ ’ “ ”  encoding-check: ignore
)

REPLACEMENT_CHAR = chr(0xFFFD)
IGNORE_MARK = "encoding-check: " + "ignore"


def tracked_files() -> list[Path]:
    try:
        out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT,
                             capture_output=True, text=True, encoding="utf-8", check=True).stdout
        paths = [ROOT / line for line in out.splitlines() if line]
    except (OSError, subprocess.CalledProcessError):
        paths = [p for p in ROOT.rglob("*") if p.is_file()]
    result = []
    for path in paths:
        rel = path.relative_to(ROOT).as_posix()
        if any(part in rel.split("/") or rel.startswith(part + "/") for part in SKIP_PARTS):
            continue
        if path.suffix.lower() in TEXT_SUFFIXES or path.name in TEXT_SUFFIXES:
            result.append(path)
    return result


def check_file(path: Path) -> list[str]:
    raw = path.read_bytes()
    problems = []
    if raw.startswith(b"\xef\xbb\xbf"):
        problems.append("UTF-8 BOM içeriyor")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        return [f"geçerli UTF-8 değil (bayt {exc.start})"]
    for number, line in enumerate(text.splitlines(), start=1):
        if IGNORE_MARK in line:
            continue
        if REPLACEMENT_CHAR in line:
            problems.append(f"satır {number}: U+FFFD (bozuk karakter)")
        match = MOJIBAKE.search(line)
        if match:
            problems.append(f"satır {number}: olası mojibake {match.group()!r}")
    return problems


def main() -> int:
    files = tracked_files()
    failures = {p: check_file(p) for p in files}
    failures = {p: issues for p, issues in failures.items() if issues}
    for path, issues in failures.items():
        for issue in issues:
            print(f"{path.relative_to(ROOT)}: {issue}")
    print(f"{len(files)} dosya denetlendi, {len(failures)} dosyada sorun.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
