import { useState } from "react";
import { Link } from "react-router-dom";
import { Page } from "../components/Layout";
import { Badge, Button, Card, Empty, ErrorBox, Loading, PageHeader, Table } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { dateTime, inr } from "../lib/format";
import { useApi, useLiveEvents } from "../lib/hooks";
import type { PurchaseRequest } from "../lib/types";

export function PurchaseRequests() {
  const { can } = useAuth();
  const list = useApi<PurchaseRequest[]>("/api/purchase-requests");
  useLiveEvents(() => void list.reload());
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const setStatus = async (pr: PurchaseRequest, status: string) => {
    setBusy(pr.id);
    setErr(null);
    try {
      await api.post(`/api/purchase-requests/${pr.id}/status`, { status });
      await list.reload();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(null);
    }
  };
  return (
    <Page>
      <PageHeader title="Purchase requests" subtitle="Created only by the write gate after technician confirmation and any required approval" />
      {err && <div className="mb-4"><ErrorBox message={err} /></div>}
      <Card padded={false}>
        {list.loading && !list.data ? <Loading /> : (
          <Table head={["PR", "Work order", "Part", "Supplier", "Amount", "Authorised by", "Status", "ERP", ""]}
            empty={list.data?.length === 0 && <Empty title="No purchase requests yet" />}>
            {(list.data ?? []).map((p) => (
              <tr key={p.id} className="hover:bg-slate-50">
                <td className="px-4 py-2.5 font-mono font-medium">{p.number}<span className="block font-sans text-xs font-normal text-slate-500">{dateTime(p.created_at)}</span></td>
                <td className="px-4 py-2.5"><Link className="font-mono hover:underline" to={`/work-orders/${p.work_order_id}`}>{p.work_order_number}</Link> <span className="text-xs text-slate-500">{p.asset_code}</span></td>
                <td className="px-4 py-2.5"><span className="font-mono">{p.part_number}</span> ×{p.quantity}<span className="block text-xs text-slate-500">{p.part_name}</span></td>
                <td className="px-4 py-2.5 text-slate-600">{p.supplier}</td>
                <td className="px-4 py-2.5 font-semibold tabular">{inr(p.amount)}</td>
                <td className="px-4 py-2.5 text-slate-600">{p.approved_by_name}</td>
                <td className="px-4 py-2.5"><Badge tone={p.status === "received" ? "green" : p.status === "cancelled" ? "slate" : "blue"}>{p.status}</Badge></td>
                <td className="px-4 py-2.5 text-xs text-slate-500">{p.erp_reference ?? "—"}{p.erp?.simulated && <Badge tone="amber" className="ml-1">dev adapter</Badge>}</td>
                <td className="whitespace-nowrap px-4 py-2.5 text-right">
                  {can("purchase.manage") && p.status === "approved" && <Button size="sm" loading={busy === p.id} onClick={() => setStatus(p, "ordered")}>Mark ordered</Button>}
                  {can("purchase.manage") && p.status === "ordered" && <Button size="sm" loading={busy === p.id} onClick={() => setStatus(p, "received")}>Mark received</Button>}
                </td>
              </tr>
            ))}
          </Table>
        )}
      </Card>
    </Page>
  );
}
