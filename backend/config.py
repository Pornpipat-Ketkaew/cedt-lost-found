"""App settings, read from environment variables (or the .env file).

Every value has a safe default for local development, so the app runs
without any setup. In production, set them in the hosting dashboard.
"""
import os
from dotenv import load_dotenv

load_dotenv()


def _csv(name: str, default: str = "") -> list[str]:
    """Read a comma-separated environment variable as a list."""
    return [part.strip() for part in os.getenv(name, default).split(",") if part.strip()]


DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5432/lostfound"
)
# Hosting services (Neon, Render) give "postgres://..." or "postgresql://...".
# SQLAlchemy needs to be told to use the psycopg driver.
for _prefix in ("postgres://", "postgresql://"):
    if DATABASE_URL.startswith(_prefix):
        DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len(_prefix):]

# Used to sign login tokens. Anyone who knows it can log in as anyone,
# so production must set its own long random value.
SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-secret-key-change-me-in-production")
TOKEN_EXPIRE_MINUTES = int(os.getenv("TOKEN_EXPIRE_MINUTES", str(60 * 24 * 7)))

MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "5"))

# Websites allowed to call this API from the browser (the React app).
CORS_ORIGINS = _csv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")

# These emails get the "staff" role when they register (TAs, office staff).
STAFF_EMAILS = {email.lower() for email in _csv("STAFF_EMAILS")}

# If set, only these email domains can register, e.g. "student.chula.ac.th,chula.ac.th".
ALLOWED_EMAIL_DOMAINS = {domain.lower() for domain in _csv("ALLOWED_EMAIL_DOMAINS")}
