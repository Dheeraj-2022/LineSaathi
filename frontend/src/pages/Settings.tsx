import { CheckCircle2, CircleDashed, Plus, Upload } from "lucide-react";
import { useRef, useState } from "react";
import { Page } from "../components/Layout";
import { Badge, Button, Card, ErrorBox, Field, inputCls, Loading, Modal, PageHeader, Table, Toast } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { inr } from "../lib/format";
import { useApi } from "../lib/hooks";
import type { CauseCode, Factory, Line, Supplier } from "../lib/types";

interface Org { id: string; name: string; settings: { role_limits: Record<string, number>; languages: string[] }; role_labels: Record<string, string> }
interface Integration { id: string; kind: string; label: string; mode: string; enabled: boolean }
interface SystemStatus {
  store_backend: string;
  gemini: { enabled: boolean; live_model: string; text_model: string; via: string; verification: { live_model_available?: boolean | null; text_model_available?: boolean | null; text_model_in_use?: string | null; error?: string } };
  voice_modes: string[];
  google_chat: boolean;
  bigquery_audit: boolean;
}
interface Part { id: string; part_number: string; name: string; category: string; suppliers: Supplier[] }

export function Settings() {
  const org = useApi<Org>("/api/org");
  const factories = useApi<Factory[]>("/api/factories");
  const lines = useApi<Line[]>("/api/lines");
  const integ = useApi<Integration[]>("/api/integrations");
  const sys = useApi<SystemStatus>("/api/system/status");
  const parts = useApi<Part[]>("/api/parts");
  const causes = useApi<CauseCode[]>("/api/cause-codes");
  const [limits, setLimits] = useState<Record<string, number> | null>(null);
  const [toast, setToast] = useState<{ m: string; tone?: "red" } | null>(null);
  const [busy, setBusy] = useState(false);
  const [lineOpen, setLineOpen] = useState(false);
  const [partOpen, setPartOpen] = useState(false);

  const run = async (fn: () => Promise<unknown>, msg: string) => {
    setBusy(true);
    try {
      await fn();
      setToast({ m: msg });
    } catch (e) {
      setToast({ m: e instanceof ApiError ? e.message : String(e), tone: "red" });
    } finally {
      setBusy(false);
    }
  };

  if (!org.data) return org.error ? <Page><ErrorBox message={org.error} /></Page> : <Loading />;
  const lim = limits ?? org.data.settings.role_limits;
  return (
    <Page>
      <PageHeader title="Organisation settings" subtitle={org.data.name} />
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Spending limits" subtitle="Enforced by the backend write gate. A purchase above the requester's limit is routed up the chain.">
          <div className="space-y-3">
            {Object.entries(lim).map(([role, v]) => (
              <div key={role} className="flex items-center justify-between gap-3">
                <span className="text-sm text-slate-700">{org.data!.role_labels[role] ?? role}</span>
                <div className="flex items-center gap-2"><span className="text-xs text-slate-400 tabular">{inr(v)}</span>
                  <input type="number" min={0} className={`${inputCls} w-32`} value={v} onChange={(e) => setLimits({ ...lim, [role]: Number(e.target.value) })} /></div>
              </div>
            ))}
            <div className="flex justify-end"><Button variant="primary" loading={busy} disabled={!limits} onClick={() => run(async () => { await api.patch("/api/org", { role_limits: lim }); await org.reload(); setLimits(null); }, "Limits saved (audited)")}>Save limits</Button></div>
          </div>
        </Card>

        <Card title="System & AI" subtitle="What is real, what is a development fallback">
          {!sys.data ? <Loading /> : (
            <ul className="space-y-2.5 text-sm">
              <Status ok={sys.data.store_backend === "firestore"} label="Database" value={sys.data.store_backend === "firestore" ? "Google Cloud Firestore" : "Local document store (dev fallback — set STORE_BACKEND=firestore)"} />
              <Status ok={sys.data.gemini.enabled} label="Voice agent" value={sys.data.gemini.enabled
                ? `Gemini via ${sys.data.gemini.via}: ${sys.data.gemini.live_model} (live) · ${sys.data.gemini.text_model} (text)${sys.data.gemini.verification.text_model_in_use && sys.data.gemini.verification.text_model_in_use !== sys.data.gemini.text_model ? ` → using fallback ${sys.data.gemini.verification.text_model_in_use}` : ""}${sys.data.gemini.verification.live_model_available === false ? " — Live model failed to connect for this key!" : ""}${sys.data.gemini.verification.text_model_available === false ? " — text model failed for this key!" : ""}`
                : "Offline agent + browser speech (set GEMINI_API_KEY to enable Gemini Live)"} />
              <Status ok={sys.data.google_chat} label="Google Chat approval cards" value={sys.data.google_chat ? "Webhook configured" : "Not configured — approvals appear in-app"} />
              <Status ok={sys.data.bigquery_audit} label="BigQuery audit mirror" value={sys.data.bigquery_audit ? "Configured" : "Not configured — audit is in Firestore/local + Cloud Logging"} />
            </ul>
          )}
        </Card>

        <Card title="Factories & production lines" actions={<Button size="sm" onClick={() => setLineOpen(true)}><Plus className="size-3.5" /> Line</Button>}>
          {(factories.data ?? []).map((f) => (
            <div key={f.id} className="mb-3">
              <p className="text-sm font-medium">{f.name} <span className="font-normal text-slate-500">· {f.location}</span></p>
              <div className="mt-1.5 flex flex-wrap gap-1.5">{(lines.data ?? []).filter((l) => l.factory_id === f.id).map((l) => <Badge key={l.id}>{l.name}{l.area && ` · ${l.area}`}</Badge>)}</div>
            </div>
          ))}
          {(factories.data ?? []).length === 0 && <p className="text-sm text-slate-500">No factory yet.</p>}
        </Card>

        <Card title="Integrations" subtitle="Adapters to your systems of record">
          <ul className="space-y-2">
            {(integ.data ?? []).map((i) => (
              <li key={i.id} className="flex items-center justify-between gap-2 text-sm">
                <span>{i.label}</span>
                <span className="flex items-center gap-2">
                  <Badge tone={i.mode === "development" ? "amber" : "green"}>{i.mode === "development" ? "dev adapter" : i.mode === "csv_import" ? "CSV import" : i.mode}</Badge>
                  <button className="text-xs text-slate-500 hover:text-slate-900" onClick={() => run(async () => { await api.patch(`/api/integrations/${i.kind}`, { enabled: !i.enabled, settings: {} }); await integ.reload(); }, `${i.label} ${i.enabled ? "disabled" : "enabled"}`)}>{i.enabled ? "enabled" : "disabled"}</button>
                </span>
              </li>
            ))}
          </ul>
          <p className="mt-3 text-xs text-slate-500">CMMS and ERP run on clearly-labelled development adapters (no external system is contacted). Tally import parses real CSV exports. See docs/INTEGRATIONS.md to connect real systems.</p>
        </Card>

        <ImportCard onDone={() => { void parts.reload(); }} />

        <Card title="Spare-parts catalogue" actions={<Button size="sm" onClick={() => setPartOpen(true)}><Plus className="size-3.5" /> Part</Button>} padded={false}>
          <div className="max-h-80 overflow-y-auto scrollbar-thin">
            <Table head={["Part", "Category", "Suppliers"]}>
              {(parts.data ?? []).map((p) => (
                <tr key={p.id}><td className="px-4 py-2"><span className="font-mono">{p.part_number}</span><span className="block text-xs text-slate-500">{p.name}</span></td>
                  <td className="px-4 py-2 text-xs text-slate-600">{p.category}</td>
                  <td className="px-4 py-2 text-xs text-slate-600">{p.suppliers.map((s) => `${s.name} ${inr(s.price)} / ${s.lead_time_days} d`).join(" · ")}</td></tr>
              ))}
            </Table>
          </div>
        </Card>

        <Card title="Cause codes" subtitle="Final root-cause vocabulary; AI diagnoses are validated against these" padded={false} className="lg:col-span-2">
          <div className="max-h-72 overflow-y-auto scrollbar-thin">
            <Table head={["Code", "Name", "Category", "Applies to", "Recommended action"]}>
              {(causes.data ?? []).map((c) => (
                <tr key={c.id}><td className="px-4 py-2 font-mono text-xs">{c.code}</td><td className="px-4 py-2">{c.name}</td><td className="px-4 py-2 text-xs">{c.category}</td>
                  <td className="px-4 py-2 text-xs text-slate-500">{c.asset_types.join(", ") || "all"}</td><td className="px-4 py-2 text-xs text-slate-600">{c.recommended_action}</td></tr>
              ))}
            </Table>
          </div>
        </Card>
      </div>

      <LineModal open={lineOpen} factories={factories.data ?? []} onClose={() => setLineOpen(false)} onDone={() => { void lines.reload(); setToast({ m: "Line created" }); }} />
      <PartModal open={partOpen} onClose={() => setPartOpen(false)} onDone={() => { void parts.reload(); setToast({ m: "Part added" }); }} />
      {toast && <Toast message={toast.m} tone={toast.tone === "red" ? "red" : "green"} onClose={() => setToast(null)} />}
    </Page>
  );
}

