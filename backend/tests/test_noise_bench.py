"""Noise benchmark harness: audio mixing math, manifest handling, and a full run through the Live bridge
with a fake Gemini (whose 'brain' is the offline agent) including a barge-in during the read-back."""
from __future__ import annotations

import asyncio
import csv
import math
import re
from array import array
from types import SimpleNamespace as NS

import pytest

from app.agent import gemini
from app.agent.offline import OfflineAgent
from app.agent.tools import Toolbox
from app.eval import noise_bench as nb
from app.eval.scenarios import SCENARIOS


def speech_like(seconds: float = 1.5, f0: float = 180.0) -> array:
    """Syllable-like bursts with pauses (enough structure for voiced-frame RMS)."""
    n = int(seconds * nb.RATE)
    out = array("h", bytes(2 * n))
    for i in range(n):
        t = i / nb.RATE
        env = max(0.0, math.sin(2 * math.pi * 3 * t)) ** 2
        out[i] = int(9000 * env * (math.sin(2 * math.pi * f0 * t) + 0.5 * math.sin(2 * math.pi * 2 * f0 * t)))
    return out


@pytest.mark.parametrize("snr", [20.0, 10.0, 5.0, 0.0])
def test_mix_hits_target_snr(snr):
    s, noise = speech_like(), nb.synthetic_floor_noise(3.0)
    m = nb.mix(s, noise, snr)
    assert len(m) == len(s)
    assert abs(nb.measured_snr(s, m) - snr) < 0.6


def test_synthetic_noise_is_deterministic_and_loud():
    a, b = nb.synthetic_floor_noise(1.0), nb.synthetic_floor_noise(1.0)
    assert a == b and nb.rms(a) > 1000


