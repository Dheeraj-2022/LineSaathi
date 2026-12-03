export type Role = "technician" | "supervisor" | "maintenance_head" | "plant_admin";

export interface User {
  id: string;
  name: string;
  email: string;
  role: Role;
  role_label: string;
  org_id: string;
  org_name: string | null;
  line_ids: string[];
  factory_id: string | null;
  preferred_language: string;
  approval_limit: number | null;
  permissions: string[];
  onboarding_complete: boolean;
}

export type WOStateName =
  | "REPORTED" | "ASSET_IDENTIFIED" | "HISTORY_RETRIEVED" | "DIAGNOSIS_PROPOSED" | "INVENTORY_CHECKED"
  | "ACTION_AWAITING_CONFIRMATION" | "APPROVAL_PENDING" | "APPROVED" | "REJECTED" | "EXECUTION_PENDING" | "EXECUTED"
  | "RESTART_PENDING" | "VERIFIED" | "CLOSED" | "EXECUTION_FAILED" | "RESTART_FAILED" | "CANCELLED";

export interface PartQty { part_number: string; quantity: number; part_name?: string }

export interface Diagnosis {
  cause_code: string;
  cause: string;
  recommended_action: string;
  part_numbers: string[];
  confidence?: number | null;
  safety?: string | null;
  proposed_by?: string;
}

export interface StateChange { from: string | null; to: string; at: string; by: string; reason: string }

export interface WorkOrder {
  id: string;
  number: string;
  asset_id: string;
  asset_code: string;
  asset_name: string;
  line_id: string;
  line_name: string;
  state: WOStateName;
  state_label: string;
  symptoms: string;
  reported_text: string;
  language: string;
  severity: string;
  reported_by_name: string;
  assigned_to_name: string;
  reported_at: string;
  updated_at: string;
  closed_at: string | null;
  diagnosis: Diagnosis | null;
  downtime_minutes: number | null;
  downtime_so_far_minutes: number | null;
  is_open: boolean;
  state_history: StateChange[];
  restart?: { confirmed: boolean; at: string; by_name: string; channel: string; utterance: string } | null;
  completion?: { cause_code: string; cause: string; action_taken: string; parts_consumed: PartQty[]; notes: string } | null;
  summary?: { cause: string; action: string; parts: string; downtime_minutes: number; purchase_requests: string[] } | null;
  inventory_mismatch?: { part_number: string; system_on_hand: number; physical_count: number } | null;
  /** hazards heard in the technician's report (backend safety screen); repeated in the restart read-back */
  safety_hold?: { hazards: string[]; titles: string[]; must_say_first: string; at: string } | null;
  active_proposal_id: string | null;
}

export interface HistoryRecord {
  id: string;
  date: string;
  symptom: string;
  cause_code: string;
  cause: string;
  action: string;
  parts: PartQty[];
  technician: string;
  downtime_minutes: number;
  work_order_number?: string;
}

export interface Supplier { name: string; price: number; lead_time_days: number; type: string }

export interface InventoryLocation {
  inventory_id: string;
  location: string;
  on_hand: number;
  reserved: number;
  available: number;
  last_counted_at: string | null;
  days_since_count: number | null;
  mismatch_flag: boolean;
}

export interface InventoryCheck {
  found: boolean;
  part_number: string;
  part_name: string;
  required_quantity: number;
  available: number;
  sufficient: boolean;
  locations: InventoryLocation[];
  suppliers: Supplier[];
  checked_at?: string;
}

export interface Proposal {
  id: string;
  kind: "reserve_part" | "purchase_request" | "record_restart";
  status: string;
  readback: string;
  requires_approval: boolean;
  payload: Record<string, unknown> & {
    part_number?: string;
    part_name?: string;
    quantity?: number;
    amount?: number;
    supplier?: string;
    approver?: { name: string; role_label: string };
    escalation_reason?: string;
  };
  created_at: string;
}

export interface Approval {
  id: string;
  work_order_id: string;
  amount: number;
  status: "pending" | "approved" | "rejected";
  required_role: Role;
  assigned_to: string;
  assigned_to_name: string;
  escalation_reason: string;
  requester_limit: number;
  supervisor_limit: number | null;
  requested_by_name: string;
  created_at: string;
  decided_at?: string;
  decided_by_name?: string;
  decision_reason?: string;
  can_decide?: boolean;
  context: {
    work_order_number: string;
    asset_code: string;
    asset_name: string;
    line_name: string;
    part_number: string;
    part_name: string;
    quantity: number;
    unit_price: number;
    supplier: string;
    lead_time_days: number | null;
    reported_at: string;
    symptoms: string;
    history: { date: string; cause: string; action: string; parts: PartQty[] }[];
    ai_recommendation: Diagnosis | null;
    heard: string;
    readback: string;
    inventory: InventoryCheck | null;
    inventory_mismatch: WorkOrder["inventory_mismatch"];
  };
}

export interface PurchaseRequest {
  id: string;
  number: string;
  work_order_id: string;
  work_order_number: string;
  asset_code: string;
  part_number: string;
  part_name: string;
  quantity: number;
  unit_price: number;
  amount: number;
  supplier: string;
  status: string;
  approved_by_name: string;
  requested_by_name: string;
  created_at: string;
  erp_reference: string | null;
  erp?: { simulated: boolean; system: string; message: string };
  lead_time_days?: number;
}

export interface Reservation {
  id: string;
  part_number: string;
  quantity: number;
  location: string;
  status: string;
  created_at: string;
}

export interface Asset {
  id: string;
  code: string;
  name: string;
  type: string;
  line_id: string;
  line_name?: string;
  make?: string;
  model?: string;
  criticality: string;
  aliases: string[];
  compatible_parts: string[];
  status: string;
  active: boolean;
  /** set by the write gate while a breakdown is open */
  down_since?: string | null;
  open_work_order_id?: string | null;
  last_repaired_at?: string | null;
}

