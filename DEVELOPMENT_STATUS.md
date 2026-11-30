# Development status

_Last updated: 30 Nov 2026_

## Review feedback addressed (30 Nov 2026)

| Feedback | What changed | Still needs |
|---|---|---|
| Replace US survey baselines with real Indian plant metrics | Breakdown-register import + before / with-LineSaathi panel computed from the plant's own records (`services/baseline.py`, Analytics) | 4 weeks of a pilot plant's real register |
| Replace sample notes with OEM manuals | PDF/text manual + SOP ingestion with page citations, safety tags, audit; uploaded docs supersede demo samples; samples labelled everywhere (`services/documents.py`, Manuals & SOPs page) | The plant's actual OEM manuals uploaded |
| Prove noisy shop-floor barge-in | Fixed stale agent audio playing over the technician after a press; barge-in acknowledgement timing; tablet SNR/clipping per utterance + 80 Hz high-pass; Voice-quality panel; `app.eval.noise_bench` (recorded speech × floor noise × SNR × barge-in through Gemini Live) | Recordings from 3 technicians, a floor noise recording, a Gemini key |
| Validate zero-error execution across the 20 scripted breakdowns | 20 × 3-speaker matrix (60 runs) + 20 canonical; 10 independent ledger invariants + replay attack per run; mutation tests prove the checker fails on tampering; `--agent gemini` mode | Running `--agent gemini` and the noise bench with a key |


## Checklist

### HEAR: voice
- [x] PWA (manifest, service worker for the app shell, installable), responsive and mobile layout
- [x] Push-to-talk (button and space bar), live waveform, listening / thinking / speaking states
- [x] Gemini Live bridge: 16 kHz PCM up, 24 kHz PCM down, manual activity detection, barge-in (client stops playback and the server forwards `interrupted`)
- [x] Live transcript (input and output transcription), persisted per session
- [x] Custom vocabulary (asset aliases, codes, part numbers → `custom_vocabulary`)
- [x] Digit-by-digit read-back in hi / en / kn / ta
- [x] Fallback: browser speech recognition and synthesis + Gemini text agent, or the offline agent, clearly labelled
- [x] Barge-in hardening: stale audio dropped after a press, acknowledgement timed, per-utterance SNR/clipping, voice-quality analytics
- [x] Noise bench harness for recorded speech + floor noise through Gemini Live
- [ ] Live API run against the real `gemini-3.8-live` (needs a key)
- [ ] Noise bench on real floor recordings (needs recordings + key)
- [ ] Session resumption for sessions longer than 15 minutes (compression is enabled; resumption is not)

### KNOW: intelligence and retrieval
- [x] Asset identification by spoken alias across scripts, line hints and spelled codes; ambiguity triggers clarification
- [x] Asset master data, maintenance history, similar breakdowns
- [x] Manual and SOP retrieval (BM25 + Hinglish synonyms), safety flags
- [x] OEM manual / SOP upload (PDF, text): sections, page citations, safety tags; supersedes demo samples per machine
- [ ] Real OEM manuals uploaded (seed has demo samples only)
- [x] Grounded diagnosis ranking (history + troubleshooting phrases); explicit "not covered" responses
- [x] Stock with last-counted dates, suppliers, prices, lead times

### ACT: workflow
- [x] Work order lifecycle with a 17-state machine, cause codes, downtime clock
- [x] Reservation, purchase request (number series PR-311…), stock-mismatch flag and recount
- [x] Restart verification and validated closure; the closed WO feeds history
- [x] Multilingual shift handover (en, hi, ta, kn) built from committed records

### GOVERN
- [x] Four roles, permission matrix, line scoping, organisation isolation
- [x] Configurable limits (org role defaults + per-user override), approval chain routing, no self-approval
- [x] Approval card with full context, approve / reject (reason required), decision history
- [x] Append-only, hash-chained audit with integrity verification; tool-call log; transcripts
- [x] Idempotency keys, transactions, post-write verification

### Platform
- [x] FastAPI backend, REST + WebSockets, Pydantic validation, typed
- [x] React + TypeScript (strict) + Vite + Tailwind frontend: 18 screens
- [x] Firestore store + rules + indexes; LocalStore dev fallback
- [x] Dev adapters (CMMS / ERP), Tally CSV import, CSV import for assets, parts and users
- [x] Google Chat webhook cards (optional), BigQuery audit mirror (optional), Cloud Logging structured logs
- [x] Dockerfile, docker-compose (Firestore emulator), Cloud Run deploy script
- [ ] Firestore contract tests executed against the emulator
- [ ] Real CMMS / ERP connector (interfaces ready)

## Known limitations

1. **Gemini Live has not been exercised against the real API** in this build environment. Expect to tune the system prompt and voice once it runs live.
2. **The offline agent is a fixed-vocabulary policy, not an LLM.** It handles the scripted flows and common phrasing in four languages. Free-form conversation needs Gemini.
3. **The event hub is in-process.** Run one Cloud Run instance, or add Pub/Sub, before scaling out.
4. **LocalStore is for development** (one process, JSON file). Use Firestore for anything shared.
5. Browser speech recognition quality for `kn-IN` / `ta-IN` depends on the browser. Chrome and Edge are recommended.
6. Authentication is the app's own email/password + JWT. Firebase Auth or Google Workspace SSO would be the production step.

## Next steps

1. Add a Gemini key → `python -m app.eval.scenarios --agent gemini`, then record the floor and run `app.eval.noise_bench` (docs/TESTING.md).
2. Upload the pilot plant's OEM manuals; import its last 4 weeks of breakdown register.
3. Run the floor-test protocol in `docs/TESTING.md` with 3 speakers → tune aliases and the prompt.
4. Start the Firestore emulator (`docker compose up firestore`) → run `tests/test_store_contract.py` on both backends.
5. Pub/Sub-backed event hub → allow more than one Cloud Run instance.
6. First real adapter (the plant's ERP or CMMS) behind `ErpAdapter` / `CmmsAdapter`.
7. Planner agent for plant heads (ADK on Agent Engine) answering "Line 3 repeat failures?" from `maintenance_records`.
