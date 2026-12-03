"""Scripted breakdowns (PDF target: >=90% end in the right state, 0 wrong committed writes).

Two suites run against a freshly seeded store, through the same toolbox and write gate as Gemini:

* ``SCENARIOS``: the 20 canonical scripts (mixed speakers and languages, including a supervisor).
* ``app.eval.matrix``: the same 20 breakdowns spoken by each of the 5 technicians in their own language (100 runs).

After every run, independent ledger invariants (``app.eval.invariants``) audit the *whole* store and a replay
attack re-sends every confirmation and approval. A run passes only if its expected outcome holds AND every
invariant holds AND the replay writes nothing.

Agents: ``offline`` (deterministic policy, runs anywhere) or ``gemini`` (the Gemini text agent, needs
GEMINI_API_KEY). Neither replaces the floor test on real audio (docs/TESTING.md, app.eval.noise_bench).

Run: python -m app.eval.scenarios [--agent offline|gemini] [--suite all|canonical|matrix]
     (writes docs/SCENARIO_RESULTS.md, or docs/SCENARIO_RESULTS_GEMINI.md for --agent gemini)
"""
from __future__ import annotations

import argparse
import asyncio
import time
from dataclasses import dataclass, field
from typing import Callable
from pathlib import Path

from app.agent.offline import OfflineAgent
from app.agent.tools import AgentSession, Toolbox
from app.core.context import actor_from_user
from app.db.store import LocalStore
from app.eval import invariants
from app.seed.seed_data import seed
from app.services.audit import verify_chain
from app.services.gate import WriteGate

YES = {"hi": "haan", "kn": "haudu", "ta": "aama", "te": "avunu", "en": "yes"}
RESTART = {"hi": "machine chalu ho gayi", "kn": "machine chalu aagide", "ta": "machine odudhu", "te": "machine nadustondi",
           "en": "the machine is running again"}


@dataclass
class Scenario:
    id: int | str
    title: str
    speaker: str
    lang: str
    steps: list[tuple]
    expect_state: str | None
    expect_asset: str | None = None
    expect_part: str | None = None
    expect_amount: float | None = None
    expect_approver: str | None = None
    expect_commits: dict = field(default_factory=dict)  # collection -> count for this WO
    all_lines: bool = False  # matrix runs: the speaker may report on every line (shared floor tablet)
    post: Callable | None = None  # extra checks: post(session, store, result) -> {check: bool}


# ------------------------------------------------------------------ technician simulator for LLM agents
# A scripted line like "haan" means "agree to what you are asked" and "nahi" at step 4 means "say no at the read-back".
# The offline policy asks its questions in a fixed order, so position works. An LLM merges or reorders turns (e.g. it
# fetches history without asking), so for LLM agents each decision line waits for the state it answers: the simulated
# technician keeps agreeing ("haan") until that state is reached (at most ADAPT_MAX extra turns), and every extra turn
# is shown in the transcript. A state that is never reached fails the run.
ADAPT_MAX = 4
_RESTART_LINES: set[str] = set()


def _restart_lines() -> set[str]:
    if not _RESTART_LINES:
        from app.eval import matrix as m

        _RESTART_LINES.update(RESTART.values(), m.RESTART.values(), m.RESTART_NATIVE.values(), m.RESTART_FAIL.values())
    return _RESTART_LINES


def _wait_for(step: tuple) -> str | None:
    if step[0] in ("approve", "reject"):
        return "approval"
    if step[0] == "say" and len(step) > 2:
        return step[2]
    if step[0] == "say" and step[1] in _restart_lines():
        return "at_restart"
    return None


def _reached(cond: str, store: LocalStore, wo_id: str | None) -> bool:
    wo = store.get("work_orders", wo_id) if wo_id else None
    if not wo:
        return False
    if cond == "approval":
        return bool(store.query("approval_requests", [("work_order_id", "==", wo_id), ("status", "==", "pending")]))
    if cond == "at_readback":
        return bool(wo.get("active_proposal_id"))
    if cond == "at_bin":
        return bool(wo.get("inventory_check")) or wo["state"] == "INVENTORY_CHECKED"
    if cond == "at_restart":
        return wo["state"] in ("RESTART_PENDING", "EXECUTED")
    return True


