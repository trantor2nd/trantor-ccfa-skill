#!/usr/bin/env python3
"""Check declared alignment and spacing against PPTX geometry, not a self-reported plan."""
import argparse
import itertools
import json
import math
import posixpath
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET

NS={'a':'http://schemas.openxmlformats.org/drawingml/2006/main',
    'p':'http://schemas.openxmlformats.org/presentationml/2006/main',
    'r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
EMU=12700

def load_objects(filename, slide_number=1):
    objects={}; warnings=[]; id_names={}
    with ZipFile(filename) as z:
        pres=ET.fromstring(z.read('ppt/presentation.xml'))
        sids=pres.findall('p:sldIdLst/p:sldId',NS)
        rid=sids[slide_number-1].get('{'+NS['r']+'}id')
        rels=ET.fromstring(z.read('ppt/_rels/presentation.xml.rels'))
        target=next(r.get('Target') for r in rels if r.get('Id')==rid)
        target=target.lstrip('/') if target.startswith('/') else posixpath.normpath('ppt/'+target)
        root=ET.fromstring(z.read(target))
        def walk(parent, sx=1,sy=1,tx=0,ty=0):
            for node in parent:
                kind=node.tag.rsplit('}',1)[-1]
                if kind not in ('sp','grpSp','pic','cxnSp','graphicFrame'): continue
                xf=node.find('p:grpSpPr/a:xfrm' if kind=='grpSp' else 'p:spPr/a:xfrm',NS)
                if xf is None: xf=node.find('p:xfrm',NS)
                if xf is None: continue
                name=node.find('.//p:cNvPr',NS)
                if name is None: continue
                object_id=name.get('id')
                name=name.get('name') or ('@id-'+object_id)
                id_names[object_id]=name
                if name in objects: raise ValueError('Duplicate object name '+name)
                transformed=any(xf.get(k,'0') not in ('0','false') for k in ('rot','flipH','flipV'))
                if (kind=='grpSp' and transformed) or (kind not in ('grpSp','cxnSp') and xf.get('rot','0') not in ('0','false')):
                    warnings.append('Unsupported rotated or flipped geometry '+name)
                    continue
                off,ext=xf.find('a:off',NS),xf.find('a:ext',NS)
                if off is None or ext is None: continue
                x,y=int(off.get('x')),int(off.get('y'));w,h=int(ext.get('cx')),int(ext.get('cy'))
                rect=[(sx*x+tx)/EMU,(sy*y+ty)/EMU,sx*w/EMU,sy*h/EMU]
                text=' '.join(t.text or '' for t in node.findall('p:txBody//a:t',NS))
                fill=node.find('p:spPr/a:solidFill/a:srgbClr',NS)
                objects[name]={'name':name,'kind':kind,'rect':rect,'text':text,'fill':None if fill is None else '#'+fill.get('val').upper()}
                if kind=='cxnSp':
                    geom=node.find('p:spPr/a:prstGeom',NS)
                    objects[name]['geometry']=None if geom is None else geom.get('prst')
                    for key,tag in (('start_id','stCxn'),('end_id','endCxn')):
                        link=node.find('p:nvCxnSpPr/p:cNvCxnSpPr/a:'+tag,NS)
                        objects[name][key]=None if link is None else link.get('id')
                if kind=='grpSp':
                    co,ce=xf.find('a:chOff',NS),xf.find('a:chExt',NS)
                    if co is None or ce is None: continue
                    cw,ch=int(ce.get('cx')),int(ce.get('cy'))
                    if not cw or not ch: warnings.append('Zero group child extent '+name);continue
                    nsx,nsy=sx*w/cw,sy*h/ch
                    walk(node,nsx,nsy,sx*x+tx-nsx*int(co.get('x')),sy*y+ty-nsy*int(co.get('y')))
        walk(root.find('p:cSld/p:spTree',NS))
        for obj in objects.values():
            if obj['kind']=='cxnSp':
                obj['start_object']=id_names.get(obj.pop('start_id'))
                obj['end_object']=id_names.get(obj.pop('end_id'))
    return objects,warnings

def value(rect,field):
    x,y,w,h=rect
    return {'left':x,'top':y,'right':x+w,'bottom':y+h,'cx':x+w/2,'cy':y+h/2,'width':w,'height':h}[field]

def overlaps(a,b):
    x,y,w,h=a;u,v,p,q=b
    return max(0,min(x+w,u+p)-max(x,u))*max(0,min(y+h,v+q)-max(y,v))

def evaluate(filename,contract):
    if not any(contract.get(k) for k in ('alignments','equal_gaps','vertical_clearances','clearances','clearance_groups','insets','palette_objects','ports','routes')):
        raise ValueError('Contract must declare at least one geometry or palette requirement')
    objects,warnings=load_objects(filename,contract.get('slide',1))
    errors=[]; measures=[]; checked=set(); native_count=len(objects); members={}
    def get(name):
        if name not in objects: raise ValueError('Contract object missing '+name)
        return objects[name]
    def use(names):
        for name in names:
            get(name)
            checked.update(members.get(name,{name}))
    for rule in contract.get('regions',[]):
        name=rule['name']
        if name in objects: raise ValueError('Region name collides with object '+name)
        if not rule['objects']: raise ValueError('Region needs members '+name)
        rects=[get(n)['rect'] for n in rule['objects']]
        left=min(r[0] for r in rects); top=min(r[1] for r in rects)
        rect=[left,top,max(r[0]+r[2] for r in rects)-left,max(r[1]+r[3] for r in rects)-top]
        objects[name]={'name':name,'kind':'region','rect':rect,'text':'','fill':None}
        members[name]=set().union(*(members.get(n,{n}) for n in rule['objects']))
    for rule in contract.get('alignments',[]):
        use(rule['objects'])
        values=[value(get(n)['rect'],rule['field']) for n in rule['objects']]
        if len(values)<2: raise ValueError('Alignment needs at least two objects')
        spread=max(values)-min(values)
        measures.append({'rule':rule['name'],'spread_pt':round(spread,3)})
        if spread>rule.get('tolerance_pt',1): errors.append(rule['name']+' alignment spread '+str(round(spread,3))+' pt')
    for rule in contract.get('equal_gaps',[]):
        use(rule['objects'])
        rects=[get(n)['rect'] for n in rule['objects']]
        axis=0 if rule.get('axis','x')=='x' else 1
        rects.sort(key=lambda r:r[axis])
        gaps=[b[axis]-(a[axis]+a[axis+2]) for a,b in zip(rects,rects[1:])]
        if len(gaps)<2: raise ValueError('Equal gaps needs at least three objects')
        measures.append({'rule':rule['name'],'gaps_pt':gaps})
        if max(gaps)-min(gaps)>rule.get('tolerance_pt',1) or min(gaps)<rule.get('minimum_pt',0): errors.append(rule['name']+' spacing is inconsistent')
    for rule in contract.get('vertical_clearances',[]):
        use([rule['above'],rule['below']])
        above=get(rule['above'])['rect'];below=get(rule['below'])['rect']
        gap=below[1]-(above[1]+above[3])
        measures.append({'rule':rule['name'],'gap_pt':round(gap,3)})
        if gap<rule['minimum_pt']: errors.append(rule['name']+' clearance '+str(round(gap,3))+' pt')
    clearance_results={}
    def spacing_number(value,label):
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<0:
            raise ValueError(label+' must be a finite nonnegative number')
        return value
    for rule in contract.get('clearances',[]):
        name=rule['name']
        if not isinstance(name,str) or not name.strip() or name in clearance_results:
            raise ValueError('Clearance names must be nonempty and unique')
        axis=rule['axis']
        if axis not in ('x','y'): raise ValueError('Clearance axis must be x or y '+name)
        if rule['before']==rule['after']: raise ValueError('Clearance needs two different objects '+name)
        if not any(k in rule for k in ('minimum_pt','maximum_pt')):
            raise ValueError('Clearance needs a minimum or maximum bound '+name)
        minimum=spacing_number(rule.get('minimum_pt',0),name+' minimum_pt')
        maximum=rule.get('maximum_pt')
        if 'maximum_pt' in rule:
            maximum=spacing_number(maximum,name+' maximum_pt')
            if maximum<minimum: raise ValueError('Clearance maximum is below minimum '+name)
        require_overlap=rule.get('require_projection_overlap',True)
        if not isinstance(require_overlap,bool): raise ValueError('require_projection_overlap must be boolean '+name)
        reason=rule.get('relation_reason','')
        if not isinstance(reason,str): raise ValueError('relation_reason must be text '+name)
        if not require_overlap and not reason.strip():
            raise ValueError('Disabling projection overlap needs relation_reason '+name)
        before=get(rule['before'])['rect'];after=get(rule['after'])['rect']
        along=0 if axis=='x' else 1;across=1-along
        projection=min(before[across]+before[across+2],after[across]+after[across+2])-max(before[across],after[across])
        measurement={'rule':name,'basis':'shape_bounding_boxes','axis':axis,
                     'before':rule['before'],'after':rule['after'],
                     'orthogonal_overlap_pt':round(projection,3),'require_projection_overlap':require_overlap,
                     'minimum_pt':minimum,'maximum_pt':maximum}
        if reason.strip(): measurement['relation_reason']=reason.strip()
        if require_overlap and projection<=0:
            measurement.update({'status':'not_applicable','gap_pt':None})
            errors.append(name+' is not applicable because orthogonal projections do not overlap; no clearance was checked')
            clearance_results[name]={'axis':axis,'gap':None}
        else:
            use([rule['before'],rule['after']])
            gap=after[along]-(before[along]+before[along+2])
            measurement.update({'status':'checked','gap_pt':round(gap,3)})
            clearance_results[name]={'axis':axis,'gap':gap}
            if gap<minimum: errors.append(name+' clearance '+str(round(gap,3))+' pt is below minimum '+str(minimum)+' pt')
            if maximum is not None and gap>maximum:
                errors.append(name+' clearance '+str(round(gap,3))+' pt exceeds maximum '+str(maximum)+' pt')
        measures.append(measurement)
    for rule in contract.get('clearance_groups',[]):
        names=rule['rules'];tolerance=spacing_number(rule.get('tolerance_pt',1),rule['name']+' tolerance_pt')
        if len(names)<2 or len(set(names))!=len(names):
            raise ValueError('Clearance group needs at least two different clearance rules '+rule['name'])
        for name in names:
            if name not in clearance_results: raise ValueError('Clearance group refers to missing clearance '+name)
        results=[clearance_results[name] for name in names]
        if len({result['axis'] for result in results})!=1:
            raise ValueError('Clearance group members must use the same axis '+rule['name'])
        missing=[name for name in names if clearance_results[name]['gap'] is None]
        if missing:
            measures.append({'rule':rule['name'],'basis':'shape_bounding_boxes','status':'not_applicable','clearance_rules':names,'spread_pt':None})
            errors.append(rule['name']+' cannot compare unchecked clearances '+', '.join(missing))
            continue
        gaps=[result['gap'] for result in results];spread=max(gaps)-min(gaps)
        measures.append({'rule':rule['name'],'basis':'shape_bounding_boxes','status':'checked',
                         'clearance_rules':names,'gaps_pt':[round(gap,3) for gap in gaps],'spread_pt':round(spread,3)})
        if spread>tolerance: errors.append(rule['name']+' clearance spread '+str(round(spread,3))+' pt exceeds tolerance '+str(tolerance)+' pt')
    for rule in contract.get('insets',[]):
        use([rule['container'],rule['object']])
        outer=get(rule['container'])['rect'];inner=get(rule['object'])['rect']
        margins={'left':inner[0]-outer[0],'top':inner[1]-outer[1],
          'right':outer[0]+outer[2]-inner[0]-inner[2],'bottom':outer[1]+outer[3]-inner[1]-inner[3]}
        for side,minimum in rule['minimum_pt'].items():
            if margins[side]<minimum: errors.append(rule['name']+' '+side+' inset '+str(round(margins[side],3))+' pt')
    for rule in contract.get('ports',[]):
        use([rule['anchor'],rule['object']])
        x,y,w,h=get(rule['object'])['rect']; fraction=rule.get('fraction',0.5)
        if not 0<=fraction<=1: raise ValueError('Port fraction must be between 0 and 1')
        expected={'left':(x,y+h*fraction),'right':(x+w,y+h*fraction),
                  'top':(x+w*fraction,y),'bottom':(x+w*fraction,y+h)}[rule['side']]
        anchor=get(rule['anchor'])['rect']
        dx=value(anchor,'cx')-expected[0];dy=value(anchor,'cy')-expected[1]
        measures.append({'rule':rule['name'],'port_dx_pt':round(dx,3),'port_dy_pt':round(dy,3)})
        if max(abs(dx),abs(dy))>rule.get('tolerance_pt',1): errors.append(rule['name']+' port misses intended edge position')
    for rule in contract.get('routes',[]):
        anchors=rule['anchors'];use(anchors)
        if len(anchors)<2: raise ValueError('Route needs at least two anchors')
        if not any(k in rule for k in ('max_bends','max_length_pt','max_detour_ratio')):
            raise ValueError('Route must declare a complexity budget '+rule['name'])
        points=[];tolerance=rule.get('tolerance_pt',1)
        for name in anchors:
            r=get(name)['rect']
            if max(r[2:])>1: raise ValueError('Route anchors must be point-sized, at most 1 pt '+name)
            points.append((value(r,'cx'),value(r,'cy')))
        for i,(start,end) in enumerate(zip(anchors,anchors[1:])):
            links=[o for o in objects.values() if o['kind']=='cxnSp' and
                   {o['start_object'],o['end_object']}=={start,end}]
            if len(links)!=1 or links[0]['geometry'] not in ('straightConnector1','line'):
                raise ValueError('Route needs one actual straight connector per anchor pair '+start+' / '+end)
            link=links[0];use([link['name']]);a,b=points[i:i+2]
            expected=[min(a[0],b[0]),min(a[1],b[1]),abs(b[0]-a[0]),abs(b[1]-a[1])]
            if max(abs(p-q) for p,q in zip(link['rect'],expected))>tolerance:
                errors.append(rule['name']+' connector geometry differs from anchor route '+link['name'])
        vectors=[(b[0]-a[0],b[1]-a[1]) for a,b in zip(points,points[1:])]
        vectors=[v for v in vectors if math.hypot(*v)>tolerance]
        length=sum(math.dist(a,b) for a,b in zip(points,points[1:]))
        bends=sum((a[0]*b[0]+a[1]*b[1])/(math.hypot(*a)*math.hypot(*b)) < math.cos(math.radians(1))
                  for a,b in zip(vectors,vectors[1:]))
        direct=sum(abs(b-a) for a,b in zip(points[0],points[-1]))
        detour=length/direct if direct>tolerance else None
        measures.append({'rule':rule['name'],'length_pt':round(length,3),'bends':bends,
                         'detour_vs_manhattan':None if detour is None else round(detour,3)})
        if 'max_bends' in rule and bends>rule['max_bends']: errors.append(rule['name']+' exceeds bend budget '+str(bends))
        if 'max_length_pt' in rule and length>rule['max_length_pt']: errors.append(rule['name']+' exceeds length budget '+str(round(length,3))+' pt')
        if 'max_detour_ratio' in rule and (detour is None or detour>rule['max_detour_ratio']):
            errors.append(rule['name']+' exceeds detour budget or has coincident endpoints')
    coverage=contract.get('coverage',{})
    exempt_objects={item['object'] for item in coverage.get('exceptions',[]) if item.get('reason','').strip()}
    required=set()
    for name in coverage.get('required_objects',[]):
        get(name);required.update(members.get(name,{name}))
    for name in exempt_objects: get(name)
    missing=sorted(required-checked-exempt_objects)
    errors.extend('Critical object has no declared geometry check '+n for n in missing)
    allowed={c.upper() for c in contract.get('allowed_fills',[])}
    for name in contract.get('palette_objects',[]):
        fill=get(name)['fill']
        if fill is None: errors.append('Declared palette object has no resolved direct RGB fill '+name)
        elif fill not in allowed: errors.append('Unexpected fill '+name+' '+fill)
    exempt={frozenset(item['objects']) for item in contract.get('intentional_text_overlaps',[]) if item.get('reason')}
    texts=[o for o in objects.values() if o['kind']=='sp' and o['text'].strip()]
    for a,b in itertools.combinations(texts,2):
        if frozenset([a['name'],b['name']]) in exempt: continue
        common=overlaps(a['rect'],b['rect'])
        area=min(a['rect'][2]*a['rect'][3],b['rect'][2]*b['rect'][3])
        if area and common/area>.12: warnings.append('Review text-box overlap '+a['name']+' / '+b['name'])
    return {'contract_checks_passed':not errors,'errors':errors,'visual_review_warnings':warnings,
            'measurements':measures,'object_count':native_count,
            'coverage':{'required':len(required),'checked':len(required & checked),'missing':missing},
            'limits':['The contract must cover the intended alignment groups; undeclared groups are not checked.',
                      'Coverage only confirms an object participates in a check, not that every necessary relation was declared.',
                      'Clearances measure actual shape bounding boxes, not visible glyph ink, text baselines, line strokes or optical breathing room.',
                      'A clearance without overlapping orthogonal projections is not checked unless an explicit relation_reason disables that condition; unchecked pairs do not count toward coverage.',
                      'Ports use bounding-box edge positions; unusual shapes and actual glyph baselines need rendered review.',
                      'Route metrics use centers of point-sized anchors with verified straight native segments; automatic elbows and curves need rendered review.',
                      'Fill membership does not prove color harmony or appropriate colored area.',
                      'Text-box overlap is a review candidate, not proof of glyph collision.',
                      'Arrow direction, icon meaning and route collisions still require rendered review.']}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pptx',type=Path);p.add_argument('--contract',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if a.out.resolve() in (a.pptx.resolve(),a.contract.resolve()): p.error('Output must not overwrite input')
    report=evaluate(a.pptx,json.loads(a.contract.read_text(encoding='utf-8-sig')))
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'errors':len(report['errors']),'review_warnings':len(report['visual_review_warnings'])}))
    raise SystemExit(0 if report['contract_checks_passed'] else 1)

if __name__=='__main__':main()
