import {
  AlertTriangle, BadgeCheck, Check, CheckCircle2, Clock, History, Minus, Package, PackageCheck, Receipt, ShieldAlert, ShieldCheck, Sparkles,
  Stethoscope, Wrench, XCircle,
} from "lucide-react";
import { useState, type ReactNode } from "react";
import { api, ApiError } from "../lib/api";
import { ago, date, dateTime, duration, inr } from "../lib/format";
import { useApi } from "../lib/hooks";
import type { Approval, CauseCode, Diagnosis, HistoryRecord, InventoryCheck, Proposal, PurchaseRequest, Reservation, WorkOrder } from "../lib/types";
import { FAILED_STATES, proposerLabel, STEPS, stepIndex } from "../lib/workflow";
import { Badge, Button, cx, ErrorBox, Field, inputCls, Meter, Modal, textareaCls } from "./ui";

// ------------------------------------------------------------------ lifecycle stepper
/** Eight lifecycle steps. A step the work order passed without entering (e.g. no approval needed) shows as skipped, not done. */
export function Stepper({ wo, dark }: { wo: WorkOrder; dark?: boolean }) {
  const visited = new Set<string>(wo.state_history.map((h) => h.to));
  const cur = stepIndex(wo.state);
  const closed = wo.state === "CLOSED";
  const failed = (FAILED_STATES as string[]).includes(wo.state);
  const waiting = wo.state === "APPROVAL_PENDING" || wo.state === "ACTION_AWAITING_CONFIRMATION";
  return (
    <div>
      <ol className="grid grid-cols-8" aria-label="Work-order progress">
        {STEPS.map((s, i) => {
          const passed = closed || (cur >= 0 && i < cur);
          const skipped = passed && !s.states.some((x) => visited.has(x)) && s.key !== "closed";
          const active = !closed && i === cur;
          const dotCls = active
            ? failed ? "bg-bad-500 text-white ring-4 ring-bad-500/20" : waiting ? "bg-warn-500 text-white ring-4 ring-warn-500/20" : "bg-brand-600 text-white ring-4 ring-brand-500/20"
            : passed && !skipped ? "bg-ok-600 text-white"
            : skipped ? (dark ? "bg-white/10 text-slate-400" : "bg-slate-200 text-slate-500")
            : dark ? "bg-transparent text-slate-600 ring-1 ring-inset ring-white/15" : "bg-white text-slate-300 ring-1 ring-inset ring-slate-300";
          const lineCls = (closed || (cur >= 0 && i < cur)) ? "bg-ok-500/70" : dark ? "bg-white/10" : "bg-slate-200";
          return (
            <li key={s.key} className="relative flex min-w-0 flex-col items-center" aria-current={active ? "step" : undefined}
              title={skipped ? `${s.label}: not needed` : s.label}>
              {i < STEPS.length - 1 && <span className={cx("absolute left-1/2 top-[11px] h-0.5 w-full", lineCls)} aria-hidden />}
              <span className={cx("relative z-10 flex size-6 items-center justify-center rounded-full text-[11px] font-semibold transition-colors", dotCls)}>
                {active && !failed && <span className={cx("absolute inset-0 rounded-full animate-pulse-ring", waiting ? "bg-warn-500/40" : "bg-brand-500/40")} aria-hidden />}
                {passed && !skipped ? <Check className="size-3.5" strokeWidth={3} /> : skipped ? <Minus className="size-3" strokeWidth={3} /> : active && failed ? <XCircle className="size-3.5" /> : <span>{i + 1}</span>}
              </span>
              <span className={cx("mt-2 max-w-full truncate px-0.5 text-[10px] font-medium uppercase tracking-wide sm:text-[11px]",
                active ? (failed ? (dark ? "text-bad-300" : "text-bad-700") : waiting ? (dark ? "text-warn-300" : "text-warn-700") : dark ? "text-brand-300" : "text-brand-700")
                  : passed && !skipped ? (dark ? "text-slate-300" : "text-slate-600") : dark ? "text-slate-500" : "text-slate-400")}>{s.label}</span>
            </li>
          );
        })}
      </ol>
      {wo.state === "CANCELLED" && <p className={cx("mt-3 text-xs", dark ? "text-slate-400" : "text-slate-500")}>This work order was cancelled.</p>}
    </div>
  );
}

