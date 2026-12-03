import { BadgeCheck, Bot, Check, CheckCircle2, Clock, History, MessageSquareText, Mic, Package, ShieldAlert, Timer, X, XCircle } from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Page } from "../components/Layout";
import { useToast } from "../components/toast";
import { AuditGlyph } from "../components/wo";
import {
  Avatar, Badge, Button, Card, cx, Empty, ErrorBox, Field, KV, Modal, PageHeader, PageSkeleton, Segmented, StateBadge, textareaCls,
} from "../components/ui";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { ago, date, dateTime, duration, inr, minutesSince, time } from "../lib/format";
import { useApi, useLiveEvents, useTick } from "../lib/hooks";
import type { Approval, AuditEvent, TranscriptEntry, WorkOrder } from "../lib/types";

type StatusFilter = "pending" | "approved" | "rejected" | "";

function StatusBadge({ s }: { s: Approval["status"] }) {
  return s === "pending" ? <Badge tone="amber" dot pulse>Pending</Badge> : s === "approved" ? <Badge tone="green" dot>Approved</Badge> : <Badge tone="red" dot>Rejected</Badge>;
}

export function Approvals() {
  const [status, setStatus] = useState<StatusFilter>("pending");
  const list = useApi<Approval[]>(`/api/approvals${status ? `?status=${status}` : ""}`);
  useLiveEvents((e) => { if (e.type.startsWith("approval")) void list.reload(); });
  useTick(30000);
  const rows = list.data ?? [];
  const mine = rows.filter((a) => a.status === "pending" && a.can_decide);
  const others = rows.filter((a) => !(a.status === "pending" && a.can_decide));

  return (
    <Page>
      <PageHeader title="Approvals" subtitle="Spend above the requester's limit is routed here by the configured limits. Nothing is ordered until someone with the authority decides."
        actions={<Segmented label="Status" value={status} onChange={setStatus} options={[
          { value: "pending", label: "Pending" }, { value: "approved", label: "Approved" }, { value: "rejected", label: "Rejected" }, { value: "", label: "All" },
        ]} />} />
      {list.error && <div className="mb-4"><ErrorBox message={list.error} onRetry={list.reload} /></div>}
      {list.loading && !list.data ? <PageSkeleton stats={0} rows={6} /> : rows.length === 0 ? (
        <Card><Empty icon={<BadgeCheck />} title={status === "pending" ? "No approvals waiting" : "Nothing here"} hint="New requests appear here the moment a technician confirms a purchase above their limit." /></Card>
      ) : (
        <div className="space-y-8">
          {mine.length > 0 && (
            <section>
              <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-900">Needs your decision <Badge tone="amber">{mine.length}</Badge></h2>
              <div className="grid gap-3 lg:grid-cols-2">{mine.map((a) => <ApprovalCard key={a.id} a={a} />)}</div>
            </section>
          )}
          {others.length > 0 && (
            <section>
              {mine.length > 0 && <h2 className="mb-3 text-sm font-semibold text-slate-900">{status === "pending" ? "Assigned to others" : "Other requests"}</h2>}
              <div className="grid gap-3 lg:grid-cols-2">{others.map((a) => <ApprovalCard key={a.id} a={a} />)}</div>
            </section>
          )}
        </div>
      )}
    </Page>
  );
}

function ApprovalCard({ a }: { a: Approval }) {
  const c = a.context;
  const yours = a.status === "pending" && a.can_decide;
  return (
    <Link to={`/approvals/${a.id}`}
      className={cx("group block rounded-xl border bg-white p-4 shadow-card transition hover:shadow-raised sm:p-5",
        yours ? "border-warn-300 hover:border-warn-400" : "border-slate-200/80 hover:border-slate-300")}>
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="text-xs text-slate-500">{c.line_name} · <span className="font-mono">{c.work_order_number}</span></p>
          <p className="mt-1 text-[15px] font-semibold text-slate-900">{c.part_name || c.part_number} <span className="font-normal text-slate-500">× {c.quantity}</span></p>
          <p className="truncate text-[13px] text-slate-600">for <span className="font-mono">{c.asset_code}</span> {c.asset_name}</p>
        </div>
        <div className="shrink-0 text-right">
          <p className="text-xl font-semibold tracking-tight text-slate-900">{inr(a.amount)}</p>
          <div className="mt-1"><StatusBadge s={a.status} /></div>
        </div>
      </div>
      <p className="mt-3 line-clamp-2 text-[13px] leading-5 text-slate-600">{a.escalation_reason}</p>
      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 text-xs text-slate-500">
        <span className="flex items-center gap-2"><Avatar name={a.requested_by_name} size="xs" /> {a.requested_by_name} · {ago(a.created_at)}</span>
        {a.status === "pending"
          ? (yours ? <span className="font-semibold text-warn-700">Your decision →</span> : <span>Assigned to {a.assigned_to_name}</span>)
          : <span>{a.status === "approved" ? "Approved" : "Rejected"} by {a.decided_by_name} · {ago(a.decided_at)}</span>}
      </div>
    </Link>
  );
}

