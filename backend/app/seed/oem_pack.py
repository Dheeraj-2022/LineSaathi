"""Load the plant's real OEM manuals ("OEM Manuals/") into the document library.

The PDFs are the OEMs' copyright, so they are not committed. ``oem_pack.json`` (committed) maps each file, by
sha256, to the asset it documents. Loading goes through ``documents.ingest_document`` as the plant administrator,
exactly like an upload from the Manuals & SOPs page: sections, page citations, safety tags, audit entries, and
the demo sample notes for that asset are no longer retrieved.

* identical files supplied twice (same sha256) are ingested once and reported as duplicates;
* files without a text layer are reported as needing OCR, never guessed at;
* extracted page text is cached by sha256 (backend/data/oem_cache/) so reloads and eval runs are fast.

Run:  python -m app.seed.oem_pack            (into the configured store)
      python -m app.seed.oem_pack --check    (report only: what would be loaded, duplicates, OCR needs)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
from pathlib import Path

from app.config import BACKEND_DIR, get_settings
from app.core.context import actor_from_user
from app.core.errors import Conflict
from app.db.store import DocumentStore

log = logging.getLogger("linesaathi.oem_pack")

PACK = Path(__file__).with_name("oem_pack.json")
CACHE_DIR = BACKEND_DIR / "data" / "oem_cache"
ORG = "org_demo"
ADMIN = "usr_priya"


def pack() -> dict:
    return json.loads(PACK.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def survey(folder: Path) -> dict:
    """What is in the folder versus the pack: mapped, duplicates, needs-OCR, unmapped, missing, changed."""
    spec = pack()
    by_sha = {d["sha256"]: d for d in spec["documents"]}
    skip_sha = {d["sha256"]: d for d in spec.get("not_ingested", [])}
    out: dict[str, list] = {"mapped": [], "duplicates": [], "needs_ocr": [], "unmapped": [], "missing": [], "changed": []}
    seen: dict[str, str] = {}
    files = sorted(p for p in folder.glob("*") if p.is_file() and p.suffix.lower() in (".pdf", ".txt", ".md")) if folder.is_dir() else []
    for p in files:
        sha = _sha(p)
        if sha in seen:
            out["duplicates"].append({"file": p.name, "same_as": seen[sha]})
            continue
        seen[sha] = p.name
        if sha in by_sha:
            out["mapped"].append({**by_sha[sha], "path": str(p), "found_as": p.name})
        elif sha in skip_sha:
            out["needs_ocr"].append({**skip_sha[sha], "found_as": p.name})
        elif p.name in {d["file"] for d in spec["documents"]}:
            out["changed"].append({"file": p.name, "reason": "sha256 differs from oem_pack.json (new revision?) - review and update the pack"})
        else:
            out["unmapped"].append({"file": p.name, "reason": "not in oem_pack.json - map it to an asset before loading"})
    got = {d["sha256"] for d in out["mapped"]}
    out["missing"] = [{"file": d["file"]} for d in spec["documents"] if d["sha256"] not in got]
    return out


def cached_pages(path: Path, sha: str, cache_dir: Path = CACHE_DIR) -> list[str]:
    return cached_pages_ocr(path, sha, cache_dir)[0]


def cached_pages_ocr(path: Path, sha: str, cache_dir: Path = CACHE_DIR) -> tuple[list[str], list[int]]:
    """Page texts and the pages that were OCR'd. The cache is a list (text layer only, written before OCR existed)
    or {"pages": [...], "ocr_pages": [...]}. A cached document with empty pages is re-extracted once OCR is on."""
    from app.services import ocr
    from app.services.documents import extract_pages_ocr

    cache = cache_dir / f"{sha}.json"
    if cache.exists():
        data = json.loads(cache.read_text(encoding="utf-8"))
        pages, ocr_pages = (data, []) if isinstance(data, list) else (data["pages"], data.get("ocr_pages", []))
        if not (ocr.enabled() and isinstance(data, list) and sum(len(p) for p in pages) < 40):
            return pages, ocr_pages
    pages, ocr_pages = extract_pages_ocr(path.name, path.read_bytes())
    cache_dir.mkdir(parents=True, exist_ok=True)
    payload = {"pages": pages, "ocr_pages": ocr_pages} if ocr_pages else pages
    cache.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return pages, ocr_pages


def load_oem_pack(store: DocumentStore, folder: Path | str | None = None, *, cache_dir: Path = CACHE_DIR) -> dict:
    """Ingest every mapped manual not yet in the library. Idempotent (a document already 'ready' is skipped)."""
    from app.services.documents import BULK_MAX_BYTES, ingest_document

    folder = Path(folder or get_settings().oem_manuals_dir)
    found = survey(folder)
    report = {"folder": str(folder), "ingested": [], "already_loaded": [], "failed": [],
              **{k: v for k, v in found.items() if k != "mapped"}}
    if not found["mapped"]:
        return report
    from app.seed.seed_data import upgrade_demo

    upgrade_demo(store)  # the manuals map to assets a store seeded before 2 Dec 2026 does not have yet
    admin = store.get("users", ADMIN)
    actor = actor_from_user(admin, store.get("organizations", admin["org_id"]))
    loaded = {d.get("sha256") for d in store.query("document_library", [("org_id", "==", ORG)]) if d.get("status") == "ready"}
    for d in found["mapped"]:
        if d["sha256"] in loaded:
            report["already_loaded"].append(d["title"])
            continue
        path = Path(d["path"])
        try:
            pages, ocr_pages = cached_pages_ocr(path, d["sha256"], cache_dir)
            lib = ingest_document(store, actor, filename=d["file"], raw=path.read_bytes(), title=d["title"], doc_type="manual",
                                  make=d.get("make", ""), model=d.get("model", ""), revision=d.get("revision", ""), language="en",
                                  asset_codes=d.get("asset_codes", []), pages=pages, ocr_pages=ocr_pages,
                                  source=f"OEM Manuals/{d['found_as']}",
                                  max_bytes=BULK_MAX_BYTES)
            report["ingested"].append({"title": d["title"], "assets": d.get("asset_codes", []), "pages": lib["pages"],
                                       "sections": lib["sections"], "chunks": lib["chunks"], "safety_sections": lib["safety_sections"]})
        except Conflict:
            report["already_loaded"].append(d["title"])
        except Exception as e:  # one bad file must not stop the others
            log.exception("OEM manual %s failed to load", d["file"])
            report["failed"].append({"file": d["file"], "error": str(e)[:300]})
    return report


def print_report(r: dict) -> None:
    print(f"OEM manuals folder: {r['folder']}")
    for x in r.get("ingested", []):
        print(f"  ingested  {x['title']} -> {', '.join(x['assets'])}: {x['pages']} pages, {x['sections']} sections, "
              f"{x['chunks']} chunks, {x['safety_sections']} safety-tagged")
    for t in r.get("already_loaded", []):
        print(f"  loaded    {t} (already in the library)")
    for x in r.get("duplicates", []):
        print(f"  duplicate {x['file']} = {x['same_as']} (loaded once)")
    for x in r.get("needs_ocr", []):
        print(f"  NOT LOADED {x['found_as']}: {x['reason']}")
    for x in r.get("unmapped", []) + r.get("changed", []):
        print(f"  NOT LOADED {x['file']}: {x['reason']}")
    for x in r.get("missing", []):
        print(f"  missing   {x['file']} (listed in oem_pack.json, not in the folder)")
    for x in r.get("failed", []):
        print(f"  FAILED    {x['file']}: {x['error']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--folder", default=None)
    ap.add_argument("--check", action="store_true", help="report only, load nothing")
    args = ap.parse_args()
    folder = Path(args.folder or get_settings().oem_manuals_dir)
    if args.check:
        s = survey(folder)
        print_report({"folder": str(folder), "ingested": [], "already_loaded": [], **{k: v for k, v in s.items() if k != "mapped"}})
        for d in s["mapped"]:
            print(f"  would load {d['title']} -> {', '.join(d['asset_codes'])}")
    else:
        from app.db.store import get_store
        from app.seed.seed_data import upgrade_demo

        st = get_store()
        up = upgrade_demo(st)  # a store seeded before the OEM-manual assets existed
        if up.get("upgraded"):
            print(f"demo data upgraded: added users {up['users']}, assets {up['assets']}")
        if hasattr(st, "deferred"):
            with st.deferred():
                rep = load_oem_pack(st, folder)
        else:
            rep = load_oem_pack(st, folder)
        print_report(rep)
