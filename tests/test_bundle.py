"""Tests for bundle.py — HTML + PDF report generation."""
import json
from pathlib import Path

import pytest


SAMPLE_VIEWS = [
    {
        "id": "home",
        "label": "Home",
        "path": "/",
        "text_count": 5,
        "screenshot": "/nonexistent/home.png",
        "change_triggers": [],
        "url": "http://localhost:3000/",
    },
    {
        "id": "login",
        "label": "Login",
        "path": "/login",
        "text_count": 3,
        "screenshot": "/nonexistent/login.png",
        "change_triggers": [],
        "url": "http://localhost:3000/login",
    },
]


def test_html_report_created(tmp_path):
    inv = tmp_path / "inventory"
    inv.mkdir()
    (inv / "views.json").write_text(json.dumps(SAMPLE_VIEWS))
    outdir = tmp_path / "reports"

    from scripts.bundle import build_html

    outdir.mkdir()
    build_html(SAMPLE_VIEWS, outdir)

    html_path = outdir / "inventory.html"
    assert html_path.exists()
    html = html_path.read_text()
    assert "Home" in html
    assert "Login" in html
    assert "/login" in html


def test_html_surface_count_shown(tmp_path):
    inv = tmp_path / "inventory"
    inv.mkdir()
    outdir = tmp_path / "reports"
    outdir.mkdir()
    (inv / "views.json").write_text(json.dumps(SAMPLE_VIEWS))

    from scripts.bundle import build_html

    build_html(SAMPLE_VIEWS, outdir)
    html = (outdir / "inventory.html").read_text()
    assert "2 surfaces" in html


def test_html_missing_screenshot_graceful(tmp_path):
    outdir = tmp_path / "reports"
    outdir.mkdir()
    views = [{
        "id": "x",
        "label": "X",
        "path": "/x",
        "text_count": 0,
        "screenshot": "/definitely/does/not/exist.png",
        "change_triggers": [],
        "url": "",
    }]
    from scripts.bundle import build_html

    build_html(views, outdir)
    html = (outdir / "inventory.html").read_text()
    assert "screenshot not found" in html


def test_bundle_main_no_views_file_exits(tmp_path):
    import argparse
    from scripts.bundle import main

    args = argparse.Namespace(inventory_dir=str(tmp_path / "missing"), outdir=str(tmp_path / "out"))
    with pytest.raises(SystemExit):
        main(args)
