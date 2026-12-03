import { AlertTriangle, ChevronRight, Inbox, Loader2, RotateCw, Search, X } from "lucide-react";
import { useEffect, useRef, type ButtonHTMLAttributes, type ReactNode } from "react";
import { Link } from "react-router-dom";
import type { WOStateName } from "../lib/types";

export function cx(...c: (string | false | null | undefined)[]): string {
  return c.filter(Boolean).join(" ");
}

// ------------------------------------------------------------------ buttons
type Variant = "primary" | "secondary" | "danger" | "ghost" | "success" | "ai" | "dark" | "darkGhost";
type Size = "xs" | "sm" | "md" | "lg" | "xl";

const VARIANTS: Record<Variant, string> = {
  primary: "bg-brand-600 text-white shadow-[0_1px_2px_rgb(16_27_53/0.16),inset_0_1px_0_rgb(255_255_255/0.14)] hover:bg-brand-700 active:bg-brand-800",
  secondary: "bg-white text-slate-700 shadow-[0_1px_2px_rgb(16_27_53/0.05)] ring-1 ring-inset ring-slate-200 hover:bg-slate-50 hover:text-slate-900 hover:ring-slate-300",
  ghost: "text-slate-600 hover:bg-slate-100 hover:text-slate-900",
  danger: "bg-bad-600 text-white shadow-[0_1px_2px_rgb(16_27_53/0.16),inset_0_1px_0_rgb(255_255_255/0.12)] hover:bg-bad-700",
  success: "bg-ok-600 text-white shadow-[0_1px_2px_rgb(16_27_53/0.16),inset_0_1px_0_rgb(255_255_255/0.12)] hover:bg-ok-700",
  ai: "bg-ai-600 text-white hover:bg-ai-700",
  dark: "bg-white/[0.08] text-white ring-1 ring-inset ring-white/15 hover:bg-white/[0.14]",
  darkGhost: "text-slate-300 hover:bg-white/10 hover:text-white",
};
const SIZES: Record<Size, string> = {
  xs: "h-7 gap-1.5 rounded-md px-2.5 text-xs",
  sm: "h-8 gap-1.5 rounded-lg px-3 text-[13px]",
  md: "h-9 gap-2 rounded-lg px-3.5 text-sm",
  lg: "h-11 gap-2 rounded-xl px-5 text-[15px]",
  xl: "h-14 gap-2.5 rounded-2xl px-6 text-base",
};

export function Button({ variant = "secondary", size = "md", loading, className, children, type = "button", ...rest }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; size?: Size; loading?: boolean }) {
  return (
    <button type={type} {...rest} disabled={rest.disabled || loading} aria-busy={loading || undefined}
      className={cx("inline-flex shrink-0 select-none items-center justify-center whitespace-nowrap font-medium transition-[background-color,box-shadow,color,transform] duration-150 active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50 disabled:active:scale-100",
        VARIANTS[variant], SIZES[size], className)}>
      {loading && <Loader2 className="size-4 animate-spin" aria-hidden />}
      {children}
    </button>
  );
}

export function IconButton({ label, className, children, dark, ...rest }: ButtonHTMLAttributes<HTMLButtonElement> & { label: string; dark?: boolean }) {
  return (
    <button type="button" aria-label={label} title={label} {...rest}
      className={cx("relative inline-flex size-9 shrink-0 items-center justify-center rounded-lg transition-colors disabled:opacity-40",
        dark ? "text-slate-300 hover:bg-white/10 hover:text-white" : "text-slate-500 hover:bg-slate-100 hover:text-slate-900", className)}>
      {children}
    </button>
  );
}

