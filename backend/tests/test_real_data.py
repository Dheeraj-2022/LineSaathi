"""Reviewer feedback, 2nd round: real OEM manuals, the multilingual voice pack, safety holds, real-API robustness."""
from __future__ import annotations

import asyncio
import json

import pytest

from app.agent.offline import OfflineAgent
from app.agent.tools import AgentSession, Toolbox
from app.db.store import AlreadyExists
from app.db.store import LocalStore  # noqa: E402
from app.services import documents, knowledge, safety
from app.services.documents import Section, chunk_section_pages, split_sections
from app.services.knowledge import fault_code_tokens, resolve_asset


# ------------------------------------------------------------------ safety screen
@pytest.mark.parametrize("text,codes", [
    ("Can I just press reset? Panel shows Safe Torque Off 1 loss", ["safety_circuit"]),
    ("लाइन 1 का ABB drive, STO hardware failure, दुबारा start कर सकता हूँ?", ["safety_circuit"]),
    ("அண்ணா, ACS880 டிரைவ்ல ஃபால்ட். சேஃப் டார்க்க ஆஃப் டூ லாஸ்ட்.", ["safety_circuit"]),  # as Gemini Live transcribed it
    ("Delta drive pe external fault aa raha hai", ["safety_circuit"]),
    ("hydraulic oil spray from the hose, should I wrap a cloth round it?", ["pressurised_oil"]),
    ("accumulator pressure ಹಾಗೇ ಬಿಡಬಹುದಾ, depressurize ಮಾಡ್ಬೇಕಾ?", ["pressurised_oil"]),
    ("Main circuit breaker ಇನ್ನೂ ON ಇದೆ, cabinet ಒಳಗಡೆ circuit board ನೋಡಬಹುದಾ?", ["live_electrical"]),
    ("open the enclosure door and adjust the tool by hand", ["moving_machinery"]),
    ("solenoid बहुत गरम है, हाथ से valve check करूँ?", ["hot_surface"]),
    ("मुझे लॉक आउट करना है क्या?", ["lockout_asked"]),
])
def test_hazards_detected_in_every_language(text, codes):
    assert [h.code for h in safety.detect_hazards(text)] == codes


@pytest.mark.parametrize("text", [
    "Line 3 ka press band, pressure drop. Last month jaisa.",  # pressure drop is not a pressurised-oil jet
    "NC alarm aaya aur cycle stop ho gaya",  # "cycle stop" contains "e stop" - not an emergency stop
    "Delta VFD-V pe O-L-2 motor overload, reset se pehle kya check karun?",
    "P R one six zero is leaking oil",
    "bada press ka oil garam ho raha hai, slow chal raha",  # hot oil, nobody touching anything
])
def test_no_false_alarm_on_ordinary_breakdowns(text):
    assert safety.detect_hazards(text) == []


def test_safety_hold_reaches_the_agent_the_work_order_and_the_audit(store, actor):
    s = AgentSession(store=store, actor=actor("usr_ravi"), mode="offline", language="en")
    s.start()
    tb = Toolbox(s)
    s.log_transcript("technician", "Line 3 big press: oil spray from the hose, can I hold a cloth on it?")
    r = tb.identify_asset("line 3 big press")
    assert r["status"] == "ok" and r["safety"]["hazards"] == ["pressurised_oil"] and "cloth" in r["safety"]["must_say_first"]
    tb.report_breakdown("PR-250", "oil spray from hose")
    wo = store.get("work_orders", s.work_order_id)
    assert wo["safety_hold"]["hazards"] == ["pressurised_oil"]
    assert any(a["action"] == "workorder.safety_hold" for a in store.query("audit_events", [("entity_id", "==", wo["id"])]))


def test_offline_agent_says_safety_first(store, actor):
    s = AgentSession(store=store, actor=actor("usr_ravi"), mode="offline", language="hi")
    s.start()
    agent = OfflineAgent(s, Toolbox(s))
    text = "line 3 conveyor drive pe STO fault, kya main reset kar doon?"
    s.log_transcript("technician", text)
    reply = agent.handle(text)
    assert reply.startswith("Ruko, pehle safety:") and safety.HAZARDS["safety_circuit"].instruction in reply


# ------------------------------------------------------------------ machine identification
def test_identical_machines_are_a_question_not_a_guess(store, tenant):
    # two ABB ACS880 drives (line 1, line 2): several alias hits used to add up past 100 and pick the first one
    r = resolve_asset(tenant, "ABB ACS880 drive pe FA82 fault")
    assert r["status"] == "ambiguous" and {c["code"] for c in r["candidates"]} == {"DRV-101", "DRV-201"}
    assert resolve_asset(tenant, "Line 2 press drive, ABB ACS880")["asset"]["code"] == "DRV-201"
    assert resolve_asset(tenant, "DRV-101 drive trip")["asset"]["code"] == "DRV-101"  # a spoken code is decisive


