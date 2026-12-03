import { Bot, Mic, Plus, ScrollText, ShieldAlert, Wrench } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Page } from "../components/Layout";
import { Badge, Button, Card, cx, Empty, ErrorBox, Field, inputCls, KV, Loading, Modal, PageHeader, StateBadge, Table } from "../components/ui";
import { ApprovalPanel, DiagnosisPanel, ExecutionPanel, HistoryPanel, InventoryPanel, ProposalPanel, RestartDialog, Stepper } from "../components/workflow";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { dateTime, duration, minutesSince, time } from "../lib/format";
import { useApi, useLiveEvents, useTick } from "../lib/hooks";
import type { Approval, Asset, AuditEvent, Proposal, Snapshot, ToolExecution, TranscriptEntry, WorkOrder } from "../lib/types";

const FILTERS = [{ k: "open", label: "Open" }, { k: "all", label: "All" }, { k: "CLOSED", label: "Closed" }, { k: "APPROVAL_PENDING", label: "Awaiting approval" }];

export function WorkOrders() {
  const { can } = useAuth();
  const [f, setF] = useState("open");
  const [newOpen, setNewOpen] = useState(false);
  const path = f === "open" ? "/api/work-orders?open=true" : f === "all" ? "/api/work-orders" : `/api/work-orders?state=${f}`;
  const list = useApi<WorkOrder[]>(path);
  useLiveEvents(() => void list.reload());
  useTick(30000);
  return (
    <Page>
      <PageHeader title="Work orders" subtitle="Every breakdown from first report to verified restart"
        actions={can("workorder.create") && <>
          <Link to="/voice"><Button variant="primary"><Mic className="size-4" /> Report by voice</Button></Link>
          <Button onClick={() => setNewOpen(true)}><Plus className="size-4" /> Manual</Button>
        </>} />
      <div className="mb-4 flex gap-1.5">
        {FILTERS.map((x) => (
          <button key={x.k} onClick={() => setF(x.k)} className={cx("rounded-full px-3 py-1 text-xs font-medium", f === x.k ? "bg-ink-900 text-white" : "bg-white text-slate-600 ring-1 ring-slate-200 hover:bg-slate-50")}>{x.label}</button>
        ))}
      </div>
      <Card padded={false}>
        {list.error && <div className="p-4"><ErrorBox message={list.error} onRetry={list.reload} /></div>}
        {list.loading && !list.data ? <Loading /> : (
          <Table head={["Work order", "Machine", "Line", "Symptoms", "Status", "Downtime", "Reported"]}
            empty={list.data?.length === 0 && <Empty title="No work orders" hint="Nothing matches this filter." />}>
            {(list.data ?? []).map((w) => (
              <tr key={w.id} className="hover:bg-slate-50">
                <td className="px-4 py-2.5"><Link to={`/work-orders/${w.id}`} className="font-mono font-medium text-slate-900 hover:underline">{w.number}</Link></td>
                <td className="px-4 py-2.5 font-mono">{w.asset_code}</td>
                <td className="px-4 py-2.5 text-slate-600">{w.line_name}</td>
                <td className="max-w-xs truncate px-4 py-2.5 text-slate-600">{w.symptoms}</td>
                <td className="px-4 py-2.5"><StateBadge state={w.state} label={w.state_label} /></td>
                <td className={cx("px-4 py-2.5 tabular", w.is_open && "font-medium text-rose-600")}>{duration(w.is_open ? minutesSince(w.reported_at) : w.downtime_minutes)}</td>
                <td className="px-4 py-2.5 text-slate-500">{dateTime(w.reported_at)} · {w.reported_by_name}</td>
              </tr>
            ))}
          </Table>
        )}
      </Card>
      <NewWorkOrder open={newOpen} onClose={() => setNewOpen(false)} />
    </Page>
  );
}

