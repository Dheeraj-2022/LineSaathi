"""Plant-measured baseline: replaces third-party (US) survey figures with the plant's own numbers.

The submission quoted a US vendor survey (share of critical assets that depend on one person,
CMMS usage, technicians losing an hour or more to approvals). Those numbers do not describe an Indian
plant. This module measures the same quantities from data the plant already has:

* **Before**: the breakdown register most Indian plants keep in a notebook or Excel sheet, exported to
  CSV and imported here (``import_register``). A 4-week baseline is the pilot protocol.
* **With LineSaathi**: the work orders, approvals and maintenance records committed through the write gate.

Nothing here is estimated or defaulted: a metric with no data is ``None`` and the UI shows "not measured".
Every figure carries its sample size, and samples below ``MIN_SAMPLE`` are flagged.
"""
from __future__ import annotations

import csv
import hashlib
import io
import re
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from app.core.context import Actor, Tenant
from app.core.errors import Conflict, ValidationFailed
from app.core.util import minutes_between, new_id, now_iso
from app.db.store import DocumentStore
from app.services.admin import _audited
from app.services.language import compact_code, normalize

IST = timezone(timedelta(hours=5, minutes=30))
MIN_SAMPLE = 20
LONG_WAIT_MIN = 60
SINGLE_PERSON_SHARE = 0.8
BATCH = 400

# accepted column names (lower-case, spaces/underscores ignored) -> canonical field
COLUMNS = {
    "date": "date", "breakdowndate": "date", "dt": "date",
    "machine": "machine", "asset": "machine", "assetcode": "machine", "machinecode": "machine", "equipment": "machine",
    "line": "line",
    "reportedat": "reported_at", "reportedtime": "reported_at", "breakdowntime": "reported_at", "stoppedat": "reported_at", "timeofbreakdown": "reported_at",
    "partsecuredat": "part_secured_at", "spareavailableat": "part_secured_at", "spareissuedat": "part_secured_at", "partreceivedat": "part_secured_at",
    "approvalneeded": "approval_needed", "approvalrequired": "approval_needed",
    "approvalrequestedat": "approval_requested_at", "approvalaskedat": "approval_requested_at",
    "approvedat": "approved_at", "approvaltime": "approved_at",
    "approvedby": "approved_by", "approvalchannel": "approval_channel", "approvalmode": "approval_channel",
    "restartedat": "restarted_at", "restarttime": "restarted_at", "machinestartedat": "restarted_at", "resumedat": "restarted_at",
    "fixedby": "fixed_by", "technician": "fixed_by", "attendedby": "fixed_by", "doneby": "fixed_by",
    "cause": "cause", "rootcause": "cause", "action": "action", "actiontaken": "action", "workdone": "action",
    "parts": "parts", "partsused": "parts", "sparesused": "parts", "cost": "cost", "amount": "cost",
    "recordedincmms": "recorded_in_cmms", "enteredinsystem": "recorded_in_cmms", "incmms": "recorded_in_cmms",
}
UNRECORDED_CHANNELS = {"verbal", "phone", "call", "whatsapp", "in person", "oral", "verbal/phone"}
YES = {"y", "yes", "true", "1", "haan", "ha"}
NO = {"n", "no", "false", "0", "nahi"}


# ------------------------------------------------------------------ parsing
def _key(h: str) -> str:
    return re.sub(r"[\s_\-./()]", "", (h or "").strip().lower())


def _parse_date(s: str) -> datetime | None:
    s = (s or "").strip()
    if not s:
        return None
    # Indian registers write day first (14/10/2026, 14-10-26); ISO dates are also accepted
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d/%m/%y", "%d-%m-%y", "%d %b %Y", "%d-%b-%Y", "%d %B %Y", "%d-%b-%y"):
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=IST)
        except ValueError:
            continue
    return None


def _parse_time(s: str, day: datetime) -> datetime | None:
    s = (s or "").strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%d/%m/%Y %H:%M", "%d-%m-%Y %H:%M"):
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=IST)
        except ValueError:
            continue
    m = re.fullmatch(r"(\d{1,2})[:.](\d{2})\s*([ap]\.?m\.?)?", s.lower())
    if not m:
        return None
    h, mi = int(m.group(1)), int(m.group(2))
    if m.group(3):
        h = h % 12 + (12 if m.group(3).startswith("p") else 0)
    if h > 23 or mi > 59:
        return None
    return day.replace(hour=h, minute=mi)


