# Architecture

## Principle

The language model never writes to a system of record. It can **read** (through tools that return exact stored data) and
**propose** (through tools that create a pending proposal). Only `backend/app/services/gate.py`, the deterministic
**write gate**, commits changes. It commits after the technician confirms and, when the amount is over the limit, after a
human approves.

## Components

| Component | Code | Job |
|---|---|---|
| Technician PWA | `frontend/src/pages/Voice.tsx`, `lib/audio.ts`, `public/pcm-worklet.js` | Push-to-talk, 16 kHz PCM capture, 24 kHz playback, barge-in, live transcript, workflow cards |
| Voice gateway | `backend/app/api/voice.py` | `/ws/voice`. Picks the mode (Gemini Live, Gemini text, offline), relays audio and transcripts, pushes workflow snapshots and approval events |
| Gemini Live bridge | `backend/app/agent/gemini.py` (`LiveBridge`) | `client.aio.live.connect(model=gemini-3.8-live)`. Manual activity detection (push-to-talk), input/output transcription with `custom_vocabulary`, blocking function calls answered by the toolbox, interruption forwarding, context-window compression |
| Gemini text agent | `backend/app/agent/gemini.py` (`GeminiTextAgent`) | Same tools through `generate_content` with manual function calling. Used when the browser sends recognised text |
| Offline agent | `backend/app/agent/offline.py` | Deterministic multilingual dialogue policy over the same tools. Used without a Gemini key and for reproducible scenario tests |
| Toolbox | `backend/app/agent/tools.py` | 15 tools: read-only (`identify_asset`, `get_maintenance_history`, `search_manuals`, `suggest_diagnosis`, `check_inventory`, …) and proposal (`propose_reservation`, `propose_purchase_request`, `propose_restart_record`, `confirm_pending_action`, …). Every call is logged to `tool_executions` |
| Knowledge | `backend/app/services/knowledge.py`, `language.py` | Alias-based asset resolution across Devanagari, Kannada, Tamil, Telugu and romanised text. Spoken part-number capture ("es kay two five zero", "एस के दो पांच शून्य"). BM25 retrieval over manuals and SOPs. Grounded diagnosis ranking (history + troubleshooting map). Stock with last-counted dates |
| Write gate | `backend/app/services/gate.py` | All commits (see below) |
| Audit | `backend/app/services/audit.py` | Hash-chained, append-only events written in the same transaction as the change. Mirrored to Cloud Logging and optionally BigQuery |
| Event hub | `backend/app/services/events.py` | In-process fan-out to `/ws/events` and voice sessions (approval decided, so the technician hears it) |
| Store | `backend/app/db/store.py` | `FirestoreStore` (production) and `LocalStore` (dev fallback). Same interface and transaction semantics (reads before writes, atomic commit). Append-only collections are enforced at this layer |
| Adapters | `backend/app/adapters/` | `ErpAdapter` / `CmmsAdapter` interfaces with labelled dev adapters, the Tally CSV parser, and the Google Chat webhook |

## The write gate pipeline

Every public operation (`open_work_order`, `record_diagnosis`, `create_proposal`, `confirm_proposal`, `decide_approval`,
`close_work_order`, `report_stock_mismatch`, …) runs these steps:

1. **Authorise**: role permission (`core/permissions.py`) plus record-level access: the record belongs to the same organisation; technicians only see their own or their line's work orders; supervisors only their lines.
2. **Validate**: every identifier is looked up in the database: asset, part (and that it fits the asset's bill of materials), cause code (and that it applies to the asset type), and supplier. **Prices and amounts are computed by the gate from the supplier catalogue. They are never accepted from the model or the client.**
3. **State machine**: `domain/state_machine.py`. An illegal transition raises `InvalidTransition`.
4. **Spend limit**: the amount is compared with the actor's effective limit (personal override, otherwise the organisation's role default). Above the limit, an approval request is routed to the lowest role in the chain (supervisor → maintenance head → plant admin) whose limit covers it, preferring someone assigned to that line. The requester cannot approve their own request.
5. **Spoken confirmation**: `confirm_pending_action` checks the **technician's own transcribed words** for a clear yes (haan, haudu, aama, yes …), not the model's paraphrase. A UI tap counts as confirmation and is recorded with `channel=ui`.
6. **Idempotency**: a key (header `Idempotency-Key`, or derived from the proposal or approval id) is stored in the same transaction. A replay returns the first result and never re-executes.
7. **Commit**: one transaction writes the change, the state history entry and the audit events.
8. **Verify**: the committed documents are re-read and checked. A mismatch raises `VerificationFailed`.
9. **Notify**: in-app notification, WebSocket events, and the optional Google Chat card.

A purchase request is created **only** after approval, or directly when the amount is within the confirmer's limit. A
rejected approval moves the work order to `REJECTED`, which is still open. The technician is told the reason and offered
the alternative supplier.

## Work-order state machine

