#!/usr/bin/env python3
"""Read-only OOXML diagnostics. Rendering and semantic review remain required."""
import argparse
import hashlib
import json
import math
import posixpath
import re
from collections import Counter
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET

NS = {
    'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
    'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    'rel': 'http://schemas.openxmlformats.org/package/2006/relationships',
    'm': 'http://schemas.openxmlformats.org/officeDocument/2006/math',
}
EMU_PT = 12700


def q(prefix, name):
    return '{' + NS[prefix] + '}' + name


def apostrophe_s_words(slide):
    """Scan visible paragraph text across adjacent formatting runs."""
    matches = set()
    for paragraph in slide.iter(q('a', 'p')):
        words = []
        for child in paragraph:
            if child.tag in (q('a', 'r'), q('a', 'fld')):
                words.append(child.findtext('a:t', default='', namespaces=NS))
            elif child.tag not in (q('a', 'pPr'), q('a', 'endParaRPr')):
                words.append(' ')
        matches.update(re.findall(r"\b\w+['’]s\b", ''.join(words), re.IGNORECASE))
    return sorted(matches)


def bounds(element):
    """Top-level object bounds, including its rotation. Group extents are not leaf bounds."""
    paths = ('p:grpSpPr/a:xfrm', 'p:spPr/a:xfrm', 'p:xfrm')
    xf = next((e for p in paths if (e := element.find(p, NS)) is not None), None)
    if xf is None:
        return None
    off, ext = xf.find('a:off', NS), xf.find('a:ext', NS)
    if off is None or ext is None:
        return None
    x, y = float(off.get('x', 0))/EMU_PT, float(off.get('y', 0))/EMU_PT
    w, h = float(ext.get('cx', 0))/EMU_PT, float(ext.get('cy', 0))/EMU_PT
    theta = math.radians(float(xf.get('rot', 0))/60000)
    rw = abs(math.cos(theta))*w + abs(math.sin(theta))*h
    rh = abs(math.sin(theta))*w + abs(math.cos(theta))*h
    return [x+(w-rw)/2, y+(h-rh)/2, x+(w+rw)/2, y+(h+rh)/2]


