"""OEM manual ingestion (real documents supersede demo samples) and the plant-measured baseline."""
from __future__ import annotations

import pytest

from app.agent.tools import AgentSession, Toolbox
from app.core.errors import Conflict, Forbidden, ValidationFailed
from app.services import baseline, documents, knowledge


def make_pdf(pages: list[list[str]]) -> bytes:
    """Minimal valid PDF with a text layer (one Helvetica text line per string)."""
    objs: list[bytes] = []
    n_pages = len(pages)
    kids = " ".join(f"{3 + 2 * i} 0 R" for i in range(n_pages))
    objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objs.append(f"<< /Type /Pages /Kids [{kids}] /Count {n_pages} >>".encode())
    font_id = 3 + 2 * n_pages
    for i, lines in enumerate(pages):
        content = "BT /F1 11 Tf 50 780 Td 14 TL " + " ".join(f"({ln.replace('(', '[').replace(')', ']')}) Tj T*" for ln in lines) + " ET"
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 {font_id} 0 R >> >> "
                    f"/Contents {4 + 2 * i} 0 R >>".encode())
        data = content.encode("latin-1")
        objs.append(b"<< /Length " + str(len(data)).encode() + b" >>\nstream\n" + data + b"\nendstream")
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for n, body in enumerate(objs, start=1):
        offsets.append(len(out))
        out += f"{n} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


MANUAL_TXT = (
    "BP-250 Operation and Maintenance Manual\nContents\n7.2 Loss of pressure ........ 2\n"
    "\f"
    "7.2 Loss of pressure\nIf the ram slows under load and system pressure falls below 180 bar, check the main cylinder seals.\n"
    "Replace seal kit SK-250 when oil seeps at the gland. Then check return filter HF-10.\n"
    "7.3 WARNING - hydraulic energy\nWARNING: bleed the accumulator to 0 bar and apply lockout before opening any hydraulic line.\n"
    "\f"
    "8.1 Oil specification\nUse ISO VG 68 anti-wear oil HO-68 only.\n"
)


def upload(store, actor, raw=MANUAL_TXT.encode(), **kw):
    args = dict(filename="bp250.txt", raw=raw, title="Bharat Presses BP-250 O&M Manual", doc_type="manual",
                make="Bharat Presses", model="BP-250", revision="R3")
    args.update(kw)
    return documents.ingest_document(store, actor("usr_priya"), **args)


def test_upload_manual_supersedes_samples(store, tenant, actor):
    pr250 = knowledge.get_asset_by_code(tenant, "PR-250")
    before = knowledge.search_documents(tenant, "pressure drop seal", pr250)
    assert before["found"] and before["only_samples"]

    lib = upload(store, actor)
    assert lib["status"] == "ready" and lib["pages"] == 3 and lib["sections"] >= 3
    assert "SK-250" in lib["part_numbers"] and "HO-68" in lib["part_numbers"]
    assert lib["safety_sections"] >= 1

    after = knowledge.search_documents(tenant, "pressure drop seal", pr250)
    assert after["found"] and not after["only_samples"]
    assert all(r["provenance"] == "oem_upload" for r in after["results"] if r["doc_type"] == "manual")
    top = after["results"][0]
    assert "7.2 Loss of pressure" in top["citation"] and "p. 2" in top["citation"] and "rev. R3" in top["citation"]
    # table-of-contents line is not taken as a section heading
    assert not any("...." in r["section"] for r in after["results"])
    # SOP samples still apply (no plant SOP uploaded)
    assert any(r["doc_type"] == "sop" for r in knowledge.search_documents(tenant, "LOTO lockout accumulator", pr250)["results"])

    # a machine whose OEM manual is not uploaded still gets (clearly labelled) samples
    cv03 = knowledge.get_asset_by_code(tenant, "CV-03")
    assert knowledge.search_documents(tenant, "belt slip", cv03)["only_samples"]

    cov = documents.library(tenant)["coverage"]
    assert "PR-250" in cov["covered_codes"] and "CV-03" in cov["missing_codes"]

    # withdrawn manual is never retrieved again; samples come back
    documents.withdraw_document(store, actor("usr_priya"), lib["id"], "superseded by R4")
    assert knowledge.search_documents(tenant, "pressure drop seal", pr250)["only_samples"]


