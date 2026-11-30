import { BookOpen, Plus, ShieldAlert } from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Page } from "../components/Layout";
import { Badge, Button, Card, Empty, ErrorBox, Field, inputCls, KV, Loading, Modal, PageHeader, StateBadge, Table } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { date, dateTime, duration, inr, titleCase } from "../lib/format";
import { useApi } from "../lib/hooks";
import type { Asset, HistoryRecord, InventoryCheck, Line, WorkOrder } from "../lib/types";

export function Assets() {
  const { can } = useAuth();
  const list = useApi<Asset[]>("/api/assets");
  const [q, setQ] = useState("");
  const [open, setOpen] = useState(false);
  const rows = (list.data ?? []).filter((a) => !q || `${a.code} ${a.name} ${a.aliases.join(" ")} ${a.line_name}`.toLowerCase().includes(q.toLowerCase()));
  return (
    <Page>
      <PageHeader title="Assets" subtitle="Machines and the names people call them on the floor"
        actions={<>
          <input className={`${inputCls} w-56`} placeholder="Search code, name or alias…" value={q} onChange={(e) => setQ(e.target.value)} />
          {can("admin.manage") && <Button variant="primary" onClick={() => setOpen(true)}><Plus className="size-4" /> Register asset</Button>}
        </>} />
      <Card padded={false}>
        {list.error && <div className="p-4"><ErrorBox message={list.error} /></div>}
        {list.loading && !list.data ? <Loading /> : (
          <Table head={["Code", "Machine", "Line", "Spoken aliases", "Criticality", "Status"]} empty={rows.length === 0 && <Empty title="No assets" />}>
            {rows.map((a) => (
              <tr key={a.id} className="hover:bg-slate-50">
                <td className="px-4 py-2.5"><Link to={`/assets/${a.id}`} className="font-mono font-medium hover:underline">{a.code}</Link></td>
                <td className="px-4 py-2.5">{a.name}<span className="block text-xs text-slate-500">{a.make} {a.model}</span></td>
                <td className="px-4 py-2.5 text-slate-600">{a.line_name}</td>
                <td className="max-w-sm px-4 py-2.5"><div className="flex flex-wrap gap-1">{a.aliases.slice(0, 5).map((x) => <Badge key={x}>{x}</Badge>)}{a.aliases.length > 5 && <Badge>+{a.aliases.length - 5}</Badge>}</div></td>
                <td className="px-4 py-2.5"><Badge tone={a.criticality === "high" ? "red" : a.criticality === "medium" ? "amber" : "slate"}>{a.criticality}</Badge></td>
                <td className="px-4 py-2.5"><Badge tone={a.status === "down" ? "red" : "green"}>{a.status}</Badge></td>
              </tr>
            ))}
          </Table>
        )}
      </Card>
      <NewAsset open={open} onClose={() => setOpen(false)} onDone={() => void list.reload()} />
    </Page>
  );
}

function NewAsset({ open, onClose, onDone }: { open: boolean; onClose: () => void; onDone: () => void }) {
  const lines = useApi<Line[]>(open ? "/api/lines" : null);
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
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  return (
    <Modal open={open} onClose={onClose} title="Register asset" wide footer={<><Button onClick={onClose}>Cancel</Button><Button variant="primary" loading={busy} onClick={submit}>Register</Button></>}>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Asset code"><input className={inputCls} value={f.code} onChange={set("code")} placeholder="PR-250" /></Field>
        <Field label="Name"><input className={inputCls} value={f.name} onChange={set("name")} placeholder="Hydraulic Press 250T" /></Field>
        <Field label="Type"><input className={inputCls} value={f.type} onChange={set("type")} placeholder="hydraulic press" /></Field>
        <Field label="Line">
          <select className={inputCls} value={f.line_id} onChange={set("line_id")}><option value="">Select…</option>{(lines.data ?? []).map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}</select>
        </Field>
        <Field label="Make"><input className={inputCls} value={f.make} onChange={set("make")} /></Field>
        <Field label="Model"><input className={inputCls} value={f.model} onChange={set("model")} /></Field>
        <Field label="Spoken aliases" hint="Comma separated, any language/script: bada press, ದೊಡ್ಡ ಪ್ರೆಸ್"><input className={inputCls} value={f.aliases} onChange={set("aliases")} /></Field>
        <Field label="Compatible part numbers" hint="Must exist in the catalogue"><input className={inputCls} value={f.compatible_parts} onChange={set("compatible_parts")} /></Field>
      </div>
      {err && <div className="mt-4"><ErrorBox message={err} /></div>}
    </Modal>
  );
}

