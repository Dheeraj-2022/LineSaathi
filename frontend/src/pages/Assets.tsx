import { BookOpen, ClipboardList, Factory, History, LayoutGrid, Mic, Package, Plus, ShieldAlert, Table2, Wrench } from "lucide-react";
import { useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Page } from "../components/Layout";
import { useToast } from "../components/toast";
import { DownFor } from "../components/wo";
import {
  Badge, Button, Card, cx, Empty, ErrorBox, Field, inputCls, Meter, Modal, PageHeader, PageSkeleton, SearchInput, Segmented, Stat, StateBadge, StatusDot, Table,
} from "../components/ui";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { ago, date, dateTime, duration, inr, titleCase } from "../lib/format";
import { useApi, useLiveEvents } from "../lib/hooks";
import type { Asset, HistoryRecord, InventoryCheck, Line, WorkOrder } from "../lib/types";

const CRIT: Record<string, "red" | "amber" | "slate"> = { high: "red", medium: "amber", low: "slate" };
function Crit({ c }: { c: string }) {
  return <Badge tone={CRIT[c] ?? "slate"}>{titleCase(c)} criticality</Badge>;
}

export function Assets() {
  const { can } = useAuth();
  const list = useApi<Asset[]>("/api/assets");
  useLiveEvents((e) => { if (e.type.startsWith("workorder")) void list.reload(); });
  const [q, setQ] = useState("");
  const [status, setStatus] = useState<"all" | "down" | "running">("all");
  const [view, setView] = useState<"grid" | "table">("grid");
  const [open, setOpen] = useState(false);
  const all = list.data ?? [];
  const rows = all.filter((a) =>
    (status === "all" || (status === "down" ? a.status === "down" : a.status !== "down"))
    && (!q || `${a.code} ${a.name} ${a.aliases.join(" ")} ${a.line_name} ${a.make ?? ""} ${a.model ?? ""}`.toLowerCase().includes(q.toLowerCase())));
  const groups = useMemo(() => {
    const m = new Map<string, Asset[]>();
    for (const a of rows) m.set(a.line_name ?? "Unassigned", [...(m.get(a.line_name ?? "Unassigned") ?? []), a]);
    return [...m.entries()].sort(([x], [y]) => x.localeCompare(y, undefined, { numeric: true }));
  }, [rows]);
  const down = all.filter((a) => a.status === "down").length;

  return (
    <Page wide>
      <PageHeader title="Assets & machines" subtitle="Every machine, the names people call it on the floor, and whether it is running right now."
        actions={can("admin.manage") && <Button variant="primary" onClick={() => setOpen(true)}><Plus className="size-4" /> Register machine</Button>} />

      <div className="mb-5 flex flex-col gap-3 md:flex-row md:items-center">
        <Segmented label="Status" value={status} onChange={setStatus} options={[
          { value: "all", label: "All", count: all.length }, { value: "down", label: "Down", count: down }, { value: "running", label: "Running", count: all.length - down },
        ]} />
        <div className="flex flex-1 items-center gap-2 md:justify-end">
          <SearchInput value={q} onChange={setQ} placeholder="Search code, name or spoken alias…" className="w-full md:w-80" />
          <div className="hidden rounded-lg bg-slate-100/80 p-0.5 ring-1 ring-inset ring-slate-200/70 sm:flex" role="group" aria-label="View">
            {([["grid", LayoutGrid], ["table", Table2]] as const).map(([v, Icon]) => (
              <button key={v} type="button" onClick={() => setView(v)} aria-pressed={view === v} aria-label={v === "grid" ? "Card view" : "Table view"}
                className={cx("flex size-8 items-center justify-center rounded-md transition", view === v ? "bg-white text-slate-900 shadow-[0_1px_2px_rgb(16_27_53/0.08)]" : "text-slate-500 hover:text-slate-900")}>
                <Icon className="size-4" />
              </button>
            ))}
          </div>
        </div>
      </div>

      {list.error && <div className="mb-4"><ErrorBox message={list.error} onRetry={list.reload} /></div>}
      {list.loading && !list.data ? <PageSkeleton stats={0} rows={8} /> : rows.length === 0 ? (
        <Card><Empty icon={<Factory />} title={all.length ? "No machines match" : "No machines registered"} hint={all.length ? "Try a different search or filter." : "An administrator registers machines during onboarding."} /></Card>
      ) : view === "table" ? (
        <Card padded={false}>
          <Table head={["Machine", "Line", "Spoken aliases", "Criticality", "Status"]}>
            {rows.map((a) => (
              <tr key={a.id} className="relative transition hover:bg-slate-50/80">
                <td className="px-4 py-3">
                  <Link to={`/assets/${a.id}`} className="font-mono font-medium text-slate-900 after:absolute after:inset-0">{a.code}</Link>
                  <p className="text-xs text-slate-500">{a.name} · {[a.make, a.model].filter(Boolean).join(" ")}</p>
                </td>
                <td className="px-4 py-3 text-slate-600">{a.line_name}</td>
                <td className="max-w-sm px-4 py-3"><div className="flex flex-wrap gap-1">{a.aliases.slice(0, 4).map((x) => <Badge key={x}>{x}</Badge>)}{a.aliases.length > 4 && <Badge>+{a.aliases.length - 4}</Badge>}</div></td>
                <td className="px-4 py-3"><Crit c={a.criticality} /></td>
                <td className="px-4 py-3"><Badge dot tone={a.status === "down" ? "red" : "green"} pulse={a.status === "down"}>{a.status === "down" ? "Down" : "Running"}</Badge></td>
              </tr>
            ))}
          </Table>
        </Card>
      ) : (
        <div className="space-y-8">
          {groups.map(([line, items]) => {
            const d = items.filter((a) => a.status === "down").length;
            return (
              <section key={line}>
                <h2 className="mb-3 flex items-baseline gap-2 text-sm font-semibold text-slate-900">
                  {line} <span className={cx("text-xs font-normal", d ? "text-bad-600" : "text-slate-500")}>{items.length} machines{d ? ` · ${d} down` : ""}</span>
                </h2>
                <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4">
                  {items.map((a) => <AssetTile key={a.id} a={a} />)}
                </div>
              </section>
            );
          })}
        </div>
      )}
      <NewAsset open={open} onClose={() => setOpen(false)} onDone={() => void list.reload()} />
    </Page>
  );
}

