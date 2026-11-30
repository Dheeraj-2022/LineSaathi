import { Check, Factory, Plus } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Button, Card, ErrorBox, Field, inputCls } from "../components/ui";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { inr } from "../lib/format";
import type { Factory as FactoryT, Line } from "../lib/types";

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

  const steps = ["Factory", "Production lines", "Spending limits"];
  return (
    <div className="min-h-full bg-canvas py-12">
      <div className="mx-auto max-w-2xl px-4">
        <div className="mb-8 flex items-center gap-3">
          <img src="/icon.svg" className="size-9" alt="" />
          <div>
            <h1 className="text-xl font-semibold text-slate-900">Set up {user?.org_name}</h1>
            <p className="text-sm text-slate-500">Three quick steps. You can import assets, parts and users afterwards.</p>
          </div>
        </div>
        <ol className="mb-6 flex gap-2">
          {steps.map((s, i) => (
            <li key={s} className={`flex flex-1 items-center gap-2 rounded-lg border px-3 py-2 text-sm ${i === step ? "border-brand-500 bg-white font-medium" : i < step ? "border-emerald-200 bg-emerald-50 text-emerald-700" : "border-slate-200 text-slate-400"}`}>
              {i < step ? <Check className="size-4" /> : <span className="tabular">{i + 1}</span>} {s}
            </li>
          ))}
        </ol>
        {err && <div className="mb-4"><ErrorBox message={err} /></div>}
        {step === 0 && (
          <Card title="Your factory" subtitle="Where the lines and machines are.">
            <div className="space-y-4">
              <Field label="Factory name"><input className={inputCls} value={fname} onChange={(e) => setFname(e.target.value)} placeholder="e.g. Hosur Plant 1" /></Field>
              <Field label="Location"><input className={inputCls} value={floc} onChange={(e) => setFloc(e.target.value)} placeholder="e.g. SIPCOT, Hosur" /></Field>
              <Button variant="primary" loading={busy} disabled={fname.length < 2}
                onClick={() => run(async () => { setFactory(await api.post<FactoryT>("/api/factories", { name: fname, location: floc })); setStep(1); })}>
                <Factory className="size-4" /> Create factory
              </Button>
            </div>
          </Card>
        )}
        {step === 1 && factory && (
          <Card title="Production lines" subtitle="Technicians speak line numbers — “Line 3 ka press” — so name them as people do on the floor.">
            <ul className="mb-4 space-y-1.5">{lines.map((l) => <li key={l.id} className="flex items-center gap-2 text-sm"><Check className="size-4 text-emerald-600" />{l.name}</li>)}</ul>
            <div className="flex gap-2">
              <input className={inputCls} value={lname} onChange={(e) => setLname(e.target.value)} />
              <Button loading={busy} onClick={() => run(async () => {
                const l = await api.post<Line>("/api/lines", { factory_id: factory.id, name: lname });
                setLines([...lines, l]);
                const n = Number(lname.replace(/\D/g, ""));
                setLname(Number.isFinite(n) ? `Line ${n + 1}` : "");
              })}><Plus className="size-4" /> Add</Button>
            </div>
            <div className="mt-6 flex justify-end"><Button variant="primary" disabled={!lines.length} onClick={() => setStep(2)}>Continue</Button></div>
          </Card>
        )}
        {step === 2 && (
          <Card title="Spending limits (₹)" subtitle="Purchases above a person's limit are routed for approval up this chain. Enforced by the backend, never by the AI.">
            <div className="grid gap-4 sm:grid-cols-2">
              {(Object.keys(limits) as (keyof typeof limits)[]).map((k) => (
                <Field key={k} label={k.replace("_", " ")} hint={inr(limits[k])}>
                  <input type="number" min={0} className={inputCls} value={limits[k]} onChange={(e) => setLimits({ ...limits, [k]: Number(e.target.value) })} />
                </Field>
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
