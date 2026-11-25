"""Ortak test fixture'ları.

Her test kendi geçici veritabanını kullanır (tmp_path); instance/stok.db'ye asla dokunulmaz.
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402
from app.database import connect  # noqa: E402
from app.services import category_service, product_service  # noqa: E402

CSRF = "test-csrf-token"


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.db"),
                       "SECRET_KEY": "test-secret"})


@pytest.fixture
def conn(app):
    connection = connect(app.config["DATABASE"])
    yield connection
    connection.close()


@pytest.fixture
def client(app):
    test_client = app.test_client()
    with test_client.session_transaction() as sess:
        sess["_csrf_token"] = CSRF
    return test_client


@pytest.fixture
def post(client):
    """CSRF token'ı otomatik ekleyen form POST yardımcısı."""
    def _post(url, data=None, **kwargs):
        payload = {"csrf_token": CSRF, **(data or {})}
        return client.post(url, data=payload, **kwargs)
    return _post


@pytest.fixture
def post_json(client):
    def _post(url, payload, **kwargs):
        return client.post(url, json=payload, headers={"X-CSRF-Token": CSRF}, **kwargs)
    return _post


@pytest.fixture
def make_category(conn):
    counter = {"n": 0}

    def _make(ad=None, aciklama=""):
        counter["n"] += 1
        return category_service.create_category(
            conn, {"ad": ad or f"Kategori {counter['n']}", "aciklama": aciklama})
    return _make


@pytest.fixture
def make_product(conn, make_category):
    counter = {"n": 0}

    def _make(**overrides):
        counter["n"] += 1
        data = {"urun_kodu": f"TST-{counter['n']:03d}", "ad": f"Test Ürünü {counter['n']}",
                "birim_fiyat_kurus": 1250, "kritik_esik": 5, "acilis_stogu": 20,
                "aciklama": ""}
        data.update(overrides)
        if "kategori_id" not in data:
            data["kategori_id"] = make_category()
        return product_service.create_product(conn, data)
    return _make


@pytest.fixture
def seeded(conn):
    """Gerçek örnek veriyle (data/seed) doldurulmuş veritabanı."""
    from manage import load_seed
    load_seed(conn, today=date.today())
    return conn
