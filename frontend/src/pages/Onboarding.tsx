import { Check, Factory, Gauge, Plus, Rows3 } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { LogoMark } from "../components/brand";
import { Badge, Button, Card, cx, ErrorBox, Field, inputCls } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { inr } from "../lib/format";
import type { Factory as FactoryT, Line } from "../lib/types";

const LIMIT_LABEL: Record<string, string> = { technician: "Technician", supervisor: "Supervisor", maintenance_head: "Maintenance Head", plant_admin: "Plant Administrator" };

export function Onboarding() {
  const { user, refresh } = useAuth();
  const nav = useNavigate();
  const [step, setStep] = useState(0);
  const [factory, setFactory] = useState<FactoryT | null>(null);
  const [fname, setFname] = useState("");
  const [floc, setFloc] = useState("");
  const [lines, setLines] = useState<Line[]>([]);
  const [lname, setLname] = useState("Line 1");
  const [limits, setLimits] = useState({ technician: 0, supervisor: 10000, maintenance_head: 100000, plant_admin: 500000 });
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const run = async (fn: () => Promise<void>) => {
    setBusy(true);
    setErr(null);
    try {
      await fn();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };
  const addLine = () => run(async () => {
    if (!factory || !lname.trim()) return;
    const l = await api.post<Line>("/api/lines", { factory_id: factory.id, name: lname });
    setLines([...lines, l]);
    const n = Number(lname.replace(/\D/g, ""));
    setLname(Number.isFinite(n) && n > 0 ? `Line ${n + 1}` : "");
  });

  const steps = [
    { label: "Factory", icon: <Factory /> },
    { label: "Production lines", icon: <Rows3 /> },
    { label: "Spending limits", icon: <Gauge /> },
  ];
  return (
    <div className="min-h-full bg-canvas py-10 sm:py-16">
      <div className="mx-auto max-w-2xl px-4">
        <div className="mb-8 flex items-center gap-3">
          <LogoMark className="size-10" />
          <div>
            <h1 className="text-xl font-semibold tracking-tight text-slate-900">Set up {user?.org_name}</h1>
            <p className="text-sm text-slate-500">Three short steps. Machines, parts and users can be imported afterwards in Settings.</p>
          </div>
        </div>
        <ol className="mb-6 grid grid-cols-3 gap-2" aria-label="Setup steps">
          {steps.map((s, i) => (
            <li key={s.label} aria-current={i === step ? "step" : undefined}
              className={cx("flex items-center gap-2 rounded-xl px-3 py-2.5 text-[13px] ring-1 ring-inset",
                i === step ? "bg-white font-medium text-slate-900 shadow-card ring-brand-300" : i < step ? "bg-ok-50 text-ok-800 ring-ok-200" : "text-slate-500 ring-slate-200")}>
              <span className={cx("flex size-6 shrink-0 items-center justify-center rounded-full text-xs [&>svg]:size-3.5",
                i < step ? "bg-ok-600 text-white" : i === step ? "bg-brand-600 text-white" : "bg-slate-100 text-slate-500")}>
                {i < step ? <Check strokeWidth={3} /> : i + 1}
              </span>
              <span className="truncate">{s.label}</span>
            </li>
          ))}
        </ol>
        {err && <div className="mb-4"><ErrorBox message={err} /></div>}
        {step === 0 && (
          <Card title="Your factory" subtitle="Where the lines and machines are." icon={<Factory className="size-4" />}>
            <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); void run(async () => { setFactory(await api.post<FactoryT>("/api/factories", { name: fname, location: floc })); setStep(1); }); }}>
              <Field label="Factory name"><input className={inputCls} value={fname} onChange={(e) => setFname(e.target.value)} placeholder="e.g. Hosur Plant 1" autoFocus /></Field>
              <Field label="Location"><input className={inputCls} value={floc} onChange={(e) => setFloc(e.target.value)} placeholder="e.g. SIPCOT, Hosur" /></Field>
              <div className="flex justify-end"><Button type="submit" variant="primary" loading={busy} disabled={fname.trim().length < 2}>Create factory</Button></div>
            </form>
          </Card>
        )}
        {step === 1 && factory && (
          <Card title="Production lines" icon={<Rows3 className="size-4" />} subtitle="Technicians name lines when they speak (“Line 3 ka press”), so name them the way people do on the floor.">
            {lines.length > 0 && (
              <div className="mb-4 flex flex-wrap gap-2">{lines.map((l) => <Badge key={l.id} tone="green"><Check className="size-3" />{l.name}</Badge>)}</div>
            )}
            <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); void addLine(); }}>
              <label htmlFor="ob-line" className="sr-only">Line name</label>
              <input id="ob-line" className={inputCls} value={lname} onChange={(e) => setLname(e.target.value)} placeholder="Line name" />
              <Button type="submit" loading={busy} disabled={!lname.trim()}><Plus className="size-4" /> Add</Button>
            </form>
            <div className="mt-6 flex items-center justify-between border-t border-slate-100 pt-4">
              <p className="text-xs text-slate-500">{lines.length} {lines.length === 1 ? "line" : "lines"} in {factory.name}</p>
              <Button variant="primary" disabled={!lines.length} onClick={() => setStep(2)}>Continue</Button>
            </div>
          </Card>
        )}
        {step === 2 && (
          <Card title="Spending limits" icon={<Gauge className="size-4" />} subtitle="A purchase above a person's limit is routed up this chain for approval. Enforced by the backend, never by the AI.">
            <div className="divide-y divide-slate-100">
              {(Object.keys(limits) as (keyof typeof limits)[]).map((k) => (
                <div key={k} className="flex items-center justify-between gap-3 py-3 first:pt-0">
                  <label htmlFor={`ob-${k}`} className="text-sm font-medium text-slate-800">{LIMIT_LABEL[k]}<span className="block text-xs font-normal text-slate-500">{inr(limits[k])}</span></label>
                  <div className="relative">
                    <span className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-sm text-slate-400">₹</span>
                    <input id={`ob-${k}`} type="number" min={0} step={1000} className={cx(inputCls, "w-36! pl-7")} value={limits[k]} onChange={(e) => setLimits({ ...limits, [k]: Number(e.target.value) })} />
                  </div>
                </div>
              ))}
            </div>
            <div className="mt-6 flex justify-end">
              <Button variant="primary" loading={busy} onClick={() => run(async () => {
                await api.patch("/api/org", { role_limits: limits, onboarding_complete: true });
                await refresh();
                nav("/settings", { replace: true });
              })}>Finish setup</Button>
            </div>
          </Card>
        )}
      </div>
    </div>
  );
}
