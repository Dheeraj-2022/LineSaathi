"""WebSockets: /ws/voice (technician conversation) and /ws/events (live UI updates).

Client -> server (voice):
  {"type":"start","mode":"auto|live|text","language":"hi","work_order_id":null}
  {"type":"audio","data":"<base64 PCM16 16 kHz mono>"}     (live mode)
  {"type":"activity_start"} / {"type":"activity_end"}      (push-to-talk, live mode)
  {"type":"text","text":"Line 3 ka press band..."}         (browser speech recognition / typed)
  {"type":"ui_confirm","proposal_id":"..."} / {"type":"ui_cancel","proposal_id":"..."}
  {"type":"utterance_metrics","snr_db":12.5,"speech_dbfs":-18,"noise_dbfs":-31,"clipped_pct":0.2,"duration_ms":2400,
   "barge_in":true,"playback_stop_ms":11}                   (after each push-to-talk utterance; floor-test evidence)
Server -> client:
  session, status, transcript, audio (base64 PCM16 24 kHz), interrupted, turn_complete, tool, workflow, error
"""
from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.agent.offline import OfflineAgent
from app.agent.tools import AgentSession, Toolbox
from app.api.deps import actor_from_token
from app.config import get_settings
from app.core import ratelimit
from app.core.errors import DomainError
from app.db.store import get_store
from app.services.events import hub
from app.services.gate import WriteGate

log = logging.getLogger("linesaathi.voice")
router = APIRouter()


async def _auth(ws: WebSocket):
    token = ws.query_params.get("token")
    if not token:
        await ws.close(code=4401, reason="missing token")
        return None
    try:
        return actor_from_token(token, get_store())
    except DomainError as e:
        await ws.close(code=4401, reason=e.message)
        return None


@router.websocket("/ws/events")
async def events_ws(ws: WebSocket):
    await ws.accept()
    actor = await _auth(ws)
    if not actor:
        return
    sub = hub.subscribe(actor.org_id, actor.user_id)
    try:
        await ws.send_json({"type": "hello", "user_id": actor.user_id})
        while True:
            ev = await sub.queue.get()
            await ws.send_json({k: v for k, v in ev.items() if k != "user_ids"})
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        hub.unsubscribe(sub)


@router.websocket("/ws/voice")
async def voice_ws(ws: WebSocket):
    await ws.accept()
    actor = await _auth(ws)
    if not actor:
        return
    if not actor.can("voice.use"):
        await ws.send_json({"type": "error", "message": f"{actor.role_label}s do not report breakdowns by voice"})
        await ws.close(code=4403)
        return
    store = get_store()
    settings = get_settings()
    send_lock = asyncio.Lock()

    async def send(msg: dict) -> None:
        async with send_lock:
            try:
                await ws.send_json(msg)
            except RuntimeError:
                pass

    try:
        start = await ws.receive_json()
    except WebSocketDisconnect:
        return
    requested = start.get("mode", "auto")
    if requested in ("auto", "live") and settings.gemini_enabled:
        mode, model = "gemini_live", settings.gemini_live_model
    elif requested in ("auto", "text", "live") and settings.gemini_enabled:
        mode, model = "gemini_text", settings.gemini_text_model
    else:
        mode, model = "offline", None
    if requested == "text" and settings.gemini_enabled:
        mode, model = "gemini_text", settings.gemini_text_model

    limit_key = f"{actor.org_id}:{actor.user_id}"
    if mode != "offline":  # only the Gemini paths cost money
        if not ratelimit.open_sessions.acquire(limit_key, settings.voice_concurrent_sessions):
            await send({"type": "error", "code": "rate_limited", "retry_after_s": 0,
                        "message": f"You already have {settings.voice_concurrent_sessions} voice sessions open. Close one and try again."})
            await ws.close(code=4429)
            return
        retry = ratelimit.session_starts.hit(limit_key, settings.voice_sessions_per_hour, 3600)
        if retry:
            ratelimit.open_sessions.release(limit_key)
            await send(ratelimit.limited_message("voice sessions started this hour", retry))
            await ws.close(code=4429)
            return
    try:
        await _voice_session(ws, actor, store, settings, send, start, mode, model, limit_key)
    finally:
        if mode != "offline":
            ratelimit.open_sessions.release(limit_key)


