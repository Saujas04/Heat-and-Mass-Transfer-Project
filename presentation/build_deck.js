// Group 1 HMT presentation: engineering-drawing theme
const pptxgen = require('pptxgenjs');
const { applyTheme } = require('/root/.claude/skills/synced/c6d2a082-6e25-47cf-b2ca-989228e460a5_e66b3025-4c38-4e2b-998e-2ea830c154f2/pptx/scripts/apply_theme.js');

const THEME = {
  name: 'Group 1 Drawing', headFontFace: 'Arial', bodyFontFace: 'Arial',
  colors: { dk1: '1A1A1A', lt1: 'FFFFFF', dk2: '5A5A5A', lt2: 'F2F4F6', accent1: 'C0392B', accent2: '1F5FA8',
            accent3: 'B87500', accent4: '2E6B4F', accent5: '8A9096', accent6: 'D7DCE1', hlink: '1F5FA8', folHlink: '5A5A5A' },
};
const HEX = THEME.colors; const MONO = 'Courier New';
const pres = new pptxgen(); pres.layout = 'LAYOUT_16x9';
pres.title = 'Liquid-cooling test rig: Group 1'; pres.author = 'Group 1';
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

// ---------- layouts: drawing sheet with border frame and title block ----------
const frame = [
  { rect: { x: 0.15, y: 0.15, w: 9.7, h: 5.325, fill: { type: 'none' }, line: { color: C.text1, width: 0.75 } } },
  { rect: { x: 6.25, y: 5.05, w: 3.6, h: 0.425, fill: { color: C.background1 }, line: { color: C.text1, width: 0.75 } } },
  { line: { x: 7.75, y: 5.05, w: 0, h: 0.425, line: { color: C.text1, width: 0.75 } } },
  { line: { x: 9.15, y: 5.05, w: 0, h: 0.425, line: { color: C.text1, width: 0.75 } } },
  { text: { text: 'GROUP 1 · HMT', options: { x: 6.25, y: 5.05, w: 1.5, h: 0.425, fontFace: MONO, fontSize: 9, bold: true, color: C.text1, align: 'center', valign: 'middle', margin: 0 } } },
  { text: { text: 'LIQUID-COOLING TEST RIG · 27 NOV 2026', options: { x: 0.35, y: 5.1, w: 5.6, h: 0.32, fontFace: MONO, fontSize: 9, color: C.text2, valign: 'middle', margin: 0 } } },
];
pres.defineSlideMaster({
  title: 'G1_TITLE', background: { color: C.background1 }, objects: frame,
  slideNumber: { x: 9.15, y: 5.05, w: 0.7, h: 0.425, fontFace: MONO, fontSize: 10, bold: true, color: C.text1, align: 'center', valign: 'middle' },
  placeholders: [],
});
pres.defineSlideMaster({
  title: 'G1_CONTENT', background: { color: C.background1 }, objects: [...frame,
    { placeholder: { options: { name: 'title', type: 'title', x: 0.5, y: 0.32, w: 9.0, h: 0.62, fontSize: 28, bold: true, color: C.text1, valign: 'middle', margin: 0 }, text: '' } }],
  slideNumber: { x: 9.15, y: 5.05, w: 0.7, h: 0.425, fontFace: MONO, fontSize: 10, bold: true, color: C.text1, align: 'center', valign: 'middle' },
});

// ---------- helpers ----------
const sec = (s, t) => s.addText(t, { x: 7.75, y: 5.05, w: 1.4, h: 0.425, fontFace: MONO, fontSize: 8.5, bold: true, color: C.text1, align: 'center', valign: 'middle', margin: 0, isTextBox: true, objectName: 'section cell' });
const tag = (s, x, y, text, col, w = 0.78, h = 0.3, fs = 10.5) => {
  s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: col }, line: { color: col, width: 0 }, objectName: 'tag ' + text });
  s.addText(text, { x, y, w, h, fontFace: MONO, fontSize: fs, bold: true, color: C.background1, align: 'center', valign: 'middle', margin: 0, isTextBox: true });
};
const T = (s, text, o) => s.addText(text, Object.assign({ fontSize: 14, color: C.text1, valign: 'top', margin: 0, isTextBox: true }, o));
const box = (s, x, y, w, h, o = {}) => s.addShape(pres.shapes.RECTANGLE, Object.assign({ x, y, w, h, fill: { color: o.fill || C.background1 }, line: { color: o.line || C.text1, width: o.lw || 1 } }, o.extra || {}));
const arrow = (s, x, y, w, h, col = C.text1, wd = 1.5) => s.addShape(pres.shapes.LINE, { x, y, w, h, line: { color: col, width: wd, endArrowType: 'triangle' } });
const sections = ['01 Objective', '02 Process design', '03 Setup', '04 DAQ and control', '05 Observations', '06 Improvements', 'Close'];

