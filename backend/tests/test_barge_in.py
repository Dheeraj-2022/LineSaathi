"""Barge-in on a noisy floor: the technician's press always wins, stale agent audio never plays over them,
machine noise can never interrupt, and every barge-in is measured."""
from __future__ import annotations

import asyncio
import base64
from types import SimpleNamespace as NS

import pytest

from app.agent import gemini
from app.agent.tools import AgentSession, Toolbox
from app.core.context import Tenant
from app.services.voice_quality import voice_quality


def sc(**kw):
    base = dict(input_transcription=None, output_transcription=None, model_turn=None, interrupted=None, turn_complete=None)
    base.update(kw)
    return NS(server_content=NS(**base), tool_call=None, go_away=None)


def audio(b: bytes, text: str | None = None):
    return sc(model_turn=NS(parts=[NS(inline_data=NS(data=b))]), output_transcription=NS(text=text) if text else None)


class QueueLive:
    """Fake Live session whose server messages are pushed by the test, so timing is controlled."""

    def __init__(self):
        self.q: asyncio.Queue = asyncio.Queue()
        self.sent: list = []

    async def send_realtime_input(self, **kw):
        self.sent.append(kw)

    async def send_client_content(self, **kw):
        self.sent.append(("client_content", kw))

    async def send_tool_response(self, function_responses):
        pass

    async def receive(self):
        while True:
            m = await self.q.get()
            yield m


class Client:
    def __init__(self, live):
        self.aio = NS(live=NS(connect=self._connect))
        self._live = live

    def _connect(self, model, config):
        live = self._live

        class Ctx:
            async def __aenter__(self_inner):
                return live

            async def __aexit__(self_inner, *a):
                return False

        return Ctx()


async def settle():
    for _ in range(20):
        await asyncio.sleep(0)


def played(out):
    return [base64.b64decode(m["data"]) for m in out if m["type"] == "audio"]


@pytest.fixture
def rig(store, actor, monkeypatch):
    live = QueueLive()
    monkeypatch.setattr(gemini, "make_client", lambda **_: Client(live))
    session = AgentSession(store=store, actor=actor("usr_ravi"), mode="gemini_live", model="gemini-3.8-live")
    session.start()
    out: list[dict] = []

    async def send(m):
        out.append(m)

    bridge = gemini.LiveBridge(session, Toolbox(session), send)
    return live, bridge, session, out


@pytest.mark.asyncio
async def test_barge_in_drops_stale_audio_and_is_measured(rig, store):
    live, bridge, session, out = rig
    task = asyncio.create_task(bridge.run())
    await settle()

    await live.q.put(audio(b"OLD1", "PR-250 ka seal kit, S K do paanch"))
    await settle()
    assert played(out) == [b"OLD1"]

    # technician presses talk while the agent is still speaking (floor noise is irrelevant: only the press counts)
    await bridge.inbound.put({"type": "activity_start"})
    await settle()
    assert any(m["type"] == "interrupted" and m.get("reason") == "barge_in" for m in out)
    assert "activity_start" in live.sent[-1]

    # audio the model generated before it saw the interruption must not play over the technician
    await live.q.put(audio(b"STALE", "zero ... dealer se"))
    await bridge.inbound.put({"type": "audio", "data": base64.b64encode(b"\x00\x00" * 320).decode()})
    await bridge.inbound.put({"type": "activity_end"})
    await settle()
    assert b"STALE" not in played(out)

    await live.q.put(sc(interrupted=True))
    await live.q.put(sc(input_transcription=NS(text="ruko, OEM wala lo")))
    await live.q.put(audio(b"NEW", "Theek hai, OEM supplier"))
    await live.q.put(sc(turn_complete=True))
    await settle()
    assert played(out) == [b"OLD1", b"NEW"]

    summ = session.metrics_summary()
    assert summ["barge_ins"] == 1 and summ["barge_ins_acknowledged"] == 1 and summ["stale_audio_chunks_dropped"] == 1
    # the interrupted agent line is saved as cut off, and the technician's barge-in words are kept
    await bridge.writes_done()  # store writes run off the audio path
    texts = [(e["role"], e["text"]) for e in store.query("transcript_entries", [("session_id", "==", session.id)], order_by="at")]
    assert ("agent", "PR-250 ka seal kit, S K do paanch …") in texts
    assert ("technician", "ruko, OEM wala lo") in texts

    await bridge.inbound.put({"type": "close"})
    await asyncio.wait_for(task, 2)
    session.end()
    assert store.get("voice_sessions", session.id)["metrics"]["barge_ins"] == 1


