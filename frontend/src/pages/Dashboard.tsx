import { AlertTriangle, ArrowRight, Mic, PackageX, Repeat } from "lucide-react";
import { Link } from "react-router-dom";
import { Page } from "../components/Layout";
import { Badge, Card, Empty, ErrorBox, Loading, PageHeader, Stat, StateBadge, Table } from "../components/ui";
import { useAuth } from "../lib/auth";
import { ago, duration, inr, minutesSince } from "../lib/format";
import { useApi, useLiveEvents, useTick } from "../lib/hooks";
import type { Approval, AuditEvent, InventoryRow, Kpis, WorkOrder } from "../lib/types";

interface DashboardData {
  open_work_orders: WorkOrder[];
  recent_closed: WorkOrder[];
  pending_approvals?: Approval[];
  kpis?: Kpis;
  shortages: InventoryRow[];
  mismatches: InventoryRow[];
  recent_activity: AuditEvent[];
}

export function Dashboard() {
  const { user } = useAuth();
  const d = useApi<DashboardData>("/api/dashboard");
  useLiveEvents(() => void d.reload());
  useTick(30000);
  if (!user) return null;
  if (d.loading && !d.data) return <Loading />;
  if (d.error) return <Page><ErrorBox message={d.error} onRetry={d.reload} /></Page>;
  const data = d.data!;
  return user.role === "technician" ? <TechnicianHome data={data} name={user.name} /> : <ManagerHome data={data} role={user.role_label} />;
}

function WOTable({ rows }: { rows: WorkOrder[] }) {
  return (
    <Table head={["Work order", "Machine", "Line", "Status", "Down for", "Reported by"]}
      empty={!rows.length && <Empty title="No active breakdowns" hint="All lines are running." />}>
      {rows.map((w) => (
        <tr key={w.id} className="hover:bg-slate-50">
          <td className="px-4 py-2.5"><Link to={`/work-orders/${w.id}`} className="font-mono font-medium text-slate-900 hover:underline">{w.number}</Link></td>
          <td className="px-4 py-2.5"><span className="font-mono">{w.asset_code}</span> <span className="text-slate-500">{w.asset_name}</span></td>
          <td className="px-4 py-2.5 text-slate-600">{w.line_name}</td>
          <td className="px-4 py-2.5"><StateBadge state={w.state} label={w.state_label} /></td>
          <td className="px-4 py-2.5 font-medium tabular text-rose-600">{duration(minutesSince(w.reported_at))}</td>
          <td className="px-4 py-2.5 text-slate-600">{w.reported_by_name}</td>
        </tr>
      ))}
    </Table>
  );
}

