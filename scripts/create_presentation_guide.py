from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output' / 'documents'
OUT.mkdir(parents=True, exist_ok=True)
doc = Document()
sec = doc.sections[0]
sec.top_margin = sec.bottom_margin = Inches(.65)
sec.left_margin = sec.right_margin = Inches(.75)
sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)
normal = doc.styles['Normal']
normal.font.name, normal.font.size = 'Calibri', Pt(11)
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.08
for name, size in [('Title', 25), ('Heading 1', 17), ('Heading 2', 12)]:
    s = doc.styles[name]
    s.font.name, s.font.size, s.font.color.rgb = 'Calibri', Pt(size), RGBColor(0,0,0)
    s.paragraph_format.space_before = Pt(12)
    s.paragraph_format.space_after = Pt(6)

def p(text, style=None):
    return doc.add_paragraph(text, style)

def label(title, text):
    para = doc.add_paragraph()
    para.add_run(title + ' ').bold = True
    para.add_run(text)

def slide(num, title, bullets, notes, visual, source):
    doc.add_heading(f'Slide {num}  {title}', 1)
    doc.add_heading('Put on the slide', 2)
    for b in bullets:
        p(b, 'List Bullet')
    doc.add_heading('What to explain', 2)
    p(notes)
    label('Suggested visual', visual)
    label('Evidence', source)

doc.add_heading('RepoDocAI presentation guide', 0)
p('Slide content and speaker notes', 'Subtitle')
p('Use this guide for a 12 to 15 minute project presentation. Copy the short bullets into PowerPoint and use the explanations as your speaking notes. The project turns a GitHub repository into a README, user manual, or recommendations using repository analysis and Gemini.')
p('Our main improvement is the pipeline around the model: we extract more useful source facts, supply evidence in every mode, reuse analysis for unchanged commits, and make execution measurable. Saved experiments demonstrate source evidence recovery, analysis cache speed, and initial bundle size improvements. Generated documentation quality still needs independent evaluation.')
slide(1, 'Project overview', [
    'RepoDocAI generates documentation from a GitHub repository.',
    'Three modes: README, user manual, and recommendations.',
    'React frontend, FastAPI backend, GitPython, LangChain, and Gemini 2.5 Flash.'
], '“We built a tool that reads a repository and produces documentation for different needs. A README gives a project overview, a manual explains setup and use, and recommendations provide evidence-backed findings and optional suggestions. We improved how the tool collects and passes repository information to the model.”',
'Show the input URL, the three mode buttons, and one generated result.', 'backend/app/main.py; backend/app/services/ai_service.py; frontend/src/App.jsx')
slide(2, 'Why the original pipeline needed improvement', [
    'Filename heuristics and short file prefixes could miss important code.',
    'Manual and recommendations prompts omitted collected source snippets.',
    'Repeated requests reanalyzed the same source; performance was not measured.'
], '“The original scanner sampled up to five snippets from the first 1,500 characters of selected files. The prompt further cut the joined snippets to 2,000 characters. A route lower in a file could disappear. Also, the manual and recommendations templates did not receive those snippets at all. The model could therefore lack the facts it needed.”',
'Draw a long source file and mark a route below the sampled prefix.', 'research/baseline/git_service.py; research/baseline/ai_service.py')

doc.add_page_break()
slide(3, 'The improved workflow', [
    'URL and mode → shallow clone → commit identification.',
    'Analysis cache → bounded structured scan when needed.',
    'Mode-aware evidence selection → grounded prompt → Gemini → Markdown and metrics.'
], '“Each request still clones the repository to identify its current commit. If the same repository and commit are already cached, we reuse its analysis. Otherwise, we scan it. We rank evidence for the requested mode, fit it within a byte budget, then generate documentation. The response contains the commit, timings, token usage when available, and cache status.”',
'Use the bullet sequence as a left-to-right architecture diagram.', 'backend/app/main.py; backend/app/services/git_service.py; backend/app/services/ai_service.py')
slide(4, 'Better repository understanding', [
    'Python AST extracts functions, classes, imports, and common route decorators.',
    'package.json parsing extracts script commands and dependency keys.',
    'Evidence includes file paths and line ranges; environment names are collected.'
], '“AST means Abstract Syntax Tree: it reads Python syntax instead of guessing only from filenames. A function or common API route can be found below irrelevant comments, provided the file is within scan limits. Dependency keys also distinguish an installed React dependency from a casual mention of React. Environment files contribute variable names without forwarding their values. JavaScript and TypeScript use lexical excerpts, not AST parsing.”',
'Example: @app.get("/inventory") and list_inventory become a source-located API evidence unit.', 'backend/app/services/git_service.py; backend/tests/test_pipeline.py')

