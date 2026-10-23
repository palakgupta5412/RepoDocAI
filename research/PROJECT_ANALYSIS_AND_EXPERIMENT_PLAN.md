# RepoDocAI: technical analysis and research plan

Prepared 20 October 2026 from inspection of this repository and the primary sources linked below.

Status: design and evaluation plan. Application behavior has not been changed; no generation benchmark or quality improvement is claimed.

## 1. Current implementation

The application is a repository-to-documentation generator with a React/Vite/Tailwind frontend, FastAPI backend, GitPython repository acquisition, and Gemini generation through LangChain.

1. `frontend/src/App.jsx` posts a GitHub URL, mode, and optional feedback to the hard-coded deployed backend URL.
2. `backend/app/main.py` accepts `/api/generate-docs`, checks the URL prefix, and shallow-clones the repository into a temporary directory.
3. `git_service.py` walks files, excluding selected generated/vendor directories. It detects frameworks using string matching, identifies environment variable names using filenames containing `env`, and samples files whose names contain main/app/index/server/config/routes.
4. Analysis returns at most 60 paths and five snippets, each sampled from the first 1,500 characters of a selected file. Selection follows traversal order rather than measured relevance.
5. `ai_service.py` limits the joined tree to 3,000 characters and joined snippets to 2,000 characters. The README receives snippets; the manual and recommendations templates do not interpolate snippets. Thus collected code evidence is absent from those two prompts.
6. A single Gemini 2.5 Flash invocation at temperature 0.3 generates Markdown. There is no fine-tuning or model training.
7. The response includes repository metadata and content. The temporary clone is removed in `finally`.
8. The browser renders Markdown, supports copy/Markdown or PDF export, and stores five recent repositories in localStorage. This history is not an analysis cache.
9. Switching modes or submitting feedback reruns cloning, analysis, and generation. Previous generated documentation is not included in the revision request, so feedback causes fresh generation rather than a controlled edit.

The existing `repo_cache.json` is not read or written by the inspected execution path. `ast_symbols` exists in the response schema but is not populated. Tree-sitter is listed as a dependency but is not invoked. There is no embedding index, retrieval loop, dependency graph, incremental update mechanism, or performance evaluation pipeline.

## 2. Technical gaps worth addressing

| Finding | Consequence | Proposed change |
| --- | --- | --- |
| Fixed, tiny source prefix | Important routes, commands, and functions can be absent | Select complete evidence units within a measured token budget |
| No source snippets in manual/audit prompts | Specific setup and engineering claims may lack evidence | Provide mode-specific structured facts and source ranges |
| Filename and substring heuristics | Framework and environment detections can be wrong | Parse manifests; use AST where supported; report unsupported syntax |
| No request telemetry | Cannot show efficiency gains | Record stage latency, provider token usage, failures, and settings |
| Blocking Git/filesystem/LLM work in an async endpoint | Can stall the event loop | Move blocking work into a worker/thread path and measure concurrent behavior |
| No active cache | Repeated mode requests repeat work | Cache analysis by repository identity, commit, analyzer version, and configuration |
| Feedback inserted into a template string | Literal braces in feedback can be parsed as template variables | Pass feedback as a template variable |
| Arbitrary mode strings fall into audit branch | Invalid requests silently produce an unintended mode | Validate modes with a literal/enum |
| Unsourced production audit | Generic suggestions may be presented as observed defects | Separate source-supported findings from optional recommendations |

Read source as untrusted input; exclude secrets, symlinks escaping the repository, binary/oversized files and generated content. Parse environment names without forwarding values. Bound clone size/time and generation time. These are implementation controls, not claimed research contributions.

## 3. Literature and defensible attribution

### RepoDoc (Xu et al., 2026)

