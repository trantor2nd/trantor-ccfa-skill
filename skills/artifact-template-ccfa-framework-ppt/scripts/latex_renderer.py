#!/usr/bin/env python3
"""Render LaTeX math expressions to crisp transparent high-DPI PNGs for PPTX embedding.

Supports:
  - matplotlib mathtext (fast, zero external dependency, STIX / Computer Modern fonts)
  - pdflatex + pdftoppm (automatic fallback for complex LaTeX like \\begin{cases}, \\text, \\mathbb, aligned)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Tuple

import numpy as np
from PIL import Image

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


COMPLEX_TEX_MARKERS = (
    r"\begin{",
    r"\end{",
    r"\mathbb",
    r"\text{",
    r"\textbf{",
    r"\xrightarrow",
    r"\underbrace",
    r"\overbrace",
    r"\displaystyle",
    r"\\",
)


def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    h = hex_color.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _crop_transparent(img: Image.Image, pad_px: int = 4) -> Image.Image:
    rgba = img.convert("RGBA")
    arr = np.asarray(rgba)
    alpha = arr[:, :, 3]
    ys, xs = np.where(alpha > 8)
    if len(xs) == 0 or len(ys) == 0:
        return rgba
    x0 = max(0, int(xs.min()) - pad_px)
    y0 = max(0, int(ys.min()) - pad_px)
    x1 = min(rgba.width, int(xs.max()) + 1 + pad_px)
    y1 = min(rgba.height, int(ys.max()) + 1 + pad_px)
    return rgba.crop((x0, y0, x1, y1))


def _render_matplotlib(
    expr: str,
    out_path: Path,
    fontsize: float = 13.0,
    color: str = "#000000",
    dpi: int = 600,
    fontset: str = "stix",
) -> Tuple[float, float]:
    clean = expr.strip()
    if not (clean.startswith("$") and clean.endswith("$")):
        clean = f"${clean}$"

    plt.rcParams["mathtext.fontset"] = fontset
    plt.rcParams["font.family"] = "STIXGeneral" if fontset == "stix" else "DejaVu Serif"

    fig = plt.figure(figsize=(8, 2), dpi=dpi)
    fig.patch.set_alpha(0.0)
    txt = fig.text(0.02, 0.5, clean, fontsize=fontsize, color=color, va="center", ha="left")
    fig.canvas.draw()

    buf = np.asarray(fig.canvas.buffer_rgba())
    im = Image.fromarray(buf, mode="RGBA")
    plt.close(fig)

    cropped = _crop_transparent(im, pad_px=max(4, dpi // 120))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cropped.save(out_path, dpi=(dpi, dpi))

    width_pt = cropped.width * 72.0 / dpi
    height_pt = cropped.height * 72.0 / dpi
    return round(width_pt, 2), round(height_pt, 2)


def _render_pdflatex(
    expr: str,
    out_path: Path,
    fontsize: float = 13.0,
    color: str = "#000000",
    dpi: int = 600,
) -> Tuple[float, float]:
    pdflatex = shutil.which("pdflatex")
    pdftoppm = shutil.which("pdftoppm")
    if not pdflatex or not pdftoppm:
        raise RuntimeError("pdflatex or pdftoppm not found on PATH")

    clean = expr.strip()
    if clean.startswith("$") and clean.endswith("$"):
        clean = clean[1:-1]

    r, g, b = hex_to_rgb(color)
    tex_src = rf"""\documentclass[border=2pt,12pt]{{standalone}}