async def _voice_session(ws, actor, store, settings, send, start, mode, model, limit_key):
    wo_id = start.get("work_order_id")
    if wo_id:
        try:
            store_wo = store.get("work_orders", wo_id)
            if not store_wo or store_wo["org_id"] != actor.org_id:
                wo_id = None
        except Exception:
            wo_id = None
    session = AgentSession(store=store, actor=actor, mode=mode, model=model, language=start.get("language") or actor.preferred_language,
                           work_order_id=wo_id)
    session.start()
    loop = asyncio.get_running_loop()

    async def push_workflow():
        snap = await asyncio.to_thread(session.snapshot)
        await send({"type": "workflow", **snap})

    def on_change():
        asyncio.run_coroutine_threadsafe(push_workflow(), loop)

    tools = Toolbox(session, on_change=on_change)
    sub = hub.subscribe(actor.org_id, None)
    await send({"type": "session", "session_id": session.id, "mode": mode, "model": model, "language": session.language,
                "labels": {"gemini_live": "Gemini Live · native audio", "gemini_text": "Gemini (text) · browser speech",
                           "offline": "Offline agent · browser speech (no Gemini key configured)"}[mode]})
    await push_workflow()

    async def handle_ui(msg: dict, speak) -> None:
        gate = WriteGate(store)
        try:
            if msg["type"] == "ui_confirm":
                r = await asyncio.to_thread(gate.confirm_proposal, actor, msg["proposal_id"], utterance="Confirmed in app", channel="ui")
                summary = tools._confirm_summary(r)
            else:
                await asyncio.to_thread(gate.cancel_proposal, actor, msg["proposal_id"], "Cancelled in app")
                summary = {"message": "Cancelled in app; nothing committed.", "result": "cancelled"}
            await push_workflow()
            await speak(summary)
        except DomainError as e:
            await send({"type": "error", "message": e.message})

    def turn_allowed() -> int | None:
        """None when this turn may go to Gemini, else seconds to wait."""
        if mode == "offline":
            return None
        return ratelimit.turns.hit(limit_key, settings.voice_turns_per_minute, 60)

    try:
        if mode == "gemini_live":
            max_s = settings.voice_live_max_minutes * 60 or None
            try:
                await asyncio.wait_for(_run_live(ws, session, tools, send, sub, handle_ui, push_workflow, turn_allowed), max_s)
            except asyncio.TimeoutError:
                await send({"type": "error", "code": "session_time_limit",
                            "message": f"Voice sessions end after {settings.voice_live_max_minutes} minutes. Start a new one to continue."})
                await ws.close(code=4429)
        else:
            await _run_text(ws, session, tools, send, sub, handle_ui, push_workflow, mode, turn_allowed)
    except WebSocketDisconnect:
        pass
    except Exception as e:
        log.exception("Voice session failed")
        await send({"type": "error", "message": f"Voice session error: {e}"})
    finally:
        hub.unsubscribe(sub)
        session.end()