export interface Snapshot {
  work_order: WorkOrder | null;
  asset?: Asset | null;
  history?: HistoryRecord[];
  diagnosis?: Diagnosis | null;
  inventory?: InventoryCheck | null;
  inventory_mismatch?: WorkOrder["inventory_mismatch"];
  proposal?: Proposal | null;
  approval?: Approval | null;
  purchase_requests?: PurchaseRequest[];
  reservations?: Reservation[];
}

export interface AuditEvent {
  id: string;
  seq: number;
  at: string;
  actor_id: string;
  actor_name: string;
  actor_role: string;
  action: string;
  entity_type: string;
  entity_id: string;
  work_order_id: string | null;
  summary: string;
  details: Record<string, unknown>;
  hash: string;
  prev_hash: string;
}

export interface TranscriptEntry { id: string; role: "technician" | "agent" | "system"; speaker: string; text: string; language: string; at: string }

export interface ToolExecution { id: string; tool: string; args: Record<string, unknown>; status: string; message: string; duration_ms: number; at: string }

export interface InventoryRow {
  id: string;
  part_number: string;
  part_name: string;
  category: string;
  location: string;
  on_hand: number;
  reserved: number;
  available: number;
  reorder_level: number;
  below_reorder: boolean;
  last_counted_at: string | null;
  mismatch_flag: boolean;
  physical_count: number | null;
  mismatch_reported_by?: string;
  suppliers: Supplier[];
}

export interface CauseCode { id: string; code: string; name: string; category: string; asset_types: string[]; recommended_action: string }

export interface Kpis {
  period_days: number;
  open_work_orders: number;
  active_breakdowns: number;
  pending_approvals: number;
  breakdowns: number;
  closed_work_orders: number;
  mttr_minutes: number | null;
  total_downtime_minutes: number;
  approval_turnaround_minutes: number | null;
  record_completeness_pct: number | null;
  downtime_by_line: { line: string; minutes: number }[];
  repeat_failures: { asset_id: string; asset_code: string; asset_name: string; line: string; failures: number; top_cause: string }[];
  by_cause: { cause: string; count: number }[];
  weekly: { week: string; breakdowns: number; downtime_minutes: number }[];
  stock_mismatches: number;
  shortages: number;
}

export interface Line { id: string; name: string; number: string | null; factory_id: string; area?: string }
export interface Factory { id: string; name: string; location: string; timezone: string }

export interface OrgUser {
  id: string;
  name: string;
  email: string;
  role: Role;
  role_label: string;
  line_ids: string[];
  preferred_language: string;
  approval_limit: number | null;
  effective_limit: number;
  active: boolean;
}

export interface Handover {
  id: string;
  generated_at: string;
  generated_by_name: string;
  hours: number;
  languages: string[];
  summaries: Record<string, string>;
  stats: { closed: number; open: number; pending_approvals: number; mismatches: number; downtime_minutes: number };
}

export interface Notification { id: string; kind: string; title: string; body: string; link: string; read: boolean; created_at: string }

// ---------------------------------------------------------------- evidence: plant baseline, voice quality, manuals
export interface Dist { n: number; median: number | null; p75: number | null; mean: number | null }
export interface Share { numerator: number; denominator: number; pct: number | null }
export interface BaselineSide {
  breakdowns: number;
  downtime_minutes: Dist;
  coordination_minutes: Dist;
  approval_wait_minutes: Dist;
  approval_wait_over_1h: Share;
  approvals_without_record: Share;
  record_completeness: Share;
  recorded_in_system: Share;
  knowledge_concentration: Share & { asset_ids: string[]; critical_assets: number; critical_assets_without_two_repairs: number };
}
export interface BaselineImport {
  id: string; label: string; filename: string; rows: number; rejected_rows: number; period_start: string; period_end: string;
  imported_by_name: string; imported_at: string; unmatched_machines: string[];
}
export interface BaselineReport {
  source: { demo_data: boolean; imports: BaselineImport[] };
  before: BaselineSide | null;
  with_linesaathi: BaselineSide;
  warnings: string[];
  definitions: Record<string, string>;
}
export interface VoiceQuality {
  period_days: number; utterances: number; sessions: number;
  snr_db: { n: number; median: number | null; p10: number | null };
  low_snr_share_pct: number | null; clipping_share_pct: number | null;
  barge_in: { count: number; acknowledged: number; ack_ms_median: number | null; ack_ms_p95: number | null;
    playback_stop_ms_median: number | null; playback_stop_ms_max: number | null; stale_audio_chunks_dropped: number; note: string };
  by_noise_band: { band: string; utterances: number; sessions: number; readbacks: number; rejected: number; rejected_pct: number | null }[];
  stop_rule: { threshold_pct: number; worst_band_rejected_pct: number | null; status: string };
}
export interface LibraryDoc {
  id: string; title: string; doc_type: "manual" | "sop"; filename: string; pages: number; sections: number; chunks: number;
  make: string; model: string; revision: string; asset_codes: string[]; asset_types: string[]; status: "ingesting" | "ready" | "failed" | "withdrawn";
  uploaded_by_name: string; uploaded_at: string; safety_sections: number; part_numbers: string[]; provenance: string;
}
export interface DocumentLibrary {
  documents: LibraryDoc[];
  sample_sections: number;
  sample_titles: string[];
  coverage: { assets: number; with_oem_manual: number; covered_codes: string[]; missing_codes: string[] };
}
export interface DocSearchResult {
  id: string; doc_type: string; title: string; section: string; content: string; safety: boolean; score: number;
  provenance: string; sample: boolean; citation: string;
}