interface AssetDetailData {
  asset: Asset;
  history: HistoryRecord[];
  parts: InventoryCheck[];
  documents: { id: string; doc_type: string; title: string; section: string; content: string; safety: boolean; citation: string; provenance: string }[];
  work_orders: WorkOrder[];
}

export function AssetDetail() {
  const { id } = useParams();
  const d = useApi<AssetDetailData>(`/api/assets/${id}`);
  if (d.loading && !d.data) return <Loading />;
  if (d.error || !d.data) return <Page><ErrorBox message={d.error ?? "Not found"} /></Page>;
  const { asset: a, history, parts, documents, work_orders } = d.data;
  return (
    <Page>
      <p className="mb-1 text-sm text-slate-500"><Link to="/assets" className="hover:underline">Assets</Link> / {a.code}</p>
      <PageHeader title={`${a.code} · ${a.name}`} subtitle={`${a.line_name} · ${a.make ?? ""} ${a.model ?? ""} · ${titleCase(a.type)}`}
        actions={<Badge tone={a.status === "down" ? "red" : "green"}>{a.status}</Badge>} />
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <Card title="Maintenance history" subtitle={`${history.length} records`} padded={false}>
            <Table head={["Date", "Symptom", "Cause", "Action", "Parts", "Downtime"]} empty={!history.length && <Empty title="No history recorded" />}>
              {history.map((h) => (
                <tr key={h.id}>
                  <td className="whitespace-nowrap px-4 py-2.5 text-slate-500">{date(h.date)}</td>
                  <td className="px-4 py-2.5">{h.symptom}</td>
                  <td className="px-4 py-2.5 font-medium">{h.cause}</td>
                  <td className="px-4 py-2.5 text-slate-600">{h.action}</td>
                  <td className="px-4 py-2.5 font-mono text-xs">{h.parts.map((p) => `${p.part_number}×${p.quantity}`).join(", ") || "—"}</td>
                  <td className="px-4 py-2.5 tabular">{duration(h.downtime_minutes)}</td>
                </tr>
              ))}
            </Table>
          </Card>
          <Card title="Manuals & SOPs" subtitle="What the agent can cite for this machine (uploaded documents replace demo samples)">
            <div className="space-y-4">
              {documents.length === 0 && <p className="text-sm text-slate-500">No manual uploaded for this machine yet.</p>}
              {documents.map((doc) => (
                <div key={doc.id} className="text-sm">
                  <p className="flex items-center gap-2 font-medium">{doc.safety ? <ShieldAlert className="size-4 text-rose-500" /> : <BookOpen className="size-4 text-slate-400" />}{doc.citation}{doc.provenance === "demo_sample" && <Badge tone="amber">demo sample</Badge>}</p>
                  <p className="mt-1 whitespace-pre-line text-slate-600">{doc.content.length > 500 ? `${doc.content.slice(0, 500)}…` : doc.content}</p>
                </div>
              ))}
            </div>
          </Card>
        </div>
        <div className="space-y-6">
          <Card title="Spoken aliases"><div className="flex flex-wrap gap-1.5">{a.aliases.map((x) => <Badge key={x}>{x}</Badge>)}</div></Card>
          <Card title="Compatible spares">
            {parts.map((p) => p.found && (
              <div key={p.part_number} className="border-b border-slate-100 py-2 last:border-0">
                <div className="flex justify-between text-sm"><span className="font-mono font-medium">{p.part_number}</span><Badge tone={p.available > 0 ? "green" : "red"}>{p.available} in stock</Badge></div>
                <p className="text-xs text-slate-500">{p.part_name} · from {inr(Math.min(...p.suppliers.map((s) => s.price)))}</p>
              </div>
            ))}
          </Card>
          <Card title="Work orders">
            {work_orders.length === 0 ? <Empty title="None yet" /> : work_orders.map((w) => (
              <Link key={w.id} to={`/work-orders/${w.id}`} className="flex items-center justify-between py-1.5 text-sm hover:underline">
                <span className="font-mono">{w.number}</span><span className="text-xs text-slate-500">{dateTime(w.reported_at)}</span><StateBadge state={w.state} />
              </Link>
            ))}
            <dl className="mt-3 border-t border-slate-100 pt-2"><KV k="Criticality" v={a.criticality} /></dl>
          </Card>
        </div>
      </div>
    </Page>
  );
}
