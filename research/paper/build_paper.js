// Builds RepoDocAI_Research_Paper.docx (IEEE-style, A4, two columns). Content lives in paper_text.js.
// Run: NODE_PATH=<dir with docx> node research/paper/build_paper.js
const fs = require('fs');
const path = require('path');
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, AlignmentType, WidthType,
  BorderStyle, ShadingType, SectionType, Footer, PageNumber, VerticalAlign, LevelFormat, TabStopType,
} = require('docx');
const { refs, abstract, keywords, blocks } = require('./paper_text');

const FIG = path.join(__dirname, 'figures');
const FONT = 'Times New Roman';
const COL_W = 4873; // one column in DXA

// ---------- citations: number by first appearance ----------
const order = [];
const scan = (s) => { for (const m of s.matchAll(/\[\[(\w+)\]\]/g)) if (!order.includes(m[1])) order.push(m[1]); };
for (const b of blocks) {
  if (typeof b.x === 'string') scan(b.x);
  if (Array.isArray(b.x)) b.x.forEach(scan);
}
const unused = Object.keys(refs).filter((k) => !order.includes(k));
if (unused.length) throw new Error('references never cited: ' + unused.join(', '));
const missing = order.filter((k) => !refs[k]);
if (missing.length) throw new Error('unknown citation keys: ' + missing.join(', '));
const no = Object.fromEntries(order.map((k, i) => [k, i + 1]));
const cite = (s) => s.replace(/\[\[(\w+)\]\]/g, (_, k) => '[' + no[k] + ']');

// ---------- text helpers ----------
function runs(text, base = {}) {
  return cite(text).split(/(\*[^*]+\*)/).filter(Boolean).map((t) =>
    t.startsWith('*') && t.endsWith('*') && t.length > 2
      ? new TextRun({ text: t.slice(1, -1), italics: true, font: FONT, ...base })
      : new TextRun({ text: t, font: FONT, ...base }));
}
const body = (t) => new Paragraph({ children: runs(t, { size: 20 }), alignment: AlignmentType.JUSTIFIED, spacing: { after: 90, line: 240 }, indent: { firstLine: 227 } });
const h1 = (t) => new Paragraph({ children: [new TextRun({ text: t.toUpperCase(), font: FONT, size: 20 })], alignment: AlignmentType.CENTER, spacing: { before: 160, after: 70 }, keepNext: true });
const h2 = (t) => new Paragraph({ children: [new TextRun({ text: t, font: FONT, size: 20, italics: true })], spacing: { before: 90, after: 50 }, keepNext: true });
const bullet = (t) => new Paragraph({ children: runs(t, { size: 20 }), alignment: AlignmentType.JUSTIFIED, spacing: { after: 50 }, numbering: { reference: 'bul', level: 0 } });
const caption = (t) => new Paragraph({ children: runs(t, { size: 16 }), alignment: AlignmentType.CENTER, spacing: { before: 30, after: 120 } });
const tcap = (n, t) => [
  new Paragraph({ children: [new TextRun({ text: `TABLE ${n}`, font: FONT, size: 16 })], alignment: AlignmentType.CENTER, spacing: { before: 90, after: 0 }, keepNext: true }),
  new Paragraph({ children: [new TextRun({ text: t.toUpperCase(), font: FONT, size: 16 })], alignment: AlignmentType.CENTER, spacing: { after: 50 }, keepNext: true }),
];

function pngSize(file) { const b = fs.readFileSync(file); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; }
function figure(name, widthIn, cap) {
  const file = path.join(FIG, name);
  const { w, h } = pngSize(file);
  const wpx = Math.round(widthIn * 96);
  return [new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { before: 50, after: 0 }, keepNext: true,
    children: [new ImageRun({ type: 'png', data: fs.readFileSync(file), transformation: { width: wpx, height: Math.round(wpx * h / w) }, altText: { title: name, description: cap, name } })],
  }), caption(cap)];
}

const line = { style: BorderStyle.SINGLE, size: 4, color: '000000' };
const borders = { top: line, bottom: line, left: line, right: line };
function cell(text, w, o = {}) {
  return new TableCell({
    width: { size: w, type: WidthType.DXA }, borders, columnSpan: o.span, verticalAlign: VerticalAlign.CENTER,
    shading: o.fill ? { fill: o.fill, type: ShadingType.CLEAR, color: 'auto' } : undefined,
    margins: { top: 15, bottom: 15, left: 45, right: 45 },
    children: [new Paragraph({ alignment: o.align || AlignmentType.CENTER, children: [new TextRun({ text, font: FONT, size: 15, bold: !!o.bold })] })],
  });
}
function table(b) {
  const total = b.w.reduce((a, c) => a + c, 0);
  const head = new TableRow({ tableHeader: true, cantSplit: true, children: b.head.map((h, i) => cell(h, b.w[i], { bold: true, fill: 'E7E6E6' })) });
  const rows = b.rows.map((r) => (r.length === 1 && r[0].startsWith('__')
    ? new TableRow({ cantSplit: true, children: [cell(r[0].slice(2), total, { span: b.w.length, bold: true, fill: 'F3F3F3', align: AlignmentType.LEFT })] })
    : new TableRow({ cantSplit: true, children: r.map((c, i) => cell(c, b.w[i], { align: i === 0 ? AlignmentType.LEFT : AlignmentType.CENTER })) })));
  return [...tcap(b.n, b.title), new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: b.w, alignment: AlignmentType.CENTER, rows: [head, ...rows] }), new Paragraph({ spacing: { after: 100 }, children: [] })];
}
function equation(text, n) {
  return new Paragraph({
    tabStops: [{ type: TabStopType.CENTER, position: Math.round(COL_W / 2) }, { type: TabStopType.RIGHT, position: COL_W }],
    spacing: { before: 40, after: 80 },
    children: [new TextRun({ text: '\t', font: FONT, size: 20 }), new TextRun({ text, font: FONT, size: 19, italics: true }), new TextRun({ text: '\t' + n, font: FONT, size: 20 })],
  });
}
function algorithm(b) {
  const edge = { style: BorderStyle.SINGLE, size: 6, color: '000000' };
  const none = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
  return [
    new Paragraph({ spacing: { before: 60, after: 20 }, keepNext: true, children: [new TextRun({ text: b.title, font: FONT, size: 16, bold: true })] }),
    new Table({ width: { size: COL_W, type: WidthType.DXA }, columnWidths: [COL_W], rows: [new TableRow({ cantSplit: true, children: [new TableCell({
      width: { size: COL_W, type: WidthType.DXA }, borders: { top: edge, bottom: edge, left: none, right: none }, margins: { top: 40, bottom: 40, left: 60, right: 40 },
      children: b.lines.map((l) => new Paragraph({ spacing: { after: 0, line: 220 }, children: [new TextRun({ text: l, font: 'Courier New', size: 14 })] })) })] })] }),
    new Paragraph({ spacing: { after: 90 }, children: [] }),
  ];
}