def test_model_tag_does_not_leak_to_other_presses(store, tenant, actor):
    upload(store, actor)
    pr160 = knowledge.get_asset_by_code(tenant, "PR-160")  # BP-160: different model
    res = knowledge.search_documents(tenant, "pressure seal", pr160)
    assert all(r["provenance"] != "oem_upload" for r in res["results"])


def test_pdf_ingestion_and_rejections(store, tenant, actor):
    pdf = make_pdf([["Elecon BC-30 Conveyor Manual"], ["4.1 Belt slip", "Belt slip is caused by low tension or a worn belt BLT-C30."],
                    ["4.2 CAUTION isolate the drive", "Isolate and lock the drive before touching the belt."]])
    lib = documents.ingest_document(store, actor("usr_priya"), filename="bc30.pdf", raw=pdf, title="Elecon BC-30 Manual",
                                    asset_codes=["CV-03"])
    assert lib["pages"] == 3 and "BLT-C30" in lib["part_numbers"] and lib["safety_sections"] >= 1
    res = knowledge.search_documents(tenant, "belt slip", knowledge.get_asset_by_code(tenant, "CV-03"))
    assert res["results"][0]["provenance"] == "oem_upload" and "p. 2" in res["results"][0]["citation"]

    with pytest.raises(Conflict):
        documents.ingest_document(store, actor("usr_priya"), filename="bc30.pdf", raw=pdf, title="again", asset_codes=["CV-03"])
    with pytest.raises(ValidationFailed, match="scanned"):
        documents.ingest_document(store, actor("usr_priya"), filename="scan.pdf", raw=make_pdf([[""], [""]]), title="Scanned manual")
    with pytest.raises(ValidationFailed, match="Unknown asset"):
        upload(store, actor, asset_codes=["XX-999"], raw=b"7.1 Something\nlong enough text for a manual section here.")
    with pytest.raises(Forbidden):
        documents.ingest_document(store, actor("usr_ravi"), filename="x.txt", raw=MANUAL_TXT.encode(), title="Technician upload")


def test_agent_tool_cites_and_flags_samples(store, actor):
    s = AgentSession(store=store, actor=actor("usr_ravi"), mode="offline")
    s.start()
    tb = Toolbox(s)
    tb.report_breakdown("PR-250", "pressure drop")
    r = tb.search_manuals("pressure drop seal")
    assert r["only_samples"] and "DEMO SAMPLE" in r["message"] and all(x["sample"] for x in r["results"])
    upload(store, actor)
    r = tb.search_manuals("pressure drop seal")
    assert not r["only_samples"] and "BP-250 O&M Manual (rev. R3), 7.2" in r["results"][0]["source"]


def test_upload_api_permissions(client, login):
    files = {"file": ("bp250.txt", MANUAL_TXT.encode(), "text/plain")}
    data = {"title": "BP-250 manual", "doc_type": "manual", "model": "BP-250", "make": "Bharat Presses"}
    assert client.post("/api/documents/upload", files=files, data=data, headers=login("ravi@demo.linesaathi.in")).status_code == 403
    r = client.post("/api/documents/upload", files=files, data=data, headers=login("admin@demo.linesaathi.in"))
    assert r.status_code == 201, r.text
    lib = client.get("/api/documents/library", headers=login("ravi@demo.linesaathi.in")).json()
    assert lib["documents"][0]["status"] == "ready" and lib["sample_sections"] > 0


