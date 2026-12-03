import { BarChart3, Table2 } from "lucide-react";
import { useState, type ReactNode } from "react";
import { cx } from "./ui";

/** Charts follow the dataviz method: one validated hue for a single series (brand blue #2563eb, 5.2:1 on white),
 *  bars <= 24px with a 4px rounded data end and a square baseline, hairline grid, value at the tip, labels only on
 *  the extreme and the latest column, a hover AND keyboard-focus tooltip on every mark (value first), and a table
 *  view for every chart. */
const SERIES = "#2563eb";
const SERIES_HOVER = "#1e40af";
/** Ordinal ramp for the work-order pipeline (validated --ordinal: monotone L, adjacent dL >= 0.06, light end 2.54:1). */
export const STAGE_RAMP = ["#60a5fa", "#3b82f6", "#2563eb", "#1e40af", "#172554"];

interface Datum { label: string; value: number; detail?: string }

function Tip({ x, y, value, label, detail }: { x: number; y: number; value: string; label: string; detail?: string }) {
  return (
    <div role="tooltip" className="pointer-events-none absolute z-20 -translate-x-1/2 -translate-y-full whitespace-nowrap rounded-lg bg-navy-900 px-3 py-2 text-xs text-white shadow-pop"
      style={{ left: x, top: y - 10 }}>
      <p className="text-[13px] font-semibold tabular-nums">{value}</p>
      <p className="text-slate-300">{label}</p>
      {detail && <p className="text-slate-400">{detail}</p>}
    </div>
  );
}

export function ChartFrame({ title, subtitle, table, children, actions, className }:
  { title: string; subtitle?: string; table: { head: string[]; rows: (string | number)[][] }; children: ReactNode; actions?: ReactNode; className?: string }) {
  const [asTable, setAsTable] = useState(false);
  return (
    <section className={cx("min-w-0 rounded-xl border border-slate-200/80 bg-white shadow-card", className)}>
      <div className="flex items-start justify-between gap-3 border-b border-slate-100 px-4 py-3.5 sm:px-6 sm:py-4">
        <div className="min-w-0">
          <h3 className="text-sm font-semibold text-slate-900">{title}</h3>
          {subtitle && <p className="mt-0.5 text-[13px] leading-5 text-slate-500">{subtitle}</p>}
        </div>
        <div className="flex shrink-0 items-center gap-2">
          {actions}
          <button type="button" onClick={() => setAsTable((t) => !t)} aria-pressed={asTable}
            className="inline-flex h-7 items-center gap-1.5 rounded-md px-2 text-xs font-medium text-slate-500 ring-1 ring-inset ring-slate-200 transition hover:bg-slate-50 hover:text-slate-800">
            {asTable ? <><BarChart3 className="size-3.5" /> Chart</> : <><Table2 className="size-3.5" /> Table</>}
          </button>
        </div>
      </div>
      <div className="p-4 sm:p-6">
        {asTable ? (
          <div className="max-h-80 overflow-auto scrollbar-thin">
            <table className="w-full text-sm">
              <thead><tr className="text-left text-xs text-slate-500">{table.head.map((h) => <th key={h} scope="col" className="pb-2 font-medium">{h}</th>)}</tr></thead>
              <tbody className="divide-y divide-slate-100">
                {table.rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j} className={cx("py-2 text-slate-700", j > 0 && "tabular-nums")}>{c}</td>)}</tr>)}
              </tbody>
            </table>
            {table.rows.length === 0 && <p className="py-6 text-center text-sm text-slate-500">No data in this period</p>}
          </div>
        ) : children}
      </div>
    </section>
  );
}

/** Ranked horizontal bars: magnitude by category, one hue, value at the bar tip. */
export function HBars({ data, format = (v) => String(v), empty = "No data in this period" }: { data: Datum[]; format?: (v: number) => string; empty?: string }) {
  const [h, setH] = useState<{ i: number; x: number; y: number } | null>(null);
  if (!data.length) return <p className="py-8 text-center text-sm text-slate-500">{empty}</p>;
  const max = Math.max(...data.map((d) => d.value), 1);
  return (
    <div className="relative space-y-2" onMouseLeave={() => setH(null)}>
      {data.map((d, i) => (
        <div key={d.label} tabIndex={0} aria-label={`${d.label}: ${format(d.value)}`}
          className="grid grid-cols-[minmax(84px,32%)_1fr] items-center gap-3 rounded-md outline-none focus-visible:ring-2 focus-visible:ring-brand-500"
          onMouseMove={(e) => { const r = e.currentTarget.parentElement!.getBoundingClientRect(); setH({ i, x: e.clientX - r.left, y: e.clientY - r.top }); }}
          onFocus={(e) => { const r = e.currentTarget.parentElement!.getBoundingClientRect(); const b = e.currentTarget.getBoundingClientRect(); setH({ i, x: b.left - r.left + b.width * 0.66, y: b.top - r.top }); }}
          onBlur={() => setH(null)}>
          <span className="truncate text-[13px] text-slate-600" title={d.label}>{d.label}</span>
          <div className="flex h-7 items-center gap-2">
            <div className="h-5 rounded-r-[4px] transition-[background-color,width] duration-300" style={{ width: `${Math.max(1.5, (d.value / max) * 82)}%`, background: h?.i === i ? SERIES_HOVER : SERIES }} />
            <span className="text-xs font-medium text-slate-700 tabular-nums">{format(d.value)}</span>
          </div>
        </div>
      ))}
      {h && <Tip x={h.x} y={h.y} value={format(data[h.i].value)} label={data[h.i].label} detail={data[h.i].detail} />}
    </div>
  );
}

