import { ChevronDown, Link2, ListTree, Rows3, ScrollText, ShieldCheck, ShieldX, X } from "lucide-react";
import { Fragment, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Page } from "../components/Layout";
import { AuditGlyph, auditLink } from "../components/wo";
import { Avatar, Badge, Button, Card, cx, Empty, ErrorBox, PageHeader, PageSkeleton, SearchInput, Segmented, Table } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { dateTime, time } from "../lib/format";
import { useApi, useLiveEvents } from "../lib/hooks";
import type { AuditEvent } from "../lib/types";

const FAMILIES: { value: string; label: string; match: (a: string) => boolean }[] = [
  { value: "all", label: "All", match: () => true },
  { value: "workorder", label: "Work orders", match: (a) => a.startsWith("workorder") },
  { value: "decisions", label: "Proposals & approvals", match: (a) => a.startsWith("proposal") || a.startsWith("approval") },
  { value: "stock", label: "Stock & purchasing", match: (a) => a.startsWith("inventory") || a.startsWith("purchase") || a.startsWith("part") },
  { value: "admin", label: "Admin", match: (a) => /^(user|asset|line|factory|document|integration|baseline|handover|org|auth)/.test(a) },
];

function dayLabel(iso: string): string {
  const d = new Date(iso);
  const today = new Date();
  const y = new Date();
  y.setDate(today.getDate() - 1);
  if (d.toDateString() === today.toDateString()) return "Today";
  if (d.toDateString() === y.toDateString()) return "Yesterday";
  return d.toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "long" });
}

function Details({ e }: { e: AuditEvent }) {
  return (
    <div className="space-y-2">
      {Object.keys(e.details ?? {}).length > 0 && (
        <pre className="overflow-x-auto whitespace-pre-wrap rounded-lg bg-slate-50 p-3 font-mono text-[11px] leading-4 text-slate-600 ring-1 ring-inset ring-slate-200/80">{JSON.stringify(e.details, null, 2)}</pre>
      )}
      <p className="flex flex-wrap items-center gap-x-2 gap-y-1 font-mono text-[10px] text-slate-500">
        <Link2 className="size-3" aria-hidden /> <span>#{e.seq}</span>
        <span title={e.hash}>hash {e.hash.slice(0, 16)}…</span>
        <span className="text-slate-400">←</span>
        <span title={e.prev_hash}>prev {e.prev_hash.slice(0, 16)}…</span>
        <span className="font-sans text-slate-400">· {e.entity_type} {e.entity_id}</span>
      </p>
    </div>
  );
}

