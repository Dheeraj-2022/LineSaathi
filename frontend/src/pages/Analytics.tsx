import { useState } from "react";
import { Link } from "react-router-dom";
import { ChartFrame, Columns, HBars } from "../components/charts";
import { Page } from "../components/Layout";
import { Badge, Card, ErrorBox, Loading, PageHeader, Stat, Table } from "../components/ui";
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
    <Page>
      <PageHeader title="Maintenance analytics" subtitle="Computed from committed work orders and maintenance records"
        actions={
          <div className="flex rounded-lg bg-white p-0.5 ring-1 ring-slate-200">
            {RANGES.map((r) => (
              <button key={r} onClick={() => setDays(r)} className={`rounded-md px-3 py-1.5 text-xs font-medium ${r === days ? "bg-ink-900 text-white" : "text-slate-600 hover:bg-slate-50"}`}>{r} d</button>
            ))}
          </div>
        } />
      {k.error && <ErrorBox message={k.error} onRetry={k.reload} />}
      {!k.data ? <Loading /> : (
        <>
          <div className="mb-6 grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-6">
            <Stat label="Breakdowns" value={k.data.breakdowns} />
            <Stat label="MTTR" value={duration(k.data.mttr_minutes)} hint="mean time to restart" />
            <Stat label="Total downtime" value={hours(k.data.total_downtime_minutes)} />
            <Stat label="Approval turnaround" value={duration(k.data.approval_turnaround_minutes)} />
            <Stat label="Open work orders" value={k.data.open_work_orders} tone={k.data.open_work_orders ? "amber" : undefined} />
            <Stat label="Record completeness" value={k.data.record_completeness_pct != null ? `${k.data.record_completeness_pct}%` : "—"} tone="green" />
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
            <Card title="Repeat failures" subtitle="Assets with two or more breakdowns in the period" padded={false}>
              <Table head={["Asset", "Line", "Failures", "Most common cause"]}>
                {k.data.repeat_failures.map((r) => (
                  <tr key={r.asset_id} className="hover:bg-slate-50">
                    <td className="px-4 py-2.5"><Link to={`/assets/${r.asset_id}`} className="font-mono font-medium hover:underline">{r.asset_code}</Link> <span className="text-slate-500">{r.asset_name}</span></td>
                    <td className="px-4 py-2.5 text-slate-600">{r.line}</td>
                    <td className="px-4 py-2.5"><Badge tone="red">{r.failures}</Badge></td>
                    <td className="px-4 py-2.5 text-slate-600">{r.top_cause}</td>
                  </tr>
                ))}
              </Table>
              {k.data.repeat_failures.length === 0 && <p className="p-5 text-center text-sm text-slate-500">No repeat failures in this period.</p>}
            </Card>
          </div>
          <div className="mt-6 grid gap-6 xl:grid-cols-2">
            <BaselinePanel />
            <VoiceQualityPanel />
          </div>
        </>
      )}
    </Page>
  );
}
