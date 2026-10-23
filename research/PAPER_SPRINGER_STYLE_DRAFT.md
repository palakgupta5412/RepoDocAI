RepoDocAI: Evidence-Grounded Repository Documentation with Performance-Aware Source Selection

Author details to be added

Department and institution details to be added

Project mentor: details to be added

Preliminary research draft | 21 October 2026

Abstract

Automated repository documentation can reduce manual effort, but the usefulness of generated text depends on the evidence supplied to the language model. RepoDocAI is a web-based system that converts a GitHub repository into a README, local setup manual or engineering audit. The initial implementation relied on filename heuristics and short source prefixes, causing important interfaces and startup commands to be excluded. This paper presents an implemented extension based on Python abstract syntax tree analysis, parsed package manifests, source-located evidence and mode-aware selection within a configurable byte budget. A commit-keyed analysis cache, stage-level telemetry and on-demand PDF export address repeated analysis work and frontend transfer size. A controlled diagnostic on three synthetic repositories and three documentation modes increases required fact occurrences in prompt evidence from 2/27 to 27/27. A separate 100-file microbenchmark records a median analysis-cache lookup of 0.154 ms compared with 27.915 ms for cold analysis and insertion. The observed frontend entry bundle decreases from 720.77 kB to 321.35 kB minified. These results demonstrate evidence recovery and stage-specific improvements, not general documentation accuracy or end-to-end generation speed. The paper explains the architecture, workflow, preliminary measurements and evaluation still required on held-out repositories.

<b>Keywords:</b> automated documentation, repository analysis, large language models, abstract syntax tree, evidence selection, bounded context, caching, performance evaluation

1 Introduction

Software repositories contain knowledge across source files, dependency manifests, configuration and entry points. New developers must connect these artifacts before they can install a project, locate an API or understand a feature. Documentation reduces that effort, but manual maintenance is difficult when source code changes frequently.

Large language models make automatic documentation practical, yet fluent output alone does not establish correctness. A generator can describe an unsupported feature, omit a required startup command or recommend deployment steps that were never established from the source. These problems can originate before generation: the relevant evidence may not have reached the model.

RepoDocAI addresses repository-to-documentation generation through a React interface and FastAPI backend. Users provide a GitHub URL, choose a document mode and optionally submit feedback. The system acquires source code, constructs context and requests Markdown from Gemini. The extension examined here concentrates on evidence selection and measurable engineering performance rather than model training.

The study asks three questions: RQ1, can structured analysis recover facts missed by filename and prefix sampling? RQ2, how much repeated local analysis can commit-keyed caching avoid? RQ3, how do evidence budgets affect generated-document quality, latency and provider usage? The available experiments address the first question through controlled fixtures and the second through a local microbenchmark. The third requires further evaluation.

The contributions are an implemented evidence pipeline, performance instrumentation and reproducible preliminary diagnostics. Python AST extraction, caching and retrieval are established techniques; this work does not claim a new knowledge-graph algorithm or state-of-the-art documentation quality.

2 Related Work

RepoDoc constructs a repository knowledge graph and uses structured relationships for documentation generation and maintenance [1]. It motivates studying coverage and resource use together. RepoAgent also investigates repository-level documentation [2]. Their methods and output granularity differ from the compact README and setup-manual artifacts studied here, so published percentages are not directly comparable to our measurements.

RepoCoder demonstrates the relevance of cross-file retrieval in repository-level code completion [3]. Its task differs from documentation, but it motivates selecting informative repository context rather than processing isolated prefixes. RAGAS distinguishes retrieval quality from generation faithfulness [4]. Our evidence-recovery measure is a custom diagnostic, not a standard RAGAS score.

SWD-Bench evaluates repository documentation through functionality-oriented questions [5], motivating downstream usefulness tests. Work comparing single-agent and multi-agent README generation examines architectural complexity and efficiency [6]. Together, these studies support a lightweight pipeline whose quality and cost are measured separately.

3 System Architecture

The implementation separates presentation, acquisition, analysis, evidence selection and generation. The frontend handles input, document preview, feedback, history and export. The backend validates requests, obtains repository source and invokes the model. Figure 1 summarizes the revised data path.

Fig. 1. Implemented RepoDocAI architecture. The analysis cache does not eliminate cloning.

GitPython performs a shallow clone and the backend records its actual commit. The analyzer emits bounded evidence records. A selector constructs mode-specific context, and LangChain invokes Gemini 2.5 Flash. Responses include Markdown, repository metadata, stage timings, evidence counts, cache state and provider token counts when available. Temporary cloned source is subsequently removed.

4 Methodology

4.1 Baseline Limitations

The preserved baseline selected files by names such as main, app, index, server, config and routes. It collected at most five 1,500-character prefixes. The README prompt then retained only 2,000 joined snippet characters. Manual and audit templates omitted these snippets completely. File selection therefore depended on traversal order and naming rather than factual relevance.