function Status({ ok, label, value }: { ok: boolean; label: string; value: string }) {
  return (
    <li className="flex gap-2.5">
      {ok ? <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-emerald-600" /> : <CircleDashed className="mt-0.5 size-4 shrink-0 text-amber-500" />}
      <span><b className="font-medium text-slate-800">{label}</b><br /><span className="text-xs text-slate-500">{value}</span></span>
    </li>
  );
}

function ImportCard({ onDone }: { onDone: () => void }) {
  const [kind, setKind] = useState("tally");
  const [res, setRes] = useState<{ created: number; updated: number; errors: string[] } | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const file = useRef<HTMLInputElement | null>(null);
  const hints: Record<string, string> = {
    tally: "Tally stock summary: Item Code, Closing Quantity, Godown",
    assets: "code, name, type, line, make, model, aliases (a|b), compatible_parts (A|B)",
    parts: "part_number, name, category, supplier, price, lead_time_days",
    users: "name, email, role, password, lines (Line 1|Line 2), language, approval_limit",
  };
  const upload = async (f: File) => {
    setBusy(true);
    setErr(null);
    setRes(null);
    try {
      setRes(await api.upload(`/api/import/${kind}`, f));
      onDone();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
      if (file.current) file.current.value = "";
    }
  };
  return (
    <Card title="CSV import" subtitle="Bulk-load master data (every row is validated and audited)">
      <div className="flex gap-2">
        <select className={inputCls} value={kind} onChange={(e) => setKind(e.target.value)}>
          <option value="tally">Inventory (Tally / Excel)</option><option value="assets">Assets</option><option value="parts">Spare parts</option><option value="users">Users</option>
        </select>
        <Button loading={busy} onClick={() => file.current?.click()}><Upload className="size-4" /> Upload</Button>
        <input ref={file} type="file" accept=".csv,text/csv" hidden onChange={(e) => e.target.files?.[0] && void upload(e.target.files[0])} />
      </div>
      <p className="mt-2 text-xs text-slate-500">Columns: {hints[kind]}</p>
      {err && <div className="mt-3"><ErrorBox message={err} /></div>}
      {res && (
        <div className="mt-3 rounded-lg bg-slate-50 p-3 text-sm">
          <p>{res.created} created · {res.updated} updated · {res.errors.length} errors</p>
          {res.errors.slice(0, 6).map((e) => <p key={e} className="text-xs text-rose-700">{e}</p>)}
        </div>
      )}
    </Card>
  );
}

function LineModal({ open, factories, onClose, onDone }: { open: boolean; factories: Factory[]; onClose: () => void; onDone: () => void }) {
  const [fid, setFid] = useState("");
  const [name, setName] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const save = async () => {
    try {
      await api.post("/api/lines", { factory_id: fid || factories[0]?.id, name });
      onDone();
      onClose();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    }
  };
  return (
    <Modal open={open} onClose={onClose} title="Add production line" footer={<><Button onClick={onClose}>Cancel</Button><Button variant="primary" onClick={save} disabled={!name}>Add</Button></>}>
      <div className="space-y-3">
        <Field label="Factory"><select className={inputCls} value={fid} onChange={(e) => setFid(e.target.value)}>{factories.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}</select></Field>
        <Field label="Line name" hint="Use the name people say on the floor, e.g. Line 5"><input className={inputCls} value={name} onChange={(e) => setName(e.target.value)} /></Field>
        {err && <ErrorBox message={err} />}
      </div>
    </Modal>
  );
}

function PartModal({ open, onClose, onDone }: { open: boolean; onClose: () => void; onDone: () => void }) {
  const [f, setF] = useState({ part_number: "", name: "", category: "general", supplier: "", price: "", lead: "1", type: "local_dealer" });
  const [err, setErr] = useState<string | null>(null);
  const save = async () => {
    try {
      await api.post("/api/parts", { part_number: f.part_number, name: f.name, category: f.category,
        suppliers: f.supplier ? [{ name: f.supplier, price: Number(f.price), lead_time_days: Number(f.lead), type: f.type }] : [] });
      onDone();
      onClose();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    }
  };
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  return (
    <Modal open={open} onClose={onClose} title="Add spare part" wide footer={<><Button onClick={onClose}>Cancel</Button><Button variant="primary" onClick={save}>Add part</Button></>}>
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Part number"><input className={inputCls} value={f.part_number} onChange={set("part_number")} /></Field>
        <Field label="Name"><input className={inputCls} value={f.name} onChange={set("name")} /></Field>
        <Field label="Category" hint="Links to cause codes, e.g. seal_kit, bearing, filter"><input className={inputCls} value={f.category} onChange={set("category")} /></Field>
        <Field label="Supplier"><input className={inputCls} value={f.supplier} onChange={set("supplier")} /></Field>
        <Field label="Price (₹)"><input type="number" className={inputCls} value={f.price} onChange={set("price")} /></Field>
        <Field label="Lead time (days)"><input type="number" className={inputCls} value={f.lead} onChange={set("lead")} /></Field>
      </div>
      {err && <div className="mt-3"><ErrorBox message={err} /></div>}
    </Modal>
  );
}
