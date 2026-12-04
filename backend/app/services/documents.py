"""OEM manual and SOP ingestion.

A plant uploads its real OEM manuals (PDF with a text layer, or .txt / .md) and
SOPs. Each file is split into numbered sections with page ranges, chunked for
retrieval, tagged with safety content and the catalogue part numbers it
mentions, and stored as ``manuals`` / ``sops`` chunks with
``provenance = "oem_upload"`` (or ``"plant_sop"``) and a citation.

The demo seed's short texts carry ``provenance = "demo_sample"``. Retrieval
prefers uploaded documents: once an OEM manual covers a machine, the demo
samples for that machine are no longer returned (see ``knowledge.search_documents``).

Firestore limits a transaction to 500 writes, so chunks are written in batches
and the library record moves ``ingesting -> ready`` only when every batch has
committed. Chunks of a document that is not ``ready`` are never retrieved.
"""
from __future__ import annotations

import hashlib
import io
import re
from dataclasses import dataclass, field

from app.core.context import Actor, Tenant
from app.core.errors import Conflict, ValidationFailed
from app.core.util import new_id, now_iso
from app.db.store import DocumentStore
from app.services.admin import _audited
from app.services.knowledge import SAMPLE_PROVENANCE as SAMPLE
from app.services.knowledge import chunk_applies
from app.services.language import compact_code

MAX_BYTES = 25_000_000  # browser uploads (Cloud Run caps HTTP/1 request bodies at 32 MB)
BULK_MAX_BYTES = 150_000_000  # server-side bulk load of an OEM manual pack (scanned-image manuals reach ~50 MB)
MAX_CHUNK_CHARS = 1400
CHUNK_OVERLAP = 200
BATCH = 400  # writes per transaction (Firestore max is 500)

UPLOADED = {"manual": "oem_upload", "sop": "plant_sop"}

# Section headings found in OEM manuals: "7.2 Troubleshooting", "§7.2 ...", "Chapter 7 ...", "SECTION 4 ...", "4. MAINTENANCE"
# Case matters: "7.2 Troubleshooting" and "4. MAINTENANCE" are headings, "1. Check the wiring" (a step) and
# "0.00 kHz to maximum" (a value) are not. Only the chapter/section/part keyword is case-insensitive.
_HEADING = re.compile(
    r"^\s*(?:§\s*\d+(?:\.\d+)*\.?\s+\S.*"
    r"|(?i:chapter|section|part)\s+[\dIVXivx]+[\s.:-]+\S.*"
    r"|[1-9]\d?(?:\.\d{1,2}){1,3}\.?\s+[A-Z(].{2,90}"
    r"|[1-9]\d?\.\s+[A-Z][A-Z0-9 ,&/()-]{3,80})\s*$"
)
_SAFETY = re.compile(
    r"\b(warning|danger|caution|lockout|tagout|loto|lock[- ]out|isolat(?:e|ion)|de-?energi[sz]e|ppe|hazard|"
    r"never\s+(?:work|reach|stand|adjust|open))\b|चेतावनी|खतरा|सावधान|ಎಚ್ಚರಿಕೆ|ಅಪಾಯ|எச்சரிக்கை|ஆபத்து",
    re.IGNORECASE,
)


@dataclass
class Section:
    heading: str
    page_start: int
    page_end: int
    text: str
    marks: list = field(default_factory=list)  # (offset in text where a page starts, page number)

    def page_at(self, offset: int) -> int:
        page = self.page_start
        for off, pno in self.marks:
            if off > offset:
                break
            page = pno
        return page


# ------------------------------------------------------------------ extraction
PDFTOTEXT_TIMEOUT_S = 240


def _pdftotext(raw: bytes) -> list[str] | None:
    """Poppler's pdftotext, when installed (Docker image: poppler-utils). Pages are separated by form feeds.

    Measured on the plant's real OEM manuals (2 Dec 2026): L&T CX2000, 182 pages, 2 s with pdftotext vs 32 s
    with pypdf, which also recovered only ~55% of the text. Returns None when the tool is unavailable or fails.
    """
    import shutil
    import subprocess

    import os
    import tempfile

    exe = shutil.which("pdftotext")
    if not exe:
        return None
    # PDF input must be a real file: pdftotext needs to seek, and reading from stdin returns nothing on some builds
    fd, tmp = tempfile.mkstemp(suffix=".pdf")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(raw)
        out = subprocess.run([exe, "-raw", "-enc", "UTF-8", tmp, "-"], capture_output=True, timeout=PDFTOTEXT_TIMEOUT_S, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass
    if out.returncode != 0 or not out.stdout:
        return None
    pages = out.stdout.decode("utf-8", errors="replace").split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]  # pdftotext ends the last page with a form feed
    return pages


