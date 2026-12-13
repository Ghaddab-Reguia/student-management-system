import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    # No default on purpose: the app refuses to start without a real key.
    SECRET_KEY = os.environ.get("SECRET_KEY")
    # Relative sqlite URLs are created inside the "instance" folder.
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///sms.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