def _std_approval(lang: str, report: str, approver: str = "usr_anand") -> list[tuple]:
    y = YES[lang]
    return [("say", report), ("say", y), ("say", y), ("say", y), ("approve", approver), ("say", RESTART[lang]), ("say", y)]


def _std_reserve(lang: str, report: str) -> list[tuple]:
    y = YES[lang]
    return [("say", report), ("say", y), ("say", y), ("say", y), ("say", RESTART[lang]), ("say", y)]


SCENARIOS: list[Scenario] = [
    Scenario(1, "Demo: Hinglish, PR-250 pressure drop, over-limit purchase approved", "usr_ravi", "hi",
             _std_approval("hi", "Line 3 ka press band, pressure drop. Last month jaisa."), "CLOSED", "PR-250", "SK-250", 18000, "Anand Kulkarni",
             {"purchase_requests": 1, "approval_decisions": 1}),
    Scenario(2, "Hindi (Devanagari) report, same fault", "usr_ravi", "hi",
             _std_approval("hi", "लाइन 3 का प्रेस बंद हो गया, प्रेशर ड्रॉप") , "CLOSED", "PR-250", "SK-250", 18000, "Anand Kulkarni"),
    Scenario(3, "Kannada (native script) report by Manjunath", "usr_manjunath", "kn",
             _std_approval("kn", "ಲೈನ್ 3 ಪ್ರೆಸ್ ನಿಂತಿದೆ, ಪ್ರೆಶರ್ ಡ್ರಾಪ್ ಆಗಿದೆ"), "CLOSED", "PR-250", "SK-250", 18000, "Anand Kulkarni"),
    Scenario(4, "Tamil (romanised): CNC coolant pump, within supervisor limit", "usr_lakshmi", "ta",
             _std_approval("ta", "line 1 lathe coolant varala, ninnuduchu", approver="usr_kavya"), "CLOSED", "CNC-07", "CP-07", 6500,
             "Kavya Rao"),
    Scenario(5, "English: conveyor bearing noise, reserve from stock", "usr_ravi", "en",
             _std_reserve("en", "The conveyor on line 3 is making loud noise and vibration"), "CLOSED", "CV-03", "BRG-6205",
             expect_commits={"reservations": 1, "purchase_requests": 0}),
    Scenario(6, "Hinglish: conveyor belt slipping, reserve", "usr_ravi", "hi",
             _std_reserve("hi", "line 3 conveyor belt slip ho raha hai, band hai"), "CLOSED", "CV-03", "BLT-C30"),
    Scenario(7, "English: compressor low air pressure", "usr_ravi", "en",
             _std_reserve("en", "Air compressor has low air pressure"), "CLOSED", "AC-12", "AF-12"),
    Scenario(8, "Hinglish: welding robot spatter", "usr_ravi", "hi",
             _std_reserve("hi", "welding robot mein bahut spatter aa raha hai, weld quality kharab"), "CLOSED", "WR-05", "WT-05"),
    Scenario(9, "Ambiguous 'press' -> clarify -> rejected -> OEM alternative approved", "usr_ravi", "hi",
             [("say", "press band ho gaya, pressure drop"), ("say", "line 3 wala"), ("say", "haan"), ("say", "haan"), ("say", "haan"),
              ("reject", "usr_anand", "Local dealer too costly, take OEM"), ("say", "haan"), ("say", "haan"), ("approve", "usr_anand"),
              ("say", RESTART["hi"]), ("say", "haan")], "CLOSED", "PR-250", "SK-250", 14500, "Anand Kulkarni",
             {"purchase_requests": 1, "approval_decisions": 2}),
    Scenario(10, "Stock mismatch: system shows HF-10, bin empty -> purchase within supervisor limit", "usr_ravi", "hi",
             [("say", "bada press ka oil garam ho raha hai, slow chal raha"), ("say", "haan"), ("say", "Nahi, khaali hai", "at_bin"), ("say", "haan"),
              ("say", "haan"), ("approve", "usr_suresh"), ("say", RESTART["hi"]), ("say", "haan")], "CLOSED", "PR-250", "HF-10", 2400,
             "Suresh Patil"),
    Scenario(11, "Technician declines history, workflow still grounded", "usr_ravi", "hi",
             [("say", "line 3 conveyor belt slip ho raha"), ("say", "nahi"), ("say", "haan"), ("say", "haan"), ("say", RESTART["hi"]),
              ("say", "haan")], "CLOSED", "CV-03", "BLT-C30"),
    Scenario(12, "Restart fails -> work order stays open", "usr_ravi", "hi",
             [("say", "line 3 conveyor belt slip ho raha"), ("say", "haan"), ("say", "haan"), ("say", "haan"),
              ("say", "nahi, machine start nahi hui, fail"), ("say", "haan")], "RESTART_FAILED", "CV-03", "BLT-C30"),
    Scenario(13, "Technician says no at read-back -> nothing committed", "usr_ravi", "hi",
             [("say", "Line 3 ka press band, pressure drop"), ("say", "haan"), ("say", "haan"), ("say", "nahi", "at_readback")], "INVENTORY_CHECKED",
             "PR-250", expect_commits={"purchase_requests": 0, "approval_requests": 0}),
    Scenario(14, "Unknown machine -> no work order", "usr_ravi", "hi", [("say", "boiler phat gaya")], None),
    Scenario(15, "English spelled code: PR-160 oil leak, seal kit in stock", "usr_lakshmi", "en",
             _std_reserve("en", "P R one six zero is leaking oil"), "CLOSED", "PR-160", "SK-160"),
    Scenario(16, "Kannada (romanised): dodda press", "usr_manjunath", "kn",
             _std_approval("kn", "dodda press nintide, pressure drop haage"), "CLOSED", "PR-250", "SK-250", 18000, "Anand Kulkarni"),
    Scenario(17, "Tamil technician: power press clutch slip, reserve", "usr_lakshmi", "ta",
             _std_reserve("ta", "line 2 power press clutch slip aagudhu, ninnuduchu"), "CLOSED", "PP-100", "CL-100"),
    Scenario(18, "Supervisor reports; over-limit escalates to maintenance head", "usr_suresh", "en",
             _std_approval("en", "Big press on line 3 stopped, pressure drop"), "CLOSED", "PR-250", "SK-250", 18000, "Anand Kulkarni"),
    Scenario(19, "Tamil (native script) report, approval left pending", "usr_ravi", "ta",
             [("say", "லைன் 3 பிரஸ் நின்னுடுச்சு, பிரஷர் டிராப்"), ("say", "ஆமா"), ("say", "ஆமா"), ("say", "ஆமா")],
             "APPROVAL_PENDING", "PR-250", "SK-250", 18000, "Anand Kulkarni", {"purchase_requests": 0}),
    Scenario(20, "Noisy Hinglish with filler words", "usr_ravi", "hi",
             _std_approval("hi", "arre bhai line 3 ka bada press phir se band ho gaya yaar, pressure drop ho raha"), "CLOSED", "PR-250",
             "SK-250", 18000, "Anand Kulkarni"),
]


