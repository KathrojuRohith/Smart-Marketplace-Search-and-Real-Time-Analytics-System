import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.environ.get("SMART_MARKETPLACE_SECRET", "local-development-only")
    DATABASE = os.environ.get(
        "SMART_MARKETPLACE_DATABASE",
        str(BASE_DIR / "instance" / "marketplace.sqlite3"),
    )
    JSON_SORT_KEYS = False
