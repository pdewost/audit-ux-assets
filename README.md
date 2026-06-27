# audit-ux-assets

> **Goal:** Automate UX asset inventory, baseline diff analysis, and persona-based
> adversarial audits for web apps — so that every sprint that generates or modifies
> UX elements produces a verifiable, reviewable visual record and an independent
> multi-persona critique.

A Claude Code **skill** — drop it into `_skills/` or `~/.claude/skills/` and it
becomes available as a procedure any agent session can invoke.

---

## What it does

```
your app (running locally)
        │
        ▼
[1] capture.py ──── Playwright screenshots → screenshots/{id}.png
        │
        ▼
[2] diff.py ──────── pixel diff vs baselines/ → diff.json  (changed set)
        │
        ▼
[3] ocr.py ───────── VisionKit (macOS) / Tesseract → ocr/{id}.ocr.json
        │
        ▼
[4] inventory.py ─── views.json · lexicon.json
        │
        ▼
[5] bundle.py ────── reports/inventory.html · reports/inventory.pdf
        │
        ▼
[6] audit.py ─────── persona prompts × changed surfaces → LLM → reports/audit-findings.json
```

Steps 1–6 are chained by `regen.sh` or invocable individually.

---

## Install

```bash
# Python dependencies
pip install -r requirements.txt

# Playwright browser (headless Chromium)
playwright install chromium

# OCR fallback — Linux / Windows only (macOS uses VisionKit built-in)
# Ubuntu/Debian:
sudo apt install tesseract-ocr
# macOS (optional, VisionKit is preferred):
brew install tesseract
# Windows:
choco install tesseract
```

### Install as a Claude Code skill

```bash
# User-level (all projects)
git clone https://github.com/pdewost/audit-ux-assets ~/.claude/skills/audit-ux-assets

# Project-level (this project only)
git clone https://github.com/pdewost/audit-ux-assets _skills/audit-ux-assets
```

---

## Configure

```bash
cp config/surfaces.yaml.example config/surfaces.yaml
```

Edit `config/surfaces.yaml`:

```yaml
base_url: "http://localhost:3000"   # your local dev server
surfaces:
  - id: home
    path: /
    label: Home page
    change_triggers: ["src/pages/index.html"]
  - id: login
    path: /login
    label: Login screen
    change_triggers: ["src/auth/login.js"]
```

---

## Usage

### Full pipeline

```bash
# Run everything: capture → diff → ocr → inventory → bundle → audit
bash scripts/regen.sh

# With Fugu as the LLM backend
AUDIT_LLM_BACKEND=fugu bash scripts/regen.sh

# Skip the audit step (capture + diff + inventory only)
SKIP_AUDIT=1 bash scripts/regen.sh

# Override the dev server URL
BASE_URL=http://localhost:8080 bash scripts/regen.sh
```

### Individual steps

```bash
# 1. Capture screenshots
python3 scripts/capture.py --surfaces-file config/surfaces.yaml --outdir screenshots/

# 2. Diff vs baseline
python3 scripts/diff.py --current screenshots/ --baseline baselines/ > diff.json

# 3. OCR
python3 scripts/ocr.py --indir screenshots/ --outdir ocr/

# 4. Build inventory
python3 scripts/inventory.py --surfaces-file config/surfaces.yaml

# 5. Generate reports
python3 scripts/bundle.py

# 6. Run persona audit (changed surfaces only)
python3 scripts/audit.py --backend fugu --diff diff.json

# Audit all surfaces (not just changed)
python3 scripts/audit.py --backend claude --all-surfaces

# Run one persona only
python3 scripts/audit.py --backend codex --persona "First-Time User"
```

### Promote baseline after review

When you are satisfied with the current screenshots, promote them to the baseline:

```bash
cp -r screenshots/ baselines/
git add baselines/
git commit -m "chore: update UX baselines after sprint X"
```

---

## LLM backends

| Backend | CLI required | API key env var |
|---|---|---|
| `claude` (default) | `claude` CLI **or** no CLI needed with `ANTHROPIC_API_KEY` | `ANTHROPIC_API_KEY` |
| `codex` | `codex` (OpenAI Codex CLI) | — |
| `fugu` | `codex-fugu` (Sakana AI, `sakana.ai/fugu`) | `SAKANA_API_KEY` |

```bash
# Select backend
export AUDIT_LLM_BACKEND=fugu        # env var (persists for the session)
python3 scripts/audit.py --backend fugu   # or per-invocation flag
```

---

## Personas

Five built-in personas in `config/personas.yaml` — all generic, no project coupling:

| Persona | Focus |
|---|---|
| UX Critic | Flow clarity, friction, visual hierarchy, 3-second rule |
| Accessibility Auditor | WCAG 2.2 AA — contrast, labels, touch targets, focus |
| Copy Editor | Microcopy, CTA clarity, terminology consistency, error messages |
| First-Time User | Zero-context comprehension, abandonment triggers |
| Security-Aware User | Consent clarity, irreversible actions, trust signals |

Add or edit personas in `config/personas.yaml`.

---

## Platform notes

| Platform | OCR engine | Notes |
|---|---|---|
| macOS | **VisionKit** (built-in, no install) | Preferred. Tesseract used as fallback if VisionKit errors. |
| Linux | Tesseract | `sudo apt install tesseract-ocr` |
| Windows | Tesseract | `choco install tesseract` |

Playwright runs headless Chromium on all platforms.

---

## Tests

```bash
pip install pytest
pytest tests/ -v
```

---

## Output structure

```
screenshots/          ← current captures (gitignored — regenerable)
baselines/            ← committed reference point for diffs
ocr/                  ← OCR text layers (gitignored)
inventory/            ← views.json, lexicon.json (gitignored)
reports/              ← inventory.html, inventory.pdf, audit-findings.json (gitignored)
diff.json             ← last diff result (gitignored)
```

In your project, commit `baselines/` and `config/surfaces.yaml`. Everything else regenerates from `regen.sh`.

---

## License

MIT
