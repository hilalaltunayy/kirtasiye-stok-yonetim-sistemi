"""Yönetim komutları.

  python manage.py init-db          Şemayı oluşturur (mevcut veriye DOKUNMAZ)
  python manage.py seed             Örnek veriyi yükler (yalnızca veritabanı BOŞSA)
  python manage.py check            Bütünlük denetimi (FK, integrity, stok mutabakatı)
  python manage.py reset --onay     Yedek alır, veritabanını sıfırlar ve örnek veriyi yükler

Veritabanı yolu: STOK_DB_PATH ortam değişkeni veya instance/stok.db
"""
from __future__ import annotations

import argparse
import csv
import shutil
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from app import create_app
from app.database import connect, init_schema
from app.services import category_service, product_service, stock_service
from app.validators.forms import parse_price

ROOT = Path(__file__).resolve().parent
SEED_DIR = ROOT / "data" / "seed"


def _read_csv(name: str) -> list[dict]:
    with (SEED_DIR / name).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _db_path() -> Path:
    return Path(create_app().config["DATABASE"])


def is_empty(conn) -> bool:
    return (conn.execute("SELECT COUNT(*) FROM urunler").fetchone()[0] == 0
            and conn.execute("SELECT COUNT(*) FROM kategoriler").fetchone()[0] == 0)


class SeedError(Exception):
    pass


def validate_seed() -> None:
    """Yüklemeden ÖNCE seed dosyalarını bellekte doğrular.

    Servis transaction'ları kayıt bazında olduğundan, hatalı bir seed yarıda kalıp
    eksik veri bırakabilirdi. Bu ön kontrol, hiçbir şey yazılmadan hatayı yakalar.
    """
    categories = {r["ad"] for r in _read_csv("kategoriler.csv")}
    stock, codes = {}, set()
    for row in _read_csv("urunler.csv"):
        if row["urun_kodu"] in codes:
            raise SeedError(f"Tekrarlanan ürün kodu: {row['urun_kodu']}")
        if row["kategori"] not in categories:
            raise SeedError(f"{row['urun_kodu']}: bilinmeyen kategori {row['kategori']}")
        codes.add(row["urun_kodu"])
        stock[row["urun_kodu"]] = int(row["acilis_stogu"])
    for line, row in enumerate(_read_csv("hareketler.csv"), start=2):
        code, qty = row["urun_kodu"], int(row["miktar"])
        if code not in stock or qty <= 0 or row["hareket_tipi"] not in ("GIRIS", "CIKIS"):
            raise SeedError(f"hareketler.csv satır {line}: geçersiz kayıt")
        stock[code] += qty if row["hareket_tipi"] == "GIRIS" else -qty
        if stock[code] < 0:
            raise SeedError(f"hareketler.csv satır {line}: {code} stoğu negatife düşüyor")


def load_seed(conn, today: date | None = None) -> dict:
    """data/seed/*.csv dosyalarını servis katmanı üzerinden yükler.

    Servisler kullanıldığı için örnek veri de aynı iş kurallarından geçer
    (negatif stok, benzersiz kod, transaction).
    """
    today = today or date.today()
    validate_seed()
    category_ids = {}
    for row in _read_csv("kategoriler.csv"):
        category_ids[row["ad"]] = category_service.create_category(
            conn, {"ad": row["ad"], "aciklama": row["aciklama"]})

    product_ids = {}
    for row in _read_csv("urunler.csv"):
        opening_day = today - timedelta(days=int(row["acilis_gun_once"]))
        product_ids[row["urun_kodu"]] = product_service.create_product(conn, {
            "urun_kodu": row["urun_kodu"], "ad": row["ad"],
            "kategori_id": category_ids[row["kategori"]],
            "birim_fiyat_kurus": parse_price(row["birim_fiyat"]),
            "kritik_esik": int(row["kritik_esik"]), "acilis_stogu": int(row["acilis_stogu"]),
            "aciklama": "",
        }, opening_date=opening_day.isoformat())

    movements = _read_csv("hareketler.csv")
    for row in movements:
        stock_service.record_movement(conn, {
            "urun_id": product_ids[row["urun_kodu"]], "hareket_tipi": row["hareket_tipi"],
            "miktar": int(row["miktar"]),
            "islem_tarihi": (today - timedelta(days=int(row["gun_once"]))).isoformat(),
            "aciklama": row["aciklama"],
        })
    return {"kategori": len(category_ids), "urun": len(product_ids), "hareket": len(movements)}