// =================================================================== detail
interface ApprovalDetailData {
  approval: Approval;
  work_order: WorkOrder;
  decisions: { id: string; decision: string; actor_name: string; actor_role: string; actor_limit: number; reason: string; at: string }[];
  audit: AuditEvent[];
  transcript: TranscriptEntry[];
  viewer: { limit: number; can_decide: boolean };
}

/** Each limit in the chain, and whether this amount is inside it. */
function LimitLadder({ amount, rows }: { amount: number; rows: { who: string; limit: number | null; you?: boolean }[] }) {
  return (
    <ul className="space-y-2" aria-label="Approval limits">
      {rows.filter((r) => r.limit != null).map((r) => {
        const within = amount <= (r.limit as number);
        return (
          <li key={r.who} className={cx("flex items-center gap-3 rounded-lg px-3 py-2.5 ring-1 ring-inset", r.you ? (within ? "bg-ok-50 ring-ok-200" : "bg-slate-50 ring-slate-200") : "bg-white ring-slate-200/80")}>
            <span className={cx("flex size-6 shrink-0 items-center justify-center rounded-full", within ? "bg-ok-600 text-white" : "bg-slate-200 text-slate-600")}>
              {within ? <Check className="size-3.5" strokeWidth={3} /> : <X className="size-3.5" strokeWidth={3} />}
            </span>
            <span className="min-w-0 flex-1 text-[13px]">
              <span className="font-medium text-slate-900">{r.who}</span>
              <span className="text-slate-500"> · limit {inr(r.limit)}</span>
            </span>
            <span className={cx("shrink-0 text-xs font-medium", within ? "text-ok-700" : "text-slate-500")}>{within ? (r.you ? "You can approve" : "Within limit") : "Exceeds limit"}</span>
          </li>
        );
      })}
    </ul>
  );
}

