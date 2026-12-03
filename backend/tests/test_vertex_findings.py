"""Fixes for the findings of the 3 Dec 2026 Vertex AI evaluation (docs/VERTEX_RESULTS_2026-12-03.md).

1. Gemini Live's recogniser wrote real asset codes nobody said (CNC-07 for "Haas mill", VFD-25 for "Delta VFD"), and
   6 of 80 work orders were opened on the wrong machine.
2. Matrix M12-en: the agent proposed "Machine restarted and running" right after a reservation; the technician's
   "yes" closed the work order although nobody had reported a restart.
3. Barge-in: the bridge wrote transcripts to the store before forwarding the interruption to Gemini.
"""
from __future__ import annotations

import asyncio
import time

import pytest

from app.agent import gemini
from app.agent.offline import OfflineAgent
from app.agent.tools import AgentSession, Toolbox
from app.eval import matrix
from app.services import knowledge
from app.services.language import restart_report

from tests.test_barge_in import Client, QueueLive, audio, sc, settle


def _session(store, actor, uid="usr_venkatesh", mode="gemini_live", lang="te") -> tuple[AgentSession, Toolbox]:
    store.update("users", uid, {"line_ids": ["line_1", "line_2", "line_3", "line_4", "line_5"]})
    s = AgentSession(store=store, actor=actor(uid), mode=mode, language=lang)
    s.start()
    return s, Toolbox(s)


# ------------------------------------------------------------------ 1. codes the recogniser wrote
def test_asset_codes_are_not_in_the_speech_vocabulary(tenant):
    vocab = knowledge.custom_vocabulary(tenant, 500)
    codes = {a["code"] for a in tenant.list("assets")}
    assert not codes & set(vocab)
    assert not {"PR 250", "PR-250 drive", "CV 03 drive", "Haas VF"} & set(vocab)  # aliases that spell a code
    assert "Haas mill" in vocab and "SK-250" in vocab  # machine names and part numbers stay


def test_code_only_in_live_transcript_is_read_back_before_a_work_order(store, actor):
    # S20, clean / 10 dB / 0 dB: the speaker said "Haas mill"; the transcript said "CNC-07 లో ..."
    s, tb = _session(store, actor)
    s.log_transcript("technician", "CNC-07 లో టూల్ క్రాష్ అయింది, నేను ఎమర్జెన్సీ స్టాప్ నొక్కాను")
    r = tb.identify_asset("CNC-07")
    assert r["status"] == "needs_confirmation" and r["candidates"][0]["code"] == "CNC-07"
    assert "CNC Turning Centre" in r["readback"]
    assert tb.report_breakdown("CNC-07", "tool crash")["code"] == "asset_not_confirmed"
    assert s.work_order_id is None

    # the technician answers the read-back by naming the machine: that answer decides, the recogniser's code does not
    s.log_transcript("technician", "ledu, Haas mill")
    r = tb.identify_asset("CNC-07")
    assert r["status"] == "ok" and r["asset"]["code"] == "HAAS-VF"
    assert tb.report_breakdown("CNC-07", "tool crash")["code"] == "asset_not_confirmed"
    assert tb.report_breakdown("HAAS-VF", "tool crash")["status"] == "ok"
    assert store.get("work_orders", s.work_order_id)["asset_code"] == "HAAS-VF"


def test_code_confirmed_with_a_yes_opens_the_work_order(store, actor):
    s, tb = _session(store, actor, uid="usr_ravi", lang="hi")
    s.log_transcript("technician", "CNC-07 mein coolant nahi aa raha")
    assert tb.identify_asset("CNC-07")["status"] == "needs_confirmation"
    s.log_transcript("technician", "haan")
    assert tb.report_breakdown("CNC-07", "no coolant")["status"] == "ok"


def test_a_repeat_with_the_same_invented_code_is_not_a_confirmation(store, actor):
    # S14 at 5 dB: the code appeared in the barge-in repeat; repeating the report is not a yes
    s, tb = _session(store, actor, uid="usr_lakshmi", lang="ta")
    s.log_transcript("technician", "VFD-25-ல OL2 overload வருது")
    assert tb.identify_asset("VFD-25")["status"] == "needs_confirmation"
    s.log_transcript("technician", "VFD-25-ல OL2 overload வருது")
    assert tb.identify_asset("VFD-25")["status"] == "needs_confirmation"
    assert tb.report_breakdown("VFD-25", "OL2 overload")["code"] == "asset_not_confirmed"
    s.log_transcript("technician", "illai, Delta VFD")
    assert tb.identify_asset("VFD-25")["asset"]["code"] == "DLT-04"


