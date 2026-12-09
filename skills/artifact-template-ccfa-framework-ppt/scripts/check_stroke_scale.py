#!/usr/bin/env python3
"""Validate measured native line scale against an explicit content-width contract.

The measurement is the JSON output of measure_native_scale.ps1. The contract is
an object containing candidate_slide (one based), reference_content_width_pt,
expected_canvas_pt [width, height], expected_content_width_pt, paper_width_mm,
and a nonempty roles list. paper_width_mm denotes printed effective content width,
excluding canvas margins. Each role contains name, reference_line_pt, and an
explicit objects list of native object names. Optional ratio_tolerance defaults
to 0.15, a suggested tolerance rather than a perceptual quality threshold.
Optional arrowhead contains end_width and/or end_length, native integers 1..3.
Contract tolerance_pt defaults to 1. All widths and tolerances must be positive
finite numbers. A successful report validates these measurements only.

Usage
    python check_stroke_scale.py --measurement measured.json \
        --contract stroke-contract.json --out stroke-report.json
"""

import argparse
import json
import math
from pathlib import Path
import sys


LIMITATIONS = [
    "This check cannot prove visual quality, optical balance, or arrow readability.",
    "The measurement may be stale. The source hash is copied, not revalidated against a PPTX.",
    "The default ratio tolerance 0.15 is a suggested engineering tolerance, not a universal design rule.",
    "Only explicitly assigned role objects receive a reference stroke-scale comparison.",
]


