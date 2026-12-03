import { AlertTriangle, Bot, Cpu, Keyboard, Loader2, Mic, Radio, Send, Volume2, Wrench } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Badge, Button, cx, StateBadge } from "../components/ui";
import { ApprovalPanel, DiagnosisPanel, ExecutionPanel, HistoryPanel, InventoryPanel, ProposalPanel, RestartDialog, Stepper } from "../components/workflow";
import { wsUrl } from "../lib/api";
import { levelOf, MicCapture, PcmPlayer, toBase64 } from "../lib/audio";
import { captureAdvice, type UtteranceMetrics } from "../lib/audiometrics";
import { useAuth } from "../lib/auth";
import { duration, LANGS, minutesSince, speechLang } from "../lib/format";
import { useTick } from "../lib/hooks";
import { recognitionSupported, Recognizer, speak, stopSpeaking } from "../lib/speech";
import type { Snapshot } from "../lib/types";

type Status = "connecting" | "idle" | "listening" | "thinking" | "speaking" | "error" | "closed";
interface Line { id: number; role: "technician" | "agent"; text: string; final: boolean }

const TOOL_LABELS: Record<string, string> = {
  identify_asset: "Identifying machine", report_breakdown: "Opening work order", get_maintenance_history: "Reading maintenance history",
  search_manuals: "Searching OEM manual & SOPs", suggest_diagnosis: "Ranking probable causes", record_diagnosis: "Recording diagnosis",
  check_inventory: "Checking stock", report_stock_mismatch: "Flagging stock mismatch", propose_reservation: "Preparing reservation",
  propose_purchase_request: "Pricing purchase request", confirm_pending_action: "Write gate: validating & committing",
  cancel_pending_action: "Cancelling", propose_restart_record: "Preparing completion record", get_work_order_status: "Checking status",
};

const QUICK: Record<string, string[]> = {
  hi: ["Line 3 ka press band, pressure drop. Last month jaisa.", "Haan", "Nahi", "Nahi, khaali hai", "Machine chalu ho gayi"],
  en: ["The big press on line 3 stopped, pressure drop", "Yes", "No", "The machine is running again"],
  kn: ["ಲೈನ್ 3 ಪ್ರೆಸ್ ನಿಂತಿದೆ, ಪ್ರೆಶರ್ ಡ್ರಾಪ್ ಆಗಿದೆ", "ಹೌದು", "ಇಲ್ಲ", "machine chalu aagide"],
  ta: ["லைன் 3 பிரஸ் நின்னுடுச்சு, பிரஷர் டிராப்", "ஆமா", "இல்லை", "machine odudhu"],
  te: ["లైన్ 3 ప్రెస్ ఆగిపోయింది, ప్రెషర్ డ్రాప్", "అవును", "లేదు", "machine nadustondi"],
};

