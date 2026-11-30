import { BookOpen, Search, ShieldAlert, Upload } from "lucide-react";
import { useRef, useState } from "react";
import { Page } from "../components/Layout";
import { Badge, Button, Card, ErrorBox, Field, inputCls, Loading, PageHeader, Stat, Table, Toast } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { dateTime } from "../lib/format";
import { useApi } from "../lib/hooks";
import type { Asset, DocSearchResult, DocumentLibrary, LibraryDoc } from "../lib/types";

const STATUS_TONE: Record<LibraryDoc["status"], "green" | "amber" | "red" | "slate"> = { ready: "green", ingesting: "amber", failed: "red", withdrawn: "slate" };

export function Documents() {
  const { can } = useAuth();
  const lib = useApi<DocumentLibrary>("/api/documents/library");
  const [toast, setToast] = useState<string | null>(null);
  const withdraw = async (d: LibraryDoc) => {
    const reason = window.prompt(`Withdraw "${d.title}"? It will no longer be used by the agent. Reason:`);
    if (reason === null) return;
    await api.post(`/api/documents/library/${d.id}/withdraw`, { reason });
    setToast("Document withdrawn");
    void lib.reload();
  };
  return (
    <Page>
      <PageHeader title="Manuals & SOPs" subtitle="The OEM manuals and plant SOPs the agent cites. Uploaded documents replace the demo samples machine by machine." />
      {lib.error && <ErrorBox message={lib.error} onRetry={lib.reload} />}
      {!lib.data ? <Loading /> : (
        <>
          <div className="mb-6 grid grid-cols-2 gap-4 md:grid-cols-4">
            <Stat label="Documents uploaded" value={lib.data.documents.filter((d) => d.status === "ready").length} />
            <Stat label="Machines with OEM manual" value={`${lib.data.coverage.with_oem_manual} / ${lib.data.coverage.assets}`}
              tone={lib.data.coverage.with_oem_manual === lib.data.coverage.assets ? "green" : "amber"} />
            <Stat label="Demo sample sections" value={lib.data.sample_sections} hint="used only where no real document exists" tone={lib.data.sample_sections ? "amber" : undefined} />
            <Stat label="Safety sections" value={lib.data.documents.reduce((s, d) => s + (d.status === "ready" ? d.safety_sections : 0), 0)} hint="WARNING / LOTO / isolate" />
          </div>
          {lib.data.coverage.missing_codes.length > 0 && (
            <div className="mb-6 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
              <p className="font-medium">No OEM manual uploaded yet for: <span className="font-mono">{lib.data.coverage.missing_codes.join(", ")}</span></p>
              <p className="mt-1 text-xs">For these machines the agent can only read the demo sample texts ({lib.data.sample_titles.join("; ")}). It tells the technician so when it uses them.</p>
            </div>
          )}
          <div className="grid gap-6 xl:grid-cols-3">
            <div className="space-y-6 xl:col-span-2">
              <Card title="Library" subtitle="Every upload is hashed, split into sections with page numbers, and audited" padded={false}>
                <Table head={["Document", "Applies to", "Pages · sections", "Status", ""]}
                  empty={lib.data.documents.length === 0 ? <p className="p-6 text-center text-sm text-slate-500">No documents uploaded yet.</p> : undefined}>
                  {lib.data.documents.map((d) => (
                    <tr key={d.id} className="align-top hover:bg-slate-50">
                      <td className="px-4 py-2.5">
                        <p className="font-medium text-slate-900">{d.title}{d.revision && <span className="text-slate-500"> · rev. {d.revision}</span>}</p>
                        <p className="text-xs text-slate-500">{d.doc_type === "manual" ? "OEM manual" : "Plant SOP"} · {d.filename} · {d.uploaded_by_name}, {dateTime(d.uploaded_at)}</p>
                        {d.part_numbers.length > 0 && <p className="mt-0.5 text-xs text-slate-500">Parts mentioned: <span className="font-mono">{d.part_numbers.join(", ")}</span></p>}
                      </td>
                      <td className="px-4 py-2.5 text-xs text-slate-600">
                        {d.asset_codes.length ? <span className="font-mono">{d.asset_codes.join(", ")}</span> : d.model ? `${d.make} ${d.model}` : d.asset_types.length ? d.asset_types.join(", ") : "all machines"}
                      </td>
                      <td className="px-4 py-2.5 tabular text-slate-600">{d.pages} · {d.sections}{d.safety_sections > 0 && <span className="ml-1 inline-flex items-center text-amber-700"><ShieldAlert className="mr-0.5 size-3" />{d.safety_sections}</span>}</td>
                      <td className="px-4 py-2.5"><Badge tone={STATUS_TONE[d.status]}>{d.status}</Badge></td>
                      <td className="px-4 py-2.5 text-right">{can("admin.manage") && d.status === "ready" && <button className="text-xs text-slate-500 hover:text-rose-600" onClick={() => void withdraw(d)}>Withdraw</button>}</td>
                    </tr>
                  ))}
                </Table>
              </Card>
              <SearchCard />
            </div>
            {can("admin.manage") && <UploadCard onDone={() => { setToast("Document ingested"); void lib.reload(); }} />}
          </div>
        </>
      )}
      {toast && <Toast message={toast} onClose={() => setToast(null)} />}
    </Page>
  );
}