// ------------------------------------------------------------------ panel shell
type PanelTone = "amber" | "green" | "red" | "indigo";
export function Panel({ icon, title, tone, children, right, dark, className }:
  { icon: ReactNode; title: string; tone?: PanelTone; children: ReactNode; right?: ReactNode; dark?: boolean; className?: string }) {
  const toneCls = !tone ? "" : dark ? {
    amber: "border-warn-400/40 bg-warn-400/[0.07]", green: "border-ok-400/30 bg-ok-400/[0.06]", red: "border-bad-400/35 bg-bad-400/[0.07]", indigo: "border-ai-400/30 bg-ai-400/[0.06]",
  }[tone] : {
    amber: "border-warn-300 bg-warn-50/60", green: "border-ok-200 bg-ok-50/50", red: "border-bad-200 bg-bad-50/50", indigo: "border-ai-200 bg-ai-50/40",
  }[tone];
  const iconCls = dark ? {
    none: "bg-white/[0.06] text-slate-300", amber: "bg-warn-400/15 text-warn-300", green: "bg-ok-400/15 text-ok-300", red: "bg-bad-400/15 text-bad-300", indigo: "bg-ai-400/15 text-ai-300",
  }[tone ?? "none"] : {
    none: "bg-slate-100 text-slate-500", amber: "bg-warn-100 text-warn-700", green: "bg-ok-100 text-ok-700", red: "bg-bad-100 text-bad-700", indigo: "bg-ai-100 text-ai-700",
  }[tone ?? "none"];
  return (
    <section className={cx("min-w-0 rounded-2xl border p-4 animate-fade-up sm:p-5",
      dark ? "border-white/[0.08] bg-white/[0.03]" : "border-slate-200/80 bg-white shadow-card", toneCls, className)}>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-x-2 gap-y-1.5">
        <div className="flex min-w-0 items-center gap-2.5">
          <span className={cx("flex size-7 shrink-0 items-center justify-center rounded-lg [&>svg]:size-4", iconCls)}>{icon}</span>
          <h3 className={cx("truncate text-[13px] font-semibold", dark ? "text-slate-200" : "text-slate-800")}>{title}</h3>
        </div>
        {right}
      </div>
      <div className={dark ? "text-slate-300" : "text-slate-700"}>{children}</div>
    </section>
  );
}

// ------------------------------------------------------------------ evidence panels
export function HistoryPanel({ records, dark }: { records: HistoryRecord[]; dark?: boolean }) {
  return (
    <Panel dark={dark} icon={<History />} title="Maintenance history" right={records.length > 0 && <Badge dark={dark}>{records.length} on file</Badge>}>
      {records.length === 0 ? <p className="text-sm opacity-70">No recorded history for this machine.</p> : (
        <ol className="relative space-y-3 pl-4">
          <span className={cx("absolute bottom-1 left-[3px] top-1.5 w-px", dark ? "bg-white/10" : "bg-slate-200")} aria-hidden />
          {records.slice(0, 3).map((r, i) => (
            <li key={r.id} className="relative text-sm">
              <span className={cx("absolute -left-4 top-1.5 size-[7px] rounded-full ring-2", i === 0 ? "bg-brand-500" : dark ? "bg-slate-500" : "bg-slate-300",
                dark ? "ring-navy-900" : "ring-white")} aria-hidden />
              <div className="flex items-baseline justify-between gap-3">
                <span className={cx("font-medium", dark ? "text-slate-100" : "text-slate-900")}>{r.cause}</span>
                <span className="shrink-0 text-xs opacity-60 tabular-nums">{date(r.date)}</span>
              </div>
              <p className="mt-0.5 text-xs leading-5 opacity-75">
                {r.action}
                {r.parts.length > 0 && <> · <span className="font-mono">{r.parts.map((p) => `${p.part_number}×${p.quantity}`).join(", ")}</span></>}
                {" · "}{duration(r.downtime_minutes)} down
              </p>
            </li>
          ))}
        </ol>
      )}
    </Panel>
  );
}

