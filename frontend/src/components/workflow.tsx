import { AlertTriangle, Check, CheckCircle2, Clock, History, Package, ShieldAlert, ShieldCheck, Stethoscope, Wrench, XCircle } from "lucide-react";
import { useState, type ReactNode } from "react";
import { api, ApiError } from "../lib/api";
import { date, dateTime, duration, inr } from "../lib/format";
import { useApi } from "../lib/hooks";
import type { Approval, CauseCode, Diagnosis, HistoryRecord, InventoryCheck, Proposal, PurchaseRequest, Reservation, WorkOrder, WOStateName } from "../lib/types";
import { Badge, Button, cx, ErrorBox, Field, inputCls, Modal } from "./ui";

const STEPS: { key: string; label: string; states: WOStateName[] }[] = [
  { key: "report", label: "Reported", states: ["REPORTED", "ASSET_IDENTIFIED"] },
  { key: "history", label: "History", states: ["HISTORY_RETRIEVED"] },
  { key: "diagnose", label: "Diagnosis", states: ["DIAGNOSIS_PROPOSED"] },
  { key: "stock", label: "Stock", states: ["INVENTORY_CHECKED", "ACTION_AWAITING_CONFIRMATION"] },
  { key: "approve", label: "Approval", states: ["APPROVAL_PENDING", "APPROVED", "REJECTED"] },
  { key: "execute", label: "Execute", states: ["EXECUTION_PENDING", "EXECUTED", "EXECUTION_FAILED"] },
  { key: "restart", label: "Restart", states: ["RESTART_PENDING", "RESTART_FAILED", "VERIFIED"] },
  { key: "closed", label: "Closed", states: ["CLOSED"] },
];

export function Stepper({ wo, dark }: { wo: WorkOrder; dark?: boolean }) {
  const visited = new Set(wo.state_history.map((h) => h.to));
  const cur = STEPS.findIndex((s) => s.states.includes(wo.state));
  return (
    <ol className="flex items-center gap-1">
      {STEPS.map((s, i) => {
        const done = i < cur || wo.state === "CLOSED" || (i !== cur && s.states.some((x) => visited.has(x)) && i < cur);
        const active = i === cur && wo.state !== "CLOSED";
        const bad = active && ["REJECTED", "EXECUTION_FAILED", "RESTART_FAILED"].includes(wo.state);
        return (
          <li key={s.key} className="flex min-w-0 flex-1 flex-col items-center gap-1.5">
            <div className={cx("h-1.5 w-full rounded-full",
              bad ? "bg-rose-500" : active ? "bg-brand-500" : done ? (dark ? "bg-emerald-400" : "bg-emerald-500") : dark ? "bg-white/10" : "bg-slate-200")} />
            <span className={cx("truncate text-[10px] font-medium uppercase tracking-wide",
              active ? (dark ? "text-brand-400" : "text-brand-700") : done ? (dark ? "text-slate-300" : "text-slate-600") : dark ? "text-slate-600" : "text-slate-400")}>{s.label}</span>
          </li>
        );
      })}
    </ol>
  );
}

function Panel({ icon, title, tone, children, right, dark }: { icon: ReactNode; title: string; tone?: "amber" | "green" | "red"; children: ReactNode; right?: ReactNode; dark?: boolean }) {
  return (
    <div className={cx("slide-up rounded-xl border p-4",
      dark ? "border-white/10 bg-white/[0.04]" : "border-slate-200 bg-white",
      tone === "amber" && (dark ? "border-brand-500/50 bg-brand-500/10" : "border-amber-300 bg-amber-50/50"),
      tone === "green" && (dark ? "border-emerald-500/40 bg-emerald-500/10" : "border-emerald-200 bg-emerald-50/50"),
      tone === "red" && (dark ? "border-rose-500/40 bg-rose-500/10" : "border-rose-200 bg-rose-50/50"))}>
      <div className="mb-2.5 flex items-center justify-between gap-2">
        <div className={cx("flex items-center gap-2 text-xs font-semibold uppercase tracking-wide", dark ? "text-slate-400" : "text-slate-500")}>{icon}{title}</div>
        {right}
      </div>
      <div className={dark ? "text-slate-200" : "text-slate-700"}>{children}</div>
    </div>
  );
}

