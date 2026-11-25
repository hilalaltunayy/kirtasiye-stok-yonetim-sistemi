"""Ürün Yönetimi sayfaları."""
from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from ..database import get_db
from ..formatting import money_input
from ..services import category_service, product_service
from ..services.errors import ServiceError
from ..validators.forms import ValidationError, validate_product_form
from .helpers import int_arg, sort_args, text_arg, wants_partial

bp = Blueprint("urunler", __name__, url_prefix="/urunler")


@bp.get("")
def index():
    conn = get_db()
    sort, descending = sort_args(product_service.SORT_KEYS)
    archived = request.args.get("arsiv") == "1"
    status = request.args.get("durum") if request.args.get("durum") in \
        product_service.STATUS_FILTERS else ""
    filters = {"q": text_arg("q"), "kategori": int_arg("kategori"), "durum": status,
               "sirala": sort, "yon": "azalan" if descending else "artan",
               "arsiv": "1" if archived else ""}
    page = product_service.list_products(
        conn, query=filters["q"], category_id=filters["kategori"], status=status,
        sort=sort, descending=descending, archived=archived,
        page=int_arg("sayfa", 1), per_page=current_app.config["PRODUCTS_PER_PAGE"])
    context = {"sayfa": page, "filtre": filters,
               "kategoriler": category_service.choices(conn)}
    if wants_partial():
        return render_template("products/_results.html", **context)
    return render_template("products/list.html", **context)


@bp.route("/yeni", methods=["GET", "POST"])
def create():
    conn = get_db()
    form, errors = request.form, {}
    if request.method == "POST":
        try:
            data = validate_product_form(form, creating=True)
            product_service.create_product(conn, data)
        except ValidationError as exc:
            errors = exc.errors
        except ServiceError as exc:
            errors = {exc.field or "_genel": exc.message}
        else:
            flash(f"“{data['ad']}” eklendi.", "success")
            return redirect(url_for("urunler.index"))
    defaults = {"kategori_id": request.args.get("kategori", ""), "kritik_esik": "5",
                "acilis_stogu": "0"}
    return render_template("products/form.html", urun=None, form=form or defaults,
                           errors=errors, kategoriler=category_service.choices(conn)), \
        (422 if errors else 200)


@bp.route("/<int:product_id>/duzenle", methods=["GET", "POST"])
def edit(product_id: int):
    conn = get_db()
    product = product_service.get_product(conn, product_id)   # yoksa NotFoundError → 404
    errors, form = {}, request.form
    if request.method == "POST":
        try:
            data = validate_product_form(form, creating=False)
            product_service.update_product(conn, product_id, data)
        except ValidationError as exc:
            errors = exc.errors
        except ServiceError as exc:
            errors = {exc.field or "_genel": exc.message}
        else:
            flash(f"“{data['ad']}” güncellendi.", "success")
            return redirect(url_for("urunler.index", arsiv="1" if not product["aktif"] else None))
    if not form:
        form = dict(product, birim_fiyat=money_input(product["birim_fiyat_kurus"]))
    return render_template("products/form.html", urun=product, form=form, errors=errors,
                           kategoriler=category_service.choices(conn)), (422 if errors else 200)


@bp.post("/<int:product_id>/sil")
def delete(product_id: int):
    conn = get_db()
    product = product_service.get_product(conn, product_id)
    try:
        outcome = product_service.delete_or_archive(conn, product_id)
    except ServiceError as exc:
        flash(exc.message, "error")
    else:
        if outcome == "silindi":
            flash(f"“{product['ad']}” silindi.", "success")
        else:
            flash(f"“{product['ad']}” hareket geçmişi olduğu için arşivlendi. "
                  "Arşivden geri alabilirsiniz.", "info")
    return redirect(url_for("urunler.index"))


@bp.post("/<int:product_id>/geri-al")
def restore(product_id: int):
    conn = get_db()
    product = product_service.get_product(conn, product_id)
    try:
        product_service.restore_product(conn, product_id)
    except ServiceError as exc:
        flash(exc.message, "error")
    else:
        flash(f"“{product['ad']}” yeniden aktif.", "success")
    return redirect(url_for("urunler.index"))

