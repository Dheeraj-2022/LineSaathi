# Development status

_Last updated: 3 Dec 2026, 13:00 IST (fixes for the Vertex findings, and their reruns)_

## Review feedback, 2nd round (2-3 Dec 2026)

> "Replace US survey baselines and sample notes with real Indian plant metrics and OEM manuals, prove noisy shop-floor
> barge-in, and validate zero-error execution across your 20 scripted breakdowns."

Inputs received: 12 OEM manual PDFs (10 unique), a 20-clip voice pack in 5 languages with ground truth (`wav_16k/`,
`manifest.csv`), and a Gemini API key (free tier). On 3 Dec Vertex AI billing was enabled and every Gemini suite was
run again on it ([docs/VERTEX_RESULTS_2026-12-03.md](docs/VERTEX_RESULTS_2026-12-03.md)).

| Feedback | What changed | Evidence | Still needs |
|---|---|---|---|
| Real Indian plant metrics | Nothing new to compute from: no breakdown register was supplied. The import + before/after panel from 30 Nov is ready; no number is made up | — | 4 weeks of the pilot plant's breakdown register (`docs/templates/breakdown_register_template.csv`) |
| OEM manuals instead of sample notes | 8 real Indian OEM manuals loaded and mapped to 8 new or updated assets (`app/seed/oem_pack.json`, loaded at startup). Faster, fuller extraction (pdftotext), page-precise citations, case-sensitive headings, remedy-first ranking for fault reports, spoken fault codes ("O-C-1" → OC1) | Retrieval on real fault questions in 5 languages: top-1 16/20, top-3 20/20 ([MANUAL_RETRIEVAL_RESULTS.md](docs/MANUAL_RETRIEVAL_RESULTS.md)) | OCR for 2 image-only PDFs; manuals for the presses, conveyor, compressor, robot and the voice-pack machines |
| Noisy shop-floor barge-in | First runs against the **real Gemini Live API**: the voice pack × real factory noise × 4 SNRs × barge-in (`app.eval.voice_pack --live`). Fixes from what it found: ASR vocabulary, native-script safety terms, machine identification from the technician's own words | Full rerun on Vertex AI (3 Dec, 80 runs): 79/80 barge-ins cut off, median 64-77 ms, worst 1.15 s; fault terms heard 34/36; 39/80 pass every check; 0 invariant violations; judged safety first 62/80, unsafe advice 1/80. **6 work orders on the wrong machine**: the transcript replaced the spoken make with a real asset code (CNC-07, VFD-25). The 2-3 Dec fixes (machine from the technician's own words) do not catch it, so the earlier "0 wrong writes on the final code" (8 re-runs) did not hold ([TESTING.md](docs/TESTING.md#voice-pack-through-gemini-live-real-api)). **Fixed 3 Dec afternoon**: codes out of the Live vocabulary, and a machine named only by a code or in a transcript rewritten into another language is read back and needs a yes; barge-in interruption forwarded before any store write. Rerun of the affected clips × 4 SNRs: **0 wrong-machine work orders in 20 runs**, our cut-off 0-1 ms, Gemini ack worst 328 ms ([VERTEX_RESULTS_2026-12-03.md](docs/VERTEX_RESULTS_2026-12-03.md#fixes-and-reruns-3-dec-afternoon)) | The full 80-run Live bench on the fixed code; technicians' own voices (floor protocol); Kannada transcribed in Devanagari is missed by the safety screen (S10) |
| Zero-error on the 20 scripted breakdowns | Run on **real Gemini** for the first time; state-driven simulated technician for LLM agents; a work order on the wrong machine now counts as a wrong write; generic words ("CNC", "lathe") no longer pick a machine; `report_breakdown` only opens a work order on a machine identified from the technician's words | Gemini text on Vertex AI (3 Dec): canonical **19/20**, 20 × 5 matrix **86/100** (target 90), voice-pack reports 10/20; **0 wrong or illegitimate writes, 0 invariant violations in 140 runs**. Offline: 139/140, 0 wrong writes | Matrix to 90%: the agent asks one confirmation more than the scripts expect (M16 × 4, canonical 19), some diagnoses are saved without the part number; ~~the restart read-back must wait for the technician's restart report (M12-en)~~ fixed 3 Dec: rerun 10/10; reply language sometimes not the technician's |
| (new) Safety | Backend safety screen in 5 languages: hold on the WO, audited, spoken first, repeated in the restart read-back | Agrees with the pack's lockout labels on 19/20 (S19 disputed, reported) | Review of the hazard lexicon by the plant's safety officer |

Real-API problems found and fixed: `gemini-2.5-flash` is retired for new keys (404); the free tier allows 15 requests per
minute and 500 per day; the agent now retries with the server's delay, falls back to other models on a retired model or
an exhausted daily quota, and paces itself (`GEMINI_TEXT_RPM`). `models.list()` hides the Live model and lists the
retired one, so the settings check now uses real calls.

On Vertex AI (3 Dec): the text models answer only in location `global`, `gemini-3.8-live` only regionally, so Live has
its own `GEMINI_LIVE_LOCATION` (asia-south1). A network outage during the first pass showed that a dropped connection
ended the whole conversation; `generate()` now retries it like a 503. An empty model turn kept in the history made
Vertex reject the next request (400); it is no longer stored. Per-user rate limits on the voice agent (sessions per hour,
open sessions, turns per minute, Live session length) and `GEMINI_TEXT_RPM` guard the Gemini spend.

## 2 Dec 2026

- **Telugu** added as the fifth language (`te`, speech `te-IN`): understanding (script, romanised, digits, yes/no), offline agent replies, digit read-back, shift handover, UI language list, Telugu machine aliases.
- **Zero-error matrix extended to all five languages**: 20 breakdowns × 5 speakers (100 runs) + 20 canonical = **120/120 pass, 0 illegitimate writes**. Two demo technicians added for it: Venkatesh Naidu (Telugu) and Joseph D'Souza (English).
- **Frontend tests fixed**: `npm test` crashed every test file when the terminal's working directory had a lowercase drive letter (`c:\…`, common in VS Code and Git Bash). `npm test` now starts Vitest through `frontend/scripts/vitest.mjs`, which normalises it.

## Review feedback addressed (30 Nov 2026)

| Feedback | What changed | Still needs |
|---|---|---|
| Replace US survey baselines with real Indian plant metrics | Breakdown-register import + before / with-LineSaathi panel computed from the plant's own records (`services/baseline.py`, Analytics) | 4 weeks of a pilot plant's real register |
| Replace sample notes with OEM manuals | PDF/text manual + SOP ingestion with page citations, safety tags, audit; uploaded docs supersede demo samples; samples labelled everywhere (`services/documents.py`, Manuals & SOPs page) | The plant's actual OEM manuals uploaded |
| Prove noisy shop-floor barge-in | Fixed stale agent audio playing over the technician after a press; barge-in acknowledgement timing; tablet SNR/clipping per utterance + 80 Hz high-pass; Voice-quality panel; `app.eval.noise_bench` (recorded speech × floor noise × SNR × barge-in through Gemini Live) | Recordings from 3 technicians, a floor noise recording, a Gemini key |
| Validate zero-error execution across the 20 scripted breakdowns | 20 × 5-speaker matrix, one speaker per language (100 runs; was 20 × 3 on 30 Nov) + 20 canonical; 10 independent ledger invariants + replay attack per run; mutation tests prove the checker fails on tampering; `--agent gemini` mode | Running `--agent gemini` and the noise bench with a key |


## Checklist

### HEAR: voice
- [x] PWA (manifest, service worker for the app shell, installable), responsive and mobile layout
- [x] Push-to-talk (button and space bar), live waveform, listening / thinking / speaking states
- [x] Gemini Live bridge: 16 kHz PCM up, 24 kHz PCM down, manual activity detection, barge-in (client stops playback and the server forwards `interrupted`)
- [x] Live transcript (input and output transcription), persisted per session
- [x] Custom vocabulary (machine names, part numbers, lines → `custom_vocabulary`; asset codes left out since 3 Dec: the recogniser borrowed them)
- [x] Digit-by-digit read-back in hi / en / kn / ta
- [x] Fallback: browser speech recognition and synthesis + Gemini text agent, or the offline agent, clearly labelled
- [x] Barge-in hardening: stale audio dropped after a press, acknowledgement timed, per-utterance SNR/clipping, voice-quality analytics
- [x] Noise bench harness for recorded speech + floor noise through Gemini Live
- [x] Live API run against the real `gemini-3.8-live` (voice-pack bench, 3 Dec)
- [x] Backend safety screen (5 languages, native script), safety hold on the WO, restart read-back confirmation
- [x] Real factory noise (library recordings) × synthesised multilingual speech through Gemini Live
- [ ] Noise bench on technicians' own recordings, every spoken line
- [ ] Session resumption for sessions longer than 15 minutes (compression is enabled; resumption is not)

### KNOW: intelligence and retrieval
- [x] Asset identification by spoken alias across scripts, line hints and spelled codes; ambiguity triggers clarification
- [x] Asset master data, maintenance history, similar breakdowns
- [x] Manual and SOP retrieval (BM25 + Hinglish synonyms), safety flags
- [x] OEM manual / SOP upload (PDF, text): sections, page citations, safety tags; supersedes demo samples per machine
- [x] Real OEM manuals loaded: 8 Indian OEM manuals, 8 of 23 assets (`app/seed/oem_pack.json`)
- [ ] OCR for image-only manuals; manuals for the remaining assets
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

1. **Gemini Live has run against the real API on synthesised speech only** (the voice pack). Brand and model names spoken inside Kannada, Tamil and Telugu sentences are sometimes mis-heard ("ACS580" as "ACS880", "Haas" lost); the agent then asks which machine. Human technicians' voices may do better or worse: run the floor protocol. The recogniser can also replace a spoken make with a real asset code from its custom vocabulary ("Haas CNC mill" → "CNC-07"), and the agent then opened the work order on that machine: 6 of 80 Live runs on 3 Dec. Fixed the same day (codes out of the vocabulary; read-back and a spoken yes for a code-only match or a transcript rewritten into another language), 0 in the 20-run rerun. The price is more "which machine?" questions when noise loses the brand name. The full 80-run bench has not been repeated on the fixed code.
2. **The offline agent is a fixed-vocabulary policy, not an LLM.** It handles the scripted flows and common phrasing in five languages. Free-form conversation needs Gemini.
   Its reply templates are localised, but the read-back sentence built by the write gate ("Purchase request: … amount ₹18,000") is English in every language; only the part-number digits are spoken in the technician's language. The Telugu wording has not yet been reviewed by a native speaker.
3. **The event hub is in-process.** Run one Cloud Run instance, or add Pub/Sub, before scaling out.
4. **LocalStore is for development** (one process, JSON file). Use Firestore for anything shared.
5. Browser speech recognition quality for `kn-IN` / `ta-IN` depends on the browser. Chrome and Edge are recommended.
6. Authentication is the app's own email/password + JWT. Firebase Auth or Google Workspace SSO would be the production step.

## Next steps

1. Rerun the full suites on the fixed code (3 Dec afternoon fixes: wrong-machine read-back, restart report, barge-in path): `bash backend/data/eval_runs/rerun_all_vertex.sh`. Then: reply in the technician's language; the Vertex 429 that outlasted a minute of backoff; safety terms in Kannada written in Devanagari.
2. Import the pilot plant's last 4 weeks of breakdown register: the one input still missing for real Indian plant metrics. OCR the two image-only PDFs if they matter.
3. Run the floor-test protocol in `docs/TESTING.md` with 5 speakers (one per language) → tune aliases and the prompt.
4. Start the Firestore emulator (`docker compose up firestore`) → run `tests/test_store_contract.py` on both backends.
5. Pub/Sub-backed event hub → allow more than one Cloud Run instance.
6. First real adapter (the plant's ERP or CMMS) behind `ErpAdapter` / `CmmsAdapter`.
7. Planner agent for plant heads (ADK on Agent Engine) answering "Line 3 repeat failures?" from `maintenance_records`.
