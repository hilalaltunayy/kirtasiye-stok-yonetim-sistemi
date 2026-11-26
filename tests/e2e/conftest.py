"""E2E altyapısı: gerçek Chromium + ayrı thread'de çalışan canlı sunucu + geçici veritabanı.

Her test oturumu kendi örnek verisiyle doldurulmuş geçici bir veritabanı kullanır;
instance/stok.db'ye dokunulmaz. Her test yeni bir tarayıcı bağlamı (context) açar ve
konsol hataları, sayfa hataları ve başarısız statik dosya isteklerini toplar.
"""
from __future__ import annotations

import threading
from datetime import date
from pathlib import Path

import pytest
from werkzeug.serving import make_server

from app import create_app
from app.database import connect

playwright_sync = pytest.importorskip("playwright.sync_api")

ROOT = Path(__file__).resolve().parents[2]
AXE_PATH = Path(__file__).with_name("vendor") / "axe.min.js"


def pytest_collection_modifyitems(items):
    for item in items:
        if "tests/e2e" in item.nodeid.replace("\\", "/"):
            item.add_marker(pytest.mark.e2e)


@pytest.fixture(scope="module")
def live_server(tmp_path_factory):
    """Her test dosyası kendi örnek veritabanıyla çalışır (dosyalar arası veri sızıntısı yok)."""
    from manage import load_seed

    db_path = tmp_path_factory.mktemp("e2e") / "e2e.db"
    app = create_app({"DATABASE": str(db_path), "SECRET_KEY": "e2e-secret"})
    conn = connect(db_path)
    load_seed(conn, today=date.today())
    conn.close()
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield {"url": f"http://127.0.0.1:{server.server_port}", "db": db_path}
    server.shutdown()


@pytest.fixture(scope="session")
def browser():
    with playwright_sync.sync_playwright() as p:
        instance = p.chromium.launch()
        yield instance
        instance.close()


class PageProblems:
    def __init__(self):
        self.console_errors: list[str] = []
        self.failed: list[str] = []

    def attach(self, page):
        page.on("console", self._on_console)
        page.on("pageerror", lambda e: self.console_errors.append(str(e)))
        page.on("requestfailed", self._on_request_failed)
        page.on("response", self._on_response)

    def _on_console(self, message):
        # Kasıtlı 404/422 belge yanıtlarının tarayıcı mesajı hata sayılmaz; statik dosya
        # ve 5xx hataları _on_response ile ayrıca yakalanır.
        if message.type == "error" and not message.text.startswith("Failed to load resource"):
            self.console_errors.append(message.text)

    def _on_request_failed(self, request):
        # Sayfa değişirken ya da AbortController ile iptal edilen istekler hata değildir
        if "ERR_ABORTED" not in (request.failure or ""):
            self.failed.append(f"{request.url} {request.failure}")

    def _on_response(self, response):
        kind = response.request.resource_type
        if response.status >= 500 or (response.status >= 400 and kind in ("stylesheet", "script", "font", "image")):
            self.failed.append(f"{response.status} {response.url}")


@pytest.fixture
def problems():
    return PageProblems()


def _new_page(browser, live_server, problems, **context_options):
    context = browser.new_context(base_url=live_server["url"], locale="tr-TR",
                                  viewport=context_options.pop("viewport", {"width": 1366, "height": 768}),
                                  **context_options)
    context.set_default_timeout(7000)
    page = context.new_page()
    problems.attach(page)
    return context, page


@pytest.fixture
def page(browser, live_server, problems):
    context, page = _new_page(browser, live_server, problems)
    yield page
    context.close()
    # Her test sonunda: konsol hatası ve başarısız istek olmamalı
    assert problems.console_errors == [], problems.console_errors
    assert problems.failed == [], problems.failed


@pytest.fixture
def make_page(browser, live_server, problems):
    """Farklı viewport/ayar ile sayfa açmak için fabrika."""
    contexts = []

    def _make(**options):
        context, page = _new_page(browser, live_server, problems, **options)
        contexts.append(context)
        return page
    yield _make
    for context in contexts:
        context.close()
    assert problems.console_errors == [], problems.console_errors
    assert problems.failed == [], problems.failed
