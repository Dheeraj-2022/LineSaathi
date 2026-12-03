"""Gemini integrations.

* ``LiveBridge``      - real-time native-audio session with the Gemini Live API
                        (model from GEMINI_LIVE_MODEL, default gemini-3.8-live).
* ``GeminiTextAgent`` - fallback when the browser sends recognised text instead of
                        audio (e.g. Live API unavailable for the project): same tools,
                        regular generate_content with manual function calling.
                        Speech is produced by the browser, so this is NOT native audio.
"""
from __future__ import annotations

import asyncio
import base64
import logging
import re
import time
from typing import Any, Awaitable, Callable

from app.agent.prompts import build_system_prompt
from app.agent.tools import AgentSession, Toolbox, gemini_function_declarations, gemini_text_declarations
from app.config import get_settings
from app.services import knowledge

log = logging.getLogger("linesaathi.gemini")

Send = Callable[[dict], Awaitable[None]]


def make_client(live: bool = False):
    from google import genai

    s = get_settings()
    if s.gemini_use_vertex:
        # Gemini Enterprise Agent Platform (Vertex) - auth via the Cloud Run service account (ADC).
        # Text and Live models are served from different locations (see config.gemini_live_location).
        location = (s.gemini_live_location or s.gcp_location) if live else s.gcp_location
        return genai.Client(enterprise=True, project=s.gcp_project, location=location)
    return genai.Client(api_key=(s.gemini_api_key or "").strip(), http_options={"api_version": "v1beta"})


# ------------------------------------------------------------------ resilient text generation
TRANSIENT = {429, 500, 503, 504}
MAX_RETRY_WAIT_S = 90.0
_active_text_model: dict[str, str] = {}  # process-wide: the first text model that actually answered


def _error_code(e: Exception) -> int | None:
    code = getattr(e, "code", None) or getattr(e, "status_code", None)
    try:
        return int(code) if code is not None else None
    except (TypeError, ValueError):
        return None


def _is_network_error(e: Exception) -> bool:
    """A dropped connection, DNS failure or timeout (seen 3 Dec 2026: getaddrinfo failed, connection reset by peer,
    oauth2.googleapis.com unreachable). Like a 503, it should be retried, not end the technician's conversation."""
    if isinstance(e, (ConnectionError, TimeoutError, OSError)):
        return True
    names = {t.__name__ for t in type(e).__mro__}
    return bool(names & {"ConnectError", "ReadError", "WriteError", "RemoteProtocolError", "TransportError", "TimeoutException",
                         "ConnectTimeout", "ReadTimeout", "ConnectionError"})


def _retry_after(e: Exception, attempt: int) -> float:
    """Server-suggested delay ("Please retry in 41.2s" / RetryInfo.retryDelay), else exponential backoff."""
    import re

    m = re.search(r"retry in ([\d.]+)\s*(ms|s)\b", str(e), re.IGNORECASE) or re.search(r"retryDelay['\"]?:\s*['\"]([\d.]+)(s)", str(e))
    if m:
        v = float(m.group(1)) / (1000 if m.group(2).lower() == "ms" else 1)
        return min(MAX_RETRY_WAIT_S, max(0.5, v + 0.5))
    return min(MAX_RETRY_WAIT_S, 2.0 * 2 ** attempt)


class _Pacer:
    """Client-side request pacing (GEMINI_TEXT_RPM) so a free-tier key is not hammered into 429s."""

    def __init__(self):
        self._next = 0.0
        self._lock: asyncio.Lock | None = None

    async def wait(self, rpm: int | None) -> None:
        if not rpm:
            return
        if self._lock is None:
            self._lock = asyncio.Lock()
        async with self._lock:
            delay = self._next - time.monotonic()
            if delay > 0:
                await asyncio.sleep(delay)
            self._next = max(time.monotonic(), self._next) + 60.0 / rpm


_pacer = _Pacer()


async def generate(client, contents, config, *, attempts: int = 6):
    """generate_content with pacing, retries on 429/5xx (honouring the server's delay) and fallback models on 404.

    The configured model can be retired for new keys (seen: gemini-2.5-flash -> 404 NOT_FOUND), and a free-tier
    key returns 429 at 15 requests/minute. Neither may end a technician's conversation.
    """
    s = get_settings()
    models = s.text_models
    start = _active_text_model.get("name")
    if start in models:
        models = [start] + [m for m in models if m != start]
    last: Exception | None = None
    for model in models:
        for attempt in range(attempts):
            await _pacer.wait(s.gemini_text_rpm)
            try:
                resp = await client.aio.models.generate_content(model=model, contents=contents, config=config)
                if _active_text_model.get("name") != model:
                    if model != s.gemini_text_model:
                        log.warning("Gemini text model %s unavailable; using fallback %s", s.gemini_text_model, model)
                    _active_text_model["name"] = model
                return resp
            except Exception as e:  # noqa: BLE001 - classified below
                last = e
                code = _error_code(e)
                if code == 404:
                    break  # retired / unknown for this key: next fallback model
                if code == 429 and re.search(r"per ?day|PerDay|daily", str(e), re.IGNORECASE):
                    log.warning("Gemini daily quota exhausted on %s; trying the next model", model)
                    break  # a daily cap will not clear by waiting; quotas are per model, so the next one may answer
                if (code in TRANSIENT or _is_network_error(e)) and attempt < attempts - 1:
                    wait = _retry_after(e, attempt)
                    log.warning("Gemini %s on %s; retrying in %.1fs", code or type(e).__name__, model, wait)
                    await asyncio.sleep(wait)
                    continue
                raise
    raise last or RuntimeError("no Gemini text model configured")