@pytest.mark.asyncio
async def test_noise_without_press_never_interrupts(rig):
    """Continuous floor noise reaching the mic is not streamed and cannot interrupt: Gemini's VAD is off (push-to-talk)."""
    live, bridge, session, out = rig
    task = asyncio.create_task(bridge.run())
    await settle()
    await live.q.put(audio(b"A1"))
    await live.q.put(audio(b"A2"))
    await live.q.put(sc(turn_complete=True))
    await settle()
    assert played(out) == [b"A1", b"A2"]
    assert not any(m["type"] == "interrupted" for m in out)
    assert session.metrics_summary()["barge_ins"] == 0
    await bridge.inbound.put({"type": "close"})
    await asyncio.wait_for(task, 2)


@pytest.mark.asyncio
async def test_barge_in_grace_period_if_no_ack(rig, monkeypatch):
    """If Gemini never acknowledges the interruption, audio resumes shortly after release instead of going silent forever."""
    live, bridge, session, out = rig
    monkeypatch.setattr(gemini.LiveBridge, "BARGE_GRACE_S", 0.05)
    task = asyncio.create_task(bridge.run())
    await settle()
    await live.q.put(audio(b"OLD"))
    await settle()
    await bridge.inbound.put({"type": "activity_start"})
    await bridge.inbound.put({"type": "activity_end"})
    await settle()
    await live.q.put(audio(b"STALE"))
    await settle()
    await asyncio.sleep(0.1)
    await live.q.put(audio(b"ANSWER"))
    await settle()
    assert played(out) == [b"OLD", b"ANSWER"]
    await bridge.inbound.put({"type": "close"})
    await asyncio.wait_for(task, 2)


def test_utterance_metrics_clamped_and_reported(store, actor):
    s = AgentSession(store=store, actor=actor("usr_ravi"), mode="offline")
    s.start()
    s.record_utterance({"snr_db": 3.2, "speech_dbfs": -20, "noise_dbfs": -23.2, "clipped_pct": 4, "duration_ms": 2100,
                        "barge_in": True, "playback_stop_ms": 12})
    s.record_utterance({"snr_db": "loud", "speech_dbfs": 50, "clipped_pct": -3})  # junk from a client is clamped / nulled
    s.record_utterance({"snr_db": 24, "speech_dbfs": -14, "noise_dbfs": -38, "clipped_pct": 0, "duration_ms": 1500})
    s.end()
    rows = store.query("voice_utterance_metrics", [("session_id", "==", s.id)])
    junk = next(r for r in rows if r["snr_db"] is None)
    assert junk["speech_dbfs"] == 0.0 and junk["clipped_pct"] == 0.0
    vq = voice_quality(Tenant(store, "org_demo"))
    assert vq["utterances"] == 3 and vq["snr_db"]["n"] == 2 and vq["low_snr_share_pct"] == 50
    assert vq["barge_in"]["count"] == 1 and vq["barge_in"]["playback_stop_ms_median"] == 12
    assert vq["barge_in"]["false_triggers_possible"] is False


def test_voice_quality_api(client, login):
    assert client.get("/api/analytics/voice-quality", headers=login("ravi@demo.linesaathi.in")).status_code == 403
    r = client.get("/api/analytics/voice-quality", headers=login("suresh@demo.linesaathi.in"))
    assert r.status_code == 200 and r.json()["stop_rule"]["threshold_pct"] == 10