// ======================= 1. TITLE =======================
pres.addSection({ title: sections[0] });
let s = pres.addSlide({ masterName: 'G1_TITLE', sectionTitle: sections[0] });
sec(s, 'TITLE SHEET');
T(s, 'GROUP 1  ·  HEAT AND MASS TRANSFER', { x: 0.5, y: 0.65, w: 5.6, h: 0.3, fontFace: MONO, fontSize: 12, bold: true, color: C.accent1 });
T(s, 'Cooling a 160 W chip with water', { x: 0.5, y: 1.05, w: 5.6, h: 1.75, fontSize: 40, bold: true, valign: 'top', objectName: 'deck title' });
T(s, 'A liquid-cooling test rig that measures heat flow at every stage and holds the chip temperature with fan speed', { x: 0.5, y: 2.95, w: 5.4, h: 0.85, fontSize: 16, color: C.text2 });
const specs = [['HEAT IN', '160 W'], ['FLOW', '≈1.25 L/min'], ['SET POINT', '62 °C']];
specs.forEach(([k, v], i) => {
  const x = 0.5 + i * 1.85;
  T(s, k, { x, y: 4.05, w: 1.7, h: 0.25, fontFace: MONO, fontSize: 10, color: C.text2 });
  T(s, v, { x, y: 4.3, w: 1.75, h: 0.45, fontSize: 22, bold: true, color: i === 0 ? C.accent1 : i === 1 ? C.accent2 : C.text1 });
});
s.addImage({ path: 'rig_side.jpg', x: 6.45, y: 0.4, w: 3.2, h: 4.27, altText: 'Photo of the rig: two radiators on the top deck, push-fit plumbing and wiring below', objectName: 'rig photo' });
T(s, 'Fig. 1  The rig on the bench', { x: 6.45, y: 4.72, w: 3.2, h: 0.25, fontFace: MONO, fontSize: 9, color: C.text2 });
s.addNotes('Introduce the team (add names here). One line: we built a rig that stands in for a CPU, carries its heat away with water and radiators, measures the heat at every stage, and controls the chip temperature with fan speed. 30-minute slot: about 20 minutes of slides, 10 minutes of demo and questions.');

// ======================= 2. OBJECTIVE =======================
s = pres.addSlide({ masterName: 'G1_CONTENT', sectionTitle: sections[0] });
s.addText('What we set out to do', { placeholder: 'title' }); sec(s, '01 OBJECTIVE');
const objs = [
  ['OBJ-1', 'Emulate a CPU', 'Four 40 W cartridge heaters in an aluminium block stand in for a 160 W processor.', C.accent1],
  ['OBJ-2', 'Measure every step of the heat path', 'Conduction in the block, convection into the water and radiator to air, from thermocouples and a flow meter.', C.accent2],
  ['OBJ-3', 'Control the chip temperature', 'Hold the chip face at a set point by changing fan speed: feedforward plus PI.', C.text1],
];
objs.forEach(([t, h, d, col], i) => {
  const y = 1.25 + i * 1.18;
  tag(s, 0.5, y + 0.02, t, col);
  T(s, h, { x: 1.45, y, w: 4.5, h: 0.35, fontSize: 17, bold: true });
  T(s, d, { x: 1.45, y: y + 0.4, w: 4.5, h: 0.65, fontSize: 14, color: C.text2 });
});
box(s, 6.35, 1.2, 3.15, 3.55, { fill: C.background2, line: C.background2 });
[['160 W', 'heat load, like a desktop CPU', C.accent1], ['6 + 1', 'temperature probes plus a flow meter', C.accent2], ['62 °C', 'chip-face set point, held by the fans', C.text1]].forEach(([v, l, col], i) => {
  const y = 1.38 + i * 1.12;
  T(s, v, { x: 6.6, y, w: 2.8, h: 0.55, fontSize: 30, bold: true, color: col });
  T(s, l, { x: 6.6, y: y + 0.55, w: 2.8, h: 0.35, fontSize: 12, color: C.text2 });
});
s.addNotes('Three objectives, in the order the project unfolds: build a heat source that behaves like a CPU, measure where the heat goes at each stage, then close the loop with fan control. The numbers on the right are the operating point we designed for.');

