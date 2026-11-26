"""Kurulum betiklerinin kabul ettiği Python sürümü ile CI'da doğrulanan sürümler tutarlı mı?

RC2 denetimi: KURULUM.bat Python 3.10'u kabul ediyordu, ancak sabitlenmiş coverage 7.17.5
Python ≥ 3.11 gerektirdiği için TEST_ET.bat 3.10'da bağımlılık kurulumunda başarısız oluyordu
(GitHub Actions, Python 3.10 işi).
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "tests.yml"
MIN_SUPPORTED = (3, 11)


def test_installer_minimum_python_matches_ci():
    bat = (ROOT / "KURULUM.bat").read_text(encoding="utf-8")
    versions = re.search(r"for %%V in \(([\d. ]+)\)", bat).group(1).split()
    assert all(tuple(map(int, v.split("."))) >= MIN_SUPPORTED for v in versions), versions
    gate = re.search(r"sys\.version_info >= \((\d+), (\d+)\)", bat)
    assert (int(gate.group(1)), int(gate.group(2))) == MIN_SUPPORTED


# Teslim paketinde .github klasörü yoktur (yalnızca depoda) — paketteki TEST_ET.bat bu yüzden atlar.
@pytest.mark.skipif(not WORKFLOW.exists(), reason="CI iş akışı yalnızca depoda bulunur")
def test_ci_matrix_includes_minimum_python():
    workflow = WORKFLOW.read_text(encoding="utf-8")
    matrix = re.search(r'python: \[([^\]]+)\]', workflow).group(1)
    tested = {tuple(map(int, v.strip(' "').split("."))) for v in matrix.split(",")}
    assert MIN_SUPPORTED in tested, "en küçük desteklenen sürüm CI'da test edilmeli"


def test_user_facing_docs_state_same_minimum():
    expected = f"{MIN_SUPPORTED[0]}.{MIN_SUPPORTED[1]}"
    for rel in ("README.md", "scripts/release/ONCE_BENI_OKU.txt", "docs/guide/baslangic_rehberi.html"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "3.10" not in text, f"{rel}: desteklenmeyen 3.10 ifadesi"
        assert expected in text, rel