export function Audit() {
  const [params, setParams] = useSearchParams();
  const wo = params.get("work_order_id");
  const list = useApi<AuditEvent[]>(`/api/audit?limit=500${wo ? `&work_order_id=${wo}` : ""}`);
  useLiveEvents(() => void list.reload());
  const [verify, setVerify] = useState<{ valid: boolean; checked: number; error?: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [fam, setFam] = useState("all");
  const [q, setQ] = useState("");
  const [view, setView] = useState<"timeline" | "ledger">("timeline");

  const check = async () => {
    setBusy(true);
    setErr(null);
    try {
      setVerify(await api.get("/api/audit/verify"));
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  const all = list.data ?? [];
  const rows = useMemo(() => {
    const m = FAMILIES.find((f) => f.value === fam)!.match;
    const needle = q.trim().toLowerCase();
    return all.filter((e) => m(e.action) && (!needle || `${e.summary} ${e.actor_name} ${e.action}`.toLowerCase().includes(needle)));
  }, [all, fam, q]);
  const days = useMemo(() => {
    const g: { day: string; items: AuditEvent[] }[] = [];
    for (const e of rows) {
      const d = dayLabel(e.at);
      if (g[g.length - 1]?.day !== d) g.push({ day: d, items: [] });
      g[g.length - 1].items.push(e);
    }
    return g;
  }, [rows]);
  const woNumber = wo ? all.find((e) => e.work_order_id === wo && /WO-/.test(e.summary))?.summary.match(/WO-[\w-]+/)?.[0] : null;

  return (
    <Page>
      <PageHeader title="Audit trail" subtitle="Append-only and hash-chained. Every proposal, confirmation, approval and commit, with who did it and when."
        actions={<Button onClick={check} loading={busy}><ShieldCheck className="size-4" /> Verify integrity</Button>} />

      {wo && (
        <div className="mb-4 flex items-center gap-2">
          <Badge tone="blue">Work order {woNumber ?? wo}</Badge>
          <Link to={`/work-orders/${wo}`} className="text-[13px] font-medium text-brand-700 hover:underline">Open work order</Link>
          <button type="button" onClick={() => setParams({})} className="ml-1 inline-flex items-center gap-1 text-[13px] text-slate-500 hover:text-slate-900"><X className="size-3.5" /> Show all events</button>
        </div>
      )}
      {err && <div className="mb-4"><ErrorBox message={err} /></div>}
      {verify && (
        <div role="status" className={cx("mb-4 flex items-start gap-3 rounded-xl border p-4 text-sm animate-fade-up",
          verify.valid ? "border-ok-200 bg-ok-50 text-ok-900" : "border-bad-200 bg-bad-50 text-bad-900")}>
          {verify.valid ? <ShieldCheck className="mt-0.5 size-5 shrink-0 text-ok-600" /> : <ShieldX className="mt-0.5 size-5 shrink-0 text-bad-600" />}
          <div>
            <p className="font-semibold">{verify.valid ? "Chain intact" : "Integrity failure"}</p>
            <p className="mt-0.5">{verify.valid ? `${verify.checked} events re-hashed in order. No gaps, no edits, no deletions.` : verify.error}</p>
          </div>
        </div>
      )}

      <div className="mb-4 flex flex-col gap-3 lg:flex-row lg:items-center">
        <Segmented label="Event type" value={fam} onChange={setFam} options={FAMILIES.map((f) => ({ value: f.value, label: f.label }))} />
        <div className="flex flex-1 items-center gap-2 lg:justify-end">
          <SearchInput value={q} onChange={setQ} placeholder="Search summary or person…" className="w-full lg:w-72" />
          <div className="flex rounded-lg bg-slate-100/80 p-0.5 ring-1 ring-inset ring-slate-200/70" role="group" aria-label="View">
            {([["timeline", ListTree, "Timeline"], ["ledger", Rows3, "Ledger"]] as const).map(([v, Icon, l]) => (
              <button key={v} type="button" onClick={() => setView(v)} aria-pressed={view === v} title={l}
                className={cx("flex h-8 items-center gap-1.5 rounded-md px-2.5 text-[13px] font-medium transition", view === v ? "bg-white text-slate-900 shadow-[0_1px_2px_rgb(16_27_53/0.08)]" : "text-slate-500 hover:text-slate-900")}>
                <Icon className="size-4" /><span className="hidden sm:inline">{l}</span>
              </button>
            ))}
          </div>
        </div>
      </div>

      {list.error && <div className="mb-4"><ErrorBox message={list.error} onRetry={list.reload} /></div>}
      {list.loading && !list.data ? <PageSkeleton stats={0} rows={10} /> : rows.length === 0 ? (
        <Card><Empty icon={<ScrollText />} title="No events" hint={all.length ? "Nothing matches this filter." : "Events appear as soon as anything is recorded."} /></Card>
      ) : view === "timeline" ? (
        <div className="space-y-6">
          {days.map((g) => (
            <section key={g.day}>
              <h2 className="sticky top-0 z-10 -mx-1 mb-2 bg-canvas/95 px-1 py-1.5 text-xs font-semibold uppercase tracking-[0.08em] text-slate-500 backdrop-blur">{g.day}</h2>
              <Card padded={false}>
                <ol className="divide-y divide-slate-100">
                  {g.items.map((e) => {
                    const to = auditLink(e);
                    const isOpen = open === e.id;
                    return (
                      <li key={e.id}>
                        <div className="flex gap-3 px-4 py-3 sm:px-6">
                          <AuditGlyph action={e.action} />
                          <div className="min-w-0 flex-1">
                            <p className="text-sm leading-5 text-slate-800">{e.summary}</p>
                            <p className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-slate-500">
                              <span className="flex items-center gap-1.5"><Avatar name={e.actor_name} size="xs" /> {e.actor_name}</span>
                              <span className="capitalize">{e.actor_role.replace(/_/g, " ")}</span>
                              <span className="tabular-nums">{time(e.at)}</span>
                              <span className="font-mono text-[11px] text-slate-400">{e.action}</span>
                              {to && <Link to={to} className="font-medium text-brand-700 hover:underline">Open</Link>}
                            </p>
                            {isOpen && <div className="mt-3"><Details e={e} /></div>}
                          </div>
                          <button type="button" onClick={() => setOpen(isOpen ? null : e.id)} aria-expanded={isOpen} aria-label={isOpen ? "Hide details" : "Show details and hash"}
                            className="flex size-8 shrink-0 items-center justify-center rounded-lg text-slate-400 hover:bg-slate-100 hover:text-slate-700">
                            <ChevronDown className={cx("size-4 transition", isOpen && "rotate-180")} />
                          </button>
                        </div>
                      </li>
                    );
                  })}
                </ol>
              </Card>
            </section>
          ))}
        </div>
      ) : (
        <Card padded={false}>
          <Table head={["#", "Time", "Actor", "Action", "Summary", ""]}>
            {rows.map((e) => (
              <Fragment key={e.id}>
                <tr className="cursor-pointer transition hover:bg-slate-50/80" onClick={() => setOpen(open === e.id ? null : e.id)}>
                  <td className="px-4 py-2.5 font-mono text-xs text-slate-400">{e.seq}</td>
                  <td className="whitespace-nowrap px-4 py-2.5 text-xs text-slate-500">{dateTime(e.at)}</td>
                  <td className="whitespace-nowrap px-4 py-2.5 text-[13px]">{e.actor_name}<span className="block text-xs capitalize text-slate-500">{e.actor_role.replace(/_/g, " ")}</span></td>
                  <td className="px-4 py-2.5"><span className="font-mono text-[11px] text-slate-600">{e.action}</span></td>
                  <td className="px-4 py-2.5 text-[13px] text-slate-700">{e.summary}</td>
                  <td className="px-4 py-2.5 text-right">{auditLink(e) && <Link onClick={(ev) => ev.stopPropagation()} to={auditLink(e)!} className="text-xs font-medium text-brand-700 hover:underline">Open</Link>}</td>
                </tr>
                {open === e.id && <tr><td colSpan={6} className="bg-slate-50/50 px-6 py-3"><Details e={e} /></td></tr>}
              </Fragment>
            ))}
          </Table>
        </Card>
      )}
      {rows.length > 0 && <p className="mt-4 text-center text-xs text-slate-500">Showing {rows.length} of the latest {all.length} events</p>}
    </Page>
  );
}