// ======================= 3. HEAT PATH =======================
pres.addSection({ title: sections[1] });
s = pres.addSlide({ masterName: 'G1_CONTENT', sectionTitle: sections[1] });
s.addText('The heat path as a chain of resistances', { placeholder: 'title' }); sec(s, '02 PROCESS DESIGN');
T(s, 'Like current through resistors: temperature drop = heat flow × thermal resistance (ΔT = Q·R)', { x: 0.5, y: 1.05, w: 9.0, h: 0.3, fontSize: 14, color: C.text2 });
// chain: source, node, R, node, R, node, R, node
const yC = 2.0, hC = 1.2;
box(s, 0.5, yC, 1.35, hC, { fill: HEX.accent1, line: HEX.accent1 });
T(s, 'Heaters', { x: 0.5, y: yC + 0.2, w: 1.35, h: 0.35, fontSize: 15, bold: true, color: C.background1, align: 'center' });
T(s, '160 W', { x: 0.5, y: yC + 0.6, w: 1.35, h: 0.35, fontFace: MONO, fontSize: 14, bold: true, color: C.background1, align: 'center' });
const Rs = [['Al block', 'conduction, 120 mm', 'R = 0.42 K/W'], ['Paste + waterbath', 'contact + convection', 'R = 0.12 K/W'], ['2 radiators + fans', 'water to air', 'R ≈ 0.08 K/W']];
const nodes = [['134 °C', 'heater end'], ['62 °C', 'chip face'], ['44 °C', 'water'], ['31 °C', 'room']];
const xs = [2.0, 4.6, 7.2]; // R box x
nodes.forEach(([t, l], i) => {
  const x = [1.95, 4.4, 7.0, 9.45][i];
  s.addShape(pres.shapes.OVAL, { x: x - 0.12, y: yC + hC / 2 - 0.12, w: 0.24, h: 0.24, fill: { color: C.text1 }, line: { color: C.text1 } });
  T(s, t, { x: x - 0.6, y: yC + hC + 0.15, w: 1.2, h: 0.35, fontSize: 18, bold: true, align: 'center', color: i === 0 ? C.accent1 : i === 3 ? C.accent2 : C.text1 });
  T(s, l, { x: x - 0.6, y: yC + hC + 0.52, w: 1.2, h: 0.28, fontSize: 11, align: 'center', color: C.text2 });
});
Rs.forEach(([h, sub, r], i) => {
  const x = [2.15, 4.65, 7.25][i], w = [2.1, 2.2, 2.05][i];
  box(s, x, yC, w, hC, { lw: 1.25 });
  T(s, h, { x: x + 0.1, y: yC + 0.12, w: w - 0.2, h: 0.32, fontSize: 14, bold: true, align: 'center' });
  T(s, sub, { x: x + 0.1, y: yC + 0.45, w: w - 0.2, h: 0.28, fontSize: 11, color: C.text2, align: 'center' });
  T(s, r, { x: x + 0.1, y: yC + 0.78, w: w - 0.2, h: 0.3, fontFace: MONO, fontSize: 12, bold: true, align: 'center' });
});
[[1.85, 0.1], [4.25, 0.15], [6.85, 0.15], [9.3, 0.15]].forEach(([x, w]) => s.addShape(pres.shapes.LINE, { x, y: yC + hC / 2, w, h: 0, line: { color: C.text1, width: 1.25 } }));
T(s, [{ text: 'Reading it: ', options: { bold: true } }, { text: 'the block is deliberately long because it is our heat-flux meter. After that, the paste-and-waterbath step (18 °C) costs more than the radiators (13 °C).' }],
  { x: 0.5, y: 4.15, w: 9.0, h: 0.7, fontSize: 14 });
s.addNotes('Model prediction at 160 W, fan near 23 %, 31 °C room. Each box is a thermal resistance; each dot is a temperature. 0.42 K/W = 0.12 m / (180 W/mK × 0.0016 m²). Paste 0.024 + waterbath base 0.006 + convection 0.091 K/W. Radiators: 160 W over 12.7 K, about 0.08 K/W.');

// ======================= 4. DESIGN ITERATIONS =======================
s = pres.addSlide({ masterName: 'G1_CONTENT', sectionTitle: sections[1] });
s.addText('How the design changed before we built it', { placeholder: 'title' }); sec(s, '02 PROCESS DESIGN');
const revs = [
  ['REV A', 'First model', 'i7 at 200 W, one 240 mm radiator, 2 L/min assumed. Numbers looked fine on paper.', C.text2],
  ['REV B', 'Real parts', 'One 120 mm radiator and small tube: chip 78 °C, flow under 1 L/min.', C.text2],
  ['REV C', '600 W idea', 'Two 300 W heaters: water reaches ~99 °C. Rejected before buying.', C.accent1],
  ['REV D', 'As built', '4 × 40 W at 12 V, two radiators in parallel, block flipped onto the waterbath.', C.accent2],
];
revs.forEach(([t, h, d, col], i) => {
  const x = 0.5 + i * 2.3;
  tag(s, x, 1.3, t, col, 0.8);
  if (i < 3) s.addShape(pres.shapes.LINE, { x: x + 0.85, y: 1.45, w: 1.4, h: 0, line: { color: C.text1, width: 1, dashType: 'dash', endArrowType: 'triangle' } });
  T(s, h, { x, y: 1.8, w: 2.05, h: 0.35, fontSize: 16, bold: true, color: col === C.text2 ? C.text1 : col });
  T(s, d, { x, y: 2.2, w: 2.05, h: 1.3, fontSize: 13, color: C.text2 });
});
box(s, 0.5, 3.75, 9.0, 1.05, { fill: C.background2, line: C.background2 });
T(s, [{ text: 'Rule we followed: ', options: { bold: true } }, { text: 'every change went through the model first. It caught boiling water at 600 W, an undersized 12 V supply (13.3 A needed) and a 0-RPM fan mode before any of them reached the bench.' }],
  { x: 0.75, y: 3.9, w: 8.5, h: 0.8, fontSize: 14 });
s.addNotes('Walk left to right. The point is that the build we show today is the fourth version of the design. REV C is the important one: with two 300 W heaters in parallel the radiators cannot shed the heat and the water boils. Wiring the same heaters lower, then switching to four 40 W 12 V cartridges, fixed it.');

