"""Teslim paketi (ZIP) üretir ve içeriğini denetler.

Adımlar:
 1. Raporlar: scripts/build_reports.py → scripts/docx_to_pdf.ps1 (Word) → meta veri temizliği
 2. Başlangıç rehberi: scripts/build_guide.py
 3. Paket klasörü: yalnızca git'te izlenen dosyalar (müşteri belgeleri, veritabanı, .venv,
    ham veri seti git dışında olduğundan pakete giremez) + üretilen raporlar
 4. ZIP + denetim: yasak yol, kişisel ad, gizli anahtar, iç içe ZIP taraması

Kullanım: python scripts/build_release.py [--surum 1.0.0-rc.2] [--rapor-yok]
Ön koşul: docs/audit/junit.xml ve coverage.json güncel (pytest --junitxml … --cov-report=json:…)
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
PACKAGE_NAME = "Kirtasiye_Stok_Yonetim_Sistemi"

FORBIDDEN = [r"(^|/)Dosyalar/", r"(^|/)\.git/", r"(^|/)\.venv/", r"(^|/)instance/", r"\.db$",
             r"(^|/)data/raw/", r"secret_key", r"\.env$", r"__pycache__", r"\.pyc$", r"\.zip$",
             r"(^|/)\.claude/", r"(^|/)htmlcov/"]
# Kişisel adlar düz metinde tutulmaz; yalnızca karşılaştırma özeti (SHA-1 ilk 10 hane) saklanır.
PRIVATE_NAME_HASHES = {"0c085f37a1","706bae156e","7ff6e93f08","8b49c7a4bf","ce1be04df6","e80dce6eb1"}


def run(cmd: list[str]) -> None:
    print("  $", " ".join(cmd[:4]), "…")
    subprocess.run(cmd, cwd=ROOT, check=True, env={**os.environ, "PYTHONUTF8": "1"})


def scrub_docx(path: Path) -> None:
    """Word kaydederken 'son değiştiren' alanına kullanıcı adını yazar; teslim için temizlenir."""
    from docx import Document
    doc = Document(str(path))
    props = doc.core_properties
    props.author = "[Öğrenci adı]"
    props.last_modified_by = ""
    props.revision = 1
    doc.save(str(path))
    # app.xml: şirket/yönetici alanları
    with zipfile.ZipFile(path) as zin:
        items = {n: zin.read(n) for n in zin.namelist()}
    app = items.get("docProps/app.xml", b"").decode("utf-8")
    app = re.sub(r"<Company>.*?</Company>", "<Company></Company>", app)
    app = re.sub(r"<Manager>.*?</Manager>", "", app)
    items["docProps/app.xml"] = app.encode("utf-8")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zout:
        for name, data in items.items():
            zout.writestr(name, data)


def build_documents(stage: Path) -> None:
    reports = stage / "Raporlar"
    run([sys.executable, "scripts/build_reports.py", str(reports)])
    run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
         "scripts/docx_to_pdf.ps1", str(reports)])
    for docx in reports.glob("*.docx"):
        scrub_docx(docx)
    run([sys.executable, "scripts/build_guide.py", str(stage / "BASLANGIC_REHBERI.pdf")])
    run([sys.executable, "scripts/build_guide.py", str(reports / "Sunum_Anlatim_ve_Demo_Rehberi.pdf"),
         str(ROOT / "docs/guide/sunum_anlatim_ve_demo_rehberi.html")])
    run([sys.executable, "scripts/build_dataset_workbook.py",
         str(reports / "Veri_Setleri" / "Ornek_Isletme_Verileri.xlsx")])
    run([sys.executable, "scripts/build_presentation.py", str(reports / "Web_Proje_Sunumu.pptx")])
    run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
         "scripts/pptx_to_pdf.ps1", str(reports / "Web_Proje_Sunumu.pptx")])

    tests = reports / "Test_Sonuclari"
    tests.mkdir()
    for name in ("final_pytest.txt", "junit.xml"):
        shutil.copy2(ROOT / "docs/audit" / name, tests / name)
    shutil.copy2(ROOT / "docs/TEST_REPORT.md", tests / "TEST_REPORT.md")
    diagrams = reports / "Diyagramlar"
    for sub, pattern, source in (("PNG", "*.png", "docs/diagrams/rendered"), ("SVG", "*.svg", "docs/diagrams/rendered"),
                                 ("Kaynak_Mermaid", "*.mmd", "docs/diagrams")):
        (diagrams / sub).mkdir(parents=True)
        for item in (ROOT / source).glob(pattern):
            shutil.copy2(item, diagrams / sub / item.name)
    run([sys.executable, "scripts/build_diagram_book.py", str(diagrams / "Teknik_Diyagramlar.pdf")])
    shots = reports / "Ekran_Goruntuleri"
    shots.mkdir()
    for jpg in sorted((ROOT / "docs/screenshots").glob("*.jpg")):
        if jpg.name.startswith(("1440x900-", "390x844-")):        # rapor için seçilmiş alt küme
            shutil.copy2(jpg, shots / jpg.name)
    # Sunum ekran görüntüleri pakette docs/screenshots/sunum/ altındadır (kopya oluşturulmaz)


def tracked_files() -> list[str]:
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True,
                         encoding="utf-8", check=True).stdout
    return [line for line in out.splitlines() if line and not line.startswith(".github/")]


def assemble(version: str, with_documents: bool) -> Path:
    stage_root = DIST / "build"
    shutil.rmtree(stage_root, ignore_errors=True)
    stage = stage_root / PACKAGE_NAME
    stage.mkdir(parents=True)
    for rel in tracked_files():
        target = stage / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, target)
    readme = (ROOT / "scripts/release/ONCE_BENI_OKU.txt").read_text(encoding="utf-8")
    # UTF-8 (BOM'suz) + CRLF: Windows 10+ Not Defteri doğru açar. BOM, paketteki kodlama
    # denetimini (TEST_ET.bat) başarısız kılıyordu — final denetimde bulundu.
    (stage / "ONCE_BENI_OKU.txt").write_bytes(
        readme.replace("{VERSION}", version).replace("\n", "\r\n").encode("utf-8"))
    if with_documents:
        build_documents(stage)
    return stage


def make_zip(stage: Path, version: str) -> Path:
    base, _, pre = version.partition("-")                    # "1.0.0-rc.2" → v1.0_RC2
    tag = pre.replace("rc.", "RC").replace(".", "") if pre else "FINAL"
    name = f"Kirtasiye_Stok_Yonetim_Sistemi_v{base.rsplit('.', 1)[0]}_{tag}.zip"
    target = DIST / name
    target.unlink(missing_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in sorted(stage.rglob("*")):
            if path.is_file():
                zf.write(path, path.relative_to(stage.parent).as_posix())
    return target


def _name_hits(text: str) -> set[str]:
    words = set(re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşü]{4,}", text.lower()))
    return {w for w in words if hashlib.sha1(w.encode("utf-8")).hexdigest()[:10] in PRIVATE_NAME_HASHES}


def audit(zip_path: Path) -> list[str]:
    problems = []
    with zipfile.ZipFile(zip_path) as zf:
        names = zf.namelist()
        for name in names:
            rel = name.split("/", 1)[1] if "/" in name else name
            if any(re.search(p, rel) for p in FORBIDDEN):
                problems.append(f"yasak dosya: {name}")
            data = zf.read(name)
            blobs = [data]
            if name.endswith((".docx", ".pptx", ".xlsx")):
                with zipfile.ZipFile(__import__("io").BytesIO(data)) as inner:
                    blobs = [inner.read(n) for n in inner.namelist() if n.endswith(".xml")]
            if name.endswith(".pdf"):            # meta veri: düz metin veya UTF-16BE dizgeler
                blobs = [data.decode("latin-1").encode("utf-8"),
                         data.decode("utf-16-be", errors="ignore").encode("utf-8")]
            for blob in blobs:
                text = blob.decode("utf-8", errors="ignore")
                if _name_hits(text):
                    problems.append(f"kişisel ad: {name}")
                    break
                if re.search(r"gh[opsu]_[A-Za-z0-9]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY", text):
                    problems.append(f"gizli anahtar benzeri: {name}")
                    break
        required = ["ONCE_BENI_OKU.txt", "KURULUM.bat", "BASLAT.bat", "TEST_ET.bat", "requirements.txt",
                    "run.py", "manage.py", "app/schema.sql", "data/seed/urunler.csv",
                    "app/static/fonts/manrope-latin-wght-normal.woff2", "BASLANGIC_REHBERI.pdf",
                    "Raporlar/Web_Proje_Nihai_Rapor_Kisa.docx", "Raporlar/Web_Proje_Nihai_Rapor_Kisa.pdf",
                    "Raporlar/Web_Proje_Detayli_Teknik_Rapor.docx", "Raporlar/Web_Proje_Detayli_Teknik_Rapor.pdf",
                    "Raporlar/Web_Proje_Sunumu.pptx", "Raporlar/Web_Proje_Sunumu.pdf",
                    "Raporlar/Sunum_Anlatim_ve_Demo_Rehberi.pdf",
                    "Raporlar/Veri_Setleri/Ornek_Isletme_Verileri.xlsx",
                    "Raporlar/Diyagramlar/Teknik_Diyagramlar.pdf"]
        present = {n.split("/", 1)[1] for n in names if "/" in n}
        problems += [f"eksik: {r}" for r in required if r not in present]
    return problems


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--surum", default="1.0.0-rc.2")
    parser.add_argument("--rapor-yok", action="store_true", help="Raporları üretme (hızlı deneme)")
    args = parser.parse_args()
    stage = assemble(args.surum, not args.rapor_yok)
    zip_path = make_zip(stage, args.surum)
    problems = audit(zip_path)
    # Paket klasöründe (git yok) kodlama denetimi: teslim edilen TEST_ET.bat bununla başlar
    check = subprocess.run([sys.executable, str(stage / "scripts" / "check_encoding.py")], cwd=stage,
                           capture_output=True, text=True, encoding="utf-8",
                           env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    if check.returncode != 0:
        problems.append("paket kodlama denetimi: " + check.stdout.strip().replace("\n", " | "))
    with zipfile.ZipFile(zip_path) as zf:
        count = len(zf.namelist())
    size = zip_path.stat().st_size
    print(f"\nPaket: {zip_path}\nDosya sayısı: {count} · Boyut: {size / 1_048_576:.2f} MB")
    print("SHA-256:", hashlib.sha256(zip_path.read_bytes()).hexdigest())
    if problems:
        print("SORUNLAR:\n  " + "\n  ".join(problems))
        return 1
    print("Denetim: yasak dosya yok, kişisel ad yok, gizli anahtar yok, zorunlu dosyalar mevcut.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