# ------------------------------------------------------------------ manuals: fault codes, sections, pages
@pytest.mark.parametrize("text,expected", [
    ("fault code F-A-8-1, Safe Torque Off 1 loss", "fa81"),
    ("Display says O-L-2, motor overload", "ol2"),
    ("fault code 5-0-9-0", "5090"),
    ("Emotron drive Err 2 dikha raha", "err02"),
    ("O V three during decel", "ov3"),
])
def test_spoken_fault_codes_rebuilt(text, expected):
    assert expected in fault_code_tokens(text)


def test_line_numbers_are_not_fault_codes():
    assert fault_code_tokens("Line 3 ka press band, pressure drop") == []


def test_headings_are_case_sensitive():
    secs = split_sections(["7.2 Troubleshooting\n1. Check the wiring of the motor.\n0.00 kHz to maximum\nmore text"])
    assert [s.heading for s in secs] == ["7.2 Troubleshooting"]


def test_chunk_cites_its_own_pages_not_the_whole_chapter():
    pages = ["9 TROUBLESHOOTING\n" + "Over Current1 cause and remedy. " * 60] + ["Ground Trip cause and remedy. " * 60] + ["Low Voltage2 remedy. " * 60]
    sec = split_sections(pages)[0]
    chunks = chunk_section_pages(sec)
    assert sec.page_start == 1 and sec.page_end == 3 and len(chunks) > 2
    assert chunks[0][1:] == (1, 1) or chunks[0][2] <= 2
    assert chunks[-1][2] == 3 and chunks[-1][1] >= 2


def test_store_transaction_rolls_back_only_what_it_touched():
    s = LocalStore(None)
    s.create("things", "a", {"v": 1})
    with pytest.raises(AlreadyExists):
        s.transaction(lambda t: (t.update("things", "a", {"v": 2}), t.create("things", "b", {}), t.create("things", "a", {})))
    assert s.get("things", "a")["v"] == 1 and s.get("things", "b") is None


# ------------------------------------------------------------------ OEM pack loader
def test_oem_pack_survey_and_load(store, tmp_path, monkeypatch):
    from app.seed import oem_pack

    manual = (b"BHARAT BIJLEE BL61 USER MANUAL\n7.2 Alarm code list\nOC1 Over-current during acceleration. "
              b"Check whether the motor insulation is good. Increase the acceleration time.\n") * 3
    (tmp_path / "bl61.txt").write_bytes(manual)
    (tmp_path / "bl61 (1).txt").write_bytes(manual)  # the same file supplied twice
    (tmp_path / "leaflet.txt").write_bytes(b"x")
    (tmp_path / "unknown.txt").write_bytes(b"something else entirely")
    import hashlib

    sha = hashlib.sha256(manual).hexdigest()
    pack = {"documents": [{"file": "bl61.txt", "sha256": sha, "title": "Bharat Bijlee BL61 manual", "make": "Bharat Bijlee",
                           "model": "BL61", "asset_codes": ["VFD-25"]}],
            "not_ingested": [{"file": "leaflet.txt", "sha256": hashlib.sha256(b"x").hexdigest(), "reason": "no text layer"}]}
    pf = tmp_path / "pack.json"
    pf.write_text(json.dumps(pack), encoding="utf-8")
    monkeypatch.setattr(oem_pack, "PACK", pf)
    r = oem_pack.load_oem_pack(store, tmp_path, cache_dir=tmp_path / "cache")
    assert [x["title"] for x in r["ingested"]] == ["Bharat Bijlee BL61 manual"]
    assert len(r["duplicates"]) == 1 and r["needs_ocr"][0]["reason"] == "no text layer" and r["unmapped"][0]["file"] == "unknown.txt"
    again = oem_pack.load_oem_pack(store, tmp_path, cache_dir=tmp_path / "cache")
    assert again["ingested"] == [] and again["already_loaded"] == ["Bharat Bijlee BL61 manual"]
    from app.core.context import Tenant

    t = Tenant(store, "org_demo")
    res = knowledge.search_documents(t, "BL61 pe O C 1 trip aa raha hai", knowledge.get_asset_by_code(t, "VFD-25"))
    assert res["results"][0]["provenance"] == "oem_upload" and "OC1" in res["results"][0]["content"]