// ======================= 5. MECHANICAL =======================
pres.addSection({ title: sections[2] });
s = pres.addSlide({ masterName: 'G1_CONTENT', sectionTitle: sections[2] });
s.addText('Mechanical setup', { placeholder: 'title' }); sec(s, '03 SETUP');
s.addImage({ path: 'rig_view.jpg', x: 0.5, y: 1.1, w: 5.0, h: 3.75, altText: 'Side view of the rig: radiators at left, foil-wrapped heater block on the waterbath at right, push-fit plumbing on the top deck', objectName: 'rig side view' });
const mech = [
  ['BLOCK', 'Al 40 × 40 × 140 mm, 4 × Ø6 × 20 mm heaters from the top, 25 mm ceramic wool'],
  ['WB', 'Waterbath 40 × 40 mm Al serpentine, held under the block by its weight'],
  ['RAD', '2 × Al 120 mm radiators in parallel, each with an ARCTIC P12 Pro fan'],
  ['TANK', 'Acrylic 150 mm cube, 5 mm sheet, finger-jointed and solvent-welded'],
  ['LOOP', '1/4" PU tube, push-fits, hose barbs with clamps, ~0.5 m total'],
  ['FRAME', 'Laser-cut MDF, two decks: water on top, electronics below'],
];
mech.forEach(([t, d], i) => {
  const y = 1.12 + i * 0.62;
  tag(s, 5.8, y + 0.03, t, t === 'BLOCK' ? C.accent1 : t === 'WB' || t === 'RAD' || t === 'LOOP' ? C.accent2 : C.text1, 0.78, 0.28, 10);
  T(s, d, { x: 6.7, y, w: 2.85, h: 0.58, fontSize: 12 });
});
s.addNotes('Point at the photo. The foil-wrapped column is the aluminium block with the heaters in its top; it sits on the waterbath, so gravity holds the paste joint. Radiators on the left with fans underneath. Every part on the rig carries a printed tag that matches the piping diagram on the next slide.');

// ======================= 6. PIPING =======================
s = pres.addSlide({ masterName: 'G1_CONTENT', sectionTitle: sections[2] });
s.addText('Water loop: piping diagram', { placeholder: 'title' }); sec(s, '03 SETUP');
s.addImage({ path: 'piping_diagram.png', x: 0.4, y: 1.05, w: 6.25, h: 3.87, altText: 'Piping diagram: tank and pump, tee T1, U-tube, waterbath, tee T2, flow meter, Y split to radiators A and B, Y merge, tee T3, back to tank', objectName: 'piping diagram' });
const pip = [['3', 'tees, each with a probe (T1, T2, T3)'], ['2', 'Y-fittings put the radiators in parallel'], ['3', 'elbows, 2 barbs, 3 adapters'], ['0.5 m', 'of 1/4" PU tube in total']];
pip.forEach(([v, l], i) => {
  const y = 1.2 + i * 0.9;
  T(s, v, { x: 6.95, y, w: 2.6, h: 0.42, fontSize: 24, bold: true, color: i === 1 ? C.accent2 : C.text1 });
  T(s, l, { x: 6.95, y: y + 0.42, w: 2.6, h: 0.4, fontSize: 12, color: C.text2 });
});
s.addNotes('Flow order: tank and pump, T1, U-tube, waterbath, T2, flow meter, split, radiators A and B side by side, merge, T3, back to the tank. Probes go into the side branch of each tee from below the deck.');

// ======================= 7. HYDRAULICS =======================
s = pres.addSlide({ masterName: 'G1_CONTENT', sectionTitle: sections[2] });
s.addText("Where the pump's pressure goes", { placeholder: 'title' }); sec(s, '03 SETUP');
const lossLab = ['Adapters', 'Tank exit', 'Y-fittings', 'Tube friction', 'Radiator ports', 'Barbs', 'Tees', 'Elbows', 'Waterbath', 'Flow meter'];
const lossVal = [0.21, 0.23, 0.39, 0.42, 0.46, 0.91, 0.97, 1.04, 1.24, 13.87];
s.addChart(pres.charts.BAR, [{ name: 'Pressure loss (kPa)', labels: lossLab, values: lossVal }], {
  x: 0.4, y: 1.05, w: 5.9, h: 3.85, barDir: 'bar', chartColors: [HEX.accent2], showValue: true, dataLabelPosition: 'outEnd', dataLabelFormatCode: '0.0',
  dataLabelColor: HEX.dk1, dataLabelFontSize: 10, dataLabelFontFace: '+mn-lt', showLegend: false, showTitle: true, title: 'Pressure loss at 1.3 L/min (kPa)', titleFontSize: 12, titleColor: HEX.dk1, titleFontFace: '+mn-lt',
  catAxisLabelColor: HEX.dk1, catAxisLabelFontSize: 10, catAxisLabelFontFace: '+mn-lt', valAxisLabelColor: HEX.dk2, valAxisLabelFontSize: 9, valAxisLabelFontFace: '+mn-lt',
  valGridLine: { color: HEX.accent6, size: 0.5 }, catGridLine: { style: 'none' }, valAxisMaxVal: 16, barGapWidthPct: 45, objectName: 'loss chart',
});
[['≈1.3 L/min', 'predicted flow (range 1.0–1.65)', C.accent2], ['70 %', 'of the pump head is lost in the flow meter', C.accent1], ['3 %', 'flow change from 0.25 m to 2 m of tube', C.text1]].forEach(([v, l, col], i) => {
  const y = 1.2 + i * 1.22;
  T(s, v, { x: 6.65, y, w: 2.9, h: 0.55, fontSize: 28, bold: true, color: col });
  T(s, l, { x: 6.65, y: y + 0.55, w: 2.9, h: 0.5, fontSize: 12, color: C.text2 });
});
s.addNotes('Calculated, not measured: dP = f(L/D)·ρv²/2 + ΣK·ρv²/2 for every tagged fitting, radiator branches at half flow each, crossed with a straight-line pump curve (3 m, 4 L/min). The flow meter dominates because its internal bore is small (we assumed 3 mm). Quick check: time a jug fill with and without the meter.');

