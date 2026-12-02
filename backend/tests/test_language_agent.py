"""Multilingual understanding, asset identification, part capture and agent tool governance."""
from __future__ import annotations

import pytest

from app.agent.offline import OfflineAgent, extract_symptoms
from app.agent.tools import AgentSession, Toolbox
from app.services import knowledge
from app.services.language import detect_language, is_no, is_yes, readback_code


@pytest.mark.parametrize("text,code", [
    ("Line 3 ka press band, pressure drop. Last month jaisa.", "PR-250"),
    ("bada press band ho gaya", "PR-250"),
    ("लाइन 3 का प्रेस बंद हो गया, प्रेशर ड्रॉप", "PR-250"),            # Hindi, Devanagari
    ("ಲೈನ್ 3 ಪ್ರೆಸ್ ನಿಂತಿದೆ, ಪ್ರೆಶರ್ ಡ್ರಾಪ್ ಆಗಿದೆ", "PR-250"),        # Kannada
    ("லைன் 3 பிரஸ் நின்னுடுச்சு, பிரஷர் டிராப்", "PR-250"),           # Tamil
    ("periya press ninnuduchu", "PR-250"),                           # Tamil, romanised
    ("dodda press nintide", "PR-250"),                               # Kannada, romanised
    ("లైన్ 3 ప్రెస్ ఆగిపోయింది, ప్రెషర్ డ్రాప్", "PR-250"),           # Telugu
    ("pedda press aagipoyindi", "PR-250"),                           # Telugu, romanised
    ("పెద్ద ప్రెస్ ఆగింది", "PR-250"),                                  # Telugu alias, native script
    ("చిన్న ప్రెస్ లో ఆయిల్ లీక్", "PR-160"),
    ("The 250 ton press on line three stopped", "PR-250"),           # English
    ("P R two five zero pressure drop", "PR-250"),                   # spelled code
    ("chhota press leak kar raha hai", "PR-160"),
    ("line 1 ka lathe coolant nahi aa raha", "CNC-07"),
    ("compressor band hai", "AC-12"),
    ("line 3 conveyor belt slip ho raha hai", "CV-03"),
    ("welding robot spatter", "WR-05"),
])
def test_asset_identification(tenant, text, code):
    r = knowledge.resolve_asset(tenant, text)
    assert r["status"] == "identified", r
    assert r["asset"]["code"] == code


@pytest.mark.parametrize("text", ["press band ho gaya", "the press stopped"])
def test_ambiguous_asset_asks(tenant, text):
    r = knowledge.resolve_asset(tenant, text)
    assert r["status"] == "ambiguous"
    assert {c["code"] for c in r["candidates"]} >= {"PR-250", "PR-160", "PP-100"}


def test_unknown_machine(tenant):
    assert knowledge.resolve_asset(tenant, "boiler phat gaya")["status"] == "not_found"
    assert knowledge.resolve_asset(tenant, "line 9 ka press")["status"] == "not_found"


@pytest.mark.parametrize("spoken,expected", [
    ("SK-250", ["SK-250"]), ("S K 250 chahiye", ["SK-250"]), ("es kay two five zero", ["SK-250"]),
    ("एस के दो पांच शून्य", ["SK-250"]), ("H F 10 filter", ["HF-10"]), ("bearing 6205", []), ("BRG 6205", ["BRG-6205"]),
    ("ಎಸ್ ಕೆ ಎರಡು ಐದು ಸೊನ್ನೆ", ["SK-250"]), ("எஸ் கே இரண்டு ஐந்து பூஜ்யம்", ["SK-250"]),
    ("ఎస్ కె రెండు ఐదు సున్నా", ["SK-250"]), ("S K rendu aidu sunna", ["SK-250"]),
])
def test_part_number_capture(tenant, spoken, expected):
    assert knowledge.extract_part_numbers(tenant, spoken) == expected