4.2 Structured Repository Analysis

The revised analyzer traverses files deterministically and excludes common generated directories and symbolic links. Inspection is bounded to 2,000 files, 128,000 bytes per inspected file and 4,000 evidence units. Python AST extraction identifies definitions, imports and common API decorators. Parsed package.json keys provide scripts and dependency facts, avoiding framework detection based only on descriptive text.

Environment files contribute variable names without forwarding their values. Common Python and JavaScript environment reads are also detected. Python evidence includes source ranges and stable identifiers. JavaScript and TypeScript currently use bounded lexical excerpts; complete AST support, dynamic call resolution and a repository knowledge graph are not implemented.

4.3 Mode-Aware Evidence Selection

Each evidence record contains a path, source range, type, text and identifier. A deterministic rank favors API, overview and command evidence for READMEs; setup scripts, configuration and manifests for manuals; and implementation evidence for audits. The first selection pass spreads units across files, while a second pass fills remaining capacity. Selected units are packed without cutting them during selection, although extraction itself is bounded.

Let E be the candidate records, S the selected records and B the byte limit. The selector enforces sum(bytes(e)) <= B for e in S. This bounds serialized evidence, not the entire prompt or exact model token count. The default evidence limit is 12,000 UTF-8 bytes, configurable from 2,000 to 24,000 bytes. Provider usage is measured separately rather than inferred from character counts.

4.4 Grounded Generation and Revision

All modes now receive source evidence. The prompt requests source references for implementation claims and an explicit unknown when support is absent. Engineering findings are distinguished from optional suggestions. User feedback is passed as template data, so literal braces do not become new template variables. These measures improve the basis for grounding but do not prove a reduction in hallucinations or validate generated citations.

4.5 Caching and Runtime Improvements

A thread-safe four-entry in-process LRU stores analysis by repository URL, actual cloned commit and analyzer version. Copying cached values isolates requests. A fresh clone still resolves the commit before lookup, so cache hits avoid repeated analysis but not network acquisition. The cache is neither persistent nor shared across worker processes.

Blocking Git, filesystem and synchronous model work is dispatched through a synchronous FastAPI endpoint and its worker pool. Clone and model calls have timeouts. Request modes and byte budgets are validated. The frontend displays timings and usage, initializes history lazily and dynamically imports the PDF library when export is requested. Worker-pool dispatch is an architecture correction; throughput gains have not been load-tested.

5 End-to-End Workflow

<b>Step 1 - Input and acquisition:</b> validate the repository URL and mode, shallow-clone source and resolve the commit.<br/><b>Step 2 - Analysis:</b> retrieve immutable cached analysis or extract bounded structured evidence.<br/><b>Step 3 - Selection:</b> rank evidence for the requested artifact and enforce the byte limit.<br/><b>Step 4 - Generation:</b> request source-grounded Markdown and capture provider usage.<br/><b>Step 5 - Delivery:</b> return the document, warnings and measured telemetry; remove the temporary clone.<br/><b>Step 6 - Interaction:</b> preview, copy, download or request a fresh revision through the interface.

6 Evaluation Framework and Preliminary Results

The offline diagnostic creates three synthetic FastAPI repositories with 0, 200 and 500 padding lines before an endpoint. Each repository also contains a package start script. The endpoint path, function name and script command form three gold facts. Their literal presence in prompt evidence is checked across three document modes, yielding 27 dependent fact occurrences.

The revised selector uses a 2,000-byte cap. The baseline retains its original 2,000-character README snippet cap and absent manual/audit snippet context. This tests actual baseline behavior rather than matched provider-token budgets. The fixtures intentionally expose known failure modes and are not a representative repository benchmark.

Table 1. Recorded diagnostic and production-build observations.

Measurement | Baseline / cold | Revised / warm

Facts present in prompt evidence | 2/27 (7.4%) | 27/27 (100%)

Local analysis stage, median | 27.915 ms | 0.154 ms

Entry JavaScript, minified | 720.77 kB | 321.35 kB

Entry JavaScript, gzip | 228.76 kB | 99.29 kB

Fig. 2. Measured evidence recovery (left) and entry-bundle size (right). The plots use different units.

Evidence recovery increases by 92.6 percentage points in these constructed cases; this is not generated-document accuracy. The cache experiment uses 100 synthetic Python files and 20 cold/warm pairs. Cold time includes analysis and insertion; warm time is copied lookup. The approximately 99.45% local-stage reduction excludes cloning, network and model calls. No independent-sample significance claim is made.

The observed minified entry bundle decreases by 55.4%, and gzip size by 56.6%. The 399.16 kB minified PDF-export module is deferred rather than removed. The earlier build already included telemetry but retained eager PDF loading. These sizes do not establish browser load-time gains. Eight backend tests, frontend build and lint pass. Both live synthetic smoke attempts were rejected with API_KEY_INVALID; no live quality, token or generation-latency comparison is available.

