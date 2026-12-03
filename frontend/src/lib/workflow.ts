/** Work-order lifecycle helpers shared by the stepper, the dashboard pipeline and list progress bars.
 *  They read the backend's state names; they never decide a transition. */
import type { WOStateName, WorkOrder } from "./types";

export const STEPS: { key: string; label: string; states: WOStateName[] }[] = [
  { key: "report", label: "Reported", states: ["REPORTED", "ASSET_IDENTIFIED"] },
  { key: "history", label: "History", states: ["HISTORY_RETRIEVED"] },
  { key: "diagnose", label: "Diagnosis", states: ["DIAGNOSIS_PROPOSED"] },
  { key: "stock", label: "Stock", states: ["INVENTORY_CHECKED", "ACTION_AWAITING_CONFIRMATION"] },
  { key: "approve", label: "Approval", states: ["APPROVAL_PENDING", "APPROVED", "REJECTED"] },
  { key: "execute", label: "Execute", states: ["EXECUTION_PENDING", "EXECUTED", "EXECUTION_FAILED"] },
  { key: "restart", label: "Restart", states: ["RESTART_PENDING", "RESTART_FAILED", "VERIFIED"] },
  { key: "closed", label: "Closed", states: ["CLOSED"] },
];

export const FAILED_STATES: WOStateName[] = ["REJECTED", "EXECUTION_FAILED", "RESTART_FAILED"];

/** Index of the step the work order is on (0-7); -1 for cancelled. */
export function stepIndex(state: WOStateName | string): number {
  return STEPS.findIndex((s) => (s.states as string[]).includes(state));
}

/** 0..1 progress through the lifecycle, for compact bars in lists. */
export function progressOf(wo: Pick<WorkOrder, "state">): number {
  if (wo.state === "CLOSED") return 1;
  const i = stepIndex(wo.state);
  return i < 0 ? 0 : (i + 0.5) / STEPS.length;
}

/** Open work orders grouped by where they are waiting. Ordered as the work flows. */
export const STAGES: { key: string; label: string; hint: string; states: WOStateName[] }[] = [
  { key: "diagnose", label: "Diagnosing", hint: "Agent finding history, cause and spare", states: ["REPORTED", "ASSET_IDENTIFIED", "HISTORY_RETRIEVED", "DIAGNOSIS_PROPOSED", "INVENTORY_CHECKED"] },
  { key: "confirm", label: "Awaiting technician", hint: "Read-back waiting for a spoken yes", states: ["ACTION_AWAITING_CONFIRMATION"] },
  { key: "approval", label: "Awaiting approval", hint: "Spend above the requester's limit", states: ["APPROVAL_PENDING", "REJECTED"] },
  { key: "execute", label: "Securing parts", hint: "Reservation or purchase being committed", states: ["APPROVED", "EXECUTION_PENDING", "EXECUTED", "EXECUTION_FAILED"] },
  { key: "restart", label: "Repair & restart", hint: "Repair under way, restart to verify", states: ["RESTART_PENDING", "RESTART_FAILED", "VERIFIED"] },
];

export function stageOf(state: WOStateName | string): string | null {
  return STAGES.find((s) => (s.states as string[]).includes(state))?.key ?? null;
}

export function stageCounts(wos: Pick<WorkOrder, "state">[]): { key: string; label: string; hint: string; count: number }[] {
  return STAGES.map((s) => ({ key: s.key, label: s.label, hint: s.hint, count: wos.filter((w) => stageOf(w.state) === s.key).length }));
}

const SEVERITY_RANK: Record<string, number> = { critical: 4, high: 3, medium: 2, low: 1 };
export function severityRank(s: string | null | undefined): number {
  return SEVERITY_RANK[s ?? ""] ?? 0;
}

/** Index of the speaker's still-open (non-final) transcript line, or -1. Searches back until that speaker's last final line. */
export function openLineIndex(lines: readonly { role: string; final: boolean }[], role: string): number {
  for (let i = lines.length - 1; i >= 0; i--) {
    if (lines[i].role !== role) continue;
    return lines[i].final ? -1 : i;
  }
  return -1;
}

/** What the agent is doing with each tool, and which side of the trust boundary the call sits on. */
export type ToolKind = "read" | "record" | "propose" | "commit" | "cancel";
export const TOOLS: Record<string, { label: string; kind: ToolKind }> = {
  identify_asset: { label: "Identifying the machine", kind: "read" },
  report_breakdown: { label: "Opening the work order", kind: "record" },
  get_maintenance_history: { label: "Reading maintenance history", kind: "read" },
  search_manuals: { label: "Searching OEM manual & SOPs", kind: "read" },
  suggest_diagnosis: { label: "Ranking probable causes", kind: "read" },
  record_diagnosis: { label: "Recording the diagnosis", kind: "record" },
  check_inventory: { label: "Checking stock", kind: "read" },
  report_stock_mismatch: { label: "Flagging a stock mismatch", kind: "record" },
  propose_reservation: { label: "Preparing a reservation", kind: "propose" },
  propose_purchase_request: { label: "Pricing a purchase request", kind: "propose" },
  confirm_pending_action: { label: "Write gate: validating & committing", kind: "commit" },
  cancel_pending_action: { label: "Cancelling the proposal", kind: "cancel" },
  propose_restart_record: { label: "Preparing the completion record", kind: "propose" },
  get_work_order_status: { label: "Checking work-order status", kind: "read" },
  read_back_part_number: { label: "Spelling out the part number", kind: "read" },
};

/** Who proposed a diagnosis or action. The backend stores the voice session mode, or "technician-ui". */
export function proposerLabel(by: string | null | undefined): { label: string; ai: boolean } {
  switch (by) {
    case "gemini_live": return { label: "Gemini Live", ai: true };
    case "gemini_text": return { label: "Gemini", ai: true };
    case "offline": return { label: "Offline agent", ai: false };
    case "technician-ui": return { label: "Technician", ai: false };
    default: return { label: "Agent", ai: false };
  }
}

export function toolInfo(name: string): { label: string; kind: ToolKind } {
  return TOOLS[name] ?? { label: name.replace(/_/g, " "), kind: "read" };
}
