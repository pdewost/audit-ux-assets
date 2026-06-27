"""Tests for inventory.py — views and lexicon assembly."""
import argparse
import json
from pathlib import Path

import pytest
import yaml


def setup_fixtures(tmp_path, surfaces, ocr_by_id, captured_ids=None):
    screenshots = tmp_path / "screenshots"
    ocr_dir = tmp_path / "ocr"
    surfaces_file = tmp_path / "surfaces.yaml"
    screenshots.mkdir(); ocr_dir.mkdir()

    surfaces_file.write_text(yaml.dump({"base_url": "http://localhost:3000", "surfaces": surfaces}))

    if captured_ids is None:
        captured_ids = [s["id"] for s in surfaces]
    manifest = [{"id": i, "label": i, "url": f"/{i}", "path": str(screenshots / f"{i}.png")} for i in captured_ids]
    (screenshots / "capture-manifest.json").write_text(json.dumps(manifest))

    for sid, tokens in ocr_by_id.items():
        (ocr_dir / f"{sid}.ocr.json").write_text(json.dumps(
            [{"text": t, "x": 0, "y": 0, "w": 10, "h": 10} for t in tokens]
        ))
    return screenshots, ocr_dir, surfaces_file


def run_inventory(tmp_path, screenshots, ocr_dir, surfaces_file):
    outdir = tmp_path / "inventory"
    from scripts.inventory import main

    args = argparse.Namespace(
        screenshots=str(screenshots),
        ocr_dir=str(ocr_dir),
        surfaces_file=str(surfaces_file),
        outdir=str(outdir),
    )
    main(args)
    return outdir


def test_views_json_structure(tmp_path):
    surfaces = [
        {"id": "home", "path": "/", "label": "Home"},
        {"id": "login", "path": "/login", "label": "Login"},
    ]
    ocr = {"home": ["Welcome", "Sign in"], "login": ["Email", "Password", "Sign in"]}
    sc, od, sf = setup_fixtures(tmp_path, surfaces, ocr)
    outdir = run_inventory(tmp_path, sc, od, sf)

    views = json.loads((outdir / "views.json").read_text())
    assert len(views) == 2
    assert views[0]["id"] == "home"
    assert views[0]["text_count"] == 2
    assert views[1]["text_count"] == 3


def test_lexicon_repeated_terms(tmp_path):
    surfaces = [
        {"id": "a", "path": "/a", "label": "A"},
        {"id": "b", "path": "/b", "label": "B"},
        {"id": "c", "path": "/c", "label": "C"},
        {"id": "d", "path": "/d", "label": "D"},
    ]
    shared_term = "Sign in"
    ocr = {
        "a": [shared_term, "Only A"],
        "b": [shared_term, "Only B"],
        "c": [shared_term, "Only C"],
        "d": ["Only D"],
    }
    sc, od, sf = setup_fixtures(tmp_path, surfaces, ocr)
    outdir = run_inventory(tmp_path, sc, od, sf)

    lexicon = json.loads((outdir / "lexicon.json").read_text())
    terms = [e["term"] for e in lexicon]
    assert shared_term in terms
    # "Only X" appears on 1 surface → should NOT be in lexicon (threshold ≥ 3)
    assert "Only A" not in terms


def test_empty_ocr_tolerated(tmp_path):
    surfaces = [{"id": "home", "path": "/", "label": "Home"}]
    sc, od, sf = setup_fixtures(tmp_path, surfaces, ocr_by_id={})
    outdir = run_inventory(tmp_path, sc, od, sf)

    views = json.loads((outdir / "views.json").read_text())
    assert views[0]["text_count"] == 0
