#!/usr/bin/env python3
"""Search Color Hunt (https://colorhunt.co) palettes by tag/mood and adapt them into
print-safe, low-saturation CCF-A academic palettes (compatible with references/palettes.json).

Modes:
  1. Search & filter Color Hunt live:
     python scripts/colorhunt_palette.py search --tag earth --top 6 --preview work/ch_earth.png
     python scripts/colorhunt_palette.py search --tag sage --sort popular --top 6 --preview work/ch_sage.png
     python scripts/colorhunt_palette.py search --tag pastel --top 6 --json work/ch_pastel.json

  2. Adapt any 4 Color Hunt HEX colors into a full CCF-A role palette:
     python scripts/colorhunt_palette.py adapt --colors "#5D866C,#C2A68C,#E6D8C3,#F5F5F0" --id my_earth --out work/palette.json
     python scripts/colorhunt_palette.py adapt --colors "#5D866C,#C2A68C,#E6D8C3,#F5F5F0" --id my_earth --register
"""

from __future__ import annotations

import argparse
import colorsys
import json
import math
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

SKILL_ROOT = Path(__file__).resolve().parent.parent
PALETTES_PATH = SKILL_ROOT / "references" / "palettes.json"
FEED_URL = "https://colorhunt.co/php/feed.php"

RECOMMENDED_TAGS = [
    "earth", "sage", "pastel", "vintage", "nature",
    "coffee", "grey", "warm", "cold", "winter", "spring", "teal", "beige",
]


def hex_to_rgb01(h: str) -> Tuple[float, float, float]:
    s = h.strip().lstrip("#")
    return int(s[0:2], 16) / 255.0, int(s[2:4], 16) / 255.0, int(s[4:6], 16) / 255.0


def rgb01_to_hex(r: float, g: float, b: float) -> str:
    return "#{:02X}{:02X}{:02X}".format(
        max(0, min(255, int(round(r * 255)))),
        max(0, min(255, int(round(g * 255)))),
        max(0, min(255, int(round(b * 255)))),
    )


def hex_to_hsv(h: str) -> Tuple[float, float, float]:
    return colorsys.rgb_to_hsv(*hex_to_rgb01(h))


def hsv_to_hex(h: float, s: float, v: float) -> str:
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, max(0.0, min(1.0, s)), max(0.0, min(1.0, v)))
    return rgb01_to_hex(r, g, b)


def blend_hex(hex_a: str, hex_b: str, t: float) -> str:
    ra, ga, ba = hex_to_rgb01(hex_a)
    rb, gb, bb = hex_to_rgb01(hex_b)
    return rgb01_to_hex(ra + (rb - ra) * t, ga + (gb - ga) * t, ba + (bb - ba) * t)


def parse_colorhunt_code(code: str) -> List[str]:
    clean = code.strip().lstrip("#")
    if len(clean) != 24:
        return []
    return [f"#{clean[i:i+6].upper()}" for i in range(0, 24, 6)]


def fetch_colorhunt(tag: str = "earth", sort: str = "popular", pages: int = 2) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    seen = set()
    for step in range(max(1, pages)):
        payload = urllib.parse.urlencode({"step": step, "sort": sort, "tags": tag}).encode("utf-8")
        req = urllib.request.Request(
            FEED_URL,
            data=payload,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "X-Requested-With": "XMLHttpRequest",
                "Referer": f"https://colorhunt.co/palettes/{urllib.parse.quote(tag)}",
            },
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            batch = json.loads(resp.read().decode("utf-8"))
        if not batch:
            break
        for item in batch:
            code = item.get("code", "")
            if code in seen:
                continue
            seen.add(code)
            colors = parse_colorhunt_code(code)
            if len(colors) == 4:
                likes = int(str(item.get("likes", "0")).replace(",", "") or 0)
                results.append({
                    "code": code,
                    "url": f"https://colorhunt.co/palette/{code}",
                    "colors": colors,
                    "likes": likes,
                    "date": item.get("date", ""),
                })
    return results


