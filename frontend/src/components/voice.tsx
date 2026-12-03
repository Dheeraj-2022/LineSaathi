/** Presentational pieces of the Live Voice Agent screen. All state and the WebSocket/audio logic live in pages/Voice.tsx. */
import {
  BookOpen, Check, CircleDot, ClipboardPlus, Database, Ear, Factory, FilePen, Gavel, Hand, History, Languages, Loader2, Mic, MicOff, Package,
  ScanSearch, ShieldCheck, Sparkles, Stethoscope, Volume2, X,
} from "lucide-react";
import { useEffect, useState, type ReactNode, type Ref } from "react";
import { time } from "../lib/format";
import { languageTag } from "../lib/language";
import type { Asset, Snapshot, StateChange } from "../lib/types";
import { proposerLabel, toolInfo, type ToolKind } from "../lib/workflow";
import { LogoMark } from "./brand";
import { Badge, cx } from "./ui";

export type VoiceStatus = "connecting" | "idle" | "listening" | "thinking" | "speaking" | "error" | "closed";

// ------------------------------------------------------------------ push-to-talk orb
const FACE: Record<VoiceStatus, string> = {
  connecting: "bg-navy-600 text-slate-300",
  idle: "bg-gradient-to-b from-brand-500 to-brand-700 text-white shadow-[0_16px_48px_-12px_rgb(37_99_235/0.8),inset_0_1px_0_rgb(255_255_255/0.25)] hover:from-brand-400 hover:to-brand-600",
  listening: "bg-gradient-to-b from-brand-400 to-brand-600 text-white shadow-[0_0_0_6px_rgb(96_165_250/0.25),0_16px_56px_-8px_rgb(59_130_246/0.9),inset_0_1px_0_rgb(255_255_255/0.3)]",
  thinking: "bg-gradient-to-b from-ai-500 to-ai-700 text-white shadow-[0_16px_48px_-12px_rgb(99_102_241/0.8),inset_0_1px_0_rgb(255_255_255/0.2)]",
  speaking: "bg-gradient-to-b from-ai-400 to-ai-600 text-white shadow-[0_16px_48px_-12px_rgb(129_140_248/0.85),inset_0_1px_0_rgb(255_255_255/0.25)]",
  error: "bg-navy-600 text-slate-400",
  closed: "bg-navy-600 text-slate-400",
};
const GLOW: Record<VoiceStatus, string> = {
  connecting: "rgb(100 116 139 / 0.25)", idle: "rgb(37 99 235 / 0.35)", listening: "rgb(59 130 246 / 0.6)", thinking: "rgb(99 102 241 / 0.45)",
  speaking: "rgb(129 140 248 / 0.5)", error: "rgb(239 68 68 / 0.2)", closed: "rgb(100 116 139 / 0.2)",
};