doc.add_page_break()
slide(5, 'More relevant evidence in every mode', [
    'README prioritizes overview, routes, commands, and manifests.',
    'Manual prioritizes commands, configuration, and dependencies.',
    'Recommendations prioritizes APIs and source; selection encourages file diversity.',
    'Default evidence budget is 12,000 UTF-8 bytes; configurable from 2,000 to 24,000.'
], '“Each mode needs different facts. Setup instructions need launch commands and dependencies, whereas recommendations need implementation evidence. Our selector ranks evidence types and first tries to include different files. It packs whole evidence blocks into a UTF-8 byte budget. This budget controls the evidence section, not the entire prompt, and bytes are not model tokens.”',
'Show three columns of evidence priorities and one shared budget indicator.', 'backend/app/services/git_service.py select_evidence; backend/app/schemas.py')
slide(6, 'Grounding and safer prompt handling', [
    'All three modes receive repository evidence.',
    'Prompt requests source references and explicit unknowns.',
    'Feedback is passed as template data, including literal braces.',
    'Quality status remains not_evaluated until independently assessed.'
], '“We ask the model to cite source paths and line ranges and say when a fact is not established. This should help a reviewer inspect claims, but asking for citations does not prove that the citations are correct. We also fixed a template issue: braces in user feedback are handled as data. The model is unchanged; we did not train or fine-tune it.”',
'Show an evidence block and the corresponding requested source reference.', 'backend/app/services/ai_service.py; backend/app/main.py; backend/tests/test_pipeline.py')

doc.add_page_break()
slide(7, 'Measured improvement in evidence recovery', [
    'Constructed diagnostic: 3 fixtures × 3 modes × 3 fact occurrences = 27.',
    'Baseline recovered 2/27 facts in evidence; improved pipeline recovered 27/27.',
    'Recovery rose from 7.41% to 100%, a gain of 92.59 percentage points.',
    'This measures prompt evidence availability, not generated-document accuracy.'
], '“We checked whether the evidence contained a route, its function name, and a startup command. The three fixtures placed the route after zero, 200, or 500 padding lines. Across the three modes, the baseline recovered two fact occurrences and the improved method recovered all 27. These reuse the same three facts, so they are not 27 independent facts or repositories. The test uses substring presence and no model outputs; it demonstrates the particular prefix and missing-context fixes.”',
'Bar chart: baseline 7.41%, improved 100%. Title it Synthetic evidence recovery.', 'research/results/offline_evidence_results.json; scripts/benchmark_evidence.py')
slide(8, 'Measured improvement in repeated analysis', [
    'Four-entry, process-local LRU analysis cache keyed by URL, commit, and analyzer version.',
    'Saved 100-file test, 20 cold and 20 warm observations.',
    'Median analysis-stage time: 27.915 ms cold → 0.154 ms warm.',
    'About 181.6× faster for this stage, or 99.45% less time.'
], '“A cache hit reuses the analysis rather than rescanning unchanged source. The benchmark compares a miss and a hit within the improved implementation; it is not an old-version versus new-version end-to-end comparison. It excludes cloning, network time, and model generation. Cloning still happens and generated output is not cached. Therefore, we cannot claim that the entire application is 181 times faster.”',
'Two bars for cold and warm analysis medians with the milliseconds shown.', 'research/results/offline_evidence_results.json cache_microbenchmark; git_service.py cached_analysis')

doc.add_page_break()
slide(9, 'Measured improvement in initial frontend bundle', [
    'PDF export library loads on demand when PDF export is requested.',
    'Minified entry: 720.77 kB → 321.35 kB, down 55.42%.',
    'Gzip entry: 228.76 kB → 99.29 kB, down 56.60%.',
    'About 399.16 kB of minified jsPDF code is deferred.'
], '“Previously, PDF code was imported eagerly. We now use a dynamic import when the user exports a PDF, which reduces the initial entry artifact. The library remains part of the application and is fetched when needed. These are build-size observations, not measured browser load times. The comparison baseline already includes the performance panel, so the key difference here is eager versus deferred PDF loading.”',
'Paired bars for minified entry and gzip entry, each with before and after values.', 'research/results/frontend_bundle_results.json; frontend/src/App.jsx exportPDF')
slide(10, 'Reliability and observability improvements', [
    'Blocking clone, scan, and model work runs through FastAPI worker-pool dispatch.',
    'Clone timeout 60 seconds; configured model timeout 90 seconds.',
    'Mode, feedback length, URL shape, and context budget are validated.',
    'Response exposes run ID, commit, stage timings, evidence counts, tokens, and cache state.'
], '“The earlier async endpoint performed synchronous work. The revised synchronous endpoint lets FastAPI dispatch that work through its worker pool, avoiding direct event-loop blocking. This is an architectural improvement; concurrency throughput has not been benchmarked. Timings and provider usage make future measurements possible. If the provider does not return token counts, the application reports them as unavailable rather than inventing estimates.”',
'Show the performance panel and identify total time, model time, context bytes, and cache state.', 'backend/app/main.py; backend/app/schemas.py; backend/app/services/ai_service.py; frontend/src/App.jsx')

