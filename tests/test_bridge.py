import ctypes.util
import os
import sqlite3

import pytest

from sqlitefts import Error, tokenizer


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


class _HiddenSymbolsExt:
    __file__ = "/fake/_sqlite3.cpython-315-x86_64-linux-gnu.so"


def _stub_linux_ext_loader(monkeypatch, *, ext_module=None, bridge_path=None):
    class EmptyLib:
        pass

    monkeypatch.delenv("SQLITEFTS_BRIDGE_PATH", raising=False)
    monkeypatch.setattr(tokenizer.sys, "platform", "linux")  # type: ignore

    def fake_import_module(name):
        if name == "_sqlite3" and ext_module is not None:
            return ext_module
        raise ImportError(name)

    monkeypatch.setattr(tokenizer.importlib, "import_module", fake_import_module)  # type: ignore
    monkeypatch.setattr(tokenizer.ffi, "dlopen", lambda path: EmptyLib())
    monkeypatch.setattr(tokenizer, "_find_optional_bridge", lambda: bridge_path)


def test_fallback_to_bridge_when_ext_hides_sqlite_symbols(monkeypatch):
    sentinel_bridge = object()

    _stub_linux_ext_loader(monkeypatch, ext_module=_HiddenSymbolsExt(), bridge_path="/fake/sqlitefts_bridge.so")
    monkeypatch.setattr(tokenizer, "_load_sqlite3_bridge", lambda path: sentinel_bridge)

    assert tokenizer._load_sqlite3_dll() is sentinel_bridge  # type: ignore


def test_unavailable_dll_when_ext_hides_symbols_and_no_bridge(monkeypatch):
    _stub_linux_ext_loader(monkeypatch, ext_module=_HiddenSymbolsExt(), bridge_path=None)
    monkeypatch.setattr(
        ctypes.util,
        "find_library",
        lambda name: pytest.fail("find_library must not be called when _sqlite3 exists"),
    )

    dll = tokenizer._load_sqlite3_dll()  # type: ignore
    with pytest.raises(Error, match=r"sqlitefts\[bridge\]"):
        _ = dll.sqlite3_prepare_v2


def test_unavailable_dll_surfaces_bridge_load_error(monkeypatch):
    _stub_linux_ext_loader(monkeypatch, ext_module=_HiddenSymbolsExt(), bridge_path="/fake/sqlitefts_bridge.so")
    monkeypatch.setattr(
        tokenizer,
        "_load_sqlite3_bridge",
        lambda path: (_ for _ in ()).throw(AttributeError("enable_load_extension disabled")),
    )
    monkeypatch.setattr(
        ctypes.util,
        "find_library",
        lambda name: pytest.fail("find_library must not be called when _sqlite3 exists"),
    )

    dll = tokenizer._load_sqlite3_dll()  # type: ignore
    with pytest.raises(Error, match=r"sqlitefts-bridge failed to load.*enable_load_extension disabled"):
        _ = dll.sqlite3_prepare_v2


def test_fallback_to_find_library_when_no_sqlite_ext(monkeypatch):
    sentinel_lib = object()
    dlopen_calls = []

    _stub_linux_ext_loader(monkeypatch, ext_module=None, bridge_path=None)
    monkeypatch.setattr(ctypes.util, "find_library", lambda name: "/fake/libsqlite3.so.0")

    def fake_dlopen(path):
        dlopen_calls.append(path)
        return sentinel_lib

    monkeypatch.setattr(tokenizer.ffi, "dlopen", fake_dlopen)

    assert tokenizer._load_sqlite3_dll() is sentinel_lib  # type: ignore
    assert dlopen_calls == ["/fake/libsqlite3.so.0"]
