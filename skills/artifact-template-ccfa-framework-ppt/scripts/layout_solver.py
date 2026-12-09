#!/usr/bin/env python3
"""Deterministic hierarchical layout solver for CCF-A academic PPTX figures.

Converts a declarative semantic figure_spec.json (recursive hbox/vbox/stage/box/token_rail/
formula/chart/image/op_circle/label + wedges + edges) into exact point coordinates,
port anchors, orthogonal connector waypoints, and pre-flight collision/overflow diagnostics.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SKILL_ROOT = Path(__file__).resolve().parent.parent
TOKENS_PATH = SKILL_ROOT / "references" / "design-tokens.json"


def _norm_padding(pad: Any, default: float = 10.0) -> Tuple[float, float, float, float]:
    """Return (top, right, bottom, left) padding in pt."""
    if pad is None:
        return (default, default, default, default)
    if isinstance(pad, (int, float)):
        v = float(pad)
        return (v, v, v, v)
    if isinstance(pad, list):
        if len(pad) == 2:
            return (float(pad[0]), float(pad[1]), float(pad[0]), float(pad[1]))
        if len(pad) == 4:
            return (float(pad[0]), float(pad[1]), float(pad[2]), float(pad[3]))
    return (default, default, default, default)


def _resolve_canvas(spec: Dict[str, Any], tokens: Dict[str, Any]) -> Dict[str, float]:
    c = spec.get("canvas", {})
    if isinstance(c, str):
        preset = tokens.get("recommended_canvas_pt", {}).get(c, [960, 420])
        return {"width_pt": float(preset[0]), "height_pt": float(preset[1]), "margin_pt": 16.0}
    if "preset" in c:
        preset = tokens.get("recommended_canvas_pt", {}).get(c["preset"], [960, 420])
        w = float(c.get("width_pt", preset[0]))
        h = float(c.get("height_pt", preset[1]))
    else:
        w = float(c.get("width_pt", 960.0))
        h = float(c.get("height_pt", 420.0))
    m = float(c.get("margin_pt", 16.0))
    return {"width_pt": w, "height_pt": h, "margin_pt": m}


def _compute_font_scale(canvas_w: float, tokens: Dict[str, Any]) -> Dict[str, float]:
    scale = canvas_w / 960.0
    base = float(tokens["typography"].get("base_body_pt_at_960w", 13.5)) * max(0.72, min(1.2, scale))
    ratios = tokens["typography"]["size_ratio_set"]
    return {
        "T1": round(base * ratios["title"], 1),
        "T2": round(base * ratios["body"], 1),
        "T3": round(base * ratios["supporting"], 1),
        "T4": round(base * ratios["micro"], 1),
    }


def _allocate_segments(
    children: List[Dict[str, Any]],
    total_span: float,
    gap: float,
    axis: str,
    justify: str = "breathing",
) -> Tuple[List[Tuple[float, float]], float, float]:
    """Allocate (offset, span) along horizontal ('x') or vertical ('y') axis.

    Returns (segments, effective_gap, trailing_void).
    When all children have fixed spans and modest slack exists, 'breathing' gently distributes
    up to +6pt/gap (capped at gap * 1.5) so top & bottom edges lock symmetrically without creating
    huge empty chasms or dumping dead space at the bottom.
    """
    n = len(children)
    if n == 0:
        return [], gap, total_span
    avail = max(0.0, total_span - gap * (n - 1))
    fixed_key = "width_pt" if axis == "x" else "height_pt"

    fixed_total = 0.0
    flex_weight_sum = 0.0
    for ch in children:
        if fixed_key in ch and ch[fixed_key] is not None:
            fixed_total += float(ch[fixed_key])
        else:
            flex_weight_sum += float(ch.get("weight", 1.0))

    remaining = max(0.0, avail - fixed_total)
    shrink = avail / fixed_total if (fixed_total > avail and fixed_total > 0) else 1.0

    # If there are NO flexible children and leftover slack > 0:
    eff_gap = gap
    trailing_void = 0.0
    if flex_weight_sum == 0.0 and remaining > 0.5:
        if justify == "space_between" and n > 1:
            eff_gap = gap + remaining / (n - 1)
            trailing_void = 0.0
        elif justify == "breathing" and n > 1:
            max_extra_per_gap = min(6.0, max(3.0, gap * 0.5))
            used_extra = min(remaining, max_extra_per_gap * (n - 1))
            eff_gap = gap + used_extra / (n - 1)
            trailing_void = max(0.0, remaining - used_extra)
        else:
            trailing_void = remaining

    results: List[Tuple[float, float]] = []
    cursor = 0.0
    for ch in children:
        if fixed_key in ch and ch[fixed_key] is not None:
            span = float(ch[fixed_key]) * shrink
        else:
            w = float(ch.get("weight", 1.0))
            span = remaining * (w / flex_weight_sum) if flex_weight_sum > 0 else 0.0
        results.append((cursor, span))
        cursor += span + eff_gap
    return results, round(eff_gap, 2), round(trailing_void, 2)


def _apply_cross_alignment(
    origin: float,
    avail: float,
    desired: Optional[float],
    align: str,
) -> Tuple[float, float]:
    if desired is None or desired >= avail:
        return origin, avail
    if align == "start":
        return origin, desired
    if align == "end":
        return origin + (avail - desired), desired
    if align == "center":
        return origin + (avail - desired) / 2.0, desired
    return origin, avail


def _solve_node(
    node: Dict[str, Any],
    x: float,
    y: float,
    w: float,
    h: float,
    flat_nodes: List[Dict[str, Any]],
    node_index: Dict[str, Dict[str, Any]],
    auto_id_counter: List[int],
    depth: int = 0,
):
    ntype = node.get("type", "box")
    nid = node.get("id")
    if not nid:
        auto_id_counter[0] += 1
        nid = f"node_{auto_id_counter[0]:03d}"

    # Optional explicit max_width_pt / max_height_pt centering for leaf or container
    align_x = node.get("align_x", "center")
    align_y = node.get("align_y", "center")
    eff_x, eff_w = _apply_cross_alignment(x, w, node.get("max_width_pt"), align_x)
    eff_y, eff_h = _apply_cross_alignment(y, h, node.get("max_height_pt"), align_y)

    # For op_circle, keep strictly square centered inside allocated box
    if ntype == "op_circle":
        diam = float(node.get("diameter_pt", min(eff_w, eff_h, 24.0)))
        eff_x = eff_x + (eff_w - diam) / 2.0
        eff_y = eff_y + (eff_h - diam) / 2.0
        eff_w = diam
        eff_h = diam

    solved_entry = {
        k: v for k, v in node.items() if k not in ("children",)
    }
    solved_entry["id"] = nid
    solved_entry["type"] = ntype
    solved_entry["depth"] = depth
    solved_entry["bbox"] = {
        "x": round(eff_x, 2),
        "y": round(eff_y, 2),
        "w": round(eff_w, 2),
        "h": round(eff_h, 2),
    }

    flat_nodes.append(solved_entry)
    node_index[nid] = solved_entry

    children = node.get("children", [])
    if not children:
        return

    # Compute inner content rectangle
    default_pad = 12.0 if ntype == "stage" else 0.0
    pt, pr, pb, pl = _norm_padding(node.get("padding"), default=default_pad)

    inner_x = eff_x + pl
    inner_y = eff_y + pt
    inner_w = max(0.0, eff_w - pl - pr)
    inner_h = max(0.0, eff_h - pt - pb)

    if ntype == "stage":
        hstyle = node.get("header_style", "architectural")
        if node.get("title"):
            if hstyle in ("architectural", "stripe"):
                header_h = float(node.get("header_height_pt", 26.0))
                solved_entry["header_height_pt"] = header_h
                inner_y = eff_y + header_h + max(8.0, pt * 0.75)
                inner_h = max(0.0, (eff_y + eff_h - pb) - inner_y)
            elif hstyle == "top_rule":
                inner_y = eff_y + max(16.0, pt + 4.0)
                inner_h = max(0.0, (eff_y + eff_h - pb) - inner_y)
            elif hstyle in ("dashed", "minimal", "tag"):
                inner_y = eff_y + max(22.0, pt + 10.0)
                inner_h = max(0.0, (eff_y + eff_h - pb) - inner_y)

    # Determine child layout direction
    justify = node.get("justify", "breathing")
    if ntype == "hbox" or (ntype == "stage" and node.get("layout", "vbox") == "hbox"):
        gap = float(node.get("gap", 12.0))
        segs, eff_gap, trailing_void = _allocate_segments(children, inner_w, gap, axis="x", justify=justify)
        solved_entry["_layout_metrics"] = {"axis": "x", "eff_gap": eff_gap, "trailing_void": trailing_void, "pad_end": pr, "pad_start": pl}
        cross_align = node.get("cross_align", "stretch")
        for ch, (dx, cw) in zip(children, segs):
            cy, ch_h = _apply_cross_alignment(inner_y, inner_h, ch.get("height_pt"), ch.get("align_y", cross_align))
            _solve_node(ch, inner_x + dx, cy, cw, ch_h, flat_nodes, node_index, auto_id_counter, depth + 1)
    else:
        # vbox or default stage vbox
        gap = float(node.get("gap", 10.0))
        segs, eff_gap, trailing_void = _allocate_segments(children, inner_h, gap, axis="y", justify=justify)
        solved_entry["_layout_metrics"] = {"axis": "y", "eff_gap": eff_gap, "trailing_void": trailing_void, "pad_end": pb, "pad_start": pt}
        cross_align = node.get("cross_align", "stretch")
        for ch, (dy, ch_h) in zip(children, segs):
            cx, cw = _apply_cross_alignment(inner_x, inner_w, ch.get("width_pt"), ch.get("align_x", cross_align))
            _solve_node(ch, cx, inner_y + dy, cw, ch_h, flat_nodes, node_index, auto_id_counter, depth + 1)


def _port_point(bbox: Dict[str, float], port_spec: str) -> Tuple[float, float, str]:
    """Compute (x, y, side) from port string like 'right', 'left:0.3', 'bottom:0.7'."""
    parts = port_spec.split(":")
    side = parts[0].strip().lower()
    frac = float(parts[1]) if len(parts) > 1 else 0.5
    x, y, w, h = bbox["x"], bbox["y"], bbox["w"], bbox["h"]
    if side == "left":
        return (x, y + h * frac, "left")
    if side == "right":
        return (x + w, y + h * frac, "right")
    if side == "top":
        return (x + w * frac, y, "top")
    if side == "bottom":
        return (x + w * frac, y + h, "bottom")
    return (x + w / 2.0, y + h / 2.0, "center")


def _auto_ports(b1: Dict[str, float], b2: Dict[str, float]) -> Tuple[str, str]:
    c1x, c1y = b1["x"] + b1["w"] / 2.0, b1["y"] + b1["h"] / 2.0
    c2x, c2y = b2["x"] + b2["w"] / 2.0, b2["y"] + b2["h"] / 2.0
    dx = c2x - c1x
    dy = c2y - c1y
    # Check horizontal vs vertical separation
    h_sep = max(b2["x"] - (b1["x"] + b1["w"]), b1["x"] - (b2["x"] + b2["w"]))
    v_sep = max(b2["y"] - (b1["y"] + b1["h"]), b1["y"] - (b2["y"] + b2["h"]))
    if h_sep >= v_sep:
        return ("right", "left") if dx >= 0 else ("left", "right")
    return ("bottom", "top") if dy >= 0 else ("top", "bottom")


def _route_edge(edge: Dict[str, Any], node_index: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    src = node_index.get(edge["from"])
    dst = node_index.get(edge["to"])
    if not src or not dst:
        raise KeyError(f"Edge references missing node: {edge['from']} -> {edge['to']}")

    b1, b2 = src["bbox"], dst["bbox"]
    fp = edge.get("from_port", "auto")
    tp = edge.get("to_port", "auto")
    if fp == "auto" or tp == "auto":
        afp, atp = _auto_ports(b1, b2)
        if fp == "auto":
            fp = afp
        if tp == "auto":
            tp = atp

    x1, y1, s1 = _port_point(b1, fp)
    x2, y2, s2 = _port_point(b2, tp)

    bend = edge.get("bend", "auto")
    pts: List[List[float]] = [[round(x1, 2), round(y1, 2)]]

    if bend == "straight":
        pts.append([round(x2, 2), round(y2, 2)])
    elif bend == "elbow_hv":
        pts.append([round(x2, 2), round(y1, 2)])
        pts.append([round(x2, 2), round(y2, 2)])
    elif bend == "elbow_vh":
        pts.append([round(x1, 2), round(y2, 2)])
        pts.append([round(x2, 2), round(y2, 2)])
    elif bend == "u_top":
        clearance = float(edge.get("clearance_pt", 14.0))
        top_y = min(y1, y2, b1["y"], b2["y"]) - clearance
        pts.extend([[round(x1, 2), round(top_y, 2)], [round(x2, 2), round(top_y, 2)], [round(x2, 2), round(y2, 2)]])
    elif bend == "u_bottom":
        clearance = float(edge.get("clearance_pt", 14.0))
        bot_y = max(y1, y2, b1["y"] + b1["h"], b2["y"] + b2["h"]) + clearance
        pts.extend([[round(x1, 2), round(bot_y, 2)], [round(x2, 2), round(bot_y, 2)], [round(x2, 2), round(y2, 2)]])
    elif bend == "auto":
        # Smart orthogonal routing
        if abs(y1 - y2) <= 3.0 and s1 in ("left", "right") and s2 in ("left", "right"):
            ym = round((y1 + y2) / 2.0, 2)
            pts = [[round(x1, 2), ym], [round(x2, 2), ym]]
        elif abs(x1 - x2) <= 3.0 and s1 in ("top", "bottom") and s2 in ("top", "bottom"):
            xm = round((x1 + x2) / 2.0, 2)
            pts = [[xm, round(y1, 2)], [xm, round(y2, 2)]]
        elif s1 in ("left", "right") and s2 in ("left", "right"):
            mx = round((x1 + x2) / 2.0, 2)
            pts.extend([[mx, round(y1, 2)], [mx, round(y2, 2)], [round(x2, 2), round(y2, 2)]])
        elif s1 in ("top", "bottom") and s2 in ("top", "bottom"):
            # Keep horizontal bus strictly in the gap right below src (or right above dst)
            # so vertically centered shorter siblings in the destination row are never crossed
            if "mid_y_offset_pt" in edge:
                my = round(y1 + float(edge["mid_y_offset_pt"]), 2)
            elif s1 == "bottom" and s2 == "top" and y2 > y1:
                my = round(y1 + min(8.0, (y2 - y1) * 0.45), 2)
            elif s1 == "top" and s2 == "bottom" and y1 > y2:
                my = round(y1 - min(8.0, (y1 - y2) * 0.45), 2)
            else:
                my = round((y1 + y2) / 2.0, 2)
            pts.extend([[round(x1, 2), my], [round(x2, 2), my], [round(x2, 2), round(y2, 2)]])
        elif s1 in ("left", "right") and s2 in ("top", "bottom"):
            pts.extend([[round(x2, 2), round(y1, 2)], [round(x2, 2), round(y2, 2)]])
        else:
            pts.extend([[round(x1, 2), round(y2, 2)], [round(x2, 2), round(y2, 2)]])

    out_edge = dict(edge)
    out_edge["from_port_resolved"] = fp
    out_edge["to_port_resolved"] = tp
    out_edge["points"] = pts
    return out_edge


def _solve_wedge(wedge: Dict[str, Any], node_index: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    src = node_index.get(wedge["from"])
    dst = node_index.get(wedge["to"])
    if not src or not dst:
        raise KeyError(f"Wedge references missing node: {wedge['from']} -> {wedge['to']}")
    b1, b2 = src["bbox"], dst["bbox"]
    fs = wedge.get("from_side", "right")
    ts = wedge.get("to_side", "left")

    def side_endpoints(b: Dict[str, float], side: str, inset: float = 3.0):
        x, y, w, h = b["x"], b["y"], b["w"], b["h"]
        if side == "right":
            return ([x + w, y + inset], [x + w, y + h - inset])
        if side == "left":
            return ([x, y + inset], [x, y + h - inset])
        if side == "bottom":
            return ([x + inset, y + h], [x + w - inset, y + h])
        if side == "top":
            return ([x + inset, y], [x + w - inset, y])
        return ([x + w, y + inset], [x + w, y + h - inset])

    p1a, p1b = side_endpoints(b1, fs, float(wedge.get("inset_pt", 3.0)))
    p2a, p2b = side_endpoints(b2, ts, float(wedge.get("inset_pt", 4.0)))
    out = dict(wedge)
    out["polygon"] = [
        [round(p1a[0], 2), round(p1a[1], 2)],
        [round(p2a[0], 2), round(p2a[1], 2)],
        [round(p2b[0], 2), round(p2b[1], 2)],
        [round(p1b[0], 2), round(p1b[1], 2)],
    ]
    return out


def _preflight_checks(nodes: List[Dict[str, Any]], font_tiers: Dict[str, float]) -> List[Dict[str, str]]:
    warnings: List[Dict[str, str]] = []
    leaf_types = {"box", "token_rail", "formula", "chart", "image", "op_circle", "matrix", "svg_motif"}
    leaves = [n for n in nodes if n["type"] in leaf_types]

    # 1. Text overflow & hollow-box void heuristics
    for n in leaves:
        b = n["bbox"]
        if n["type"] == "box":
            title = n.get("title", "")
            subtitle = n.get("subtitle", "")
            fsize = font_tiers.get(n.get("font_tier", "T2"), font_tiers["T2"])
            usable_w = max(12.0, b["w"] - 14.0)
            est_lines_title = sum(max(1, math.ceil(len(line) * fsize * 0.54 / usable_w)) for line in title.split("\n")) if title else 0
            sub_fsize = font_tiers["T3"]
            est_lines_sub = sum(max(1, math.ceil(len(line) * sub_fsize * 0.52 / usable_w)) for line in subtitle.split("\n")) if subtitle else 0
            rail_h = 16.0 if n.get("token_rail") else 0.0
            est_h = est_lines_title * (fsize * 1.28) + est_lines_sub * (sub_fsize * 1.25) + rail_h + 10.0
            if est_h > b["h"] + 2.0:
                warnings.append({
                    "code": "TEXT_HEIGHT_TIGHT",
                    "node": n["id"],
                    "detail": f"Estimated content height {est_h:.1f}pt exceeds box height {b['h']:.1f}pt (title='{title[:24]}').",
                })
            if est_lines_title >= 3:
                warnings.append({
                    "code": "TITLE_WRAP_EXCESS",
                    "node": n["id"],
                    "detail": f"Title '{title[:28]}' likely wraps to {est_lines_title} lines in width {b['w']:.1f}pt.",
                })
            if b["h"] > max(est_h * 2.2, est_h + 44.0):
                warnings.append({
                    "code": "HOLLOW_BOX_VOID",
                    "node": n["id"],
                    "detail": f"Box height {b['h']:.1f}pt is much larger than content (~{est_h:.1f}pt); tighten height or add internal visual encoding.",
                })
        elif n["type"] == "formula":
            expr = n.get("expr", "")
            is_multiline = ("\\\\" in expr) or ("\\begin{" in expr)
            est_h = (52.0 if is_multiline else 24.0) + (16.0 if n.get("caption") else 0.0) + 12.0
            if b["h"] > max(est_h * 2.0, est_h + 40.0):
                warnings.append({
                    "code": "HOLLOW_BOX_VOID",
                    "node": n["id"],
                    "detail": f"Formula container '{n['id']}' height {b['h']:.1f}pt leaves large vertical dead-space (content ~{est_h:.1f}pt). Set explicit tight height_pt.",
                })

    # 2. Sibling stage chrome consistency check (规矩检查)
    stages_by_depth: Dict[int, set] = {}
    for n in nodes:
        if n["type"] == "stage":
            hs = n.get("header_style", "architectural")
            stages_by_depth.setdefault(n["depth"], set()).add(hs)
    for d, styles in stages_by_depth.items():
        if len(styles) > 1:
            warnings.append({
                "code": "MIXED_STAGE_CHROME",
                "node": f"depth_{d}_stages",
                "detail": f"Sibling stages at depth {d} mix inconsistent header styles: {sorted(styles)}. Unify stage chrome for architectural discipline.",
            })

    # 2b. Breathing-spacing & trailing-void audit on every stage/container (既不过大空洞，也不过紧贴边)
    for n in nodes:
        lm = n.get("_layout_metrics")
        if not lm:
            continue
        tv = float(lm.get("trailing_void", 0.0))
        pad_end = float(lm.get("pad_end", 10.0))
        eff_gap = float(lm.get("eff_gap", 10.0))
        total_end_space = pad_end + tv
        if n["type"] == "stage":
            if tv > 10.0 or total_end_space > max(22.0, lm.get("pad_start", 10.0) + 12.0):
                warnings.append({
                    "code": "STAGE_TRAILING_VOID",
                    "node": n["id"],
                    "detail": f"Stage '{n['id']}' has {total_end_space:.1f}pt empty band at trailing edge (pad={pad_end:.1f}pt + leftover={tv:.1f}pt). Tighten canvas height by ~{tv:.0f}pt or make a child flexible so breathing stays 8-16pt.",
                })
            if pad_end < 6.0:
                warnings.append({
                    "code": "BREATHING_TOO_TIGHT",
                    "node": n["id"],
                    "detail": f"Stage '{n['id']}' trailing padding {pad_end:.1f}pt is cramped (min breathing 6pt, golden 8-14pt).",
                })
            if eff_gap < 5.5:
                warnings.append({
                    "code": "BREATHING_TOO_TIGHT",
                    "node": n["id"],
                    "detail": f"Stage '{n['id']}' child gap {eff_gap:.1f}pt is too tight (min 6pt).",
                })
            elif eff_gap > 22.0:
                warnings.append({
                    "code": "GAP_TOO_WIDE",
                    "node": n["id"],
                    "detail": f"Stage '{n['id']}' child gap {eff_gap:.1f}pt is too loose (max breathing 20pt).",
                })

    # 3. Badge icon restraint check (克制徽标检查)
    badge_nodes = [n["id"] for n in nodes if n.get("badge_icon")]
    if len(badge_nodes) > 3:
        warnings.append({
            "code": "BADGE_CLUTTER",
            "node": ",".join(badge_nodes),
            "detail": f"{len(badge_nodes)} corner badge icons detected (recommended <= 3). Reserve badges for high-signal parameter states (frozen/trainable/lock).",
        })

    # 4. Leaf-to-leaf bounding-box overlap detection
    for i in range(len(leaves)):
        a = leaves[i]["bbox"]
        for j in range(i + 1, len(leaves)):
            b = leaves[j]["bbox"]
            ix = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
            iy = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
            if ix > 1.5 and iy > 1.5:
                warnings.append({
                    "code": "LEAF_OVERLAP",
                    "node": f"{leaves[i]['id']}<->{leaves[j]['id']}",
                    "detail": f"Overlap region {ix:.1f}x{iy:.1f}pt between '{leaves[i]['id']}' and '{leaves[j]['id']}'.",
                })
    return warnings


def solve_layout(spec: Dict[str, Any]) -> Dict[str, Any]:
    tokens = json.loads(TOKENS_PATH.read_text(encoding="utf-8"))
    canvas = _resolve_canvas(spec, tokens)
    font_tiers = _compute_font_scale(canvas["width_pt"], tokens)
    if "font_tiers" in spec:
        font_tiers.update(spec["font_tiers"])

    m = canvas["margin_pt"]
    root = spec["root"]
    flat_nodes: List[Dict[str, Any]] = []
    node_index: Dict[str, Dict[str, Any]] = {}
    _solve_node(
        root,
        x=m,
        y=m,
        w=canvas["width_pt"] - 2 * m,
        h=canvas["height_pt"] - 2 * m,
        flat_nodes=flat_nodes,
        node_index=node_index,
        auto_id_counter=[0],
        depth=0,
    )

    # Optional explicit floating nodes (absolute coordinates when needed, e.g., tiny corner legend)
    for fnode in spec.get("floating_nodes", []):
        b = fnode["bbox"]
        _solve_node(fnode, b["x"], b["y"], b["w"], b["h"], flat_nodes, node_index, [900], depth=99)

    solved_wedges = [_solve_wedge(w, node_index) for w in spec.get("wedges", [])]
    solved_edges = [_route_edge(e, node_index) for e in spec.get("edges", [])]
    warnings = _preflight_checks(flat_nodes, font_tiers)

    out_doc = {
        "schema_version": 2,
        "meta": spec.get("meta", {}),
        "canvas": canvas,
        "palette": spec.get("palette", tokens.get("default_palette", "earth_sage_sand")),
        "font_track": spec.get("font_track", tokens["typography"]["default_track"]),
        "font_tiers": font_tiers,
        "nodes": flat_nodes,
        "wedges": solved_wedges,
        "edges": solved_edges,
        "solver_warnings": warnings,
    }
    if spec.get("palette_file"):
        out_doc["palette_file"] = spec["palette_file"]
    return out_doc


def main():
    parser = argparse.ArgumentParser(description="Solve declarative figure_spec.json into exact layout coordinates.")
    parser.add_argument("--spec", required=True, help="Input figure_spec.json path")
    parser.add_argument("--out", required=True, help="Output layout_solved.json path")
    args = parser.parse_args()

    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    solved = solve_layout(spec)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(solved, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Solved {len(solved['nodes'])} nodes, {len(solved['edges'])} edges, {len(solved['wedges'])} wedges -> {out}")
    if solved["solver_warnings"]:
        print(f"Pre-flight warnings ({len(solved['solver_warnings'])}):")
        for w in solved["solver_warnings"]:
            print(f"  [{w['code']}] {w['node']}: {w['detail']}")
    else:
        print("Pre-flight layout checks: CLEAN (0 warnings)")


if __name__ == "__main__":
    main()
