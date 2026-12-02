# LineSaathi

**Let the line wait for the repair, not for the paperwork.**

LineSaathi is a voice-driven maintenance assistant for Indian shop floors (PS-02). A technician reports a breakdown in
Hindi, Kannada, Tamil, Telugu, English or a mix of them. One spoken report then runs the whole workflow: identify the machine, pull its
repair history and the OEM manual, propose the cause and spare, check stock, reserve the part or raise a purchase request,
route it for approval when it is over the limit, execute and verify, confirm the restart, and close the work order with
a full audit trail and a shift handover.

> **Gemini proposes. The deterministic write gate validates and commits. Humans approve above their limits.**

---

## What is real, and what is a fallback

| Capability | Status in this MVP |
|---|---|
| Write gate, state machine, RBAC, spend limits, idempotency, verification, hash-chained audit | **Implemented and tested** (198 backend tests) |
| Zero-error validation: 20 scripted breakdowns × 3 technician speakers (+ 20 canonical) | **80/80 runs pass, 0 illegitimate writes.** Every run is checked by 10 independent ledger invariants and a replay attack. Text input, offline agent. `--agent gemini` runs the same checks through Gemini (not yet run: no key) |
| Noisy-floor barge-in | Push-to-talk (noise cannot interrupt), stale audio dropped after a press, interruption acknowledgement timed, per-utterance SNR/clipping measured on the tablet. Noise bench (`app.eval.noise_bench`) mixes recorded speech with floor noise at 20/10/5/0 dB through Gemini Live. **Not yet run on real recordings** |
| OEM manuals | Upload real PDF/text manuals and SOPs: sectioned with page citations, safety-tagged, audited. They replace the demo sample texts machine by machine. **The seed ships only demo samples**, labelled as such everywhere |
| Plant baseline | Import the plant's breakdown register. Analytics compares before vs with LineSaathi on the plant's own numbers. No survey figures. **No real plant data is included** |
| Gemini Live voice (`gemini-3.8-live`, native audio, push-to-talk, barge-in, tool calls, custom vocabulary) | **Implemented.** The protocol is tested against a scripted Live session. **Not yet run against the real API**: no key was available while building. Set `GEMINI_API_KEY` to enable it. |
| Gemini text agent (browser speech in and out, Gemini reasons and calls tools) | Implemented. Runs when Gemini is configured and the browser sends text. |
| **Offline agent** (deterministic multilingual dialogue over the same tools and gate) | Implemented and tested. **This is what runs when no Gemini key is set.** The UI labels it as such. Browser Web Speech API does the speech. |
| Firestore | `FirestoreStore` implemented, with rules, composite indexes, emulator compose file and contract tests. **The Firestore contract tests have not been executed yet** (no emulator or credentials on the build machine). Local dev uses `LocalStore`, a transactional JSON-file store with the same semantics. |
| CMMS / ERP | **Development adapters.** They contact no external system and are labelled "dev adapter" in the UI. The interfaces are ready (see [docs/INTEGRATIONS.md](docs/INTEGRATIONS.md)). |
| Tally / Excel CSV stock import | Real parser for Tally stock-summary exports |
| Google Chat approval cards | Webhook delivery implemented. Active only when `GOOGLE_CHAT_WEBHOOK_URL` is set. Approvals always appear in-app. |
| BigQuery audit mirror / Cloud Logging | Structured audit logs always go to stdout, which Cloud Run sends to Cloud Logging. BigQuery is used when `BIGQUERY_AUDIT_TABLE` is set. |

---

## Quick start (Windows, local)

Prerequisites: Python 3.11+ (or `uv`), Node 20+.

```powershell
.\start-dev.ps1          # installs deps on first run, opens backend (:8000) and frontend (:5173)
```

Open **http://localhost:5173** and use Chrome or Edge, which have speech recognition. Demo data is seeded automatically on first start.
Use `.\start-dev.ps1 -Reset` to wipe the local demo data.

<details><summary>Manual steps</summary>

```powershell
cd backend
uv venv .venv --python 3.11; uv pip install --python .venv -r requirements.txt -r requirements-dev.txt
copy .env.example .env
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

cd ..\frontend
npm install
npm run dev
```

Single-port mode: run `npm run build` in `frontend/`. The backend then serves the PWA at http://127.0.0.1:8000.
</details>

### Enable Gemini

Put the key in `backend/.env`:

```
GEMINI_API_KEY=...            # Gemini API (AI Studio)
GEMINI_LIVE_MODEL=gemini-3.8-live
```

To use Vertex / Gemini Enterprise Agent Platform with service-account credentials instead, set `GEMINI_USE_VERTEX=true`, `GCP_PROJECT=...`.
At startup, **Organisation → System & AI** checks with `models.list()` that the configured model IDs exist for your key.

### Demo accounts (password `LineSaathi@2026`)

