"""Deterministic write gate - the only code path that changes a system of record.

    Gemini proposes. This module validates and commits. Humans approve above their limits.

Every public operation follows the same pipeline:

1. **Authorise**  - role permission + record-level access (org, line, ownership).
2. **Validate**   - every identifier (asset, part, cause code, supplier) is looked up
                    in the database; amounts are computed here, never taken from the model.
3. **State**      - the work-order state machine must allow the transition.
4. **Limit**      - spend is compared with the actor's configured approval limit.
5. **Idempotency**- a repeated key returns the first result without re-executing.
6. **Commit**     - one transaction writes the change *and* its audit events.
7. **Verify**     - the committed state is re-read and checked.
8. **Notify**     - real-time events + optional Google Chat card.
"""
from __future__ import annotations

import logging
from typing import Any, Callable

from app.adapters.base import get_cmms, get_erp
from app.adapters.google_chat import send_approval_card
from app.core.context import Actor, Tenant, effective_limit
from app.core.errors import (Conflict, Forbidden, InvalidTransition, LimitExceeded, NotFound, ValidationFailed,
                             VerificationFailed)
from app.core.permissions import APPROVAL_CHAIN, ROLE_LABELS, Role
from app.core.util import inr, minutes_between, new_id, now_iso, stable_hash
from app.db.store import DocumentStore, Txn
from app.domain.state_machine import OPEN_STATES, WOState, assert_transition, can_transition
from app.services import knowledge
from app.services.audit import UnitOfWork, publish_sinks
from app.services.events import hub
from app.services.language import readback_code
from app.services.safety import RESTART_CONFIRMATION

log = logging.getLogger("linesaathi.gate")
S = WOState
MAX_QTY = 50


def _move(wo: dict, target: WOState, actor: Actor | None, reason: str) -> None:
    assert_transition(wo["state"], target.value)
    wo.setdefault("state_history", []).append(
        {"from": wo["state"], "to": target.value, "at": now_iso(), "by": actor.name if actor else "system", "reason": reason})
    wo["state"] = target.value
    wo["updated_at"] = now_iso()


def _qty(q: Any) -> int:
    try:
        qi = int(q)
    except (TypeError, ValueError) as e:
        raise ValidationFailed(f"Quantity '{q}' is not a whole number") from e
    if qi <= 0 or qi > MAX_QTY or qi != float(q):
        raise ValidationFailed(f"Quantity must be a whole number between 1 and {MAX_QTY}")
    return qi