export function DiagnosisPanel({ d, dark }: { d: Diagnosis; dark?: boolean }) {
  const who = proposerLabel(d.proposed_by);
  return (
    <Panel dark={dark} tone={who.ai ? "indigo" : undefined} icon={<Stethoscope />} title="Probable cause"
      right={<Badge dark={dark} tone={who.ai ? "indigo" : "slate"} title="Checked against the cause-code list and this machine's records">{who.ai && <Sparkles className="size-3" />}{who.label} · validated</Badge>}>
      <p className={cx("text-base font-semibold leading-6", dark ? "text-white" : "text-slate-900")}>{d.cause}</p>
      <p className="mt-1 text-sm leading-6 opacity-85">{d.recommended_action}</p>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        {d.part_numbers.map((p) => <Badge key={p} dark={dark} className="font-mono">{p}</Badge>)}
        <Badge dark={dark} className="font-mono">{d.cause_code}</Badge>
        {d.confidence != null && <span className="text-xs opacity-70">confidence {Math.round(d.confidence * 100)}%</span>}
      </div>
      {d.safety && (
        <p className={cx("mt-3 flex gap-2 rounded-xl p-3 text-xs leading-5", dark ? "bg-bad-500/15 text-bad-200" : "bg-bad-50 text-bad-800")}>
          <ShieldAlert className="mt-px size-4 shrink-0" aria-hidden /> {d.safety}
        </p>
      )}
    </Panel>
  );
}

export function InventoryPanel({ inv, mismatch, dark }: { inv: InventoryCheck; mismatch?: WorkOrder["inventory_mismatch"]; dark?: boolean }) {
  const loc = inv.locations[0];
  const stale = loc?.days_since_count != null && loc.days_since_count > 30;
  const cheapest = inv.suppliers.length ? Math.min(...inv.suppliers.map((s) => s.price)) : null;
  return (
    <Panel dark={dark} icon={<Package />} title="Spare & stock" tone={inv.sufficient ? undefined : "red"}
      right={<Badge dark={dark} dot tone={inv.sufficient ? "green" : "red"}>{inv.sufficient ? "In stock" : "Not available"}</Badge>}>
      <div className="flex items-baseline justify-between gap-3">
        <p className={cx("font-mono text-base font-semibold", dark ? "text-white" : "text-slate-900")}>{inv.part_number}</p>
        <p className="text-sm tabular-nums"><span className={cx("text-lg font-semibold", dark ? "text-white" : "text-slate-900")}>{inv.available}</span><span className="opacity-60"> available · need {inv.required_quantity}</span></p>
      </div>
      <p className="mt-0.5 text-sm opacity-80">{inv.part_name}</p>
      <Meter className="mt-3" value={inv.available} max={Math.max(inv.required_quantity, inv.available, 1)} tone={inv.sufficient ? "green" : "red"} label="Available against required" />
      {loc && (
        <p className={cx("mt-2.5 flex flex-wrap items-center gap-x-1.5 text-xs", stale ? (dark ? "text-warn-300" : "text-warn-700") : "opacity-65")}>
          {stale && <AlertTriangle className="size-3.5" aria-hidden />}
          {loc.location} · last counted {date(loc.last_counted_at)}{loc.days_since_count !== null && ` (${loc.days_since_count} d ago)`}
        </p>
      )}
      {mismatch && (
        <p className={cx("mt-2.5 flex gap-2 rounded-xl p-2.5 text-xs", dark ? "bg-warn-400/10 text-warn-200" : "bg-warn-50 text-warn-800")}>
          <AlertTriangle className="mt-px size-3.5 shrink-0" aria-hidden /> Mismatch flagged to stores: system says {mismatch.system_on_hand}, bin has {mismatch.physical_count}
        </p>
      )}
      {!inv.sufficient && inv.suppliers.length > 0 && (
        <ul className={cx("mt-3 space-y-1.5 border-t pt-3 text-xs", dark ? "border-white/10" : "border-slate-100")}>
          {inv.suppliers.map((s) => (
            <li key={s.name} className="flex items-center justify-between gap-3">
              <span className="min-w-0 truncate opacity-85">{s.name}</span>
              <span className="shrink-0 tabular-nums">
                <span className={cx("font-medium", dark ? "text-slate-100" : "text-slate-900")}>{inr(s.price)}</span>
                <span className="opacity-60"> · {s.lead_time_days} d</span>
                {s.price === cheapest && inv.suppliers.length > 1 && <span className="ml-1.5 opacity-60">lowest</span>}
              </span>
            </li>
          ))}
        </ul>
      )}
    </Panel>
  );
}