| Who | Email | Role |
|---|---|---|
| Ravi Kumar | ravi@demo.linesaathi.in | Technician, Lines 3–4 (Hindi) |
| Lakshmi Narayanan | lakshmi@demo.linesaathi.in | Technician, Lines 1–2 (Tamil) |
| Manjunath Gowda | manjunath@demo.linesaathi.in | Technician, Lines 2–3 (Kannada) |
| Suresh Patil | suresh@demo.linesaathi.in | Supervisor, Lines 3–4, ₹10,000 limit |
| Kavya Rao | kavya@demo.linesaathi.in | Supervisor, Lines 1–2, ₹10,000 limit |
| Anand Kulkarni | anand@demo.linesaathi.in | Maintenance Head, ₹1,00,000 limit |
| Priya Sharma | admin@demo.linesaathi.in | Plant Administrator |
| Vikram Jadhav | vikram@shakti.example | Technician in a **different organisation** (isolation demo) |

The login page has one-click buttons for the main roles.

---

## The demo (about 3 minutes)

1. **Ravi** opens **Report breakdown** and holds the mic (or space bar). He says: *"Line 3 ka press band, pressure drop. Last month jaisa."*
   The agent identifies **PR-250**, opens **WO-1042** and starts the downtime clock.
2. He says *"Haan"*. The agent replies with the history (*14 Oct, hydraulic seal leak, SK-250*), the manual's diagnosis and the LOTO safety note, then the stock: SK-250 **0 in stock**, local dealer **₹18,000**, 1 day.
3. He says *"Haan"*. The agent reads back digit by digit: *"S, K, do, paanch, zero … ₹18,000 … needs approval from Anand Kulkarni"*.
4. He says *"Haan"*. The gate sees ₹18,000 is above the **₹10,000 supervisor limit** and routes the request to the **Maintenance Head**. Nothing is purchased yet.
5. **Suresh** sees the request on his dashboard but **cannot approve it**, because it is above his limit. **Anand** opens the approval card, which shows the full context, and approves.
6. Ravi's screen and voice update straight away: *"Approval mil gaya … PR-311 raise ho gaya."*
7. Ravi says *"Machine chalu ho gayi"* and confirms the read-back. **WO-1042 closes**: Hydraulic seal leak · SK-250 ×1 via PR-311 · downtime · approved by Anand.
   Check **Audit trail → Verify integrity** and **Shift handover** (English, Hindi, Tamil, Kannada, Telugu).

No microphone? Use **"Type instead / quick phrases"** on the voice screen.

---

## Architecture in one picture

```
Technician PWA ──audio/text──▶ Voice gateway (FastAPI WS) ──▶ Gemini Live / text agent / offline agent
                                                                │  read-only tools: asset, history, manuals, stock
                                                                │  propose_* tools: reservation, purchase, restart
                                                                ▼
                         Deterministic WRITE GATE  (RBAC · org isolation · state machine · spend limit ·
                                                     spoken-yes check · idempotency · transaction · verify)
                              │                 │                      │
                       Approval service    Firestore            CMMS / ERP adapters
                       (in-app + Chat)    (+ audit chain)       (dev adapters in MVP)
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the write-gate pipeline, the state machine and the data model (25 collections).

## Repository layout

```
backend/   FastAPI app: api/ (REST + WebSockets), services/gate.py (write gate), agent/ (tools, Gemini Live, offline agent),
           db/store.py (Firestore + LocalStore), seed/, eval/scenarios.py, tests/
frontend/  React + TypeScript + Vite + Tailwind PWA: pages/Voice.tsx (technician voice screen), approvals, dashboards …
docs/      architecture, API, deployment, integrations, testing, scenario results
Dockerfile, docker-compose.yml (Firestore emulator), firestore.rules, firestore.indexes.json, deploy/cloudrun.sh
```

## Tests

```powershell
cd backend;  .venv\Scripts\python.exe -m pytest              # 198 tests
             .venv\Scripts\python.exe -m app.eval.scenarios  # 20 canonical + 20x3 speaker runs -> docs/SCENARIO_RESULTS.md
             .venv\Scripts\python.exe -m app.eval.noise_bench --help   # recorded speech + floor noise through Gemini Live
cd frontend; npm test; npm run build                          # unit tests + strict type-check + build
```

Results, the zero-error invariants, and the floor-test / noise-bench protocol: [docs/TESTING.md](docs/TESTING.md).

## Documentation

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): components, write gate, state machine, data model, security
- [docs/API.md](docs/API.md): REST endpoints and the voice WebSocket protocol (interactive docs at `/docs`)
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md): Cloud Run, Firestore, Secret Manager, IAM, Gemini, BigQuery, Google Chat
- [docs/INTEGRATIONS.md](docs/INTEGRATIONS.md): adapter interfaces and how to connect a real CMMS, ERP or Tally
- [docs/TESTING.md](docs/TESTING.md): what is tested, the results, and what still needs a human
- [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md): checklist, decisions, known limitations, next steps