_model_check: dict[str, Any] = {}


async def verify_models() -> dict:
    """Check the configured models with real calls (cached).

    models.list() is not a reliable signal: Live models may be unlisted yet connect, and retired text models
    stay listed but return 404. So the text model is probed with a 1-token request (walking the fallbacks) and
    the Live model with a connect.
    """
    s = get_settings()
    if not s.gemini_enabled:
        return {"enabled": False}
    if _model_check:
        return _model_check
    from google.genai import types

    client = make_client()
    out: dict[str, Any] = {"enabled": True, "live_model": s.gemini_live_model, "text_model": s.gemini_text_model}
    try:
        await generate(client, "ok", types.GenerateContentConfig(max_output_tokens=1), attempts=2)
        out.update(text_model_available=True, text_model_in_use=_active_text_model.get("name"))
    except Exception as e:  # noqa: BLE001
        log.exception("Gemini text model check failed")
        out.update(text_model_available=False, text_error=str(e)[:300])
    try:
        async with make_client(live=True).aio.live.connect(model=s.gemini_live_model,
                                           config=types.LiveConnectConfig(response_modalities=[types.Modality.AUDIO])):
            pass
        out["live_model_available"] = True
    except Exception as e:  # noqa: BLE001
        log.exception("Gemini Live model check failed")
        out.update(live_model_available=False, error=str(e)[:300])
    _model_check.update(out)
    return _model_check