def inspect(path):
    source = Path(path)
    output = {'sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
              'limits': ['Direct run formatting only; inherited fonts and math styles need rendering.',
                         'Bounds use top-level extents; nested content may extend beyond a group.',
                         'No automatic judgment of scientific correctness or visual overlap.'],
              'slides': [], 'violations': [], 'warnings': []}
    with ZipFile(source) as z:
        bad = z.testzip()
        if bad:
            raise ValueError('Invalid ZIP member ' + bad)
        pres = ET.fromstring(z.read('ppt/presentation.xml'))
        sz = pres.find('p:sldSz', NS)
        width, height = int(sz.get('cx'))/EMU_PT, int(sz.get('cy'))/EMU_PT
        output['canvas_pt'] = [width, height]
        rels = ET.fromstring(z.read('ppt/_rels/presentation.xml.rels'))
        targets = {r.get('Id'): r.get('Target') for r in rels if r.get('TargetMode') != 'External'}
        for number, sid in enumerate(pres.findall('p:sldIdLst/p:sldId', NS), 1):
            target = targets[sid.get(q('r', 'id'))]
            name = target.lstrip('/') if target.startswith('/') else posixpath.normpath(posixpath.join('ppt', target))
            slide = ET.fromstring(z.read(name))
            tree = slide.find('p:cSld/p:spTree', NS)
            text_nodes = [e.text or '' for e in slide.iter() if e.tag in (q('a', 't'), q('m', 't'))]
            text = ' '.join(text_nodes)
            fonts, sizes, fills, lines = Counter(), Counter(), Counter(), Counter()
            unresolved = 0
            italic = []
            for run in slide.findall('.//a:r', NS):
                t = run.find('a:t', NS)
                value = '' if t is None else (t.text or '')
                if not value.strip():
                    continue
                rp = run.find('a:rPr', NS)
                latin = None if rp is None else rp.find('a:latin', NS)
                if latin is None or latin.get('typeface', '').startswith('+'):
                    unresolved += 1
                else:
                    fonts[latin.get('typeface')] += len(value.strip())
                if rp is not None:
                    if rp.get('sz'):
                        sizes[str(int(rp.get('sz'))/100)] += len(value.strip())
                    if rp.get('i') in ('1', 'true'):
                        italic.append(value[:100])
            default_italic = sum(1 for e in slide.findall('.//a:defRPr', NS) if e.get('i') in ('1', 'true'))
            for color in slide.findall('.//p:spPr/a:solidFill/a:srgbClr', NS):
                fills[color.get('val')] += 1
            for line in slide.findall('.//a:ln', NS):
                if line.get('w'):
                    lines[str(round(int(line.get('w'))/EMU_PT, 3))] += 1
            boxes = []
            out = []
            for shape in tree:
                b = bounds(shape)
                if b is None:
                    continue
                boxes.append(b)
                ident = shape.find('.//p:cNvPr', NS)
                if min(b[0], b[1]) < -0.5 or b[2] > width+0.5 or b[3] > height+0.5:
                    out.append({'name': None if ident is None else ident.get('name'), 'bounds_pt': b})
            extent = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)] if boxes else None
            shapes = len(slide.findall('.//p:sp', NS))
            pics = len(slide.findall('.//p:pic', NS))
            possessives = apostrophe_s_words(slide)
            punct = sorted(set(re.findall('[\u2014\uFF1A:]', text)))
            data = {'number': number, 'part': name, 'native_shapes': shapes,
                    'native_connectors': len(slide.findall('.//p:cxnSp', NS)), 'pictures': pics,
                    'text_characters': len(text), 'explicit_font_characters': dict(fonts.most_common()),
                    'explicit_size_pt_characters': dict(sizes.most_common()),
                    'font_size_budget': {'maximum': 4, 'explicit_distinct': len(sizes),
                                         'scope': 'Direct run sizes only; inherited sizes, math and group scaling need native review',
                                         'status': 'fail' if len(sizes) > 4 else 'native_review_required'},
                    'inherited_or_theme_font_runs': unresolved, 'shape_fill_srgb_counts': dict(fills.most_common()),
                    'explicit_line_pt_counts': dict(lines.most_common()), 'top_level_bounds_pt': extent,
                    'outside_canvas': out, 'explicit_italic_runs': italic,
                    'italic_paragraph_defaults': default_italic, 'forbidden_punctuation': punct,
                    'apostrophe_s_words': possessives}
            output['slides'].append(data)
            if len(sizes) > 4:
                output['violations'].append(f'Slide {number} uses {len(sizes)} explicit font sizes, exceeding the four-size budget')
            if out:
                output['violations'].append(f'Slide {number} has {len(out)} top-level objects outside canvas')
            if italic or default_italic:
                output['violations'].append(f'Slide {number} has explicit italic formatting')
            if punct:
                output['violations'].append(f'Slide {number} has prohibited prose punctuation')
            if possessives:
                output['violations'].append(f'Slide {number} uses prohibited apostrophe-s forms')
            if pics and shapes < 3:
                output['warnings'].append(f'Slide {number} may be flattened; inspect native editability')
            if unresolved:
                output['warnings'].append(f'Slide {number} has {unresolved} theme or inherited font runs')
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if args.input.resolve() == args.out.resolve():
        parser.error('Input and output must differ')
    report = inspect(args.input)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'slides': len(report['slides']), 'violations': len(report['violations']),
                      'warnings': len(report['warnings']), 'report': str(args.out)}, ensure_ascii=True))
    raise SystemExit(1 if args.check and report['violations'] else 0)


if __name__ == '__main__':
    main()