const PROPOSAL_TITLE: Record<Proposal["kind"], string> = {
  reserve_part: "Confirm the reservation", purchase_request: "Confirm the purchase request", record_restart: "Confirm the restart record",
};

/** The read-back: nothing is committed until the technician says yes (or taps it). */
export function ProposalPanel({ p, onConfirm, onCancel, busy, dark }: { p: Proposal; onConfirm: () => void; onCancel: () => void; busy?: boolean; dark?: boolean }) {
  const pl = p.payload;
  const facts: [string, ReactNode][] = [];
  if (pl.part_number) facts.push(["Part", <span className="font-mono">{pl.part_number}{pl.quantity ? ` ×${pl.quantity}` : ""}</span>]);
  if (pl.amount != null) facts.push(["Amount", inr(pl.amount)]);
  if (pl.supplier) facts.push(["Supplier", pl.supplier]);
  return (
    <section className={cx("rounded-2xl border-2 p-4 animate-scale-in sm:p-5", dark ? "border-warn-400/50 bg-warn-400/[0.08]" : "border-warn-300 bg-warn-50/70")} aria-live="polite">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className={cx("flex items-center gap-2 text-[13px] font-semibold", dark ? "text-warn-200" : "text-warn-800")}>
          <span className="relative flex size-2"><span className="absolute inset-0 rounded-full bg-warn-400 animate-ping" /><span className="relative size-2 rounded-full bg-warn-500" /></span>
          {PROPOSAL_TITLE[p.kind]} · read-back
        </p>
        <span className={cx("text-xs", dark ? "text-slate-400" : "text-slate-500")}>Nothing is committed until you confirm</span>
      </div>
      <p className={cx("mt-3 text-[17px] font-medium leading-7", dark ? "text-white" : "text-slate-900")}>“{p.readback}”</p>
      {facts.length > 0 && (
        <dl className={cx("mt-3 grid gap-x-6 gap-y-1 text-sm sm:grid-cols-3", dark ? "text-slate-300" : "text-slate-700")}>
          {facts.map(([k, v]) => <div key={k}><dt className="text-xs opacity-60">{k}</dt><dd className={cx("font-medium", dark ? "text-white" : "text-slate-900")}>{v}</dd></div>)}
        </dl>
      )}
      {p.requires_approval && pl.approver && (
        <p className={cx("mt-3 flex gap-2 rounded-xl p-3 text-[13px] leading-5", dark ? "bg-white/[0.05] text-slate-300" : "bg-white text-slate-700 ring-1 ring-warn-200")}>
          <ShieldCheck className={cx("mt-0.5 size-4 shrink-0", dark ? "text-warn-300" : "text-warn-600")} aria-hidden />
          <span>After your “haan”, this goes to <b className={dark ? "text-white" : "text-slate-900"}>{pl.approver.name}</b> ({pl.approver.role_label}) for approval{pl.escalation_reason ? ` · ${pl.escalation_reason}` : ""}.</span>
        </p>
      )}
      <div className="mt-4 grid grid-cols-[1fr_auto] gap-2 sm:flex sm:items-center">
        <Button variant="success" size="lg" onClick={onConfirm} loading={busy} className="sm:min-w-48"><Check className="size-5" /> Haan, confirm</Button>
        <Button variant={dark ? "dark" : "secondary"} size="lg" onClick={onCancel} disabled={busy}>Nahi</Button>
        <span className={cx("col-span-2 text-xs sm:ml-2", dark ? "text-slate-400" : "text-slate-500")}>or say “haan” / “nahi”</span>
      </div>
    </section>
  );
}

