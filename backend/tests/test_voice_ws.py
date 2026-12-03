"""Voice WebSocket end to end (offline mode: no Gemini key in tests)."""
from __future__ import annotations


def _until(ws, pred, limit=40):
    for _ in range(limit):
        m = ws.receive_json()
        if pred(m):
            return m
    raise AssertionError("expected message not received")


def _agent_says(ws):
    return _until(ws, lambda m: m["type"] == "transcript" and m["role"] == "agent" and m.get("final"))["text"]


def test_voice_session_full_flow(client, login, store):
    tok = client.post("/api/auth/login", json={"email": "ravi@demo.linesaathi.in", "password": "LineSaathi@2026"}).json()["token"]
    anand = login("anand@demo.linesaathi.in")
    with client.websocket_connect(f"/ws/voice?token={tok}") as ws:
        ws.send_json({"type": "start", "mode": "auto", "language": "hi"})
        sess = _until(ws, lambda m: m["type"] == "session")
        assert sess["mode"] == "offline" and "Offline agent" in sess["labels"]
        assert "Namaste Ravi" in _agent_says(ws)
        ws.send_json({"type": "text", "text": "Line 3 ka press band, pressure drop. Last month jaisa."})
        assert "WO-1042" in _agent_says(ws)
        ws.send_json({"type": "text", "text": "haan"})
        assert "₹18,000" in _agent_says(ws)
        ws.send_json({"type": "text", "text": "haan"})
        assert "S, K, do, paanch, zero" in _agent_says(ws)
        # confirm with the on-screen button instead of voice
        wf = _until(ws, lambda m: m["type"] == "workflow" and m.get("proposal") and m["proposal"]["status"] == "pending_confirmation")
        ws.send_json({"type": "ui_confirm", "proposal_id": wf["proposal"]["id"]})
        assert "Anand Kulkarni" in _agent_says(ws)
        appr = client.get("/api/approvals?status=pending", headers=anand).json()[0]
        assert client.post(f"/api/approvals/{appr['id']}/decision", json={"decision": "approve"}, headers=anand).status_code == 200
        assert "PR-311" in _agent_says(ws)  # pushed into the conversation by the event hub
        ws.send_json({"type": "text", "text": "machine chalu ho gayi"})
        assert "Hydraulic seal leak" in _agent_says(ws)
        ws.send_json({"type": "text", "text": "haan"})
        assert "close ho gaya" in _agent_says(ws)
    wo = store.get("work_orders", "wo_org_demo_1042")
    assert wo["state"] == "CLOSED"
    assert store.query("voice_sessions", [("user_id", "==", "usr_ravi")])[0]["ended_at"]


def test_voice_open_to_every_role_but_rejects_bad_token(client):
    for email, name in (("admin@demo.linesaathi.in", "Priya"), ("anand@demo.linesaathi.in", "Anand")):
        tok = client.post("/api/auth/login", json={"email": email, "password": "LineSaathi@2026"}).json()["token"]
        with client.websocket_connect(f"/ws/voice?token={tok}") as ws:
            ws.send_json({"type": "start", "mode": "auto", "language": "en"})
            assert _until(ws, lambda m: m["type"] in ("session", "error"))["type"] == "session"
            assert name in _agent_says(ws)
    with client.websocket_connect("/ws/voice?token=bad") as ws:
        try:
            ws.receive_json()
            raise AssertionError("should be closed")
        except Exception:
            pass
