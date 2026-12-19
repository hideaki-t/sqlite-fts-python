import os
import sqlite3

import pytest

from sqlitefts import tokenizer


def test_bridge_dll_proxy():
    class DummyLib:
        sqlitefts_sqlite3_libversion = "ok"

    proxy = tokenizer._BridgeDLL(DummyLib())  # type: ignore
    assert proxy.sqlite3_libversion == "ok"


def test_bridge_libversion_matches_sqlite3():
    if not isinstance(tokenizer.dll, tokenizer._BridgeDLL):  # type: ignore
        if os.environ.get("SQLITEFTS_BRIDGE_PATH"):
            pytest.fail("Expected _BridgeDLL when SQLITEFTS_BRIDGE_PATH is set")
        pytest.skip("sqlitefts_bridge is not active")

    assert tokenizer.ffi.string(tokenizer.dll.sqlite3_libversion()).decode("utf-8") == sqlite3.sqlite_version


def test_fallback_to_bridge_when_ext_hides_sqlite_symbols(monkeypatch):
    class HiddenSymbolsExt:
        __file__ = "/fake/_sqlite3.cpython-315-x86_64-linux-gnu.so"

    class EmptyLib:
        pass

    sentinel_bridge = object()

    monkeypatch.delenv("SQLITEFTS_BRIDGE_PATH", raising=False)
    monkeypatch.setattr(tokenizer.sys, "platform", "linux")  # type: ignore

    def fake_import_module(name):
        if name == "_sqlite3":
            return HiddenSymbolsExt()
        raise ImportError(name)

    monkeypatch.setattr(tokenizer.importlib, "import_module", fake_import_module)  # type: ignore
    monkeypatch.setattr(tokenizer.ffi, "dlopen", lambda path: EmptyLib())
    monkeypatch.setattr(tokenizer, "_find_optional_bridge", lambda: "/fake/sqlitefts_bridge.so")
    monkeypatch.setattr(tokenizer, "_load_sqlite3_bridge", lambda path: sentinel_bridge)

    assert tokenizer._load_sqlite3_dll() is sentinel_bridge  # type: ignore