7 Challenges and Limitations

The primary limitation is external validity. Three synthetic repositories and repeated mode cases cannot establish performance on diverse real projects. Literal fact presence indicates evidence availability, not whether a generated claim is correct or a setup command executes. Baseline and revised prompts also differ in more than evidence structure, preventing causal attribution without ablations.

Language coverage is incomplete. Python route extraction is syntactic and may miss aliases, router prefixes and dynamic composition. JavaScript and TypeScript analysis is lexical. Large files and long source units are bounded, and generated citations are requested rather than independently checked. Excluding environment-file values is not comprehensive hard-coded-secret detection.

The cache measures a local opportunity to avoid repeated work. It does not remove cloning, persist across restarts or share data across processes. Cold structural analysis may cost more because it performs additional work. A clone timeout does not bound download size. Thread-pool execution does not establish production throughput or resource isolation.

7.1 Evaluation Required for Stronger Claims

A full study should pin commits and split development and held-out repositories. Human reviewers should annotate required facts and APIs before viewing outputs. Factual precision should be paired with coverage to avoid rewarding empty documents. Isolated setup execution and documentation-only question answering should test usefulness. Existing READMEs must not be treated as unquestioned ground truth.

Compare the frozen baseline, matched-budget simple selection, structured evidence and structured-plus-ranked evidence. Keep model and output settings fixed for matched comparisons, tune only on development data and retain failures. Report repeated, interleaved runs with paired repository-level confidence intervals. Actual provider-token budgets and cold/warm timings should remain separate.

8 Conclusion

RepoDocAI extends a working repository documentation generator with structured Python evidence, parsed package scripts, mode-specific selection, immutable-commit analysis caching and measured telemetry. The controlled diagnostic demonstrates recovery of facts missed by source-prefix sampling. The cache microbenchmark and frontend builds show stage-specific savings. These are reproducible preliminary findings, while documentation accuracy, executable setup success, model token efficiency and end-to-end speed remain open evaluation questions.

9 Future Work

Future work includes JavaScript/TypeScript AST parsing, broader dependency resolution, evidence-support verification for citations and automated comparison of documentation against source changes. A held-out benchmark should test quality-cost tradeoffs and selection budgets. Concurrent request testing and resource bounds are needed before production-scale performance claims. A valid provider key is required to resume live generation experiments.

Declarations

<b>Funding:</b> Funding information has not been supplied for this draft.<br/><b>Conflict of interest:</b> An author declaration has not yet been supplied.<br/><b>Author contributions:</b> Author names, roles, affiliation and mentor details remain to be completed.<br/><b>Data availability:</b> The project workspace contains synthetic fixture generation code and raw offline measurements. Public release has not been established.<br/><b>Code availability:</b> The implementation and baseline snapshots are stored in the local project; no public artifact URL is asserted.

References

[1] Xu, D., Liu, M., Wang, X., Zhong, J., Zheng, Z.: RepoDoc: A Knowledge Graph-Based Framework to Automatic Documentation Generation and Incremental Updates. arXiv:2604.26523 (2026). https://arxiv.org/abs/2604.26523

[2] Luo, Q., et al.: RepoAgent: An LLM-Powered Open-Source Framework for Repository-level Code Documentation Generation. In: Proceedings of the 2024 Conference on Empirical Methods in Natural Language Processing: System Demonstrations (2024). https://aclanthology.org/2024.emnlp-demo.46/

[3] Zhang, F., et al.: RepoCoder: Repository-Level Code Completion Through Iterative Retrieval and Generation. arXiv:2303.12570 (2023). https://arxiv.org/abs/2303.12570

[4] Es, S., James, J., Espinosa-Anke, L., Schockaert, S.: RAGAS: Automated Evaluation of Retrieval Augmented Generation. arXiv:2309.15217 (2023). https://arxiv.org/abs/2309.15217

[5] Wang, X., Hu, R., Gao, C., Gao, P., Peng, C.: Evaluating Repository-level Software Documentation via Question Answering and Feature-Driven Development. arXiv:2604.06793 (2026). https://arxiv.org/abs/2604.06793

[6] Saleh, A., et al.: The Illusion of Agentic Complexity in README.md Generation: Evaluating Single-Agent vs. Multi-Agent RAG Systems. arXiv:2606.30524 (2026). https://arxiv.org/abs/2606.30524

Reproducibility Note

Offline measurements: research/results/offline_evidence_results.json. Build observations: research/results/frontend_bundle_results.json. Live-attempt record: research/results/live_smoke_results.json. Benchmark: scripts/benchmark_evidence.py. Backend tests: backend/tests/test_pipeline.py. The document is a reference-inspired preliminary draft and does not claim publisher certification or acceptance.