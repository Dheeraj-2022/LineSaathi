import { useState, type ReactNode } from "react";
import { cx } from "./ui";

/** Single-series charts (one hue), per the dataviz spec: <=24px bars, 4px rounded data-end, hairline grid,
 *  hover tooltip on every mark, selective direct labels, and a table view for accessibility. */
const SERIES = "#257de0";
const SERIES_HOVER = "#1b64b8";

interface Datum { label: string; value: number; detail?: string }

function useHover() {
  const [h, setH] = useState<{ i: number; x: number; y: number } | null>(null);
  return { h, setH };
}

function Tip({ x, y, children }: { x: number; y: number; children: ReactNode }) {
  return (
    <div className="pointer-events-none absolute z-10 -translate-x-1/2 -translate-y-full rounded-md bg-ink-900 px-2.5 py-1.5 text-xs text-white shadow-lg" style={{ left: x, top: y - 8 }}>
      {children}
    </div>
  );
}

export function ChartFrame({ title, subtitle, table, children }: { title: string; subtitle?: string; table: { head: string[]; rows: (string | number)[][] }; children: ReactNode }) {
  const [asTable, setAsTable] = useState(false);
  return (
    <div className="rounded-xl border border-slate-200 bg-white">
      <div className="flex items-start justify-between gap-2 border-b border-slate-100 px-5 py-3.5">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">{title}</h3>
          {subtitle && <p className="mt-0.5 text-xs text-slate-500">{subtitle}</p>}
        </div>
        <button onClick={() => setAsTable((t) => !t)} className="shrink-0 text-xs font-medium text-slate-500 hover:text-slate-800">{asTable ? "Chart" : "Table"}</button>
      </div>
      <div className="p-5">
        {asTable ? (
          <table className="w-full text-sm">
            <thead><tr className="text-left text-xs text-slate-500">{table.head.map((h) => <th key={h} className="pb-2 font-medium">{h}</th>)}</tr></thead>
            <tbody className="divide-y divide-slate-100">{table.rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j} className={cx("py-1.5", j > 0 && "tabular")}>{c}</td>)}</tr>)}</tbody>
          </table>
        ) : children}
      </div>
    </div>
  );
}

/** Horizontal bars: magnitude by category. Value at the bar tip. */
export function HBars({ data, format = (v) => String(v), empty = "No data" }: { data: Datum[]; format?: (v: number) => string; empty?: string }) {
  const { h, setH } = useHover();
  if (!data.length) return <p className="py-6 text-center text-sm text-slate-500">{empty}</p>;
  const max = Math.max(...data.map((d) => d.value), 1);
  return (
    <div className="relative space-y-2.5" onMouseLeave={() => setH(null)}>
      {data.map((d, i) => (
        <div key={d.label} className="grid grid-cols-[minmax(80px,30%)_1fr] items-center gap-3"
          onMouseMove={(e) => { const r = e.currentTarget.parentElement!.getBoundingClientRect(); setH({ i, x: e.clientX - r.left, y: e.clientY - r.top }); }}>
          <span className="truncate text-xs text-slate-600" title={d.label}>{d.label}</span>
          <div className="flex h-6 items-center gap-2">
            <div className="h-5 rounded-r-[4px] transition-colors" style={{ width: `${Math.max(1.5, (d.value / max) * 85)}%`, background: h?.i === i ? SERIES_HOVER : SERIES }} />
            <span className="text-xs font-medium text-slate-700 tabular">{format(d.value)}</span>
          </div>
        </div>
      ))}
      {h && <Tip x={h.x} y={h.y}><b>{data[h.i].label}</b><br />{format(data[h.i].value)}{data[h.i].detail && <><br />{data[h.i].detail}</>}</Tip>}
    </div>
  );
}

/** Columns over time. Labels only on the max and the latest column. */
export function Columns({ data, format = (v) => String(v), height = 180 }: { data: Datum[]; format?: (v: number) => string; height?: number }) {
  const { h, setH } = useHover();
  if (!data.length) return <p className="py-6 text-center text-sm text-slate-500">No data in this period</p>;
  const max = Math.max(...data.map((d) => d.value), 1);
  const maxI = data.findIndex((d) => d.value === max);
  const ticks = Array.from(new Set([0, Math.round(max / 2), max]));
  return (
    <div className="relative" style={{ height: height + 24 }} onMouseLeave={() => setH(null)}>
      {ticks.map((t) => (
        <div key={t} className="absolute inset-x-0 flex items-center gap-2" style={{ bottom: 24 + (t / max) * height }}>
          <span className="w-8 text-right text-[10px] text-slate-400 tabular">{format(t)}</span>
          <div className="h-px flex-1 bg-slate-100" />
        </div>
      ))}
      <div className="absolute bottom-6 left-10 right-0 flex items-end gap-[2px]" style={{ height }}>
        {data.map((d, i) => {
          const bh = (d.value / max) * height;
          const label = i === maxI || i === data.length - 1;
          return (
            <div key={d.label} className="relative flex h-full flex-1 items-end justify-center"
              onMouseMove={(e) => { const r = e.currentTarget.parentElement!.parentElement!.getBoundingClientRect(); setH({ i, x: e.clientX - r.left, y: e.clientY - r.top }); }}>
              {label && d.value > 0 && <span className="absolute text-[10px] font-medium text-slate-700 tabular" style={{ bottom: bh + 3 }}>{format(d.value)}</span>}
              <div className="w-full max-w-6 rounded-t-[4px] transition-colors" style={{ height: Math.max(d.value > 0 ? 2 : 0, bh), background: h?.i === i ? SERIES_HOVER : SERIES }} />
            </div>
          );
        })}
      </div>
      <div className="absolute bottom-0 left-10 right-0 flex gap-[2px]">
        {data.map((d, i) => <span key={d.label} className="flex-1 truncate text-center text-[10px] text-slate-400">{i % Math.ceil(data.length / 8) === 0 ? d.label : ""}</span>)}
      </div>
      {h && <Tip x={h.x} y={h.y}><b>{data[h.i].label}</b><br />{format(data[h.i].value)}{data[h.i].detail && <><br />{data[h.i].detail}</>}</Tip>}
    </div>
  );
}
