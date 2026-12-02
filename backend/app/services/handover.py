"""Shift handover generation - deterministic, multilingual, built from committed records only.

Templates are rendered in English, Hindi, Tamil, Kannada and Telugu so every person reads
the handover in their own language. When Gemini is configured, a free-form
polished summary can be added, but the structured items (numbers, codes,
amounts) always come from the database, never from the model.
"""
from __future__ import annotations

from datetime import timedelta

from app.core.context import Actor, Tenant
from app.core.util import format_duration, inr, new_id, now, now_iso, parse_iso
from app.db.store import Txn
from app.domain.state_machine import OPEN_STATES, STATE_LABELS, WOState
from app.services.audit import UnitOfWork, publish_sinks

T = {
    "en": {"title": "Shift handover", "closed": "Closed", "open": "Still open", "approvals": "Waiting for approval",
           "mismatch": "Stock mismatches for stores", "none": "Nothing to report", "down": "down", "cause": "cause",
           "parts": "parts", "state": "status"},
    "hi": {"title": "शिफ्ट हैंडओवर", "closed": "बंद हुए काम", "open": "अभी खुले काम", "approvals": "अप्रूवल का इंतज़ार",
           "mismatch": "स्टोर्स के लिए स्टॉक मिसमैच", "none": "कुछ नहीं", "down": "डाउनटाइम", "cause": "कारण", "parts": "पार्ट्स",
           "state": "स्थिति"},
    "ta": {"title": "ஷிஃப்ட் ஒப்படைப்பு", "closed": "முடிந்த வேலைகள்", "open": "இன்னும் திறந்திருக்கும் வேலைகள்",
           "approvals": "ஒப்புதலுக்காக காத்திருக்கிறது", "mismatch": "ஸ்டோர்ஸ் இருப்பு வேறுபாடு", "none": "எதுவும் இல்லை",
           "down": "நிறுத்த நேரம்", "cause": "காரணம்", "parts": "பாகங்கள்", "state": "நிலை"},
    "kn": {"title": "ಶಿಫ್ಟ್ ಹಸ್ತಾಂತರ", "closed": "ಮುಗಿದ ಕೆಲಸಗಳು", "open": "ಇನ್ನೂ ತೆರೆದಿರುವ ಕೆಲಸಗಳು", "approvals": "ಅನುಮೋದನೆಗೆ ಕಾಯುತ್ತಿದೆ",
           "mismatch": "ಸ್ಟೋರ್ಸ್ ಸ್ಟಾಕ್ ವ್ಯತ್ಯಾಸ", "none": "ಏನೂ ಇಲ್ಲ", "down": "ಡೌನ್‌ಟೈಮ್", "cause": "ಕಾರಣ", "parts": "ಭಾಗಗಳು",
           "state": "ಸ್ಥಿತಿ"},
    "te": {"title": "షిఫ్ట్ హ్యాండోవర్", "closed": "పూర్తయిన పనులు", "open": "ఇంకా తెరిచి ఉన్న పనులు", "approvals": "ఆమోదం కోసం వేచి ఉంది",
           "mismatch": "స్టోర్స్ స్టాక్ తేడాలు", "none": "ఏమీ లేదు", "down": "డౌన్‌టైమ్", "cause": "కారణం", "parts": "భాగాలు",
           "state": "స్థితి"},
}


def _render(lang: str, closed: list[dict], open_: list[dict], approvals: list[dict], mismatches: list[dict], hours: int) -> str:
    L = T[lang]
    out = [f"{L['title']} · {hours} h"]
    out.append(f"\n{L['closed']} ({len(closed)}):")
    for w in closed:
        s = w.get("summary") or {}
        out.append(f"• {w['number']} {w['asset_code']} ({w['line_name']}) - {L['cause']}: {s.get('cause')}; {s.get('action')}; "
                   f"{L['parts']}: {s.get('parts')}; {L['down']}: {format_duration(w.get('downtime_minutes') or 0)}")
    if not closed:
        out.append(f"• {L['none']}")
    out.append(f"\n{L['open']} ({len(open_)}):")
    for w in open_:
        out.append(f"• {w['number']} {w['asset_code']} ({w['line_name']}) - {L['state']}: {STATE_LABELS[WOState(w['state'])]}; {w['symptoms']}")
    if not open_:
        out.append(f"• {L['none']}")
    if approvals:
        out.append(f"\n{L['approvals']} ({len(approvals)}):")
        for a in approvals:
            out.append(f"• {a['context']['work_order_number']} {a['context']['part_number']} ×{a['context']['quantity']} {inr(a['amount'])} → {a['assigned_to_name']}")
    if mismatches:
        out.append(f"\n{L['mismatch']} ({len(mismatches)}):")
        for m in mismatches:
            out.append(f"• {m['part_number']} @ {m['location']}: system {m['on_hand']:g} / physical {m.get('physical_count'):g}")
    return "\n".join(out)


def generate_handover(store, actor: Actor, *, hours: int = 8, factory_id: str | None = None,
                      languages: list[str] | None = None) -> dict:
    actor.require("handover.generate")
    t = Tenant(store, actor.org_id)
    since = (now() - timedelta(hours=hours)).isoformat(timespec="milliseconds")
    wos = t.list("work_orders")
    if factory_id:
        wos = [w for w in wos if w["factory_id"] == factory_id]
    closed = [w for w in wos if w["state"] == "CLOSED" and (w.get("closed_at") or "") >= since]
    open_ = [w for w in wos if w["state"] in {s.value for s in OPEN_STATES}]
    approvals = [a for a in t.list("approval_requests", [("status", "==", "pending")])]
    mismatches = [i for i in t.list("inventory", [("mismatch_flag", "==", True)])]
    langs = [l for l in (languages or ["en", "hi", "ta", "kn", "te"]) if l in T] or ["en"]
    summaries = {l: _render(l, closed, open_, approvals, mismatches, hours) for l in langs}
    hid = new_id("ho_")
    doc = {"org_id": actor.org_id, "factory_id": factory_id or actor.factory_id, "period_start": since, "period_end": now_iso(),
           "hours": hours, "generated_by": actor.user_id, "generated_by_name": actor.name, "generated_at": now_iso(),
           "languages": langs, "summaries": summaries,
           "items": {"closed": [w["number"] for w in closed], "open": [w["number"] for w in open_],
                     "pending_approvals": [a["id"] for a in approvals], "mismatches": [m["id"] for m in mismatches]},
           "stats": {"closed": len(closed), "open": len(open_), "pending_approvals": len(approvals), "mismatches": len(mismatches),
                     "downtime_minutes": sum(w.get("downtime_minutes") or 0 for w in closed)}}

    def body(txn: Txn):
        uow = UnitOfWork(txn, actor.org_id)
        txn.create("shift_handovers", hid, doc)
        uow.audit("handover.generated", actor=actor, entity_type="shift_handover", entity_id=hid,
                  summary=f"Shift handover generated ({', '.join(langs)}): {len(closed)} closed, {len(open_)} open")
        uow.flush()
        return uow.events

    publish_sinks(store.transaction(body))
    return {**doc, "id": hid}


def _days(iso: str) -> float:
    return (now() - parse_iso(iso)).total_seconds() / 86400
