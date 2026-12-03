#!/usr/bin/env bash
# Deploy LineSaathi to Google Cloud Run (Mumbai) with Firestore, Secret Manager and a least-privilege service account.
# Review before running: this creates billable resources in PROJECT_ID.
#   PROJECT_ID=my-project ./deploy/cloudrun.sh
set -euo pipefail

: "${PROJECT_ID:?set PROJECT_ID}"
REGION="${REGION:-asia-south1}"
SERVICE="${SERVICE:-linesaathi}"
SA="linesaathi-run@${PROJECT_ID}.iam.gserviceaccount.com"

gcloud config set project "$PROJECT_ID"
gcloud services enable run.googleapis.com firestore.googleapis.com secretmanager.googleapis.com \
  cloudbuild.googleapis.com artifactregistry.googleapis.com aiplatform.googleapis.com logging.googleapis.com bigquery.googleapis.com

# Firestore (Native mode) + rules + indexes
gcloud firestore databases describe --database="(default)" >/dev/null 2>&1 || \
  gcloud firestore databases create --location="$REGION" --type=firestore-native
# rules/indexes: `firebase deploy --only firestore:rules,firestore:indexes --project "$PROJECT_ID"`

# Service account with only what the backend needs
gcloud iam service-accounts describe "$SA" >/dev/null 2>&1 || \
  gcloud iam service-accounts create linesaathi-run --display-name "LineSaathi Cloud Run"
for role in roles/datastore.user roles/secretmanager.secretAccessor roles/aiplatform.user roles/logging.logWriter roles/bigquery.dataEditor; do
  gcloud projects add-iam-policy-binding "$PROJECT_ID" --member "serviceAccount:$SA" --role "$role" --condition=None >/dev/null
done

# Secrets (created once; rotate with `gcloud secrets versions add`)
gcloud secrets describe linesaathi-jwt >/dev/null 2>&1 || \
  (openssl rand -base64 48 | gcloud secrets create linesaathi-jwt --data-file=-)
# Optional: Gemini API key (omit when using Vertex via the service account)
# printf '%s' "$GEMINI_API_KEY" | gcloud secrets create linesaathi-gemini --data-file=-

gcloud run deploy "$SERVICE" --source . --region "$REGION" --service-account "$SA" \
  --allow-unauthenticated --timeout 3600 --session-affinity --min-instances 1 --max-instances 1 \
  --set-env-vars "ENV=production,STORE_BACKEND=firestore,FIRESTORE_PROJECT=${PROJECT_ID},GEMINI_USE_VERTEX=true,GCP_PROJECT=${PROJECT_ID},GCP_LOCATION=global,GEMINI_LIVE_LOCATION=asia-south1,GEMINI_LIVE_MODEL=gemini-3.8-live,GEMINI_TEXT_RPM=60,SEED_ON_STARTUP=false" \
  --set-secrets "JWT_SECRET=linesaathi-jwt:latest"
# --max-instances 1: the approval->voice event hub is in-process for the MVP (see docs/DEPLOYMENT.md to scale out with Pub/Sub).

URL=$(gcloud run services describe "$SERVICE" --region "$REGION" --format 'value(status.url)')
echo "Deployed: $URL"
echo "Seed demo data once:  gcloud run jobs / or locally with STORE_BACKEND=firestore FIRESTORE_PROJECT=$PROJECT_ID python -m app.seed.seed_data"
