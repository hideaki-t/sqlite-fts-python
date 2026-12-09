import sys
from pathlib import Path


def _library_filename() -> str:
    if sys.platform == "win32":
        return "sqlitefts_bridge.dll"
    if sys.platform == "darwin":
        return "sqlitefts_bridge.dylib"
    return "sqlitefts_bridge.so"


def get_library_path() -> str:
    """Return the path to the compiled sqlitefts_bridge SQLite extension."""
    path = Path(__file__).resolve().with_name(_library_filename())
    if not path.is_file():
        raise FileNotFoundError(f"sqlitefts_bridge shared library not found: {path}")
    return str(path)