function NewWorkOrder({ open, onClose }: { open: boolean; onClose: () => void }) {
  const assets = useApi<Asset[]>(open ? "/api/assets" : null);
  const nav = useNavigate();
  const [asset, setAsset] = useState("");
  const [symptoms, setSymptoms] = useState("");
  const [severity, setSeverity] = useState("high");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const submit = async () => {
    setBusy(true);
    setErr(null);
    try {
      const r = await api.post<{ work_order: WorkOrder }>("/api/work-orders", { asset_id: asset, symptoms, severity }, true);
      nav(`/work-orders/${r.work_order.id}`);
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  return (
    <Modal open={open} onClose={onClose} title="Report a breakdown (manual)"
      footer={<><Button onClick={onClose}>Cancel</Button><Button variant="primary" onClick={submit} loading={busy} disabled={!asset || symptoms.length < 3}>Open work order</Button></>}>
      <div className="space-y-4">
        <Field label="Machine">
          <select className={inputCls} value={asset} onChange={(e) => setAsset(e.target.value)}>
            <option value="">Select…</option>
            {(assets.data ?? []).map((a) => <option key={a.id} value={a.id}>{a.code} — {a.name} ({a.line_name})</option>)}
          </select>
        </Field>
        <Field label="Symptoms"><textarea className={inputCls} rows={3} value={symptoms} onChange={(e) => setSymptoms(e.target.value)} placeholder="e.g. pressure drop, ram slow under load" /></Field>
        <Field label="Severity">
          <select className={inputCls} value={severity} onChange={(e) => setSeverity(e.target.value)}>
            {["low", "medium", "high", "critical"].map((s) => <option key={s}>{s}</option>)}
          </select>
        </Field>
        {err && <ErrorBox message={err} />}
      </div>
    </Modal>
  );
}

interface Detail extends Snapshot {
  audit: AuditEvent[];
  transcript: TranscriptEntry[];
  tool_executions: ToolExecution[];
  approvals: Approval[];
  proposals: Proposal[];
}

export function WorkOrderDetail() {
  const { id } = useParams();
  const { can } = useAuth();
  const d = useApi<Detail>(`/api/work-orders/${id}`);
  useLiveEvents((e) => { if (e.work_order_id === id) void d.reload(); });
  useTick(30000);
  const [tab, setTab] = useState<"audit" | "transcript" | "tools" | "states">("audit");
  const [restart, setRestart] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [cancelOpen, setCancelOpen] = useState(false);
  const [reason, setReason] = useState("");

  if (d.loading && !d.data) return <Loading />;
  if (d.error || !d.data?.work_order) return <Page><ErrorBox message={d.error ?? "Not found"} /></Page>;
  const s = d.data;
  const wo = s.work_order!;
  const act = async (fn: () => Promise<unknown>) => {
    setBusy(true);
    setErr(null);
    try {
      await fn();
      await d.reload();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  const proposal = s.proposal && s.proposal.status === "pending_confirmation" ? s.proposal : null;

  return (
    <Page wide>
      <div className="mb-5 flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-sm text-slate-500"><Link to="/work-orders" className="hover:underline">Work orders</Link> / {wo.number}</p>
          <h1 className="mt-1 text-2xl font-semibold text-slate-900"><span className="font-mono">{wo.number}</span> · {wo.asset_code} {wo.asset_name}</h1>
          <p className="mt-1 text-sm text-slate-500">{wo.line_name} · reported {dateTime(wo.reported_at)} by {wo.reported_by_name} · “{wo.reported_text || wo.symptoms}”</p>
        </div>
        <div className="flex items-center gap-3">
          <StateBadge state={wo.state} label={wo.state_label} />
          <div className="text-right">
            <p className="text-xs text-slate-500">{wo.is_open ? "Down for" : "Downtime"}</p>
            <p className={cx("text-xl font-semibold tabular", wo.is_open ? "text-rose-600" : "text-slate-900")}>{duration(wo.is_open ? minutesSince(wo.reported_at) : wo.downtime_minutes)}</p>
          </div>
        </div>
      </div>
      {wo.safety_hold && (
        <div role="alert" className="mb-5 flex gap-3 rounded-xl border border-rose-300 bg-rose-50 p-4 text-rose-900">
          <ShieldAlert className="mt-0.5 size-5 shrink-0 text-rose-600" aria-hidden />
          <div>
            <p className="font-semibold">Safety hold: {wo.safety_hold.titles.join(" · ")}</p>
            <p className="mt-1 text-sm">{wo.safety_hold.must_say_first}</p>
            <p className="mt-1 text-xs text-rose-700">Heard in the technician's report and spoken before anything else. The restart is recorded only after they confirm the lockout is removed and the area is clear.</p>
          </div>
        </div>
      )}
      <Card className="mb-5"><Stepper wo={wo} /></Card>
      {err && <div className="mb-4"><ErrorBox message={err} /></div>}

      <div className="grid gap-5 xl:grid-cols-3">
        <div className="space-y-5 xl:col-span-2">
          {wo.state === "CLOSED" && wo.summary && (
            <Card title="Completed maintenance record" subtitle={`Closed ${dateTime(wo.closed_at)}`}>
              <dl className="grid gap-x-8 sm:grid-cols-2">
                <KV k="Cause" v={`${wo.summary.cause} (${wo.completion?.cause_code})`} />
                <KV k="Action" v={wo.summary.action} />
                <KV k="Parts" v={<span className="font-mono">{wo.summary.parts}</span>} />
                <KV k="Downtime" v={duration(wo.summary.downtime_minutes)} />
                <KV k="Restart confirmed" v={`${wo.restart?.by_name} · ${time(wo.restart?.at)} (${wo.restart?.channel})`} />
                <KV k="Approvals" v={s.approvals.filter(Boolean).map((a) => `${a.status} by ${a.decided_by_name ?? "—"}`).join("; ") || "none needed"} />
              </dl>
            </Card>
          )}
          {proposal && can("workorder.execute") && (
            <ProposalPanel p={proposal} busy={busy}
              onConfirm={() => act(() => api.post(`/api/proposals/${proposal.id}/confirm`, { utterance: "Confirmed in app" }, true))}
              onCancel={() => act(() => api.post(`/api/proposals/${proposal.id}/cancel`, { reason: "Declined in app" }))} />
          )}
          {can("workorder.execute") && ["RESTART_PENDING", "RESTART_FAILED", "EXECUTED"].includes(wo.state) && (
            <Card><div className="flex items-center justify-between gap-3"><p className="text-sm text-slate-600">Repair done? Record the restart to close with a complete record.</p><Button variant="primary" onClick={() => setRestart(true)}><Wrench className="size-4" /> Record restart</Button></div></Card>
          )}
          {can("workorder.execute") && wo.state === "VERIFIED" && (
            <Card><div className="flex items-center justify-between"><p className="text-sm">Restart verified — close the work order.</p><Button variant="success" loading={busy} onClick={() => act(() => api.post(`/api/work-orders/${wo.id}/close`))}>Close</Button></div></Card>
          )}
          <div className="grid gap-5 md:grid-cols-2">
            {s.approval && <ApprovalPanel a={s.approval} />}
            {s.inventory && <InventoryPanel inv={s.inventory} mismatch={s.inventory_mismatch} />}
            {s.diagnosis && <DiagnosisPanel d={s.diagnosis} />}
            {s.history && <HistoryPanel records={s.history} />}
          </div>
          <ExecutionPanel prs={s.purchase_requests ?? []} reservations={s.reservations ?? []} />
        </div>

        <div className="space-y-5">
          <Card padded={false}>
            <div className="flex border-b border-slate-100 px-2">
              {([["audit", "Audit trail"], ["transcript", "Transcript"], ["tools", "AI tool calls"], ["states", "States"]] as const).map(([k, l]) => (
                <button key={k} onClick={() => setTab(k)} className={cx("border-b-2 px-3 py-3 text-xs font-medium", tab === k ? "border-brand-500 text-slate-900" : "border-transparent text-slate-500 hover:text-slate-800")}>{l}</button>
              ))}
            </div>
            <div className="max-h-[640px] overflow-y-auto p-4 scrollbar-thin">
              {tab === "audit" && (
                <ol className="relative space-y-4 border-l border-slate-200 pl-4">
                  {s.audit.map((e) => (
                    <li key={e.id} className="text-sm">
                      <span className="absolute -left-[5px] mt-1.5 size-2.5 rounded-full border-2 border-white bg-slate-400" />
                      <p className="text-xs text-slate-400 tabular">{time(e.at)} · #{e.seq} · {e.actor_name}</p>
                      <p className="text-slate-700">{e.summary}</p>
                    </li>
                  ))}
                </ol>
              )}
              {tab === "transcript" && (s.transcript.length === 0 ? <Empty title="No voice transcript" hint="Reported through the app." /> : (
                <div className="space-y-2.5">
                  {s.transcript.map((t) => (
                    <div key={t.id} className={cx("rounded-lg p-2.5 text-sm", t.role === "technician" ? "bg-amber-50" : "bg-slate-50")}>
                      <p className="mb-0.5 text-[11px] text-slate-400">{t.speaker} · {time(t.at)} · {t.language}</p>{t.text}
                    </div>
                  ))}
                </div>
              ))}
              {tab === "tools" && (s.tool_executions.length === 0 ? <Empty title="No AI tool calls" icon={<Bot className="size-7" />} /> : (
                <ul className="space-y-2">
                  {s.tool_executions.map((t) => (
                    <li key={t.id} className="rounded-lg border border-slate-100 p-2.5 text-xs">
                      <div className="flex justify-between"><span className="font-mono font-medium">{t.tool}</span><Badge tone={t.status === "ok" ? "green" : t.status === "error" ? "red" : "amber"}>{t.status}</Badge></div>
                      <p className="mt-1 text-slate-600">{t.message}</p>
                      <p className="mt-1 font-mono text-[10px] text-slate-400">{JSON.stringify(t.args)} · {t.duration_ms} ms</p>
                    </li>
                  ))}
                </ul>
              ))}
              {tab === "states" && (
                <ol className="space-y-2 text-sm">
                  {wo.state_history.map((h, i) => (
                    <li key={i}><span className="text-xs text-slate-400 tabular">{time(h.at)}</span> <b>{h.to}</b> <span className="text-slate-500">— {h.reason} ({h.by})</span></li>
                  ))}
                </ol>
              )}
            </div>
          </Card>
          <Link to={`/audit?work_order_id=${wo.id}`} className="flex items-center gap-2 text-xs text-slate-500 hover:text-slate-800"><ScrollText className="size-3.5" /> Full audit with hash chain</Link>
          {can("workorder.cancel") && wo.is_open && <Button variant="ghost" className="text-rose-600" onClick={() => setCancelOpen(true)}>Cancel work order</Button>}
        </div>
      </div>
      <RestartDialog wo={wo} open={restart} onClose={() => setRestart(false)} onDone={() => void d.reload()} />
      <Modal open={cancelOpen} onClose={() => setCancelOpen(false)} title="Cancel work order"
        footer={<><Button onClick={() => setCancelOpen(false)}>Back</Button><Button variant="danger" loading={busy} disabled={reason.length < 3} onClick={() => act(async () => { await api.post(`/api/work-orders/${wo.id}/cancel`, { reason }); setCancelOpen(false); })}>Cancel work order</Button></>}>
        <Field label="Reason (recorded in the audit trail)"><input className={inputCls} value={reason} onChange={(e) => setReason(e.target.value)} /></Field>
      </Modal>
    </Page>
  );
}