def score_academic_freshness(colors: List[str], likes: int = 0) -> Tuple[bool, float, str]:
    """Filter out heavy/neon/clashing palettes and score suitability for fresh CCF-A diagrams."""
    hsvs = [hex_to_hsv(c) for c in colors]
    sats = [x[1] for x in hsvs]
    vals = [x[2] for x in hsvs]
    hues = [x[0] * 360.0 for x in hsvs]

    # Hard rejection 1: neon / loud bright color
    for s, v in zip(sats, vals):
        if s > 0.68 and v > 0.52:
            return False, -1.0, "rejected: loud/neon saturation"
        if s > 0.78:
            return False, -1.0, "rejected: excessive saturation"

    # Hard rejection 2: too dark / heavy mud (>= 2 dark colors)
    dark_count = sum(1 for v in vals if v < 0.32)
    if dark_count >= 2:
        return False, -1.0, "rejected: heavy dark palette"

    # Hard rejection 3: harsh high-sat red/green or blue/yellow clash
    colored_hues = [(h, s) for h, s, v in zip(hues, sats, vals) if s > 0.35 and v > 0.35]
    for i in range(len(colored_hues)):
        for j in range(i + 1, len(colored_hues)):
            diff = abs(colored_hues[i][0] - colored_hues[j][0])
            diff = min(diff, 360.0 - diff)
            if 150.0 <= diff <= 180.0 and min(colored_hues[i][1], colored_hues[j][1]) > 0.45:
                return False, -1.0, "rejected: harsh complementary clash"

    mean_sat = sum(sats) / 4.0
    max_val = max(vals)
    min_val = min(vals)

    # Ideal academic freshness: low-mid mean saturation (0.12 - 0.36), airy light anchor (>= 0.88),
    # composed mid-dark border anchor (0.35 - 0.68), high community validation.
    sat_score = max(0.0, 1.0 - abs(mean_sat - 0.24) / 0.28)
    light_score = 1.0 if max_val >= 0.90 else (0.6 if max_val >= 0.82 else 0.1)
    anchor_score = 1.0 if (0.35 <= min_val <= 0.68) else (0.65 if min_val < 0.78 else 0.3)
    pop_score = min(1.0, math.log10(max(10, likes)) / 4.2)

    total = round(sat_score * 0.38 + light_score * 0.24 + anchor_score * 0.18 + pop_score * 0.20, 4)
    return True, total, f"mean_sat={mean_sat:.2f}, range=[{min_val:.2f},{max_val:.2f}]"


def _make_role_from_hex(base_hex: str, is_neutral: bool = False) -> Dict[str, str]:
    """Convert any raw swatch color into print-safe (fill, stroke, text, token) academic role."""
    h, s, v = hex_to_hsv(base_hex)
    if is_neutral:
        fill = hsv_to_hex(h, min(s, 0.05), max(0.95, min(0.97, v)))
        stroke = hsv_to_hex(h, min(s, 0.10), 0.60)
        text = "#111111"
        token = hsv_to_hex(h, min(s, 0.07), 0.86)
        return {"fill": fill, "stroke": stroke, "text": text, "token": token}

    # Paper-tint fill (whisper light), composed deep stroke, crisp black text (zero rainbow/faded text)
    fill_s = max(0.04, min(0.11, s * 0.32))
    fill = hsv_to_hex(h, fill_s, 0.955)
    stroke_s = max(0.14, min(0.42, s * 0.92))
    stroke_v = max(0.36, min(0.58, v if 0.36 <= v <= 0.58 else (0.50 if v > 0.58 else 0.42)))
    stroke = hsv_to_hex(h, stroke_s, stroke_v)
    text = "#111111"
    token = hsv_to_hex(h, max(0.08, min(0.26, s * 0.60)), 0.82)
    return {"fill": fill, "stroke": stroke, "text": text, "token": token}