def extract_pages(filename: str, raw: bytes) -> list[str]:
    return extract_pages_ocr(filename, raw)[0]


def extract_pages_ocr(filename: str, raw: bytes) -> tuple[list[str], list[int]]:
    """Page texts, plus the 1-based numbers of PDF pages that had no text layer and were OCR'd (see services/ocr.py)."""
    pages = _extract_text_layer(filename, raw)
    if filename.lower().endswith(".pdf") or raw[:5] == b"%PDF-":
        from app.services.ocr import ocr_missing_pages

        filled, ocr_pages = ocr_missing_pages(raw, pages)
        return [_clean(p) for p in filled], ocr_pages
    return pages, []


def _extract_text_layer(filename: str, raw: bytes) -> list[str]:
    name = filename.lower()
    if name.endswith(".pdf") or raw[:5] == b"%PDF-":
        fast = _pdftotext(raw)
        if fast is not None:
            return [_clean(p) for p in fast]
        try:
            from pypdf import PdfReader
        except ImportError as e:  # pragma: no cover - listed in requirements.txt
            raise ValidationFailed("PDF support is not installed on the server (pypdf)") from e
        try:
            reader = PdfReader(io.BytesIO(raw))
            if reader.is_encrypted:
                reader.decrypt("")
            pages = [(p.extract_text() or "") for p in reader.pages]
        except Exception as e:
            raise ValidationFailed(f"Could not read the PDF: {e}") from e
        return [_clean(p) for p in pages]
    if name.endswith((".txt", ".md", ".text")):
        text = raw.decode("utf-8-sig", errors="replace")
        # form feeds mark pages in text exports; otherwise the whole file is page 1
        return [_clean(p) for p in text.split("\f")]
    raise ValidationFailed("Upload a PDF, .txt or .md file")


def _clean(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("­", "")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)  # de-hyphenate line breaks
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def split_sections(pages: list[str]) -> list[Section]:
    sections: list[Section] = []
    cur: Section | None = None
    for pno, page in enumerate(pages, start=1):
        for line in page.split("\n"):
            s = line.strip()
            if not s:
                continue
            if _HEADING.match(s) and not _looks_like_toc(s):
                if cur and cur.text.strip():
                    sections.append(cur)
                cur = Section(heading=s[:120], page_start=pno, page_end=pno, text="")
                continue
            if cur is None:
                cur = Section(heading="", page_start=pno, page_end=pno, text="")
            if not cur.marks or cur.marks[-1][1] != pno:
                cur.marks.append((len(cur.text), pno))
            cur.text += s + "\n"
            cur.page_end = pno
    if cur and cur.text.strip():
        sections.append(cur)
    return sections


def _looks_like_toc(line: str) -> bool:
    # "7.2 Troubleshooting ........ 45" is a table-of-contents entry, not a heading
    return bool(re.search(r"\.{4,}\s*\d+\s*$", line))


def chunk_section(sec: Section) -> list[str]:
    return [body for body, _, _ in chunk_section_pages(sec)]