# ------------------------------------------------------------------ baseline
REGISTER = """Date,Machine,Line,Reported at,Part secured at,Approval needed,Approval requested at,Approved at,Approved by,Approval channel,Restarted at,Fixed by,Cause,Action,Parts,Cost,Recorded in CMMS
14/10/2026,PR-250,Line 3,22:41,23:55,yes,22:50,23:50,Anand,phone,01:05,Ravi Kumar,Seal leak,Replaced seal kit,SK-250 x1,18000,no
02/10/2026,bada press,Line 3,10:00,10:40,no,,,,,12:10,Ravi Kumar,Filter clog,Replaced filter,HF-10,2400,yes
20/09/2026,PR-250,Line 3,14:00,14:20,yes,14:05,14:30,Suresh,written,15:00,Ravi Kumar,,,,,no
05/09/2026,CNC-07,Line 1,09:00,,no,,,,,10:30,Lakshmi Narayanan,Coolant pump,Replaced pump,CP-07,6500,no
06/09/2026,CNC-07,Line 1,09:00,,no,,,,,09:30,Manjunath Gowda,Coolant,Cleaned strainer,,,
32/13/2026,PR-250,Line 3,10:00,,,,,,,11:00,Ravi,,,,,
"""


def test_register_import_and_metrics(store, tenant, actor):
    imp = baseline.import_register(store, actor("usr_priya"), filename="register.csv", text=REGISTER, label="Line 1-3 register, Sep-Oct")
    assert imp["rows"] == 5 and imp["rejected_rows"] == 1 and "date" in imp["errors"][0]
    rows = tenant.list("baseline_breakdowns")
    night = next(r for r in rows if r["date"] == "2026-10-14")
    assert night["downtime_minutes"] == 144  # 22:41 -> 01:05 next day (the PDF's "2 h 24 min")
    assert night["asset_code"] == "PR-250"
    assert next(r for r in rows if r["date"] == "2026-10-02")["asset_code"] == "PR-250"  # alias "bada press"

    rep = baseline.baseline_report(tenant)
    b = rep["before"]
    assert b["breakdowns"] == 5
    assert b["approval_wait_minutes"]["n"] == 2 and b["approval_wait_over_1h"] == {"numerator": 1, "denominator": 2, "pct": 50}
    assert b["approvals_without_record"]["numerator"] == 1  # the phone approval
    assert b["record_completeness"]["numerator"] == 3
    assert b["recorded_in_system"] == {"numerator": 1, "denominator": 4, "pct": 25}
    assert b["coordination_minutes"]["n"] == 3
    # PR-250 (high criticality): 3 repairs, all by Ravi -> single-person dependent. CNC-07: two different people -> not.
    kc = b["knowledge_concentration"]
    assert kc["numerator"] == 1 and kc["denominator"] == 2 and kc["asset_ids"] == ["ast_pr250"]
    assert any("DEMO" in w for w in rep["warnings"]) and rep["source"]["imports"][0]["rows"] == 5

    with pytest.raises(Conflict):
        baseline.import_register(store, actor("usr_priya"), filename="register.csv", text=REGISTER)


def test_register_validation_and_no_invented_numbers(store, tenant, actor):
    with pytest.raises(ValidationFailed, match="missing required column"):
        baseline.import_register(store, actor("usr_priya"), filename="r.csv", text="date,machine\n01/10/2026,PR-250\n")
    rep = baseline.baseline_report(tenant)
    assert rep["before"] is None  # nothing imported -> not measured, never a default
    assert any("No breakdown register" in w for w in rep["warnings"])


def test_baseline_api(client, login):
    assert client.get("/api/analytics/baseline", headers=login("ravi@demo.linesaathi.in")).status_code == 403
    r = client.post("/api/baseline/import", files={"file": ("reg.csv", REGISTER.encode(), "text/csv")},
                    headers=login("admin@demo.linesaathi.in"))
    assert r.status_code == 201, r.text
    rep = client.get("/api/analytics/baseline", headers=login("anand@demo.linesaathi.in")).json()
    assert rep["before"]["breakdowns"] == 5 and rep["with_linesaathi"]["approvals_without_record"]["numerator"] == 0
