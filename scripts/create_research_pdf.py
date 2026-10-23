"""Build a preliminary paper from the recorded offline measurements."""
import json
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak

ROOT = Path(__file__).resolve().parents[1]
result = json.loads((ROOT / 'research/results/offline_evidence_results.json').read_text())
cache = result['cache_microbenchmark']
styles = getSampleStyleSheet()
styles['BodyText'].fontSize, styles['BodyText'].leading, styles['BodyText'].spaceAfter = 10, 15, 10
styles['Heading1'].fontSize, styles['Heading1'].leading = 16, 21
styles['Heading1'].textColor = colors.HexColor('#17324d')
styles.add(ParagraphStyle(name='PaperTitle', fontName='Helvetica-Bold', fontSize=23, leading=28, spaceAfter=18, textColor=colors.HexColor('#17324d')))
styles.add(ParagraphStyle(name='SmallText', fontSize=8, leading=12, spaceAfter=9, textColor=colors.HexColor('#506277')))
styles.add(ParagraphStyle(name='TableText', fontSize=9, leading=12))
story, markdown = [], []


def text(value, style='BodyText'):
    story.append(Paragraph(escape(value), styles[style]))
    markdown.append(value)


def heading(value):
    text(value, 'Heading1')


def table(rows):
    cells = [[Paragraph(escape(str(c)), styles['TableText']) for c in row] for row in rows]
    item = Table(cells, colWidths=[174, 156, 156], repeatRows=1)
    item.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e9f0f6')),
                             ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                             ('TOPPADDING', (0, 0), (-1, -1), 10),
                             ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
                             ('LINEBELOW', (0, 0), (-1, -1), .3, colors.HexColor('#d7e0e8'))]))
    story.extend([item, Spacer(1, 12)])
    markdown.extend(' | '.join(map(str, row)) for row in rows)


text('RepoDocAI: Structured Evidence Selection for Repository Documentation', 'PaperTitle')
text('Implementation report and preliminary research manuscript | 21 October 2026\nDraft for mentor review. Authors and affiliation to be added.', 'SmallText')
heading('Abstract')
text('Language models can generate fluent repository documentation while omitting important source facts. We extend an existing React/FastAPI/Gemini generator with Python abstract syntax tree analysis, parsed package scripts, source-located evidence, mode-aware byte-bounded selection, commit-keyed analysis caching and stage telemetry. An offline diagnostic compares the frozen baseline with the revised evidence pipeline on three synthetic repositories and three documentation modes. Required fact occurrences present in prompt evidence increase from 2/27 to 27/27. This measures evidence availability, not generated-document correctness. A separate 100-file local microbenchmark measures cached analysis lookup, excluding cloning and generation. On-demand PDF export reduces the production entry JavaScript bundle. Eight backend regression tests and frontend build/lint checks pass. Broader claims about factual accuracy, setup success, token savings and end-to-end generation speed require a held-out repository evaluation.')
heading('1. Motivation and questions')
text('A useful documentation generator must find repository facts, provide relevant source context and generate instructions a developer can use. Each stage needs its own measurement. Better evidence does not guarantee a correct document; a faster cached stage does not establish faster cold generation.')
text('RQ1: Can structural evidence recover facts missed by filename and source-prefix sampling? RQ2: How much repeated local analysis can an immutable-commit cache avoid? RQ3: What tradeoffs exist between context budget, practical documentation quality and provider usage? This report gives a controlled diagnostic for RQ1 and a local stage measurement for RQ2. RQ3 remains open.')
text('Keywords: repository documentation; AST; source evidence; bounded context; caching; reproducibility.', 'SmallText')