export function Voice() {
  const { user } = useAuth();
  const [params] = useSearchParams();
  const [lang, setLang] = useState(user?.preferred_language ?? "hi");
  const [status, setStatus] = useState<Status>("connecting");
  const [mode, setMode] = useState<{ mode: string; label: string; model: string | null } | null>(null);
  const [lines, setLines] = useState<Line[]>([]);
  const [snap, setSnap] = useState<Snapshot>({ work_order: null });
  const [tool, setTool] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [typed, setTyped] = useState("");
  const [showType, setShowType] = useState(false);
  const [restartOpen, setRestartOpen] = useState(false);
  const [pressing, setPressing] = useState(false);
  const [confirmBusy, setConfirmBusy] = useState(false);
  const [capture, setCapture] = useState<UtteranceMetrics | null>(null);
  useTick(15000);

  const ws = useRef<WebSocket | null>(null);
  const mic = useRef(new MicCapture());
  const player = useRef(new PcmPlayer());
  const rec = useRef(new Recognizer());
  const canvas = useRef<HTMLCanvasElement | null>(null);
  const lineId = useRef(0);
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
      const last = prev[prev.length - 1];
      if (last && last.role === role && !last.final) return [...prev.slice(0, -1), { ...last, text, final }];
      return [...prev, { id: ++lineId.current, role, text, final }];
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
      const m = JSON.parse(ev.data as string) as Record<string, unknown> & { type: string };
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
            speak(m.text as string, speechLang(langRef.current), () => {
              if (statusRef.current === "speaking") setStatus("idle");
            });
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
          setTool(m.status === "running" ? (TOOL_LABELS[m.name as string] ?? (m.name as string)) : null);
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
      try { sock.send(JSON.stringify({ type: "close" })); } catch { /* closed */ }
      sock.close();
      micRef.close();
      playerRef.close();
      stopSpeaking();
      r.abort();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    scroller.current?.scrollTo({ top: scroller.current.scrollHeight, behavior: "smooth" });
  }, [lines]);

  // ---- waveform
  useEffect(() => {
    let raf = 0;
    const data = new Uint8Array(new ArrayBuffer(512));
    const bars = new Array(48).fill(0);
    const draw = () => {
      const c = canvas.current;
      if (c) {
        const g = c.getContext("2d")!;
        const w = (c.width = c.clientWidth * devicePixelRatio);
        const h = (c.height = c.clientHeight * devicePixelRatio);
        g.clearRect(0, 0, w, h);
        const st = statusRef.current;
        let lvl = 0;
        if (st === "listening") lvl = levelOf(mic.current.analyser, data);
        else if (st === "speaking") lvl = player.current.playing ? levelOf(player.current.analyser, data) : 0.35 + 0.25 * Math.sin(Date.now() / 140);
        else if (st === "thinking") lvl = 0.08 + 0.05 * Math.sin(Date.now() / 200);
        bars.shift();
        bars.push(lvl);
        const bw = w / bars.length;
        g.fillStyle = st === "listening" ? "#f59e0b" : st === "speaking" ? "#34d399" : "#475569";
        bars.forEach((b, i) => {
          const bh = Math.max(2 * devicePixelRatio, b * h * 0.9);
          g.globalAlpha = 0.35 + 0.65 * (i / bars.length);
          g.fillRect(i * bw + bw * 0.2, (h - bh) / 2, bw * 0.6, bh);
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
          setShowType(true);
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
  const statusText: Record<Status, string> = {
    connecting: "Connecting…", idle: "Hold to talk", listening: "Listening… release when done", thinking: tool ?? "Thinking…",
    speaking: "LineSaathi is speaking — hold to interrupt", error: "Connection problem", closed: "Session ended — reload to reconnect",
  };

  return (
    <div className="min-h-full bg-ink-950 text-slate-200">
      <div className="mx-auto grid max-w-[1500px] gap-6 px-4 py-6 lg:grid-cols-12 lg:px-8">
        {/* ---------------- left: conversation */}
        <section className="flex flex-col lg:col-span-5 lg:h-[calc(100vh-6.5rem)]">
          <div className="mb-4 flex flex-wrap items-center gap-2">
            <h1 className="mr-auto text-lg font-semibold text-white">Report a breakdown</h1>
            <select value={lang} onChange={(e) => setLang(e.target.value)} aria-label="Language"
              className="rounded-lg border border-white/10 bg-white/5 px-2.5 py-1.5 text-xs text-slate-200 outline-none">
              {LANGS.map((l) => <option key={l.code} value={l.code} className="text-slate-900">{l.label}</option>)}
            </select>
          </div>
          {mode && (
            <div className={cx("mb-4 flex items-center gap-2 rounded-lg px-3 py-2 text-xs",
              mode.mode === "gemini_live" ? "bg-emerald-500/10 text-emerald-300" : mode.mode === "gemini_text" ? "bg-sky-500/10 text-sky-300" : "bg-amber-500/10 text-amber-300")}>
              {mode.mode === "gemini_live" ? <Radio className="size-3.5" /> : mode.mode === "gemini_text" ? <Bot className="size-3.5" /> : <Cpu className="size-3.5" />}
              <span>{mode.label}{mode.model && ` · ${mode.model}`}</span>
            </div>
          )}

          {/* mic */}
          <div className="relative flex flex-col items-center rounded-2xl border border-white/10 bg-gradient-to-b from-white/[0.06] to-transparent px-6 pb-6 pt-8">
            <canvas ref={canvas} className="pointer-events-none absolute inset-x-6 top-[4.5rem] h-24" aria-hidden />
            <div className="relative">
              {status === "listening" && <span className="pulse-ring absolute inset-0 rounded-full bg-brand-500/40" />}
              {status === "speaking" && <span className="pulse-ring absolute inset-0 rounded-full bg-emerald-400/25" />}
              <button
                onPointerDown={(e) => { e.preventDefault(); void pttDown(); }}
                onPointerUp={pttUp} onPointerLeave={pttUp} onPointerCancel={pttUp}
                onContextMenu={(e) => e.preventDefault()}
                disabled={status === "connecting" || status === "closed"}
                aria-label="Hold to talk"
                className={cx("relative flex size-36 touch-none select-none items-center justify-center rounded-full shadow-2xl transition active:scale-95 disabled:opacity-40",
                  status === "listening" ? "bg-brand-500 text-ink-950 shadow-brand-500/40" : "bg-white text-ink-950 hover:bg-brand-50")}>
                {status === "thinking" ? <Loader2 className="size-12 animate-spin" /> : status === "speaking" ? <Volume2 className="size-12" /> : <Mic className="size-14" />}
              </button>
            </div>
            <p className="mt-6 h-5 text-sm font-medium text-white">{statusText[status]}</p>
            <p className="mt-1 text-xs text-slate-500">Hold the button or the space bar · speak Hindi, Kannada, Tamil, Telugu or English</p>
            {capture && (
              <p className={cx("mt-2 text-[11px] tabular", captureAdvice(capture) ? "text-amber-300" : "text-slate-500")} title="Measured on this device after browser noise suppression">
                Last capture: {capture.snr_db != null ? `SNR ${capture.snr_db} dB` : "SNR not measured"} · clipping {capture.clipped_pct}%
                {captureAdvice(capture) && <> · {captureAdvice(capture)}</>}
              </p>
            )}
          </div>

          {error && (
            <div className="mt-3 flex gap-2 rounded-lg bg-rose-500/15 px-3 py-2 text-xs text-rose-200" role="alert">
              <AlertTriangle className="size-3.5 shrink-0" /> {error}
            </div>
          )}

          {/* transcript */}
          <div ref={scroller} className="mt-4 max-h-[55vh] min-h-[200px] flex-1 space-y-3 overflow-y-auto lg:max-h-none lg:min-h-0 rounded-2xl border border-white/10 bg-black/20 p-4 scrollbar-thin" aria-live="polite">
            {lines.length === 0 && <p className="py-8 text-center text-sm text-slate-500">The live transcript appears here.</p>}
            {lines.map((l) => (
              <div key={l.id} className={cx("flex", l.role === "technician" ? "justify-end" : "justify-start")}>
                <div className={cx("max-w-[85%] rounded-2xl px-3.5 py-2 text-[15px] leading-relaxed",
                  l.role === "technician" ? "rounded-br-sm bg-brand-500 text-ink-950" : "rounded-bl-sm bg-white/10 text-slate-100",
                  !l.final && "opacity-70")}>
                  {l.text}
                </div>
              </div>
            ))}
          </div>

          {/* typed fallback / quick phrases */}
          <div className="mt-3">
            <button onClick={() => setShowType((s) => !s)} className="flex items-center gap-1.5 text-xs text-slate-400 hover:text-white">
              <Keyboard className="size-3.5" /> {showType ? "Hide keyboard" : "Type instead / quick phrases"}
            </button>
            {showType && (
              <div className="mt-2 space-y-2">
                <div className="flex flex-wrap gap-1.5">
                  {(QUICK[lang] ?? QUICK.en).map((q) => (
                    <button key={q} onClick={() => sendText(q)} className="rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs text-slate-300 hover:bg-white/10">{q}</button>
                  ))}
                </div>
                <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); sendText(typed); setTyped(""); }}>
                  <input value={typed} onChange={(e) => setTyped(e.target.value)} placeholder="Type what you would say…"
                    className="flex-1 rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-sm text-white outline-none placeholder:text-slate-500 focus:border-brand-500" />
                  <Button variant="primary" className="bg-brand-500 text-ink-950 hover:bg-brand-400" type="submit"><Send className="size-4" /></Button>
                </form>
              </div>
            )}
          </div>
        </section>

        {/* ---------------- right: workflow */}
        <section className="lg:col-span-7 lg:max-h-[calc(100vh-6.5rem)] lg:overflow-y-auto lg:pr-1 scrollbar-thin">
          {!wo ? (
            <div className="flex h-full min-h-[300px] flex-col items-center justify-center rounded-2xl border border-dashed border-white/10 p-10 text-center">
              <Wrench className="mb-3 size-8 text-slate-600" />
              <p className="text-sm font-medium text-slate-300">No active breakdown</p>
              <p className="mt-1 max-w-sm text-xs text-slate-500">Say which machine stopped and what you see — e.g. “Line 3 ka press band, pressure drop.” LineSaathi finds the asset, its history and the spare.</p>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="text-xs uppercase tracking-wide text-slate-500">{wo.line_name} · {wo.asset_name}</p>
                    <p className="mt-0.5 text-2xl font-semibold text-white"><span className="font-mono">{wo.asset_code}</span> <span className="text-slate-500">·</span> {wo.number}</p>
                    <p className="mt-1 text-sm text-slate-400">{wo.symptoms}</p>
                  </div>
                  <div className="text-right">
                    <StateBadge state={wo.state} label={wo.state_label} />
                    <p className="mt-2 text-xs text-slate-500">{wo.is_open ? "Down for" : "Total downtime"}</p>
                    <p className="text-xl font-semibold tabular text-white">{duration(wo.is_open ? minutesSince(wo.reported_at) : wo.downtime_minutes)}</p>
                  </div>
                </div>
                <div className="mt-4"><Stepper wo={wo} dark /></div>
              </div>

              {proposal && (
                <ProposalPanel dark p={proposal} busy={confirmBusy}
                  onConfirm={() => { setConfirmBusy(true); stopSpeaking(); player.current.stop(); send({ type: "ui_confirm", proposal_id: proposal.id }); }}
                  onCancel={() => { setConfirmBusy(true); send({ type: "ui_cancel", proposal_id: proposal.id }); }} />
              )}
              {(wo.state === "RESTART_PENDING" || wo.state === "RESTART_FAILED") && !proposal && (
                <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-sky-500/30 bg-sky-500/10 p-4">
                  <p className="text-sm text-sky-100">Repair in progress. Say “machine chalu ho gayi” when it runs — or record it here.</p>
                  <Button variant="secondary" onClick={() => setRestartOpen(true)}>Record restart</Button>
                </div>
              )}
              {wo.state === "CLOSED" && wo.summary && (
                <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-4 text-sm text-emerald-100">
                  <p className="font-semibold text-emerald-300">Closed · record complete</p>
                  <p className="mt-1">Cause: <b>{wo.summary.cause}</b> · {wo.summary.action}</p>
                  <p>Parts: <span className="font-mono">{wo.summary.parts}</span> · Downtime {duration(wo.summary.downtime_minutes)}</p>
                </div>
              )}

              <div className="grid gap-4 md:grid-cols-2">
                {snap.approval && <ApprovalPanel dark a={snap.approval} />}
                {snap.inventory && <InventoryPanel dark inv={snap.inventory} mismatch={snap.inventory_mismatch} />}
                {snap.diagnosis && <DiagnosisPanel dark d={snap.diagnosis} />}
                {snap.history && <HistoryPanel dark records={snap.history} />}
                <div className="md:col-span-2"><ExecutionPanel dark prs={snap.purchase_requests ?? []} reservations={snap.reservations ?? []} /></div>
              </div>
              {snap.asset && (
                <p className="text-xs text-slate-500">
                  Asset {snap.asset.code} · {snap.asset.make} {snap.asset.model} · criticality {snap.asset.criticality} · aliases: {snap.asset.aliases.slice(0, 5).join(", ")}
                  {" "}<Badge tone="slate" className="ml-1">{snap.asset.status}</Badge>
                </p>
              )}
            </div>
          )}
        </section>
      </div>
      {wo && <RestartDialog wo={wo} open={restartOpen} onClose={() => setRestartOpen(false)} onDone={() => setError(null)} />}
    </div>
  );
}