doc.add_page_break()
slide(11, 'Verification and current limits', [
    'Recorded verification: 8 backend tests passed; frontend lint and build passed.',
    'Tests cover late routes, secret-value exclusion in fixtures, budgets, cache, and validation.',
    'Two saved live generation attempts failed with API_KEY_INVALID.',
    'No successful live baseline-versus-improved quality comparison is established.'
], '“The implementation notes record passing local checks. The automated tests include mocked provider and API behavior, which verify plumbing rather than real model quality. Both saved live attempts, one baseline and one improved, were rejected because of an invalid API key. Their elapsed times are failure timings and cannot be used as successful generation latency results. These records do not establish the deployed service’s current credentials or deployment state.”',
'Show three verification labels: offline diagnostics, automated checks, live evaluation pending.', 'research/IMPLEMENTATION_NOTES.md; backend/tests/test_pipeline.py; research/results/live_smoke_results.json')
slide(12, 'What we can claim and what needs evaluation', [
    'Measured: synthetic evidence recovery, warm analysis time, and initial entry size.',
    'Implemented: grounding prompts, validation, worker dispatch, telemetry, and bounded scanning.',
    'Pending: factual precision, setup success, citation support, full latency, cost, and throughput.'
], '“An implemented mechanism and a measured outcome are different. Better context creates a reasonable basis for better documentation, but we must check actual outputs before claiming improved factual accuracy or fewer hallucinations. Similarly, worker dispatch enables more appropriate request handling, but does not establish a throughput gain. Keep the quality results pending until a source-verified evaluation is complete.”',
'Use three headings: measured, implemented, pending. Keep each claim in its correct category.', 'research/IMPLEMENTATION_NOTES.md; saved JSON results; backend source')

doc.add_page_break()
slide(13, 'Next evaluation steps', [
    'Use valid provider credentials and pin repository commits.',
    'Compare the frozen baseline and improved pipeline on held-out repositories.',
    'Keep model settings and comparison budgets controlled; retain failures.',
    'Score facts, setup tasks, QA, citations, total latency, and actual provider usage.'
], '“We need to generate real documents for both methods and check them against the full source. We should distinguish the practical upgrade comparison from a matched-token-budget experiment, because more context itself can help. Human-verified checklists can assess factual precision and coverage. Setup execution and documentation QA assess usefulness. Repeated runs should report variation, and concurrency requires its own load test.”',
'Show evaluation flow: pinned source → paired outputs → independent scoring → quality and efficiency plots.', 'research/PROJECT_ANALYSIS_AND_EXPERIMENT_PLAN.md sections 6 to 8')
slide(14, 'Our contribution', [
    'Replaced fragile prefix sampling with bounded structured evidence extraction.',
    'Added mode-aware context and source-grounding instructions.',
    'Reduced repeated analysis work and the initial frontend entry size.',
    'Made future quality and efficiency evaluation measurable.'
], '“Our contribution is improving the repository-to-documentation pipeline around an existing model. The saved results show better recovery of selected source facts, much faster cached analysis in a local fixture, and a smaller initial bundle. The next milestone is demonstrating how those changes affect generated documentation quality and real user task success.”',
'Finish with the three measured outcomes and one next milestone.', 'research/IMPLEMENTATION_NOTES.md; research/results/*.json')