[RepoDoc: A Knowledge Graph-Based Framework to Automatic Documentation Generation and Incremental Updates](https://arxiv.org/abs/2604.26523), with [full text](https://arxiv.org/html/2604.26523v1).

RepoDoc constructs a repository knowledge graph, clusters modules, generates documentation using graph evidence, and propagates change impact for selective updates. Its evaluation includes API coverage, completeness, quality judgments, generation time/tokens, and update recall. This is relevant inspiration for structured evidence and efficiency evaluation. The current application is not a reproduction of this method. Its reported gains cannot be used as this project's results. Check the exact table, comparator, language subset, and denominator before quoting any published percentage.

### RepoAgent (Luo et al., 2024)

[Published EMNLP demonstration paper](https://aclanthology.org/2024.emnlp-demo.46/).

Relevant prior work for repository-level documentation and repository structure. Its output granularity differs from a short README, so compare only matched tasks/artifacts or explicitly report the mismatch. Merely adding its citation does not establish that its algorithm was implemented.

### RepoCoder (Zhang et al., 2023)

[Repository-Level Code Completion Through Iterative Retrieval and Generation](https://arxiv.org/abs/2303.12570).

An adjacent code-completion study motivating retrieval of cross-file context. It is not direct evidence of README quality. We can adapt the retrieval idea, but must evaluate documentation independently.

### RAGAS (Es et al., 2023)

[Automated Evaluation of Retrieval Augmented Generation](https://arxiv.org/abs/2309.15217).

Useful for thinking about faithfulness and context quality. Our documentation claim checks would be an adaptation; they must not be described as standard RAGAS scores unless the relevant evaluation is actually implemented. A judge can incorrectly reward documentation that faithfully repeats an incomplete or wrong context.

### SWD-Bench (Wang et al., 2026)

[Evaluating Repository-level Software Documentation via Question Answering and Feature-Driven Development](https://arxiv.org/abs/2604.06793), with [full text](https://arxiv.org/html/2604.06793v1).

Evaluates documentation through functionality detection, localization, and completion tasks. This motivates measuring whether documentation helps answer concrete repository questions, rather than relying only on style scores. A custom QA set is inspired by SWD-Bench, not an official SWD-Bench result.

### Saleh et al. (2026)

[The Illusion of Agentic Complexity in README.md Generation: Evaluating Single-Agent vs. Multi-Agent RAG Systems](https://arxiv.org/abs/2606.30524).

Examines quality/efficiency tradeoffs in README generation and reports advantages for lightweight developer-guided planning. It motivates testing a simple evidence pipeline before adopting an expensive agent architecture. Its conclusions do not guarantee the same outcome here.

Suggested mentor wording: "Our initial implementation is a lightweight LLM documentation generator. We are extending it with structured repository evidence and budget-aware context selection, informed by RepoDoc and RepoAgent, and evaluating factual coverage, practical usefulness, and generation efficiency."

## 4. Proposed research contribution

Working question: Can a lightweight, mode-aware evidence selector improve factual correctness and practical usefulness under a fixed generation budget?

This is a proposed empirical contribution, not an established novelty claim. Knowledge graphs, retrieval, AST extraction, and caching already exist in prior work. A credible study can still contribute a reproducible comparison for lightweight README/manual generation, a documented quality-cost tradeoff, and a labeled evaluation set.

Proposed workflow:

```text
Repository URL + pinned commit
  -> bounded acquisition
  -> deterministic inventory + manifest parsing + supported-language AST
  -> evidence records (path, line range, type, content, hash)
  -> mode-aware ranking and selection within token budget
  -> grounded generation with source references and explicit unknowns
  -> factual/command checks
  -> documentation + stage telemetry
  -> benchmark against frozen baseline
```

Start with Python AST, package.json scripts/dependencies, requirements, pyproject and configuration evidence. Add JavaScript/TypeScript parsing before claiming structural support for them. Imported-module evidence is not a complete runtime call graph. Unresolved dynamic imports/calls must remain unknown.

For README: prioritize purpose, entry points, supported features, startup scripts, public routes and architecture. For manual: prioritize executable setup commands, dependency versions, environment names and launch configuration. For audit: supply relevant code evidence, require source references for observed issues, and label general advice separately.

Use balanced selection so one large frontend file cannot consume all context. Reserve capacity for configuration, entry points, APIs and dependencies; log omissions and budget exhaustion. Require citations to resolve to real source ranges, then separately check that the cited code supports the claim. A valid path alone does not prove correctness.

## 5. Parameters versus evaluation metrics

Parameters are controlled inputs: context budget, evidence count, ranking weights, chunk boundaries, dependency expansion depth, temperature, output cap, and cache policy. Metrics are measured outcomes. Changing temperature alone is unlikely to support a strong contribution.

Tune on development repositories only. Suggested exploratory grid: evidence budgets 2k/4k/8k tokens, maximum evidence units 5/10/20, dependency expansion depth 0/1, temperatures 0/0.3. Do not run the entire Cartesian product by default. First test budgets with all other settings fixed, then test the most promising selector on development data. Record actual provider input/output usage; character counts are not token counts. Include reasoning/cache token categories when available.

## 6. Metrics and ground truth

| Metric | Definition | Evidence required |
| --- | --- | --- |
| Factual precision | Supported factual claims / all factual claims | Atomic claims checked against full pinned source; contradictions and unverifiable claims reported separately |
| Required-fact coverage | Correctly documented required facts / gold required facts | Human-verified checklist appropriate to the mode |
| API precision/recall/F1 | Correct documented APIs / all documented APIs; correct documented APIs / gold in-scope APIs | Method + resolved path + signature/behavior, not just name matching |
| Setup success | Successful isolated setup tasks / eligible setup tasks | Command logs, timeout, environment and success conditions |
| Documentation QA accuracy | Correct answers from generated docs / gold questions | Fixed independent reader; no source access; human-verified answers |
| Citation support precision | Claims correctly supported by attached citations / cited factual claims | Source-range and semantic validation |
| Latency | End-to-end and clone/analyze/select/generate/check times | Monotonic timing and error logs |
| Token usage/cost | Provider input and output tokens plus retries/checker calls | Provider metadata; dated model-specific prices if reporting cost |
| Reliability | Successful requests / attempted requests | All failures and timeouts retained |

No factual claims or no applicable APIs means undefined/N/A, not a perfect score. Also report unsupported claims per document, because percentages can improve by generating fewer claims. Pair precision with coverage to prevent rewarding empty outputs. Audit quality needs independently verified findings and severity; evaluating audit recall is harder because the complete defect set is generally unknown. Keep audit evaluation exploratory initially.

Do not use BLEU/ROUGE or readability scores as the main result: paraphrasing may be correct, while polished text may contain wrong commands. Existing READMEs can inform annotation but are not unquestioned ground truth. Distinguish context faithfulness from source correctness and documentation completeness.

## 7. Controlled experiment

1. Freeze the current source/prompt baseline in a versioned artifact before changing it. Record its commit and source hashes; do not silently fix it after observing results.
2. Start with three pilot repositories to debug measurement. Use a separate development set to tune parameters. Target at least 12 held-out repositories for a modest final study, stratified by supported language and size; this is a practical starting point, not a statistical power guarantee.
3. Pin every evaluated commit. Record file count, LOC, framework, license, inclusion criteria and exclusions. Do not select repositories because they make our system win.
4. Create source-verified facts, APIs, setup tasks and roughly ten QA items per repository before inspecting generated candidates. Keep gold answers out of generation prompts.
5. Compare frozen current baseline, matched-budget simple file selection, structured evidence, and structured evidence plus ranking. Optionally add an external tool on the subset where its output and language support match.
6. Keep model/version, generation settings, output cap and evaluation rubric fixed across the main matched-budget comparisons. Run three independent generations per repository/mode/configuration, interleave method order, and retain all failures. Three repeats across 12 held-out repositories, two modes and four configurations means 288 generation attempts before evaluation calls.
7. Separate the deployment comparison against the current tiny prompt from the matched-token-budget experiment. Otherwise a gain could be explained simply by giving the new system more source text.
8. Report cold end-to-end runs, warm analysis-cache runs and output-cache hits separately. Cache keys must include commit, analyzer/prompt version, model, mode, settings and feedback as appropriate. Resolve current commit before lookup; never treat a repository URL as an immutable revision.
9. Aggregate repository-level results with paired deltas and repository-level bootstrap confidence intervals. Repeated generations are nested observations, not independent repositories. Report macro averages and size/language breakdowns. Give p95 only when sample counts support it and state those counts.
10. Blind method identities for human evaluation, use two independent reviewers on a subset, record agreement, and adjudicate disagreements. LLM judging is supplemental and must use source evidence with a fixed rubric and order-swapped comparisons.

Untrusted setup commands must run only in disposable restricted environments, without user secrets or elevated host access. No setup execution has been performed as part of this analysis.

## 8. How to show improvement

Display a run card with repository commit, method/configuration, mode, model, end-to-end and generation latency, input/output tokens, and cache status. Show quality scores only after evaluation, labeled by evaluator type. A normal live request cannot magically know gold coverage.

Build a comparison view with paired documents, source-linked corrected claims, the same test questions, and a downloadable raw-results CSV. Use separate quality and efficiency panels; do not combine unlike units into an unexplained overall score.

Paper figures: paired coverage/factual precision plots with confidence intervals; quality versus token budget; stacked pipeline time; and an ablation table. Each plot must be reproducible from raw logs.

Results table template (all entries pending):

| Method | Factual precision | Required-fact coverage | Setup success | QA accuracy | Cold latency | Total tokens |
| --- | --- | --- | --- | --- | --- | --- |
| Frozen current baseline | Pending | Pending | Pending | Pending | Pending | Pending |
| Matched-budget selection | Pending | Pending | Pending | Pending | Pending | Pending |
| Structured evidence | Pending | Pending | Pending | Pending | Pending | Pending |
| Structured + ranked evidence | Pending | Pending | Pending | Pending | Pending | Pending |

For higher-is-better rates, report percentage-point delta as well as relative gain. For lower-is-better cost/time: reduction = (baseline - proposed) / baseline * 100%, only for nonzero baseline. A quality increase accompanied by higher cost is a tradeoff, not an efficiency win. The current very short baseline may already be cheaper than an improved system.

## 9. Implementation order and completion criteria

1. Baseline preservation and telemetry: monotonic timing, provider usage, run IDs, pinned commits, explicit failure records and saved prompts/outputs in controlled benchmark storage.
2. Structured analysis: deterministic traversal, bounded reads, manifest parsing, supported AST evidence and meaningful parser tests.
3. Evidence selection and grounded generation: all modes receive appropriate evidence; source citations; unknowns; feedback handled as data; analysis cache and blocking-work fixes.
4. Benchmark CLI/data schema, labeled fixtures and scoring workflow; run pilot, tune on development data, then freeze configuration.
5. Held-out evaluation and dashboard, including quality-cost and cache-state separation.
6. Complete paper results, discussion and conclusion from measured outputs. Negative or mixed results must remain visible.

Deliverable is complete only when implementation works, measurements are reproducible, supported-language limits are explicit, and every paper result traces to an evaluation artifact. This document does not establish any performance gain.