export function HistoryPanel({ records, dark }: { records: HistoryRecord[]; dark?: boolean }) {
  return (
    <Panel dark={dark} icon={<History className="size-3.5" />} title="Maintenance history">
      {records.length === 0 ? <p className="text-sm opacity-70">No recorded history for this machine.</p> : (
        <ul className="space-y-2.5">
          {records.slice(0, 3).map((r) => (
            <li key={r.id} className="text-sm">
              <div className="flex items-baseline justify-between gap-2">
                <span className="font-medium">{r.cause}</span>
                <span className="shrink-0 text-xs opacity-60 tabular">{date(r.date)}</span>
              </div>
              <p className="text-xs opacity-70">{r.action}{r.parts.length > 0 && <> · <span className="font-mono">{r.parts.map((p) => `${p.part_number}×${p.quantity}`).join(", ")}</span></>} · {duration(r.downtime_minutes)} down</p>
            </li>
          ))}
        </ul>
      )}
    </Panel>
  );
}

export function DiagnosisPanel({ d, dark }: { d: Diagnosis; dark?: boolean }) {
  return (
    <Panel dark={dark} icon={<Stethoscope className="size-3.5" />} title="Probable cause" right={<Badge tone="violet">{d.proposed_by === "technician-ui" ? "technician" : "AI proposal · validated"}</Badge>}>
      <p className="text-base font-semibold">{d.cause}</p>
      <p className="mt-0.5 text-sm opacity-80">{d.recommended_action}</p>
      {d.part_numbers.length > 0 && <p className="mt-1.5 text-xs">Part: <span className="font-mono font-semibold">{d.part_numbers.join(", ")}</span></p>}
      {d.safety && (
        <p className={cx("mt-2.5 flex gap-2 rounded-lg p-2 text-xs", dark ? "bg-rose-500/15 text-rose-200" : "bg-rose-50 text-rose-800")}>
          <ShieldAlert className="mt-px size-3.5 shrink-0" /> {d.safety}
        </p>
      )}
    </Panel>
  );
}

export function InventoryPanel({ inv, mismatch, dark }: { inv: InventoryCheck; mismatch?: WorkOrder["inventory_mismatch"]; dark?: boolean }) {
  const loc = inv.locations[0];
  return (
    <Panel dark={dark} icon={<Package className="size-3.5" />} title="Spare & stock" tone={inv.sufficient ? undefined : "red"}
      right={inv.sufficient ? <Badge tone="green">In stock</Badge> : <Badge tone="red">Not available</Badge>}>
      <div className="flex items-baseline justify-between gap-2">
        <p className="font-mono text-base font-semibold">{inv.part_number}</p>
        <p className="text-sm tabular"><span className="text-lg font-semibold">{inv.available}</span> <span className="opacity-60">avail · need {inv.required_quantity}</span></p>
      </div>
      <p className="text-sm opacity-80">{inv.part_name}</p>
      {loc && <p className="mt-1 text-xs opacity-60">{loc.location} · last counted {date(loc.last_counted_at)}{loc.days_since_count !== null && ` (${loc.days_since_count} d ago)`}</p>}
      {mismatch && (
        <p className={cx("mt-2 flex gap-1.5 text-xs", dark ? "text-amber-300" : "text-amber-700")}><AlertTriangle className="size-3.5" /> Mismatch flagged: system {mismatch.system_on_hand}, bin {mismatch.physical_count}</p>
      )}
      {!inv.sufficient && inv.suppliers.length > 0 && (
        <ul className="mt-2.5 space-y-1 border-t border-current/10 pt-2 text-xs">
          {inv.suppliers.map((s) => (
            <li key={s.name} className="flex justify-between gap-2"><span className="opacity-80">{s.name}</span><span className="tabular font-medium">{inr(s.price)} · {s.lead_time_days} d</span></li>
          ))}
        </ul>
      )}
    </Panel>
  );
}

export function ProposalPanel({ p, onConfirm, onCancel, busy, dark }: { p: Proposal; onConfirm: () => void; onCancel: () => void; busy?: boolean; dark?: boolean }) {
  const title = p.kind === "reserve_part" ? "Confirm reservation" : p.kind === "purchase_request" ? "Confirm purchase request" : "Confirm restart record";
  return (
    <Panel dark={dark} tone="amber" icon={<Clock className="size-3.5" />} title={`${title} · read-back`}>
      <p className="text-[15px] leading-relaxed">{p.readback}</p>
      {p.requires_approval && p.payload.approver && (
        <p className="mt-2 text-xs opacity-80">After your “haan”, this goes to <b>{p.payload.approver.name}</b> ({p.payload.approver.role_label}) — {p.payload.escalation_reason}.</p>
      )}
      <p className="mt-2 text-xs opacity-60">Say “haan” / “nahi”, or tap:</p>
      <div className="mt-2 flex gap-2">
        <Button variant="success" onClick={onConfirm} loading={busy}><Check className="size-4" /> Haan, confirm</Button>
        <Button variant={dark ? "ghost" : "secondary"} className={dark ? "text-slate-300 hover:bg-white/10" : ""} onClick={onCancel} disabled={busy}>Nahi</Button>
      </div>
    </Panel>
  );
}

