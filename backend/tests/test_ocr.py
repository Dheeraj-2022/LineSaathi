"""OCR of PDF pages without a text layer (Gemini is stubbed: tests never call a real model)."""
from __future__ import annotations

import pytest

from app.config import get_settings
from app.core.errors import ValidationFailed
from app.services import documents, ocr
from tests.test_documents_baseline import make_pdf

SCANNED_PAGE = ("7.2 Loss of pressure\nWARNING: bleed the accumulator to 0 bar and apply lockout before opening any hydraulic line.\n"
                "Replace seal kit SK-250 when oil seeps at the gland.")


@pytest.fixture
def gemini_ocr(monkeypatch):
    """OCR on, with a fake Gemini that 'reads' every page it is sent."""
    s = get_settings()
    monkeypatch.setattr(s, "ocr_enabled", True)
    monkeypatch.setattr(s, "gemini_api_key", "test-key")
    sent: list[int] = []

    def fake_ocr_one(client, models, pdf, page_no, attempts=5, whole_document=False):
        assert pdf.startswith(b"%PDF-") and models
        sent.append(page_no)
        return SCANNED_PAGE

    monkeypatch.setattr(ocr, "_ocr_one", fake_ocr_one)
    monkeypatch.setattr("app.agent.gemini.make_client", lambda live=False: object())
    return sent


def test_only_pages_without_text_are_ocrd(gemini_ocr):
    raw = make_pdf([["1. INTRODUCTION", "This manual covers the BP-250 hydraulic press."], [], ["8.1 Oil specification", "Use ISO VG 68 oil."]])
    pages, ocr_pages = documents.extract_pages_ocr("scan.pdf", raw)
    assert gemini_ocr == [2] and ocr_pages == [2]
    assert "BP-250 hydraulic press" in pages[0] and "SK-250" in pages[1] and "ISO VG 68" in pages[2]


def test_scanned_pdf_is_ingested_with_ocr_marked(store, actor, gemini_ocr):
    raw = make_pdf([[], []])
    lib = documents.ingest_document(store, actor("usr_priya"), filename="scan.pdf", raw=raw, title="Scanned BP-250 manual",
                                    make="Bharat Presses", model="BP-250")
    assert lib["status"] == "ready" and lib["ocr_pages"] == [1, 2]
    chunks = [c for c in store.query("manuals", [("document_id", "==", lib["id"])])]
    assert chunks and all(c["ocr"] for c in chunks) and any(c["safety"] for c in chunks)


def test_ocr_off_keeps_the_scanned_pdf_rejection(store, actor):
    assert not ocr.enabled()  # conftest: Gemini is not configured in tests
    with pytest.raises(ValidationFailed, match="OCR is off"):
        documents.ingest_document(store, actor("usr_priya"), filename="scan.pdf", raw=make_pdf([[], []]), title="Scanned manual")
