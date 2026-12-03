import { AlertTriangle, BadgeCheck, CheckCircle2, Clock, FileClock, Square, Volume2, Wrench } from "lucide-react";
import { useState } from "react";
import { Page } from "../components/Layout";
import { useToast } from "../components/toast";
import { Avatar, Button, Card, cx, Empty, ErrorBox, PageHeader, PageSkeleton, Segmented, Stat } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { dateTime, duration, LANGS, speechLang } from "../lib/format";
import { useApi } from "../lib/hooks";
import { speak, stopSpeaking } from "../lib/speech";
import type { Handover } from "../lib/types";

export function Handovers() {
  const { can, user } = useAuth();
  const toast = useToast();
  const list = useApi<Handover[]>("/api/handovers");
  const [hours, setHours] = useState(8);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [sel, setSel] = useState<string | null>(null);
  const [lang, setLang] = useState(user?.preferred_language ?? "en");
  const [reading, setReading] = useState(false);
  const gen = async () => {
    setBusy(true);
    setErr(null);
    try {
      const h = await api.post<Handover>("/api/handovers", { hours, languages: ["en", "hi", "ta", "kn", "te"] });
      await list.reload();
      setSel(h.id);
      toast.push("Handover generated from committed records", "green");
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  const current = (list.data ?? []).find((h) => h.id === sel) ?? list.data?.[0];
  const langs = current ? LANGS.filter((l) => current.languages.includes(l.code)) : [];
  const text = current ? current.summaries[lang] ?? current.summaries.en : "";
  const readAloud = () => {
    if (reading) { stopSpeaking(); setReading(false); return; }
    setReading(true);
    speak(text, speechLang(lang), () => setReading(false));
  };

  return (
    <Page wide>
      <PageHeader title="Shift handover" subtitle="Written from committed records only, then given to each person in their own language."
        actions={can("handover.generate") && <>
          <Segmented label="Period" value={hours} onChange={setHours} options={[8, 12, 24].map((h) => ({ value: h, label: `Last ${h} h` }))} />
          <Button variant="primary" onClick={gen} loading={busy}><FileClock className="size-4" /> Generate handover</Button>
        </>} />
      {err && <div className="mb-4"><ErrorBox message={err} /></div>}
      {list.error && <div className="mb-4"><ErrorBox message={list.error} onRetry={list.reload} /></div>}
      {list.loading && !list.data ? <PageSkeleton stats={4} rows={6} /> : !current ? (
        <Card><Empty icon={<FileClock />} title="No handovers yet" hint={can("handover.generate") ? "Generate one at the end of the shift. It summarises what closed, what is still open and what is waiting for approval." : "Your supervisor generates one at the end of each shift."} /></Card>
      ) : (
        <div className="grid gap-6 lg:grid-cols-4">
          <Card title="Previous handovers" padded={false} className="lg:col-span-1">
            <ul className="max-h-[560px] divide-y divide-slate-100 overflow-y-auto scrollbar-thin">
              {(list.data ?? []).map((h) => (
                <li key={h.id}>
                  <button type="button" onClick={() => setSel(h.id)} aria-current={h.id === current.id}
                    className={cx("relative flex w-full gap-3 px-4 py-3 text-left transition hover:bg-slate-50 sm:px-5", h.id === current.id && "bg-brand-50/60")}>
                    {h.id === current.id && <span className="absolute inset-y-2 left-0 w-[3px] rounded-r-full bg-brand-600" aria-hidden />}
                    <Avatar name={h.generated_by_name} size="sm" />
                    <span className="min-w-0">
                      <span className="block text-[13px] font-medium text-slate-900">{dateTime(h.generated_at)}</span>
                      <span className="block truncate text-xs text-slate-500">{h.generated_by_name} · last {h.hours} h</span>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          </Card>
          <div className="min-w-0 space-y-5 lg:col-span-3">
            <div className="grid grid-cols-2 gap-3 sm:gap-4 xl:grid-cols-5">
              <Stat label="Closed" value={current.stats.closed} tone={current.stats.closed ? "green" : undefined} icon={<CheckCircle2 />} />
              <Stat label="Still open" value={current.stats.open} tone={current.stats.open ? "red" : undefined} icon={<Wrench />} />
              <Stat label="Awaiting approval" value={current.stats.pending_approvals} tone={current.stats.pending_approvals ? "amber" : undefined} icon={<BadgeCheck />} />
              <Stat label="Stock mismatches" value={current.stats.mismatches} tone={current.stats.mismatches ? "amber" : undefined} icon={<AlertTriangle />} />
              <Stat label="Downtime closed" value={duration(current.stats.downtime_minutes)} icon={<Clock />} className="col-span-2 xl:col-span-1" />
            </div>
            <Card title="Handover note" subtitle={`${current.generated_by_name} · ${dateTime(current.generated_at)} · covers the last ${current.hours} hours`}
              actions={<Button size="sm" variant={reading ? "primary" : "secondary"} onClick={readAloud}>{reading ? <><Square className="size-3.5" /> Stop</> : <><Volume2 className="size-4" /> Read aloud</>}</Button>}>
              {langs.length > 1 && (
                <div className="mb-4">
                  <Segmented label="Language" value={lang} onChange={(v) => { stopSpeaking(); setReading(false); setLang(v); }}
                    options={langs.map((l) => ({ value: l.code, label: l.label.split(" ")[0] }))} />
                </div>
              )}
              <div lang={lang} className="whitespace-pre-wrap rounded-xl bg-slate-50/70 p-4 text-[15px] leading-7 text-slate-800 ring-1 ring-inset ring-slate-200/70 sm:p-5">{text}</div>
            </Card>
          </div>
        </div>
      )}
    </Page>
  );
}
