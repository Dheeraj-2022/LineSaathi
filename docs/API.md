# API

Interactive OpenAPI docs: **http://127.0.0.1:8000/docs**. All endpoints except auth and health need `Authorization: Bearer <token>`.
Write endpoints accept an optional `Idempotency-Key` header. Errors look like `{"error": "<code>", "message": "...", "details": {}}`.
Codes include `permission_denied` (403), `limit_exceeded` (403), `not_found` (404), `invalid_transition` / `conflict` (409),
`validation_failed` (422), `already_processed` (409) and `verification_failed` (500).

## Auth
| Method | Path | |
|---|---|---|
| POST | `/api/auth/register` | Create organisation + plant admin → `{token, user}` |
| POST | `/api/auth/login` | `{email, password}` → `{token, user}` |
| GET | `/api/auth/me` | Current user, permissions, effective approval limit |

## Work orders (the write gate)
| Method | Path | Permission | Notes |
|---|---|---|---|
| GET | `/api/work-orders?open=true&state=&asset_id=` | workorder.read | Scoped to the role (own, line, or plant) |
| POST | `/api/work-orders` | workorder.create | `{asset_id, symptoms, severity}`. Reuses an existing open WO for the asset |
| GET | `/api/work-orders/{id}` | workorder.read | Snapshot + audit + transcript + tool calls + proposals + decisions |
| GET | `/api/work-orders/{id}/diagnosis-candidates` | workorder.read | Grounded cause ranking |
| POST | `/api/work-orders/{id}/history` · `/diagnosis` · `/inventory-check` | workorder.execute | Workflow progress records |
| POST | `/api/work-orders/{id}/proposals` | workorder.execute | `{kind: reserve_part \| purchase_request \| record_restart, params}`. The amount is computed server-side |
| POST | `/api/proposals/{id}/confirm` | workorder.execute | Technician confirmation. Executes, or routes for approval |
| POST | `/api/proposals/{id}/cancel` | workorder.execute | |
| POST | `/api/work-orders/{id}/restart` | workorder.execute | `{restart_ok, cause_code, action_taken, parts_consumed[], notes}`. Auto-closes when conditions are met |
| POST | `/api/work-orders/{id}/close` | workorder.execute | Validated closure |
| POST | `/api/work-orders/{id}/cancel` | workorder.cancel | `{reason}` |

## Approvals and purchase requests
| Method | Path | Permission |
|---|---|---|
| GET | `/api/approvals?status=&mine=` | approval.read. Each row carries `can_decide` |
| GET | `/api/approvals/{id}` | approval.read. Full context card |
| POST | `/api/approvals/{id}/decision` | approval.decide. `{decision: approve \| reject, reason}`. Enforces the limit, no self-approval, and a reason for rejection |
| GET | `/api/purchase-requests` | purchase.read |
| POST | `/api/purchase-requests/{id}/status` | purchase.manage. `ordered` / `received` / `cancelled` |

## Inventory, assets, knowledge
`GET /api/inventory` · `POST /api/inventory` (admin) · `POST /api/inventory/mismatch` (inventory.flag) ·
`POST /api/inventory/{id}/recount` (inventory.manage) · `GET/POST/PATCH /api/parts` · `GET/POST /api/cause-codes` ·
`GET/POST/PATCH /api/assets` · `GET /api/assets/{id}` · `POST /api/assets/resolve {text}` ·
`GET /api/documents` · `GET /api/documents/search?q=&asset_id=` · `POST /api/documents` (admin)

## Organisation administration (plant_admin)
`GET/PATCH /api/org` (limits, languages) · `GET/POST /api/factories` · `GET/POST /api/lines` · `GET/POST/PATCH /api/users` ·
`POST /api/import/{tally|inventory|assets|parts|users}` (multipart CSV) · `GET/PATCH /api/integrations/{kind}`

## Audit, analytics, handover
`GET /api/audit?work_order_id=&action=&limit=` · `GET /api/audit/verify` (hash-chain check) · `GET /api/analytics/kpis?days=` ·
`GET /api/dashboard` · `GET/POST /api/handovers` · `GET /api/notifications` · `GET /api/voice-sessions` · `GET /api/system/status`

## WebSockets

### `/ws/voice?token=<jwt>`
Client → server:
```jsonc
{"type": "start", "mode": "auto|live|text", "language": "hi", "work_order_id": null}
{"type": "activity_start"}                     // push-to-talk pressed (live mode)
{"type": "audio", "data": "<base64 PCM16 LE, 16 kHz mono, ~40 ms>"}
{"type": "activity_end"}                       // released
{"type": "text", "text": "Line 3 ka press band…"}   // browser speech recognition or typed
{"type": "ui_confirm", "proposal_id": "…"} | {"type": "ui_cancel", "proposal_id": "…"}
{"type": "close"}
```
Server → client: `session` (mode, model, label) · `status` · `transcript {role, text, final}` · `audio` (base64 PCM16 24 kHz) ·
`interrupted` (stop playback) · `turn_complete` · `tool {name, status}` · `workflow` (work-order snapshot) · `error`.

### `/ws/events?token=<jwt>`
Live UI events: `workorder.created|updated|closed`, `approval.requested|decided`, `inventory.mismatch`.

## Evidence endpoints (added 30 Nov 2026)

| Method | Path | Who | Purpose |
|---|---|---|---|
| GET | `/api/documents/library` | all roles | Uploaded manuals/SOPs, demo-sample count, machines without an OEM manual |
| POST | `/api/documents/upload` | plant admin | Multipart: `file` (PDF/txt/md), `title`, `doc_type` (manual\|sop), `make`, `model`, `revision`, `asset_codes`, `asset_types` |
| POST | `/api/documents/library/{id}/withdraw` | plant admin | `{reason}`; withdrawn documents are never retrieved again |
| GET | `/api/documents/search?q=&asset_id=` | all roles | Results now include `citation`, `provenance`, `sample`, `page_start/end` |
| POST | `/api/baseline/import` | plant admin | Multipart `file` = breakdown register CSV (`docs/templates/breakdown_register_template.csv`) |
| GET | `/api/analytics/baseline` | supervisor+ | Before (register) vs with LineSaathi, with sample sizes, definitions and warnings |
| GET | `/api/analytics/voice-quality?days=30` | supervisor+ | SNR, clipping, barge-ins, acknowledgement times, read-back rejections by noise band, stop rule |

Voice WebSocket: the client sends `{"type":"utterance_metrics", snr_db, speech_dbfs, noise_dbfs, clipped_pct, duration_ms,
barge_in, playback_stop_ms}` after each push-to-talk utterance. On a barge-in the server sends `{"type":"interrupted","reason":"barge_in"}`.

