// Native editable mechanism primitives for @oai/artifact-tool.
// Geometry and font sizes use CSS px. Stroke widths come from the shared figure scale.
import { assertFigureScale } from './figure_scale.mjs';
// Historical reference only. Every new component call must select its colors explicitly.
// blue and teal are compatibility slot names, not required hues.
export const palette = Object.freeze({
  ink: '#245A72', neutralInk: '#404040', muted: '#6685A2',
  blue: '#BEDDEA', blueLine: '#82BDD7', teal: '#BBE2E3', tealLine: '#78C5C8',
  memory: '#BBDED6', gray: '#F2F2F2', grayLine: '#BFBFBF',
  accent: '#F3BFA7', accentLine: '#E99E82', accentInk: '#9C5430', white: '#FFFFFF',
});

const slideContracts = new WeakMap();
const createdBounds = new WeakMap();
const nativeRoundingPx = 0.001;
const colorSlots = Object.freeze(Object.keys(palette));

function checkedColors(colors) {
  if (!colors || typeof colors !== 'object' || Array.isArray(colors) ||
      ![Object.prototype, null].includes(Object.getPrototypeOf(colors))) {
    throw new TypeError('colors must be an explicit complete project palette');
  }
  for (const key of Object.keys(colors)) {
    if (!colorSlots.includes(key)) throw new TypeError(`Unknown colors slot ${key}`);
  }
  return Object.freeze(Object.fromEntries(colorSlots.map(key => {
    if (!Object.hasOwn(colors, key) || typeof colors[key] !== 'string' ||
        !/^#[0-9a-fA-F]{6}$/.test(colors[key])) {
      throw new TypeError(`colors.${key} must be explicitly supplied as #RRGGBB`);
    }
    return [key, colors[key].toUpperCase()];
  })));
}

function positive(value, name) {
  if (typeof value !== 'number' || !Number.isFinite(value) || value <= 0) {
    throw new TypeError(`${name} must be a finite positive number`);
  }
  return value;
}

function checkedOptions(options, allowed, name) {
  if (!options || typeof options !== 'object' || Array.isArray(options)) {
    throw new TypeError(`${name} options must be an object with explicit units`);
  }
  for (const key of Object.keys(options)) {
    if (!allowed.includes(key)) throw new TypeError(`Unknown ${name} option ${key}; explicit stroke overrides use weightPx`);
  }
  return options;
}