function UploadCard({ onDone }: { onDone: () => void }) {
  const assets = useApi<Asset[]>("/api/assets");
  const file = useRef<HTMLInputElement | null>(null);
  const [f, setF] = useState({ title: "", doc_type: "manual", make: "", model: "", revision: "", asset_codes: "", language: "en" });
  const [picked, setPicked] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  const models = [...new Set((assets.data ?? []).filter((a) => a.model).map((a) => `${a.make}|${a.model}`))];
  const submit = async () => {
    if (!picked) return;
    setBusy(true);
    setErr(null);
    try {
      await api.upload("/api/documents/upload", picked, { ...f, title: f.title || picked.name.replace(/\.[^.]+$/, "") });
      setPicked(null);
      setF({ ...f, title: "", revision: "", asset_codes: "" });
      if (file.current) file.current.value = "";
      onDone();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  return (
    <Card title="Upload a manual or SOP" subtitle="PDF with a text layer, .txt or .md (scanned PDFs need OCR first)">
      <div className="space-y-3">
        <Button className="w-full" onClick={() => file.current?.click()}><Upload className="size-4" /> {picked ? picked.name : "Choose file…"}</Button>
        <input ref={file} type="file" accept=".pdf,.txt,.md,application/pdf,text/plain" hidden onChange={(e) => setPicked(e.target.files?.[0] ?? null)} />
        <Field label="Title"><input className={inputCls} value={f.title} onChange={set("title")} placeholder="e.g. BP-250 Operation & Maintenance Manual" /></Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Type">
            <select className={inputCls} value={f.doc_type} onChange={set("doc_type")}><option value="manual">OEM manual</option><option value="sop">Plant SOP</option></select>
          </Field>
          <Field label="Revision"><input className={inputCls} value={f.revision} onChange={set("revision")} placeholder="R3 / 2024-06" /></Field>
        </div>
        <Field label="Machine model" hint="Applies to every machine of this make and model">
          <select className={inputCls} value={`${f.make}|${f.model}`} onChange={(e) => { const [make, model] = e.target.value.split("|"); setF({ ...f, make, model }); }}>
            <option value="|">— any model —</option>
            {models.map((m) => <option key={m} value={m}>{m.replace("|", " ")}</option>)}
          </select>
        </Field>
        <Field label="Or specific machine codes" hint="Comma separated, e.g. PR-250. Most specific tag wins."><input className={inputCls} value={f.asset_codes} onChange={set("asset_codes")} /></Field>
        {err && <ErrorBox message={err} />}
        <Button variant="primary" className="w-full" loading={busy} disabled={!picked} onClick={() => void submit()}>Ingest document</Button>
      </div>
    </Card>
  );
}

function SearchCard() {
  const assets = useApi<Asset[]>("/api/assets");
  const [q, setQ] = useState("pressure drop");
  const [asset, setAsset] = useState("");
  const [res, setRes] = useState<{ results: DocSearchResult[]; message: string | null } | null>(null);
  const run = async () => setRes(await api.get(`/api/documents/search?q=${encodeURIComponent(q)}${asset ? `&asset_id=${asset}` : ""}`));
  return (
    <Card title="Test retrieval" subtitle="Exactly what the agent's search_manuals tool returns, with citations">
      <form className="flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); void run(); }}>
        <input className={`${inputCls} min-w-48 flex-1`} value={q} onChange={(e) => setQ(e.target.value)} placeholder="Symptom, e.g. belt slip" />
        <select className={`${inputCls} w-48`} value={asset} onChange={(e) => setAsset(e.target.value)}>
          <option value="">All machines</option>
          {(assets.data ?? []).map((a) => <option key={a.id} value={a.id}>{a.code} · {a.name}</option>)}
        </select>
        <Button type="submit"><Search className="size-4" /> Search</Button>
      </form>
      {res && (
        <div className="mt-4 space-y-3">
          {res.results.length === 0 && <p className="text-sm text-slate-500">{res.message}</p>}
          {res.results.map((r) => (
            <div key={r.id} className="rounded-lg border border-slate-200 p-3">
              <p className="flex flex-wrap items-center gap-2 text-xs font-medium text-slate-700">
                <BookOpen className="size-3.5" /> {r.citation}
                {r.sample ? <Badge tone="amber">demo sample</Badge> : <Badge tone="green">{r.provenance === "plant_sop" ? "plant SOP" : "OEM manual"}</Badge>}
                {r.safety && <Badge tone="red">safety</Badge>}
              </p>
              <p className="mt-1.5 whitespace-pre-line text-sm text-slate-600">{r.content.length > 600 ? `${r.content.slice(0, 600)}…` : r.content}</p>
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}