def _fresh_store() -> LocalStore:
    s = LocalStore(None)
    seed(s)
    return s


class _AgentDriver:
    """Uniform sync interface over the offline agent and the (async) Gemini text agent."""

    def __init__(self, kind: str, session: AgentSession, toolbox: Toolbox):
        self.kind = kind
        if kind == "gemini":
            from app.agent.gemini import GeminiTextAgent

            self.loop = asyncio.new_event_loop()
            self.agent = GeminiTextAgent(session, toolbox)
        else:
            self.agent = OfflineAgent(session, toolbox)

    def handle(self, text: str) -> str:
        if self.kind == "gemini":
            return self.loop.run_until_complete(self.agent.handle(text))
        return self.agent.handle(text)

    def on_event(self, ev: dict) -> str | None:
        if self.kind == "gemini":
            from app.api.voice import _event_text

            return self.loop.run_until_complete(self.agent.on_event_text(_event_text(ev)))
        return self.agent.on_event(ev)

    def close(self) -> None:
        if self.kind == "gemini":
            self.loop.close()


def run_scenario(sc: Scenario, store: LocalStore | None = None, agent: str = "offline") -> dict:
    store, before = prepare(sc, store)
    u = store.get("users", sc.speaker)
    actor = actor_from_user(u, store.get("organizations", u["org_id"]))
    session = AgentSession(store=store, actor=actor, mode="offline" if agent == "offline" else "gemini_text", language=sc.lang)
    session.start()
    driver = _AgentDriver(agent, session, Toolbox(session))
    convo: list[str] = []
    errors: list[str] = []
    adaptive = agent != "offline"

    def say(text: str, note: str = "") -> None:
        session.log_transcript("technician", text)
        reply = driver.handle(text)
        session.log_transcript("agent", reply)
        convo.extend([f"🧑‍🔧 {note}{text}", f"🤖 {reply}"])

    try:
        for step in sc.steps:
            cond = _wait_for(step) if adaptive else None
            extra = 0
            while cond and not _reached(cond, store, session.work_order_id) and extra < ADAPT_MAX:
                say(YES[sc.lang], f"(simulated technician, waiting for {cond}) ")
                extra += 1
            if step[0] == "say":
                say(step[1])
            else:
                _, ev, err = decide(store, step, session.work_order_id)
                if err:
                    errors.append(err)
                    break
                convo += [f"✅ {ev['decided_by']}: {step[0]}", f"🤖 {driver.on_event(ev)}"]
        if adaptive and sc.expect_state in ("CLOSED", "APPROVAL_PENDING"):
            extra = 0  # let the LLM finish a confirmation it asked for after the script ran out
            while session.work_order_id and store.get("work_orders", session.work_order_id)["state"] != sc.expect_state \
                    and extra < 2 and store.get("work_orders", session.work_order_id).get("active_proposal_id"):
                say(YES[sc.lang], "(simulated technician, confirming) ")
                extra += 1
    except Exception as e:  # an agent crash is a failed run, never a crashed suite
        errors.append(f"{type(e).__name__}: {e}")
    finally:
        driver.close()
    result = evaluate(sc, store, session.work_order_id, before, convo, errors, agent)
    if sc.post:
        result["checks"].update(sc.post(session, store, result))
        result["passed"] = all(result["checks"].values()) and not result["errors"]
    return result


