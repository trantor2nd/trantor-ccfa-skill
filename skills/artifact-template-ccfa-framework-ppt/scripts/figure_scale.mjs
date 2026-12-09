// Scale native PowerPoint points by effective figure width before converting to CSS px.
// paperWidthMm is the printed effective content width, excluding canvas margins.
const CSS_PX_PER_PT = 4 / 3;
const PT_PER_MM = 72 / 25.4;
const requiredStrokeRoles = ['primary', 'normal', 'auxiliary', 'module', 'boundary', 'icon'];
const requiredArrowRoles = ['primary', 'normal', 'auxiliary'];
const headSizes = new Set(['sm', 'med', 'lg']);
const figureScales = new WeakSet();

function positive(value, name) {
  if (typeof value !== 'number' || !Number.isFinite(value) || value <= 0) {
    throw new TypeError(`${name} must be a finite positive number in the declared unit`);
  }
  return value;
}

function record(value, name) {
  if (!value || typeof value !== 'object' || Array.isArray(value) ||
      ![Object.prototype, null].includes(Object.getPrototypeOf(value))) {
    throw new TypeError(`${name} must be a plain object`);
  }
  return value;
}

function heads(value, name) {
  record(value, name);
  if (Object.keys(value).some(key => !['width', 'length'].includes(key)) ||
      !headSizes.has(value.width) || !headSizes.has(value.length)) {
    throw new TypeError(`${name} must contain width and length using sm, med or lg`);
  }
  return Object.freeze({width: value.width, length: value.length});
}

export function createFigureScale(options = {}) {
  record(options, 'figure scale options');
  const allowed = ['referenceContentWidthPt', 'outputContentWidthPt', 'referenceStrokePt', 'arrowheads', 'paperWidthMm'];
  for (const key of Object.keys(options)) {
    if (!allowed.includes(key)) throw new TypeError(`Unknown figure scale option ${key}; use explicit Pt or Mm units`);
  }
  const referenceContentWidthPt = positive(options.referenceContentWidthPt, 'referenceContentWidthPt');
  const outputContentWidthPt = positive(options.outputContentWidthPt, 'outputContentWidthPt');
  const paperWidthMm = positive(options.paperWidthMm === undefined ? 180 : options.paperWidthMm, 'paperWidthMm');
  const sourceStrokes = record(options.referenceStrokePt, 'referenceStrokePt');
  const sourceHeads = record(options.arrowheads, 'arrowheads');
  for (const role of requiredStrokeRoles) {
    if (!Object.hasOwn(sourceStrokes, role)) throw new TypeError(`referenceStrokePt is missing ${role}`);
  }
  for (const role of requiredArrowRoles) {
    if (!Object.hasOwn(sourceHeads, role)) throw new TypeError(`arrowheads is missing ${role}`);
  }
  const referenceStrokePt = Object.freeze(Object.fromEntries(Object.keys(sourceStrokes).sort().map(role => {
    if (!/^[A-Za-z][A-Za-z0-9_]*$/.test(role)) throw new TypeError(`Invalid stroke role ${role}`);
    return [role, positive(sourceStrokes[role], `referenceStrokePt.${role}`)];
  })));
  const arrowheads = Object.freeze(Object.fromEntries(Object.keys(sourceHeads).sort().map(role => {
    if (!Object.hasOwn(referenceStrokePt, role)) throw new TypeError(`Arrow role ${role} has no reference stroke`);
    return [role, heads(sourceHeads[role], `arrowheads.${role}`)];
  })));
  const scaleRatio = positive(outputContentWidthPt / referenceContentWidthPt, 'scaleRatio');
  const paperWidthPt = positive(paperWidthMm * PT_PER_MM, 'paperWidthPt');
  const paperScaleRatio = positive(paperWidthPt / outputContentWidthPt, 'paperScaleRatio');
  const ptToPx = valuePt => positive(positive(valuePt, 'valuePt') * CSS_PX_PER_PT, 'converted CSS px');
  const pxToPt = valuePx => positive(positive(valuePx, 'valuePx') / CSS_PX_PER_PT, 'converted pt');
  function strokePt(role) {
    if (!Object.hasOwn(referenceStrokePt, role)) throw new TypeError(`Unknown stroke role ${role}`);
    return positive(referenceStrokePt[role] * scaleRatio, `output stroke ${role}`);
  }
  function arrowhead(role, override) {
    if (!Object.hasOwn(referenceStrokePt, role)) throw new TypeError(`Unknown stroke role ${role}`);
    if (override !== undefined) return heads(override, `arrowhead override ${role}`);
    if (!Object.hasOwn(arrowheads, role)) throw new TypeError(`No arrowhead declared for ${role}`);
    return arrowheads[role];
  }
  const contract = {
    schemaVersion: 1,
    referenceContentWidthPt,
    outputContentWidthPt,
    outputContentWidthPx: ptToPx(outputContentWidthPt),
    referenceStrokePt,
    arrowheads,
    paperWidthMm,
    paperWidthBasis: 'effective_content',
    paperWidthPt,
    scaleRatio,
    paperScaleRatio,
    cssPxPerPt: CSS_PX_PER_PT,
    ptToPx,
    pxToPt,
    strokePt,
    strokePx: role => ptToPx(strokePt(role)),
    paperStrokePt: role => positive(strokePt(role) * paperScaleRatio, `paper stroke ${role}`),
    paperSizePt: outputSizePt => positive(positive(outputSizePt, 'outputSizePt') * paperScaleRatio, 'paper size pt'),
    arrowhead,
    signature: JSON.stringify({referenceContentWidthPt, outputContentWidthPt, referenceStrokePt, arrowheads, paperWidthMm}),
  };
  // Check derived values now, not halfway through drawing an oversized or invalid figure.
  for (const role of Object.keys(referenceStrokePt)) {
    contract.strokePx(role);
    contract.paperStrokePt(role);
  }
  Object.freeze(contract);
  figureScales.add(contract);
  return contract;
}

export function assertFigureScale(value) {
  if (!value || !figureScales.has(value)) {
    throw new TypeError('figureScale must be explicitly created with createFigureScale');
  }
  return value;
}
