"""Tests for diff.py — pixel comparison logic."""
import json
import math
from pathlib import Path

import pytest
from PIL import Image


def make_png(path, color=(255, 255, 255), size=(100, 100)):
    Image.new("RGB", size, color).save(path)


def test_rms_identical_images(tmp_path):
    make_png(tmp_path / "a.png", color=(200, 200, 200))
    make_png(tmp_path / "b.png", color=(200, 200, 200))
    from scripts.diff import rms_diff

    rms = rms_diff(Image.open(tmp_path / "a.png"), Image.open(tmp_path / "b.png"))
    assert rms == 0.0


def test_rms_completely_different(tmp_path):
    make_png(tmp_path / "a.png", color=(255, 0, 0))
    make_png(tmp_path / "b.png", color=(0, 0, 255))
    from scripts.diff import rms_diff

    rms = rms_diff(Image.open(tmp_path / "a.png"), Image.open(tmp_path / "b.png"))
    assert rms > 100.0


def test_rms_resize_handled(tmp_path):
    Image.new("RGB", (100, 100), (200, 200, 200)).save(tmp_path / "a.png")
    Image.new("RGB", (200, 200), (200, 200, 200)).save(tmp_path / "b.png")
    from scripts.diff import rms_diff

    rms = rms_diff(Image.open(tmp_path / "a.png"), Image.open(tmp_path / "b.png"))
    assert rms == pytest.approx(0.0, abs=0.01)


def test_diff_new_surface(tmp_path):
    cur = tmp_path / "cur"
    bas = tmp_path / "bas"
    cur.mkdir(); bas.mkdir()
    make_png(cur / "home.png")
    (cur / "capture-manifest.json").write_text(json.dumps([
        {"id": "home", "label": "Home", "url": "/", "path": str(cur / "home.png")}
    ]))
    # no baseline/home.png → should be classified as "new"
    import argparse
    import io, contextlib
    from scripts.diff import main

    captured = io.StringIO()
    args = argparse.Namespace(current=str(cur), baseline=str(bas), threshold=2.0)
    with contextlib.redirect_stdout(captured):
        main(args)
    result = json.loads(captured.getvalue())
    assert result["changed_count"] == 1
    assert result["changed"][0]["reason"] == "new"


def test_diff_unchanged_surface(tmp_path):
    cur = tmp_path / "cur"
    bas = tmp_path / "bas"
    cur.mkdir(); bas.mkdir()
    make_png(cur / "home.png", color=(100, 150, 200))
    make_png(bas / "home.png", color=(100, 150, 200))
    (cur / "capture-manifest.json").write_text(json.dumps([
        {"id": "home", "label": "Home", "url": "/", "path": str(cur / "home.png")}
    ]))
    import argparse, io, contextlib
    from scripts.diff import main

    captured = io.StringIO()
    args = argparse.Namespace(current=str(cur), baseline=str(bas), threshold=2.0)
    with contextlib.redirect_stdout(captured):
        main(args)
    result = json.loads(captured.getvalue())
    assert result["changed_count"] == 0