def adapt_colorhunt_to_academic(
    colors: List[str],
    palette_id: str,
    display_name: Optional[str] = None,
    source_note: str = "Adapted from Color Hunt",
) -> Dict[str, Any]:
    """Deterministically map 4 raw Color Hunt HEX colors into a full CCF-A academic palette."""
    if len(colors) != 4:
        raise ValueError("Expected exactly 4 HEX colors from Color Hunt.")

    # Sort by saturation & lightness to assign semantic roles cleanly
    enriched = []
    for c in colors:
        h, s, v = hex_to_hsv(c)
        enriched.append({"hex": c.upper(), "h": h, "s": s, "v": v})

    # Lightest swatch -> stage/alabaster neutral anchor
    by_val_desc = sorted(enriched, key=lambda x: (-x["v"], x["s"]))
    lightest = by_val_desc[0]

    # Remaining 3 sorted by saturation descending to pick primary, stone/secondary, accent
    rem = [x for x in enriched if x is not lightest]
    # Pick primary = most composed chromatic swatch (preferring cool/botanical or balanced saturation)
    rem_sorted = sorted(rem, key=lambda x: (abs(x["v"] - 0.52) - x["s"] * 0.35))
    primary_raw = rem_sorted[0]
    stone_raw = sorted(rem_sorted[1:], key=lambda x: -x["v"])[0]
    other_raw = [x for x in rem_sorted[1:] if x is not stone_raw][0]

    primary = _make_role_from_hex(primary_raw["hex"])
    stone = _make_role_from_hex(stone_raw["hex"])
    # Make stone slightly warmer/quieter paper wash
    sh, ss, sv = hex_to_hsv(stone_raw["hex"])
    stone["fill"] = hsv_to_hex(sh, min(0.09, max(0.04, ss * 0.35)), 0.955)
    stone["stroke"] = hsv_to_hex(sh, min(0.28, max(0.14, ss * 0.75)), 0.58)
    stone["text"] = "#111111"
    stone["token"] = hsv_to_hex(sh, min(0.22, max(0.08, ss * 0.55)), 0.85)

    neutral = _make_role_from_hex(lightest["hex"], is_neutral=True)
    accent = _make_role_from_hex(other_raw["hex"])

    # Secondary = harmonious bridge between primary and stone (zero clash)
    sec_hex = blend_hex(primary_raw["hex"], stone_raw["hex"], 0.35)
    secondary = _make_role_from_hex(sec_hex)

    # Hero = elevated luminance/saturation step so core innovation pops clearly even in grayscale!
    ph, ps, pv = hex_to_hsv(primary_raw["hex"])
    hero = {
        "fill": hsv_to_hex(ph, max(0.10, min(0.24, ps * 0.62)), 0.85),
        "stroke": hsv_to_hex(ph, max(0.18, min(0.45, ps * 0.95)), 0.34),
        "text": "#000000",
        "token": primary["stroke"],
    }
    # Deep anchor = compact low-luminance block/token anchor with crisp white text
    deep_anchor = {
        "fill": primary["stroke"],
        "stroke": hsv_to_hex(ph, max(0.18, min(0.45, ps * 0.95)), 0.30),
        "text": "#FFFFFF",
        "token": primary["stroke"],
    }

    lh, ls, lv = hex_to_hsv(lightest["hex"])
    stage_bg = hsv_to_hex(lh, min(0.03, ls), 0.98)
    stage_border = hsv_to_hex(lh, min(0.10, max(0.04, ls)), 0.68)
    stage_header_bg = neutral["fill"]
    ink = "#000000"
    muted_ink = "#1A1A1A"
    connector = hsv_to_hex(primary_raw["h"], min(0.16, primary_raw["s"] * 0.40), 0.33)

    chart_series = [
        primary["stroke"],
        neutral["token"],
        accent["stroke"],
        secondary["stroke"],
        stone["stroke"],
    ]

    return {
        "id": palette_id,
        "name": display_name or f"Color Hunt Custom ({palette_id})",
        "colorhunt_origin": [c.upper() for c in colors],
        "colorhunt_likes": source_note,
        "vibe": f"Auto-adapted from Color Hunt {', '.join(c.upper() for c in colors)} with 4-step grayscale luminance hierarchy.",
        "canvas_bg": "#FFFFFF",
        "stage_bg": stage_bg,
        "stage_border": stage_border,
        "stage_header_bg": stage_header_bg,
        "ink": ink,
        "muted_ink": muted_ink,
        "text_on_dark": "#FFFFFF",
        "connector": connector,
        "roles": {
            "neutral": neutral,
            "stone": stone,
            "primary": primary,
            "secondary": secondary,
            "hero": hero,
            "accent": accent,
            "deep_anchor": deep_anchor,
        },
        "chart_series": chart_series,
    }


def _hex_to_gray_hex(h: str) -> str:
    r, g, b = hex_to_rgb01(h)
    y = int(round((0.299 * r + 0.587 * g + 0.114 * b) * 255))
    return f"#{y:02X}{y:02X}{y:02X}"


def _gray_luma(h: str) -> float:
    r, g, b = hex_to_rgb01(h)
    return 0.299 * r + 0.587 * g + 0.114 * b


