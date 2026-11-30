"""Store contract: identical semantics on every backend.

LocalStore always runs. FirestoreStore runs when FIRESTORE_EMULATOR_HOST is set, e.g.
    gcloud emulators firestore start --host-port=localhost:8085
    $env:FIRESTORE_EMULATOR_HOST="localhost:8085"; pytest tests/test_store_contract.py
(or `docker compose up firestore` from the repo root).
"""
from __future__ import annotations

import os
import uuid

import pytest

from app.core.context import actor_from_user
from app.db.store import AlreadyExists, AppendOnlyViolation, LocalStore, StoreError
from app.seed.seed_data import seed
from app.services.audit import verify_chain
from app.services.gate import WriteGate

BACKENDS = ["local"] + (["firestore"] if os.environ.get("FIRESTORE_EMULATOR_HOST") else [])


@pytest.fixture(params=BACKENDS)
def any_store(request):
    if request.param == "local":
        yield LocalStore(None)
        return
    import httpx

    from app.db.store import FirestoreStore

    project = f"linesaathi-test-{uuid.uuid4().hex[:8]}"
    s = FirestoreStore(project)
    yield s
    httpx.delete(f"http://{os.environ['FIRESTORE_EMULATOR_HOST']}/emulator/v1/projects/{project}/databases/(default)/documents")


def test_crud_and_queries(any_store):
    s = any_store
    s.create("things", "a", {"org_id": "o1", "n": 1, "tags": ["x"], "nested": {"k": "v"}})
    s.create("things", "b", {"org_id": "o1", "n": 2, "tags": ["y"]})
    s.create("things", "c", {"org_id": "o2", "n": 3, "tags": ["x", "y"]})
    with pytest.raises(AlreadyExists):
        s.create("things", "a", {"org_id": "o1"})
    assert s.get("things", "a")["nested"]["k"] == "v" and s.get("things", "zz") is None
    assert [d["id"] for d in s.query("things", [("org_id", "==", "o1")], order_by="n")] == ["a", "b"]
    assert [d["id"] for d in s.query("things", [("org_id", "==", "o1")], order_by="n", desc=True, limit=1)] == ["b"]
    assert {d["id"] for d in s.query("things", [("n", "in", [1, 3])])} == {"a", "c"}
    assert {d["id"] for d in s.query("things", [("tags", "array_contains", "x")])} == {"a", "c"}
    assert {d["id"] for d in s.query("things", [("n", ">=", 2)])} == {"b", "c"}
    s.update("things", "a", {"n": 10, "nested.k": "w"})
    assert s.get("things", "a")["n"] == 10 and s.get("things", "a")["nested"]["k"] == "w"
    s.delete("things", "b")
    assert s.get("things", "b") is None


def test_transaction_atomic_and_reads_first(any_store):
    s = any_store
    s.create("acct", "a", {"bal": 100})

    def ok(txn):
        a = txn.get("acct", "a")
        txn.update("acct", "a", {"bal": a["bal"] - 30})
        txn.create("acct", "b", {"bal": 30})
        return "done"

    assert s.transaction(ok) == "done"
    assert s.get("acct", "a")["bal"] == 70 and s.get("acct", "b")["bal"] == 30

    def fails(txn):
        txn.get("acct", "a")
        txn.update("acct", "a", {"bal": 0})
        txn.create("acct", "b", {"bal": 1})  # already exists -> whole txn rolls back
        return None

    with pytest.raises(Exception):
        s.transaction(fails)
    assert s.get("acct", "a")["bal"] == 70  # nothing partially applied

    if isinstance(s, LocalStore):  # Firestore raises its own error for this; both forbid it
        def bad_order(txn):
            txn.update("acct", "a", {"bal": 1})
            txn.get("acct", "b")

        with pytest.raises(StoreError):
            s.transaction(bad_order)


def test_append_only(any_store):
    s = any_store
    s.create("audit_events", "e1", {"org_id": "o", "seq": 1})
    for op in (lambda: s.update("audit_events", "e1", {"seq": 2}), lambda: s.delete("audit_events", "e1"),
               lambda: s.set("audit_events", "e1", {"seq": 9})):
        with pytest.raises(AppendOnlyViolation):
            op()


def test_demo_workflow_on_backend(any_store):
    s = any_store
    seed(s)
    gate = WriteGate(s)

    def actor(uid):
        u = s.get("users", uid)
        return actor_from_user(u, s.get("organizations", u["org_id"]))

    ravi = actor("usr_ravi")
    wo = gate.open_work_order(ravi, asset_id="ast_pr250", symptoms="pressure drop")["work_order"]
    p = gate.create_proposal(ravi, wo["id"], "purchase_request", {"part_number": "SK-250", "quantity": 1})["proposal"]
    appr = gate.confirm_proposal(ravi, p["id"], utterance="haan")["approval"]
    out = gate.decide_approval(actor("usr_anand"), appr["id"], decision="approve")
    assert out["purchase_request"]["number"] == "PR-311"
    gate.restart_direct(ravi, wo["id"], {"restart_ok": True, "cause_code": "HYD-SEAL-LEAK", "action_taken": "Replaced seal kit",
                                         "parts_consumed": [{"part_number": "SK-250", "quantity": 1}]})
    assert s.get("work_orders", wo["id"])["state"] == "CLOSED"
    assert verify_chain(s, "org_demo")["valid"]
