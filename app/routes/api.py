"""JSON API. Sözleşme: docs/API.md

Ön yüz bu uç noktaları fetch() ile çağırır ve DOM'u günceller
(kritik stok uyarıları, global arama, hızlı stok hareketi).
"""
from flask import Blueprint, jsonify, request, url_for

from ..database import get_db
from ..formatting import MOVEMENT_LABELS, STATUS_LABELS, money, short_date, tr_date
from ..services import (category_service, dashboard_service, product_service, search,
                        stock_service)
from ..services.errors import ServiceError
from ..validators.forms import ValidationError, validate_movement_form

bp = Blueprint("api", __name__, url_prefix="/api")


def product_json(p: dict) -> dict:
    return {
        "id": p["id"], "urun_kodu": p["urun_kodu"], "ad": p["ad"],
        "kategori": p["kategori_adi"], "kategori_id": p["kategori_id"],
        "birim_fiyat_kurus": p["birim_fiyat_kurus"], "birim_fiyat": money(p["birim_fiyat_kurus"]),
        "stok_miktari": p["stok_miktari"], "kritik_esik": p["kritik_esik"],
        "stok_durumu": p["stok_durumu"], "stok_durumu_etiket": STATUS_LABELS[p["stok_durumu"]],
        "aktif": bool(p["aktif"]),
        "url": url_for("urunler.edit", product_id=p["id"]),
    }


def movement_json(m: dict) -> dict:
    return {
        "id": m["id"], "urun_id": m["urun_id"], "urun_adi": m["urun_adi"],
        "hareket_tipi": m["hareket_tipi"], "hareket_etiket": MOVEMENT_LABELS[m["hareket_tipi"]],
        "miktar": m["miktar"], "onceki_stok": m["onceki_stok"],
        "sonraki_stok": m["sonraki_stok"], "islem_tarihi": m["islem_tarihi"],
        "islem_tarihi_tr": tr_date(m["islem_tarihi"]), "aciklama": m["aciklama"],
    }


@bp.get("/kritik-stok")
def critical_stock():
    items = product_service.critical_products(get_db())
    return jsonify({
        "sayi": len(items),
        "tukenen": sum(1 for p in items if p["stok_durumu"] == "TUKENDI"),
        "urunler": [product_json(p) for p in items],
    })


@bp.get("/panel")
def dashboard():
    data = dashboard_service.summary(get_db())
    m = data["metrikler"]
    return jsonify({
        "metrikler": dict(m, stok_degeri=money(m["stok_degeri_kurus"])),
        "kategori_dagilimi": [
            {"id": c["id"], "ad": c["ad"], "stok_degeri_kurus": c["stok_degeri_kurus"],
             "stok_degeri": money(c["stok_degeri_kurus"]), "toplam_stok": c["toplam_stok"],
             "urun_sayisi": c["aktif_urun_sayisi"], "kritik_urun_sayisi": c["kritik_urun_sayisi"]}
            for c in data["kategori_dagilimi"]],
        "gunluk_akis": [dict(d, etiket=short_date(d["tarih"])) for d in data["gunluk_akis"]],
        "akis_toplam": data["akis_toplam"],
        "mutabakat_hata_sayisi": len(data["mutabakat_hatalari"]),
    })


@bp.get("/arama")
def global_search():
    query = (request.args.get("q") or "").strip()[:search.MAX_QUERY_LENGTH]
    conn = get_db()
    if not search.tokenize(query):
        return jsonify({"sorgu": query, "urunler": [], "kategoriler": [], "hareketler": []})
    categories = category_service.list_categories(conn, query)[:4]
    return jsonify({
        "sorgu": query,
        "urunler": [product_json(p) for p in product_service.search_products(conn, query, 6)],
        "kategoriler": [{"id": c["id"], "ad": c["ad"], "urun_sayisi": c["aktif_urun_sayisi"],
                         "url": url_for("urunler.index", kategori=c["id"])} for c in categories],
        "hareketler": [dict(movement_json(m), url=url_for("hareketler.index", urun=m["urun_id"]))
                       for m in stock_service.search_movements(conn, query, 5)],
    })


@bp.get("/urunler/<int:product_id>")
def product_detail(product_id: int):
    return jsonify(product_json(product_service.get_product(get_db(), product_id)))


@bp.post("/stok-hareketleri")
def create_movement():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"hata": "İstek gövdesi geçerli bir JSON nesnesi olmalıdır."}), 400
    form = {k: "" if payload.get(k) is None else str(payload.get(k))
            for k in ("urun_id", "hareket_tipi", "miktar", "islem_tarihi", "aciklama")}
    conn = get_db()
    try:
        data = validate_movement_form(form)
        movement = stock_service.record_movement(conn, data)
    except ValidationError as exc:
        return jsonify({"hata": "Form bilgileri geçersiz.", "alanlar": exc.errors}), 422
    except ServiceError as exc:
        body = {"hata": exc.message}
        if exc.field:
            body["alanlar"] = {exc.field: exc.message}
        return jsonify(body), exc.status_code
    product = product_service.get_product(conn, movement["urun_id"])
    return jsonify({"mesaj": stock_service.describe(movement),
                    "hareket": movement_json(movement),
                    "urun": product_json(product)}), 201
