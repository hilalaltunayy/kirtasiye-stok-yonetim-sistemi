"""Gösterge paneli metrikleri. Tüm değerler canlı veritabanı sorgularından hesaplanır."""
from __future__ import annotations

import sqlite3
from datetime import date

from . import category_service, product_service, stock_service


def metrics(conn: sqlite3.Connection) -> dict:
    row = conn.execute(
        """SELECT COUNT(*)                                            AS urun_cesidi,
                  COALESCE(SUM(stok_miktari), 0)                      AS toplam_stok,
                  COALESCE(SUM(stok_miktari * birim_fiyat_kurus), 0)  AS stok_degeri_kurus,
                  COALESCE(SUM(stok_miktari <= kritik_esik), 0)       AS kritik_sayisi,
                  COALESCE(SUM(stok_miktari = 0), 0)                  AS tukenen_sayisi
           FROM urunler WHERE aktif = 1""").fetchone()
    result = dict(row)
    result["kategori_sayisi"] = conn.execute("SELECT COUNT(*) FROM kategoriler").fetchone()[0]
    result["arsiv_sayisi"] = conn.execute(
        "SELECT COUNT(*) FROM urunler WHERE aktif = 0").fetchone()[0]
    return result


def summary(conn: sqlite3.Connection, today: date | None = None) -> dict:
    flow = stock_service.daily_flow(conn, 30, today)
    categories = [c for c in category_service.list_categories(conn) if c["aktif_urun_sayisi"]]
    categories.sort(key=lambda c: c["stok_degeri_kurus"], reverse=True)
    return {
        "metrikler": metrics(conn),
        "kritik_urunler": product_service.critical_products(conn),
        "son_hareketler": stock_service.recent_movements(conn, 8),
        "kategori_dagilimi": categories,
        "gunluk_akis": flow,
        "akis_toplam": {"giris": sum(d["giris"] for d in flow),
                        "cikis": sum(d["cikis"] for d in flow)},
        "mutabakat_hatalari": product_service.reconcile(conn),
    }
