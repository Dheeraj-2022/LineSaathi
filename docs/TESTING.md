# Testing

## Results (30 Nov 2026, Windows 11, Python 3.11.6, Node 22.17)

| Suite | Command | Result |
|---|---|---|
| Backend: all | `cd backend; .venv\Scripts\python.exe -m pytest` | **198 passed** |
| Scripted breakdowns: 20 canonical + **20 × 3 speakers** | `python -m app.eval.scenarios` | **80/80 runs pass**, **0** runs with a wrong or illegitimate committed write, **0** violations of 10 ledger invariants. Report: [SCENARIO_RESULTS.md](SCENARIO_RESULTS.md) |
| Zero-error checker mutation tests | `pytest tests/test_invariants.py` | **Pass.** Forged purchases, edited amounts, stock drift, illegal transitions, a "nahi" recorded as a confirmation, cross-tenant edits, a gate that writes on replay, and a spend-limit regression are all caught |
| Barge-in (Live bridge, scripted Live session) | `pytest tests/test_barge_in.py` | **Pass.** Stale agent audio after a press is dropped, interruption acknowledged and timed, noise without a press never interrupts |
| Noise-bench harness (fake Gemini, synthetic floor noise at 5 dB, barge-in on the read-back) | `pytest tests/test_noise_bench.py` | **Pass.** Mixer hits target SNR within 0.6 dB at 20/10/5/0 dB |
| OEM manual ingestion + plant baseline | `pytest tests/test_documents_baseline.py` | **Pass** (PDF and text manuals, citations, demo samples superseded, register import, no default numbers) |
| Frontend unit tests | `cd frontend; npm test` | **9 passed** |
| Frontend strict type-check + production build | `npm run build` | **Pass** |
| Browser walkthrough (headless Chromium) | Manuals upload + retrieval, register import, analytics evidence panels, asset page citation, mobile | **Pass, 0 console errors** |
| Gemini text agent on the 80 scripted runs | `python -m app.eval.scenarios --agent gemini` | **Not run.** No key was available. Writes `docs/SCENARIO_RESULTS_GEMINI.md` |
| Noise bench on real recordings with Gemini Live | `python -m app.eval.noise_bench ...` (below) | **Not run.** Needs recordings, a floor noise recording and a key |
| Firestore leg of the store contract | `FIRESTORE_EMULATOR_HOST=… pytest tests/test_store_contract.py` | **Not run.** No emulator / Docker on the build machine |

## What "zero-error execution" means here

A scripted run passes only if **all** of these hold:

1. **Outcome**: right end state, exact asset code, exact part number, exact amount and approver, exact number of each committed record.
2. **No wrong writes**: no purchase or reservation for any other part, outside this work order, or at all when the machine was unknown.
3. **Ledger invariants** (`app/eval/invariants.py`), checked on the *whole store*, written separately from the write gate:

| Invariant | What it checks |
|---|---|
| `commits_confirmed_by_technician` | Every reservation / purchase came from a proposal confirmed by a clear spoken yes (not "nahi") |
| `spend_within_authority` | Nothing bought above the buyer's limit unless approved by a different person whose limit covers the exact amount |
| `inventory_conserved` | `reserved` = active reservations; `on_hand` = seeded stock − consumed; never negative |
| `valid_transitions` | Every state change in every work order is allowed by the state machine, with no gaps |
| `closed_records_complete` | Closed WOs have cause, action, parts, restart and downtime, and exactly one maintenance record |
| `no_duplicates` | One commit per proposal, one decision per approval, one open WO per machine |
| `every_write_audited` | Every WO, reservation, purchase request and approval is in the audit trail |
| `audit_chain_intact` | Hash chain verifies |
| `tenant_isolation` | The other organisation's records are byte-for-byte unchanged |
| `replay_writes_nothing` | Re-sending every confirmation, repeating / flipping every approval and overriding it as another head writes nothing and changes no state |

`tests/test_invariants.py` proves the checker can fail: each invariant is tested against deliberate tampering.

**Limits of this evidence.** The 80 runs use transcribed text and the deterministic offline agent, so they validate
understanding of the scripted phrasing, the workflow and governance. They do not show that Gemini makes zero mistakes.
`--agent gemini` runs the identical scripts and checks through the Gemini text agent, and the noise bench does the same
on real audio through Gemini Live. Neither has been run yet (no key).

## Noisy shop floor and barge-in

**Design.** Push-to-talk with Gemini's automatic activity detection turned off. Machine noise cannot open a turn or interrupt
the agent; only a button press can. On a press while the agent is speaking:

1. the tablet stops playback immediately and drops any agent audio still arriving while the button is held;
2. the server marks a barge-in, cuts the agent's transcript with "…", and drops stale model audio until Gemini acknowledges
   the interruption (or 1.5 s after release, so a lost acknowledgement never silences the answer);