def _after(t: datetime | None, ref: datetime | None) -> datetime | None:
    """Register times are clock times; a restart at 01:05 after a 22:41 report is the next day."""
    if t and ref and t < ref:
        t += timedelta(days=1 + (ref - t).days)
    return t


def _flag(s: str) -> bool | None:
    v = (s or "").strip().lower()
    return True if v in YES else False if v in NO else None


def parse_register(text: str, assets: list[dict]) -> tuple[list[dict], list[str]]:
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValidationFailed("The register CSV has no header row")
    mapping = {h: COLUMNS[_key(h)] for h in reader.fieldnames if h and _key(h) in COLUMNS}
    have = set(mapping.values())
    if not {"date", "machine", "reported_at", "restarted_at"} <= have:
        missing = {"date", "machine", "reported_at", "restarted_at"} - have
        raise ValidationFailed(f"Register is missing required column(s): {', '.join(sorted(missing))}. "
                               "See docs/templates/breakdown_register_template.csv")
    by_code = {compact_code(a["code"]): a for a in assets}
    rows, errors = [], []
    for i, raw in enumerate(reader, start=2):
        r = {mapping[k]: (v or "").strip() for k, v in raw.items() if k in mapping}
        if not any(r.values()):
            continue
        day = _parse_date(r.get("date", ""))
        if not day:
            errors.append(f"Row {i}: date '{r.get('date')}' not understood (use DD/MM/YYYY or YYYY-MM-DD)")
            continue
        reported = _parse_time(r.get("reported_at", ""), day)
        restarted = _after(_parse_time(r.get("restarted_at", ""), day), reported)
        if not reported or not restarted:
            errors.append(f"Row {i}: reported_at and restarted_at must be times like 22:41")
            continue
        secured = _after(_parse_time(r.get("part_secured_at", ""), day), reported)
        asked = _after(_parse_time(r.get("approval_requested_at", ""), day), reported)
        approved = _after(_parse_time(r.get("approved_at", ""), day), asked or reported)
        machine = r.get("machine", "")
        asset = by_code.get(compact_code(machine)) or next(
            (a for a in assets if normalize(machine) and normalize(machine) in {normalize(x) for x in [a["name"], *a.get("aliases", [])]}), None)
        channel = (r.get("approval_channel") or "").strip().lower()
        needed = _flag(r.get("approval_needed", ""))
        if needed is None:
            needed = bool(approved or asked or channel)
        try:
            cost = float(re.sub(r"[^\d.]", "", r["cost"])) if r.get("cost") else None
        except ValueError:
            cost = None
        rows.append({
            "date": day.date().isoformat(), "machine": machine, "asset_id": (asset or {}).get("id"), "asset_code": (asset or {}).get("code"),
            "line": r.get("line") or None, "reported_at": reported.isoformat(), "restarted_at": restarted.isoformat(),
            "part_secured_at": secured.isoformat() if secured else None,
            "approval_requested_at": asked.isoformat() if asked else None, "approved_at": approved.isoformat() if approved else None,
            "approval_needed": needed, "approval_channel": channel or None, "approved_by": r.get("approved_by") or None,
            "fixed_by": r.get("fixed_by") or None, "cause": r.get("cause") or None, "action": r.get("action") or None,
            "parts": r.get("parts") or None, "cost": cost, "recorded_in_cmms": _flag(r.get("recorded_in_cmms", "")),
            "downtime_minutes": minutes_between(reported.isoformat(), restarted.isoformat()),
        })
    return rows, errors


