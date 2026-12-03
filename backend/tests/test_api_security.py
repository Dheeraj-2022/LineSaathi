"""Authentication, authorisation, tenant isolation and governance through the HTTP API."""
from __future__ import annotations

import pytest

from app.db.store import AppendOnlyViolation
from app.services.audit import verify_chain


def test_register_and_login(client):
    r = client.post("/api/auth/register", json={"org_name": "Sri Lakshmi Gears", "admin_name": "Deepa", "email": "deepa@slg.example",
                                                "password": "supersecret1"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["user"]["role"] == "plant_admin" and not body["user"]["onboarding_complete"]
    h = {"Authorization": f"Bearer {body['token']}"}
    # duplicate email
    assert client.post("/api/auth/register", json={"org_name": "X Org", "admin_name": "Dev", "email": "deepa@slg.example",
                                                   "password": "supersecret1"}).status_code == 409
    # onboarding: factory -> line -> part -> asset -> user
    f = client.post("/api/factories", json={"name": "Plant 1", "location": "Coimbatore"}, headers=h).json()
    ln = client.post("/api/lines", json={"factory_id": f["id"], "name": "Line 1"}, headers=h).json()
    assert ln["number"] == "1"
    client.post("/api/parts", json={"part_number": "GB-1", "name": "Gearbox", "suppliers": [{"name": "Dealer", "price": 5000}]}, headers=h)
    a = client.post("/api/assets", json={"code": "HOB-1", "name": "Hobbing machine", "type": "hobbing", "line_id": ln["id"],
                                         "aliases": ["hobbing"], "compatible_parts": ["GB-1"]}, headers=h)
    assert a.status_code == 201, a.text
    u = client.post("/api/users", json={"name": "Tech One", "email": "t1@slg.example", "role": "technician", "password": "password12",
                                        "line_ids": [ln["id"]]}, headers=h)
    assert u.status_code == 201 and "password_hash" not in u.json()
    assert client.post("/api/auth/login", json={"email": "t1@slg.example", "password": "password12"}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "t1@slg.example", "password": "wrong-pass"}).status_code == 401
    # new org cannot see demo org's data
    assets = client.get("/api/assets", headers=h).json()
    assert [x["code"] for x in assets] == ["HOB-1"]


def test_unauthenticated_and_bad_token(client):
    assert client.get("/api/work-orders").status_code == 401
    assert client.get("/api/work-orders", headers={"Authorization": "Bearer nonsense"}).status_code == 401


def test_role_based_access(client, login):
    tech, admin, sup = login("ravi@demo.linesaathi.in"), login("admin@demo.linesaathi.in"), login("suresh@demo.linesaathi.in")
    assert client.get("/api/analytics/kpis", headers=tech).status_code == 403
    assert client.get("/api/analytics/kpis", headers=sup).status_code == 200
    assert client.post("/api/users", json={"name": "X", "email": "x@x.example", "role": "technician", "password": "password12"},
                       headers=sup).status_code == 403
    assert client.get("/api/approvals", headers=tech).status_code == 403
    assert client.get("/api/audit", headers=tech).status_code == 403
    assert client.post("/api/users", json={"name": "X", "email": "x@x.example", "role": "technician", "password": "password12"},
                       headers=tech).status_code == 403
    for headers in (tech, sup, admin, login("anand@demo.linesaathi.in")):  # every role may report by voice
        assert "voice.use" in client.get("/api/auth/me", headers=headers).json()["permissions"]
    me = client.get("/api/auth/me", headers=sup).json()
    assert me["approval_limit"] == 10000 and "approval.decide" in me["permissions"]


def test_cross_tenant_access_blocked(client, login):
    other = login("vikram@shakti.example")
    demo = login("ravi@demo.linesaathi.in")
    wo = client.post("/api/work-orders", json={"asset_id": "ast_pr250", "symptoms": "pressure drop"}, headers=demo).json()["work_order"]
    # Shakti technician cannot read, act on or even detect the demo org's records
    assert client.get(f"/api/work-orders/{wo['id']}", headers=other).status_code == 404
    assert client.get("/api/assets/ast_pr250", headers=other).status_code == 404
    assert client.post("/api/work-orders", json={"asset_id": "ast_pr250", "symptoms": "x fault"}, headers=other).status_code == 404
    assert client.post(f"/api/work-orders/{wo['id']}/proposals", json={"kind": "purchase_request", "params": {"part_number": "SK-250"}},
                       headers=other).status_code == 404
    # both orgs have a "PR-250" and "SK-250": each resolves only its own
    r = client.post("/api/assets/resolve", json={"text": "bada press"}, headers=other).json()
    assert r["asset"]["asset_id"] == "ast_shakti_press"
    inv = client.get("/api/inventory", headers=other).json()
    assert all(i["org_id"] == "org_shakti" for i in inv)


def test_approval_flow_over_http_with_limit_and_idempotency(client, login, store):
    ravi, suresh, anand = login("ravi@demo.linesaathi.in"), login("suresh@demo.linesaathi.in"), login("anand@demo.linesaathi.in")
    wo = client.post("/api/work-orders", json={"asset_id": "ast_pr250", "symptoms": "pressure drop"}, headers=ravi).json()["work_order"]
    # the client cannot inject a price: amount is computed server-side
    p = client.post(f"/api/work-orders/{wo['id']}/proposals",
                    json={"kind": "purchase_request", "params": {"part_number": "SK-250", "quantity": 1, "amount": 1, "unit_price": 1}},
                    headers=ravi).json()["proposal"]
    assert p["payload"]["amount"] == 18000
    c1 = client.post(f"/api/proposals/{p['id']}/confirm", headers={**ravi, "Idempotency-Key": "k1"})
    c2 = client.post(f"/api/proposals/{p['id']}/confirm", headers={**ravi, "Idempotency-Key": "k1"})
    assert c1.status_code == 200 and c2.status_code == 200 and c2.json().get("idempotent_replay")
    assert len(store.query("approval_requests", [("work_order_id", "==", wo["id"])])) == 1
    appr = c1.json()["approval"]
    lst = client.get("/api/approvals?status=pending", headers=suresh).json()
    assert lst[0]["can_decide"] is False  # visible to the supervisor, but above his limit
    r = client.post(f"/api/approvals/{appr['id']}/decision", json={"decision": "approve"}, headers=suresh)
    assert r.status_code == 403 and r.json()["error"] == "limit_exceeded"
    # technician cannot approve at all
    assert client.post(f"/api/approvals/{appr['id']}/decision", json={"decision": "approve"}, headers=ravi).status_code == 403
    ok = client.post(f"/api/approvals/{appr['id']}/decision", json={"decision": "approve"}, headers=anand)
    assert ok.status_code == 200 and ok.json()["purchase_request"]["number"] == "PR-311"
    dup = client.post(f"/api/approvals/{appr['id']}/decision", json={"decision": "approve"}, headers=anand)
    assert dup.status_code == 200 and dup.json().get("idempotent_replay")
    assert len(store.query("purchase_requests", [("work_order_id", "==", wo["id"])])) == 1
    # restart + close via UI
    r = client.post(f"/api/work-orders/{wo['id']}/restart", json={"restart_ok": True, "cause_code": "HYD-SEAL-LEAK",
                                                                   "action_taken": "Replaced seal kit SK-250",
                                                                   "parts_consumed": [{"part_number": "SK-250", "quantity": 1}]}, headers=ravi)
    assert r.status_code == 200, r.text
    detail = client.get(f"/api/work-orders/{wo['id']}", headers=ravi).json()
    assert detail["work_order"]["state"] == "CLOSED"
    assert detail["decisions"][0]["actor_name"] == "Anand Kulkarni"
    assert client.get("/api/audit/verify", headers=anand).json()["valid"]


def test_audit_is_append_only(store, gate, actor):
    gate.open_work_order(actor("usr_ravi"), asset_id="ast_cv03", symptoms="belt slip")
    ev = store.query("audit_events", [("org_id", "==", "org_demo")], limit=1)[0]
    with pytest.raises(AppendOnlyViolation):
        store.update("audit_events", ev["id"], {"summary": "tampered"})
    with pytest.raises(AppendOnlyViolation):
        store.delete("audit_events", ev["id"])
    with pytest.raises(AppendOnlyViolation):
        store.set("audit_events", ev["id"], {**ev, "summary": "tampered"})
    with pytest.raises(AppendOnlyViolation):
        store.update("approval_decisions", "x", {})
    # tampering at the raw storage level is detected by the hash chain
    store._data["audit_events"][ev["id"]]["summary"] = "tampered"
    assert not verify_chain(store, "org_demo")["valid"]


def test_admin_limits_are_configurable(client, login, store):
    admin = login("admin@demo.linesaathi.in")
    r = client.patch("/api/org", json={"role_limits": {"supervisor": 20000}}, headers=admin)
    assert r.status_code == 200
    ravi = login("ravi@demo.linesaathi.in")
    wo = client.post("/api/work-orders", json={"asset_id": "ast_pr250", "symptoms": "pressure drop"}, headers=ravi).json()["work_order"]
    p = client.post(f"/api/work-orders/{wo['id']}/proposals", json={"kind": "purchase_request", "params": {"part_number": "SK-250"}},
                    headers=ravi).json()["proposal"]
    assert p["payload"]["approver"]["user_id"] == "usr_suresh"  # ₹18,000 now within the supervisor limit


def test_csv_import(client, login):
    admin = login("admin@demo.linesaathi.in")
    csv = "Item Code,Closing Quantity,Godown\nSK-250,2,Main Stores · Bin B-14\nHF-10,9,Main Stores · Bin B-02\nBAD-1,1,X\n"
    r = client.post("/api/import/tally", files={"file": ("stock.csv", csv, "text/csv")}, headers=admin).json()
    assert r["updated"] == 2 and len(r["errors"]) == 1
    inv = {i["part_number"]: i for i in client.get("/api/inventory", headers=admin).json()}
    assert inv["SK-250"]["on_hand"] == 2


def test_handover_and_dashboard(client, login):
    sup = login("suresh@demo.linesaathi.in")
    h = client.post("/api/handovers", json={"hours": 12, "languages": ["en", "ta", "hi", "kn", "te"]}, headers=sup).json()
    assert set(h["summaries"]) == {"en", "ta", "hi", "kn", "te"} and "ஷிஃப்ட்" in h["summaries"]["ta"]
    assert "షిఫ్ట్ హ్యాండోవర్" in h["summaries"]["te"]
    d = client.get("/api/dashboard", headers=sup).json()
    assert "kpis" in d and "pending_approvals" in d


def test_spa_deep_links_are_not_shadowed_by_build_assets(tmp_path, monkeypatch):
    """Reloading /assets/<asset id> must return the app, while real build files under /assets/ are still served."""
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.main import create_app

    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<!doctype html><div id=root></div>", encoding="utf-8")
    (tmp_path / "assets" / "index-abc.js").write_text("console.log(1)", encoding="utf-8")
    monkeypatch.setattr(get_settings(), "frontend_dist", str(tmp_path))
    with TestClient(create_app()) as c:
        assert "id=root" in c.get("/assets/ast_pr250").text
        assert c.get("/assets/index-abc.js").text == "console.log(1)"
        assert "id=root" in c.get("/documents").text
        assert c.get("/../backend/.env").status_code in (200, 404) and "GEMINI" not in c.get("/../backend/.env").text
