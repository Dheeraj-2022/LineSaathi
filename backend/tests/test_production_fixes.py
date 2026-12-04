"""Production-readiness fixes (3 Dec 2026): token redaction in logs, demo-login switch, prompt language, Live task cleanup."""
from __future__ import annotations

import asyncio
import logging

import pytest

from app.agent import gemini
from app.agent.prompts import build_system_prompt
from app.agent.tools import AgentSession, Toolbox
from app.config import get_settings
from app.core import logredact
from tests.test_live_bridge import FakeClient, FakeLive


def test_tokens_are_redacted_from_server_logs(caplog):
    logredact.install()
    logredact.install()  # idempotent
    assert logging.getLogger("uvicorn.error").filters.count(logredact._FILTER) == 1
    with caplog.at_level(logging.INFO, logger="uvicorn.error"):
        logging.getLogger("uvicorn.error").info('%s - "WebSocket %s" [accepted]', "127.0.0.1:5000", "/ws/events?token=eyJhbGci.secret.sig")
    with caplog.at_level(logging.INFO, logger="uvicorn.access"):
        logging.getLogger("uvicorn.access").info('%s - "%s %s HTTP/%s" %d', "1.2.3.4:1", "GET", "/ws/voice?a=1&token=abc.def&b=2", "1.1", 101)
    text = caplog.text
    assert "eyJhbGci" not in text and "abc.def" not in text
    assert "/ws/events?token=[redacted]" in text and "a=1&token=[redacted]&b=2" in text


def test_redact_leaves_other_text_alone():
    assert logredact.redact("GET /api/work-orders?state=OPEN") == "GET /api/work-orders?state=OPEN"
    assert logredact.redact("tokens=3 used") == "tokens=3 used"


def test_health_reports_demo_login_switch(client, monkeypatch):
    assert client.get("/api/health").json()["demo_logins"] is True
    monkeypatch.setattr(get_settings(), "show_demo_logins", False)
    assert client.get("/api/health").json()["demo_logins"] is False


def test_prompt_names_the_app_language_and_tool_error_language(store, actor):
    s = AgentSession(store=store, actor=actor("usr_ravi"), mode="gemini_live", model="m", language="kn")
    p = build_system_prompt(s)
    assert "The app is set to Kannada" in p
    assert "explain briefly in the technician's language" in p
    assert "never read them out in English to a non-English speaker" in p


def test_romanised_tamil_from_live_is_tamil():
    from app.services.language import detect_language

    # Gemini Live transcript of voice-pack clip S14 (Tamil speaker), 3 Dec 2026; was detected as English
    s14 = "Delta VFD-V la OL2 motor overload alarm vanthiruchu. Load check panrathu thavira vera entha parameter check pannanum?"
    assert detect_language(s14) == "ta"
    assert detect_language("What is the pressure? Enter the value") == "en"


@pytest.mark.asyncio
async def test_cancelled_live_session_leaves_no_pending_tasks(store, actor, monkeypatch):
    """The browser leaving cancels run(); uplink/downlink must be cancelled too ("Task was destroyed but it is pending")."""
    live = FakeLive()
    live._turns = []  # Gemini says nothing: downlink waits, uplink waits for audio
    monkeypatch.setattr(gemini, "make_client", lambda **_: FakeClient(live))
    session = AgentSession(store=store, actor=actor("usr_ravi"), mode="gemini_live", model="gemini-3.8-live")
    session.start()

    async def send(_m):
        return None

    bridge = gemini.LiveBridge(session, Toolbox(session), send)
    before = asyncio.all_tasks()
    run = asyncio.create_task(bridge.run())
    await asyncio.sleep(0.2)
    run.cancel()
    with pytest.raises(asyncio.CancelledError):
        await run
    await asyncio.sleep(0)
    leftover = [t for t in asyncio.all_tasks() - before if not t.done() and t is not asyncio.current_task()]
    assert not [t for t in leftover if "_uplink" in repr(t) or "_downlink" in repr(t)]
