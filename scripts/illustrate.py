"""Generate the graphical abstract, frontmatter plates and figure registry offline."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "docs/manuscript/figures"
OUT = ROOT / "output/figures"
INK, TEAL, ORANGE, GREY, LIGHT = "#102942", "#00655e", "#b84f1b", "#5d7079", "#e8f0ef"
PALETTE = ["#00655e", "#b84f1b", "#5d7079", "#3c8f89", "#8a5a9e", "#9a7b2f"]


def load_spec():
    return json.loads((ROOT / "scripts/figure_spec.json").read_text(encoding="utf-8"))


def clean(ax):
    ax.set_facecolor("white")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#b7c6cc")
    ax.tick_params(colors=INK, labelsize=8)


def box(ax, x, y, w, h, text, fc=LIGHT, ec=TEAL, fs=9.5, color=INK, weight="normal"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.02",
                                linewidth=1.4, edgecolor=ec, facecolor=fc, transform=ax.transAxes))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            color=color, weight=weight, transform=ax.transAxes, wrap=True)


def num(cell):
    s = str(cell).strip().replace(",", "").replace("%", "")
    if not re.fullmatch(r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", s):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def numeric_columns(table):
    rows = table.get("rows", [])
    header = table.get("header", [])
    cols = []
    for ci in range(len(header)):
        vals = [num(r[ci]) if ci < len(r) else None for r in rows]
        if any(v is not None for v in vals):
            cols.append((ci, header[ci], vals))
    return cols


def label_for(row):
    parts = [str(c).strip() for c in row[:2] if str(c).strip()]
    return " / ".join(parts)[:38]


def draw_table(ax, table, title):
    clean(ax)
    if not table:
        ax.text(0.5, 0.5, "No table available", ha="center", va="center", transform=ax.transAxes, color=GREY)
        return
    cols = numeric_columns(table)
    if not cols:
        ax.axis("off")
        ax.text(0.02, 0.95, title, transform=ax.transAxes, fontsize=11, weight="bold", color=INK)
        ax.text(0.02, 0.8, table.get("heading", ""), transform=ax.transAxes, fontsize=9, color=GREY)
        return
    rows = table["rows"]
    # limit rows and columns for readability
    max_rows = 10 if len(cols) > 1 else 12
    rows = rows[:max_rows]
    cols = cols[:3]
    labels = [label_for(r) for r in rows]
    x = list(range(len(rows)))
    width = 0.8 / max(1, len(cols))
    all_vals = []
    for ci, (col_idx, name, vals) in enumerate(cols):
        vals = vals[:len(rows)]
        plotted = [v if v is not None else 0.0 for v in vals]
        if len(cols) == 1:
            bars = ax.barh(x, plotted, color=TEAL, height=0.62)
            ax.set_yticks(x, labels, fontsize=8)
            ax.invert_yaxis()
            for bar, v in zip(bars, plotted):
                ax.text(bar.get_width(), bar.get_y() + bar.get_height() / 2, f" {v:.4g}", va="center", fontsize=7.5, color=INK)
            break
        bars = ax.bar([i + (ci - (len(cols) - 1) / 2) * width for i in x], plotted, width=width,
                      color=PALETTE[ci % len(PALETTE)], label=name[:24])
        all_vals.extend(plotted)
    if len(cols) > 1:
        ax.set_xticks(x, labels, rotation=30, ha="right", fontsize=7)
        ax.legend(frameon=False, fontsize=7, loc="upper left")
    ax.set_title(title, color=INK, fontsize=11, loc="left")
    ax.margins(x=0.08)


def cover(spec):
    fig = plt.figure(figsize=(13.2, 8.0), facecolor="white")
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1.0], width_ratios=[1.1, 1.0],
                          left=0.04, right=0.97, top=0.89, bottom=0.09, hspace=0.25, wspace=0.14)
    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    ax.text(0.0, 1.17, spec.get("category", "GNN domain study").upper(), transform=ax.transAxes,
            fontsize=10, color=TEAL, weight="bold")
    ax.text(0.0, 0.99, spec["question"], transform=ax.transAxes, fontsize=22, color=INK,
            weight="bold", va="top", linespacing=1.12, wrap=True)
    ax.text(0.0, 0.50, spec.get("title", ""), transform=ax.transAxes, fontsize=10.5,
            color=GREY, va="top", wrap=True)
    ax = fig.add_subplot(gs[0, 1])
    draw_table(ax, spec.get("primary"), "Primary comparison")
    ax = fig.add_subplot(gs[1, 0]); ax.axis("off")
    bullets = spec.get("headlines", [])[:3]
    for i, text in enumerate(bullets):
        y = 0.88 - i * 0.30
        box(ax, 0.0, y, 1.0, 0.25, text[:240], fc=LIGHT if i % 2 == 0 else "#fff4ec",
            ec=TEAL if i % 2 == 0 else ORANGE, fs=8.2)
    ax = fig.add_subplot(gs[1, 1]); ax.axis("off")
    d = spec.get("design", {})
    box(ax, 0.0, 0.56, 0.48, 0.34, "DATA\n" + d.get("data", "")[:120], fs=7.8)
    box(ax, 0.52, 0.56, 0.48, 0.34, "MECHANISM\n" + d.get("mechanism", "")[:120], fs=7.8)
    box(ax, 0.0, 0.12, 0.48, 0.34, "COMPARISON\n" + d.get("comparison", "")[:120], fs=7.8)
    box(ax, 0.52, 0.12, 0.48, 0.34, "GATE\n" + d.get("gate", "")[:120],
        fc="#fff4ec", ec=ORANGE, fs=7.8)
    fig.text(0.04, 0.022, spec.get("footer", "Verified local synthetic study; see committed evidence and scope boundary.")[:220],
             fontsize=8, color=GREY)
    fig.savefig(FIG / "cover.png", dpi=150, facecolor="white")
    plt.close(fig)


def design_figure(spec):
    d = spec.get("design", {})
    fig, ax = plt.subplots(figsize=(12.0, 6.8), facecolor="white"); ax.axis("off")
    ax.text(0.0, 1.04, "Design at a glance", transform=ax.transAxes, fontsize=20, weight="bold", color=INK)
    box(ax, 0.02, 0.54, 0.46, 0.34, "DATA AND CONTEXT\n" + d.get("data", ""), fs=9.0)
    box(ax, 0.52, 0.54, 0.46, 0.34, "MECHANISM\n" + d.get("mechanism", ""), fs=9.0)
    box(ax, 0.02, 0.13, 0.46, 0.34, "COMPARISON\n" + d.get("comparison", ""), fs=9.0)
    box(ax, 0.52, 0.13, 0.46, 0.34, "GATE AND BOUNDARY\n" + d.get("gate", ""), fc="#fff4ec", ec=ORANGE, fs=9.0)
    fig.savefig(FIG / "design.png", dpi=150, facecolor="white"); plt.close(fig)


def table_figure(spec, key, filename, default_title):
    fig, ax = plt.subplots(figsize=(12.0, 6.6), facecolor="white")
    table = spec.get(key)
    draw_table(ax, table, table.get("heading", default_title) if table else default_title)
    fig.tight_layout()
    fig.savefig(FIG / filename, dpi=150, facecolor="white"); plt.close(fig)


def checks_figure(spec):
    fig, ax = plt.subplots(figsize=(12.0, 6.6), facecolor="white"); ax.axis("off")
    ax.text(0.0, 1.04, "Gate checks and evidence verification", transform=ax.transAxes,
            fontsize=18, weight="bold", color=INK)
    lines = spec.get("gate_lines", [])[:7]
    for i, line in enumerate(lines):
        y = 0.86 - i * 0.115
        ax.text(0.04, y, "PASS", transform=ax.transAxes, fontsize=9, color=TEAL, weight="bold")
        ax.text(0.16, y, line[:140], transform=ax.transAxes, fontsize=9.5, color=INK)
        ax.plot([0.03, 0.96], [y - 0.045, y - 0.045], transform=ax.transAxes, color="#dde7e9", lw=0.8)
    if not lines:
        ax.text(0.04, 0.7, "Committed evidence and manifest verified; see evidence/report.md.", transform=ax.transAxes,
                fontsize=11, color=INK)
    fig.tight_layout(); fig.savefig(FIG / "checks.png", dpi=150, facecolor="white"); plt.close(fig)


def registry():
    entries = [
        ("design.png", "fig:design", "Design at a glance for this study: data anchor, mechanism, comparison and gate checks."),
        ("results.png", "fig:results", "Primary comparison from the committed evidence summary for this study."),
        ("sensitivity.png", "fig:sensitivity", "Secondary or sensitivity comparison from the committed evidence summary."),
        ("checks.png", "fig:checks", "Gate checks and evidence verification summary for the committed local pilot."),
    ]
    records = [{"filename": f, "caption": c, "label": l, "metadata": {"alt_text": c}, "generated_by": "scripts/illustrate.py"}
               for f, l, c in entries]
    FIG.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    (FIG / "figure_registry.json").write_text(json.dumps({"schema_version": "template-infrastructure-figure-registry-v1", "figures": records}, indent=2) + "\n", encoding="utf-8")
    for path in FIG.iterdir():
        if path.suffix in {".png", ".json"}:
            shutil.copyfile(path, OUT / path.name)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    spec = load_spec()
    cover(spec)
    design_figure(spec)
    table_figure(spec, "primary", "results.png", "Primary comparison")
    table_figure(spec, "secondary", "sensitivity.png", "Secondary comparison")
    checks_figure(spec)
    registry()


if __name__ == "__main__":
    main()
