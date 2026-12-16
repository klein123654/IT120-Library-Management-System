"""Settings come from environment variables (set in .env and passed in by Docker Compose)."""
import os


def _database_url() -> str:
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    host = os.environ.get("DB_HOST", "localhost")
    port = os.environ.get("DB_PORT", "5432")
    name = os.environ.get("POSTGRES_DB", "library")
    user = os.environ.get("POSTGRES_USER", "library")
    password = os.environ.get("POSTGRES_PASSWORD", "")
    return f"postgresql://{user}:{password}@{host}:{port}/{name}"


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-not-secret")
    DATABASE_URL = _database_url()
    LOAN_DAYS = int(os.environ.get("LOAN_DAYS", "14"))
    MAX_LOANS_PER_MEMBER = int(os.environ.get("MAX_LOANS_PER_MEMBER", "3"))
    APP_NAME = os.environ.get("APP_NAME", "Library Management System")
