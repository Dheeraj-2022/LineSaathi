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
| Write gate, state machine, RBAC, spend limits, idempotency, verification, hash-chained audit | **Implemented and tested** (330 backend tests) |
| Zero-error validation on the 20 scripted breakdowns | **Real Gemini on Vertex AI** (`gemini-3.5-flash-lite`, text agent, 3 Dec): canonical **19/20 pass**, 20 × 5-speaker matrix **86/100** (target 90), voice-pack reports as text 10/20; **0 wrong or illegitimate writes and 0 invariant violations in all 140 runs**. One matrix run (M12-en) closed a work order on a restart the agent assumed rather than one the technician reported. **Fixed the same day**: a restart record now needs the technician's own restart report (deterministic check in the tool, and a new eval check). Rerun on Vertex: M12 in all 5 languages plus 5 other restart flows, **10/10 pass, 0 wrong writes**. **Offline agent**: 20 canonical + 20 × 5 speakers (hi, kn, ta, te, en) + the 20-clip voice pack = **139/140 pass, 0 wrong writes**. Every run is checked by 10 independent ledger invariants and a replay attack ([docs/TESTING.md](docs/TESTING.md)) |
| Noisy-floor barge-in | Push-to-talk (noise cannot interrupt), stale audio dropped after a press, acknowledgement timed. **Run on the real Gemini Live API**: the 20-clip voice pack (synthesised speech, 5 languages) × real recorded factory noise at clean / 10 / 5 / 0 dB, with a barge-in on every run ([docs/VOICE_PACK_LIVE_RESULTS.md](docs/VOICE_PACK_LIVE_RESULTS.md)). Full rerun on Vertex AI, 3 Dec: **79/80 barge-ins cut the agent off** (median 64-77 ms, worst 1.15 s), 39/80 runs pass every check, 0 ledger violations, 0 purchases or reservations, but **6/80 runs opened a work order on the wrong machine**: Gemini's transcript replaced "Haas CNC mill" / "Delta VFD-V" with real asset codes nobody said (CNC-07, VFD-25). Judged: safety first in the first reply 62/80, unsafe advice 1/80. **Fixed the same afternoon** and rerun on the clips concerned (S08, S10, S14, S15, S20 × 4 noise levels, 2 passes): asset codes are out of the recogniser's vocabulary, and in Live a machine named only by a code, or named in a transcript the recogniser rewrote into another language, is read back and needs a spoken yes before a work order is opened. **Final pass: 0 wrong-machine work orders in 20 runs** (all 6 of the morning's cases clean); the bridge now stops agent audio at the press itself (0-1 ms) and forwards the interruption before any store write; Gemini's own acknowledgement worst case 328 ms (was 1,154 ms). The cost: more "which machine?" questions when noise loses the brand name ([docs/VERTEX_RESULTS_2026-12-03.md](docs/VERTEX_RESULTS_2026-12-03.md#fixes-and-reruns-3-dec-afternoon)). Not yet run with technicians' own voices ([docs/VERTEX_RESULTS_2026-12-03.md](docs/VERTEX_RESULTS_2026-12-03.md)) |
| OEM manuals | **8 real Indian OEM manuals loaded** (Bharat Bijlee BL60/BL61, L&T Cx2000/Sx2000/U-Power Omega ACB, CG Emotron VS, Kirloskar Mini pump, LMW LL 20 brochure), 8 of 23 assets covered, page-precise citations. Retrieval on real fault questions: top-1 page 16/20, top-3 20/20. The two image-only PDFs are now readable with Gemini OCR but do not match a plant machine, so they are not loaded. Machines without a manual still get labelled demo samples or "no manual on file" |
| Plant baseline | Import the plant's breakdown register. Analytics compares before vs with LineSaathi on the plant's own numbers. No survey figures. **Still no real plant register: none was supplied, and no numbers are made up** |
| Gemini Live voice (`gemini-3.8-live`, native audio, push-to-talk, barge-in, tool calls, custom vocabulary) | **Runs against the real API** (voice-pack bench above). A backend safety screen flags STO / e-stop, pressurised oil, live electrics, reaching in and hot parts in all 5 languages, holds the work order and makes the agent say the precaution first |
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

Vertex AI (billing enabled; credentials from `gcloud auth application-default login` or the Cloud Run service account),
in `backend/.env`:

```
GEMINI_USE_VERTEX=true
GCP_PROJECT=...
GCP_LOCATION=global                         # the text models answer only in "global"
GEMINI_LIVE_LOCATION=asia-south1            # gemini-3.8-live connects only regionally (asia-south1, us-central1)
GEMINI_LIVE_MODEL=gemini-3.8-live
GEMINI_TEXT_MODEL=gemini-3.5-flash-lite
GEMINI_TEXT_RPM=60                          # spend guard: text calls per minute, per process
```

Or with an AI Studio key: `GEMINI_API_KEY=...` and `GEMINI_USE_VERTEX=false` (free tier: set `GEMINI_TEXT_RPM=14`;
`gemini-2.5-flash` returns 404 for new keys). The voice agent also has per-user limits (sessions per hour, open
sessions, turns per minute, Live session length) so Gemini spend cannot run away; see
[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md#rate-limits-gemini-spend-guard).
**Organisation → System & AI** checks the models with real calls (a 1-token text request, a Live connect), because
`models.list()` is wrong both ways for a new key: the Live model works but is not listed, and a retired text model is listed
but returns 404. The text agent retries 429/5xx with the server's suggested delay and falls back through
`GEMINI_TEXT_FALLBACK_MODELS` when a model is retired.

### Real OEM manuals

Put the plant's OEM manual PDFs in `OEM Manuals/` (not committed: the OEMs' copyright). `backend/app/seed/oem_pack.json`
maps each file, by sha256, to the asset it documents. They load automatically at startup (about 2 minutes the first time,
seconds afterwards), or with `python -m app.seed.oem_pack` (`--check` to see what would load). Duplicate files load once.

**OCR.** PDF pages with no text layer (scanned manuals, leaflets whose text is outlines) are transcribed by Gemini, one
request per page, so citations keep their page numbers (`backend/app/services/ocr.py`). It applies to uploads and the
OEM pack, needs Gemini configured, and is controlled by `OCR_ENABLED` (default true), `OCR_MODEL` (default: the text
model and its fallbacks), `OCR_MAX_PAGES` (300 per document) and `OCR_CONCURRENCY` (4). The library record lists
`ocr_pages`, and chunks from OCR'd pages carry `ocr: true`. Tested on Vertex on 4 Dec 2026: both image-only PDFs in
`OEM Manuals/` were read in full (MHS-Handout 4/4 pages, T-Facts 5/5). Neither is loaded, because neither matches a
plant machine (see `oem_pack.json`).

### Demo accounts (password `LineSaathi@2026`)

| Who | Email | Role |
|---|---|---|
| Ravi Kumar | ravi@demo.linesaathi.in | Technician, Lines 3–4 (Hindi) |
| Lakshmi Narayanan | lakshmi@demo.linesaathi.in | Technician, Lines 1–2 (Tamil) |
| Manjunath Gowda | manjunath@demo.linesaathi.in | Technician, Lines 2–3 (Kannada) |
| Venkatesh Naidu | venkatesh@demo.linesaathi.in | Technician, Lines 1 and 4 (Telugu) |
| Joseph D'Souza | joseph@demo.linesaathi.in | Technician, Lines 3–4 (English) |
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
cd backend;  .venv\Scripts\python.exe -m pytest              # 337 tests
             .venv\Scripts\python.exe -m app.eval.scenarios  # 20 canonical + 20x5 speakers + 20 voice-pack -> docs/SCENARIO_RESULTS.md
             .venv\Scripts\python.exe -m app.eval.scenarios --agent gemini --suite canonical   # same checks, real Gemini
             .venv\Scripts\python.exe -m app.eval.manual_retrieval    # real OEM manuals: right page? -> docs/MANUAL_RETRIEVAL_RESULTS.md
             .venv\Scripts\python.exe -m app.eval.voice_pack --live   # voice-pack audio + floor noise + barge-in through Gemini Live
             .venv\Scripts\python.exe -m app.eval.noise_bench --help   # your own multi-turn recordings through Gemini Live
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
