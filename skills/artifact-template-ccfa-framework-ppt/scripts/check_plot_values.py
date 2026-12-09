"""Check straight-line PPTX series against independently supplied data and axis scales.

Coordinates in the contract use 96 dpi slide pixels. Native Chart objects are outside
the scope of this tool. Group scaling and translation are supported.
"""
import argparse
import json
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import BadZipFile, ZipFile

NS = {"p": "http://schemas.openxmlformats.org/presentationml/2006/main",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
EMU_PER_PX = 9525


def numbers(element, attrs):
    if element is None:
        raise ValueError("missing shape or group coordinates")
    return tuple(float(element.attrib[key]) for key in attrs)


def verify_orientation(xfrm):
    if xfrm is None or int(xfrm.get("rot", "0")) != 0:
        raise ValueError("missing transform or unsupported rotation")
    if any(xfrm.get(key, "0") not in ("false", "0") for key in ("flipH", "flipV")):
        raise ValueError("flipped geometry requires a different calibration")


def slide_points(shape, parents):
    xfrm = shape.find("p:spPr/a:xfrm", NS)
    verify_orientation(xfrm)
    x, y = numbers(xfrm.find("a:off", NS), ("x", "y"))
    w, h = numbers(xfrm.find("a:ext", NS), ("cx", "cy"))
    paths = shape.findall("p:spPr/a:custGeom/a:pathLst/a:path", NS)
    if len(paths) != 1:
        raise ValueError("expected one editable custom path")
    path = paths[0]
    pw, ph = numbers(path, ("w", "h"))
    if min(pw, ph) <= 0:
        raise ValueError("invalid path coordinate range")
    points = []
    for i, command in enumerate(path):
        tag = command.tag.split("}")[-1]
        if tag == "close" and i == len(path) - 1:
            continue
        if tag != ("moveTo" if i == 0 else "lnTo"):
            raise ValueError("expected a single straight-line series")
        px, py = numbers(command.find("a:pt", NS), ("x", "y"))
        points.append((x + w * px / pw, y + h * py / ph))

    ancestor = parents.get(shape)
    while ancestor is not None:
        if ancestor.tag == "{%s}grpSp" % NS["p"]:
            group = ancestor.find("p:grpSpPr/a:xfrm", NS)
            verify_orientation(group)
            gx, gy = numbers(group.find("a:off", NS), ("x", "y"))
            gw, gh = numbers(group.find("a:ext", NS), ("cx", "cy"))
            ox, oy = numbers(group.find("a:chOff", NS), ("x", "y"))
            ow, oh = numbers(group.find("a:chExt", NS), ("cx", "cy"))
            if min(ow, oh) <= 0:
                raise ValueError("undefined group scale")
            points = [(gx+(px-ox)*gw/ow, gy+(py-oy)*gh/oh) for px, py in points]
        ancestor = parents.get(ancestor)
    return [(px/EMU_PER_PX, py/EMU_PER_PX) for px, py in points]


def expected_points(plot, values):
    axes = plot["axes"]
    if len(axes) < 2 or len(set(axes)) != len(axes) or len(values) != len(axes):
        raise ValueError("axis IDs must be unique and match the number of values")
    low, high = plot["range"]
    if not math.isfinite(low) or not math.isfinite(high) or low >= high:
        raise ValueError("invalid axis range")
    if any(not math.isfinite(v) or not low <= v <= high for v in values):
        raise ValueError("non-finite or out-of-range score")
    fractions = [(v-low)/(high-low) for v in values]
    if plot["type"] == "radar":
        x, y = plot["origin"]
        radius = plot["radius"]
        if radius <= 0 or plot["direction"] not in (-1, 1):
            raise ValueError("invalid radar scale or direction")
        step = plot["direction"] * 360 / len(axes)
        angles = [math.radians(plot["start_degrees"]+i*step) for i in range(len(axes))]
        return [(x+radius*r*math.cos(a), y+radius*r*math.sin(a)) for r, a in zip(fractions, angles)]
    if plot["type"] == "profile":
        xs = plot["x_positions"]
        bottom, top = plot["y_at_min"], plot["y_at_max"]
        if len(xs) != len(axes) or len(set(xs)) != len(xs) or bottom == top:
            raise ValueError("invalid profile calibration")
        return [(x, bottom+(top-bottom)*fraction) for x, fraction in zip(xs, fractions)]
    raise ValueError("unknown plot type")


def check(pptx, contract):
    config = json.loads(contract.read_text(encoding="utf-8-sig"))
    tol = config["tolerance_px"]
    if not math.isfinite(tol) or tol <= 0:
        raise ValueError("invalid pixel tolerance")
    with ZipFile(pptx) as archive:
        slide = ET.fromstring(archive.read(f"ppt/slides/slide{int(config['slide'])}.xml"))
    parents = {child: node for node in slide.iter() for child in node}
    by_name = {}
    for shape in slide.findall(".//p:sp", NS):
        name = shape.find("p:nvSpPr/p:cNvPr", NS).attrib["name"]
        by_name.setdefault(name, []).append(shape)
    count = 0
    vertices = 0
    for plot in config["plots"]:
        for name, values in plot["series"].items():
            matches = by_name.get(name, [])
            if len(matches) != 1:
                raise ValueError(f"{name} has {len(matches)} matching shapes")
            actual = slide_points(matches[0], parents)
            expected = expected_points(plot, values)
            if len(actual) != len(expected):
                raise ValueError(f"{name} has {len(actual)} vertices, expected {len(expected)}")
            for axis, got, want in zip(plot["axes"], actual, expected):
                error = math.dist(got, want)
                if not math.isfinite(error) or error > tol:
                    raise ValueError(f"{name} at {axis} differs by {error:.3f} px (limit {tol})")
            count += 1
            vertices += len(expected)
    if count == 0:
        raise ValueError("no series to check")
    print(f"Verified {count} series and {vertices} data vertices.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pptx", type=Path)
    parser.add_argument("contract", type=Path)
    args = parser.parse_args()
    try:
        check(args.pptx, args.contract)
    except (ValueError, KeyError, TypeError, OSError, ET.ParseError, BadZipFile) as exc:
        sys.exit(f"Plot check failed: {exc}")