def test_readback_digits():
    assert readback_code("SK-250", "en") == "S, K, two, five, zero"
    assert readback_code("SK-250", "hi") == "S, K, do, paanch, zero"
    assert "ஐந்து" in readback_code("SK-250", "ta")
    assert "ಐದು" in readback_code("SK-250", "kn")
    assert readback_code("SK-250", "te") == "S, K, రెండు, ఐదు, సున్నా"


@pytest.mark.parametrize("text,lang", [("Line 3 ka press band", "hi"), ("press nintide, haudu", "kn"), ("periya press ninnuduchu", "ta"),
                                       ("the press stopped", "en"), ("प्रेस बंद", "hi"), ("ಪ್ರೆಸ್", "kn"), ("பிரஸ்", "ta"),
                                       ("ప్రెస్", "te"), ("pedda press aagipoyindi, pressure drop ayyindi", "te"), ("line ౩", "te")])
def test_language_detection(text, lang):
    assert detect_language(text) == lang


@pytest.mark.parametrize("y", ["haan", "haan ji", "हाँ", "yes", "haudu", "ಹೌದು", "aama", "ஆமா", "theek hai karo", "sari",
                               "avunu", "అవును", "sare", "సరే"])
def test_yes(y):
    assert is_yes(y) and not is_no(y)


@pytest.mark.parametrize("n", ["nahi", "नहीं", "no", "illa", "ಇಲ್ಲ", "illai", "இல்லை", "mat karo", "cancel", "ledu", "లేదు", "kaadu", "వద్దు"])
def test_no(n):
    assert is_no(n) and not is_yes(n)


def test_symptom_extraction():
    assert extract_symptoms("Line 3 ka press band, pressure drop. Last month jaisa.") == \
        "pressure drop, machine stopped (technician: same as last time)"


def test_manual_search_grounded(tenant, store):
    r = knowledge.search_documents(tenant, "pressure drop", store.get("assets", "ast_pr250"))
    assert r["found"] and "SK-250" in r["results"][0]["content"]
    assert knowledge.search_documents(tenant, "quantum flux capacitor", store.get("assets", "ast_pr250"))["found"] is False


def _session(store, actor, user="usr_ravi"):
    s = AgentSession(store=store, actor=actor(user), mode="offline")
    s.start()
    return s, Toolbox(s)


def test_tool_confirmation_requires_technician_yes(store, actor):
    s, tb = _session(store, actor)
    assert tb.call("identify_asset", {"spoken_reference": "line 3 ka press"})["status"] == "ok"
    assert tb.call("report_breakdown", {"asset_code": "PR-250", "symptoms": "pressure drop"})["status"] == "ok"
    r = tb.call("propose_purchase_request", {"part_number": "SK-250", "quantity": 1})
    assert r["status"] == "ok" and r["amount"] == 18000 and r["approver"] == "Anand Kulkarni"
    # the model claims a yes, but the technician actually said "nahi"
    s.log_transcript("technician", "nahi, ruko")
    bad = tb.call("confirm_pending_action", {"technician_words": "haan"})
    assert bad["status"] == "error" and bad["code"] == "not_confirmed"
    assert not store.query("approval_requests", [("work_order_id", "==", s.work_order_id)])
    s.log_transcript("technician", "haan")
    assert tb.call("confirm_pending_action", {"technician_words": "haan"})["result"] == "approval_requested"


def test_tool_rejects_hallucinated_ids(store, actor):
    s, tb = _session(store, actor)
    assert tb.call("report_breakdown", {"asset_code": "PR-999", "symptoms": "x"})["status"] == "error"
    tb.call("report_breakdown", {"asset_code": "PR-250", "symptoms": "pressure drop"})
    assert tb.call("record_diagnosis", {"cause_code": "ALIEN-FAULT", "recommended_action": "x", "part_numbers": []})["status"] == "error"
    assert tb.call("propose_reservation", {"part_number": "SK-251", "quantity": 1})["status"] == "error"
    assert tb.call("check_inventory", {"part_number": "ZZ-1"})["status"] == "error"
    assert tb.call("not_a_tool", {})["code"] == "unknown_tool"
    # every call is recorded
    assert len(store.query("tool_executions", [("session_id", "==", s.id)])) == 6