export function ApprovalPanel({ a, dark }: { a: Approval; dark?: boolean }) {
  const tone = a.status === "approved" ? "green" : a.status === "rejected" ? "red" : "amber";
  return (
    <Panel dark={dark} tone={tone} icon={a.status === "approved" ? <ShieldCheck /> : a.status === "rejected" ? <XCircle /> : <Clock />}
      title="Spend approval" right={<Badge dark={dark} dot pulse={a.status === "pending"} tone={tone}>{a.status === "pending" ? "Pending" : a.status === "approved" ? "Approved" : "Rejected"}</Badge>}>
      <p className={cx("text-2xl font-semibold tracking-tight", dark ? "text-white" : "text-slate-900")}>{inr(a.amount)}</p>
      <p className="mt-0.5 text-xs leading-5 opacity-75">{a.escalation_reason}</p>
      <p className="mt-3 text-sm">
        {a.status === "pending"
          ? <>Waiting for <b className={dark ? "text-white" : "text-slate-900"}>{a.assigned_to_name}</b> · sent {ago(a.created_at)}</>
          : <>{a.status === "approved" ? "Approved" : "Rejected"} by <b className={dark ? "text-white" : "text-slate-900"}>{a.decided_by_name}</b> · {dateTime(a.decided_at)}</>}
      </p>
      {a.decision_reason && <p className="mt-1.5 text-xs italic opacity-80">“{a.decision_reason}”</p>}
    </Panel>
  );
}

export function ExecutionPanel({ prs, reservations, dark }: { prs: PurchaseRequest[]; reservations: Reservation[]; dark?: boolean }) {
  if (!prs.length && !reservations.length) return null;
  return (
    <Panel dark={dark} tone="green" icon={<BadgeCheck />} title="Committed by the write gate" right={<Badge dark={dark} tone="green">Verified</Badge>}>
      <ul className="space-y-2.5 text-sm">
        {prs.map((p) => (
          <li key={p.id} className="flex flex-wrap items-start justify-between gap-2">
            <span className="flex items-start gap-2">
              <Receipt className="mt-0.5 size-4 shrink-0 opacity-60" aria-hidden />
              <span><b className={cx("font-mono", dark ? "text-white" : "text-slate-900")}>{p.number}</b> · <span className="font-mono">{p.part_number}</span>×{p.quantity} · {p.supplier}</span>
            </span>
            <span className="text-xs opacity-75">{inr(p.amount)} · {p.status}{p.erp?.simulated && " · dev ERP adapter"}</span>
          </li>
        ))}
        {reservations.map((r) => (
          <li key={r.id} className="flex flex-wrap items-start justify-between gap-2">
            <span className="flex items-start gap-2">
              <PackageCheck className="mt-0.5 size-4 shrink-0 opacity-60" aria-hidden />
              <span>Reserved <b className={cx("font-mono", dark ? "text-white" : "text-slate-900")}>{r.part_number}</b>×{r.quantity}</span>
            </span>
            <span className="text-xs opacity-75">{r.location} · {r.status}</span>
          </li>
        ))}
      </ul>
    </Panel>
  );
}

