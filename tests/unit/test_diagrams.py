"""Diyagram çıktıları: her Mermaid kaynağının taşınabilir SVG'si ve yüksek çözünürlüklü PNG'si var."""
import re
import struct
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SOURCES = sorted((ROOT / "docs" / "diagrams").glob("*.mmd"))
RENDERED = ROOT / "docs" / "diagrams" / "rendered"
SVG_NS = "{http://www.w3.org/2000/svg}"


def png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()[:24]
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", data[16:24])


def test_every_source_is_rendered():
    assert len(SOURCES) >= 8
    for src in SOURCES:
        assert (RENDERED / f"{src.stem}.svg").exists(), src.stem
        assert (RENDERED / f"{src.stem}.png").exists(), src.stem


@pytest.mark.parametrize("src", SOURCES, ids=lambda p: p.stem)
def test_svg_is_portable(src):
    text = (RENDERED / f"{src.stem}.svg").read_text(encoding="utf-8")
    root = ET.fromstring(text.split("\n", 1)[1] if text.startswith("<?xml") else text)   # geçerli XML
    assert root.tag == f"{SVG_NS}svg"
    assert re.match(r"[\d.\-]+ [\d.\-]+ [\d.]+ [\d.]+", root.get("viewBox", ""))
    assert float(root.get("width")) > 0 and float(root.get("height")) > 0
    assert "<foreignObject" not in text, "HTML etiketi: Word/PowerPoint uyumsuz"
    assert not re.search(r'(href|src)="https?://', text), "harici kaynak bağımlılığı"
    assert chr(0xFFFD) not in text
    # kaynaktaki Türkçe metin SVG'de aynen yer alır
    turkish = re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşü]*[ÇĞİÖŞÜçğıöşü][A-Za-zÇĞİÖŞÜçğıöşü]*",
                         re.sub(r"%%.*", "", src.read_text(encoding="utf-8")))
    if turkish:
        assert any(word in text for word in turkish), src.stem


@pytest.mark.parametrize("src", SOURCES, ids=lambda p: p.stem)
def test_png_is_high_resolution(src):
    width, height = png_size(RENDERED / f"{src.stem}.png")
    assert width >= 2400, (src.stem, width)
