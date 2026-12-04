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
    # The sign-in page lists the seeded demo accounts (and their shared password) only when this is true.
    # Keep it on for a demo deployment; set SHOW_DEMO_LOGINS=false for a real plant.
    show_demo_logins: bool = True

    # --- Gemini -------------------------------------------------------------
    # Verified with a real key on 2 Dec 2026: gemini-3.8-live connects over the Live API (v1beta) although
    # models.list() does not show it, and gemini-2.5-flash is listed but returns 404 "no longer available to
    # new users". So availability is checked with a real call (see agent/gemini.verify_models), and the text
    # agent walks GEMINI_TEXT_FALLBACK_MODELS when the configured model is retired.
    gemini_api_key: str | None = None
    gemini_use_vertex: bool = False
    gcp_project: str | None = None
    # Verified on Vertex 3 Dec 2026: the text models (gemini-3.5-flash-lite etc.) answer only in "global", while
    # gemini-3.8-live connects only in regional endpoints (us-central1, asia-south1) - not in "global".
    gcp_location: str = "global"
    gemini_live_location: str | None = "asia-south1"  # Vertex location for the Live API; None = gcp_location
    gemini_live_model: str = "gemini-3.8-live"
    gemini_text_model: str = "gemini-3.5-flash-lite"
    gemini_text_fallback_models: str = "gemini-3.5-flash,gemini-3.8-flash"  # comma-separated, tried in order on 404
    gemini_text_rpm: int | None = None  # client-side request pacing (free tier: 15/min); None = no pacing
    gemini_voice_name: str | None = None

    # --- Rate limits on the paid Gemini paths (per user; 0 = unlimited; the offline agent is never limited) ---
    voice_sessions_per_hour: int = 30
    voice_concurrent_sessions: int = 2
    voice_turns_per_minute: int = 20
    voice_live_max_minutes: int = 30

    # --- Knowledge ----------------------------------------------------------
    # Folder of real OEM manuals + oem_pack.json (see app/seed/oem_pack.py). Loaded after the demo seed when present.
    oem_manuals_dir: str = str(BACKEND_DIR.parent / "OEM Manuals")
    load_oem_pack_on_startup: bool = True
    # OCR of PDF pages without a text layer (scanned manuals), via Gemini (see app/services/ocr.py).
    # Needs Gemini configured; OCR_MODEL empty = the text model + its fallbacks.
    ocr_enabled: bool = True
    ocr_model: str | None = None
    ocr_max_pages: int = 300  # per document
    ocr_concurrency: int = 4  # parallel page requests

    # --- Optional Google integrations -------------------------------------
    google_chat_webhook_url: str | None = None
    public_url: str = "http://localhost:5173"  # used for links in Google Chat approval cards
    bigquery_audit_table: str | None = None  # "project.dataset.table"

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    frontend_dist: str = str(BACKEND_DIR.parent / "frontend" / "dist")

    @property
    def gemini_enabled(self) -> bool:
        return bool(self.gemini_api_key) or (self.gemini_use_vertex and bool(self.gcp_project))

    @property
    def text_models(self) -> list[str]:
        """The configured text model first, then the fallbacks (deduplicated, order kept)."""
        names = [self.gemini_text_model] + [m.strip() for m in self.gemini_text_fallback_models.split(",")]
        return list(dict.fromkeys(m for m in names if m))


@lru_cache
def get_settings() -> Settings:
    return Settings()
