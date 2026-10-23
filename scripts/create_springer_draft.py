"""One-off reference-inspired paper layout, using only RepoDocAI evidence."""
import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'output/pdf/RepoDocAI_Springer_Style_Draft.pdf'
DATA = json.loads((ROOT / 'research/results/offline_evidence_results.json').read_text())
CACHE = DATA['cache_microbenchmark']
for name, filename in [('TimesPaper', 'times.ttf'), ('TimesPaper-Bold', 'timesbd.ttf'), ('TimesPaper-Italic', 'timesi.ttf')]:
    pdfmetrics.registerFont(TTFont(name, f'C:/Windows/Fonts/{filename}'))
pdfmetrics.registerFontFamily('TimesPaper', normal='TimesPaper', bold='TimesPaper-Bold', italic='TimesPaper-Italic', boldItalic='TimesPaper-Bold')
BLUE = colors.HexColor('#2b5794')
styles = {
    'body': ParagraphStyle('body', fontName='TimesPaper', fontSize=11.5, leading=13.8, alignment=TA_JUSTIFY, spaceAfter=7),
    'title': ParagraphStyle('title', fontName='TimesPaper-Bold', fontSize=18, leading=21, alignment=TA_CENTER, spaceAfter=13),
    'author': ParagraphStyle('author', fontName='TimesPaper', fontSize=11.5, leading=14, alignment=TA_CENTER, spaceAfter=4),
    'meta': ParagraphStyle('meta', fontName='TimesPaper', fontSize=10.5, leading=13, alignment=TA_CENTER, spaceAfter=4),
    'abstracthead': ParagraphStyle('abstracthead', fontName='TimesPaper-Bold', fontSize=11, leading=14, alignment=TA_CENTER, spaceBefore=5, spaceAfter=5),
    'h1': ParagraphStyle('h1', fontName='TimesPaper', fontSize=14, leading=17, textColor=BLUE, spaceBefore=9, spaceAfter=6, keepWithNext=True),
    'h2': ParagraphStyle('h2', fontName='TimesPaper-Bold', fontSize=11.5, leading=14, spaceBefore=6, spaceAfter=5, keepWithNext=True),
    'caption': ParagraphStyle('caption', fontName='TimesPaper', fontSize=10.5, leading=12.5, alignment=TA_CENTER, spaceBefore=5, spaceAfter=9),
    'small': ParagraphStyle('small', fontName='TimesPaper', fontSize=10.5, leading=12.5, alignment=TA_JUSTIFY, spaceAfter=7),
    'cell': ParagraphStyle('cell', fontName='TimesPaper', fontSize=10, leading=12),
}
story, source = [], []


def p(text, style='body', raw=False):
    story.append(Paragraph(text if raw else escape(text), styles[style]))
    source.append(text)


def h(text):
    p(text, 'h1')


def sub(text):
    p(text, 'h2')


def page():
    story.append(PageBreak())


def table(rows, widths):
    cells = [[Paragraph(escape(str(c)), styles['cell']) for c in row] for row in rows]
    t = Table(cells, colWidths=widths, repeatRows=1, hAlign='CENTER')
    t.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 6), ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LINEABOVE', (0, 0), (-1, 0), .7, colors.black),
        ('LINEBELOW', (0, 0), (-1, 0), .5, colors.black),
        ('LINEBELOW', (0, -1), (-1, -1), .7, colors.black),
    ]))
    story.extend([t, Spacer(1, 5)])
    source.extend(' | '.join(map(str, row)) for row in rows)


def architecture():
    d = Drawing(465, 185)
    boxes = [
        (3, 126, 139, 45, 'React interface', 'URL, mode and feedback'),
        (163, 126, 139, 45, 'FastAPI + GitPython', 'Clone and resolve commit'),
        (323, 126, 139, 45, 'Structured analyzer', 'AST, manifests, source ranges'),
        (323, 39, 139, 45, 'Evidence selector', 'Mode ranking + byte budget'),
        (163, 39, 139, 45, 'Gemini via LangChain', 'Grounded Markdown prompt'),
        (3, 39, 139, 45, 'Docs and telemetry', 'Preview, export, timing, usage'),
    ]
    for x, y, w, ht, title, detail in boxes:
        d.add(Rect(x, y, w, ht, strokeColor=colors.HexColor('#627a97'), fillColor=colors.HexColor('#f3f6f9'), strokeWidth=.7))
        d.add(String(x+w/2, y+27, title, textAnchor='middle', fontName='TimesPaper-Bold', fontSize=10))
        d.add(String(x+w/2, y+11, detail, textAnchor='middle', fontName='TimesPaper', fontSize=8.2))
    def arrow(x1, y1, x2, y2):
        d.add(Line(x1,y1,x2,y2,strokeColor=BLUE,strokeWidth=1))
        if x1 != x2:
            sign = 1 if x2>x1 else -1
            points=[x2,y2,x2-5*sign,y2+3,x2-5*sign,y2-3]
        else:
            points=[x2,y2,x2-3,y2+5,x2+3,y2+5]
        d.add(Polygon(points,fillColor=BLUE,strokeColor=BLUE))
    for coords in [(142,148,163,148),(302,148,323,148),(392,126,392,84),(323,61,302,61),(163,61,142,61)]:
        arrow(*coords)
    d.add(String(232, 12, 'Analysis cache key: repository URL + actual commit + analyzer version', textAnchor='middle', fontName='TimesPaper-Italic', fontSize=9))
    return d