async def _run_text(ws, session, tools, send, sub, handle_ui, push_workflow, mode, turn_allowed=lambda: None):
    if mode == "gemini_text":
        from app.agent.gemini import GeminiTextAgent

        agent = GeminiTextAgent(session, tools)
        greet = None
    else:
        agent = OfflineAgent(session, tools)
        greet = agent.greet()

    async def say(text: str):
        if text:
            await asyncio.to_thread(session.log_transcript, "agent", text)
            await send({"type": "transcript", "role": "agent", "text": text, "final": True, "language": session.language})
            await send({"type": "turn_complete"})

    if greet:
        await say(greet)

    async def events():
        while True:
            ev = await sub.queue.get()
            if ev.get("work_order_id") and ev.get("work_order_id") == session.work_order_id:
                await push_workflow()
            if ev.get("type") == "approval.decided" and ev.get("work_order_id") == session.work_order_id:
                if mode == "offline":
                    await say(await asyncio.to_thread(agent.on_event, ev))
                else:
                    await say(await agent.on_event_text(_event_text(ev)))

    ev_task = asyncio.create_task(events())
    try:
        while True:
            msg = await ws.receive_json()
            kind = msg.get("type")
            if kind == "text" and msg.get("text", "").strip():
                text = msg["text"].strip()
                retry = turn_allowed()
                if retry:
                    await send(ratelimit.limited_message("messages this minute", retry))
                    continue
                await asyncio.to_thread(session.log_transcript, "technician", text)
                await send({"type": "transcript", "role": "technician", "text": text, "final": True})
                await send({"type": "status", "state": "thinking"})
                reply = await asyncio.to_thread(agent.handle, text) if mode == "offline" else await agent.handle(text)
                await say(reply)
                await push_workflow()
            elif kind in ("ui_confirm", "ui_cancel"):
                async def speak(summary):
                    if mode == "offline":
                        await say(await asyncio.to_thread(agent._after_commit, summary) if summary.get("result") not in (None, "cancelled")
                                  else summary["message"])
                        if summary.get("result") == "cancelled":
                            agent.stage = "offer_history_done"
                    else:
                        await say(await agent.on_event_text(f"Technician used the app button: {summary['message']}"))
                await handle_ui(msg, speak)
            elif kind == "utterance_metrics":
                await asyncio.to_thread(session.record_utterance, msg)
            elif kind == "close":
                break
    finally:
        ev_task.cancel()


async def _run_live(ws, session, tools, send, sub, handle_ui, push_workflow, turn_allowed=lambda: None):
    from app.agent.gemini import LiveBridge

    bridge = LiveBridge(session, tools, send)

    async def events():
        while True:
            ev = await sub.queue.get()
            if ev.get("work_order_id") and ev.get("work_order_id") == session.work_order_id:
                await push_workflow()
            if ev.get("type") == "approval.decided" and ev.get("work_order_id") == session.work_order_id:
                await bridge.notify(_event_text(ev))

    async def reader():
        dropping = False  # an utterance over the per-minute limit: its audio never reaches Gemini
        while True:
            msg = await ws.receive_json()
            kind = msg.get("type")
            if kind == "activity_start":
                retry = turn_allowed()
                if retry:
                    dropping = True
                    await send(ratelimit.limited_message("voice messages this minute", retry))
                    continue
            if dropping and kind in ("audio", "activity_end"):
                dropping = kind != "activity_end"
                continue
            if kind in ("ui_confirm", "ui_cancel"):
                async def speak(summary):
                    await bridge.notify(f"Technician used the app button. Result: {summary['message']}")
                await handle_ui(msg, speak)
            else:
                await bridge.inbound.put(msg)
                if msg.get("type") == "close":
                    return

    tasks = [asyncio.create_task(bridge.run()), asyncio.create_task(events()), asyncio.create_task(reader())]
    done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    for p in pending:
        p.cancel()
    for d in done:
        exc = d.exception()
        if exc and not isinstance(exc, WebSocketDisconnect):
            raise exc


def _event_text(ev: dict) -> str:
    if ev["decision"] == "approved":
        return (f"Approval for {ev.get('work_order_number')} was APPROVED by {ev.get('decided_by')}. Purchase request "
                f"{ev.get('purchase_request_number')} has been raised. Tell the technician and ask them to report when the machine restarts.")
    return (f"Approval for {ev.get('work_order_number')} was REJECTED by {ev.get('decided_by')}: {ev.get('reason')}. The work order "
            f"stays open. Tell the technician and offer alternatives from check_inventory suppliers.")
