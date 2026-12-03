import { AlertTriangle, Boxes, CalendarClock, ClipboardCheck, Flag, Package, PackageX, ShoppingCart, Truck } from "lucide-react";
import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Page } from "../components/Layout";
import { useToast } from "../components/toast";
import { Badge, Button, Card, cx, Empty, ErrorBox, Field, inputCls, Meter, Modal, PageHeader, PageSkeleton, SearchInput, Segmented, Stat, Table } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { ago, inr } from "../lib/format";
import { useApi, useLiveEvents } from "../lib/hooks";
import type { InventoryRow, PurchaseRequest } from "../lib/types";

type Filter = "all" | "low" | "out" | "mismatch" | "stale";
const STALE_DAYS = 30;

function daysSince(iso: string | null): number | null {
  return iso ? Math.floor((Date.now() - new Date(iso).getTime()) / 86400000) : null;
}

function health(r: InventoryRow): { tone: "red" | "amber" | "green"; label: string } {
  if (r.available <= 0) return { tone: "red", label: "Out of stock" };
  if (r.below_reorder) return { tone: "amber", label: "Below reorder" };
  return { tone: "green", label: "Healthy" };
}

export function Inventory() {
  const { can } = useAuth();
  const toast = useToast();
  const list = useApi<InventoryRow[]>("/api/inventory");
  const prs = useApi<PurchaseRequest[]>(can("purchase.read") ? "/api/purchase-requests" : null);
  useLiveEvents((e) => {
    if (e.type.startsWith("inventory") || e.type.startsWith("workorder")) void list.reload();
    if (e.type.startsWith("approval") || e.type.startsWith("workorder")) void prs.reload();
  });
  const [q, setQ] = useState("");
  const [f, setF] = useState<Filter>("all");
  const [cat, setCat] = useState("");
  const [flag, setFlag] = useState<InventoryRow | null>(null);
  const [recount, setRecount] = useState<InventoryRow | null>(null);
  const [qty, setQty] = useState(0);
  const [note, setNote] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const data = list.data ?? [];
  const onOrder = useMemo(() => {
    const m = new Map<string, PurchaseRequest[]>();
    for (const p of prs.data ?? []) if (p.status === "approved" || p.status === "ordered") m.set(p.part_number, [...(m.get(p.part_number) ?? []), p]);
    return m;
  }, [prs.data]);
  const isStale = (r: InventoryRow) => { const d = daysSince(r.last_counted_at); return d == null || d > STALE_DAYS; };
  const counts = {
    all: data.length,
    low: data.filter((r) => r.below_reorder && r.available > 0).length,
    out: data.filter((r) => r.available <= 0).length,
    mismatch: data.filter((r) => r.mismatch_flag).length,
    stale: data.filter(isStale).length,
  };
  const cats = [...new Set(data.map((r) => r.category).filter(Boolean))].sort();
  const rows = data.filter((r) =>
    (f === "all" || (f === "low" && r.below_reorder && r.available > 0) || (f === "out" && r.available <= 0) || (f === "mismatch" && r.mismatch_flag) || (f === "stale" && isStale(r)))
    && (!cat || r.category === cat)
    && (!q || `${r.part_number} ${r.part_name} ${r.location}`.toLowerCase().includes(q.toLowerCase())));

  const act = async <R,>(fn: () => Promise<R>, msg: string | ((r: R) => string)) => {
    setBusy(true);
    setErr(null);
    try {
      const r = await fn();
      setFlag(null);
      setRecount(null);
      toast.push(typeof msg === "string" ? msg : msg(r), "green");
      await list.reload();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  const openFlag = (r: InventoryRow) => { setFlag(r); setQty(0); setNote(""); setErr(null); };
  const openRecount = (r: InventoryRow) => { setRecount(r); setQty(r.physical_count ?? r.on_hand); setNote(""); setErr(null); };

  const actions = (r: InventoryRow) => (
    <div className="flex justify-end gap-1">
      {can("inventory.flag") && <Button size="xs" variant="ghost" onClick={() => openFlag(r)}><Flag className="size-3.5" /> Mismatch</Button>}
      {can("inventory.manage") && <Button size="xs" variant="ghost" onClick={() => openRecount(r)}><ClipboardCheck className="size-3.5" /> Recount</Button>}
    </div>
  );
  const orderNote = (r: InventoryRow) => {
    const o = onOrder.get(r.part_number);
    if (!o?.length) return null;
    return (
      <Link to="/purchase-requests" className="mt-1 inline-flex items-center gap-1 text-xs font-medium text-brand-700 hover:underline">
        <Truck className="size-3.5" /> {o.reduce((s, p) => s + p.quantity, 0)} on order · {o.map((p) => p.number).join(", ")}
      </Link>
    );
  };

  return (
    <Page wide>
      <PageHeader title="Spare parts" subtitle="Stock by bin with the date it was last counted. The agent warns technicians when a count is old or disputed."
        actions={can("purchase.read") && <Link to="/purchase-requests"><Button><ShoppingCart className="size-4" /> Purchase requests</Button></Link>} />

      <div className="mb-6 grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
        <Stat label="Stock lines" value={data.length} icon={<Boxes />} hint={`${cats.length} categories`} />
        <Stat label="Out of stock" value={counts.out} tone={counts.out ? "red" : undefined} icon={<PackageX />} hint={`${counts.low} more below reorder level`} />
        <Stat label="Count disputed" value={counts.mismatch} tone={counts.mismatch ? "amber" : undefined} icon={<AlertTriangle />} hint="Bin differs from the system" />
        <Stat label={`Not counted in ${STALE_DAYS} days`} value={counts.stale} icon={<CalendarClock />} hint="The agent flags these when quoting stock" />
      </div>

      <div className="mb-4 flex flex-col gap-3 xl:flex-row xl:items-center">
        <Segmented label="Stock status" value={f} onChange={setF} options={[
          { value: "all", label: "All", count: counts.all }, { value: "out", label: "Out", count: counts.out }, { value: "low", label: "Low", count: counts.low },
          { value: "mismatch", label: "Mismatch", count: counts.mismatch }, { value: "stale", label: "Stale count", count: counts.stale },
        ]} />
        <div className="flex flex-1 flex-wrap items-center gap-2 xl:justify-end">
          <SearchInput value={q} onChange={setQ} placeholder="Search part, name or bin…" className="w-full sm:w-72" />
          {cats.length > 1 && (
            <select aria-label="Category" value={cat} onChange={(e) => setCat(e.target.value)} className={cx(inputCls, "sm:w-auto")}>
              <option value="">All categories</option>
              {cats.map((c) => <option key={c} value={c}>{c.replace(/_/g, " ")}</option>)}
            </select>
          )}
        </div>
      </div>

      {list.error && <div className="mb-4"><ErrorBox message={list.error} onRetry={list.reload} /></div>}
      {list.loading && !list.data ? <PageSkeleton stats={0} rows={8} /> : rows.length === 0 ? (
        <Card><Empty icon={<Package />} title={data.length ? "No stock lines match" : "No stock records"} hint={data.length ? "Try another filter or search." : "Stock is added by an administrator or imported in onboarding."} /></Card>
      ) : (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:hidden">
            {rows.map((r) => {
              const h = health(r);
              const d = daysSince(r.last_counted_at);
              return (
                <div key={r.id} className={cx("rounded-xl border bg-white p-4 shadow-card", r.mismatch_flag ? "border-warn-300" : "border-slate-200/80")}>
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <p className="font-mono text-sm font-semibold text-slate-900">{r.part_number}</p>
                      <p className="truncate text-[13px] text-slate-600">{r.part_name}</p>
                      <p className="text-xs text-slate-500">{r.location}</p>
                    </div>
                    <Badge dot tone={h.tone}>{h.label}</Badge>
                  </div>
                  <div className="mt-3 flex items-baseline justify-between text-[13px]">
                    <span><b className="text-lg font-semibold text-slate-900">{r.available}</b> <span className="text-slate-500">available of {r.on_hand}</span></span>
                    <span className="text-xs text-slate-500">reorder at {r.reorder_level}</span>
                  </div>
                  <Meter className="mt-1.5" value={r.available} max={Math.max(r.on_hand, r.reorder_level * 2, 1)} tone={h.tone === "green" ? "blue" : h.tone} label={`${r.available} available`} />
                  {r.mismatch_flag && <p className="mt-2 flex items-center gap-1.5 text-xs font-medium text-warn-800"><AlertTriangle className="size-3.5" /> Bin had {r.physical_count}{r.mismatch_reported_by && ` (${r.mismatch_reported_by})`}</p>}
                  <p className={cx("mt-2 text-xs", d == null || d > STALE_DAYS ? "text-warn-700" : "text-slate-500")}>Counted {ago(r.last_counted_at)}</p>
                  {orderNote(r)}
                  {(can("inventory.flag") || can("inventory.manage")) && <div className="mt-3 border-t border-slate-100 pt-2">{actions(r)}</div>}
                </div>
              );
            })}
          </div>
          <Card padded={false} className="hidden lg:block">
            <Table head={["Part", "Bin", "Availability", "Reserved", "Last counted", "Best price", ""]}>
              {rows.map((r) => {
                const h = health(r);
                const d = daysSince(r.last_counted_at);
                return (
                  <tr key={r.id} className={cx("transition hover:bg-slate-50/80", r.mismatch_flag && "bg-warn-50/40")}>
                    <td className="px-4 py-3">
                      <p className="font-mono font-medium text-slate-900">{r.part_number}</p>
                      <p className="max-w-[16rem] truncate text-xs text-slate-500">{r.part_name}</p>
                      {orderNote(r)}
                    </td>
                    <td className="px-4 py-3 text-[13px] text-slate-600">{r.location}</td>
                    <td className="w-64 px-4 py-3">
                      <div className="flex items-baseline justify-between gap-2 text-[13px]">
                        <span><b className="font-semibold text-slate-900 tabular-nums">{r.available}</b> <span className="text-slate-500">of {r.on_hand}</span></span>
                        <Badge dot tone={h.tone}>{h.label}</Badge>
                      </div>
                      <Meter className="mt-1.5" value={r.available} max={Math.max(r.on_hand, r.reorder_level * 2, 1)} tone={h.tone === "green" ? "blue" : h.tone} label={`${r.available} available`} />
                      <p className="mt-1 text-[11px] text-slate-500">Reorder at {r.reorder_level}</p>
                      {r.mismatch_flag && <p className="mt-1 flex items-center gap-1 text-xs font-medium text-warn-800"><AlertTriangle className="size-3" /> Bin had {r.physical_count}{r.mismatch_reported_by && ` · ${r.mismatch_reported_by}`}</p>}
                    </td>
                    <td className="px-4 py-3 text-[13px] text-slate-600 tabular-nums">{r.reserved}</td>
                    <td className={cx("whitespace-nowrap px-4 py-3 text-[13px]", d == null || d > STALE_DAYS ? "font-medium text-warn-700" : "text-slate-500")}>{ago(r.last_counted_at)}</td>
                    <td className="px-4 py-3 text-[13px] text-slate-700 tabular-nums">{r.suppliers.length ? inr(Math.min(...r.suppliers.map((s) => s.price))) : "—"}</td>
                    <td className="whitespace-nowrap px-4 py-3">{actions(r)}</td>
                  </tr>
                );
              })}
            </Table>
            <p className="border-t border-slate-100 px-6 py-3 text-xs text-slate-500">{rows.length} of {data.length} stock lines</p>
          </Card>
        </>
      )}

      <Modal open={!!flag} onClose={() => setFlag(null)} title="Report a stock mismatch" icon={<Flag className="size-4" />}
        description={flag && <><span className="font-mono">{flag.part_number}</span> · {flag.part_name} · {flag.location}</>}
        footer={<><Button onClick={() => setFlag(null)}>Cancel</Button>
          <Button variant="primary" loading={busy} onClick={() => act(() => api.post<{ mismatch?: boolean; message?: string }>("/api/inventory/mismatch", { part_number: flag!.part_number, physical_count: qty, note }),
            (r) => (r.mismatch === false ? r.message ?? "The count matches the system record. Nothing was flagged." : "Mismatch flagged to stores and supervisors."))}>Flag mismatch</Button></>}>
        <p className="mb-4 rounded-lg bg-slate-50 p-3 text-sm text-slate-700 ring-1 ring-inset ring-slate-200/80">The system shows <b>{flag?.on_hand}</b> on hand. How many are physically in the bin?</p>
        <div className="grid gap-4 sm:grid-cols-[140px_1fr]">
          <Field label="Physical count"><input type="number" min={0} className={inputCls} value={qty} onChange={(e) => setQty(Number(e.target.value))} /></Field>
          <Field label="Note (optional)"><input className={inputCls} value={note} onChange={(e) => setNote(e.target.value)} placeholder="e.g. bin empty, box mislabelled" /></Field>
        </div>
        <p className="mt-3 text-xs text-slate-500">Stock on hand doesn't change until stores recount. The flag is recorded in the audit trail.</p>
        {err && <div className="mt-3"><ErrorBox message={err} /></div>}
      </Modal>
      <Modal open={!!recount} onClose={() => setRecount(null)} title="Stores recount" icon={<ClipboardCheck className="size-4" />}
        description={recount && <><span className="font-mono">{recount.part_number}</span> · {recount.location}</>}
        footer={<><Button onClick={() => setRecount(null)}>Cancel</Button>
          <Button variant="primary" loading={busy} onClick={() => act(() => api.post(`/api/inventory/${recount!.id}/recount`, { counted_quantity: qty, note }), "Stock updated and the mismatch resolved.")}>Save count</Button></>}>
        {recount?.mismatch_flag && <p className="mb-4 rounded-lg bg-warn-50 p-3 text-sm text-warn-900 ring-1 ring-inset ring-warn-200">System {recount.on_hand}, reported in the bin {recount.physical_count}.</p>}
        <div className="grid gap-4 sm:grid-cols-[140px_1fr]">
          <Field label="Counted quantity"><input type="number" min={0} className={inputCls} value={qty} onChange={(e) => setQty(Number(e.target.value))} /></Field>
          <Field label="Note (optional)"><input className={inputCls} value={note} onChange={(e) => setNote(e.target.value)} /></Field>
        </div>
        <p className="mt-3 text-xs text-slate-500">Sets on-hand, stamps today's count date and clears the mismatch flag. Recorded in the audit trail.</p>
        {err && <div className="mt-3"><ErrorBox message={err} /></div>}
      </Modal>
    </Page>
  );
}