def test_wav_roundtrip_resample_and_stereo(tmp_path):
    import wave

    p = tmp_path / "st.wav"
    with wave.open(str(p), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(48000)
        w.writeframes(array("h", [1000, 3000] * 4800).tobytes())  # 0.1 s stereo
    x = nb.read_wav(p)
    assert len(x) == 1600 and abs(x[100] - 2000) <= 1


def _write_clips(tmp_path, sc, barge_step=None):
    rows = []
    spoken = [s for s in sc.steps if s[0] == "say"]
    for i, _ in enumerate(spoken):
        nb.write_wav(tmp_path / f"s{i}.wav", speech_like(0.6, 150 + 10 * i))
        rows.append({"scenario": str(sc.id), "step": i, "file": f"s{i}.wav", "barge_in": "1" if i == barge_step else ""})
    with (tmp_path / "manifest.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["scenario", "step", "file", "barge_in"])
        w.writeheader()
        w.writerows(rows)
    return spoken


def test_manifest_validation_and_dry_run(tmp_path, capsys):
    sc = SCENARIOS[4]
    _write_clips(tmp_path, sc)
    with (tmp_path / "manifest.csv").open("a", encoding="utf-8") as f:
        f.write("1,0,missing.wav,\nNOPE,0,s0.wav,\n")
    ready, problems = nb.validate(nb.load_manifest(tmp_path))
    assert [str(s.id) for s, _ in ready] == [str(sc.id)]
    assert any("unknown scenario 'NOPE'" in p for p in problems) and any(p.startswith("1:") for p in problems)
    nb.main(["--clips", str(tmp_path), "--synthetic-noise", "--snr", "10,clean", "--dry-run"])
    assert (tmp_path / "mixed" / f"{sc.id}_0_10dB.wav").exists() and (tmp_path / "mixed" / f"{sc.id}_0_clean.wav").exists()
    out = capsys.readouterr().out
    assert "target 10.0 dB -> measured" in out


class OfflineBrainLive:
    """A fake Gemini Live session. It 'hears' the scenario's scripted line for each push-to-talk utterance,
    reasons with the offline agent, and speaks its reply as several audio chunks over time (so the harness
    can barge in). An interruption is acknowledged only after one more in-flight chunk, like the real API."""

    def __init__(self, session, script: list[str]):
        self.s = session
        self.script = list(script)
        self.agent = OfflineAgent(session, Toolbox(session))
        self.q: asyncio.Queue = asyncio.Queue()
        self.speaking: asyncio.Task | None = None
        self.interrupts = 0

    async def send_realtime_input(self, **kw):
        if "activity_start" in kw and self.speaking and not self.speaking.done():
            self.speaking.cancel()
            await self.q.put(self._audio(b"in-flight"))  # generated before the interruption was seen
            await self.q.put(self._sc(interrupted=True))
            self.interrupts += 1
        if "activity_end" in kw:
            heard = self.script.pop(0)
            await self.q.put(self._sc(input_transcription=NS(text=heard)))
            await asyncio.sleep(0)
            self.speaking = asyncio.create_task(self._reply(heard))

    async def send_client_content(self, turns=None, turn_complete=True):
        text = turns.parts[0].text
        m = re.search(r"was (APPROVED|REJECTED) by (.+?)[.:] ", text)
        pr = re.search(r"Purchase request (PR-\d+)", text)
        ev = {"type": "approval.decided", "work_order_id": self.s.work_order_id, "decision": "approved" if m.group(1) == "APPROVED" else "rejected",
              "decided_by": m.group(2), "reason": text.split(": ", 1)[-1], "purchase_request_number": pr.group(1) if pr else None}
        reply = await asyncio.to_thread(self.agent.on_event, ev)
        self.speaking = asyncio.create_task(self._say(reply or ""))

    async def send_tool_response(self, function_responses):
        pass

    async def _reply(self, heard: str):
        reply = await asyncio.to_thread(self.agent.handle, heard)
        await self._say(reply)

    async def _say(self, reply: str):
        await self.q.put(self._sc(output_transcription=NS(text=reply)))
        for i in range(6):
            await self.q.put(self._audio(f"chunk{i}".encode()))
            await asyncio.sleep(0.03)
        await self.q.put(self._sc(turn_complete=True))

    @staticmethod
    def _sc(**kw):
        base = dict(input_transcription=None, output_transcription=None, model_turn=None, interrupted=None, turn_complete=None)
        base.update(kw)
        return NS(server_content=NS(**base), tool_call=None, go_away=None)

    def _audio(self, b: bytes):
        return self._sc(model_turn=NS(parts=[NS(inline_data=NS(data=b))]))

    async def receive(self):
        while True:
            yield await self.q.get()


@pytest.mark.asyncio
async def test_full_noisy_run_with_barge_in(tmp_path, monkeypatch):
    sc = SCENARIOS[0]  # demo: approval path, 6 spoken lines
    spoken = _write_clips(tmp_path, sc, barge_step=3)  # "haan" spoken over the agent's read-back
    ready, problems = nb.validate(nb.load_manifest(tmp_path))
    assert not problems
    fakes = {}

    def make_client(**_):
        class Ctx:
            async def __aenter__(self_inner):
                return fakes["live"]

            async def __aexit__(self_inner, *a):
                return False

        return NS(aio=NS(live=NS(connect=lambda model, config: Ctx())))

    real_bridge = gemini.LiveBridge

    class Bridge(real_bridge):
        def __init__(self, session, toolbox, send):
            super().__init__(session, toolbox, send)
            fakes["live"] = OfflineBrainLive(session, [s[1] for s in spoken])

    monkeypatch.setattr(gemini, "make_client", make_client)
    monkeypatch.setattr(gemini, "LiveBridge", Bridge)
    _, clips = ready[0]
    r = await nb.run_live(sc, clips, nb.synthetic_floor_noise(2.0), 5.0, realtime=False, quiet=0.25, turn_timeout=10, barge_after_ms=40)
    assert r["passed"], {"failed": [k for k, v in r["checks"].items() if not v], "errors": r["errors"], "convo": r["conversation"]}
    assert r["final_state"] == "CLOSED" and r["snr_db"] == 5.0
    assert r["voice"]["barge_ins"] == 1 and r["voice"]["barge_ins_acknowledged"] == 1
    assert r["voice"]["stale_audio_chunks_dropped"] >= 1
    assert fakes["live"].interrupts == 1

    nb.write_report([r], tmp_path / "rep.md", "SYNTHETIC", "fake-live")
    rep = (tmp_path / "rep.md").read_text(encoding="utf-8")
    assert "| 5 dB | 1 | 1 | 1/1 | 1/1 | 0 |" in rep and "within limit" in rep
