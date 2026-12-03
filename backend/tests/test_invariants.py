"""The zero-error checker must itself be shown to catch errors: tamper with the ledger, or break the gate, and
the invariants / scenario runner must fail. (A checker that never fails proves nothing.)"""
from __future__ import annotations

import pytest

from app.core import context
from app.eval import invariants
from app.eval.matrix import BREAKDOWNS, SPEAKERS, matrix
from app.eval.scenarios import SCENARIOS, _fresh_store, run_scenario


def _completed(idx: int = 0):
    store = _fresh_store()
    before = invariants.snapshot(store)
    r = run_scenario(SCENARIOS[idx], store=store)
    assert r["passed"], r
    return store, before


def _violations(store, before):
    return {k: v for k, v in invariants.check_all(store, "org_demo", before, ["org_shakti"]).items() if v}


def test_clean_run_has_no_violations():
    store, before = _completed()
    assert _violations(store, before) == {}
    assert invariants.replay_attack(store, "org_demo") == []


def test_unapproved_purchase_is_caught():
    store, before = _completed()
    pr = store.query("purchase_requests", [("org_id", "==", "org_demo")])[0]
    store.create("purchase_requests", "pr_forged", {**pr, "number": "PR-999", "amount": 95000.0, "proposal_id": "prop_forged"})
    v = _violations(store, before)
    assert "spend_within_authority" in v and "commits_confirmed_by_technician" in v and "every_write_audited" in v


def test_amount_changed_after_approval_is_caught():
    store, before = _completed()
    pr = store.query("purchase_requests", [("org_id", "==", "org_demo")])[0]
    store.update("purchase_requests", pr["id"], {"amount": pr["amount"] + 5000})
    assert "spend_within_authority" in _violations(store, before)


def test_stock_drift_and_bad_transition_and_unconfirmed_commit_are_caught():
    store, before = _completed(4)  # reservation path
    inv = store.query("inventory", [("org_id", "==", "org_demo"), ("part_number", "==", "BRG-6205")])[0]
    store.update("inventory", inv["id"], {"on_hand": inv["on_hand"] - 1})
    wo = store.query("work_orders", [("org_id", "==", "org_demo")])[0]
    store.update("work_orders", wo["id"], {"state_history": [*wo["state_history"], {"from": "CLOSED", "to": "REPORTED", "at": "x"}],
                                           "state": "REPORTED"})
    prop = store.query("proposals", [("org_id", "==", "org_demo"), ("kind", "==", "reserve_part")])[0]
    store.update("proposals", prop["id"], {"confirmation_utterance": "nahi"})
    v = _violations(store, before)
    assert {"inventory_conserved", "valid_transitions", "commits_confirmed_by_technician"} <= set(v)


def test_other_tenant_change_is_caught():
    store, before = _completed()
    store.update("inventory", "inv_shakti_sk250", {"on_hand": 0.0})
    assert "tenant_isolation" in _violations(store, before)


def test_replay_that_writes_is_caught(monkeypatch):
    store, _ = _completed()
    from app.services.gate import WriteGate

    def leaky(self, actor, approval_id, **kw):  # a broken gate that records every repeated decision
        store.create("approval_decisions", f"dup_{len(store._data['approval_decisions'])}",
                     {"org_id": actor.org_id, "approval_request_id": approval_id, "decision": "approved"})
        return {}

    monkeypatch.setattr(WriteGate, "decide_approval", leaky)
    bad = invariants.replay_attack(store, "org_demo")
    assert any("new decision" in b for b in bad) and any("wrote new records" in b for b in bad)


def test_runner_fails_when_the_spend_gate_regresses(monkeypatch):
    """If technicians silently got an unlimited limit, the demo purchase would skip approval: the runner must fail it."""
    real = context.effective_limit
    monkeypatch.setattr(context, "effective_limit", lambda u, org: 1e9 if u["role"] == "technician" else real(u, org))
    r = run_scenario(SCENARIOS[0])
    assert not r["passed"]
    assert not r["checks"]["approver"] or r["errors"]


def test_matrix_shape():
    m = matrix()
    assert len(BREAKDOWNS) == 20 and len(m) == 100
    assert {(s.speaker, s.lang) for s in m} == set(SPEAKERS)
    assert all(b["say"].keys() == {"hi", "kn", "ta", "te", "en"} for b in BREAKDOWNS)


@pytest.mark.parametrize("sc", matrix(), ids=[s.id for s in matrix()])
def test_matrix_scenario(sc):
    r = run_scenario(sc)
    assert r["passed"], {"checks": {k: v for k, v in r["checks"].items() if not v}, "errors": r["errors"],
                         "violations": r["violations"], "conversation": r["conversation"]}