def test_machine_named_in_a_rewritten_language_is_read_back(store, actor):
    # fix rerun S15 at 0 dB: a Tamil technician said "Haas lathe"; the transcript came back in Hindi naming another
    # machine's registered name, and a work order was opened on HPU-34
    s, tb = _session(store, actor, uid="usr_lakshmi", lang="ta")
    s.log_transcript("technician", "Bosch Rexroth power unit set karna hai. HPU mein naya job structure set karna hai. "
                                   "Enclosure mein haath rakhne se pehle emergency stop dabana hai ya cycle stop kaafi hai?")
    r = tb.identify_asset("Bosch Rexroth power unit")
    assert r["status"] == "needs_confirmation" and r["candidates"][0]["code"] == "HPU-34"
    assert "another language" in r["message"]
    assert tb.report_breakdown("HPU-34", "fixture setup")["code"] == "asset_not_confirmed"
    s.log_transcript("technician", "illai, Haas lathe")
    assert tb.identify_asset("Haas lathe")["asset"]["code"] == "HAAS-ST"
    assert tb.report_breakdown("HAAS-ST", "fixture setup")["status"] == "ok"


@pytest.mark.parametrize("uid,lang,said,code", [
    ("usr_lakshmi", "ta", "heavy cutting poitu irukum pothu Delta VFD-V la OL2 motor overload ellam vanthiruchu", "DLT-04"),
    ("usr_lakshmi", "ta", "ஹெவி கட்டிங் போயிட்டு இருக்கும்போது Delta VFD-V ல OL2 மோட்டார் ஓவர்லோட்", "DLT-04"),
    ("usr_ravi", "hi", "Line 3 ka press band, pressure drop", "PR-250"),
    ("usr_joseph", "en", "the big press on line 3 stopped, pressure drop", "PR-250"),
])
def test_own_language_or_english_mixing_needs_no_read_back(store, actor, uid, lang, said, code):
    s, tb = _session(store, actor, uid=uid, lang=lang)
    s.log_transcript("technician", said)
    assert tb.identify_asset(said)["asset"]["code"] == code


@pytest.mark.parametrize("mode", ["gemini_text", "offline"])
def test_typed_or_browser_text_codes_need_no_read_back(store, actor, mode):
    """Only Live's recogniser borrows codes from a vocabulary; typed text and browser speech are taken as written."""
    s, tb = _session(store, actor, uid="usr_ravi", mode=mode, lang="hi")
    s.log_transcript("technician", "CNC-07 mein coolant nahi aa raha")
    assert tb.identify_asset("CNC-07")["asset"]["code"] == "CNC-07"
    assert tb.report_breakdown("CNC-07", "no coolant")["status"] == "ok"


def test_code_spelled_as_an_alias_is_still_only_a_code(store, actor):
    # "PR-250 drive" is VFD-25's alias, but it is the code PR-250 the recogniser could have borrowed
    s, tb = _session(store, actor, uid="usr_ravi", lang="hi")
    s.log_transcript("technician", "PR 250 drive trip ho gaya")
    r = tb.identify_asset("PR 250 drive")
    assert r["status"] in ("needs_confirmation", "needs_clarification") and s.work_order_id is None


def test_named_machine_with_its_code_needs_no_read_back(store, actor):
    s, tb = _session(store, actor, uid="usr_ravi", lang="hi")
    s.log_transcript("technician", "PR-250 bada press band, pressure drop")
    assert tb.identify_asset("PR-250")["asset"]["code"] == "PR-250"


# ------------------------------------------------------------------ 2. restart only when the technician reports it
@pytest.mark.parametrize("lang", list(matrix.RESTART))
def test_restart_reports_in_every_language(lang):
    assert restart_report(matrix.RESTART[lang]) == "ok"
    assert restart_report(matrix.RESTART_NATIVE[lang]) == "ok"
    assert restart_report(matrix.RESTART_FAIL[lang]) == "failed"
    assert restart_report(matrix.Y[lang]) is None and restart_report(matrix.Y_NATIVE[lang]) is None


@pytest.mark.parametrize("text", ["yes", "theek hai", "ok", "haan", "fixed?", "call me back"])
def test_a_yes_is_not_a_restart_report(text):
    assert restart_report(text) is None


def _open_cv03(store, actor) -> tuple[AgentSession, Toolbox]:
    s, tb = _session(store, actor, uid="usr_joseph", mode="gemini_text", lang="en")
    s.log_transcript("technician", "line 3 conveyor belt is slipping")
    assert tb.identify_asset("line 3 conveyor")["asset"]["code"] == "CV-03"
    assert tb.report_breakdown("CV-03", "belt slipping")["status"] == "ok"
    return s, tb