export function Orb({ status, onDown, onUp, px, glowRef, label }:
  { status: VoiceStatus; onDown: () => void; onUp: () => void; px: number; glowRef: Ref<HTMLSpanElement>; label: string }) {
  const disabled = status === "connecting" || status === "closed";
  const icon = status === "thinking" ? <Sparkles className="size-[34%]" />
    : status === "speaking" ? <Volume2 className="size-[34%]" />
    : status === "connecting" ? <Loader2 className="size-[30%] animate-spin" />
    : status === "error" || status === "closed" ? <MicOff className="size-[32%]" />
    : <Mic className="size-[38%]" />;
  const ring = (cls: string, delay = "0s") => <span className={cx("absolute inset-[11%] rounded-full border-2 animate-pulse-ring", cls)} style={{ animationDelay: delay }} aria-hidden />;
  return (
    <div className="relative flex shrink-0 items-center justify-center" style={{ width: px, height: px }}>
      <span ref={glowRef} className="absolute inset-[8%] rounded-full blur-2xl transition-[background-color] duration-500" aria-hidden
        style={{ background: GLOW[status], transform: "scale(calc(0.92 + var(--lvl, 0) * 0.55))" }} />
      {status === "idle" && <span className="absolute inset-[6%] rounded-full bg-brand-500/15 animate-breathe" aria-hidden />}
      {status === "listening" && <>{ring("border-brand-300/60")}{ring("border-brand-300/40", "0.6s")}{ring("border-brand-300/25", "1.2s")}</>}
      {status === "speaking" && <>{ring("border-ai-300/50")}{ring("border-ai-300/30", "0.7s")}</>}
      {status === "thinking" && (
        <span className="absolute inset-[6%] rounded-full animate-spin-slow" aria-hidden
          style={{
            background: "conic-gradient(from 0deg, transparent 0 55%, rgb(165 180 252 / 0.95) 80%, transparent 100%)",
            WebkitMask: "radial-gradient(farthest-side, transparent calc(100% - 3px), #000 calc(100% - 3px))",
            mask: "radial-gradient(farthest-side, transparent calc(100% - 3px), #000 calc(100% - 3px))",
          }} />
      )}
      <button type="button"
        onPointerDown={(e) => { e.preventDefault(); onDown(); }}
        onPointerUp={onUp} onPointerLeave={onUp} onPointerCancel={onUp}
        onContextMenu={(e) => e.preventDefault()}
        disabled={disabled} aria-label={label}
        className={cx("relative z-10 flex touch-none select-none items-center justify-center rounded-full ring-1 ring-inset ring-white/20 transition-[transform,background-color,box-shadow] duration-200 active:scale-95 disabled:cursor-not-allowed",
          status === "listening" && "scale-[1.04]", FACE[status])}
        style={{ width: px * 0.76, height: px * 0.76 }}>
        {icon}
      </button>
    </div>
  );
}

// ------------------------------------------------------------------ transcript
export interface Line { id: number; role: "technician" | "agent"; text: string; final: boolean; at: number }

export function Bubble({ line, name }: { line: Line; name: string }) {
  const tech = line.role === "technician";
  const tag = tech && line.final ? languageTag(line.text) : null;
  return (
    <div className={cx("flex gap-2.5 animate-fade-up", tech ? "flex-row-reverse" : "flex-row")}>
      {tech
        ? <span className="mt-5 flex size-7 shrink-0 items-center justify-center rounded-full bg-brand-500/20 text-[11px] font-semibold text-brand-200" aria-hidden>{name.slice(0, 1).toUpperCase()}</span>
        : <LogoMark className="mt-5 size-7 rounded-full" />}
      <div className={cx("flex min-w-0 max-w-[85%] flex-col", tech ? "items-end" : "items-start")}>
        <p className="mb-1 flex items-center gap-1.5 px-1 text-[11px] text-slate-500">
          <span className="font-medium text-slate-400">{tech ? "You" : "LineSaathi"}</span>
          <span className="tabular-nums">{time(new Date(line.at).toISOString())}</span>
          {tag && (
            <span className="inline-flex items-center gap-1 rounded-full bg-white/[0.06] px-1.5 py-px text-[10px] font-medium text-slate-300 ring-1 ring-inset ring-white/10" title="Language detected from the transcript">
              <Languages className="size-3" aria-hidden />{tag.label}
            </span>
          )}
        </p>
        <div className={cx("rounded-2xl px-3.5 py-2.5 text-[15px] leading-relaxed",
          tech ? "rounded-tr-md bg-brand-600 text-white shadow-[0_8px_24px_-12px_rgb(37_99_235/0.7)]" : "rounded-tl-md bg-white/[0.06] text-slate-100 ring-1 ring-inset ring-white/[0.08]",
          !line.final && "opacity-75")}>
          {line.text}
          {!line.final && <span className="ml-1 inline-block h-4 w-[3px] translate-y-0.5 rounded-full bg-current align-baseline animate-blink" aria-hidden />}
        </div>
      </div>
    </div>
  );
}

