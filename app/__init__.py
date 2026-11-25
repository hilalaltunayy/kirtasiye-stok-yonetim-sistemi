"""Uygulama fabrikası (application factory).

create_app() her çağrıldığında yeni, bağımsız bir Flask uygulaması üretir; testler
kendi geçici veritabanlarıyla ayrı uygulamalar oluşturabilir.
"""
from __future__ import annotations

import os
import secrets
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from . import database, formatting, security
from .services.errors import NotFoundError

APP_NAME = "Kırtasiye Stok"


def _load_secret_key(instance_path: Path) -> str:
    """Gizli anahtarı instance/secret_key dosyasından okur; yoksa üretir (repoya girmez)."""
    key_file = instance_path / "secret_key"
    if key_file.exists():
        return key_file.read_text(encoding="utf-8").strip()
    instance_path.mkdir(parents=True, exist_ok=True)
    key = secrets.token_hex(32)
    key_file.write_text(key, encoding="utf-8")
    return key


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    instance_path = Path(app.instance_path)

    app.config.update(
        DATABASE=os.environ.get("STOK_DB_PATH", str(instance_path / "stok.db")),
        PRODUCTS_PER_PAGE=20,
        MOVEMENTS_PER_PAGE=25,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        MAX_CONTENT_LENGTH=64 * 1024,          # form/JSON gövdesi en fazla 64 KB
        JSON_AS_ASCII=False,
    )
    if test_config:
        app.config.update(test_config)
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = _load_secret_key(instance_path)

    app.json.ensure_ascii = False      # JSON'da Türkçe karakterler ş yerine ş olarak
    app.json.sort_keys = False

    database.init_app(app)
    formatting.register(app)
    security.init_app(app)

    from .routes import api, categories, dashboard, movements, products
    for module in (dashboard, products, categories, movements, api):
        app.register_blueprint(module.bp)

    app.jinja_env.globals.update(APP_NAME=APP_NAME, list_url=list_url)
    app.jinja_env.trim_blocks = True
    app.jinja_env.lstrip_blocks = True

    @app.context_processor
    def sidebar_counts():
        """Kenar çubuğundaki kritik stok göstergesi her sayfada sunucuda da hesaplanır
        (JS kapalıyken de doğru); JS bunu /api/kritik-stok ile canlı günceller."""
        import sqlite3

        from .database import get_db
        try:
            row = get_db().execute(
                "SELECT COALESCE(SUM(stok_miktari <= kritik_esik), 0) FROM urunler WHERE aktif = 1"
            ).fetchone()
        except sqlite3.Error:      # hata sayfası, DB erişilemezken de çizilebilsin
            return {"kritik_sayisi_global": 0}
        return {"kritik_sayisi_global": row[0]}

    _register_error_handlers(app)
    return app


def list_url(endpoint: str, filters: dict, **changes) -> str:
    """Liste sayfaları için mevcut filtreleri koruyarak URL üretir; boş değerleri atar."""
    from flask import url_for
    params = {**filters, **changes}
    return url_for(endpoint, **{k: v for k, v in params.items() if v not in (None, "", 0)})


def _register_error_handlers(app: Flask) -> None:
    messages = {
        400: ("Geçersiz istek", "Gönderilen bilgiler işlenemedi. Sayfayı yenileyip tekrar deneyin."),
        404: ("Sayfa bulunamadı", "Aradığınız kayıt silinmiş veya adres hatalı olabilir."),
        405: ("İzin verilmeyen işlem", "Bu adres bu yöntemle kullanılamaz."),
        413: ("İstek çok büyük", "Gönderilen veri izin verilen boyutu aşıyor."),
        500: ("Beklenmeyen hata", "İşlem tamamlanamadı. Veriler değiştirilmedi."),
    }

    def handler(error):
        code = getattr(error, "code", 500) or 500
        title, detail = messages.get(code, messages[500])
        description = getattr(error, "description", None)
        if isinstance(description, str) and description.startswith("CSRF"):
            detail = "Oturum doğrulaması başarısız. Sayfayı yenileyip tekrar deneyin."
        if request.path.startswith("/api/"):
            return jsonify({"hata": title, "detay": detail}), code
        return render_template("error.html", code=code, title=title, detail=detail), code

    for code in messages:
        app.register_error_handler(code, handler)

    @app.errorhandler(NotFoundError)
    def not_found(error: NotFoundError):
        if request.path.startswith("/api/"):
            return jsonify({"hata": error.message}), 404
        return render_template("error.html", code=404, title="Kayıt bulunamadı",
                               detail=error.message), 404