function AssetTile({ a }: { a: Asset }) {
  const dn = a.status === "down";
  return (
    <Link to={`/assets/${a.id}`} className={cx("group relative flex flex-col rounded-xl border bg-white p-4 shadow-card transition hover:shadow-raised",
      dn ? "border-bad-200 hover:border-bad-300" : "border-slate-200/80 hover:border-slate-300")}>
      {dn && <span className="absolute inset-x-0 top-0 h-0.5 rounded-t-xl bg-bad-500" aria-hidden />}
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="font-mono text-[15px] font-semibold text-slate-900">{a.code}</p>
          <p className="truncate text-[13px] text-slate-600">{a.name}</p>
          <p className="truncate text-xs text-slate-500">{[a.make, a.model].filter(Boolean).join(" ") || titleCase(a.type)}</p>
        </div>
        <Badge dot tone={dn ? "red" : "green"} pulse={dn}>{dn ? "Down" : "Running"}</Badge>
      </div>
      {dn && a.down_since && <p className="mt-2 text-xs font-medium text-bad-700">Down since {dateTime(a.down_since)}</p>}
      <div className="mt-3 flex flex-wrap gap-1">
        {a.aliases.slice(0, 3).map((x) => <span key={x} className="rounded-md bg-slate-50 px-1.5 py-0.5 text-[11px] text-slate-600 ring-1 ring-inset ring-slate-200/80">{x}</span>)}
        {a.aliases.length > 3 && <span className="px-1 text-[11px] text-slate-400">+{a.aliases.length - 3}</span>}
      </div>
      <div className="mt-auto flex items-center justify-between pt-3 text-xs text-slate-500">
        <span className="flex items-center gap-1.5"><StatusDot tone={CRIT[a.criticality] ?? "slate"} /> {titleCase(a.criticality)} criticality</span>
        {a.last_repaired_at && <span>Repaired {ago(a.last_repaired_at)}</span>}
      </div>
    </Link>
  );
}