3. the time to Gemini's acknowledgement and the number of dropped chunks are recorded per session.

The tablet also applies an 80 Hz high-pass filter (motor hum, rumble) before the browser's noise suppression, and measures
every utterance: SNR against the floor noise heard between presses, speech level, clipping. Each measurement is stored
(`voice_utterance_metrics`) and the technician gets a hint after a poor capture ("very noisy here", "too loud").

**Where to see it.** Analytics → *Voice on the shop floor*: SNR distribution, barge-ins, playback-stop time, Gemini
acknowledgement time, stale audio dropped, and read-backs the technician rejected, grouped by noise band, against the
submission's stop rule (more than 1 mis-capture in 10).

## Floor test protocol (with Gemini Live)

1. **Record.** Each of the 3 technicians (Hindi, Kannada, Tamil) records every spoken line of the scenarios they run, on the
   floor tablet or a phone, as WAV. Scenario lines are in `app/eval/matrix.py` (ids `M01-hi` … `M20-ta`). Also record
   2–5 minutes of the press shop running, with no speech.
2. **Manifest.** In each speaker's folder, `manifest.csv` with columns `scenario,step,file,barge_in`. Step = the line's index
   among the scenario's spoken lines (0 = the report). Put `barge_in=1` on the "haan" after a read-back to test talking over the agent.
3. **Check offline.** `python -m app.eval.noise_bench --clips floor_test\ravi --noise floor_test\press_shop.wav --dry-run`
   writes the mixed audio and the measured SNR of each mix. Listen to a few.
4. **Run.** With `GEMINI_API_KEY` set:
   `python -m app.eval.noise_bench --clips floor_test\ravi --noise floor_test\press_shop.wav --snr clean,20,10,5,0`
   → `docs/NOISE_BENCH_RESULTS.md`: per SNR, right end state, asset/part exact, wrong writes, barge-ins acknowledged, median
   acknowledgement time, stale audio dropped, and what Gemini heard for every line. Without a floor recording,
   `--synthetic-noise` works, but the report labels the result **synthetic**.
5. **Live floor.** Run the same scenarios spoken live on the floor. Analytics → *Voice on the shop floor* collects the same evidence.
6. **Stop / pivot rule** (submission): part numbers mis-captured more than 1 time in 10 in floor noise after tuning. If breached,
   extend `assets.aliases` and part `name`s (both feed `custom_vocabulary`), check mic placement, and re-run.

## Plant baseline (replaces the survey figures)

The submission quoted a US vendor survey. The app now measures the same quantities for the plant itself:
import 4 weeks of the plant's breakdown register (Analytics → *Import register CSV*, template
`docs/templates/breakdown_register_template.csv`). The panel then shows before (register) vs with LineSaathi for:
- dependence of critical machines on one person
- breakdowns entered in a system
- approvals taking an hour or more
- approval wait
- approvals with no written record
- coordination time
- downtime
- record completeness

Nothing is defaulted. Missing data shows "not measured", and small samples and demo data are flagged.

## OEM manuals (replace the sample notes)

The seeded manual texts are demo samples (`provenance: demo_sample`, labelled in the UI and in the agent's tool results).
Upload the plant's real OEM manuals and SOPs under **Manuals & SOPs** (PDF with a text layer, .txt, .md). Each is split into
sections with page numbers, safety sections and mentioned part numbers are tagged, and it is audited. For any machine an
uploaded manual covers (by code, or make + model), the demo samples stop being retrieved. The agent cites
"title (rev.), section, page". Scanned PDFs are rejected with a request to OCR them first.

## What the backend tests cover

| Area | Tests (file) |
|---|---|
| Registration, login, bad tokens, onboarding, SPA deep links | `test_api_security.py` |
| Role-based access, line scoping, organisation isolation | `test_api_security.py`, `test_workflow_gate.py` |
| Spend-limit bypass attempts, self-approval, client-injected price | `test_api_security.py`, `test_workflow_gate.py` |
| Idempotency, audit immutability and hash chain | `test_workflow_gate.py`, `test_api_security.py` |
| Full demo workflow, rejection/replan, reservation/consumption, restart failure, stock mismatch | `test_workflow_gate.py` |
| Multilingual asset identification, part-number capture, yes/no, language detection | `test_language_agent.py` |
| Voice WebSocket end to end | `test_voice_ws.py` |
| Gemini Live bridge protocol; barge-in, stale audio, grace period, utterance metrics | `test_live_bridge.py`, `test_barge_in.py` |
| 20 canonical + 60 matrix runs with invariants and replay; checker mutation tests | `test_scenarios.py`, `test_invariants.py` |
| Noise mixing, manifest, dry run, full Live-bridge run with barge-in | `test_noise_bench.py` |
| Manual ingestion (txt + PDF), citations, precedence over samples, withdrawal; register import and baseline metrics | `test_documents_baseline.py` |
| Store semantics on each backend | `test_store_contract.py` |
