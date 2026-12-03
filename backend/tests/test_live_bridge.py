"""Gemini Live bridge protocol test with a scripted fake Live session (no network)."""
from __future__ import annotations

import asyncio
import base64
from types import SimpleNamespace as NS

import pytest

from app.agent import gemini
from app.agent.tools import AgentSession, Toolbox


def sc(**kw):
    base = dict(input_transcription=None, output_transcription=None, model_turn=None, interrupted=None, turn_complete=None)
    base.update(kw)
    return NS(server_content=NS(**base), tool_call=None, go_away=None)


SCRIPT = [
    sc(input_transcription=NS(text="Line 3 ka press band, ")),
    sc(input_transcription=NS(text="pressure drop")),
    NS(server_content=None, go_away=None, tool_call=NS(function_calls=[
        NS(id="call-1", name="identify_asset", args={"spoken_reference": "Line 3 ka press"}),
        NS(id="call-2", name="report_breakdown", args={"asset_code": "PR-250", "symptoms": "pressure drop"}),
    ])),
    sc(model_turn=NS(parts=[NS(inline_data=NS(data=b"\x01\x02\x03\x04"))]), output_transcription=NS(text="PR-250, WO-1042 khol diya.")),
    sc(interrupted=True),
    sc(turn_complete=True),
]


class FakeLive:
    def __init__(self):
        self.sent: list = []
        self.tool_responses: list = []
        self._turns = [SCRIPT]

    async def send_realtime_input(self, **kw):
        self.sent.append(kw)

    async def send_client_content(self, **kw):
        self.sent.append(("client_content", kw))

    async def send_tool_response(self, function_responses):
        self.tool_responses.extend(function_responses)

    async def receive(self):
        if self._turns:
            for m in self._turns.pop(0):
                yield m
                await asyncio.sleep(0)
        else:
            await asyncio.sleep(3600)
            yield None  # pragma: no cover


class FakeClient:
    def __init__(self, live):
        self.aio = NS(live=NS(connect=self._connect))
        self._live = live
        self.config = None

    def _connect(self, model, config):
        self.model, self.config = model, config
        live = self._live

        class Ctx:
            async def __aenter__(self_inner):
                return live

            async def __aexit__(self_inner, *a):
                return False

        return Ctx()


@pytest.mark.asyncio
async def test_live_bridge_round_trip(store, actor, monkeypatch):
    live = FakeLive()
    client = FakeClient(live)
    monkeypatch.setattr(gemini, "make_client", lambda **_: client)
    session = AgentSession(store=store, actor=actor("usr_ravi"), mode="gemini_live", model="gemini-3.8-live")
    session.start()
    out: list[dict] = []

    async def send(m):
        out.append(m)

    bridge = gemini.LiveBridge(session, Toolbox(session), send)
    await bridge.inbound.put({"type": "activity_start"})
    await bridge.inbound.put({"type": "audio", "data": base64.b64encode(b"\x00\x00" * 160).decode()})
    await bridge.inbound.put({"type": "activity_end"})

    async def closer():
        await asyncio.sleep(3)
        await bridge.inbound.put({"type": "close"})

    asyncio.create_task(closer())
    await asyncio.wait_for(bridge.run(), timeout=5)

    # config: push-to-talk, transcription with custom vocabulary, blocking tools
    cfg = client.config
    assert client.model == "gemini-3.8-live"
    assert cfg.realtime_input_config.automatic_activity_detection.disabled is True
    vocab = cfg.input_audio_transcription.custom_vocabulary
    assert "bada press" in vocab and "dodda press" in vocab
    # no asset codes, not even spelled as an alias: the recogniser wrote "CNC-07" / "VFD-25" for words it lost
    # (Vertex bench, 3 Dec 2026)
    assert not {"PR-250", "PR 250", "PR-250 drive", "CNC-07", "VFD-25"} & set(vocab)
    assert {f.name for f in cfg.tools[0].function_declarations} >= {"identify_asset", "confirm_pending_action"}
    # uplink: activity markers + 16 kHz PCM
    assert "activity_start" in live.sent[0] and live.sent[1]["audio"].mime_type == "audio/pcm;rate=16000" and "activity_end" in live.sent[2]
    # tool calls answered with matching ids and non-empty status/message
    assert [r.id for r in live.tool_responses] == ["call-1", "call-2"]
    assert all(r.response["status"] == "ok" and r.response["message"] for r in live.tool_responses)
    assert session.work_order_id and store.get("work_orders", session.work_order_id)["number"] == "WO-1042"
    # downlink: audio relayed, interruption forwarded, transcripts persisted
    kinds = [m["type"] for m in out]
    assert "audio" in kinds and "interrupted" in kinds and "turn_complete" in kinds
    assert base64.b64decode(next(m for m in out if m["type"] == "audio")["data"]) == b"\x01\x02\x03\x04"
    roles = [e["role"] for e in store.query("transcript_entries", [("session_id", "==", session.id)], order_by="at")]
    assert roles == ["technician", "agent"]
    assert store.query("transcript_entries", [("role", "==", "technician")])[0]["text"] == "Line 3 ka press band, pressure drop"
