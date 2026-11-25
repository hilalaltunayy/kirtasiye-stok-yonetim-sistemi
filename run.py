"""Uygulamayı yerel bilgisayarda başlatır (teslim sürümü).

- Yalnızca 127.0.0.1 üzerinde dinler (ağdaki diğer cihazlardan erişilemez).
- Debug modu KAPALI; Waitress WSGI sunucusu kullanılır.
- 5050'den başlayarak boş bir port seçer; port doluysa sıradakini dener.
- Sunucu hazır olunca varsayılan tarayıcıyı açar (--no-browser ile kapatılabilir).

Kullanım:  python run.py [--port 5050] [--no-browser]
"""
from __future__ import annotations

import argparse
import socket
import sys
import threading
import time
import webbrowser

from waitress import serve

from app import create_app

HOST = "127.0.0.1"


def find_free_port(start: int, attempts: int = 20) -> int:
    for port in range(start, start + attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind((HOST, port))
            except OSError:
                print(f"  Port {port} kullanımda, sıradaki deneniyor…")
                continue
            return port
    raise SystemExit(f"HATA: {start}–{start + attempts - 1} aralığında boş port bulunamadı.")


def open_browser_when_ready(url: str, port: int, timeout: float = 15.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((HOST, port), timeout=0.5):
                webbrowser.open(url)
                return
        except OSError:
            time.sleep(0.2)


def main() -> int:
    parser = argparse.ArgumentParser(description="Stok Yönetim Sistemi")
    parser.add_argument("--port", type=int, default=5050)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    app = create_app()
    port = find_free_port(args.port)
    url = f"http://{HOST}:{port}/"
    print("=" * 60)
    print("  Kırtasiye Stok Yönetim Sistemi çalışıyor")
    print(f"  Adres      : {url}")
    print(f"  Veritabanı : {app.config['DATABASE']}")
    print("  Durdurmak için bu pencerede Ctrl+C tuşlarına basın.")
    print("=" * 60)
    if not args.no_browser:
        threading.Thread(target=open_browser_when_ready, args=(url, port), daemon=True).start()
    try:
        serve(app, host=HOST, port=port, threads=4, ident="StokYonetim")
    except KeyboardInterrupt:
        pass
    print("Sunucu durduruldu. Verileriniz kaydedildi.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