export function ApprovalDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const toast = useToast();
  const d = useApi<ApprovalDetailData>(`/api/approvals/${id}`);
  useLiveEvents((e) => { if (e.approval_id === id || e.work_order_id === d.data?.work_order.id) void d.reload(); });
  useTick(30000);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [rejectOpen, setRejectOpen] = useState(false);
  const [approveOpen, setApproveOpen] = useState(false);
  const [reason, setReason] = useState("");
  const [note, setNote] = useState("");

  if (d.loading && !d.data) return <PageSkeleton stats={0} rows={10} />;
  if (d.error || !d.data) return <Page><ErrorBox message={d.error ?? "Approval not found"} onRetry={d.reload} /></Page>;
  const { approval: a, work_order: wo, viewer } = d.data;
  const c = a.context;

  const decide = async (decision: "approve" | "reject") => {
    setBusy(true);
    setErr(null);
    try {
      const r = await api.post<{ purchase_request?: { number: string } }>(`/api/approvals/${a.id}/decision`, { decision, reason: decision === "reject" ? reason : note }, true);
      setRejectOpen(false);
      setApproveOpen(false);
      toast.push(decision === "approve"
        ? `Approved. ${r.purchase_request?.number ?? "The purchase request"} is raised and the technician is notified.`
        : "Rejected. The technician has been told and the work order stays open.", decision === "approve" ? "green" : "blue");
      await d.reload();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
      setRejectOpen(false);
      setApproveOpen(false);
    } finally {
      setBusy(false);
    }
  };

  const authorise = (
    <>Raise a purchase request for <b>{c.quantity} × {c.part_name || c.part_number}</b> (<span className="font-mono">{c.part_number}</span>) from <b>{c.supplier}</b> at {inr(c.unit_price)} each, <b>{inr(a.amount)}</b> in total, to get <b className="font-mono">{c.asset_code}</b> on {c.line_name} running again.</>
  );
  const downFor = duration(wo.is_open ? minutesSince(wo.reported_at) : wo.downtime_minutes);

  return (
    <Page>
      <PageHeader crumbs={[{ label: "Approvals", to: "/approvals" }, { label: c.work_order_number }]}
        title={<>{c.part_name || c.part_number} for <span className="font-mono">{c.asset_code}</span></>}
        subtitle={<>{c.line_name} · requested by {a.requested_by_name} {ago(a.created_at)} · assigned to {a.assigned_to_name}</>} />

      <div className="grid gap-6 lg:grid-cols-5">
        <div className="min-w-0 space-y-5 lg:col-span-3">
          <section className={cx("overflow-hidden rounded-2xl border bg-white shadow-card", a.status === "pending" ? "border-warn-300" : a.status === "approved" ? "border-ok-200" : "border-bad-200")}>
            <div className={cx("flex flex-wrap items-center justify-between gap-3 px-5 py-3.5 sm:px-6",
              a.status === "pending" ? "bg-warn-50" : a.status === "approved" ? "bg-ok-50" : "bg-bad-50")}>
              <p className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                {a.status === "pending" ? <Clock className="size-4 text-warn-600" /> : a.status === "approved" ? <CheckCircle2 className="size-4 text-ok-600" /> : <XCircle className="size-4 text-bad-600" />}
                {a.status === "pending" ? `Waiting ${ago(a.created_at).replace(" ago", "")}` : `${a.status === "approved" ? "Approved" : "Rejected"} by ${a.decided_by_name} · ${dateTime(a.decided_at)}`}
              </p>
              <StateBadge state={wo.state} label={wo.state_label} />
            </div>

            <div className="p-5 sm:p-6">
              <div className="flex flex-wrap items-end justify-between gap-4">
                <div>
                  <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Amount</p>
                  <p className="text-4xl font-semibold tracking-tight text-slate-900">{inr(a.amount)}</p>
                  <p className="mt-1 text-[13px] text-slate-500">{c.quantity} × {inr(c.unit_price)} · {c.supplier}{c.lead_time_days != null && ` · ${c.lead_time_days} day lead time`}</p>
                </div>
                <div className="rounded-xl bg-bad-50 px-4 py-2.5 text-right ring-1 ring-inset ring-bad-200">
                  <p className="flex items-center justify-end gap-1.5 text-xs text-bad-700"><Timer className="size-3.5" /> {wo.is_open ? "Line down for" : "Downtime"}</p>
                  <p className="text-lg font-semibold text-bad-700">{downFor}</p>
                </div>
              </div>

              <div className="mt-5 rounded-xl bg-slate-50 p-4 ring-1 ring-inset ring-slate-200/80">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">What you are authorising</p>
                <p className="mt-1.5 text-sm leading-6 text-slate-700">{authorise}</p>
                <p className="mt-2 flex items-start gap-1.5 text-[13px] text-warn-800"><ShieldAlert className="mt-0.5 size-4 shrink-0" /> {a.escalation_reason}</p>
              </div>

              <div className="mt-5">
                <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">Who can approve this amount</p>
                <LimitLadder amount={a.amount} rows={[
                  { who: `${a.requested_by_name} (requester)`, limit: a.requester_limit },
                  ...(user?.role === "supervisor" ? [] : [{ who: "Supervisor", limit: a.supervisor_limit }]),
                  { who: `You, ${user?.role_label ?? ""}`.replace(/, $/, ""), limit: viewer.limit, you: true },
                ]} />
              </div>

              {err && <div className="mt-5"><ErrorBox message={err} /></div>}
              {a.status === "pending" && (
                viewer.can_decide ? (
                  <div className="mt-6 grid grid-cols-2 gap-3">
                    <Button size="lg" variant="success" disabled={busy} onClick={() => { setNote(""); setApproveOpen(true); }}><Check className="size-5" /> Approve</Button>
                    <Button size="lg" variant="secondary" className="text-bad-700 ring-bad-200 hover:bg-bad-50" disabled={busy} onClick={() => setRejectOpen(true)}><X className="size-5" /> Reject</Button>
                  </div>
                ) : (
                  <p className="mt-6 rounded-xl bg-slate-100 p-4 text-sm leading-6 text-slate-600">
                    {a.requested_by_name === user?.name ? "You raised this request, so someone else has to decide it." : <>{inr(a.amount)} is above your approval limit of {inr(viewer.limit)}.</>} It is assigned to <b className="text-slate-900">{a.assigned_to_name}</b>.
                  </p>
                )
              )}
              {a.decision_reason && <p className="mt-4 rounded-lg bg-slate-50 p-3 text-sm text-slate-700"><span className="text-slate-500">Reason given: </span>“{a.decision_reason}”</p>}
            </div>
          </section>

          <Card title="The evidence" subtitle="Everything the technician and the agent knew when this was requested">
            <dl className="divide-y divide-slate-100">
              <KV k="Machine" v={`${c.asset_code} ${c.asset_name}, ${c.line_name}`} />
              <KV k="Work order" v={<Link to={`/work-orders/${wo.id}`} className="font-mono text-brand-700 hover:underline">{c.work_order_number}</Link>} />
              <KV k="Symptoms" v={c.symptoms} />
              <KV k="Stock" v={c.inventory ? `${c.inventory.available} available · last counted ${date(c.inventory.locations[0]?.last_counted_at)}` : "Not checked"} />
              {c.inventory_mismatch && <KV k="Stock mismatch" v={<span className="text-warn-700">System {c.inventory_mismatch.system_on_hand}, bin {c.inventory_mismatch.physical_count}</span>} />}
            </dl>
            {c.heard && (
              <p className="mt-4 flex gap-2.5 rounded-lg bg-slate-50 p-3 text-sm leading-6 text-slate-700">
                <Mic className="mt-1 size-4 shrink-0 text-slate-400" aria-hidden /><span><span className="text-slate-500">Heard: </span>“{c.heard}”</span>
              </p>
            )}
            {c.readback && (
              <p className="mt-2 flex gap-2.5 rounded-lg bg-slate-50 p-3 text-sm leading-6 text-slate-700">
                <Check className="mt-1 size-4 shrink-0 text-ok-600" aria-hidden /><span><span className="text-slate-500">Read back and confirmed by the technician: </span>“{c.readback}”</span>
              </p>
            )}
            {c.ai_recommendation && (
              <div className="mt-3 rounded-lg border border-ai-200 bg-ai-50/60 p-3.5 text-sm">
                <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-ai-700"><Bot className="size-3.5" /> Agent recommendation · validated against records</p>
                <p className="mt-1 text-slate-800"><b>{c.ai_recommendation.cause}</b> · {c.ai_recommendation.recommended_action}</p>
                {c.ai_recommendation.confidence != null && <p className="mt-0.5 text-xs text-slate-500">Confidence {Math.round(c.ai_recommendation.confidence * 100)}%</p>}
              </div>
            )}
          </Card>
        </div>

        <div className="min-w-0 space-y-5 lg:col-span-2">
          <Card title="Previous repairs on this machine" icon={<History className="size-4" />}>
            {c.history.length === 0 ? <Empty compact title="No earlier repairs" /> : (
              <ol className="relative space-y-4 border-l border-slate-200 pl-4">
                {c.history.map((h, i) => (
                  <li key={i} className="relative text-sm">
                    <span className="absolute -left-[21px] top-1.5 size-2.5 rounded-full border-2 border-white bg-slate-400" aria-hidden />
                    <p className="font-medium text-slate-900">{h.cause}</p>
                    <p className="text-xs text-slate-500">{date(h.date)} · {h.action}</p>
                    {h.parts.length > 0 && <p className="mt-1 flex flex-wrap gap-1">{h.parts.map((p) => <Badge key={p.part_number}><Package className="size-3" /><span className="font-mono">{p.part_number}</span></Badge>)}</p>}
                  </li>
                ))}
              </ol>
            )}
          </Card>
          <Card title="Conversation" icon={<MessageSquareText className="size-4" />}>
            {d.data.transcript.length === 0 ? <Empty compact title="No voice transcript" hint="Requested through the app." /> : (
              <div className="max-h-80 space-y-2.5 overflow-y-auto pr-1 scrollbar-thin">
                {d.data.transcript.map((t) => (
                  <div key={t.id} className={cx("flex", t.role === "technician" ? "justify-end" : "justify-start")}>
                    <p className={cx("max-w-[90%] rounded-2xl px-3 py-2 text-[13px] leading-5", t.role === "technician" ? "rounded-tr-md bg-brand-600 text-white" : "rounded-tl-md bg-slate-100 text-slate-800")}>
                      <span className={cx("block text-[11px]", t.role === "technician" ? "text-brand-100" : "text-slate-500")}>{t.speaker} · {time(t.at)}</span>{t.text}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </Card>
          <Card title="Decision history" padded={false}>
            {d.data.decisions.length === 0 ? <p className="px-6 py-5 text-sm text-slate-500">No decision yet.</p> : (
              <ul className="divide-y divide-slate-100">
                {d.data.decisions.map((x) => (
                  <li key={x.id} className="flex gap-3 px-4 py-3 sm:px-6">
                    <Avatar name={x.actor_name} size="sm" />
                    <div className="min-w-0 text-sm">
                      <p><b className="font-medium text-slate-900">{x.actor_name}</b> <Badge tone={x.decision === "approved" ? "green" : "red"}>{x.decision}</Badge></p>
                      <p className="text-xs text-slate-500">Limit {inr(x.actor_limit)} · {dateTime(x.at)}</p>
                      {x.reason && <p className="mt-1 text-[13px] text-slate-700">“{x.reason}”</p>}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </Card>
          {d.data.audit.length > 0 && (
            <Card title="Audit trail for this work order" padded={false}>
              <ol className="max-h-80 divide-y divide-slate-100 overflow-y-auto scrollbar-thin">
                {d.data.audit.slice(-10).reverse().map((e) => (
                  <li key={e.id} className="flex gap-3 px-4 py-2.5 sm:px-6">
                    <AuditGlyph action={e.action} className="size-7 [&>svg]:size-3.5" />
                    <div className="min-w-0"><p className="text-[13px] leading-5 text-slate-800">{e.summary}</p><p className="text-xs text-slate-500">{time(e.at)} · {e.actor_name}</p></div>
                  </li>
                ))}
              </ol>
            </Card>
          )}
        </div>
      </div>

      <Modal open={approveOpen} onClose={() => setApproveOpen(false)} title={`Approve ${inr(a.amount)}?`} icon={<Check className="size-4 text-ok-600" />}
        description="The write gate checks your limit again before anything is committed."
        footer={<><Button onClick={() => setApproveOpen(false)}>Back</Button><Button variant="success" loading={busy} onClick={() => decide("approve")}><Check className="size-4" /> Approve and raise request</Button></>}>
        <p className="rounded-lg bg-slate-50 p-3.5 text-sm leading-6 text-slate-700 ring-1 ring-inset ring-slate-200/80">{authorise}</p>
        <ul className="mt-4 space-y-1.5 text-[13px] text-slate-600">
          <li className="flex gap-2"><Check className="mt-0.5 size-4 shrink-0 text-ok-600" /> A purchase request is created and submitted through the purchasing integration set in Settings.</li>
          <li className="flex gap-2"><Check className="mt-0.5 size-4 shrink-0 text-ok-600" /> {a.requested_by_name} is notified and the work order moves on.</li>
          <li className="flex gap-2"><Check className="mt-0.5 size-4 shrink-0 text-ok-600" /> Your decision and limit are written to the audit trail.</li>
        </ul>
        <div className="mt-4"><Field label="Note (optional)"><textarea className={textareaCls} value={note} onChange={(e) => setNote(e.target.value)} placeholder="e.g. OK, expedite delivery" /></Field></div>
      </Modal>
      <Modal open={rejectOpen} onClose={() => setRejectOpen(false)} title="Reject this request?" icon={<X className="size-4 text-bad-600" />}
        description="Nothing is ordered. The work order stays open and the technician hears your reason."
        footer={<><Button onClick={() => setRejectOpen(false)}>Back</Button><Button variant="danger" loading={busy} disabled={reason.trim().length < 3} onClick={() => decide("reject")}>Reject request</Button></>}>
        <Field label="Reason" hint="Required. Tell the technician what to do instead.">
          <textarea className={textareaCls} rows={3} value={reason} onChange={(e) => setReason(e.target.value)} placeholder="e.g. Use the OEM kit, a 10-day lead time is acceptable" />
        </Field>
      </Modal>
    </Page>
  );
}
