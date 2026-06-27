#!/usr/bin/env python3
"""Generate a searchable HTML + PDF report from the inventory.

Outputs:
  reports/inventory.html  — visual grid of all surfaces with metadata
  reports/inventory.pdf   — printable PDF (one surface per page, full-page screenshot)

Usage:
    python3 scripts/bundle.py [--inventory-dir inventory] [--outdir reports]
"""
import argparse
import base64
import json
import sys
from pathlib import Path


def build_html(views, outdir):
    cards = []
    for v in views:
        img_path = Path(v["screenshot"])
        img_tag = ""
        if img_path.exists():
            b64 = base64.b64encode(img_path.read_bytes()).decode()
            img_tag = f'<img src="data:image/png;base64,{b64}" alt="{v["id"]}" loading="lazy">'
        cards.append(f"""
        <div class="card">
          <h3>{v['label']} <span class="sid">{v['id']}</span></h3>
          <p class="meta"><code>{v['path']}</code> · {v['text_count']} text regions</p>
          {img_tag or '<p class="no-img">(screenshot not found)</p>'}
        </div>""")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>UX Asset Inventory ({len(views)} surfaces)</title>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; }}
    body {{ font-family: system-ui, -apple-system, sans-serif; margin: 0; padding: 2rem; background: #f8f8f8; color: #1a1a1a; }}
    h1 {{ font-size: 1.4rem; margin-bottom: 1.5rem; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(360px, 1fr)); gap: 1.5rem; }}
    .card {{ background: #fff; border: 1px solid #e0e0e0; border-radius: 8px; padding: 1rem; overflow: hidden; }}
    .card h3 {{ margin: 0 0 0.4rem; font-size: 1rem; }}
    .sid {{ font-weight: 400; color: #888; font-size: 0.85em; }}
    .meta {{ margin: 0 0 0.6rem; font-size: 0.8rem; color: #666; }}
    .card img {{ width: 100%; height: auto; border-radius: 4px; border: 1px solid #eee; }}
    .no-img {{ color: #999; font-style: italic; }}
  </style>
</head>
<body>
  <h1>UX Asset Inventory — {len(views)} surfaces</h1>
  <div class="grid">{"".join(cards)}</div>
</body>
</html>"""
    out = outdir / "inventory.html"
    out.write_text(html, encoding="utf-8")
    print(f"  HTML report → {out}", file=sys.stderr)


def build_pdf(views, outdir):
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import cm
        from reportlab.platypus import Image as RLImage
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from PIL import Image as PILImage
    except ImportError:
        print("  SKIP PDF: reportlab or Pillow not installed", file=sys.stderr)
        return

    out = outdir / "inventory.pdf"
    doc = SimpleDocTemplate(str(out), pagesize=A4)
    styles = getSampleStyleSheet()
    story = [
        Paragraph("UX Asset Inventory", styles["Title"]),
        Spacer(1, 0.5 * cm),
    ]

    for v in views:
        story.append(Paragraph(f"{v['label']} ({v['id']}) — <code>{v['path']}</code>", styles["Heading2"]))
        img_path = Path(v["screenshot"])
        if img_path.exists():
            try:
                pil = PILImage.open(img_path)
                w, h = pil.size
                max_w, max_h = 15 * cm, 20 * cm
                ratio = min(max_w / w, max_h / h, 1.0)
                story.append(RLImage(str(img_path), width=w * ratio, height=h * ratio))
            except Exception as e:
                story.append(Paragraph(f"(image error: {e})", styles["Normal"]))
        story.append(Spacer(1, 0.8 * cm))

    doc.build(story)
    print(f"  PDF report → {out}", file=sys.stderr)


def main(args):
    outdir = Path(args.outdir)
    inv_dir = Path(args.inventory_dir)
    outdir.mkdir(parents=True, exist_ok=True)

    views_file = inv_dir / "views.json"
    if not views_file.exists():
        print(f"No views.json in {inv_dir} — run inventory.py first", file=sys.stderr)
        sys.exit(1)

    views = json.loads(views_file.read_text())
    build_html(views, outdir)
    build_pdf(views, outdir)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bundle inventory into HTML + PDF reports")
    parser.add_argument("--inventory-dir", default="inventory")
    parser.add_argument("--outdir", default="reports")
    main(parser.parse_args())