// ------------------------------------------------------------------ surfaces
export function Card({ title, subtitle, actions, children, className, padded = true, icon, footer }:
  { title?: ReactNode; subtitle?: ReactNode; actions?: ReactNode; children: ReactNode; className?: string; padded?: boolean; icon?: ReactNode; footer?: ReactNode }) {
  return (
    <section className={cx("min-w-0 rounded-xl border border-slate-200/80 bg-white shadow-card", className)}>
      {(title || actions) && (
        <header className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 px-4 py-3.5 sm:px-6 sm:py-4">
          <div className="flex min-w-0 items-start gap-3">
            {icon && <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-slate-50 text-slate-500 ring-1 ring-inset ring-slate-200/80">{icon}</span>}
            <div className="min-w-0">
              {title && <h2 className="text-sm font-semibold text-slate-900">{title}</h2>}
              {subtitle && <p className="mt-0.5 text-[13px] leading-5 text-slate-500">{subtitle}</p>}
            </div>
          </div>
          {actions && <div className="flex shrink-0 flex-wrap items-center gap-2">{actions}</div>}
        </header>
      )}
      <div className={padded ? "p-4 sm:p-6" : ""}>{children}</div>
      {footer && <footer className="border-t border-slate-100 px-4 py-3 sm:px-6">{footer}</footer>}
    </section>
  );
}

// ------------------------------------------------------------------ badges & status
export type Tone = "slate" | "blue" | "indigo" | "violet" | "green" | "amber" | "red";

const TONES: Record<Tone, string> = {
  slate: "bg-slate-100 text-slate-700 ring-slate-200/80",
  blue: "bg-brand-50 text-brand-700 ring-brand-200/70",
  indigo: "bg-ai-50 text-ai-700 ring-ai-200/70",
  violet: "bg-ai-50 text-ai-700 ring-ai-200/70",
  green: "bg-ok-50 text-ok-700 ring-ok-200/80",
  amber: "bg-warn-50 text-warn-800 ring-warn-200/80",
  red: "bg-bad-50 text-bad-700 ring-bad-200/80",
};
const DARK_TONES: Record<Tone, string> = {
  slate: "bg-white/[0.06] text-slate-300 ring-white/10",
  blue: "bg-brand-400/10 text-brand-300 ring-brand-400/25",
  indigo: "bg-ai-400/10 text-ai-300 ring-ai-400/25",
  violet: "bg-ai-400/10 text-ai-300 ring-ai-400/25",
  green: "bg-ok-400/10 text-ok-300 ring-ok-400/25",
  amber: "bg-warn-400/10 text-warn-300 ring-warn-400/25",
  red: "bg-bad-400/10 text-bad-300 ring-bad-400/25",
};
export const DOT: Record<Tone, string> = {
  slate: "bg-slate-400", blue: "bg-brand-500", indigo: "bg-ai-500", violet: "bg-ai-500", green: "bg-ok-500", amber: "bg-warn-500", red: "bg-bad-500",
};

export function Badge({ tone = "slate", children, className, dot, pulse, dark, title }:
  { tone?: Tone; children: ReactNode; className?: string; dot?: boolean; pulse?: boolean; dark?: boolean; title?: string }) {
  return (
    <span title={title} className={cx("inline-flex max-w-full items-center gap-1.5 whitespace-nowrap rounded-md px-2 py-0.5 text-xs font-medium leading-5 ring-1 ring-inset",
      dark ? DARK_TONES[tone] : TONES[tone], className)}>
      {dot && <StatusDot tone={tone} pulse={pulse} />}
      <span className="inline-flex min-w-0 items-center gap-1 truncate [&>svg]:shrink-0">{children}</span>
    </span>
  );
}

export function StatusDot({ tone = "slate", pulse, className }: { tone?: Tone; pulse?: boolean; className?: string }) {
  return (
    <span className={cx("relative inline-flex size-2 shrink-0", className)} aria-hidden>
      {pulse && <span className={cx("absolute inline-flex size-full animate-ping rounded-full opacity-60", DOT[tone])} />}
      <span className={cx("relative inline-flex size-2 rounded-full", DOT[tone])} />
    </span>
  );
}

export function stateTone(s: WOStateName | string): Tone {
  if (s === "CLOSED" || s === "VERIFIED") return "green";
  if (s === "APPROVAL_PENDING" || s === "ACTION_AWAITING_CONFIRMATION") return "amber";
  if (s === "REJECTED" || s === "EXECUTION_FAILED" || s === "RESTART_FAILED") return "red";
  if (s === "CANCELLED") return "slate";
  if (s === "RESTART_PENDING" || s === "EXECUTED" || s === "APPROVED" || s === "EXECUTION_PENDING") return "blue";
  return "indigo";
}

function sentence(s: string): string {
  const t = s.replace(/_/g, " ").replace(/ - /g, " · ").toLowerCase();
  return t.charAt(0).toUpperCase() + t.slice(1);
}

export function StateBadge({ state, label, dark }: { state: string; label?: string; dark?: boolean }) {
  const tone = stateTone(state);
  const text = sentence(label ?? state);
  const live = !["CLOSED", "CANCELLED"].includes(state);
  return <Badge tone={tone} dot pulse={live && (tone === "amber" || tone === "red")} dark={dark} title={text}>{text}</Badge>;
}

// ------------------------------------------------------------------ figures
type StatTone = "amber" | "red" | "green" | "blue" | "indigo";
const STAT_ICON: Record<StatTone | "none", string> = {
  none: "bg-slate-50 text-slate-500 ring-slate-200/80",
  blue: "bg-brand-50 text-brand-600 ring-brand-200/70",
  indigo: "bg-ai-50 text-ai-600 ring-ai-200/70",
  green: "bg-ok-50 text-ok-600 ring-ok-200/80",
  amber: "bg-warn-50 text-warn-600 ring-warn-200/80",
  red: "bg-bad-50 text-bad-600 ring-bad-200/80",
};
const STAT_VALUE: Record<StatTone | "none", string> = {
  none: "text-slate-900", blue: "text-slate-900", indigo: "text-slate-900", green: "text-ok-700", amber: "text-warn-700", red: "text-bad-600",
};

/** KPI tile: label, value (proportional figures), optional hint. Tone marks a status and always sits beside its label. */
export function Stat({ label, value, hint, tone, icon, to, className }:
  { label: string; value: ReactNode; hint?: ReactNode; tone?: StatTone; icon?: ReactNode; to?: string; className?: string }) {
  const t = tone ?? "none";
  const body = (
    <div className={cx("group relative h-full rounded-xl border border-slate-200/80 bg-white p-4 shadow-card transition-[box-shadow,border-color] duration-200 sm:p-5",
      to && "hover:border-slate-300 hover:shadow-raised", className)}>
      <div className="flex items-start justify-between gap-3">
        <p className="text-[13px] font-medium leading-5 text-slate-500">{label}</p>
        {icon && <span className={cx("flex size-8 shrink-0 items-center justify-center rounded-lg ring-1 ring-inset [&>svg]:size-4", STAT_ICON[t])}>{icon}</span>}
      </div>
      <p className={cx("mt-1 text-[26px] font-semibold leading-8 tracking-tight", STAT_VALUE[t])}>{value}</p>
      {hint && <p className="mt-1 text-xs leading-5 text-slate-500">{hint}</p>}
      {to && <ChevronRight className="absolute bottom-4 right-4 size-4 text-slate-300 transition group-hover:translate-x-0.5 group-hover:text-slate-500" aria-hidden />}
    </div>
  );
  return to ? <Link to={to} className="block rounded-xl">{body}</Link> : body;
}

/** One ratio against a limit. The track is a lighter step of the fill's own ramp. */
export function Meter({ value, max, tone = "blue", className, label }: { value: number; max: number; tone?: "blue" | "green" | "amber" | "red"; className?: string; label?: string }) {
  const pct = max > 0 ? Math.max(0, Math.min(100, (value / max) * 100)) : 0;
  const track = { blue: "bg-brand-100", green: "bg-ok-100", amber: "bg-warn-100", red: "bg-bad-100" }[tone];
  const fill = { blue: "bg-brand-600", green: "bg-ok-600", amber: "bg-warn-500", red: "bg-bad-600" }[tone];
  return (
    <div className={cx("h-1.5 w-full overflow-hidden rounded-full", track, className)} role="meter" aria-valuemin={0} aria-valuemax={max} aria-valuenow={value} aria-label={label}>
      <div className={cx("h-full rounded-full transition-[width] duration-500", fill)} style={{ width: `${pct}%` }} />
    </div>
  );
}

// ------------------------------------------------------------------ feedback states
export function Loading({ label = "Loading…", dark }: { label?: string; dark?: boolean }) {
  return (
    <div className={cx("flex items-center justify-center gap-2 py-12 text-sm", dark ? "text-slate-400" : "text-slate-500")} role="status">
      <Loader2 className="size-4 animate-spin" aria-hidden /> {label}
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cx("skeleton rounded-md", className)} aria-hidden />;
}

/** Page-shaped placeholder while the first payload loads (no layout jump when data lands). */
export function PageSkeleton({ stats = 4, rows = 6 }: { stats?: number; rows?: number }) {
  return (
    <div className="mx-auto max-w-[1400px] px-4 py-6 sm:px-6 lg:px-8 lg:py-8" role="status" aria-label="Loading">
      <Skeleton className="h-3 w-28" />
      <Skeleton className="mt-3 h-7 w-64" />
      <Skeleton className="mt-2 h-4 w-96 max-w-full" />
      {stats > 0 && (
        <div className="mt-8 grid grid-cols-2 gap-4 lg:grid-cols-4">
          {Array.from({ length: stats }, (_, i) => <Skeleton key={i} className="h-[108px] rounded-xl" />)}
        </div>
      )}
      <div className="mt-6 space-y-3 rounded-xl border border-slate-200/80 bg-white p-6">
        {Array.from({ length: rows }, (_, i) => <Skeleton key={i} className="h-5" />)}
      </div>
    </div>
  );
}

export function ErrorBox({ message, onRetry, dark }: { message: string; onRetry?: () => void; dark?: boolean }) {
  return (
    <div className={cx("flex items-start gap-3 rounded-xl border p-3.5 text-sm",
      dark ? "border-bad-400/30 bg-bad-500/10 text-bad-200" : "border-bad-200 bg-bad-50 text-bad-800")} role="alert">
      <AlertTriangle className="mt-0.5 size-4 shrink-0" aria-hidden />
      <div className="min-w-0 flex-1 leading-5">{message}</div>
      {onRetry && (
        <button type="button" onClick={onRetry} className="inline-flex shrink-0 items-center gap-1 text-xs font-semibold hover:underline">
          <RotateCw className="size-3.5" aria-hidden /> Retry
        </button>
      )}
    </div>
  );
}

export function Empty({ title, hint, icon, action, compact }: { title: string; hint?: ReactNode; icon?: ReactNode; action?: ReactNode; compact?: boolean }) {
  return (
    <div className={cx("flex flex-col items-center justify-center text-center", compact ? "py-8" : "py-12")}>
      <div className="mb-3 flex size-11 items-center justify-center rounded-xl bg-slate-50 text-slate-400 ring-1 ring-inset ring-slate-200/80 [&>svg]:size-5">
        {icon ?? <Inbox />}
      </div>
      <p className="text-sm font-medium text-slate-800">{title}</p>
      {hint && <p className="mt-1 max-w-sm text-[13px] leading-5 text-slate-500">{hint}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

// ------------------------------------------------------------------ page chrome
export interface Crumb { label: string; to?: string }

export function PageHeader({ title, subtitle, actions, eyebrow, crumbs }:
  { title: ReactNode; subtitle?: ReactNode; actions?: ReactNode; eyebrow?: ReactNode; crumbs?: Crumb[] }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4 lg:mb-8">
      <div className="min-w-0">
        {crumbs && crumbs.length > 0 && (
          <nav aria-label="Breadcrumb" className="mb-2 flex flex-wrap items-center gap-1 text-[13px] text-slate-500">
            {crumbs.map((c, i) => (
              <span key={i} className="flex items-center gap-1">
                {i > 0 && <ChevronRight className="size-3.5 text-slate-300" aria-hidden />}
                {c.to ? <Link to={c.to} className="hover:text-slate-900">{c.label}</Link> : <span className="text-slate-700">{c.label}</span>}
              </span>
            ))}
          </nav>
        )}
        {eyebrow && <p className="mb-1.5 text-xs font-semibold uppercase tracking-[0.08em] text-brand-600">{eyebrow}</p>}
        <h1 className="text-[22px] font-semibold leading-7 tracking-tight text-slate-900 sm:text-2xl">{title}</h1>
        {subtitle && <p className="mt-1.5 max-w-2xl text-sm leading-6 text-slate-500">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

// ------------------------------------------------------------------ forms
export function Field({ label, hint, children }: { label: string; hint?: ReactNode; children: ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-[13px] font-medium text-slate-700">{label}</span>
      {children}
      {hint && <span className="mt-1.5 block text-xs leading-5 text-slate-500">{hint}</span>}
    </label>
  );
}

export const inputCls =
  "block h-9 w-full rounded-lg border-0 bg-white px-3 text-sm text-slate-900 shadow-[0_1px_2px_rgb(16_27_53/0.04)] ring-1 ring-inset ring-slate-200 outline-none transition placeholder:text-slate-400 hover:ring-slate-300 focus:ring-2 focus:ring-inset focus:ring-brand-500 disabled:bg-slate-50 disabled:text-slate-500 [&[type=number]]:tabular-nums";
export const textareaCls = inputCls.replace("h-9", "min-h-[72px] py-2");

export function SearchInput({ value, onChange, placeholder = "Search…", className }: { value: string; onChange: (v: string) => void; placeholder?: string; className?: string }) {
  return (
    <div className={cx("relative", className)}>
      <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-slate-400" aria-hidden />
      <input type="search" value={value} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} aria-label={placeholder}
        className={cx(inputCls, "pl-9 pr-8 [&::-webkit-search-cancel-button]:hidden")} />
      {value && (
        <button type="button" onClick={() => onChange("")} aria-label="Clear search"
          className="absolute right-2 top-1/2 flex size-6 -translate-y-1/2 items-center justify-center rounded-md text-slate-400 hover:bg-slate-100 hover:text-slate-700">
          <X className="size-3.5" />
        </button>
      )}
    </div>
  );
}

/** Pill tabs for a filter. Each option may carry a count. */
export function Segmented<T extends string | number>({ options, value, onChange, className, label }:
  { options: { value: T; label: ReactNode; count?: number }[]; value: T; onChange: (v: T) => void; className?: string; label?: string }) {
  return (
    <div role="tablist" aria-label={label} className={cx("inline-flex max-w-full items-center gap-0.5 overflow-x-auto rounded-lg bg-slate-100/80 p-0.5 ring-1 ring-inset ring-slate-200/70 scrollbar-thin", className)}>
      {options.map((o) => {
        const on = o.value === value;
        return (
          <button key={String(o.value)} type="button" role="tab" aria-selected={on} onClick={() => onChange(o.value)}
            className={cx("inline-flex h-8 shrink-0 items-center gap-1.5 rounded-md px-3 text-[13px] font-medium transition",
              on ? "bg-white text-slate-900 shadow-[0_1px_2px_rgb(16_27_53/0.08)] ring-1 ring-slate-200/80" : "text-slate-600 hover:text-slate-900")}>
            {o.label}
            {o.count !== undefined && <span className={cx("rounded px-1.5 text-[11px] leading-4 tabular-nums", on ? "bg-slate-100 text-slate-700" : "bg-slate-200/70 text-slate-500")}>{o.count}</span>}
          </button>
        );
      })}
    </div>
  );
}

/** Underline tabs inside a card. */
export function Tabs<T extends string>({ tabs, value, onChange }: { tabs: { value: T; label: ReactNode; count?: number }[]; value: T; onChange: (v: T) => void }) {
  return (
    // wraps instead of scrolling: in a narrow column a scrolled-off tab is easy to miss
    <div role="tablist" className="flex flex-wrap gap-x-1 border-b border-slate-100 px-2 sm:px-4">
      {tabs.map((t) => (
        <button key={t.value} type="button" role="tab" aria-selected={value === t.value} onClick={() => onChange(t.value)}
          className={cx("relative inline-flex shrink-0 items-center gap-1.5 px-2.5 py-3 text-[13px] font-medium transition-colors",
            value === t.value ? "text-slate-900" : "text-slate-500 hover:text-slate-800")}>
          {t.label}
          {t.count !== undefined && <span className="rounded bg-slate-100 px-1.5 text-[11px] leading-4 text-slate-500 tabular-nums">{t.count}</span>}
          {value === t.value && <span className="absolute inset-x-2 -bottom-px h-0.5 rounded-full bg-brand-600" />}
        </button>
      ))}
    </div>
  );
}

// ------------------------------------------------------------------ overlays
export function Modal({ open, onClose, title, description, children, footer, wide, icon }:
  { open: boolean; onClose: () => void; title: string; description?: ReactNode; children: ReactNode; footer?: ReactNode; wide?: boolean; icon?: ReactNode }) {
  const box = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    if (!open) return;
    const prev = document.activeElement as HTMLElement | null;
    box.current?.focus();
    const k = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", k);
    return () => {
      window.removeEventListener("keydown", k);
      prev?.focus?.();
    };
  }, [open, onClose]);
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-navy-950/50 p-0 backdrop-blur-[2px] animate-fade-in sm:items-center sm:p-4" onMouseDown={onClose}>
      <div ref={box} tabIndex={-1} role="dialog" aria-modal="true" aria-label={title} onMouseDown={(e) => e.stopPropagation()}
        className={cx("flex max-h-[92vh] w-full flex-col overflow-hidden rounded-t-2xl bg-white shadow-pop outline-none animate-scale-in sm:rounded-2xl", wide ? "sm:max-w-2xl" : "sm:max-w-md")}>
        <div className="flex items-start gap-3 border-b border-slate-100 px-5 py-4">
          {icon && <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-slate-50 text-slate-600 ring-1 ring-inset ring-slate-200/80">{icon}</span>}
          <div className="min-w-0 flex-1">
            <h3 className="text-[15px] font-semibold text-slate-900">{title}</h3>
            {description && <p className="mt-0.5 text-[13px] leading-5 text-slate-500">{description}</p>}
          </div>
          <IconButton label="Close" onClick={onClose} className="-mr-2 -mt-1 size-8"><X className="size-4" /></IconButton>
        </div>
        <div className="overflow-y-auto p-5 scrollbar-thin">{children}</div>
        {footer && <div className="flex flex-wrap justify-end gap-2 border-t border-slate-100 bg-slate-50/70 px-5 py-3.5">{footer}</div>}
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ data display
export function Table({ head, children, empty, className }: { head: ReactNode[]; children: ReactNode; empty?: ReactNode; className?: string }) {
  return (
    <div className={cx("overflow-x-auto scrollbar-thin", className)}>
      <table className="min-w-full text-sm">
        <thead>
          <tr className="border-b border-slate-200/80 bg-slate-50/70 text-left">
            {head.map((h, i) => <th key={i} scope="col" className="whitespace-nowrap px-4 py-2.5 text-xs font-medium text-slate-500 first:pl-4 sm:first:pl-6 last:pr-4 sm:last:pr-6">{h}</th>)}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100 [&>tr>td:first-child]:sm:pl-6 [&>tr>td:last-child]:sm:pr-6">{children}</tbody>
      </table>
      {empty}
    </div>
  );
}

export function KV({ k, v }: { k: ReactNode; v: ReactNode }) {
  return (
    <div className="flex items-baseline justify-between gap-4 py-2.5 text-sm">
      <dt className="shrink-0 text-slate-500">{k}</dt>
      <dd className="min-w-0 text-right font-medium text-slate-900">{v}</dd>
    </div>
  );
}

const AVATAR_TONES = ["bg-brand-100 text-brand-800", "bg-ai-100 text-ai-800", "bg-ok-100 text-ok-800", "bg-sky-100 text-sky-800", "bg-slate-200 text-slate-700", "bg-teal-100 text-teal-800"];

export function initials(name: string | null | undefined): string {
  const parts = (name ?? "?").trim().split(/\s+/).filter(Boolean);
  return ((parts[0]?.[0] ?? "?") + (parts.length > 1 ? parts[parts.length - 1][0] : "")).toUpperCase();
}

export function Avatar({ name, size = "md", className }: { name: string | null | undefined; size?: "xs" | "sm" | "md" | "lg"; className?: string }) {
  const n = name ?? "?";
  let h = 0;
  for (let i = 0; i < n.length; i++) h = (h * 31 + n.charCodeAt(i)) >>> 0;
  const s = { xs: "size-5 text-[9px]", sm: "size-7 text-[11px]", md: "size-8 text-xs", lg: "size-10 text-sm" }[size];
  return (
    <span className={cx("inline-flex shrink-0 select-none items-center justify-center rounded-full font-semibold", AVATAR_TONES[h % AVATAR_TONES.length], s, className)} aria-hidden>
      {initials(n)}
    </span>
  );
}

export function Kbd({ children, dark }: { children: ReactNode; dark?: boolean }) {
  return (
    <kbd className={cx("inline-flex h-5 items-center rounded border px-1.5 font-sans text-[11px] font-medium",
      dark ? "border-white/15 bg-white/5 text-slate-300" : "border-slate-200 bg-slate-50 text-slate-600")}>{children}</kbd>
  );
}

/** Small uppercase section label used inside cards and timelines. */
export function Label({ children, className, dark }: { children: ReactNode; className?: string; dark?: boolean }) {
  return <p className={cx("text-[11px] font-semibold uppercase tracking-[0.08em]", dark ? "text-slate-500" : "text-slate-500", className)}>{children}</p>;
}
