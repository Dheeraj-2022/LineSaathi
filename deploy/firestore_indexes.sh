#!/usr/bin/env bash
# Create the composite indexes in firestore.indexes.json with gcloud alone (no Firebase CLI, login or Firebase project).
# Idempotent: indexes that already exist are counted and skipped. Indexes build in the background (a few minutes);
# queries that need one fail with FAILED_PRECONDITION until it is READY. Check with:
#   gcloud firestore indexes composite list --project "$PROJECT_ID"
# Usage:  PROJECT_ID=my-project bash deploy/firestore_indexes.sh
set -uo pipefail

: "${PROJECT_ID:?set PROJECT_ID}"
DATABASE="${DATABASE:-(default)}"
cd "$(dirname "$0")/.."

created=0; existed=0; failed=0
# one line per index: collection|scope|field:order,field:order
while IFS='|' read -r coll scope fields; do
  args=(--project "$PROJECT_ID" --database "$DATABASE" --collection-group "$coll" --query-scope "$scope" --async)
  IFS=',' read -ra fs <<< "$fields"
  for f in "${fs[@]}"; do args+=(--field-config "field-path=${f%%:*},order=${f##*:}"); done
  if out=$(gcloud firestore indexes composite create "${args[@]}" 2>&1); then
    created=$((created + 1))
  elif grep -qi "already exists" <<< "$out"; then
    existed=$((existed + 1))
  else
    failed=$((failed + 1)); echo "FAILED $coll ($fields): $out" >&2
  fi
done < <(python3 -c '
import json, sys
for ix in json.load(open(sys.argv[1]))["indexes"]:
    if len(ix["fields"]) < 2:  # single-field indexes are automatic in Firestore
        continue
    fields = ",".join(f["fieldPath"] + ":" + f["order"].lower() for f in ix["fields"])
    print(ix["collectionGroup"] + "|" + ix.get("queryScope", "COLLECTION").lower() + "|" + fields)
' firestore.indexes.json)

echo "Firestore indexes: $created requested, $existed already existed, $failed failed"
[ "$failed" -eq 0 ]