class WriteGate:
    def __init__(self, store: DocumentStore):
        self.store = store

    # ------------------------------------------------------------------ plumbing
    def _tenant(self, actor: Actor) -> Tenant:
        return Tenant(self.store, actor.org_id)

    def _run(self, actor: Actor, op: str, body: Callable[[Txn, UnitOfWork], dict], idem_key: str | None = None) -> dict:
        """Run ``body`` in a transaction with audit + idempotency. Returns the stored result."""
        idem_id = stable_hash(actor.org_id, actor.user_id, op, idem_key)[:40] if idem_key else None

        def txn_fn(txn: Txn):
            if idem_id:
                prior = txn.get("idempotency_keys", idem_id)
                if prior:
                    return {**prior["result"], "idempotent_replay": True}, []
            uow = UnitOfWork(txn, actor.org_id)
            result = body(txn, uow)
            uow.flush()
            if idem_id:
                txn.create("idempotency_keys", idem_id, {"org_id": actor.org_id, "op": op, "actor_id": actor.user_id,
                                                         "created_at": now_iso(), "result": result})
            return result, uow.events

        result, events = self.store.transaction(txn_fn)
        publish_sinks(events)
        return result

    def _verify(self, collection: str, doc_id: str, expect: dict) -> dict:
        doc = self.store.get(collection, doc_id)
        if doc is None:
            raise VerificationFailed(f"Post-write verification failed: {collection}/{doc_id} missing")
        for k, v in expect.items():
            if doc.get(k) != v:
                raise VerificationFailed(f"Post-write verification failed: {collection}/{doc_id}.{k}={doc.get(k)!r}, expected {v!r}")
        return doc

    def _wo_access(self, actor: Actor, wo: dict, *, write: bool) -> None:
        if wo.get("org_id") != actor.org_id:
            raise NotFound("Work order not found")
        if actor.role in (Role.MAINTENANCE_HEAD.value, Role.PLANT_ADMIN.value):
            if write and not actor.can("workorder.execute"):
                raise Forbidden(f"{actor.role_label} cannot execute shop-floor actions on a work order")
            return
        on_line = not actor.line_ids or wo["line_id"] in actor.line_ids
        mine = actor.user_id in (wo.get("reported_by"), wo.get("assigned_to"))
        if actor.role == Role.TECHNICIAN.value and not (mine or on_line):
            raise Forbidden("This work order is not assigned to you or your line")
        if actor.role == Role.SUPERVISOR.value and not on_line:
            raise Forbidden("This work order is outside the lines you supervise")

    def _notify(self, txn: Txn, org_id: str, user_ids: list[str], kind: str, title: str, body: str, link: str) -> None:
        for uid in user_ids:
            nid = new_id("ntf_")
            txn.create("notifications", nid, {"org_id": org_id, "user_id": uid, "kind": kind, "title": title, "body": body,
                                              "link": link, "read": False, "created_at": now_iso()})

    def _emit(self, org_id: str, kind: str, wo: dict | None = None, user_ids: list[str] | None = None, **extra) -> None:
        hub.publish(org_id, {"type": kind, "work_order_id": wo["id"] if wo else None,
                             "work_order_number": wo["number"] if wo else None, "state": wo["state"] if wo else None,
                             "user_ids": user_ids or [], **extra})

    # ------------------------------------------------------------------ 1. open
    def open_work_order(self, actor: Actor, *, asset_id: str, symptoms: str, reported_text: str = "", language: str = "hi",
                        severity: str = "high", session_id: str | None = None, idem_key: str | None = None,
                        safety_hold: dict | None = None) -> dict:
        actor.require("workorder.create")
        if not symptoms or len(symptoms.strip()) < 3:
            raise ValidationFailed("Describe the breakdown symptoms before opening a work order")
        if severity not in ("low", "medium", "high", "critical"):
            raise ValidationFailed("Severity must be low, medium, high or critical")
        t = self._tenant(actor)
        asset = t.get("assets", asset_id)
        if actor.role == Role.TECHNICIAN.value and actor.line_ids and asset["line_id"] not in actor.line_ids:
            raise Forbidden(f"{asset['code']} is not on a line you are assigned to")

        def body(txn: Txn, uow: UnitOfWork) -> dict:
            existing = t.tlist(txn, "work_orders", [("asset_id", "==", asset_id), ("state", "in", [s.value for s in OPEN_STATES])])
            counter = txn.get("counters", f"{actor.org_id}:wo")
            line = t.tget(txn, "lines", asset["line_id"])
            if existing:
                wo = existing[0]
                return {"work_order": wo, "existing": True}
            number = int((counter or {}).get("value", 1000)) + 1
            ts = now_iso()
            wo = {
                "org_id": actor.org_id, "number": f"WO-{number}", "asset_id": asset_id, "asset_code": asset["code"],
                "asset_name": asset["name"], "line_id": asset["line_id"], "line_name": line["name"],
                "factory_id": asset["factory_id"], "state": S.REPORTED.value, "symptoms": symptoms.strip(),
                "reported_text": reported_text, "language": language, "severity": severity, "reported_by": actor.user_id,
                "reported_by_name": actor.name, "assigned_to": actor.user_id, "assigned_to_name": actor.name,
                "reported_at": ts, "created_at": ts, "updated_at": ts, "session_id": session_id,
                "state_history": [{"from": None, "to": "REPORTED", "at": ts, "by": actor.name, "reason": "Breakdown reported"}],
                "diagnosis": None, "inventory_check": None, "active_proposal_id": None, "approval_request_ids": [],
                "purchase_request_ids": [], "reservation_ids": [], "restart": None, "completion": None,
                "downtime_minutes": None, "closed_at": None,
                "safety_hold": {**safety_hold, "at": ts} if safety_hold else None,
            }
            _move(wo, S.ASSET_IDENTIFIED, actor, f"Asset resolved to {asset['code']}")
            wo_id = f"wo_{actor.org_id}_{number}"
            wo["id"] = wo_id
            txn.create("work_orders", wo_id, wo)
            txn.set("counters", f"{actor.org_id}:wo", {"org_id": actor.org_id, "value": number})
            txn.update("assets", asset_id, {"status": "down", "down_since": ts, "open_work_order_id": wo_id})
            uow.audit("workorder.reported", actor=actor, entity_type="work_order", entity_id=wo_id, work_order_id=wo_id,
                      summary=f"Breakdown reported by voice ({actor.name}): {asset['code']} - {symptoms.strip()[:80]}",
                      details={"asset_code": asset["code"], "language": language, "severity": severity, "reported_text": reported_text})
            uow.audit("workorder.asset_identified", actor=None, entity_type="work_order", entity_id=wo_id, work_order_id=wo_id,
                      summary=f"Asset identified: {asset['code']} {asset['name']} ({line['name']})", details={"asset_id": asset_id})
            if safety_hold:
                uow.audit("workorder.safety_hold", actor=None, entity_type="work_order", entity_id=wo_id, work_order_id=wo_id,
                          summary=f"Safety hold: {'; '.join(safety_hold['titles'])}", details={"hazards": safety_hold["hazards"]})
            return {"work_order": wo, "existing": False}

        res = self._run(actor, "open_work_order", body, idem_key)
        wo = res["work_order"]
        if not res.get("existing") and not res.get("idempotent_replay"):
            self._verify("work_orders", wo["id"], {"state": S.ASSET_IDENTIFIED.value, "asset_id": asset_id})
            self._emit(actor.org_id, "workorder.created", wo)
        return res

    # ------------------------------------------------------------------ 2-4. workflow progress records
    def _progress(self, actor: Actor, wo_id: str, target: WOState, action: str, summary: str, patch: dict,
                  *, strict: bool, details: dict | None = None) -> dict:
        t = self._tenant(actor)

        def body(txn: Txn, uow: UnitOfWork) -> dict:
            wo = t.tget(txn, "work_orders", wo_id)
            self._wo_access(actor, wo, write=True)
            if not can_transition(wo["state"], target.value):
                if strict:
                    assert_transition(wo["state"], target.value)
                wo.update(patch)  # informational update only, state unchanged
            else:
                wo.update(patch)
                _move(wo, target, actor, summary)
            txn.set("work_orders", wo_id, wo)
            uow.audit(action, actor=actor, entity_type="work_order", entity_id=wo_id, work_order_id=wo_id, summary=summary,
                      details=details or {})
            return {"work_order": wo}

        res = self._run(actor, action, body)
        self._emit(actor.org_id, "workorder.updated", res["work_order"])
        return res

    def record_history_retrieved(self, actor: Actor, wo_id: str, record_ids: list[str]) -> dict:
        return self._progress(actor, wo_id, S.HISTORY_RETRIEVED, "workorder.history_retrieved",
                              f"Maintenance history retrieved ({len(record_ids)} records)",
                              {"history_record_ids": record_ids}, strict=False, details={"record_ids": record_ids})

    def record_diagnosis(self, actor: Actor, wo_id: str, *, cause_code: str, recommended_action: str,
                         part_numbers: list[str], confidence: float | None = None, evidence: list[str] | None = None,
                         proposed_by: str = "agent") -> dict:
        t = self._tenant(actor)
        wo = t.get("work_orders", wo_id)
        asset = t.get("assets", wo["asset_id"])
        cause = t.first("cause_codes", [("code", "==", cause_code.strip().upper())])
        if not cause:
            raise ValidationFailed(f"Cause code '{cause_code}' does not exist. Use a code from the cause-code list.")
        if cause.get("asset_types") and asset["type"] not in cause["asset_types"]:
            raise ValidationFailed(f"Cause code {cause['code']} does not apply to a {asset['type'].replace('_', ' ')}")
        parts = []
        for pn in part_numbers or []:
            p = knowledge.find_part(t, pn)
            if not p:
                raise ValidationFailed(f"Part '{pn}' is not in the spare-parts catalogue")
            if p["part_number"] not in asset.get("compatible_parts", []):
                raise ValidationFailed(f"Part {p['part_number']} is not compatible with {asset['code']}")
            parts.append(p["part_number"])
        diag = {"cause_code": cause["code"], "cause": cause["name"], "recommended_action": recommended_action or cause.get("recommended_action"),
                "part_numbers": parts, "confidence": confidence, "evidence": evidence or [], "proposed_by": proposed_by,
                "safety": cause.get("safety_note"), "at": now_iso()}
        return self._progress(actor, wo_id, S.DIAGNOSIS_PROPOSED, "workorder.diagnosis_proposed",
                              f"Diagnosis proposed: {cause['name']} -> {', '.join(parts) or 'no part'}", {"diagnosis": diag},
                              strict=False, details=diag)

    def record_inventory_check(self, actor: Actor, wo_id: str, part_number: str, quantity: int = 1) -> dict:
        t = self._tenant(actor)
        snap = knowledge.inventory_status(t, part_number, _qty(quantity))
        if not snap["found"]:
            raise ValidationFailed(snap["message"])
        snap["checked_at"] = now_iso()
        return {**self._progress(actor, wo_id, S.INVENTORY_CHECKED, "inventory.checked",
                                 f"Stock checked: {snap['part_number']} available {snap['available']:g} (need {snap['required_quantity']})",
                                 {"inventory_check": snap}, strict=False, details={"part_number": snap["part_number"], "available": snap["available"]}),
                "inventory": snap}

    # ------------------------------------------------------------------ stock mismatch
    def report_stock_mismatch(self, actor: Actor, *, part_number: str, physical_count: float, wo_id: str | None = None,
                              note: str = "") -> dict:
        actor.require("inventory.flag")
        t = self._tenant(actor)
        part = knowledge.find_part(t, part_number)
        if not part:
            raise ValidationFailed(f"Part '{part_number}' is not in the spare-parts catalogue")
        if physical_count is None or float(physical_count) < 0:
            raise ValidationFailed("Physical count must be zero or more")
        stores_users = [u["id"] for u in t.list("users") if u["role"] in (Role.SUPERVISOR.value, Role.MAINTENANCE_HEAD.value) and u.get("active", True)]

        def body(txn: Txn, uow: UnitOfWork) -> dict:
            rows = t.tlist(txn, "inventory", [("part_number", "==", part["part_number"])])
            wo = t.tget(txn, "work_orders", wo_id) if wo_id else None
            if not rows:
                raise ValidationFailed(f"{part['part_number']} has no stock record to compare against")
            row = sorted(rows, key=lambda r: -float(r["on_hand"]))[0]
            if float(row["on_hand"]) == float(physical_count):
                return {"mismatch": False, "inventory": row, "message": "Physical count matches the system record."}
            info = {"mismatch_flag": True, "physical_count": float(physical_count), "mismatch_reported_by": actor.name,
                    "mismatch_reported_at": now_iso(), "mismatch_note": note, "mismatch_work_order_id": wo_id}
            txn.update("inventory", row["id"], info)
            if wo:
                wo["inventory_mismatch"] = {"part_number": part["part_number"], "system_on_hand": row["on_hand"],
                                            "physical_count": float(physical_count), "at": now_iso()}
                txn.set("work_orders", wo["id"], wo)
            self._notify(txn, actor.org_id, stores_users, "inventory.mismatch", f"Stock mismatch: {part['part_number']}",
                         f"System shows {row['on_hand']:g} at {row['location']}, {actor.name} found {float(physical_count):g}.", "/inventory")
            uow.audit("inventory.mismatch_flagged", actor=actor, entity_type="inventory", entity_id=row["id"], work_order_id=wo_id,
                      summary=f"Stock mismatch flagged: {part['part_number']} system {row['on_hand']:g} vs physical {float(physical_count):g}",
                      details={"location": row["location"], "system_on_hand": row["on_hand"], "physical_count": float(physical_count)})
            return {"mismatch": True, "inventory": {**row, **info}}

        res = self._run(actor, "report_stock_mismatch", body)
        if res.get("mismatch"):
            hub.publish(actor.org_id, {"type": "inventory.mismatch", "part_number": part["part_number"], "user_ids": stores_users})
        return res

    def resolve_stock_count(self, actor: Actor, *, inventory_id: str, counted_quantity: float, note: str = "") -> dict:
        actor.require("inventory.manage")
        t = self._tenant(actor)
        if counted_quantity is None or float(counted_quantity) < 0:
            raise ValidationFailed("Counted quantity must be zero or more")

        def body(txn: Txn, uow: UnitOfWork) -> dict:
            row = t.tget(txn, "inventory", inventory_id)
            if float(counted_quantity) < float(row.get("reserved", 0)):
                raise ValidationFailed(f"Count {counted_quantity:g} is below the {row['reserved']:g} units already reserved")
            patch = {"on_hand": float(counted_quantity), "last_counted_at": now_iso(), "last_counted_by": actor.name,
                     "mismatch_flag": False, "physical_count": None}
            txn.update("inventory", inventory_id, patch)
            uow.audit("inventory.recounted", actor=actor, entity_type="inventory", entity_id=inventory_id,
                      summary=f"Stock recount {row['part_number']} @ {row['location']}: {row['on_hand']:g} -> {float(counted_quantity):g}",
                      details={"previous_on_hand": row["on_hand"], "counted": float(counted_quantity), "note": note})
            return {"inventory": {**row, **patch}}

        res = self._run(actor, "resolve_stock_count", body)
        self._verify("inventory", inventory_id, {"on_hand": float(counted_quantity), "mismatch_flag": False})
        return res

    # ------------------------------------------------------------------ approvals routing
    def find_approver(self, t: Tenant, amount: float, line_id: str, exclude: set[str]) -> tuple[dict | None, str]:
        org = self.store.get("organizations", t.org_id)
        users = [u for u in t.list("users") if u.get("active", True) and u["role"] in APPROVAL_CHAIN and u["id"] not in exclude]
        for role in APPROVAL_CHAIN:
            eligible = [u for u in users if u["role"] == role and effective_limit(u, org) >= amount]
            if eligible:
                eligible.sort(key=lambda u: (0 if (not u.get("line_ids") or line_id in u["line_ids"]) else 1, effective_limit(u, org)))
                return eligible[0], role
        return None, ""

    def _line_supervisor_limit(self, t: Tenant, line_id: str) -> float | None:
        org = self.store.get("organizations", t.org_id)
        sups = [u for u in t.list("users", [("role", "==", Role.SUPERVISOR.value)]) if u.get("active", True)
                and (not u.get("line_ids") or line_id in u["line_ids"])]
        return max((effective_limit(u, org) for u in sups), default=None)

    # ------------------------------------------------------------------ proposals
    def create_proposal(self, actor: Actor, wo_id: str, kind: str, params: dict, *, session_id: str | None = None,
                        proposed_by: str = "agent", language: str = "en") -> dict:
        actor.require("workorder.execute")
        t = self._tenant(actor)
        wo = t.get("work_orders", wo_id)
        self._wo_access(actor, wo, write=True)
        if wo["state"] not in {s.value for s in OPEN_STATES}:
            raise InvalidTransition(f"{wo['number']} is {wo['state']}; no new actions can be proposed")
        if wo["state"] in (S.APPROVAL_PENDING.value, S.EXECUTION_PENDING.value, S.APPROVED.value):
            raise Conflict(f"{wo['number']} is {wo['state'].replace('_', ' ').lower()}; wait for it to finish before proposing another action")
        asset = t.get("assets", wo["asset_id"])
        payload: dict[str, Any]
        requires_approval = False
        approver: dict | None = None

        if kind in ("reserve_part", "purchase_request"):
            part = knowledge.find_part(t, str(params.get("part_number", "")))
            if not part:
                raise ValidationFailed(f"Part '{params.get('part_number')}' is not in the spare-parts catalogue")
            if part["part_number"] not in asset.get("compatible_parts", []):
                raise ValidationFailed(f"Part {part['part_number']} is not compatible with {asset['code']}")
            q = _qty(params.get("quantity", 1))
            inv = knowledge.inventory_status(t, part["part_number"], q)
            target = S.ACTION_AWAITING_CONFIRMATION
            assert_transition(wo["state"], target.value)
            digits = readback_code(part["part_number"], language)
            if kind == "reserve_part":
                if inv["available"] < q:
                    raise ValidationFailed(f"Only {inv['available']:g} of {part['part_number']} available; propose a purchase request instead",
                                           code="insufficient_stock")
                loc = next(l for l in inv["locations"] if l["available"] > 0)
                payload = {"part_number": part["part_number"], "part_name": part["name"], "quantity": q, "location": loc["location"],
                           "inventory_id": loc["inventory_id"], "last_counted_at": loc["last_counted_at"]}
                readback = f"Reserve {part['name']} {part['part_number']} ({digits}), quantity {q}, from {loc['location']}."
            else:
                if inv["available"] >= q:
                    raise ValidationFailed(f"{part['part_number']} is in stock ({inv['available']:g} available). Reserve it instead of purchasing.",
                                           code="stock_available")
                suppliers = part.get("suppliers", [])
                if not suppliers:
                    raise ValidationFailed(f"No approved supplier is configured for {part['part_number']}")
                want = str(params.get("supplier") or "").lower().strip()
                sup = None
                if want:
                    sup = next((s for s in suppliers if want in s["name"].lower() or want in s.get("type", "")), None)
                    if not sup:
                        raise ValidationFailed(f"Supplier '{params.get('supplier')}' is not an approved supplier for {part['part_number']}")
                if not sup:  # breakdown: fastest delivery first, then price
                    sup = sorted(suppliers, key=lambda s: (s.get("lead_time_days", 99), s["price"]))[0]
                amount = round(float(sup["price"]) * q, 2)
                payload = {"part_number": part["part_number"], "part_name": part["name"], "quantity": q, "supplier": sup["name"],
                           "supplier_type": sup.get("type"), "unit_price": float(sup["price"]), "amount": amount,
                           "lead_time_days": sup.get("lead_time_days"), "heard": params.get("heard") or ""}
                requires_approval = amount > actor.approval_limit
                if requires_approval:
                    approver, role = self.find_approver(t, amount, wo["line_id"], exclude={actor.user_id})
                    if not approver:
                        raise ValidationFailed(f"No approver in this organisation has a limit of {inr(amount)} or more. Ask the plant admin to configure limits.",
                                               code="no_approver")
                    sup_limit = self._line_supervisor_limit(t, wo["line_id"])
                    payload["approver"] = {"user_id": approver["id"], "name": approver["name"], "role": role,
                                           "role_label": ROLE_LABELS[Role(role)]}
                    payload["escalation_reason"] = (
                        f"{inr(amount)} exceeds the supervisor limit of {inr(sup_limit)}" if sup_limit is not None and amount > sup_limit
                        else f"{inr(amount)} exceeds {actor.name}'s limit of {inr(actor.approval_limit)}")
                    payload["requester_limit"] = actor.approval_limit
                    payload["supervisor_limit"] = sup_limit
                readback = (f"Purchase request: {part['name']} {part['part_number']} ({digits}), quantity {q}, from {sup['name']}, "
                            f"amount {inr(amount)}." + (f" Needs approval from {approver['name']} ({ROLE_LABELS[Role(role)]})." if approver else ""))
        elif kind == "record_restart":
            restart_ok = bool(params.get("restart_ok", True))
            cause = t.first("cause_codes", [("code", "==", str(params.get("cause_code") or (wo.get("diagnosis") or {}).get("cause_code") or "").upper())])
            if restart_ok and not cause:
                raise ValidationFailed("A valid cause code is required to record the repair")
            action_taken = (params.get("action_taken") or (wo.get("diagnosis") or {}).get("recommended_action") or "").strip()
            if restart_ok and len(action_taken) < 3:
                raise ValidationFailed("Describe the repair action taken")
            consumed = []
            for p in params.get("parts_consumed") or []:
                part = knowledge.find_part(t, str(p.get("part_number", "")))
                if not part:
                    raise ValidationFailed(f"Consumed part '{p.get('part_number')}' is not in the catalogue")
                consumed.append({"part_number": part["part_number"], "part_name": part["name"], "quantity": _qty(p.get("quantity", 1))})
            if restart_ok:
                self._check_parts_covered(t, wo, consumed)
            if wo["state"] not in (S.RESTART_PENDING.value, S.EXECUTED.value) and (consumed or not restart_ok):
                if not can_transition(wo["state"], S.RESTART_PENDING.value):
                    raise InvalidTransition(f"{wo['number']} is {wo['state']}; restart cannot be recorded yet")
            payload = {"restart_ok": restart_ok, "cause_code": cause["code"] if cause else None, "cause": cause["name"] if cause else None,
                       "action_taken": action_taken, "parts_consumed": consumed, "notes": params.get("notes") or ""}
            parts_txt = ", ".join(f"{c['part_number']} ({readback_code(c['part_number'], language)}) x{c['quantity']}" for c in consumed) or "no parts"
            readback = (f"Machine restarted and running. Cause: {payload['cause']}. Action: {action_taken}. Parts: {parts_txt}."
                        if restart_ok else f"Machine did NOT restart. Notes: {payload['notes'] or 'none'}.")
            if restart_ok and wo.get("safety_hold"):
                payload["safety_confirmation"] = RESTART_CONFIRMATION
                readback += f" Safety: {RESTART_CONFIRMATION}"
            target = None
        else:
            raise ValidationFailed(f"Unknown proposal kind '{kind}'")

        def body(txn: Txn, uow: UnitOfWork) -> dict:
            cur = t.tget(txn, "work_orders", wo_id)
            prev = txn.get("proposals", cur["active_proposal_id"]) if cur.get("active_proposal_id") else None
            pid = new_id("prop_")
            proposal = {"org_id": actor.org_id, "work_order_id": wo_id, "work_order_number": cur["number"], "session_id": session_id,
                        "kind": kind, "payload": payload, "readback": readback, "status": "pending_confirmation",
                        "requires_approval": requires_approval, "proposed_by": proposed_by, "created_by": actor.user_id,
                        "created_by_name": actor.name, "created_at": now_iso(), "language": language}
            if prev and prev["status"] == "pending_confirmation":
                txn.update("proposals", prev["id"], {"status": "superseded", "superseded_by": pid, "closed_at": now_iso()})
            if target is not None and cur["state"] != target.value:
                _move(cur, target, actor, f"Proposed: {kind.replace('_', ' ')}")
            cur["active_proposal_id"] = pid
            cur["updated_at"] = now_iso()
            txn.create("proposals", pid, proposal)
            txn.set("work_orders", wo_id, cur)
            uow.audit("proposal.created", actor=actor, entity_type="proposal", entity_id=pid, work_order_id=wo_id,
                      summary=f"Proposed ({proposed_by}): {readback}", details={"kind": kind, "payload": payload})
            return {"proposal": {**proposal, "id": pid}, "work_order": cur}

        res = self._run(actor, "create_proposal", body)
        self._emit(actor.org_id, "workorder.updated", res["work_order"])
        return res

    def _check_parts_covered(self, t: Tenant, wo: dict, consumed: list[dict]) -> None:
        covered: dict[str, int] = {}
        for r in t.list("reservations", [("work_order_id", "==", wo["id"]), ("status", "==", "active")]):
            covered[r["part_number"]] = covered.get(r["part_number"], 0) + int(r["quantity"])
        for pr in t.list("purchase_requests", [("work_order_id", "==", wo["id"])]):
            if pr["status"] in ("approved", "ordered", "received"):
                covered[pr["part_number"]] = covered.get(pr["part_number"], 0) + int(pr["quantity"])
        for c in consumed:
            if covered.get(c["part_number"], 0) < c["quantity"]:
                raise ValidationFailed(
                    f"{c['part_number']} x{c['quantity']} was not reserved or purchased against {wo['number']} "
                    f"(covered: {covered.get(c['part_number'], 0)}). Reserve or purchase it first.", code="parts_not_covered")

    def cancel_proposal(self, actor: Actor, proposal_id: str, reason: str = "") -> dict:
        actor.require("workorder.execute")
        t = self._tenant(actor)

        def body(txn: Txn, uow: UnitOfWork) -> dict:
            p = t.tget(txn, "proposals", proposal_id)
            wo = t.tget(txn, "work_orders", p["work_order_id"])
            self._wo_access(actor, wo, write=True)
            if p["status"] != "pending_confirmation":
                raise Conflict(f"Proposal is already {p['status']}")
            txn.update("proposals", proposal_id, {"status": "cancelled", "cancel_reason": reason, "closed_at": now_iso()})
            if wo["state"] == S.ACTION_AWAITING_CONFIRMATION.value:
                _move(wo, S.INVENTORY_CHECKED, actor, f"Technician declined proposal: {reason or 'no reason'}")
            wo["active_proposal_id"] = None
            txn.set("work_orders", wo["id"], wo)
            uow.audit("proposal.cancelled", actor=actor, entity_type="proposal", entity_id=proposal_id, work_order_id=wo["id"],
                      summary=f"Technician declined: {p['readback']}", details={"reason": reason})
            return {"proposal": {**p, "status": "cancelled"}, "work_order": wo}

        res = self._run(actor, "cancel_proposal", body)
        self._emit(actor.org_id, "workorder.updated", res["work_order"])
        return res

    # ------------------------------------------------------------------ confirmation (spoken "haan" or UI)
    def confirm_proposal(self, actor: Actor, proposal_id: str, *, utterance: str = "", channel: str = "voice",
                         idem_key: str | None = None) -> dict:
        actor.require("workorder.execute")
        t = self._tenant(actor)
        p = t.get("proposals", proposal_id)
        wo = t.get("work_orders", p["work_order_id"])
        self._wo_access(actor, wo, write=True)
        key = idem_key or f"confirm:{proposal_id}"
        if p["status"] != "pending_confirmation":
            replay = self._replay(actor, "confirm_proposal", key)
            if replay:
                return replay
            raise Conflict(f"Proposal is {p['status'].replace('_', ' ')}; it cannot be confirmed again", code="already_processed")
        if p["kind"] == "reserve_part":
            return self._execute_reservation(actor, p, utterance, channel, key)
        if p["kind"] == "purchase_request":
            if p["payload"]["amount"] > actor.approval_limit:
                return self._route_for_approval(actor, p, utterance, channel, key)
            return self._execute_purchase(actor, p, approval=None, utterance=utterance, channel=channel, idem_key=key)
        if p["kind"] == "record_restart":
            res = self._apply_restart(actor, p, utterance, channel, key)
            if p["payload"]["restart_ok"] and not res.get("idempotent_replay"):
                try:
                    res = {**res, **self.close_work_order(actor, p["work_order_id"])}
                except Exception as e:  # stays VERIFIED; surfaced to the user, not swallowed
                    log.warning("Auto-close failed for %s: %s", wo["number"], e)
                    res["close_error"] = str(getattr(e, "message", e))
            return res
        raise ValidationFailed(f"Unknown proposal kind {p['kind']}")

    def _replay(self, actor: Actor, op: str, key: str) -> dict | None:
        prior = self.store.get("idempotency_keys", stable_hash(actor.org_id, actor.user_id, op, key)[:40])
        return {**prior["result"], "idempotent_replay": True} if prior else None

    def _confirm_patch(self, actor: Actor, utterance: str, channel: str, status: str) -> dict:
        return {"status": status, "confirmed_by": actor.user_id, "confirmed_by_name": actor.name, "confirmed_at": now_iso(),
                "confirmation_utterance": utterance, "confirmation_channel": channel}

    def _execute_reservation(self, actor: Actor, p: dict, utterance: str, channel: str, key: str) -> dict:
        t = self._tenant(actor)
        pay = p["payload"]

        def body(txn: Txn, uow: UnitOfWork) -> dict:
            prop = t.tget(txn, "proposals", p["id"])
            wo = t.tget(txn, "work_orders", p["work_order_id"])
            inv = t.tget(txn, "inventory", pay["inventory_id"])
            if prop["status"] != "pending_confirmation":
                raise Conflict(f"Proposal is already {prop['status']}")
            avail = float(inv["on_hand"]) - float(inv.get("reserved", 0))
            if inv.get("mismatch_flag") and inv.get("physical_count") is not None:
                avail = min(avail, float(inv["physical_count"]) - float(inv.get("reserved", 0)))
            if avail < pay["quantity"]:
                raise ValidationFailed(f"Stock changed: only {max(avail, 0):g} {pay['part_number']} now available", code="insufficient_stock")
            rid = new_id("res_")
            res_doc = {"org_id": actor.org_id, "work_order_id": wo["id"], "work_order_number": wo["number"], "part_number": pay["part_number"],
                       "quantity": pay["quantity"], "inventory_id": inv["id"], "location": inv["location"], "status": "active",
                       "created_by": actor.user_id, "created_by_name": actor.name, "created_at": now_iso(), "proposal_id": p["id"]}
            new_reserved = float(inv.get("reserved", 0)) + pay["quantity"]
            _move(wo, S.EXECUTION_PENDING, actor, "Technician confirmed reservation")
            _move(wo, S.EXECUTED, None, f"Reserved {pay['part_number']} x{pay['quantity']}")
            _move(wo, S.RESTART_PENDING, None, "Awaiting repair and restart confirmation")
            wo["reservation_ids"] = [*wo.get("reservation_ids", []), rid]
            wo["active_proposal_id"] = None
            txn.update("inventory", inv["id"], {"reserved": new_reserved})
            txn.create("reservations", rid, res_doc)
            txn.update("proposals", p["id"], {**self._confirm_patch(actor, utterance, channel, "executed"), "result": {"reservation_id": rid}})
            txn.set("work_orders", wo["id"], wo)
            uow.audit("proposal.confirmed", actor=actor, entity_type="proposal", entity_id=p["id"], work_order_id=wo["id"],
                      summary=f"Read-back confirmed by {actor.name} ({channel}): \"{utterance or 'confirmed'}\"", details={"readback": p["readback"]})
            uow.audit("inventory.reserved", actor=actor, entity_type="reservation", entity_id=rid, work_order_id=wo["id"],
                      summary=f"Reserved {pay['part_number']} x{pay['quantity']} at {inv['location']}",
                      details={"reserved_before": inv.get("reserved", 0), "reserved_after": new_reserved})
            return {"result": "reserved", "reservation": {**res_doc, "id": rid}, "work_order": wo, "expected_reserved": new_reserved}

        res = self._run(actor, "confirm_proposal", body, key)
        if not res.get("idempotent_replay"):
            self._verify("reservations", res["reservation"]["id"], {"status": "active", "quantity": pay["quantity"]})
            self._verify("inventory", pay["inventory_id"], {"reserved": res["expected_reserved"]})
            self._verify("work_orders", p["work_order_id"], {"state": S.RESTART_PENDING.value})
            self._cmms_sync(actor, res["work_order"])
            self._emit(actor.org_id, "workorder.updated", res["work_order"])
        return res

    def _route_for_approval(self, actor: Actor, p: dict, utterance: str, channel: str, key: str) -> dict:
        t = self._tenant(actor)
        pay = p["payload"]
        approver_info = pay.get("approver")
        if not approver_info:
            approver, role = self.find_approver(t, pay["amount"], t.get("work_orders", p["work_order_id"])["line_id"], {actor.user_id})
            if not approver:
                raise ValidationFailed("No approver has a sufficient limit", code="no_approver")
            approver_info = {"user_id": approver["id"], "name": approver["name"], "role": role, "role_label": ROLE_LABELS[Role(role)]}
        history = None

        def body(txn: Txn, uow: UnitOfWork) -> dict:
            nonlocal history
            prop = t.tget(txn, "proposals", p["id"])
            wo = t.tget(txn, "work_orders", p["work_order_id"])
            if prop["status"] != "pending_confirmation":
                raise Conflict(f"Proposal is already {prop['status']}")
            recs = t.tlist(txn, "maintenance_records", [("asset_id", "==", wo["asset_id"])])
            recs.sort(key=lambda r: r["date"], reverse=True)
            history = [{"date": r["date"][:10], "cause": r.get("cause_text"), "action": r.get("action"),
                        "parts": r.get("parts", [])} for r in recs[:3]]
            aid = new_id("apr_")
            approval = {
                "org_id": actor.org_id, "work_order_id": wo["id"], "proposal_id": p["id"], "kind": "purchase_request",
                "amount": pay["amount"], "currency": "INR", "status": "pending", "required_role": approver_info["role"],
                "assigned_to": approver_info["user_id"], "assigned_to_name": approver_info["name"],
                "escalation_reason": pay.get("escalation_reason") or f"Exceeds {actor.name}'s limit",
                "requester_limit": actor.approval_limit, "supervisor_limit": pay.get("supervisor_limit"),
                "requested_by": actor.user_id, "requested_by_name": actor.name, "created_at": now_iso(),
                "context": {
                    "work_order_number": wo["number"], "asset_code": wo["asset_code"], "asset_name": wo["asset_name"],
                    "line_name": wo["line_name"], "part_number": pay["part_number"], "part_name": pay["part_name"],
                    "quantity": pay["quantity"], "unit_price": pay["unit_price"], "supplier": pay["supplier"],
                    "lead_time_days": pay.get("lead_time_days"), "reported_at": wo["reported_at"], "symptoms": wo["symptoms"],
                    "history": history, "ai_recommendation": wo.get("diagnosis"),
                    "heard": pay.get("heard") or wo.get("reported_text") or wo["symptoms"],
                    "inventory": wo.get("inventory_check"), "inventory_mismatch": wo.get("inventory_mismatch"),
                    "readback": p["readback"], "confirmation_utterance": utterance,
                },
            }
            _move(wo, S.APPROVAL_PENDING, actor, f"{inr(pay['amount'])} routed to {approver_info['name']}")
            wo["approval_request_ids"] = [*wo.get("approval_request_ids", []), aid]
            wo["pending_approval_id"] = aid
            txn.create("approval_requests", aid, approval)
            txn.update("proposals", p["id"], {**self._confirm_patch(actor, utterance, channel, "awaiting_approval"), "approval_request_id": aid})
            txn.set("work_orders", wo["id"], wo)
            self._notify(txn, actor.org_id, [approver_info["user_id"]], "approval.requested",
                         f"Approval needed · {wo['number']}", f"{pay['part_name']} {pay['part_number']} ×{pay['quantity']} · {inr(pay['amount'])}",
                         f"/approvals/{aid}")
            uow.audit("proposal.confirmed", actor=actor, entity_type="proposal", entity_id=p["id"], work_order_id=wo["id"],
                      summary=f"Read-back confirmed by {actor.name} ({channel}): \"{utterance or 'confirmed'}\"", details={"readback": p["readback"]})
            uow.audit("approval.requested", actor=None, entity_type="approval_request", entity_id=aid, work_order_id=wo["id"],
                      summary=f"{inr(pay['amount'])} over limit - approval requested from {approver_info['name']} ({approver_info['role_label']})",
                      details={"amount": pay["amount"], "requester_limit": actor.approval_limit, "approver": approver_info})
            return {"result": "approval_requested", "approval": {**approval, "id": aid}, "work_order": wo}

        res = self._run(actor, "confirm_proposal", body, key)
        if not res.get("idempotent_replay"):
            appr = res["approval"]
            self._verify("approval_requests", appr["id"], {"status": "pending"})
            from app.config import get_settings

            res["delivery"] = send_approval_card(appr, approver_info["name"], get_settings().public_url.rstrip("/"))
            self._emit(actor.org_id, "approval.requested", res["work_order"], user_ids=[approver_info["user_id"]], approval_id=appr["id"])
            self._emit(actor.org_id, "workorder.updated", res["work_order"])
        return res

    def _execute_purchase(self, actor: Actor, p: dict, *, approval: dict | None, utterance: str = "", channel: str = "voice",
                          idem_key: str | None = None) -> dict:
        t = self._tenant(actor)
        pay = p["payload"]

        def body(txn: Txn, uow: UnitOfWork) -> dict:
            prop = t.tget(txn, "proposals", p["id"])
            wo = t.tget(txn, "work_orders", p["work_order_id"])
            counter = txn.get("counters", f"{actor.org_id}:pr")
            expected = "approved" if approval else "pending_confirmation"
            if prop["status"] != expected:
                raise Conflict(f"Proposal is {prop['status']}, expected {expected}")
            number = int((counter or {}).get("value", 300)) + 1
            prid = f"pr_{actor.org_id}_{number}"
            pr = {"org_id": actor.org_id, "number": f"PR-{number}", "work_order_id": wo["id"], "work_order_number": wo["number"],
                  "asset_code": wo["asset_code"], "part_number": pay["part_number"], "part_name": pay["part_name"],
                  "quantity": pay["quantity"], "unit_price": pay["unit_price"], "amount": pay["amount"], "supplier": pay["supplier"],
                  "lead_time_days": pay.get("lead_time_days"), "status": "approved", "approval_request_id": approval["id"] if approval else None,
                  "approved_by": approval["decided_by"] if approval else actor.user_id,
                  "approved_by_name": approval["decided_by_name"] if approval else actor.name,
                  "requested_by": prop["created_by"], "requested_by_name": prop["created_by_name"], "created_at": now_iso(),
                  "erp_reference": None, "proposal_id": p["id"]}
            if not approval:
                _move(wo, S.EXECUTION_PENDING, actor, f"{inr(pay['amount'])} within {actor.name}'s limit")
                txn.update("proposals", p["id"], {**self._confirm_patch(actor, utterance, channel, "executed"), "result": {"purchase_request_id": prid}})
            else:
                _move(wo, S.EXECUTION_PENDING, None, "Executing approved purchase request")
                txn.update("proposals", p["id"], {"status": "executed", "result": {"purchase_request_id": prid}})
            wo["purchase_request_ids"] = [*wo.get("purchase_request_ids", []), prid]
            wo["active_proposal_id"] = None
            wo["pending_approval_id"] = None
            txn.set("counters", f"{actor.org_id}:pr", {"org_id": actor.org_id, "value": number})
            txn.create("purchase_requests", prid, pr)
            txn.set("work_orders", wo["id"], wo)
            uow.audit("purchase_request.created", actor=actor if not approval else None, entity_type="purchase_request", entity_id=prid,
                      work_order_id=wo["id"], summary=f"{pr['number']} raised: {pay['part_number']} x{pay['quantity']} from {pay['supplier']}, {inr(pay['amount'])}",
                      details={"authorised_by": pr["approved_by_name"], "approval_request_id": pr["approval_request_id"]})
            return {"result": "purchase_request_created", "purchase_request": {**pr, "id": prid}, "work_order": wo}

        res = self._run(actor, "execute_purchase" if approval else "confirm_proposal", body, idem_key)
        if res.get("idempotent_replay"):
            return res
        pr = res["purchase_request"]
        self._verify("purchase_requests", pr["id"], {"status": "approved", "amount": pay["amount"]})
        # Hand the authorised PR to the ERP adapter, then record the outcome.
        try:
            out = get_erp().submit_purchase_order(actor.org_id, pr)
        except Exception as e:  # adapter failure is recorded, never swallowed
            log.exception("ERP adapter failed")
            from app.adapters.base import AdapterResult
            out = AdapterResult(False, None, "erp", False, f"ERP adapter error: {e}", now_iso())
        finish = self._finish_execution(actor, p["work_order_id"], pr["id"], out.as_dict())
        res.update(finish)
        self._cmms_sync(actor, res["work_order"])
        return res

    def _finish_execution(self, actor: Actor, wo_id: str, pr_id: str, adapter: dict) -> dict:
        t = self._tenant(actor)

        def body(txn: Txn, uow: UnitOfWork) -> dict:
            wo = t.tget(txn, "work_orders", wo_id)
            pr = t.tget(txn, "purchase_requests", pr_id)
            if adapter["ok"]:
                txn.update("purchase_requests", pr_id, {"status": "ordered", "erp_reference": adapter["reference"], "erp": adapter})
                _move(wo, S.EXECUTED, None, f"{pr['number']} placed ({adapter['system']})")
                _move(wo, S.RESTART_PENDING, None, "Awaiting repair and restart confirmation")
            else:
                txn.update("purchase_requests", pr_id, {"erp": adapter})
                _move(wo, S.EXECUTION_FAILED, None, adapter["message"])
            txn.set("work_orders", wo_id, wo)
            uow.audit("purchase_request.submitted" if adapter["ok"] else "purchase_request.submit_failed", actor=None,
                      entity_type="purchase_request", entity_id=pr_id, work_order_id=wo_id,
                      summary=f"{pr['number']} -> {adapter['system']}: {adapter['message']}", details=adapter)
            return {"work_order": wo, "purchase_request": {**pr, "status": "ordered" if adapter["ok"] else pr["status"],
                                                           "erp_reference": adapter.get("reference"), "erp": adapter}}

        res = self._run(actor, "finish_execution", body)
        if adapter["ok"]:
            self._verify("work_orders", wo_id, {"state": S.RESTART_PENDING.value})
            self._verify("purchase_requests", pr_id, {"status": "ordered"})
        self._emit(actor.org_id, "workorder.updated", res["work_order"], user_ids=[], purchase_request_number=res["purchase_request"]["number"])
        return res

    # ------------------------------------------------------------------ approval decision (human)
    def decide_approval(self, actor: Actor, approval_id: str, *, decision: str, reason: str = "",
                        idem_key: str | None = None) -> dict:
        actor.require("approval.decide")
        t = self._tenant(actor)
        appr = t.get("approval_requests", approval_id)
        key = idem_key or f"decide:{approval_id}"
        if decision not in ("approve", "reject"):
            raise ValidationFailed("Decision must be 'approve' or 'reject'")
        if appr["status"] != "pending":
            replay = self._replay(actor, "decide_approval", key)
            if replay:
                return replay
            raise Conflict(f"This request was already {appr['status']} by {appr.get('decided_by_name')}", code="already_processed")
        if appr["requested_by"] == actor.user_id:
            raise Forbidden("You cannot approve your own request")
        if decision == "approve" and float(appr["amount"]) > actor.approval_limit:
            raise LimitExceeded(f"{inr(appr['amount'])} exceeds your approval limit of {inr(actor.approval_limit)}. "
                                f"It is assigned to {appr['assigned_to_name']}.",
                                details={"amount": appr["amount"], "limit": actor.approval_limit})
        if decision == "reject" and len(reason.strip()) < 3:
            raise ValidationFailed("A reason is required to reject a request")
        status = "approved" if decision == "approve" else "rejected"

        def body(txn: Txn, uow: UnitOfWork) -> dict:
            a = t.tget(txn, "approval_requests", approval_id)
            wo = t.tget(txn, "work_orders", a["work_order_id"])
            if a["status"] != "pending":
                raise Conflict(f"Already {a['status']}")
            decided = {"status": status, "decided_by": actor.user_id, "decided_by_name": actor.name, "decided_by_role": actor.role,
                       "decided_at": now_iso(), "decision_reason": reason, "approver_limit_at_decision": actor.approval_limit}
            did = new_id("dec_")
            txn.create("approval_decisions", did, {"org_id": actor.org_id, "approval_request_id": approval_id, "work_order_id": wo["id"],
                                                   "decision": status, "amount": a["amount"], "actor_id": actor.user_id, "actor_name": actor.name,
                                                   "actor_role": actor.role, "actor_limit": actor.approval_limit, "reason": reason, "at": now_iso()})
            txn.update("approval_requests", approval_id, decided)
            if status == "approved":
                _move(wo, S.APPROVED, actor, f"Approved by {actor.name}")
                txn.update("proposals", a["proposal_id"], {"status": "approved"})
            else:
                _move(wo, S.REJECTED, actor, f"Rejected by {actor.name}: {reason}")
                txn.update("proposals", a["proposal_id"], {"status": "rejected", "closed_at": now_iso()})
                wo["active_proposal_id"] = None
            wo["pending_approval_id"] = None
            txn.set("work_orders", wo["id"], wo)
            self._notify(txn, actor.org_id, [a["requested_by"]], f"approval.{status}", f"{wo['number']}: {status}",
                         f"{inr(a['amount'])} {status} by {actor.name}" + (f" - {reason}" if reason else ""), f"/work-orders/{wo['id']}")
            uow.audit(f"approval.{status}", actor=actor, entity_type="approval_request", entity_id=approval_id, work_order_id=wo["id"],
                      summary=f"{inr(a['amount'])} {status} by {actor.name} ({actor.role_label}, limit {inr(actor.approval_limit)})"
                              + (f": {reason}" if reason else ""), details={"decision_id": did, "reason": reason})
            return {"approval": {**a, **decided}, "work_order": wo}

        res = self._run(actor, "decide_approval", body, key)
        if res.get("idempotent_replay"):
            return res
        self._verify("approval_requests", approval_id, {"status": status, "decided_by": actor.user_id})
        appr = res["approval"]
        if status == "approved":
            proposal = t.get("proposals", appr["proposal_id"])
            exec_res = self._execute_purchase(actor, proposal, approval=appr, idem_key=f"exec:{approval_id}")
            res.update({"purchase_request": exec_res["purchase_request"], "work_order": exec_res["work_order"]})
        self._emit(actor.org_id, "approval.decided", res["work_order"], user_ids=[appr["requested_by"]], approval_id=approval_id,
                   decision=status, decided_by=actor.name, reason=reason, amount=appr["amount"],
                   purchase_request_number=(res.get("purchase_request") or {}).get("number"))
        return res

    # ------------------------------------------------------------------ restart + close
    def _apply_restart(self, actor: Actor, p: dict, utterance: str, channel: str, key: str) -> dict:
        t = self._tenant(actor)
        pay = p["payload"]

        def body(txn: Txn, uow: UnitOfWork) -> dict:
            prop = t.tget(txn, "proposals", p["id"])
            wo = t.tget(txn, "work_orders", p["work_order_id"])
            if prop["status"] != "pending_confirmation":
                raise Conflict(f"Proposal is already {prop['status']}")
            if wo["state"] != S.RESTART_PENDING.value:
                _move(wo, S.RESTART_PENDING, actor, "Repair completed without additional parts")
            ts = now_iso()
            attempt = {"ok": pay["restart_ok"], "at": ts, "by": actor.user_id, "by_name": actor.name, "channel": channel,
                       "utterance": utterance, "notes": pay["notes"]}
            wo["restart_attempts"] = [*wo.get("restart_attempts", []), attempt]
            if pay["restart_ok"]:
                _move(wo, S.VERIFIED, actor, f"Restart confirmed by {actor.name} ({channel})")
                wo["restart"] = {"confirmed": True, **attempt}
                wo["completion"] = {"cause_code": pay["cause_code"], "cause": pay["cause"], "action_taken": pay["action_taken"],
                                    "parts_consumed": pay["parts_consumed"], "notes": pay["notes"]}
                wo["downtime_minutes"] = minutes_between(wo["reported_at"], ts)
            else:
                _move(wo, S.RESTART_FAILED, actor, f"Restart failed: {pay['notes'] or 'no notes'}")
            wo["active_proposal_id"] = None
            txn.update("proposals", p["id"], self._confirm_patch(actor, utterance, channel, "executed"))
            txn.set("work_orders", wo["id"], wo)
            uow.audit("workorder.restart_verified" if pay["restart_ok"] else "workorder.restart_failed", actor=actor,
                      entity_type="work_order", entity_id=wo["id"], work_order_id=wo["id"],
                      summary=(f"Restart confirmed after read-back by {actor.name} ({channel}): \"{utterance or 'confirmed'}\""
                               if pay["restart_ok"] else f"Restart failed - {pay['notes']}"), details=pay)
            return {"result": "restart_recorded", "work_order": wo}

        res = self._run(actor, "confirm_proposal", body, key)
        if not res.get("idempotent_replay"):
            self._verify("work_orders", p["work_order_id"], {"state": res["work_order"]["state"]})
            self._emit(actor.org_id, "workorder.updated", res["work_order"])
        return res

    def close_work_order(self, actor: Actor, wo_id: str) -> dict:
        actor.require("workorder.execute")
        t = self._tenant(actor)
        wo0 = t.get("work_orders", wo_id)
        self._wo_access(actor, wo0, write=True)

        def body(txn: Txn, uow: UnitOfWork) -> dict:
            wo = t.tget(txn, "work_orders", wo_id)
            reservations = t.tlist(txn, "reservations", [("work_order_id", "==", wo_id), ("status", "==", "active")])
            prs = t.tlist(txn, "purchase_requests", [("work_order_id", "==", wo_id)])
            pending = t.tlist(txn, "approval_requests", [("work_order_id", "==", wo_id), ("status", "==", "pending")])
            inv_rows = {r["inventory_id"]: t.tget(txn, "inventory", r["inventory_id"]) for r in reservations}
            asset = t.tget(txn, "assets", wo["asset_id"])
            # ---- completion conditions (all must hold)
            problems = []
            if wo["state"] != S.VERIFIED.value:
                problems.append(f"state is {wo['state']} (restart must be verified first)")
            if not (wo.get("restart") or {}).get("confirmed"):
                problems.append("technician restart confirmation missing")
            comp = wo.get("completion") or {}
            if not comp.get("cause_code"):
                problems.append("final cause code missing")
            if not comp.get("action_taken"):
                problems.append("repair action missing")
            if comp.get("parts_consumed") is None:
                problems.append("parts consumption not recorded")
            if pending:
                problems.append("an approval is still pending")
            if problems:
                raise ValidationFailed(f"{wo['number']} cannot be closed: " + "; ".join(problems), code="close_conditions_unmet")
            ts = now_iso()
            consumed = {c["part_number"]: int(c["quantity"]) for c in comp["parts_consumed"]}
            # consume reserved stock first, release the rest
            for r in reservations:
                inv = inv_rows[r["inventory_id"]]
                use = min(consumed.get(r["part_number"], 0), int(r["quantity"]))
                consumed[r["part_number"]] = consumed.get(r["part_number"], 0) - use
                inv["on_hand"] = float(inv["on_hand"]) - use
                inv["reserved"] = float(inv["reserved"]) - int(r["quantity"])
                txn.update("reservations", r["id"], {"status": "consumed" if use else "released", "consumed_quantity": use, "closed_at": ts})
            for inv in inv_rows.values():
                txn.update("inventory", inv["id"], {"on_hand": inv["on_hand"], "reserved": inv["reserved"]})
            pr_numbers = []
            for pr in prs:
                if pr["status"] in ("approved", "ordered", "received") and consumed.get(pr["part_number"], 0) > 0:
                    consumed[pr["part_number"]] -= int(pr["quantity"])
                    txn.update("purchase_requests", pr["id"], {"consumed_by_work_order": wo["number"], "consumed_at": ts})
                    pr_numbers.append(pr["number"])
            parts_txt = ", ".join(f"{c['part_number']} x{c['quantity']}" for c in comp["parts_consumed"]) or "none"
            if pr_numbers:
                parts_txt += f" via {', '.join(pr_numbers)}"
            _move(wo, S.CLOSED, actor, "All completion conditions met")
            wo.update({"closed_at": ts, "closed_by": actor.user_id, "closed_by_name": actor.name})
            wo["summary"] = {"cause": comp["cause"], "cause_code": comp["cause_code"], "action": comp["action_taken"], "parts": parts_txt,
                             "downtime_minutes": wo["downtime_minutes"], "purchase_requests": pr_numbers}
            rec_id = new_id("mr_")
            txn.create("maintenance_records", rec_id, {
                "org_id": actor.org_id, "asset_id": wo["asset_id"], "asset_code": wo["asset_code"], "date": wo["reported_at"],
                "symptom": wo["symptoms"], "cause_code": comp["cause_code"], "cause_text": comp["cause"], "action": comp["action_taken"],
                "parts": [{"part_number": c["part_number"], "quantity": c["quantity"]} for c in comp["parts_consumed"]],
                "technician_name": wo["assigned_to_name"], "downtime_minutes": wo["downtime_minutes"], "work_order_id": wo_id,
                "work_order_number": wo["number"], "source": "linesaathi", "created_at": ts})
            txn.update("assets", asset["id"], {"status": "running", "down_since": None, "open_work_order_id": None, "last_repaired_at": ts})
            txn.set("work_orders", wo_id, wo)
            uow.audit("workorder.closed", actor=actor, entity_type="work_order", entity_id=wo_id, work_order_id=wo_id,
                      summary=f"{wo['number']} closed: {comp['cause']} · {comp['action_taken']} · parts {parts_txt} · downtime {wo['downtime_minutes']} min",
                      details=wo["summary"])
            return {"work_order": wo, "maintenance_record_id": rec_id}

        res = self._run(actor, "close_work_order", body)
        self._verify("work_orders", wo_id, {"state": S.CLOSED.value})
        self._cmms_sync(actor, res["work_order"])
        self._emit(actor.org_id, "workorder.closed", res["work_order"])
        return res

    def restart_direct(self, actor: Actor, wo_id: str, params: dict, idem_key: str | None = None) -> dict:
        """UI path: the technician fills the completion form and taps Confirm (that tap is the confirmation)."""
        prop = self.create_proposal(actor, wo_id, "record_restart", params, proposed_by="technician-ui")["proposal"]
        return self.confirm_proposal(actor, prop["id"], utterance="Confirmed in app", channel="ui", idem_key=idem_key)

    def cancel_work_order(self, actor: Actor, wo_id: str, reason: str) -> dict:
        actor.require("workorder.cancel")
        if len(reason.strip()) < 3:
            raise ValidationFailed("A reason is required to cancel a work order")
        t = self._tenant(actor)

        def body(txn: Txn, uow: UnitOfWork) -> dict:
            wo = t.tget(txn, "work_orders", wo_id)
            self._wo_access(actor, wo, write=False)
            reservations = t.tlist(txn, "reservations", [("work_order_id", "==", wo_id), ("status", "==", "active")])
            invs = {r["inventory_id"]: t.tget(txn, "inventory", r["inventory_id"]) for r in reservations}
            _move(wo, S.CANCELLED, actor, reason)
            for r in reservations:
                invs[r["inventory_id"]]["reserved"] = float(invs[r["inventory_id"]]["reserved"]) - int(r["quantity"])
                txn.update("reservations", r["id"], {"status": "released", "closed_at": now_iso()})
            for inv in invs.values():
                txn.update("inventory", inv["id"], {"reserved": inv["reserved"]})
            txn.update("assets", wo["asset_id"], {"status": "running", "open_work_order_id": None, "down_since": None})
            wo["closed_at"] = now_iso()
            txn.set("work_orders", wo_id, wo)
            uow.audit("workorder.cancelled", actor=actor, entity_type="work_order", entity_id=wo_id, work_order_id=wo_id,
                      summary=f"{wo['number']} cancelled by {actor.name}: {reason}", details={"released_reservations": len(reservations)})
            return {"work_order": wo}

        res = self._run(actor, "cancel_work_order", body)
        self._emit(actor.org_id, "workorder.updated", res["work_order"])
        return res

    def update_purchase_status(self, actor: Actor, pr_id: str, status: str) -> dict:
        actor.require("purchase.manage")
        flow = {"approved": {"ordered", "cancelled"}, "ordered": {"received", "cancelled"}, "received": set(), "cancelled": set()}
        t = self._tenant(actor)

        def body(txn: Txn, uow: UnitOfWork) -> dict:
            pr = t.tget(txn, "purchase_requests", pr_id)
            if status not in flow.get(pr["status"], set()):
                raise InvalidTransition(f"{pr['number']} cannot move from {pr['status']} to {status}")
            patch = {"status": status, f"{status}_at": now_iso(), f"{status}_by": actor.name}
            txn.update("purchase_requests", pr_id, patch)
            uow.audit(f"purchase_request.{status}", actor=actor, entity_type="purchase_request", entity_id=pr_id,
                      work_order_id=pr["work_order_id"], summary=f"{pr['number']} marked {status} by {actor.name}")
            return {"purchase_request": {**pr, **patch}}

        return self._run(actor, "update_purchase_status", body)

    def _cmms_sync(self, actor: Actor, wo: dict) -> None:
        try:
            get_cmms().sync_work_order(actor.org_id, wo)
        except Exception:
            log.exception("CMMS adapter sync failed for %s (LineSaathi record is authoritative and intact)", wo.get("number"))
