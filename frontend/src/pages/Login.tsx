import { ArrowRight, CheckCircle2, ShieldCheck } from "lucide-react";
import { useState, type FormEvent, type ReactNode } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Button, ErrorBox, Field, inputCls } from "../components/ui";
import { ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";

const DEMO = [
  { email: "ravi@demo.linesaathi.in", who: "Ravi Kumar", role: "Technician · Line 3" },
  { email: "suresh@demo.linesaathi.in", who: "Suresh Patil", role: "Supervisor · ₹10,000 limit" },
  { email: "anand@demo.linesaathi.in", who: "Anand Kulkarni", role: "Maintenance Head · ₹1,00,000" },
  { email: "admin@demo.linesaathi.in", who: "Priya Sharma", role: "Plant Administrator" },
];

function Shell({ children }: { children: ReactNode }) {
  return (
    <div className="grid min-h-full lg:grid-cols-2">
      <div className="relative hidden overflow-hidden bg-ink-950 p-12 text-white lg:flex lg:flex-col">
        <div className="flex items-center gap-3">
          <img src="/icon.svg" className="size-10" alt="" />
          <span className="text-lg font-semibold">LineSaathi</span>
        </div>
        <div className="mt-auto max-w-md">
          <p className="text-3xl font-semibold leading-tight tracking-tight">Let the line wait for the repair, not for the paperwork.</p>
          <ul className="mt-8 space-y-3 text-sm text-slate-300">
            {["One spoken report in Hindi, Kannada, Tamil, Telugu or English", "Asset, past fix, spare and stock found while you work",
              "Spend limits enforced in code — humans approve above them", "Verified restart, complete record, append-only audit"].map((t) => (
              <li key={t} className="flex gap-2.5"><CheckCircle2 className="mt-0.5 size-4 shrink-0 text-brand-500" />{t}</li>
            ))}
          </ul>
          <p className="mt-10 flex items-center gap-2 text-xs text-slate-500"><ShieldCheck className="size-3.5" /> Gemini proposes · the write gate commits · humans approve</p>
        </div>
        <div className="pointer-events-none absolute -right-24 top-24 size-96 rounded-full bg-brand-500/10 blur-3xl" />
      </div>
      <div className="flex items-center justify-center p-6 sm:p-12">{children}</div>
    </div>
  );
}

export function Login() {
  const { login } = useAuth();
  const nav = useNavigate();
  const loc = useLocation() as { state?: { from?: string } };
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent, em = email, pw = password) => {
    e.preventDefault();
    setBusy(true);
    setErr(null);
    try {
      const u = await login(em, pw);
      nav(loc.state?.from ?? (u.role === "technician" ? "/voice" : "/"), { replace: true });
    } catch (e2) {
      setErr(e2 instanceof ApiError ? e2.message : String(e2));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Shell>
      <div className="w-full max-w-sm">
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Sign in</h1>
        <p className="mt-1 text-sm text-slate-500">Use your plant account.</p>
        <form onSubmit={submit} className="mt-8 space-y-4">
          <Field label="Email"><input className={inputCls} type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} required /></Field>
          <Field label="Password"><input className={inputCls} type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required /></Field>
          {err && <ErrorBox message={err} />}
          <Button variant="primary" className="w-full" size="lg" loading={busy} type="submit">Sign in <ArrowRight className="size-4" /></Button>
        </form>
        <p className="mt-4 text-center text-sm text-slate-500">New plant? <Link to="/register" className="font-medium text-brand-700 hover:underline">Register your organisation</Link></p>
        <div className="mt-10 rounded-xl border border-slate-200 bg-white p-4">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Demo accounts · password LineSaathi@2026</p>
          <div className="mt-3 space-y-1.5">
            {DEMO.map((d) => (
              <button key={d.email} disabled={busy} onClick={(e) => { setEmail(d.email); setPassword("LineSaathi@2026"); void submit(e as unknown as FormEvent, d.email, "LineSaathi@2026"); }}
                className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-sm hover:bg-slate-50">
                <span><span className="font-medium text-slate-800">{d.who}</span><span className="block text-xs text-slate-500">{d.role}</span></span>
                <ArrowRight className="size-4 text-slate-400" />
              </button>
            ))}
          </div>
        </div>
      </div>
    </Shell>
  );
}

export function Register() {
  const { register } = useAuth();
  const nav = useNavigate();
  const [f, setF] = useState({ org_name: "", admin_name: "", email: "", password: "" });
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setErr(null);
    try {
      await register(f);
      nav("/onboarding", { replace: true });
    } catch (e2) {
      setErr(e2 instanceof ApiError ? e2.message : String(e2));
    } finally {
      setBusy(false);
    }
  };
  return (
    <Shell>
      <form onSubmit={submit} className="w-full max-w-sm space-y-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Register your plant</h1>
          <p className="mt-1 text-sm text-slate-500">You become the plant administrator.</p>
        </div>
        <Field label="Organisation name"><input className={inputCls} value={f.org_name} onChange={(e) => setF({ ...f, org_name: e.target.value })} required minLength={3} /></Field>
        <Field label="Your name"><input className={inputCls} value={f.admin_name} onChange={(e) => setF({ ...f, admin_name: e.target.value })} required minLength={2} /></Field>
        <Field label="Work email"><input className={inputCls} type="email" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} required /></Field>
        <Field label="Password" hint="At least 8 characters"><input className={inputCls} type="password" value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} required minLength={8} /></Field>
        {err && <ErrorBox message={err} />}
        <Button variant="primary" className="w-full" size="lg" loading={busy} type="submit">Create organisation</Button>
        <p className="text-center text-sm text-slate-500">Already registered? <Link to="/login" className="font-medium text-brand-700 hover:underline">Sign in</Link></p>
      </form>
    </Shell>
  );
}