/** Columns over time, one hue. Direct labels only on the maximum and the latest column. */
export function Columns({ data, format = (v) => String(v), height = 180 }: { data: Datum[]; format?: (v: number) => string; height?: number }) {
  const [h, setH] = useState<{ i: number; x: number; y: number } | null>(null);
  if (!data.length) return <p className="py-8 text-center text-sm text-slate-500">No data in this period</p>;
  const max = Math.max(...data.map((d) => d.value), 1);
  const maxI = data.findIndex((d) => d.value === max);
  const ticks = Array.from(new Set([0, Math.round(max / 2), max]));
  const every = Math.ceil(data.length / 8);
  return (
    <div className="relative" style={{ height: height + 28 }} onMouseLeave={() => setH(null)}>
      {ticks.map((t) => (
        <div key={t} className="absolute inset-x-0 flex items-center gap-2" style={{ bottom: 28 + (t / max) * height }}>
          <span className="w-8 text-right text-[11px] leading-none text-slate-400 tabular-nums">{format(t)}</span>
          <div className={cx("h-px flex-1", t === 0 ? "bg-slate-300" : "bg-slate-100")} />
        </div>
      ))}
      <div className="absolute bottom-7 left-10 right-0 flex items-end gap-[2px]" style={{ height }}>
        {data.map((d, i) => {
          const bh = (d.value / max) * height;
          const label = (i === maxI || i === data.length - 1) && d.value > 0;
          return (
            <div key={d.label} tabIndex={0} aria-label={`${d.label}: ${format(d.value)}${d.detail ? `, ${d.detail}` : ""}`}
              className="relative flex h-full flex-1 items-end justify-center rounded-sm outline-none focus-visible:ring-2 focus-visible:ring-brand-500"
              onMouseMove={(e) => { const r = e.currentTarget.parentElement!.parentElement!.getBoundingClientRect(); setH({ i, x: e.clientX - r.left, y: e.clientY - r.top }); }}
              onFocus={(e) => { const r = e.currentTarget.parentElement!.parentElement!.getBoundingClientRect(); const b = e.currentTarget.getBoundingClientRect(); setH({ i, x: b.left - r.left + b.width / 2, y: b.bottom - r.top - bh }); }}
              onBlur={() => setH(null)}>
              {label && <span className="absolute text-[11px] font-medium text-slate-700 tabular-nums" style={{ bottom: bh + 4 }}>{format(d.value)}</span>}
              <div className="w-full max-w-6 rounded-t-[4px] transition-[background-color,height] duration-300"
                style={{ height: Math.max(d.value > 0 ? 2 : 0, bh), background: h?.i === i ? SERIES_HOVER : SERIES }} />
            </div>
          );
        })}
      </div>
      <div className="absolute bottom-0 left-10 right-0 flex gap-[2px]">
        {data.map((d, i) => <span key={d.label} className="flex-1 truncate text-center text-[11px] text-slate-400">{i % every === 0 ? d.label : ""}</span>)}
      </div>
      {h && <Tip x={h.x} y={h.y} value={format(data[h.i].value)} label={data[h.i].label} detail={data[h.i].detail} />}
    </div>
  );
}

/** Thin segmented bar (8px, no text) above a list that names each part and gives its amount. Parts at zero draw nothing. */
export function SegmentedBar({ parts, total, label }: { parts: { key: string; label: string; value: number; color: string }[]; total?: number; label: string }) {
  const sum = total ?? parts.reduce((s, p) => s + p.value, 0);
  const [h, setH] = useState<string | null>(null);
  if (sum <= 0) return <div className="h-2 w-full rounded-full bg-slate-100" role="img" aria-label={`${label}: none`} />;
  return (
    <div className="flex h-2 w-full gap-[2px]" role="img" aria-label={`${label}: ${parts.filter((p) => p.value).map((p) => `${p.label} ${p.value}`).join(", ")}`}>
      {parts.filter((p) => p.value > 0).map((p) => (
        <div key={p.key} className="h-full rounded-full transition-opacity first:rounded-l-full last:rounded-r-full" title={`${p.label}: ${p.value}`}
          onMouseEnter={() => setH(p.key)} onMouseLeave={() => setH(null)}
          style={{ width: `${(p.value / sum) * 100}%`, background: p.color, opacity: h && h !== p.key ? 0.45 : 1 }} />
      ))}
    </div>
  );
}
