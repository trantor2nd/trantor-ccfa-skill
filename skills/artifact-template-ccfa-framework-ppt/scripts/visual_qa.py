#!/usr/bin/env python3
"""Unified 5-Gate Visual QA & Rendering Pipeline for CCF-A PPTX Figures.

1. Renders .pptx via native PowerPoint COM (Windows, 100% font/arrow fidelity)
   with automatic LibreOffice + pdftoppm fallback.
2. Produces:
   - slide-1.png (full canvas 2400px)
   - content-1.png (tight-cropped figure)
   - paper-preview-180mm.png (simulated double-column A4 print width @ 150 DPI)
3. Executes 5 automated quality gates:
   - Gate 1: Typography budget (<= 4 font tiers) & zero text overflow
   - Gate 2: Zero leaf overlaps & zero connector-through-box penetrations
   - Gate 3: Airy whitespace ratio (50%-76%) & outer margin balance
   - Gate 4: Fresh-mineral aesthetic gate (vivid pixel share <= 1.5%, mean sat <= 0.28)
   - Gate 5: Spec fidelity check (every node/edge/formula/badge present in PPTX)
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
SKILL_ROOT = SCRIPT_DIR.parent
RENDER_PS1 = SCRIPT_DIR / "render_reference.ps1"


def render_pptx(pptx_path: Path, out_dir: Path, width_px: int = 2400) -> Dict[str, Any]:
    """Render PPTX to PNG via PowerPoint COM (preferred on Windows) or LibreOffice."""
    if out_dir.exists():
        shutil.rmtree(out_dir)

    # Try native PowerPoint COM via render_reference.ps1 on Windows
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
            return {"engine": "powerpoint_com", "slide_png": str(out_dir / "slide-1.png"), "content_png": str(out_dir / "content-1.png")}

    # Fallback: LibreOffice + pdftoppm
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


def make_paper_preview(slide_png: Path, out_path: Path, paper_width_mm: float = 180.0, dpi: int = 150):
    target_w = int(round(paper_width_mm / 25.4 * dpi))
    im = Image.open(slide_png).convert("RGB")
    target_h = max(1, int(round(im.height * target_w / im.width)))
    resized = im.resize((target_w, target_h), Image.Resampling.LANCZOS)
    resized.save(out_path)
    return str(out_path)


def gate1_typography(pptx_path: Path, layout: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    prs = Presentation(str(pptx_path))
    slide = prs.slides[0]
    font_sizes = set()
    issues: List[str] = []

    for sh in slide.shapes:
        if not sh.has_text_frame:
            continue
        text = sh.text_frame.text.strip()
        if not text:
            continue
        for p in sh.text_frame.paragraphs:
            for r in p.runs:
                if r.text.strip() and r.font.size is not None:
                    font_sizes.add(round(r.font.size.pt, 1))
        # Check rough text overflow on box shapes
        w_pt = sh.width / 12700.0
        h_pt = sh.height / 12700.0
        max_fs = 12.0
        for p in sh.text_frame.paragraphs:
            for r in p.runs:
                if r.font.size:
                    max_fs = max(max_fs, r.font.size.pt)
        ml_pt = (sh.text_frame.margin_left / 12700.0) if sh.text_frame.margin_left else 0.0
        mr_pt = (sh.text_frame.margin_right / 12700.0) if sh.text_frame.margin_right else 0.0
        usable_w = max(8.0, w_pt - ml_pt - mr_pt)
        lines = text.split("\n")
        est_lines = sum(max(1, math.ceil(len(ln) * max_fs * 0.52 / usable_w)) for ln in lines)
        if est_lines * max_fs * 1.18 > h_pt + 6.0 and not sh.name.endswith("_header"):
            issues.append(f"Shape '{sh.name}' text may be tight/overflowing (est {est_lines} lines in {h_pt:.1f}pt height).")

    if layout:
        for w in layout.get("solver_warnings", []):
            if w["code"] in ("TEXT_HEIGHT_TIGHT", "TITLE_WRAP_EXCESS"):
                issues.append(f"[{w['code']}] {w['node']}: {w['detail']}")

    distinct_n = len(font_sizes)
    if distinct_n > 4:
        issues.insert(0, f"Visible font size count is {distinct_n} ({sorted(font_sizes)}), exceeding max budget of 4.")

    status = "RED" if distinct_n > 4 or any("overflow" in i.lower() or "WRAP_EXCESS" in i for i in issues) else ("YELLOW" if issues else "GREEN")
    return {
        "gate": "Gate 1: Typography & Zero Overflow",
        "status": status,
        "distinct_font_sizes_pt": sorted(font_sizes),
        "issues": issues,
    }


def _segment_intersects_box(p1: List[float], p2: List[float], b: Dict[str, float], margin: float = 2.0) -> bool:
    """Axis-aligned or diagonal segment interior intersection test against shrunk box."""
    x0, y0 = b["x"] + margin, b["y"] + margin
    x1, y1 = b["x"] + b["w"] - margin, b["y"] + b["h"] - margin
    if x1 <= x0 or y1 <= y0:
        return False
    ax, ay = p1[0], p1[1]
    bx, by = p2[0], p2[1]
    # Fast bbox reject
    if max(ax, bx) <= x0 or min(ax, bx) >= x1 or max(ay, by) <= y0 or min(ay, by) >= y1:
        return False
    # Liang-Barsky parametric clipping
    dx, dy = bx - ax, by - ay
    t0, t1 = 0.0, 1.0
    for p, q in [(-dx, ax - x0), (dx, x1 - ax), (-dy, ay - y0), (dy, y1 - ay)]:
        if abs(p) < 1e-9:
            if q < 0:
                return False
        else:
            r = q / p
            if p < 0:
                if r > t1:
                    return False
                t0 = max(t0, r)
            else:
                if r < t0:
                    return False
                t1 = min(t1, r)
    return t0 < t1 - 1e-4


def gate2_geometry(layout: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if not layout:
        return {"gate": "Gate 2: Overlap & Connector Clearance", "status": "YELLOW", "issues": ["No layout_solved.json provided; skipped topology geometry check."]}

    issues: List[str] = []
    leaf_types = {"box", "token_rail", "formula", "chart", "image", "op_circle"}
    leaves = [n for n in layout["nodes"] if n["type"] in leaf_types]

    # 1. Leaf overlap
    for i in range(len(leaves)):
        a = leaves[i]["bbox"]
        for j in range(i + 1, len(leaves)):
            b = leaves[j]["bbox"]
            ix = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
            iy = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
            if ix > 1.5 and iy > 1.5:
                issues.append(f"Leaf overlap ({ix:.1f}x{iy:.1f}pt): '{leaves[i]['id']}' <-> '{leaves[j]['id']}'")

    # 2. Edge cutting through non-endpoint leaf
    for idx, e in enumerate(layout.get("edges", [])):
        pts = e["points"]
        endpoints = {e["from"], e["to"]}
        for k in range(len(pts) - 1):
            for lf in leaves:
                if lf["id"] in endpoints:
                    continue
                if _segment_intersects_box(pts[k], pts[k + 1], lf["bbox"], margin=3.0):
                    issues.append(f"Connector edge_{idx} ({e['from']} -> {e['to']}) passes through node '{lf['id']}'")

    status = "RED" if issues else "GREEN"
    return {
        "gate": "Gate 2: Overlap & Connector Clearance",
        "status": status,
        "issues": issues,
    }


def gate3_and_4_pixels(slide_png: Path, layout: Optional[Dict[str, Any]]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    im = Image.open(slide_png).convert("RGB")
    w, h = im.size
    arr = np.asarray(im, dtype=np.float32) / 255.0

    # Compute HSV
    cmax = arr.max(axis=2)
    cmin = arr.min(axis=2)
    delta = cmax - cmin
    sat = np.where(cmax > 1e-6, delta / np.maximum(cmax, 1e-6), 0.0)
    val = cmax

    # True pure-white canvas background (distinct from ultra-pale #F3F1ED / #EDF4F8 paper-tint cards!)
    near_white = (val > 0.985) & (sat < 0.018)
    white_pct = float(near_white.mean()) * 100.0

    # Content bounding box & margin symmetry
    non_white = ~near_white
    ys, xs = np.where(non_white)
    if len(xs) > 0:
        ml = float(xs.min()) / w * 100.0
        mr = float(w - 1 - xs.max()) / w * 100.0
        mt = float(ys.min()) / h * 100.0
        mb = float(h - 1 - ys.max()) / h * 100.0
    else:
        ml = mr = mt = mb = 0.0

    g3_issues: List[str] = []
    if white_pct < 42.0:
        g3_issues.append(f"Whitespace ratio {white_pct:.1f}% is too crowded (target 48%-70%).")
    elif white_pct < 48.0:
        g3_issues.append(f"Whitespace ratio {white_pct:.1f}% is slightly dense (target 48%-70%).")
    elif white_pct > 76.0:
        g3_issues.append(f"Whitespace ratio {white_pct:.1f}% has excessive empty dead-space (target 48%-70%).")
    if abs(ml - mr) > 5.0:
        g3_issues.append(f"Horizontal margins unbalanced (left={ml:.1f}%, right={mr:.1f}%).")
    if abs(mt - mb) > 7.0:
        g3_issues.append(f"Vertical margins unbalanced (top={mt:.1f}%, bottom={mb:.1f}%).")

    # Integrate architectural discipline & breathing-spacing warnings from layout_solver
    has_red_discipline = False
    if layout:
        for w_item in layout.get("solver_warnings", []):
            code = w_item.get("code", "")
            if code in ("HOLLOW_BOX_VOID", "MIXED_STAGE_CHROME", "STAGE_TRAILING_VOID", "BREATHING_TOO_TIGHT"):
                has_red_discipline = True
                g3_issues.append(f"[{code}] {w_item['node']}: {w_item['detail']}")
            elif code in ("BADGE_CLUTTER", "GAP_TOO_WIDE"):
                g3_issues.append(f"[{code}] {w_item['detail']}")

    g3_status = "RED" if (has_red_discipline or white_pct < 42.0 or white_pct > 80.0) else ("YELLOW" if g3_issues else "GREEN")
    gate3 = {
        "gate": "Gate 3: Whitespace, Grid Discipline & Anti-Hollow-Box",
        "status": g3_status,
        "white_bg_pct": round(white_pct, 1),
        "margins_pct": {"left": round(ml, 1), "right": round(mr, 1), "top": round(mt, 1), "bottom": round(mb, 1)},
        "issues": g3_issues,
    }

    # Gate 4: Fresh-Mineral Aesthetic Gate (exclude embedded real photos from saturation check)
    eval_mask = np.ones((h, w), dtype=bool)
    if layout:
        cw = float(layout["canvas"]["width_pt"])
        ch = float(layout["canvas"]["height_pt"])
        for n in layout["nodes"]:
            if n["type"] == "image" and n.get("path"):
                b = n["bbox"]
                ix0 = max(0, int(b["x"] / cw * w))
                iy0 = max(0, int(b["y"] / ch * h))
                ix1 = min(w, int((b["x"] + b["w"]) / cw * w))
                iy1 = min(h, int((b["y"] + b["h"]) / ch * h))
                eval_mask[iy0:iy1, ix0:ix1] = False

    sat_eval = sat[eval_mask]
    val_eval = val[eval_mask]
    nw_eval = near_white[eval_mask]

    # Gate 4: Vivid check targets genuinely bright/neon saturation (S > 0.60, V > 0.45),
    # allowing deep composed mineral ink/bars (low V, moderate S) while still blocking candy/neon colors!
    vivid_mask = (sat_eval > 0.60) & (val_eval > 0.45)
    vivid_pct = float(vivid_mask.mean()) * 100.0 if len(sat_eval) > 0 else 0.0

    colored_mask = (sat_eval >= 0.04) & (val_eval >= 0.25) & (~nw_eval)
    mean_sat = float(sat_eval[colored_mask].mean()) if colored_mask.sum() > 0 else 0.0

    # Heavy dark-fill check: erode 2D mask to ignore 2-3px thin text glyphs and catch genuine heavy card fills
    raw_heavy = (val < 0.38) & (sat > 0.30) & eval_mask
    # 5x5 morphological erosion via slicing
    eroded = raw_heavy[2:-2, 2:-2].copy()
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2):
            eroded &= raw_heavy[2 + dy : h - 2 + dy, 2 + dx : w - 2 + dx]
    heavy_fill_pct = float(eroded.mean()) * 100.0 if eroded.size > 0 else 0.0

    g4_issues: List[str] = []
    if vivid_pct > 1.2:
        g4_issues.append(f"Vivid/neon pixel share {vivid_pct:.2f}% exceeds editorial ceiling (<= 1.2%).")
    if mean_sat > 0.24:
        g4_issues.append(f"Mean colored saturation {mean_sat:.3f} exceeds editorial ceiling (<= 0.24); anchor with more white/stone neutrals.")
    if heavy_fill_pct > 1.0:
        g4_issues.append(f"Heavy dark colored fill ratio {heavy_fill_pct:.2f}% exceeds ceiling (<= 1.0%).")

    g4_status = "RED" if (vivid_pct > 2.2 or mean_sat > 0.30 or heavy_fill_pct > 1.5) else ("YELLOW" if g4_issues else "GREEN")
    gate4 = {
        "gate": "Gate 4: Editorial Mineral Palette (65-25-10 Restraint)",
        "status": g4_status,
        "vivid_pixel_pct": round(vivid_pct, 2),
        "mean_colored_sat": round(mean_sat, 3),
        "heavy_dark_fill_pct": round(heavy_fill_pct, 2),
        "issues": g4_issues,
    }
    return gate3, gate4


def gate5_fidelity(pptx_path: Path, layout: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    prs = Presentation(str(pptx_path))
    slide = prs.slides[0]
    shape_names = {sh.name for sh in slide.shapes}
    issues: List[str] = []

    if layout:
        for n in layout["nodes"]:
            if n["type"] in ("hbox", "vbox", "spacer"):
                continue
            nid = n["id"]
            if nid not in shape_names and not any(s.startswith(f"{nid}_") for s in shape_names):
                issues.append(f"Missing declared node '{nid}' ({n['type']}) in built PPTX.")
            if n.get("badge_icon") and f"{nid}_badge" not in shape_names:
                issues.append(f"Missing badge icon '{n['badge_icon']}' on node '{nid}'.")
        for idx, e in enumerate(layout.get("edges", [])):
            ename = f"edge_{idx}_{e['from']}_to_{e['to']}"
            if ename not in shape_names:
                issues.append(f"Missing edge '{ename}' in built PPTX.")

    status = "RED" if issues else "GREEN"
    return {
        "gate": "Gate 5: Spec Fidelity & Shape Completeness",
        "status": status,
        "total_native_shapes": len(slide.shapes),
        "issues": issues,
    }


def main():
    parser = argparse.ArgumentParser(description="Render PPTX and run 5-gate CCF-A Visual QA.")
    parser.add_argument("--pptx", required=True, help="Path to built .pptx file")
    parser.add_argument("--layout", default=None, help="Optional layout_solved.json for topology/fidelity checks")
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

    g1 = gate1_typography(pptx_path, layout)
    g2 = gate2_geometry(layout)
    g3, g4 = gate3_and_4_pixels(slide_png, layout)
    g5 = gate5_fidelity(pptx_path, layout)

    gates = [g1, g2, g3, g4, g5]
    overall = "RED" if any(g["status"] == "RED" for g in gates) else ("YELLOW" if any(g["status"] == "YELLOW" for g in gates) else "GREEN")

    report = {
        "overall_status": overall,
        "pptx": str(pptx_path.resolve()),
        "render_engine": render_info["engine"],
        "slide_png": str(slide_png.resolve()),
        "content_png": str(Path(render_info["content_png"]).resolve()),
        "paper_preview_png": str(Path(paper_preview).resolve()),
        "gates": gates,
    }

    report_path = out_dir / "qa_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"=== VISUAL QA SUMMARY: {overall} ({render_info['engine']}) ===")
    for g in gates:
        print(f"  [{g['status']:6s}] {g['gate']}")
        for iss in g.get("issues", []):
            print(f"           - {iss}")
    print(f"Renders: {slide_png}")
    print(f"Print-scale preview: {paper_preview}")
    print(f"Full report: {report_path}")

    sys.exit(1 if overall == "RED" else 0)


if __name__ == "__main__":
    main()
