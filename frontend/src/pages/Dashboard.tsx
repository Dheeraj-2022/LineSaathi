import { AlertTriangle, ArrowRight, BadgeCheck, CheckCircle2, Clock, Factory, Gauge, Mic, PackageX, Repeat, ShieldCheck, Timer, Wrench } from "lucide-react";
import { useMemo } from "react";
import { Link } from "react-router-dom";
import { Columns, ChartFrame, HBars, SegmentedBar, STAGE_RAMP } from "../components/charts";
import { Page } from "../components/Layout";
import { AuditGlyph, auditLink, DownFor, WOCard, WOProgress } from "../components/wo";
import { Badge, Button, Card, cx, Empty, ErrorBox, PageSkeleton, Stat, StateBadge, StatusDot } from "../components/ui";
import { useAuth } from "../lib/auth";
import { ago, duration, inr, minutesSince } from "../lib/format";
import { useApi, useLiveEvents, useTick } from "../lib/hooks";
import type { Approval, Asset, AuditEvent, InventoryRow, Kpis, WorkOrder } from "../lib/types";
import { stageCounts } from "../lib/workflow";

interface DashboardData {
  open_work_orders: WorkOrder[];
  recent_closed: WorkOrder[];
  pending_approvals?: Approval[];
  kpis?: Kpis;
  shortages: InventoryRow[];
  mismatches: InventoryRow[];
  recent_activity: AuditEvent[];
}

function greeting(): string {
  const h = new Date().getHours();
  return h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening";
}

export function Dashboard() {
  const { user, can } = useAuth();
  const d = useApi<DashboardData>("/api/dashboard");
  const assets = useApi<Asset[]>(user && user.role !== "technician" && can("asset.read") ? "/api/assets" : null);
  useLiveEvents(() => {
    void d.reload();
    void assets.reload();
  });
  useTick(30000);
  if (!user) return null;
  if (d.loading && !d.data) return <PageSkeleton stats={user.role === "technician" ? 0 : 4} />;
  if (d.error) return <Page><ErrorBox message={d.error} onRetry={d.reload} /></Page>;
  const data = d.data!;
  return user.role === "technician"
    ? <TechnicianHome data={data} name={user.name} canVoice={can("voice.use")} />
    : <ManagerHome data={data} assets={assets.data} />;
}

