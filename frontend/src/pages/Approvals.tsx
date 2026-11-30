import { Check, Clock, History, Mic, ShieldAlert, X } from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Page } from "../components/Layout";
import { Badge, Button, Card, cx, Empty, ErrorBox, Field, inputCls, KV, Loading, Modal, PageHeader, StateBadge, Table, Toast } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { ago, date, dateTime, duration, inr, minutesSince, time } from "../lib/format";
import { useApi, useLiveEvents, useTick } from "../lib/hooks";
import type { Approval, AuditEvent, TranscriptEntry, WorkOrder } from "../lib/types";

export function Approvals() {
  const [status, setStatus] = useState("pending");
  const list = useApi<Approval[]>(`/api/approvals${status ? `?status=${status}` : ""}`);
  useLiveEvents((e) => { if (e.type.startsWith("approval")) void list.reload(); });
  return (
    <Page>
      <PageHeader title="Approvals" subtitle="Spend above the requester's limit, routed by configured limits" />
      <div className="mb-4 flex gap-1.5">
        {[["pending", "Pending"], ["approved", "Approved"], ["rejected", "Rejected"], ["", "All"]].map(([k, l]) => (
          <button key={k} onClick={() => setStatus(k)} className={cx("rounded-full px-3 py-1 text-xs font-medium", status === k ? "bg-ink-900 text-white" : "bg-white text-slate-600 ring-1 ring-slate-200")}>{l}</button>
        ))}
      </div>
      <Card padded={false}>
        {list.error && <div className="p-4"><ErrorBox message={list.error} /></div>}
        {list.loading && !list.data ? <Loading /> : (
          <Table head={["Request", "Asset", "Amount", "Reason", "Assigned to", "Status", ""]}
            empty={list.data?.length === 0 && <Empty title="Nothing here" hint="New approval requests appear instantly." />}>
            {(list.data ?? []).map((a) => (
              <tr key={a.id} className="hover:bg-slate-50">
                <td className="px-4 py-3"><p className="font-medium"><span className="font-mono">{a.context.part_number}</span> ×{a.context.quantity}</p><p className="text-xs text-slate-500">{a.context.work_order_number} · {ago(a.created_at)}</p></td>
                <td className="px-4 py-3"><span className="font-mono">{a.context.asset_code}</span> <span className="text-slate-500">{a.context.line_name}</span></td>
                <td className="px-4 py-3 font-semibold tabular">{inr(a.amount)}</td>
                <td className="max-w-xs px-4 py-3 text-xs text-slate-600">{a.escalation_reason}</td>
                <td className="px-4 py-3 text-slate-600">{a.assigned_to_name}</td>
                <td className="px-4 py-3"><Badge tone={a.status === "approved" ? "green" : a.status === "rejected" ? "red" : "amber"}>{a.status}</Badge></td>
                <td className="px-4 py-3 text-right"><Link to={`/approvals/${a.id}`}><Button size="sm" variant={a.can_decide ? "primary" : "secondary"}>{a.can_decide ? "Review" : "View"}</Button></Link></td>
              </tr>
            ))}
          </Table>
        )}
      </Card>
    </Page>
  );
}

interface ApprovalDetailData {
  approval: Approval;
  work_order: WorkOrder;
  decisions: { id: string; decision: string; actor_name: string; actor_role: string; actor_limit: number; reason: string; at: string }[];
  audit: AuditEvent[];
  transcript: TranscriptEntry[];
  viewer: { limit: number; can_decide: boolean };
}

