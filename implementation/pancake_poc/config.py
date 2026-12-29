# implementations/pancake_poc/config.py

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, UTC
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(REPO_ROOT / ".env")


def _read_db_port_from_file() -> str:
    port_file = REPO_ROOT / "implementation" / ".pancake_db_port"  # written by setup_postgres_docker.sh
    if port_file.exists():
        return port_file.read_text().strip()
    return "15432"  # sensible default


def utcnow_iso_z() -> str:
    """Return current UTC time as ISO-8601 string with Z suffix."""
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class Settings:
    terrapipe_secret: str = os.getenv("TERRAPIPE_SECRET") or ""
    terrapipe_client: str = os.getenv("TERRAPIPE_CLIENT", "Dev")
    test_geoid: str = os.getenv("TEST_GEOID") or ""

    openai_api_key: str = os.getenv("OPENAI_API_KEY") or ""

    db_port: str = os.getenv("DB_PORT") or _read_db_port_from_file()
    pancake_db_name: str = os.getenv("PANCAKE_DB_NAME") or "pancake_poc"
    traditional_db_name: str = os.getenv("TRADITIONAL_DB_NAME") or "traditional_poc"
    db_user: str = os.getenv("PANCAKE_DB_USER") or "pancake_user"
    db_password: str = os.getenv("PANCAKE_DB_PASS") or "pancake_pass"
    db_host: str = os.getenv("PANCAKE_DB_HOST") or "localhost"

    tap_http_timeout: int = int(os.getenv("TAP_HTTP_TIMEOUT") or 30)
    bite_schema_version: str = "1.0"


settings = Settings()

# Fail fast if critical env vars are missing
if not settings.terrapipe_secret:
    raise RuntimeError("TERRAPIPE_SECRET is not set in environment")
if not settings.openai_api_key:
    raise RuntimeError("OPENAI_API_KEY is not set in environment")
if not settings.test_geoid:
    raise RuntimeError("TEST_GEOID is not set in environment")
