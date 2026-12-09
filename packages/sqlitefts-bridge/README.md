# sqlitefts-bridge

Optional native SQLite loadable extension bridge for `sqlitefts`.

## Why this exists

`sqlitefts` uses CFFI to call SQLite C APIs (such as `sqlite3_prepare_v2` and `sqlite3_bind_pointer`) for FTS5 tokenizers and auxiliary functions. On Python builds where `_sqlite3` is a dynamically linked extension module (standard system CPython, PyPy), `sqlitefts` loads symbols directly from that module's `libsqlite3`.

On builds where SQLite is statically linked into a built-in `_sqlite3` module without exporting symbols (such as `uv`-managed Linux/macOS CPython from `python-build-standalone`), `dlopen` cannot locate SQLite symbols from `_sqlite3` and falls back to the OS `libsqlite3`, causing a mismatch.

`sqlitefts-bridge` solves this with a tiny SQLite loadable extension (`<sqlite3ext.h>` only, no `Python.h` or `-lsqlite3` dependency). When loaded once via `sqlite3.Connection.load_extension()`, SQLite passes its internal `sqlite3_api_routines` function-pointer table directly to the bridge, which re-exports `sqlitefts_`-prefixed wrappers that `sqlitefts` calls via CFFI.

## Limitations

- `sqlitefts-bridge` requires a Python and SQLite build with loadable extension support enabled (`sqlite3.Connection.enable_load_extension` / `load_extension` — Python compiled with `--enable-loadable-sqlite-extensions` and SQLite compiled without `SQLITE_OMIT_LOAD_EXTENSION`). Python builds without loadable SQLite extension support cannot use `sqlitefts-bridge`.

## Build requirements

- C compiler (`gcc`/`clang`/MSVC)
- SQLite extension header (`sqlite3ext.h`, e.g. `libsqlite3-dev` on Debian/Ubuntu, `sqlite` on Arch/Homebrew)

## Usage

1. Install `sqlitefts-bridge` alongside `sqlitefts` — `sqlitefts` detects `sqlitefts_bridge.get_library_path()` automatically when a compiled `_sqlite3` / `_sqlite3_cffi` extension module is unavailable.
2. Or set `SQLITEFTS_BRIDGE_PATH=/path/to/sqlitefts_bridge.so` to force loading a compiled bridge library explicitly.
