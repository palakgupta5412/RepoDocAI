# Interview guide

## A concise explanation

"I built RepoDocAI with React, FastAPI and Gemini to generate repository documentation. The initial version selected code by filename and truncated file prefixes, so APIs and setup commands could be missing. I replaced that with Python AST extraction, parsed package scripts and mode-specific evidence selection. Every documentation mode now receives source-located evidence under a configurable byte budget. I added commit-keyed analysis caching, moved blocking work off the async event loop and exposed stage timing and provider token usage. I also lazy-loaded PDF export to reduce the initial JavaScript bundle. I validated the changes with regression tests, controlled evidence-recovery fixtures and production build checks."

## Numbers you can defend

- Controlled evidence recovery: 2/27 to 27/27 required fact occurrences in prompt context. Three synthetic fixtures, nine dependent mode cases. This is not model accuracy.
- Entry JavaScript: 720.77 to 321.35 kB minified (55.4% smaller); gzip 228.76 to 99.29 kB (56.6% smaller). PDF code is deferred, not removed.
- Cache microbenchmark: 100 files, 20 cold/warm pairs. Quote the medians in research/results/offline_evidence_results.json. These exclude cloning and generation.
- Eight backend tests pass; frontend build and lint pass.
- Live-provider smoke calls were attempted for both versions; Google rejected the configured key with API_KEY_INVALID. No live generated-document quality, latency or token comparison is available.

## Follow-up questions

**Why AST instead of simply adding context?** It locates Python definitions and API decorators beyond prefix boundaries. Larger prefixes can still waste space. Independent benefit still requires matched-token real-repository experiments.

**Is this RAG?** It selects repository evidence using deterministic structural and mode-aware ranking. There is no embedding database, vector search or complete knowledge graph. Describe it as structured evidence selection.

**Did you reduce hallucinations?** Better evidence, source-reference instructions and explicit unknowns are intended to reduce unsupported claims. General hallucination-rate reduction has not been measured.

**How is the cache fresh?** Its key includes repository URL, actual freshly cloned commit and analyzer version. It caches analysis only. Cloning is still required; the four-entry cache is per process and disappears on restart.

**Did you reduce tokens?** Provider input/output usage is now recorded. Context is byte-bounded, not exactly token-bounded. No token-reduction claim is established; more useful evidence may consume more tokens.

**Why a sync FastAPI route?** Blocking Git, filesystem and synchronous model work should run through FastAPI's worker pool instead of occupying an async event loop. A concurrency benchmark is still needed to quantify throughput.

**What papers informed it?** RepoDoc and RepoAgent motivated repository evidence; RepoCoder motivated cross-file selection; RAGAS and SWD-Bench informed evaluation. I adapted ideas rather than reproducing the entire RepoDoc knowledge-graph method.

**What remains?** Held-out repositories; human-verified factual precision and coverage; isolated setup execution; documentation QA; matched-token ablations; repeated cold/warm live evaluation; JS/TS AST support and citation verification.

## Demonstrating locally

Backend, from backend/: `../.venv/Scripts/python.exe -m uvicorn app.main:app --reload`

Frontend, PowerShell from frontend/: `$env:VITE_API_BASE_URL='http://127.0.0.1:8000'` then `npm run dev`.

Without this environment variable, the existing deployed Render backend remains the default. Local changes are not automatically deployed.

Tests, PowerShell from root: `$env:PYTHONPATH='backend'` then `.venv/Scripts/python.exe -m unittest discover -s backend/tests -v`.

Offline benchmark: `.venv/Scripts/python.exe scripts/benchmark_evidence.py`.

Live synthetic smoke, using configured Gemini quota: `.venv/Scripts/python.exe scripts/live_smoke.py`.

Do not describe the draft as published, synthetic evidence recovery as general accuracy, or cached-stage timings as end-to-end speedup.