story.append(PageBreak())
heading('2. Related work')
text('RepoDoc uses a repository knowledge graph for documentation generation and maintenance [1]. It motivates evaluating coverage and efficiency together, but our implementation does not reproduce its graph clustering or semantic change propagation. RepoAgent provides a repository-level documentation reference [2]; its different output granularity must be considered before direct comparisons.')
text('RepoCoder motivates cross-file retrieval [3], although its task is code completion. RAGAS distinguishes retrieval quality from generation faithfulness [4]; our diagnostic is not an official RAGAS metric. SWD-Bench motivates functionality-oriented documentation questions [5]. Research on README agent complexity motivates testing lightweight designs before adding expensive orchestration [6].')
text('AST extraction, caching and evidence selection are established techniques. This draft presents an engineering extension and preliminary diagnostic, not a claim of a new knowledge-graph algorithm or state-of-the-art performance.')
heading('3. Baseline and revised method')
text('The frozen baseline shallow-clones a repository, detects frameworks using substrings and samples files named main/app/index/server/config/routes. It collects five 1,500-character file prefixes. The README prompt retains only 2,000 joined snippet characters, while manual and audit prompts omit source snippets. A Gemini 2.5 Flash call generates Markdown.')
text('The revised pipeline deterministically inventories bounded files; parses Python definitions, imports and route decorators; and reads package.json script/dependency keys. Evidence records retain source path, line range, type and stable identifier. Environment files contribute names only. JavaScript/TypeScript support remains bounded lexical excerpting, not full AST or call-graph analysis.')
text('Mode-aware priorities select setup evidence for manuals and implementation evidence for audits. A first pass spreads evidence across files; a second fills the remaining budget. All modes receive evidence and instructions to cite source ranges, distinguish unknowns and avoid unsupported claims. The configurable default is 12,000 UTF-8 bytes, not exact tokens. Actual provider input/output token counts are recorded separately.')
text('A four-entry thread-safe in-process LRU caches analysis by URL, actual cloned commit and analyzer version. A fresh clone still resolves HEAD before lookup, so acquisition latency remains. Blocking Git/filesystem/model work runs through a synchronous FastAPI endpoint and its worker pool. Generated citations and command correctness are not automatically verified.')

story.append(PageBreak())
heading('4. Evaluation design')
text('The offline diagnostic creates three synthetic FastAPI repositories with 0, 200 and 500 padding lines before an API. Each also contains a package start script. Gold facts are the endpoint path, function name and script command. We check literal fact presence in prompt evidence across README, manual and audit modes: 27 fact occurrences in nine dependent cases.')
text('The revised selector uses a 2,000-byte cap; the old README uses its original 2,000-character cap, and the old manual/audit source contexts are empty. This compares actual deployment behavior, not matched provider-token budgets. The small fixtures deliberately isolate known failure modes and are not representative real-repository samples.')
heading('5. Preliminary results')
table([
    ['Diagnostic', 'Frozen baseline', 'Revised pipeline'],
    ['Facts in prompt evidence', '2 / 27 (7.4%)', '27 / 27 (100%)'],
    ['Manual/audit source context', 'Absent', 'Selected evidence supplied'],
    ['Entry JavaScript, minified', '720.77 kB', '321.35 kB'],
    ['Entry JavaScript, gzip', '228.76 kB', '99.29 kB'],
])
text('The constructed evidence diagnostic improves by 92.6 percentage points. This is not a documentation-accuracy gain: no generated claims are scored. The facts recur across modes, so independent-sample significance testing would be misleading.')
text(f"A 100-file local fixture was measured over 20 cold/warm pairs. Median cold analysis plus insertion was {cache['cold_median_ms']:.3f} ms; warm copied lookup was {cache['warm_median_ms']:.3f} ms. The observed stage reduction was {(1-cache['warm_median_ms']/cache['cold_median_ms'])*100:.2f}%. This excludes cloning, model generation and network activity; it is not an end-to-end speedup.")
text('The entry bundle decreases by 55.4% minified and 56.6% gzip in the observed production builds. A 399.16 kB minified PDF-export module is deferred until needed, not eliminated. Other lazy export dependencies can also download later. These artifact sizes do not establish measured browser load-time improvements.')
text('Verification: eight backend regression tests pass, covering late API recovery, manifest precision, byte limits, feedback braces, parser warnings, cache invalidation/copy isolation, mocked provider usage and mocked API integration. Frontend production build and ESLint checks pass. Mocked tests do not validate remote Git acquisition or generated-document quality.')

story.append(PageBreak())
heading('6. Live compatibility check')
live_path = ROOT / 'research/results/live_smoke_results.json'
if live_path.exists():
    for record in json.loads(live_path.read_text()):
        metrics = record.get('metrics', {})
        reason = ' Provider rejected the configured API key as invalid.' if 'API_KEY_INVALID' in record.get('error', '') else ''
        text(f"Synthetic {record['method']} manual call: {'completed' if record.get('success') else 'failed'}; elapsed {record['elapsed_ms']/1000:.2f} s. Input tokens: {metrics.get('input_tokens')}; output tokens: {metrics.get('output_tokens')}.{reason} One attempt per condition is a compatibility check, not a reliable performance comparison. Failure elapsed time is not generation latency.")
else:
    text('Live smoke results were unavailable when this draft was built. Offline findings do not depend on provider access. Provider failures or unavailable credentials must not be replaced with fabricated generation metrics.')
