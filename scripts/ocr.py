#!/usr/bin/env python3
"""OCR overlay for screenshots.

macOS: VisionKit (Vision framework via PyObjC) — preferred, no install needed.
Other platforms: pytesseract fallback.

Output: ocr/{surface-id}.ocr.json — list of {text, x, y, w, h} dicts.

Usage:
    python3 scripts/ocr.py --indir screenshots/ --outdir ocr/
"""
import argparse
import json
import platform
import sys
from pathlib import Path


def ocr_visionkit(image_path):
    """macOS VisionKit OCR via PyObjC. Returns [{text, x, y, w, h}, ...]."""
    from Foundation import NSURL
    import Vision

    url = NSURL.fileURLWithPath_(str(image_path.resolve()))
    request = Vision.VNRecognizeTextRequest.alloc().init()
    request.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
    handler = Vision.VNImageRequestHandler.alloc().initWithURL_options_(url, {})
    success, error = handler.performRequests_error_([request], None)
    if not success:
        raise RuntimeError(f"VisionKit error: {error}")

    results = []
    for obs in request.results() or []:
        candidates = obs.topCandidates_(1)
        if not candidates:
            continue
        text = candidates[0].string()
        box = obs.boundingBox()
        results.append({
            "text": text,
            "x": float(box.origin.x),
            "y": float(box.origin.y),
            "w": float(box.size.width),
            "h": float(box.size.height),
        })
    return results


def ocr_tesseract(image_path):
    """Tesseract fallback. Returns [{text, x, y, w, h}, ...] with pixel coords."""
    import pytesseract
    from PIL import Image

    img = Image.open(image_path)
    data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
    results = []
    for i, text in enumerate(data["text"]):
        if text.strip():
            results.append({
                "text": text.strip(),
                "x": int(data["left"][i]),
                "y": int(data["top"][i]),
                "w": int(data["width"][i]),
                "h": int(data["height"][i]),
            })
    return results


def ocr_image(image_path):
    if platform.system() == "Darwin":
        try:
            return ocr_visionkit(image_path)
        except Exception as e:
            print(f"  VisionKit failed ({type(e).__name__}: {e}), falling back to Tesseract", file=sys.stderr)
    return ocr_tesseract(image_path)


def main(args):
    indir = Path(args.indir)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    manifest = indir / "capture-manifest.json"
    if manifest.exists():
        surfaces = json.loads(manifest.read_text())
        ids = [s["id"] for s in surfaces]
    else:
        ids = [p.stem for p in sorted(indir.glob("*.png"))]

    for sid in ids:
        img = indir / f"{sid}.png"
        if not img.exists():
            print(f"  WARN: no screenshot for {sid}", file=sys.stderr)
            continue
        text_data = ocr_image(img)
        (outdir / f"{sid}.ocr.json").write_text(
            json.dumps(text_data, indent=2, ensure_ascii=False)
        )
        print(f"  OCR {sid}: {len(text_data)} text regions", file=sys.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="OCR screenshots (VisionKit → Tesseract fallback)")
    parser.add_argument("--indir", default="screenshots")
    parser.add_argument("--outdir", default="ocr")
    main(parser.parse_args())
