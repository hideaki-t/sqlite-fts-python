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