// ======================= 8. ELECTRICAL =======================
s = pres.addSlide({ masterName: 'G1_CONTENT', sectionTitle: sections[2] });
s.addText('Electrical setup', { placeholder: 'title' }); sec(s, '03 SETUP');
T(s, 'SENSORS', { x: 0.5, y: 1.05, w: 2.6, h: 0.25, fontFace: MONO, fontSize: 10, bold: true, color: C.text2 });
const sens = [['T1, T2', 'T-type + ISM-12 amp'], ['T3', 'T-type + amplifier'], ['Ta, Tb, Tamb', 'K-type, CT1780 (1-Wire)'], ['Flow meter', 'Hall pulses per litre']];
sens.forEach(([h, d], i) => {
  const y = 1.35 + i * 0.72;
  box(s, 0.5, y, 2.6, 0.6, { line: HEX.accent3, lw: 1.25 });
  T(s, h, { x: 0.62, y: y + 0.06, w: 2.4, h: 0.26, fontSize: 13, bold: true });
  T(s, d, { x: 0.62, y: y + 0.32, w: 2.4, h: 0.24, fontSize: 11, color: C.text2 });
  arrow(s, 3.1, y + 0.3, 0.55, 0, C.text1, 1.25);
});
box(s, 3.7, 1.35, 2.1, 2.76, { fill: C.text1, line: C.text1 });
T(s, 'Arduino Uno', { x: 3.8, y: 2.25, w: 1.9, h: 0.35, fontSize: 16, bold: true, color: C.background1, align: 'center' });
T(s, '+ ADS1115 ADC\n1 s control loop\nUSB log to laptop', { x: 3.8, y: 2.65, w: 1.9, h: 0.75, fontSize: 11, color: C.background1, align: 'center' });
T(s, 'OUTPUTS', { x: 6.4, y: 1.05, w: 3.1, h: 0.25, fontFace: MONO, fontSize: 10, bold: true, color: C.text2 });
const outs = [['Heater MOSFET', '4 × 40 W in parallel, 13.3 A', HEX.accent1], ['Fan PWM', '2 × ARCTIC P12 Pro, one signal', HEX.accent2], ['Pump', '12 V submersible, always on', HEX.dk2]];
outs.forEach(([h, d, col], i) => {
  const y = 1.35 + i * 0.95;
  arrow(s, 5.8, y + 0.32, 0.55, 0, C.text1, 1.25);
  box(s, 6.4, y, 3.1, 0.66, { line: col, lw: 1.25 });
  T(s, h, { x: 6.52, y: y + 0.07, w: 2.9, h: 0.27, fontSize: 13, bold: true });
  T(s, d, { x: 6.52, y: y + 0.35, w: 2.9, h: 0.25, fontSize: 11, color: C.text2 });
});
box(s, 0.5, 4.32, 9.0, 0.55, { fill: C.background2, line: C.background2 });
T(s, [{ text: 'POWER  ', options: { fontFace: MONO, bold: true } }, { text: 'Mains → RCCB + MCB → 12 V supply rated ≥ 15 A → heaters, pump and fans. The 12 V 2 A adapters in the first BOM could not run the heaters.' }],
  { x: 0.7, y: 4.4, w: 8.7, h: 0.42, fontSize: 12, valign: 'middle' });
s.addNotes('Check before presenting: confirm the heater driver part, whether the ADS1115 is fitted, and whether the fans are driven on their PWM wire or by switching the 12 V line. Four 40 W heaters at 12 V draw 13.3 A, so wiring and the supply are sized for 15 A or more.');

// ======================= 9. DAQ =======================
pres.addSection({ title: sections[3] });
s = pres.addSlide({ masterName: 'G1_CONTENT', sectionTitle: sections[3] });
s.addText('Data acquisition: what each probe tells us', { placeholder: 'title' }); sec(s, '04 DAQ + CONTROL');
const hdr = (t) => ({ text: t, options: { bold: true, color: HEX.lt1, fill: { color: HEX.dk1 }, fontSize: 12 } });
const rows = [
  [hdr('Probe'), hdr('Where'), hdr('Used for')],
  ['T1', 'Water into the waterbath', 'Heat picked up by the water'],
  ['T2', 'Water out of the waterbath', 'Q = ṁ·cp·(T2 − T1)'],
  ['T3', 'After the two radiators', 'Heat shed by the radiators'],
  ['Ta, Tb', 'Block, 80 and 100 mm above the face', 'Heat flux and chip-face estimate'],
  ['Tamb', 'Room air, away from the fans', 'Reference for every ΔT'],
  ['FM', 'After the waterbath', 'Mass flow ṁ'],
];
s.addTable(rows.map((r, i) => i === 0 ? r : r.map((c, j) => ({ text: c, options: { fontSize: 12, bold: j === 0, fontFace: j === 0 ? MONO : undefined, fill: { color: i % 2 ? HEX.lt1 : HEX.lt2 } } }))),
  { x: 0.5, y: 1.1, w: 5.8, colW: [0.9, 2.5, 2.4], rowH: 0.42, border: { type: 'solid', pt: 0.5, color: HEX.accent6 }, color: HEX.dk1, valign: 'middle', margin: [0.04, 0.08, 0.04, 0.08] });