function TechnicianHome({ data, name }: { data: DashboardData; name: string }) {
  return (
    <Page>
      <div className="mb-6 overflow-hidden rounded-2xl bg-ink-950 p-8 text-white">
        <p className="text-sm text-slate-400">Namaste, {name.split(" ")[0]}</p>
        <h1 className="mt-1 text-2xl font-semibold">Machine down? Just say it.</h1>
        <p className="mt-1 max-w-lg text-sm text-slate-400">“Line 3 ka press band, pressure drop.” LineSaathi finds the past fix, checks the spare and gets the approval while you work.</p>
        <Link to="/voice" className="mt-6 inline-flex items-center gap-3 rounded-full bg-brand-500 px-6 py-3 text-base font-semibold text-ink-950 hover:bg-brand-400">
          <Mic className="size-5" /> Report a breakdown
        </Link>
      </div>
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <Card title="My open work orders" padded={false}><WOTable rows={data.open_work_orders} /></Card>
        </div>
        <Card title="Recently completed">
          {data.recent_closed.length === 0 ? <Empty title="Nothing closed yet" /> : (
            <ul className="space-y-3">
              {data.recent_closed.slice(0, 6).map((w) => (
                <li key={w.id}>
                  <Link to={`/work-orders/${w.id}`} className="block rounded-lg p-2 hover:bg-slate-50">
                    <p className="text-sm font-medium"><span className="font-mono">{w.number}</span> · {w.asset_code}</p>
                    <p className="text-xs text-slate-500">{w.summary?.cause} · {duration(w.downtime_minutes)} · {ago(w.closed_at)}</p>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </Page>
  );
}

function ManagerHome({ data, role }: { data: DashboardData; role: string }) {
  const k = data.kpis;
  const pending = data.pending_approvals ?? [];
  return (
    <Page>
      <PageHeader title="Maintenance overview" subtitle={`${role} view · live`} />
      <div className="mb-6 grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-6">
        <Stat label="Active breakdowns" value={data.open_work_orders.length} tone={data.open_work_orders.length ? "red" : "green"} />
        <Stat label="Pending approvals" value={pending.length} tone={pending.length ? "amber" : undefined} />
        <Stat label="MTTR (90 d)" value={duration(k?.mttr_minutes)} />
        <Stat label="Downtime (90 d)" value={duration(k?.total_downtime_minutes)} />
        <Stat label="Stock shortages" value={data.shortages.length} tone={data.shortages.length ? "amber" : undefined} />
        <Stat label="Record completeness" value={k?.record_completeness_pct != null ? `${k.record_completeness_pct}%` : "—"} hint="closed work orders" />
      </div>

      <div className="grid gap-6 xl:grid-cols-3">
        <div className="space-y-6 xl:col-span-2">
          {pending.length > 0 && (
            <Card title="Waiting for approval" subtitle="Spend above the requester's limit" padded={false}>
              <ul className="divide-y divide-slate-100">
                {pending.map((a) => (
                  <li key={a.id}>
                    <Link to={`/approvals/${a.id}`} className="flex items-center gap-4 px-5 py-3.5 hover:bg-amber-50/40">
                      <div className="flex-1">
                        <p className="text-sm font-medium text-slate-900"><span className="font-mono">{a.context.part_number}</span> ×{a.context.quantity} for {a.context.asset_code} · {a.context.line_name}</p>
                        <p className="text-xs text-slate-500">{a.context.work_order_number} · requested by {a.requested_by_name} · {ago(a.created_at)} · assigned to {a.assigned_to_name}</p>
                      </div>
                      <span className="text-base font-semibold tabular">{inr(a.amount)}</span>
                      {a.can_decide ? <Badge tone="amber">Your decision</Badge> : <Badge>Above your limit</Badge>}
                      <ArrowRight className="size-4 text-slate-400" />
                    </Link>
                  </li>
                ))}
              </ul>
            </Card>
          )}
          <Card title="Active breakdowns" padded={false}><WOTable rows={data.open_work_orders} /></Card>
          <Card title="Recent activity" subtitle="From the append-only audit trail">
            {data.recent_activity.length === 0 ? <Empty title="No activity yet" /> : (
              <ol className="space-y-2.5">
                {data.recent_activity.map((e) => (
                  <li key={e.id} className="flex gap-3 text-sm">
                    <span className="w-16 shrink-0 text-xs text-slate-400 tabular">{ago(e.at)}</span>
                    <span className="text-slate-700">{e.summary}</span>
                    <span className="ml-auto shrink-0 text-xs text-slate-400">{e.actor_name}</span>
                  </li>
                ))}
              </ol>
            )}
          </Card>
        </div>
        <div className="space-y-6">
          <Card title="Repeat failures" subtitle="≥ 2 breakdowns in 90 days">
            {(k?.repeat_failures ?? []).length === 0 ? <Empty title="No repeat failures" icon={<Repeat className="size-7" />} /> : (
              <ul className="space-y-2.5">
                {k!.repeat_failures.map((r) => (
                  <li key={r.asset_id}>
                    <Link to={`/assets/${r.asset_id}`} className="flex items-center justify-between gap-2 rounded-lg p-1.5 hover:bg-slate-50">
                      <span className="text-sm"><b className="font-mono">{r.asset_code}</b> <span className="text-slate-500">{r.line}</span><br /><span className="text-xs text-slate-500">{r.top_cause}</span></span>
                      <Badge tone="red">{r.failures}×</Badge>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </Card>
          <Card title="Inventory alerts" actions={<Link to="/inventory" className="text-xs font-medium text-slate-500 hover:text-slate-800">Inventory →</Link>}>
            {data.mismatches.length + data.shortages.length === 0 ? <Empty title="Stock healthy" /> : (
              <ul className="space-y-2">
                {data.mismatches.map((i) => (
                  <li key={`m-${i.id}`} className="flex gap-2 text-sm"><AlertTriangle className="mt-0.5 size-4 text-amber-500" /><span><b className="font-mono">{i.part_number}</b> mismatch: system {i.on_hand}, bin {i.physical_count}</span></li>
                ))}
                {data.shortages.map((i) => (
                  <li key={`s-${i.id}`} className="flex gap-2 text-sm"><PackageX className="mt-0.5 size-4 text-rose-500" /><span><b className="font-mono">{i.part_number}</b> {i.available} available (reorder at {i.reorder_level})</span></li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      </div>
    </Page>
  );
}