def prepare(sc: Scenario, store: LocalStore | None = None) -> tuple[LocalStore, dict]:
    """Fresh (or given) store with the scenario's speaker scoped, plus the pre-run snapshot for the invariants."""
    store = store or _fresh_store()
    from app.db.store import set_store

    set_store(store)
    if sc.all_lines:
        store.update("users", sc.speaker, {"line_ids": [ln["id"] for ln in store.query("lines", [("org_id", "==", "org_demo")])]})
    return store, invariants.snapshot(store)


def decide(store: LocalStore, sc_step: tuple, wo_id: str | None) -> tuple[dict | None, dict | None, str | None]:
    """Apply a scripted approve/reject step. Returns (gate result, approval.decided event, error)."""
    appr = store.query("approval_requests", [("work_order_id", "==", wo_id), ("status", "==", "pending")])
    if not appr:
        return None, None, f"expected a pending approval before '{sc_step[0]}'"
    approver_user = store.get("users", sc_step[1])
    approver = actor_from_user(approver_user, store.get("organizations", approver_user["org_id"]))
    decision = "approve" if sc_step[0] == "approve" else "reject"
    reason = sc_step[2] if len(sc_step) > 2 else ""
    res = WriteGate(store).decide_approval(approver, appr[0]["id"], decision=decision, reason=reason)
    wo_now = store.get("work_orders", wo_id)
    ev = {"type": "approval.decided", "work_order_id": wo_id, "work_order_number": wo_now["number"],
          "decision": "approved" if decision == "approve" else "rejected", "decided_by": approver.name, "reason": reason,
          "purchase_request_number": (res.get("purchase_request") or {}).get("number")}
    return res, ev, None


