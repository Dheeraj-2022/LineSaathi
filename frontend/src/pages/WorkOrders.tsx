import { ArrowDownWideNarrow, Bot, CheckCircle2, ClipboardList, Hash, Languages, MessageSquareText, Mic, Plus, ScrollText, ShieldAlert, Timer, Wrench, XCircle } from "lucide-react";
import { useMemo, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { Page } from "../components/Layout";
import { useToast } from "../components/toast";
import { AuditGlyph, DownFor, SeverityBadge, WOCard, WOProgress } from "../components/wo";
import {
  Badge, Button, Card, cx, Empty, ErrorBox, Field, inputCls, KV, Modal, PageHeader, PageSkeleton, SearchInput, Segmented, StateBadge, Table, Tabs, textareaCls,
} from "../components/ui";
import { ApprovalPanel, DiagnosisPanel, ExecutionPanel, HistoryPanel, InventoryPanel, ProposalPanel, RestartDialog, Stepper } from "../components/workflow";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { dateTime, duration, minutesSince, time } from "../lib/format";
import { useApi, useLiveEvents, useTick } from "../lib/hooks";
import { languageTag } from "../lib/language";
import type { Approval, Asset, AuditEvent, Proposal, Snapshot, ToolExecution, TranscriptEntry, WorkOrder } from "../lib/types";
import { severityRank, toolInfo } from "../lib/workflow";

type Filter = "open" | "waiting" | "closed" | "all";
type Sort = "newest" | "longest" | "severity";

const WAITING = ["APPROVAL_PENDING", "ACTION_AWAITING_CONFIRMATION"];

export function WorkOrders() {
  const { can } = useAuth();
  const [params, setParams] = useSearchParams();
  const f = (params.get("f") as Filter) || "open";
  const setF = (v: Filter) => setParams((p) => { p.set("f", v); return p; }, { replace: true });
  const [q, setQ] = useState("");
  const [line, setLine] = useState("");
  const [sev, setSev] = useState("");
  const [sort, setSort] = useState<Sort>("newest");
  const [newOpen, setNewOpen] = useState(false);
  const list = useApi<WorkOrder[]>("/api/work-orders");
  useLiveEvents(() => void list.reload());
  useTick(30000);

  const all = list.data ?? [];
  const counts = {
    open: all.filter((w) => w.is_open).length,
    waiting: all.filter((w) => WAITING.includes(w.state)).length,
    closed: all.filter((w) => w.state === "CLOSED").length,
    all: all.length,
  };
  const lines = useMemo(() => [...new Set(all.map((w) => w.line_name))].sort((a, b) => a.localeCompare(b, undefined, { numeric: true })), [all]);
  const rows = useMemo(() => {
    const needle = q.trim().toLowerCase();
    const r = all.filter((w) =>
      (f === "all" || (f === "open" && w.is_open) || (f === "closed" && w.state === "CLOSED") || (f === "waiting" && WAITING.includes(w.state)))
      && (!line || w.line_name === line)
      && (!sev || w.severity === sev)
      && (!needle || [w.number, w.asset_code, w.asset_name, w.line_name, w.symptoms, w.reported_by_name, w.state_label].join(" ").toLowerCase().includes(needle)));
    const down = (w: WorkOrder) => (w.is_open ? minutesSince(w.reported_at) : w.downtime_minutes ?? 0);
    return r.sort((a, b) =>
      sort === "longest" ? down(b) - down(a)
        : sort === "severity" ? severityRank(b.severity) - severityRank(a.severity) || b.reported_at.localeCompare(a.reported_at)
        : b.reported_at.localeCompare(a.reported_at));
  }, [all, f, q, line, sev, sort]);
  const filtered = !!(q || line || sev);

  return (
    <Page wide>
      <PageHeader title="Work orders" subtitle="Every breakdown from the first spoken report to a verified restart and a complete record."
        actions={can("workorder.create") && <>
          <Button onClick={() => setNewOpen(true)}><Plus className="size-4" /> Log manually</Button>
          {can("voice.use") && <Link to="/voice"><Button variant="primary"><Mic className="size-4" /> Report by voice</Button></Link>}
        </>} />

      <div className="mb-4 flex flex-col gap-3 xl:flex-row xl:items-center">
        <Segmented label="Status" value={f} onChange={setF} options={[
          { value: "open", label: "Open", count: counts.open },
          { value: "waiting", label: "Waiting on a person", count: counts.waiting },
          { value: "closed", label: "Closed", count: counts.closed },
          { value: "all", label: "All", count: counts.all },
        ]} />
        <div className="flex flex-1 flex-wrap items-center gap-2 xl:justify-end">
          <SearchInput value={q} onChange={setQ} placeholder="Search machine, number, symptom…" className="w-full sm:w-72" />
          <div className="grid w-full grid-cols-2 gap-2 sm:flex sm:w-auto">
            <select aria-label="Line" value={line} onChange={(e) => setLine(e.target.value)} className={cx(inputCls, "sm:w-auto sm:min-w-36")}>
              <option value="">All lines</option>
              {lines.map((l) => <option key={l}>{l}</option>)}
            </select>
            <select aria-label="Severity" value={sev} onChange={(e) => setSev(e.target.value)} className={cx(inputCls, "sm:w-auto")}>
              <option value="">Any severity</option>
              {["critical", "high", "medium", "low"].map((s) => <option key={s} value={s}>{s.charAt(0).toUpperCase() + s.slice(1)}</option>)}
            </select>
            <label className="relative col-span-2">
              <span className="sr-only">Sort</span>
              <ArrowDownWideNarrow className="pointer-events-none absolute left-2.5 top-1/2 size-4 -translate-y-1/2 text-slate-400" aria-hidden />
              <select value={sort} onChange={(e) => setSort(e.target.value as Sort)} className={cx(inputCls, "pl-8 sm:w-auto")}>
                <option value="newest">Newest first</option>
                <option value="longest">Longest downtime</option>
                <option value="severity">Highest severity</option>
              </select>
            </label>
          </div>
        </div>
      </div>

      {list.error && <div className="mb-4"><ErrorBox message={list.error} onRetry={list.reload} /></div>}
      {list.loading && !list.data ? <PageSkeleton stats={0} rows={8} /> : rows.length === 0 ? (
        <Card><Empty icon={<ClipboardList />} title={filtered ? "No work orders match" : f === "open" ? "No open work orders" : "No work orders here"}
          hint={filtered ? "Try a different search or clear the filters." : f === "open" ? "Every line is running. New breakdowns appear here the moment they are reported." : undefined}
          action={filtered ? <Button size="sm" onClick={() => { setQ(""); setLine(""); setSev(""); }}>Clear filters</Button> : undefined} /></Card>
      ) : (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:hidden">{rows.map((w) => <WOCard key={w.id} wo={w} />)}</div>
          <Card padded={false} className="hidden lg:block">
            <Table head={["Machine", "Work order", "Status", "Progress", "Severity", "Downtime", "Reported"]}>
              {rows.map((w) => (
                <tr key={w.id} className="group relative transition hover:bg-slate-50/80">
                  <td className="px-4 py-3">
                    <Link to={`/work-orders/${w.id}`} className="font-medium text-slate-900 after:absolute after:inset-0">
                      <span className="font-mono">{w.asset_code}</span>
                    </Link>
                    <p className="max-w-[16rem] truncate text-xs text-slate-500">{w.asset_name} · {w.line_name}</p>
                  </td>
                  <td className="px-4 py-3">
                    <p className="font-mono text-[13px] text-slate-700">{w.number}</p>
                    <p className="max-w-[18rem] truncate text-xs text-slate-500" title={w.symptoms}>{w.symptoms}</p>
                  </td>
                  <td className="px-4 py-3"><StateBadge state={w.state} label={w.state_label} /></td>
                  <td className="w-36 px-4 py-3"><WOProgress wo={w} /></td>
                  <td className="px-4 py-3"><SeverityBadge severity={w.severity} /></td>
                  <td className="px-4 py-3 text-sm"><DownFor wo={w} /></td>
                  <td className="whitespace-nowrap px-4 py-3 text-[13px] text-slate-500">{dateTime(w.reported_at)}<p className="text-xs">{w.reported_by_name}</p></td>
                </tr>
              ))}
            </Table>
            <p className="border-t border-slate-100 px-6 py-3 text-xs text-slate-500">{rows.length} of {all.length} work orders</p>
          </Card>
        </>
      )}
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
  const byLine = new Map<string, Asset[]>();
  for (const a of assets.data ?? []) byLine.set(a.line_name ?? "Other", [...(byLine.get(a.line_name ?? "Other") ?? []), a]);
  return (
    <Modal open={open} onClose={onClose} title="Log a breakdown manually" icon={<ClipboardList className="size-4" />}
      description="For when voice isn't practical. It goes through the same write gate and audit trail as a spoken report."
      footer={<><Button onClick={onClose}>Cancel</Button><Button variant="primary" onClick={submit} loading={busy} disabled={!asset || symptoms.trim().length < 3}>Open work order</Button></>}>
      <div className="space-y-4">
        <Field label="Machine">
          <select className={inputCls} value={asset} onChange={(e) => setAsset(e.target.value)}>
            <option value="">{assets.loading ? "Loading machines…" : "Select a machine"}</option>
            {[...byLine.entries()].map(([l, items]) => (
              <optgroup key={l} label={l}>{items.map((a) => <option key={a.id} value={a.id}>{a.code} · {a.name}</option>)}</optgroup>
            ))}
          </select>
        </Field>
        <Field label="What is happening?"><textarea className={textareaCls} rows={3} value={symptoms} onChange={(e) => setSymptoms(e.target.value)} placeholder="e.g. pressure drop, ram slow under load" /></Field>
        <Field label="Severity">
          <Segmented label="Severity" value={severity} onChange={setSeverity}
            options={["low", "medium", "high", "critical"].map((s) => ({ value: s, label: s.charAt(0).toUpperCase() + s.slice(1) }))} />
        </Field>
        {err && <ErrorBox message={err} />}
      </div>
    </Modal>
  );
}

// =================================================================== detail
interface Detail extends Snapshot {
  audit: AuditEvent[];
  transcript: TranscriptEntry[];
  tool_executions: ToolExecution[];
  approvals: Approval[];
  proposals: Proposal[];
}

type Tab = "timeline" | "conversation" | "tools" | "states";

export function WorkOrderDetail() {
  const { id } = useParams();
  const { can } = useAuth();
  const toast = useToast();
  const d = useApi<Detail>(`/api/work-orders/${id}`);
  useLiveEvents((e) => { if (e.work_order_id === id) void d.reload(); });
  useTick(30000);
  const [tab, setTab] = useState<Tab>("timeline");
  const [restart, setRestart] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [cancelOpen, setCancelOpen] = useState(false);
  const [reason, setReason] = useState("");

  if (d.loading && !d.data) return <PageSkeleton stats={0} rows={10} />;
  if (d.error || !d.data?.work_order) return <Page><ErrorBox message={d.error ?? "Work order not found"} onRetry={d.reload} /></Page>;
  const s = d.data;
  const wo = s.work_order!;
  const act = async (fn: () => Promise<unknown>, ok?: string) => {
    setBusy(true);
    setErr(null);
    try {
      await fn();
      await d.reload();
      if (ok) toast.push(ok, "green");
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  const proposal = s.proposal && s.proposal.status === "pending_confirmation" ? s.proposal : null;
  const heard = wo.reported_text || wo.symptoms;
  const tag = heard ? languageTag(heard) : null;

  return (
    <Page wide>
      <PageHeader crumbs={[{ label: "Work orders", to: "/work-orders" }, { label: wo.number }]}
        title={<><span className="font-mono">{wo.asset_code}</span> <span className="font-normal text-slate-400">·</span> {wo.asset_name}</>}
        subtitle={<>{wo.line_name} · <span className="font-mono">{wo.number}</span> · reported {dateTime(wo.reported_at)} by {wo.reported_by_name}</>}
        actions={<>
          {can("voice.use") && wo.is_open && <Link to={`/voice?wo=${wo.id}`}><Button><Mic className="size-4" /> Continue by voice</Button></Link>}
          {can("workorder.cancel") && wo.is_open && <Button variant="ghost" className="text-bad-700 hover:bg-bad-50 hover:text-bad-800" onClick={() => setCancelOpen(true)}><XCircle className="size-4" /> Cancel</Button>}
        </>} />

      {wo.safety_hold && (
        <div role="alert" className="mb-5 flex gap-3 rounded-xl border border-bad-200 bg-bad-50 p-4 text-bad-900">
          <ShieldAlert className="mt-0.5 size-5 shrink-0 text-bad-600" aria-hidden />
          <div>
            <p className="font-semibold">Safety hold: {wo.safety_hold.titles.join(" · ")}</p>
            <p className="mt-1 text-sm">{wo.safety_hold.must_say_first}</p>
            <p className="mt-1 text-xs text-bad-700">Heard in the technician's report and spoken before anything else. The restart is recorded only after they confirm the lockout is removed and the area is clear.</p>
          </div>
        </div>
      )}

      <Card className="mb-5" padded={false}>
        <div className="grid gap-5 p-4 sm:p-6 lg:grid-cols-[1fr_auto] lg:items-center">
          <div className="min-w-0">
            <div className="mb-4 flex flex-wrap items-center gap-2">
              <StateBadge state={wo.state} label={wo.state_label} />
              <SeverityBadge severity={wo.severity} />
              {wo.assigned_to_name && <Badge>Assigned to {wo.assigned_to_name}</Badge>}
            </div>
            <Stepper wo={wo} />
          </div>
          <div className="flex gap-6 border-t border-slate-100 pt-4 lg:flex-col lg:gap-3 lg:border-l lg:border-t-0 lg:pl-6 lg:pt-0">
            <div>
              <p className="flex items-center gap-1.5 text-xs text-slate-500"><Timer className="size-3.5" /> {wo.is_open ? "Down for" : "Total downtime"}</p>
              <p className={cx("text-2xl font-semibold tracking-tight", wo.is_open ? "text-bad-600" : "text-slate-900")}>{duration(wo.is_open ? minutesSince(wo.reported_at) : wo.downtime_minutes)}</p>
            </div>
            {wo.closed_at && <div><p className="text-xs text-slate-500">Closed</p><p className="text-sm font-medium text-slate-800">{dateTime(wo.closed_at)}</p></div>}
          </div>
        </div>
        {heard && (
          <div className="flex gap-3 border-t border-slate-100 bg-slate-50/60 px-4 py-3.5 sm:px-6">
            <MessageSquareText className="mt-0.5 size-4 shrink-0 text-slate-400" aria-hidden />
            <p className="min-w-0 text-sm leading-6 text-slate-700">
              <span className="text-slate-500">Heard: </span>“{heard}”
              {tag && <Badge className="ml-2 align-middle" tone="slate"><Languages className="size-3" /> {tag.label}</Badge>}
            </p>
          </div>
        )}
      </Card>
      {err && <div className="mb-4"><ErrorBox message={err} /></div>}

      <div className="grid gap-5 xl:grid-cols-3">
        <div className="min-w-0 space-y-5 xl:col-span-2">
          {wo.state === "CLOSED" && wo.summary && (
            <Card title="Completed maintenance record" subtitle={`Closed ${dateTime(wo.closed_at)} · written to the asset's history`} icon={<CheckCircle2 className="size-4 text-ok-600" />}>
              <dl className="grid gap-x-8 divide-y divide-slate-100 sm:grid-cols-2 sm:divide-y-0">
                <KV k="Cause" v={`${wo.summary.cause}${wo.completion?.cause_code ? ` (${wo.completion.cause_code})` : ""}`} />
                <KV k="Action" v={wo.summary.action} />
                <KV k="Parts" v={<span className="font-mono">{wo.summary.parts || "None"}</span>} />
                <KV k="Downtime" v={duration(wo.summary.downtime_minutes)} />
                <KV k="Restart confirmed" v={wo.restart ? `${wo.restart.by_name} · ${time(wo.restart.at)} (${wo.restart.channel})` : "—"} />
                <KV k="Approvals" v={s.approvals.filter(Boolean).map((a) => `${a.status} by ${a.decided_by_name ?? "—"}`).join("; ") || "None needed"} />
              </dl>
            </Card>
          )}
          {proposal && can("workorder.execute") && (
            <ProposalPanel p={proposal} busy={busy}
              onConfirm={() => act(() => api.post(`/api/proposals/${proposal.id}/confirm`, { utterance: "Confirmed in app" }, true), "Confirmed. The write gate committed it.")}
              onCancel={() => act(() => api.post(`/api/proposals/${proposal.id}/cancel`, { reason: "Declined in app" }), "Proposal declined. Nothing was committed.")} />
          )}
          {can("workorder.execute") && ["RESTART_PENDING", "RESTART_FAILED", "EXECUTED"].includes(wo.state) && (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-brand-200 bg-brand-50/60 p-4">
              <div className="flex gap-3">
                <Wrench className="mt-0.5 size-5 shrink-0 text-brand-600" aria-hidden />
                <div>
                  <p className="text-sm font-semibold text-slate-900">{wo.state === "RESTART_FAILED" ? "The restart did not hold" : "Repair done?"}</p>
                  <p className="text-[13px] text-slate-600">Record the restart to close with a complete maintenance record.</p>
                </div>
              </div>
              <Button variant="primary" onClick={() => setRestart(true)}>Record restart</Button>
            </div>
          )}
          {can("workorder.execute") && wo.state === "VERIFIED" && (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-ok-200 bg-ok-50/70 p-4">
              <p className="flex items-center gap-2 text-sm font-medium text-ok-800"><CheckCircle2 className="size-4" /> Restart verified. Close the work order to file the record.</p>
              <Button variant="success" loading={busy} onClick={() => act(() => api.post(`/api/work-orders/${wo.id}/close`), "Work order closed")}>Close work order</Button>
            </div>
          )}
          <div className="grid gap-5 md:grid-cols-2">
            {s.approval && <ApprovalPanel a={s.approval} />}
            {s.diagnosis && <DiagnosisPanel d={s.diagnosis} />}
            {s.inventory && <InventoryPanel inv={s.inventory} mismatch={s.inventory_mismatch} />}
            {s.history && <HistoryPanel records={s.history} />}
          </div>
          <ExecutionPanel prs={s.purchase_requests ?? []} reservations={s.reservations ?? []} />
        </div>

        <div className="min-w-0 space-y-3">
          <Card padded={false}>
            <Tabs<Tab> value={tab} onChange={setTab} tabs={[
              { value: "timeline", label: "Timeline", count: s.audit.length },
              { value: "conversation", label: "Conversation", count: s.transcript.length },
              { value: "tools", label: "AI tool calls", count: s.tool_executions.length },
              { value: "states", label: "States", count: wo.state_history.length },
            ]} />
            <div className="max-h-[680px] overflow-y-auto p-4 scrollbar-thin sm:p-5">
              {tab === "timeline" && (s.audit.length === 0 ? <Empty compact title="No audit events yet" /> : (
                <ol className="relative space-y-1">
                  <span className="absolute bottom-4 left-4 top-4 w-px bg-slate-200" aria-hidden />
                  {s.audit.map((e) => (
                    <li key={e.id} className="relative flex gap-3 py-2">
                      <AuditGlyph action={e.action} className="relative bg-white" />
                      <div className="min-w-0 pt-0.5">
                        <p className="text-[13px] leading-5 text-slate-800">{e.summary}</p>
                        <p className="mt-0.5 text-xs text-slate-500"><span className="tabular-nums">{time(e.at)}</span> · {e.actor_name} · <span className="font-mono text-[11px]">#{e.seq}</span></p>
                      </div>
                    </li>
                  ))}
                </ol>
              ))}
              {tab === "conversation" && (s.transcript.length === 0 ? <Empty compact icon={<MessageSquareText />} title="No voice conversation" hint="This work order was reported through the app." /> : (
                <div className="space-y-3">
                  {s.transcript.map((t) => {
                    const tech = t.role === "technician";
                    return (
                      <div key={t.id} className={cx("flex", tech ? "justify-end" : "justify-start")}>
                        <div className={cx("max-w-[88%] rounded-2xl px-3.5 py-2.5 text-sm leading-6",
                          tech ? "rounded-tr-md bg-brand-600 text-white" : t.role === "system" ? "bg-warn-50 text-warn-900 ring-1 ring-inset ring-warn-200" : "rounded-tl-md bg-slate-100 text-slate-800")}>
                          <p className={cx("mb-0.5 text-[11px]", tech ? "text-brand-100" : "text-slate-500")}>{t.speaker} · {time(t.at)} · {t.language}</p>
                          {t.text}
                        </div>
                      </div>
                    );
                  })}
                </div>
              ))}
              {tab === "tools" && (s.tool_executions.length === 0 ? <Empty compact icon={<Bot />} title="No AI tool calls" hint="Tool calls appear when Gemini runs the conversation." /> : (
                <ul className="space-y-2">
                  {s.tool_executions.map((t) => {
                    const info = toolInfo(t.tool);
                    return (
                      <li key={t.id} className="rounded-lg border border-slate-200/80 p-3">
                        <div className="flex items-start justify-between gap-2">
                          <div className="min-w-0">
                            <p className="text-[13px] font-medium text-slate-900">{info.label}</p>
                            <p className="font-mono text-[11px] text-slate-500">{t.tool}</p>
                          </div>
                          <Badge tone={t.status === "ok" ? "green" : t.status === "error" ? "red" : "amber"}>{t.status}</Badge>
                        </div>
                        {t.message && <p className="mt-1.5 text-[13px] leading-5 text-slate-600">{t.message}</p>}
                        <details className="mt-1.5">
                          <summary className="cursor-pointer text-[11px] text-slate-500 hover:text-slate-800">Arguments · {time(t.at)} · {t.duration_ms} ms</summary>
                          <pre className="mt-1 overflow-x-auto rounded bg-slate-50 p-2 font-mono text-[11px] leading-4 text-slate-600">{JSON.stringify(t.args, null, 2)}</pre>
                        </details>
                      </li>
                    );
                  })}
                </ul>
              ))}
              {tab === "states" && (
                <ol className="space-y-3">
                  {wo.state_history.map((h, i) => (
                    <li key={i} className="flex gap-3">
                      <span className="w-12 shrink-0 pt-0.5 text-xs text-slate-500 tabular-nums">{time(h.at)}</span>
                      <div className="min-w-0">
                        <StateBadge state={h.to} />
                        <p className="mt-1 text-[13px] leading-5 text-slate-600">{h.reason} <span className="text-slate-400">· {h.by}</span></p>
                      </div>
                    </li>
                  ))}
                </ol>
              )}
            </div>
          </Card>
          {can("audit.read") && (
            <Link to={`/audit?work_order_id=${wo.id}`} className="flex items-center gap-2 px-1 text-[13px] text-slate-500 hover:text-slate-900">
              <ScrollText className="size-4" /> Open in the audit trail <Hash className="size-3.5" /> verify the hash chain
            </Link>
          )}
        </div>
      </div>

      <RestartDialog wo={wo} open={restart} onClose={() => setRestart(false)} onDone={() => void d.reload()} />
      <Modal open={cancelOpen} onClose={() => setCancelOpen(false)} title={`Cancel ${wo.number}?`} icon={<XCircle className="size-4 text-bad-600" />}
        description="The work order stops here, its active spare reservations are released and the machine is shown as running again. The cancellation is recorded in the audit trail."
        footer={<><Button onClick={() => setCancelOpen(false)}>Keep it open</Button>
          <Button variant="danger" loading={busy} disabled={reason.trim().length < 3}
            onClick={() => act(async () => { await api.post(`/api/work-orders/${wo.id}/cancel`, { reason }); setCancelOpen(false); setReason(""); }, "Work order cancelled")}>Cancel work order</Button></>}>
        <Field label="Reason" hint="Required. Visible to everyone who reads this record."><textarea className={textareaCls} value={reason} onChange={(e) => setReason(e.target.value)} placeholder="e.g. Duplicate of an existing report" /></Field>
      </Modal>
    </Page>
  );
}
