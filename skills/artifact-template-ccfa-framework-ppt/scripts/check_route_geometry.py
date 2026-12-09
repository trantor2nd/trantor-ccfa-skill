#!/usr/bin/env python3
"""Gate flow routing using native PPTX geometry, never submitted waypoint coordinates.

The contract names actual segment objects and semantic exceptions. Every visible
native connector, line, arrow shape and open custom path must be accounted for.
Unsupported native paths fail closed. A successful geometry check still needs
rendered review for glyph ink, arrow direction and scientific meaning.
"""
import argparse
import itertools
import json
import math
import posixpath
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

NS = {'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
      'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
EMU = 12700
STRAIGHT = {'line', 'straightConnector1'}


def number(value, name, minimum=0):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < minimum:
        raise ValueError(name + ' must be a finite number at least ' + str(minimum))
    return value


def native_objects(filename, slide=1):
    objects = {}
    with ZipFile(filename) as z:
        presentation = ET.fromstring(z.read('ppt/presentation.xml'))
        slides = presentation.findall('p:sldIdLst/p:sldId', NS)
        if isinstance(slide, bool) or not isinstance(slide, int) or not 1 <= slide <= len(slides):
            raise ValueError('Invalid slide number')
        rid = slides[slide-1].get('{' + NS['r'] + '}id')
        rels = ET.fromstring(z.read('ppt/_rels/presentation.xml.rels'))
        target = next(r.get('Target') for r in rels if r.get('Id') == rid)
        target = target.lstrip('/') if target.startswith('/') else posixpath.normpath('ppt/' + target)
        root = ET.fromstring(z.read(target))

        def walk(parent, sx=1, sy=1, tx=0, ty=0, unsupported=False, hidden=False):
            for node in parent:
                kind = node.tag.rsplit('}', 1)[-1]
                if kind not in ('sp', 'grpSp', 'pic', 'cxnSp', 'graphicFrame'):
                    continue
                nv = node.find('.//p:cNvPr', NS)
                if nv is None:
                    raise ValueError('Native shape has no stable object identity')
                name = nv.get('name') or '@id-' + nv.get('id', '?')
                if name in objects:
                    raise ValueError('Duplicate native object name ' + name)
                invisible = hidden or nv.get('hidden', '0') in ('1', 'true')
                geom = node.find('p:spPr/a:prstGeom', NS)
                preset = None if geom is None else geom.get('prst')
                custom = node.find('p:spPr/a:custGeom', NS)
                ln = node.find('p:spPr/a:ln', NS)
                ends = [] if ln is None else list(ln.findall('a:headEnd', NS)) + list(ln.findall('a:tailEnd', NS))
                has_head = any(e.get('type', 'none') != 'none' for e in ends)
                open_path = custom is not None and any(p.find('a:close', NS) is None
                    for p in custom.findall('a:pathLst/a:path', NS))
                candidate = kind == 'cxnSp' or preset in STRAIGHT or has_head or open_path or bool(preset and
                    ('arrow' in preset.lower() or 'connector' in preset.lower() or preset in ('arc', 'curve')))
                # An invisible outline does not hide the shape's text or fill.
                visible = not invisible
                stroke_visible = not (ln is not None and ln.find('a:noFill', NS) is not None and not has_head)
                filled_arrow = bool(preset and 'arrow' in preset.lower() and node.find('p:spPr/a:noFill', NS) is None)
                path_visible = visible and (stroke_visible or filled_arrow)
                text = ' '.join(t.text or '' for t in node.findall('p:txBody//a:t', NS))
                item = {'name': name, 'kind': kind, 'geometry': preset, 'candidate': candidate,
                        'visible': visible, 'path_visible': path_visible, 'text': text, 'rect': None, 'text_rect': None, 'points': None, 'unknown': None,
                        'line_width_pt': 1.0 if ln is None or ln.get('w') is None else int(ln.get('w')) / EMU}
                objects[name] = item
                xf = node.find('p:grpSpPr/a:xfrm' if kind == 'grpSp' else 'p:spPr/a:xfrm', NS)
                if xf is None:
                    xf = node.find('p:xfrm', NS)
                off = None if xf is None else xf.find('a:off', NS)
                ext = None if xf is None else xf.find('a:ext', NS)
                if off is None or ext is None:
                    item['unknown'] = 'missing native transform'
                    if kind == 'grpSp':
                        walk(node, sx, sy, tx, ty, True, invisible)
                    continue
                x, y, w, h = int(off.get('x')), int(off.get('y')), int(ext.get('cx')), int(ext.get('cy'))
                rotated = float(xf.get('rot', 0)) / 60000
                flip_h = xf.get('flipH', '0') in ('1', 'true')
                flip_v = xf.get('flipV', '0') in ('1', 'true')
                if kind == 'grpSp':
                    item['rect'] = [(sx*x+tx)/EMU, (sy*y+ty)/EMU, sx*w/EMU, sy*h/EMU]
                    co, ce = xf.find('a:chOff', NS), xf.find('a:chExt', NS)
                    bad = unsupported or bool(rotated or flip_h or flip_v) or co is None or ce is None
                    cw, ch = (0, 0) if ce is None else (int(ce.get('cx')), int(ce.get('cy')))
                    if bad or not cw or not ch:
                        item['unknown'] = 'unsupported group transform'
                        walk(node, sx, sy, tx, ty, True, invisible)
                    else:
                        nsx, nsy = sx*w/cw, sy*h/ch
                        walk(node, nsx, nsy, sx*x+tx-nsx*int(co.get('x')), sy*y+ty-nsy*int(co.get('y')), False, invisible)
                    continue
                if unsupported:
                    item['unknown'] = 'ancestor has an unsupported native transform'
                    continue
                def transform(px, py):
                    cx, cy = x+w/2, y+h/2
                    px, py = (x+w-px if flip_h else px-x), (y+h-py if flip_v else py-y)
                    px, py = x+px-cx, y+py-cy
                    angle = math.radians(rotated)
                    rx = px*math.cos(angle)-py*math.sin(angle)+cx
                    ry = px*math.sin(angle)+py*math.cos(angle)+cy
                    return (sx*rx+tx)/EMU, (sy*ry+ty)/EMU
                corners = [transform(px, py) for px, py in ((x,y),(x+w,y),(x,y+h),(x+w,y+h))]
                left, top = min(p[0] for p in corners), min(p[1] for p in corners)
                item['rect'] = [left, top, max(p[0] for p in corners)-left, max(p[1] for p in corners)-top]
                if text.strip():
                    body = node.find('p:txBody/a:bodyPr', NS)
                    # Honor explicit native content insets. Missing insets keep
                    # the conservative outer bounds rather than guessing glyph ink.
                    insets = {k:0 if body is None else float(body.get(k,0)) for k in ('lIns','tIns','rIns','bIns')}
                    lx, rx = x+insets['lIns'], x+w-insets['rIns']
                    top_y, bottom_y = y+insets['tIns'], y+h-insets['bIns']
                    if lx > rx or top_y > bottom_y:
                        item['unknown'] = 'text content insets exceed native shape bounds'
                    else:
                        tc = [transform(px,py) for px,py in ((lx,top_y),(rx,top_y),(lx,bottom_y),(rx,bottom_y))]
                        tl, tt = min(p[0] for p in tc), min(p[1] for p in tc)
                        item['text_rect'] = [tl,tt,max(p[0] for p in tc)-tl,max(p[1] for p in tc)-tt]
                if candidate and path_visible:
                    if preset not in STRAIGHT or custom is not None:
                        item['unknown'] = 'non-straight or unsupported native path ' + str(preset)
                    else:
                        item['points'] = [transform(x, y), transform(x+w, y+h)]
        walk(root.find('p:cSld/p:spTree', NS))
    return objects


def close(a, b, tolerance):
    return max(abs(a[0]-b[0]), abs(a[1]-b[1])) <= tolerance


def axis(points, tolerance):
    a, b = points
    if close(a, b, tolerance):
        return None
    if abs(a[1]-b[1]) <= tolerance:
        return 'x'
    if abs(a[0]-b[0]) <= tolerance:
        return 'y'
    return None


def intersection(a, b, tolerance):
    aa, bb = axis(a, tolerance), axis(b, tolerance)
    if aa is None or bb is None:
        return None
    i, j = (0, 1) if aa == 'x' else (1, 0)
    if aa == bb:
        if abs(a[0][j]-b[0][j]) > tolerance:
            return None
        lo = max(min(p[i] for p in a), min(p[i] for p in b))
        hi = min(max(p[i] for p in a), max(p[i] for p in b))
        if hi < lo-tolerance:
            return None
        point = (lo, a[0][j]) if i == 0 else (a[0][j], lo)
        return ('overlap' if hi-lo > tolerance else 'point'), point
    point = (b[0][0], a[0][1]) if aa == 'x' else (a[0][0], b[0][1])
    if all(min(p[k] for p in seg)-tolerance <= point[k] <= max(p[k] for p in seg)+tolerance
           for seg in (a,b) for k in (0,1)):
        return 'point', point
    return None


def hits_rectangle(points, rect, padding, tolerance):
    x, y, w, h = rect
    lo, hi = (x-padding, y-padding), (x+w+padding, y+h+padding)
    a = axis(points, tolerance)
    if a is None:
        return False
    i, j = (0, 1) if a == 'x' else (1, 0)
    return (lo[j]+tolerance < points[0][j] < hi[j]-tolerance and
            min(max(p[i] for p in points), hi[i])-max(min(p[i] for p in points), lo[i]) > tolerance)


def evaluate(filename, contract):
    tolerance = number(contract.get('axis_tolerance_pt', .001), 'axis_tolerance_pt')
    if tolerance > .01:
        raise ValueError('Axis tolerance is only for native rounding and must not exceed 0.01 pt')
    clearance = number(contract.get('text_clearance_pt', 1.5), 'text_clearance_pt')
    objects = native_objects(filename, contract.get('slide', 1))
    errors, unknown, measurements = [], [], []
    candidates = {n:o for n,o in objects.items() if o['candidate'] and o['path_visible']}
    exemptions = {}
    for item in contract.get('non_flow_objects', []):
        name = item['object']
        if name not in candidates or name in exemptions:
            raise ValueError('Non-flow exemption must name one unique visible native path ' + name)
        if item.get('semantic_type') not in ('trajectory', 'distribution', 'plot_axis', 'annotation', 'icon', 'attention_structure') or not item.get('reason', '').strip():
            raise ValueError('Non-flow exemption needs a specific scientific meaning and reason ' + name)
        exemptions[name] = item
    segments = {n:o for n,o in candidates.items() if n not in exemptions}
    for name, item in segments.items():
        if item['unknown'] or item['points'] is None:
            unknown.append(name + ' ' + str(item['unknown']))
        elif axis(item['points'], tolerance) is None:
            errors.append('Non-orthogonal or zero-length flow segment ' + name)
    routes = contract.get('routes', [])
    if not routes:
        raise ValueError('At least one actual flow route must be declared')
    membership, ordered, route_names = {}, {}, set()
    for route in routes:
        name, names = route['name'], route['segments']
        if not isinstance(name, str) or not name.strip() or name in route_names:
            raise ValueError('Route names must be nonempty and unique')
        route_names.add(name)
        role = route.get('role', 'main')
        defaults = {'main': 0, 'auxiliary': 1, 'feedback': 2}
        if role not in defaults:
            raise ValueError('Unknown route role ' + role)
        max_bends = route.get('max_bends', defaults[role])
        if isinstance(max_bends, bool) or not isinstance(max_bends, int) or not 0 <= max_bends <= defaults[role]:
            raise ValueError('Route bend budget cannot exceed its role default ' + name)
        if not isinstance(names, list) or not names or len(names) != len(set(names)):
            raise ValueError('Route needs distinct native segment names ' + name)
        for index, segment in enumerate(names):
            if segment not in segments or segment in membership:
                raise ValueError('Route segment is missing, exempt or repeated ' + segment)
            membership[segment] = name, index
        if any(segments[n]['points'] is None for n in names):
            continue
        points = None
        for initial in (segments[names[0]]['points'], list(reversed(segments[names[0]]['points']))):
            current = list(initial)
            for segment in names[1:]:
                ends = segments[segment]['points']
                if close(current[-1], ends[0], tolerance):
                    current.append(ends[1])
                elif close(current[-1], ends[1], tolerance):
                    current.append(ends[0])
                else:
                    break
            else:
                points = current
                break
        if points is None:
            errors.append('Native segments do not join in declared order ' + name)
            continue
        ordered[name] = points
        axes = [axis([a,b], tolerance) for a,b in zip(points,points[1:])]
        bends = sum(a != b for a,b in zip(axes,axes[1:]))
        length = sum(math.dist(a,b) for a,b in zip(points,points[1:]))
        direct = sum(abs(a-b) for a,b in zip(points[0],points[-1]))
        if bends > max_bends:
            errors.append('Route exceeds bend budget ' + name)
        if role != 'feedback':
            for i in (0,1):
                signs = {1 if b[i]-a[i] > 0 else -1 for a,b in zip(points,points[1:]) if abs(b[i]-a[i]) > tolerance}
                if len(signs) > 1:
                    errors.append('Route reverses its axis direction ' + name)
        if 'max_length_pt' in route and length > number(route['max_length_pt'], 'max_length_pt'):
            errors.append('Route exceeds length budget ' + name)
        if 'max_detour_ratio' in route and (direct <= tolerance or length/direct > number(route['max_detour_ratio'], 'max_detour_ratio', 1)):
            errors.append('Route exceeds detour budget ' + name)
        measurements.append({'route': name, 'role': role, 'native_points_pt': points, 'bends': bends,
                             'length_pt': length, 'detour_ratio': None if direct <= tolerance else length/direct})
    for name in sorted(set(segments)-set(membership)):
        errors.append('Visible native path has no route or semantic exemption ' + name)
    junctions = []
    for item in contract.get('junctions', []):
        names = item['segments']
        if len(set(names)) != len(names) or len(names) < 2 or any(n not in segments for n in names):
            raise ValueError('Junction needs actual distinct flow segments')
        if item.get('semantic_type') not in ('split', 'merge') or not item.get('reason', '').strip():
            raise ValueError('Junction needs an actual split or merge meaning')
        junctions.append(set(names))
    for (na,a),(nb,b) in itertools.combinations(segments.items(),2):
        if a['points'] is None or b['points'] is None:
            continue
        hit = intersection(a['points'], b['points'], tolerance)
        if hit is None:
            continue
        kind, point = hit
        if kind == 'overlap':
            errors.append('Collinear flow overlap ' + na + ' / ' + nb)
            continue
        endpoints = all(any(close(point,p,tolerance) for p in obj['points']) for obj in (a,b))
        ma, mb = membership.get(na), membership.get(nb)
        adjacent = ma is not None and mb is not None and ma[0] == mb[0] and abs(ma[1]-mb[1]) == 1
        if endpoints and (adjacent or any({na,nb} <= group for group in junctions)):
            continue
        errors.append('Flow crossing or undeclared junction ' + na + ' / ' + nb)
    # Junction declarations only authorize an endpoint, never a crossing or a bridge.
    for group in junctions:
        if any(segments[n]['points'] is None for n in group):
            continue
        first = segments[next(iter(group))]['points']
        if not any(all(any(close(p,q,tolerance) for q in segments[n]['points']) for n in group) for p in first):
            errors.append('Declared junction has no shared native endpoint ' + ', '.join(sorted(group)))
    obstacles = contract.get('obstacles', [])
    if len(obstacles) != len(set(obstacles)) or any(n not in objects for n in obstacles):
        raise ValueError('Obstacles must name distinct native module shapes')
    if not obstacles:
        unknown.append('No module obstacles declared; native text is checked but module interiors are unverified')
    blockers = {n:o for n,o in objects.items() if o['visible'] and (o['text'].strip() or n in obstacles)}
    for bn, blocker in blockers.items():
        if blocker['rect'] is None or blocker['unknown']:
            unknown.append('Unsupported obstacle bounds ' + bn)
            continue
        for sn, segment in segments.items():
            if segment['points'] is None:
                continue
            # Module ports may touch a boundary. Embedded text uses the actual
            # native content insets, independently of the module interior check.
            if bn in obstacles and hits_rectangle(segment['points'], blocker['rect'], 0, tolerance):
                errors.append('Flow traverses module interior ' + sn + ' / ' + bn)
            if blocker['text'].strip():
                text_rect = blocker['text_rect'] or blocker['rect']
                if hits_rectangle(segment['points'], text_rect, clearance + segment['line_width_pt']/2, tolerance):
                    errors.append('Flow enters text clearance ' + sn + ' / ' + bn)
    return {'native_geometry_passed': not errors and not unknown,
            'status': 'failed' if errors else ('needs_render_review' if unknown else 'passed_geometry_only'),
            'errors': errors, 'unknown_geometry': unknown, 'measurements': measurements,
            'coverage': {'visible_native_paths':len(candidates), 'flow_segments':len(segments),
                         'declared_segments':len(membership), 'non_flow_exemptions':list(exemptions),
                         'module_obstacles':obstacles, 'text_boxes_checked':sum(bool(o['text'].strip()) for o in blockers.values())},
            'limits': ['Native geometric validation is not scientific or visual approval.',
                       'Curves, custom paths, automatic elbows and unsupported group transforms fail closed unless explicitly non-flow.',
                       'Module interiors are checked only for the declared native obstacle shapes; containing model frames are not interior obstacles.',
                       'Text checks use native content bounds after explicit text insets, with conservative stroke padding, not visible glyph pixels. Borderless text remains visible and is checked.',
                       'Arrowhead direction, clearance at printed width, close parallel lines and semantic exemptions require rendered review.',
                       'Images and embedded SVG paths cannot be inspected as editable native flow segments; inspect their contents visually.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pptx', type=Path)
    parser.add_argument('--contract', type=Path)
    parser.add_argument('--inventory', action='store_true', help='List actual native objects and coordinates without issuing a pass')
    parser.add_argument('--slide', type=int, default=1, help='Slide used only for inventory mode')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.inventory == (args.contract is not None):
        parser.error('Choose either --inventory or --contract')
    if args.out.resolve() in [args.pptx.resolve()] + ([] if args.contract is None else [args.contract.resolve()]):
        parser.error('Output must not overwrite input')
    report = {'status':'inventory_only', 'objects':list(native_objects(args.pptx,args.slide).values())} if args.inventory else evaluate(args.pptx, json.loads(args.contract.read_text(encoding='utf-8-sig')))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'status':report['status'], 'errors':len(report.get('errors',[])), 'unknown':len(report.get('unknown_geometry',[]))}))
    raise SystemExit(0 if args.inventory or report['native_geometry_passed'] else 1)


if __name__ == '__main__':
    main()