class LiveBridge:
    """Browser <-> backend <-> Gemini Live. Tool calls are executed by the backend toolbox."""

    # After a barge-in, stale model audio is dropped until Gemini acknowledges the interruption (or the turn ends).
    # If no acknowledgement arrives, audio resumes this long after the technician releases the talk button.
    BARGE_GRACE_S = 1.5

    def __init__(self, session: AgentSession, toolbox: Toolbox, send: Send):
        self.s = session
        self.tools = toolbox
        self.send = send
        self.inbound: asyncio.Queue[dict] = asyncio.Queue()
        self._user_buf = ""
        self._agent_buf = ""
        self._live = None
        # barge-in state (push-to-talk: only an explicit press can interrupt, so machine noise never does)
        self._model_speaking = False
        self._user_talking = False
        self._await_interrupt = False
        self._barge_started: float | None = None
        self._released_at: float | None = None
        # Store writes (transcripts, utterance metrics) run in a worker thread, in order, never in the audio path: with
        # Firestore each write is a network round trip, and on a barge-in it used to run before the interruption reached
        # Gemini, and before the first chunk of each new answer.
        self._writes: asyncio.Queue | None = None
        self._writer: asyncio.Task | None = None
        self._tool_lock = asyncio.Lock()
        self._tool_tasks: set[asyncio.Task] = set()

    def _persist(self, fn: Callable[..., Any], *args: Any) -> None:
        if self._writes is None:
            self._writes = asyncio.Queue()
            self._writer = asyncio.create_task(self._write_loop())
        self._writes.put_nowait((fn, args))

    async def _write_loop(self) -> None:
        assert self._writes is not None
        while True:
            fn, args = await self._writes.get()
            try:
                await asyncio.to_thread(fn, *args)
            except Exception:  # noqa: BLE001 - a lost transcript line must not end the conversation
                log.exception("Live bridge store write failed")
            finally:
                self._writes.task_done()

    async def writes_done(self) -> None:
        """Wait until every queued store write has been made."""
        if self._writes is not None:
            await self._writes.join()

    def _drop_audio(self) -> bool:
        """Never play agent audio while the technician holds the talk button, nor stale audio after a barge-in."""
        if self._user_talking:
            return True
        if self._await_interrupt:
            if self._released_at is not None and time.perf_counter() - self._released_at > self.BARGE_GRACE_S:
                self._await_interrupt = False
                return False
            return True
        return False

    def _ack_interrupt(self, how: str) -> None:
        if self._barge_started is not None:
            self.s.record_barge_in_ack(int((time.perf_counter() - self._barge_started) * 1000), how)
        self._barge_started = None
        self._await_interrupt = False

    def _config(self):
        from google.genai import types

        s = get_settings()
        vocab = knowledge.custom_vocabulary(self.s.tenant, 100)
        cfg: dict[str, Any] = dict(
            response_modalities=[types.Modality.AUDIO],
            system_instruction=build_system_prompt(self.s),
            tools=[types.Tool(function_declarations=gemini_function_declarations())],
            input_audio_transcription=types.AudioTranscriptionConfig(custom_vocabulary=vocab),
            output_audio_transcription=types.AudioTranscriptionConfig(),
            # push-to-talk: the client marks the start/end of each utterance
            realtime_input_config=types.RealtimeInputConfig(automatic_activity_detection=types.AutomaticActivityDetection(disabled=True)),
            context_window_compression=types.ContextWindowCompressionConfig(sliding_window=types.SlidingWindow()),
        )
        if s.gemini_voice_name:
            cfg["speech_config"] = types.SpeechConfig(voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=s.gemini_voice_name)))
        return types.LiveConnectConfig(**cfg)

    async def run(self) -> None:
        client = make_client(live=True)
        model = get_settings().gemini_live_model
        async with client.aio.live.connect(model=model, config=self._config()) as live:
            self._live = live
            await self.send({"type": "status", "state": "ready", "message": f"Connected to {model}"})
            tasks = [asyncio.create_task(self._uplink(live)), asyncio.create_task(self._downlink(live))]
            try:
                done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                for p in pending:
                    p.cancel()
                for d in done:
                    if d.exception():
                        raise d.exception()
            finally:
                # also when run() itself is cancelled (the browser left): no uplink/downlink task may outlive the session
                for t in tasks:
                    if not t.done():
                        t.cancel()
                for t in list(self._tool_tasks):
                    t.cancel()
                try:
                    await asyncio.wait_for(self.writes_done(), 10)
                except (asyncio.TimeoutError, asyncio.CancelledError):
                    log.warning("Live bridge closed with store writes still queued")
                if self._writer:
                    self._writer.cancel()

    async def notify(self, text: str) -> None:
        """Inject a backend event (e.g. approval decided) so the agent speaks it."""
        from google.genai import types

        if self._live:
            await self._live.send_client_content(turns=types.Content(role="user", parts=[types.Part(text=f"[SYSTEM EVENT] {text}")]),
                                                 turn_complete=True)

    async def _uplink(self, live) -> None:
        from google.genai import types

        while True:
            msg = await self.inbound.get()
            kind = msg.get("type")
            if kind == "audio":
                await live.send_realtime_input(audio=types.Blob(data=base64.b64decode(msg["data"]), mime_type="audio/pcm;rate=16000"))
            elif kind == "activity_start":
                # From the press on, no agent audio is forwarded (_drop_audio), so the cut-off does not wait for Gemini.
                # Then, in this order: tell Gemini (its acknowledgement is the slow leg, a network round trip), tell the
                # browser to stop what it has buffered, and only then the bookkeeping.
                barge = self._model_speaking
                self._user_talking = True
                self._released_at = None
                self._user_buf = ""
                if barge:  # barge-in: the technician pressed talk while the agent was speaking
                    self._await_interrupt = True
                    self._barge_started = time.perf_counter()
                    self._model_speaking = False
                await live.send_realtime_input(activity_start=types.ActivityStart())
                if barge:
                    await self.send({"type": "interrupted", "reason": "barge_in"})
                    self.s.record_barge_in()
                    if self._barge_started is not None:
                        self.s.record_barge_in_cut(int((time.perf_counter() - self._barge_started) * 1000))
                    self._flush_agent(suffix=" …")
            elif kind == "activity_end":
                self._user_talking = False
                self._released_at = time.perf_counter()
                await live.send_realtime_input(activity_end=types.ActivityEnd())
            elif kind == "utterance_metrics":
                self._persist(self.s.record_utterance, msg)
            elif kind == "text":
                entry = self.s.note_transcript("technician", msg["text"])
                if entry:
                    self._persist(self.s.save_transcript, entry)
                await self.send({"type": "transcript", "role": "technician", "text": msg["text"], "final": True})
                await live.send_client_content(turns=types.Content(role="user", parts=[types.Part(text=msg["text"])]), turn_complete=True)
            elif kind == "close":
                return

    async def _downlink(self, live) -> None:
        while True:
            async for msg in live.receive():
                if msg.tool_call:
                    # Not awaited here: while a tool runs, this loop keeps reading, so an interruption or a transcript
                    # is handled at once. The lock keeps tool calls in the order Gemini sent them.
                    t = asyncio.create_task(self._handle_tools(live, msg.tool_call))
                    self._tool_tasks.add(t)
                    t.add_done_callback(self._tool_tasks.discard)
                sc = msg.server_content
                if sc:
                    if sc.input_transcription and sc.input_transcription.text:
                        self._user_buf += sc.input_transcription.text
                        self.s.last_user_text = self._user_buf.strip()
                        await self.send({"type": "transcript", "role": "technician", "text": self._user_buf.strip(), "final": False})
                    if sc.model_turn:
                        if self._user_buf and not self._user_talking:
                            self._flush_user()
                        for part in sc.model_turn.parts or []:
                            if part.inline_data and part.inline_data.data:
                                if self._drop_audio():
                                    self.s.record_stale_audio()
                                    continue
                                self._model_speaking = True
                                await self.send({"type": "audio", "data": base64.b64encode(part.inline_data.data).decode()})
                    if sc.output_transcription and sc.output_transcription.text and not self._drop_audio():
                        self._agent_buf += sc.output_transcription.text
                        await self.send({"type": "transcript", "role": "agent", "text": self._agent_buf.strip(), "final": False})
                    if sc.interrupted:
                        self._model_speaking = False
                        self._ack_interrupt("interrupted")
                        await self.send({"type": "interrupted"})
                        self._flush_agent(suffix=" …")
                    if sc.turn_complete:
                        if self._await_interrupt:
                            self._ack_interrupt("turn_complete")
                        self._model_speaking = False
                        self._flush_user()
                        self._flush_agent()
                        await self.send({"type": "turn_complete"})
                if msg.go_away:
                    await self.send({"type": "status", "state": "reconnect", "message": "Live session ending soon; tap the mic to continue."})

    def _flush_user(self) -> None:
        if self._user_buf.strip():
            entry = self.s.note_transcript("technician", self._user_buf)
            if entry:
                self._persist(self.s.save_transcript, entry)
            asyncio.create_task(self.send({"type": "transcript", "role": "technician", "text": self._user_buf.strip(), "final": True}))
        self._user_buf = ""

    def _flush_agent(self, suffix: str = "") -> None:
        if self._agent_buf.strip():
            entry = self.s.note_transcript("agent", self._agent_buf + suffix)
            if entry:
                self._persist(self.s.save_transcript, entry)
            asyncio.create_task(self.send({"type": "transcript", "role": "agent", "text": self._agent_buf.strip() + suffix, "final": True}))
        self._agent_buf = ""

    async def _handle_tools(self, live, tool_call) -> None:
        from google.genai import types

        async with self._tool_lock:
            responses = []
            for fc in tool_call.function_calls or []:
                await self.send({"type": "tool", "name": fc.name, "status": "running"})
                result = await asyncio.to_thread(self.tools.call, fc.name, dict(fc.args or {}))
                await self.send({"type": "tool", "name": fc.name, "status": result.get("status"), "message": result.get("message")})
                responses.append(types.FunctionResponse(id=fc.id, name=fc.name, response=result))
            await live.send_tool_response(function_responses=responses)


