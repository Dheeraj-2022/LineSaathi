import { CheckCircle2, PackageCheck, ShoppingCart, Truck, Wallet } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { Page } from "../components/Layout";
import { useToast } from "../components/toast";
import { Badge, Button, Card, Empty, ErrorBox, PageHeader, PageSkeleton, Segmented, Stat, Table, type Tone } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { dateTime, inr } from "../lib/format";
import { useApi, useLiveEvents } from "../lib/hooks";
import type { PurchaseRequest } from "../lib/types";

const STATUS: Record<string, { tone: Tone; label: string }> = {
  approved: { tone: "blue", label: "Approved" },
  ordered: { tone: "indigo", label: "Ordered" },
  received: { tone: "green", label: "Received" },
  cancelled: { tone: "slate", label: "Cancelled" },
};
const FLOW = ["approved", "ordered", "received"];

function Flow({ status }: { status: string }) {
  const i = FLOW.indexOf(status);
  return (
    <div className="flex items-center gap-1" aria-label={`Status: ${status}`}>
      {FLOW.map((s, j) => (
        <span key={s} title={STATUS[s].label} className={`h-1.5 w-6 rounded-full ${status === "cancelled" ? "bg-slate-200" : j <= i ? (status === "received" ? "bg-ok-600" : "bg-brand-600") : "bg-slate-200"}`} />
      ))}
    </div>
  );
}

export function PurchaseRequests() {
  const { can } = useAuth();
  const toast = useToast();
  const list = useApi<PurchaseRequest[]>("/api/purchase-requests");
  useLiveEvents(() => void list.reload());
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [f, setF] = useState("open");
  const setStatus = async (pr: PurchaseRequest, status: string) => {
    setBusy(pr.id);
    setErr(null);
    try {
      await api.post(`/api/purchase-requests/${pr.id}/status`, { status });
      await list.reload();
      toast.push(`${pr.number} marked ${status}`, "green");
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(null);
    }
  };
  const all = list.data ?? [];
  const open = all.filter((p) => p.status === "approved" || p.status === "ordered");
  const rows = f === "open" ? open : f === "all" ? all : all.filter((p) => p.status === f);
  const next = (p: PurchaseRequest) => can("purchase.manage") && (
    p.status === "approved" ? <Button size="sm" loading={busy === p.id} onClick={() => setStatus(p, "ordered")}><Truck className="size-4" /> Mark ordered</Button>
      : p.status === "ordered" ? <Button size="sm" loading={busy === p.id} onClick={() => setStatus(p, "received")}><PackageCheck className="size-4" /> Mark received</Button>
      : null);
  const erp = (p: PurchaseRequest) => (
    <span className="text-xs text-slate-500">{p.erp_reference ?? "No ERP reference"}{p.erp?.simulated && <Badge tone="amber" className="ml-1.5" title={p.erp.message}>Dev adapter</Badge>}</span>
  );

  return (
    <Page wide>
      <PageHeader title="Purchase requests" subtitle="Created only by the write gate, after the technician's spoken confirmation and any approval the amount needs." />
      <div className="mb-6 grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
        <Stat label="Open requests" value={open.length} icon={<ShoppingCart />} hint="Approved or ordered" />
        <Stat label="Open value" value={inr(open.reduce((s, p) => s + p.amount, 0))} icon={<Wallet />} />
        <Stat label="On order" value={all.filter((p) => p.status === "ordered").length} icon={<Truck />} />
        <Stat label="Received" value={all.filter((p) => p.status === "received").length} icon={<CheckCircle2 />} />
      </div>
      <div className="mb-4">
        <Segmented label="Status" value={f} onChange={setF} options={[
          { value: "open", label: "Open", count: open.length }, { value: "approved", label: "Approved" }, { value: "ordered", label: "Ordered" },
          { value: "received", label: "Received" }, { value: "cancelled", label: "Cancelled" }, { value: "all", label: "All", count: all.length },
        ]} />
      </div>
      {err && <div className="mb-4"><ErrorBox message={err} /></div>}
      {list.error && <div className="mb-4"><ErrorBox message={list.error} onRetry={list.reload} /></div>}
      {list.loading && !list.data ? <PageSkeleton stats={0} rows={6} /> : rows.length === 0 ? (
        <Card><Empty icon={<ShoppingCart />} title={all.length ? "Nothing in this status" : "No purchase requests yet"} hint="A request is raised when a technician confirms a purchase and, above their limit, someone approves it." /></Card>
      ) : (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:hidden">
            {rows.map((p) => (
              <div key={p.id} className="rounded-xl border border-slate-200/80 bg-white p-4 shadow-card">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="font-mono text-sm font-semibold text-slate-900">{p.number}</p>
                    <p className="truncate text-[13px] text-slate-600">{p.part_name} <span className="font-mono">× {p.quantity}</span></p>
                    <p className="text-xs text-slate-500">{p.supplier}</p>
                  </div>
                  <div className="text-right"><p className="text-base font-semibold text-slate-900">{inr(p.amount)}</p><Badge tone={STATUS[p.status]?.tone ?? "slate"}>{STATUS[p.status]?.label ?? p.status}</Badge></div>
                </div>
                <div className="mt-3 flex items-center justify-between gap-2 text-xs text-slate-500">
                  <Link to={`/work-orders/${p.work_order_id}`} className="font-mono text-brand-700 hover:underline">{p.work_order_number}</Link>
                  <Flow status={p.status} />
                </div>
                <p className="mt-2">{erp(p)}</p>
                {next(p) && <div className="mt-3 border-t border-slate-100 pt-3">{next(p)}</div>}
              </div>
            ))}
          </div>
          <Card padded={false} className="hidden lg:block">
            <Table head={["Request", "For", "Part", "Amount", "Authorised by", "Status", "ERP", ""]}>
              {rows.map((p) => (
                <tr key={p.id} className="transition hover:bg-slate-50/80">
                  <td className="px-4 py-3"><p className="font-mono text-[13px] font-medium text-slate-900">{p.number}</p><p className="text-xs text-slate-500">{dateTime(p.created_at)}</p></td>
                  <td className="px-4 py-3"><Link className="font-mono text-[13px] text-brand-700 hover:underline" to={`/work-orders/${p.work_order_id}`}>{p.work_order_number}</Link><p className="font-mono text-xs text-slate-500">{p.asset_code}</p></td>
                  <td className="px-4 py-3"><p className="text-[13px] text-slate-800"><span className="font-mono">{p.part_number}</span> × {p.quantity}</p><p className="max-w-[14rem] truncate text-xs text-slate-500">{p.part_name} · {p.supplier}</p></td>
                  <td className="px-4 py-3 text-sm font-semibold text-slate-900 tabular-nums">{inr(p.amount)}<p className="text-xs font-normal text-slate-500">{inr(p.unit_price)} each</p></td>
                  <td className="px-4 py-3 text-[13px] text-slate-600">{p.approved_by_name}<p className="text-xs text-slate-500">requested by {p.requested_by_name}</p></td>
                  <td className="px-4 py-3"><Badge tone={STATUS[p.status]?.tone ?? "slate"}>{STATUS[p.status]?.label ?? p.status}</Badge><div className="mt-1.5"><Flow status={p.status} /></div></td>
                  <td className="px-4 py-3">{erp(p)}</td>
                  <td className="whitespace-nowrap px-4 py-3 text-right">{next(p)}</td>
                </tr>
              ))}
            </Table>
          </Card>
        </>
      )}
    </Page>
  );
}