// ---------- front matter ----------
const authorCell = (name, role, email) => new TableCell({
  width: { size: 5053, type: WidthType.DXA }, borders: { top: { style: BorderStyle.NONE }, bottom: { style: BorderStyle.NONE }, left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE } },
  margins: { top: 0, bottom: 0, left: 80, right: 80 },
  children: [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 20 }, children: [new TextRun({ text: name, font: FONT, size: 22 })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 20 }, children: [new TextRun({ text: role, font: FONT, size: 18, italics: true })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 20 }, children: [new TextRun({ text: email, font: FONT, size: 18 })] }),
  ],
});
const authors = new Table({
  width: { size: 10106, type: WidthType.DXA }, columnWidths: [5053, 5053], alignment: AlignmentType.CENTER,
  borders: { top: { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' }, bottom: { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' }, left: { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' }, right: { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' }, insideHorizontal: { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' }, insideVertical: { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' } },
  rows: [new TableRow({ children: [
    authorCell('Dr. Meena Siwach', 'Assistant Professor, Department of Information Technology, Maharaja Surajmal Institute of Technology, New Delhi', 'meena.siwach@msit.in'),
    authorCell('Palak Gupta', 'B.Tech Information Technology, Maharaja Surajmal Institute of Technology, New Delhi', 'palakgupta425@gmail.com'),
  ] })],
});
const front = [
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after: 150 },
    children: [new TextRun({ text: 'RepoDoc AI: Grounded and Budget-Bounded Repository Documentation Generation Using a Public-API Inventory', font: FONT, size: 40 })] }),
  authors,
  new Paragraph({ spacing: { after: 140 }, children: [] }),
  new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 70 }, indent: { left: 360, right: 360 },
    children: [new TextRun({ text: 'Abstract—', font: FONT, size: 18, bold: true, italics: true }), new TextRun({ font: FONT, size: 18, bold: true, text: abstract })] }),
  new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 110 }, indent: { left: 360, right: 360 },
    children: [new TextRun({ text: 'Keywords—', font: FONT, size: 18, bold: true, italics: true }), new TextRun({ font: FONT, size: 18, bold: true, text: keywords })] }),
];

// ---------- body ----------
const content = [];
for (const b of blocks) {
  switch (b.t) {
    case 'h1': content.push(h1(b.x)); break;
    case 'h2': content.push(h2(b.x)); break;
    case 'p': content.push(body(b.x)); break;
    case 'bul': b.x.forEach((t) => content.push(bullet(t))); break;
    case 'fig': content.push(...figure(b.f, b.w, b.c)); break;
    case 'tbl': content.push(...table(b)); break;
    case 'eq': content.push(equation(b.x, b.n)); break;
    case 'alg': content.push(...algorithm(b)); break;
    default: throw new Error('unknown block ' + b.t);
  }
}
content.push(h1('References'));
order.forEach((k) => {
  const [pre, ital, post] = refs[k];
  content.push(new Paragraph({
    alignment: AlignmentType.JUSTIFIED, spacing: { after: 30 }, indent: { left: 340, hanging: 340 },
    tabStops: [{ type: TabStopType.LEFT, position: 340 }],
    children: [new TextRun({ text: `[${no[k]}]\t${pre}`, font: FONT, size: 16 }), new TextRun({ text: ital, font: FONT, size: 16, italics: true }), new TextRun({ text: post, font: FONT, size: 16 })],
  }));
});

const pageProps = { page: { size: { width: 11906, height: 16838 }, margin: { top: 1080, bottom: 1300, left: 900, right: 900 } } };
const footer = new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 16 })] })] });
const doc = new Document({
  creator: 'Meena Siwach; Palak Gupta', title: 'RepoDoc AI: Grounded and Budget-Bounded Repository Documentation Generation',
  styles: { default: { document: { run: { font: FONT, size: 20 } } } },
  numbering: { config: [{ reference: 'bul', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 240 } } } }] }] },
  sections: [
    { properties: { ...pageProps, column: { count: 1 } }, footers: { default: footer }, children: front },
    { properties: { ...pageProps, type: SectionType.CONTINUOUS, column: { count: 2, space: 360, equalWidth: true } }, footers: { default: footer }, children: content },
  ],
});
Packer.toBuffer(doc).then((buf) => {
  const out = path.join(__dirname, 'RepoDocAI_Research_Paper.docx');
  fs.writeFileSync(out, buf);
  console.log('wrote', out, buf.length, 'bytes;', order.length, 'references');
});