```mermaid
stateDiagram-v2
  [*] --> REPORTED
  REPORTED --> ASSET_IDENTIFIED
  ASSET_IDENTIFIED --> HISTORY_RETRIEVED
  HISTORY_RETRIEVED --> DIAGNOSIS_PROPOSED
  DIAGNOSIS_PROPOSED --> INVENTORY_CHECKED
  INVENTORY_CHECKED --> ACTION_AWAITING_CONFIRMATION
  ACTION_AWAITING_CONFIRMATION --> EXECUTION_PENDING: within limit
  ACTION_AWAITING_CONFIRMATION --> APPROVAL_PENDING: over limit
  ACTION_AWAITING_CONFIRMATION --> INVENTORY_CHECKED: technician says no
  APPROVAL_PENDING --> APPROVED
  APPROVAL_PENDING --> REJECTED
  REJECTED --> INVENTORY_CHECKED: replan (stays open)
  APPROVED --> EXECUTION_PENDING
  EXECUTION_PENDING --> EXECUTED
  EXECUTION_PENDING --> EXECUTION_FAILED
  EXECUTION_FAILED --> EXECUTION_PENDING
  EXECUTED --> RESTART_PENDING
  RESTART_PENDING --> VERIFIED: technician confirms restart
  RESTART_PENDING --> RESTART_FAILED
  RESTART_FAILED --> DIAGNOSIS_PROPOSED
  VERIFIED --> CLOSED: completion conditions met
  CLOSED --> [*]
```

The full transition table, including rework loops and `CANCELLED`, is in `backend/app/domain/state_machine.py`.
**Closure** requires a `VERIFIED` state, a confirmed restart, a valid final cause code, the repair action, recorded parts
consumption covered by reservations or purchase requests on this work order, and no pending approval. On close, reserved
stock is consumed (the remainder released), downtime is computed from the report time to the restart, and a
`maintenance_records` entry is written so the next breakdown on this machine finds this fix.

## Data model

All tenant records carry `org_id`, and `core/context.py: Tenant` filters every read by it. Timestamps are ISO-8601 UTC strings.

| # | Collection | Purpose |
|---|---|---|
| 1 | `organizations` | Name, settings (`role_limits`, approval chain, languages) |
| 2 | `factories` | Plants |
| 3 | `lines` | Production lines with spoken `number` |
| 4 | `users` | Role, lines, preferred language, optional personal `approval_limit`, PBKDF2 password hash |
| 5 | roles & permissions | Code (`core/permissions.py`). Limits are per organisation and per user |
| 6 | `assets` | Code, type, make/model, criticality, status, compatible parts |
| 7 | asset aliases | `assets.aliases` (any script), `assets.type_keywords`, also fed to speech `custom_vocabulary` (except aliases that spell an asset code: codes are never in the recogniser's vocabulary, and in Live a code-only match is read back before a work order) |
| 8 | `maintenance_records` | History: legacy imports and every closed work order |
| 9 | `work_orders` | State, state history, diagnosis, inventory snapshot, restart, completion, summary, downtime |
| 10 | `failure_categories` | Hydraulic / Mechanical / Electrical / … |
| 11 | `cause_codes` | Final root-cause vocabulary, symptom phrases, part categories, safety notes |
| 12 | `spare_parts` | Catalogue with approved suppliers (price, lead time, type) |
| 13 | `inventory` | Per location: on hand, reserved, reorder level, last counted, mismatch flag and physical count |
| 14 | `reservations` | Stock reserved against a work order (active / consumed / released) |
| 15 | `purchase_requests` | Created only by the gate: number (PR-311), amount, authoriser, ERP reference |
| 16 | `approval_requests` | Workflow: amount, routing, escalation reason, full context for the approver card |
| 17 | `approval_decisions` | **Append-only** decision records with the approver's limit at decision time |
| 18 | `voice_sessions` | Mode, model, language, start and end, linked work order |
| 19 | `transcript_entries` | **Append-only** technician and agent turns |
| 20 | `tool_executions` | **Append-only** log of every AI tool call: arguments, status, latency |
| 21 | `audit_events` | **Append-only**, hash-chained (`seq`, `prev_hash`, `hash`) |
| 22 | `manuals` | OEM manual sections for retrieval |
| 23 | `sops` | SOP sections (safety flagged) |
| 24 | `shift_handovers` | Generated summaries in en, hi, ta, kn and te, plus stats |
| 25 | `integration_configs` | CMMS / ERP / Tally / Chat / BigQuery mode and enabled flag |
| + | `proposals`, `notifications`, `counters`, `idempotency_keys` | Gate internals |

## Security

- Authentication: email and password (PBKDF2-SHA256, 200k iterations), HS256 JWT. The secret comes from Secret Manager in production, and startup refuses the dev default.
- Organisation isolation: `Tenant` scoping on every read. A cross-tenant id returns *404 not found*, so existence is not leaked. This is tested.
- Firestore rules deny all client access. Only the backend service account (least-privilege IAM) touches data.
- No secrets in the frontend. The Gemini key stays on the server, and the browser talks only to the backend WebSocket.
- Audit immutability: store-layer guard, hash chain with `/api/audit/verify`, and Firestore rules.

## Decisions and assumptions

- **Proposal before identification is allowed**: `create_proposal` performs its own inventory check, so `ASSET_IDENTIFIED → ACTION_AWAITING_CONFIRMATION` is legal (for example, a supervisor using the app).
- **Opening a work order needs no confirmation.** It records a breakdown and starts the downtime clock. It is deduplicated per asset, so an existing open work order is reused.
- **Purchase is blocked when stock is available**, unless a physical-count mismatch has been flagged. This makes the technician reserve stock first.
- **Breakdown supplier choice**: when the technician names no supplier, the fastest lead time wins, then price. Choosing "OEM" selects the cheaper, slower supplier.
- **Retrieval is lexical (BM25 with Hinglish synonym expansion)** behind `knowledge.search_documents`. Vertex AI RAG Engine can replace it behind the same function.
- **Event hub is in-process.** The Cloud Run deploy pins one instance. Scale-out swaps in Pub/Sub (see DEPLOYMENT.md).
