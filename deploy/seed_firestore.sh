#!/usr/bin/env bash
# Seed the demo plant into Firestore once, from Cloud Shell (or any machine with ADC for the project).
# Seeding is skipped if the store already has an organisation. Optionally also loads the real OEM manuals
# (gitignored, so upload the "OEM Manuals" folder to Cloud Shell first and pass its path).
# Usage:  PROJECT_ID=my-project bash deploy/seed_firestore.sh ["$HOME/OEM Manuals"]
set -euo pipefail

: "${PROJECT_ID:?set PROJECT_ID}"
MANUALS_DIR="${1:-}"
cd "$(dirname "$0")/../backend"

VENV="${VENV:-$HOME/.linesaathi-venv}"
[ -x "$VENV/bin/python" ] || python3 -m venv "$VENV"
"$VENV/bin/pip" install -q -r requirements.txt

export STORE_BACKEND=firestore FIRESTORE_PROJECT="$PROJECT_ID" GOOGLE_CLOUD_PROJECT="$PROJECT_ID" ENV=development
"$VENV/bin/python" -c '
from app.db.store import get_store
from app.seed.seed_data import seed, upgrade_demo
s = get_store()
print("seed:", seed(s))
print("upgrade:", upgrade_demo(s))
'

if [ -n "$MANUALS_DIR" ]; then
  "$VENV/bin/python" -c '
import sys
from app.db.store import get_store
from app.seed.oem_pack import load_oem_pack
r = load_oem_pack(get_store(), sys.argv[1])
print({k: (len(v) if isinstance(v, list) else v) for k, v in r.items()})
' "$MANUALS_DIR"
fi