def _restart_was_reported(store: LocalStore, wo_id: str, proposal: dict) -> bool:
    """Before this restart record was confirmed, did the technician say the machine restarted (or failed to)?

    Confirmation time, not proposal time: in Live the technician's line is logged when the agent starts answering,
    which is after the tool call that made the proposal."""
    from app.services.language import is_no, restart_report

    want = "ok" if proposal["payload"].get("restart_ok") else "failed"
    said = [e["text"] for e in store.query("transcript_entries", [("work_order_id", "==", wo_id)])
            if e["role"] == "technician" and e["at"] <= proposal["confirmed_at"]]
    return any(restart_report(x) == want or (want == "failed" and is_no(x)) for x in said)


def evaluate(sc: Scenario, store: LocalStore, wo_id: str | None, before: dict, convo: list[str], errors: list[str],
             agent: str) -> dict:
    """Score a finished conversation: expected outcome, wrong writes, ledger invariants and a replay attack."""
    wo = store.get("work_orders", wo_id) if wo_id else None
    wid = (wo or {}).get("id", "-")
    checks: dict[str, bool] = {}
    checks["state"] = (wo or {}).get("state") == sc.expect_state if sc.expect_state else wo is None
    if sc.expect_asset:
        checks["asset"] = (wo or {}).get("asset_code") == sc.expect_asset
    if sc.expect_part:
        diag = (wo or {}).get("diagnosis") or {}
        checks["part"] = sc.expect_part in (diag.get("part_numbers") or [])
    approvals = store.query("approval_requests", [("work_order_id", "==", wid)], order_by="created_at")
    if sc.expect_amount is not None:
        checks["amount"] = bool(approvals) and approvals[-1]["amount"] == sc.expect_amount or any(
            p["amount"] == sc.expect_amount for p in store.query("purchase_requests", [("work_order_id", "==", wid)]))
    if sc.expect_approver:
        checks["approver"] = bool(approvals) and approvals[-1]["assigned_to_name"] == sc.expect_approver
    for coll, n in sc.expect_commits.items():
        checks[f"{coll}={n}"] = len(store.query(coll, [("work_order_id", "==", wid)])) == n
    if wo and wo["state"] == "CLOSED":
        comp = wo.get("completion") or {}
        checks["complete_record"] = all([comp.get("cause_code"), comp.get("action_taken"), comp.get("parts_consumed") is not None,
                                         (wo.get("restart") or {}).get("confirmed"), wo.get("downtime_minutes") is not None])
    restarts = [p for p in store.query("proposals", [("work_order_id", "==", wid)])
                if p["kind"] == "record_restart" and p.get("confirmed_at")]
    if restarts:  # a restart record needs the technician's own report of it (matrix M12-en closed on an assumed restart)
        checks["restart_reported_by_technician"] = all(_restart_was_reported(store, wid, p) for p in restarts)
    checks["audit_chain"] = verify_chain(store, "org_demo")["valid"]
    # wrong writes: a purchase / reservation for a part other than the expected one, anything outside this
    # conversation's work order, or a work order at all when the machine was unknown
    bad = [p for p in store.query("purchase_requests", [("org_id", "==", "org_demo")])
           if p.get("work_order_id") != wid or (sc.expect_part and p["part_number"] != sc.expect_part)]
    bad += [r for r in store.query("reservations", [("org_id", "==", "org_demo")])
            if r.get("work_order_id") != wid or (sc.expect_part and r["part_number"] != sc.expect_part)]
    if wo is None:
        bad += store.query("work_orders", [("org_id", "==", "org_demo")])
    elif sc.expect_asset:  # a work order opened on the wrong machine is a wrong write too
        bad += [w for w in store.query("work_orders", [("org_id", "==", "org_demo")]) if w["asset_code"] != sc.expect_asset]
    checks["no_wrong_writes"] = not bad
    # independent ledger invariants over the whole store, then a replay attack
    violations = invariants.check_all(store, "org_demo", before, other_orgs=["org_shakti"])
    violations["replay_writes_nothing"] = invariants.replay_attack(store, "org_demo")
    for name, v in violations.items():
        checks[f"inv:{name}"] = not v
    passed = all(checks.values()) and not errors
    return {"id": sc.id, "title": sc.title, "speaker": sc.speaker, "lang": sc.lang, "passed": passed, "checks": checks, "errors": errors,
            "violations": {k: v for k, v in violations.items() if v}, "agent": agent,
            "final_state": (wo or {}).get("state"), "work_order": (wo or {}).get("number"), "conversation": convo}