def chunk_section_pages(sec: Section) -> list[tuple[str, int, int]]:
    """Chunks of a section with the pages *that chunk's text* came from, so a citation points at the right page
    of a long chapter rather than at the whole chapter's page range."""
    text = sec.text.rstrip()
    if len(text) <= MAX_CHUNK_CHARS:
        return [(text.strip(), sec.page_start, sec.page_end)] if text.strip() else []
    out, start = [], 0
    while start < len(text):
        end = min(len(text), start + MAX_CHUNK_CHARS)
        if end < len(text):  # break at a sentence or line end when possible
            cut = max(text.rfind(". ", start + MAX_CHUNK_CHARS // 2, end), text.rfind("\n", start + MAX_CHUNK_CHARS // 2, end))
            if cut > start:
                end = cut + 1
        body = text[start:end].strip()
        if body:
            out.append((body, sec.page_at(start), sec.page_at(max(start, end - 2))))
        if end >= len(text):
            break
        start = max(end - CHUNK_OVERLAP, start + 1)
    return out


def part_numbers_in(text: str, catalogue: list[str]) -> list[str]:
    compact = compact_code(text)
    found = [pn for pn in catalogue if compact_code(pn) and compact_code(pn) in compact]
    return sorted({c for c in found if not any(c != o and compact_code(c) in compact_code(o) for o in found)})


# ------------------------------------------------------------------ ingestion
def ingest_document(store: DocumentStore, actor: Actor, *, filename: str, raw: bytes, title: str, doc_type: str = "manual",
                    make: str = "", model: str = "", revision: str = "", language: str = "en",
                    asset_types: list[str] | None = None, asset_codes: list[str] | None = None,
                    pages: list[str] | None = None, ocr_pages: list[int] | None = None, source: str = "",
                    max_bytes: int = MAX_BYTES) -> dict:
    """Ingest one manual / SOP. ``pages`` may carry text already extracted from ``raw`` (bulk loads cache it), with
    ``ocr_pages`` naming the pages whose text came from OCR; ``raw`` is still required, because its sha256
    identifies the document."""
    actor.require("admin.manage")
    if doc_type not in UPLOADED:
        raise ValidationFailed("doc_type must be 'manual' or 'sop'")
    if not raw:
        raise ValidationFailed("The file is empty")
    if len(raw) > max_bytes:
        raise ValidationFailed(f"File larger than {max_bytes // 1_000_000} MB. Load large manuals on the server with "
                               "'python -m app.seed.oem_pack' (Cloud Run caps uploads at 32 MB), or compress the PDF's images.")
    title = (title or filename).strip()
    if len(title) < 3:
        raise ValidationFailed("Give the document a title")
    t = Tenant(store, actor.org_id)
    sha = hashlib.sha256(raw).hexdigest()
    dup = t.first("document_library", [("sha256", "==", sha)])
    if dup and dup.get("status") in ("ready", "ingesting"):
        raise Conflict(f"This file is already in the library as '{dup['title']}'")
    asset_codes = [c.strip().upper() for c in (asset_codes or []) if c.strip()]
    asset_types = [a.strip() for a in (asset_types or []) if a.strip()]
    known_codes = {a["code"] for a in t.list("assets")}
    unknown = [c for c in asset_codes if c not in known_codes]
    if unknown:
        raise ValidationFailed(f"Unknown asset code(s): {', '.join(unknown)}")

    if pages is not None:
        pages, ocr_pages = [_clean(p) for p in pages], list(ocr_pages or [])
    else:
        pages, ocr_pages = extract_pages_ocr(filename, raw)
    ocr_set = set(ocr_pages)
    chars = sum(len(p) for p in pages)
    if chars < 40:
        from app.services.ocr import enabled as ocr_enabled

        if ocr_enabled():
            raise ValidationFailed("No extractable text, even after OCR. Check that the file is a readable manual (not blank or a photo of a diagram).")
        raise ValidationFailed("No extractable text. This looks like a scanned PDF and OCR is off on this server "
                               "(it needs Gemini configured and OCR_ENABLED=true): run OCR (e.g. ocrmypdf) and upload again.")
    sections = split_sections(pages)
    catalogue = [p["part_number"] for p in t.list("spare_parts")]
    provenance = UPLOADED[doc_type]
    lib_id = new_id("lib_")
    base = {"org_id": actor.org_id, "doc_type": doc_type, "title": title, "asset_types": asset_types, "asset_codes": asset_codes,
            "make": make.strip(), "model": model.strip(), "provenance": provenance, "document_id": lib_id, "language": language,
            "revision": revision.strip()}
    chunks: list[dict] = []
    for sec in sections:
        for i, (body, p0, p1) in enumerate(chunk_section_pages(sec)):
            heading = sec.heading or (f"Page {p0}" if p0 == p1 else f"Pages {p0}-{p1}")
            chunks.append({**base, "section": heading + (f" (part {i + 1})" if i else ""), "content": body,
                           "page_start": p0, "page_end": p1, "ocr": any(p in ocr_set for p in range(p0, p1 + 1)),
                           "safety": bool(_SAFETY.search(body) or _SAFETY.search(sec.heading)),
                           "part_numbers": part_numbers_in(body, catalogue)})
    if not chunks:
        raise ValidationFailed("No sections could be extracted from this document")

    lib = {"org_id": actor.org_id, "title": title, "doc_type": doc_type, "filename": filename, "sha256": sha, "bytes": len(raw),
           "pages": len(pages), "ocr_pages": sorted(ocr_set), "sections": len(sections), "chunks": len(chunks), "make": make.strip(), "model": model.strip(),
           "revision": revision.strip(), "language": language, "asset_types": asset_types, "asset_codes": asset_codes,
           "provenance": provenance, "source": source.strip(), "status": "ingesting", "uploaded_by": actor.user_id,
           "uploaded_by_name": actor.name,
           "uploaded_at": now_iso(), "safety_sections": sum(c["safety"] for c in chunks),
           "part_numbers": sorted({pn for c in chunks for pn in c["part_numbers"]})}
    _audited(store, actor, actor.org_id, lambda txn: txn.create("document_library", lib_id, lib), "document.upload_started",
             "document", lib_id, f"{doc_type.upper()} '{title}' upload started ({len(pages)} pages)")
    coll = "manuals" if doc_type == "manual" else "sops"
    try:
        for i in range(0, len(chunks), BATCH):
            batch = chunks[i:i + BATCH]

            def write(txn, batch=batch, start=i):
                for j, c in enumerate(batch):
                    txn.create(coll, f"{lib_id}_{start + j:05d}", c)

            store.transaction(write)
    except Exception:
        _audited(store, actor, actor.org_id, lambda txn: txn.update("document_library", lib_id, {"status": "failed"}),
                 "document.upload_failed", "document", lib_id, f"'{title}' ingestion failed; its sections are not searchable")
        raise
    patch = {"status": "ready", "ready_at": now_iso()}
    _audited(store, actor, actor.org_id, lambda txn: txn.update("document_library", lib_id, patch), "document.ingested", "document",
             lib_id, f"{doc_type.upper()} '{title}' ingested: {len(pages)} pages, {len(sections)} sections, {len(chunks)} chunks"
             + (f", {len(ocr_set)} pages OCR'd" if ocr_set else ""),
             {"sha256": sha, "safety_sections": lib["safety_sections"], "part_numbers": lib["part_numbers"], "ocr_pages": sorted(ocr_set)})
    return {**lib, **patch, "id": lib_id}


def withdraw_document(store: DocumentStore, actor: Actor, lib_id: str, reason: str = "") -> dict:
    """Superseded or wrong manuals are withdrawn (kept for audit, never retrieved again)."""
    actor.require("admin.manage")
    t = Tenant(store, actor.org_id)
    doc = t.get("document_library", lib_id)
    patch = {"status": "withdrawn", "withdrawn_at": now_iso(), "withdrawn_by": actor.name, "withdraw_reason": reason}
    _audited(store, actor, actor.org_id, lambda txn: txn.update("document_library", lib_id, patch), "document.withdrawn", "document",
             lib_id, f"'{doc['title']}' withdrawn{': ' + reason if reason else ''}")
    return {**doc, **patch}


def library(t: Tenant) -> dict:
    docs = t.list("document_library", order_by="uploaded_at", desc=True)
    samples = [c for c in t.list("manuals") + t.list("sops") if c.get("provenance") == SAMPLE]
    assets = t.list("assets", [("active", "==", True)])
    ready = [d for d in docs if d.get("status") == "ready"]
    covered = [a["code"] for a in assets if any(_doc_covers(d, a) for d in ready if d["doc_type"] == "manual")]
    return {"documents": docs, "sample_sections": len(samples),
            "sample_titles": sorted({c["title"] for c in samples}),
            "coverage": {"assets": len(assets), "with_oem_manual": len(covered), "covered_codes": covered,
                         "missing_codes": [a["code"] for a in assets if a["code"] not in covered]}}


def _doc_covers(doc: dict, asset: dict) -> bool:
    return chunk_applies(doc, asset)
