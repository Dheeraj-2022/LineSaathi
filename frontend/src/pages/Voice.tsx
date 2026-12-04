import { AlertTriangle, Bot, CheckCircle2, Cpu, MicOff, Radio, RefreshCw, Send, Wrench, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  ActivityTimeline, AssetCard, Bubble, HowItWorks, LiveClock, Orb, ThinkingBubble, TrustStrip, type Line, type ToolEvent, type VoiceStatus,
} from "../components/voice";
import { Badge, Button, cx, Kbd, StateBadge } from "../components/ui";
import { ApprovalPanel, DiagnosisPanel, ExecutionPanel, HistoryPanel, InventoryPanel, ProposalPanel, RestartDialog, Stepper } from "../components/workflow";
import { wsUrl } from "../lib/api";
import { levelOf, MicCapture, PcmPlayer, toBase64 } from "../lib/audio";
import { captureAdvice, type UtteranceMetrics } from "../lib/audiometrics";
import { useAuth } from "../lib/auth";
import { duration, LANGS, speechLang } from "../lib/format";
import { recognitionSupported, Recognizer, speak, stopSpeaking } from "../lib/speech";
import type { Snapshot } from "../lib/types";
import { openLineIndex, toolInfo } from "../lib/workflow";

type Status = VoiceStatus;

/** Spoken phrases per language, as a technician would say them. Used as tap-to-send replies; the agent hears exactly this text. */
const PHRASES: Record<string, { report: string; yes: string; no: string; empty?: string; restart: string }> = {
  hi: { report: "Line 3 ka press band, pressure drop. Last month jaisa.", yes: "Haan", no: "Nahi", empty: "Nahi, khaali hai", restart: "Machine chalu ho gayi" },
  en: { report: "The big press on line 3 stopped, pressure drop", yes: "Yes", no: "No", restart: "The machine is running again" },
  kn: { report: "ಲೈನ್ 3 ಪ್ರೆಸ್ ನಿಂತಿದೆ, ಪ್ರೆಶರ್ ಡ್ರಾಪ್ ಆಗಿದೆ", yes: "ಹೌದು", no: "ಇಲ್ಲ", restart: "machine chalu aagide" },
  ta: { report: "லைன் 3 பிரஸ் நின்னுடுச்சு, பிரஷர் டிராப்", yes: "ஆமா", no: "இல்லை", restart: "machine odudhu" },
  te: { report: "లైన్ 3 ప్రెస్ ఆగిపోయింది, ప్రెషర్ డ్రాప్", yes: "అవును", no: "లేదు", restart: "machine nadustondi" },
};

function useWide(query = "(min-width: 1024px)"): boolean {
  const [wide, setWide] = useState(() => typeof window !== "undefined" && window.matchMedia(query).matches);
  useEffect(() => {
    const mq = window.matchMedia(query);
    const on = () => setWide(mq.matches);
    mq.addEventListener("change", on);
    return () => mq.removeEventListener("change", on);
  }, [query]);
  return wide;
}