def import_register(store: DocumentStore, actor: Actor, *, filename: str, text: str, label: str = "") -> dict:
    actor.require("admin.manage")
    t = Tenant(store, actor.org_id)
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if t.first("baseline_imports", [("sha256", "==", sha), ("status", "==", "ready")]):
        raise Conflict("This register file has already been imported")
    rows, errors = parse_register(text, t.list("assets"))
    if not rows:
        raise ValidationFailed("No usable rows in the register. " + ("; ".join(errors[:5]) if errors else ""))
    imp_id = new_id("bli_")
    dates = sorted(r["date"] for r in rows)
    meta = {"org_id": actor.org_id, "filename": filename, "label": label or filename, "sha256": sha, "rows": len(rows),
            "rejected_rows": len(errors), "errors": errors[:50], "period_start": dates[0], "period_end": dates[-1],
            "unmatched_machines": sorted({r["machine"] for r in rows if not r["asset_id"]})[:50],
            "imported_by": actor.user_id, "imported_by_name": actor.name, "imported_at": now_iso(), "status": "importing"}
    _audited(store, actor, actor.org_id, lambda txn: txn.create("baseline_imports", imp_id, meta), "baseline.import_started",
             "baseline_import", imp_id, f"Breakdown register '{meta['label']}' import started ({len(rows)} rows)")
    for i in range(0, len(rows), BATCH):
        def write(txn, batch=rows[i:i + BATCH], start=i):
            for j, r in enumerate(batch):
                txn.create("baseline_breakdowns", f"{imp_id}_{start + j:05d}", {**r, "org_id": actor.org_id, "import_id": imp_id})

        store.transaction(write)
    _audited(store, actor, actor.org_id, lambda txn: txn.update("baseline_imports", imp_id, {"status": "ready"}),
             "baseline.imported", "baseline_import", imp_id,
             f"Breakdown register imported: {len(rows)} breakdowns {dates[0]} to {dates[-1]}, {len(errors)} rows rejected")
    return {**meta, "status": "ready", "id": imp_id}


# ------------------------------------------------------------------ metrics
def _dist(values: list[float]) -> dict:
    values = sorted(v for v in values if v is not None)
    if not values:
        return {"n": 0, "median": None, "p75": None, "mean": None}
    p75 = values[min(len(values) - 1, int(round(0.75 * (len(values) - 1))))]
    return {"n": len(values), "median": round(statistics.median(values)), "p75": round(p75), "mean": round(statistics.fmean(values))}


def _share(num: int, den: int) -> dict:
    return {"numerator": num, "denominator": den, "pct": round(100 * num / den) if den else None}


def knowledge_concentration(repairs: list[tuple[str, str]], critical: set[str]) -> dict:
    """Critical assets whose recorded repairs were (almost) all done by one person.

    ``repairs`` is (asset_id, technician). An asset counts when it has >= 2 recorded repairs and one person
    did >= 80% of them. This is the plant's own version of "critical assets that depend on one person's knowledge".
    """
    per: dict[str, Counter] = defaultdict(Counter)
    for aid, tech in repairs:
        if aid in critical and tech:
            per[aid][normalize(tech)] += 1
    eligible = {a: c for a, c in per.items() if sum(c.values()) >= 2}
    dependent = [a for a, c in eligible.items() if c.most_common(1)[0][1] / sum(c.values()) >= SINGLE_PERSON_SHARE]
    return {**_share(len(dependent), len(eligible)), "asset_ids": sorted(dependent),
            "critical_assets": len(critical), "critical_assets_without_two_repairs": len(critical) - len(eligible)}


def register_metrics(rows: list[dict]) -> dict:
    approvals = [r for r in rows if r.get("approval_needed")]
    waits = [minutes_between(r.get("approval_requested_at") or r["reported_at"], r["approved_at"]) for r in approvals if r.get("approved_at")]
    complete = [r for r in rows if r.get("cause") and r.get("action") and r.get("parts") is not None and r.get("restarted_at")]
    recorded = [r for r in rows if r.get("recorded_in_cmms") is not None]
    unrecorded_approvals = [r for r in approvals if (r.get("approval_channel") or "") in UNRECORDED_CHANNELS or not r.get("approval_channel")]
    return {
        "breakdowns": len(rows),
        "downtime_minutes": _dist([r["downtime_minutes"] for r in rows]),
        "coordination_minutes": _dist([minutes_between(r["reported_at"], r["part_secured_at"]) for r in rows if r.get("part_secured_at")]),
        "approval_wait_minutes": _dist(waits),
        "approval_wait_over_1h": _share(sum(w >= LONG_WAIT_MIN for w in waits), len(waits)),
        "approvals_without_record": _share(len(unrecorded_approvals), len(approvals)),
        "record_completeness": _share(len(complete), len(rows)),
        "recorded_in_system": _share(sum(1 for r in recorded if r["recorded_in_cmms"]), len(recorded)),
    }


