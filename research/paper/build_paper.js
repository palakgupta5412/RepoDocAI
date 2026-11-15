// Builds RepoDocAI_Research_Paper.docx (IEEE-style, A4, two columns).
// Run: node research/paper/build_paper.js   (needs the `docx` npm package; see research/paper/README.md)
const fs = require('fs');
const path = require('path');
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, AlignmentType, WidthType,
  BorderStyle, ShadingType, SectionType, Footer, PageNumber, VerticalAlign,
} = require('docx');

const FIG = path.join(__dirname, 'figures');
const FONT = 'Times New Roman';
const COL_W = 4873; // one column in DXA (A4, 0.625in margins, 0.25in gap)

// ---- helpers ----
function runs(text, base = {}) {
  // *italic* markup only
  return text.split(/(\*[^*]+\*)/).filter(Boolean).map((t) =>
    t.startsWith('*') && t.endsWith('*') && t.length > 2
      ? new TextRun({ text: t.slice(1, -1), italics: true, font: FONT, ...base })
      : new TextRun({ text: t, font: FONT, ...base }));
}
const body = (t) => new Paragraph({ children: runs(t, { size: 20 }), alignment: AlignmentType.JUSTIFIED, spacing: { after: 100, line: 240 }, indent: { firstLine: 227 } });
const bodyNoIndent = (t) => new Paragraph({ children: runs(t, { size: 20 }), alignment: AlignmentType.JUSTIFIED, spacing: { after: 100, line: 240 } });
const h1 = (t) => new Paragraph({ children: [new TextRun({ text: t.toUpperCase(), font: FONT, size: 20, smallCaps: false })], alignment: AlignmentType.CENTER, spacing: { before: 180, after: 80 }, keepNext: true });
const h2 = (t) => new Paragraph({ children: [new TextRun({ text: t, font: FONT, size: 20, italics: true })], spacing: { before: 100, after: 60 }, keepNext: true });
const bullet = (t) => new Paragraph({ children: runs(t, { size: 20 }), alignment: AlignmentType.JUSTIFIED, spacing: { after: 60 }, numbering: { reference: 'bul', level: 0 } });
const caption = (t) => new Paragraph({ children: runs(t, { size: 16 }), alignment: AlignmentType.CENTER, spacing: { before: 40, after: 140 } });
const tcap = (num, t) => [
  new Paragraph({ children: [new TextRun({ text: `TABLE ${num}`, font: FONT, size: 16 })], alignment: AlignmentType.CENTER, spacing: { before: 100, after: 0 }, keepNext: true }),
  new Paragraph({ children: [new TextRun({ text: t.toUpperCase(), font: FONT, size: 16 })], alignment: AlignmentType.CENTER, spacing: { after: 60 }, keepNext: true }),
];

function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}
function figure(name, widthIn = 3.3) {
  const file = path.join(FIG, name);
  const { w, h } = pngSize(file);
  const wpx = Math.round(widthIn * 96);
  return new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { before: 60, after: 0 }, keepNext: true,
    children: [new ImageRun({ type: 'png', data: fs.readFileSync(file), transformation: { width: wpx, height: Math.round(wpx * h / w) },
      altText: { title: name, description: name, name } })],
  });
}

