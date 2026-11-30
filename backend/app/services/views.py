"""Read models assembled for the UI and the agent (no writes)."""
from __future__ import annotations

from app.core.context import Actor, Tenant
from app.core.permissions import Role
from app.core.util import minutes_between, now_iso
from app.domain.state_machine import OPEN_STATES, STATE_LABELS, WOState
from app.services import knowledge


def visible_work_orders(t: Tenant, actor: Actor, filters: list | None = None, limit: int = 200) -> list[dict]:
    rows = t.list("work_orders", filters or [], order_by="reported_at", desc=True, limit=limit)
    if actor.can("workorder.read_all"):
        return rows
    if actor.role == Role.SUPERVISOR.value:
        return [w for w in rows if not actor.line_ids or w["line_id"] in actor.line_ids]
    return [w for w in rows if actor.user_id in (w.get("reported_by"), w.get("assigned_to")) or w["line_id"] in actor.line_ids]


def decorate(wo: dict) -> dict:
    end = wo.get("restart", {}).get("at") if wo.get("restart") else None
    live = wo.get("downtime_minutes")
    if live is None and wo["state"] in {s.value for s in OPEN_STATES}:
        live = minutes_between(wo["reported_at"], now_iso())
    elif live is None and end:
        live = minutes_between(wo["reported_at"], end)
    return {**wo, "state_label": STATE_LABELS[WOState(wo["state"])], "downtime_so_far_minutes": live,
            "is_open": wo["state"] in {s.value for s in OPEN_STATES}}


def workflow_snapshot(t: Tenant, wo_id: str | None) -> dict:
    if not wo_id:
        return {"work_order": None}
    wo = t.find("work_orders", wo_id)
    if not wo:
        return {"work_order": None}
    asset = t.find("assets", wo["asset_id"])
    history = knowledge.asset_history(t, wo["asset_id"], limit=3)
    proposal = t.find("proposals", wo["active_proposal_id"]) if wo.get("active_proposal_id") else None
    approvals = [t.find("approval_requests", a) for a in wo.get("approval_request_ids", [])]
    prs = [t.find("purchase_requests", p) for p in wo.get("purchase_request_ids", [])]
    res = [t.find("reservations", r) for r in wo.get("reservation_ids", [])]
    return {
        "work_order": decorate(wo),
        "asset": asset,
        "history": history["records"],
        "diagnosis": wo.get("diagnosis"),
        "inventory": wo.get("inventory_check"),
        "inventory_mismatch": wo.get("inventory_mismatch"),
        "proposal": proposal,
        "approval": next((a for a in reversed(approvals) if a), None),
        "purchase_requests": [p for p in prs if p],
        "reservations": [r for r in res if r],
    }
