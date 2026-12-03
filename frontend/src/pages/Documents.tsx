import { AlertTriangle, BookOpen, FileText, Library, Search, ShieldAlert, Upload } from "lucide-react";
import { useRef, useState } from "react";
import { Page } from "../components/Layout";
import { useToast } from "../components/toast";
import { Badge, Button, Card, cx, Empty, ErrorBox, Field, inputCls, Modal, PageHeader, PageSkeleton, Stat, Table, textareaCls } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { dateTime } from "../lib/format";
import { useApi } from "../lib/hooks";
import type { Asset, DocSearchResult, DocumentLibrary, LibraryDoc } from "../lib/types";

const STATUS_TONE: Record<LibraryDoc["status"], "green" | "amber" | "red" | "slate"> = { ready: "green", ingesting: "amber", failed: "red", withdrawn: "slate" };
const STATUS_LABEL: Record<LibraryDoc["status"], string> = { ready: "Ready", ingesting: "Ingesting", failed: "Failed", withdrawn: "Withdrawn" };

export function Documents() {
  const { can } = useAuth();
  const toast = useToast();
  const lib = useApi<DocumentLibrary>("/api/documents/library");
  const [withdrawing, setWithdrawing] = useState<LibraryDoc | null>(null);
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const withdraw = async () => {
    if (!withdrawing) return;
    setBusy(true);
    setErr(null);
    try {
      await api.post(`/api/documents/library/${withdrawing.id}/withdraw`, { reason });
      toast.push(`“${withdrawing.title}” withdrawn. The agent no longer cites it.`, "green");
      setWithdrawing(null);
      void lib.reload();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  const ready = lib.data?.documents.filter((d) => d.status === "ready") ?? [];
  return (
    <Page wide>
      <PageHeader title="Manuals & SOPs" subtitle="The OEM manuals and plant SOPs the agent cites, with page numbers. Uploaded documents replace the demo samples machine by machine." />
      {lib.error && <div className="mb-4"><ErrorBox message={lib.error} onRetry={lib.reload} /></div>}
      {!lib.data ? (!lib.error && <PageSkeleton stats={4} rows={6} />) : (
        <>
          <div className="mb-6 grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
            <Stat label="Documents in use" value={ready.length} icon={<Library />} />
            <Stat label="Machines with an OEM manual" value={`${lib.data.coverage.with_oem_manual} of ${lib.data.coverage.assets}`} icon={<BookOpen />}
              tone={lib.data.coverage.with_oem_manual === lib.data.coverage.assets ? "green" : "amber"} />
            <Stat label="Demo sample sections" value={lib.data.sample_sections} icon={<FileText />} hint="Used only where no real document exists" tone={lib.data.sample_sections ? "amber" : undefined} />
            <Stat label="Safety sections" value={ready.reduce((s, d) => s + d.safety_sections, 0)} icon={<ShieldAlert />} hint="WARNING, LOTO, isolate" />
          </div>
          {lib.data.coverage.missing_codes.length > 0 && (
            <div className="mb-6 flex gap-3 rounded-xl border border-warn-200 bg-warn-50 p-4 text-sm text-warn-900">
              <AlertTriangle className="mt-0.5 size-4 shrink-0 text-warn-600" aria-hidden />
              <div>
                <p className="font-medium">No OEM manual yet for <span className="font-mono">{lib.data.coverage.missing_codes.join(", ")}</span></p>
                <p className="mt-1 text-[13px] leading-5">For these machines the agent can only read the demo sample texts ({lib.data.sample_titles.join("; ")}) and says so when it uses them.</p>
              </div>
            </div>
          )}
          <div className="grid gap-6 xl:grid-cols-3">
            <div className="min-w-0 space-y-6 xl:col-span-2">
              <Card title="Library" subtitle="Every upload is hashed, split into sections with page numbers, and audited" padded={false}>
                {lib.data.documents.length === 0 ? <Empty compact icon={<Library />} title="No documents uploaded yet" hint={can("admin.manage") ? "Upload the first OEM manual on the right." : "An administrator uploads manuals and SOPs."} /> : (
                  <Table head={["Document", "Applies to", "Pages · sections", "Status", ""]}>
                    {lib.data.documents.map((d) => (
                      <tr key={d.id} className={cx("align-top transition hover:bg-slate-50/80", d.status === "withdrawn" && "opacity-60")}>
                        <td className="px-4 py-3">
                          <p className="text-[13px] font-medium text-slate-900">{d.title}{d.revision && <span className="font-normal text-slate-500"> · rev. {d.revision}</span>}</p>
                          <p className="text-xs text-slate-500">{d.doc_type === "manual" ? "OEM manual" : "Plant SOP"} · {d.filename} · {d.uploaded_by_name}, {dateTime(d.uploaded_at)}</p>
                          {d.part_numbers.length > 0 && <p className="mt-0.5 text-xs text-slate-500">Parts mentioned: <span className="font-mono">{d.part_numbers.slice(0, 6).join(", ")}{d.part_numbers.length > 6 ? "…" : ""}</span></p>}
                        </td>
                        <td className="px-4 py-3 text-xs text-slate-600">
                          {d.asset_codes.length ? <span className="font-mono">{d.asset_codes.join(", ")}</span> : d.model ? `${d.make} ${d.model}` : d.asset_types.length ? d.asset_types.join(", ") : "All machines"}
                        </td>
                        <td className="whitespace-nowrap px-4 py-3 text-[13px] text-slate-600 tabular-nums">
                          {d.pages} · {d.sections}
                          {d.safety_sections > 0 && <span className="ml-1.5 inline-flex items-center gap-0.5 text-bad-700" title="Safety sections"><ShieldAlert className="size-3" />{d.safety_sections}</span>}
                        </td>
                        <td className="px-4 py-3"><Badge dot tone={STATUS_TONE[d.status]}>{STATUS_LABEL[d.status]}</Badge></td>
                        <td className="px-4 py-3 text-right">
                          {can("admin.manage") && d.status === "ready" && <Button size="xs" variant="ghost" className="text-slate-500 hover:text-bad-700" onClick={() => { setWithdrawing(d); setReason(""); setErr(null); }}>Withdraw</Button>}
                        </td>
                      </tr>
                    ))}
                  </Table>
                )}
              </Card>
              <SearchCard />
            </div>
            {can("admin.manage") && <UploadCard onDone={() => { toast.push("Document ingested and ready for the agent", "green"); void lib.reload(); }} />}
          </div>
        </>
      )}
      <Modal open={!!withdrawing} onClose={() => setWithdrawing(null)} title="Withdraw this document?" icon={<BookOpen className="size-4" />}
        description={withdrawing ? `“${withdrawing.title}” stops being used by the agent. The file and its audit history are kept.` : undefined}
        footer={<><Button onClick={() => setWithdrawing(null)}>Cancel</Button><Button variant="danger" loading={busy} onClick={() => void withdraw()}>Withdraw</Button></>}>
        <Field label="Reason" hint="Recorded in the audit trail."><textarea className={textareaCls} value={reason} onChange={(e) => setReason(e.target.value)} placeholder="e.g. Superseded by revision R4" /></Field>
        {err && <div className="mt-3"><ErrorBox message={err} /></div>}
      </Modal>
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
    <Card title="Upload a manual or SOP" subtitle="PDF with a text layer, .txt or .md. Scanned PDFs need OCR first." icon={<Upload className="size-4" />}>
      <div className="space-y-4">
        <button type="button" onClick={() => file.current?.click()}
          className={cx("flex w-full flex-col items-center justify-center gap-1.5 rounded-xl border-2 border-dashed px-4 py-6 text-center transition",
            picked ? "border-brand-300 bg-brand-50/50" : "border-slate-200 hover:border-slate-300 hover:bg-slate-50")}>
          <Upload className={cx("size-5", picked ? "text-brand-600" : "text-slate-400")} aria-hidden />
          <span className="max-w-full truncate text-sm font-medium text-slate-800">{picked ? picked.name : "Choose a file"}</span>
          <span className="text-xs text-slate-500">{picked ? `${(picked.size / 1024 / 1024).toFixed(1)} MB · click to change` : "PDF, TXT or MD"}</span>
        </button>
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
            <option value="|">Any model</option>
            {models.map((m) => <option key={m} value={m}>{m.replace("|", " ")}</option>)}
          </select>
        </Field>
        <Field label="Or specific machine codes" hint="Comma separated, e.g. PR-250. The most specific tag wins."><input className={inputCls} value={f.asset_codes} onChange={set("asset_codes")} /></Field>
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
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [res, setRes] = useState<{ results: DocSearchResult[]; message: string | null } | null>(null);
  const run = async () => {
    setBusy(true);
    setErr(null);
    try {
      setRes(await api.get(`/api/documents/search?q=${encodeURIComponent(q)}${asset ? `&asset_id=${asset}` : ""}`));
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  return (
    <Card title="Test retrieval" subtitle="Exactly what the agent's search_manuals tool returns, with citations" icon={<Search className="size-4" />}>
      <form className="flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); void run(); }}>
        <input className={cx(inputCls, "min-w-48 flex-1")} value={q} onChange={(e) => setQ(e.target.value)} placeholder="Symptom, e.g. belt slip" aria-label="Symptom" />
        <select className={cx(inputCls, "w-full sm:w-56")} value={asset} onChange={(e) => setAsset(e.target.value)} aria-label="Machine">
          <option value="">All machines</option>
          {(assets.data ?? []).map((a) => <option key={a.id} value={a.id}>{a.code} · {a.name}</option>)}
        </select>
        <Button type="submit" loading={busy}><Search className="size-4" /> Search</Button>
      </form>
      {err && <div className="mt-3"><ErrorBox message={err} /></div>}
      {res && (
        <div className="mt-4 space-y-3">
          {res.results.length === 0 && <p className="text-sm text-slate-500">{res.message ?? "No matching sections."}</p>}
          {res.results.map((r) => (
            <div key={r.id} className="rounded-lg border border-slate-200/80 p-3.5">
              <p className="flex flex-wrap items-center gap-2 text-xs font-medium text-slate-700">
                <BookOpen className="size-3.5" /> {r.citation}
                {r.sample ? <Badge tone="amber">Demo sample</Badge> : <Badge tone="green">{r.provenance === "plant_sop" ? "Plant SOP" : "OEM manual"}</Badge>}
                {r.safety && <Badge tone="red">Safety</Badge>}
              </p>
              <p className="mt-1.5 whitespace-pre-line text-[13px] leading-6 text-slate-600">{r.content.length > 600 ? `${r.content.slice(0, 600)}…` : r.content}</p>
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}
