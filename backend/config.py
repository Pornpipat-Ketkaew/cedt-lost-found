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

# ---------- Email verification ----------
# Proving you own an email address matters: without it, anyone could sign up
# with a TA's email from STAFF_EMAILS and get staff rights.
#   ""         -> no emails are sent. Accounts work, but nobody can become staff.
#   "console"  -> codes are printed in the server log (for local development).
#   "resend"   -> send with Resend (https://resend.com, free plan).
#   "brevo"    -> send with Brevo (https://brevo.com, free plan).
# Render's free plan blocks SMTP ports, so real emails go through an HTTPS API.
EMAIL_PROVIDER = os.getenv("EMAIL_PROVIDER", "").strip().lower()
EMAIL_API_KEY = os.getenv("EMAIL_API_KEY", "")
EMAIL_FROM = os.getenv("EMAIL_FROM", "CEDT Lost & Found <onboarding@resend.dev>")
# When this is on, you must verify your email before you can post or claim.
EMAIL_VERIFICATION = bool(EMAIL_PROVIDER)

# Run database migrations (Alembic) when the server starts.
RUN_MIGRATIONS = os.getenv("RUN_MIGRATIONS", "1") == "1"
