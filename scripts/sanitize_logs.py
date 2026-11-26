"""Test kanıt dosyalarındaki yerel mutlak yolları (kullanıcı adı içerir) göreli hale getirir.

Kullanım: python scripts/sanitize_logs.py docs/audit/final_pytest.txt docs/audit/junit.xml …
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = Path.home()


def sanitize(text: str) -> str:
    for base, label in ((ROOT, "<proje>"), (HOME, "%USERPROFILE%")):
        for variant in {str(base), str(base).replace("\\", "/"), str(base).replace("\\", "\\\\")}:
            text = text.replace(variant, label)
    # Konsol kod sayfası nedeniyle bozulmuş biçimde yazılmış ev dizini (C:\Users\<ad>…)
    text = re.sub(r"[A-Z]:\\?Users\\?[^\\/\s\"']+", "%USERPROFILE%", text)
    text = re.sub(r"[A-Z]:/Users/[^/\s\"']+", "%USERPROFILE%", text)
    user = os.environ.get("USERNAME", "")
    return text.replace(user, "<kullanıcı>") if len(user) > 3 else text


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        path = Path(arg)
        path.write_text(sanitize(path.read_text(encoding="utf-8", errors="replace")), encoding="utf-8")
        print("temizlendi:", path)