def test_offline_agent_full_hinglish_conversation(store, actor, gate):
    s, tb = _session(store, actor)
    agent = OfflineAgent(s, tb)

    def say(text):
        s.log_transcript("technician", text)
        reply = agent.handle(text)
        s.log_transcript("agent", reply)
        return reply

    r1 = say("Line 3 ka press band, pressure drop. Last month jaisa.")
    assert "PR-250" in r1 and "WO-1042" in r1 and "history" in r1
    r2 = say("Haan")
    assert "14 Oct" in r2 and "SK-250" in r2 and "Hydraulic seal leak" in r2 and "₹18,000" in r2
    r3 = say("Haan, karo")
    assert "S, K, do, paanch, zero" in r3 and "Sahi hai" in r3
    r4 = say("Haan")
    assert "Anand Kulkarni" in r4 and "₹10,000" in r4
    appr = store.query("approval_requests", [("work_order_id", "==", s.work_order_id)])[0]
    gate.decide_approval(actor("usr_anand"), appr["id"], decision="approve")
    note = agent.on_event({"type": "approval.decided", "work_order_id": s.work_order_id, "decision": "approved",
                           "decided_by": "Anand Kulkarni", "purchase_request_number": "PR-311"})
    assert "PR-311" in note
    r5 = say("Machine chalu ho gayi")
    assert "Hydraulic seal leak" in r5 and "SK-250" in r5
    r6 = say("haan")
    assert "WO-1042 close ho gaya" in r6
    wo = store.get("work_orders", s.work_order_id)
    assert wo["state"] == "CLOSED" and wo["summary"]["parts"] == "SK-250 x1 via PR-311"
    assert len(store.query("transcript_entries", [("session_id", "==", s.id)])) == 12


def test_offline_agent_full_telugu_conversation(store, actor, gate):
    s, tb = _session(store, actor)
    agent = OfflineAgent(s, tb)

    def say(text):
        s.log_transcript("technician", text)
        reply = agent.handle(text)
        s.log_transcript("agent", reply)
        return reply

    r1 = say("లైన్ 3 ప్రెస్ ఆగిపోయింది, ప్రెషర్ డ్రాప్, పోయిన నెల లాగే")
    assert s.language == "te"
    assert "PR-250" in r1 and "WO-1042" in r1 and "వర్క్ ఆర్డర్" in r1
    r2 = say("అవును")
    assert "SK-250" in r2 and "గతసారి" in r2
    r3 = say("అవును")
    assert "S, K, రెండు, ఐదు, సున్నా" in r3 and "నిర్ధారించండి" in r3
    r4 = say("అవును")
    assert "Anand Kulkarni" in r4 and "ఆమోదం" in r4
    appr = store.query("approval_requests", [("work_order_id", "==", s.work_order_id)])[0]
    gate.decide_approval(actor("usr_anand"), appr["id"], decision="approve")
    note = agent.on_event({"type": "approval.decided", "work_order_id": s.work_order_id, "decision": "approved",
                           "decided_by": "Anand Kulkarni", "purchase_request_number": "PR-311"})
    assert "PR-311" in note and "ఆమోదించారు" in note
    r5 = say("machine nadustondi")
    assert "నిర్ధారించండి" in r5
    r6 = say("sare")
    assert "WO-1042 మూసివేయబడింది" in r6
    assert store.get("work_orders", s.work_order_id)["state"] == "CLOSED"


def test_offline_agent_ambiguous_then_choose(store, actor):
    s, tb = _session(store, actor)
    agent = OfflineAgent(s, tb)
    r = agent.handle("press band ho gaya, oil leak")
    assert "PR-250" in r and "PR-160" in r
    assert store.query("work_orders", [("org_id", "==", "org_demo")]) == []  # nothing opened while ambiguous
    r = agent.handle("line 3 wala")
    assert "PR-250" in r and "WO-1042" in r