export function ApprovalDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const d = useApi<ApprovalDetailData>(`/api/approvals/${id}`);
  useLiveEvents((e) => { if (e.approval_id === id || e.work_order_id === d.data?.work_order.id) void d.reload(); });
  useTick(30000);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [rejectOpen, setRejectOpen] = useState(false);
  const [reason, setReason] = useState("");
  const [toast, setToast] = useState<string | null>(null);

  if (d.loading && !d.data) return <Loading />;
  if (d.error || !d.data) return <Page><ErrorBox message={d.error ?? "Not found"} /></Page>;
  const { approval: a, work_order: wo, viewer } = d.data;
  const c = a.context;

  const decide = async (decision: "approve" | "reject") => {
    setBusy(true);
    setErr(null);
    try {
      const r = await api.post<{ purchase_request?: { number: string } }>(`/api/approvals/${a.id}/decision`, { decision, reason }, true);
      setRejectOpen(false);
      setToast(decision === "approve" ? `Approved — ${r.purchase_request?.number ?? "purchase request"} raised and the technician notified.` : "Rejected — the technician has been told; the work order stays open.");
      await d.reload();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Page>
      <p className="mb-2 text-sm text-slate-500"><Link to="/approvals" className="hover:underline">Approvals</Link> / {c.work_order_number}</p>
      <div className="grid gap-6 lg:grid-cols-5">
        <div className="lg:col-span-3">
          <div className={cx("overflow-hidden rounded-2xl border bg-white shadow-sm", a.status === "pending" ? "border-amber-300" : "border-slate-200")}>
            <div className={cx("flex items-center justify-between px-6 py-4", a.status === "pending" ? "bg-amber-50" : a.status === "approved" ? "bg-emerald-50" : "bg-rose-50")}>
              <div className="flex items-center gap-2 text-sm font-semibold">
                {a.status === "pending" ? <Clock className="size-4 text-amber-600" /> : a.status === "approved" ? <Check className="size-4 text-emerald-600" /> : <X className="size-4 text-rose-600" />}
                {a.status === "pending" ? "Approval needed" : `${a.status === "approved" ? "Approved" : "Rejected"} by ${a.decided_by_name} · ${dateTime(a.decided_at)}`}
              </div>
              <StateBadge state={wo.state} label={wo.state_label} />
            </div>
            <div className="px-6 py-5">
              <p className="text-xs uppercase tracking-wide text-slate-500">Amount</p>
              <p className="text-4xl font-semibold tracking-tight tabular text-slate-900">{inr(a.amount)}</p>
              <p className="mt-1 flex items-center gap-1.5 text-sm text-amber-700"><ShieldAlert className="size-4" />{a.escalation_reason}</p>
              <dl className="mt-5 divide-y divide-slate-100 border-y border-slate-100">
                <KV k="Asset" v={`${c.asset_code} ${c.asset_name}, ${c.line_name}`} />
                <KV k="Work order" v={<Link to={`/work-orders/${wo.id}`} className="font-mono hover:underline">{c.work_order_number}</Link>} />
                <KV k="Request" v={<>{c.part_name} <span className="font-mono">{c.part_number}</span> ×{c.quantity}</>} />
                <KV k="Supplier" v={`${c.supplier} · ${inr(c.unit_price)} each · ${c.lead_time_days ?? "?"} day lead time`} />
                <KV k="Limits" v={`Requester ${inr(a.requester_limit)} · supervisor ${inr(a.supervisor_limit)} · you ${inr(viewer.limit)}`} />
                <KV k="Down so far" v={<span className="text-rose-600">{duration(wo.is_open ? minutesSince(wo.reported_at) : wo.downtime_minutes)}</span>} />
                <KV k="Stock" v={c.inventory ? `${c.inventory.available} available · last counted ${date(c.inventory.locations[0]?.last_counted_at)}` : "—"} />
                {c.inventory_mismatch && <KV k="Stock mismatch" v={`system ${c.inventory_mismatch.system_on_hand}, bin ${c.inventory_mismatch.physical_count}`} />}
              </dl>
              {c.heard && <p className="mt-4 flex gap-2 rounded-lg bg-slate-50 p-3 text-sm text-slate-700"><Mic className="mt-0.5 size-4 shrink-0 text-slate-400" />Heard: “{c.heard}”</p>}
              {c.ai_recommendation && (
                <div className="mt-3 rounded-lg border border-violet-100 bg-violet-50/50 p-3 text-sm">
                  <p className="text-xs font-semibold uppercase tracking-wide text-violet-700">AI recommendation (validated against records)</p>
                  <p className="mt-1"><b>{c.ai_recommendation.cause}</b> — {c.ai_recommendation.recommended_action}</p>
                </div>
              )}
              {err && <div className="mt-4"><ErrorBox message={err} /></div>}
              {a.status === "pending" && (
                viewer.can_decide ? (
                  <div className="mt-6 grid grid-cols-2 gap-3">
                    <Button size="lg" variant="success" loading={busy} onClick={() => decide("approve")}><Check className="size-5" /> Approve</Button>
                    <Button size="lg" variant="danger" disabled={busy} onClick={() => setRejectOpen(true)}><X className="size-5" /> Reject</Button>
                  </div>
                ) : (
                  <p className="mt-6 rounded-lg bg-slate-100 p-3 text-sm text-slate-600">
                    {inr(a.amount)} is above your approval limit ({inr(user?.approval_limit ?? 0)}). Assigned to <b>{a.assigned_to_name}</b>.
                  </p>
                )
              )}
              {a.decision_reason && <p className="mt-4 text-sm italic text-slate-600">Reason: “{a.decision_reason}”</p>}
            </div>
          </div>
        </div>
        <div className="space-y-5 lg:col-span-2">
          <Card title="Previous repairs on this machine">
            {c.history.length === 0 ? <Empty title="No history" icon={<History className="size-7" />} /> : (
              <ul className="space-y-3">
                {c.history.map((h, i) => (
                  <li key={i} className="text-sm"><p className="font-medium">{h.cause} <span className="text-xs font-normal text-slate-400">· {date(h.date)}</span></p><p className="text-xs text-slate-500">{h.action} {h.parts.length > 0 && `· ${h.parts.map((p) => p.part_number).join(", ")}`}</p></li>
                ))}
              </ul>
            )}
          </Card>
          <Card title="Conversation">
            {d.data.transcript.length === 0 ? <Empty title="No voice transcript" /> : (
              <div className="max-h-80 space-y-2 overflow-y-auto scrollbar-thin">
                {d.data.transcript.map((t) => (
                  <p key={t.id} className={cx("rounded-lg p-2 text-sm", t.role === "technician" ? "bg-amber-50" : "bg-slate-50")}><span className="text-[11px] text-slate-400">{t.speaker} · {time(t.at)}</span><br />{t.text}</p>
                ))}
              </div>
            )}
          </Card>
          <Card title="Decision history">
            {d.data.decisions.length === 0 ? <p className="text-sm text-slate-500">No decision yet.</p> : d.data.decisions.map((x) => (
              <p key={x.id} className="text-sm"><Badge tone={x.decision === "approved" ? "green" : "red"}>{x.decision}</Badge> {x.actor_name} (limit {inr(x.actor_limit)}) · {dateTime(x.at)}{x.reason && ` — ${x.reason}`}</p>
            ))}
          </Card>
        </div>
      </div>
      <Modal open={rejectOpen} onClose={() => setRejectOpen(false)} title="Reject request"
        footer={<><Button onClick={() => setRejectOpen(false)}>Back</Button><Button variant="danger" loading={busy} disabled={reason.trim().length < 3} onClick={() => decide("reject")}>Reject</Button></>}>
        <Field label="Reason (the technician hears this; the work order stays open)">
          <textarea className={inputCls} rows={3} value={reason} onChange={(e) => setReason(e.target.value)} placeholder="e.g. Use the OEM kit, 10-day lead time is acceptable" />
        </Field>
      </Modal>
      {toast && <Toast message={toast} onClose={() => setToast(null)} />}
    </Page>
  );
}
