// Builds RepoDocAI_Study_Guide.docx (Word) which finalize_guide.py updates (contents) and exports to PDF.
const fs = require('fs');
const path = require('path');
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, AlignmentType, BorderStyle, ShadingType,
  HeadingLevel, LevelFormat, TableOfContents, Footer, PageNumber, PageBreak, VerticalAlign,
} = require('docx');

const blocks = [
  ...require('./content1'),
  ...require('./content2'),
  ...require('./content3'),
  ...require('./content4'),
];

const NAVY = '0F1B2D', ORANGE = 'E4572E', GRAY = '5B6470';
const TEXT_W = 9638; // A4 minus 2 x 1134 twips margins
const FONT = 'Calibri';
const KIND = {
  say: { fill: 'E6F4EA', line: '7CC59A', title: 'SAY THIS', color: '1B6B3A' },
  def: { fill: 'E3F0FA', line: '8DBAE0', title: 'IN SIMPLE WORDS', color: '1F4E79' },
  warn: { fill: 'FFF3CD', line: 'E8C766', title: 'BE HONEST', color: '8A5A00' },
  q: { fill: 'F3F4F6', line: 'C9CED6', title: '', color: NAVY },
};

// ---------- inline markup: **bold**, ⟦code⟧ ----------
function runs(text, o = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|⟦[^⟧]+⟧)/g;
  let last = 0;
  let m;
  const base = { font: FONT, size: o.size || 21, color: o.color, bold: o.bold, italics: o.italics };
  const push = (t, extra = {}) => { if (t) out.push(new TextRun({ text: t, ...base, ...extra })); };
  while ((m = re.exec(text))) {
    push(text.slice(last, m.index));
    const tok = m[0];
    if (tok.startsWith('**')) push(tok.slice(2, -2), { bold: true });
    else push(tok.slice(1, -1), { font: 'Consolas', size: (o.size || 21) - 2, shading: { type: ShadingType.CLEAR, fill: 'EEF0F3', color: 'auto' }, color: '8A2B0B' });
    last = m.index + tok.length;
  }
  push(text.slice(last));
  return out;
}
const para = (text, o = {}) => new Paragraph({ children: runs(text, o), spacing: { after: o.after ?? 110, line: 276 }, alignment: o.align, keepNext: o.keepNext, indent: o.indent });

// ---------- numbering (one instance per ordered list so each restarts at 1) ----------
const numbering = [{ reference: 'bul', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] }];
let numCount = 0;
function numRef() {
  numCount += 1;
  const ref = 'n' + numCount;
  numbering.push({ reference: ref, levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '%1.', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 360 } } } }] });
  return ref;
}

const none = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
const noBorders = { top: none, bottom: none, left: none, right: none };
const thin = (c) => ({ style: BorderStyle.SINGLE, size: 4, color: c });

function box(b) {
  const k = KIND[b.kind];
  const kids = [];
  if (b.title && b.kind !== 'q') kids.push(new Paragraph({ spacing: { after: 60 }, keepNext: true, children: [new TextRun({ text: k.title + (b.title ? ': ' + b.title : ''), bold: true, size: 19, color: k.color, font: FONT })] }));
  else if (b.kind === 'q') kids.push(new Paragraph({ spacing: { after: 50 }, keepNext: true, children: [new TextRun({ text: b.title, bold: true, size: 21, color: NAVY, font: FONT })] }));
  b.lines.forEach((l) => kids.push(new Paragraph({ children: runs(l, { size: 21 }), spacing: { after: 70, line: 270 } })));
  return [new Table({
    width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: [TEXT_W],
    rows: [new TableRow({ cantSplit: b.kind === 'q', children: [new TableCell({
      width: { size: TEXT_W, type: WidthType.DXA }, shading: { type: ShadingType.CLEAR, fill: k.fill, color: 'auto' },
      margins: { top: 90, bottom: 60, left: 170, right: 170 }, borders: { top: thin(k.line), bottom: thin(k.line), left: thin(k.line), right: thin(k.line) }, children: kids })] })],
  }), new Paragraph({ spacing: { after: 100 }, children: [] })];
}