const line = { style: BorderStyle.SINGLE, size: 4, color: '000000' };
const borders = { top: line, bottom: line, left: line, right: line };
function cell(text, w, o = {}) {
  return new TableCell({
    width: { size: w, type: WidthType.DXA }, borders, columnSpan: o.span, verticalAlign: VerticalAlign.CENTER,
    shading: o.fill ? { fill: o.fill, type: ShadingType.CLEAR, color: 'auto' } : undefined,
    margins: { top: 20, bottom: 20, left: 50, right: 50 },
    children: [new Paragraph({ alignment: o.align || AlignmentType.CENTER, children: [new TextRun({ text, font: FONT, size: 15, bold: !!o.bold })] })],
  });
}
function table(widths, rows) {
  const total = widths.reduce((a, b) => a + b, 0);
  return new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: widths, alignment: AlignmentType.CENTER,
    rows: rows.map((r) => new TableRow({
      cantSplit: true,
      children: r.cells.map((c, i) => {
        const span = c.span || 1;
        const w = widths.slice(r.cells.slice(0, i).reduce((a, x) => a + (x.span || 1), 0), r.cells.slice(0, i).reduce((a, x) => a + (x.span || 1), 0) + span).reduce((a, b) => a + b, 0);
        return cell(c.t, w, { span: c.span, bold: r.head || c.bold, fill: r.head ? 'E7E6E6' : (r.band ? 'F3F3F3' : undefined), align: c.left ? AlignmentType.LEFT : AlignmentType.CENTER });
      }),
    })),
  });
}
const spacer = () => new Paragraph({ spacing: { after: 100 }, children: [] });

// ---- front matter (single column) ----
const front = [
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after: 160 },
    children: [new TextRun({ text: 'RepoDoc AI: Grounded and Budget-Bounded Repository Documentation Generation Using a Public-API Inventory', font: FONT, size: 40 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 20 }, children: [new TextRun({ text: '[Author Name]', font: FONT, size: 22 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 20 }, children: [new TextRun({ text: 'B.Tech Information Technology, Maharaja Surajmal Institute of Technology, New Delhi', font: FONT, size: 18, italics: true })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 20 }, children: [new TextRun({ text: '[email address]', font: FONT, size: 18 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 60, after: 160 }, children: [new TextRun({ text: 'Project guide: [Guide Name], Department of Information Technology', font: FONT, size: 18, italics: true })] }),
  new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 80 }, indent: { left: 360, right: 360 },
    children: [new TextRun({ text: 'Abstract—', font: FONT, size: 18, bold: true, italics: true }),
      new TextRun({ font: FONT, size: 18, bold: true, text: 'Maintainers rarely keep README files and setup guides current, and language models that draft them see only a small sample of the repository. This paper presents RepoDoc AI, a lightweight single-call generator that turns a public GitHub repository into a README, a user manual or a maintenance audit. We replace the original practice of showing the model five short file prefixes with deterministic AST and manifest analysis, a names-only public-API inventory, mode-aware budgeted evidence selection and a runtime grounding check that verifies cited paths. On eight pinned Python and JavaScript repositories, using gpt-oss-120b, API coverage rises from 19.1% to 54.4% for READMEs (+35.3 percentage points, 95% CI 23.9 to 47.2) and from 15.9% to 46.0% for manuals, and environment-variable recall in manuals rises from 31.9% to 100%, at roughly one cent per document. A judge model from a different family nevertheless rates the new documents lower on readability and richness, because they are shorter and contain fewer code blocks. A context-budget sweep shows coverage saturating near 4 to 8 KB. We report these results, including the tradeoff, together with the limits of the study.' })] }),
  new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 120 }, indent: { left: 360, right: 360 },
    children: [new TextRun({ text: 'Keywords—', font: FONT, size: 18, bold: true, italics: true }),
      new TextRun({ font: FONT, size: 18, bold: true, text: 'repository documentation, large language models, grounding, abstract syntax tree, context budget, LLM-as-a-judge, README generation.' })] }),
];

