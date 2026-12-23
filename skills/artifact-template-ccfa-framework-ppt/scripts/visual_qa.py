#!/usr/bin/env python3
"""Layout-Agnostic Visual Rendering & Defect-Only QA Tool for CCF-A PPTX Figures (V3).

Works on ANY native .pptx — whether built via bespoke python-pptx + custom SVG/HTML graphics
or via layout_solver.py + build_pptx.py.

Philosophy:
  - Render high-DPI slide-1.png, tight content-1.png, and 180mm print-scale paper-preview-180mm.png
    so the model/author performs real visual critique with their own eyes.
  - Only flag RED for objective defects: severe text clipping/overflow, garish neon/heavy-mud
    color violations, or true overlapping leaf boxes (when optional --layout is supplied).
  - Never reject creative open-canvas, asymmetric, curved, or bespoke compositions with rigid
    template heuristics (whitespace, font counts, badge counts, stage chrome are reported as INFO).
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image
from pptx import Presentation

SCRIPT_DIR = Path(__file__).resolve().parent
RENDER_PS1 = SCRIPT_DIR / "render_reference.ps1"


def render_pptx(pptx_path: Path, out_dir: Path, width_px: int = 2400) -> Dict[str, Any]:
    if out_dir.exists():
        shutil.rmtree(out_dir)

    if sys.platform.startswith("win") and RENDER_PS1.exists():
        cmd = [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(RENDER_PS1),
            "-InputPath",
            str(pptx_path.resolve()),
            "-OutputDirectory",
            str(out_dir.resolve()),
            "-WidthPixels",
            str(width_px),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if proc.returncode == 0 and (out_dir / "slide-1.png").exists():
            return {
                "engine": "powerpoint_com",
                "slide_png": str(out_dir / "slide-1.png"),
                "content_png": str(out_dir / "content-1.png") if (out_dir / "content-1.png").exists() else str(out_dir / "slide-1.png"),
            }

    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    pdftoppm = shutil.which("pdftoppm")
    if soffice and pdftoppm:
        out_dir.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(out_dir), str(pptx_path.resolve())],
            check=True,
            capture_output=True,
            timeout=120,
        )
        pdf_path = out_dir / f"{pptx_path.stem}.pdf"
        subprocess.run(
            [pdftoppm, "-png", "-r", "300", "-singlefile", str(pdf_path), str(out_dir / "slide-1")],
            check=True,
            capture_output=True,
            timeout=120,
        )
        return {"engine": "libreoffice", "slide_png": str(out_dir / "slide-1.png"), "content_png": str(out_dir / "slide-1.png")}

    raise RuntimeError("Neither PowerPoint COM nor LibreOffice+pdftoppm succeeded in rendering the PPTX.")


def make_paper_preview(slide_png: Path, out_path: Path, paper_width_mm: float = 180.0, dpi: int = 150) -> str:
    target_w = int(round(paper_width_mm / 25.4 * dpi))
    im = Image.open(slide_png).convert("RGB")
    target_h = max(1, int(round(im.height * target_w / im.width)))
    resized = im.resize((target_w, target_h), Image.Resampling.LANCZOS)
    resized.save(out_path)
    return str(out_path)


def make_grayscale_audit(slide_png: Path, out_path: Path) -> str:
    """Export perceptual grayscale render to verify Value/Luminance visual hierarchy without color."""
    im = Image.open(slide_png).convert("L")
    im.save(out_path)
    return str(out_path)


def check_typography_and_overflow(pptx_path: Path) -> Dict[str, Any]:
    prs = Presentation(str(pptx_path))
    slide = prs.slides[0]
    slide_w_pt = prs.slide_width / 12700.0
    font_sizes = set()
    hard_issues: List[str] = []
    hints: List[str] = []

    for sh in slide.shapes:
        if not sh.has_text_frame:
            continue
        text = sh.text_frame.text.strip()
        if not text:
            continue
        max_fs = 12.0
        min_fs = 999.0
        heavy_fonts = ("black", "extrabold", "heavy", "impact", "ultra")
        for p in sh.text_frame.paragraphs:
            for r in p.runs:
                if not r.text.strip():
                    continue
                if r.font.size is not None:
                    fs = round(r.font.size.pt, 1)
                    font_sizes.add(fs)
                    max_fs = max(max_fs, fs)
                    min_fs = min(min_fs, fs)
                if r.font.name and any(hf in r.font.name.lower() for hf in heavy_fonts):
                    hard_issues.append(f"Shape '{sh.name}' uses overly heavy font '{r.font.name}'; use standard Regular or single Bold only.")
                try:
                    if r.font.color is not None and r.font.color.type == 1 and r.font.color.rgb is not None:
                        rgb_val = r.font.color.rgb
                        lum = (0.299 * rgb_val[0] + 0.587 * rgb_val[1] + 0.114 * rgb_val[2]) / 255.0
                        # Flag washed-out faded mid-light gray/colored text (excluding pure white on dark fills)
                        if 0.42 < lum < 0.90:
                            hints.append(f"Shape '{sh.name}' has faded/colored text (#{rgb_val}); prefer crisp black (#000000/#111111) on light backgrounds or white on dark fills.")
                except Exception:
                    pass

        # Check readability when scaled to 180mm double-column width (~510pt)
        if min_fs < 999.0:
            scaled_pt = min_fs * (510.0 / max(1.0, slide_w_pt))
            if scaled_pt < 4.5:
                hard_issues.append(f"Shape '{sh.name}' has tiny text ({min_fs}pt -> {scaled_pt:.1f}pt at 180mm print width).")

        # Severe text overflow check
        w_pt = sh.width / 12700.0
        h_pt = sh.height / 12700.0
        ml_pt = (sh.text_frame.margin_left / 12700.0) if sh.text_frame.margin_left else 0.0
        mr_pt = (sh.text_frame.margin_right / 12700.0) if sh.text_frame.margin_right else 0.0
        usable_w = max(8.0, w_pt - ml_pt - mr_pt)
        lines = text.split("\n")
        est_lines = sum(max(1, math.ceil(len(ln) * max_fs * 0.50 / usable_w)) for ln in lines)
        if est_lines * max_fs * 1.18 > h_pt + 9.0 and not sh.name.endswith("_header"):
            hard_issues.append(f"Shape '{sh.name}' text likely clips/overflows (est {est_lines} lines in {h_pt:.1f}pt height).")

    if len(font_sizes) > 6:
        hints.append(f"Detected {len(font_sizes)} distinct font sizes ({sorted(font_sizes)}); consider tightening hierarchy if unintentional.")

    status = "RED" if hard_issues else "GREEN"
    return {
        "check": "Typography & Readability",
        "status": status,
        "distinct_font_sizes_pt": sorted(font_sizes),
        "total_native_shapes": len(slide.shapes),
        "issues": hard_issues,
        "hints": hints,
    }


def check_pixels_and_palette(slide_png: Path, pptx_path: Path) -> Dict[str, Any]:
    """Measure pixel telemetry & enforce only true aesthetic red-lines (no neon, no heavy dark mud)."""
    im = Image.open(slide_png).convert("RGB")
    w, h = im.size
    arr = np.asarray(im, dtype=np.float32) / 255.0

    cmax = arr.max(axis=2)
    cmin = arr.min(axis=2)
    delta = cmax - cmin
    sat = np.where(cmax > 1e-6, delta / np.maximum(cmax, 1e-6), 0.0)
    val = cmax

    # Mask out embedded raster pictures (photos / high-res figures) when auditing diagram colors
    eval_mask = np.ones((h, w), dtype=bool)
    prs = Presentation(str(pptx_path))
    cw_emu = float(prs.slide_width)
    ch_emu = float(prs.slide_height)
    for sh in prs.slides[0].shapes:
        if sh.shape_type == 13:  # MSO_SHAPE_TYPE.PICTURE
            # Exclude large raster photos (> 8% of slide width & height) from diagram saturation gate
            if sh.width > cw_emu * 0.08 and sh.height > ch_emu * 0.08:
                ix0 = max(0, int(sh.left / cw_emu * w))
                iy0 = max(0, int(sh.top / ch_emu * h))
                ix1 = min(w, int((sh.left + sh.width) / cw_emu * w))
                iy1 = min(h, int((sh.top + sh.height) / ch_emu * h))
                eval_mask[iy0:iy1, ix0:ix1] = False

    near_white = (val > 0.985) & (sat < 0.018)
    white_pct = float(near_white.mean()) * 100.0

    non_white = ~near_white
    ys, xs = np.where(non_white)
    if len(xs) > 0:
        margins = {
            "left": round(float(xs.min()) / w * 100.0, 1),
            "right": round(float(w - 1 - xs.max()) / w * 100.0, 1),
            "top": round(float(ys.min()) / h * 100.0, 1),
            "bottom": round(float(h - 1 - ys.max()) / h * 100.0, 1),
        }
    else:
        margins = {"left": 0.0, "right": 0.0, "top": 0.0, "bottom": 0.0}

    sat_eval = sat[eval_mask]
    val_eval = val[eval_mask]
    nw_eval = near_white[eval_mask]

    vivid_pct = float(((sat_eval > 0.60) & (val_eval > 0.45)).mean()) * 100.0 if len(sat_eval) > 0 else 0.0
    colored = (sat_eval >= 0.04) & (val_eval >= 0.25) & (~nw_eval)
    mean_sat = float(sat_eval[colored].mean()) if colored.sum() > 0 else 0.0

    # Erode 5x5 to catch real heavy dark card fills (ignoring thin text glyphs)
    raw_heavy = (val < 0.36) & (sat > 0.30) & eval_mask
    eroded = raw_heavy[2:-2, 2:-2].copy()
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2):
            eroded &= raw_heavy[2 + dy : h - 2 + dy, 2 + dx : w - 2 + dx]
    heavy_fill_pct = float(eroded.mean()) * 100.0 if eroded.size > 0 else 0.0

    # Grayscale Value/Luminance hierarchy check (catch flat equi-luminant macaron collapse!)
    lum_2d = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    lum_eval = lum_2d[eval_mask]
    # Look at filled diagram surfaces (excluding pure white background and very thin dark text/lines)
    filled_mask = (~nw_eval) & (lum_eval > 0.22) & (lum_eval < 0.98)
    pale_only_mask = filled_mask & (lum_eval >= 0.88)
    hero_mid_mask = filled_mask & (lum_eval >= 0.35) & (lum_eval < 0.88)
    filled_total = int(filled_mask.sum())
    hero_mid_share_pct = round(float(hero_mid_mask.sum()) / max(1, filled_total) * 100.0, 1) if filled_total > 100 else 0.0

    hard_issues: List[str] = []
    hints: List[str] = []
    if vivid_pct > 2.5:
        hard_issues.append(f"Garish/vivid pixel ratio {vivid_pct:.2f}% exceeds fresh ceiling (<= 2.5%).")
    elif vivid_pct > 1.2:
        hints.append(f"Vivid pixel ratio is {vivid_pct:.2f}% (ideal <= 1.2% for ultra-fresh Earth feel).")
    if heavy_fill_pct > 2.0:
        hard_issues.append(f"Heavy dark colored fill ratio {heavy_fill_pct:.2f}% exceeds ceiling (<= 2.0%).")
    if mean_sat > 0.30:
        hints.append(f"Mean colored saturation is {mean_sat:.3f} (ideal <= 0.25 for composed Earth aesthetic).")
    if filled_total > 500 and hero_mid_share_pct < 8.0:
        hints.append(
            f"FLAT_GRAYSCALE_RISK: only {hero_mid_share_pct:.1f}% of filled surfaces occupy mid/hero luminance (L in 0.35-0.88). "
            "Inspect grayscale-audit.png to ensure core innovations stand out clearly instead of collapsing into flat gray."
        )

    status = "RED" if hard_issues else "GREEN"
    return {
        "check": "Fresh Aesthetic & Grayscale Hierarchy Telemetry",
        "status": status,
        "white_bg_pct": round(white_pct, 1),
        "margins_pct": margins,
        "vivid_pixel_pct": round(vivid_pct, 2),
        "mean_colored_sat": round(mean_sat, 3),
        "heavy_dark_fill_pct": round(heavy_fill_pct, 2),
        "hero_mid_luminance_share_pct": hero_mid_share_pct,
        "issues": hard_issues,
        "hints": hints,
    }


def check_optional_layout_collisions(layout: Dict[str, Any]) -> Dict[str, Any]:
    """Optional check when user/agent opted into layout_solver.py: only flags true overlaps."""
    hard_issues: List[str] = []
    hints: List[str] = []
    for w in layout.get("solver_warnings", []):
        code = w.get("code", "")
        if code == "LEAF_OVERLAP":
            hard_issues.append(f"[{code}] {w['node']}: {w['detail']}")
        else:
            hints.append(f"[{code}] {w['node']}: {w['detail']}")
    return {
        "check": "Optional Layout Solver Geometry",
        "status": "RED" if hard_issues else "GREEN",
        "issues": hard_issues,
        "hints": hints,
    }


def main():
    parser = argparse.ArgumentParser(description="Render any CCF-A PPTX and run defect-only visual QA.")
    parser.add_argument("--pptx", required=True, help="Path to built .pptx file")
    parser.add_argument("--layout", default=None, help="Optional layout_solved.json (not required for bespoke python-pptx)")
    parser.add_argument("--out-dir", required=True, help="Output directory for PNG renders and qa_report.json")
    parser.add_argument("--width-px", type=int, default=2400, help="Render width in pixels")
    parser.add_argument("--paper-width-mm", type=float, default=180.0, help="Target print width in mm (180 double-col, 85 single-col)")
    args = parser.parse_args()

    pptx_path = Path(args.pptx)
    out_dir = Path(args.out_dir)
    layout = json.loads(Path(args.layout).read_text(encoding="utf-8")) if args.layout else None

    render_info = render_pptx(pptx_path, out_dir, width_px=args.width_px)
    slide_png = Path(render_info["slide_png"])
    paper_preview = make_paper_preview(slide_png, out_dir / "paper-preview-180mm.png", paper_width_mm=args.paper_width_mm)
    grayscale_audit = make_grayscale_audit(slide_png, out_dir / "grayscale-audit.png")

    checks = [
        check_typography_and_overflow(pptx_path),
        check_pixels_and_palette(slide_png, pptx_path),
    ]
    if layout is not None:
        checks.append(check_optional_layout_collisions(layout))

    overall = "RED" if any(c["status"] == "RED" for c in checks) else "GREEN"
    report = {
        "overall_status": overall,
        "pptx": str(pptx_path.resolve()),
        "render_engine": render_info["engine"],
        "slide_png": str(slide_png.resolve()),
        "content_png": str(Path(render_info["content_png"]).resolve()),
        "paper_preview_png": str(Path(paper_preview).resolve()),
        "grayscale_audit_png": str(Path(grayscale_audit).resolve()),
        "checks": checks,
    }

    report_path = out_dir / "qa_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"=== VISUAL QA SUMMARY: {overall} ({render_info['engine']}) ===")
    for c in checks:
        print(f"  [{c['status']:5s}] {c['check']}")
        for iss in c.get("issues", []):
            print(f"          [DEFECT] {iss}")
        for hnt in c.get("hints", []):
            print(f"          [HINT]   {hnt}")
    print(f"Inspect visually:  {slide_png}")
    print(f"Grayscale audit:   {grayscale_audit}")
    print(f"Print preview:     {paper_preview}")
    sys.exit(1 if overall == "RED" else 0)


if __name__ == "__main__":
    main()
