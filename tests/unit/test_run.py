"""Teslim sunucusu (run.py): yalnızca localhost, debug kapalı, port çakışması, tarayıcı açma."""
import socket
import threading

import run
from app import create_app


def test_host_is_localhost_only():
    assert run.HOST == "127.0.0.1"


def test_app_debug_is_off_by_default(tmp_path):
    app = create_app({"DATABASE": str(tmp_path / "x.db"), "SECRET_KEY": "x"})
    assert app.debug is False and app.config.get("TESTING") in (None, False)


def test_find_free_port_skips_busy_port():
    with socket.socket() as busy:
        busy.bind((run.HOST, 0))
        busy.listen()
        port = busy.getsockname()[1]
        chosen = run.find_free_port(port, attempts=5)
        assert chosen != port and port < chosen <= port + 4


def test_browser_opens_only_when_server_ready(monkeypatch):
    opened = []
    monkeypatch.setattr(run.webbrowser, "open", opened.append)
    with socket.socket() as server:
        server.bind((run.HOST, 0))
        server.listen()
        port = server.getsockname()[1]
        thread = threading.Thread(target=run.open_browser_when_ready, args=(f"http://x:{port}/", port, 3))
        thread.start()
        thread.join(5)
    assert opened == [f"http://x:{port}/"]


def test_browser_not_opened_if_server_never_starts(monkeypatch):
    opened = []
    monkeypatch.setattr(run.webbrowser, "open", opened.append)
    with socket.socket() as probe:
        probe.bind((run.HOST, 0))
        free_port = probe.getsockname()[1]
    run.open_browser_when_ready("http://x/", free_port, timeout=0.6)
    assert opened == []