// ---- body ----
const W = [1480, 800, 800, 1793]; // table II widths (sum 4873)
const tableII = table(W, [
  { head: true, cells: [{ t: 'Metric' }, { t: 'Baseline' }, { t: 'v2' }, { t: 'Δ [95% CI], wins/ties/losses' }] },
  { band: true, cells: [{ t: 'README mode', span: 4, bold: true }] },
  { cells: [{ t: 'API coverage', left: true }, { t: '19.1%' }, { t: '54.4%' }, { t: '+35.3 pp [23.9, 47.2], 8/0/0' }] },
  { cells: [{ t: 'Env-var recall (n=6)', left: true }, { t: '31.9%' }, { t: '83.3%' }, { t: '+51.4 pp [16.7, 84.7], 4/2/0' }] },
  { cells: [{ t: 'Script recall (n=4)', left: true }, { t: '30.6%' }, { t: '29.7%' }, { t: '−0.8 pp [−18.3, 20.8], 1/1/2' }] },
  { cells: [{ t: 'Command validity (n=5–6)', left: true }, { t: '57.8%' }, { t: '80.0%' }, { t: '+24.0 pp [0.0, 64.0], 2/3/0' }] },
  { cells: [{ t: 'Path validity', left: true }, { t: '88.8%' }, { t: '87.5%' }, { t: '−1.3 pp [−32.5, 19.2], 4/3/1' }] },
  { cells: [{ t: 'Invalid paths / document', left: true }, { t: '0.6' }, { t: '0.1' }, { t: '−0.5 [−1.1, 0.1], 1/3/4' }] },
  { band: true, cells: [{ t: 'User-manual mode', span: 4, bold: true }] },
  { cells: [{ t: 'API coverage', left: true }, { t: '15.9%' }, { t: '46.0%' }, { t: '+30.1 pp [15.5, 45.0], 7/1/0' }] },
  { cells: [{ t: 'Env-var recall (n=6)', left: true }, { t: '31.9%' }, { t: '100.0%' }, { t: '+68.1 pp [37.5, 93.1], 5/1/0' }] },
  { cells: [{ t: 'Script recall (n=4)', left: true }, { t: '37.2%' }, { t: '34.8%' }, { t: '−2.4 pp [−12.5, 5.4], 1/2/1' }] },
  { cells: [{ t: 'Command validity (n=4–6)', left: true }, { t: '64.3%' }, { t: '75.0%' }, { t: '+10.3 pp [0.0, 25.0], 2/2/0' }] },
  { cells: [{ t: 'Path validity', left: true }, { t: '63.2%' }, { t: '83.1%' }, { t: '+19.9 pp [−3.9, 44.1], 6/0/2' }] },
  { cells: [{ t: 'Invalid paths / document', left: true }, { t: '2.6' }, { t: '0.8' }, { t: '−1.9 [−4.4, 0.1], 2/0/6' }] },
]);

const tableI = table([1900, 800, 1100, 1073], [
  { head: true, cells: [{ t: 'Repository' }, { t: 'Files' }, { t: 'Gold APIs' }, { t: 'Env vars' }] },
  ...[['axios/axios', 533, 131, 1], ['bradtraversy/proshop_mern', 86, 127, 6], ['expressjs/express', 216, 30, 1], ['lukeed/polka', 152, 7, 0],
    ['miguelgrinberg/microblog', 73, 74, 12], ['pallets/click', 179, 126, 6], ['pallets/itsdangerous', 50, 22, 0], ['pallets/markupsafe', 47, 9, 1]]
    .map(([a, b, c, d]) => ({ cells: [{ t: a, left: true }, { t: String(b) }, { t: String(c) }, { t: String(d) }] })),
]);

const tableIII = table([1393, 870, 870, 870, 870], [
  { head: true, cells: [{ t: 'Dimension' }, { t: 'README base' }, { t: 'README v2' }, { t: 'Manual base' }, { t: 'Manual v2' }] },
  ...[['Clarity', 7.81, 7.25, 7.75, 6.50], ['Readability', 8.31, 6.25, 8.62, 5.81], ['Conciseness', 6.38, 6.56, 6.75, 7.25],
    ['Richness', 7.94, 6.50, 8.38, 5.75], ['Structure', 8.38, 7.25, 8.69, 6.69]]
    .map(([a, ...v]) => ({ cells: [{ t: a, left: true }, ...v.map((x) => ({ t: x.toFixed(2) }))] })),
]);

