/** Small, shared pieces for work orders and audit events, used by the dashboard, lists and detail pages. */
import {
  BadgeCheck, BarChart3, BookOpen, CircleDot, ClipboardList, Factory, FileText, KeyRound, Package, Plug, ShieldAlert, ShoppingCart, Sparkles, UserCog, Wrench,
} from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { duration, minutesSince } from "../lib/format";
import type { AuditEvent, WorkOrder } from "../lib/types";
import { FAILED_STATES, progressOf, STEPS, stepIndex } from "../lib/workflow";
import { Badge, cx, StateBadge, type Tone } from "./ui";

/** Thin lifecycle bar: how far the work order is through report → closed. */
export function WOProgress({ wo, className }: { wo: Pick<WorkOrder, "state">; className?: string }) {
  const p = progressOf(wo);
  const failed = (FAILED_STATES as string[]).includes(wo.state);
  const waiting = wo.state === "APPROVAL_PENDING" || wo.state === "ACTION_AWAITING_CONFIRMATION";
  const i = stepIndex(wo.state);
  const label = wo.state === "CANCELLED" ? "Cancelled" : i >= 0 ? `Step ${i + 1} of ${STEPS.length}: ${STEPS[i].label}` : "";
  return (
    <div className={cx("flex items-center gap-2", className)} title={label}>
      <div className="h-1.5 w-full min-w-12 overflow-hidden rounded-full bg-slate-100" role="meter" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(p * 100)} aria-label={label}>
        <div className={cx("h-full rounded-full transition-[width] duration-500",
          wo.state === "CLOSED" ? "bg-ok-600" : failed ? "bg-bad-500" : waiting ? "bg-warn-500" : wo.state === "CANCELLED" ? "bg-slate-300" : "bg-brand-600")}
          style={{ width: `${Math.max(4, p * 100)}%` }} />
      </div>
    </div>
  );
}

/** Downtime so far for an open work order (re-rendered by the page's tick), total for a closed one. */
export function DownFor({ wo, className }: { wo: WorkOrder; className?: string }) {
  if (wo.is_open) return <span className={cx("font-medium text-bad-600 tabular-nums", className)}>{duration(minutesSince(wo.reported_at))}</span>;
  return <span className={cx("text-slate-600 tabular-nums", className)}>{duration(wo.downtime_minutes)}</span>;
}

const SEV: Record<string, Tone> = { critical: "red", high: "red", medium: "amber", low: "slate" };
export function SeverityBadge({ severity }: { severity: string | null | undefined }) {
  if (!severity) return null;
  return <Badge tone={SEV[severity] ?? "slate"}>{severity.charAt(0).toUpperCase() + severity.slice(1)}</Badge>;
}

/** Card form of a work order for phones, tablets and dashboards. */
export function WOCard({ wo, action }: { wo: WorkOrder; action?: ReactNode }) {
  return (
    <div className="relative rounded-xl border border-slate-200/80 bg-white p-4 shadow-card transition hover:border-slate-300 hover:shadow-raised">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs text-slate-500">{wo.line_name}</p>
          <Link to={`/work-orders/${wo.id}`} className="mt-0.5 block text-[15px] font-semibold text-slate-900 after:absolute after:inset-0 after:rounded-xl">
            <span className="font-mono">{wo.asset_code}</span> <span className="font-normal text-slate-400">·</span> {wo.number}
          </Link>
          <p className="truncate text-[13px] text-slate-500">{wo.asset_name}</p>
        </div>
        <div className="shrink-0 text-right">
          <p className="text-[11px] text-slate-500">{wo.is_open ? "Down for" : "Downtime"}</p>
          <DownFor wo={wo} className="text-sm" />
        </div>
      </div>
      <p className="mt-2 line-clamp-2 text-[13px] leading-5 text-slate-600">{wo.symptoms}</p>
      <div className="mt-3 flex items-center gap-3">
        <StateBadge state={wo.state} label={wo.state_label} />
        <WOProgress wo={wo} className="flex-1" />
      </div>
      {action && <div className="relative z-10 mt-3">{action}</div>}
    </div>
  );
}

// ------------------------------------------------------------------ audit events
const AUDIT_ICON: [string, ReactNode][] = [
  ["workorder.safety", <ShieldAlert key="s" />],
  ["workorder.restart", <Wrench key="r" />],
  ["workorder", <ClipboardList key="w" />],
  ["approval", <BadgeCheck key="a" />],
  ["proposal", <Sparkles key="p" />],
  ["inventory", <Package key="i" />],
  ["part", <Package key="pt" />],
  ["purchase_request", <ShoppingCart key="pr" />],
  ["document", <BookOpen key="d" />],
  ["user", <UserCog key="u" />],
  ["auth", <KeyRound key="k" />],
  ["asset", <Factory key="as" />],
  ["line", <Factory key="l" />],
  ["factory", <Factory key="f" />],
  ["handover", <FileText key="h" />],
  ["baseline", <BarChart3 key="b" />],
  ["integration", <Plug key="in" />],
];
const AUDIT_TONE: Record<string, string> = {
  workorder: "bg-brand-50 text-brand-700 ring-brand-200/70",
  approval: "bg-warn-50 text-warn-700 ring-warn-200/80",
  proposal: "bg-ai-50 text-ai-700 ring-ai-200/70",
  inventory: "bg-sky-50 text-sky-700 ring-sky-200/70",
  purchase_request: "bg-ok-50 text-ok-700 ring-ok-200/80",
};

export function auditIcon(action: string): ReactNode {
  return AUDIT_ICON.find(([p]) => action.startsWith(p))?.[1] ?? <CircleDot />;
}

export function AuditGlyph({ action, className }: { action: string; className?: string }) {
  const fam = action.split(".")[0];
  const bad = /failed|rejected|mismatch|safety/.test(action);
  return (
    <span className={cx("flex size-8 shrink-0 items-center justify-center rounded-lg ring-1 ring-inset [&>svg]:size-4",
      bad ? "bg-bad-50 text-bad-700 ring-bad-200/80" : AUDIT_TONE[fam] ?? "bg-slate-50 text-slate-600 ring-slate-200/80", className)}>
      {auditIcon(action)}
    </span>
  );
}

export function auditLink(e: AuditEvent): string | null {
  if (e.work_order_id) return `/work-orders/${e.work_order_id}`;
  if (e.entity_type === "approval_request" || e.entity_type === "approval") return `/approvals/${e.entity_id}`;
  if (e.entity_type === "asset") return `/assets/${e.entity_id}`;
  return null;
}
