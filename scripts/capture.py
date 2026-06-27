#!/usr/bin/env python3
"""Capture screenshots of all web surfaces defined in surfaces.yaml.

Usage:
    python3 scripts/capture.py --surfaces-file config/surfaces.yaml [--base-url URL] [--outdir screenshots]
"""
import argparse
import asyncio
import json
import sys
from pathlib import Path

import yaml


def load_surfaces(path):
    with open(path) as f:
        cfg = yaml.safe_load(f)
    base = cfg.get("base_url", "http://localhost:3000")
    return base, cfg.get("surfaces", [])


async def capture_surface(page, base_url, surface, outdir):
    url = base_url.rstrip("/") + surface["path"]
    try:
        await page.goto(url, wait_until="networkidle", timeout=15000)
    except Exception:
        await page.goto(url, wait_until="load", timeout=15000)
    await page.wait_for_timeout(400)
    png = outdir / f"{surface['id']}.png"
    await page.screenshot(path=str(png), full_page=True)
    return {
        "id": surface["id"],
        "label": surface.get("label", surface["id"]),
        "url": url,
        "path": str(png),
    }


async def run(args):
    from playwright.async_api import async_playwright

    surfaces_file = Path(args.surfaces_file)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    base_url, surfaces = load_surfaces(surfaces_file)
    if args.base_url:
        base_url = args.base_url

    results = []
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 800})
        for surface in surfaces:
            print(f"  capturing {surface['id']} ...", file=sys.stderr)
            try:
                r = await capture_surface(page, base_url, surface, outdir)
                results.append(r)
            except Exception as e:
                print(f"  WARN: {surface['id']} failed — {e}", file=sys.stderr)
        await browser.close()

    manifest = outdir / "capture-manifest.json"
    manifest.write_text(json.dumps(results, indent=2))
    print(f"Captured {len(results)}/{len(surfaces)} surfaces → {outdir}/", file=sys.stderr)


def main(args):
    asyncio.run(run(args))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Capture web surfaces via Playwright")
    parser.add_argument("--surfaces-file", default="config/surfaces.yaml")
    parser.add_argument("--outdir", default="screenshots")
    parser.add_argument("--base-url", default=None, help="Override base_url in surfaces.yaml")
    main(parser.parse_args())
