"""Maintenance KPIs computed from committed records."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import timedelta

from app.core.context import Tenant
from app.core.util import minutes_between, now, now_iso, parse_iso
from app.domain.state_machine import OPEN_STATES


def kpis(t: Tenant, days: int = 90) -> dict:
    since = (now() - timedelta(days=days)).isoformat(timespec="milliseconds")
    wos = t.list("work_orders")
    records = [r for r in t.list("maintenance_records") if r["date"] >= since]
    open_states = {s.value for s in OPEN_STATES}
    open_wos = [w for w in wos if w["state"] in open_states]
    closed = [w for w in wos if w["state"] == "CLOSED" and (w.get("closed_at") or "") >= since]
    approvals = t.list("approval_requests")
    decided = [a for a in approvals if a.get("decided_at") and a["created_at"] >= since]
    turnaround = [minutes_between(a["created_at"], a["decided_at"]) for a in decided]
    assets = {a["id"]: a for a in t.list("assets")}
    lines = {l["id"]: l for l in t.list("lines")}

    downtime_by_line: dict[str, int] = defaultdict(int)
    for r in records:
        a = assets.get(r["asset_id"])
        if a:
            downtime_by_line[lines.get(a["line_id"], {}).get("name", "?")] += int(r.get("downtime_minutes") or 0)
    for w in open_wos:
        downtime_by_line[w["line_name"]] += minutes_between(w["reported_at"], now_iso())

    per_asset = Counter(r["asset_id"] for r in records)
    repeat = []
    for aid, n in per_asset.most_common():
        if n < 2:
            break
        causes = Counter(r.get("cause_text") for r in records if r["asset_id"] == aid)
        a = assets.get(aid, {})
        repeat.append({"asset_id": aid, "asset_code": a.get("code"), "asset_name": a.get("name"),
                       "line": lines.get(a.get("line_id"), {}).get("name"), "failures": n,
                       "top_cause": causes.most_common(1)[0][0] if causes else None})

    by_cause = Counter(r.get("cause_text") or r.get("cause_code") for r in records)
    weekly: dict[str, dict] = {}
    for r in records:
        d = parse_iso(r["date"])
        wk = (d - timedelta(days=d.weekday())).date().isoformat()
        e = weekly.setdefault(wk, {"week": wk, "breakdowns": 0, "downtime_minutes": 0})
        e["breakdowns"] += 1
        e["downtime_minutes"] += int(r.get("downtime_minutes") or 0)
    # every week in the period appears, including weeks with no breakdowns
    start = (now() - timedelta(days=days)).date()
    wk = start - timedelta(days=start.weekday())
    while wk <= now().date():
        weekly.setdefault(wk.isoformat(), {"week": wk.isoformat(), "breakdowns": 0, "downtime_minutes": 0})
        wk += timedelta(days=7)
    mttr_vals =[int(r.get("downtime_minutes") or 0) for r in records if r.get("downtime_minutes")]
    complete = [w for w in closed if all((w.get("completion") or {}).get(k) for k in ("cause_code", "action_taken"))
                and (w.get("restart") or {}).get("confirmed")]
    return {
        "period_days": days,
        "open_work_orders": len(open_wos),
        "active_breakdowns": len([w for w in open_wos if w["state"] not in ("VERIFIED",)]),
        "pending_approvals": len([a for a in approvals if a["status"] == "pending"]),
        "breakdowns": len(records),
        "closed_work_orders": len(closed),
        "mttr_minutes": round(sum(mttr_vals) / len(mttr_vals)) if mttr_vals else None,
        "total_downtime_minutes": sum(mttr_vals),
        "approval_turnaround_minutes": round(sum(turnaround) / len(turnaround)) if turnaround else None,
        "record_completeness_pct": round(100 * len(complete) / len(closed)) if closed else None,
        "downtime_by_line": [{"line": k, "minutes": v} for k, v in sorted(downtime_by_line.items())],
        "repeat_failures": repeat[:10],
        "by_cause": [{"cause": k, "count": v} for k, v in by_cause.most_common(8)],
        "weekly": sorted(weekly.values(), key=lambda x: x["week"]),
        "stock_mismatches": len(t.list("inventory", [("mismatch_flag", "==", True)])),
        "shortages": len([i for i in t.list("inventory") if float(i["on_hand"]) - float(i.get("reserved", 0)) <= float(i.get("reorder_level", 0))]),
    }