function codeBlock(b) {
  const kids = b.lines.map((l) => new Paragraph({ spacing: { after: 0, line: 240 }, children: [new TextRun({ text: l === '' ? ' ' : l, font: 'Consolas', size: 16, color: '1F2937' })] }));
  return [new Table({
    width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: [TEXT_W],
    rows: [new TableRow({ children: [new TableCell({ width: { size: TEXT_W, type: WidthType.DXA }, shading: { type: ShadingType.CLEAR, fill: 'F3F4F6', color: 'auto' },
      margins: { top: 90, bottom: 90, left: 150, right: 150 }, borders: { top: thin('D5D9DE'), bottom: thin('D5D9DE'), left: thin('D5D9DE'), right: thin('D5D9DE') }, children: kids })] })],
  }), new Paragraph({ spacing: { after: 100 }, children: [] })];
}

function table(b) {
  const w = b.widths;
  const cellP = (t, o) => new Paragraph({ spacing: { after: 30, line: 260 }, children: runs(t, { size: o.size || 19, bold: o.bold, color: o.color }) });
  const rows = [new TableRow({ tableHeader: true, cantSplit: true, children: b.header.map((h, i) => new TableCell({
    width: { size: w[i], type: WidthType.DXA }, shading: { type: ShadingType.CLEAR, fill: NAVY, color: 'auto' }, margins: { top: 60, bottom: 60, left: 90, right: 90 },
    borders: { top: thin('C9CED6'), bottom: thin('C9CED6'), left: thin('C9CED6'), right: thin('C9CED6') }, children: [cellP(h, { bold: true, color: 'FFFFFF' })] })) })];
  b.rows.forEach((r, ri) => rows.push(new TableRow({ cantSplit: true, children: r.map((c, i) => new TableCell({
    width: { size: w[i], type: WidthType.DXA }, shading: { type: ShadingType.CLEAR, fill: ri % 2 ? 'FFFFFF' : 'F7F8FA', color: 'auto' }, margins: { top: 50, bottom: 50, left: 90, right: 90 },
    borders: { top: thin('D5D9DE'), bottom: thin('D5D9DE'), left: thin('D5D9DE'), right: thin('D5D9DE') }, verticalAlign: VerticalAlign.TOP,
    children: [cellP(c, { bold: i === 0 && b.header.length <= 3 && w[0] <= 3600 })] })) })));
  return [new Table({ width: { size: TEXT_W, type: WidthType.DXA }, columnWidths: w, rows }), new Paragraph({ spacing: { after: 120 }, children: [] })];
}

function cheatTable(b, width) {
  const half = Math.floor(width / 2);
  const col = (sections) => sections.flatMap((s) => [
    new Paragraph({ spacing: { before: 110, after: 20 }, keepNext: true, children: [new TextRun({ text: s.title, bold: true, size: 18, color: ORANGE, font: FONT })] }),
    ...s.lines.map((l) => new Paragraph({ spacing: { after: 30, line: 238 }, children: runs(l, { size: 20 }) })),
  ]);
  const cell = (sections) => new TableCell({ width: { size: half, type: WidthType.DXA }, margins: { top: 40, bottom: 40, left: 120, right: 120 }, borders: noBorders, children: col(sections) });
  return new Table({ width: { size: half * 2, type: WidthType.DXA }, columnWidths: [half, half], rows: [new TableRow({ children: [cell(b.left), cell(b.right)] })] });
}

// ---------- render blocks ----------
function render(list) {
  const out = [];
  for (const b of list) {
    switch (b.type) {
      case 'h1': out.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: b.t, font: FONT })] })); break;
      case 'h2': out.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: b.t, font: FONT })] })); break;
      case 'h3': out.push(new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun({ text: b.t, font: FONT })] })); break;
      case 'p': out.push(para(b.t)); break;
      case 'bul': b.items.forEach((t) => out.push(new Paragraph({ numbering: { reference: 'bul', level: 0 }, spacing: { after: 70, line: 270 }, children: runs(t) }))); out.push(new Paragraph({ spacing: { after: 60 }, children: [] })); break;
      case 'num': { const ref = numRef(); b.items.forEach((t) => out.push(new Paragraph({ numbering: { reference: ref, level: 0 }, spacing: { after: 80, line: 270 }, children: runs(t) }))); out.push(new Paragraph({ spacing: { after: 60 }, children: [] })); break; }
      case 'code': out.push(...codeBlock(b)); break;
      case 'box': out.push(...box(b)); break;
      case 'table': out.push(...table(b)); break;
      case 'pb': out.push(new Paragraph({ children: [new PageBreak()] })); break;
      default: throw new Error('unknown block ' + b.type);
    }
  }
  return out;
}

