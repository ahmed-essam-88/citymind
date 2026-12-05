"""Settings read from environment variables (see ../.env.example). No paid services are used."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _bool(v, d=False):
    return d if v is None else v.lower() in ("1", "true", "yes", "on")


class Settings:
    _db = os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL") or f"sqlite:///{BASE_DIR / 'citymind.db'}"
    # hosts such as Neon/Vercel hand out postgres:// URLs; SQLAlchemy needs the driver name
    for _old in ("postgres://", "postgresql://"):
        if _db.startswith(_old):
            _db = "postgresql+psycopg://" + _db[len(_old):]
    database_url = _db
    secret_key = os.getenv("SECRET_KEY", "dev-only-change-me-please-use-a-long-random-string")
    cookie_secure = _bool(os.getenv("COOKIE_SECURE"), False)
    token_hours = int(os.getenv("TOKEN_HOURS", "24"))
    upload_dir = Path(os.getenv("UPLOAD_DIR", str(BASE_DIR / "uploads")))
    storage = os.getenv("STORAGE", "disk")  # "disk" (local folder) or "db" (stored in the database; for hosts without a disk)
    admin_emails = [e.strip().lower() for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()]
    max_upload_mb = int(os.getenv("MAX_UPLOAD_MB", "5"))
    cors_origins = [o for o in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",") if o]
    rate_limit_per_min = int(os.getenv("RATE_LIMIT_PER_MIN", "120"))
    auth_rate_limit_per_min = int(os.getenv("AUTH_RATE_LIMIT_PER_MIN", "20"))
    # Optional local AI (Ollama). If unreachable, AI endpoints say so; nothing is faked.
    ollama_url = os.getenv("AI_PROXY_URL", "https://ahmed-essam-portfolio-tau.vercel.app")
    ollama_text_model = os.getenv("OLLAMA_TEXT_MODEL", "llama3.2:3b")
    ollama_vision_model = os.getenv("OLLAMA_VISION_MODEL", "moondream")
    # Geocoding via public OpenStreetMap Nominatim (free, 1 req/s, needs identifying User-Agent).
    nominatim_url = os.getenv("NOMINATIM_URL", "https://nominatim.openstreetmap.org")
    nominatim_user_agent = os.getenv("NOMINATIM_USER_AGENT", "CityMind/1.0 (self-hosted)")
    geocoding_enabled = _bool(os.getenv("GEOCODING_ENABLED"), True)
    # First admin, created by `python -m app.cli create-admin` or on startup if both are set.
    admin_email = os.getenv("ADMIN_EMAIL")
    admin_password = os.getenv("ADMIN_PASSWORD")
    testing = _bool(os.getenv("CITYMIND_TESTING"), False)


settings = Settings()
