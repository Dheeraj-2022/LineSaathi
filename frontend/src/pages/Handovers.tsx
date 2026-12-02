import { FileClock, Volume2 } from "lucide-react";
import { useState } from "react";
import { Page } from "../components/Layout";
import { Button, Card, cx, Empty, ErrorBox, Loading, PageHeader, Stat } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { dateTime, duration, LANGS, speechLang } from "../lib/format";
import { useApi } from "../lib/hooks";
import { speak } from "../lib/speech";
import type { Handover } from "../lib/types";

export function Handovers() {
  const { can, user } = useAuth();
  const list = useApi<Handover[]>("/api/handovers");
  const [hours, setHours] = useState(8);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [sel, setSel] = useState<string | null>(null);
  const [lang, setLang] = useState(user?.preferred_language ?? "en");
  const gen = async () => {
    setBusy(true);
    setErr(null);
    try {
      const h = await api.post<Handover>("/api/handovers", { hours, languages: ["en", "hi", "ta", "kn", "te"] });
      await list.reload();
      setSel(h.id);
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  const current = (list.data ?? []).find((h) => h.id === sel) ?? list.data?.[0];
  return (
    <Page>
      <PageHeader title="Shift handover" subtitle="Generated from committed records only — in each person's language"
        actions={can("handover.generate") && <>
          <select className="rounded-lg bg-white px-2.5 py-2 text-sm ring-1 ring-slate-300" value={hours} onChange={(e) => setHours(Number(e.target.value))}>
            {[8, 12, 24].map((h) => <option key={h} value={h}>Last {h} h</option>)}
          </select>
          <Button variant="primary" onClick={gen} loading={busy}><FileClock className="size-4" /> Generate handover</Button>
        </>} />
      {err && <div className="mb-4"><ErrorBox message={err} /></div>}
      {list.loading && !list.data ? <Loading /> : !current ? <Card><Empty title="No handovers yet" hint="Generate one at the end of the shift." /></Card> : (
        <div className="grid gap-6 lg:grid-cols-4">
          <Card title="History" padded={false} className="lg:col-span-1">
            <ul className="divide-y divide-slate-100">
              {(list.data ?? []).map((h) => (
                <li key={h.id}><button onClick={() => setSel(h.id)} className={cx("w-full px-4 py-3 text-left text-sm hover:bg-slate-50", h.id === current.id && "bg-amber-50/60")}>
                  <p className="font-medium">{dateTime(h.generated_at)}</p><p className="text-xs text-slate-500">{h.generated_by_name} · {h.hours} h</p>
                </button></li>
              ))}
            </ul>
          </Card>
          <div className="space-y-4 lg:col-span-3">
            <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
              <Stat label="Closed" value={current.stats.closed} tone="green" />
              <Stat label="Still open" value={current.stats.open} tone={current.stats.open ? "red" : undefined} />
              <Stat label="Awaiting approval" value={current.stats.pending_approvals} tone={current.stats.pending_approvals ? "amber" : undefined} />
              <Stat label="Downtime closed" value={duration(current.stats.downtime_minutes)} />
            </div>
            <Card title="Handover note" actions={<>
              <div className="flex rounded-lg bg-slate-100 p-0.5">
                {LANGS.filter((l) => current.languages.includes(l.code)).map((l) => (
                  <button key={l.code} onClick={() => setLang(l.code)} className={cx("rounded-md px-2.5 py-1 text-xs", lang === l.code ? "bg-white font-medium shadow-sm" : "text-slate-600")}>{l.label.split(" ")[0]}</button>
                ))}
              </div>
              <Button size="sm" variant="ghost" onClick={() => speak(current.summaries[lang] ?? "", speechLang(lang))}><Volume2 className="size-4" /> Read aloud</Button>
            </>}>
              <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-slate-700">{current.summaries[lang] ?? current.summaries.en}</pre>
            </Card>
          </div>
        </div>
      )}
    </Page>
  );
}