export function primitives(slide, { prefix = 'mechanism', base = 18, scale = 1, fontSizes, figureScale, colors } = {}) {
  assertFigureScale(figureScale);
  const normalizedColors = checkedColors(colors);
  positive(base, 'base CSS px');
  positive(scale, 'local geometry scale');
  const requested = fontSizes;
  if (!Array.isArray(requested) || !requested.length || requested.length > 4 || requested.some(v => !Number.isFinite(v) || v <= 0)) {
    throw new Error('fontSizes must explicitly contain one to four finite positive CSS pixel sizes');
  }
  const normalized = [...new Set(requested)].sort((a,b)=>a-b);
  const established = slideContracts.get(slide);
  if (established && JSON.stringify(established.fontSizes) !== JSON.stringify(normalized)) {
    throw new Error('All components on one slide must share the same fontSizes');
  }
  if (established && established.figureScale.signature !== figureScale.signature) {
    throw new Error('All components on one slide must share the same figureScale');
  }
  if (established && JSON.stringify(established.colors) !== JSON.stringify(normalizedColors)) {
    throw new Error('All components on one slide must share the same colors');
  }
  const sharedSizes = established?.fontSizes ?? Object.freeze(normalized);
  const sharedScale = established?.figureScale ?? figureScale;
  const sharedColors = established?.colors ?? normalizedColors;
  slideContracts.set(slide, {fontSizes: sharedSizes, figureScale: sharedScale, colors: sharedColors});
  function fontSize(size) {
    const desired = positive(size, 'requested font size CSS px');
    return sharedSizes.reduce((best,current)=>Math.abs(current-desired)<Math.abs(best-desired)?current:best);
  }
  let serial = 0;
  const p = sharedColors;
  const names = [];
  function lineStyle(options = {}) {
    const {color = p.ink, role = 'normal', dashed = false, weightPx} = checkedOptions(options,
      ['color', 'role', 'dashed', 'weightPx'], 'lineStyle');
    const roleWidth = sharedScale.strokePx(role);
    const width = weightPx === undefined ? roleWidth : positive(weightPx, 'weightPx');
    return {fill: color, width, style: dashed ? 'dashed' : 'solid'};
  }
  function shape(name, x, y, w, h, options = {}) {
    const {geometry = 'rect', fill = p.white, stroke = 'none', role = 'module', weightPx, radius = 0} = checkedOptions(options,
      ['geometry', 'fill', 'stroke', 'role', 'weightPx', 'radius'], 'shape');
    const style = lineStyle({color: stroke, role, weightPx});
    if (stroke === 'none') style.width = 0;
    const id = `${prefix}-${name}-${++serial}`;
    const s = slide.shapes.add({ name: id, geometry,
      position: { left: x*scale, top: y*scale, width: w*scale, height: h*scale },
      fill, line: style,
      ...(radius ? {borderRadius: radius*scale} : {}) });
    createdBounds.set(s, {left:x*scale, top:y*scale, width:w*scale, height:h*scale});
    names.push(id); return s;
  }
  function text(name, value, x, y, w, h, { size=base, bold=false, color=p.ink, align='center' }={}) {
    const s=shape(name,x,y,w,h,{geometry:'textbox',fill:'none',stroke:'none'});
    s.text=value;
    s.text.style={typeface:'Times New Roman',fontSize:fontSize(size),bold,italic:false,color,
      alignment:align,verticalAlignment:'middle',wrap:'none',autoFit:'none',insets:0};
    return s;
  }
  function line(name,x1,y1,x2,y2,options={}) {
    const {color=p.ink,role='normal',weightPx} = checkedOptions(options, ['color','role','weightPx'], 'line');
    if (x1 !== x2 && y1 !== y2) throw new Error('line supports orthogonal associations only; derive both endpoints from a shared coordinate');
    return shape(name,Math.min(x1,x2),Math.min(y1,y2),Math.abs(x2-x1),Math.abs(y2-y1),
      {geometry:'line',fill:'none',stroke:color,role,weightPx});
  }
  function arrow(from,to,options={}) {
    const {color=p.ink,fromSide='right',toSide='left',dashed=false,kind='straight',role='normal',heads,weightPx} = checkedOptions(options,
      ['color','fromSide','toSide','dashed','kind','role','heads','weightPx'], 'arrow');
    if (kind !== 'straight') throw new Error('Automatic elbows and curves are not allowed for flow; use route with explicit orthogonal waypoints');
    const a=port(from,fromSide), b=port(to,toSide);
    if (!orthogonal(a,b)) throw new Error('Arrow ports are not axis-aligned; reposition modules or use route with explicit waypoints');
    return slide.shapes.connect(from,to,{kind,fromSide,toSide,
      line:lineStyle({color,role,dashed,weightPx}),
      tail:{type:'triangle',...sharedScale.arrowhead(role,heads)}});
  }
  function port(object,side) {
    const r=createdBounds.get(object);
    if (!r) throw new Error('Flow ports must use shapes created by primitives; external or moved shapes need freshly derived ports and native validation');
    const sides={left:[r.left,r.top+r.height/2],right:[r.left+r.width,r.top+r.height/2],
      top:[r.left+r.width/2,r.top],bottom:[r.left+r.width/2,r.top+r.height]};
    if (!Object.hasOwn(sides,side)) throw new Error('Port side must be left, right, top or bottom');
    return sides[side];
  }
  function orthogonal(a,b) {
    const dx=Math.abs(a[0]-b[0]),dy=Math.abs(a[1]-b[1]);
    return (dx<=nativeRoundingPx || dy<=nativeRoundingPx) && Math.max(dx,dy)>nativeRoundingPx;
  }
  function route(from,to,options={}) {
    const {via=[],pathRole='main',color=p.ink,fromSide='right',toSide='left',dashed=false,role='normal',heads,weightPx} = checkedOptions(options,
      ['via','pathRole','color','fromSide','toSide','dashed','role','heads','weightPx'], 'route');
    const budgets={main:0,auxiliary:1,feedback:2};
    if (!Object.hasOwn(budgets,pathRole)) throw new Error('pathRole must be main, auxiliary or feedback');
    if (!Array.isArray(via) || via.some(v=>!Array.isArray(v)||v.length!==2||v.some(n=>typeof n!=='number'||!Number.isFinite(n)))) {
      throw new Error('via must contain explicit [x,y] points in local CSS pixels');
    }
    const points=[port(from,fromSide),...via.map(p=>p.map(n=>n*scale)),port(to,toSide)];
    const axes=[];
    for(let i=1;i<points.length;i++) {
      if(!orthogonal(points[i-1],points[i])) throw new Error('Every route segment must be nonzero and axis-aligned');
      axes.push(Math.abs(points[i][0]-points[i-1][0])<=nativeRoundingPx?'y':'x');
    }
    const bends=axes.slice(1).filter((a,i)=>a!==axes[i]).length;
    if(bends>budgets[pathRole]) throw new Error('Route exceeds its bend budget; rearrange modules');
    for(let i=1;i<axes.length;i++) {
      const a=points[i-1],b=points[i],c=points[i+1];
      if(axes[i]===axes[i-1] && ((b[0]-a[0])*(c[0]-b[0])+(b[1]-a[1])*(c[1]-b[1]))<0) {
        throw new Error('Route doubles back over itself');
      }
    }
    if(pathRole!=='feedback') for(const dim of [0,1]) {
      const directions=new Set(points.slice(1).map((p,i)=>Math.sign(p[dim]-points[i][dim])).filter(Boolean));
      if(directions.size>1) throw new Error('Route reverses an axis direction; rearrange modules');
    }
    // Tiny editable anchors preserve a chosen channel through native export.
    // Their sub-EMU endpoint gaps are covered only by the native rounding tolerance.
    const anchorSize=0.0001;
    const nodes=[from,...points.slice(1,-1).map((p,i)=>shape(`route-anchor-${i}`,p[0]/scale-anchorSize/2,p[1]/scale-anchorSize/2,anchorSize,anchorSize,{fill:'none',stroke:'none'})),to];
    const segments=[];
    for(let i=1;i<nodes.length;i++) {
      const [a,b]=[points[i-1],points[i]],horizontal=axes[i-1]==='x';
      const direction=horizontal?(b[0]>a[0]?'right':'left'):(b[1]>a[1]?'bottom':'top');
      const opposite={right:'left',left:'right',bottom:'top',top:'bottom'};
      const options={kind:'straight',fromSide:i===1?fromSide:direction,toSide:i===nodes.length-1?toSide:opposite[direction],line:lineStyle({color,role,dashed,weightPx})};
      if(i===nodes.length-1) options.tail={type:'triangle',...sharedScale.arrowhead(role,heads)};
      segments.push(slide.shapes.connect(nodes[i-1],nodes[i],options));
    }
    return {segments,anchors:nodes.slice(1,-1),pointsPx:points,pathRole,bends};
  }
  function tokens(name,x,y,{count=4,size=14,gap=7,fill=p.blue,stroke='none',selected=null}={}) {
    const result=[];
    for(let i=0;i<count;i++) result.push(shape(`${name}-${i}`,x+i*(size+gap),y,size,size,
      {fill:i===selected?p.accent:fill,stroke,role:'icon',radius:2}));
    return result;
  }
  function frozen(x,y,{size=18,color=p.muted}={}) {
    // A lock denotes fixed model parameters, not security.
    const shackle=shape('frozen-shackle',x+size*.24,y,size*.52,size*.66,{geometry:'ellipse',fill:'none',stroke:color,role:'icon'});
    const body=shape('frozen-body',x+size*.08,y+size*.44,size*.84,size*.6,{fill:p.white,stroke:color,role:'icon',radius:2});
    shape('frozen-keyhole',x+size*.44,y+size*.61,size*.12,size*.19,{geometry:'ellipse',fill:color,stroke:'none'});
    return {shackle,body};
  }
  function model(name,label,x,y,w=184,h=62,{fill=p.blue,stroke=p.blueLine,isFrozen=false,subtitle=null}={}) {
    const body=shape(name,x,y,w,h,{fill,stroke,role:'module',radius:4});
    const right=isFrozen?29:8;
    const labelShape=text(`${name}-label`,label,x+8,y+7,w-right-8,subtitle?25:h-14,{bold:true,size:base});
    if(subtitle) text(`${name}-sub`,subtitle,x+8,y+34,w-16,19,{size:base*.85});
    if(isFrozen) frozen(x+w-26,y+10,{size:17});
    return {body,label:labelShape};
  }
  function memory(name,x,y,w=126,h=48,{label='Memory',fill=p.memory}={}) {
    // A small offset stack is a persistent store; a single token row is working context.
    shape(`${name}-back`,x+8,y-8,w,h,{fill:p.white,stroke:p.tealLine,role:'boundary',radius:3});
    shape(`${name}-mid`,x+4,y-4,w,h,{fill:p.white,stroke:p.tealLine,role:'boundary',radius:3});
    const body=shape(name,x,y,w,h,{fill,stroke:p.tealLine,role:'module',radius:3});
    const labelShape=text(`${name}-label`,label,x+8,y+8,w-16,h-16,{bold:true});
    return {body,label:labelShape};
  }
  function operator(name,value,x,y,{size=30,color=p.ink,fill=p.white}={}) {
    const body=shape(name,x,y,size,size,{geometry:'ellipse',fill,stroke:color,role:'module'});
    text(`${name}-label`,value,x,y,size,size,{size:base,bold:true,color});
    return body;
  }
  function observation(name,x,y,{w=62,h=43}={}) {
    // Camera symbol for a measured observation. It is never an experimental frame.
    const body=shape(name,x,y,w,h,{fill:p.gray,stroke:p.grayLine,role:'icon',radius:3});
    shape(`${name}-top`,x+w*.18,y-6,w*.27,8,{fill:p.gray,stroke:p.grayLine,role:'icon',radius:2});
    shape(`${name}-lens`,x+w*.34,y+h*.2,h*.56,h*.56,{geometry:'ellipse',fill:p.white,stroke:p.muted,role:'icon'});
    return body;
  }
  return {shape,text,line,lineStyle,arrow,route,tokens,frozen,model,memory,operator,observation,names,fontSizes:[...sharedSizes],figureScale:sharedScale,colors:sharedColors};
}

