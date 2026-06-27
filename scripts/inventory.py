#!/usr/bin/env python3
"""Build the asset inventory from captured surfaces and OCR data.

Outputs:
  inventory/views.json    — one entry per surface with metadata + text count
  inventory/lexicon.json  — top-50 repeated terms (appearing on ≥3 surfaces)

Usage:
    python3 scripts/inventory.py [--screenshots screenshots] [--ocr-dir ocr]
        [--surfaces-file config/surfaces.yaml] [--outdir inventory]
"""
import argparse
import json
import sys
from pathlib import Path

import yaml


def main(args):
    screenshots = Path(args.screenshots)
    ocr_dir = Path(args.ocr_dir)
    surfaces_file = Path(args.surfaces_file)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    with open(surfaces_file) as f:
        cfg = yaml.safe_load(f)
    surfaces = cfg.get("surfaces", [])

    manifest = screenshots / "capture-manifest.json"
    captured = json.loads(manifest.read_text()) if manifest.exists() else []
    captured_meta = {c["id"]: c for c in captured}

    views = []
    token_surface_count = {}  # term → number of surfaces it appears on

    for s in surfaces:
        sid = s["id"]
        ocr_file = ocr_dir / f"{sid}.ocr.json"
        ocr_data = json.loads(ocr_file.read_text()) if ocr_file.exists() else []

        tokens = {t["text"].strip() for t in ocr_data if t["text"].strip()}
        for tok in tokens:
            token_surface_count[tok] = token_surface_count.get(tok, 0) + 1

        views.append({
            "id": sid,
            "label": s.get("label", sid),
            "path": s.get("path", ""),
            "change_triggers": s.get("change_triggers", []),
            "screenshot": str(screenshots / f"{sid}.png"),
            "url": captured_meta.get(sid, {}).get("url", ""),
            "text_count": len(tokens),
        })

    # Lexicon: terms that appear on ≥3 distinct surfaces (likely repeated UI copy)
    lexicon = sorted(
        [{"term": t, "surface_count": c} for t, c in token_surface_count.items() if c >= 3],
        key=lambda x: -x["surface_count"],
    )[:50]

    (outdir / "views.json").write_text(json.dumps(views, indent=2, ensure_ascii=False))
    (outdir / "lexicon.json").write_text(json.dumps(lexicon, indent=2, ensure_ascii=False))
    print(
        f"Inventory: {len(views)} views, {len(lexicon)} lexicon terms → {outdir}/",
        file=sys.stderr,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build asset inventory from screenshots + OCR")
    parser.add_argument("--screenshots", default="screenshots")
    parser.add_argument("--ocr-dir", default="ocr")
    parser.add_argument("--surfaces-file", default="config/surfaces.yaml")
    parser.add_argument("--outdir", default="inventory")
    main(parser.parse_args())
