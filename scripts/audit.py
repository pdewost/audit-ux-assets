#!/usr/bin/env python3
"""Persona-based adversarial UX audit.

Sends changed surfaces + persona prompts to the configured LLM backend.
Outputs findings JSON and prints findings to stdout.

Backends:
  claude  — Claude API (ANTHROPIC_API_KEY) or `claude` CLI
  codex   — OpenAI Codex CLI (`codex`)
  fugu    — Sakana AI Fugu via `codex-fugu` CLI

Usage:
    python3 scripts/audit.py --backend fugu --diff diff.json
    python3 scripts/audit.py --backend claude --all-surfaces --persona "First-Time User"
    AUDIT_LLM_BACKEND=fugu python3 scripts/audit.py --diff diff.json
"""
import argparse
import base64
import json
import os
import subprocess
import sys
from pathlib import Path

import yaml

BACKENDS = ("claude", "codex", "fugu")


def load_personas(path):
    with open(path) as f:
        cfg = yaml.safe_load(f)
    return cfg.get("personas", [])


def load_diff(diff_arg):
    if diff_arg == "-":
        return json.loads(sys.stdin.read())
    p = Path(diff_arg)
    if not p.exists():
        return {"changed": [], "total": 0, "changed_count": 0}
    return json.loads(p.read_text())


def build_prompt(persona, views):
    surfaces_desc = "\n".join(
        f"  - {v['id']}: {v['label']} ({v['path']})" for v in views
    )
    return f"""You are a {persona['name']}.

{persona['description']}

Review the UX screenshots provided. For each issue found:
1. Name the surface (id)
2. Describe the problem concisely (one sentence)
3. Rate severity: CRITICAL / HIGH / MEDIUM / LOW
4. Suggest the minimal fix

Focus area: {persona.get('focus', 'overall UX quality')}

Surfaces under review:
{surfaces_desc}

List findings ordered by severity (CRITICAL first).
Format each finding as:
[SEVERITY] <surface-id>: <one-line problem description>
→ Fix: <minimal action>

If you find no issues on a surface, skip it — do not list surfaces with no findings.
"""


def run_claude_api(prompt, image_paths):
    """Call Claude API directly with screenshots embedded as base64 images."""
    import anthropic

    client = anthropic.Anthropic()
    content = []
    for p in image_paths[:6]:
        img_path = Path(p)
        if img_path.exists():
            data = base64.standard_b64encode(img_path.read_bytes()).decode()
            content.append({
                "type": "image",
                "source": {"type": "base64", "media_type": "image/png", "data": data},
            })
    content.append({"type": "text", "text": prompt})

    msg = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        messages=[{"role": "user", "content": content}],
    )
    return msg.content[0].text


def run_cli_backend(cmd, prompt, timeout=300):
    """Run a CLI-based LLM with the persona prompt passed as a positional argument."""
    env = os.environ.copy()
    if "fugu" in cmd[0]:
        env["CODEX_FUGU_NO_UPDATE"] = "1"
    try:
        proc = subprocess.run(
            cmd + [prompt],
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )
        output = proc.stdout.strip()
        if proc.stderr.strip() and not output:
            output = proc.stderr.strip()
        return output or f"[no output — exit code {proc.returncode}]"
    except subprocess.TimeoutExpired:
        return f"[TIMEOUT after {timeout}s]"
    except FileNotFoundError:
        return f"[CLI not found: {cmd[0]} — is it installed?]"


def run_audit_for_persona(backend, prompt, image_paths):
    if backend == "claude":
        if os.environ.get("ANTHROPIC_API_KEY"):
            return run_claude_api(prompt, image_paths)
        else:
            return run_cli_backend(["claude", "--print"], prompt)
    elif backend == "codex":
        return run_cli_backend(["codex"], prompt)
    elif backend == "fugu":
        return run_cli_backend(["codex-fugu"], prompt)
    else:
        raise ValueError(f"Unknown backend: {backend!r}. Choose from: {BACKENDS}")


def main(args):
    personas = load_personas(args.personas_file)
    diff_data = load_diff(args.diff)
    changed_ids = {c["id"] for c in diff_data.get("changed", [])}

    screenshots_dir = Path(args.screenshots)
    inventory_dir = Path(args.inventory_dir)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    views_file = inventory_dir / "views.json"
    all_views = json.loads(views_file.read_text()) if views_file.exists() else []

    if args.all_surfaces:
        views = all_views
    else:
        views = [v for v in all_views if v["id"] in changed_ids]

    if not views:
        msg = "No changed surfaces to audit."
        if not args.all_surfaces:
            msg += " Use --all-surfaces to audit everything regardless of diff."
        print(msg, file=sys.stderr)
        sys.exit(0)

    image_paths = [v["screenshot"] for v in views]
    all_findings = []

    for persona in personas:
        if args.persona and persona["name"].lower() != args.persona.lower():
            continue

        print(f"\n=== Persona: {persona['name']} (backend={args.backend}) ===", file=sys.stderr)
        prompt = build_prompt(persona, views)
        output = run_audit_for_persona(args.backend, prompt, image_paths)
        print(output)

        all_findings.append({
            "persona": persona["name"],
            "backend": args.backend,
            "surface_ids": [v["id"] for v in views],
            "findings_raw": output,
        })

    out_json = outdir / "audit-findings.json"
    out_json.write_text(json.dumps(all_findings, indent=2, ensure_ascii=False))
    print(f"\nFindings written → {out_json}", file=sys.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Persona-based adversarial UX audit")
    parser.add_argument(
        "--backend",
        choices=BACKENDS,
        default=os.environ.get("AUDIT_LLM_BACKEND", "claude"),
        help="LLM backend (default: $AUDIT_LLM_BACKEND or 'claude')",
    )
    parser.add_argument("--diff", default="diff.json", help="diff.json path or '-' for stdin")
    parser.add_argument("--personas-file", default="config/personas.yaml")
    parser.add_argument("--screenshots", default="screenshots")
    parser.add_argument("--inventory-dir", default="inventory")
    parser.add_argument("--outdir", default="reports")
    parser.add_argument("--persona", default=None, help="Run one persona by name")
    parser.add_argument(
        "--all-surfaces",
        action="store_true",
        help="Audit all surfaces, not just the diff-changed set",
    )
    main(parser.parse_args())
