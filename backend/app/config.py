"""Runtime configuration (12-factor; every value comes from env / .env)."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    env: Literal["development", "test", "production"] = "development"
    app_name: str = "LineSaathi"

    # --- Auth ---------------------------------------------------------------
    jwt_secret: str = "dev-only-change-me-linesaathi-secret-0123456789"
    jwt_ttl_minutes: int = 12 * 60

    # --- Data store ---------------------------------------------------------
    # "firestore" = Google Cloud Firestore (production / emulator)
    # "local"     = in-process document store persisted to a JSON file (development fallback)
    store_backend: Literal["firestore", "local"] = "local"
    local_store_path: str = str(BACKEND_DIR / "data" / "localstore.json")
    firestore_project: str | None = None
    firestore_database: str = "(default)"
    seed_on_startup: bool = True

    # --- Gemini -------------------------------------------------------------
    # Verified against Google docs (Nov 2026): gemini-3.8-live is the GA Live API
    # native-audio model on both the Gemini API and Vertex. Kept configurable and
    # checked at startup with models.list() when a key is present.
    gemini_api_key: str | None = None
    gemini_use_vertex: bool = False
    gcp_project: str | None = None
    gcp_location: str = "us-central1"
    gemini_live_model: str = "gemini-3.8-live"
    gemini_text_model: str = "gemini-2.5-flash"
    gemini_voice_name: str | None = None

    # --- Optional Google integrations -------------------------------------
    google_chat_webhook_url: str | None = None
    public_url: str = "http://localhost:5173"  # used for links in Google Chat approval cards
    bigquery_audit_table: str | None = None  # "project.dataset.table"

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    frontend_dist: str = str(BACKEND_DIR.parent / "frontend" / "dist")

    @property
    def gemini_enabled(self) -> bool:
        return bool(self.gemini_api_key) or (self.gemini_use_vertex and bool(self.gcp_project))


@lru_cache
def get_settings() -> Settings:
    return Settings()