export function ApprovalPanel({ a, dark }: { a: Approval; dark?: boolean }) {
  const tone = a.status === "approved" ? "green" : a.status === "rejected" ? "red" : "amber";
  return (
    <Panel dark={dark} tone={tone} icon={a.status === "approved" ? <ShieldCheck className="size-3.5" /> : a.status === "rejected" ? <XCircle className="size-3.5" /> : <Clock className="size-3.5" />}
      title="Spend approval" right={<Badge tone={tone}>{a.status}</Badge>}>
      <p className="text-lg font-semibold tabular">{inr(a.amount)}</p>
      <p className="text-xs opacity-80">{a.escalation_reason}</p>
      <p className="mt-1.5 text-sm">
        {a.status === "pending" ? <>Waiting for <b>{a.assigned_to_name}</b></> : <>{a.status === "approved" ? "Approved" : "Rejected"} by <b>{a.decided_by_name}</b> · {dateTime(a.decided_at)}</>}
      </p>
      {a.decision_reason && <p className="mt-1 text-xs italic opacity-80">“{a.decision_reason}”</p>}
    </Panel>
  );
}

export function ExecutionPanel({ prs, reservations, dark }: { prs: PurchaseRequest[]; reservations: Reservation[]; dark?: boolean }) {
  if (!prs.length && !reservations.length) return null;
  return (
    <Panel dark={dark} tone="green" icon={<CheckCircle2 className="size-3.5" />} title="Committed actions (verified)">
      <ul className="space-y-1.5 text-sm">
        {prs.map((p) => (
          <li key={p.id} className="flex flex-wrap items-baseline justify-between gap-2">
            <span><b className="font-mono">{p.number}</b> · {p.part_number}×{p.quantity} · {p.supplier}</span>
            <span className="text-xs opacity-70">{inr(p.amount)} · {p.status}{p.erp?.simulated && " · dev ERP adapter"}</span>
          </li>
        ))}
        {reservations.map((r) => (
          <li key={r.id} className="flex justify-between gap-2"><span>Reserved <b className="font-mono">{r.part_number}</b>×{r.quantity}</span><span className="text-xs opacity-70">{r.location} · {r.status}</span></li>
        ))}
      </ul>
    </Panel>
  );
}

/** Technician fills in the completion record and confirms the restart (app path; voice path uses read-back). */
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

  return (
    <Modal open={open} onClose={onClose} title={`Restart confirmation · ${wo.number}`} wide
      footer={<><Button onClick={onClose}>Cancel</Button><Button variant={ok ? "success" : "danger"} onClick={submit} loading={busy}>{ok ? "Confirm restart & close" : "Record failed restart"}</Button></>}>
      <div className="space-y-4">
        <div className="grid grid-cols-2 gap-2">
          <button onClick={() => setOk(true)} className={cx("rounded-lg border p-3 text-left text-sm", ok ? "border-emerald-500 bg-emerald-50 ring-1 ring-emerald-500" : "border-slate-200")}>
            <CheckCircle2 className="mb-1 size-4 text-emerald-600" /><b>Machine restarted</b><br /><span className="text-xs text-slate-500">Running and first part OK</span>
          </button>
          <button onClick={() => setOk(false)} className={cx("rounded-lg border p-3 text-left text-sm", !ok ? "border-rose-500 bg-rose-50 ring-1 ring-rose-500" : "border-slate-200")}>
            <XCircle className="mb-1 size-4 text-rose-600" /><b>Still not running</b><br /><span className="text-xs text-slate-500">Work order stays open</span>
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
              <p className="mb-1 text-xs font-medium text-slate-700">Parts consumed (reserved or purchased against this work order)</p>
              {Object.keys(available).length === 0 ? <p className="text-xs text-slate-500">No parts were reserved or purchased — repair without parts.</p> : (
                <div className="space-y-1.5">
                  {Object.entries(available).map(([pn, max]) => (
                    <div key={pn} className="flex items-center justify-between gap-2 rounded-lg bg-slate-50 px-3 py-2 text-sm">
                      <span className="font-mono">{pn}</span>
                      <input type="number" min={0} max={max} value={used[pn] ?? 0} className={cx(inputCls, "w-20")}
                        onChange={(e) => setParts({ ...used, [pn]: Math.max(0, Math.min(max, Number(e.target.value))) })} />
                    </div>
                  ))}
                </div>
              )}
            </div>
          </>
        )}
        <Field label="Notes"><textarea className={inputCls} rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} /></Field>
        {err && <ErrorBox message={err} />}
        <p className="flex items-center gap-1.5 text-xs text-slate-500"><Wrench className="size-3.5" /> Closure is validated by the write gate: restart confirmed, cause, action and parts all required.</p>
      </div>
    </Modal>
  );
}
