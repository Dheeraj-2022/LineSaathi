"""Rate limits on the paid Gemini paths (/ws/voice). The offline agent is never limited."""
from __future__ import annotations

import pytest

from app.agent import gemini
from app.config import get_settings
from app.core import ratelimit
from app.core.ratelimit import Concurrency, SlidingWindow

RAVI = "ravi@demo.linesaathi.in"
PASSWORD = "LineSaathi@2026"


def test_sliding_window_counts_then_frees():
    w = SlidingWindow()
    assert w.hit("u", 2, 60, now=0) is None
    assert w.hit("u", 2, 60, now=1) is None
    assert w.hit("u", 2, 60, now=10) == 50  # oldest hit (t=0) leaves the window at t=60
    assert w.hit("other", 2, 60, now=10) is None  # keys are independent
    assert w.hit("u", 2, 60, now=60) is None
    assert w.hit("u", 0, 60, now=60) is None  # 0 = unlimited


def test_concurrency_slots():
    c = Concurrency()
    assert c.acquire("u", 1)
    assert not c.acquire("u", 1)
    c.release("u")
    assert c.acquire("u", 1)


class FakeTextAgent:
    """Stands in for GeminiTextAgent: counts the turns that would have been sent to Gemini."""

    calls = 0

    def __init__(self, session, tools):
        pass

    async def handle(self, text):
        FakeTextAgent.calls += 1
        return f"reply {FakeTextAgent.calls}"

    async def on_event_text(self, text):
        return ""


@pytest.fixture
def gemini_text(monkeypatch):
    st = get_settings()
    monkeypatch.setattr(st, "gemini_api_key", "test-key")  # gemini_enabled -> True
    monkeypatch.setattr(gemini, "GeminiTextAgent", FakeTextAgent)
    FakeTextAgent.calls = 0
    ratelimit.reset_all()
    yield st
    ratelimit.reset_all()


def _token(client):
    return client.post("/api/auth/login", json={"email": RAVI, "password": PASSWORD}).json()["token"]


def _next(ws, types):
    for _ in range(20):
        m = ws.receive_json()
        if m["type"] in types:
            return m
    raise AssertionError(f"no {types} message")


def test_turns_per_minute_limit_stops_gemini_calls(client, gemini_text, monkeypatch):
    monkeypatch.setattr(gemini_text, "voice_turns_per_minute", 2)
    with client.websocket_connect(f"/ws/voice?token={_token(client)}") as ws:
        ws.send_json({"type": "start", "mode": "text", "language": "hi"})
        assert _next(ws, {"session"})["mode"] == "gemini_text"
        for i in (1, 2):
            ws.send_json({"type": "text", "text": f"turn {i}"})
            assert _next(ws, {"transcript"})["role"] == "technician"
            assert _next(ws, {"transcript"})["text"] == f"reply {i}"
        ws.send_json({"type": "text", "text": "turn 3"})
        err = _next(ws, {"error", "transcript"})
        assert err["type"] == "error" and err["code"] == "rate_limited" and 0 < err["retry_after_s"] <= 60
    assert FakeTextAgent.calls == 2


def test_concurrent_and_hourly_session_limits(client, gemini_text, monkeypatch):
    monkeypatch.setattr(gemini_text, "voice_concurrent_sessions", 1)
    monkeypatch.setattr(gemini_text, "voice_sessions_per_hour", 2)
    tok = _token(client)
    with client.websocket_connect(f"/ws/voice?token={tok}") as first:
        first.send_json({"type": "start", "mode": "text"})
        assert _next(first, {"session"})
        with client.websocket_connect(f"/ws/voice?token={tok}") as second:
            second.send_json({"type": "start", "mode": "text"})
            err = _next(second, {"error", "session"})
            assert err["type"] == "error" and err["code"] == "rate_limited"
        first.send_json({"type": "close"})
    # the slot is freed when the first session ends; this is the 2nd start this hour
    with client.websocket_connect(f"/ws/voice?token={tok}") as again:
        again.send_json({"type": "start", "mode": "text"})
        assert _next(again, {"session", "error"})["type"] == "session"
        again.send_json({"type": "close"})
    with client.websocket_connect(f"/ws/voice?token={tok}") as third:
        third.send_json({"type": "start", "mode": "text"})
        err = _next(third, {"error", "session"})
        assert err["type"] == "error" and "this hour" in err["message"]


def test_offline_agent_is_not_limited(client, monkeypatch):
    st = get_settings()
    monkeypatch.setattr(st, "voice_concurrent_sessions", 1)
    monkeypatch.setattr(st, "voice_turns_per_minute", 1)
    ratelimit.reset_all()
    tok = _token(client)
    with client.websocket_connect(f"/ws/voice?token={tok}") as a, client.websocket_connect(f"/ws/voice?token={tok}") as b:
        for ws in (a, b):
            ws.send_json({"type": "start", "mode": "auto"})
            assert _next(ws, {"session", "error"})["mode"] == "offline"
        for text in ("Line 3 ka press band", "haan"):
            a.send_json({"type": "text", "text": text})
            assert _next(a, {"transcript", "error"})["type"] == "transcript"


def test_live_utterance_over_limit_never_reaches_gemini(client, gemini_text, monkeypatch):
    import base64
    import time

    from tests.test_barge_in import Client, QueueLive

    live = QueueLive()
    monkeypatch.setattr(gemini, "make_client", lambda **_: Client(live))
    monkeypatch.setattr(gemini_text, "voice_turns_per_minute", 1)
    pcm = base64.b64encode(b"\x00\x00" * 320).decode()
    with client.websocket_connect(f"/ws/voice?token={_token(client)}") as ws:
        ws.send_json({"type": "start", "mode": "live"})
        assert _next(ws, {"session"})["mode"] == "gemini_live"
        for _ in range(2):  # the 1st utterance is allowed, the 2nd is over the limit
            for m in ({"type": "activity_start"}, {"type": "audio", "data": pcm}, {"type": "activity_end"}):
                ws.send_json(m)
        err = _next(ws, {"error"})
        assert err["code"] == "rate_limited"
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline and len(live.sent) < 3:
            time.sleep(0.02)
        ws.send_json({"type": "close"})
    kinds = [next(iter(s)) for s in live.sent if isinstance(s, dict)]
    assert kinds.count("activity_start") == 1 and kinds.count("activity_end") == 1 and kinds.count("audio") == 1
