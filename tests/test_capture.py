"""Tests for capture.py — surface loading and manifest structure."""
import json
from pathlib import Path

import pytest


def write_surfaces_yaml(path, base_url, surfaces):
    import yaml

    path.write_text(yaml.dump({"base_url": base_url, "surfaces": surfaces}))


def test_load_surfaces_basic(tmp_path):
    f = tmp_path / "surfaces.yaml"
    write_surfaces_yaml(f, "http://localhost:3000", [
        {"id": "home", "path": "/", "label": "Home"},
        {"id": "login", "path": "/login", "label": "Login"},
    ])
    from scripts.capture import load_surfaces

    base, surfaces = load_surfaces(f)
    assert base == "http://localhost:3000"
    assert len(surfaces) == 2
    assert surfaces[0]["id"] == "home"
    assert surfaces[1]["id"] == "login"


def test_load_surfaces_default_base_url(tmp_path):
    import yaml

    f = tmp_path / "surfaces.yaml"
    f.write_text(yaml.dump({"surfaces": [{"id": "home", "path": "/"}]}))
    from scripts.capture import load_surfaces

    base, _ = load_surfaces(f)
    assert base == "http://localhost:3000"


def test_load_surfaces_empty(tmp_path):
    import yaml

    f = tmp_path / "surfaces.yaml"
    f.write_text(yaml.dump({"base_url": "http://example.com", "surfaces": []}))
    from scripts.capture import load_surfaces

    base, surfaces = load_surfaces(f)
    assert surfaces == []
