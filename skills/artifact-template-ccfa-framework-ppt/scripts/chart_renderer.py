#!/usr/bin/env python3
"""Render palette-matched minimalist CCF-A mini-charts (bar, line, radar, gantt) at 450 DPI.

All colors are strictly inherited from references/palettes.json so charts harmonize seamlessly
with the native PPTX architecture figure — zero default matplotlib neon/heavy colors.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

SKILL_ROOT = Path(__file__).resolve().parent.parent
PALETTES_PATH = SKILL_ROOT / "references" / "palettes.json"


def load_palette(palette_name: str = "earth_sage_sand") -> Dict[str, Any]:
    data = json.loads(PALETTES_PATH.read_text(encoding="utf-8"))
    pals = data["palettes"]
    return pals.get(palette_name, pals[data["default_palette"]])


def _apply_clean_style(font_family: str = "Arial", ink: str = "#26303B"):
    plt.rcParams["font.sans-serif"] = [font_family, "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["text.color"] = ink
    plt.rcParams["axes.labelcolor"] = ink
    plt.rcParams["xtick.color"] = "#5A6B7C"
    plt.rcParams["ytick.color"] = "#5A6B7C"


def _render_bar(spec: Dict[str, Any], pal: Dict[str, Any], out_path: Path, dpi: int):
    w_in = spec.get("width_pt", 300) / 72.0
    h_in = spec.get("height_pt", 180) / 72.0
    fig, ax = plt.subplots(figsize=(w_in, h_in), dpi=dpi)
    fig.patch.set_alpha(0.0)
    ax.patch.set_alpha(0.0)

    categories: List[str] = spec["categories"]
    series: List[Dict[str, Any]] = spec["series"]
    colors = pal["chart_series"]
    n_cat = len(categories)
    n_ser = len(series)
    x = np.arange(n_cat)
    total_w = 0.72
    bar_w = total_w / max(1, n_ser)

    active_color_idx = 0
    for i, s in enumerate(series):
        offset = (i - (n_ser - 1) / 2.0) * bar_w
        is_baseline = s.get("muted", False)
        if s.get("color"):
            c = s["color"]
        elif is_baseline:
            c = pal["roles"]["neutral"]["token"]
        elif s.get("highlight", False):
            c = colors[0]
            if active_color_idx == 0:
                active_color_idx = 1
        else:
            c = colors[active_color_idx % len(colors)]
            active_color_idx += 1
        bars = ax.bar(
            x + offset,
            s["values"],
            width=bar_w * 0.86,
            label=s["name"],
            color=c,
            edgecolor="none",
            zorder=3,
        )
        if spec.get("show_values", True):
            for b in bars:
                v = b.get_height()
                ax.text(
                    b.get_x() + b.get_width() / 2.0,
                    v + (spec.get("ylim", [0, 100])[1] - spec.get("ylim", [0, 100])[0]) * 0.02,
                    f"{v:.1f}" if isinstance(v, float) and not v.is_integer() else f"{int(v)}",
                    ha="center",
                    va="bottom",
                    fontsize=spec.get("value_fontsize", 7.5),
                    color=pal["ink"] if not is_baseline else pal["muted_ink"],
                    fontweight="bold" if s.get("highlight", False) else "normal",
                )

    # Optional delta badges (e.g. [{"cat_index": 0, "text": "+12.4%", "y": 82}])
    for badge in spec.get("delta_badges", []):
        cx = badge["cat_index"]
        by = badge["y"]
        ax.text(
            cx,
            by,
            badge["text"],
            ha="center",
            va="center",
            fontsize=7.2,
            fontweight="bold",
            color=pal["roles"]["accent"]["text"],
            bbox=dict(
                boxstyle="round,pad=0.22,rounding_size=0.3",
                facecolor=pal["roles"]["accent"]["fill"],
                edgecolor=pal["roles"]["accent"]["stroke"],
                linewidth=0.8,
            ),
            zorder=5,
        )

    ax.set_xticks(x)
    ax.set_xticklabels(categories, fontsize=spec.get("tick_fontsize", 8.0))
    ax.tick_params(axis="y", labelsize=spec.get("tick_fontsize", 7.5), length=0)
    ax.tick_params(axis="x", length=0, pad=4)
    if "ylabel" in spec:
        ax.set_ylabel(spec["ylabel"], fontsize=8.0, color=pal["muted_ink"])
    if "title" in spec:
        ax.set_title(spec["title"], fontsize=9.0, fontweight="bold", color=pal["ink"], pad=6)
    if "ylim" in spec:
        ax.set_ylim(*spec["ylim"])

    ax.yaxis.grid(True, linestyle="--", linewidth=0.6, color="#DCE2E8", zorder=0)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color("#CBD5E1")
        ax.spines[sp].set_linewidth(0.8)

    if n_ser > 1 and spec.get("show_legend", True):
        ax.legend(
            frameon=False,
            fontsize=7.5,
            ncol=min(n_ser, 4),
            loc="upper center",
            bbox_to_anchor=(0.5, -0.16),
            handlelength=1.1,
            columnspacing=1.0,
        )

    fig.tight_layout(pad=0.35)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=dpi, transparent=True, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


def _render_line(spec: Dict[str, Any], pal: Dict[str, Any], out_path: Path, dpi: int):
    w_in = spec.get("width_pt", 300) / 72.0
    h_in = spec.get("height_pt", 180) / 72.0
    fig, ax = plt.subplots(figsize=(w_in, h_in), dpi=dpi)
    fig.patch.set_alpha(0.0)
    ax.patch.set_alpha(0.0)

    colors = pal["chart_series"]
    markers = ["o", "s", "^", "D", "v"]
    x_vals = spec.get("x", None)

    for i, s in enumerate(spec["series"]):
        xs = s.get("x", x_vals if x_vals is not None else list(range(len(s["y"]))))
        ys = s["y"]
        c = s.get("color") or colors[i % len(colors)]
        lw = 2.0 if s.get("highlight", i == 0) else 1.4
        ls = s.get("linestyle", "-")
        ax.plot(
            xs,
            ys,
            label=s["name"],
            color=c,
            linewidth=lw,
            linestyle=ls,
            marker=s.get("marker", markers[i % len(markers)]),
            markersize=3.8 if s.get("highlight", i == 0) else 3.0,
            markerfacecolor="#FFFFFF" if not s.get("highlight", i == 0) else c,
            markeredgewidth=1.2,
            zorder=4 if s.get("highlight", i == 0) else 3,
        )
        if "ci" in s:
            lo = np.array(ys) - np.array(s["ci"])
            hi = np.array(ys) + np.array(s["ci"])
            ax.fill_between(xs, lo, hi, color=c, alpha=0.14, linewidth=0, zorder=2)

    if "xlabel" in spec:
        ax.set_xlabel(spec["xlabel"], fontsize=8.0, color=pal["muted_ink"])
    if "ylabel" in spec:
        ax.set_ylabel(spec["ylabel"], fontsize=8.0, color=pal["muted_ink"])
    if "title" in spec:
        ax.set_title(spec["title"], fontsize=9.0, fontweight="bold", color=pal["ink"], pad=6)
    if "ylim" in spec:
        ax.set_ylim(*spec["ylim"])
    if "xticks" in spec:
        ax.set_xticks(spec["xticks"])
    if "xticklabels" in spec:
        ax.set_xticklabels(spec["xticklabels"])

    ax.tick_params(labelsize=7.5, length=2, color="#CBD5E1")
    ax.grid(True, linestyle="--", linewidth=0.6, color="#E2E8F0", zorder=0)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color("#CBD5E1")
        ax.spines[sp].set_linewidth(0.8)

    if spec.get("show_legend", True):
        ax.legend(frameon=False, fontsize=7.5, loc=spec.get("legend_loc", "lower right"))

    fig.tight_layout(pad=0.35)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=dpi, transparent=True, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


def _render_radar(spec: Dict[str, Any], pal: Dict[str, Any], out_path: Path, dpi: int):
    w_in = spec.get("width_pt", 240) / 72.0
    h_in = spec.get("height_pt", 220) / 72.0
    fig, ax = plt.subplots(figsize=(w_in, h_in), dpi=dpi, subplot_kw=dict(polar=True))
    fig.patch.set_alpha(0.0)
    ax.patch.set_alpha(0.0)

    axes_labels: List[str] = spec["axes"]
    n = len(axes_labels)
    angles = np.linspace(0, 2 * math.pi, n, endpoint=False).tolist()
    angles += angles[:1]

    colors = pal["chart_series"]
    rmax = spec.get("rmax", 100.0)
    rmin = spec.get("rmin", 0.0)

    ax.set_theta_offset(math.pi / 2.0)
    ax.set_theta_direction(-1)
    ax.set_ylim(rmin, rmax)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(axes_labels, fontsize=7.6, color=pal["ink"])
    ax.tick_params(axis="x", pad=4)

    yticks = spec.get("yticks", [rmax * 0.25, rmax * 0.5, rmax * 0.75, rmax])
    ax.set_yticks(yticks)
    ax.set_yticklabels([f"{int(v)}" for v in yticks], fontsize=6.5, color=pal["muted_ink"])
    ax.yaxis.grid(True, color="#DCE2E8", linestyle="--", linewidth=0.7)
    ax.xaxis.grid(True, color="#E2E8F0", linewidth=0.7)
    ax.spines["polar"].set_color("#CBD5E1")
    ax.spines["polar"].set_linewidth(0.8)

    for i, s in enumerate(spec["series"]):
        vals = list(s["values"]) + [s["values"][0]]
        c = s.get("color") or colors[i % len(colors)]
        is_hl = s.get("highlight", i == 0)
        ax.plot(angles, vals, color=c, linewidth=1.8 if is_hl else 1.2, label=s["name"], marker="o", markersize=2.8 if is_hl else 2.2)
        ax.fill(angles, vals, color=c, alpha=0.18 if is_hl else 0.07)

    if "title" in spec:
        ax.set_title(spec["title"], fontsize=9.0, fontweight="bold", color=pal["ink"], pad=12)
    if spec.get("show_legend", True):
        ax.legend(
            frameon=False,
            fontsize=7.3,
            ncol=min(len(spec["series"]), 3),
            loc="upper center",
            bbox_to_anchor=(0.5, -0.12),
            handlelength=1.2,
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=dpi, transparent=True, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)


def _render_gantt(spec: Dict[str, Any], pal: Dict[str, Any], out_path: Path, dpi: int):
    w_in = spec.get("width_pt", 460) / 72.0
    h_in = spec.get("height_pt", 180) / 72.0
    fig, ax = plt.subplots(figsize=(w_in, h_in), dpi=dpi)
    fig.patch.set_alpha(0.0)
    ax.patch.set_alpha(0.0)

    rows = spec["rows"]
    role_map = pal["roles"]
    y_positions = np.arange(len(rows))[::-1]
    max_x = 0.0

    for y, row in zip(y_positions, rows):
        for seg in row["segments"]:
            x0, dur = seg["start"], seg["duration"]
            max_x = max(max_x, x0 + dur)
            role = seg.get("role", "primary")
            dashed = seg.get("saved", False)
            rc = role_map.get(role, role_map["neutral"])
            face = "#FFFFFF" if dashed else rc["fill"]
            edge = "#CBD5E1" if dashed else rc["stroke"]
            rect = FancyBboxPatch(
                (x0, y - 0.30),
                dur,
                0.60,
                boxstyle="round,pad=0,rounding_size=0.04",
                facecolor=face,
                edgecolor=edge,
                linewidth=0.9,
                linestyle="--" if dashed else "-",
                zorder=3,
            )
            ax.add_patch(rect)
            if seg.get("label"):
                ax.text(
                    x0 + dur / 2.0,
                    y,
                    seg["label"],
                    ha="center",
                    va="center",
                    fontsize=7.2,
                    color=pal["muted_ink"] if dashed else rc["text"],
                    zorder=4,
                )
        if row.get("speedup"):
            ax.text(
                max_x * 1.06,
                y,
                row["speedup"],
                ha="left",
                va="center",
                fontsize=8.0,
                fontweight="bold" if row.get("highlight") else "normal",
                color=pal["roles"]["primary"]["text"] if row.get("highlight") else pal["ink"],
            )

    ax.set_yticks(y_positions)
    ax.set_yticklabels([r["label"] for r in rows], fontsize=7.8, color=pal["ink"])
    ax.set_xlim(0, max_x * 1.24)
    ax.set_ylim(-0.7, len(rows) - 0.3)
    ax.set_xlabel(spec.get("xlabel", "Time (s)"), fontsize=8.0, color=pal["muted_ink"])
    ax.tick_params(axis="x", labelsize=7.5, length=2, color="#CBD5E1")
    ax.tick_params(axis="y", length=0)
    ax.xaxis.grid(True, linestyle="--", linewidth=0.6, color="#E2E8F0", zorder=0)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color("#CBD5E1")

    if "title" in spec:
        ax.set_title(spec["title"], fontsize=9.0, fontweight="bold", color=pal["ink"], pad=6)

    fig.tight_layout(pad=0.35)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=dpi, transparent=True, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


def render_chart(
    spec: Dict[str, Any],
    out_path: str | Path,
    palette_name: str | None = None,
    palette_override: Dict[str, Any] | None = None,
    dpi: int = 450,
) -> Dict[str, Any]:
    pal = palette_override if palette_override is not None else load_palette(palette_name or spec.get("palette", "earth_sage_sand"))
    _apply_clean_style(spec.get("font_family", "Arial"), pal["ink"])
    out = Path(out_path)
    kind = spec.get("chart_type", "bar").lower()

    if kind == "bar":
        _render_bar(spec, pal, out, dpi)
    elif kind == "line":
        _render_line(spec, pal, out, dpi)
    elif kind == "radar":
        _render_radar(spec, pal, out, dpi)
    elif kind == "gantt":
        _render_gantt(spec, pal, out, dpi)
    else:
        raise ValueError(f"Unsupported chart_type: {kind}")

    return {"path": str(out), "chart_type": kind, "dpi": dpi}


def main():
    parser = argparse.ArgumentParser(description="Render palette-matched mini quantitative charts.")
    parser.add_argument("--spec", required=True, help="Path to chart JSON spec")
    parser.add_argument("--out", required=True, help="Output PNG path")
    parser.add_argument("--palette", default=None, help="Palette key from references/palettes.json")
    parser.add_argument("--dpi", type=int, default=450)
    args = parser.parse_args()

    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    res = render_chart(spec, args.out, palette_name=args.palette, dpi=args.dpi)
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