def check(measurement, contract):
    """Return a JSON-serializable report. Malformed inputs produce failed checks."""
    errors = []
    report = {
        "passed": False,
        "source_sha256": measurement.get("source_sha256") if isinstance(measurement, dict) else None,
        "limitations": list(LIMITATIONS),
        "errors": errors,
        "geometry": {},
        "objects": [],
    }

    def error(code, message):
        errors.append({"code": code, "message": message})

    def number(value, label):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            error("invalid_number", label + " must be a positive finite number")
            return None
        try:
            valid = math.isfinite(value) and value > 0
        except (OverflowError, TypeError):
            valid = False
        if not valid:
            error("invalid_number", label + " must be a positive finite number")
            return None
        return float(value)

    def positive_integer(value, label):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            error("invalid_integer", label + " must be a positive integer")
            return None
        return value

    def dimensions(value, label):
        if not isinstance(value, list) or len(value) != 2:
            error("invalid_dimensions", label + " must be [width, height]")
            return [None, None]
        return [number(value[i], label + "[" + str(i) + "]") for i in range(2)]

    if not isinstance(measurement, dict) or not isinstance(contract, dict):
        error("invalid_document", "Measurement and contract must be JSON objects")
        # Do not emit invalid JSON if the untrusted hash field contains NaN.
        if not isinstance(report["source_sha256"], str):
            report["source_sha256"] = None
        return report
    if not isinstance(report["source_sha256"], str) or not report["source_sha256"].strip():
        error("missing_source_hash", "Measurement source_sha256 must be a nonempty string")
        report["source_sha256"] = None

    slide_number = positive_integer(contract.get("candidate_slide"), "candidate_slide")
    report["candidate_slide"] = slide_number
    reference_width = number(contract.get("reference_content_width_pt"), "reference_content_width_pt")
    expected_width = number(contract.get("expected_content_width_pt"), "expected_content_width_pt")
    paper_mm = number(contract.get("paper_width_mm"), "paper_width_mm")
    tolerance = number(contract.get("tolerance_pt", 1), "tolerance_pt")
    expected_canvas = dimensions(contract.get("expected_canvas_pt"), "expected_canvas_pt")
    actual_canvas = dimensions(measurement.get("canvas_pt"), "measurement.canvas_pt")
    geometry = report["geometry"]
    geometry.update({"expected_canvas_pt": expected_canvas, "actual_canvas_pt": actual_canvas,
                     "expected_content_width_pt": expected_width,
                     "reference_content_width_pt": reference_width,
                     "paper_width_mm": paper_mm, "tolerance_pt": tolerance})
    for i, label in enumerate(("width", "height")):
        if actual_canvas[i] is not None and expected_canvas[i] is not None and tolerance is not None:
            if abs(actual_canvas[i] - expected_canvas[i]) > tolerance:
                error("canvas_mismatch", "Actual canvas " + label + " differs from the contract")

    slides = measurement.get("slides")
    if not isinstance(slides, list):
        error("invalid_slides", "Measurement slides must be a list")
        slides = []
    matches = [item for item in slides if isinstance(item, dict)
               and type(item.get("slide")) is int and item["slide"] == slide_number]
    slide = None
    if len(matches) != 1:
        error("missing_or_duplicate_slide", "candidate_slide must identify exactly one measured slide")
    else:
        slide = matches[0]
    actual_width = None
    if slide is not None:
        bounds = slide.get("content_bounds_pt")
        if not isinstance(bounds, list) or len(bounds) != 4:
            error("invalid_bounds", "content_bounds_pt must be [left, top, width, height]")
        else:
            for i in (0, 1):
                val = bounds[i]
                if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val):
                    error("invalid_bounds", "Content left/top must be finite numbers")
            actual_width = number(bounds[2], "content_bounds_pt width")
            number(bounds[3], "content_bounds_pt height")
    geometry["actual_content_width_pt"] = actual_width
    if actual_width is not None and expected_width is not None and tolerance is not None:
        if abs(actual_width - expected_width) > tolerance:
            error("content_width_mismatch", "Actual effective content width differs from the contract")

    measured_objects = slide.get("line_objects") if slide is not None else []
    if not isinstance(measured_objects, list) or not measured_objects:
        error("missing_line_objects", "Selected slide must contain measured line_objects")
        measured_objects = []
    by_name = {}
    for index, obj in enumerate(measured_objects):
        if not isinstance(obj, dict):
            error("invalid_line_object", "line_objects[" + str(index) + "] must be an object")
            continue
        name = obj.get("name")
        if not isinstance(name, str) or not name.strip():
            error("invalid_object_name", "Every measured line object needs a nonempty name")
            continue
        by_name.setdefault(name, []).append(obj)
        number(obj.get("line_pt"), "line_objects " + name + " line_pt")
    for name, objects in by_name.items():
        if len(objects) > 1:
            error("duplicate_measured_name", "Measured native name is ambiguous: " + name)

    roles = contract.get("roles")
    if not isinstance(roles, list) or not roles:
        error("missing_roles", "Contract must declare at least one explicit role")
        roles = []
    assigned = set()
    role_names = set()
    for index, role in enumerate(roles):
        role_error_count = len(errors)
        if not isinstance(role, dict):
            error("invalid_role", "roles[" + str(index) + "] must be an object")
            continue
        role_name = role.get("name")
        if not isinstance(role_name, str) or not role_name.strip():
            error("invalid_role_name", "Every role needs a nonempty name")
            role_name = "invalid role " + str(index)
        elif role_name in role_names:
            error("duplicate_role", "Duplicate role name: " + role_name)
        role_names.add(role_name)
        reference_line = number(role.get("reference_line_pt"), role_name + " reference_line_pt")
        ratio_tolerance = number(role.get("ratio_tolerance", 0.15), role_name + " ratio_tolerance")
        objects = role.get("objects")
        if not isinstance(objects, list) or not objects:
            error("missing_role_objects", role_name + " must declare a nonempty objects list")
            objects = []
        arrowhead = role.get("arrowhead", {})
        if not isinstance(arrowhead, dict) or ("arrowhead" in role and not arrowhead):
            error("invalid_arrowhead", role_name + " arrowhead must declare end_width and/or end_length")
            arrowhead = {}
        for key, val in arrowhead.items():
            if key not in ("end_width", "end_length") or type(val) is not int or val not in (1, 2, 3):
                error("invalid_arrowhead", role_name + " arrowhead requires end_width/end_length integers 1..3")
        role_valid = len(errors) == role_error_count
        for name in objects:
            if not isinstance(name, str) or not name.strip():
                error("invalid_role_object", role_name + " object names must be nonempty strings")
                continue
            row = {"role": role_name, "name": name, "passed": False,
                   "reference_line_pt": reference_line, "ratio_tolerance": ratio_tolerance}
            report["objects"].append(row)
            before = len(errors)
            if name in assigned:
                error("duplicate_assignment", "Native object assigned more than once: " + name)
            assigned.add(name)
            candidates = by_name.get(name, [])
            if len(candidates) != 1:
                error("missing_or_ambiguous_object", role_name + " needs exactly one measured object named " + name)
                continue
            obj = candidates[0]
            line = number(obj.get("line_pt"), name + " line_pt")
            row.update({"path": obj.get("path"), "actual_line_pt": line})
            if None not in (line, actual_width, paper_mm):
                row["paper_line_pt"] = line / actual_width * (paper_mm * 72 / 25.4)
            if None not in (reference_line, reference_width, paper_mm):
                row["reference_paper_line_pt"] = reference_line / reference_width * (paper_mm * 72 / 25.4)
            if None not in (line, actual_width, reference_line, reference_width):
                ratio = (line / actual_width) / (reference_line / reference_width)
                row["relative_reference_ratio"] = ratio
                if ratio_tolerance is not None and abs(ratio - 1) > ratio_tolerance:
                    direction = "too thin" if ratio < 1 else "too thick"
                    error("stroke_scale_mismatch", name + " is " + direction + " relative to reference content scale")
            for key, expected in arrowhead.items():
                if key not in ("end_width", "end_length") or type(expected) is not int or expected not in (1, 2, 3):
                    continue
                actual = obj.get(key)
                row[key] = actual if type(actual) is int else None
                row["expected_" + key] = expected
                if type(actual) is not int or actual not in (1, 2, 3) or actual != expected:
                    error("arrowhead_mismatch", name + " " + key + " differs from required native setting")
            row["passed"] = (role_valid and len(errors) == before
                             and None not in (line, actual_width, reference_line, reference_width, paper_mm))
    report["compared_object_count"] = len(report["objects"])
    report["measured_object_count"] = len(measured_objects)
    report["unassigned_object_names"] = sorted(set(by_name) - assigned)
    report["passed"] = not errors
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measurement", required=True, type=Path)
    parser.add_argument("--contract", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    if args.out.resolve() in (args.measurement.resolve(), args.contract.resolve()):
        parser.error("Output must not overwrite the measurement or contract")
    try:
        measurement = json.loads(args.measurement.read_text(encoding="utf-8-sig"))
        contract = json.loads(args.contract.read_text(encoding="utf-8-sig"))
        report = check(measurement, contract)
    except (OSError, ValueError, TypeError, OverflowError) as exc:
        report = {"passed": False, "source_sha256": None, "limitations": list(LIMITATIONS),
                  "errors": [{"code": "input_error", "message": str(exc)}]}
    report["measurement_path"] = str(args.measurement.resolve())
    report["contract_path"] = str(args.contract.resolve())
    try:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    except (OSError, ValueError, TypeError) as exc:
        print("Cannot write report: " + str(exc), file=sys.stderr)
        return 1
    print(("PASS" if report["passed"] else "FAIL") + " " + str(args.out))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
