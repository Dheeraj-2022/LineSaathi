import { BadgeCheck, ClipboardList, Clock, Repeat, ShieldCheck, Timer, Wrench } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { ChartFrame, Columns, HBars } from "../components/charts";
import { Page } from "../components/Layout";
import { Card, Empty, ErrorBox, PageHeader, PageSkeleton, Segmented, Stat, Table } from "../components/ui";
import { date, duration } from "../lib/format";
import { useApi } from "../lib/hooks";
import type { Kpis } from "../lib/types";
import { BaselinePanel, VoiceQualityPanel } from "./Evidence";

const RANGES = [30, 90, 180, 365];

export function Analytics() {
  const [days, setDays] = useState(90);
  const k = useApi<Kpis>(`/api/analytics/kpis?days=${days}`);
  const hours = (m: number) => `${(m / 60).toFixed(m >= 600 ? 0 : 1)} h`;
  return (
    <Page wide>
      <PageHeader title="Analytics" subtitle="Computed only from committed work orders and maintenance records. No estimates, no survey figures."
        actions={<Segmented label="Period" value={days} onChange={setDays} options={RANGES.map((r) => ({ value: r, label: `${r} days` }))} />} />
      {k.error && <div className="mb-4"><ErrorBox message={k.error} onRetry={k.reload} /></div>}
      {!k.data ? (!k.error && <PageSkeleton stats={6} rows={6} />) : (
        <>
          <div className="mb-6 grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-3 2xl:grid-cols-6">
            <Stat label="Breakdowns" value={k.data.breakdowns} icon={<Wrench />} hint={`${k.data.closed_work_orders} work orders closed`} />
            <Stat label="Mean time to repair" value={duration(k.data.mttr_minutes)} icon={<Timer />} hint="Report to verified restart" />
            <Stat label="Total downtime" value={hours(k.data.total_downtime_minutes)} icon={<Clock />} />
            <Stat label="Approval turnaround" value={duration(k.data.approval_turnaround_minutes)} icon={<BadgeCheck />} hint="Request to decision" />
            <Stat label="Open work orders" value={k.data.open_work_orders} icon={<ClipboardList />} tone={k.data.open_work_orders ? "amber" : undefined} to="/work-orders" />
            <Stat label="Record completeness" value={k.data.record_completeness_pct != null ? `${k.data.record_completeness_pct}%` : "—"} icon={<ShieldCheck />}
              tone={k.data.record_completeness_pct != null && k.data.record_completeness_pct >= 90 ? "green" : undefined} hint="Cause, action and restart all recorded" />
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <ChartFrame title="Breakdowns per week" subtitle="Count of recorded breakdowns"
              table={{ head: ["Week of", "Breakdowns", "Downtime"], rows: k.data.weekly.map((w) => [date(w.week), w.breakdowns, duration(w.downtime_minutes)]) }}>
              <Columns data={k.data.weekly.map((w) => ({ label: date(w.week).replace(/ \d{4}$/, ""), value: w.breakdowns, detail: `${duration(w.downtime_minutes)} downtime` }))} />
            </ChartFrame>
            <ChartFrame title="Downtime by production line" subtitle="Hours, including breakdowns still open"
              table={{ head: ["Line", "Downtime"], rows: k.data.downtime_by_line.map((l) => [l.line, duration(l.minutes)]) }}>
              <HBars data={[...k.data.downtime_by_line].sort((a, b) => b.minutes - a.minutes).map((l) => ({ label: l.line, value: l.minutes }))} format={hours} />
            </ChartFrame>
            <ChartFrame title="Failure causes" subtitle="Breakdowns by recorded root cause"
              table={{ head: ["Cause", "Breakdowns"], rows: k.data.by_cause.map((c) => [c.cause, c.count]) }}>
              <HBars data={k.data.by_cause.map((c) => ({ label: c.cause, value: c.count }))} />
            </ChartFrame>
            <Card title="Repeat failures" subtitle="Machines with two or more breakdowns in the period" icon={<Repeat className="size-4" />} padded={false}>
              {k.data.repeat_failures.length === 0 ? <Empty compact icon={<Repeat />} title="No repeat failures in this period" /> : (
                <Table head={["Machine", "Line", "Failures", "Most common cause"]}>
                  {k.data.repeat_failures.map((r) => (
                    <tr key={r.asset_id} className="relative transition hover:bg-slate-50/80">
                      <td className="px-4 py-3"><Link to={`/assets/${r.asset_id}`} className="font-mono font-medium text-slate-900 after:absolute after:inset-0">{r.asset_code}</Link><p className="text-xs text-slate-500">{r.asset_name}</p></td>
                      <td className="px-4 py-3 text-[13px] text-slate-600">{r.line}</td>
                      <td className="px-4 py-3 text-sm font-semibold text-slate-900 tabular-nums">{r.failures}</td>
                      <td className="px-4 py-3 text-[13px] text-slate-600">{r.top_cause ?? "—"}</td>
                    </tr>
                  ))}
                </Table>
              )}
            </Card>
          </div>

          <div className="mb-4 mt-10">
            <h2 className="text-base font-semibold text-slate-900">Evidence</h2>
            <p className="mt-0.5 text-sm text-slate-500">This plant's own breakdown register against what LineSaathi recorded, and how voice holds up on the floor.</p>
          </div>
          <div className="grid gap-6 xl:grid-cols-2">
            <BaselinePanel />
            <VoiceQualityPanel />
          </div>
        </>
      )}
    </Page>
  );
}
