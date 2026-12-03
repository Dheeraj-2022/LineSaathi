/** Evidence panels on the Analytics page: the plant's own baseline (replacing survey figures) and floor voice quality. */
import { AlertTriangle, Upload } from "lucide-react";
import { useRef, useState, type ReactNode } from "react";
import { Badge, Button, Card, ErrorBox, Loading, Stat, Table } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { date, duration } from "../lib/format";
import { useApi } from "../lib/hooks";
import type { BaselineReport, BaselineSide, Dist, Share, VoiceQuality } from "../lib/types";

const notMeasured = <span className="text-slate-400">not measured</span>;
const fmtDist = (d: Dist | undefined) => (d && d.n ? <>{duration(d.median)} <span className="text-xs text-slate-400">median · n={d.n}</span></> : notMeasured);
const fmtShare = (s: Share | undefined) => (s && s.denominator ? <>{s.pct}% <span className="text-xs text-slate-400">{s.numerator}/{s.denominator}</span></> : notMeasured);

const ROWS: { key: keyof BaselineSide; label: string; kind: "dist" | "share" }[] = [
  { key: "knowledge_concentration", label: "Critical machines that depend on one person", kind: "share" },
  { key: "recorded_in_system", label: "Breakdowns entered in a system of record", kind: "share" },
  { key: "approval_wait_over_1h", label: "Approvals that took 1 hour or more", kind: "share" },
  { key: "approval_wait_minutes", label: "Approval wait", kind: "dist" },
  { key: "approvals_without_record", label: "Approvals with no written record", kind: "share" },
  { key: "coordination_minutes", label: "Coordination time (report → spare secured)", kind: "dist" },
  { key: "downtime_minutes", label: "Downtime per breakdown", kind: "dist" },
  { key: "record_completeness", label: "Complete records (cause, action, parts, restart)", kind: "share" },
];

export function BaselinePanel() {
  const { can } = useAuth();
  const b = useApi<BaselineReport>("/api/analytics/baseline");
  const file = useRef<HTMLInputElement | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const upload = async (f: File) => {
    setBusy(true);
    setErr(null);
    try {
      await api.upload("/api/baseline/import", f, { label: f.name });
      void b.reload();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
      if (file.current) file.current.value = "";
    }
  };
  const cell = (side: BaselineSide | null, r: (typeof ROWS)[number]): ReactNode =>
    !side ? notMeasured : r.kind === "dist" ? fmtDist(side[r.key] as Dist) : fmtShare(side[r.key] as Share);
  return (
    <Card title="Plant baseline vs LineSaathi"
      subtitle="Measured from this plant's own breakdown register and committed work orders. No survey or industry figures are used."
      actions={can("admin.manage") && (
        <>
          <Button size="sm" loading={busy} onClick={() => file.current?.click()}><Upload className="size-4" /> Import register CSV</Button>
          <input ref={file} type="file" accept=".csv,text/csv" hidden onChange={(e) => e.target.files?.[0] && void upload(e.target.files[0])} />
        </>
      )} padded={false}>
      {b.error && <div className="p-4"><ErrorBox message={b.error} onRetry={b.reload} /></div>}
      {err && <div className="p-4"><ErrorBox message={err} /></div>}
      {!b.data ? <Loading /> : (
        <>
          {b.data.warnings.length > 0 && (
            <div className="space-y-1 border-b border-warn-200/70 bg-warn-50 px-4 py-3 text-xs leading-5 text-warn-900 sm:px-6">
              {b.data.warnings.map((w) => <p key={w} className="flex gap-1.5"><AlertTriangle className="mt-0.5 size-3 shrink-0" />{w}</p>)}
            </div>
          )}
          <Table head={["Measure", "Before: plant register", "With LineSaathi"]}>
            {ROWS.map((r) => (
              <tr key={r.key} className="align-top">
                <td className="px-4 py-2.5"><p className="text-slate-800">{r.label}</p><p className="text-xs text-slate-400">{b.data!.definitions[r.key]}</p></td>
                <td className="px-4 py-2.5 tabular">{cell(b.data!.before, r)}</td>
                <td className="px-4 py-2.5 tabular">{cell(b.data!.with_linesaathi, r)}</td>
              </tr>
            ))}
          </Table>
          <div className="border-t border-slate-100 px-4 py-3 text-xs leading-5 text-slate-500 sm:px-6">
            {b.data.source.imports.length === 0
              ? <>Register columns: date, machine, reported_at, restarted_at (required) + part_secured_at, approval_requested_at, approved_at, approval_channel, fixed_by, cause, action, parts, recorded_in_cmms. Template: docs/templates/breakdown_register_template.csv</>
              : b.data.source.imports.map((i) => (
                <p key={i.id}>Source: <b>{i.label}</b>, {i.rows} breakdowns, {date(i.period_start)} to {date(i.period_end)}{i.rejected_rows ? `, ${i.rejected_rows} rows rejected` : ""}{i.unmatched_machines.length ? `, unmatched machines: ${i.unmatched_machines.join(", ")}` : ""}. Imported by {i.imported_by_name}.</p>
              ))}
            {b.data.source.demo_data && <Badge tone="amber" className="ml-1">demo organisation</Badge>}
          </div>
        </>
      )}
    </Card>
  );
}