def cmd_init_db(_args) -> int:
    path = _db_path()   # create_app() şemayı zaten IF NOT EXISTS ile kurar
    print(f"Veritabanı hazır: {path}")
    return 0


def cmd_seed(_args) -> int:
    conn = connect(_db_path())
    try:
        if not is_empty(conn):
            print("Veritabanında kayıt var; örnek veri yüklenmedi (mevcut veri korundu).")
            return 0
        counts = load_seed(conn)
        print(f"Örnek veri yüklendi: {counts['kategori']} kategori, {counts['urun']} ürün, "
              f"{counts['hareket']} stok hareketi (+ açılış hareketleri).")
        return 0
    finally:
        conn.close()


def cmd_check(_args) -> int:
    conn = connect(_db_path())
    try:
        problems = []
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            problems.append(f"integrity_check: {integrity}")
        fk = conn.execute("PRAGMA foreign_key_check").fetchall()
        if fk:
            problems.append(f"foreign_key_check: {len(fk)} hatalı satır")
        for row in product_service.reconcile(conn):
            problems.append(f"{row['urun_kodu']}: stok {row['stok_miktari']}, "
                            f"hareketlerden hesaplanan {row['hesaplanan']}")
        counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]  # sabit tablo adları
                  for t in ("kategoriler", "urunler", "stok_hareketleri")}
        print(f"Kayıtlar: {counts}")
        if problems:
            print("SORUNLAR:\n  " + "\n  ".join(problems))
            return 1
        print("Bütünlük denetimi başarılı: FK, integrity ve stok mutabakatı tutarlı.")
        return 0
    finally:
        conn.close()


def cmd_reset(args) -> int:
    if not args.onay:
        print("Sıfırlama TÜM kayıtları siler. Onaylamak için: python manage.py reset --onay")
        return 2
    if not args.evet:
        answer = input("Tüm veriler silinecek (önce yedek alınır). Devam için SIFIRLA yazın: ")
        if answer.strip() != "SIFIRLA":
            print("İptal edildi.")
            return 2
    path = _db_path()
    if path.exists():
        backup_dir = path.parent / "yedekler"
        backup_dir.mkdir(exist_ok=True)
        backup = backup_dir / f"stok-{datetime.now():%Y%m%d-%H%M%S}.db"
        source = connect(path)
        target = connect(backup)
        source.backup(target)        # WAL dahil tutarlı kopya
        source.close()
        target.close()
        print(f"Yedek alındı: {backup}")
        for suffix in ("", "-wal", "-shm"):
            Path(str(path) + suffix).unlink(missing_ok=True)
    conn = connect(path)
    try:
        init_schema(conn)
        counts = load_seed(conn)
    finally:
        conn.close()
    print(f"Veritabanı sıfırlandı ve örnek veri yüklendi: {counts}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Stok Yönetim Sistemi yönetim komutları")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init-db", help="Şemayı oluştur").set_defaults(func=cmd_init_db)
    sub.add_parser("seed", help="Boş veritabanına örnek veri yükle").set_defaults(func=cmd_seed)
    sub.add_parser("check", help="Bütünlük denetimi").set_defaults(func=cmd_check)
    reset = sub.add_parser("reset", help="Yedekle, sıfırla, örnek veri yükle")
    reset.add_argument("--onay", action="store_true", help="Sıfırlamayı onayla")
    reset.add_argument("--evet", action="store_true", help="Etkileşimli soruyu atla")
    reset.set_defaults(func=cmd_reset)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