box(s, 6.6, 1.1, 2.9, 3.75, { fill: C.background2, line: C.background2 });
T(s, 'SIGNAL CHAIN', { x: 6.8, y: 1.25, w: 2.6, h: 0.25, fontFace: MONO, fontSize: 10, bold: true, color: C.text2 });
T(s, 'Sample every 1 s → median of 5 → smooth (8 s)', { x: 6.8, y: 1.52, w: 2.55, h: 0.6, fontSize: 13 });
T(s, 'KEY FORMULAS', { x: 6.8, y: 2.3, w: 2.6, h: 0.25, fontFace: MONO, fontSize: 10, bold: true, color: C.text2 });
T(s, [{ text: 'Q_water = ṁ·cp·(T2 − T1)', options: { breakLine: true } }, { text: 'Q_block = k·A·(Tb − Ta)/Δz', options: { breakLine: true } }, { text: 'T_chip = Ta + 4·(Ta − Tb)' }],
  { x: 6.8, y: 2.6, w: 2.6, h: 1.0, fontFace: MONO, fontSize: 11, paraSpaceAfter: 6 });
T(s, 'The gradient term is smoothed over 300 s: extrapolating 80 mm multiplies probe noise about 6×.', { x: 6.8, y: 3.75, w: 2.55, h: 0.95, fontSize: 11, color: C.text2 });
s.addNotes('Two independent ways to get the heat flow: from the water (T2 − T1 with the flow meter) and from the block (Ta − Tb gradient). Comparing them tells us the losses. The chip-face temperature is extrapolated from Ta and Tb because there is no probe at the face.');

// ======================= 10. CONTROL =======================
s = pres.addSlide({ masterName: 'G1_CONTENT', sectionTitle: sections[3] });
s.addText('Fan control: feedforward plus PI', { placeholder: 'title' }); sec(s, '04 DAQ + CONTROL');
const yL = 1.55;
const blk = (x, w, h1, h2, col, fill) => { box(s, x, yL, w, 0.85, { line: col || HEX.dk1, lw: 1.25, fill: fill || HEX.lt1 }); T(s, h1, { x: x + 0.05, y: yL + 0.1, w: w - 0.1, h: 0.3, fontSize: 13, bold: true, align: 'center', color: fill === HEX.dk1 ? C.background1 : C.text1 }); T(s, h2, { x: x + 0.05, y: yL + 0.45, w: w - 0.1, h: 0.3, fontFace: MONO, fontSize: 10.5, align: 'center', color: fill === HEX.dk1 ? C.background1 : C.text2 }); };
blk(0.5, 1.25, 'Set point', '62 °C');
s.addShape(pres.shapes.OVAL, { x: 2.05, y: yL + 0.25, w: 0.35, h: 0.35, fill: { color: C.background1 }, line: { color: C.text1, width: 1.25 } });
T(s, '−', { x: 2.05, y: yL + 0.25, w: 0.35, h: 0.33, fontSize: 14, bold: true, align: 'center', valign: 'middle' });
blk(2.75, 1.45, 'PI', 'Kp 19, Ki 0.04');
s.addShape(pres.shapes.OVAL, { x: 4.55, y: yL + 0.25, w: 0.35, h: 0.35, fill: { color: C.background1 }, line: { color: C.text1, width: 1.25 } });
T(s, '+', { x: 4.55, y: yL + 0.25, w: 0.35, h: 0.33, fontSize: 14, bold: true, align: 'center', valign: 'middle' });
blk(5.25, 1.5, 'Fan duty', '10–100 %', HEX.accent2);
blk(7.15, 2.35, 'Rig', '→ T_chip estimate', HEX.dk1, HEX.dk1);
[[1.75, 0.3], [2.4, 0.35], [4.2, 0.35], [4.9, 0.35], [6.75, 0.4]].forEach(([x, w]) => arrow(s, x, yL + 0.425, w, 0));
// feedback line
s.addShape(pres.shapes.LINE, { x: 8.32, y: yL + 0.85, w: 0, h: 0.45, line: { color: HEX.dk1, width: 1.25 } });
s.addShape(pres.shapes.LINE, { x: 2.225, y: yL + 1.3, w: 6.095, h: 0, line: { color: HEX.dk1, width: 1.25 } });
s.addShape(pres.shapes.LINE, { x: 2.225, y: yL + 0.6, w: 0, h: 0.7, line: { color: HEX.dk1, width: 1.25, beginArrowType: 'triangle' } });
T(s, 'measured feedback', { x: 4.3, y: yL + 1.33, w: 2.0, h: 0.25, fontSize: 10, color: C.text2, align: 'center' });
// feedforward from above
box(s, 3.65, 1.05, 2.15, 0.35, { line: HEX.accent3, lw: 1 });
T(s, 'Feedforward from G(U)', { x: 3.65, y: 1.05, w: 2.15, h: 0.35, fontSize: 11, bold: true, align: 'center', valign: 'middle' });
s.addShape(pres.shapes.LINE, { x: 4.725, y: 1.4, w: 0, h: 0.4, line: { color: HEX.dk1, width: 1.25, endArrowType: 'triangle' } });
const cons = [['R_th', '0.112 K/W'], ['G(U)', '9.2 / 12.1 / 15.7 / 18.4 / 20.6 W/K at 10 / 25 / 50 / 75 / 100 %'], ['Plant', 'time constant 531 s, dead time 38 s'], ['Limits', 'min duty 10 %, deadband 2 %; trip at water 60 °C, chip 80 °C, Ta 125 °C, Tb 135 °C']];
cons.forEach(([k, v], i) => {
  const y = 3.35 + i * 0.37;
  T(s, k, { x: 0.5, y, w: 1.0, h: 0.32, fontFace: MONO, fontSize: 11, bold: true });
  T(s, v, { x: 1.5, y, w: 8.0, h: 0.32, fontSize: 12 });
});
s.addNotes('Feedforward does most of the work: from the heater power and room temperature it works out the radiator conductance needed and looks up the fan duty in the G(U) table. PI trims what the table gets wrong. Gains come from a simulated step test and SIMC tuning, checked in closed-loop simulation (within 0.3 °C for a 3 °C room change). Minimum duty is 10 % because the P12 Pro stops below 5 % and, with both fans off, the water passes the pump limit. All values are model-based starting points to re-tune on the rig.');

