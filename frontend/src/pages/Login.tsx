import { ArrowRight, Ear, Gavel, ScanSearch, ShieldCheck, Workflow } from "lucide-react";
import { useState, type FormEvent, type ReactNode } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Logo, LogoMark } from "../components/brand";
import { Avatar, Button, ErrorBox, Field, inputCls } from "../components/ui";
import { ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { useApi } from "../lib/hooks";

const DEMO = [
  { email: "ravi@demo.linesaathi.in", who: "Ravi Kumar", role: "Technician · Line 3", note: "Report a breakdown by voice" },
  { email: "suresh@demo.linesaathi.in", who: "Suresh Patil", role: "Supervisor · ₹10,000 limit", note: "Approve within limit" },
  { email: "anand@demo.linesaathi.in", who: "Anand Kulkarni", role: "Maintenance Head · ₹1,00,000", note: "Larger approvals, analytics" },
  { email: "admin@demo.linesaathi.in", who: "Priya Sharma", role: "Plant Administrator", note: "Users, machines, documents" },
];

const PILLARS = [
  { icon: <Ear />, title: "Hear", text: "One spoken report in Hindi, Kannada, Tamil, Telugu or English, mixed freely" },
  { icon: <ScanSearch />, title: "Know", text: "The machine, its past fix, the manual and the spare, found while you work" },
  { icon: <Workflow />, title: "Act", text: "Work order, reservation or purchase request, with the downtime clock running" },
  { icon: <Gavel />, title: "Govern", text: "Spend limits in code, approvals with context, an append-only audit trail" },
];

function Shell({ children }: { children: ReactNode }) {
  return (
    <div className="grid min-h-full lg:grid-cols-[minmax(0,1.05fr)_minmax(0,1fr)]">
      <div className="relative hidden overflow-hidden bg-navy-800 p-12 text-white lg:flex lg:flex-col xl:p-16">
        <div className="pointer-events-none absolute inset-0 bg-grid-dark" aria-hidden />
        <div className="pointer-events-none absolute -right-32 -top-20 size-[28rem] rounded-full bg-brand-500/20 blur-3xl" aria-hidden />
        <div className="pointer-events-none absolute -bottom-40 left-10 size-[26rem] rounded-full bg-ai-500/15 blur-3xl" aria-hidden />
        <div className="relative"><Logo /></div>
        <div className="relative mt-auto max-w-lg">
          <p className="text-xs font-semibold uppercase tracking-[0.12em] text-brand-300">Voice-driven maintenance for the shop floor</p>
          <p className="mt-3 text-[34px] font-semibold leading-[1.15] tracking-tight">Let the line wait for the repair, not for the paperwork.</p>
          <div className="mt-10 grid grid-cols-2 gap-3">
            {PILLARS.map((p) => (
              <div key={p.title} className="rounded-xl bg-white/[0.04] p-4 ring-1 ring-inset ring-white/[0.08]">
                <span className="flex size-8 items-center justify-center rounded-lg bg-brand-500/15 text-brand-300 [&>svg]:size-4">{p.icon}</span>
                <p className="mt-3 text-sm font-semibold">{p.title}</p>
                <p className="mt-1 text-[13px] leading-5 text-slate-400">{p.text}</p>
              </div>
            ))}
          </div>
          <p className="mt-10 flex items-center gap-2 text-xs text-slate-400"><ShieldCheck className="size-4 text-ok-400" /> The agent proposes · the write gate commits · humans approve above limits</p>
        </div>
      </div>
      <div className="flex flex-col items-center justify-center px-5 py-10 sm:p-12">
        <div className="mb-8 flex items-center gap-3 self-start sm:self-center lg:hidden">
          <LogoMark className="size-10" />
          <div><p className="text-lg font-semibold text-slate-900">LineSaathi</p><p className="text-xs text-slate-500">Let the line wait for the repair, not for the paperwork.</p></div>
        </div>
        {children}
      </div>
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
  const [busy, setBusy] = useState<string | null>(null);
  // The demo accounts are listed only when the backend says this deployment is a demo (SHOW_DEMO_LOGINS).
  const health = useApi<{ demo_logins?: boolean }>("/api/health");
  const showDemo = health.data?.demo_logins === true;

  const submit = async (e: FormEvent | null, em = email, pw = password) => {
    e?.preventDefault();
    setBusy(em);
    setErr(null);
    try {
      const u = await login(em, pw);
      nav(loc.state?.from ?? (u.role === "technician" ? "/voice" : "/"), { replace: true });
    } catch (e2) {
      setErr(e2 instanceof ApiError ? e2.message : String(e2));
    } finally {
      setBusy(null);
    }
  };

  return (
    <Shell>
      <div className="w-full max-w-sm animate-fade-up">
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Sign in</h1>
        <p className="mt-1 text-sm text-slate-500">Use your plant account.</p>
        <form onSubmit={(e) => void submit(e)} className="mt-8 space-y-4">
          <Field label="Email"><input className={inputCls + " h-11!"} type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} required /></Field>
          <Field label="Password"><input className={inputCls + " h-11!"} type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required /></Field>
          {err && <ErrorBox message={err} />}
          <Button variant="primary" className="w-full" size="lg" loading={busy === email && !!email} disabled={!!busy} type="submit">Sign in <ArrowRight className="size-4" /></Button>
        </form>
        <p className="mt-4 text-center text-sm text-slate-500">New plant? <Link to="/register" className="font-medium text-brand-700 hover:underline">Register your organisation</Link></p>

        {showDemo && <div className="mt-10 animate-fade-up">
          <div className="mb-3 flex items-center gap-3">
            <span className="h-px flex-1 bg-slate-200" />
            <p className="text-xs font-medium text-slate-500">Demo accounts · password LineSaathi@2026</p>
            <span className="h-px flex-1 bg-slate-200" />
          </div>
          <div className="grid gap-2">
            {DEMO.map((d) => (
              <button key={d.email} type="button" disabled={!!busy}
                onClick={() => { setEmail(d.email); setPassword("LineSaathi@2026"); void submit(null, d.email, "LineSaathi@2026"); }}
                className="group flex w-full items-center gap-3 rounded-xl bg-white px-3 py-2.5 text-left shadow-card ring-1 ring-inset ring-slate-200/80 transition hover:ring-slate-300 hover:shadow-raised disabled:opacity-60">
                <Avatar name={d.who} />
                <span className="min-w-0 flex-1">
                  <span className="block text-sm font-medium text-slate-900">{d.who}</span>
                  <span className="block truncate text-xs text-slate-500">{d.role} · {d.note}</span>
                </span>
                {busy === d.email ? <span className="size-4 animate-spin rounded-full border-2 border-slate-300 border-t-brand-600" aria-label="Signing in" />
                  : <ArrowRight className="size-4 text-slate-400 transition group-hover:translate-x-0.5 group-hover:text-slate-600" />}
              </button>
            ))}
          </div>
        </div>}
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
      <form onSubmit={submit} className="w-full max-w-sm space-y-4 animate-fade-up">
        <div className="mb-6">
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Register your plant</h1>
          <p className="mt-1 text-sm text-slate-500">You become the plant administrator. Setup takes three short steps.</p>
        </div>
        <Field label="Organisation name"><input className={inputCls} value={f.org_name} onChange={(e) => setF({ ...f, org_name: e.target.value })} required minLength={3} /></Field>
        <Field label="Your name"><input className={inputCls} value={f.admin_name} onChange={(e) => setF({ ...f, admin_name: e.target.value })} required minLength={2} /></Field>
        <Field label="Work email"><input className={inputCls} type="email" autoComplete="username" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} required /></Field>
        <Field label="Password" hint="At least 8 characters"><input className={inputCls} type="password" autoComplete="new-password" value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} required minLength={8} /></Field>
        {err && <ErrorBox message={err} />}
        <Button variant="primary" className="w-full" size="lg" loading={busy} type="submit">Create organisation</Button>
        <p className="text-center text-sm text-slate-500">Already registered? <Link to="/login" className="font-medium text-brand-700 hover:underline">Sign in</Link></p>
      </form>
    </Shell>
  );
}