export function VoiceQualityPanel() {
  const v = useApi<VoiceQuality>("/api/analytics/voice-quality?days=30");
  if (v.error) return <ErrorBox message={v.error} onRetry={v.reload} />;
  if (!v.data) return <Loading />;
  const q = v.data;
  const ms = (x: number | null) => (x == null ? "—" : `${x} ms`);
  return (
    <Card title="Voice on the shop floor (30 days)" subtitle="Measured on the tablet for every push-to-talk utterance, and by the Live bridge for every barge-in" padded={false}>
      <div className="grid grid-cols-2 gap-3 p-4 sm:gap-4 sm:p-6">
        <Stat label="Utterances measured" value={q.utterances} hint={`${q.sessions} sessions`} />
        <Stat label="Median SNR" value={q.snr_db.median != null ? `${q.snr_db.median} dB` : "—"} hint={q.snr_db.p10 != null ? `noisiest 10%: ≤ ${q.snr_db.p10} dB` : "after browser noise suppression"} />
        <Stat label="Barge-ins" value={q.barge_in.count} hint={`stop ${ms(q.barge_in.playback_stop_ms_median)} · Gemini ack ${ms(q.barge_in.ack_ms_median)}`} />
        <Stat label="Stale audio dropped" value={q.barge_in.stale_audio_chunks_dropped} hint="agent audio that would have played over the technician" />
      </div>
      <Table head={["Noise level (session median SNR)", "Utterances", "Read-backs", "Rejected by technician"]}>
        {q.by_noise_band.map((b) => (
          <tr key={b.band}>
            <td className="px-4 py-2.5">{b.band}</td>
            <td className="px-4 py-2.5 tabular">{b.utterances}</td>
            <td className="px-4 py-2.5 tabular">{b.readbacks}</td>
            <td className="px-4 py-2.5 tabular">{b.rejected_pct == null ? "—" : <Badge tone={b.rejected_pct > q.stop_rule.threshold_pct ? "red" : "green"}>{b.rejected_pct}% ({b.rejected})</Badge>}</td>
          </tr>
        ))}
      </Table>
      <p className="border-t border-slate-100 px-4 py-3 text-xs leading-5 text-slate-500 sm:px-6">
        Stop rule (submission): mis-capture above {q.stop_rule.threshold_pct}% in floor noise → <b>{q.stop_rule.status}</b>. Rejected read-backs are a proxy for mis-capture;
        the scripted floor test (docs/TESTING.md) measures it exactly. {q.barge_in.note}
      </p>
    </Card>
  );
}
