"""OCR for PDF pages that have no text layer (scanned manuals, leaflets with text converted to curves).

Uses Gemini (the same client as the agent: Vertex via ADC, or an API key), one request per page, so each page's
text keeps its own page number and citations stay page-precise. Only pages whose text layer is (nearly) empty
are sent; pages that already have text are never re-read. No system binaries are needed (Tesseract/ocrmypdf are
not on the Cloud Run image or the Windows dev machine).

OCR text is a transcription by a model, not the OEM's text layer: ``extract_pages`` reports which pages were
OCR'd so the library record and audit entry say so.
"""
from __future__ import annotations

import io
import logging
import time
from concurrent.futures import ThreadPoolExecutor

from app.config import get_settings

log = logging.getLogger("linesaathi.ocr")

MIN_TEXT_CHARS = 20  # a page with fewer extracted characters than this is treated as having no text layer
WHOLE_DOC_MAX_BYTES = 20_000_000  # fallback for pages pypdf cannot cut out: send the whole PDF (inline request limit)

PROMPT = (
    "This is one page of an industrial equipment manual, datasheet or leaflet. Transcribe every piece of text on it "
    "exactly as printed, in natural reading order. Put each heading on its own line, keep the original section "
    "numbering (e.g. '7.2 Troubleshooting'), put each numbered step and each table row on its own line with table "
    "cells separated by ' | '. Keep warnings, fault codes, part numbers and units exactly as printed. Do not "
    "translate, summarise, explain or add anything. Output plain text only, no Markdown. If the page has no text, "
    "output nothing."
)


def enabled() -> bool:
    s = get_settings()
    return s.ocr_enabled and s.gemini_enabled


def _single_page_pdf(reader, index: int) -> bytes:
    from pypdf import PdfWriter

    w = PdfWriter()
    w.add_page(reader.pages[index])
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def _ocr_one(client, models: list[str], pdf: bytes, page_no: int, attempts: int = 5, whole_document: bool = False) -> str:
    """OCR one page: ``pdf`` is that page alone, or (``whole_document``) the full PDF when the page cannot be cut out."""
    from google.genai import types

    from app.agent.gemini import TRANSIENT, _error_code, _is_network_error, _retry_after

    prompt = (PROMPT.replace("This is one page of", f"Read ONLY page {page_no} of this PDF, ignore every other page. It is part of")
              if whole_document else PROMPT)
    contents = [types.Part.from_bytes(data=pdf, mime_type="application/pdf"), prompt]
    config = types.GenerateContentConfig(temperature=0.0, max_output_tokens=8192,
                                         automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True))
    last: Exception | None = None
    for model in models:
        for attempt in range(attempts):
            try:
                resp = client.models.generate_content(model=model, contents=contents, config=config)
                return (resp.text or "").strip()
            except Exception as e:  # noqa: BLE001 - classified below
                last = e
                code = _error_code(e)
                if code == 404:
                    break  # retired / unknown model: next one
                if (code in TRANSIENT or _is_network_error(e)) and attempt < attempts - 1:
                    wait = _retry_after(e, attempt)
                    log.warning("OCR page %d: Gemini %s on %s; retrying in %.1fs", page_no, code or type(e).__name__, model, wait)
                    time.sleep(wait)
                    continue
                break
    raise last or RuntimeError("no Gemini model configured for OCR")


def ocr_missing_pages(raw: bytes, pages: list[str]) -> tuple[list[str], list[int]]:
    """Fill pages without a text layer with OCR text. Returns (pages, 1-based numbers of the pages OCR'd).

    A page whose OCR fails keeps its (empty) text: one bad page must not lose the rest of the manual.
    """
    if not enabled():
        return pages, []
    todo = [i for i, p in enumerate(pages) if len(p.strip()) < MIN_TEXT_CHARS]
    if not todo:
        return pages, []
    s = get_settings()
    if len(todo) > s.ocr_max_pages:
        log.warning("OCR: %d pages have no text layer; only the first %d are OCR'd (OCR_MAX_PAGES)", len(todo), s.ocr_max_pages)
        todo = todo[: s.ocr_max_pages]
    try:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(raw))
        if reader.is_encrypted:
            reader.decrypt("")
        if len(reader.pages) != len(pages):
            # pdftotext and pypdf disagree on the page count: OCR text could land on the wrong page and break citations
            log.warning("OCR skipped: text layer has %d pages, the PDF %d", len(pages), len(reader.pages))
            return pages, []
    except Exception:  # noqa: BLE001
        log.exception("OCR: could not split the PDF into pages")
        return pages, []

    from app.agent.gemini import make_client

    client = make_client()
    models = list(dict.fromkeys([m for m in [s.ocr_model, *s.text_models] if m]))
    out = list(pages)
    done: list[int] = []

    def work(i: int) -> tuple[int, str | None]:
        try:
            try:
                page_pdf = _single_page_pdf(reader, i)
            except Exception as e:  # noqa: BLE001 - malformed PDFs (seen: circular object streams in MHS-Handout.pdf)
                if len(raw) > WHOLE_DOC_MAX_BYTES:
                    raise
                log.info("OCR page %d: cannot cut the page out (%s); sending the whole PDF", i + 1, str(e)[:120])
                return i, _ocr_one(client, models, raw, i + 1, whole_document=True)
            return i, _ocr_one(client, models, page_pdf, i + 1)
        except Exception as e:  # noqa: BLE001
            log.warning("OCR page %d failed: %s", i + 1, str(e)[:200])
            return i, None

    started = time.monotonic()
    with ThreadPoolExecutor(max_workers=max(1, s.ocr_concurrency)) as pool:
        for i, text in pool.map(work, todo):
            if text:
                out[i] = text
                done.append(i + 1)
    log.info("OCR: %d of %d text-less pages transcribed in %.1fs", len(done), len(todo), time.monotonic() - started)
    return out, sorted(done)
