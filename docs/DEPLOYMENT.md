# Deployment

## Target topology (Google Cloud)

- **Cloud Run** (`asia-south1`, Mumbai): one service serving the API, the WebSockets and the built PWA (`Dockerfile`).
- **Firestore** (Native mode): all operational data. `firestore.rules` denies all client access, and `firestore.indexes.json` defines the composite indexes.
- **Secret Manager**: `JWT_SECRET`, plus the optional `GEMINI_API_KEY` and Chat webhook URL.
- **IAM**: a dedicated service account with `datastore.user`, `secretmanager.secretAccessor`, `aiplatform.user`, `logging.logWriter` and optionally `bigquery.dataEditor`.
- **Gemini**: via Vertex / Gemini Enterprise Agent Platform with the service account (`GEMINI_USE_VERTEX=true`), or via a Gemini API key.
  Verify the model IDs for your project and region. `gemini-3.8-live` was listed as GA on both endpoints when this was built (Nov 2026).
  Model availability differs by Vertex location (checked 3 Dec 2026): the text models answer only in `global`, while `gemini-3.8-live` connects only in regional endpoints (`us-central1`, `asia-south1`). The deploy script therefore sets `GCP_LOCATION=global` for text calls and `GEMINI_LIVE_LOCATION=asia-south1` (Mumbai) for the Live API.
- **Cloud Logging**: every audit event is also written as a structured JSON log line (`logName: linesaathi-audit`).
- **BigQuery** (optional): set `BIGQUERY_AUDIT_TABLE=project.dataset.audit_events` to mirror audit events for KPI queries.
- **Google Chat** (optional): set `GOOGLE_CHAT_WEBHOOK_URL` to post approval cards. The card links to the in-app approval page, because decisions must come from a signed-in user so the limit can be enforced.

## Deploy

Review `deploy/cloudrun.sh` first. It creates billable resources. The scripts run as-is in **Google Cloud Shell**, which already has `gcloud`, `python3` and `openssl`, and is signed in as you:

```bash
git clone https://github.com/Dheeraj-2022/LineSaathi.git && cd LineSaathi
export PROJECT_ID=your-project                 # billing enabled; you need Owner (or Editor + IAM admin)
bash deploy/cloudrun.sh                        # APIs, Firestore, 32 composite indexes, service account, JWT secret, build + deploy
bash deploy/seed_firestore.sh                  # first deploy only: demo plant + users (skipped if already seeded)
```

- `MIN_INSTANCES=0 bash deploy/cloudrun.sh` avoids paying for an idle instance, at the cost of a cold start on the first request.
- The Firestore indexes build in the background for a few minutes. Until they are `READY`, a query that needs one is
  answered by sorting in memory (slower), and the service logs `Firestore index missing for ...`. Check them with
  `gcloud firestore indexes composite list`. After adding an index to `firestore.indexes.json`, run
  `PROJECT_ID=... bash deploy/firestore_indexes.sh`; `tests/test_prod_errors.py` fails if an API read lacks its index.
- The real OEM manuals are in the repository's `OEM Manuals` folder but not in the container image. To load them into
  Firestore, run `bash deploy/seed_firestore.sh "$PWD/OEM Manuals"` from the clone. Without them, the Documents page has
  only the demo SOPs, and manuals can still be uploaded in the app.
- The sign-in page lists the demo accounts and their shared password. For a real plant, deploy with
  `SHOW_DEMO_LOGINS=false bash deploy/cloudrun.sh` (and do not run the demo seed).
- WebSocket URLs carry the sign-in token (`?token=`); the server redacts it from its logs.
- Redeploy after a `git pull` with `bash deploy/cloudrun.sh`. Every step is idempotent.

## Local production-like run (Firestore emulator)

```bash
docker compose up --build        # app on :8080 against the emulator, seeds on first start
```

Or run without Docker. This needs the `cloud-firestore-emulator` gcloud component and a recent JDK:

```powershell
gcloud emulators firestore start --host-port=localhost:8085
$env:FIRESTORE_EMULATOR_HOST="localhost:8085"; $env:STORE_BACKEND="firestore"; $env:FIRESTORE_PROJECT="linesaathi-local"
cd backend; .venv\Scripts\python.exe -m pytest tests/test_store_contract.py   # runs the Firestore leg of the contract tests
.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

## Environment variables

See `backend/.env.example`. The key ones are `ENV`, `JWT_SECRET`, `STORE_BACKEND`, `FIRESTORE_PROJECT`, `GEMINI_API_KEY` /
`GEMINI_USE_VERTEX` + `GCP_PROJECT`, `GEMINI_LIVE_MODEL`, `GEMINI_TEXT_MODEL`, `GOOGLE_CHAT_WEBHOOK_URL`, `BIGQUERY_AUDIT_TABLE` and `CORS_ORIGINS`.

## Scaling notes

- The approval → voice-session event hub is **in-process**, so the deploy pins `--max-instances 1` with session affinity.
  To scale out, publish gate events to **Pub/Sub** (or listen to Firestore `approval_requests` snapshots) inside `EventHub.publish`.
  The interface stays the same.
- Gemini Live sessions are limited to about 15 minutes of audio. Context-window compression is enabled. For longer sessions, add
  `session_resumption` handles in `LiveBridge`. The client already shows a reconnect prompt on `go_away`.
- Cloud Run request timeout is set to 3600 s for long-lived WebSockets.

## Rate limits (Gemini spend guard)

Gemini is only reached through `/ws/voice`, and only in the Gemini modes (the offline agent is never limited). Per user, per Cloud Run instance:

| Setting | Default | What happens at the limit |
|---|---|---|
| `VOICE_SESSIONS_PER_HOUR` | 30 | new session refused (`error` with `code: rate_limited`, socket closed with 4429) |
| `VOICE_CONCURRENT_SESSIONS` | 2 | new session refused until one is closed |
| `VOICE_TURNS_PER_MINUTE` | 20 | the message or push-to-talk utterance is refused; its audio never reaches Gemini |
| `VOICE_LIVE_MAX_MINUTES` | 30 | the Live session is ended (`code: session_time_limit`) |
| `GEMINI_TEXT_RPM` | 60 (deploy script) | text calls are paced process-wide (they wait instead of failing) |

`0` turns a limit off. The counters live in memory, so with several instances the limits apply per instance.
