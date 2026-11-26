"""CSRF koruması ve güvenlik başlıkları.

CSRF: Oturuma rastgele bir token yazılır. Her POST isteği bu token'ı form alanında
(csrf_token) veya JSON isteklerde X-CSRF-Token başlığında geri göndermelidir.
Başka bir siteden gönderilen sahte form bu token'ı bilemeyeceği için reddedilir.
"""
from __future__ import annotations

import hmac
import secrets
import threading
from collections import OrderedDict

from flask import Flask, abort, request, session

_SESSION_KEY = "_csrf_token"
_UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

CONTENT_SECURITY_POLICY = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
    "font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; "
    "form-action 'self'; object-src 'none'"
)


# --- Tek kullanımlık form token'ı (çift gönderim koruması) ---------------------
# Çift tıklama veya yenileme ile aynı stok hareketi formu iki kez gönderilirse ikinci
# gönderim kaydedilmez. Kullanılmış token'lar sunucu belleğinde tutulur: çerez tabanlı
# oturum, aynı anda gelen iki isteğin ikisinde de "kullanılmamış" görüneceği için yetmez.
_USED_FORM_TOKENS: "OrderedDict[str, None]" = OrderedDict()
_USED_LIMIT = 5000
_LOCK = threading.Lock()


def new_form_token() -> str:
    return secrets.token_urlsafe(16)


def consume_form_token(token: str | None) -> bool:
    """Token ilk kez kullanılıyorsa True döner ve kullanılmış olarak işaretler.

    Token gönderilmemişse (ör. betik/istemci) True döner; koruma tarayıcı formları içindir.
    """
    if not token:
        return True
    with _LOCK:
        if token in _USED_FORM_TOKENS:
            return False
        _USED_FORM_TOKENS[token] = None
        while len(_USED_FORM_TOKENS) > _USED_LIMIT:
            _USED_FORM_TOKENS.popitem(last=False)
        return True


def release_form_token(token: str | None) -> None:
    """İşlem başarısız olduysa token'ı geri bırakır; kullanıcı formu düzeltip tekrar gönderebilir."""
    if token:
        with _LOCK:
            _USED_FORM_TOKENS.pop(token, None)


def csrf_token() -> str:
    if _SESSION_KEY not in session:
        session[_SESSION_KEY] = secrets.token_urlsafe(32)
    return session[_SESSION_KEY]


def _check_csrf() -> None:
    if request.method not in _UNSAFE_METHODS:
        return
    sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token") or ""
    expected = session.get(_SESSION_KEY, "")
    if not expected or not hmac.compare_digest(sent, expected):
        abort(400, description="CSRF doğrulaması başarısız")


def _security_headers(response):
    response.headers.setdefault("Content-Security-Policy", CONTENT_SECURITY_POLICY)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    if response.mimetype == "text/html":
        response.headers.setdefault("Cache-Control", "no-store")
    return response


def init_app(app: Flask) -> None:
    app.before_request(_check_csrf)
    app.after_request(_security_headers)
    app.jinja_env.globals["csrf_token"] = csrf_token
