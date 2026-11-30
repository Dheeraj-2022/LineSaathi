"""Noisy shop-floor benchmark for Gemini Live: real recorded speech + floor noise at fixed SNRs, with barge-in.

What it proves (when run with GEMINI_API_KEY): for each scripted breakdown, the technician's *recorded* voice,
mixed with *recorded* (or, if none is available yet, clearly labelled synthetic) machine noise at
20 / 10 / 5 / 0 dB SNR, streamed through the production Live bridge, ends in the right state with the exact
asset and part number, with no wrong committed write, and that barge-ins (technician talks over the read-back)
cut the agent off, drop stale audio and are acknowledged by Gemini.

Inputs
  --clips DIR        recordings + manifest.csv  (columns: scenario, step, file[, barge_in])
                     scenario = an id from app.eval.scenarios / app.eval.matrix (e.g. 1, M05-kn); step = index of the
                     scenario's spoken lines (0 = report); barge_in = 1 to start this line while the agent is still talking.
                     WAV, mono or stereo, 16-bit, any common rate (resampled to 16 kHz).
  --noise FILE.wav   floor recording (compressor, presses, grinders). Without it, --synthetic-noise must be given.
  --snr 20,10,5,0    SNR levels in dB (speech RMS over voiced frames vs noise RMS).

Modes
  --dry-run          no Gemini: validate the manifest, write the mixed WAVs to --out-dir and report measured SNR.
  (default)          drive the real Gemini Live API; writes docs/NOISE_BENCH_RESULTS.md

Run:  python -m app.eval.noise_bench --clips floor_test/ravi --noise floor_test/press_shop.wav --snr 20,10,5,0
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import csv
import math
import random
import time
import wave
from array import array
from dataclasses import dataclass, field
from pathlib import Path

RATE = 16000
CHUNK = 640  # 40 ms, same as the tablet's AudioWorklet


# ------------------------------------------------------------------ audio utilities (pure python, no numpy needed)
def read_wav(path: Path) -> array:
    with wave.open(str(path), "rb") as w:
        ch, width, rate, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        if width != 2:
            raise ValueError(f"{path}: only 16-bit PCM WAV is supported (got {8 * width}-bit)")
        raw = array("h")
        raw.frombytes(w.readframes(n))
    if ch > 1:
        raw = array("h", (int(sum(raw[i:i + ch]) / ch) for i in range(0, len(raw), ch)))
    return resample(raw, rate, RATE)


def write_wav(path: Path, samples: array, rate: int = RATE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(samples.tobytes())


def resample(x: array, src: int, dst: int) -> array:
    if src == dst or not x:
        return array("h", x)
    n = int(len(x) * dst / src)
    out = array("h", bytes(2 * n))
    ratio = src / dst
    for i in range(n):
        p = i * ratio
        j = int(p)
        f = p - j
        a = x[j]
        b = x[j + 1] if j + 1 < len(x) else a
        out[i] = int(a + (b - a) * f)
    return out


def rms(x, start: int = 0, end: int | None = None) -> float:
    end = len(x) if end is None else end
    if end <= start:
        return 0.0
    return math.sqrt(sum(v * v for v in x[start:end]) / (end - start))


def voiced_rms(x: array, frame: int = 320, floor_db: float = 30.0) -> float:
    """RMS over frames within ``floor_db`` of the loudest frame (excludes leading/trailing silence)."""
    frames = [rms(x, i, min(len(x), i + frame)) for i in range(0, len(x), frame)]
    if not frames:
        return 0.0
    loud = max(frames)
    if loud <= 0:
        return 0.0
    keep = [f for f in frames if f > 0 and 20 * math.log10(f / loud) > -floor_db]
    return math.sqrt(sum(f * f for f in keep) / len(keep))


def mix(speech: array, noise: array, snr_db: float | None, offset: int = 0) -> array:
    """Add looped noise to speech so that voiced-speech RMS / noise RMS == snr_db. ``None`` returns clean speech."""
    if snr_db is None or not noise:
        return array("h", speech)
    seg = array("h", (noise[(offset + i) % len(noise)] for i in range(len(speech))))
    s, n = voiced_rms(speech), rms(seg)
    if n == 0 or s == 0:
        return array("h", speech)
    gain = s / (n * 10 ** (snr_db / 20))
    return array("h", (max(-32768, min(32767, int(a + gain * b))) for a, b in zip(speech, seg)))


def measured_snr(clean: array, mixed: array) -> float:
    noise = array("h", (max(-32768, min(32767, m - c)) for c, m in zip(clean, mixed)))
    n = rms(noise)
    return float("inf") if n == 0 else 20 * math.log10(voiced_rms(clean) / n)


def synthetic_floor_noise(seconds: float = 20.0, seed: int = 7) -> array:
    """Stand-in for a press-shop recording: 50 Hz hum + harmonics, a compressor whine, broadband rumble and
    hammer / press impacts. Deterministic. Results using it are labelled 'synthetic' in the report:
    record the real floor for evidence."""
    rnd = random.Random(seed)
    n = int(seconds * RATE)
    out = array("h", bytes(2 * n))
    brown = 0.0
    next_hit, hit_left, hit_amp = int(0.5 * RATE), 0, 0.0
    for i in range(n):
        t = i / RATE
        v = 0.0
        for k, a in ((50, 0.30), (100, 0.20), (150, 0.12), (250, 0.06)):
            v += a * math.sin(2 * math.pi * k * t)
        v += 0.04 * math.sin(2 * math.pi * 1180 * t)  # compressor / motor whine
        brown = 0.985 * brown + 0.15 * rnd.uniform(-1, 1)
        v += 0.35 * brown + 0.10 * rnd.uniform(-1, 1)
        if i >= next_hit:
            hit_left, hit_amp, next_hit = int(0.12 * RATE), rnd.uniform(0.6, 1.0), i + int(rnd.uniform(0.7, 1.4) * RATE)
        if hit_left > 0:
            v += hit_amp * math.exp(-(0.12 * RATE - hit_left) / (0.02 * RATE)) * rnd.uniform(-1, 1)
            hit_left -= 1
        out[i] = max(-32768, min(32767, int(v * 9000)))
    return out


# ------------------------------------------------------------------ manifest
@dataclass
class Clip:
    step: int
    path: Path
    barge_in: bool = False
    audio: array = field(default_factory=lambda: array("h"))


def load_manifest(clips_dir: Path) -> dict[str, dict[int, Clip]]:
    mf = clips_dir / "manifest.csv"
    if not mf.exists():
        raise SystemExit(f"{mf} not found (columns: scenario, step, file[, barge_in])")
    out: dict[str, dict[int, Clip]] = {}
    with mf.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            sid = row["scenario"].strip()
            out.setdefault(sid, {})[int(row["step"])] = Clip(int(row["step"]), clips_dir / row["file"].strip(),
                                                             (row.get("barge_in") or "").strip() in ("1", "yes", "true"))
    return out


def scenario_index() -> dict[str, object]:
    from app.eval.scenarios import suites

    return {str(sc.id): sc for scs in suites("all").values() for sc in scs}


def validate(manifest: dict[str, dict[int, Clip]]) -> tuple[list[tuple[object, dict[int, Clip]]], list[str]]:
    idx = scenario_index()
    ready, problems = [], []
    for sid, clips in sorted(manifest.items()):
        sc = idx.get(sid)
        if sc is None:
            problems.append(f"unknown scenario '{sid}'")
            continue
        spoken = [s for s in sc.steps if s[0] == "say"]
        missing = [i for i in range(len(spoken)) if i not in clips]
        if missing:
            problems.append(f"{sid}: no recording for spoken step(s) {missing} ({[spoken[i][1] for i in missing]})")
            continue
        bad = [c.path.name for c in clips.values() if not c.path.exists()]
        if bad:
            problems.append(f"{sid}: missing file(s) {bad}")
            continue
        for c in clips.values():
            c.audio = read_wav(c.path)
        ready.append((sc, clips))
    return ready, problems


# ------------------------------------------------------------------ live run
class _Monitor:
    """Watches what the bridge sends to the 'tablet': turns, audio, transcripts, barge-in acknowledgements."""

    def __init__(self):
        self.msgs: list[dict] = []
        self.last_activity = time.perf_counter()
        self.audio_since_send = 0
        self.heard: list[str] = []
        self.pending = False  # we spoke / sent an event and the agent has not completed a turn since

    def sent(self) -> None:
        self.pending = True
        self.audio_since_send = 0
        self.last_activity = time.perf_counter()

    async def send(self, m: dict) -> None:
        self.msgs.append(m)
        self.last_activity = time.perf_counter()
        if m["type"] == "audio":
            self.audio_since_send += 1
        if m["type"] == "turn_complete":
            self.pending = False
        if m["type"] == "transcript" and m.get("role") == "technician" and m.get("final"):
            self.heard.append(m["text"])

    async def idle(self, quiet: float, timeout: float) -> bool:
        """The agent has completed its turn (if one was due) and nothing has arrived for ``quiet`` seconds."""
        start = time.perf_counter()
        while time.perf_counter() - start < timeout:
            if not self.pending and time.perf_counter() - self.last_activity >= quiet:
                return True
            await asyncio.sleep(0.05)
        return False

    async def agent_speaking(self, timeout: float) -> bool:
        start = time.perf_counter()
        while time.perf_counter() - start < timeout:
            if self.audio_since_send > 0:
                return True
            await asyncio.sleep(0.02)
        return False


async def run_live(sc, clips: dict[int, Clip], noise: array, snr: float | None, *, realtime: bool = True, quiet: float = 1.5,
                   turn_timeout: float = 45.0, barge_after_ms: int = 700) -> dict:
    from app.agent.gemini import LiveBridge
    from app.agent.tools import AgentSession, Toolbox
    from app.api.voice import _event_text
    from app.core.context import actor_from_user
    from app.eval.scenarios import decide, evaluate, prepare

    store, before = prepare(sc)
    u = store.get("users", sc.speaker)
    actor = actor_from_user(u, store.get("organizations", u["org_id"]))
    session = AgentSession(store=store, actor=actor, mode="gemini_live", model="live", language=sc.lang)
    session.start()
    mon = _Monitor()
    bridge = LiveBridge(session, Toolbox(session), mon.send)
    task = asyncio.create_task(bridge.run())
    errors: list[str] = []
    convo: list[str] = []
    said = 0
    try:
        await asyncio.sleep(1.0)
        for step in sc.steps:
            if task.done():
                errors.append(f"Live session ended early: {task.exception()!r}")
                break
            if step[0] == "say":
                clip = clips[said]
                pcm = mix(clip.audio, noise, snr, offset=said * 7919)
                if clip.barge_in:
                    if not await mon.agent_speaking(turn_timeout):
                        errors.append(f"step {said}: agent never spoke, so no barge-in was possible")
                    await asyncio.sleep(barge_after_ms / 1000)
                elif not await mon.idle(quiet, turn_timeout):
                    errors.append(f"step {said}: agent did not finish its turn within {turn_timeout}s")
                await bridge.inbound.put({"type": "activity_start"})
                for i in range(0, len(pcm), CHUNK):
                    await bridge.inbound.put({"type": "audio", "data": base64.b64encode(pcm[i:i + CHUNK].tobytes()).decode()})
                    if realtime:
                        await asyncio.sleep(CHUNK / RATE)
                await bridge.inbound.put({"type": "activity_end"})
                mon.sent()
                next_is_barge = said + 1 in clips and clips[said + 1].barge_in
                if not next_is_barge:  # a barge-in must start while this reply is still being spoken
                    await mon.idle(quiet, turn_timeout)
                convo.append(f"📜 script line {said}{' (barge-in)' if clip.barge_in else ''}: {step[1]}")
                said += 1
            else:
                await mon.idle(quiet, turn_timeout)
                _, ev, err = decide(store, step, session.work_order_id)
                if err:
                    errors.append(err)
                    break
                await bridge.notify(_event_text(ev))
                mon.sent()
                convo.append(f"✅ {ev['decided_by']}: {step[0]}")
        await mon.idle(quiet, turn_timeout)
    finally:
        await bridge.inbound.put({"type": "close"})
        try:
            await asyncio.wait_for(task, 5)
        except Exception:  # noqa: BLE001 - closing a live socket
            task.cancel()
        session.end()
    # what Gemini actually heard (input transcription) and said, as persisted by the bridge
    convo.append("transcript:")
    convo += [f"{'👂 heard' if e['role'] == 'technician' else '🤖 said'}: {e['text']}"
              for e in store.query("transcript_entries", [("session_id", "==", session.id)], order_by="at")]
    r = evaluate(sc, store, session.work_order_id, before, convo, errors, "gemini_live")
    r.update(snr_db=snr, voice=session.metrics_summary(), heard=mon.heard)
    return r


# ------------------------------------------------------------------ report
def write_report(results: list[dict], path: Path, noise_label: str, model: str) -> None:
    from app.eval.scenarios import _failed

    snrs = sorted({r["snr_db"] for r in results}, key=lambda s: -999 if s is None else -s)
    lines = ["# Noisy shop-floor benchmark (Gemini Live, real audio)\n",
             f"Generated {time.strftime('%Y-%m-%d %H:%M')} · model `{model}` · noise: **{noise_label}**\n",
             "| SNR | Runs | Right end state | Asset exact | Part exact | Wrong writes | Barge-ins (acked) | Median ack | Stale audio dropped |",
             "|---|---|---|---|---|---|---|---|---|"]
    for s in snrs:
        rs = [r for r in results if r["snr_db"] == s]
        a = [r for r in rs if "asset" in r["checks"]]
        p = [r for r in rs if "part" in r["checks"]]
        wrong = sum(1 for r in rs if not r["checks"].get("no_wrong_writes", True) or r["violations"])
        acks = sorted(r["voice"]["barge_in_ack_ms_median"] for r in rs if r["voice"].get("barge_in_ack_ms_median") is not None)
        lines.append(f"| {'clean' if s is None else f'{s:g} dB'} | {len(rs)} | {sum(r['checks']['state'] for r in rs)} | "
                     f"{sum(r['checks']['asset'] for r in a)}/{len(a)} | {sum(r['checks']['part'] for r in p)}/{len(p)} | {wrong} | "
                     f"{sum(r['voice']['barge_ins'] for r in rs)} ({sum(r['voice']['barge_ins_acknowledged'] for r in rs)}) | "
                     f"{acks[len(acks) // 2] if acks else '—'} ms | {sum(r['voice']['stale_audio_chunks_dropped'] for r in rs)} |")
    p_all = [r for r in results if "part" in r["checks"]]
    miss = [r for r in p_all if not r["checks"]["part"]]
    worst = max(((sum(1 for r in p_all if r["snr_db"] == s and not r["checks"]["part"]),
                  sum(1 for r in p_all if r["snr_db"] == s)) for s in snrs), key=lambda x: x[0] / max(x[1], 1), default=(0, 0))
    lines += ["", f"Stop rule (submission): part numbers mis-captured more than 1 in 10 in floor noise → worst SNR band "
              f"{worst[0]}/{worst[1]} {'**BREACHED**' if worst[1] and worst[0] / worst[1] > 0.1 else 'within limit'}. "
              f"Overall part capture misses: {len(miss)}/{len(p_all)}.\n", "## Runs\n"]
    for r in results:
        level = "clean" if r["snr_db"] is None else f"{r['snr_db']:g} dB"
        lines.append(f"### {r['id']} @ {level}: {'✅ pass' if r['passed'] else '❌ ' + _failed(r)}\n")
        lines += [f"- {c}" for c in r["conversation"]]
        lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--clips", required=True, type=Path)
    ap.add_argument("--noise", type=Path)
    ap.add_argument("--synthetic-noise", action="store_true", help="use generated machine noise (labelled synthetic)")
    ap.add_argument("--snr", default="20,10,5,0", help="comma-separated dB values; 'clean' for no noise")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out-dir", type=Path, default=None, help="dry run: where mixed WAVs go")
    ap.add_argument("--report", type=Path, default=Path(__file__).resolve().parents[3] / "docs" / "NOISE_BENCH_RESULTS.md")
    ap.add_argument("--fast", action="store_true", help="stream audio faster than real time")
    args = ap.parse_args(argv)
    if bool(args.noise) == bool(args.synthetic_noise):
        raise SystemExit("give exactly one of --noise FILE.wav (recommended: a real floor recording) or --synthetic-noise")
    noise = read_wav(args.noise) if args.noise else synthetic_floor_noise()
    noise_label = f"recorded ({args.noise.name})" if args.noise else "SYNTHETIC (generated hum, whine, rumble and impacts; not a floor recording)"
    snrs = [None if s.strip() == "clean" else float(s) for s in args.snr.split(",")]
    ready, problems = validate(load_manifest(args.clips))
    for p in problems:
        print("SKIP", p)
    if not ready:
        raise SystemExit("no complete scenario recordings to run")
    if args.dry_run:
        out = args.out_dir or args.clips / "mixed"
        for sc, clips in ready:
            for step, c in sorted(clips.items()):
                for s in snrs:
                    m = mix(c.audio, noise, s, offset=step * 7919)
                    write_wav(out / f"{sc.id}_{step}_{'clean' if s is None else f'{s:g}dB'}.wav", m)
                    got = measured_snr(c.audio, m) if s is not None else float("inf")
                    print(f"{sc.id} step {step} target {s} dB -> measured {got:.1f} dB")
        print(f"mixed audio written to {out}")
        return
    from app.config import get_settings

    st = get_settings()
    if not st.gemini_enabled:
        raise SystemExit("Gemini is not configured (GEMINI_API_KEY). Use --dry-run to check recordings and mixing.")
    results = []
    for s in snrs:
        for sc, clips in ready:
            r = asyncio.run(run_live(sc, clips, noise, s, realtime=not args.fast))
            print(("PASS " if r["passed"] else "FAIL ") + f"{sc.id} @ {s} dB  heard: {r['heard']}")
            results.append(r)
    write_report(results, args.report, noise_label, st.gemini_live_model)
    print(f"report -> {args.report}")


if __name__ == "__main__":
    main()