doc.add_page_break()
doc.add_heading('Performance figures to remember', 0)
p('Use these labels exactly when presenting the numbers. All figures below are calculated from saved project observations; they are not measurements rerun for this guide.')
rows = [
    ['Metric', 'Before or cold', 'After or warm', 'Meaning'],
    ['Synthetic evidence recovery', '2/27 = 7.41%', '27/27 = 100%', '+92.59 percentage points'],
    ['Analysis median', '27.915 ms', '0.154 ms', '99.45% lower; about 181.6× faster'],
    ['Minified entry size', '720.77 kB', '321.35 kB', '55.42% smaller'],
    ['Gzip entry size', '228.76 kB', '99.29 kB', '56.60% smaller'],
]
t = doc.add_table(rows=0, cols=4)
t.autofit = False
widths = [1.85, 1.25, 1.25, 2.15]
for ri, row in enumerate(rows):
    cells = t.add_row().cells
    for i, text in enumerate(row):
        cells[i].width = Inches(widths[i])
        cells[i].text = text
        tcPr = cells[i]._tc.get_or_add_tcPr()
        shade = OxmlElement('w:shd')
        shade.set(qn('w:fill'), 'DCE6F1' if ri == 0 else ('F3F5F7' if ri % 2 == 0 else 'FFFFFF'))
        tcPr.append(shade)
        borders = OxmlElement('w:tcBorders')
        for side in ['top','left','bottom','right']:
            el = OxmlElement('w:'+side)
            el.set(qn('w:val'), 'single'); el.set(qn('w:sz'), '4'); el.set(qn('w:color'), 'D9D9D9')
            borders.append(el)
        tcPr.append(borders)
        for para in cells[i].paragraphs:
            para.paragraph_format.space_before = Pt(6)
            para.paragraph_format.space_after = Pt(6)
            for run in para.runs:
                run.font.size = Pt(10)
                run.bold = ri == 0
doc.add_heading('How the calculations work', 1)
p('Reduction percentage = (before − after) ÷ before × 100. Speedup = cold time ÷ warm time. Recovery percentage = recovered fact occurrences ÷ total expected fact occurrences × 100. A change from 7.41% to 100% is 92.59 percentage points.')
doc.add_heading('Parameters and metrics are different', 1)
p('Parameters are settings we choose: the evidence byte budget, evidence priorities, scan bounds, cache capacity, model temperature 0.3, and maximum output of 4,096 tokens. Metrics are outcomes we measure: fact recovery, stage time, bundle size, provider token usage, and eventually document accuracy. A larger context budget is a configuration change, not proof of better performance.')
doc.add_heading('Scope of the implementation', 1)
p('The scan is limited to 2,000 inventoried files, 128,000 bytes per readable file, and 4,000 evidence units. Python structure is parsed; JS and TS source evidence is limited lexical sampling. The cache holds four analyses per process and does not persist across restarts. No vector database, full call graph, model training, output cache, or incremental documentation update was added.')

doc.add_page_break()
doc.add_heading('Questions you may be asked', 0)
qas = [
('Did accuracy improve to 100 percent', 'No. The 100% result is recovery of 27 repeated fact occurrences in evidence across constructed fixtures and modes. It does not score generated documentation.'),
('Is the application 181 times faster', 'No. About 181.6× refers only to a warm analysis-cache lookup versus cold analysis in the saved local 100-file test. Cloning and generation are excluded.'),
('Did we reduce token cost', 'That has not been demonstrated. We now record actual provider token usage when available. A byte budget is not an exact token budget, and richer evidence may increase input tokens.'),
('Did we remove hallucinations', 'No. Source-grounding instructions and explicit unknowns are implemented, but generated claims and citations still need independent checks.'),
('Why keep cloning when caching is enabled', 'The fresh clone establishes the current commit. The cache can then safely reuse analysis for that URL, commit, and analyzer version. This design saves scanning work, not repository acquisition.'),
('Did we develop a new AI model', 'No. We use Gemini 2.5 Flash through LangChain. Our work changes repository analysis, context selection, request handling, frontend loading, and measurement.'),
('Why is the frontend smaller', 'The initial entry is smaller because PDF export code loads on demand. The deferred code still exists, and page-load improvement was not directly timed.'),
('What should the live demo show', 'Use working credentials and a small known repository. Generate a document, show evidence references and metrics, then request another mode for the same commit to inspect cache status. Use saved offline results if provider access is unavailable; label them as recorded results.'),
]
for q,a in qas:
    doc.add_heading(q, 2)
    p(a)
doc.add_heading('Source record', 1)
p('Prepared 24 October 2026 from checked-in code at 2bbf3b0 and project records. Primary measurements: research/results/offline_evidence_results.json, frontend_bundle_results.json, and live_smoke_results.json. Methods: scripts/benchmark_evidence.py. Implementation and recorded verification: research/IMPLEMENTATION_NOTES.md. File paths in slide evidence are relative to the RepoDocAI project root.')
dest = OUT / 'RepoDocAI_PPT_Content_and_Speaker_Notes.docx'
doc.save(dest)
print(dest)