// ======================= 11. PREDICTED TEMPERATURES =======================
pres.addSection({ title: sections[4] });
s = pres.addSlide({ masterName: 'G1_CONTENT', sectionTitle: sections[4] });
s.addText('Predicted temperatures at 160 W', { placeholder: 'title' }); sec(s, '05 OBSERVATIONS');
const pts = ['Room', 'T1', 'T2', 'T3', 'Chip', 'Ta', 'Tb', 'Heater'];
const pv = [31.0, 42.8, 44.6, 42.8, 62.5, 106.0, 117.0, 133.5];
s.addChart(pres.charts.BAR, [{ name: 'Predicted (°C)', labels: pts, values: pv }], {
  x: 0.4, y: 1.05, w: 5.4, h: 3.85, barDir: 'col', chartColors: [HEX.accent1], showValue: true, dataLabelPosition: 'outEnd', dataLabelFormatCode: '0',
  dataLabelColor: HEX.dk1, dataLabelFontSize: 10, dataLabelFontFace: '+mn-lt', showLegend: false, showTitle: true, title: 'Model, fans ~23 %, room 31 °C (°C)', titleFontSize: 12, titleColor: HEX.dk1, titleFontFace: '+mn-lt',
  catAxisLabelColor: HEX.dk1, catAxisLabelFontSize: 10, catAxisLabelFontFace: '+mn-lt', valAxisLabelColor: HEX.dk2, valAxisLabelFontSize: 9, valAxisLabelFontFace: '+mn-lt',
  valGridLine: { color: HEX.accent6, size: 0.5 }, catGridLine: { style: 'none' }, valAxisMaxVal: 150, valAxisMinVal: 0, barGapWidthPct: 40, objectName: 'temperature chart',
});
const mrows = [[hdr('Point'), hdr('Predicted'), hdr('Measured')], ['T1 water in', '42.8 °C', ''], ['T2 water out', '44.6 °C', ''], ['Chip face', '62.5 °C', ''], ['Ta / Tb', '106 / 117 °C', ''], ['Flow', '1.25 L/min', '']];
s.addTable(mrows.map((r, i) => i === 0 ? r : r.map((c) => ({ text: c, options: { fontSize: 12, fill: { color: i % 2 ? HEX.lt1 : HEX.lt2 } } }))),
  { x: 6.05, y: 1.15, w: 3.45, colW: [1.35, 1.1, 1.0], rowH: 0.42, border: { type: 'solid', pt: 0.5, color: HEX.accent6 }, color: HEX.dk1, valign: 'middle', margin: [0.04, 0.06, 0.04, 0.06] });
T(s, 'Measured column: fill in from today\'s run before presenting.', { x: 6.05, y: 3.85, w: 3.45, h: 0.5, fontSize: 11, italic: true, color: C.text2 });
s.addNotes('These are model predictions, not measurements. Fill the Measured column from the run before the presentation. If the measured chip temperature is higher than predicted, the usual suspects are a thick paste joint (gravity clamp) or lower flow than modelled.');

