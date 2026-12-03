import { CheckCircle2, CircleDashed, Cpu, Factory as FactoryIcon, Gauge, ListChecks, Package, Plug, Plus, Upload } from "lucide-react";
import { useRef, useState } from "react";
import { Page } from "../components/Layout";
import { useToast } from "../components/toast";
import { Badge, Button, Card, cx, Empty, ErrorBox, Field, inputCls, Modal, PageHeader, PageSkeleton, SearchInput, Segmented, Table } from "../components/ui";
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

type Section = "governance" | "plant" | "catalogue" | "integrations";

export function Settings() {
  const toast = useToast();
  const org = useApi<Org>("/api/org");
  const factories = useApi<Factory[]>("/api/factories");
  const lines = useApi<Line[]>("/api/lines");
  const integ = useApi<Integration[]>("/api/integrations");
  const sys = useApi<SystemStatus>("/api/system/status");
  const parts = useApi<Part[]>("/api/parts");
  const causes = useApi<CauseCode[]>("/api/cause-codes");
  const [section, setSection] = useState<Section>("governance");
  const [limits, setLimits] = useState<Record<string, number> | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [lineOpen, setLineOpen] = useState(false);
  const [partOpen, setPartOpen] = useState(false);
  const [pq, setPq] = useState("");

  const run = async (key: string, fn: () => Promise<unknown>, msg: string) => {
    setBusy(key);
    try {
      await fn();
      toast.push(msg, "green");
    } catch (e) {
      toast.push(e instanceof ApiError ? e.message : String(e), "red");
    } finally {
      setBusy(null);
    }
  };

  if (!org.data) return org.error ? <Page><ErrorBox message={org.error} onRetry={org.reload} /></Page> : <PageSkeleton stats={0} rows={8} />;
  const lim = limits ?? org.data.settings.role_limits;
  const partRows = (parts.data ?? []).filter((p) => !pq || `${p.part_number} ${p.name} ${p.category}`.toLowerCase().includes(pq.toLowerCase()));

  return (
    <Page wide>
      <PageHeader title="Settings" subtitle={`${org.data.name} · spending limits, plant structure, catalogue and integrations`} />
      <div className="mb-6">
        <Segmented label="Settings section" value={section} onChange={setSection} options={[
          { value: "governance", label: "Limits & system" }, { value: "plant", label: "Plant" }, { value: "catalogue", label: "Catalogue" }, { value: "integrations", label: "Integrations & import" },
        ]} />
      </div>

      {section === "governance" && (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card title="Spending limits" icon={<Gauge className="size-4" />} subtitle="Enforced by the backend write gate. A purchase above the requester's limit is routed up the chain for approval.">
            <div className="divide-y divide-slate-100">
              {Object.entries(lim).map(([role, v]) => (
                <div key={role} className="flex items-center justify-between gap-3 py-3 first:pt-0">
                  <label htmlFor={`lim-${role}`} className="text-sm font-medium text-slate-800">{org.data!.role_labels[role] ?? role}</label>
                  <div className="flex items-center gap-3">
                    <span className="hidden text-xs text-slate-500 tabular-nums sm:inline">{inr(v)}</span>
                    <div className="relative">
                      <span className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-sm text-slate-400">₹</span>
                      <input id={`lim-${role}`} type="number" min={0} step={1000} className={cx(inputCls, "w-36! pl-7")} value={v} onChange={(e) => setLimits({ ...lim, [role]: Number(e.target.value) })} />
                    </div>
                  </div>
                </div>
              ))}
            </div>
            <div className="mt-4 flex items-center justify-end gap-2">
              {limits && <Button variant="ghost" onClick={() => setLimits(null)}>Discard</Button>}
              <Button variant="primary" loading={busy === "limits"} disabled={!limits}
                onClick={() => run("limits", async () => { await api.patch("/api/org", { role_limits: lim }); await org.reload(); setLimits(null); }, "Limits saved and audited")}>Save limits</Button>
            </div>
          </Card>

          <Card title="System & AI" icon={<Cpu className="size-4" />} subtitle="What is connected, and what is running on a development fallback">
            {!sys.data ? (sys.error ? <ErrorBox message={sys.error} onRetry={sys.reload} /> : <p className="text-sm text-slate-500">Checking…</p>) : (
              <ul className="space-y-4">
                <Status ok={sys.data.store_backend === "firestore"} label="Database" value={sys.data.store_backend === "firestore" ? "Google Cloud Firestore" : "Local document store (development fallback; set STORE_BACKEND=firestore)"} />
                <Status ok={sys.data.gemini.enabled && sys.data.gemini.verification.live_model_available !== false && sys.data.gemini.verification.text_model_available !== false}
                  label="Voice agent" value={sys.data.gemini.enabled
                    ? `Gemini via ${sys.data.gemini.via}: ${sys.data.gemini.live_model} (live) · ${sys.data.gemini.text_model} (text)${sys.data.gemini.verification.text_model_in_use && sys.data.gemini.verification.text_model_in_use !== sys.data.gemini.text_model ? ` → using fallback ${sys.data.gemini.verification.text_model_in_use}` : ""}${sys.data.gemini.verification.live_model_available === false ? ". The Live model failed to connect with these credentials." : ""}${sys.data.gemini.verification.text_model_available === false ? ". The text model failed with these credentials." : ""}`
                    : "Offline agent with browser speech. Set GEMINI_API_KEY, or GEMINI_USE_VERTEX with GCP_PROJECT, to enable Gemini Live."} />
                <Status ok={sys.data.google_chat} label="Google Chat approval cards" value={sys.data.google_chat ? "Webhook configured" : "Not configured. Approvals appear in the app."} />
                <Status ok={sys.data.bigquery_audit} label="BigQuery audit mirror" value={sys.data.bigquery_audit ? "Configured" : "Not configured. The audit trail is in the document store and Cloud Logging."} />
                <li className="flex flex-wrap items-center gap-1.5 border-t border-slate-100 pt-4 text-xs text-slate-500">Voice modes available: {sys.data.voice_modes.map((m) => <Badge key={m}>{m.replace(/_/g, " ")}</Badge>)}</li>
              </ul>
            )}
          </Card>
        </div>
      )}

      {section === "plant" && (
        <Card title="Factories & production lines" icon={<FactoryIcon className="size-4" />} subtitle="Line names should match what people say on the floor"
          actions={<Button size="sm" onClick={() => setLineOpen(true)}><Plus className="size-3.5" /> Add line</Button>}>
          {(factories.data ?? []).length === 0 ? <Empty compact title="No factory yet" hint="Add one in onboarding." /> : (
            <div className="space-y-6">
              {(factories.data ?? []).map((f) => {
                const ls = (lines.data ?? []).filter((l) => l.factory_id === f.id);
                return (
                  <div key={f.id}>
                    <p className="text-sm font-semibold text-slate-900">{f.name} <span className="font-normal text-slate-500">· {f.location} · {f.timezone}</span></p>
                    <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                      {ls.map((l) => (
                        <div key={l.id} className="rounded-lg px-3 py-2.5 ring-1 ring-inset ring-slate-200/80">
                          <p className="text-[13px] font-medium text-slate-900">{l.name}</p>
                          <p className="text-xs text-slate-500">{l.area ?? "No area set"}</p>
                        </div>
                      ))}
                      {ls.length === 0 && <p className="text-sm text-slate-500">No lines yet.</p>}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </Card>
      )}

      {section === "catalogue" && (
        <div className="space-y-6">
          <Card title="Spare-parts catalogue" icon={<Package className="size-4" />} subtitle={`${parts.data?.length ?? 0} parts with their suppliers and prices`}
            actions={<><SearchInput value={pq} onChange={setPq} placeholder="Search parts…" className="w-48" /><Button size="sm" onClick={() => setPartOpen(true)}><Plus className="size-3.5" /> Add part</Button></>} padded={false}>
            <div className="max-h-[420px] overflow-y-auto scrollbar-thin">
              <Table head={["Part", "Category", "Suppliers"]} empty={partRows.length === 0 && <Empty compact title="No parts" />}>
                {partRows.map((p) => (
                  <tr key={p.id}>
                    <td className="px-4 py-2.5"><span className="font-mono text-[13px] font-medium text-slate-900">{p.part_number}</span><span className="block text-xs text-slate-500">{p.name}</span></td>
                    <td className="px-4 py-2.5"><Badge>{p.category.replace(/_/g, " ")}</Badge></td>
                    <td className="px-4 py-2.5 text-xs text-slate-600">{p.suppliers.length ? p.suppliers.map((s) => `${s.name} ${inr(s.price)} · ${s.lead_time_days} d`).join("  ·  ") : "No supplier"}</td>
                  </tr>
                ))}
              </Table>
            </div>
          </Card>
          <Card title="Cause codes" icon={<ListChecks className="size-4" />} subtitle="The root-cause vocabulary. Every AI diagnosis is validated against these before it is recorded." padded={false}>
            <div className="max-h-[420px] overflow-y-auto scrollbar-thin">
              <Table head={["Code", "Name", "Category", "Applies to", "Recommended action"]}>
                {(causes.data ?? []).map((c) => (
                  <tr key={c.id}>
                    <td className="px-4 py-2.5 font-mono text-xs text-slate-700">{c.code}</td>
                    <td className="px-4 py-2.5 text-[13px] text-slate-900">{c.name}</td>
                    <td className="px-4 py-2.5 text-xs text-slate-600">{c.category}</td>
                    <td className="px-4 py-2.5 text-xs text-slate-500">{c.asset_types.join(", ") || "All"}</td>
                    <td className="px-4 py-2.5 text-xs text-slate-600">{c.recommended_action}</td>
                  </tr>
                ))}
              </Table>
            </div>
          </Card>
        </div>
      )}

      {section === "integrations" && (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card title="Integrations" icon={<Plug className="size-4" />} subtitle="Adapters to your systems of record">
            {integ.error && <ErrorBox message={integ.error} onRetry={integ.reload} />}
            <ul className="divide-y divide-slate-100">
              {(integ.data ?? []).map((i) => (
                <li key={i.id} className="flex items-center justify-between gap-3 py-3 first:pt-0">
                  <div className="min-w-0">
                    <p className="text-[13px] font-medium text-slate-900">{i.label}</p>
                    <Badge tone={i.mode === "development" ? "amber" : "green"} className="mt-1">{i.mode === "development" ? "Development adapter" : i.mode === "csv_import" ? "CSV import" : i.mode}</Badge>
                  </div>
                  <button type="button" role="switch" aria-checked={i.enabled} aria-label={`${i.label} ${i.enabled ? "enabled" : "disabled"}`} disabled={busy === i.kind}
                    onClick={() => run(i.kind, async () => { await api.patch(`/api/integrations/${i.kind}`, { enabled: !i.enabled, settings: {} }); await integ.reload(); }, `${i.label} ${i.enabled ? "disabled" : "enabled"}`)}
                    className={cx("relative inline-flex h-6 w-11 shrink-0 items-center rounded-full transition disabled:opacity-50", i.enabled ? "bg-brand-600" : "bg-slate-300")}>
                    <span className={cx("inline-block size-5 rounded-full bg-white shadow transition", i.enabled ? "translate-x-[22px]" : "translate-x-0.5")} />
                  </button>
                </li>
              ))}
            </ul>
            <p className="mt-4 rounded-lg bg-slate-50 p-3 text-xs leading-5 text-slate-600">CMMS and ERP run on clearly labelled development adapters, so no external system is contacted. The Tally import parses real CSV exports. See docs/INTEGRATIONS.md to connect real systems.</p>
          </Card>
          <ImportCard onDone={() => { void parts.reload(); }} />
        </div>
      )}

      <LineModal open={lineOpen} factories={factories.data ?? []} onClose={() => setLineOpen(false)} onDone={() => { void lines.reload(); toast.push("Line added", "green"); }} />
      <PartModal open={partOpen} onClose={() => setPartOpen(false)} onDone={() => { void parts.reload(); toast.push("Part added", "green"); }} />
    </Page>
  );
}

function Status({ ok, label, value }: { ok: boolean; label: string; value: string }) {
  return (
    <li className="flex gap-3">
      {ok ? <CheckCircle2 className="mt-0.5 size-5 shrink-0 text-ok-600" aria-label="Connected" /> : <CircleDashed className="mt-0.5 size-5 shrink-0 text-warn-500" aria-label="Fallback" />}
      <span className="min-w-0"><span className="block text-sm font-medium text-slate-900">{label}</span><span className="block text-[13px] leading-5 text-slate-500">{value}</span></span>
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
    <Card title="CSV import" icon={<Upload className="size-4" />} subtitle="Bulk-load master data. Every row is validated and audited.">
      <div className="flex flex-wrap gap-2">
        <select aria-label="What to import" className={cx(inputCls, "min-w-0 flex-1")} value={kind} onChange={(e) => setKind(e.target.value)}>
          <option value="tally">Inventory (Tally / Excel)</option><option value="assets">Machines</option><option value="parts">Spare parts</option><option value="users">Users</option>
        </select>
        <Button loading={busy} onClick={() => file.current?.click()}><Upload className="size-4" /> Choose CSV</Button>
        <input ref={file} type="file" accept=".csv,text/csv" hidden onChange={(e) => e.target.files?.[0] && void upload(e.target.files[0])} />
      </div>
      <p className="mt-2 text-xs leading-5 text-slate-500">Columns: <span className="font-mono">{hints[kind]}</span></p>
      {err && <div className="mt-3"><ErrorBox message={err} /></div>}
      {res && (
        <div className={cx("mt-3 rounded-lg p-3 text-sm ring-1 ring-inset", res.errors.length ? "bg-warn-50 ring-warn-200" : "bg-ok-50 ring-ok-200")}>
          <p className="font-medium text-slate-900">{res.created} created · {res.updated} updated · {res.errors.length} {res.errors.length === 1 ? "error" : "errors"}</p>
          {res.errors.slice(0, 6).map((e) => <p key={e} className="mt-1 text-xs text-bad-700">{e}</p>)}
        </div>
      )}
    </Card>
  );
}

function LineModal({ open, factories, onClose, onDone }: { open: boolean; factories: Factory[]; onClose: () => void; onDone: () => void }) {
  const [fid, setFid] = useState("");
  const [name, setName] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const save = async () => {
    setBusy(true);
    setErr(null);
    try {
      await api.post("/api/lines", { factory_id: fid || factories[0]?.id, name });
      setName("");
      onDone();
      onClose();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  return (
    <Modal open={open} onClose={onClose} title="Add a production line" icon={<FactoryIcon className="size-4" />}
      footer={<><Button onClick={onClose}>Cancel</Button><Button variant="primary" onClick={save} loading={busy} disabled={!name.trim()}>Add line</Button></>}>
      <div className="space-y-4">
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
  const [busy, setBusy] = useState(false);
  const save = async () => {
    setBusy(true);
    setErr(null);
    try {
      await api.post("/api/parts", { part_number: f.part_number, name: f.name, category: f.category,
        suppliers: f.supplier ? [{ name: f.supplier, price: Number(f.price), lead_time_days: Number(f.lead), type: f.type }] : [] });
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
    <Modal open={open} onClose={onClose} title="Add a spare part" icon={<Package className="size-4" />} wide
      footer={<><Button onClick={onClose}>Cancel</Button><Button variant="primary" onClick={save} loading={busy} disabled={!f.part_number || !f.name}>Add part</Button></>}>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Part number"><input className={inputCls} value={f.part_number} onChange={set("part_number")} /></Field>
        <Field label="Name"><input className={inputCls} value={f.name} onChange={set("name")} /></Field>
        <Field label="Category" hint="Links to cause codes, e.g. seal_kit, bearing, filter"><input className={inputCls} value={f.category} onChange={set("category")} /></Field>
        <Field label="Supplier"><input className={inputCls} value={f.supplier} onChange={set("supplier")} /></Field>
        <Field label="Price (₹)"><input type="number" className={inputCls} value={f.price} onChange={set("price")} /></Field>
        <Field label="Lead time (days)"><input type="number" className={inputCls} value={f.lead} onChange={set("lead")} /></Field>
      </div>
      {err && <div className="mt-4"><ErrorBox message={err} /></div>}
    </Modal>
  );
}
