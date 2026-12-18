"""DISHA AI configuration.

Secrets are never hard-coded: the secret key comes from the DISHA_SECRET_KEY
environment variable, or is generated once and stored in database/.secret_key.
"""
import os
import secrets
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_DIR = os.path.join(BASE_DIR, "database")


def _load_secret_key():
    env_key = os.environ.get("DISHA_SECRET_KEY")
    if env_key:
        return env_key
    path = os.path.join(DB_DIR, ".secret_key")
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read().strip()
    except FileNotFoundError:
        key = secrets.token_hex(32)
        os.makedirs(DB_DIR, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(key)
        return key


class Config:
    SECRET_KEY = _load_secret_key()
    DATABASE = os.environ.get("DISHA_DB", os.path.join(DB_DIR, "disha.db"))
    DEBUG = os.environ.get("DISHA_DEBUG", "1") == "1"

    # Session / cookie safety
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("DISHA_HTTPS", "0") == "1"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    MAX_CONTENT_LENGTH = 1 * 1024 * 1024  # 1 MB request limit

    # "rules" = rule-based engine (default). A trained model can be plugged
    # in later: see services/recommendation_engine.py -> MLRecommender.
    RECOMMENDER = os.environ.get("DISHA_RECOMMENDER", "rules")

    # Creates two demo students on first run so you can test quickly.
    SEED_DEMO_USERS = os.environ.get("DISHA_SEED_DEMO", "1") == "1"

    # Parent / teacher share codes
    SHARE_CODE_DAYS = 7