// ======================= 12. OBSERVATIONS =======================
s = pres.addSlide({ masterName: 'G1_CONTENT', sectionTitle: sections[4] });
s.addText('What we learned building it', { placeholder: 'title' }); sec(s, '05 OBSERVATIONS');
const obs = [
  ['OBS-1', 'The flow meter is the bottleneck', 'About 70 % of the pump head is lost in its small bore.'],
  ['OBS-2', 'The water barely warms', 'Only ~1.8 °C across the waterbath, so probes must be calibrated together.'],
  ['OBS-3', 'Fans must never stop', 'P12 Pro stops below 5 % duty; with both fans off the water passes the pump limit.'],
  ['OBS-4', 'Long extrapolation is noisy', 'Ta sits 80 mm from the chip face: probe noise is amplified about 6×.'],
  ['OBS-5', 'Gravity is a weak clamp', 'Paste thickness of 50–150 µm moves the chip temperature by a few °C.'],
  ['OBS-6', 'Heaters need real current', '160 W at 12 V is 13.3 A: wiring and supply sized for 15 A or more.'],
];
obs.forEach(([t, h, d], i) => {
  const c = i % 3, r = Math.floor(i / 3), x = 0.5 + c * 3.05, y = 1.15 + r * 1.85;
  box(s, x, y, 2.85, 1.65, { fill: C.background2, line: C.background2 });
  tag(s, x + 0.15, y + 0.15, t, C.text1, 0.85, 0.28, 10);
  T(s, h, { x: x + 0.15, y: y + 0.52, w: 2.55, h: 0.35, fontSize: 14, bold: true });
  T(s, d, { x: x + 0.15, y: y + 0.88, w: 2.55, h: 0.7, fontSize: 12, color: C.text2 });
});
s.addNotes('Six things the rig taught us. OBS-1 and OBS-2 come from the pressure-loss and energy calculations; OBS-3 to OBS-6 shaped the controller and the hardware. Add anything new you see during today\'s run.');

// ======================= 13. IMPROVEMENTS =======================
pres.addSection({ title: sections[5] });
s = pres.addSlide({ masterName: 'G1_CONTENT', sectionTitle: sections[5] });
s.addText('If we did it again', { placeholder: 'title' }); sec(s, '06 IMPROVEMENTS');
const imp = [
  ['Probes next to the chip face', '10 mm away, not 80 mm, so no long extrapolation'],
  ['A low-restriction flow meter', 'or measure flow by weighing; it ate 70 % of the head'],
  ['Spring clamp with known force', 'repeatable paste thickness instead of gravity'],
  ['Bigger copper cold plate', 'the waterbath interface is the largest drop after the block'],
  ['One probe type, one calibration', 'all probes calibrated together in a stirred bath'],
  ['Model first, buy second', 'we redesigned three times on paper, not on the bench'],
  ['Size power and wiring early', '13.3 A heaters need the right supply from day one'],
  ['Live digital twin', 'model plus Kalman filter for a virtual chip sensor and fault alarms'],
];
imp.forEach(([h, d], i) => {
  const c = i % 2, r = Math.floor(i / 2), x = 0.5 + c * 4.6, y = 1.1 + r * 0.95;
  T(s, String(i + 1).padStart(2, '0'), { x, y, w: 0.6, h: 0.5, fontFace: MONO, fontSize: 22, bold: true, color: C.accent1 });
  T(s, h, { x: x + 0.65, y: y + 0.02, w: 3.75, h: 0.3, fontSize: 15, bold: true });
  T(s, d, { x: x + 0.65, y: y + 0.36, w: 3.75, h: 0.45, fontSize: 12, color: C.text2 });
});
s.addNotes('The first four are hardware fixes that come straight from the observations. Five to seven are process lessons. Eight is the next step: running the model live alongside the rig.');

// ======================= 14. DEMO + QUESTIONS =======================
pres.addSection({ title: sections[6] });
s = pres.addSlide({ masterName: 'G1_CONTENT', sectionTitle: sections[6] });
s.addText('Demo and questions', { placeholder: 'title' }); sec(s, 'DEMO');
const demo = [['1', 'Pump on', 'check the flow reading and bleed air from the radiators'], ['2', 'Heaters on, 160 W', 'watch T1, T2 and the block heat up; about 30 min to settle'], ['3', 'Controller on', 'fans hold the chip face at 62 °C; step the set point and watch the duty respond']];
demo.forEach(([n, h, d], i) => {
  const y = 1.2 + i * 1.15;
  s.addShape(pres.shapes.OVAL, { x: 0.5, y, w: 0.5, h: 0.5, fill: { color: i === 1 ? C.accent1 : i === 0 ? C.accent2 : C.text1 }, line: { color: C.background1, width: 0 } });
  T(s, n, { x: 0.5, y, w: 0.5, h: 0.5, fontSize: 16, bold: true, color: C.background1, align: 'center', valign: 'middle' });
  T(s, h, { x: 1.2, y: y - 0.02, w: 4.2, h: 0.35, fontSize: 17, bold: true });
  T(s, d, { x: 1.2, y: y + 0.36, w: 4.2, h: 0.6, fontSize: 13, color: C.text2 });
});
s.addImage({ path: 'rig_top.jpg', x: 5.8, y: 1.1, w: 3.7, h: 2.78, altText: 'Top view of the two radiators and the parallel plumbing', objectName: 'radiators photo' });
T(s, 'Fig. 2  Radiators A and B in parallel', { x: 5.8, y: 3.93, w: 3.7, h: 0.25, fontFace: MONO, fontSize: 9, color: C.text2 });
T(s, 'Thank you. Questions?', { x: 5.8, y: 4.3, w: 3.7, h: 0.45, fontSize: 20, bold: true });
s.addNotes('Hand over to the demo. If time is short, start the heaters at the beginning of the slot so the rig is warm by the time you reach this slide.');

(async () => {
  await pres.writeFile({ fileName: 'Group1_HMT_Liquid_Cooling.pptx' });
  await applyTheme('Group1_HMT_Liquid_Cooling.pptx', THEME);
  console.log('written');
})();
