# Deployment

## Target topology (Google Cloud)

- **Cloud Run** (`asia-south1`, Mumbai): one service serving the API, the WebSockets and the built PWA (`Dockerfile`).
- **Firestore** (Native mode): all operational data. `firestore.rules` denies all client access, and `firestore.indexes.json` defines the composite indexes.
- **Secret Manager**: `JWT_SECRET`, plus the optional `GEMINI_API_KEY` and Chat webhook URL.
- **IAM**: a dedicated service account with `datastore.user`, `secretmanager.secretAccessor`, `aiplatform.user`, `logging.logWriter` and optionally `bigquery.dataEditor`.
- **Gemini**: via Vertex / Gemini Enterprise Agent Platform with the service account (`GEMINI_USE_VERTEX=true`), or via a Gemini API key.
  Verify the model IDs for your project and region. `gemini-3.8-live` was listed as GA on both endpoints when this was built (Nov 2026).
  Live API availability by region varies; the deploy script uses `GCP_LOCATION=us-central1` for model calls.
- **Cloud Logging**: every audit event is also written as a structured JSON log line (`logName: linesaathi-audit`).
- **BigQuery** (optional): set `BIGQUERY_AUDIT_TABLE=project.dataset.audit_events` to mirror audit events for KPI queries.
- **Google Chat** (optional): set `GOOGLE_CHAT_WEBHOOK_URL` to post approval cards. The card links to the in-app approval page, because decisions must come from a signed-in user so the limit can be enforced.

## Deploy

Review `deploy/cloudrun.sh` first. It creates billable resources. Then run:

```bash
PROJECT_ID=your-project ./deploy/cloudrun.sh
firebase deploy --only firestore:rules,firestore:indexes --project your-project
# seed demo data once (from a machine with ADC credentials for the project):
cd backend && STORE_BACKEND=firestore FIRESTORE_PROJECT=your-project python -m app.seed.seed_data
```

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
