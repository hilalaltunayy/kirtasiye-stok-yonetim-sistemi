"""Kategori Yönetimi sayfaları."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..database import get_db
from ..services import category_service
from ..services.errors import ServiceError
from ..validators.forms import ValidationError, validate_category_form
from .helpers import text_arg, wants_partial

bp = Blueprint("kategoriler", __name__, url_prefix="/kategoriler")


@bp.get("")
def index():
    query = text_arg("q")
    items = category_service.list_categories(get_db(), query)
    template = "categories/_results.html" if wants_partial() else "categories/list.html"
    return render_template(template, kategoriler=items, filtre={"q": query})


@bp.route("/yeni", methods=["GET", "POST"])
def create():
    errors = {}
    if request.method == "POST":
        try:
            data = validate_category_form(request.form)
            category_service.create_category(get_db(), data)
        except ValidationError as exc:
            errors = exc.errors
        except ServiceError as exc:
            errors = {exc.field or "_genel": exc.message}
        else:
            flash(f"“{data['ad']}” kategorisi eklendi.", "success")
            return redirect(url_for("kategoriler.index"))
    return render_template("categories/form.html", kategori=None, form=request.form,
                           errors=errors), (422 if errors else 200)


@bp.route("/<int:category_id>/duzenle", methods=["GET", "POST"])
def edit(category_id: int):
    conn = get_db()
    category = category_service.get_category(conn, category_id)
    errors, form = {}, request.form
    if request.method == "POST":
        try:
            data = validate_category_form(form)
            category_service.update_category(conn, category_id, data)
        except ValidationError as exc:
            errors = exc.errors
        except ServiceError as exc:
            errors = {exc.field or "_genel": exc.message}
        else:
            flash(f"“{data['ad']}” kategorisi güncellendi.", "success")
            return redirect(url_for("kategoriler.index"))
    return render_template("categories/form.html", kategori=category, form=form or category,
                           errors=errors), (422 if errors else 200)


@bp.post("/<int:category_id>/sil")
def delete(category_id: int):
    try:
        name = category_service.delete_category(get_db(), category_id)
    except ServiceError as exc:
        if exc.status_code == 404:
            raise
        flash(exc.message, "error")
    else:
        flash(f"“{name}” kategorisi silindi.", "success")
    return redirect(url_for("kategoriler.index"))
