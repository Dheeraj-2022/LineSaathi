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
import time
from typing import Any, Awaitable, Callable

from app.agent.prompts import build_system_prompt
from app.agent.tools import AgentSession, Toolbox, gemini_function_declarations, gemini_text_declarations
from app.config import get_settings
from app.services import knowledge

log = logging.getLogger("linesaathi.gemini")

Send = Callable[[dict], Awaitable[None]]


def make_client():
    from google import genai

    s = get_settings()
    if s.gemini_use_vertex:
        # Gemini Enterprise Agent Platform (Vertex) - auth via the Cloud Run service account (ADC)
        return genai.Client(enterprise=True, project=s.gcp_project, location=s.gcp_location)
    return genai.Client(api_key=s.gemini_api_key, http_options={"api_version": "v1beta"})


_model_check: dict[str, Any] = {}


async def verify_models() -> dict:
    """Confirm the configured model IDs exist for this key/project (cached)."""
    s = get_settings()
    if not s.gemini_enabled:
        return {"enabled": False}
    if _model_check:
        return _model_check
    try:
        client = make_client()
        names = set()
        pager = await client.aio.models.list()
        async for m in pager:
            names.add((m.name or "").split("/")[-1])
        _model_check.update(enabled=True, live_model=s.gemini_live_model, live_model_available=s.gemini_live_model in names,
                            text_model=s.gemini_text_model, text_model_available=s.gemini_text_model in names)
    except Exception as e:
        log.exception("Gemini model verification failed")
        _model_check.update(enabled=True, error=str(e), live_model=s.gemini_live_model, live_model_available=None)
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
        client = make_client()
        model = get_settings().gemini_live_model
        async with client.aio.live.connect(model=model, config=self._config()) as live:
            self._live = live
            await self.send({"type": "status", "state": "ready", "message": f"Connected to {model}"})
            tasks = [asyncio.create_task(self._uplink(live)), asyncio.create_task(self._downlink(live))]
            done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            for p in pending:
                p.cancel()
            for d in done:
                if d.exception():
                    raise d.exception()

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
                self._user_buf = ""
                if self._model_speaking:  # barge-in: the technician pressed talk while the agent was speaking
                    self._await_interrupt = True
                    self._barge_started = time.perf_counter()
                    self._model_speaking = False
                    self.s.record_barge_in()
                    self._flush_agent(suffix=" …")
                    await self.send({"type": "interrupted", "reason": "barge_in"})
                self._user_talking = True
                self._released_at = None
                await live.send_realtime_input(activity_start=types.ActivityStart())
            elif kind == "activity_end":
                self._user_talking = False
                self._released_at = time.perf_counter()
                await live.send_realtime_input(activity_end=types.ActivityEnd())
            elif kind == "utterance_metrics":
                self.s.record_utterance(msg)
            elif kind == "text":
                self.s.log_transcript("technician", msg["text"])
                await self.send({"type": "transcript", "role": "technician", "text": msg["text"], "final": True})
                await live.send_client_content(turns=types.Content(role="user", parts=[types.Part(text=msg["text"])]), turn_complete=True)
            elif kind == "close":
                return

    async def _downlink(self, live) -> None:
        while True:
            async for msg in live.receive():
                if msg.tool_call:
                    await self._handle_tools(live, msg.tool_call)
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
            self.s.log_transcript("technician", self._user_buf)
            asyncio.create_task(self.send({"type": "transcript", "role": "technician", "text": self._user_buf.strip(), "final": True}))
        self._user_buf = ""

    def _flush_agent(self, suffix: str = "") -> None:
        if self._agent_buf.strip():
            self.s.log_transcript("agent", self._agent_buf + suffix)
            asyncio.create_task(self.send({"type": "transcript", "role": "agent", "text": self._agent_buf.strip() + suffix, "final": True}))
        self._agent_buf = ""

    async def _handle_tools(self, live, tool_call) -> None:
        from google.genai import types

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
            resp = await self.client.aio.models.generate_content(model=get_settings().gemini_text_model, contents=self.history, config=cfg)
            cand = resp.candidates[0] if resp.candidates else None
            if not cand or not cand.content:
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
