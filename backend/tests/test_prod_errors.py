"""Production error handling: every Firestore query has its index, a missing index degrades instead of failing,
and an unexpected error still answers in the API's JSON error shape.

Background: on Cloud Run, "Verify integrity" on the Audit page returned a plain-text 500 because verify_chain sorted
audit_events by seq ascending and firestore.indexes.json only had (org_id, seq DESC). LocalStore needs no indexes, so
nothing else caught it.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.db import store as st

INDEX_FILE = Path(__file__).resolve().parents[2] / "firestore.indexes.json"
EQ = {"==", "in"}


def _declared() -> set[tuple[str, tuple[str, ...], tuple[str, str]]]:
    out = set()
    for ix in json.loads(INDEX_FILE.read_text(encoding="utf-8"))["indexes"]:
        f = ix["fields"]
        out.add((ix["collectionGroup"], tuple(sorted(x["fieldPath"] for x in f[:-1])), (f[-1]["fieldPath"], f[-1]["order"])))
    return out


def _needed(coll: str, filters: list[tuple[str, str]], order_by: str | None, desc: bool):
    """The composite index Firestore requires for this query shape, or None when single-field indexes suffice."""
    eq = {f for f, op in filters if op in EQ}
    other = {f for f, op in filters if op not in EQ}
    if not order_by:
        assert not other, f"range/array filter without order_by on {coll}: extend this check"
        return None  # equality-only: Firestore merges single-field indexes
    assert not other - {order_by}, f"range/array filter on a field other than the sort field ({coll}): extend this check"
    prefix = tuple(sorted(eq - {order_by}))
    if not prefix:
        return None
    return coll, prefix, (order_by, "DESCENDING" if desc else "ASCENDING")


@pytest.fixture
def recorded(monkeypatch):
    seen: set = set()
    orig = st.LocalStore._query_nolock

    def rec(self, collection, filters, order_by, desc, limit):
        seen.add((collection, tuple((f, op) for f, op, _ in filters or []), order_by, bool(desc)))
        return orig(self, collection, filters, order_by, desc, limit)

    monkeypatch.setattr(st.LocalStore, "_query_nolock", rec)
    return seen


def test_every_api_read_has_its_firestore_index(client, login, store, recorded):
    asset = store.query("assets", [])[0]
    r = client.post("/api/work-orders", headers=login("ravi@demo.linesaathi.in"),
                    json={"asset_id": asset["id"], "symptoms": "Spindle bearing noise and vibration", "severity": "high", "language": "en"})
    assert r.status_code == 201, r.text
    wo = r.json() if "id" in r.json() else r.json()["work_order"]
    appr = (store.query("approval_requests", []) or [None])[0]
    paths = ["/api/me", "/api/system/status", "/api/org", "/api/factories", "/api/lines", "/api/users", "/api/assets",
             f"/api/assets/{asset['id']}", "/api/parts", "/api/inventory", "/api/cause-codes", "/api/documents",
             "/api/documents/search?q=bearing", "/api/documents/library", "/api/analytics/baseline",
             "/api/analytics/voice-quality", "/api/integrations", "/api/work-orders", "/api/work-orders?open=true",
             "/api/work-orders?state=reported", f"/api/work-orders?asset_id={asset['id']}", f"/api/work-orders/{wo['id']}",
             f"/api/work-orders/{wo['id']}/diagnosis-candidates", "/api/approvals", "/api/approvals?status=pending",
             "/api/purchase-requests", "/api/audit?limit=500", f"/api/audit?work_order_id={wo['id']}",
             "/api/audit?action=workorder.created", "/api/audit/verify", "/api/analytics/kpis", "/api/dashboard",
             "/api/handovers", "/api/notifications", "/api/voice-sessions"]
    if appr:
        paths.append(f"/api/approvals/{appr['id']}")
    for email in ("admin@demo.linesaathi.in", "anand@demo.linesaathi.in", "suresh@demo.linesaathi.in", "ravi@demo.linesaathi.in"):
        h = login(email)
        for p in paths:
            r = client.get(p, headers=h)
            assert r.status_code < 500, f"{email} GET {p}: {r.status_code} {r.text[:200]}"

    declared = _declared()
    missing = sorted({n for q in recorded if (n := _needed(*q)) and n not in declared})
    assert not missing, f"queries without a composite index in firestore.indexes.json: {missing}"


def test_verify_chain_uses_a_declared_index(store, recorded):
    from app.services.audit import verify_chain

    org = store.query("organizations", [])[0]["id"]
    assert verify_chain(store, org)["valid"]
    declared = _declared()
    assert all((n := _needed(*q)) is None or n in declared for q in recorded)


class _FakeQuery:
    def __init__(self, docs, fail):
        self._docs, self._fail = docs, fail

    def stream(self, transaction=None):
        from google.api_core.exceptions import FailedPrecondition

        if self._fail:
            raise FailedPrecondition("The query requires an index. You can create it here: https://console...")
        for d in self._docs:
            yield type("Snap", (), {"id": d["id"], "to_dict": lambda self, d=d: dict(d)})()


def test_firestore_missing_index_falls_back_to_in_memory_sort():
    pytest.importorskip("google.api_core")
    fs = st.FirestoreStore.__new__(st.FirestoreStore)
    docs = [{"id": "a", "seq": 2}, {"id": "b", "seq": 3}, {"id": "c", "seq": 1}]
    fs._build_query = lambda coll, filters, order_by, desc, limit: _FakeQuery(docs, fail=bool(order_by))
    assert [d["seq"] for d in fs.query("audit_events", [("org_id", "==", "o")], order_by="seq")] == [1, 2, 3]
    assert [d["seq"] for d in fs.query("audit_events", [("org_id", "==", "o")], order_by="seq", desc=True, limit=2)] == [3, 2]


def test_unexpected_error_returns_json_500(store):
    from fastapi.testclient import TestClient

    from app.main import create_app

    app = create_app()

    @app.get("/api/_boom")
    def boom():
        raise RuntimeError("secret internal detail")

    # the SPA catch-all is registered first when a frontend build exists: put the test route ahead of it
    app.router.routes.insert(0, app.router.routes.pop())
    with TestClient(app, raise_server_exceptions=False) as c:
        r = c.get("/api/_boom")
    assert r.status_code == 500
    body = r.json()
    assert body["error"] == "internal" and body["details"]["error_id"] in body["message"]
    assert "secret internal detail" not in r.text