def charts():
    d=Drawing(465,190)
    # Independent scales are labeled explicitly; no quality/latency mixing.
    for left, title, labels, values, maximum, unit in [
        (10,'Evidence recovery',['Baseline','Revised'],[100*DATA['baseline_recovered']/DATA['gold_fact_occurrences'],100*DATA['improved_recovered']/DATA['gold_fact_occurrences']],100,'%'),
        (250,'Entry JavaScript size',['Eager PDF','Lazy PDF'],[720.77,321.35],800,'kB'),
    ]:
        d.add(String(left+95,175,title,textAnchor='middle',fontName='TimesPaper-Bold',fontSize=11))
        for tick in range(5):
            y=35+tick*28
            value=maximum*tick/4
            d.add(Line(left+30,y,left+190,y,strokeColor=colors.HexColor('#dddddd'),strokeWidth=.4))
            d.add(String(left+25,y-3,f'{value:g}',textAnchor='end',fontName='TimesPaper',fontSize=8))
        for i,(label,value) in enumerate(zip(labels,values)):
            x=left+53+i*77
            ht=112*value/maximum
            d.add(Rect(x,35,40,ht,fillColor=colors.HexColor('#a4afba') if i==0 else BLUE,strokeWidth=0))
            d.add(String(x+20,ht+40,f'{value:.1f}{unit}',textAnchor='middle',fontName='TimesPaper-Bold',fontSize=9))
            d.add(String(x+20,20,label,textAnchor='middle',fontName='TimesPaper',fontSize=9))
    return d


story.append(Spacer(1,64))
p('RepoDocAI: Evidence-Grounded Repository Documentation with Performance-Aware Source Selection','title')
p('Author details to be added','author')
p('Department and institution details to be added','meta')
p('Project mentor: details to be added','meta')
p('Preliminary research draft | 21 October 2026','meta')
p('Abstract','abstracthead')
p('Automated repository documentation can reduce manual effort, but the usefulness of generated text depends on the evidence supplied to the language model. RepoDocAI is a web-based system that converts a GitHub repository into a README, local setup manual or engineering audit. The initial implementation relied on filename heuristics and short source prefixes, causing important interfaces and startup commands to be excluded. This paper presents an implemented extension based on Python abstract syntax tree analysis, parsed package manifests, source-located evidence and mode-aware selection within a configurable byte budget. A commit-keyed analysis cache, stage-level telemetry and on-demand PDF export address repeated analysis work and frontend transfer size. A controlled diagnostic on three synthetic repositories and three documentation modes increases required fact occurrences in prompt evidence from 2/27 to 27/27. A separate 100-file microbenchmark records a median analysis-cache lookup of 0.154 ms compared with 27.915 ms for cold analysis and insertion. The observed frontend entry bundle decreases from 720.77 kB to 321.35 kB minified. These results demonstrate evidence recovery and stage-specific improvements, not general documentation accuracy or end-to-end generation speed. The paper explains the architecture, workflow, preliminary measurements and evaluation still required on held-out repositories.')
p('<b>Keywords:</b> automated documentation, repository analysis, large language models, abstract syntax tree, evidence selection, bounded context, caching, performance evaluation','body',True)
page()