\usepackage{{amsmath,amssymb,amsfonts,bm}}
\usepackage{{xcolor}}
\definecolor{{ink}}{{RGB}}{{{r},{g},{b}}}
\begin{{document}}
\color{{ink}}
$\displaystyle {clean}$
\end{{document}}
"""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        tex_file = tmp_dir / "eq.tex"
        tex_file.write_text(tex_src, encoding="utf-8")
        proc = subprocess.run(
            [pdflatex, "-interaction=nonstopmode", "-halt-on-error", "eq.tex"],
            cwd=tmp_dir,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"pdflatex failed: {proc.stdout[-400:]}")
        pdf_file = tmp_dir / "eq.pdf"
        png_prefix = tmp_dir / "eq"
        subprocess.run(
            [pdftoppm, "-png", "-r", str(dpi), "-singlefile", str(pdf_file), str(png_prefix)],
            cwd=tmp_dir,
            check=True,
            capture_output=True,
            timeout=30,
        )
        raw = Image.open(tmp_dir / "eq.png").convert("RGBA")
        # Convert white background to transparent while preserving smooth anti-aliased ink
        arr = np.asarray(raw, dtype=np.float32)
        rgb = arr[:, :, :3]
        # Luminance distance from white determines opacity
        dist = 1.0 - (rgb.min(axis=2) / 255.0)
        alpha = np.clip(dist * 255.0 * 1.15, 0, 255)
        out_arr = np.zeros_like(arr, dtype=np.uint8)
        out_arr[:, :, 0] = r
        out_arr[:, :, 1] = g
        out_arr[:, :, 2] = b
        out_arr[:, :, 3] = alpha.astype(np.uint8)
        im = Image.fromarray(out_arr, mode="RGBA")
        cropped = _crop_transparent(im, pad_px=max(4, dpi // 120))
        # Scale from 12pt LaTeX base to requested fontsize
        scale = fontsize / 12.0
        out_path.parent.mkdir(parents=True, exist_ok=True)
        cropped.save(out_path, dpi=(dpi, dpi))
        width_pt = cropped.width * 72.0 / dpi * scale
        height_pt = cropped.height * 72.0 / dpi * scale
        return round(width_pt, 2), round(height_pt, 2)


def render_latex(
    expr: str,
    out_path: str | Path,
    fontsize: float = 13.0,
    color: str = "#000000",
    dpi: int = 600,
    engine: str = "auto",
) -> Dict[str, object]:
    out = Path(out_path)
    needs_pdflatex = any(m in expr for m in COMPLEX_TEX_MARKERS)
    chosen = engine
    if engine == "auto":
        chosen = "pdflatex" if (needs_pdflatex and shutil.which("pdflatex") and shutil.which("pdftoppm")) else "matplotlib"

    if chosen == "pdflatex":
        try:
            w_pt, h_pt = _render_pdflatex(expr, out, fontsize=fontsize, color=color, dpi=dpi)
            return {"path": str(out), "width_pt": w_pt, "height_pt": h_pt, "engine": "pdflatex", "dpi": dpi}
        except Exception:
            # Graceful fallback to matplotlib
            chosen = "matplotlib"

    w_pt, h_pt = _render_matplotlib(expr, out, fontsize=fontsize, color=color, dpi=dpi)
    return {"path": str(out), "width_pt": w_pt, "height_pt": h_pt, "engine": "matplotlib", "dpi": dpi}


def render_latex_cached(
    expr: str,
    cache_dir: str | Path,
    fontsize: float = 13.0,
    color: str = "#000000",
    dpi: int = 600,
    engine: str = "auto",
) -> Dict[str, object]:
    key = hashlib.sha1(f"{expr}|{fontsize}|{color}|{dpi}|{engine}".encode("utf-8")).hexdigest()[:12]
    out_path = Path(cache_dir) / f"eq_{key}.png"
    return render_latex(expr, out_path, fontsize=fontsize, color=color, dpi=dpi, engine=engine)


def main():
    parser = argparse.ArgumentParser(description="Render LaTeX math expression to crisp transparent PNG.")
    parser.add_argument("--expr", required=True, help="LaTeX expression (with or without $...$)")
    parser.add_argument("--out", required=True, help="Output PNG path")
    parser.add_argument("--fontsize", type=float, default=13.0, help="Target font size in pt")
    parser.add_argument("--color", default="#26303B", help="Ink hex color")
    parser.add_argument("--dpi", type=int, default=600, help="Output DPI")
    parser.add_argument("--engine", choices=["auto", "matplotlib", "pdflatex"], default="auto")
    args = parser.parse_args()

    res = render_latex(args.expr, args.out, fontsize=args.fontsize, color=args.color, dpi=args.dpi, engine=args.engine)
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