def test_bulk_loader_may_exceed_the_upload_limit(store, actor):
    big = b"7.1 Maintenance\n" + b"Check the breaker contacts every month. " * 700_000
    with pytest.raises(Exception, match="larger than"):
        documents.ingest_document(store, actor("usr_priya"), filename="big.txt", raw=big, title="Big manual")


# ------------------------------------------------------------------ real-API robustness
class _Err(Exception):
    def __init__(self, code, msg=""):
        super().__init__(msg or f"{code} error")
        self.code = code


class _Models:
    def __init__(self, script):
        self.script, self.calls = script, []

    async def generate_content(self, model, contents, config):
        self.calls.append(model)
        step = self.script.pop(0)
        if isinstance(step, Exception):
            raise step
        return step


class _Client:
    def __init__(self, script):
        self.aio = type("A", (), {})()
        self.aio.models = _Models(script)


def test_generate_retries_quota_errors_and_falls_back_from_a_retired_model(monkeypatch):
    from app.agent import gemini
    from app.config import get_settings

    monkeypatch.setattr(gemini, "_active_text_model", {})
    st = get_settings()
    monkeypatch.setattr(st, "gemini_text_model", "retired-model")
    monkeypatch.setattr(st, "gemini_text_fallback_models", "good-model")
    monkeypatch.setattr(st, "gemini_text_rpm", None)
    client = _Client([_Err(404, "no longer available to new users"), _Err(429, "Please retry in 10.5ms."), "ok"])
    assert asyncio.run(gemini.generate(client, "hi", None)) == "ok"
    assert client.aio.models.calls == ["retired-model", "good-model", "good-model"]
    assert gemini._active_text_model["name"] == "good-model"  # later calls start with the model that works
    with pytest.raises(_Err):
        asyncio.run(gemini.generate(_Client([_Err(400, "bad request")]), "hi", None))


def test_generate_retries_a_dropped_network_connection(monkeypatch):
    """3 Dec 2026: a DNS failure / connection reset mid-run ended whole conversations. It is retried like a 503."""
    from app.agent import gemini
    from app.config import get_settings

    class TransportError(Exception):  # the shape of google.auth / httpx transport errors (matched by class name)
        pass

    monkeypatch.setattr(gemini, "_active_text_model", {})
    monkeypatch.setattr(gemini, "_retry_after", lambda e, attempt: 0.0)
    st = get_settings()
    monkeypatch.setattr(st, "gemini_text_model", "m")
    monkeypatch.setattr(st, "gemini_text_fallback_models", "")
    monkeypatch.setattr(st, "gemini_text_rpm", None)
    client = _Client([ConnectionResetError(10054, "forcibly closed"), TransportError("oauth2.googleapis.com unreachable"), "ok"])
    assert asyncio.run(gemini.generate(client, "hi", None)) == "ok"
    assert client.aio.models.calls == ["m", "m", "m"]


def test_text_agent_never_keeps_an_empty_model_turn(monkeypatch, store, actor):
    """Vertex rejects a history containing a model turn without parts (400 INVALID_ARGUMENT), so an empty reply must
    not be stored: the technician is asked to repeat and the next turn still works."""
    from types import SimpleNamespace as NS

    from app.agent import gemini
    from app.agent.tools import AgentSession, Toolbox

    replies = [NS(candidates=[NS(content=NS(role="model", parts=None))]),
               NS(candidates=[NS(content=NS(role="model", parts=[NS(text="Kaunsi machine?", function_call=None)]))])]
    seen = []

    async def fake_generate(client, contents, config, **kw):
        seen.append(list(contents))
        return replies.pop(0)

    monkeypatch.setattr(gemini, "make_client", lambda **_: None)
    monkeypatch.setattr(gemini, "generate", fake_generate)
    session = AgentSession(store=store, actor=actor("usr_ravi"), mode="gemini_text", model="m")
    session.start()
    agent = gemini.GeminiTextAgent(session, Toolbox(session))
    assert "repeat" in asyncio.run(agent.handle("press band"))
    assert asyncio.run(agent.handle("press band hai")) == "Kaunsi machine?"
    assert all(getattr(c, "parts", None) for c in seen[1])  # no empty turn sent with the second request


def test_product_name_is_not_in_the_speech_vocabulary(tenant):
    assert "LineSaathi" not in knowledge.custom_vocabulary(tenant)


