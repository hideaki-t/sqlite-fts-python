"""
a proof of concept implementation of SQLite FTS tokenizers in Python
"""

import importlib
import os
import sys
import sysconfig

from cffi import FFI

from .error import Error

SQLITE_OK = 0
SQLITE_DONE = 101

ffi = FFI()

ffi.cdef(
    """
typedef struct sqlite3 sqlite3;
typedef struct sqlite3_context sqlite3_context;
typedef struct sqlite3_stmt sqlite3_stmt;
typedef struct Mem sqlite3_value;
const char *sqlite3_libversion(void);
"""
)

if sysconfig.get_config_var("Py_GIL_DISABLED") == 1:
    ffi.cdef(
        """
typedef struct {
  uintptr_t ob_tid;
  uint16_t _padding;
  uint8_t ob_mutex;
  uint8_t ob_gc_bits;
  uint32_t ob_ref_local;
  ssize_t ob_ref_shared;
  void *ob_type;
  sqlite3 *db;
} PyObject;
"""
    )
elif hasattr(sys, "getobjects"):
    # for a python built with Py_TRACE_REFS
    ffi.cdef(
        """
typedef struct {
  union {
    ssize_t ob_refcnt;
    uint32_t ob_refcnt_split[2];
  };
  void *ob_type;
  sqlite3 *db;
} PyObject;
"""
    )
else:
    ffi.cdef(
        """
typedef struct {
  size_t ob_refcnt;
  void *ob_type;
  sqlite3 *db;
} PyObject;
"""
    )


class _BridgeDLL:
    def __init__(self, lib, prefix="sqlitefts_"):
        self._lib = lib
        self._prefix = prefix

    def __getattr__(self, name):
        return getattr(self._lib, self._prefix + name)


class _UnavailableDLL:
    def __init__(self, message: str):
        self._message = message

    def __getattr__(self, name: str):
        raise Error(self._message)


_bridge_cdef_loaded = False


def _load_sqlite3_bridge(path: str):
    global _bridge_cdef_loaded
    if not _bridge_cdef_loaded:
        ffi.cdef(
            """
const char *sqlitefts_sqlite3_libversion(void);
void sqlitefts_sqlite3_result_text(sqlite3_context*, const char*, int, void(*)(void*));
void sqlitefts_sqlite3_result_error_code(sqlite3_context*, int);
void sqlitefts_sqlite3_result_error(sqlite3_context*, const char*, int);
const unsigned char *sqlitefts_sqlite3_value_text(sqlite3_value*);
int sqlitefts_sqlite3_value_int(sqlite3_value*);
int sqlitefts_sqlite3_prepare_v2(sqlite3*, const char*, int, sqlite3_stmt**, const char**);
int sqlitefts_sqlite3_prepare(sqlite3*, const char*, int, sqlite3_stmt**, const char**);
int sqlitefts_sqlite3_bind_pointer(sqlite3_stmt*, int, void*, const char*, void(*)(void*));
int sqlitefts_sqlite3_step(sqlite3_stmt*);
int sqlitefts_sqlite3_finalize(sqlite3_stmt*);
int sqlitefts_sqlite3_errcode(sqlite3 *db);
int sqlitefts_sqlite3_extended_errcode(sqlite3 *db);
const char *sqlitefts_sqlite3_errmsg(sqlite3*);
const void *sqlitefts_sqlite3_errmsg16(sqlite3*);
const char *sqlitefts_sqlite3_errstr(int);
"""
        )
        _bridge_cdef_loaded = True

    import sqlite3

    conn = sqlite3.connect(":memory:")
    try:
        conn.enable_load_extension(True)
        try:
            conn.load_extension(path)
        finally:
            conn.enable_load_extension(False)
    finally:
        conn.close()
    return _BridgeDLL(ffi.dlopen(path))


def _find_optional_bridge() -> str | None:
    try:
        mod = importlib.import_module("sqlitefts_bridge")
        return mod.get_library_path()
    except (ImportError, AttributeError, FileNotFoundError, OSError):
        return None


def _try_load_sqlite_ext_dll():
    has_sqlite_ext = False
    for mod_name in ("_sqlite3", "_sqlite3_cffi"):
        try:
            # try compiled sqlite3 extension modules first (CPython: _sqlite3, PyPy: _sqlite3_cffi)
            mod = importlib.import_module(mod_name)
        except ImportError:
            continue
        has_sqlite_ext = True
        try:
            if mod.__file__ and not mod.__file__.endswith((".py", ".pyc")):
                lib = ffi.dlopen(mod.__file__)
                _ = lib.sqlite3_libversion  # type: ignore
                return lib, True
        except (AttributeError, OSError):
            pass
    return None, has_sqlite_ext


def _load_sqlite3_dll():
    bridge_path = os.environ.get("SQLITEFTS_BRIDGE_PATH")
    if bridge_path:
        return _load_sqlite3_bridge(bridge_path)

    if sys.platform == "win32":
        import sqlite3

        return ffi.dlopen("sqlite3.dll")

    lib, has_sqlite_ext = _try_load_sqlite_ext_dll()
    if lib is not None:
        return lib

    bridge_error = None
    bridge_path = _find_optional_bridge()
    if bridge_path:
        import sqlite3

        try:
            return _load_sqlite3_bridge(bridge_path)
        except (AttributeError, OSError, sqlite3.Error) as exc:
            bridge_error = exc

    if has_sqlite_ext:
        if bridge_error is not None:
            detail = f"sqlitefts-bridge failed to load ({bridge_error})"
        else:
            detail = "install 'sqlitefts[bridge]' (or set SQLITEFTS_BRIDGE_PATH) to use FTS5"
        return _UnavailableDLL(f"SQLite C API symbols are not exported by this Python build; {detail}")

    from ctypes.util import find_library

    return ffi.dlopen(find_library("sqlite3"))


dll = _load_sqlite3_dll()


def get_db_from_connection(c):
    db = getattr(c, "_db", None)
    if db:
        # pypy's SQLite3 connection has _db using cffi
        db = ffi.cast("sqlite3*", db)
    else:
        db = ffi.cast("PyObject *", id(c)).db  # type: ignore
    return db


__all__ = ["SQLITE_DONE", "SQLITE_OK", "get_db_from_connection"]
