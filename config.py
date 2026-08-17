import os
import secrets

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SESSION_SECRET") or secrets.token_hex(32)
    DATABASE = os.path.join(BASE_DIR, "instance", "idsms.db")
    ITEMS_PER_PAGE = 20