class GeminiTextAgent:
    """Text-in/text-out Gemini agent with the same tools (browser does speech I/O)."""

    mode = "gemini_text"

    def __init__(self, session: AgentSession, toolbox: Toolbox):
        self.s = session
        self.tools = toolbox
        self.history: list = []
        self.client = make_client()

    async def handle(self, text: str) -> str:
        from google.genai import types

        self.history.append(types.Content(role="user", parts=[types.Part(text=text)]))
        cfg = types.GenerateContentConfig(
            system_instruction=build_system_prompt(self.s),
            tools=[types.Tool(function_declarations=gemini_text_declarations())],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True), temperature=0.3)
        for _ in range(8):
            resp = await generate(self.client, self.history, cfg)
            cand = resp.candidates[0] if resp.candidates else None
            if not cand or not cand.content or not cand.content.parts:
                # Never keep an empty model turn: Vertex rejects the next request with 400 "must include at least one
                # parts field" (seen 3 Dec 2026, matrix M04-hi), which would end the conversation.
                return "Gemini returned no answer; please repeat."
            self.history.append(cand.content)
            calls = [p.function_call for p in cand.content.parts or [] if p.function_call]
            if not calls:
                return "".join(p.text or "" for p in cand.content.parts or []).strip()
            parts = []
            for fc in calls:
                result = await asyncio.to_thread(self.tools.call, fc.name, dict(fc.args or {}))
                parts.append(types.Part(function_response=types.FunctionResponse(name=fc.name, response=result)))
            self.history.append(types.Content(role="user", parts=parts))
        return "I could not finish that step; please repeat."

    async def on_event_text(self, text: str) -> str:
        return await self.handle(f"[SYSTEM EVENT] {text}")