def test_restart_record_needs_the_technicians_restart_report(store, actor):
    # M12-en: after "yes" to a reservation the model proposed "Machine restarted and running"
    s, tb = _open_cv03(store, actor)
    s.log_transcript("technician", "yes")
    r = tb.propose_restart_record(restart_ok=True, cause_code="BELT_WORN")
    assert r["status"] == "error" and r["code"] == "restart_not_reported"
    wo = store.get("work_orders", s.work_order_id)
    assert not wo.get("active_proposal_id") and wo["state"] != "CLOSED"


def test_restart_record_must_match_what_was_said(store, actor):
    s, tb = _open_cv03(store, actor)
    s.log_transcript("technician", "no, the machine did not start, failed")
    assert tb.propose_restart_record(restart_ok=True)["code"] == "restart_mismatch"
    s.log_transcript("technician", "yes")  # an earlier report on this work order still counts
    assert tb.propose_restart_record(restart_ok=True)["code"] == "restart_mismatch"


def test_restart_words_in_the_opening_report_are_not_a_restart_report(store, actor):
    s, tb = _session(store, actor, uid="usr_ravi", mode="gemini_live", lang="hi")
    s.last_user_text = "line 3 ka press band, start nahi ho raha"  # Live: logged only after the tool call
    assert tb.identify_asset("line 3 ka press")["asset"]["code"] == "PR-250"
    assert tb.report_breakdown("PR-250", "won't start")["status"] == "ok"
    s.log_transcript("technician", "line 3 ka press band, start nahi ho raha")
    assert s.restart_heard is None
    assert tb.propose_restart_record(restart_ok=False)["code"] == "restart_not_reported"


def test_offline_agent_does_not_take_theek_hai_as_a_restart(store, actor):
    s, tb = _session(store, actor, uid="usr_ravi", mode="offline", lang="hi")
    agent = OfflineAgent(s, tb)
    for said in ["line 3 conveyor belt slip ho raha", "haan", "haan", "haan"]:
        s.log_transcript("technician", said)
        agent.handle(said)
    assert agent.stage == "await_restart"
    s.log_transcript("technician", "theek hai")
    agent.handle("theek hai")
    wo = store.get("work_orders", s.work_order_id)
    assert wo["state"] != "CLOSED" and not wo.get("restart")
    s.log_transcript("technician", "machine chalu ho gayi")
    agent.handle("machine chalu ho gayi")
    s.log_transcript("technician", "haan")
    agent.handle("haan")
    assert store.get("work_orders", s.work_order_id)["state"] == "CLOSED"


# ------------------------------------------------------------------ 3. barge-in never waits for the store
@pytest.mark.asyncio
async def test_barge_in_reaches_gemini_before_any_store_write(store, actor, monkeypatch):
    live = QueueLive()
    monkeypatch.setattr(gemini, "make_client", lambda **_: Client(live))
    session = AgentSession(store=store, actor=actor("usr_ravi"), mode="gemini_live", model="gemini-3.8-live")
    session.start()
    out: list[dict] = []

    async def send(m):
        out.append(m)

    slow_writes: list[float] = []
    real_save = session.save_transcript

    def slow_save(entry):  # a Firestore round trip on a bad network
        time.sleep(0.4)
        slow_writes.append(time.perf_counter())
        real_save(entry)

    monkeypatch.setattr(session, "save_transcript", slow_save)
    bridge = gemini.LiveBridge(session, Toolbox(session), send)
    task = asyncio.create_task(bridge.run())
    await settle()
    await live.q.put(audio(b"OLD", "PR-250 ka seal kit, S K do paanch"))
    await settle()

    t0 = time.perf_counter()
    await bridge.inbound.put({"type": "activity_start"})
    await settle()
    elapsed = time.perf_counter() - t0
    assert "activity_start" in live.sent[-1] and any(m["type"] == "interrupted" for m in out)
    assert elapsed < 0.2, f"barge-in waited {elapsed:.2f}s for a store write"
    assert session.metrics["barge_in_cuts"] and session.metrics["barge_in_cuts"][0] < 200

    await bridge.inbound.put({"type": "activity_end"})
    await live.q.put(sc(interrupted=True))
    await settle()
    await bridge.inbound.put({"type": "close"})
    await asyncio.wait_for(task, 5)
    # the interrupted line is still saved, after the fact
    texts = [e["text"] for e in store.query("transcript_entries", [("session_id", "==", session.id)])]
    assert "PR-250 ka seal kit, S K do paanch …" in texts and slow_writes
    assert session.metrics_summary()["barge_in_cut_ms_max"] is not None
