"""Runtime configuration loaded strictly from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str
    admin_database_url: str
    session_cookie_name: str
    session_ttl_hours: int
    cookie_secure: bool
    cookie_samesite: str
    cors_origins: tuple[str, ...]
    notice_version: str
    supported_schema_versions: tuple[str, ...]
    model_manifest_enabled: bool


def get_settings() -> Settings:
    """Return runtime settings with safe local defaults (no production secrets)."""
    raw_origins = os.getenv(
        "ARP_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )
    origins = tuple(o.strip() for o in raw_origins.split(",") if o.strip())
    return Settings(
        database_url=os.getenv(
            "ARP_DATABASE_URL",
            "postgresql://arp_app:arp_app_local_dev@127.0.0.1:5432/academic_risk_poc",
        ),
        admin_database_url=os.getenv(
            "ARP_ADMIN_DATABASE_URL",
            "postgresql://postgres@127.0.0.1:5432/postgres",
        ),
        session_cookie_name=os.getenv("ARP_SESSION_COOKIE_NAME", "arp_session"),
        session_ttl_hours=int(os.getenv("ARP_SESSION_TTL_HOURS", "24")),
        cookie_secure=os.getenv("ARP_COOKIE_SECURE", "false").lower() == "true",
        cookie_samesite=os.getenv("ARP_COOKIE_SAMESITE", "lax"),
        cors_origins=origins,
        notice_version=os.getenv("ARP_NOTICE_VERSION", "2026-12-v1"),
        supported_schema_versions=("1.0",),
        # Default MUST remain False until an evaluated model passes O2/O4 gates (FR-005 / SC-04).
        model_manifest_enabled=os.getenv("ARP_MODEL_MANIFEST_ENABLED", "false").lower() == "true",
    )