def render_candidates_sheet(candidates: List[Dict[str, Any]], tag: str, out_path: Path):
    """Render a clean Swiss / Pantone editorial print specimen (zero rounded SaaS cards or pill chips)."""
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial"]
    plt.rcParams["axes.unicode_minus"] = False

    n = len(candidates)
    cols = 2
    rows = max(1, math.ceil(n / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(12.2, 2.55 * rows + 0.85), dpi=190)
    fig.patch.set_facecolor("#FFFFFF")
    plt.subplots_adjust(left=0.03, right=0.97, top=0.87, bottom=0.04, wspace=0.08, hspace=0.28)
    fig.text(
        0.03, 0.945,
        f"COLOR HUNT '{tag.upper()}' ACADEMIC SPECIMEN",
        fontsize=12.5, fontweight="bold", color="#000000", ha="left", va="center",
    )
    fig.text(
        0.03, 0.912,
        "Filtered for fresh low-saturation CCF-A figures — 4-step grayscale luminance strip shown beneath each palette",
        fontsize=8.2, color="#333333", ha="left", va="center",
    )

    axes_flat = list(axes.flat) if hasattr(axes, "flat") else [axes]
    roles_order = ["neutral", "stone", "primary", "hero", "accent", "deep_anchor"]

    for idx, ax in enumerate(axes_flat):
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 56)
        ax.axis("off")
        if idx >= n:
            continue
        item = candidates[idx]
        pal = item["adapted"]

        ax.plot([0, 100], [55.0, 55.0], color="#111111", lw=0.95)
        ax.text(0.0, 50.0, f"[{chr(65 + idx)}] {pal['id']}", fontsize=9.2, fontweight="bold", color="#000000", va="center")
        ax.text(0.0, 44.4, f"likes: {item['likes']:,} · score: {item['score']:.2f} · origin: {' '.join(item['colors'])}",
                fontsize=7.0, color="#333333", va="center")

        ow = 4.6
        ox0 = 100.0 - len(item["colors"]) * ow
        for j, ch in enumerate(item["colors"]):
            ax.add_patch(Rectangle((ox0 + j * ow, 46.8), ow, 5.2, facecolor=ch, edgecolor="#FFFFFF", lw=0.4))

        sw = 100.0 / len(roles_order)
        y_color, h_color = 21.0, 19.0
        y_gray, h_gray = 13.8, 6.2
        for i, rname in enumerate(roles_order):
            r = pal["roles"][rname]
            x = i * sw
            lbl = "anchor" if rname == "deep_anchor" else rname
            ec = r["stroke"] if rname == "hero" else "#FFFFFF"
            lw = 1.35 if rname == "hero" else 0.5
            ax.add_patch(Rectangle((x, y_color), sw, h_color, facecolor=r["fill"], edgecolor=ec, lw=lw, zorder=3 if rname == "hero" else 2))
            if rname in ("primary", "hero", "accent"):
                ax.add_patch(Rectangle((x, y_color + h_color - 1.6), sw, 1.6, facecolor=r["stroke"], edgecolor="none", zorder=4))
            txt_c = "#FFFFFF" if rname == "deep_anchor" else "#000000"
            ax.text(x + sw / 2.0, y_color + 12.0, lbl, fontsize=7.4, fontweight="bold", color=txt_c, ha="center", va="center", zorder=5)
            ax.text(x + sw / 2.0, y_color + 5.8, r["fill"], fontsize=6.2, color=txt_c, ha="center", va="center", zorder=5)

            g_hex = _hex_to_gray_hex(r["fill"])
            luma_pct = int(round(_gray_luma(r["fill"]) * 100))
            ax.add_patch(Rectangle((x, y_gray), sw, h_gray, facecolor=g_hex, edgecolor="#FFFFFF", lw=0.5, zorder=2))
            g_txt = "#FFFFFF" if luma_pct < 55 else "#000000"
            ax.text(x + sw / 2.0, y_gray + h_gray / 2.0, f"Y={luma_pct}%", fontsize=5.8, color=g_txt, ha="center", va="center", zorder=3)

        ax.text(0.0, 6.2, "Chart Series", fontsize=7.0, fontweight="bold", color="#000000", va="center")
        series = pal["chart_series"]
        cx0 = 18.0
        cw = (100.0 - cx0) / len(series)
        for j, ch in enumerate(series):
            cx = cx0 + j * cw
            ax.add_patch(Rectangle((cx, 3.0), cw - 0.8, 6.4, facecolor=ch, edgecolor="none"))
            c_txt = "#FFFFFF" if _gray_luma(ch) < 0.62 else "#000000"
            ax.text(cx + (cw - 0.8) / 2.0, 6.2, ch, fontsize=5.8, fontweight="bold", color=c_txt, ha="center", va="center")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=190, facecolor="#FFFFFF")
    plt.close(fig)


