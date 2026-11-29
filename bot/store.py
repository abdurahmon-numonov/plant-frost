"""Tiny JSON store for Telegram subscribers. No database.

File: data/subscribers.json (the data/ folder is gitignored).
Shape: {"123456": {"lang": 0, "region": "Fergana", "crop": "apricot", "last_sent": "2026-11-29"}}
"""
import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
FILE = DATA_DIR / "subscribers.json"


def load():
    """Return all subscribers. A missing or broken file means 'nobody yet'."""
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save(subscribers):
    """Write all subscribers. Never let a disk problem crash the bot."""
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        FILE.write_text(json.dumps(subscribers, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError as exc:
        print(f"Could not save subscribers: {exc}")