h('1 Introduction')
p('Software repositories contain knowledge across source files, dependency manifests, configuration and entry points. New developers must connect these artifacts before they can install a project, locate an API or understand a feature. Documentation reduces that effort, but manual maintenance is difficult when source code changes frequently.')
p('Large language models make automatic documentation practical, yet fluent output alone does not establish correctness. A generator can describe an unsupported feature, omit a required startup command or recommend deployment steps that were never established from the source. These problems can originate before generation: the relevant evidence may not have reached the model.')
p('RepoDocAI addresses repository-to-documentation generation through a React interface and FastAPI backend. Users provide a GitHub URL, choose a document mode and optionally submit feedback. The system acquires source code, constructs context and requests Markdown from Gemini. The extension examined here concentrates on evidence selection and measurable engineering performance rather than model training.')
p('The study asks three questions: RQ1, can structured analysis recover facts missed by filename and prefix sampling? RQ2, how much repeated local analysis can commit-keyed caching avoid? RQ3, how do evidence budgets affect generated-document quality, latency and provider usage? The available experiments address the first question through controlled fixtures and the second through a local microbenchmark. The third requires further evaluation.')
p('The contributions are an implemented evidence pipeline, performance instrumentation and reproducible preliminary diagnostics. Python AST extraction, caching and retrieval are established techniques; this work does not claim a new knowledge-graph algorithm or state-of-the-art documentation quality.')
h('2 Related Work')
p('RepoDoc constructs a repository knowledge graph and uses structured relationships for documentation generation and maintenance [1]. It motivates studying coverage and resource use together. RepoAgent also investigates repository-level documentation [2]. Their methods and output granularity differ from the compact README and setup-manual artifacts studied here, so published percentages are not directly comparable to our measurements.')
p('RepoCoder demonstrates the relevance of cross-file retrieval in repository-level code completion [3]. Its task differs from documentation, but it motivates selecting informative repository context rather than processing isolated prefixes. RAGAS distinguishes retrieval quality from generation faithfulness [4]. Our evidence-recovery measure is a custom diagnostic, not a standard RAGAS score.')
p('SWD-Bench evaluates repository documentation through functionality-oriented questions [5], motivating downstream usefulness tests. Work comparing single-agent and multi-agent README generation examines architectural complexity and efficiency [6]. Together, these studies support a lightweight pipeline whose quality and cost are measured separately.')
page()

h('3 System Architecture')
p('The implementation separates presentation, acquisition, analysis, evidence selection and generation. The frontend handles input, document preview, feedback, history and export. The backend validates requests, obtains repository source and invokes the model. Figure 1 summarizes the revised data path.')
story.append(architecture())
p('Fig. 1. Implemented RepoDocAI architecture. The analysis cache does not eliminate cloning.','caption')
p('GitPython performs a shallow clone and the backend records its actual commit. The analyzer emits bounded evidence records. A selector constructs mode-specific context, and LangChain invokes Gemini 2.5 Flash. Responses include Markdown, repository metadata, stage timings, evidence counts, cache state and provider token counts when available. Temporary cloned source is subsequently removed.')
h('4 Methodology')
sub('4.1 Baseline Limitations')
p('The preserved baseline selected files by names such as main, app, index, server, config and routes. It collected at most five 1,500-character prefixes. The README prompt then retained only 2,000 joined snippet characters. Manual and audit templates omitted these snippets completely. File selection therefore depended on traversal order and naming rather than factual relevance.')
sub('4.2 Structured Repository Analysis')
p('The revised analyzer traverses files deterministically and excludes common generated directories and symbolic links. Inspection is bounded to 2,000 files, 128,000 bytes per inspected file and 4,000 evidence units. Python AST extraction identifies definitions, imports and common API decorators. Parsed package.json keys provide scripts and dependency facts, avoiding framework detection based only on descriptive text.')
p('Environment files contribute variable names without forwarding their values. Common Python and JavaScript environment reads are also detected. Python evidence includes source ranges and stable identifiers. JavaScript and TypeScript currently use bounded lexical excerpts; complete AST support, dynamic call resolution and a repository knowledge graph are not implemented.')
page()

