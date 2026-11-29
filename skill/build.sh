#!/usr/bin/env bash
# Bundle the reconciliation engine into the skill and zip it for upload
# (Agensi, or any agent that installs SKILL.md folders).
set -euo pipefail
cd "$(dirname "$0")/.."

SKILL=skill/pos-reconciliation
rm -rf "$SKILL/scripts/reconciliation" "$SKILL/examples" skill/dist
mkdir -p "$SKILL/scripts/reconciliation" "$SKILL/examples" skill/dist

cp reconciliation/*.py "$SKILL/scripts/reconciliation/"
cp sample-data/*.csv "$SKILL/examples/"
find "$SKILL" -name __pycache__ -type d -prune -exec rm -rf {} +

# Smoke test: the bundled copy must run with no repo on the path.
tmp=$(mktemp -d)
cp -R "$SKILL" "$tmp/"
set +e
(cd "$tmp/pos-reconciliation" && python3 -I scripts/reconcile.py --auto examples/*.csv >/dev/null)
code=$?
set -e
rm -rf "$tmp"
[ "$code" -eq 1 ] || { echo "smoke test failed (exit $code)"; exit 1; }

(cd skill && zip -qr dist/pos-reconciliation.zip pos-reconciliation -x '*/__pycache__/*')
echo "built skill/dist/pos-reconciliation.zip"
