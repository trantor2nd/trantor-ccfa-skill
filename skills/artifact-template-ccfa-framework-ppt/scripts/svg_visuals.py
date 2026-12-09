#!/usr/bin/env python3
"""Publication-Grade Scientific Vector Engine (SVG + 600 DPI PNG) & Real-Visual Compositor.

Priority Philosophy:
  - Tier 1 (ALWAYS FIRST): Real experimental visuals (robot frames, real heatmaps, real point clouds).
    Use `filmstrip` or `ghost-overlay` commands below to format real images cleanly.
  - Tier 2 (Abstract Math/Physics Only): High-density, Nature/CVPR-Oral-grade mathematical vector visuals
    computed from genuine density fields, streamlines, 3D point clouds, covariance ellipsoids,
    12x12 attention matrices, and Monte Carlo trajectory bundles — NEVER coarse stick-figure doodles!

All outputs strictly inherit the active Color Hunt Earth palette (references/palettes.json or palette_file).
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, Ellipse, FancyBboxPatch, Polygon, Rectangle

SKILL_ROOT = Path(__file__).resolve().parent.parent
PALETTES_PATH = SKILL_ROOT / "references" / "palettes.json"

ALL_MOTIFS = [
    "manifold_flow",
    "gaussian_3d_field",
    "attention_heatmap",
    "denoising_field",
    "trajectory_bundle",
    "spectral_surface",
    "feature_tensor",
    "distribution_shift",
]

# Backward-compatible aliases so existing figure_spec.json files automatically upgrade in craft!
MOTIF_ALIASES = {
    "gaussian_dist": "distribution_shift",
    "diffusion_denoise": "denoising_field",
    "latent_trajectory": "trajectory_bundle",
    "attention_arcs": "attention_heatmap",
    "voxel_3d": "gaussian_3d_field",
    "spectral_wave": "spectral_surface",
    "feature_cube": "feature_tensor",
}


def load_palette(palette_name: str = "earth_sage_sand", palette_override: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    if palette_override is not None:
        return palette_override
    data = json.loads(PALETTES_PATH.read_text(encoding="utf-8"))
    pals = data["palettes"]
    return pals.get(palette_name, pals[data["default_palette"]])


def _make_cmap(colors: List[str], name: str = "earth_cmap") -> LinearSegmentedColormap:
    return LinearSegmentedColormap.from_list(name, colors, N=256)


# ============================================================================
# TIER 2: High-Density Publication-Grade Scientific Vector Renderers
# ============================================================================

def _draw_manifold_flow(ax, pal: Dict[str, Any], params: Dict[str, Any]):
    """Continuous 2D probability density contour field + smooth streamlines + geodesic flow."""
    p = pal["roles"]["primary"]
    s = pal["roles"]["stone"]
    a = pal["roles"]["accent"]

    gx, gy = np.meshgrid(np.linspace(-2.6, 2.6, 140), np.linspace(-1.4, 1.4, 80))
    # Two-basin potential landscape (prior basin -> target manifold basin)
    z1 = 0.72 * np.exp(-((gx + 1.15) ** 2 / 0.75 + (gy + 0.15) ** 2 / 0.42))
    z2 = 1.00 * np.exp(-((gx - 1.10) ** 2 / 0.55 + (gy - 0.12) ** 2 / 0.34))
    z_bridge = 0.32 * np.exp(-((gx) ** 2 / 1.4 + (gy - 0.18 * np.sin(gx * 1.4)) ** 2 / 0.18))
    Z = z1 + z2 + z_bridge

    cmap = _make_cmap([pal["stage_bg"], s["fill"], p["token"], p["stroke"]])
    levels = np.linspace(0.08, 1.05, 11)
    ax.contourf(gx, gy, Z, levels=levels, cmap=cmap, alpha=0.72, antialiased=True)
    ax.contour(gx, gy, Z, levels=levels[::2], colors=[p["stroke"]], linewidths=0.45, alpha=0.45)

    # Smooth vector field guiding flow from left basin to right basin
    U = 0.85 - 0.55 * (gx - 1.10) * z2 + 0.18 * np.cos(gy * 2.0)
    V = -0.75 * (gy - 0.18 * np.sin(gx * 1.4)) - 0.55 * (gy - 0.12) * z2
    ax.streamplot(gx, gy, U, V, density=0.95, color=pal["connector"], linewidth=0.55, arrowsize=0.55, minlength=0.35)

    # Geodesic optimal trajectory with subtle glow & waypoints
    t = np.linspace(-1.25, 1.12, 100)
    ty = -0.15 + 0.27 * (t + 1.25) / 2.37 + 0.24 * np.sin((t + 1.25) * 1.32)
    ax.plot(t, ty, color="#FFFFFF", lw=3.0, alpha=0.85, zorder=6)
    ax.plot(t, ty, color=a["stroke"], lw=1.7, zorder=7)
    ax.scatter([-1.25], [ty[0]], s=26, facecolor="#FFFFFF", edgecolor=pal["ink"], lw=1.3, zorder=8)
    ax.scatter([1.12], [ty[-1]], s=34, facecolor=a["fill"], edgecolor=a["stroke"], lw=1.5, zorder=8)

    ax.text(-1.25, -1.08, params.get("left_label", r"$p_0(z)$"), fontsize=7.5, color=pal["muted_ink"], ha="center")
    ax.text(1.12, -1.08, params.get("right_label", r"$p_1(z)$"), fontsize=7.5, fontweight="bold", color=p["text"], ha="center")
    ax.set_xlim(-2.55, 2.55)
    ax.set_ylim(-1.35, 1.35)


def _draw_gaussian_3d_field(ax, pal: Dict[str, Any], params: Dict[str, Any]):
    """True isometric 3D spatial wireframe + 320-pt multi-modal Gaussian point cloud + ellipsoids."""
    p = pal["roles"]["primary"]
    s = pal["roles"]["stone"]
    a = pal["roles"]["accent"]
    rng = np.random.default_rng(7)

    # Isometric 3D -> 2D projector
    def proj(x, y, z):
        px = (x - y) * 0.866
        py = (x + y) * 0.42 + z * 0.92
        return px, py

    # Crisp wireframe bounding box [-1, 1]^3
    corners = [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
               (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
    edges = [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]
    # Subtle floor grid
    for g in np.linspace(-1, 1, 5):
        p1, p2 = proj(g, -1, -1), proj(g, 1, -1)
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=pal["stage_border"], lw=0.4, alpha=0.55)
        p3, p4 = proj(-1, g, -1), proj(1, g, -1)
        ax.plot([p3[0], p4[0]], [p3[1], p4[1]], color=pal["stage_border"], lw=0.4, alpha=0.55)

    for i, j in edges:
        x1, y1 = proj(*corners[i])
        x2, y2 = proj(*corners[j])
        is_back = (i in (2,) or j in (2,)) and not (i == 6 or j == 6)
        ax.plot([x1, x2], [y1, y2], color=pal["stage_border"], lw=0.65, ls="--" if is_back else "-", alpha=0.7)

    # 3D Multi-modal Gaussian point clouds (320 points, depth-sorted)
    clouds = [
        (np.array([-0.25, -0.15, 0.10]), np.diag([0.28, 0.22, 0.25]), 160, p["stroke"]),
        (np.array([0.38, 0.28, 0.35]), np.diag([0.20, 0.24, 0.18]), 100, a["stroke"]),
        (np.array([0.15, -0.45, -0.30]), np.diag([0.24, 0.18, 0.16]), 70, s["stroke"]),
    ]
    all_pts = []
    for mu, cov, n_pts, col in clouds:
        pts = rng.multivariate_normal(mu, cov * 0.25, size=n_pts)
        pts = np.clip(pts, -0.95, 0.95)
        for pt in pts:
            px, py = proj(*pt)
            depth = pt[0] + pt[1] - pt[2]
            all_pts.append((depth, px, py, col))
    all_pts.sort(key=lambda t: t[0])

    for depth, px, py, col in all_pts:
        alpha = 0.25 + 0.55 * max(0.0, min(1.0, (depth + 2.0) / 4.0))
        ax.scatter([px], [py], s=4.5, color=col, alpha=alpha, edgecolors="none", zorder=4)

    # Smooth translucent 2-sigma covariance rings around the two dominant modes
    th = np.linspace(0, 2 * math.pi, 72)
    for mu, rad, col, fill_c in [
        ((-0.25, -0.15, 0.10), (0.48, 0.42, 0.44), p["stroke"], p["token"]),
        ((0.38, 0.28, 0.35), (0.36, 0.38, 0.32), a["stroke"], a["token"]),
    ]:
        # XY ring & XZ ring
        rx, ry = proj(mu[0] + rad[0] * np.cos(th), mu[1] + rad[1] * np.sin(th), np.full_like(th, mu[2]))
        ax.fill(rx, ry, color=fill_c, alpha=0.22, zorder=5)
        ax.plot(rx, ry, color=col, lw=0.85, alpha=0.85, zorder=6)
        rx2, ry2 = proj(mu[0] + rad[0] * np.cos(th), np.full_like(th, mu[1]), mu[2] + rad[2] * np.sin(th))
        ax.plot(rx2, ry2, color=col, lw=0.65, ls="--", alpha=0.65, zorder=6)

    # Coordinate triad in bottom-left corner
    ox, oy = -1.65, -1.05
    for dx, dy, lbl, col in [(0.42, -0.18, "x", p["stroke"]), (-0.38, -0.18, "y", s["stroke"]), (0.0, 0.46, "z", a["stroke"])]:
        ax.annotate("", xy=(ox + dx, oy + dy), xytext=(ox, oy),
                    arrowprops=dict(arrowstyle="-|>,head_width=0.14,head_length=0.24", color=col, lw=0.9))
        ax.text(ox + dx * 1.25, oy + dy * 1.25, lbl, fontsize=6.8, fontweight="bold", color=col, ha="center", va="center")

    ax.set_xlim(-2.25, 2.05)
    ax.set_ylim(-1.48, 1.58)


def _draw_attention_heatmap(ax, pal: Dict[str, Any], params: Dict[str, Any]):
    """High-density 12x12 structured attention heatmap + marginal Top-K activation bar profile."""
    p = pal["roles"]["primary"]
    s = pal["roles"]["stone"]
    a = pal["roles"]["accent"]
    rng = np.random.default_rng(11)

    N = 12
    # Structured causal + diagonal + sparse key-column attention matrix
    M = np.zeros((N, N))
    key_cols = [1, 4, 8]
    for r in range(N):
        for c in range(r + 1):
            base = 0.08 + 0.14 * rng.random()
            diag = 0.55 * math.exp(-0.5 * ((r - c) / 1.1) ** 2)
            key_boost = 0.48 if c in key_cols else 0.0
            M[r, c] = base + diag + key_boost
        row_sum = M[r].sum()
        if row_sum > 0:
            M[r] = M[r] / row_sum
    # Normalize each row by its own max so all 12 rows show crisp causal + Top-K contrast
    M_vis = np.zeros_like(M)
    for r in range(N):
        rmax = M[r].max()
        if rmax > 1e-6:
            M_vis[r] = (M[r] / rmax) ** 0.85

    cmap = _make_cmap(["#FFFFFF", pal["stage_bg"], p["token"], p["stroke"]])
    # Draw crisp 12x12 cells in [14..78, 4..36]
    x0, y0, gw, gh = 18.0, 4.0, 64.0, 32.0
    cw, ch = gw / N, gh / N
    for r in range(N):
        for c in range(N):
            val = M_vis[r, c]
            col = "#FAF9F6" if c > r else cmap(val)
            ax.add_patch(Rectangle((x0 + c * cw, y0 + (N - 1 - r) * ch), cw - 0.35, ch - 0.35,
                                   facecolor=col, edgecolor=pal["stage_border"], lw=0.22))

    # Highlight Top-K salient columns with accent frame
    for kc in key_cols:
        ax.add_patch(Rectangle((x0 + kc * cw - 0.15, y0 - 0.15), cw, gh + 0.3,
                               facecolor="none", edgecolor=a["stroke"], lw=0.85, zorder=5))

    # Marginal Top-K pooled importance bars right above matrix
    col_imp = M.sum(axis=0)
    col_imp = col_imp / max(1e-6, col_imp.max())
    by0 = y0 + gh + 1.8
    for c in range(N):
        bh = max(0.8, col_imp[c] * 9.5)
        is_k = c in key_cols
        ax.add_patch(FancyBboxPatch((x0 + c * cw + 0.4, by0), cw - 1.1, bh,
                                    boxstyle="round,pad=0,rounding_size=0.4",
                                    facecolor=a["stroke"] if is_k else p["token"],
                                    edgecolor="none", alpha=0.88 if is_k else 0.72))

    ax.text(x0 - 2.5, y0 + gh / 2.0, "Queries", fontsize=6.8, color=pal["muted_ink"], ha="right", va="center", rotation=90)
    ax.text(x0 + gw / 2.0, 1.0, "Keys (Causal + Top-K Salient Columns)", fontsize=6.8, color=pal["muted_ink"], ha="center", va="center")
    ax.set_xlim(4, 92)
    ax.set_ylim(-1.5, 49.5)


def _draw_denoising_field(ax, pal: Dict[str, Any], params: Dict[str, Any]):
    """High-res 20x20 spatial density denoising evolution + smooth multi-DOF action spline ribbon."""
    p = pal["roles"]["primary"]
    s = pal["roles"]["stone"]
    a = pal["roles"]["accent"]
    rng = np.random.default_rng(23)

    # Target structured 20x20 multimodal density
    gy, gx = np.meshgrid(np.linspace(-1.5, 1.5, 20), np.linspace(-1.5, 1.5, 20))
    clean = (
        0.95 * np.exp(-((gx - 0.42) ** 2 + (gy - 0.32) ** 2) / 0.24)
        + 0.75 * np.exp(-((gx + 0.50) ** 2 + (gy + 0.38) ** 2) / 0.30)
    )
    noise = rng.normal(0.42, 0.24, size=(20, 20))
    noise = np.clip(noise, 0.0, 1.0)

    cmap = _make_cmap([pal["stage_bg"], s["fill"], p["token"], p["stroke"]])
    stages = [
        (3.0, 0.92 * noise + 0.08 * clean, r"$x_T$ (Noise)"),
        (27.5, 0.42 * noise + 0.58 * clean, r"$x_t$ (Score)"),
        (52.0, 0.05 * noise + 0.95 * clean, r"$x_0$ (Latent)"),
    ]
    box_w, box_h = 19.5, 29.0
    for idx, (x0, field, lbl) in enumerate(stages):
        ax.imshow(field, extent=(x0, x0 + box_w, 12.5, 12.5 + box_h), origin="lower",
                  cmap=cmap, interpolation="bilinear", aspect="auto", zorder=2)
        # Overlay subtle contour lines on stage 1 & 2
        if idx >= 1:
            xs_c = np.linspace(x0, x0 + box_w, 20)
            ys_c = np.linspace(12.5, 12.5 + box_h, 20)
            ax.contour(xs_c, ys_c, field, levels=[0.35, 0.60, 0.82], colors=["#FFFFFF"], linewidths=0.5, alpha=0.65, zorder=3)
        ax.add_patch(Rectangle((x0, 12.5), box_w, box_h, facecolor="none",
                               edgecolor=p["stroke"] if idx == 2 else pal["stage_border"], lw=0.85, zorder=4))
        ax.text(x0 + box_w / 2.0, 5.5, lbl, fontsize=6.9, color=p["text"] if idx == 2 else pal["muted_ink"], ha="center", va="center")
        ax.annotate("", xy=(x0 + box_w + 4.3, 27.0), xytext=(x0 + box_w + 0.7, 27.0),
                    arrowprops=dict(arrowstyle="-|>,head_width=0.16,head_length=0.26", color=pal["connector"], lw=0.95))

    # Right panel: smooth multi-DOF continuous action trajectories with uncertainty corridor
    rx0, rw = 76.5, 21.0
    ax.add_patch(FancyBboxPatch((rx0, 12.5), rw, box_h, boxstyle="round,pad=0,rounding_size=1.2",
                                facecolor="#FFFFFF", edgecolor=s["stroke"], lw=0.85, zorder=2))
    tx = np.linspace(rx0 + 1.5, rx0 + rw - 1.5, 80)
    u = np.linspace(0, 1, 80)
    y_a = 27.0 + 7.2 * np.sin(u * 4.8) * np.exp(-0.4 * u)
    y_b = 26.5 + 5.0 * np.cos(u * 3.9 + 0.4) * (1 - 0.25 * u)
    ax.fill_between(tx, y_a - 2.3, y_a + 2.3, color=p["token"], alpha=0.38, lw=0, zorder=3)
    ax.plot(tx, y_b, color=s["stroke"], lw=1.0, ls="--", alpha=0.8, zorder=4)
    ax.plot(tx, y_a, color=p["stroke"], lw=1.6, zorder=5)
    ax.scatter(tx[::18], y_a[::18], s=9, color=a["stroke"], zorder=6)
    ax.text(rx0 + rw / 2.0, 5.5, "Action Chunk", fontsize=6.9, fontweight="bold", color=s["text"], ha="center", va="center")
    ax.set_xlim(1, 99)
    ax.set_ylim(1, 46)


def _draw_trajectory_bundle(ax, pal: Dict[str, Any], params: Dict[str, Any]):
    """Dense 30-sample Monte Carlo candidate trajectory bundle + uncertainty ellipses + optimal spline."""
    p = pal["roles"]["primary"]
    s = pal["roles"]["stone"]
    a = pal["roles"]["accent"]
    rng = np.random.default_rng(19)

    t = np.linspace(0, 1, 120)
    x = 8 + 82 * t
    y_opt = 20 + 13.5 * np.sin(t * 2.85) + 5.5 * t

    # 28 smooth Monte Carlo candidate rollouts
    for k in range(28):
        drift = rng.normal(-4.5, 6.2)
        wave = rng.normal(0.0, 3.2)
        phase = rng.uniform(-0.8, 0.8)
        yk = y_opt + (drift * (t ** 1.15) + wave * np.sin(t * 4.2 + phase) * t)
        dist = abs(drift) / 14.0
        alpha = max(0.10, 0.34 - 0.18 * dist)
        ax.plot(x, yk, color=s["stroke"], lw=0.65, alpha=alpha, zorder=2)

    # Continuous 1-sigma & 2-sigma uncertainty ribbons
    sig = 1.1 + 3.6 * np.sin(t * math.pi) * (0.5 + 0.5 * t)
    ax.fill_between(x, y_opt - 1.6 * sig, y_opt + 1.6 * sig, color=p["token"], alpha=0.22, lw=0, zorder=3)
    ax.fill_between(x, y_opt - 0.8 * sig, y_opt + 0.8 * sig, color=p["token"], alpha=0.45, lw=0, zorder=4)

    # Optimal geodesic spline
    ax.plot(x, y_opt, color="#FFFFFF", lw=3.0, alpha=0.85, zorder=5)
    ax.plot(x, y_opt, color=p["stroke"], lw=1.8, zorder=6)

    # Uncertainty covariance ellipses at 2 intermediate keyframes
    for idx in (42, 82):
        ax.add_patch(Ellipse((x[idx], y_opt[idx]), 7.0, sig[idx] * 2.1, angle=14 if idx == 42 else -18,
                             facecolor=p["fill"], edgecolor=p["stroke"], lw=0.7, ls="--", alpha=0.75, zorder=7))
        ax.scatter([x[idx]], [y_opt[idx]], s=14, color=p["stroke"], zorder=8)

    ax.scatter([x[0]], [y_opt[0]], s=30, facecolor="#FFFFFF", edgecolor=pal["ink"], lw=1.4, zorder=9)
    ax.scatter([x[-1]], [y_opt[-1]], s=42, facecolor=a["fill"], edgecolor=a["stroke"], lw=1.5, zorder=9)
    ax.text(x[0], y_opt[0] - 8.0, params.get("start_label", r"$s_0$"), fontsize=7.5, color=pal["muted_ink"], ha="center")
    ax.text(x[-1], y_opt[-1] + 7.2, params.get("goal_label", r"$s_T^*$ (Optimal)"), fontsize=7.2, fontweight="bold", color=a["text"], ha="center")
    ax.set_xlim(2, 98)
    ax.set_ylim(2, 48)


def _draw_spectral_surface(ax, pal: Dict[str, Any], params: Dict[str, Any]):
    """Stacked multi-band spectral density ridge plot with crisp low/high frequency cutoff."""
    p = pal["roles"]["primary"]
    s = pal["roles"]["stone"]
    a = pal["roles"]["accent"]

    f = np.linspace(0, 10, 260)
    # 5 stacked ridge slices representing temporal/layer spectral evolution
    baselines = [7, 14, 21, 28, 35]
    for i, b in enumerate(baselines):
        shift = 0.25 * i
        low_peak = (7.2 - 0.5 * i) * np.exp(-0.5 * ((f - (2.2 + shift)) / 0.95) ** 2)
        mid_peak = (3.8 + 0.4 * i) * np.exp(-0.5 * ((f - (5.1 - 0.15 * i)) / 0.85) ** 2)
        hi_ripple = (1.6 + 0.15 * i) * np.exp(-0.5 * ((f - 8.0) / 0.7) ** 2) * (1 + 0.2 * np.sin(f * 5))
        y = b + low_peak + mid_peak + hi_ripple
        col_fill = p["token"] if i >= 3 else s["token"]
        col_line = p["stroke"] if i >= 3 else s["stroke"]
        ax.fill_between(f, b, y, color=col_fill, alpha=0.45, lw=0, zorder=2 + i)
        ax.plot(f, y, color=col_line, lw=0.95, zorder=3 + i)
        ax.plot([0, 10], [b, b], color=pal["stage_border"], lw=0.35, alpha=0.5, zorder=2 + i)

    # Cutoff vertical filter marker
    ax.axvline(6.3, ymin=0.10, ymax=0.92, color=a["stroke"], lw=1.0, ls="--", zorder=12)
    ax.axvspan(6.3, 10.0, ymin=0.10, ymax=0.92, color=a["fill"], alpha=0.35, zorder=1)
    ax.text(3.1, 2.0, "Low-Freq Dynamics", fontsize=7.0, fontweight="bold", color=p["text"], ha="center")
    ax.text(8.15, 2.0, "Filtered", fontsize=6.8, color=a["text"], ha="center")
    ax.set_xlim(-0.3, 10.3)
    ax.set_ylim(-1, 47)


def _draw_feature_tensor(ax, pal: Dict[str, Any], params: Dict[str, Any]):
    """Isometric multi-layer feature pyramid with spatial activation heat patches."""
    p = pal["roles"]["primary"]
    s = pal["roles"]["stone"]
    a = pal["roles"]["accent"]

    # 5 isometric planes shrinking slightly (feature pyramid / multi-scale latent stack)
    planes = [
        (10, 9, 26, 28, s, 0.25),
        (21, 11, 25, 26, s, 0.40),
        (33, 13, 24, 24, p, 0.55),
        (45, 15, 23, 22, p, 0.72),
        (58, 17, 22, 20, a, 0.90),
    ]
    for idx, (x, y, w, h, rc, intensity) in enumerate(planes):
        skew = 5.0
        pts = [(x, y), (x + w, y + skew), (x + w, y + h + skew), (x, y + h)]
        ax.add_patch(Polygon(pts, closed=True, facecolor="#FFFFFF", edgecolor="none", alpha=0.92, zorder=2 + idx * 3))
        ax.add_patch(Polygon(pts, closed=True, facecolor=rc["fill"], edgecolor=rc["stroke"], lw=0.95, alpha=0.88, zorder=3 + idx * 3))

        # Fine internal 4x4 grid + subtle activation hotspot cells
        for r in range(4):
            for c in range(4):
                u0, u1 = c / 4.0, (c + 1) / 4.0
                v0, v1 = r / 4.0, (r + 1) / 4.0
                cpts = [
                    (x + u0 * w, y + u0 * skew + v0 * h),
                    (x + u1 * w, y + u1 * skew + v0 * h),
                    (x + u1 * w, y + u1 * skew + v1 * h),
                    (x + u0 * w, y + u0 * skew + v1 * h),
                ]
                dist = math.hypot((c - 2.1), (r - 1.8))
                act = max(0.0, 1.0 - dist / 2.2) * intensity
                if act > 0.15:
                    ax.add_patch(Polygon(cpts, closed=True, facecolor=rc["stroke"], edgecolor="none", alpha=act * 0.48, zorder=4 + idx * 3))
        for k in (1, 2, 3):
            uk = k / 4.0
            ax.plot([x + uk * w, x + uk * w], [y + uk * skew, y + uk * skew + h], color=rc["stroke"], lw=0.35, alpha=0.45, zorder=5 + idx * 3)
            ax.plot([x, x + w], [y + uk * h, y + skew + uk * h], color=rc["stroke"], lw=0.35, alpha=0.45, zorder=5 + idx * 3)

    ax.text(28, 3.2, r"Multi-Scale Depth ($C_1 \rightarrow C_L$)", fontsize=7.0, color=pal["muted_ink"], ha="center")
    ax.text(87, 30, r"$H \times W$", fontsize=7.2, fontweight="bold", color=a["text"], ha="center")
    ax.set_xlim(4, 96)
    ax.set_ylim(0, 48)


def _draw_distribution_shift(ax, pal: Dict[str, Any], params: Dict[str, Any]):
    """High-craft overlapping KDE distributions with KL-overlap shading, quantiles & rug ticks."""
    p = pal["roles"]["primary"]
    s = pal["roles"]["stone"]
    a = pal["roles"]["accent"]
    rng = np.random.default_rng(5)

    x = np.linspace(4, 96, 300)
    y_prior = 10 + 18 * np.exp(-0.5 * ((x - 32) / 11.5) ** 2) + 8 * np.exp(-0.5 * ((x - 52) / 9.0) ** 2)
    y_post = 10 + 31 * np.exp(-0.5 * ((x - 67) / 8.2) ** 2)
    y_overlap = np.minimum(y_prior, y_post)

    ax.plot([4, 96], [10, 10], color=pal["stage_border"], lw=0.85)
    ax.fill_between(x, 10, y_prior, color=s["token"], alpha=0.42, lw=0)
    ax.plot(x, y_prior, color=s["stroke"], lw=1.2, ls="--")

    ax.fill_between(x, 10, y_post, color=p["token"], alpha=0.52, lw=0)
    ax.plot(x, y_post, color=p["stroke"], lw=1.7)

    # Shaded overlap band
    ax.fill_between(x, 10, y_overlap, color=a["token"], alpha=0.45, lw=0, hatch="///", edgecolor=a["stroke"])

    # Delicate rug plot samples along baseline
    rug_prior = np.clip(rng.normal(35, 11, 22), 8, 88)
    rug_post = np.clip(rng.normal(67, 7.5, 22), 12, 92)
    for rx in rug_prior:
        ax.plot([rx, rx], [10, 8.2], color=s["stroke"], lw=0.55, alpha=0.7)
    for rx in rug_post:
        ax.plot([rx, rx], [10, 7.6], color=p["stroke"], lw=0.65, alpha=0.85)

    # Mean markers & KL arrow
    ax.plot([36, 36], [10, 27], color=s["stroke"], lw=0.75, ls=":")
    ax.plot([67, 67], [10, 41], color=p["stroke"], lw=0.85, ls=":")
    ax.annotate("", xy=(65.5, 37.5), xytext=(37.5, 28.5),
                arrowprops=dict(arrowstyle="-|>,head_width=0.18,head_length=0.30", color=a["stroke"], lw=1.2))
    ax.text(51.5, 36.2, r"$D_{\mathrm{KL}}$", fontsize=7.6, fontweight="bold", color=a["text"], ha="center")
    ax.text(32, 3.0, params.get("left_label", "Prior Policy"), fontsize=7.1, color=s["text"], ha="center")
    ax.text(68, 3.0, params.get("right_label", "Aligned Posterior"), fontsize=7.1, fontweight="bold", color=p["text"], ha="center")
    ax.set_xlim(2, 98)
    ax.set_ylim(0, 47)


MOTIF_REGISTRY = {
    "manifold_flow": _draw_manifold_flow,
    "gaussian_3d_field": _draw_gaussian_3d_field,
    "attention_heatmap": _draw_attention_heatmap,
    "denoising_field": _draw_denoising_field,
    "trajectory_bundle": _draw_trajectory_bundle,
    "spectral_surface": _draw_spectral_surface,
    "feature_tensor": _draw_feature_tensor,
    "distribution_shift": _draw_distribution_shift,
}


def render_motif(
    motif: str,
    out_png: str | Path,
    out_svg: Optional[str | Path] = None,
    palette_name: str = "earth_sage_sand",
    palette_override: Optional[Dict[str, Any]] = None,
    width_pt: float = 200.0,
    height_pt: float = 105.0,
    params: Optional[Dict[str, Any]] = None,
    dpi: int = 600,
) -> Dict[str, Any]:
    resolved = MOTIF_ALIASES.get(motif, motif)
    if resolved not in MOTIF_REGISTRY:
        raise ValueError(f"Unknown motif '{motif}'. Available: {sorted(MOTIF_REGISTRY)}")
    pal = load_palette(palette_name, palette_override=palette_override)
    plt.rcParams["font.sans-serif"] = ["Arial", "DejaVu Sans"]
    plt.rcParams["mathtext.fontset"] = "stix"

    fig = plt.figure(figsize=(width_pt / 72.0, height_pt / 72.0), dpi=dpi)
    ax = fig.add_axes([0.02, 0.03, 0.96, 0.94])
    ax.axis("off")
    fig.patch.set_alpha(0.0)
    ax.patch.set_alpha(0.0)

    MOTIF_REGISTRY[resolved](ax, pal, params or {})

    out_p = Path(out_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_p, dpi=dpi, transparent=True)
    svg_path = None
    if out_svg:
        out_s = Path(out_svg)
        out_s.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out_s, transparent=True)
        svg_path = str(out_s)
    plt.close(fig)
    return {"motif": resolved, "png": str(out_p), "svg": svg_path, "width_pt": width_pt, "height_pt": height_pt}


# ============================================================================
# TIER 1: Real Visuals Compositor (Filmstrip & Ghost Motion Trail Overlay)
# ============================================================================

def compose_filmstrip(
    image_paths: List[Path],
    out_png: Path,
    labels: Optional[List[str]] = None,
    cell_h: int = 260,
    gap: int = 18,
    palette_name: str = "earth_sage_sand",
) -> str:
    """Compose real video/rollout frames into a crisp equal-height contact strip with hairline frames."""
    pal = load_palette(palette_name)
    imgs = []
    for p in image_paths:
        im = Image.open(p).convert("RGB")
        aspect = im.width / max(1, im.height)
        tw = max(40, int(round(cell_h * aspect)))
        imgs.append(im.resize((tw, cell_h), Image.Resampling.LANCZOS))

    pad = 8
    label_h = 34 if labels else 0
    total_w = sum(im.width for im in imgs) + gap * (len(imgs) - 1) + 2 * pad
    total_h = cell_h + label_h + 2 * pad
    canvas = Image.new("RGBA", (total_w, total_h), (255, 255, 255, 0))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 20)
    except Exception:
        font = ImageFont.load_default()

    border_rgb = tuple(int(pal["stage_border"].lstrip("#")[i:i+2], 16) for i in (0, 2, 4))
    ink_rgb = tuple(int(pal["ink"].lstrip("#")[i:i+2], 16) for i in (0, 2, 4))

    x = pad
    for i, im in enumerate(imgs):
        canvas.paste(im, (x, pad))
        draw.rectangle([x, pad, x + im.width - 1, pad + cell_h - 1], outline=border_rgb + (255,), width=2)
        if labels and i < len(labels):
            draw.text((x + im.width // 2, pad + cell_h + label_h // 2 + 2), labels[i], fill=ink_rgb + (255,), font=font, anchor="mm")
        if i < len(imgs) - 1:
            # Tiny subtle directional arrow in the gap
            ax0 = x + im.width + 3
            ax1 = x + im.width + gap - 4
            ay = pad + cell_h // 2
            draw.line([(ax0, ay), (ax1, ay)], fill=border_rgb + (255,), width=2)
            draw.polygon([(ax1, ay), (ax1 - 6, ay - 4), (ax1 - 6, ay + 4)], fill=border_rgb + (255,))
        x += im.width + gap

    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png)
    return str(out_png)


def compose_ghost_overlay(
    image_paths: List[Path],
    out_png: Path,
    weights: Optional[List[float]] = None,
) -> str:
    """Blend camera-registered sequential rollout frames into a clean ghosted-motion trajectory image.

    Static background remains crisp while moving robot/object leaves progressive translucent trails
    (final frame rendered sharpest on top, matching ReIF & FIGURE-15 visual craft).
    """
    if len(image_paths) < 2:
        raise ValueError("ghost_overlay requires at least 2 camera-registered frames.")
    base_im = Image.open(image_paths[0]).convert("RGB")
    w, h = base_im.size
    frames = [np.asarray(Image.open(p).convert("RGB").resize((w, h), Image.Resampling.LANCZOS), dtype=np.float32) for p in image_paths]

    # Estimate clean static background via pixel-wise median
    bg = np.median(np.stack(frames, axis=0), axis=0)
    out = bg.copy()
    n = len(frames)
    if weights is None:
        weights = np.linspace(0.28, 0.96, n).tolist()

    for fr, alpha_max in zip(frames, weights):
        diff = np.linalg.norm(fr - bg, axis=2)
        # Soft foreground motion mask
        mask = np.clip((diff - 18.0) / 42.0, 0.0, 1.0)[:, :, None] * float(alpha_max)
        out = out * (1.0 - mask) + fr * mask

    out_img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGB")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    out_img.save(out_png)
    return str(out_png)


def render_catalog_preview(out_png: Path, palette_name: str = "earth_sage_sand"):
    pal = load_palette(palette_name)
    plt.rcParams["font.sans-serif"] = ["Arial", "DejaVu Sans"]
    plt.rcParams["mathtext.fontset"] = "stix"

    fig, axes = plt.subplots(2, 4, figsize=(13.6, 6.2), dpi=200)
    fig.patch.set_facecolor("#FFFFFF")
    plt.subplots_adjust(left=0.02, right=0.98, top=0.88, bottom=0.04, wspace=0.08, hspace=0.22)
    fig.suptitle(f"CCFA Tier-2 Scientific Vector Visuals ({palette_name}) — High-Density Math/Physics SVG Engine", fontsize=12.5, fontweight="bold", color=pal["ink"], y=0.96)

    for ax, name in zip(axes.flat, ALL_MOTIFS):
        ax.set_facecolor(pal["stage_bg"])
        MOTIF_REGISTRY[name](ax, pal, {})
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_color(pal["stage_border"])
            sp.set_linewidth(0.85)
        ax.set_title(name, fontsize=9.5, fontweight="bold", color=pal["ink"], pad=6)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=200, facecolor="#FFFFFF")
    plt.close(fig)
    print(f"Saved publication-grade scientific SVG catalog: {out_png}")


def main():
    parser = argparse.ArgumentParser(description="Publication-grade scientific SVG engine & real-frame compositor.")
    sub = parser.add_subparsers(dest="cmd")

    p_m = sub.add_parser("motif", help="Render a high-density mathematical/physical scientific SVG + 600 DPI PNG")
    p_m.add_argument("--name", required=True, choices=ALL_MOTIFS + list(MOTIF_ALIASES.keys()))
    p_m.add_argument("--out-png", required=True)
    p_m.add_argument("--out-svg", default=None)
    p_m.add_argument("--palette", default="earth_sage_sand")
    p_m.add_argument("--palette-file", default=None)
    p_m.add_argument("--width-pt", type=float, default=200.0)
    p_m.add_argument("--height-pt", type=float, default=105.0)

    p_c = sub.add_parser("catalog", help="Render all 8 publication-grade motifs into a preview sheet")
    p_c.add_argument("--out", required=True)
    p_c.add_argument("--palette", default="earth_sage_sand")

    p_f = sub.add_parser("filmstrip", help="Compose real sequential frames into a crisp equal-height contact strip")
    p_f.add_argument("--images", nargs="+", required=True)
    p_f.add_argument("--labels", default=None, help="Comma-separated labels")
    p_f.add_argument("--out", required=True)
    p_f.add_argument("--palette", default="earth_sage_sand")

    p_g = sub.add_parser("ghost-overlay", help="Composite camera-registered real frames into a ghosted motion trajectory")
    p_g.add_argument("--images", nargs="+", required=True)
    p_g.add_argument("--out", required=True)

    args = parser.parse_args()
    if args.cmd == "catalog":
        render_catalog_preview(Path(args.out), palette_name=args.palette)
    elif args.cmd == "motif":
        pal_ov = json.loads(Path(args.palette_file).read_text(encoding="utf-8")) if args.palette_file else None
        res = render_motif(args.name, args.out_png, out_svg=args.out_svg, palette_name=args.palette, palette_override=pal_ov, width_pt=args.width_pt, height_pt=args.height_pt)
        print(json.dumps(res, ensure_ascii=False))
    elif args.cmd == "filmstrip":
        lbls = [s.strip() for s in args.labels.split(",")] if args.labels else None
        out = compose_filmstrip([Path(p) for p in args.images], Path(args.out), labels=lbls, palette_name=args.palette)
        print(f"Composed real filmstrip: {out}")
    elif args.cmd == "ghost-overlay":
        out = compose_ghost_overlay([Path(p) for p in args.images], Path(args.out))
        print(f"Composed ghost motion overlay: {out}")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
