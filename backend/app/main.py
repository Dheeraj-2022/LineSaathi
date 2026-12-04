from __future__ import annotations

import asyncio
import logging
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from app.api import auth, routes, voice
from app.config import get_settings
from app.core import logredact
from app.core.errors import DomainError
from app.db.store import AppendOnlyViolation, get_store
from app.services.events import hub

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("linesaathi")
logredact.install()  # WebSocket URLs carry ?token=: never log it


@asynccontextmanager
async def lifespan(app: FastAPI):
    logredact.install()  # again, in case the server reconfigured its loggers after import
    hub.bind_loop(asyncio.get_running_loop())
    s = get_settings()
    if s.env == "production" and (s.jwt_secret.startswith("dev-only") or len(s.jwt_secret) < 32):
        raise RuntimeError("JWT_SECRET must be set to a strong secret (>= 32 chars) in production (Secret Manager)")
    store = get_store()
    if s.seed_on_startup and store.is_empty():
        from app.seed.seed_data import seed

        log.info("Empty store - seeding demonstration data")
        seed(store)
    if s.seed_on_startup:
        from app.seed.seed_data import upgrade_demo

        up = upgrade_demo(store)
        if up.get("upgraded"):
            log.info("Demo data upgraded: added users %s, assets %s", up["users"], up["assets"])
    if s.load_oem_pack_on_startup and s.env != "test" and Path(s.oem_manuals_dir).is_dir() and store.get("users", "usr_priya"):
        # real OEM manuals for the demo plant: ~2 min the first time (text extraction), seconds afterwards (cached,
        # already-loaded documents are skipped). In a thread so the API is up meanwhile.
        def load_manuals() -> None:
            from app.seed.oem_pack import load_oem_pack

            try:
                r = load_oem_pack(store, s.oem_manuals_dir)
                log.info("OEM manuals: %d ingested, %d already loaded, %d not loaded (see oem_pack.json), %d duplicates, %d failed",
                         len(r["ingested"]), len(r["already_loaded"]), len(r["needs_ocr"]), len(r["duplicates"]), len(r["failed"]))
            except Exception:
                log.exception("Loading the OEM manual pack failed")

        asyncio.get_running_loop().run_in_executor(None, load_manuals)
    log.info("LineSaathi started (store=%s, gemini=%s, live_model=%s)", store.backend_name, s.gemini_enabled, s.gemini_live_model)
    yield


def create_app() -> FastAPI:
    s = get_settings()
    app = FastAPI(title="LineSaathi API", version="1.0.0", lifespan=lifespan,
                  description="Voice-driven maintenance workflow. Gemini proposes; the deterministic write gate validates and commits; "
                              "humans approve above their limits.")
    app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in s.cors_origins.split(",") if o.strip()],
                       allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

    @app.exception_handler(DomainError)
    async def domain_error(_: Request, e: DomainError):
        return JSONResponse(status_code=e.status_code, content={"error": e.code, "message": e.message, "details": e.details})

    @app.exception_handler(AppendOnlyViolation)
    async def append_only(_: Request, e: AppendOnlyViolation):
        return JSONResponse(status_code=403, content={"error": "append_only", "message": str(e)})

    @app.exception_handler(Exception)
    async def unexpected(request: Request, e: Exception):
        # Anything unhandled: log the traceback under an id and answer in the API's JSON error shape (never a bare
        # "Internal Server Error" text the client cannot parse). Internal details stay in the log, not the response.
        err_id = uuid.uuid4().hex[:8]
        log.error("Unhandled error %s on %s %s", err_id, request.method, request.url.path, exc_info=e)
        return JSONResponse(status_code=500, content={
            "error": "internal", "message": f"The server hit an unexpected error. Try again; if it keeps happening, "
                                            f"report error id {err_id}.", "details": {"error_id": err_id}})

    @app.get("/api/health", tags=["system"])
    def health():
        # demo_logins: whether the sign-in page may list the demo accounts (SHOW_DEMO_LOGINS); off for a real plant
        return {"status": "ok", "store": get_store().backend_name, "demo_logins": get_settings().show_demo_logins}

    app.include_router(auth.router)
    app.include_router(routes.router)
    app.include_router(voice.router)

    dist = Path(s.frontend_dist)
    if dist.exists() and (dist / "index.html").exists():
        # No StaticFiles mount at /assets: Vite's build folder shares that prefix with the app's /assets/:id pages,
        # and a mount would turn a reload of an asset page into a 404. The catch-all serves real files first.

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str):
            f = dist / path
            if path and f.is_file() and dist in f.resolve().parents:
                return FileResponse(f)
            return FileResponse(dist / "index.html")

    return app


app = create_app()