const iCheat = blocks.findIndex((b) => b.type === 'cheat');
const iStart = iCheat - 2; // pb, h1 'Part 11'
const before = blocks.slice(0, iStart);
const after = blocks.slice(iCheat + 1);
// drop the page break that follows the cheat sheet (the new section already starts a new page)
const afterTrim = after[0] && after[0].type === 'pb' ? after.slice(1) : after;

const footer = new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
  new TextRun({ text: 'RepoDoc AI | Study guide and presentation script | page ', size: 16, color: GRAY, font: FONT }),
  new TextRun({ children: [PageNumber.CURRENT], size: 16, color: GRAY, font: FONT })] })] });

const cover = [
  new Paragraph({ spacing: { before: 2600, after: 120 }, children: [new TextRun({ text: 'RepoDoc AI', bold: true, size: 84, color: NAVY, font: FONT })] }),
  new Paragraph({ spacing: { after: 300 }, children: [new TextRun({ text: 'Complete study guide, code walkthrough and presentation script', size: 34, color: ORANGE, font: FONT })] }),
  new Paragraph({ spacing: { after: 80 }, children: [new TextRun({ text: 'What we built, how the code works, what we measured, what the reference paper (RepoDoc) did, and exactly what to say on each slide.', size: 24, color: GRAY, font: FONT })] }),
  new Paragraph({ spacing: { before: 700, after: 60 }, children: [new TextRun({ text: 'Palak Gupta', bold: true, size: 28, color: NAVY, font: FONT })] }),
  new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: 'B.Tech Information Technology, Maharaja Surajmal Institute of Technology', size: 22, color: GRAY, font: FONT })] }),
  new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: 'Minor Project, 7th semester', size: 22, color: GRAY, font: FONT })] }),
  new Paragraph({ children: [new PageBreak()] }),
  new Paragraph({ spacing: { after: 160 }, border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: ORANGE, space: 4 } }, children: [new TextRun({ text: 'Contents', bold: true, size: 38, color: NAVY, font: FONT })] }),
  new TableOfContents('Contents', { hyperlink: true, headingStyleRange: '1-2' }),
  new Paragraph({ children: [new PageBreak()] }),
];

const mk = (margin) => ({ page: { size: { width: 11906, height: 16838 }, margin: { top: margin.t, bottom: margin.b, left: margin.l, right: margin.l } } });
const cheatChildren = [
  new Paragraph({ spacing: { after: 40 }, children: [new TextRun({ text: 'ONE-PAGE CHEAT SHEET: RepoDoc AI', bold: true, size: 30, color: NAVY, font: FONT })] }),
  new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: 'Keep this next to you while presenting. Numbers are measured results from the benchmark of 8 real repositories.', size: 17, color: GRAY, font: FONT })] }),
  cheatTable(blocks[iCheat], 10400),
];

const doc = new Document({
  creator: 'RepoDoc AI project', title: 'RepoDoc AI Study Guide',
  styles: {
    default: { document: { run: { font: FONT, size: 21 } } },
    paragraphStyles: [
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { size: 38, bold: true, color: NAVY, font: FONT },
        paragraph: { spacing: { before: 120, after: 160 }, keepNext: true, outlineLevel: 0, border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: ORANGE, space: 4 } } } },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { size: 28, bold: true, color: NAVY, font: FONT },
        paragraph: { spacing: { before: 240, after: 110 }, keepNext: true, outlineLevel: 1 } },
      { id: 'Heading3', name: 'Heading 3', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { size: 23, bold: true, color: ORANGE, font: FONT },
        paragraph: { spacing: { before: 190, after: 80 }, keepNext: true, outlineLevel: 2 } },
    ],
  },
  numbering: { config: numbering },
  sections: [
    { properties: mk({ t: 1134, b: 1134, l: 1134 }), footers: { default: footer }, children: [...cover, ...render(before)] },
    { properties: mk({ t: 560, b: 560, l: 560 }), footers: { default: footer }, children: cheatChildren },
    { properties: mk({ t: 1134, b: 1134, l: 1134 }), footers: { default: footer }, children: render(afterTrim) },
  ],
});
Packer.toBuffer(doc).then((buf) => {
  const out = path.join(__dirname, 'RepoDocAI_Study_Guide.docx');
  fs.writeFileSync(out, buf);
  console.log('wrote', out, buf.length, 'bytes; numbered lists:', numCount);
});