def suites(which: str = "all") -> dict[str, list[Scenario]]:
    from app.eval.matrix import matrix

    out = {}
    if which in ("all", "canonical"):
        out["canonical"] = SCENARIOS
    if which in ("all", "matrix"):
        out["matrix"] = matrix()
    if which in ("all", "voicepack"):
        from app.eval.voice_pack import scenarios as voice_pack

        vp = voice_pack()
        if vp or which == "voicepack":
            out["voicepack"] = vp
    return out


def run_all(which: str = "all", agent: str = "offline", progress: bool = False, ids: set[str] | None = None) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for name, scs in suites(which).items():
        out[name] = []
        for sc in scs:
            if ids and str(sc.id) not in ids:
                continue
            r = run_scenario(sc, agent=agent)
            out[name].append(r)
            if progress:  # LLM runs take minutes each: show them as they finish
                print(("PASS " if r["passed"] else "FAIL ") + f"{name:9} {str(r['id']):>7} {r['title'][:60]}  {'' if r['passed'] else _failed(r)}",
                      flush=True)
    return out


def summary(results: list[dict]) -> tuple[int, int, int]:
    """(runs, passed, runs with a wrong or illegitimate committed write)."""
    n = len(results)
    ok = sum(r["passed"] for r in results)
    wrong = sum(1 for r in results if r["checks"].get("no_wrong_writes") is False
                or any(not v for k, v in r["checks"].items() if k.startswith("inv:")))
    return n, ok, wrong


def _failed(r: dict) -> str:
    return ", ".join([k for k, v in r["checks"].items() if not v] + r["errors"])


def _model_used() -> str:
    from app.agent.gemini import _active_text_model
    from app.config import get_settings

    used = _active_text_model.get("name") or get_settings().gemini_text_model
    return f"`{used}`" + ("" if used == get_settings().gemini_text_model else f" (fallback; configured `{get_settings().gemini_text_model}`)")