def cmd_search(args):
    raw = fetch_colorhunt(tag=args.tag, sort=args.sort, pages=args.pages)
    kept: List[Dict[str, Any]] = []
    for idx, item in enumerate(raw):
        ok, sc, note = score_academic_freshness(item["colors"], item["likes"])
        if not ok:
            continue
        pid = f"ch_{args.tag.replace(' ', '_')}_{idx+1:02d}"
        adapted = adapt_colorhunt_to_academic(
            item["colors"],
            palette_id=pid,
            display_name=f"Color Hunt {args.tag.title()} #{idx+1}",
            source_note=f"{item['likes']:,} likes · {item['url']}",
        )
        kept.append({
            "code": item["code"],
            "url": item["url"],
            "colors": item["colors"],
            "likes": item["likes"],
            "date": item["date"],
            "score": sc,
            "note": note,
            "adapted": adapted,
        })

    kept.sort(key=lambda x: (-x["score"], -x["likes"]))
    top = kept[: args.top]

    print(f"Color Hunt tag='{args.tag}' (fetched {len(raw)}, passed freshness filter: {len(kept)}, showing top {len(top)}):")
    for i, item in enumerate(top):
        print(f"  [{chr(65+i)}] {' '.join(item['colors'])} | likes={item['likes']:>6,} | score={item['score']:.3f} | {item['url']}")

    if args.json:
        out_j = Path(args.json)
        out_j.parent.mkdir(parents=True, exist_ok=True)
        out_j.write_text(json.dumps(top, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Saved JSON candidates: {out_j}")

    if args.preview and top:
        out_p = Path(args.preview)
        render_candidates_sheet(top, args.tag, out_p)
        print(f"Saved preview swatch sheet: {out_p}")


def cmd_adapt(args):
    colors = [c.strip() for c in args.colors.replace(" ", ",").split(",") if c.strip()]
    colors = [c if c.startswith("#") else f"#{c}" for c in colors]
    pal = adapt_colorhunt_to_academic(
        colors,
        palette_id=args.id,
        display_name=args.name or f"Color Hunt ({args.id})",
        source_note=args.note or f"Color Hunt custom ({', '.join(colors)})",
    )

    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(pal, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Saved adapted academic palette JSON: {out_p}")

    if args.register:
        db = json.loads(PALETTES_PATH.read_text(encoding="utf-8"))
        entry = {k: v for k, v in pal.items() if k != "id"}
        db["palettes"][args.id] = entry
        PALETTES_PATH.write_text(json.dumps(db, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Registered palette '{args.id}' into {PALETTES_PATH}")

    if not args.out and not args.register:
        print(json.dumps(pal, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description="Search Color Hunt palettes and adapt them for CCF-A PPTX figures.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_search = sub.add_parser("search", help="Search live Color Hunt palettes by tag and filter for CCF-A freshness.")
    p_search.add_argument("--tag", default="earth", help=f"Color Hunt tag/keyword (e.g. {', '.join(RECOMMENDED_TAGS[:8])})")
    p_search.add_argument("--sort", choices=["popular", "new", "random"], default="popular")
    p_search.add_argument("--pages", type=int, default=2, help="Number of feed pages (40 palettes/page)")
    p_search.add_argument("--top", type=int, default=6, help="Number of top filtered candidates to return")
    p_search.add_argument("--json", default=None, help="Optional output JSON file for candidates")
    p_search.add_argument("--preview", default=None, help="Optional output PNG comparison swatch sheet")
    p_search.set_defaults(func=cmd_search)

    p_adapt = sub.add_parser("adapt", help="Adapt any 4 Color Hunt HEX colors into a full CCF-A academic palette.")
    p_adapt.add_argument("--colors", required=True, help="Comma-separated 4 HEX colors, e.g. '#5D866C,#C2A68C,#E6D8C3,#F5F5F0'")
    p_adapt.add_argument("--id", required=True, help="Palette ID key (e.g. earth_custom_01)")
    p_adapt.add_argument("--name", default=None, help="Human-readable palette name")
    p_adapt.add_argument("--note", default=None, help="Source note / URL")
    p_adapt.add_argument("--out", default=None, help="Write standalone project palette JSON")
    p_adapt.add_argument("--register", action="store_true", help="Register directly into references/palettes.json")
    p_adapt.set_defaults(func=cmd_adapt)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
