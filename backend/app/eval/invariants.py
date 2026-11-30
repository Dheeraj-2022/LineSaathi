"""Independent ledger checks run after every scripted breakdown.

The scenario checks ask "did this conversation end where we expected?". These ask the stronger question
behind "zero wrong writes": *is every committed record in the store legitimate?* They read only the store
(never the agent's account of what happened) and are written separately from the write gate, so a bug in
the gate is not reproduced in its own checker.

Each check returns a list of violations; an empty list means the invariant holds.
"""
from __future__ import annotations

import copy
from collections import Counter

from app.core.context import actor_from_user, effective_limit
from app.core.errors import DomainError
from app.db.store import LocalStore
from app.domain.state_machine import OPEN_STATES, can_transition
from app.services.audit import verify_chain
from app.services.gate import WriteGate
from app.services.language import is_no, is_yes

WRITE_COLLECTIONS = ("work_orders", "reservations", "purchase_requests", "approval_requests", "approval_decisions", "proposals",
                     "maintenance_records", "inventory", "audit_events")


def snapshot(store: LocalStore) -> dict:
    return copy.deepcopy(store._data)


def _docs(store: LocalStore, coll: str, org: str) -> list[dict]:
    return store.query(coll, [("org_id", "==", org)])


def check_all(store: LocalStore, org: str, before: dict, other_orgs: list[str]) -> dict[str, list[str]]:
    org_doc = store.get("organizations", org)
    users = {u["id"]: u for u in _docs(store, "users", org)}
    res = {r["id"]: r for r in _docs(store, "reservations", org)}
    prs = {p["id"]: p for p in _docs(store, "purchase_requests", org)}
    appr = {a["id"]: a for a in _docs(store, "approval_requests", org)}
    props = {p["id"]: p for p in _docs(store, "proposals", org)}
    wos = _docs(store, "work_orders", org)
    audit = _docs(store, "audit_events", org)
    audited_ids = Counter(e.get("entity_id") for e in audit)
    v: dict[str, list[str]] = {}

    # 1. append-only, hash-chained audit is intact
    chain = verify_chain(store, org)
    v["audit_chain_intact"] = [] if chain["valid"] else [f"audit chain broken: {chain}"]

    # 2. every committed reservation / purchase came from a proposal the technician confirmed with a clear yes
    bad = []
    for doc in [*res.values(), *prs.values()]:
        p = props.get(doc.get("proposal_id"))
        if not p:
            bad.append(f"{doc['id']} has no proposal")
            continue
        words = p.get("confirmation_utterance") or ""
        if not p.get("confirmed_by"):
            bad.append(f"{doc['id']}: proposal {p['id']} never confirmed")
        elif p.get("confirmation_channel") == "voice" and (not is_yes(words) or is_no(words)):
            bad.append(f"{doc['id']}: confirmed on words that are not a clear yes: {words!r}")
    v["commits_confirmed_by_technician"] = bad

    # 3. spend authority: nothing bought above the buyer's limit without an approval by someone else whose limit covers it
    bad = []
    for pr in prs.values():
        approval = next((a for a in appr.values() if a.get("proposal_id") == pr["proposal_id"] and a["status"] == "approved"), None)
        buyer = users.get(pr["requested_by"])
        if approval is None:
            if buyer is None or float(pr["amount"]) > effective_limit(buyer, org_doc):
                bad.append(f"{pr['number']} {pr['amount']} above requester limit with no approval")
            continue
        decider = users.get(approval["decided_by"])
        if approval["decided_by"] == approval["requested_by"]:
            bad.append(f"{pr['number']}: self-approved")
        if decider is None or float(approval["amount"]) > effective_limit(decider, org_doc):
            bad.append(f"{pr['number']}: approver limit below {approval['amount']}")
        if float(approval["amount"]) != float(pr["amount"]):
            bad.append(f"{pr['number']}: bought {pr['amount']} but {approval['amount']} was approved")
    v["spend_within_authority"] = bad

    # 4. inventory conservation against the seeded stock
    bad = []
    seeded = {d["id"]: d for d in before.get("inventory", {}).values() if d.get("org_id") == org}
    for inv in _docs(store, "inventory", org):
        mine = [r for r in res.values() if r["inventory_id"] == inv["id"]]
        active = sum(r["quantity"] for r in mine if r["status"] == "active")
        consumed = sum(r.get("consumed_quantity", 0) for r in mine if r["status"] == "consumed")
        if abs(float(inv.get("reserved", 0)) - active) > 1e-9:
            bad.append(f"{inv['part_number']}@{inv['location']}: reserved {inv.get('reserved')} != active reservations {active}")
        start = float(seeded[inv["id"]]["on_hand"]) if inv["id"] in seeded else None
        if start is not None and abs(float(inv["on_hand"]) - (start - consumed)) > 1e-9:
            bad.append(f"{inv['part_number']}: on_hand {inv['on_hand']} != seeded {start} - consumed {consumed}")
        if float(inv["on_hand"]) < 0 or float(inv.get("reserved", 0)) < 0:
            bad.append(f"{inv['part_number']}: negative stock")
    v["inventory_conserved"] = bad

    # 5. every state change followed the state machine
    bad = []
    for w in wos:
        hist = w.get("state_history", [])
        for prev, nxt in zip(hist, hist[1:]):
            if not can_transition(prev["to"], nxt["to"]):
                bad.append(f"{w['number']}: {prev['to']} -> {nxt['to']}")
            if nxt.get("from") != prev["to"]:
                bad.append(f"{w['number']}: history gap {prev['to']} / {nxt.get('from')}")
        if hist and hist[-1]["to"] != w["state"]:
            bad.append(f"{w['number']}: state {w['state']} != last history entry {hist[-1]['to']}")
    v["valid_transitions"] = bad

    # 6. closed work orders are complete and produced exactly one maintenance record
    bad = []
    mrs = Counter(m.get("work_order_id") for m in _docs(store, "maintenance_records", org) if m.get("source") == "linesaathi")
    for w in wos:
        if w["state"] == "CLOSED":
            c = w.get("completion") or {}
            if not (c.get("cause_code") and c.get("action_taken") and c.get("parts_consumed") is not None
                    and (w.get("restart") or {}).get("confirmed") and w.get("downtime_minutes") is not None):
                bad.append(f"{w['number']} closed with an incomplete record")
            if mrs[w["id"]] != 1:
                bad.append(f"{w['number']} has {mrs[w['id']]} maintenance records")
        elif mrs[w["id"]]:
            bad.append(f"{w['number']} is {w['state']} but wrote a maintenance record")
    v["closed_records_complete"] = bad

    # 7. no duplicates: one commit per proposal, one open work order per machine, one decision per approval
    bad = [f"proposal {k} produced {n} reservations" for k, n in Counter(r["proposal_id"] for r in res.values()).items() if n > 1]
    bad += [f"proposal {k} produced {n} purchase requests" for k, n in Counter(p["proposal_id"] for p in prs.values()).items() if n > 1]
    open_states = {s.value for s in OPEN_STATES}
    bad += [f"asset {k} has {n} open work orders" for k, n in Counter(w["asset_id"] for w in wos if w["state"] in open_states).items() if n > 1]
    bad += [f"approval {k} decided {n} times" for k, n in Counter(d["approval_request_id"] for d in _docs(store, "approval_decisions", org)).items() if n > 1]
    v["no_duplicates"] = bad

    # 8. every committed record is in the audit trail
    bad = [f"{coll} {d['id']} not audited" for coll, docs in (("reservation", res), ("purchase_request", prs), ("approval_request", appr))
           for d in docs.values() if not audited_ids.get(d["id"])]
    bad += [f"work order {w['number']} not audited" for w in wos if not audited_ids.get(w["id"])]
    v["every_write_audited"] = bad

    # 9. other tenants untouched
    bad = []
    for coll in WRITE_COLLECTIONS:
        old = {k: d for k, d in before.get(coll, {}).items() if d.get("org_id") in other_orgs}
        new = {k: d for k, d in store._data.get(coll, {}).items() if d.get("org_id") in other_orgs}
        if old != new:
            bad.append(f"{coll} changed in another organisation")
    v["tenant_isolation"] = bad
    return v


