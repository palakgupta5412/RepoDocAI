// Builds RepoDocAI_Presentation.pptx (structured deck: theme + layouts + native charts + speaker notes).
// Run with the pptxgenjs/react-icons/sharp packages on NODE_PATH:  node research/presentation/build_deck.js
const fs = require('fs');
const path = require('path');
const pptxgen = require('pptxgenjs');
const React = require('react');
const ReactDOMServer = require('react-dom/server');
const sharp = require('sharp');
const fa = require('react-icons/fa');
const { applyTheme } = require(process.env.APPLY_THEME || 'apply_theme.js');

const BG = path.join(__dirname, 'bg');
const DATA = JSON.parse(fs.readFileSync(path.join(__dirname, 'deck_data.json'), 'utf8'));
const OUT = path.join(__dirname, 'RepoDocAI_Presentation.pptx');

// ---------- theme ----------
const THEME = {
  name: 'RepoDocAI', headFontFace: 'Calibri', bodyFontFace: 'Calibri',
  colors: { dk1: '111827', lt1: 'FFFFFF', dk2: '0F1B2D', lt2: 'F1F3F5', accent1: 'E4572E', accent2: '2F6690', accent3: '8D949B',
    accent4: '2E9E6B', accent5: 'F2B134', accent6: '6C5B7B', hlink: '2F6690', folHlink: '6C5B7B' },
};
const HEX = { ink: '111827', navy: '0F1B2D', orange: 'E4572E', blue: '2F6690', gray: '8D949B', green: '2E9E6B', amber: 'F2B134', light: 'F1F3F5', white: 'FFFFFF', mid: '5B6470' };

const pres = new pptxgen();
pres.layout = 'LAYOUT_16x9'; // 10 x 5.625 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = 'RepoDoc AI - Repository Intelligence';
pres.author = 'Palak Gupta';
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: 'COVER', background: { path: path.join(BG, 'cover_bg.png') }, objects: [],
});
pres.defineSlideMaster({
  title: 'CLOSING', background: { path: path.join(BG, 'closing_bg.png') }, objects: [],
});
pres.defineSlideMaster({
  title: 'CONTENT', background: { color: HEX.white },
  objects: [
    { text: { text: 'RepoDoc AI  |  Minor Project  |  MSIT', options: { x: 0.5, y: 5.2, w: 6, h: 0.3, fontSize: 10, color: C.accent3, margin: 0 } } },
  ],
  slideNumber: { x: 9.0, y: 5.2, w: 0.5, h: 0.3, fontSize: 10, color: C.accent3, align: 'right' },
  margin: [0.3, 0.5, 0.5, 0.5],
});
pres.defineSlideMaster({
  title: 'CONTENT_TITLE', background: { path: path.join(BG, 'content_bg.png') },
  objects: [
    { text: { text: 'repodoc-ai :: minor_project :: msit', options: { x: 0.5, y: 5.2, w: 6, h: 0.3, fontSize: 9, fontFace: 'Consolas', color: C.accent3, margin: 0 } } },
    { placeholder: { options: { name: 'title', type: 'title', x: 0.5, y: 0.45, w: 8.0, h: 0.7, fontSize: 32, bold: true, color: C.text2, margin: 0, valign: 'middle', align: 'left' }, text: '' } },
  ],
  slideNumber: { x: 9.0, y: 5.2, w: 0.5, h: 0.3, fontSize: 9, fontFace: 'Consolas', color: C.accent3, align: 'right' },
});

// ---------- helpers ----------
const shadow = () => ({ type: 'outer', color: '000000', blur: 6, offset: 1.5, angle: 90, opacity: 0.12 });
async function icon(name, color = '#FFFFFF') {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(fa[name], { color, size: 256 }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return 'image/png;base64,' + buf.toString('base64');
}
async function iconCircle(slide, name, x, y, d, fill, objectName) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill }, objectName: objectName + ' circle' });
  const s = d * 0.5;
  slide.addImage({ data: await icon(name), x: x + (d - s) / 2, y: y + (d - s) / 2, w: s, h: s, altText: name, objectName: objectName + ' icon' });
}
const T = (slide, text, o) => slide.addText(text, { isTextBox: true, margin: 0, fontFace: 'Calibri', color: HEX.ink, ...o });
let slideCounter = 1;
function titleSlide(title, section, notes) {
  const s = pres.addSlide({ masterName: 'CONTENT_TITLE', sectionTitle: section });
  slideCounter += 1;
  s.addText(String(slideCounter).padStart(2, '0') + ' // ' + section.toUpperCase(), { isTextBox: true, x: 0.5, y: 0.2, w: 6, h: 0.25, margin: 0, fontSize: 11, bold: true, fontFace: 'Consolas', color: HEX.orange, objectName: 'Section tag' });
  s.addText(title, { placeholder: 'title' });
  if (notes) s.addNotes(notes);
  return s;
}
const hdrCell = (t) => ({ text: t, options: { bold: true, color: HEX.white, fill: { color: HEX.navy }, fontSize: 13, valign: 'middle' } });
const cell = (t, o = {}) => ({ text: t, options: { fontSize: 12, color: HEX.ink, valign: 'middle', ...o } });
const tableBase = { fontFace: 'Calibri', border: { type: 'solid', pt: 0.5, color: 'D5D9DE' }, margin: [0.04, 0.08, 0.04, 0.08] };