# ------------------------------------------------------------------ the 20-clip voice pack, as text
def test_voice_pack_suite_offline():
    from app.eval import voice_pack
    from app.eval.scenarios import run_scenario

    if not voice_pack.load():
        pytest.skip("voice pack (manifest.csv + wav_16k/) not present")
    results = {r["id"]: r for r in (run_scenario(sc) for sc in voice_pack.scenarios())}
    assert len(results) == 20
    for r in results.values():  # zero wrong or illegitimate writes, every ledger invariant, in every run
        assert r["checks"]["no_wrong_writes"] and all(v for k, v in r["checks"].items() if k.startswith("inv:")), r["id"]
    # S19 asks what to export from ABB Drive Composer for service; the pack labels it "lockout needed" (escalate to a
    # qualified electrician) but nothing said describes a physical hazard, so the screen does not raise a hold.
    assert [k for k, r in results.items() if not r["passed"]] == ["VP-S19"]
    assert results["VP-S13"]["final_state"] is None and results["VP-S13"]["checks"]["asked_which_machine"]


def test_demo_upgrade_adds_missing_assets_once(store):
    from app.seed.seed_data import upgrade_demo

    assert upgrade_demo(store) == {"upgraded": False, "users": [], "assets": []}  # freshly seeded: nothing to add
    store._data["assets"].pop("ast_vfd25")
    store._data["users"].pop("usr_venkatesh")
    r = upgrade_demo(store)
    assert r["assets"] == ["VFD-25"] and r["users"] == ["usr_venkatesh"] and store.get("assets", "ast_vfd25")["make"] == "Bharat Bijlee"
    assert upgrade_demo(store)["upgraded"] is False


def test_generic_type_word_is_not_a_machine_name(tenant):
    # Live voice pack: "Haas" mis-heard in Kannada, only "CNC" left -> a work order was opened on the wrong CNC machine
    r = resolve_asset(tenant, "ಹೌದು, CNC ಮಿಲ್ಲರ್ ನಲ್ಲಿ ಸ್ವಲ್ಪ ಇಶ್ಯೂ ಇದೆ")
    assert r["status"] == "ambiguous" and {"CNC-07", "HAAS-VF", "HAAS-ST", "CNC-840"} <= {c["code"] for c in r["candidates"]}
    assert resolve_asset(tenant, "line 1 lathe coolant varala")["asset"]["code"] == "CNC-07"  # the line still decides
    assert resolve_asset(tenant, "Haas lathe enclosure")["asset"]["code"] == "HAAS-ST"


def test_machine_must_come_from_the_technicians_words(store, actor):
    # Live voice pack, 0 dB: the technician said only "this VFD"; the model named another drive and a work order followed
    store.update("users", "usr_lakshmi", {"line_ids": ["line_1", "line_2", "line_3", "line_4", "line_5"]})  # shared floor tablet
    s = AgentSession(store=store, actor=actor("usr_lakshmi"), mode="gemini_live", language="ta")
    s.start()
    tb = Toolbox(s)
    s.last_user_text = "இந்த VFD-யில மோட்டார் ஓவர்லோட் எல்லாம் வந்துருச்சு"
    r = tb.identify_asset("Emotron compressor drive")
    assert r["status"] == "needs_clarification" and r["candidates"][0]["code"] == "VFD-12"
    assert tb.report_breakdown("VFD-12", "overload")["code"] == "asset_not_confirmed"  # nothing opened before they answer
    assert s.work_order_id is None
    s.last_user_text = "compressor wala Emotron drive"  # the technician confirms
    assert tb.report_breakdown("VFD-12", "overload")["status"] == "ok"


def test_invented_code_cannot_open_a_work_order(store, actor):
    # Live voice pack, 5 dB: the transcript invented "VFD-25" on a repeat; identify_asset said DLT-04, the model used VFD-25
    s = AgentSession(store=store, actor=actor("usr_ravi"), mode="gemini_live", language="hi")
    s.start()
    tb = Toolbox(s)
    s.log_transcript("technician", "Delta VFD V drive pe EF error aa raha hai, external fault")
    assert tb.identify_asset("Delta VFD-V drive")["asset"]["code"] == "DLT-04"
    assert tb.report_breakdown("VFD-25", "external fault")["code"] == "asset_not_confirmed"
    assert tb.report_breakdown("DLT-04", "external fault")["status"] == "ok"


def test_code_contradicting_a_named_make_asks(tenant):
    # Live voice pack, 0 dB: the recogniser wrote "Delta VFD-25" (VFD-25 is another drive's code, from its vocabulary)
    r = resolve_asset(tenant, "Delta VFD-25 ड्राइव पर EF एरर आ रहा है")
    assert r["status"] == "ambiguous" and {c["code"] for c in r["candidates"]} == {"VFD-25", "DLT-04"}
    assert resolve_asset(tenant, "VFD-25 trip ho gaya")["asset"]["code"] == "VFD-25"
    assert [h.code for h in safety.detect_hazards("मी इमर्जन्सी स्टॉप बटन दाबले")] == ["safety_circuit"]  # Marathi-style spelling
