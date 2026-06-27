#!/usr/bin/env bash
# regen.sh — full audit-ux-assets pipeline in one shot
#
# Steps: capture → diff → ocr → inventory → bundle → (optional) audit
#
# Environment variables:
#   SURFACES        path to surfaces.yaml (default: config/surfaces.yaml)
#   BASE_URL        override base_url in surfaces.yaml
#   AUDIT_LLM_BACKEND  fugu | codex | claude (default: claude)
#   SCREENSHOTS     screenshots output dir (default: screenshots)
#   BASELINE        baseline dir for diffing (default: baselines)
#   OCR_DIR         OCR output dir (default: ocr)
#   INVENTORY_DIR   inventory output dir (default: inventory)
#   REPORTS_DIR     reports output dir (default: reports)
#   SKIP_AUDIT      set to 1 to skip the persona audit step

set -euo pipefail

SURFACES="${SURFACES:-config/surfaces.yaml}"
BASE_URL="${BASE_URL:-}"
BACKEND="${AUDIT_LLM_BACKEND:-claude}"
SCREENSHOTS="${SCREENSHOTS:-screenshots}"
BASELINE="${BASELINE:-baselines}"
OCR_DIR="${OCR_DIR:-ocr}"
INVENTORY_DIR="${INVENTORY_DIR:-inventory}"
REPORTS_DIR="${REPORTS_DIR:-reports}"
SKIP_AUDIT="${SKIP_AUDIT:-0}"

echo "=== audit-ux-assets regen ==="
echo "    surfaces: $SURFACES"
echo "    backend:  $BACKEND"
echo "    baseline: $BASELINE"
echo ""

# 1. Capture
echo "[1/5] Capturing surfaces via Playwright..."
python3 scripts/capture.py \
  --surfaces-file "$SURFACES" \
  --outdir "$SCREENSHOTS" \
  ${BASE_URL:+--base-url "$BASE_URL"}

echo ""

# 2. Diff vs baseline (baselines/ must exist; first run produces no baseline)
echo "[2/5] Diffing vs baseline ($BASELINE/)..."
if [ -d "$BASELINE" ]; then
  python3 scripts/diff.py \
    --current "$SCREENSHOTS" \
    --baseline "$BASELINE" \
    > diff.json
  python3 - <<'PYEOF'
import json, sys
d = json.load(open("diff.json"))
print(f"  {d['changed_count']}/{d['total']} surfaces changed")
for c in d.get("changed", []):
    tag = c.get("reason","?")
    rms = f" (RMS={c['rms']})" if "rms" in c else ""
    print(f"    [{tag}] {c['id']}{rms}")
PYEOF
else
  echo "  No baseline dir found — skipping diff (first run). Promote screenshots to baselines/ when ready."
  echo '{"changed":[],"unchanged":[],"total":0,"changed_count":0,"threshold":2.0}' > diff.json
fi

echo ""

# 3. OCR
echo "[3/5] Running OCR..."
python3 scripts/ocr.py \
  --indir "$SCREENSHOTS" \
  --outdir "$OCR_DIR"

echo ""

# 4. Inventory
echo "[4/5] Building inventory..."
python3 scripts/inventory.py \
  --screenshots "$SCREENSHOTS" \
  --ocr-dir "$OCR_DIR" \
  --surfaces-file "$SURFACES" \
  --outdir "$INVENTORY_DIR"

echo ""

# 5. Bundle
echo "[5/5] Generating reports..."
python3 scripts/bundle.py \
  --inventory-dir "$INVENTORY_DIR" \
  --outdir "$REPORTS_DIR"

echo ""

# Optional: persona audit
if [ "$SKIP_AUDIT" = "1" ]; then
  echo "[audit skipped — SKIP_AUDIT=1]"
else
  echo "[+] Running persona audit (backend=$BACKEND)..."
  python3 scripts/audit.py \
    --backend "$BACKEND" \
    --diff diff.json \
    --screenshots "$SCREENSHOTS" \
    --inventory-dir "$INVENTORY_DIR" \
    --outdir "$REPORTS_DIR"
fi

echo ""
echo "=== Done. Reports: $REPORTS_DIR/ ==="
echo "    To promote baseline: cp -r $SCREENSHOTS/ $BASELINE/ && git add $BASELINE/"
