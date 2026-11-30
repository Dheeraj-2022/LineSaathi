import { AlertTriangle, ClipboardCheck, Flag } from "lucide-react";
import { useState } from "react";
import { Page } from "../components/Layout";
import { Badge, Button, Card, cx, Empty, ErrorBox, Field, inputCls, Loading, Modal, PageHeader, Stat, Table, Toast } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { ago, inr } from "../lib/format";
import { useApi, useLiveEvents } from "../lib/hooks";
import type { InventoryRow } from "../lib/types";

export function Inventory() {
  const { can } = useAuth();
  const list = useApi<InventoryRow[]>("/api/inventory");
  useLiveEvents((e) => { if (e.type.startsWith("inventory") || e.type.startsWith("workorder")) void list.reload(); });
  const [q, setQ] = useState("");
  const [flag, setFlag] = useState<InventoryRow | null>(null);
  const [recount, setRecount] = useState<InventoryRow | null>(null);
  const [qty, setQty] = useState(0);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const rows = (list.data ?? []).filter((r) => !q || `${r.part_number} ${r.part_name} ${r.location}`.toLowerCase().includes(q.toLowerCase()));
  const act = async (fn: () => Promise<unknown>, msg: string) => {
    setBusy(true);
    setErr(null);
    try {
      await fn();
      setFlag(null);
      setRecount(null);
      setToast(msg);
      await list.reload();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  const data = list.data ?? [];
  return (
    <Page>
      <PageHeader title="Inventory" subtitle="Spare stock with last-counted dates · mismatches flagged from the floor"
        actions={<input className={`${inputCls} w-56`} placeholder="Search part or location…" value={q} onChange={(e) => setQ(e.target.value)} />} />
      <div className="mb-6 grid grid-cols-2 gap-4 md:grid-cols-4">
        <Stat label="Stock lines" value={data.length} />
        <Stat label="Below reorder level" value={data.filter((r) => r.below_reorder).length} tone="amber" />
        <Stat label="Zero available" value={data.filter((r) => r.available <= 0).length} tone="red" />
        <Stat label="Open mismatches" value={data.filter((r) => r.mismatch_flag).length} tone={data.some((r) => r.mismatch_flag) ? "amber" : undefined} />
      </div>
      <Card padded={false}>
        {list.error && <div className="p-4"><ErrorBox message={list.error} /></div>}
        {list.loading && !list.data ? <Loading /> : (
          <Table head={["Part", "Location", "On hand", "Reserved", "Available", "Last counted", "Best price", ""]} empty={rows.length === 0 && <Empty title="No stock records" />}>
            {rows.map((r) => (
              <tr key={r.id} className={cx("hover:bg-slate-50", r.mismatch_flag && "bg-amber-50/50")}>
                <td className="px-4 py-2.5"><span className="font-mono font-medium">{r.part_number}</span><span className="block text-xs text-slate-500">{r.part_name}</span></td>
                <td className="px-4 py-2.5 text-slate-600">{r.location}</td>
                <td className="px-4 py-2.5 tabular">{r.on_hand}</td>
                <td className="px-4 py-2.5 tabular text-slate-500">{r.reserved}</td>
                <td className="px-4 py-2.5"><Badge tone={r.available <= 0 ? "red" : r.below_reorder ? "amber" : "green"}>{r.available}</Badge>
                  {r.mismatch_flag && <span className="mt-1 flex items-center gap-1 text-xs text-amber-700"><AlertTriangle className="size-3" /> bin {r.physical_count} ({r.mismatch_reported_by})</span>}</td>
                <td className="px-4 py-2.5 text-xs text-slate-500">{ago(r.last_counted_at)}</td>
                <td className="px-4 py-2.5 tabular text-slate-600">{r.suppliers.length ? inr(Math.min(...r.suppliers.map((s) => s.price))) : "—"}</td>
                <td className="whitespace-nowrap px-4 py-2.5 text-right">
                  {can("inventory.flag") && <Button size="sm" variant="ghost" onClick={() => { setFlag(r); setQty(0); setErr(null); }}><Flag className="size-3.5" /> Mismatch</Button>}
                  {can("inventory.manage") && <Button size="sm" variant="ghost" onClick={() => { setRecount(r); setQty(r.physical_count ?? r.on_hand); setErr(null); }}><ClipboardCheck className="size-3.5" /> Recount</Button>}
                </td>
              </tr>
            ))}
          </Table>
        )}
      </Card>
      <Modal open={!!flag} onClose={() => setFlag(null)} title={`Report stock mismatch · ${flag?.part_number}`}
        footer={<><Button onClick={() => setFlag(null)}>Cancel</Button><Button variant="primary" loading={busy} onClick={() => act(() => api.post("/api/inventory/mismatch", { part_number: flag!.part_number, physical_count: qty }), "Mismatch flagged to stores and supervisors.")}>Flag mismatch</Button></>}>
        <p className="mb-3 text-sm text-slate-600">System shows <b>{flag?.on_hand}</b> at {flag?.location}. How many are physically in the bin?</p>
        <Field label="Physical count"><input type="number" min={0} className={inputCls} value={qty} onChange={(e) => setQty(Number(e.target.value))} /></Field>
        {err && <div className="mt-3"><ErrorBox message={err} /></div>}
      </Modal>
      <Modal open={!!recount} onClose={() => setRecount(null)} title={`Stores recount · ${recount?.part_number}`}
        footer={<><Button onClick={() => setRecount(null)}>Cancel</Button><Button variant="primary" loading={busy} onClick={() => act(() => api.post(`/api/inventory/${recount!.id}/recount`, { counted_quantity: qty }), "Stock updated and mismatch resolved.")}>Save count</Button></>}>
        <Field label="Counted quantity" hint="Sets on-hand, stamps the count date and clears the mismatch flag (audited)."><input type="number" min={0} className={inputCls} value={qty} onChange={(e) => setQty(Number(e.target.value))} /></Field>
        {err && <div className="mt-3"><ErrorBox message={err} /></div>}
      </Modal>
      {toast && <Toast message={toast} onClose={() => setToast(null)} />}
    </Page>
  );
}
