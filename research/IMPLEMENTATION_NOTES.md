# Implemented extension - 21 October 2026

The earlier PROJECT_ANALYSIS_AND_EXPERIMENT_PLAN.md describes the pre-change system and proposed study. This file records what is now implemented; the updated PAPER_DRAFT.md and generated PDF describe preliminary measurements.

## Changes

- Deterministic bounded scanning with Python AST for functions/classes/imports and common route decorators.
- Parsed package.json dependency keys and scripts; environment names from common Python/JS usage and environment files without forwarding .env values.
- Source-located evidence, mode-aware priorities, file diversity and configurable UTF-8 byte packing. No exact token packing, vector database, full call graph or JS/TS AST is claimed.
- Evidence in every generation mode; unknowns and source-reference instructions; user feedback passed as template data.
- Commit-keyed four-entry process-local analysis LRU; fresh cloning still happens. No output cache or incremental documentation update.
- FastAPI worker-pool dispatch for synchronous work; clone/model timeouts; explicit mode and context-limit validation.
- Per-request run/commit metadata, stage timings, cache state and actual provider usage when supplied. Quality stays not_evaluated until an independent evaluation.
- Frontend performance panel, configurable API base and on-demand PDF library import. Lazy history initialization fixes mount-effect lint issue.

## Verification

- Eight backend tests pass.
- Production frontend build and lint pass.
- Offline evidence diagnostic: 2/27 to 27/27 facts available in prompt evidence on three constructed fixtures and three modes. Not a generated-document accuracy score.
- Local 100-file cache-stage microbenchmark raw observations are saved in results/offline_evidence_results.json. It excludes clone and generation time.
- Entry bundle observations are saved in results/frontend_bundle_results.json.
- Two live synthetic generation attempts failed because Google returned API_KEY_INVALID. A valid local GEMINI_API_KEY is required to complete a live demonstration. The deployed backend may have different credentials; this test does not establish its state.
- PDF rendered to PNG and all five pages visually inspected.

## Running locally

From backend/: `../.venv/Scripts/python.exe -m uvicorn app.main:app --reload`.

From frontend/ in PowerShell: `$env:VITE_API_BASE_URL='http://127.0.0.1:8000'` then `npm run dev`.

Without VITE_API_BASE_URL the existing Render backend remains the frontend default. These changes have not been deployed.

## Research boundaries

The proposed held-out experiment, human factual scoring, setup execution, concurrency load testing and exact-token matched ablations are not complete. Source citations are requested but not automatically verified. Unsupported language/dynamic-code patterns and large inputs remain limited. Do not substitute synthetic scores or published paper results for this project's documentation-quality measurements.
