"""Ham Superstore dosyasından örnek (seed) veri üretir.

Girdi : data/raw/Sample - Superstore.xls   (git dışı, Tableau Public'ten indirilir)
        data/seed/urun_secimi.csv          (elle seçilen ürünler + Türkçe adlar + fiyat aralığı)
Çıktı : data/seed/urunler.csv              (kaynaktan türetilmiş + sentetik alanlar)
        data/seed/hareketler.csv           (sentetik stok hareketleri, göreli gün)
        data/seed/seed_meta.json           (kaynak özeti ve üretim parametreleri)

Aynı girdilerle her çalıştırmada birebir aynı çıktı üretilir (sabit RNG tohumu).
Ayrıntılı açıklama: docs/DATA_TRANSFORMATION.md

Kullanım:  python scripts/prepare_seed_data.py [ham_dosya_yolu]
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DEFAULT = ROOT / "data" / "raw" / "Sample - Superstore.xls"
SEED_DIR = ROOT / "data" / "seed"

RNG_SEED = 20261126
HISTORY_DAYS = 60            # Açılış stoğu bugünden 60 gün önce
SOURCE_DAYS = 4 * 365        # Kaynaktaki sipariş aralığı ≈ 4 yıl (2023–2026)
DEMAND_SCALE = 30            # Kaynaktaki 4 yıllık talebi küçük dükkân günlük talebine ölçekler
SALE_DAY_PROB = 0.30         # Bir ürün için bir günde satış kaydı oluşma olasılığı
LATE_WINDOW = 12             # Son 12 günde tedarik daha seyrek (kritik ürünler oluşsun diye)

SUBCATEGORY_CODES = {
    "Art": "AR", "Paper": "PA", "Binders": "BI", "Storage": "ST",
    "Fasteners": "FA", "Supplies": "SU", "Labels": "LA", "Envelopes": "EN",
}


def read_superstore(path: Path) -> list[dict]:
    import xlrd  # yalnızca bu script için gerekli (requirements-dev.txt)

    sheet = xlrd.open_workbook(str(path)).sheet_by_name("Orders")
    header = sheet.row_values(0)
    return [dict(zip(header, sheet.row_values(i))) for i in range(1, sheet.nrows)]


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def poisson(rng: random.Random, lam: float) -> int:
    """Knuth algoritması — küçük λ değerleri için yeterli."""
    limit, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def round_price(value: float) -> str:
    """Fiyatı 0,50 TL adımlarına yuvarlar ve '123.50' biçiminde döndürür."""
    return f"{round(value * 2) / 2:.2f}"


def main(raw_path: Path) -> int:
    if not raw_path.exists():
        print(f"HATA: Ham veri bulunamadı: {raw_path}\n"
              "İndirme: https://public.tableau.com/app/sample-data/sample_-_superstore.xls")
        return 1

    rows = read_superstore(raw_path)
    office = [r for r in rows if r["Category"] == "Office Supplies"]

    # Kaynakta aynı Product ID birden fazla ürün adına bağlı olabiliyor (veri kalitesi
    # sorunu). Bu nedenle istatistikler (ID, ad) çifti üzerinden toplanır.
    quantity: Counter = Counter()
    orders: Counter = Counter()
    subcat: dict[str, str] = {}
    names_by_id: dict[str, set] = defaultdict(set)
    for r in office:
        key = (r["Product ID"], " ".join(r["Product Name"].split()))  # \xa0 → boşluk
        quantity[key] += int(r["Quantity"])
        orders[key] += 1
        subcat[r["Product ID"]] = r["Sub-Category"]
        names_by_id[r["Product ID"]].add(key[1])
    ambiguous_ids = sum(1 for v in names_by_id.values() if len(v) > 1)

    with (SEED_DIR / "urun_secimi.csv").open(encoding="utf-8", newline="") as fh:
        selection = list(csv.DictReader(fh))

    rng = random.Random(RNG_SEED)
    products, movements = [], []
    for sel in selection:
        pid = sel["kaynak_urun_id"]
        candidates = sorted(n for n in names_by_id.get(pid, ()) if sel["kaynak_ad_ipucu"] in n)
        if len(candidates) != 1:
            print(f"HATA: {pid} için tek bir kaynak adı belirlenemedi: {candidates}")
            return 1
        source_name = candidates[0]
        key = (pid, source_name)

        # --- Sentetik alanlar -------------------------------------------------
        daily_demand = quantity[key] / SOURCE_DAYS * DEMAND_SCALE
        threshold = max(3, round(daily_demand * 10))
        opening = round(daily_demand * 30) + rng.randint(5, 15)
        price = round_price(rng.uniform(float(sel["fiyat_min_tl"]), float(sel["fiyat_max_tl"])))
        code = f"{SUBCATEGORY_CODES[subcat[pid]]}-{pid[-5:]}"

        stock = opening
        for days_ago in range(HISTORY_DAYS - 1, -1, -1):
            # Tedarik: stok eşik altındaysa tedarikçi teslimatı gelebilir
            restock_prob = 0.15 if days_ago < LATE_WINDOW else 0.45
            if stock <= threshold and rng.random() < restock_prob:
                qty = max(5, int(math.ceil((threshold * 3 - stock) / 5.0)) * 5)
                movements.append((code, "GIRIS", qty, days_ago, "Tedarikçi teslimatı"))
                stock += qty
            # Satış: birkaç günlük satış tek kayıtta toplanır
            if stock > 0 and rng.random() < SALE_DAY_PROB:
                qty = min(stock, max(1, poisson(rng, daily_demand / SALE_DAY_PROB)))
                note = "Kurumsal sipariş" if qty >= threshold else "Perakende satış"
                movements.append((code, "CIKIS", qty, days_ago, note))
                stock -= qty

        products.append({
            "urun_kodu": code,
            "ad": sel["urun_adi_tr"],
            "kategori": sel["kategori"],
            "birim_fiyat": price,
            "kritik_esik": threshold,
            "acilis_stogu": opening,
            "acilis_gun_once": HISTORY_DAYS,
            "kaynak_urun_id": pid,
            "kaynak_urun_adi": source_name,
            "kaynak_alt_kategori": subcat[pid],
            "kaynak_toplam_adet": quantity[key],
            "kaynak_siparis_sayisi": orders[key],
            "son_stok_beklenen": stock,
        })

    with (SEED_DIR / "urunler.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(products[0].keys()))
        writer.writeheader()
        writer.writerows(products)

    # eski → yeni. Kararlı sıralama: aynı gün içindeki simülasyon sırası (önce tedarik,
    # sonra satış) korunur. Alfabetik sıralama CIKIS kaydını GIRIS önüne alıp negatif
    # stok üretiyordu (bkz. PROJECT_LOG 26.11.2026).
    movements.sort(key=lambda m: -m[3])
    with (SEED_DIR / "hareketler.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["urun_kodu", "hareket_tipi", "miktar", "gun_once", "aciklama"])
        writer.writerows(movements)

    critical = sum(1 for p in products if p["son_stok_beklenen"] <= p["kritik_esik"])
    out_of_stock = sum(1 for p in products if p["son_stok_beklenen"] == 0)
    meta = {
        "kaynak_dosya": raw_path.name,
        "kaynak_sha256": sha256_of(raw_path),
        "kaynak_satir_sayisi": len(rows),
        "office_supplies_satir": len(office),
        "office_supplies_benzersiz_urun": len(subcat),
        "secilen_urun": len(products),
        "uretilen_hareket": len(movements),
        "birden_fazla_ada_bagli_urun_id": ambiguous_ids,
        "parametreler": {
            "rng_seed": RNG_SEED, "history_days": HISTORY_DAYS, "demand_scale": DEMAND_SCALE,
            "sale_day_prob": SALE_DAY_PROB, "late_window": LATE_WINDOW,
        },
        "beklenen_kritik_urun": critical,
        "beklenen_tukenen_urun": out_of_stock,
    }
    (SEED_DIR / "seed_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else RAW_DEFAULT))
