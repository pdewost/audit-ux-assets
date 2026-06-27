#!/usr/bin/env python3
"""Pixel diff current screenshots vs baseline.

Reads capture-manifest.json from --current directory.
Compares each surface PNG against the matching file in --baseline.
Outputs a JSON summary to stdout — pipe to diff.json.

Usage:
    python3 scripts/diff.py --current screenshots/ --baseline baselines/ > diff.json
"""
import argparse
import json
import math
import sys
from pathlib import Path


def rms_diff(img1, img2):
    """RMS pixel difference (0 = identical). Resizes img2 to img1 dimensions if needed."""
    from PIL import Image, ImageChops

    if img1.size != img2.size:
        img2 = img2.resize(img1.size, Image.LANCZOS)
    diff = ImageChops.difference(img1.convert("RGB"), img2.convert("RGB"))
    pixels = list(diff.getdata())
    if not pixels:
        return 0.0
    rms = math.sqrt(sum(sum(c ** 2 for c in p) / 3 for p in pixels) / len(pixels))
    return rms


def main(args):
    from PIL import Image

    current = Path(args.current)
    baseline = Path(args.baseline)
    threshold = args.threshold

    manifest = current / "capture-manifest.json"
    if not manifest.exists():
        print(f"No capture-manifest.json in {current}", file=sys.stderr)
        sys.exit(1)

    surfaces = json.loads(manifest.read_text())
    changed = []
    unchanged = []

    for s in surfaces:
        cur_img = current / f"{s['id']}.png"
        bas_img = baseline / f"{s['id']}.png"

        if not cur_img.exists():
            print(f"  WARN: screenshot missing for {s['id']}", file=sys.stderr)
            continue

        if not bas_img.exists():
            changed.append({"id": s["id"], "label": s.get("label", s["id"]), "reason": "new"})
            continue

        rms = rms_diff(Image.open(cur_img), Image.open(bas_img))
        if rms > threshold:
            changed.append({
                "id": s["id"],
                "label": s.get("label", s["id"]),
                "reason": "modified",
                "rms": round(rms, 2),
            })
        else:
            unchanged.append(s["id"])

    result = {
        "changed": changed,
        "unchanged": unchanged,
        "total": len(surfaces),
        "changed_count": len(changed),
        "threshold": threshold,
    }
    print(json.dumps(result, indent=2))
    print(
        f"Diff: {len(changed)}/{len(surfaces)} surfaces changed (threshold={threshold})",
        file=sys.stderr,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Pixel diff screenshots vs baseline")
    parser.add_argument("--current", default="screenshots")
    parser.add_argument("--baseline", default="baselines")
    parser.add_argument(
        "--threshold",
        type=float,
        default=2.0,
        help="RMS pixel diff threshold to count as changed (default 2.0)",
    )
    main(parser.parse_args())