export function ThinkingBubble({ label }: { label: string }) {
  return (
    <div className="flex gap-2.5 animate-fade-up" role="status">
      <LogoMark className="mt-1 size-7 rounded-full" />
      <div className="flex items-center gap-3 rounded-2xl rounded-tl-md bg-ai-500/10 px-3.5 py-3 text-sm text-ai-200 ring-1 ring-inset ring-ai-400/20">
        <span className="flex gap-1" aria-hidden>
          {[0, 1, 2].map((i) => <span key={i} className="size-1.5 rounded-full bg-ai-300 animate-blink" style={{ animationDelay: `${i * 0.18}s` }} />)}
        </span>
        {label}
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ agent activity: Gemini tool calls + committed state changes
export interface ToolEvent { id: number; name: string; status: string; message?: string; at: number }

const KIND_ICON: Record<ToolKind, ReactNode> = {
  read: <Database />, record: <FilePen />, propose: <Sparkles />, commit: <ShieldCheck />, cancel: <X />,
};
const TOOL_ICON: Record<string, ReactNode> = {
  identify_asset: <ScanSearch />, report_breakdown: <ClipboardPlus />, get_maintenance_history: <History />, search_manuals: <BookOpen />,
  suggest_diagnosis: <Stethoscope />, record_diagnosis: <Stethoscope />, check_inventory: <Package />, report_stock_mismatch: <Package />,
};
const KIND_TONE: Record<ToolKind, string> = {
  read: "bg-white/[0.06] text-slate-300 ring-white/10",
  record: "bg-brand-400/10 text-brand-300 ring-brand-400/20",
  propose: "bg-ai-400/10 text-ai-300 ring-ai-400/25",
  commit: "bg-ok-400/10 text-ok-300 ring-ok-400/25",
  cancel: "bg-white/[0.06] text-slate-400 ring-white/10",
};
const KIND_LABEL: Record<ToolKind, string> = { read: "read-only", record: "record", propose: "proposal", commit: "write gate", cancel: "cancel" };

type Entry = { key: string; at: number; node: ReactNode };

export function ActivityTimeline({ tools, history, live }: { tools: ToolEvent[]; history: StateChange[]; live: boolean }) {
  const [all, setAll] = useState(false);
  const entries: Entry[] = [
    ...tools.map((t) => {
      const info = toolInfo(t.name);
      const running = t.status === "running";
      const ok = t.status === "ok";
      return {
        key: `t${t.id}`, at: t.at, node: (
          <>
            <span className={cx("flex size-7 shrink-0 items-center justify-center rounded-lg ring-1 ring-inset [&>svg]:size-3.5", KIND_TONE[info.kind])}>{TOOL_ICON[t.name] ?? KIND_ICON[info.kind]}</span>
            <div className="min-w-0 flex-1">
              <p className="flex flex-wrap items-center gap-x-2 text-[13px] text-slate-200">
                {info.label}
                <span className="font-mono text-[10px] text-slate-500">{t.name}</span>
              </p>
              {t.message && <p className="mt-0.5 line-clamp-2 text-xs leading-5 text-slate-400">{t.message}</p>}
            </div>
            <span className="flex shrink-0 flex-col items-end gap-1">
              {running ? <Loader2 className="size-3.5 animate-spin text-ai-300" aria-label="running" />
                : ok ? <Check className="size-3.5 text-ok-400" aria-label="ok" />
                : <span className="rounded bg-warn-400/10 px-1 text-[10px] font-medium text-warn-300">{t.status.replace(/_/g, " ")}</span>}
              <span className="text-[10px] text-slate-500">{KIND_LABEL[info.kind]}</span>
            </span>
          </>
        ),
      };
    }),
    ...history.map((h, i) => ({
      key: `s${i}`, at: new Date(h.at).getTime(), node: (
        <>
          <span className="flex size-7 shrink-0 items-center justify-center rounded-lg bg-ok-400/10 text-ok-300 ring-1 ring-inset ring-ok-400/20"><CircleDot className="size-3.5" /></span>
          <div className="min-w-0 flex-1">
            <p className="text-[13px] text-slate-200">State <span className="text-slate-500">→</span> <span className="font-medium text-white">{h.to.replace(/_/g, " ").toLowerCase()}</span></p>
            <p className="mt-0.5 line-clamp-2 text-xs leading-5 text-slate-400">{h.reason}{h.by ? ` · ${h.by}` : ""}</p>
          </div>
          <span className="shrink-0 text-[10px] text-slate-500">committed</span>
        </>
      ),
    })),
  ].sort((a, b) => b.at - a.at);
  const shown = all ? entries : entries.slice(0, 8);
  return (
    <section className="rounded-2xl border border-white/[0.08] bg-white/[0.03] p-4 sm:p-5">
      <div className="mb-3 flex items-center justify-between gap-2">
        <div>
          <h3 className="text-[13px] font-semibold text-slate-200">Agent activity</h3>
          <p className="text-xs text-slate-500">{live ? "Gemini tool calls as they run, and every committed state change" : "Committed state changes · the live tool-call stream appears in Gemini Live mode"}</p>
        </div>
        {entries.length > 0 && <Badge dark>{entries.length}</Badge>}
      </div>
      {entries.length === 0 ? <p className="py-4 text-center text-sm text-slate-500">Nothing yet. Tool calls and state changes appear here as the agent works.</p> : (
        <ol className="space-y-1">
          {shown.map((e, i) => (
            <li key={e.key} className="stagger flex items-start gap-3 rounded-xl px-2 py-2 hover:bg-white/[0.03]" style={{ "--i": i } as React.CSSProperties}>
              <span className="w-12 shrink-0 pt-1.5 text-[10px] text-slate-500 tabular-nums">{time(new Date(e.at).toISOString())}</span>
              {e.node}
            </li>
          ))}
        </ol>
      )}
      {entries.length > 8 && (
        <button type="button" onClick={() => setAll((a) => !a)} className="mt-2 w-full rounded-lg py-1.5 text-xs font-medium text-slate-400 hover:bg-white/[0.04] hover:text-slate-200">
          {all ? "Show recent only" : `Show all ${entries.length}`}
        </button>
      )}
    </section>
  );
}

// ------------------------------------------------------------------ the trust boundary, made visible
type Phase = "done" | "active" | "waiting" | "failed" | "skipped" | "pending";

export function TrustStrip({ snap, thinking, mode }: { snap: Snapshot; thinking: boolean; mode?: string }) {
  const wo = snap.work_order;
  const prs = snap.purchase_requests ?? [];
  const res = snap.reservations ?? [];
  const proposal = snap.proposal && snap.proposal.status === "pending_confirmation" ? snap.proposal : null;
  const a = snap.approval;
  const committed = prs.length > 0 || res.length > 0 || (!!wo && ["RESTART_PENDING", "VERIFIED", "CLOSED", "EXECUTED"].includes(wo.state));
  // name the proposer the backend recorded (session mode), never assume Gemini
  const who = proposerLabel(snap.diagnosis ? snap.diagnosis.proposed_by : mode);
  const proposer = who.ai ? "Gemini" : who.label === "Technician" ? "Technician" : "Agent";

  const steps: { icon: ReactNode; title: string; phase: Phase; detail: string }[] = [
    {
      icon: <Sparkles />, title: `${proposer} proposes`,
      phase: snap.diagnosis || proposal || committed ? "done" : thinking ? "active" : "pending",
      detail: snap.diagnosis ? snap.diagnosis.cause : thinking ? "Reasoning over history, manual and stock" : "Cause, part and next action",
    },
    {
      icon: <ShieldCheck />, title: "Write gate validates",
      phase: proposal ? "waiting" : committed || a ? "done" : "pending",
      detail: proposal ? "Read-back is waiting for your yes" : committed || a ? "Schema, role, limit and read-back checked" : "Nothing changes without a check",
    },
    {
      icon: <Gavel />, title: "Human approves",
      phase: a ? (a.status === "pending" ? "waiting" : a.status === "approved" ? "done" : "failed") : committed ? "skipped" : "pending",
      detail: a ? (a.status === "pending" ? `Waiting for ${a.assigned_to_name}` : `${a.status === "approved" ? "Approved" : "Rejected"} by ${a.decided_by_name}`)
        : committed ? "Within the requester's limit" : "Only when spend is above a limit",
    },
    {
      icon: <Check />, title: "Committed & audited",
      phase: committed ? "done" : "pending",
      detail: prs.length ? `${prs[prs.length - 1].number} raised` : res.length ? `${res[res.length - 1].part_number} reserved` : committed ? "Recorded in the audit chain" : "Nothing committed yet",
    },
  ];
  const PH: Record<Phase, { dot: string; text: string }> = {
    done: { dot: "bg-ok-500/15 text-ok-300 ring-ok-400/30", text: "text-slate-200" },
    active: { dot: "bg-ai-500/20 text-ai-200 ring-ai-400/40", text: "text-white" },
    waiting: { dot: "bg-warn-400/15 text-warn-300 ring-warn-400/40", text: "text-white" },
    failed: { dot: "bg-bad-400/15 text-bad-300 ring-bad-400/40", text: "text-white" },
    skipped: { dot: "bg-white/[0.04] text-slate-500 ring-white/10", text: "text-slate-400" },
    pending: { dot: "bg-white/[0.04] text-slate-500 ring-white/10", text: "text-slate-400" },
  };
  return (
    <ol className="grid grid-cols-2 gap-px overflow-hidden rounded-2xl border border-white/[0.08] bg-white/[0.06] md:grid-cols-4" aria-label="Who decided what">
      {steps.map((s, i) => (
        <li key={s.title} className="relative bg-navy-900/95 p-3.5">
          <div className="flex items-center gap-2">
            <span className={cx("relative flex size-6 shrink-0 items-center justify-center rounded-full ring-1 ring-inset [&>svg]:size-3.5", PH[s.phase].dot)}>
              {(s.phase === "active" || s.phase === "waiting") && <span className={cx("absolute inset-0 rounded-full animate-pulse-ring", s.phase === "active" ? "bg-ai-400/40" : "bg-warn-400/40")} aria-hidden />}
              {s.phase === "done" ? <Check strokeWidth={3} /> : s.icon}
            </span>
            <p className={cx("text-[12px] font-semibold", PH[s.phase].text)}><span className="mr-1 text-slate-500">{i + 1}</span>{s.title}</p>
          </div>
          <p className="mt-1.5 line-clamp-2 text-xs leading-5 text-slate-400" title={s.detail}>{s.detail}</p>
        </li>
      ))}
    </ol>
  );
}

// ------------------------------------------------------------------ live downtime clock
export function LiveClock({ since, className }: { since: string; className?: string }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const id = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, []);
  const s = Math.max(0, Math.floor((now - new Date(since).getTime()) / 1000));
  const pad = (n: number) => String(n).padStart(2, "0");
  return <span className={cx("tabular-nums", className)} aria-label="Downtime so far">{pad(Math.floor(s / 3600))}:{pad(Math.floor((s % 3600) / 60))}:{pad(s % 60)}</span>;
}

// ------------------------------------------------------------------ the machine the agent resolved
export function AssetCard({ asset }: { asset: Asset }) {
  return (
    <section className="rounded-2xl border border-white/[0.08] bg-white/[0.03] p-4 animate-fade-up sm:p-5">
      <div className="mb-3 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <span className="flex size-7 items-center justify-center rounded-lg bg-white/[0.06] text-slate-300"><Factory className="size-4" /></span>
          <h3 className="text-[13px] font-semibold text-slate-200">Machine identified</h3>
        </div>
        <Badge dark dot tone={asset.status === "down" ? "red" : "green"}>{asset.status === "down" ? "Down" : "Running"}</Badge>
      </div>
      <p className="text-sm text-slate-300"><span className="font-mono text-base font-semibold text-white">{asset.code}</span> · {asset.name}</p>
      <p className="mt-0.5 text-xs text-slate-400">{[asset.make, asset.model].filter(Boolean).join(" ")}{asset.line_name ? ` · ${asset.line_name}` : ""} · criticality {asset.criticality}</p>
      {asset.aliases.length > 0 && (
        <div className="mt-3">
          <p className="mb-1.5 text-[11px] font-medium uppercase tracking-wide text-slate-500">Known on the floor as</p>
          <div className="flex flex-wrap gap-1.5">
            {asset.aliases.slice(0, 8).map((x) => <span key={x} className="rounded-md bg-white/[0.05] px-2 py-0.5 text-xs text-slate-300 ring-1 ring-inset ring-white/[0.08]">{x}</span>)}
            {asset.aliases.length > 8 && <span className="px-1 text-xs text-slate-500">+{asset.aliases.length - 8}</span>}
          </div>
        </div>
      )}
    </section>
  );
}

// ------------------------------------------------------------------ empty state: what the agent does, in 30 seconds
export function HowItWorks({ examples, onExample }: { examples: { lang: string; text: string }[]; onExample: (t: string) => void }) {
  const groups = [
    { icon: <Ear />, title: "Hear", text: "Push-to-talk in Hindi, Kannada, Tamil, Telugu or English, mixed mid-sentence. Interrupt any time." },
    { icon: <ScanSearch />, title: "Know", text: "Finds the machine from its floor name, past fixes, the OEM manual and the spare with its last-counted date." },
    { icon: <ClipboardPlus />, title: "Act", text: "Opens the work order, reserves the spare or prices a purchase request, and keeps the downtime clock." },
    { icon: <Gavel />, title: "Govern", text: "Spend limits enforced in code, approvals with full context, and an append-only audit of every step." },
  ];
  return (
    <div className="space-y-4 animate-fade-up">
      <section className="relative overflow-hidden rounded-2xl border border-white/[0.08] bg-gradient-to-br from-navy-700/60 via-navy-800/40 to-navy-900 p-5 sm:p-6">
        <div className="pointer-events-none absolute -right-20 -top-20 size-64 rounded-full bg-brand-500/15 blur-3xl" aria-hidden />
        <p className="text-xs font-semibold uppercase tracking-[0.1em] text-brand-300">No active breakdown</p>
        <h2 className="mt-2 max-w-lg text-xl font-semibold leading-snug text-white">Say which machine stopped and what you see. LineSaathi does the coordination while you work.</h2>
        <p className="mt-2 max-w-lg text-sm leading-6 text-slate-400">One spoken report becomes a work order, the past fix, the spare or a purchase request, the approval and the closed record.</p>
        <div className="mt-5">
          <p className="mb-2 flex items-center gap-1.5 text-xs font-medium text-slate-400"><Hand className="size-3.5" /> Try a report. Tap to send it as text, or hold the mic and say it.</p>
          <div className="flex flex-wrap gap-2">
            {examples.map((e) => (
              <button key={e.text} type="button" onClick={() => onExample(e.text)}
                className="group inline-flex max-w-full items-center gap-2 rounded-full bg-white/[0.05] py-1.5 pl-1.5 pr-3 text-left text-[13px] text-slate-200 ring-1 ring-inset ring-white/10 transition hover:bg-white/[0.09] hover:ring-white/20">
                <span className="rounded-full bg-white/10 px-2 py-0.5 text-[10px] font-semibold uppercase text-slate-300">{e.lang}</span>
                <span className="truncate">“{e.text}”</span>
              </button>
            ))}
          </div>
        </div>
      </section>
      <div className="grid gap-3 sm:grid-cols-2">
        {groups.map((g, i) => (
          <div key={g.title} className="stagger rounded-2xl border border-white/[0.08] bg-white/[0.03] p-4" style={{ "--i": i } as React.CSSProperties}>
            <span className="flex size-8 items-center justify-center rounded-lg bg-brand-500/15 text-brand-300 [&>svg]:size-4">{g.icon}</span>
            <p className="mt-3 text-sm font-semibold text-white">{g.title}</p>
            <p className="mt-1 text-[13px] leading-5 text-slate-400">{g.text}</p>
          </div>
        ))}
      </div>
      <p className="flex items-start gap-2 rounded-2xl border border-white/[0.08] bg-white/[0.02] p-4 text-[13px] leading-5 text-slate-400">
        <ShieldCheck className="mt-0.5 size-4 shrink-0 text-ok-400" aria-hidden />
        <span><b className="font-medium text-slate-200">The agent proposes; code commits; humans approve above limits.</b> The model never writes to a system of record. Every change passes the write gate after your spoken read-back, and is hash-chained in the audit trail.</span>
      </p>
    </div>
  );
}