export function addComponentExamples(slide, {figureScale, fontSizes, colors, base=18, scale=1} = {}) {
  const c=primitives(slide,{prefix:'kit',base,scale,fontSizes,figureScale,colors});
  const p=c.colors;
  const anchors=[];
  function title(n,value,x,y){const s=c.text(`title-${n}`,value,x,y,344,32,{size:22,bold:true});anchors.push(s);return s;}
  // No outer cards. Cells are a catalog only, not a prescribed framework layout.
  title(1,'Frozen expert',28,20);
  c.model('expert','World expert',100,93,200,64,{isFrozen:true,subtitle:'Dynamics prediction'});
  c.tokens('expert-input',148,194,{fill:p.blue});
  c.text('input-label','Observation tokens',70,220,260,25,{size:16});
  c.line('expert-input-link',187,190,187,158,{color:p.blueLine});
  c.text('fixed-caption','Lock marks fixed parameters',42,265,318,24,{size:16,color:p.neutralInk});

  title(2,'Latent comparison',428,20);
  const a=c.tokens('prediction',466,100,{count:4,fill:p.blue});
  const b=c.tokens('observation',466,176,{count:4,fill:p.memory});
  c.text('prediction-name','Predicted',442,71,125,22,{size:16});
  c.text('observation-name','Observed',442,201,125,22,{size:16});
  const delta=c.operator('delta','Δ',610,130,{size:34});
  c.route(a[3],delta,{fromSide:'right',toSide:'top',via:[[627,107]],pathRole:'auxiliary',color:p.blueLine});
  c.route(b[3],delta,{fromSide:'right',toSide:'bottom',via:[[627,183]],pathRole:'auxiliary',color:p.tealLine});
  const err=c.tokens('error',705,140,{count:1,fill:p.accent});
  c.arrow(delta,err[0],{color:p.accentLine});
  c.text('error-name','Error',670,171,90,22,{size:16,color:p.accentInk});
  c.text('compare-caption','Show the two operands',442,265,318,24,{size:16,color:p.neutralInk});

  title(3,'Persistent memory',828,20);
  const prev=c.memory('memory-old',858,126,104,49,{label:'Mₜ₋₁'});
  const update=c.operator('memory-update','U',1000,135.5,{size:30});
  const curr=c.memory('memory-new',1068,126,104,49,{label:'Mₜ'});
  c.arrow(prev.body,update,{color:p.tealLine});c.arrow(update,curr.body,{color:p.tealLine});
  const obs=c.observation('real-observation',983,64,{w:64,h:39});
  c.arrow(obs,update,{fromSide:'bottom',toSide:'top',color:p.tealLine});
  c.text('real-only','Real observation',922,205,236,24,{size:16});
  c.text('memory-caption','Across decision steps',842,265,318,24,{size:16,color:p.neutralInk});

  title(4,'Layer context',28,339);
  const left=c.model('layer-a','Layer ℓ',49,413,120,49,{fill:p.white,stroke:p.blueLine});
  const right=c.model('layer-b','Layer ℓ+1',237,413,120,49,{fill:p.white,stroke:p.blueLine});
  c.arrow(left.body,right.body,{color:p.blueLine});
  c.tokens('working-context',164,486,{count:4,fill:p.memory,size:12,gap:5});
  c.text('context-label','Zℓ',168,516,62,25,{size:18});
  c.line('context-link',202,481,202,440,{color:p.tealLine});
  c.text('context-caption','Within one model pass',42,584,318,24,{size:16,color:p.neutralInk});

  title(5,'Targeted gradient',428,339);
  const z=c.model('optimized-state','Z',448,423,78,52,{fill:p.white,stroke:p.tealLine});
  const head=c.model('fixed-head','Head',562,423,91,52,{fill:p.blue,stroke:p.blueLine,isFrozen:true});
  const loss=c.model('loss','Loss',689,423,85,52,{fill:p.accent,stroke:p.accentLine});
  c.arrow(z.body,head.body);c.arrow(head.body,loss.body);
  // Explicit native segments keep the U-shaped route consistent in PowerPoint.
  // An automatically exported bottom-to-bottom elbow can change its route there.
  const gradientRole='primary';
  c.route(loss.body,z.body,{fromSide:'bottom',toSide:'bottom',via:[[731.5,510],[487,510]],pathRole:'feedback',dashed:true,color:p.accentLine,role:gradientRole});
  c.text('gradient-label','Update Z only',480,532,260,23,{size:16,color:p.accentInk});
  c.text('gradient-caption','Gradient ends at its variable',442,584,318,24,{size:16,color:p.neutralInk});

  title(6,'Measured outcome',828,339);
  const action=c.tokens('action',851,441.5,{count:4,fill:p.teal});
  const obs2=c.observation('outcome',1027,423,{w:72,h:51});
  c.arrow(action[3],obs2,{color:p.tealLine});
  const valid=c.operator('verified','✓',1140,433.5,{size:30,color:p.ink});
  c.arrow(obs2,valid,{color:p.grayLine});
  c.text('action-label','Action',840,485,110,25,{size:16});
  c.text('outcome-label','Observe',1005,485,115,25,{size:16});
  c.text('verified-label','Verify',1120,485,78,25,{size:16});
  c.text('evidence-caption','Use a check only after verification',842,584,338,24,{size:16,color:p.neutralInk});
  return {titleNames:anchors.map(s=>s.name),palette:p};
}