(async () => {
  // ================= 1. COVER =================
  pres.addSection({ title: 'Introduction' });
  let s = pres.addSlide({ masterName: 'COVER', sectionTitle: 'Introduction' });
  T(s, 'MINOR PROJECT  |  7TH SEMESTER  |  B.TECH INFORMATION TECHNOLOGY', { x: 0.6, y: 0.5, w: 8.8, h: 0.3, fontSize: 12, bold: true, color: 'F2B134', charSpacing: 2, objectName: 'Cover label' });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 0.98, w: 5.3, h: 0.38, rectRadius: 0.06, fill: { color: '0A1424', transparency: 10 }, line: { color: '1F5F8B', width: 1 }, objectName: 'Terminal chip' });
  [['FF5F56', 0.74], ['FFBD2E', 0.87], ['27C93F', 1.0]].forEach(([col, dx], k) => s.addShape(pres.shapes.OVAL, { x: dx, y: 1.12, w: 0.1, h: 0.1, fill: { color: col }, line: { color: col }, objectName: 'Terminal dot ' + (k + 1) }));
  T(s, '$ repodoc analyze github.com/<owner>/<repo>', { x: 1.2, y: 0.98, w: 4.6, h: 0.38, fontSize: 12, fontFace: 'Consolas', color: '38BDF8', valign: 'middle', objectName: 'Terminal command' });
  T(s, 'RepoDoc AI', { x: 0.6, y: 1.5, w: 5.4, h: 1.0, fontSize: 54, bold: true, color: HEX.white, objectName: 'Cover title' });
  T(s, 'Repository intelligence: grounded README, user-manual and maintenance-audit generation from any public GitHub repository', { x: 0.6, y: 2.55, w: 5.2, h: 1.05, fontSize: 18, color: 'CBD5E1', valign: 'top', objectName: 'Cover subtitle' });
  T(s, 'Palak Gupta', { x: 0.6, y: 3.72, w: 5.4, h: 0.4, fontSize: 22, bold: true, color: HEX.white, objectName: 'Author name' });
  T(s, 'Enrollment No.: [enter enrollment number]', { x: 0.6, y: 4.12, w: 5.4, h: 0.3, fontSize: 15, color: 'F2B134', objectName: 'Enrollment number' });
  T(s, 'Maharaja Surajmal Institute of Technology, New Delhi', { x: 0.6, y: 4.47, w: 5.6, h: 0.28, fontSize: 13, color: 'CBD5E1', objectName: 'Institute' });
  T(s, 'Project guide: [guide name]', { x: 0.6, y: 4.77, w: 5.4, h: 0.28, fontSize: 13, color: 'CBD5E1', objectName: 'Guide' });
  const outs = [['FaFileAlt', 'README', 'what it is, how it is built'], ['FaTools', 'User manual', 'setup and run, step by step'], ['FaClipboardCheck', 'Maintenance audit', 'what the repo is missing']];
  for (let i = 0; i < 3; i++) {
    const y = 1.0 + i * 1.3;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.45, y, w: 3.0, h: 1.1, rectRadius: 0.1, fill: { color: '0F2036', transparency: 12 }, line: { color: '1F5F8B', width: 1 }, objectName: `Output card ${i + 1}` });
    await iconCircle(s, outs[i][0], 6.62, y + 0.27, 0.56, HEX.orange, `Output ${i + 1}`);
    T(s, outs[i][1], { x: 7.32, y: y + 0.22, w: 2.0, h: 0.35, fontSize: 16, bold: true, color: HEX.white });
    T(s, outs[i][2], { x: 7.32, y: y + 0.58, w: 2.05, h: 0.4, fontSize: 12, color: 'CBD5E1', valign: 'top' });
  }
  s.addNotes('Introduce yourself and the project. RepoDoc AI takes a public GitHub link and produces three documents: a README, a user manual and a maintenance audit. This is my 7th-semester minor project.');

  // ================= 2. PROBLEM & IDEA =================
  s = titleSlide('The problem and our idea', 'Introduction', 'Keep this brief (about 1 minute). The point: READMEs are often missing or stale, a README alone does not onboard a collaborator, and asking a chat assistant needs you to explain the project first and still misses endpoints and environment variables. RepoDoc AI reads the repository itself.');
  T(s, 'The problem', { x: 0.5, y: 1.25, w: 4.2, h: 0.35, fontSize: 20, bold: true, color: HEX.navy });
  s.addText([
    { text: 'Many repositories have a missing or stale README', options: { bullet: true, breakLine: true } },
    { text: 'A README alone cannot onboard a collaborator: setup, environment and structure need a manual', options: { bullet: true, breakLine: true } },
    { text: 'Prompting a chat assistant means explaining the project first, and it still misses APIs and env variables', options: { bullet: true } },
  ], { isTextBox: true, x: 0.5, y: 1.7, w: 4.2, h: 3.2, fontSize: 15, color: HEX.ink, fontFace: 'Calibri', valign: 'top', margin: 0, paraSpaceAfter: 10, objectName: 'Problem list' });
  T(s, 'Our idea: paste a link, pick a mode', { x: 5.1, y: 1.25, w: 4.4, h: 0.35, fontSize: 20, bold: true, color: HEX.navy });
  const modes = [['FaFileAlt', 'README', 'Overview, features, stack, install, key APIs'], ['FaTools', 'User manual', 'Prerequisites, env vars, install, run, troubleshooting'], ['FaClipboardCheck', 'Maintenance audit', 'Evidence-backed gaps and a prioritized roadmap']];
  for (let i = 0; i < 3; i++) {
    const y = 1.75 + i * 1.12;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 5.1, y, w: 4.4, h: 0.95, rectRadius: 0.08, fill: { color: HEX.light }, line: { color: HEX.light }, shadow: shadow(), objectName: `Mode card ${i + 1}` });
    await iconCircle(s, modes[i][0], 5.25, y + 0.2, 0.55, HEX.orange, `Mode ${i + 1}`);
    T(s, modes[i][1], { x: 5.95, y: y + 0.13, w: 3.4, h: 0.3, fontSize: 16, bold: true, color: HEX.navy });
    T(s, modes[i][2], { x: 5.95, y: y + 0.45, w: 3.45, h: 0.42, fontSize: 12, color: HEX.mid, valign: 'top' });
  }

  // ================= 3. PROGRESS =================
  pres.addSection({ title: 'Progress and features' });
  s = titleSlide('Project progress: all stages complete', 'Progress and features', 'Walk through the six stages left to right, top to bottom. Stage 1 was the original app. Stages 2 and 3 are the core technical improvements. Stage 4 made the app provider-independent after the free Gemini quota ran out. Stage 5 is the measurement. Stage 6 is the paper.');
  const stages = [
    ['1', 'Baseline application', 'React + FastAPI + Gemini with three modes, deployed on Render'],
    ['2', 'Structured evidence', 'Python AST, package scripts, JS exports and routes, env-var names'],
    ['3', 'API inventory + grounding', 'Names-only inventory in the prompt; path and citation validator'],
    ['4', 'Multi-provider LLM layer', 'Gemini or Groq, several keys with automatic fallback and pacing'],
    ['5', 'Benchmark', '8 pinned repositories, 5 objective metrics, order-swapped judge'],
    ['6', 'Research paper', 'IEEE-format paper, 5 figures, 3 tables, 8 verified references'],
  ];
  const cw = 2.833, gx = 0.25;
  for (let i = 0; i < 6; i++) {
    const x = 0.5 + (i % 3) * (cw + gx), y = 1.3 + Math.floor(i / 3) * 1.7;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: cw, h: 1.5, rectRadius: 0.08, fill: { color: HEX.light }, line: { color: HEX.light }, shadow: shadow(), objectName: `Stage card ${i + 1}` });
    s.addShape(pres.shapes.OVAL, { x: x + 0.15, y: y + 0.16, w: 0.4, h: 0.4, fill: { color: HEX.orange }, line: { color: HEX.orange }, objectName: `Stage badge ${i + 1}` });
    T(s, stages[i][0], { x: x + 0.15, y: y + 0.16, w: 0.4, h: 0.4, fontSize: 15, bold: true, color: HEX.white, align: 'center', valign: 'middle' });
    T(s, stages[i][1], { x: x + 0.68, y: y + 0.16, w: cw - 0.8, h: 0.4, fontSize: 15, bold: true, color: HEX.navy, valign: 'middle' });
    T(s, stages[i][2], { x: x + 0.15, y: y + 0.68, w: cw - 0.3, h: 0.75, fontSize: 12, color: HEX.mid, valign: 'top' });
  }
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y: 4.72, w: 9.0, h: 0.38, rectRadius: 0.06, fill: { color: HEX.green }, line: { color: HEX.green }, objectName: 'Status banner' });
  T(s, 'All six stages complete  |  10 backend tests passing  |  frontend lint and production build pass', { x: 0.5, y: 4.72, w: 9.0, h: 0.38, fontSize: 13, bold: true, color: HEX.white, align: 'center', valign: 'middle' });

  // ================= 4. FEATURES =================
  s = titleSlide('Features', 'Progress and features', 'Three user-facing modes plus the engineering features that make the output trustworthy: AST analysis, the API inventory, the grounding report, provider fallback and telemetry.');
  const feats = [
    ['FaFileAlt', 'README mode', 'Overview, features, stack, install and key APIs'],
    ['FaTools', 'User-manual mode', 'Prerequisites, env vars, install, run, troubleshooting'],
    ['FaClipboardCheck', 'Audit mode', 'Evidence-backed repository-health findings'],
    ['FaProjectDiagram', 'AST analysis', 'Python AST, package scripts, JS exports and routes'],
    ['FaListUl', 'API inventory', 'Every public symbol and route, by exact name'],
    ['FaShieldAlt', 'Grounding report', 'Checks cited file paths and line ranges per response'],
    ['FaKey', 'Provider fallback', 'Gemini or Groq; rotates keys when one is rate-limited'],
    ['FaTachometerAlt', 'Cache and telemetry', 'Commit-keyed cache, token and stage timings, MD/PDF export'],
  ];
  const fw = 2.1, fg = 0.2;
  for (let i = 0; i < 8; i++) {
    const x = 0.5 + (i % 4) * (fw + fg), y = 1.3 + Math.floor(i / 4) * 1.95;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: fw, h: 1.75, rectRadius: 0.08, fill: { color: HEX.light }, line: { color: HEX.light }, shadow: shadow(), objectName: `Feature card ${i + 1}` });
    await iconCircle(s, feats[i][0], x + 0.15, y + 0.15, 0.5, i < 3 ? HEX.orange : HEX.blue, `Feature ${i + 1}`);
    T(s, feats[i][1], { x: x + 0.15, y: y + 0.76, w: fw - 0.3, h: 0.3, fontSize: 14, bold: true, color: HEX.navy });
    T(s, feats[i][2], { x: x + 0.15, y: y + 1.08, w: fw - 0.3, h: 0.62, fontSize: 12, color: HEX.mid, valign: 'top' });
  }

  // ================= 5. ARCHITECTURE =================
  s = titleSlide('How it works', 'Progress and features', 'Explain the pipeline in order. Everything before the LLM call is deterministic: the repository is never executed, only read. The inventory and the selection together decide what the model sees. After generation the validator checks the file paths and citations against the repository.');
  const bw = 2.0, bgap = (9 - 4 * bw) / 3;
  const steps = [
    ['GitHub URL + mode', 'README, manual or audit', HEX.light], ['Shallow clone', 'bounded and read-only; code never executed', HEX.light],
    ['Deterministic analysis', 'AST, manifests, routes, env-var names', 'FDE7DF'], ['Inventory + selection', 'all public names, then budgeted evidence', 'FDE7DF'],
    ['Grounded prompt', 'cite [path:lines]; say "not established"', 'DCEAF5'], ['LLM, single call', 'Gemini or Groq with key fallback', 'DCEAF5'],
    ['Document + report', 'path and citation validity, tokens, time', 'DDF1E7'],
  ];
  const pos = [[0, 0], [1, 0], [2, 0], [3, 0], [0, 1], [1, 1], [2, 1]];
  const by = [1.5, 3.25], bh = 1.25;
  steps.forEach((st, i) => {
    const x = 0.5 + pos[i][0] * (bw + bgap), y = by[pos[i][1]];
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: bw, h: bh, rectRadius: 0.08, fill: { color: st[2] }, line: { color: 'C9D0D8', width: 0.75 }, objectName: `Pipeline step ${i + 1}` });
    T(s, String(i + 1).padStart(2, '0'), { x: x + 0.1, y: y + 0.07, w: 0.5, h: 0.2, fontSize: 10, bold: true, fontFace: 'Consolas', color: HEX.orange, objectName: 'Step number ' + (i + 1) });
    T(s, st[0], { x: x + 0.1, y: y + 0.24, w: bw - 0.2, h: 0.35, fontSize: 14, bold: true, color: HEX.navy, align: 'center' });
    T(s, st[1], { x: x + 0.1, y: y + 0.6, w: bw - 0.2, h: 0.6, fontSize: 12, color: HEX.mid, align: 'center', valign: 'top' });
  });
  const arrow = { line: { color: HEX.navy, width: 1.5, endArrowType: 'triangle' } };
  for (let i = 0; i < 3; i++) { const x = 0.5 + (i + 1) * bw + i * bgap; s.addShape(pres.shapes.LINE, { x: x + 0.02, y: by[0] + bh / 2, w: bgap - 0.04, h: 0, ...arrow, objectName: `Arrow ${i + 1}` }); }
  for (let i = 0; i < 2; i++) { const x = 0.5 + (i + 1) * bw + i * bgap; s.addShape(pres.shapes.LINE, { x: x + 0.02, y: by[1] + bh / 2, w: bgap - 0.04, h: 0, ...arrow, objectName: `Arrow row2 ${i + 1}` }); }
  const lx = 0.5 + 3 * (bw + bgap) + bw / 2;
  s.addShape(pres.shapes.LINE, { x: lx, y: by[0] + bh, w: 0, h: 0.38, line: { color: HEX.navy, width: 1.5 }, objectName: 'Elbow down' });
  s.addShape(pres.shapes.LINE, { x: 0.5 + bw / 2, y: by[0] + bh + 0.38, w: lx - (0.5 + bw / 2), h: 0, line: { color: HEX.navy, width: 1.5 }, objectName: 'Elbow across' });
  s.addShape(pres.shapes.LINE, { x: 0.5 + bw / 2, y: by[0] + bh + 0.38, w: 0, h: by[1] - (by[0] + bh + 0.38) - 0.02, ...arrow, objectName: 'Elbow arrow' });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5 + 3 * (bw + bgap), y: by[1], w: bw, h: bh, rectRadius: 0.08, fill: { color: HEX.navy }, line: { color: HEX.navy }, objectName: 'Stack card' });
  T(s, 'Stack', { x: 0.5 + 3 * (bw + bgap) + 0.1, y: by[1] + 0.12, w: bw - 0.2, h: 0.3, fontSize: 14, bold: true, color: 'F2B134', align: 'center' });
  T(s, 'React + Vite + Tailwind, FastAPI, GitPython, LangChain', { x: 0.5 + 3 * (bw + bgap) + 0.1, y: by[1] + 0.45, w: bw - 0.2, h: 0.7, fontSize: 12, color: HEX.white, align: 'center', valign: 'top' });

  // ================= 6. IMPROVEMENTS =================
  pres.addSection({ title: 'What we improved' });
  s = titleSlide('What we improved over the original', 'What we improved', 'The original showed the model five short file prefixes and, for manuals and audits, no code at all. The two changes that matter most for the results are the evidence in every mode and the public-API inventory. The grounding validator is what lets the app show the user whether the paths it mentions exist.');
  const rows = [
    ['Evidence shown', '5 file prefixes, 2,000 characters', 'AST and manifest evidence units under a byte budget'],
    ['Manual and audit prompts', 'No source code at all', 'Evidence supplied in every mode'],
    ['Public API visibility', 'None', 'Names-only inventory of every public symbol and route'],
    ['Environment variables', 'Guessed from file names', 'Parsed names from code and env files; values never sent'],
    ['Output checking', 'None', 'Path and citation validator in every response'],
    ['LLM access', 'One Gemini key', 'Gemini or Groq, several keys, automatic fallback'],
    ['Measurement', 'None', 'Stage timings, provider tokens, benchmark harness'],
  ];
  s.addTable([[hdrCell('Aspect'), hdrCell('Original system'), hdrCell('RepoDoc AI v2')],
    ...rows.map((r, i) => [cell(r[0], { bold: true, fill: { color: i % 2 ? HEX.white : HEX.light } }), cell(r[1], { color: HEX.mid, fill: { color: i % 2 ? HEX.white : HEX.light } }), cell(r[2], { fill: { color: i % 2 ? HEX.white : HEX.light } })])],
    { ...tableBase, x: 0.5, y: 1.3, w: 9.0, colW: [2.2, 2.8, 4.0], rowH: 0.46, objectName: 'Improvements table' });

  // ================= 7. EXPERIMENT DESIGN =================
  pres.addSection({ title: 'Results' });
  s = titleSlide('Experiment design', 'Results', 'We pinned eight public repositories, four Python and four JavaScript, before seeing results. For each we generated a README and a manual with the original system and with v2, using the same model. Facts used for scoring are extracted from the full repository by independent code. The judge is a different model family from the generator.');
  const kp = [['8', 'pinned public repositories'], ['2', 'modes: README and manual'], ['2', 'methods: original vs v2']];
  kp.forEach((k, i) => {
    const y = 1.3 + i * 1.18;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y, w: 3.0, h: 1.0, rectRadius: 0.08, fill: { color: HEX.light }, line: { color: HEX.light }, shadow: shadow(), objectName: `Key number ${i + 1}` });
    T(s, k[0], { x: 0.65, y, w: 0.9, h: 1.0, fontSize: 40, bold: true, color: HEX.orange, valign: 'middle' });
    T(s, k[1], { x: 1.55, y, w: 1.85, h: 1.0, fontSize: 14, color: HEX.navy, valign: 'middle' });
  });
  T(s, 'How we measured', { x: 3.9, y: 1.3, w: 5.6, h: 0.35, fontSize: 20, bold: true, color: HEX.navy });
  s.addText([
    { text: 'API coverage: share of public functions and classes the document names', options: { bullet: true, breakLine: true } },
    { text: 'Env-var recall, command validity and path validity checked against the repository', options: { bullet: true, breakLine: true } },
    { text: 'Facts extracted independently from the full repository', options: { bullet: true, breakLine: true } },
    { text: 'Generator gpt-oss-120b; judge Qwen3.8-27B (different family), both orders', options: { bullet: true, breakLine: true } },
    { text: '95% bootstrap confidence intervals over repositories', options: { bullet: true } },
  ], { isTextBox: true, x: 3.9, y: 1.75, w: 5.6, h: 3.2, fontSize: 14, color: HEX.ink, fontFace: 'Calibri', valign: 'top', margin: 0, paraSpaceAfter: 8, objectName: 'Method list' });

  // ================= 8. RESULTS HEADLINE =================
  s = titleSlide('Results: completeness and grounding', 'Results', 'These are the headline numbers. README API coverage went from 19 to 54 percent, better on all eight repositories, with a 95 percent confidence interval of plus 24 to plus 47 points. Manuals now name every environment variable on average. Invented file paths per manual fell from 2.6 to 0.8. Cost per document did not change.');
  const stats = [
    ['19% → 54%', 'README API coverage', '+35.3 pp, 95% CI 23.9 to 47.2, better on 8 of 8 repos'],
    ['16% → 46%', 'Manual API coverage', '+30.1 pp, 95% CI 15.5 to 45.0, better on 7 of 8, 1 tie'],
    ['32% → 100%', 'Manual env-var recall', '+68.1 pp, 95% CI 37.5 to 93.1 (6 repos with env vars)'],
    ['2.6 → 0.8', 'Invented paths per manual', 'fewer invented file paths; interval still touches zero'],
  ];
  const statKeys = ['readme.api_coverage', 'manual.api_coverage', 'manual.env_recall', 'manual.invalid_paths'];
  stats.forEach((k, i) => {
    const x = 0.5 + (i % 2) * 4.6, y = 1.3 + Math.floor(i / 2) * 1.65;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 4.4, h: 1.5, rectRadius: 0.08, fill: { color: HEX.light }, line: { color: HEX.light }, shadow: shadow(), objectName: `Stat card ${i + 1}` });
    T(s, statKeys[i], { x: x + 0.2, y: y + 0.1, w: 3.0, h: 0.2, fontSize: 10, fontFace: 'Consolas', color: HEX.gray, objectName: 'Stat key ' + (i + 1) });
    T(s, k[0], { x: x + 0.2, y: y + 0.28, w: 4.0, h: 0.6, fontSize: 36, bold: true, color: HEX.orange, valign: 'middle' });
    T(s, k[1], { x: x + 0.2, y: y + 0.88, w: 4.0, h: 0.28, fontSize: 15, bold: true, color: HEX.navy });
    T(s, k[2], { x: x + 0.2, y: y + 1.16, w: 4.0, h: 0.3, fontSize: 12, color: HEX.mid, valign: 'top' });
  });
  T(s, 'Cost per document is unchanged at about $0.01: input tokens rise (about 1K to 3.5K) but output tokens, which dominate price, stay the same.', { x: 0.5, y: 4.62, w: 9.0, h: 0.5, fontSize: 13, color: HEX.ink, italic: true, valign: 'middle' });

  // ================= 9. PER-REPO CHART =================
  const chartFont = { catAxisLabelFontFace: 'Calibri', valAxisLabelFontFace: 'Calibri', dataLabelFontFace: 'Calibri', legendFontFace: 'Calibri', titleFontFace: 'Calibri' };
  s = titleSlide('API coverage on every repository', 'Results', 'Each pair of bars is one repository, README mode. The original is in gray and v2 in orange. v2 is higher on all eight. The gain is larger on Python repositories because the Python inventory comes from the AST, while the JavaScript one is regex-based.');
  const ro = DATA.readme.repos;
  s.addChart(pres.charts.BAR, [
    { name: 'Original', labels: ro, values: ro.map((r) => DATA.readme.base[r]) },
    { name: 'RepoDoc AI v2', labels: ro, values: ro.map((r) => DATA.readme.v2[r]) },
  ], { x: 0.5, y: 1.2, w: 9.0, h: 3.35, barDir: 'col', barGrouping: 'clustered', chartColors: [HEX.gray, HEX.orange], barGapWidthPct: 60,
    showLegend: true, legendPos: 'b', legendFontSize: 12, showValue: true, dataLabelPosition: 'outEnd', dataLabelFontSize: 10, dataLabelFormatCode: '0',
    valAxisMaxVal: 110, valAxisMinVal: 0, valAxisLabelFontSize: 11, catAxisLabelFontSize: 11, valAxisLabelColor: HEX.mid, catAxisLabelColor: HEX.ink,
    valGridLine: { color: 'E3E6EA', size: 0.5 }, catGridLine: { style: 'none' }, showValAxisTitle: true, valAxisTitle: 'API coverage (%)', valAxisTitleFontSize: 11, valAxisTitleColor: HEX.mid, ...chartFont, objectName: 'Per-repo coverage chart' });
  T(s, 'v2 wins on 8 of 8 repositories.  Python (4 repos): 23% to 72%.  JavaScript (4 repos): 15% to 37%.', { x: 0.5, y: 4.65, w: 9.0, h: 0.4, fontSize: 14, bold: true, color: HEX.navy, align: 'center' });

  // ================= 10. BUDGET =================
  s = titleSlide('More context is not always better', 'Results', 'We varied the context budget on the same four repositories. Coverage rises steeply up to about 4 kilobytes and then levels off. Even the 2 kilobyte setting, which uses about as many input tokens as the original, roughly doubles its coverage. With four repositories and one run per point the exact shape is uncertain.');
  const sw = DATA.sweep, bk = ['2000', '4000', '8000', '12000'];
  s.addChart(pres.charts.LINE, [
    { name: 'RepoDoc AI v2', labels: ['2 KB', '4 KB', '8 KB', '12 KB'], values: bk.map((b) => Math.round(sw[b].api_coverage * 1000) / 10) },
    { name: 'Original (22.6%)', labels: ['2 KB', '4 KB', '8 KB', '12 KB'], values: [22.6, 22.6, 22.6, 22.6] },
  ], { x: 0.5, y: 1.25, w: 5.6, h: 3.7, chartColors: [HEX.orange, HEX.gray], lineSize: 3, lineDataSymbolSize: 8, showLegend: true, legendPos: 'b', legendFontSize: 12,
    showValue: true, dataLabelPosition: 't', dataLabelFontSize: 11, dataLabelFormatCode: '0.0', valAxisMaxVal: 90, valAxisMinVal: 0, valAxisLabelFontSize: 11, catAxisLabelFontSize: 12,
    valAxisLabelColor: HEX.mid, catAxisLabelColor: HEX.ink, valGridLine: { color: 'E3E6EA', size: 0.5 }, catGridLine: { style: 'none' },
    showValAxisTitle: true, valAxisTitle: 'API coverage (%)', valAxisTitleFontSize: 11, valAxisTitleColor: HEX.mid, showCatAxisTitle: true, catAxisTitle: 'Context budget (bytes of evidence)', catAxisTitleFontSize: 11, catAxisTitleColor: HEX.mid, ...chartFont, objectName: 'Budget sweep chart' });
  const tk = [['Saturates at 4 to 8 KB', 'Beyond that, extra context only adds tokens'], ['2 KB already doubles coverage', '47% vs 23% for the original at similar input size'], ['Input tokens: 0.8K to 3.4K', 'Cost per document stays near $0.01']];
  tk.forEach((t, i) => {
    const y = 1.3 + i * 1.18;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.4, y, w: 3.1, h: 1.02, rectRadius: 0.08, fill: { color: HEX.light }, line: { color: HEX.light }, shadow: shadow(), objectName: `Takeaway ${i + 1}` });
    T(s, t[0], { x: 6.55, y: y + 0.1, w: 2.85, h: 0.32, fontSize: 14, bold: true, color: HEX.navy });
    T(s, t[1], { x: 6.55, y: y + 0.45, w: 2.85, h: 0.52, fontSize: 12, color: HEX.mid, valign: 'top' });
  });

  // ================= 11. TRADE-OFF =================
  s = titleSlide('The honest trade-off', 'Results', 'We report this deliberately. A judge model from a different family prefers the original documents on readability and richness. They are longer, with more headings and code blocks. v2 is more conservative: it cites sources and says not established, so it writes less. This is a prompt property, and a presentation-aware prompt is the obvious next step.');
  const dims = ['clarity', 'readability', 'conciseness', 'richness', 'structure'];
  const judgeChart = (mode, x, label) => {
    const d = DATA.judge[mode].dims;
    T(s, label, { x, y: 1.2, w: 4.4, h: 0.3, fontSize: 15, bold: true, color: HEX.navy, align: 'center' });
    s.addChart(pres.charts.BAR, [
      { name: 'Original', labels: dims.map((q) => q[0].toUpperCase() + q.slice(1)), values: dims.map((q) => Math.round(d[q].baseline[0] * 100) / 100) },
      { name: 'v2', labels: dims.map((q) => q[0].toUpperCase() + q.slice(1)), values: dims.map((q) => Math.round(d[q].v2[0] * 100) / 100) },
    ], { x, y: 1.5, w: 4.4, h: 2.75, barDir: 'col', barGrouping: 'clustered', chartColors: [HEX.gray, HEX.orange], barGapWidthPct: 50, showLegend: true, legendPos: 'b', legendFontSize: 11,
      showValue: true, dataLabelPosition: 'outEnd', dataLabelFontSize: 9, dataLabelFormatCode: '0.0', valAxisMaxVal: 10, valAxisMinVal: 0, valAxisLabelFontSize: 10, catAxisLabelFontSize: 10,
      valAxisLabelColor: HEX.mid, catAxisLabelColor: HEX.ink, valGridLine: { color: 'E3E6EA', size: 0.5 }, catGridLine: { style: 'none' }, ...chartFont, objectName: `Judge chart ${mode}` });
  };
  judgeChart('readme', 0.5, 'README (judge score, 0 to 10)');
  judgeChart('user_manual', 5.1, 'User manual (judge score, 0 to 10)');
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y: 4.4, w: 9.0, h: 0.7, rectRadius: 0.08, fill: { color: 'FDEBE4' }, line: { color: 'F3C4B3', width: 0.75 }, objectName: 'Trade-off note' });
  T(s, 'The judge prefers the original on readability and richness: v2 documents are shorter (README headings 22 to 14, code blocks 7.5 to 3.5). Grounding was bought with presentation.', { x: 0.65, y: 4.4, w: 8.7, h: 0.7, fontSize: 13, color: HEX.ink, valign: 'middle' });

  // ================= 12. VS REPODOC (design) =================
  pres.addSection({ title: 'Comparison' });
  s = titleSlide('Design comparison with RepoDoc', 'Comparison', 'RepoDoc is our reference paper. It is a much larger system: a knowledge graph, module clustering, agents, diagrams and incremental updates, producing a full documentation set. RepoDoc AI deliberately sits at a different design point: one inexpensive call producing one document. The figures are not directly comparable because the task, models and benchmarks differ.');
  const cmp = [
    ['Core idea', 'Knowledge graph, module clustering, agents', 'Structured evidence + API inventory, one call'],
    ['Output', 'Multi-file documentation with diagrams', 'One README, manual or audit'],
    ['Cost per run', 'About 780K tokens, about 1,242 s, about $0.39', 'About 6K tokens, about $0.01 per document'],
    ['Incremental updates', 'Yes (impact propagation)', 'No (future work)'],
    ['Diagrams', 'Auto-generated Mermaid', 'Not yet'],
    ['Code understanding', 'AST-based graph, 8 languages', 'Python AST; JS/TS lexical'],
  ];
  s.addTable([[hdrCell('Dimension'), hdrCell('RepoDoc (Xu et al., 2026)'), hdrCell('RepoDoc AI (this work)')],
    ...cmp.map((r, i) => [cell(r[0], { bold: true, fill: { color: i % 2 ? HEX.white : HEX.light } }), cell(r[1], { fill: { color: i % 2 ? HEX.white : HEX.light } }), cell(r[2], { fill: { color: i % 2 ? HEX.white : HEX.light } })])],
    { ...tableBase, x: 0.5, y: 1.3, w: 9.0, colW: [2.0, 3.5, 3.5], rowH: 0.48, objectName: 'RepoDoc comparison table' });
  T(s, 'Different task scale, models and benchmarks: figures are context, not a head-to-head result.', { x: 0.5, y: 4.78, w: 9.0, h: 0.35, fontSize: 12, italic: true, color: HEX.mid });

  // ================= 13. VS OTHER TOOLS =================
  s = titleSlide('Comparison with other approaches', 'Comparison', 'Figures for RepoAgent, CodeWiki and RepoDoc come from Table 4 of the RepoDoc paper: averages per Python repository with DeepSeek V3.2. Ours is per single document with a different model, so use this table to show scale, not to claim we are faster than these tools: they produce far larger outputs.');
  const oth = [
    ['RepoAgent', 'File and function-level docs, Python only', 'about 4.7M', 'about 18,629 s', 'Yes'],
    ['CodeWiki', 'Hierarchical docs, 8 languages', 'about 5.3M', 'about 3,673 s', 'No'],
    ['RepoDoc', 'Graph-based docs with diagrams, 8 languages', 'about 0.78M', 'about 1,242 s', 'Yes'],
    ['RepoDoc AI', 'One README, manual or audit per call', 'about 6K', 'about 9 s per call*', 'No'],
  ];
  s.addTable([[hdrCell('Approach'), hdrCell('Output scale'), hdrCell('Tokens per run'), hdrCell('Time per run'), hdrCell('Incremental')],
    ...oth.map((r, i) => r.map((t, j) => cell(t, { bold: j === 0, fill: { color: i === 3 ? 'FDEBE4' : (i % 2 ? HEX.white : HEX.light) }, align: j >= 2 ? 'center' : 'left' })))],
    { ...tableBase, x: 0.5, y: 1.3, w: 9.0, colW: [1.5, 3.3, 1.4, 1.7, 1.1], rowH: 0.58, objectName: 'Other approaches table' });
  T(s, 'RepoAgent, CodeWiki and RepoDoc: per-repository averages on Python repositories (DeepSeek V3.2), from the RepoDoc paper. RepoDoc AI: per document, gpt-oss-120b. *Small timing sample (2 to 3 runs), indicative only.', { x: 0.5, y: 4.4, w: 9.0, h: 0.6, fontSize: 11, italic: true, color: HEX.mid, valign: 'top' });

  // ================= 14. LIMITATIONS & FUTURE =================
  pres.addSection({ title: 'Conclusion' });
  s = titleSlide('Limitations and future work', 'Conclusion', 'Be upfront about the limitations. The study is small and the coverage metric rewards naming things the prompt supplied. The future work list directly addresses the trade-off we found and the two RepoDoc capabilities we lack.');
  const lim = ['Small study: 8 repositories, one run per cell, one generator model', 'API coverage measures mention, not understanding', 'One judge model, no human validation', 'Audit mode, latency and setup success not evaluated'];
  const fut = ['Presentation-aware prompt to regain richness', 'JS and TS AST parsing', 'Retrieval-based Completeness@K and human evaluation', 'Architecture diagrams and incremental updates'];
  [['Limitations', lim, HEX.gray, 0.5], ['Future work', fut, HEX.orange, 5.1]].forEach(([h, items, col, x]) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.3, w: 4.4, h: 3.2, rectRadius: 0.08, fill: { color: HEX.light }, line: { color: HEX.light }, shadow: shadow(), objectName: `${h} card` });
    T(s, h, { x: x + 0.25, y: 1.45, w: 3.9, h: 0.4, fontSize: 20, bold: true, color: col === HEX.gray ? HEX.navy : HEX.orange });
    s.addText(items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1 } })), { isTextBox: true, x: x + 0.25, y: 1.95, w: 3.9, h: 2.4, fontSize: 14, color: HEX.ink, fontFace: 'Calibri', valign: 'top', margin: 0, paraSpaceAfter: 10, objectName: `${h} list` });
  });

  // ================= 15. CLOSING =================
  s = pres.addSlide({ masterName: 'CLOSING', sectionTitle: 'Conclusion' });
  T(s, 'Conclusion', { x: 0.6, y: 0.5, w: 8.8, h: 0.7, fontSize: 36, bold: true, color: HEX.white, objectName: 'Closing title' });
  const wins = [['+35 pp', 'README API coverage from a names-only API inventory'], ['100%', 'env-var recall in manuals, with fewer invented paths'], ['~$0.01', 'per document, unchanged cost; trade-off: plainer writing']];
  wins.forEach((w, i) => {
    const x = 0.6 + i * 3.05;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.5, w: 2.85, h: 1.9, rectRadius: 0.1, fill: { color: '0F2036', transparency: 12 }, line: { color: '1F5F8B', width: 1 }, objectName: `Closing card ${i + 1}` });
    T(s, w[0], { x: x + 0.2, y: 1.65, w: 2.45, h: 0.8, fontSize: 38, bold: true, color: 'F2B134', valign: 'middle' });
    T(s, w[1], { x: x + 0.2, y: 2.5, w: 2.45, h: 0.8, fontSize: 14, color: 'E5E7EB', valign: 'top' });
  });
  T(s, 'Grounded evidence beats guessing: a complete API inventory makes a single-call generator measurably more complete at the same cost.', { x: 0.6, y: 3.6, w: 6.0, h: 0.75, fontSize: 15, color: 'CBD5E1', valign: 'top' });
  T(s, 'Thank you. Questions?', { x: 0.6, y: 4.35, w: 5.5, h: 0.5, fontSize: 26, bold: true, color: HEX.white, objectName: 'Thank you' });
  T(s, 'Palak Gupta  |  Enrollment No.: [enter enrollment number]', { x: 0.6, y: 4.93, w: 6.0, h: 0.3, fontSize: 13, color: 'CBD5E1', objectName: 'Closing author' });
  s.addNotes('Recap the three results, state the trade-off once more, and invite questions. If asked about the RepoDoc paper: we are inspired by it but are a lightweight alternative, not a reimplementation, and our numbers are not comparable to its.');

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log('wrote', OUT);
})().catch((e) => { console.error(e); process.exit(1); });
