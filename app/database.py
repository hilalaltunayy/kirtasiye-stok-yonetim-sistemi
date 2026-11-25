"""SQLite bağlantı yönetimi.

- Her bağlantıda yabancı anahtar denetimi açılır (SQLite'ta varsayılan KAPALIDIR).
- Bağlantı, istek (request) boyunca `flask.g` içinde tutulur ve sonunda kapatılır.
- `transaction()` bağlam yöneticisi: BEGIN IMMEDIATE → işlem → COMMIT; hata olursa ROLLBACK.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from flask import Flask, current_app, g

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def connect(db_path: str | Path) -> sqlite3.Connection:
    """Uygulama ayarlarıyla yeni bir SQLite bağlantısı açar."""
    conn = sqlite3.connect(
        str(db_path),
        timeout=10,                 # kilitli DB'de 10 sn bekle (eş zamanlı yazmalar)
        isolation_level=None,       # transaction'ları kendimiz yönetiyoruz (autocommit)
        check_same_thread=False,
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")   # okuma ve yazma birbirini daha az bekler
    conn.execute("PRAGMA busy_timeout = 10000")
    return conn


def get_db() -> sqlite3.Connection:
    """Geçerli istek için bağlantıyı döndürür (yoksa açar)."""
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def close_db(_exc: BaseException | None = None) -> None:
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Atomik işlem bloğu.

    BEGIN IMMEDIATE yazma kilidini işlemin BAŞINDA alır; böylece iki eş zamanlı
    stok çıkışı aynı anda "stok yeterli" kararı veremez.
    """
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def init_schema(conn: sqlite3.Connection) -> None:
    """Şemayı oluşturur. IF NOT EXISTS sayesinde mevcut veriye dokunmaz."""
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))


def init_app(app: Flask) -> None:
    app.teardown_appcontext(close_db)
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    conn = connect(app.config["DATABASE"])
    try:
        init_schema(conn)
    finally:
        conn.close()
