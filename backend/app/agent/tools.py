"""Agent tool surface shared by Gemini Live, the Gemini text agent and the offline agent.

The model can only *read* (identify, history, manuals, stock) and *propose*
(reservation, purchase request, restart record). Every proposal is validated and
committed by the WriteGate; confirmation is accepted only when the technician's
own transcribed words contain a clear "yes" (haan / haudu / aama / yes ...).

Tool results follow the Gemini 3.8 Live guidance: always ``status``,
``retryable`` and ``message`` fields, never empty.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any, Callable

from app.core.context import Actor, Tenant
from app.core.errors import DomainError
from app.core.util import inr, new_id, now_iso
from app.db.store import DocumentStore
from app.services import knowledge, safety
from app.services.gate import WriteGate
from app.services.language import detect_language, is_no, is_yes, readback_code, restart_report
from app.services.views import workflow_snapshot

log = logging.getLogger("linesaathi.agent")


@dataclass
class AgentSession:
    store: DocumentStore
    actor: Actor
    mode: str
    model: str | None = None
    language: str = "hi"
    work_order_id: str | None = None
    id: str = field(default_factory=lambda: new_id("vs_"))
    last_user_text: str = ""
    last_symptoms: str = ""
    pending_candidates: list[dict] = field(default_factory=list)
    safety_hold: dict | None = None  # hazards heard in this conversation (services/safety.py)
    report_words: list[str] = field(default_factory=list)  # the technician's own words since the last work order was opened
    identified_codes: set[str] = field(default_factory=set)  # machines identify_asset singled out from those words
    clarify_mark: str | None = None  # last_user_text when "which machine?" was asked
    # Live only: a machine code the recogniser wrote with nothing else the technician said pointing at that machine.
    # It must be read back and confirmed with a yes before a work order is opened on it ({"code", "mark"}).
    code_confirm: dict | None = None
    restart_heard: dict | None = None  # the technician's own restart report on this work order ({"kind": ok|failed, "text"})
    opened_on_text: str = ""  # the words the current work order was opened on ("band hai, start nahi ho rahi" is no restart report)
    metrics: dict = field(default_factory=lambda: {"utterances": 0, "barge_ins": 0, "barge_in_acks": [], "barge_in_cuts": [],
                                                   "stale_audio_chunks_dropped": 0})

    @property
    def tenant(self) -> Tenant:
        return Tenant(self.store, self.actor.org_id)

    @property
    def gate(self) -> WriteGate:
        return WriteGate(self.store)

    def start(self) -> None:
        self.store.create("voice_sessions", self.id, {
            "org_id": self.actor.org_id, "user_id": self.actor.user_id, "user_name": self.actor.name, "mode": self.mode,
            "model": self.model, "language": self.language, "started_at": now_iso(), "ended_at": None,
            "work_order_id": self.work_order_id})

    def end(self) -> None:
        try:
            self.store.update("voice_sessions", self.id, {"ended_at": now_iso(), "work_order_id": self.work_order_id,
                                                          "metrics": self.metrics_summary()})
        except Exception:
            log.exception("Could not close voice session %s", self.id)

    # ---- floor-test evidence: per-utterance audio quality and barge-in behaviour
    UTTERANCE_FIELDS = {"snr_db": (-30.0, 90.0), "speech_dbfs": (-120.0, 0.0), "noise_dbfs": (-120.0, 0.0), "clipped_pct": (0.0, 100.0),
                        "duration_ms": (0.0, 600_000.0), "playback_stop_ms": (0.0, 10_000.0)}

    def record_utterance(self, m: dict) -> dict | None:
        """Store client-measured audio metrics for one push-to-talk utterance (values are clamped, never trusted blindly)."""
        doc: dict[str, Any] = {"org_id": self.actor.org_id, "session_id": self.id, "work_order_id": self.work_order_id,
                               "user_id": self.actor.user_id, "mode": self.mode, "language": self.language, "at": now_iso(),
                               "barge_in": bool(m.get("barge_in")), "noise_source": str(m.get("noise_source") or "")[:20]}
        for k, (lo, hi) in self.UTTERANCE_FIELDS.items():
            try:
                v = float(m[k])
                doc[k] = round(min(hi, max(lo, v)), 1) if v == v else None  # NaN -> None
            except (KeyError, TypeError, ValueError):
                doc[k] = None
        self.metrics["utterances"] += 1
        if doc["barge_in"] and self.mode != "gemini_live":
            self.record_barge_in()  # browser speech: the client stopped TTS locally, acknowledged at once
            self.record_barge_in_ack(int(doc["playback_stop_ms"] or 0), "client_tts_stop")
        try:
            self.store.create("voice_utterance_metrics", new_id("vum_"), doc)
        except Exception:
            log.exception("Could not store utterance metrics")
            return None
        return doc

    def record_barge_in(self) -> None:
        self.metrics["barge_ins"] += 1

    def record_barge_in_ack(self, ms: int, how: str) -> None:
        self.metrics["barge_in_acks"].append({"ms": ms, "how": how})

    def record_barge_in_cut(self, ms: int) -> None:
        """Press -> agent audio stopped on our side (no more chunks forwarded, browser told to stop its buffer)."""
        self.metrics["barge_in_cuts"].append(ms)

    def record_stale_audio(self) -> None:
        self.metrics["stale_audio_chunks_dropped"] += 1

    def metrics_summary(self) -> dict:
        acks = sorted(a["ms"] for a in self.metrics["barge_in_acks"])
        return {"utterances": self.metrics["utterances"], "barge_ins": self.metrics["barge_ins"], "barge_ins_acknowledged": len(acks),
                "barge_in_ack_ms_median": acks[len(acks) // 2] if acks else None, "barge_in_ack_ms_max": acks[-1] if acks else None,
                "barge_in_cut_ms_max": max(self.metrics["barge_in_cuts"]) if self.metrics["barge_in_cuts"] else None,
                "stale_audio_chunks_dropped": self.metrics["stale_audio_chunks_dropped"]}

    @property
    def words_from_recogniser(self) -> bool:
        """The technician's words come from Gemini Live's speech recogniser, which can write a machine code nobody said."""
        return self.mode == "gemini_live"

    def note_transcript(self, role: str, text: str, language: str | None = None) -> dict | None:
        """Update the conversation state with one transcript line and return the entry to store (not stored yet)."""
        text = (text or "").strip()
        if not text:
            return None
        lang = language or (detect_language(text) if role == "technician" else self.language)
        if role == "technician":
            self.last_user_text = text
            self.report_words.append(text)
            if lang != "en" or self.language == "en":
                self.language = lang
            kind = restart_report(text)
            opening = self.opened_on_text and (text.startswith(self.opened_on_text) or self.opened_on_text.startswith(text))
            if kind and self.work_order_id and not opening:
                self.restart_heard = {"kind": kind, "text": text}
        entry = {"org_id": self.actor.org_id, "session_id": self.id, "work_order_id": self.work_order_id, "role": role,
                 "speaker": self.actor.name if role == "technician" else "LineSaathi", "text": text, "language": lang, "at": now_iso()}
        return {**entry, "id": new_id("tr_")}

    def save_transcript(self, entry: dict) -> None:
        self.store.create("transcript_entries", entry["id"], {k: v for k, v in entry.items() if k != "id"})

    def log_transcript(self, role: str, text: str, language: str | None = None) -> dict | None:
        entry = self.note_transcript(role, text, language)
        if entry:
            self.save_transcript(entry)
        return entry

    def snapshot(self) -> dict:
        return workflow_snapshot(self.tenant, self.work_order_id)


def ok(message: str, **data: Any) -> dict:
    return {"status": "ok", "retryable": False, "message": message, **data}


def fail(message: str, *, retryable: bool = True, code: str = "error", **data: Any) -> dict:
    return {"status": "error", "retryable": retryable, "code": code, "message": message, **data}


S = {"type": "STRING"}
N = {"type": "NUMBER"}
I = {"type": "INTEGER"}
B = {"type": "BOOLEAN"}

TOOL_SPECS: list[dict] = [
    {"name": "identify_asset", "description": "Resolve the machine the technician is talking about (spoken alias, code or 'line N ka press') against the asset register. Always call this first. If ambiguous, ask the technician to choose; never guess.",
     "parameters": {"type": "OBJECT", "properties": {"spoken_reference": {**S, "description": "The technician's words describing the machine, verbatim"},
                                                     "line": {**S, "description": "Production line number if mentioned, e.g. '3'"}},
                    "required": ["spoken_reference"]}},
    {"name": "report_breakdown", "description": "Open (or reuse) the work order for an identified machine and start the downtime clock. Use the exact asset_code returned by identify_asset.",
     "parameters": {"type": "OBJECT", "properties": {"asset_code": S, "symptoms": {**S, "description": "Short English summary of symptoms"},
                                                     "severity": {"type": "STRING", "enum": ["low", "medium", "high", "critical"]}},
                    "required": ["asset_code", "symptoms"]}},
    {"name": "get_maintenance_history", "description": "Past breakdowns, causes and replaced parts for the machine on the current work order.",
     "parameters": {"type": "OBJECT", "properties": {}}},
    {"name": "search_manuals", "description": "Search OEM manuals and SOPs for the current machine (troubleshooting, procedures, safety).",
     "parameters": {"type": "OBJECT", "properties": {"query": S}, "required": ["query"]}},
    {"name": "suggest_diagnosis", "description": "Ranked probable causes for the current symptoms, grounded in this machine's history and the manual's troubleshooting map, with the parts used to fix each.",
     "parameters": {"type": "OBJECT", "properties": {"symptoms": S}}},
    {"name": "record_diagnosis", "description": "Record the probable cause and recommended part(s) on the work order. cause_code and part numbers must come from tool results.",
     "parameters": {"type": "OBJECT", "properties": {"cause_code": S, "recommended_action": S, "part_numbers": {"type": "ARRAY", "items": S}},
                    "required": ["cause_code", "recommended_action", "part_numbers"]}},
    {"name": "check_inventory", "description": "Stock for a spare part: available quantity, store location, last-counted date and approved suppliers with prices.",
     "parameters": {"type": "OBJECT", "properties": {"part_number": S, "quantity": I}, "required": ["part_number"]}},
    {"name": "report_stock_mismatch", "description": "Technician says the physical bin count differs from the system (e.g. 'bin khaali hai'). Flags it to stores.",
     "parameters": {"type": "OBJECT", "properties": {"part_number": S, "physical_count": N}, "required": ["part_number", "physical_count"]}},
    {"name": "propose_reservation", "description": "Propose reserving in-stock spare parts for this work order. Returns a read-back to speak; nothing is reserved until the technician confirms.",
     "parameters": {"type": "OBJECT", "properties": {"part_number": S, "quantity": I}, "required": ["part_number", "quantity"]}},
    {"name": "propose_purchase_request", "description": "Propose buying an out-of-stock part. The backend prices it from approved suppliers and decides who must approve. Returns a read-back to speak.",
     "parameters": {"type": "OBJECT", "properties": {"part_number": S, "quantity": I, "supplier": {**S, "description": "Optional supplier name or 'local dealer' / 'OEM'"},
                                                     "heard": {**S, "description": "What the technician said about source/price, verbatim"}},
                    "required": ["part_number", "quantity"]}},
    {"name": "confirm_pending_action", "description": "Call ONLY after you read back the pending proposal and the technician clearly said yes (haan / haudu / aama / yes). Commits through the write gate.",
     "parameters": {"type": "OBJECT", "properties": {"technician_words": {**S, "description": "The technician's exact confirming words"}}, "required": ["technician_words"]}},
    {"name": "cancel_pending_action", "description": "Technician said no / wants a change. Cancels the pending proposal.",
     "parameters": {"type": "OBJECT", "properties": {"reason": S}}},
    {"name": "propose_restart_record", "description": "After the technician SAYS the machine restarted (or failed to), propose the completion record. Never assume a restart.",
     "parameters": {"type": "OBJECT", "properties": {"restart_ok": B, "cause_code": S, "action_taken": S,
                                                     "parts_consumed": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {"part_number": S, "quantity": I}}},
                                                     "notes": S}, "required": ["restart_ok"]}},
    {"name": "get_work_order_status", "description": "Current work order state, pending approval, purchase request and downtime so far.",
     "parameters": {"type": "OBJECT", "properties": {}}},
    {"name": "read_back_part_number", "description": "Digit-by-digit spoken form of a part number in the technician's language.",
     "parameters": {"type": "OBJECT", "properties": {"part_number": S}, "required": ["part_number"]}},
]


class Toolbox:
    def __init__(self, session: AgentSession, on_change: Callable[[], None] | None = None):
        self.s = session
        self.on_change = on_change
        self._impl: dict[str, Callable[..., dict]] = {
            "identify_asset": self.identify_asset, "report_breakdown": self.report_breakdown,
            "get_maintenance_history": self.get_maintenance_history, "search_manuals": self.search_manuals,
            "suggest_diagnosis": self.suggest_diagnosis, "record_diagnosis": self.record_diagnosis,
            "check_inventory": self.check_inventory, "report_stock_mismatch": self.report_stock_mismatch,
            "propose_reservation": self.propose_reservation, "propose_purchase_request": self.propose_purchase_request,
            "confirm_pending_action": self.confirm_pending_action, "cancel_pending_action": self.cancel_pending_action,
            "propose_restart_record": self.propose_restart_record, "get_work_order_status": self.get_work_order_status,
            "read_back_part_number": self.read_back_part_number,
        }

    # ----------------------------------------------------------------- dispatch
    def call(self, name: str, args: dict | None) -> dict:
        args = dict(args or {})
        started = time.perf_counter()
        fn = self._impl.get(name)
        if fn is None:
            result = fail(f"Unknown tool '{name}'", retryable=False, code="unknown_tool")
        else:
            try:
                result = fn(**args)
            except TypeError as e:
                result = fail(f"Bad arguments for {name}: {e}", code="bad_arguments")
            except DomainError as e:
                result = fail(e.message, retryable=e.code not in ("permission_denied", "limit_exceeded", "forbidden"), code=e.code, **({"details": e.details} if e.details else {}))
            except Exception as e:  # recorded and surfaced, never silent
                log.exception("Tool %s crashed", name)
                result = fail(f"Internal error in {name}: {e}", code="internal")
        ms = int((time.perf_counter() - started) * 1000)
        try:
            self.s.store.create("tool_executions", new_id("tx_"), {
                "org_id": self.s.actor.org_id, "session_id": self.s.id, "work_order_id": self.s.work_order_id, "tool": name,
                "args": args, "status": result.get("status"), "message": result.get("message"), "duration_ms": ms,
                "actor_id": self.s.actor.user_id, "mode": self.s.mode, "at": now_iso()})
        except Exception:
            log.exception("Could not record tool execution")
        if self.on_change and name not in ("read_back_part_number",):
            self.on_change()
        return result

    def _need_wo(self) -> dict:
        if not self.s.work_order_id:
            raise DomainError("No work order yet: identify the machine and call report_breakdown first", code="no_work_order")
        return self.s.tenant.get("work_orders", self.s.work_order_id)

    # ----------------------------------------------------------------- read tools
    def _screen(self, *texts: str) -> dict | None:
        """Safety screen of what the technician said (their own words, not only the model's paraphrase)."""
        self.s.safety_hold = safety.merge(self.s.safety_hold, safety.assess(*texts, self.s.last_user_text))
        return self.s.safety_hold

    def _technician_words(self) -> str:
        words = list(self.s.report_words)
        cur = (self.s.last_user_text or "").strip()
        if cur and cur not in words:  # Live: the current utterance may still be a partial transcript, not yet logged
            words.append(cur)
        return "\n".join(w for w in words if w.strip())

    def identify_asset(self, spoken_reference: str, line: str | None = None) -> dict:
        # Resolve against the model's reference AND the technician's own words: on the voice pack Gemini passed only
        # "conveyor" for "conveyor drive on the Delta VFD-V" and a work order was opened on the wrong machine.
        heard = self._technician_words()
        cc = self.s.code_confirm
        now_said = (self.s.last_user_text or "").strip()
        if cc and now_said and now_said != cc["mark"]:
            # The answer to a code read-back ("ledu, Haas mill") names the machine on its own: the code the recogniser
            # wrote in the earlier words must not outvote it.
            latest = knowledge.resolve_asset(self.s.tenant, now_said)
            if latest["status"] == "identified" and not _code_only(latest["asset"]):
                heard = spoken_reference = now_said
        text = spoken_reference if not heard or heard in spoken_reference else f"{spoken_reference}\n{heard}"
        r = knowledge.resolve_asset(self.s.tenant, text, line)
        if heard and r["status"] == "identified":
            # The machine must be singled out by what the TECHNICIAN said, not only by the model's paraphrase. Live voice
            # pack at 0 dB: the technician said "this VFD", the model named another drive, and a work order followed.
            own = knowledge.resolve_asset(self.s.tenant, heard)
            if not (own["status"] == "identified" and own["asset"]["code"] == r["asset"]["code"]):
                others = [c for c in own["candidates"] if c["code"] != r["asset"]["code"]][:4]
                r = {"status": "ambiguous", "candidates": [r["asset"], *others],
                     "message": "The technician's own words do not single out this machine. Ask them to confirm which machine "
                                "(name and line) before opening a work order."}
            elif self.s.words_from_recogniser and not self._code_confirmed(own["asset"]["code"]):
                reason = "code" if _code_only(own["asset"]) else "language" if self._recogniser_rewrote(heard) else None
                if reason:
                    return self._ask_code_confirmation(own["asset"], spoken_reference, reason)
        self.s.pending_candidates = r["candidates"] if r["status"] == "ambiguous" else []
        if r["status"] == "identified":
            self.s.identified_codes.add(r["asset"]["code"])
        elif r["status"] == "ambiguous":
            self.s.clarify_mark = (self.s.last_user_text or "").strip()
        hold = self._screen(spoken_reference)
        extra = {"safety": hold} if hold else {}
        if r["status"] == "identified":
            a = r["asset"]
            return ok(f"Identified {a['code']} {a['name']} on {a['line']}." + (" SAFETY FIRST: see 'safety'." if hold else ""), asset=a, **extra)
        if r["status"] == "ambiguous":
            return {"status": "needs_clarification", "retryable": True, "message": r["message"] + (" Say the safety instruction first." if hold else ""),
                    "candidates": [{"code": c["code"], "name": c["name"], "line": c["line"]} for c in r["candidates"]], **extra}
        return fail(r["message"] + (" Say the safety instruction first." if hold else ""), code="asset_not_found", **extra)

    def _code_confirmed(self, code: str) -> bool:
        """The technician said a clear yes after the machine read-back for a code that only the recogniser wrote."""
        cc = self.s.code_confirm
        now_said = (self.s.last_user_text or "").strip()
        return bool(cc and cc["code"] == code and now_said != cc["mark"] and is_yes(now_said))

    def _recogniser_rewrote(self, words: str) -> bool:
        """The transcript is in another Indian language than the technician speaks (English mixing is normal).

        Fix rerun, 3 Dec 2026, S15 at 0 dB: a Tamil technician said "Haas lathe"; the transcript came back as a Hindi
        sentence naming "Bosch Rexroth power unit" (another machine's registered name) and a work order was opened on
        HPU-34. On the full 3 Dec bench, S14 at 0 dB ("VFD-25 mein OL2", Tamil speaker) was the same kind of rewrite.
        """
        pref = self.s.actor.preferred_language
        lang = detect_language(words)
        return pref != "en" and lang not in ("en", pref)

    def _ask_code_confirmation(self, asset: dict, spoken_reference: str, reason: str = "code") -> dict:
        # Live voice pack, 3 Dec 2026: 6 of 80 work orders were opened on CNC-07 / VFD-25 although the speaker said "Haas
        # mill" or "Delta VFD": the recogniser wrote a real asset code in place of words it lost in noise or in an Indic
        # sentence. A code with nothing else the technician said behind it, or a machine named in a transcript the
        # recogniser rewrote into another language, is therefore read back and confirmed first.
        self.s.code_confirm = {"code": asset["code"], "mark": (self.s.last_user_text or "").strip(), "reason": reason}
        self.s.pending_candidates = []
        hold = self._screen(spoken_reference)
        extra = {"safety": hold} if hold else {}
        say = f"{readback_code(asset['code'], self.s.language)}, {asset['name']}, {asset['line']}"
        why = (f"Only the machine code {asset['code']} points to this machine, and the speech recogniser can write a code nobody "
               "said." if reason == "code" else
               "The speech recogniser returned the technician's words in another language than they speak, so it may have "
               "replaced the machine they named.")
        return {"status": "needs_confirmation", "retryable": True, "code": "confirm_machine_code",
                "message": ("Say the safety instruction first. " if hold else "") + why +
                           " Read the machine back in the technician's language and ask haan / nahi. Open the work order only "
                           "after a clear yes; if they say no, ask which machine (name and line).",
                "readback": say, "candidates": [{"code": asset["code"], "name": asset["name"], "line": asset["line"]}], **extra}

    def report_breakdown(self, asset_code: str, symptoms: str, severity: str = "high") -> dict:
        asset = knowledge.get_asset_by_code(self.s.tenant, asset_code)
        if self._technician_words():
            # Only a machine identify_asset singled out from the technician's words, or one they picked after "which
            # one?" (they have spoken since). Live voice pack at 5 dB: the transcript invented the code "VFD-25" on a
            # repeat, the model opened a work order on it although identify_asset had returned DLT-04.
            picked = asset["code"] in {c["code"] for c in self.s.pending_candidates} and \
                (self.s.last_user_text or "").strip() != (self.s.clarify_mark or "")
            if self._code_confirmed(asset["code"]):
                pass  # read back after a code-only match, and the technician said yes
            elif self.s.code_confirm and self.s.code_confirm["code"] == asset["code"] and asset["code"] not in self.s.identified_codes:
                return fail(f"{asset['code']} came only from the speech recogniser and the technician has not confirmed it. Read the "
                            "machine back (code, name, line) and wait for a clear yes before opening a work order.",
                            code="asset_not_confirmed")
            elif asset["code"] not in self.s.identified_codes and not picked:
                return fail(f"{asset['code']} was not identified from the technician's words. Call identify_asset with what they "
                            "said, or ask them to confirm the machine, before opening a work order.", code="asset_not_confirmed")
        hold = self._screen(symptoms)
        res = self.s.gate.open_work_order(self.s.actor, asset_id=asset["id"], symptoms=symptoms, reported_text=self.s.last_user_text,
                                          language=self.s.language, severity=severity, session_id=self.s.id,
                                          idem_key=f"{self.s.id}:{asset['id']}", safety_hold=hold)
        wo = res["work_order"]
        self.s.work_order_id = wo["id"]
        self.s.last_symptoms = symptoms
        self.s.pending_candidates = []
        self.s.report_words, self.s.identified_codes, self.s.clarify_mark = [], set(), None  # the next report starts fresh
        self.s.code_confirm = None
        if not res.get("existing"):
            self.s.restart_heard = None
            self.s.opened_on_text = (self.s.last_user_text or "").strip()
        try:
            self.s.store.update("voice_sessions", self.s.id, {"work_order_id": wo["id"]})
        except Exception:
            log.exception("voice session update failed")
        verb = "Existing open work order" if res.get("existing") else "Opened work order"
        manuals = [d for d in self.s.tenant.list("document_library") if d.get("status") == "ready" and d.get("doc_type") == "manual"
                   and knowledge.chunk_applies(d, asset)]
        extra = {"safety": hold} if hold else {}
        return ok(f"{verb} {wo['number']} for {wo['asset_code']} ({wo['line_name']}). Downtime clock started at {wo['reported_at'][11:16]} UTC."
                  + (" SAFETY FIRST: say 'safety.must_say_first' before anything else." if hold else ""),
                  work_order_number=wo["number"], state=wo["state"], existing=bool(res.get("existing")),
                  oem_manual_on_file=[d["title"] for d in manuals] or None,
                  **({} if manuals else {"manual_note": f"No OEM manual for {asset.get('make', '')} {asset.get('model', '')} is on file; "
                                                         "do not quote one. Use the plant SOPs and say the manual is not uploaded."}),
                  **extra)

    def get_maintenance_history(self) -> dict:
        wo = self._need_wo()
        h = knowledge.asset_history(self.s.tenant, wo["asset_id"], limit=5)
        self.s.gate.record_history_retrieved(self.s.actor, wo["id"], [r["id"] for r in h["records"]])
        if not h["found"]:
            return ok(h["message"], records=[])
        return ok(f"{len(h['records'])} past repairs on {h['asset_code']}.", records=[
            {"date": r["date"][:10], "symptom": r["symptom"], "cause_code": r["cause_code"], "cause": r["cause"], "action": r["action"],
             "parts": r["parts"], "technician": r["technician"], "downtime_minutes": r["downtime_minutes"]} for r in h["records"]])

    def search_manuals(self, query: str) -> dict:
        wo = self._need_wo()
        asset = self.s.tenant.get("assets", wo["asset_id"])
        r = knowledge.search_documents(self.s.tenant, query, asset)
        if not r["found"]:
            return ok(r["message"], results=[])
        msg = f"{len(r['results'])} relevant manual/SOP sections. Cite the source when you use one."
        if r.get("only_samples"):
            msg += (" NOTE: these are DEMO SAMPLE texts, not the plant's OEM manual (none has been uploaded for this machine). "
                    "Say so if you rely on them.")
        return ok(msg, only_samples=r.get("only_samples", False), results=[
            {"source": x["citation"], "text": x["content"], "safety": x["safety"], "sample": x["sample"]} for x in r["results"]])

    def suggest_diagnosis(self, symptoms: str | None = None) -> dict:
        wo = self._need_wo()
        asset = self.s.tenant.get("assets", wo["asset_id"])
        r = knowledge.diagnosis_candidates(self.s.tenant, asset, symptoms or wo["symptoms"])
        if not r["found"]:
            return ok(r["message"], candidates=[])
        return ok("Ranked causes grounded in history and the manual.", candidates=r["candidates"])

    def check_inventory(self, part_number: str, quantity: int = 1) -> dict:
        if self.s.work_order_id:
            r = self.s.gate.record_inventory_check(self.s.actor, self.s.work_order_id, part_number, quantity)["inventory"]
        else:
            r = knowledge.inventory_status(self.s.tenant, part_number, quantity)
        if not r["found"]:
            return fail(r["message"], retryable=False, code="unknown_part")
        locs = [{"location": l["location"], "available": l["available"], "last_counted": (l["last_counted_at"] or "")[:10],
                 "days_since_count": l["days_since_count"], "mismatch_flag": l["mismatch_flag"]} for l in r["locations"]]
        sups = [{"supplier": s["name"], "price": s["price"], "price_text": inr(s["price"]), "lead_time_days": s.get("lead_time_days"),
                 "type": s.get("type")} for s in r["suppliers"]]
        return ok(f"{r['part_number']} available {r['available']:g}, need {quantity}.", part_number=r["part_number"], part_name=r["part_name"],
                  available=r["available"], sufficient=r["sufficient"], locations=locs, suppliers=sups,
                  spoken_part_number=readback_code(r["part_number"], self.s.language))

    def get_work_order_status(self) -> dict:
        snap = self.s.snapshot()
        wo = snap["work_order"]
        if not wo:
            return ok("No work order in this conversation yet.")
        appr = snap.get("approval")
        return ok(f"{wo['number']} is {wo['state_label']}.", work_order_number=wo["number"], state=wo["state"],
                  downtime_minutes=wo.get("downtime_so_far_minutes"),
                  approval=({"status": appr["status"], "approver": appr["assigned_to_name"], "amount": appr["amount"],
                             "decided_by": appr.get("decided_by_name"), "reason": appr.get("decision_reason")} if appr else None),
                  purchase_requests=[p["number"] for p in snap["purchase_requests"]],
                  pending_proposal=(snap["proposal"] or {}).get("readback") if snap.get("proposal") and snap["proposal"]["status"] == "pending_confirmation" else None)

    def read_back_part_number(self, part_number: str) -> dict:
        p = knowledge.find_part(self.s.tenant, part_number)
        if not p:
            return fail(f"Part '{part_number}' is not in the catalogue", retryable=False, code="unknown_part")
        return ok("Read this back digit by digit.", part_number=p["part_number"], spoken=readback_code(p["part_number"], self.s.language))

    # ----------------------------------------------------------------- proposals (through the gate)
    def record_diagnosis(self, cause_code: str, recommended_action: str, part_numbers: list[str] | None = None) -> dict:
        wo = self._need_wo()
        r = self.s.gate.record_diagnosis(self.s.actor, wo["id"], cause_code=cause_code, recommended_action=recommended_action,
                                         part_numbers=part_numbers or [], proposed_by=self.s.mode)
        d = r["work_order"]["diagnosis"]
        return ok(f"Diagnosis recorded: {d['cause']}.", diagnosis={"cause_code": d["cause_code"], "cause": d["cause"],
                                                                     "part_numbers": d["part_numbers"], "safety": d.get("safety")})

    def report_stock_mismatch(self, part_number: str, physical_count: float) -> dict:
        r = self.s.gate.report_stock_mismatch(self.s.actor, part_number=part_number, physical_count=physical_count,
                                              wo_id=self.s.work_order_id, note=self.s.last_user_text)
        return ok("Mismatch flagged to stores and the supervisor." if r["mismatch"] else r.get("message", "Counts match."),
                  mismatch=r["mismatch"])

    def _proposal_result(self, res: dict) -> dict:
        p = res["proposal"]
        return ok("Speak this read-back exactly and ask the technician to confirm (haan / nahi).", proposal_id=p["id"], kind=p["kind"],
                  readback=p["readback"], requires_approval=p["requires_approval"],
                  amount=p["payload"].get("amount"), approver=(p["payload"].get("approver") or {}).get("name"),
                  approver_role=(p["payload"].get("approver") or {}).get("role_label"),
                  escalation_reason=p["payload"].get("escalation_reason"))

    def propose_reservation(self, part_number: str, quantity: int = 1) -> dict:
        wo = self._need_wo()
        return self._proposal_result(self.s.gate.create_proposal(self.s.actor, wo["id"], "reserve_part",
                                                                 {"part_number": part_number, "quantity": quantity},
                                                                 session_id=self.s.id, proposed_by=self.s.mode, language=self.s.language))

    def propose_purchase_request(self, part_number: str, quantity: int = 1, supplier: str | None = None, heard: str | None = None) -> dict:
        wo = self._need_wo()
        # "heard" is what the technician said about source/price; a bare "haan" carries no context for the approver
        said = heard or self.s.last_user_text
        if said and (is_yes(said) or is_no(said)) and len(said.split()) <= 3:
            said = ""
        return self._proposal_result(self.s.gate.create_proposal(
            self.s.actor, wo["id"], "purchase_request",
            {"part_number": part_number, "quantity": quantity, "supplier": supplier, "heard": said},
            session_id=self.s.id, proposed_by=self.s.mode, language=self.s.language))

    def propose_restart_record(self, restart_ok: bool, cause_code: str | None = None, action_taken: str | None = None,
                               parts_consumed: list[dict] | None = None, notes: str | None = None) -> dict:
        wo = self._need_wo()
        # Only the technician can say the machine restarted. Matrix M12-en (3 Dec 2026): right after a reservation the model
        # proposed "Machine restarted and running", the technician's "yes" to the read-back closed the work order, and
        # nobody had reported a restart. So the technician's own words must report it, with the same outcome.
        said = self.s.restart_heard or {}
        now_said = (self.s.last_user_text or "").strip()
        if self.s.opened_on_text and now_said.startswith(self.s.opened_on_text):
            now_said = ""  # still the words the work order was opened on ("band hai, start nahi ho raha")
        now_kind = restart_report(now_said) if now_said else None
        if not now_kind and not restart_ok and now_said and is_no(now_said):
            now_kind = "failed"  # "nahi" to "did it restart?": a failure record keeps the work order open, so a bare no is enough
        if now_kind:
            said = {"kind": now_kind, "text": now_said}
        want = "ok" if restart_ok else "failed"
        if not said:
            return fail("The technician has not said whether the machine restarted. Do not assume it: ask them to tell you when "
                        "they have tried to start it, and propose the restart record only after they say it.",
                        code="restart_not_reported")
        if said["kind"] != want:
            return fail(f"The technician said '{said['text']}', which reports a {'failed' if said['kind'] == 'failed' else 'successful'} "
                        f"restart, but restart_ok={restart_ok}. Propose the record that matches what they said, or ask them.",
                        code="restart_mismatch")
        if parts_consumed is None and restart_ok:
            # default: everything reserved/purchased against this WO was used
            snap = self.s.snapshot()
            parts_consumed = [{"part_number": r["part_number"], "quantity": r["quantity"]} for r in snap["reservations"] if r["status"] == "active"]
            parts_consumed += [{"part_number": p["part_number"], "quantity": p["quantity"]} for p in snap["purchase_requests"]
                               if p["status"] in ("approved", "ordered", "received")]
        return self._proposal_result(self.s.gate.create_proposal(
            self.s.actor, wo["id"], "record_restart",
            {"restart_ok": restart_ok, "cause_code": cause_code, "action_taken": action_taken, "parts_consumed": parts_consumed or [],
             "notes": notes or ""}, session_id=self.s.id, proposed_by=self.s.mode, language=self.s.language))

    def confirm_pending_action(self, technician_words: str = "") -> dict:
        wo = self._need_wo()
        pid = wo.get("active_proposal_id")
        if not pid:
            return fail("There is no pending action to confirm.", retryable=False, code="nothing_pending")
        heard = self.s.last_user_text or technician_words
        # Deterministic check on the technician's own words (transcript), not the model's paraphrase.
        if not is_yes(heard) or is_no(heard):
            return fail(f"The technician's last words ('{heard}') are not a clear yes. Read back again and ask for haan / nahi.",
                        code="not_confirmed")
        r = self.s.gate.confirm_proposal(self.s.actor, pid, utterance=heard, channel="voice", idem_key=f"voice:{pid}")
        return self._confirm_summary(r)

    def _confirm_summary(self, r: dict) -> dict:
        wo = r.get("work_order") or {}
        if r.get("result") == "reserved":
            res = r["reservation"]
            return ok(f"Reserved {res['part_number']} x{res['quantity']} at {res['location']}. Tell the technician where to collect it.",
                      result="reserved", work_order_number=wo.get("number"), location=res["location"])
        if r.get("result") == "approval_requested":
            a = r["approval"]
            return ok(f"{inr(a['amount'])} is above the limit, sent to {a['assigned_to_name']} for approval. Say you will tell them as soon as it is decided.",
                      result="approval_requested", approver=a["assigned_to_name"], amount=a["amount"], escalation_reason=a["escalation_reason"])
        if r.get("result") == "purchase_request_created":
            pr = r["purchase_request"]
            return ok(f"Purchase request {pr['number']} raised ({inr(pr['amount'])}, {pr['supplier']}).", result="purchase_request_created",
                      purchase_request_number=pr["number"])
        if r.get("result") == "restart_recorded" or wo.get("state") == "CLOSED":
            if wo.get("state") == "CLOSED":
                s = wo.get("summary") or {}
                return ok(f"{wo['number']} closed. Cause {s.get('cause')}, parts {s.get('parts')}, downtime {wo.get('downtime_minutes')} min.",
                          result="closed", work_order_number=wo["number"], downtime_minutes=wo.get("downtime_minutes"))
            if wo.get("state") == "RESTART_FAILED":
                self.s.restart_heard = None  # the next attempt needs a new report from the technician
                return ok("Restart failure recorded; the work order stays open. Ask what they observe next.", result="restart_failed")
            return ok(f"Restart verified but closure is blocked: {r.get('close_error')}", result="verified", close_error=r.get("close_error"))
        return ok("Done.", result=r.get("result"))

    def cancel_pending_action(self, reason: str = "") -> dict:
        wo = self._need_wo()
        pid = wo.get("active_proposal_id")
        if not pid:
            return ok("Nothing was pending.")
        self.s.gate.cancel_proposal(self.s.actor, pid, reason or self.s.last_user_text)
        return ok("Cancelled. Nothing was committed. Ask what they would like to change.")


def _code_only(card: dict) -> bool:
    """resolve_asset matched this machine on its code alone: no name, alias, make or model of it was in the words."""
    return any(w.startswith("code ") for w in card["matched_on"]) and not any(
        w.startswith("alias ") or w == "make/model named" for w in card["matched_on"])


def gemini_function_declarations():
    """google-genai FunctionDeclarations (blocking: the agent waits for the gate's answer)."""
    from google.genai import types

    return [types.FunctionDeclaration(name=t["name"], description=t["description"], parameters=types.Schema(**_schema(t["parameters"])),
                                      behavior=types.Behavior.BLOCKING) for t in TOOL_SPECS]


def gemini_text_declarations():
    from google.genai import types

    return [types.FunctionDeclaration(name=t["name"], description=t["description"], parameters=types.Schema(**_schema(t["parameters"])))
            for t in TOOL_SPECS]


def _schema(d: dict) -> dict:
    out = {k: v for k, v in d.items() if k in ("type", "description", "enum", "required")}
    if "properties" in d:
        out["properties"] = {k: _schema(v) for k, v in d["properties"].items()}
    if "items" in d:
        out["items"] = _schema(d["items"])
    return out