sub('4.3 Mode-Aware Evidence Selection')
p('Each evidence record contains a path, source range, type, text and identifier. A deterministic rank favors API, overview and command evidence for READMEs; setup scripts, configuration and manifests for manuals; and implementation evidence for audits. The first selection pass spreads units across files, while a second pass fills remaining capacity. Selected units are packed without cutting them during selection, although extraction itself is bounded.')
p('Let E be the candidate records, S the selected records and B the byte limit. The selector enforces sum(bytes(e)) <= B for e in S. This bounds serialized evidence, not the entire prompt or exact model token count. The default evidence limit is 12,000 UTF-8 bytes, configurable from 2,000 to 24,000 bytes. Provider usage is measured separately rather than inferred from character counts.')
sub('4.4 Grounded Generation and Revision')
p('All modes now receive source evidence. The prompt requests source references for implementation claims and an explicit unknown when support is absent. Engineering findings are distinguished from optional suggestions. User feedback is passed as template data, so literal braces do not become new template variables. These measures improve the basis for grounding but do not prove a reduction in hallucinations or validate generated citations.')
sub('4.5 Caching and Runtime Improvements')
p('A thread-safe four-entry in-process LRU stores analysis by repository URL, actual cloned commit and analyzer version. Copying cached values isolates requests. A fresh clone still resolves the commit before lookup, so cache hits avoid repeated analysis but not network acquisition. The cache is neither persistent nor shared across worker processes.')
p('Blocking Git, filesystem and synchronous model work is dispatched through a synchronous FastAPI endpoint and its worker pool. Clone and model calls have timeouts. Request modes and byte budgets are validated. The frontend displays timings and usage, initializes history lazily and dynamically imports the PDF library when export is requested. Worker-pool dispatch is an architecture correction; throughput gains have not been load-tested.')
h('5 End-to-End Workflow')
p('<b>Step 1 - Input and acquisition:</b> validate the repository URL and mode, shallow-clone source and resolve the commit.<br/><b>Step 2 - Analysis:</b> retrieve immutable cached analysis or extract bounded structured evidence.<br/><b>Step 3 - Selection:</b> rank evidence for the requested artifact and enforce the byte limit.<br/><b>Step 4 - Generation:</b> request source-grounded Markdown and capture provider usage.<br/><b>Step 5 - Delivery:</b> return the document, warnings and measured telemetry; remove the temporary clone.<br/><b>Step 6 - Interaction:</b> preview, copy, download or request a fresh revision through the interface.','body',True)
page()

h('6 Evaluation Framework and Preliminary Results')
p('The offline diagnostic creates three synthetic FastAPI repositories with 0, 200 and 500 padding lines before an endpoint. Each repository also contains a package start script. The endpoint path, function name and script command form three gold facts. Their literal presence in prompt evidence is checked across three document modes, yielding 27 dependent fact occurrences.')
p('The revised selector uses a 2,000-byte cap. The baseline retains its original 2,000-character README snippet cap and absent manual/audit snippet context. This tests actual baseline behavior rather than matched provider-token budgets. The fixtures intentionally expose known failure modes and are not a representative repository benchmark.')
p('Table 1. Recorded diagnostic and production-build observations.','caption')
table([
    ['Measurement','Baseline / cold','Revised / warm'],
    ['Facts present in prompt evidence','2/27 (7.4%)','27/27 (100%)'],
    ['Local analysis stage, median','27.915 ms','0.154 ms'],
    ['Entry JavaScript, minified','720.77 kB','321.35 kB'],
    ['Entry JavaScript, gzip','228.76 kB','99.29 kB'],
], [221,122,122])
story.append(charts())
p('Fig. 2. Measured evidence recovery (left) and entry-bundle size (right). The plots use different units.','caption')
p('Evidence recovery increases by 92.6 percentage points in these constructed cases; this is not generated-document accuracy. The cache experiment uses 100 synthetic Python files and 20 cold/warm pairs. Cold time includes analysis and insertion; warm time is copied lookup. The approximately 99.45% local-stage reduction excludes cloning, network and model calls. No independent-sample significance claim is made.')
p('The observed minified entry bundle decreases by 55.4%, and gzip size by 56.6%. The 399.16 kB minified PDF-export module is deferred rather than removed. The earlier build already included telemetry but retained eager PDF loading. These sizes do not establish browser load-time gains. Eight backend tests, frontend build and lint pass. Both live synthetic smoke attempts were rejected with API_KEY_INVALID; no live quality, token or generation-latency comparison is available.')
page()