// =================================================================== technician: one job, one big button
function TechnicianHome({ data, name, canVoice }: { data: DashboardData; name: string; canVoice: boolean }) {
  const first = name.split(" ")[0];
  const open = data.open_work_orders;
  return (
    <Page>
      <section className="relative mb-6 overflow-hidden rounded-2xl bg-navy-800 p-6 text-white shadow-raised sm:p-8 lg:mb-8">
        <div className="pointer-events-none absolute inset-0 bg-grid-dark opacity-70" aria-hidden />
        <div className="pointer-events-none absolute -right-16 -top-24 size-80 rounded-full bg-brand-500/25 blur-3xl" aria-hidden />
        <div className="pointer-events-none absolute -bottom-32 right-40 size-72 rounded-full bg-ai-500/20 blur-3xl" aria-hidden />
        <div className="relative flex flex-col gap-6 md:flex-row md:items-center md:justify-between">
          <div className="max-w-xl">
            <p className="text-sm text-slate-300">Namaste, {first}</p>
            <h1 className="mt-1 text-2xl font-semibold leading-tight tracking-tight sm:text-3xl">Machine down? Just say it.</h1>
            <p className="mt-2 text-[15px] leading-6 text-slate-300">“Line 3 ka press band, pressure drop.” LineSaathi finds the past fix, checks the spare and gets the approval while you work on the machine.</p>
            <div className="mt-4 flex flex-wrap gap-1.5 text-xs text-slate-300">
              {["हिन्दी", "ಕನ್ನಡ", "தமிழ்", "తెలుగు", "English", "Hinglish"].map((l) => <span key={l} className="rounded-full bg-white/[0.08] px-2.5 py-1 ring-1 ring-inset ring-white/10">{l}</span>)}
            </div>
          </div>
          {canVoice && (
            <Link to="/voice" className="group flex items-center gap-4 self-start rounded-2xl bg-white/[0.06] p-3 pr-6 ring-1 ring-inset ring-white/15 transition hover:bg-white/[0.1] md:self-center">
              <span className="relative flex size-16 items-center justify-center rounded-full bg-gradient-to-b from-brand-500 to-brand-700 shadow-glow">
                <span className="absolute inset-0 rounded-full bg-brand-500/40 animate-pulse-ring" aria-hidden />
                <Mic className="relative size-7" />
              </span>
              <span>
                <span className="block text-base font-semibold">Report a breakdown</span>
                <span className="block text-[13px] text-slate-300">Hold to talk · hands stay on the job</span>
              </span>
            </Link>
          )}
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">My open work orders <span className="ml-1 font-normal text-slate-500">{open.length}</span></h2>
            <Link to="/work-orders" className="text-[13px] font-medium text-brand-700 hover:underline">All work orders</Link>
          </div>
          {open.length === 0 ? (
            <Card><Empty icon={<CheckCircle2 />} title="Nothing open on your lines" hint="When a machine stops, report it by voice and it will appear here with its progress." /></Card>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2">
              {open.map((w) => (
                <WOCard key={w.id} wo={w} action={canVoice && w.is_open ? (
                  <Link to={`/voice?wo=${w.id}`}><Button size="sm" variant="secondary" className="w-full"><Mic className="size-4" /> Continue by voice</Button></Link>
                ) : undefined} />
              ))}
            </div>
          )}
        </div>
        <Card title="Recently completed" icon={<CheckCircle2 className="size-4" />} padded={false}>
          {data.recent_closed.length === 0 ? <Empty compact title="Nothing closed yet" /> : (
            <ul className="divide-y divide-slate-100">
              {data.recent_closed.slice(0, 6).map((w) => (
                <li key={w.id}>
                  <Link to={`/work-orders/${w.id}`} className="block px-4 py-3 transition hover:bg-slate-50 sm:px-6">
                    <p className="flex items-center justify-between gap-2 text-sm font-medium text-slate-900">
                      <span><span className="font-mono">{w.asset_code}</span> · {w.number}</span>
                      <span className="text-xs font-normal text-slate-500">{ago(w.closed_at)}</span>
                    </p>
                    <p className="mt-0.5 truncate text-[13px] text-slate-500">{w.summary?.cause ?? w.symptoms} · {duration(w.downtime_minutes)}</p>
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

// =================================================================== supervisor / head / admin
function ManagerHome({ data, assets }: { data: DashboardData; assets: Asset[] | null }) {
  const { user } = useAuth();
  const k = data.kpis;
  const pending = data.pending_approvals ?? [];
  const mine = pending.filter((a) => a.can_decide);
  const open = data.open_work_orders;
  const stockAlerts = data.shortages.length + data.mismatches.length;
  const today = new Date().toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "long" });

  return (
    <Page wide>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4 lg:mb-8">
        <div>
          <p className="mb-1.5 text-xs font-semibold uppercase tracking-[0.08em] text-brand-600">{today}</p>
          <h1 className="text-[22px] font-semibold leading-7 tracking-tight text-slate-900 sm:text-2xl">{greeting()}, {user?.name.split(" ")[0]}</h1>
          <p className="mt-1.5 text-sm text-slate-500">
            {open.length === 0 ? "Every line is running." : `${open.length} ${open.length === 1 ? "machine is" : "machines are"} down across your lines.`}
            {mine.length > 0 && <> {mine.length} {mine.length === 1 ? "approval needs" : "approvals need"} your decision.</>}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {mine.length > 0 && <Link to="/approvals"><Button variant="primary"><BadgeCheck className="size-4" /> Review approvals</Button></Link>}
          <Link to="/analytics"><Button>Open analytics</Button></Link>
        </div>
      </div>

      <div className="mb-6 grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-3 2xl:grid-cols-6">
        <Stat label="Machines down" value={open.length} tone={open.length ? "red" : "green"} icon={<Wrench />} to="/work-orders"
          hint={open.length ? `Longest ${duration(Math.max(...open.map((w) => minutesSince(w.reported_at))))}` : "All lines running"} />
        <Stat label="Awaiting your decision" value={mine.length} tone={mine.length ? "amber" : undefined} icon={<BadgeCheck />} to="/approvals"
          hint={pending.length > mine.length ? `${pending.length - mine.length} more above your limit` : "Spend above requester limits"} />
        <Stat label="Mean time to repair" value={duration(k?.mttr_minutes)} icon={<Timer />} hint="Last 90 days" />
        <Stat label="Downtime" value={duration(k?.total_downtime_minutes)} icon={<Clock />} hint={`${k?.breakdowns ?? 0} breakdowns · 90 days`} />
        <Stat label="Stock alerts" value={stockAlerts} tone={stockAlerts ? "amber" : undefined} icon={<PackageX />} to="/inventory"
          hint={`${data.shortages.length} low · ${data.mismatches.length} mismatched`} />
        <Stat label="Record completeness" value={k?.record_completeness_pct != null ? `${k.record_completeness_pct}%` : "—"} icon={<ShieldCheck />}
          tone={k?.record_completeness_pct != null && k.record_completeness_pct >= 90 ? "green" : undefined} hint="Closed with cause, action, restart" />
      </div>

      <div className="grid gap-6 xl:grid-cols-3">
        <div className="min-w-0 space-y-6 xl:col-span-2">
          <PlantFloor assets={assets} open={open} />
          {pending.length > 0 && <ApprovalQueue pending={pending} />}
          <ActiveBreakdowns rows={open} />
          {k && (
            <div className="grid gap-6 lg:grid-cols-2">
              <ChartFrame title="Breakdowns per week" subtitle="Committed maintenance records, last 90 days"
                table={{ head: ["Week of", "Breakdowns", "Downtime"], rows: k.weekly.map((w) => [weekLabel(w.week), w.breakdowns, duration(w.downtime_minutes)]) }}>
                <Columns data={k.weekly.map((w) => ({ label: weekLabel(w.week), value: w.breakdowns, detail: `${duration(w.downtime_minutes)} downtime` }))} />
              </ChartFrame>
              <ChartFrame title="Downtime by line" subtitle="Hours, last 90 days including open breakdowns"
                table={{ head: ["Line", "Downtime"], rows: k.downtime_by_line.map((l) => [l.line, duration(l.minutes)]) }}>
                <HBars data={[...k.downtime_by_line].sort((a, b) => b.minutes - a.minutes).map((l) => ({ label: l.line, value: Math.round(l.minutes / 6) / 10 }))}
                  format={(v) => `${v} h`} />
              </ChartFrame>
            </div>
          )}
        </div>

        <div className="min-w-0 space-y-6">
          <Pipeline open={open} />
          <RepeatFailures k={k} />
          <StockAlerts shortages={data.shortages} mismatches={data.mismatches} />
          {data.recent_activity.length > 0 && <RecentActivity events={data.recent_activity} />}
        </div>
      </div>
    </Page>
  );
}

function weekLabel(iso: string): string {
  return new Date(iso).toLocaleDateString("en-IN", { day: "numeric", month: "short" });
}

// ------------------------------------------------------------------ plant floor: every machine, by line, running or down
function PlantFloor({ assets, open }: { assets: Asset[] | null; open: WorkOrder[] }) {
  const lines = useMemo(() => {
    const m = new Map<string, { name: string; items: Asset[] }>();
    for (const a of (assets ?? []).filter((x) => x.active !== false)) {
      const key = a.line_id;
      if (!m.has(key)) m.set(key, { name: a.line_name ?? "Unassigned", items: [] });
      m.get(key)!.items.push(a);
    }
    return [...m.values()].sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }));
  }, [assets]);
  if (!assets) return null;
  const woByAsset = new Map(open.map((w) => [w.asset_id, w]));
  const isDown = (a: Asset) => a.status === "down" || woByAsset.has(a.id);
  const down = assets.filter(isDown).length;
  const total = assets.filter((a) => a.active !== false).length;
  return (
    <Card title="Plant floor" icon={<Factory className="size-4" />}
      subtitle={`${total - down} of ${total} machines running`}
      actions={
        <div className="flex items-center gap-3 text-xs text-slate-500">
          <span className="flex items-center gap-1.5"><StatusDot tone="green" /> Running</span>
          <span className="flex items-center gap-1.5"><StatusDot tone="red" /> Down</span>
        </div>
      }>
      {lines.length === 0 ? <Empty compact title="No machines registered" hint="An administrator adds machines in onboarding." /> : (
        <div className="space-y-4">
          {lines.map((l) => {
            const ld = l.items.filter(isDown).length;
            return (
              <div key={l.name} className="grid gap-2 sm:grid-cols-[160px_1fr] sm:gap-4">
                <div className="flex items-baseline justify-between gap-2 sm:block">
                  <p className="text-[13px] font-medium text-slate-800">{l.name}</p>
                  <p className={cx("text-xs", ld ? "font-medium text-bad-600" : "text-slate-500")}>{ld ? `${ld} down` : "All running"}</p>
                </div>
                <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-3 lg:grid-cols-4">
                  {l.items.map((a) => {
                    const wo = woByAsset.get(a.id);
                    const dn = isDown(a);
                    const to = wo ? `/work-orders/${wo.id}` : a.open_work_order_id ? `/work-orders/${a.open_work_order_id}` : `/assets/${a.id}`;
                    return (
                      <Link key={a.id} to={to} title={`${a.code} · ${a.name}${dn ? " · down" : " · running"}`}
                        className={cx("group flex min-w-0 items-center gap-2 rounded-lg px-2.5 py-2 ring-1 ring-inset transition",
                          dn ? "bg-bad-50 ring-bad-200 hover:bg-bad-100" : "bg-white ring-slate-200/80 hover:bg-slate-50 hover:ring-slate-300")}>
                        <StatusDot tone={dn ? "red" : "green"} pulse={dn} />
                        <span className="min-w-0 flex-1">
                          <span className={cx("block truncate font-mono text-xs font-semibold", dn ? "text-bad-800" : "text-slate-800")}>{a.code}</span>
                          <span className={cx("block truncate text-[11px]", dn ? "text-bad-700" : "text-slate-500")}>
                            {dn && wo ? <>down {duration(minutesSince(wo.reported_at))}</> : a.name}
                          </span>
                        </span>
                      </Link>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </Card>
  );
}

// ------------------------------------------------------------------ where open work is waiting
function Pipeline({ open }: { open: WorkOrder[] }) {
  const stages = stageCounts(open);
  return (
    <Card title="Where open work is waiting" subtitle={`${open.length} open work ${open.length === 1 ? "order" : "orders"}`}>
      <SegmentedBar label="Open work orders by stage" parts={stages.map((s, i) => ({ key: s.key, label: s.label, value: s.count, color: STAGE_RAMP[i] }))} />
      <ul className="mt-4 space-y-1">
        {stages.map((s, i) => (
          <li key={s.key} className="flex items-center gap-3 rounded-lg px-1 py-1.5">
            <span className="size-2.5 shrink-0 rounded-sm" style={{ background: STAGE_RAMP[i] }} aria-hidden />
            <span className="min-w-0 flex-1">
              <span className="block text-[13px] font-medium text-slate-800">{s.label}</span>
              <span className="block truncate text-xs text-slate-500">{s.hint}</span>
            </span>
            <span className={cx("text-sm font-semibold tabular-nums", s.count ? "text-slate-900" : "text-slate-400")}>{s.count}</span>
          </li>
        ))}
      </ul>
    </Card>
  );
}

function ApprovalQueue({ pending }: { pending: Approval[] }) {
  return (
    <Card title="Waiting for approval" subtitle="Spend above the requester's limit. Nothing is ordered until someone with the authority approves."
      icon={<BadgeCheck className="size-4" />} padded={false}
      actions={<Link to="/approvals" className="text-[13px] font-medium text-brand-700 hover:underline">All approvals</Link>}>
      <ul className="divide-y divide-slate-100">
        {pending.slice(0, 5).map((a) => (
          <li key={a.id}>
            <Link to={`/approvals/${a.id}`} className="flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3.5 transition hover:bg-slate-50 sm:flex-nowrap sm:px-6">
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium text-slate-900">
                  <span className="font-mono">{a.context.part_number}</span> × {a.context.quantity} for <span className="font-mono">{a.context.asset_code}</span>
                  <span className="font-normal text-slate-500"> · {a.context.line_name}</span>
                </p>
                <p className="mt-0.5 truncate text-xs text-slate-500">{a.context.work_order_number} · {a.requested_by_name} · {ago(a.created_at)} · assigned to {a.assigned_to_name}</p>
              </div>
              <span className="text-[15px] font-semibold text-slate-900">{inr(a.amount)}</span>
              {a.can_decide ? <Badge tone="amber" dot pulse>Your decision</Badge> : <Badge>Above your limit</Badge>}
              <ArrowRight className="hidden size-4 text-slate-400 sm:block" aria-hidden />
            </Link>
          </li>
        ))}
      </ul>
    </Card>
  );
}

function ActiveBreakdowns({ rows }: { rows: WorkOrder[] }) {
  return (
    <Card title="Active breakdowns" icon={<Gauge className="size-4" />} padded={false}
      actions={<Link to="/work-orders" className="text-[13px] font-medium text-brand-700 hover:underline">All work orders</Link>}>
      {rows.length === 0 ? <Empty compact icon={<CheckCircle2 />} title="No active breakdowns" hint="All lines are running." /> : (
        <ul className="divide-y divide-slate-100">
          {rows.map((w) => (
            <li key={w.id}>
              <Link to={`/work-orders/${w.id}`} className="grid grid-cols-[1fr_auto] items-center gap-x-4 gap-y-2 px-4 py-3.5 transition hover:bg-slate-50 sm:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)_120px_96px] sm:px-6">
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium text-slate-900"><span className="font-mono">{w.asset_code}</span> <span className="font-normal text-slate-500">{w.asset_name}</span></p>
                  <p className="truncate text-xs text-slate-500">{w.number} · {w.line_name} · {w.reported_by_name}</p>
                </div>
                <div className="col-span-2 row-start-2 flex min-w-0 items-center gap-3 sm:col-span-1 sm:row-start-auto">
                  <StateBadge state={w.state} label={w.state_label} />
                </div>
                <WOProgress wo={w} className="hidden sm:flex" />
                <DownFor wo={w} className="text-right text-sm" />
              </Link>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

function RepeatFailures({ k }: { k?: Kpis }) {
  const rows = k?.repeat_failures ?? [];
  return (
    <Card title="Repeat failures" subtitle="Two or more breakdowns in 90 days" icon={<Repeat className="size-4" />} padded={false}>
      {rows.length === 0 ? <Empty compact icon={<Repeat />} title="No repeat failures" /> : (
        <ul className="divide-y divide-slate-100">
          {rows.slice(0, 6).map((r) => (
            <li key={r.asset_id}>
              <Link to={`/assets/${r.asset_id}`} className="flex items-center justify-between gap-3 px-4 py-3 transition hover:bg-slate-50 sm:px-6">
                <span className="min-w-0">
                  <span className="block truncate text-sm font-medium text-slate-900"><span className="font-mono">{r.asset_code}</span> <span className="font-normal text-slate-500">{r.line}</span></span>
                  <span className="block truncate text-xs text-slate-500">{r.top_cause ?? "Mixed causes"}</span>
                </span>
                <span className="shrink-0 text-sm font-semibold text-slate-900 tabular-nums">{r.failures}×</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

function StockAlerts({ shortages, mismatches }: { shortages: InventoryRow[]; mismatches: InventoryRow[] }) {
  return (
    <Card title="Spare-part alerts" icon={<PackageX className="size-4" />} padded={false}
      actions={<Link to="/inventory" className="text-[13px] font-medium text-brand-700 hover:underline">Spare parts</Link>}>
      {mismatches.length + shortages.length === 0 ? <Empty compact icon={<CheckCircle2 />} title="Stock is healthy" /> : (
        <ul className="divide-y divide-slate-100">
          {mismatches.map((i) => (
            <li key={`m-${i.id}`} className="flex gap-3 px-4 py-3 sm:px-6">
              <AlertTriangle className="mt-0.5 size-4 shrink-0 text-warn-600" aria-hidden />
              <span className="min-w-0 text-[13px] leading-5">
                <span className="font-medium text-slate-900"><span className="font-mono">{i.part_number}</span> count mismatch</span>
                <span className="block text-slate-500">System says {i.on_hand}, the bin had {i.physical_count ?? "?"} · {i.location}</span>
              </span>
            </li>
          ))}
          {shortages.map((i) => (
            <li key={`s-${i.id}`} className="flex gap-3 px-4 py-3 sm:px-6">
              <PackageX className="mt-0.5 size-4 shrink-0 text-bad-600" aria-hidden />
              <span className="min-w-0 text-[13px] leading-5">
                <span className="font-medium text-slate-900"><span className="font-mono">{i.part_number}</span> low stock</span>
                <span className="block truncate text-slate-500">{i.available} available, reorder at {i.reorder_level} · {i.part_name}</span>
              </span>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

function RecentActivity({ events }: { events: AuditEvent[] }) {
  return (
    <Card title="Recent activity" subtitle="From the hash-chained audit trail" padded={false}
      actions={<Link to="/audit" className="text-[13px] font-medium text-brand-700 hover:underline">Audit trail</Link>}>
      <ol className="divide-y divide-slate-100">
        {events.slice(0, 8).map((e) => {
          const to = auditLink(e);
          const body = (
            <>
              <AuditGlyph action={e.action} className="size-7 [&>svg]:size-3.5" />
              <span className="min-w-0 flex-1">
                <span className="line-clamp-2 block text-[13px] leading-5 text-slate-800">{e.summary}</span>
                <span className="block text-xs text-slate-500">{e.actor_name} · {ago(e.at)}</span>
              </span>
            </>
          );
          return (
            <li key={e.id}>
              {to ? <Link to={to} className="flex gap-3 px-4 py-3 transition hover:bg-slate-50 sm:px-6">{body}</Link> : <div className="flex gap-3 px-4 py-3 sm:px-6">{body}</div>}
            </li>
          );
        })}
      </ol>
    </Card>
  );
}