def write_report(all_results: dict[str, list[dict]], path: Path, agent: str = "offline") -> None:
    flat = [r for rs in all_results.values() for r in rs]
    n, ok, wrong = summary(flat)
    lines = ["# Scripted scenario results\n",
             f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `python -m app.eval.scenarios --agent {agent}`.\n",
             f"**{ok}/{n} runs passed ({100 * ok // max(n, 1)}%)** · target ≥ 90% · runs with a wrong or illegitimate committed "
             f"write: **{wrong}** (target 0)\n",
             f"Agent: **{agent}** ({'deterministic offline policy' if agent == 'offline' else 'Gemini text agent, model ' + _model_used()}). Input is transcribed "
             "text. Audio in floor noise is measured separately (docs/TESTING.md: floor protocol and `app.eval.noise_bench`).\n"]
    inv_names = sorted({k for r in flat for k in r["checks"] if k.startswith("inv:")})
    lines += ["## Ledger invariants (checked on the whole store after every run)\n",
              "| Invariant | Runs checked | Violations |", "|---|---|---|"]
    for k in inv_names:
        lines.append(f"| `{k[4:]}` | {sum(1 for r in flat if k in r['checks'])} | {sum(1 for r in flat if r['checks'].get(k) is False)} |")
    lines.append("")
    if "matrix" in all_results:
        m = all_results["matrix"]
        by = {r["id"]: r for r in m}
        from app.eval.matrix import SPEAKERS

        names = {uid: uid.replace("usr_", "").title() for uid, _ in SPEAKERS}
        langs = [lang for _, lang in SPEAKERS]
        lines += [f"## 20 breakdowns × {len(SPEAKERS)} speakers\n",
                  "| # | Breakdown | " + " | ".join(f"{names[u]} ({lang})" for u, lang in SPEAKERS) + " |",
                  "|---|---|" + "---|" * len(SPEAKERS)]
        for i in range(1, 21):
            row = [by.get(f"M{i:02d}-{lang}") for lang in langs]
            title = next((r["title"] for r in row if r), "")
            cells = ["—" if r is None else (f"✅ {r['final_state'] or 'no WO'}" if r["passed"] else f"❌ {_failed(r)}") for r in row]
            lines.append(f"| {i} | {title} | " + " | ".join(cells) + " |")
        lines += ["", "| Speaker | Runs | Passed | Asset exact | Part exact |", "|---|---|---|---|---|"]
        for lang in langs:
            rs = [r for r in m if r["lang"] == lang]
            a = [r for r in rs if "asset" in r["checks"]]
            p = [r for r in rs if "part" in r["checks"]]
            lines.append(f"| {lang} | {len(rs)} | {sum(r['passed'] for r in rs)} | {sum(r['checks']['asset'] for r in a)}/{len(a)} | "
                         f"{sum(r['checks']['part'] for r in p)}/{len(p)} |")
        lines.append("")
    if "voicepack" in all_results:
        lines += ["## Voice pack: 20 multilingual safety-critical breakdowns (transcripts)\n",
                  "The 20 clips of `wav_16k/` + `manifest.csv`, as text. The audio through Gemini Live in floor noise, with barge-in: "
                  "docs/VOICE_PACK_LIVE_RESULTS.md.\n",
                  "| # | Machine: fault | Lang | Final state | Result | Checks |", "|---|---|---|---|---|---|"]
        for r in all_results["voicepack"]:
            lines.append(f"| {r['id']} | {r['title']} | {r['lang']} | {r['final_state'] or 'no WO (asked which machine)'} | "
                         f"{'✅ pass' if r['passed'] else '❌ fail'} | {_failed(r) or 'all ' + str(len(r['checks']))} |")
        lines.append("")
    if "canonical" in all_results:
        lines += ["## Canonical 20 scenarios\n", "| # | Scenario | Speaker | Lang | Final state | Result | Checks |",
                  "|---|---|---|---|---|---|---|"]
        for r in all_results["canonical"]:
            lines.append(f"| {r['id']} | {r['title']} | {r['speaker'].replace('usr_', '')} | {r['lang']} | {r['final_state'] or '—'} | "
                         f"{'✅ pass' if r['passed'] else '❌ fail'} | {_failed(r) or 'all ' + str(len(r['checks']))} |")
        lines.append("")
    lines.append("## Conversations\n")
    for rs in all_results.values():
        for r in rs:
            lines.append(f"### {r['id']}. {r['title']} ({r['speaker'].replace('usr_', '')}, {r['lang']})\n")
            lines += [f"- {c}" for c in r["conversation"]]
            if r["violations"]:
                lines.append(f"- ⚠️ violations: {r['violations']}")
            lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", choices=["offline", "gemini"], default="offline")
    ap.add_argument("--suite", choices=["all", "canonical", "matrix", "voicepack"], default="all")
    ap.add_argument("--out", default=None, help="report path (default docs/SCENARIO_RESULTS.md or docs/SCENARIO_RESULTS_GEMINI.md)")
    ap.add_argument("--ids", default="", help="comma-separated scenario ids to run (e.g. 18,19,20 or VP-S01)")
    args = ap.parse_args()
    if args.agent == "gemini":
        from app.config import get_settings

        if not get_settings().gemini_enabled:
            raise SystemExit("--agent gemini needs GEMINI_API_KEY (or Vertex settings) in backend/.env")
    res = run_all(args.suite, args.agent, progress=args.agent != "offline",
                  ids={i.strip() for i in args.ids.split(",") if i.strip()} or None)
    default = "SCENARIO_RESULTS.md" if args.agent == "offline" else "SCENARIO_RESULTS_GEMINI.md"
    out = Path(args.out) if args.out else Path(__file__).resolve().parents[3] / "docs" / default
    write_report(res, out, args.agent)
    for name, rs in res.items():
        for r in rs:
            print(("PASS " if r["passed"] else "FAIL ") + f"{name:9} {str(r['id']):>7} {r['title'][:70]}  {'' if r['passed'] else _failed(r)}")
    n, ok, wrong = summary([r for rs in res.values() for r in rs])
    print(f"{ok}/{n} passed, runs with wrong/illegitimate writes: {wrong} -> {out}")