// ------------------------------------------------------------------ restart record (app path; the voice path uses a spoken read-back)
export function RestartDialog({ wo, open, onClose, onDone }: { wo: WorkOrder; open: boolean; onClose: () => void; onDone: () => void }) {
  const causes = useApi<CauseCode[]>(open ? "/api/cause-codes" : null);
  const detail = useApi<{ purchase_requests: PurchaseRequest[]; reservations: Reservation[] }>(open ? `/api/work-orders/${wo.id}` : null);
  const [ok, setOk] = useState(true);
  const [cause, setCause] = useState(wo.diagnosis?.cause_code ?? "");
  const [action, setAction] = useState(wo.diagnosis?.recommended_action ?? "");
  const [notes, setNotes] = useState("");
  const [parts, setParts] = useState<Record<string, number> | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const available: Record<string, number> = {};
  for (const p of detail.data?.purchase_requests ?? []) if (["approved", "ordered", "received"].includes(p.status)) available[p.part_number] = (available[p.part_number] ?? 0) + p.quantity;
  for (const r of detail.data?.reservations ?? []) if (r.status === "active") available[r.part_number] = (available[r.part_number] ?? 0) + r.quantity;
  const used = parts ?? available;

  const submit = async () => {
    setBusy(true);
    setErr(null);
    try {
      await api.post(`/api/work-orders/${wo.id}/restart`, {
        restart_ok: ok, cause_code: cause || null, action_taken: action, notes,
        parts_consumed: ok ? Object.entries(used).filter(([, q]) => q > 0).map(([part_number, quantity]) => ({ part_number, quantity })) : [],
      }, true);
      onDone();
      onClose();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  const choice = (on: boolean, good: boolean) => cx("rounded-xl border-2 p-4 text-left text-sm transition",
    on ? (good ? "border-ok-500 bg-ok-50" : "border-bad-500 bg-bad-50") : "border-slate-200 hover:border-slate-300");

  return (
    <Modal open={open} onClose={onClose} title={`Record restart · ${wo.number}`} description={`${wo.asset_code} ${wo.asset_name} · ${wo.line_name}`} wide icon={<Wrench className="size-4" />}
      footer={<><Button onClick={onClose}>Cancel</Button><Button variant={ok ? "success" : "danger"} onClick={submit} loading={busy}>{ok ? "Confirm restart & close" : "Record failed restart"}</Button></>}>
      <div className="space-y-5">
        <div className="grid gap-3 sm:grid-cols-2">
          <button type="button" onClick={() => setOk(true)} className={choice(ok, true)} aria-pressed={ok}>
            <CheckCircle2 className="mb-2 size-5 text-ok-600" />
            <b className="block text-slate-900">Machine restarted</b>
            <span className="text-xs text-slate-500">Running, and the first part is OK</span>
          </button>
          <button type="button" onClick={() => setOk(false)} className={choice(!ok, false)} aria-pressed={!ok}>
            <XCircle className="mb-2 size-5 text-bad-600" />
            <b className="block text-slate-900">Still not running</b>
            <span className="text-xs text-slate-500">The work order stays open</span>
          </button>
        </div>
        {ok && (
          <>
            <Field label="Final cause code">
              <select className={inputCls} value={cause} onChange={(e) => setCause(e.target.value)}>
                <option value="">Select…</option>
                {(causes.data ?? []).map((c) => <option key={c.id} value={c.code}>{c.code} — {c.name}</option>)}
              </select>
            </Field>
            <Field label="Repair action taken"><input className={inputCls} value={action} onChange={(e) => setAction(e.target.value)} /></Field>
            <div>
              <p className="mb-1.5 text-[13px] font-medium text-slate-700">Parts consumed <span className="font-normal text-slate-500">(reserved or purchased against this work order)</span></p>
              {Object.keys(available).length === 0 ? <p className="rounded-lg bg-slate-50 px-3 py-2.5 text-xs text-slate-500">No parts were reserved or purchased — this records a repair without parts.</p> : (
                <div className="space-y-1.5">
                  {Object.entries(available).map(([pn, max]) => (
                    <div key={pn} className="flex items-center justify-between gap-3 rounded-lg bg-slate-50 px-3 py-2 text-sm">
                      <span className="font-mono">{pn} <span className="font-sans text-xs text-slate-500">up to {max}</span></span>
                      <input type="number" min={0} max={max} value={used[pn] ?? 0} className={cx(inputCls, "w-20!")} aria-label={`Quantity of ${pn} used`}
                        onChange={(e) => setParts({ ...used, [pn]: Math.max(0, Math.min(max, Number(e.target.value))) })} />
                    </div>
                  ))}
                </div>
              )}
            </div>
          </>
        )}
        <Field label="Notes"><textarea className={textareaCls} rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} /></Field>
        {err && <ErrorBox message={err} />}
        <p className="flex items-start gap-2 text-xs leading-5 text-slate-500"><ShieldCheck className="mt-0.5 size-3.5 shrink-0 text-ok-600" /> The write gate validates closure: restart confirmed, cause, action and parts are all required, and the record is audited.</p>
      </div>
    </Modal>
  );
}
