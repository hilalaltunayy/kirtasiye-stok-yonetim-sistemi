"""Stok Hareketleri sayfaları."""
from datetime import date

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from ..database import get_db
from ..security import consume_form_token, new_form_token, release_form_token
from ..services import product_service, stock_service
from ..services.errors import ServiceError
from ..validators.forms import ValidationError, validate_movement_form
from .helpers import int_arg, sort_args, text_arg, wants_partial

bp = Blueprint("hareketler", __name__, url_prefix="/stok-hareketleri")


@bp.get("")
def index():
    conn = get_db()
    sort, descending = sort_args(stock_service.SORT_KEYS, default_desc=True)
    kind = request.args.get("tip") if request.args.get("tip") in stock_service.TYPE_FILTERS else ""
    filters = {"q": text_arg("q"), "tip": kind, "urun": int_arg("urun"), "sirala": sort,
               "yon": "azalan" if descending else "artan"}
    page = stock_service.list_movements(
        conn, query=filters["q"], kind=kind, product_id=filters["urun"], sort=sort,
        descending=descending, page=int_arg("sayfa", 1),
        per_page=current_app.config["MOVEMENTS_PER_PAGE"])
    product = product_service.get_product(conn, filters["urun"]) if filters["urun"] else None
    context = {"sayfa": page, "filtre": filters, "secili_urun": product}
    if wants_partial():
        return render_template("movements/_results.html", **context)
    return render_template("movements/list.html", **context)


@bp.route("/yeni", methods=["GET", "POST"])
def create():
    conn = get_db()
    errors, form = {}, request.form
    token = form.get("form_token") or new_form_token()
    if request.method == "POST":
        if not consume_form_token(form.get("form_token")):
            flash("Bu form zaten gönderildi; hareket zaten kaydedildi (ikinci kez eklenmedi).", "info")
            return redirect(url_for("hareketler.index"))
        try:
            data = validate_movement_form(form)
            movement = stock_service.record_movement(conn, data)
        except ValidationError as exc:
            errors = exc.errors
        except ServiceError as exc:
            errors = {exc.field or "_genel": exc.message}
        else:
            flash(stock_service.describe(movement), "success")
            if form.get("devam") == "1":
                return redirect(url_for("hareketler.create", tip=data["hareket_tipi"]))
            return redirect(url_for("hareketler.index"))
    if not form:
        tip = (request.args.get("tip") or "GIRIS").upper()
        form = {"urun_id": str(int_arg("urun") or ""),
                "hareket_tipi": tip if tip in ("GIRIS", "CIKIS") else "GIRIS"}
    if errors:
        release_form_token(token)       # düzeltilmiş form aynı token ile gönderilebilir
    return render_template("movements/form.html", form=form, errors=errors, form_token=token,
                           urunler=product_service.choices(conn),
                           bugun=date.today().isoformat()), (422 if errors else 200)
