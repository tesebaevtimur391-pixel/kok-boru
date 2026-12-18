from pathlib import Path
import sys


def resource_path(rel: str) -> Path:
    """путь к ресурсу"""

    if hasattr(sys, "_MEIPASS"):
        base = Path(sys._MEIPASS)
    elif getattr(sys, "frozen", False):
        base = Path(sys.executable).parent
    else:
        base = Path(__file__).resolve().parent
    return base / rel