h('7 Challenges and Limitations')
p('The primary limitation is external validity. Three synthetic repositories and repeated mode cases cannot establish performance on diverse real projects. Literal fact presence indicates evidence availability, not whether a generated claim is correct or a setup command executes. Baseline and revised prompts also differ in more than evidence structure, preventing causal attribution without ablations.')
p('Language coverage is incomplete. Python route extraction is syntactic and may miss aliases, router prefixes and dynamic composition. JavaScript and TypeScript analysis is lexical. Large files and long source units are bounded, and generated citations are requested rather than independently checked. Excluding environment-file values is not comprehensive hard-coded-secret detection.')
p('The cache measures a local opportunity to avoid repeated work. It does not remove cloning, persist across restarts or share data across processes. Cold structural analysis may cost more because it performs additional work. A clone timeout does not bound download size. Thread-pool execution does not establish production throughput or resource isolation.')
sub('7.1 Evaluation Required for Stronger Claims')
p('A full study should pin commits and split development and held-out repositories. Human reviewers should annotate required facts and APIs before viewing outputs. Factual precision should be paired with coverage to avoid rewarding empty documents. Isolated setup execution and documentation-only question answering should test usefulness. Existing READMEs must not be treated as unquestioned ground truth.')
p('Compare the frozen baseline, matched-budget simple selection, structured evidence and structured-plus-ranked evidence. Keep model and output settings fixed for matched comparisons, tune only on development data and retain failures. Report repeated, interleaved runs with paired repository-level confidence intervals. Actual provider-token budgets and cold/warm timings should remain separate.')
h('8 Conclusion')
p('RepoDocAI extends a working repository documentation generator with structured Python evidence, parsed package scripts, mode-specific selection, immutable-commit analysis caching and measured telemetry. The controlled diagnostic demonstrates recovery of facts missed by source-prefix sampling. The cache microbenchmark and frontend builds show stage-specific savings. These are reproducible preliminary findings, while documentation accuracy, executable setup success, model token efficiency and end-to-end speed remain open evaluation questions.')
h('9 Future Work')
p('Future work includes JavaScript/TypeScript AST parsing, broader dependency resolution, evidence-support verification for citations and automated comparison of documentation against source changes. A held-out benchmark should test quality-cost tradeoffs and selection budgets. Concurrent request testing and resource bounds are needed before production-scale performance claims. A valid provider key is required to resume live generation experiments.')
page()

h('Declarations')
p('<b>Funding:</b> Funding information has not been supplied for this draft.<br/><b>Conflict of interest:</b> An author declaration has not yet been supplied.<br/><b>Author contributions:</b> Author names, roles, affiliation and mentor details remain to be completed.<br/><b>Data availability:</b> The project workspace contains synthetic fixture generation code and raw offline measurements. Public release has not been established.<br/><b>Code availability:</b> The implementation and baseline snapshots are stored in the local project; no public artifact URL is asserted.','body',True)
h('References')
references = [
    '[1] Xu, D., Liu, M., Wang, X., Zhong, J., Zheng, Z.: RepoDoc: A Knowledge Graph-Based Framework to Automatic Documentation Generation and Incremental Updates. arXiv:2604.26523 (2026). https://arxiv.org/abs/2604.26523',
    '[2] Luo, Q., et al.: RepoAgent: An LLM-Powered Open-Source Framework for Repository-level Code Documentation Generation. In: Proceedings of the 2024 Conference on Empirical Methods in Natural Language Processing: System Demonstrations (2024). https://aclanthology.org/2024.emnlp-demo.46/',
    '[3] Zhang, F., et al.: RepoCoder: Repository-Level Code Completion Through Iterative Retrieval and Generation. arXiv:2303.12570 (2023). https://arxiv.org/abs/2303.12570',
    '[4] Es, S., James, J., Espinosa-Anke, L., Schockaert, S.: RAGAS: Automated Evaluation of Retrieval Augmented Generation. arXiv:2309.15217 (2023). https://arxiv.org/abs/2309.15217',
    '[5] Wang, X., Hu, R., Gao, C., Gao, P., Peng, C.: Evaluating Repository-level Software Documentation via Question Answering and Feature-Driven Development. arXiv:2604.06793 (2026). https://arxiv.org/abs/2604.06793',
    '[6] Saleh, A., et al.: The Illusion of Agentic Complexity in README.md Generation: Evaluating Single-Agent vs. Multi-Agent RAG Systems. arXiv:2606.30524 (2026). https://arxiv.org/abs/2606.30524',
]
for ref in references:
    p(ref, 'small')
h('Reproducibility Note')
p('Offline measurements: research/results/offline_evidence_results.json. Build observations: research/results/frontend_bundle_results.json. Live-attempt record: research/results/live_smoke_results.json. Benchmark: scripts/benchmark_evidence.py. Backend tests: backend/tests/test_pipeline.py. The document is a reference-inspired preliminary draft and does not claim publisher certification or acceptance.','small')


def footer(canvas, doc):
    canvas.setFont('TimesPaper', 10)
    canvas.drawCentredString(297.64, 29, str(doc.page))


OUTPUT.parent.mkdir(parents=True, exist_ok=True)
SimpleDocTemplate(str(OUTPUT), pagesize=(595.28,841.89), leftMargin=64,rightMargin=64,
                  topMargin=53,bottomMargin=48,title='RepoDocAI: Evidence-Grounded Repository Documentation',
                  author='Author details pending', subject='Preliminary research draft').build(story,onFirstPage=footer,onLaterPages=footer)
(ROOT / 'research/PAPER_SPRINGER_STYLE_DRAFT.md').write_text('\n\n'.join(source),encoding='utf-8')
print(OUTPUT)