function NewAsset({ open, onClose, onDone }: { open: boolean; onClose: () => void; onDone: () => void }) {
  const lines = useApi<Line[]>(open ? "/api/lines" : null);
  const toast = useToast();
  const [f, setF] = useState({ code: "", name: "", type: "", line_id: "", make: "", model: "", criticality: "medium", aliases: "", compatible_parts: "" });
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const submit = async () => {
    setBusy(true);
    setErr(null);
    try {
      await api.post("/api/assets", { ...f, type: f.type.trim().toLowerCase().replace(/\s+/g, "_"), aliases: f.aliases.split(",").map((s) => s.trim()).filter(Boolean),
        compatible_parts: f.compatible_parts.split(",").map((s) => s.trim().toUpperCase()).filter(Boolean) });
      onDone();
      onClose();
      toast.push(`${f.code} registered`, "green");
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  return (
    <Modal open={open} onClose={onClose} title="Register a machine" icon={<Factory className="size-4" />} wide
      description="Spoken aliases are how technicians will name it to the agent. Add every name in use, in any script."
      footer={<><Button onClick={onClose}>Cancel</Button><Button variant="primary" loading={busy} onClick={submit} disabled={!f.code || !f.name || !f.type || !f.line_id}>Register</Button></>}>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Asset code"><input className={inputCls} value={f.code} onChange={set("code")} placeholder="PR-250" /></Field>
        <Field label="Name"><input className={inputCls} value={f.name} onChange={set("name")} placeholder="Hydraulic Press 250T" /></Field>
        <Field label="Type"><input className={inputCls} value={f.type} onChange={set("type")} placeholder="hydraulic press" /></Field>
        <Field label="Line">
          <select className={inputCls} value={f.line_id} onChange={set("line_id")}><option value="">Select a line</option>{(lines.data ?? []).map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}</select>
        </Field>
        <Field label="Make"><input className={inputCls} value={f.make} onChange={set("make")} /></Field>
        <Field label="Model"><input className={inputCls} value={f.model} onChange={set("model")} /></Field>
        <Field label="Criticality">
          <select className={inputCls} value={f.criticality} onChange={set("criticality")}>{["low", "medium", "high"].map((c) => <option key={c} value={c}>{titleCase(c)}</option>)}</select>
        </Field>
        <Field label="Compatible part numbers" hint="Comma separated. Must exist in the parts catalogue."><input className={inputCls} value={f.compatible_parts} onChange={set("compatible_parts")} /></Field>
        <div className="sm:col-span-2"><Field label="Spoken aliases" hint="Comma separated, any language or script: bada press, ದೊಡ್ಡ ಪ್ರೆಸ್"><input className={inputCls} value={f.aliases} onChange={set("aliases")} /></Field></div>
      </div>
      {err && <div className="mt-4"><ErrorBox message={err} /></div>}
    </Modal>
  );
}

// =================================================================== detail
interface AssetDetailData {
  asset: Asset;
  history: HistoryRecord[];
  parts: InventoryCheck[];
  documents: { id: string; doc_type: string; title: string; section: string; content: string; safety: boolean; citation: string; provenance: string }[];
  work_orders: WorkOrder[];
}

export function AssetDetail() {
  const { id } = useParams();
  const { can } = useAuth();
  const d = useApi<AssetDetailData>(`/api/assets/${id}`);
  useLiveEvents((e) => { if (e.type.startsWith("workorder")) void d.reload(); });
  const [showAllDocs, setShowAllDocs] = useState(false);
  if (d.loading && !d.data) return <PageSkeleton stats={4} rows={8} />;
  if (d.error || !d.data) return <Page><ErrorBox message={d.error ?? "Machine not found"} onRetry={d.reload} /></Page>;
  const { asset: a, history, parts, documents, work_orders } = d.data;
  const dn = a.status === "down";
  const openWo = work_orders.find((w) => w.is_open);
  const totalDown = history.reduce((s, h) => s + (h.downtime_minutes || 0), 0);
  const docs = showAllDocs ? documents : documents.slice(0, 4);

  return (
    <Page wide>
      <PageHeader crumbs={[{ label: "Assets & machines", to: "/assets" }, { label: a.code }]}
        title={<><span className="font-mono">{a.code}</span> <span className="font-normal text-slate-400">·</span> {a.name}</>}
        subtitle={[a.line_name, [a.make, a.model].filter(Boolean).join(" "), titleCase(a.type)].filter(Boolean).join(" · ")}
        actions={<>
          <Badge dot tone={dn ? "red" : "green"} pulse={dn}>{dn ? "Down" : "Running"}</Badge>
          <Crit c={a.criticality} />
          {can("voice.use") && !dn && <Link to="/voice"><Button size="sm"><Mic className="size-4" /> Report breakdown</Button></Link>}
        </>} />

      {openWo && (
        <Link to={`/work-orders/${openWo.id}`} className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-bad-200 bg-bad-50 p-4 transition hover:bg-bad-100/70">
          <span className="flex items-center gap-3">
            <Wrench className="size-5 text-bad-600" aria-hidden />
            <span className="text-sm"><b className="text-bad-900">Open breakdown {openWo.number}</b><span className="block text-bad-800">{openWo.symptoms}</span></span>
          </span>
          <span className="flex items-center gap-3"><StateBadge state={openWo.state} label={openWo.state_label} /><DownFor wo={openWo} className="text-sm" /></span>
        </Link>
      )}

      <div className="mb-6 grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
        <Stat label="Recorded repairs" value={history.length} icon={<History />} />
        <Stat label="Total downtime" value={duration(totalDown)} icon={<Wrench />} />
        <Stat label="Mean time to repair" value={history.length ? duration(Math.round(totalDown / history.length)) : "—"} />
        <Stat label="Last repaired" value={history[0] ? date(history[0].date) : "—"} hint={history[0]?.cause} />
      </div>

      <div className="grid gap-6 xl:grid-cols-3">
        <div className="min-w-0 space-y-6 xl:col-span-2">
          <Card title="Maintenance history" subtitle="The record the agent reads before it suggests a fix" icon={<History className="size-4" />}>
            {history.length === 0 ? <Empty compact title="No repairs recorded yet" hint="Each closed work order adds a record here." /> : (
              <ol className="relative space-y-5">
                <span className="absolute bottom-2 left-[5px] top-2 w-px bg-slate-200" aria-hidden />
                {history.map((h) => (
                  <li key={h.id} className="relative pl-7">
                    <span className="absolute left-0 top-1.5 size-[11px] rounded-full border-2 border-white bg-brand-600 ring-1 ring-brand-200" aria-hidden />
                    <div className="flex flex-wrap items-baseline justify-between gap-x-4">
                      <p className="text-sm font-semibold text-slate-900">{h.cause}</p>
                      <p className="text-xs text-slate-500">{date(h.date)} · {duration(h.downtime_minutes)} down</p>
                    </div>
                    <p className="mt-0.5 text-[13px] text-slate-600"><span className="text-slate-500">Symptom:</span> {h.symptom}</p>
                    <p className="text-[13px] text-slate-600"><span className="text-slate-500">Action:</span> {h.action}</p>
                    <div className="mt-1.5 flex flex-wrap items-center gap-1.5 text-xs text-slate-500">
                      {h.parts.map((p) => <Badge key={p.part_number}><span className="font-mono">{p.part_number}</span> × {p.quantity}</Badge>)}
                      <span>by {h.technician}</span>
                      {h.work_order_number && <span>· <span className="font-mono">{h.work_order_number}</span></span>}
                    </div>
                  </li>
                ))}
              </ol>
            )}
          </Card>
          <Card title="Manuals & SOPs" subtitle="What the agent can cite for this machine" icon={<BookOpen className="size-4" />}
            actions={<Link to="/documents" className="text-[13px] font-medium text-brand-700 hover:underline">Library</Link>}>
            {documents.length === 0 ? <Empty compact title="No manual for this machine yet" hint="Upload the OEM manual in Manuals & SOPs so the agent can cite it." /> : (
              <div className="space-y-3">
                {docs.map((doc) => (
                  <details key={doc.id} className="group rounded-lg border border-slate-200/80 p-3.5 open:bg-slate-50/50">
                    <summary className="flex cursor-pointer list-none items-start gap-2.5 text-sm font-medium text-slate-900">
                      {doc.safety ? <ShieldAlert className="mt-0.5 size-4 shrink-0 text-bad-600" aria-label="Safety section" /> : <BookOpen className="mt-0.5 size-4 shrink-0 text-slate-400" />}
                      <span className="min-w-0 flex-1">{doc.citation}</span>
                      {doc.provenance === "demo_sample" && <Badge tone="amber">Demo sample</Badge>}
                    </summary>
                    <p className="mt-2 whitespace-pre-line pl-6 text-[13px] leading-6 text-slate-600">{doc.content}</p>
                  </details>
                ))}
                {documents.length > 4 && <Button size="sm" variant="ghost" onClick={() => setShowAllDocs((s) => !s)}>{showAllDocs ? "Show fewer" : `Show all ${documents.length} sections`}</Button>}
              </div>
            )}
          </Card>
        </div>

        <div className="min-w-0 space-y-6">
          <Card title="Known on the floor as" subtitle="Any of these names finds this machine">
            {a.aliases.length === 0 ? <p className="text-sm text-slate-500">No spoken aliases yet.</p> : <div className="flex flex-wrap gap-1.5">{a.aliases.map((x) => <Badge key={x}>{x}</Badge>)}</div>}
          </Card>
          <Card title="Compatible spares" icon={<Package className="size-4" />} padded={false}>
            {parts.filter((p) => p.found).length === 0 ? <Empty compact title="No spares linked" /> : (
              <ul className="divide-y divide-slate-100">
                {parts.filter((p) => p.found).map((p) => {
                  const onHand = p.locations.reduce((s, l) => s + l.on_hand, 0);
                  const low = p.available <= 0;
                  return (
                    <li key={p.part_number} className="px-4 py-3 sm:px-6">
                      <div className="flex items-baseline justify-between gap-2 text-sm">
                        <span className="font-mono font-medium text-slate-900">{p.part_number}</span>
                        <span className={cx("text-[13px] font-medium", low ? "text-bad-700" : "text-slate-700")}>{p.available} available</span>
                      </div>
                      <p className="truncate text-xs text-slate-500">{p.part_name}{p.suppliers.length > 0 && ` · from ${inr(Math.min(...p.suppliers.map((s) => s.price)))}`}</p>
                      <Meter className="mt-2" value={p.available} max={Math.max(onHand, 1)} tone={low ? "red" : "blue"} label={`${p.part_number}: ${p.available} of ${onHand} available`} />
                    </li>
                  );
                })}
              </ul>
            )}
          </Card>
          <Card title="Work orders" icon={<ClipboardList className="size-4" />} padded={false}>
            {work_orders.length === 0 ? <Empty compact title="None yet" /> : (
              <ul className="divide-y divide-slate-100">
                {work_orders.map((w) => (
                  <li key={w.id}>
                    <Link to={`/work-orders/${w.id}`} className="flex items-center justify-between gap-3 px-4 py-3 transition hover:bg-slate-50 sm:px-6">
                      <span className="min-w-0">
                        <span className="block font-mono text-[13px] font-medium text-slate-900">{w.number}</span>
                        <span className="block text-xs text-slate-500">{dateTime(w.reported_at)}</span>
                      </span>
                      <StateBadge state={w.state} label={w.state_label} />
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      </div>
    </Page>
  );
}
