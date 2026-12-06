"""Locate bundled, read-only application resources in source and frozen modes."""
from pathlib import Path
import sys

def resource_root():
    if getattr(sys, 'frozen', False):
        return Path(sys._MEIPASS).resolve()
    return Path(__file__).resolve().parents[1]