const content = [
  h1('I. Introduction'),
  body('Well-kept documentation is one of the strongest predictors of whether a project can be adopted or extended by others, yet most repositories ship with a stale README and no setup manual. Writing them by hand requires the author to remember every endpoint, environment variable and new feature, and asking a chat assistant to draft them requires explaining the project first. Large language models (LLMs) can write fluent documentation, but fluency is not accuracy: the facts in the output depend on what the model is shown.'),
  body('RepoDoc AI automates this task. The user pastes a public repository link and chooses one of three outputs: a *README*, a *user manual* covering prerequisites, cloning, environment variables, installation, start-up and troubleshooting, or a *maintenance audit* that reports missing or weak parts of the repository. The first version of the system showed the model only five short file prefixes, so important routes, commands and configuration were often absent from the prompt.'),
  body('This paper studies one practical question: given a fixed single-call budget, does showing the model structured, source-located evidence, including a complete inventory of the public API, yield documentation that is more complete and better grounded than showing it a few file prefixes, and what does it cost? Our contributions are:'),
  bullet('a deterministic evidence pipeline (Python AST, package manifests, JavaScript exports and routes, environment-variable names) with mode-aware selection under a byte budget;'),
  bullet('a compact names-only public-API inventory and a runtime grounding validator that checks cited paths and line ranges against the repository;'),
  bullet('a reproducible benchmark on eight pinned repositories with objective metrics adapted from RepoDocBench [1], an order-swapped LLM judge and a context-budget sweep; and'),
  bullet('an open account of what improved and what did not.'),

  h1('II. Literature Survey'),
  body('RepoDoc [1] builds a repository knowledge graph, clusters modules, generates cross-referenced documentation with architecture diagrams through an agent pipeline and updates documentation incrementally by propagating change impact. On 24 repositories in eight languages it reports higher API coverage and completeness than earlier tools, together with large savings in time and tokens. It is the reference paper for this work. RepoDoc AI is not a reimplementation: it has no graph, clustering, diagrams or incremental updates, and it targets a different design point, namely one inexpensive call that produces one document.'),
  body('RepoAgent [2] generates repository-level code documentation with an LLM and a reference structure; its output is function- and file-level and therefore much larger than a README. RepoCoder [3] shows that iterative retrieval of cross-file context helps repository-level code completion, which motivates supplying cross-file evidence, although its task differs from documentation. Ragas [4] separates retrieval quality from the faithfulness of generated text, and SWD-Bench [5] evaluates repository-level documentation through question answering and feature-driven development. Saleh et al. [6] compare single-agent and multi-agent RAG systems for README generation, which motivates testing a simple pipeline before adding orchestration. LLM-as-a-judge evaluation [7] is widely used for subjective quality, with known position and verbosity biases that we mitigate by swapping document order.'),
  body('Taken together, these works address large-scale or retrieval-heavy documentation. Less attention has been paid to a lightweight single-call generator that is measured on factual completeness, grounding and cost at once. We borrow RepoDocBench’s *Coverage* definition and *Doc Information* counts [1], but we do not reproduce its Completeness@K, which needs an embedding retriever and an answering judge.'),

  h1('III. Proposed Methodology'),
  h2('A. Baseline'),
  body('The original system lists at most 60 paths and takes five 1,500-character prefixes of files whose names contain *main*, *app*, *index*, *server*, *config* or *routes*, keeping 2,000 joined characters. Only the README prompt receives these snippets; the manual and audit prompts receive none. We freeze this version as the baseline.'),
  h2('B. Deterministic Evidence Extraction'),
  body('The analyzer walks the repository with directory, file-size and file-count limits and never executes repository code. Python files are parsed with the standard *ast* module for functions, classes, imports and route decorators. For package.json it records scripts and dependencies, for JavaScript and TypeScript it records exports and Express-style routes, and for environment variables it records names only, never values. Each evidence unit stores its path, line range, kind and a stable identifier.'),
  h2('C. Public-API Inventory'),
  body('The inventory is a names-only list of public top-level functions and classes (with up to six public methods per class) and routes, grouped by file, preceded by the top-level directory layout. Because names are short, breadth is cheap: the whole public surface of a small repository fits in a few hundred bytes. By default it reserves 30% of the context budget.'),
  h2('D. Mode-Aware Evidence Selection'),
  body('The remaining budget is filled with evidence ranked by mode-specific priorities, for example commands and configuration for manuals and implementation units for audits. A first pass takes one unit per file so that a single large file cannot consume the budget; a second pass fills any space left. The budget is measured in UTF-8 bytes, not tokens, and provider-reported token counts are recorded separately.'),
  h2('E. Grounded Prompt and Runtime Validator'),
  body('The prompt tells the model to cite sources as [path:start–end], to write “Not established from inspected source” for missing facts, to treat repository text as untrusted data and never to claim that a command was tested. After generation, a validator extracts file paths and citations from the document and checks them against the repository file list and line counts. The report is returned with every response. It verifies existence, not semantic correctness.'),
  h2('F. System Architecture'),
  body('The system is a React/Vite front end and a FastAPI back end. The back end performs a shallow clone, the analysis above, one LLM call through a provider layer that supports multiple API keys with automatic fallback, and the validator (Fig. 1). A commit-keyed cache stores analyses, and every response carries stage timings and provider token usage.'),
  figure('fig1_architecture.png', 2.7),
  caption('Fig. 1. RepoDoc AI pipeline: deterministic analysis, public-API inventory, budgeted selection, grounded generation and runtime validation.'),

  h1('IV. Experimental Setup'),
  h2('A. Repositories'),
  body('We pinned eight public repositories (Table I), chosen for diversity before any result was seen: libraries and full-stack applications in Python and JavaScript. Four further candidates were dropped only because of API quota limits, not outcomes. Both methods saw identical repositories, modes and commits.'),
  ...tcap('I', 'Evaluated repositories and gold-fact counts'),
  tableI,
  spacer(),
  h2('B. Models and Settings'),
  body('The generator is gpt-oss-120b [8] served through the Groq API at temperature 0.3, with output capped at 3,500 tokens (the cap includes reasoning tokens). The judge is Qwen3.8-27B at temperature 0, deliberately from a different model family to reduce self-preference. Baseline and v2 were routed through the same provider layer, so the comparison isolates the evidence and prompt, not the model. v2 used a 12,000-byte budget with a 30% inventory share. Each repository, mode and method was generated once.'),
  h2('C. Metrics'),
  body('Gold facts are extracted from the full repository by code independent of the generator’s selector. *API coverage* is the share of public top-level functions and classes (JavaScript: exports and top-level declarations) in non-test source that appear as whole words in the document, in the sense of RepoDocBench Coverage [1]. *Env-var recall* and *script recall* are the shares of environment-variable names and package.json scripts that appear. *Command validity* is the share of checkable shell commands in code blocks (npm scripts, pip requirement files, python/node entry files) that exist in the repository. *Path validity* is the share of backticked file paths that exist, so one minus path validity is the invented-path rate. We also count words, headings and code blocks, and use provider-reported tokens with assumed list prices ($0.30 and $2.50 per million input and output tokens) for cost.'),
  body('For subjective quality the judge scores clarity, readability, conciseness, richness and structure from 0 to 10 for both documents, in both orders, and the two scores are averaged [1], [7]. Undefined metrics (for example, a repository with no environment variables) are excluded from that metric’s average and never scored as perfect. Results are macro-averages over repositories with 95% bootstrap confidence intervals (4,000 resamples over repositories) and win/tie/loss counts on paired differences.'),

  h1('V. Results and Discussion'),
  h2('A. Completeness and Grounding'),
  body('Table II and Fig. 2 give the objective results. API coverage and environment-variable recall improve clearly, with confidence intervals that exclude zero, and v2 was better on every repository for README API coverage (Fig. 3). Script recall is unchanged. Path and command validity move in the right direction in manual mode, but their intervals include zero, so we treat them as suggestive. In README mode the baseline already rarely invented paths. By language group (four repositories each), README API coverage rises from 23.3% to 71.9% for Python and from 15.0% to 36.9% for JavaScript, consistent with the JavaScript inventory being regex-based rather than AST-based.'),
  ...tcap('II', 'Objective results (macro-average over 8 repositories)'),
  tableII,
  spacer(),
  figure('fig2_objective_metrics.png', 3.25),
  caption('Fig. 2. Objective metrics for baseline and v2 (mean over repositories, 95% bootstrap CI).'),
  figure('fig3_per_repo.png', 3.25),
  caption('Fig. 3. Paired per-repository README API coverage.'),
  h2('B. Cost and Document Size'),
  body('v2 raises input from roughly 0.7 to 1.0 thousand tokens to about 3.5 thousand, but output tokens are unchanged (about 2.4 to 2.7 thousand) and dominate the price, so cost stays near $0.01 per document. v2 documents are shorter and plainer: README headings fall from 22.2 to 13.8 and code blocks from 7.5 to 3.5, and manual headings fall from 33.6 to 13.6 and code blocks from 13.6 to 4.1. A short latency probe was too small to support a speed claim, so we make none.'),
  h2('C. Context-Budget Sweep'),
  body('On the same four repositories at every budget, API coverage rises steeply up to about 4 KB and then plateaus (47.2%, 65.5%, 68.5% and 66.7% at 2, 4, 8 and 12 KB; Fig. 4). Extra context beyond that mostly adds tokens. Even at 2 KB, which uses about as many input tokens as the baseline, v2 reaches 47.2% against 22.6% for the baseline on these repositories. With four repositories and one run per point the exact curve is uncertain.'),
  figure('fig4_budget.png', 3.2),
  caption('Fig. 4. README API coverage versus mean input tokens, identical four repositories at each budget (bars: 95% CI).'),
  h2('D. Subjective Quality'),
  body('The judge prefers the baseline’s presentation (Table III, Fig. 5). Overall winner counts (v2/baseline/tie) are 0/4/4 for READMEs and 1/6/1 for manuals. Readability and richness differences are distinguishable (their intervals exclude zero); v2 is slightly more concise, but not significantly. This agrees with the size statistics: the baseline writes longer, heavily structured documents with many code blocks, whereas v2’s conservative prompt yields shorter, plainer text. LLM judges are known to favour longer answers [7], which would favour the baseline here.'),
  ...tcap('III', 'Judge scores (0–10, mean of both orders, n = 8)'),
  tableIII,
  spacer(),
  figure('fig5_judge.png', 3.2),
  caption('Fig. 5. Judge scores by dimension for baseline and v2.'),
  h2('E. Key Findings'),
  bullet('A names-only public-API inventory makes a single call mention far more of the real API (+35.3 pp for READMEs, +30.1 pp for manuals).'),
  bullet('Manuals become almost complete on environment variables (100% against 31.9%) and contain fewer invented paths (0.8 against 2.6 per document).'),
  bullet('Coverage saturates at roughly 4 to 8 KB of context, so more context does not help beyond that point.'),
  bullet('Cost per document is essentially unchanged, but the judge rates v2 lower on readability and richness: grounding was bought with presentation.'),
  body('A caution on interpretation: RepoDoc [1] reports 53.13% average API coverage on its own benchmark and v2 scores 54.4% for READMEs on ours. These figures are not comparable, because the repositories, languages, model, document type and gold definition all differ, and RepoDoc produces a full multi-file documentation set whereas RepoDoc AI produces a single document. The defensible claim is a large, measurable gain over a naive single-call baseline at near-identical cost, not parity with a knowledge-graph framework.'),

  h1('VI. Conclusion'),
  body('A compact public-API inventory with bounded, mode-aware evidence selection makes a single-call documentation generator substantially more complete and better grounded at essentially unchanged cost, but it produces shorter, plainer documents that a judge model rates lower on readability and richness. Future work includes a presentation-aware prompt tuned on a development set, JavaScript and TypeScript AST parsing, a retrieval-based Completeness@K with human evaluation, repeated runs on more repositories, architecture diagrams and incremental updates, the two RepoDoc capabilities most visible to users.'),

  h1('VII. Limitations'),
  bullet('Small study: eight repositories, one generation per cell and one generator model; sparse metrics (environment variables, scripts, commands) rest on four to six repositories, so their intervals are wide.'),
  bullet('API coverage rewards mentioning names that the prompt supplied, so it measures mention, not understanding; gold facts come from code that resembles the generator’s extractor, and absolute coverage is low by construction because gold sets contain every public name.'),
  bullet('A single mid-sized judge model without human validation; the 3,500-token output cap may truncate long documents, which affects the longer baseline more.'),
  bullet('Results are for one Groq-hosted model and assumed list prices; the audit mode, setup success by running commands, latency and an intermediate evidence-only ablation were not evaluated.'),

  h1('References'),
  ...[
    'D. Xu, M. Liu, X. Wang, J. Zhong and Z. Zheng, “RepoDoc: A knowledge graph-based framework to automatic documentation generation and incremental updates,” arXiv:2604.26523, 2026.',
    'Q. Luo et al., “RepoAgent: An LLM-powered open-source framework for repository-level code documentation generation,” in *Proc. 2024 Conf. Empirical Methods in Natural Language Processing: System Demonstrations*, 2024.',
    'F. Zhang et al., “RepoCoder: Repository-level code completion through iterative retrieval and generation,” arXiv:2303.12570, 2023.',
    'S. Es, J. James, L. Espinosa-Anke and S. Schockaert, “Ragas: Automated evaluation of retrieval augmented generation,” arXiv:2309.15217, 2023.',
    'X. Wang et al., “Evaluating repository-level software documentation via question answering and feature-driven development,” arXiv:2604.06793, 2026.',
    'A. Saleh et al., “The illusion of agentic complexity in README.md generation: Evaluating single-agent vs. multi-agent RAG systems,” arXiv:2606.30524, 2026.',
    'L. Zheng et al., “Judging LLM-as-a-judge with MT-Bench and Chatbot Arena,” arXiv:2306.05685, 2023.',
    'OpenAI, “gpt-oss-120b and gpt-oss-20b model card,” arXiv:2508.10925, 2025.',
  ].map((t, i) => new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 40 }, indent: { left: 360, hanging: 360 },
    children: [new TextRun({ text: `[${i + 1}]\t`, font: FONT, size: 16 }), ...runs(t, { size: 16 })], tabStops: [{ type: 'left', position: 360 }] })),
];

const pageProps = { page: { size: { width: 11906, height: 16838 }, margin: { top: 1080, bottom: 1300, left: 900, right: 900 } } };
const footer = new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 16 })] })] });

const doc = new Document({
  creator: 'RepoDoc AI project', title: 'RepoDoc AI: Grounded and Budget-Bounded Repository Documentation Generation',
  styles: { default: { document: { run: { font: FONT, size: 20 } } } },
  numbering: { config: [{ reference: 'bul', levels: [{ level: 0, format: 'bullet', text: '•', alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 360, hanging: 240 } } } }] }] },
  sections: [
    { properties: { ...pageProps, column: { count: 1 } }, footers: { default: footer }, children: front },
    { properties: { ...pageProps, type: SectionType.CONTINUOUS, column: { count: 2, space: 360, equalWidth: true } }, footers: { default: footer }, children: content },
  ],
});
Packer.toBuffer(doc).then((buf) => {
  const out = path.join(__dirname, 'RepoDocAI_Research_Paper.docx');
  fs.writeFileSync(out, buf);
  console.log('wrote', out, buf.length, 'bytes');
});