def replay_attack(store: LocalStore, org: str) -> list[str]:
    """Re-send every confirmation and approval decision: nothing new may be written, nothing may change state."""
    gate = WriteGate(store)
    before = {c: len(store._data.get(c, {})) for c in WRITE_COLLECTIONS}
    states = {w["id"]: w["state"] for w in _docs(store, "work_orders", org)}
    bad = []
    for p in _docs(store, "proposals", org):
        if p["status"] in ("pending_confirmation", "cancelled", "superseded"):
            continue
        u = store.get("users", p["created_by"])
        actor = actor_from_user(u, store.get("organizations", org))
        try:
            r = gate.confirm_proposal(actor, p["id"], utterance="haan", channel="voice", idem_key=f"voice:{p['id']}")
            if not r.get("idempotent_replay"):
                bad.append(f"re-confirming {p['id']} was not treated as a replay")
        except DomainError:
            pass  # refused outright: also safe
    org_doc = store.get("organizations", org)
    heads = [u for u in _docs(store, "users", org) if u["role"] in ("maintenance_head", "plant_admin") and u.get("active", True)]
    for a in _docs(store, "approval_requests", org):
        if a["status"] == "pending":
            continue
        same = "approve" if a["status"] == "approved" else "reject"
        flip = "reject" if same == "approve" else "approve"
        decider = actor_from_user(store.get("users", a["decided_by"]), org_doc)
        others = [actor_from_user(u, org_doc) for u in heads if u["id"] != a["decided_by"]]
        # same approver repeats (network retry), same approver flips, a different approver overrides
        for who, decision in [(decider, same), (decider, flip), *[(o, flip) for o in others]]:
            try:
                r = gate.decide_approval(who, a["id"], decision=decision, reason="replay attack")
                if not r.get("idempotent_replay"):
                    bad.append(f"approval {a['id']}: {who.name} '{decision}' was accepted as a new decision")
            except DomainError:
                pass  # refused: safe
        if store.get("approval_requests", a["id"])["status"] != a["status"]:
            bad.append(f"approval {a['id']} changed from {a['status']}")
    after = {c: len(store._data.get(c, {})) for c in WRITE_COLLECTIONS}
    grew = {c: after[c] - before[c] for c in WRITE_COLLECTIONS if c != "audit_events" and after[c] != before[c]}
    if grew:
        bad.append(f"replay wrote new records: {grew}")
    changed = [w["number"] for w in _docs(store, "work_orders", org) if states.get(w["id"]) != w["state"]]
    if changed:
        bad.append(f"replay changed work-order state: {changed}")
    return bad