heading('7. Full evaluation still required')
text('Use separate development and held-out repositories with pinned commits. Independently annotate required facts, API inventories, setup tasks and documentation questions before inspecting generated outputs. Existing READMEs can be stale and must not be treated as unquestioned ground truth.')
text('Primary metrics should be factual precision (supported atomic claims divided by factual claims), required-fact coverage, isolated setup success and documentation-only QA accuracy. Pair precision with coverage to avoid rewarding empty outputs. Track stage timings, total provider usage and failures. Missing or undefined metrics must remain unavailable, not zero or perfect.')
text('Compare frozen baseline, matched-budget simple selection, structured evidence and structured evidence plus ranking. Hold model, output cap and generation settings fixed for matched comparisons. Tune on development data only. Repeat and interleave generation, retain failures and aggregate paired repository-level changes with confidence intervals. Separate cold runs, analysis-cache hits and any future output cache.')
heading('8. Threats to validity')
text('Synthetic fixtures cannot establish general factual accuracy. Command presence does not prove successful execution. Python route detection is syntactic and may miss prefixes, aliases or dynamic composition; JavaScript/TypeScript parsing is lexical and bounded. Large files and long functions may be incompletely represented. Source citations are requested, not semantically verified. The prompt cannot guarantee hallucination prevention.')
text('The baseline and revised prompts differ in several ways and do not use matched provider-token budgets. Model alias updates, network conditions and stochastic output affect reproducibility. Cached-stage savings are machine-specific. Cold structured extraction can cost more because it does more work. The cache is per process, not persistent or shared. Clone timeout does not cap clone size. Environment values are excluded, but general hard-coded-secret detection is not implemented.')

story.append(PageBreak())
heading('9. Conclusion')
text('RepoDocAI now supplies structured source evidence to every documentation mode and exposes stage timings and provider token usage. Controlled fixtures demonstrate recovery of facts missed by source-prefix sampling. A local microbenchmark and production builds show stage-specific savings. These preliminary findings justify further evaluation; generated-document accuracy, executable setup quality, token efficiency and end-to-end speed remain open measurements.')
heading('References')
refs = [
    '[1] Dong Xu et al. (2026). RepoDoc: A Knowledge Graph-Based Framework to Automatic Documentation Generation and Incremental Updates. https://arxiv.org/abs/2604.26523',
    '[2] Qinyu Luo et al. (2024). RepoAgent: An LLM-Powered Open-Source Framework for Repository-level Code Documentation Generation. EMNLP System Demonstrations. https://aclanthology.org/2024.emnlp-demo.46/',
    '[3] Fengji Zhang et al. (2023). RepoCoder: Repository-Level Code Completion Through Iterative Retrieval and Generation. https://arxiv.org/abs/2303.12570',
    '[4] Shahul Es et al. (2023). RAGAS: Automated Evaluation of Retrieval Augmented Generation. https://arxiv.org/abs/2309.15217',
    '[5] Xinchen Wang et al. (2026). Evaluating Repository-level Software Documentation via Question Answering and Feature-Driven Development. https://arxiv.org/abs/2604.06793',
    '[6] Abu Saleh et al. (2026). The Illusion of Agentic Complexity in README.md Generation: Evaluating Single-Agent vs. Multi-Agent RAG Systems. https://arxiv.org/abs/2606.30524',
]
for ref in refs:
    text(ref, 'SmallText')
heading('Reproducibility artifacts')
text('Baseline: research/baseline. Diagnostic: scripts/benchmark_evidence.py. Raw data: research/results/offline_evidence_results.json. Live smoke: scripts/live_smoke.py. Tests: backend/tests/test_pipeline.py. Paper builder: scripts/create_research_pdf.py. All paths are relative to the project root.', 'SmallText')


def footer(canvas, doc):
    canvas.setStrokeColor(colors.HexColor('#d7e0e8'))
    canvas.line(54, 43, 540, 43)
    canvas.setFont('Helvetica', 8)
    canvas.setFillColor(colors.HexColor('#506277'))
    canvas.drawString(54, 30, 'RepoDocAI | Preliminary research draft | 21 October 2026')
    canvas.drawRightString(540, 30, str(doc.page))


output = ROOT / 'output/pdf/RepoDocAI_Research_Draft.pdf'
output.parent.mkdir(parents=True, exist_ok=True)
SimpleDocTemplate(str(output), pagesize=(594, 842), leftMargin=54, rightMargin=54, topMargin=48,
                  bottomMargin=58, title='RepoDocAI Research Draft', author='RepoDocAI Project Team').build(story, onFirstPage=footer, onLaterPages=footer)
(ROOT / 'research/PAPER_DRAFT.md').write_text('\n\n'.join(markdown), encoding='utf-8')
print(output)
