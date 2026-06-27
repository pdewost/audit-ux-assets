---
name: audit-ux-assets
version: 0.1.0
kind: procedure
status: incubating
consumers: []
description: >
  Automate UX asset inventory, baseline diff, OCR text extraction, and persona-based
  adversarial audit for web apps — designed to run after every sprint that generates
  or modifies UX elements.
interface:
  - "cli: python3 scripts/capture.py --surfaces-file config/surfaces.yaml [--base-url URL]"
  - "cli: python3 scripts/diff.py --current screenshots/ --baseline baselines/ > diff.json"
  - "cli: python3 scripts/ocr.py --indir screenshots/ --outdir ocr/"
  - "cli: python3 scripts/inventory.py --surfaces-file config/surfaces.yaml"
  - "cli: python3 scripts/bundle.py"
  - "cli: python3 scripts/audit.py --backend fugu|codex|claude --diff diff.json"
  - "cli: bash scripts/regen.sh  # full pipeline in one shot"
env:
  - "AUDIT_LLM_BACKEND: fugu | codex | claude (default: claude)"
  - "ANTHROPIC_API_KEY: required when backend=claude and no claude CLI"
  - "SAKANA_API_KEY: required when backend=fugu"
  - "BASE_URL: override the base_url in surfaces.yaml"
  - "SKIP_AUDIT: set to 1 to run regen.sh without the audit step"
requires:
  - "playwright (pip install playwright && playwright install chromium)"
  - "Pillow, reportlab, PyYAML, pytesseract (see requirements.txt)"
  - "VisionKit: built into macOS (no install). pytesseract: fallback on non-macOS"
  - "LLM CLI: claude, codex, or codex-fugu — whichever backend is selected"
---

# audit-ux-assets

Automate the full UX asset pipeline for any web app:

1. **Capture** — screenshot every surface in `config/surfaces.yaml` via headless Playwright
2. **Diff** — pixel-compare against the last committed baseline; emit the changed-surface set
3. **OCR** — extract visible text (VisionKit on macOS → Tesseract fallback elsewhere)
4. **Inventory** — build `views.json` + `lexicon.json` asset layers
5. **Bundle** — searchable PDF + analytical HTML report
6. **Audit** — run each persona (UX Critic, A11y Auditor, Copy Editor, First-Time User,
   Security-Aware User) against **changed surfaces only**, via the configured LLM backend

## When to run

After every sprint that adds or modifies a user-facing surface. Wire `bash scripts/regen.sh`
into your CI or post-deploy hook. Set `SKIP_AUDIT=1` on automated runs to capture + diff
only, and trigger the audit step manually when you want persona findings.

## LLM backends

| Backend | Requirement | Set via |
|---|---|---|
| `claude` (default) | `ANTHROPIC_API_KEY` or `claude` CLI | `--backend claude` |
| `codex` | `codex` CLI (OpenAI Codex) | `--backend codex` |
| `fugu` | `codex-fugu` CLI + `SAKANA_API_KEY` | `--backend fugu` |

## Install as a Claude Code skill

```bash
# User-level — available in all your projects
git clone https://github.com/pdewost/audit-ux-assets ~/.claude/skills/audit-ux-assets

# Project-level — scoped to this project only
git clone https://github.com/pdewost/audit-ux-assets _skills/audit-ux-assets
```

## Quick start

```bash
pip install -r requirements.txt
playwright install chromium

cp config/surfaces.yaml.example config/surfaces.yaml
# edit base_url + surface list for your app

bash scripts/regen.sh
```
