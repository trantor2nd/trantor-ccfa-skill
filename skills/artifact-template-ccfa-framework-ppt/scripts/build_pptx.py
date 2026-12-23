#!/usr/bin/env python3
"""Compile layout_solved.json into a 100% native editable CCF-A PowerPoint (.pptx) figure.

Features:
  - Exact custom paper-aspect slide canvas (no wasted 16:9 whitespace)
  - 100% native PowerPoint rounded rectangles, dashed containers, top-rule & header-stripe cards,
    token rails, stacked cards, operator circles, translucent zoom wedges, and crisp orthogonal arrows
  - Zero cheap PPT effects (no drop shadows, no 3D bevels, no garish colors)
  - Automatic high-DPI LaTeX math rendering (latex_renderer.py), palette-matched charts (chart_renderer.py),
    and minimalist fine-line icons (assets/academic_icons/)
  - --wireframe mode to generate an instant black-thin-border no-fill author-review wireframe PPTX
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.util import Pt

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
PALETTES_PATH = SKILL_ROOT / "references" / "palettes.json"
TOKENS_PATH = SKILL_ROOT / "references" / "design-tokens.json"
ICONS_DIR = SKILL_ROOT / "assets" / "academic_icons"

if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from latex_renderer import render_latex_cached
from chart_renderer import render_chart
from svg_visuals import render_motif


def hex_blend(hex_a: str, hex_b: str, t: float) -> str:
    """Linearly interpolate two hex colors (t=0 -> a, t=1 -> b)."""
    t = max(0.0, min(1.0, float(t)))
    a = hex_a.strip().lstrip("#")
    b = hex_b.strip().lstrip("#")
    ra, ga, ba = int(a[0:2], 16), int(a[2:4], 16), int(a[4:6], 16)
    rb, gb, bb = int(b[0:2], 16), int(b[2:4], 16), int(b[4:6], 16)
    return "#{:02X}{:02X}{:02X}".format(
        int(round(ra + (rb - ra) * t)),
        int(round(ga + (gb - ga) * t)),
        int(round(ba + (bb - ba) * t)),
    )


def rgb(hex_str: str) -> RGBColor:
    h = hex_str.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def disable_shadow(shape):
    shape.shadow.inherit = False
    spPr = shape._element.spPr
    for child in list(spPr):
        if child.tag.endswith("effectLst"):
            spPr.remove(child)
    spPr.append(parse_xml(f"<a:effectLst {nsdecls('a')}/>"))


def set_fill_alpha(shape, alpha_float: float):
    """Set solid fill opacity (0.0 to 1.0) via OOXML <a:alpha>."""
    val = int(round(max(0.0, min(1.0, alpha_float)) * 100000))
    solidFill = shape._element.spPr.find(qn("a:solidFill"))
    if solidFill is not None and len(solidFill) > 0:
        clr = solidFill[0]
        for existing in list(clr):
            if existing.tag.endswith("alpha"):
                clr.remove(existing)
        clr.append(parse_xml(f'<a:alpha {nsdecls("a")} val="{val}"/>'))


def set_rounded_adj(shape, adj: float):
    try:
        shape.adjustments[0] = max(0.0, min(0.5, float(adj)))
    except Exception:
        pass


def set_line_arrow(shape, tail: bool = True, head: bool = False, size: str = "sm"):
    """Attach clean small triangle arrowhead via OOXML <a:tailEnd>/<a:headEnd>."""
    ln = shape._element.spPr.find(qn("a:ln"))
    if ln is None:
        return
    for tag in ("headEnd", "tailEnd"):
        el = ln.find(qn(f"a:{tag}"))
        if el is not None:
            ln.remove(el)
    if head:
        ln.append(parse_xml(f'<a:headEnd {nsdecls("a")} type="triangle" w="{size}" len="{size}"/>'))
    if tail:
        ln.append(parse_xml(f'<a:tailEnd {nsdecls("a")} type="triangle" w="{size}" len="{size}"/>'))


def set_line_cap_join(shape):
    ln = shape._element.spPr.find(qn("a:ln"))
    if ln is None:
        return
    ln.set("cap", "rnd")
    if ln.find(qn("a:round")) is None:
        ln.append(parse_xml(f"<a:round {nsdecls('a')}/>"))


def add_freeform_polygon(slide, pts_pt: List[List[float]], fill_hex: str, alpha: float, stroke_hex: Optional[str], stroke_pt: float, dashed: bool, name: str):
    if len(pts_pt) < 3:
        return None
    builder = slide.shapes.build_freeform(Pt(pts_pt[0][0]), Pt(pts_pt[0][1]))
    builder.add_line_segments([(Pt(p[0]), Pt(p[1])) for p in pts_pt[1:]], close=True)
    sh = builder.convert_to_shape()
    sh.name = name
    sh.fill.solid()
    sh.fill.fore_color.rgb = rgb(fill_hex)
    if alpha < 1.0:
        set_fill_alpha(sh, alpha)
    if stroke_hex and stroke_pt > 0:
        sh.line.color.rgb = rgb(stroke_hex)
        sh.line.width = Pt(stroke_pt)
        if dashed:
            sh.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    else:
        sh.line.fill.background()
    disable_shadow(sh)
    return sh


def add_polyline_arrow(
    slide,
    pts_pt: List[List[float]],
    color_hex: str,
    width_pt: float,
    dashed: bool,
    tail_arrow: bool,
    head_arrow: bool,
    arrow_size: str,
    name: str,
):
    if len(pts_pt) < 2:
        return None
    builder = slide.shapes.build_freeform(Pt(pts_pt[0][0]), Pt(pts_pt[0][1]))
    builder.add_line_segments([(Pt(p[0]), Pt(p[1])) for p in pts_pt[1:]], close=False)
    sh = builder.convert_to_shape()
    sh.name = name
    sh.fill.background()
    sh.line.color.rgb = rgb(color_hex)
    sh.line.width = Pt(width_pt)
    if dashed:
        sh.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    set_line_cap_join(sh)
    set_line_arrow(sh, tail=tail_arrow, head=head_arrow, size=arrow_size)
    disable_shadow(sh)
    return sh


def configure_text_frame(
    tf,
    margin_l: float = 5.0,
    margin_r: float = 5.0,
    margin_t: float = 3.0,
    margin_b: float = 3.0,
    anchor: MSO_ANCHOR = MSO_ANCHOR.MIDDLE,
    word_wrap: bool = True,
):
    tf.word_wrap = word_wrap
    tf.margin_left = Pt(margin_l)
    tf.margin_right = Pt(margin_r)
    tf.margin_top = Pt(margin_t)
    tf.margin_bottom = Pt(margin_b)
    tf.vertical_anchor = anchor


def write_paragraphs(
    tf,
    lines: List[Tuple[str, float, bool, str]],
    font_name: str,
    align: PP_ALIGN = PP_ALIGN.CENTER,
    space_after_pt: float = 1.5,
):
    tf.clear()
    for idx, (text, size_pt, bold, color_hex) in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_before = Pt(0)
        p.space_after = Pt(space_after_pt if idx < len(lines) - 1 else 0)
        run = p.add_run()
        run.text = text
        run.font.name = font_name
        run.font.size = Pt(size_pt)
        run.font.bold = bold
        run.font.italic = False
        run.font.color.rgb = rgb(color_hex)


def resolve_role(pal: Dict[str, Any], role: str, wireframe: bool) -> Dict[str, str]:
    if wireframe:
        return {"fill": "#FFFFFF", "stroke": "#333333", "text": "#222222", "token": "#E5E5E5"}
    return pal["roles"].get(role, pal["roles"]["neutral"])


def place_picture_fit(slide, img_path: Path, x: float, y: float, w: float, h: float, name: str):
    with Image.open(img_path) as im:
        iw, ih = im.size
    if iw <= 0 or ih <= 0:
        return None
    scale = min(w / iw, h / ih)
    dw, dh = iw * scale, ih * scale
    dx = x + (w - dw) / 2.0
    dy = y + (h - dh) / 2.0
    pic = slide.shapes.add_picture(str(img_path), Pt(dx), Pt(dy), Pt(dw), Pt(dh))
    pic.name = name
    return pic


def place_icon(slide, icon_name: str, x: float, y: float, size_pt: float, name: str):
    p = ICONS_DIR / f"{icon_name}.png"
    if not p.exists():
        return None
    pic = slide.shapes.add_picture(str(p), Pt(x), Pt(y), Pt(size_pt), Pt(size_pt))
    pic.name = name
    return pic


def draw_token_rail(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    rail_spec: Dict[str, Any],
    pal: Dict[str, Any],
    font_name: str,
    font_tiers: Dict[str, float],
    wireframe: bool,
    name_prefix: str,
):
    count = int(rail_spec.get("count", 5))
    roles_seq = rail_spec.get("roles", None)
    default_role = rail_spec.get("role", "primary")
    orientation = rail_spec.get("orientation", "horizontal")
    gap = float(rail_spec.get("gap_pt", 3.5))
    ellipsis_idx = rail_spec.get("ellipsis_index", None)
    labels = rail_spec.get("labels", [])

    if orientation == "vertical":
        pill_w = min(w, float(rail_spec.get("pill_w", 14.0)))
        pill_h = min(float(rail_spec.get("pill_h", 11.0)), (h - gap * (count - 1)) / max(1, count))
        total_h = count * pill_h + (count - 1) * gap
        start_x = x + (w - pill_w) / 2.0
        start_y = y + (h - total_h) / 2.0
        for i in range(count):
            py = start_y + i * (pill_h + gap)
            rname = roles_seq[i % len(roles_seq)] if roles_seq else default_role
            rc = resolve_role(pal, rname, wireframe)
            sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Pt(start_x), Pt(py), Pt(pill_w), Pt(pill_h))
            sh.name = f"{name_prefix}_tok_{i}"
            set_rounded_adj(sh, 0.25)
            sh.fill.solid()
            sh.fill.fore_color.rgb = rgb(rc["token"] if not wireframe else "#FFFFFF")
            sh.line.color.rgb = rgb(rc["stroke"])
            sh.line.width = Pt(0.75)
            disable_shadow(sh)
    else:
        pill_h = min(h, float(rail_spec.get("pill_h", 12.0)))
        max_pill_w = float(rail_spec.get("pill_w", 15.0))
        pill_w = min(max_pill_w, (w - gap * (count - 1)) / max(1, count))
        total_w = count * pill_w + (count - 1) * gap
        start_x = x + (w - total_w) / 2.0
        start_y = y + (h - pill_h) / 2.0
        for i in range(count):
            px = start_x + i * (pill_w + gap)
            if ellipsis_idx is not None and i == ellipsis_idx:
                tb = slide.shapes.add_textbox(Pt(px), Pt(start_y - 1.5), Pt(pill_w), Pt(pill_h + 3))
                tb.name = f"{name_prefix}_dots"
                configure_text_frame(tb.text_frame, 0, 0, 0, 0)
                write_paragraphs(tb.text_frame, [("...", font_tiers["T3"], True, pal["muted_ink"])], font_name)
                continue
            rname = roles_seq[i % len(roles_seq)] if roles_seq else default_role
            rc = resolve_role(pal, rname, wireframe)
            sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Pt(px), Pt(start_y), Pt(pill_w), Pt(pill_h))
            sh.name = f"{name_prefix}_tok_{i}"
            set_rounded_adj(sh, 0.25)
            sh.fill.solid()
            sh.fill.fore_color.rgb = rgb(rc["token"] if not wireframe else "#FFFFFF")
            sh.line.color.rgb = rgb(rc["stroke"])
            sh.line.width = Pt(0.75)
            disable_shadow(sh)
            if i < len(labels) and labels[i]:
                configure_text_frame(sh.text_frame, 0.5, 0.5, 0, 0)
                write_paragraphs(sh.text_frame, [(str(labels[i]), font_tiers["T4"], False, rc["text"])], font_name)


def build_pptx(solved: Dict[str, Any], out_path: Path, wireframe: bool = False, cache_dir: Optional[Path] = None):
    palettes_data = json.loads(PALETTES_PATH.read_text(encoding="utf-8"))
    tokens = json.loads(TOKENS_PATH.read_text(encoding="utf-8"))

    pal_key = solved.get("palette", palettes_data["default_palette"])
    if solved.get("palette_file") and Path(solved["palette_file"]).exists():
        pal = json.loads(Path(solved["palette_file"]).read_text(encoding="utf-8"))
    else:
        pal = palettes_data["palettes"].get(pal_key, palettes_data["palettes"][palettes_data["default_palette"]])
    font_track = solved.get("font_track", tokens["typography"]["default_track"])
    font_name = tokens["typography"]["tracks"].get(font_track, tokens["typography"]["tracks"]["modern_clean"])["latin"]
    font_tiers = solved["font_tiers"]

    if cache_dir is None:
        cache_dir = out_path.parent / "_render_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)

    prs = Presentation()
    canvas = solved["canvas"]
    prs.slide_width = Pt(canvas["width_pt"])
    prs.slide_height = Pt(canvas["height_pt"])
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank layout

    # Clean white slide background
    bg = slide.background
    bg.fill.solid()
    bg.fill.fore_color.rgb = rgb(pal.get("canvas_bg", "#FFFFFF"))

    nodes = solved["nodes"]

    # PASS 1: Stage containers (bottom z-order)
    for n in nodes:
        if n["type"] != "stage":
            continue
        b = n["bbox"]
        x, y, w, h = b["x"], b["y"], b["w"], b["h"]
        hstyle = n.get("header_style", "architectural")
        role = n.get("role", "neutral")
        rc = resolve_role(pal, role, wireframe)
        title = n.get("title", "")

        outer_y = y + 8.0 if (hstyle == "top_rule" and title) else y
        outer_h = max(20.0, h - 8.0) if (hstyle == "top_rule" and title) else h

        if hstyle == "architectural":
            # Crisp architectural rectangle (Flow-VLA / ReIF discipline: zero squishy double corners)
            outer = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Pt(x), Pt(outer_y), Pt(w), Pt(outer_h))
        else:
            outer = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Pt(x), Pt(outer_y), Pt(w), Pt(outer_h))
            set_rounded_adj(outer, 0.02)
        outer.name = n["id"]

        if wireframe:
            outer.fill.background()
            outer.line.color.rgb = rgb("#333333")
            outer.line.width = Pt(1.0)
            if hstyle == "dashed":
                outer.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        else:
            bg_fill = n.get("bg_fill", pal["stage_bg"] if n.get("borderless", False) else ("#FFFFFF" if hstyle in ("architectural", "stripe", "top_rule") else pal["stage_bg"]))
            outer.fill.solid()
            outer.fill.fore_color.rgb = rgb(bg_fill)
            if n.get("borderless", False):
                outer.line.fill.background()
            else:
                if n.get("border_neutral", False):
                    border_c = pal["stage_border"]
                else:
                    border_c = pal["stage_border"] if hstyle in ("dashed", "minimal") else rc["stroke"]
                outer.line.color.rgb = rgb(border_c)
                outer.line.width = Pt(0.95)
                if hstyle == "dashed":
                    outer.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        disable_shadow(outer)

        if title:
            if hstyle in ("architectural", "stripe"):
                hh = float(n.get("header_height_pt", 26.0))
                bar_shape = MSO_SHAPE.RECTANGLE if hstyle == "architectural" else MSO_SHAPE.ROUNDED_RECTANGLE
                bar = slide.shapes.add_shape(bar_shape, Pt(x), Pt(y), Pt(w), Pt(hh))
                bar.name = f"{n['id']}_header"
                if hstyle == "stripe":
                    set_rounded_adj(bar, 0.08)
                if wireframe:
                    bar.fill.background()
                    bar.line.color.rgb = rgb("#333333")
                    bar.line.width = Pt(0.8)
                else:
                    bar.fill.solid()
                    bar.fill.fore_color.rgb = rgb(rc["fill"])
                    bar.line.color.rgb = rgb(rc["stroke"])
                    bar.line.width = Pt(0.95)
                disable_shadow(bar)
                configure_text_frame(bar.text_frame, 10, 24 if n.get("icon") else 10, 2, 2)
                write_paragraphs(bar.text_frame, [(title, font_tiers["T1"], True, rc["text"] if not wireframe else "#222222")], font_name, PP_ALIGN.CENTER)
                if n.get("icon") and not wireframe:
                    isz = min(16.0, hh - 8.0)
                    place_icon(slide, n["icon"], x + w - isz - 6.0, y + (hh - isz) / 2.0, isz, f"{n['id']}_icon")

            elif hstyle == "top_rule":
                est_w = min(w - 28.0, max(70.0, len(title) * font_tiers["T1"] * 0.62 + 22.0))
                th = font_tiers["T1"] + 6.0
                mask = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Pt(x + (w - est_w) / 2.0), Pt(outer_y - th / 2.0), Pt(est_w), Pt(th))
                mask.name = f"{n['id']}_header"
                mask.fill.solid()
                mask.fill.fore_color.rgb = rgb("#FFFFFF")
                mask.line.fill.background()
                disable_shadow(mask)
                configure_text_frame(mask.text_frame, 4, 4, 0, 0)
                write_paragraphs(mask.text_frame, [(title, font_tiers["T1"], True, pal["ink"] if not wireframe else "#222222")], font_name, PP_ALIGN.CENTER)

            elif hstyle in ("dashed", "minimal", "tag"):
                tb = slide.shapes.add_textbox(Pt(x + 8.0), Pt(y + 4.0), Pt(w - 16.0), Pt(20.0))
                tb.name = f"{n['id']}_header"
                configure_text_frame(tb.text_frame, 2, 2, 0, 0, MSO_ANCHOR.TOP)
                write_paragraphs(tb.text_frame, [(title, font_tiers["T2"], True, rc["text"] if not wireframe else "#222222")], font_name, PP_ALIGN.LEFT)

    # PASS 2: Translucent macro-to-micro zoom wedges (behind leaf modules)
    for idx, wedge in enumerate(solved.get("wedges", [])):
        rc = resolve_role(pal, wedge.get("role", "neutral"), wireframe)
        add_freeform_polygon(
            slide,
            wedge["polygon"],
            fill_hex="#E5E7EB" if wireframe else rc["token"],
            alpha=0.14 if not wireframe else 0.06,
            stroke_hex="#999999" if wireframe else rc["stroke"],
            stroke_pt=0.75,
            dashed=True,
            name=f"wedge_{idx}_{wedge['from']}_to_{wedge['to']}",
        )

    # PASS 3: Leaf nodes (box, token_rail, formula, chart, image, op_circle, label)
    for n in nodes:
        ntype = n["type"]
        if ntype in ("stage", "hbox", "vbox", "spacer"):
            continue
        b = n["bbox"]
        x, y, w, h = b["x"], b["y"], b["w"], b["h"]

        if ntype == "box":
            role = n.get("role", "primary")
            style = n.get("style", "module")
            rc = resolve_role(pal, role, wireframe)

            # Optional stacked ×L depth cards behind main card
            if n.get("stacked") and not wireframe:
                for step in (2, 1):
                    off = step * 3.2
                    ghost = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Pt(x + off), Pt(y - off), Pt(w), Pt(h))
                    ghost.name = f"{n['id']}_stack_{step}"
                    set_rounded_adj(ghost, 0.09)
                    ghost.fill.solid()
                    ghost.fill.fore_color.rgb = rgb("#FFFFFF")
                    ghost.line.color.rgb = rgb(rc["stroke"])
                    ghost.line.width = Pt(0.95)
                    disable_shadow(ghost)

            shape_kind = MSO_SHAPE.RECTANGLE if n.get("sharp", False) else MSO_SHAPE.ROUNDED_RECTANGLE
            sh = slide.shapes.add_shape(shape_kind, Pt(x), Pt(y), Pt(w), Pt(h))
            sh.name = n["id"]
            if not n.get("sharp", False):
                adj = 0.14 if style == "pill" else (0.05 if style == "module" else 0.04)
                set_rounded_adj(sh, adj)
            if wireframe:
                sh.fill.background()
                sh.line.color.rgb = rgb("#333333")
                sh.line.width = Pt(0.9)
            else:
                is_dark = bool(n.get("dark_fill", False) or role == "deep_anchor")
                is_borderless = bool(n.get("borderless", style == "borderless"))
                fill_hex = rc["fill"] if role == "deep_anchor" else (rc["stroke"] if is_dark else ("#FFFFFF" if style in ("sub_op", "dashed_box") else rc["fill"]))
                sh.fill.solid()
                sh.fill.fore_color.rgb = rgb(fill_hex)
                if is_borderless or is_dark:
                    sh.line.fill.background()
                else:
                    sh.line.color.rgb = rgb(rc["stroke"])
                    sh.line.width = Pt(1.35 if role == "hero" else (1.05 if style == "module" else 0.85))
                    if style == "dashed_box":
                        sh.line.dash_style = MSO_LINE_DASH_STYLE.DASH
            disable_shadow(sh)

            # Handle optional embedded token_rail inside box
            rail = n.get("token_rail")
            rail_h = 0.0
            if rail:
                rail_h = float(rail.get("pill_h", 11.0)) + 7.0
                rpos = rail.get("position", "bottom")
                ry = (y + h - rail_h + 1.0) if rpos == "bottom" else (y + 4.0)
                draw_token_rail(slide, x + 8.0, ry, w - 16.0, rail_h - 3.0, rail, pal, font_name, font_tiers, wireframe, f"{n['id']}_rail")

            # Text content
            title = n.get("title", "")
            subtitle = n.get("subtitle", "")
            lines: List[Tuple[str, float, bool, str]] = []
            t_tier = n.get("font_tier", "T2")
            t_bold = n.get("bold", style == "module")
            txt_color = "#FFFFFF" if ((n.get("dark_fill", False) or role == "deep_anchor") and not wireframe) else "#111111"
            if title:
                for ln_txt in title.split("\n"):
                    lines.append((ln_txt, font_tiers[t_tier], t_bold, txt_color))
            if subtitle:
                for ln_txt in subtitle.split("\n"):
                    lines.append((ln_txt, font_tiers["T3"], False, txt_color))

            if lines:
                mt = (rail_h + 2.0) if (rail and rail.get("position") == "top") else 3.0
                mb = (rail_h + 2.0) if (rail and rail.get("position", "bottom") == "bottom") else 3.0
                configure_text_frame(sh.text_frame, 6.0, 6.0, mt, mb, MSO_ANCHOR.MIDDLE)
                write_paragraphs(sh.text_frame, lines, font_name, PP_ALIGN.CENTER, space_after_pt=1.5)

            # Optional corner badge icon (frozen / trainable / lock / gear / ...)
            if n.get("badge_icon") and not wireframe:
                isz = float(n.get("badge_size_pt", 18.0))
                place_icon(slide, n["badge_icon"], x + w - isz * 0.72, y - isz * 0.32, isz, f"{n['id']}_badge")

            # Optional ×L stack tag
            if n.get("stack_label"):
                tb = slide.shapes.add_textbox(Pt(x + w + 2.0), Pt(y + h / 2.0 - 9.0), Pt(26.0), Pt(18.0))
                tb.name = f"{n['id']}_stack_label"
                configure_text_frame(tb.text_frame, 1, 1, 0, 0)
                write_paragraphs(tb.text_frame, [(n["stack_label"], font_tiers["T3"], True, pal["muted_ink"])], font_name, PP_ALIGN.LEFT)

        elif ntype == "token_rail":
            lbl = n.get("label", "")
            lbl_pos = n.get("label_pos", "bottom")
            lbl_h = 15.0 if lbl else 0.0
            ry = y + lbl_h if lbl_pos == "top" else y
            rh = max(10.0, h - lbl_h)
            draw_token_rail(slide, x, ry, w, rh, n, pal, font_name, font_tiers, wireframe, n["id"])
            if lbl:
                ly = y if lbl_pos == "top" else (y + h - lbl_h)
                tb = slide.shapes.add_textbox(Pt(x), Pt(ly), Pt(w), Pt(lbl_h))
                tb.name = f"{n['id']}_label"
                configure_text_frame(tb.text_frame, 0, 0, 0, 0)
                write_paragraphs(tb.text_frame, [(lbl, font_tiers["T3"], False, pal["muted_ink"])], font_name, PP_ALIGN.CENTER)

        elif ntype == "op_circle":
            rc = resolve_role(pal, n.get("role", "neutral"), wireframe)
            circ = slide.shapes.add_shape(MSO_SHAPE.OVAL, Pt(x), Pt(y), Pt(w), Pt(h))
            circ.name = n["id"]
            circ.fill.solid()
            circ.fill.fore_color.rgb = rgb("#FFFFFF")
            circ.line.color.rgb = rgb(rc["stroke"] if not wireframe else "#333333")
            circ.line.width = Pt(1.2)
            disable_shadow(circ)
            configure_text_frame(circ.text_frame, 0, 0, 0, 0)
            write_paragraphs(circ.text_frame, [(n.get("symbol", "+"), font_tiers["T2"], True, pal["ink"])], font_name)

        elif ntype == "formula":
            rc = resolve_role(pal, n.get("role", "neutral"), wireframe)
            if n.get("framed", False):
                card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Pt(x), Pt(y), Pt(w), Pt(h))
                card.name = f"{n['id']}_frame"
                set_rounded_adj(card, 0.08)
                card.fill.solid()
                card.fill.fore_color.rgb = rgb("#FFFFFF" if wireframe else rc["fill"])
                card.line.color.rgb = rgb(rc["stroke"])
                card.line.width = Pt(0.95)
                if n.get("dashed", False):
                    card.line.dash_style = MSO_LINE_DASH_STYLE.DASH
                disable_shadow(card)
            cap = n.get("caption", "")
            cap_h = 14.0 if cap else 0.0
            if cap:
                tb = slide.shapes.add_textbox(Pt(x + 4), Pt(y + 2), Pt(w - 8), Pt(cap_h))
                tb.name = f"{n['id']}_cap"
                configure_text_frame(tb.text_frame, 2, 2, 0, 0)
                write_paragraphs(tb.text_frame, [(cap, font_tiers["T3"], True, rc["text"])], font_name)

            if wireframe:
                tb = slide.shapes.add_textbox(Pt(x + 4), Pt(y + cap_h), Pt(w - 8), Pt(h - cap_h))
                tb.name = n["id"]
                configure_text_frame(tb.text_frame, 2, 2, 2, 2)
                write_paragraphs(tb.text_frame, [(f"[LaTeX] {n['expr'][:40]}", font_tiers["T3"], False, "#444444")], font_name)
            else:
                eq_info = render_latex_cached(
                    n["expr"],
                    cache_dir,
                    fontsize=float(n.get("fontsize", font_tiers["T2"])),
                    color=n.get("color", pal["ink"]),
                    engine=n.get("engine", "auto"),
                )
                pad_in = 5.0 if n.get("framed", False) else 1.0
                avail_w = max(8.0, w - 2 * pad_in)
                avail_h = max(8.0, h - cap_h - 2 * pad_in)
                ew, eh = float(eq_info["width_pt"]), float(eq_info["height_pt"])
                scale = min(1.0, avail_w / max(1.0, ew), avail_h / max(1.0, eh))
                dw, dh = ew * scale, eh * scale
                dx = x + (w - dw) / 2.0
                dy = y + cap_h + (h - cap_h - dh) / 2.0
                pic = slide.shapes.add_picture(eq_info["path"], Pt(dx), Pt(dy), Pt(dw), Pt(dh))
                pic.name = n["id"]

        elif ntype == "chart":
            cap = n.get("caption", "")
            cap_h = 15.0 if cap else 0.0
            if wireframe:
                box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Pt(x), Pt(y), Pt(w), Pt(h))
                box.name = n["id"]
                box.fill.background()
                box.line.color.rgb = rgb("#444444")
                box.line.width = Pt(0.9)
                disable_shadow(box)
                configure_text_frame(box.text_frame, 4, 4, 4, 4)
                write_paragraphs(box.text_frame, [(f"[Chart: {n.get('chart_spec', {}).get('chart_type', 'bar')}]", font_tiers["T3"], False, "#333333")], font_name)
            else:
                cspec = dict(n["chart_spec"])
                cspec.setdefault("width_pt", max(80.0, w - 4.0))
                cspec.setdefault("height_pt", max(60.0, h - cap_h - 4.0))
                cspec.setdefault("font_family", font_name)
                ckey = hashlib.sha1(json.dumps(cspec, sort_keys=True).encode("utf-8")).hexdigest()[:12]
                chart_png = cache_dir / f"chart_{n['id']}_{ckey}.png"
                render_chart(cspec, chart_png, palette_name=pal_key, palette_override=pal, dpi=450)
                place_picture_fit(slide, chart_png, x + 2.0, y + 2.0, w - 4.0, h - cap_h - 4.0, n["id"])
            if cap:
                tb = slide.shapes.add_textbox(Pt(x), Pt(y + h - cap_h), Pt(w), Pt(cap_h))
                tb.name = f"{n['id']}_cap"
                configure_text_frame(tb.text_frame, 2, 2, 0, 0)
                write_paragraphs(tb.text_frame, [(cap, font_tiers["T3"], False, pal["ink"])], font_name)

        elif ntype == "image":
            cap = n.get("caption", "")
            cap_h = 15.0 if cap else 0.0
            img_h = max(12.0, h - cap_h)
            img_path = Path(n.get("path", "")) if n.get("path") else None
            if wireframe or not img_path or not img_path.exists():
                ph = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Pt(x), Pt(y), Pt(w), Pt(img_h))
                ph.name = n["id"]
                set_rounded_adj(ph, 0.04)
                ph.fill.solid()
                ph.fill.fore_color.rgb = rgb("#F4F6F8" if not wireframe else "#FFFFFF")
                ph.line.color.rgb = rgb("#CBD5E1" if not wireframe else "#444444")
                ph.line.width = Pt(0.85)
                disable_shadow(ph)
                configure_text_frame(ph.text_frame, 4, 4, 4, 4)
                write_paragraphs(ph.text_frame, [(n.get("placeholder", "[Real Frame]"), font_tiers["T3"], False, pal["muted_ink"])], font_name)
            else:
                pic = place_picture_fit(slide, img_path, x, y, w, img_h, n["id"])
                if pic is not None and n.get("border", True):
                    pic.line.color.rgb = rgb("#CBD5E1")
                    pic.line.width = Pt(0.75)
            # Optional corner tag badge (e.g. "L1 73.3%")
            if n.get("tag") and not wireframe:
                rc = resolve_role(pal, n.get("tag_role", "primary"), False)
                tw = max(38.0, len(n["tag"]) * font_tiers["T4"] * 0.62 + 10.0)
                th = font_tiers["T4"] + 6.0
                pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Pt(x + 4.0), Pt(y + 4.0), Pt(tw), Pt(th))
                pill.name = f"{n['id']}_tag"
                set_rounded_adj(pill, 0.25)
                pill.fill.solid()
                pill.fill.fore_color.rgb = rgb(rc["fill"])
                set_fill_alpha(pill, 0.92)
                pill.line.color.rgb = rgb(rc["stroke"])
                pill.line.width = Pt(0.75)
                disable_shadow(pill)
                configure_text_frame(pill.text_frame, 2, 2, 0, 0)
                write_paragraphs(pill.text_frame, [(n["tag"], font_tiers["T4"], True, rc["text"])], font_name)
            if cap:
                tb = slide.shapes.add_textbox(Pt(x), Pt(y + img_h + 1.0), Pt(w), Pt(cap_h))
                tb.name = f"{n['id']}_cap"
                configure_text_frame(tb.text_frame, 1, 1, 0, 0)
                write_paragraphs(tb.text_frame, [(cap, font_tiers["T3"], False, pal["ink"])], font_name)

        elif ntype == "section_tab":
            # Crisp architectural section tab + hairline rule (ReIF / editorial divider)
            rc = resolve_role(pal, n.get("role", "neutral"), wireframe)
            title = n.get("title", "")
            sub = n.get("subtitle", "")
            tab_w = min(w * 0.55, max(78.0, len(title) * font_tiers["T3"] * 0.64 + 18.0))
            tab_h = min(h, 18.0)
            ty = y + (h - tab_h) / 2.0
            tab = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Pt(x), Pt(ty), Pt(tab_w), Pt(tab_h))
            tab.name = n["id"]
            tab.fill.solid()
            tab.fill.fore_color.rgb = rgb("#FFFFFF" if wireframe else rc["fill"])
            tab.line.color.rgb = rgb(rc["stroke"])
            tab.line.width = Pt(0.75)
            disable_shadow(tab)
            configure_text_frame(tab.text_frame, 4, 4, 0, 0)
            write_paragraphs(tab.text_frame, [(title, font_tiers["T3"], True, rc["text"])], font_name, PP_ALIGN.CENTER)
            # Thin baseline rule extending to right edge
            add_polyline_arrow(slide, [[x + tab_w, ty + tab_h], [x + w, ty + tab_h]], pal["stage_border"], 0.75, False, False, False, "sm", f"{n['id']}_rule")
            if sub:
                tb = slide.shapes.add_textbox(Pt(x + tab_w + 6.0), Pt(ty), Pt(max(20.0, w - tab_w - 6.0)), Pt(tab_h))
                tb.name = f"{n['id']}_sub"
                configure_text_frame(tb.text_frame, 2, 2, 0, 0)
                write_paragraphs(tb.text_frame, [(sub, font_tiers["T4"], False, pal["muted_ink"])], font_name, PP_ALIGN.LEFT)

        elif ntype == "matrix":
            # Crisp native R x C weight/slot matrix (e.g. attention weights, memory read/write)
            rc = resolve_role(pal, n.get("role", "primary"), wireframe)
            values = n.get("values", [[0.7, 0.2, 0.1, 0.1], [0.1, 0.2, 0.6, 0.3]])
            row_labels = n.get("row_labels", [])
            col_labels = n.get("col_labels", [])
            cap = n.get("caption", "")
            rows_n = len(values)
            cols_n = max(len(r) for r in values) if rows_n else 0
            rl_w = 42.0 if row_labels else 0.0
            cl_h = 14.0 if col_labels else 0.0
            cap_h = 14.0 if cap else 0.0
            gap_c = float(n.get("cell_gap_pt", 2.5))
            grid_w = max(20.0, w - rl_w - 4.0)
            grid_h = max(18.0, h - cl_h - cap_h - 4.0)
            cw = min(float(n.get("max_cell_pt", 24.0)), (grid_w - gap_c * (cols_n - 1)) / max(1, cols_n))
            ch = min(float(n.get("max_cell_pt", 20.0)), (grid_h - gap_c * (rows_n - 1)) / max(1, rows_n))
            total_gw = cols_n * cw + (cols_n - 1) * gap_c
            total_gh = rows_n * ch + (rows_n - 1) * gap_c
            gx0 = x + rl_w + (grid_w - total_gw) / 2.0
            gy0 = y + cl_h + (grid_h - total_gh) / 2.0

            if col_labels:
                for c_idx, cl in enumerate(col_labels[:cols_n]):
                    tb = slide.shapes.add_textbox(Pt(gx0 + c_idx * (cw + gap_c) - 4), Pt(gy0 - cl_h), Pt(cw + 8), Pt(cl_h))
                    tb.name = f"{n['id']}_cl_{c_idx}"
                    configure_text_frame(tb.text_frame, 0, 0, 0, 0)
                    write_paragraphs(tb.text_frame, [(str(cl), font_tiers["T4"], False, pal["muted_ink"])], font_name)
            for r_idx, row_vals in enumerate(values):
                cy = gy0 + r_idx * (ch + gap_c)
                if r_idx < len(row_labels):
                    tb = slide.shapes.add_textbox(Pt(gx0 - rl_w - 2), Pt(cy), Pt(rl_w), Pt(ch))
                    tb.name = f"{n['id']}_rl_{r_idx}"
                    configure_text_frame(tb.text_frame, 0, 2, 0, 0)
                    write_paragraphs(tb.text_frame, [(str(row_labels[r_idx]), font_tiers["T4"], False, pal["muted_ink"])], font_name, PP_ALIGN.RIGHT)
                for c_idx, v in enumerate(row_vals):
                    cx = gx0 + c_idx * (cw + gap_c)
                    cell = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Pt(cx), Pt(cy), Pt(cw), Pt(ch))
                    cell.name = f"{n['id']}_c_{r_idx}_{c_idx}"
                    set_rounded_adj(cell, 0.14)
                    if wireframe:
                        cell.fill.background()
                        cell.line.color.rgb = rgb("#555555")
                    else:
                        fill_c = hex_blend("#F4F6F8", rc["token"], float(v))
                        cell.fill.solid()
                        cell.fill.fore_color.rgb = rgb(fill_c)
                        cell.line.color.rgb = rgb(rc["stroke"] if float(v) > 0.45 else "#CBD5E1")
                    cell.line.width = Pt(0.65)
                    disable_shadow(cell)
                    if n.get("show_values", False):
                        configure_text_frame(cell.text_frame, 0, 0, 0, 0)
                        txt = f".{int(round(float(v)*100)):02d}" if 0 < float(v) < 1 else f"{v:g}"
                        write_paragraphs(cell.text_frame, [(txt, font_tiers["T4"], float(v) > 0.5, rc["text"] if float(v) > 0.45 else pal["muted_ink"])], font_name)
            if cap:
                tb = slide.shapes.add_textbox(Pt(x), Pt(gy0 + total_gh + 2.0), Pt(w), Pt(cap_h))
                tb.name = f"{n['id']}_cap"
                configure_text_frame(tb.text_frame, 0, 0, 0, 0)
                write_paragraphs(tb.text_frame, [(cap, font_tiers["T3"], True, pal["ink"])], font_name)

        elif ntype == "svg_motif":
            # Procedural Python SVG + 600 DPI transparent PNG rich visual detail!
            rc = resolve_role(pal, n.get("role", "neutral"), wireframe)
            cap = n.get("caption", "")
            cap_h = 14.0 if cap else 0.0
            if n.get("framed", False):
                card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Pt(x), Pt(y), Pt(w), Pt(h))
                card.name = f"{n['id']}_frame"
                set_rounded_adj(card, 0.05)
                card.fill.solid()
                card.fill.fore_color.rgb = rgb("#FFFFFF" if wireframe else n.get("bg_fill", "#FFFFFF"))
                card.line.color.rgb = rgb(rc["stroke"])
                card.line.width = Pt(0.9)
                if n.get("dashed", False):
                    card.line.dash_style = MSO_LINE_DASH_STYLE.DASH
                disable_shadow(card)
            if wireframe:
                box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Pt(x), Pt(y), Pt(w), Pt(h - cap_h))
                box.name = n["id"]
                box.fill.background()
                box.line.color.rgb = rgb("#444444")
                box.line.width = Pt(0.85)
                disable_shadow(box)
                configure_text_frame(box.text_frame, 3, 3, 2, 2)
                write_paragraphs(box.text_frame, [(f"[SVG Motif: {n.get('motif', 'custom')}]", font_tiers["T3"], False, "#333333")], font_name)
            else:
                pad_in = 4.0 if n.get("framed", False) else 1.0
                mw = max(24.0, w - 2 * pad_in)
                mh = max(18.0, h - cap_h - 2 * pad_in)
                if n.get("custom_png_path") and Path(n["custom_png_path"]).exists():
                    place_picture_fit(slide, Path(n["custom_png_path"]), x + pad_in, y + pad_in, mw, mh, n["id"])
                else:
                    mname = n.get("motif", "diffusion_denoise")
                    mparams = n.get("params", {})
                    mkey = hashlib.sha1(json.dumps({"m": mname, "p": mparams, "pal": pal_key, "w": round(mw), "h": round(mh)}, sort_keys=True).encode("utf-8")).hexdigest()[:12]
                    out_png = cache_dir / f"motif_{n['id']}_{mkey}.png"
                    out_svg = cache_dir / f"motif_{n['id']}_{mkey}.svg"
                    render_motif(mname, out_png, out_svg=out_svg, palette_name=pal_key, palette_override=pal, width_pt=mw, height_pt=mh, params=mparams, dpi=600)
                    place_picture_fit(slide, out_png, x + pad_in, y + pad_in, mw, mh, n["id"])
            if cap:
                tb = slide.shapes.add_textbox(Pt(x), Pt(y + h - cap_h), Pt(w), Pt(cap_h))
                tb.name = f"{n['id']}_cap"
                configure_text_frame(tb.text_frame, 1, 1, 0, 0)
                write_paragraphs(tb.text_frame, [(cap, font_tiers["T3"], True, pal["ink"])], font_name)

        elif ntype == "label":
            tb = slide.shapes.add_textbox(Pt(x), Pt(y), Pt(w), Pt(h))
            tb.name = n["id"]
            configure_text_frame(tb.text_frame, 2, 2, 1, 1)
            tier = n.get("font_tier", "T3")
            align_map = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}
            al = align_map.get(n.get("align", "center"), PP_ALIGN.CENTER)
            col = pal["ink"] if n.get("emphasis") else pal["muted_ink"]
            write_paragraphs(tb.text_frame, [(n.get("text", ""), font_tiers[tier], bool(n.get("bold", False)), col)], font_name, al)

    # PASS 4: Native connectors & arrows (top z-order)
    for idx, edge in enumerate(solved.get("edges", [])):
        pts = edge["points"]
        kind = edge.get("kind", "primary")
        dashed = edge.get("style", "solid") == "dashed" or kind == "feedback"
        if wireframe:
            col = "#333333"
            lw = 1.0
        else:
            if kind == "accent":
                col = pal["roles"]["accent"]["stroke"]
                lw = 1.25
            elif kind == "secondary":
                col = pal["muted_ink"]
                lw = 1.05
            elif kind == "feedback":
                col = pal["roles"]["secondary"]["stroke"]
                lw = 1.1
            else:
                col = pal["connector"]
                lw = 1.25

        add_polyline_arrow(
            slide,
            pts,
            color_hex=col,
            width_pt=lw,
            dashed=dashed,
            tail_arrow=bool(edge.get("arrow_end", True)),
            head_arrow=bool(edge.get("arrow_start", False)),
            arrow_size=edge.get("arrow_size", "sm"),
            name=f"edge_{idx}_{edge['from']}_to_{edge['to']}",
        )

        # Optional edge label near midpoint of longest segment
        if edge.get("label"):
            best_seg = max(
                range(len(pts) - 1),
                key=lambda k: abs(pts[k + 1][0] - pts[k][0]) + abs(pts[k + 1][1] - pts[k][1]),
            )
            mx = (pts[best_seg][0] + pts[best_seg + 1][0]) / 2.0
            my = (pts[best_seg][1] + pts[best_seg + 1][1]) / 2.0
            lbl_txt = edge["label"]
            lw_box = max(30.0, len(lbl_txt) * font_tiers["T4"] * 0.72 + 10.0)
            lh_box = font_tiers["T4"] + 6.0
            dx_off = float(edge.get("label_dx", 0.0))
            dy_off = float(edge.get("label_dy", -lh_box * 0.75))
            tb = slide.shapes.add_textbox(Pt(mx - lw_box / 2.0 + dx_off), Pt(my - lh_box / 2.0 + dy_off), Pt(lw_box), Pt(lh_box))
            tb.name = f"edge_{idx}_label"
            configure_text_frame(tb.text_frame, 1, 1, 0, 0)
            write_paragraphs(tb.text_frame, [(lbl_txt, font_tiers["T4"], False, pal["muted_ink"])], font_name)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_path))
    print(f"Built native editable PPTX ({'WIREFRAME' if wireframe else pal_key}): {out_path}")


def main():
    parser = argparse.ArgumentParser(description="Compile layout_solved.json into native editable PPTX.")
    parser.add_argument("--layout", required=True, help="Path to layout_solved.json")
    parser.add_argument("--out", required=True, help="Output .pptx path")
    parser.add_argument("--wireframe", action="store_true", help="Emit no-fill black-thin-border wireframe PPTX")
    parser.add_argument("--cache-dir", default=None, help="Directory for cached LaTeX/chart PNGs")
    args = parser.parse_args()

    solved = json.loads(Path(args.layout).read_text(encoding="utf-8"))
    build_pptx(
        solved,
        Path(args.out),
        wireframe=args.wireframe,
        cache_dir=Path(args.cache_dir) if args.cache_dir else None,
    )


if __name__ == "__main__":
    main()