export function Voice() {
  const { user } = useAuth();
  const [params] = useSearchParams();
  const [lang, setLang] = useState(user?.preferred_language ?? "hi");
  const [status, setStatus] = useState<Status>("connecting");
  const [mode, setMode] = useState<{ mode: string; label: string; model: string | null } | null>(null);
  const [lines, setLines] = useState<Line[]>([]);
  const [snap, setSnap] = useState<Snapshot>({ work_order: null });
  const [tool, setTool] = useState<string | null>(null);
  const [tools, setTools] = useState<ToolEvent[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [typed, setTyped] = useState("");
  const [restartOpen, setRestartOpen] = useState(false);
  const [pressing, setPressing] = useState(false);
  const [confirmBusy, setConfirmBusy] = useState(false);
  const [capture, setCapture] = useState<UtteranceMetrics | null>(null);
  const [micBlocked, setMicBlocked] = useState(false);
  const wide = useWide();

  const ws = useRef<WebSocket | null>(null);
  const mic = useRef(new MicCapture());
  const player = useRef(new PcmPlayer());
  const rec = useRef(new Recognizer());
  const canvas = useRef<HTMLCanvasElement | null>(null);
  const glow = useRef<HTMLSpanElement | null>(null);
  const lineId = useRef(0);
  const toolId = useRef(0);
  const langRef = useRef(lang);
  langRef.current = lang;
  const modeRef = useRef<string | null>(null);
  const statusRef = useRef<Status>(status);
  statusRef.current = status;
  const scroller = useRef<HTMLDivElement | null>(null);
  // barge-in: while the talk button is held, agent audio still in flight is dropped, never played over the technician
  const pressingRef = useRef(false);
  const barge = useRef<{ bargeIn: boolean; stopMs: number }>({ bargeIn: false, stopMs: 0 });

  const addLine = useCallback((role: Line["role"], text: string, final: boolean) => {
    setLines((prev) => {
      // Gemini Live streams both sides at once: the technician's final transcript can arrive after the agent's reply
      // has started, so update that speaker's open (non-final) bubble wherever it is instead of opening a duplicate.
      const i = openLineIndex(prev, role);
      if (i >= 0) {
        const next = prev.slice();
        next[i] = { ...prev[i], text, final };
        return next;
      }
      return [...prev, { id: ++lineId.current, role, text, final, at: Date.now() }];
    });
  }, []);

  const logTool = useCallback((name: string, st: string, message?: string) => {
    setTools((prev) => {
      if (st !== "running") {
        for (let i = prev.length - 1; i >= 0; i--) {
          if (prev[i].name === name && prev[i].status === "running") {
            const next = prev.slice();
            next[i] = { ...prev[i], status: st, message: message || prev[i].message };
            return next;
          }
        }
      }
      return [...prev, { id: ++toolId.current, name, status: st, message, at: Date.now() }];
    });
  }, []);

  const send = (m: object) => {
    if (ws.current?.readyState === WebSocket.OPEN) ws.current.send(JSON.stringify(m));
  };

  // ---- connection
  useEffect(() => {
    const sock = new WebSocket(wsUrl("/ws/voice"));
    ws.current = sock;
    sock.onopen = () => sock.send(JSON.stringify({ type: "start", mode: "auto", language: langRef.current, work_order_id: params.get("wo") }));
    sock.onmessage = (ev) => {
      let m: Record<string, unknown> & { type: string };
      try {
        m = JSON.parse(ev.data as string) as Record<string, unknown> & { type: string };
      } catch {
        return; // not a JSON control message
      }
      switch (m.type) {
        case "session":
          modeRef.current = m.mode as string;
          setMode({ mode: m.mode as string, label: m.labels as string, model: (m.model as string) ?? null });
          setStatus("idle");
          break;
        case "status":
          if (m.state === "thinking") setStatus("thinking");
          if (m.state === "ready") setStatus("idle");
          if (m.state === "reconnect") setError(m.message as string);
          break;
        case "transcript": {
          const role = m.role as Line["role"];
          addLine(role, m.text as string, !!m.final);
          if (role === "agent" && m.final && modeRef.current !== "gemini_live") {
            setStatus("speaking");
            // functional update: the end can come before "speaking" is even rendered (no voice for the language)
            speak(m.text as string, speechLang(langRef.current), () => setStatus((s) => (s === "speaking" ? "idle" : s)));
          }
          break;
        }
        case "audio":
          if (pressingRef.current) break; // stale audio from before the barge-in
          if (statusRef.current !== "listening") setStatus("speaking");
          player.current.play(m.data as string);
          break;
        case "interrupted":
          player.current.stop();
          break;
        case "turn_complete":
          setTool(null);
          if (modeRef.current === "gemini_live" && !player.current.playing && statusRef.current !== "listening") setStatus("idle");
          break;
        case "tool":
          setTool(m.status === "running" ? toolInfo(m.name as string).label : null);
          logTool(m.name as string, m.status as string, m.message as string | undefined);
          if (m.status === "running") setStatus("thinking");
          break;
        case "workflow":
          setSnap(m as unknown as Snapshot);
          setConfirmBusy(false);
          break;
        case "error":
          setError(m.message as string);
          setConfirmBusy(false);
          if (m.code === "rate_limited") setStatus("idle"); // the turn was refused, nothing is coming back
          break;
      }
    };
    sock.onclose = () => setStatus((s) => (s === "error" ? s : "closed"));
    sock.onerror = () => {
      setStatus("error");
      setError("Voice connection failed. Check that the backend is running.");
    };
    player.current.onIdle = () => {
      if (statusRef.current === "speaking") setStatus("idle");
    };
    const r = rec.current;
    r.onInterim = (t) => addLine("technician", t, false);
    r.onFinal = (t) => {
      setLines((prev) => (prev.length && !prev[prev.length - 1].final && prev[prev.length - 1].role === "technician" ? prev.slice(0, -1) : prev));
      sendText(t);
    };
    r.onError = (msg) => {
      setError(msg);
      setStatus("idle");
    };
    const micRef = mic.current;
    const playerRef = player.current;
    return () => {
      if (sock.readyState === WebSocket.CONNECTING) {
        // Left before the handshake finished (e.g. React StrictMode's dev remount): detach, never send "start" (no
        // Gemini session is opened), and close cleanly once open instead of aborting the handshake mid-way.
        sock.onmessage = sock.onerror = sock.onclose = null;
        sock.onopen = () => sock.close();
      } else {
        try { sock.send(JSON.stringify({ type: "close" })); } catch { /* closed */ }
        sock.close();
      }
      micRef.close();
      playerRef.close();
      stopSpeaking();
      r.abort();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // ---- microphone permission: tell the technician up front instead of failing on the first press
  useEffect(() => {
    let perm: PermissionStatus | null = null;
    const update = () => setMicBlocked(perm?.state === "denied");
    navigator.permissions?.query({ name: "microphone" as PermissionName }).then((p) => {
      perm = p;
      update();
      p.addEventListener("change", update);
    }).catch(() => undefined); // not supported in this browser: the press itself reports any failure
    return () => perm?.removeEventListener("change", update);
  }, []);

  useEffect(() => {
    scroller.current?.scrollTo({ top: scroller.current.scrollHeight, behavior: "smooth" });
  }, [lines, status]);

  // ---- waveform + orb glow, driven by the real mic / playback level
  useEffect(() => {
    let raf = 0;
    const data = new Uint8Array(new ArrayBuffer(512));
    const bars = new Array(48).fill(0);
    let smooth = 0;
    const draw = () => {
      const c = canvas.current;
      const st = statusRef.current;
      let lvl = 0;
      if (st === "listening") lvl = levelOf(mic.current.analyser, data);
      else if (st === "speaking") lvl = player.current.playing ? levelOf(player.current.analyser, data) : 0.35 + 0.25 * Math.sin(Date.now() / 140);
      else if (st === "thinking") lvl = 0.08 + 0.05 * Math.sin(Date.now() / 200);
      smooth += (lvl - smooth) * 0.25;
      glow.current?.style.setProperty("--lvl", smooth.toFixed(3));
      if (c && c.clientWidth > 0) {
        const g = c.getContext("2d")!;
        const w = (c.width = c.clientWidth * devicePixelRatio);
        const h = (c.height = c.clientHeight * devicePixelRatio);
        g.clearRect(0, 0, w, h);
        bars.shift();
        bars.push(lvl);
        const bw = w / bars.length;
        g.fillStyle = st === "listening" ? "#60a5fa" : st === "speaking" ? "#a5b4fc" : st === "thinking" ? "#818cf8" : "#34487a";
        bars.forEach((b, i) => {
          const bh = Math.max(2 * devicePixelRatio, b * h * 0.9);
          // fade both ends so the wave reads as a signal passing through the button
          const edge = Math.min(i, bars.length - 1 - i) / (bars.length / 2);
          g.globalAlpha = 0.25 + 0.75 * edge;
          const x = i * bw + bw * 0.25;
          const y = (h - bh) / 2;
          const bwid = bw * 0.5;
          const r = Math.min(bwid / 2, bh / 2);
          g.beginPath();
          g.roundRect(x, y, bwid, bh, r);
          g.fill();
        });
      }
      raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);

  const sendText = (t: string) => {
    if (!t.trim()) return;
    // the server echoes the technician's line as a final transcript entry (single source of truth)
    send({ type: "text", text: t });
    setStatus("thinking");
  };

  // ---- push to talk
  const pttDown = async () => {
    if (status === "connecting" || status === "closed" || status === "error" || pressing) return;
    setError(null);
    setPressing(true);
    pressingRef.current = true;
    // barge-in: cut the agent off immediately, and measure how long that took
    const wasSpeaking = player.current.playing || statusRef.current === "speaking" || window.speechSynthesis?.speaking === true;
    const t0 = performance.now();
    player.current.stop();
    stopSpeaking();
    barge.current = { bargeIn: wasSpeaking, stopMs: wasSpeaking ? Math.round(performance.now() - t0) + player.current.outputLatencyMs : 0 };
    try {
      if (modeRef.current === "gemini_live") {
        await mic.current.open();
        await mic.current.resume();
        mic.current.onChunk = (pcm) => send({ type: "audio", data: toBase64(pcm) });
        mic.current.beginUtterance();
        send({ type: "activity_start" });
        mic.current.streaming = true;
      } else {
        if (!recognitionSupported()) {
          setError("This browser has no speech recognition. Use Chrome/Edge, or type your report.");
          setPressing(false);
          pressingRef.current = false;
          return;
        }
        // level meter + capture metrics only; recognition is done by the browser
        mic.current.open().then(() => mic.current.resume()).then(() => { if (pressingRef.current) mic.current.beginUtterance(); }).catch(() => undefined);
        rec.current.start(speechLang(lang));
      }
      setStatus("listening");
    } catch (e) {
      setPressing(false);
      pressingRef.current = false;
      if (e instanceof DOMException && e.name === "NotAllowedError") setMicBlocked(true);
      setError(e instanceof DOMException && e.name === "NotAllowedError" ? "Microphone permission denied. Allow the microphone for this site." : `Microphone error: ${String(e)}`);
    }
  };

  const pttUp = () => {
    if (!pressing) return;
    setPressing(false);
    pressingRef.current = false;
    const m = mic.current.endUtterance();
    if (m) {
      setCapture(m);
      send({ type: "utterance_metrics", ...m, barge_in: barge.current.bargeIn, playback_stop_ms: barge.current.stopMs });
    }
    if (modeRef.current === "gemini_live") {
      mic.current.streaming = false;
      send({ type: "activity_end" });
      setStatus("thinking");
    } else {
      rec.current.stop();
      setStatus("thinking");
    }
  };

  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if (e.code === "Space" && !e.repeat && (e.target as HTMLElement).tagName !== "INPUT" && (e.target as HTMLElement).tagName !== "TEXTAREA") {
        e.preventDefault();
        void pttDown();
      }
    };
    const up = (e: KeyboardEvent) => {
      if (e.code === "Space" && (e.target as HTMLElement).tagName !== "INPUT") pttUp();
    };
    window.addEventListener("keydown", down);
    window.addEventListener("keyup", up);
    return () => {
      window.removeEventListener("keydown", down);
      window.removeEventListener("keyup", up);
    };
  });

  const wo = snap.work_order;
  const proposal = snap.proposal && snap.proposal.status === "pending_confirmation" ? snap.proposal : null;
  const live = mode?.mode === "gemini_live";
  const phrases = PHRASES[lang] ?? PHRASES.en;
  const noSpeech = !!mode && !live && !recognitionSupported();
  const statusText: Record<Status, string> = {
    connecting: "Connecting…", idle: "Hold to talk", listening: "Listening… release when done", thinking: tool ?? "Thinking…",
    speaking: "LineSaathi is speaking — hold to interrupt", error: "Connection problem", closed: "Session ended",
  };

  // replies that fit what the agent is waiting for right now
  const suggestions: string[] = (() => {
    if (!wo || wo.state === "CLOSED" || wo.state === "CANCELLED") return [phrases.report];
    if (proposal) return [phrases.yes, phrases.no];
    if (wo.state === "RESTART_PENDING" || wo.state === "RESTART_FAILED") return [phrases.restart];
    const out = [phrases.yes, phrases.no];
    if (phrases.empty && snap.inventory?.sufficient && !(snap.reservations ?? []).length) out.push(phrases.empty);
    return out;
  })();

  const modeChip = mode && (
    <span title={mode.model ? `${mode.label} · ${mode.model}` : mode.label}
      className={cx("inline-flex max-w-full items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ring-1 ring-inset",
        live ? "bg-brand-500/10 text-brand-200 ring-brand-400/25" : mode.mode === "gemini_text" ? "bg-ai-500/10 text-ai-200 ring-ai-400/25" : "bg-warn-400/10 text-warn-200 ring-warn-400/25")}>
      {live ? <Radio className="size-3.5 shrink-0" /> : mode.mode === "gemini_text" ? <Bot className="size-3.5 shrink-0" /> : <Cpu className="size-3.5 shrink-0" />}
      <span className="truncate">{mode.label}{mode.model && <span className="hidden opacity-70 sm:inline"> · {mode.model}</span>}</span>
    </span>
  );

  return (
    <div className="min-h-full text-slate-200">
      <div className="mx-auto grid max-w-[1600px] gap-5 px-4 pb-40 pt-5 sm:px-6 lg:grid-cols-12 lg:gap-6 lg:px-8 lg:pb-6 lg:pt-6">
        {/* ================= conversation */}
        <section className="flex min-w-0 flex-col lg:sticky lg:top-6 lg:col-span-5 lg:h-[calc(100dvh-7rem)] xl:col-span-5" aria-label="Conversation">
          <div className="mb-4 flex flex-wrap items-center gap-x-3 gap-y-2">
            <div className="mr-auto min-w-0">
              <h1 className="flex items-center gap-2 text-lg font-semibold text-white">
                Live Voice Agent
                {status !== "connecting" && status !== "closed" && status !== "error" && <span className="size-2 rounded-full bg-ok-400 animate-live" aria-label="connected" />}
              </h1>
              <p className="text-xs text-slate-500">Let the line wait for the repair, not for the paperwork.</p>
            </div>
            <label className="sr-only" htmlFor="voice-lang">Language</label>
            <select id="voice-lang" value={lang} onChange={(e) => setLang(e.target.value)}
              className="h-8 rounded-lg border border-white/10 bg-white/[0.05] px-2.5 text-xs text-slate-200 outline-none transition hover:bg-white/[0.08] focus-visible:border-brand-400">
              {LANGS.map((l) => <option key={l.code} value={l.code} className="text-slate-900">{l.label}</option>)}
            </select>
          </div>
          {modeChip && <div className="mb-4 -mt-1">{modeChip}</div>}

          {/* talk dock: fixed at the thumb on phones and tablets, a card on desktop */}
          <div className={cx("fixed inset-x-0 bottom-0 z-30 border-t border-white/[0.08] bg-navy-900/95 px-4 pt-3 pb-[calc(env(safe-area-inset-bottom)+0.75rem)] backdrop-blur-md",
            "grid grid-cols-[auto_1fr] items-center gap-x-4",
            "lg:relative lg:inset-auto lg:z-auto lg:flex lg:flex-col lg:items-center lg:overflow-hidden lg:rounded-2xl lg:border lg:bg-gradient-to-b lg:from-navy-700/50 lg:to-navy-800/30 lg:px-6 lg:pb-5 lg:pt-7 lg:backdrop-blur-none")}>
            <div className="pointer-events-none absolute inset-0 hidden bg-grid-dark opacity-60 lg:block" aria-hidden />
            <canvas ref={canvas} aria-hidden
              className="pointer-events-none col-start-2 row-start-2 h-6 w-full lg:absolute lg:inset-x-6 lg:top-[63px] lg:h-24 lg:w-auto" />
            <div className="row-span-2 lg:relative">
              <Orb status={status} px={wide ? 172 : 84} glowRef={glow} label="Hold to talk" onDown={() => void pttDown()} onUp={pttUp} />
            </div>
            <div className="col-start-2 row-start-1 min-w-0 lg:relative lg:mt-5 lg:text-center" aria-live="polite">
              <p className={cx("line-clamp-2 text-[15px] font-semibold leading-5 lg:text-base", status === "error" || status === "closed" ? "text-slate-400" : "text-white")}>{statusText[status]}</p>
              <p className="mt-1 hidden text-xs text-slate-500 lg:block">Hold the button or <Kbd dark>Space</Kbd> · Hindi, Kannada, Tamil, Telugu, English or a mix</p>
            </div>
            {(status === "closed" || status === "error") && (
              <div className="col-span-2 mt-2 lg:relative lg:mt-3">
                <Button variant="darkGhost" size="sm" onClick={() => window.location.reload()}><RefreshCw className="size-3.5" /> Reconnect</Button>
              </div>
            )}
          </div>

          {(micBlocked || noSpeech) && (
            <div className="mt-3 flex gap-2.5 rounded-xl border border-warn-400/25 bg-warn-400/10 px-3.5 py-2.5 text-[13px] leading-5 text-warn-100" role="status">
              <MicOff className="mt-0.5 size-4 shrink-0 text-warn-300" aria-hidden />
              <span>{micBlocked
                ? "The microphone is blocked for this site. Allow it from the lock icon in the address bar, or type your report below."
                : "This browser has no speech recognition in this mode. Use Chrome or Edge to talk, or type your report below."}</span>
            </div>
          )}
          {error && (
            <div className="mt-3 flex items-start gap-2.5 rounded-xl border border-bad-400/25 bg-bad-500/10 px-3.5 py-2.5 text-[13px] leading-5 text-bad-100 animate-fade-up" role="alert">
              <AlertTriangle className="mt-0.5 size-4 shrink-0 text-bad-300" aria-hidden />
              <span className="flex-1">{error}</span>
              <button type="button" onClick={() => setError(null)} className="rounded p-0.5 text-bad-200 hover:bg-white/10" aria-label="Dismiss"><X className="size-3.5" /></button>
            </div>
          )}

          {/* transcript */}
          <div ref={scroller} aria-live="polite" aria-label="Transcript"
            className="mt-4 max-h-[55vh] min-h-[220px] flex-1 space-y-4 overflow-y-auto rounded-2xl border border-white/[0.08] bg-navy-950/40 p-4 scrollbar-thin lg:max-h-none lg:min-h-0">
            {lines.length === 0 && status !== "thinking" && (
              <div className="flex h-full min-h-[160px] flex-col items-center justify-center text-center">
                <p className="text-sm font-medium text-slate-300">The live transcript appears here</p>
                <p className="mt-1 max-w-xs text-xs leading-5 text-slate-500">Each line you speak is tagged with the language LineSaathi heard, including mixed Hinglish.</p>
              </div>
            )}
            {lines.map((l) => <Bubble key={l.id} line={l} name={user?.name ?? "You"} />)}
            {status === "thinking" && <ThinkingBubble label={tool ?? "Thinking…"} />}
          </div>

          {capture && (
            <p className={cx("mt-2 px-1 text-[11px] tabular-nums", captureAdvice(capture) ? "text-warn-300" : "text-slate-500")} title="Measured on this device after browser noise suppression">
              Last capture: {capture.snr_db != null ? `SNR ${capture.snr_db} dB` : "SNR not measured"} · clipping {capture.clipped_pct}%
              {captureAdvice(capture) && <> · {captureAdvice(capture)}</>}
            </p>
          )}

          {/* replies and typed fallback */}
          <div className="mt-3 space-y-2.5">
            <div className="flex flex-wrap gap-1.5" aria-label="Suggested replies">
              {suggestions.map((q) => (
                <button key={q} type="button" onClick={() => sendText(q)} disabled={status === "connecting" || status === "closed"}
                  className="max-w-full truncate rounded-full bg-white/[0.05] px-3 py-1.5 text-[13px] text-slate-200 ring-1 ring-inset ring-white/10 transition hover:bg-white/[0.1] hover:ring-white/20 disabled:opacity-40">
                  {q}
                </button>
              ))}
            </div>
            <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); sendText(typed); setTyped(""); }}>
              <label htmlFor="voice-typed" className="sr-only">Type what you would say</label>
              <input id="voice-typed" value={typed} onChange={(e) => setTyped(e.target.value)} placeholder="Or type what you would say…" autoComplete="off"
                className="h-11 min-w-0 flex-1 rounded-xl border border-white/10 bg-white/[0.04] px-3.5 text-sm text-white outline-none transition placeholder:text-slate-500 focus:border-brand-400 focus:bg-white/[0.06]" />
              <Button variant="primary" size="lg" type="submit" aria-label="Send" disabled={!typed.trim() || status === "connecting" || status === "closed"} className="h-11 px-4">
                <Send className="size-4" />
              </Button>
            </form>
          </div>
        </section>

        {/* ================= what the agent is doing */}
        <section className="min-w-0 space-y-4 lg:col-span-7" aria-label="Breakdown">
          {!wo ? (
            <>
              <HowItWorks examples={Object.entries(PHRASES).map(([k, p]) => ({ lang: k, text: p.report }))} onExample={sendText} />
              {snap.asset && <AssetCard asset={snap.asset} />}
              {tools.length > 0 && <ActivityTimeline tools={tools} history={[]} live={live} />}
            </>
          ) : (
            <>
              <section className="relative overflow-hidden rounded-2xl border border-white/[0.08] bg-gradient-to-br from-navy-700/60 to-navy-800/40 p-5 animate-fade-up sm:p-6">
                <div className={cx("pointer-events-none absolute -right-24 -top-24 size-72 rounded-full blur-3xl", wo.is_open ? "bg-bad-500/10" : "bg-ok-500/10")} aria-hidden />
                <div className="relative flex flex-wrap items-start justify-between gap-4">
                  <div className="min-w-0">
                    <p className="text-xs font-medium uppercase tracking-wide text-slate-400">{wo.line_name} · {wo.asset_name}</p>
                    <p className="mt-1 text-2xl font-semibold tracking-tight text-white">
                      <span className="font-mono">{wo.asset_code}</span> <span className="text-navy-400">/</span>{" "}
                      <Link to={`/work-orders/${wo.id}`} className="hover:underline">{wo.number}</Link>
                    </p>
                    <p className="mt-1.5 max-w-xl text-sm leading-6 text-slate-300">{wo.symptoms}</p>
                    <div className="mt-3 flex flex-wrap items-center gap-2">
                      <StateBadge dark state={wo.state} label={wo.state_label} />
                      {wo.severity && <Badge dark tone={wo.severity === "high" || wo.severity === "critical" ? "red" : "slate"}>Severity {wo.severity}</Badge>}
                      {wo.safety_hold && <Badge dark tone="amber" dot>Safety hold</Badge>}
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="text-xs text-slate-400">{wo.is_open ? "Down for" : "Total downtime"}</p>
                    {wo.is_open
                      ? <LiveClock since={wo.reported_at} className="text-3xl font-semibold tracking-tight text-white" />
                      : <p className="text-3xl font-semibold tracking-tight text-white">{duration(wo.downtime_minutes)}</p>}
                  </div>
                </div>
                <div className="relative mt-5"><Stepper wo={wo} dark /></div>
              </section>

              {wo.safety_hold && (
                <div className="flex gap-3 rounded-2xl border border-warn-400/30 bg-warn-400/10 p-4 text-sm text-warn-100">
                  <AlertTriangle className="mt-0.5 size-4 shrink-0 text-warn-300" aria-hidden />
                  <div>
                    <p className="font-semibold text-warn-200">Safety first: {wo.safety_hold.titles.join(", ") || wo.safety_hold.hazards.join(", ")}</p>
                    <p className="mt-0.5 leading-6">{wo.safety_hold.must_say_first}</p>
                  </div>
                </div>
              )}

              {proposal && (
                <ProposalPanel dark p={proposal} busy={confirmBusy}
                  onConfirm={() => { setConfirmBusy(true); stopSpeaking(); player.current.stop(); send({ type: "ui_confirm", proposal_id: proposal.id }); }}
                  onCancel={() => { setConfirmBusy(true); send({ type: "ui_cancel", proposal_id: proposal.id }); }} />
              )}
              {(wo.state === "RESTART_PENDING" || wo.state === "RESTART_FAILED") && !proposal && (
                <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-brand-400/25 bg-brand-500/10 p-4">
                  <div className="flex items-start gap-3">
                    <Wrench className="mt-0.5 size-5 shrink-0 text-brand-300" aria-hidden />
                    <div>
                      <p className="text-sm font-semibold text-white">{wo.state === "RESTART_FAILED" ? "Restart did not hold" : "Repair in progress"}</p>
                      <p className="mt-0.5 text-[13px] text-slate-300">Say “{phrases.restart}” when it runs, or record the restart here.</p>
                    </div>
                  </div>
                  <Button variant="primary" onClick={() => setRestartOpen(true)}>Record restart</Button>
                </div>
              )}
              {wo.state === "CLOSED" && wo.summary && (
                <div className="rounded-2xl border border-ok-400/30 bg-ok-500/10 p-5 animate-fade-up">
                  <p className="flex items-center gap-2 text-sm font-semibold text-ok-200"><CheckCircle2 className="size-4" /> Closed · record complete</p>
                  <dl className="mt-3 grid gap-3 text-sm sm:grid-cols-3">
                    <div><dt className="text-xs text-slate-400">Cause</dt><dd className="mt-0.5 text-white">{wo.summary.cause}</dd><dd className="text-[13px] text-slate-300">{wo.summary.action}</dd></div>
                    <div><dt className="text-xs text-slate-400">Parts</dt><dd className="mt-0.5 font-mono text-white">{wo.summary.parts || "None"}</dd></div>
                    <div><dt className="text-xs text-slate-400">Downtime</dt><dd className="mt-0.5 text-white">{duration(wo.summary.downtime_minutes)}</dd></div>
                  </dl>
                  <div className="mt-4 flex flex-wrap gap-2">
                    <Link to={`/work-orders/${wo.id}`}><Button variant="dark" size="sm">Open full record</Button></Link>
                  </div>
                </div>
              )}

              <TrustStrip snap={snap} thinking={status === "thinking"} mode={mode?.mode} />

              <div className="grid gap-4 md:grid-cols-2">
                {snap.approval && <ApprovalPanel dark a={snap.approval} />}
                {snap.diagnosis && <DiagnosisPanel dark d={snap.diagnosis} />}
                {snap.inventory && <InventoryPanel dark inv={snap.inventory} mismatch={snap.inventory_mismatch} />}
                {snap.history && <HistoryPanel dark records={snap.history} />}
              </div>
              {((snap.purchase_requests ?? []).length > 0 || (snap.reservations ?? []).length > 0) && (
                <ExecutionPanel dark prs={snap.purchase_requests ?? []} reservations={snap.reservations ?? []} />
              )}
              <ActivityTimeline tools={tools} history={wo.state_history} live={live} />
              {snap.asset && <AssetCard asset={snap.asset} />}
            </>
          )}
        </section>
      </div>
      {wo && <RestartDialog wo={wo} open={restartOpen} onClose={() => setRestartOpen(false)} onDone={() => setError(null)} />}
    </div>
  );
}