def linesaathi_metrics(t: Tenant, since: str | None = None) -> dict:
    wos = [w for w in t.list("work_orders") if not since or w["reported_at"] >= since]
    closed = [w for w in wos if w["state"] == "CLOSED"]

    def secured_at(w: dict) -> str | None:
        for h in w.get("state_history", []):
            if h["to"] in ("EXECUTED", "RESTART_PENDING"):
                return h["at"]
        return None

    appr = [a for a in t.list("approval_requests") if (not since or a["created_at"] >= since) and a.get("decided_at")]
    waits = [minutes_between(a["created_at"], a["decided_at"]) for a in appr]
    complete = [w for w in closed if all((w.get("completion") or {}).get(k) for k in ("cause_code", "action_taken"))
                and (w.get("completion") or {}).get("parts_consumed") is not None and (w.get("restart") or {}).get("confirmed")]
    return {
        "breakdowns": len(wos),
        "downtime_minutes": _dist([w["downtime_minutes"] for w in closed if w.get("downtime_minutes") is not None]),
        "coordination_minutes": _dist([minutes_between(w["reported_at"], s) for w in wos if (s := secured_at(w))]),
        "approval_wait_minutes": _dist(waits),
        "approval_wait_over_1h": _share(sum(w >= LONG_WAIT_MIN for w in waits), len(waits)),
        # every LineSaathi approval is a recorded in-app decision by construction (write gate)
        "approvals_without_record": _share(0, len(appr)),
        "record_completeness": _share(len(complete), len(closed)),
        "recorded_in_system": _share(len(wos), len(wos)),
    }


def baseline_report(t: Tenant) -> dict:
    org = t.store.get("organizations", t.org_id) or {}
    imports = [i for i in t.list("baseline_imports", order_by="imported_at") if i.get("status") == "ready"]
    ready_ids = {i["id"] for i in imports}
    rows = [r for r in t.list("baseline_breakdowns") if r.get("import_id") in ready_ids]
    assets = t.list("assets")
    critical = {a["id"] for a in assets if a.get("criticality") in ("high", "critical")}
    before = register_metrics(rows) if rows else None
    if before is not None:
        before["knowledge_concentration"] = knowledge_concentration([(r["asset_id"], r.get("fixed_by")) for r in rows if r.get("asset_id")], critical)
    after = linesaathi_metrics(t)
    after["knowledge_concentration"] = knowledge_concentration(
        [(r["asset_id"], r.get("technician_name")) for r in t.list("maintenance_records") if r.get("source") == "linesaathi"], critical)
    warnings = []
    if org.get("demo_data"):
        warnings.append("This organisation holds DEMO data. These figures are illustrative and are not evidence from a plant.")
    if not rows:
        warnings.append("No breakdown register imported yet: the 'before' column is not measured. Import 4 weeks of the plant's register.")
    elif len(rows) < MIN_SAMPLE:
        warnings.append(f"Baseline has only {len(rows)} breakdowns (< {MIN_SAMPLE}); treat medians as indicative.")
    if after["breakdowns"] < MIN_SAMPLE:
        warnings.append(f"Only {after['breakdowns']} LineSaathi work orders so far (< {MIN_SAMPLE}).")
    return {
        "source": {"demo_data": bool(org.get("demo_data")), "imports": [{k: i.get(k) for k in (
            "id", "label", "filename", "rows", "rejected_rows", "period_start", "period_end", "imported_by_name", "imported_at",
            "unmatched_machines")} for i in imports]},
        "before": before, "with_linesaathi": after, "warnings": warnings,
        "definitions": {
            "coordination_minutes": "Report -> spare in hand or purchase request raised (register: part_secured_at; LineSaathi: first EXECUTED / RESTART_PENDING)",
            "approval_wait_minutes": "Approval asked (or breakdown reported) -> approved",
            "approval_wait_over_1h": f"Share of approvals that took {LONG_WAIT_MIN} minutes or more",
            "approvals_without_record": "Approvals given verbally, by phone or WhatsApp, or with no channel recorded",
            "record_completeness": "Breakdowns with cause, action, parts and restart time recorded",
            "recorded_in_system": "Breakdowns entered in a CMMS / system of record",
            "knowledge_concentration": f"Critical assets with >= 2 recorded repairs where one person did >= {int(SINGLE_PERSON_SHARE * 100)}%",
        },
    }

