import logging
import re
from time import perf_counter
from uuid import uuid4
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.schemas import RepoRequest, RepoAnalysisResponse
from app.services.git_service import clone_repo, cached_analysis, cleanup_repo, repository_commit
from app.services.ai_service import generate_docs_with_metrics

load_dotenv()
logger = logging.getLogger('repodoc.performance')
app = FastAPI(title='RepoDoc AI Backend', version='1.1.0')
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_credentials=False,
                   allow_methods=['*'], allow_headers=['*'])


@app.get('/')
def read_root():
    return {'message': 'RepoDoc AI Backend is running smoothly!'}


@app.post('/api/generate-docs', response_model=RepoAnalysisResponse)
def generate_docs(payload: RepoRequest):
    # FastAPI runs sync endpoints in its worker pool, away from the event loop.
    match = re.fullmatch(r'https://github\.com/([A-Za-z0-9_-]+)/([A-Za-z0-9_.-]+)/?', payload.repo_url.strip())
    if not match or match[2] in {'.', '..'}:
        raise HTTPException(status_code=400, detail='Provide a GitHub repository URL without query, fragment, or subpath.')
    repo_name = match[2].removesuffix('.git')
    if not repo_name:
        raise HTTPException(status_code=400, detail='Repository name is required.')
    repo_url = f'https://github.com/{match[1]}/{repo_name}'
    started, temp_dir = perf_counter(), None
    run_id = str(uuid4())
    try:
        stage = perf_counter()
        temp_dir = clone_repo(repo_url)
        commit = repository_commit(temp_dir)
        clone_ms = (perf_counter() - stage) * 1000
        stage = perf_counter()
        analysis, cache_hit = cached_analysis(temp_dir, repo_url, commit)
        analysis_ms = (perf_counter() - stage) * 1000
        content, metrics = generate_docs_with_metrics(repo_name, analysis, payload.mode,
                                                      payload.user_feedback, payload.context_budget_bytes,
                                                      style='rich')
        cleanup_repo(temp_dir)
        temp_dir = None
        metrics.update({'run_id': run_id, 'clone_ms': round(clone_ms, 3),
                        'analysis_ms': round(analysis_ms, 3), 'analysis_cache_hit': cache_hit,
                        'total_ms': round((perf_counter() - started) * 1000, 3),
                        'quality_evaluation': 'not_evaluated'})
        logger.info('generation_success run_id=%s metrics=%s', run_id, metrics)
        return RepoAnalysisResponse(repo_name=repo_name, file_tree=analysis['file_tree'][:200],
                                    tech_stack=analysis['tech_stack'], env_vars=analysis['env_vars'],
                                    ast_symbols=analysis['ast_symbols'], generated_content=content,
                                    mode=payload.mode, commit=commit, metrics=metrics,
                                    warnings=analysis['warnings'])
    except Exception as exc:
        logger.exception('generation_failure run_id=%s elapsed_ms=%.3f', run_id, (perf_counter() - started) * 1000)
        error_text = str(exc)
        if 'API_KEY_INVALID' in error_text or 'API key not valid' in error_text:
            raise HTTPException(
                status_code=503,
                detail='The Gemini API key is invalid. Set a valid GEMINI_API_KEY in backend/.env and restart the backend.',
            ) from exc
        if 'is not set in environment' in error_text:
            raise HTTPException(
                status_code=503,
                detail='LLM API key is missing. Set GEMINI_API_KEY (or GROQ_API_KEYS with LLM_PROVIDER=groq) in backend/.env and restart the backend.',
            ) from exc
        if any(marker in error_text for marker in ('429', 'RESOURCE_EXHAUSTED', 'rate_limit', 'Rate limit', 'quota', 'Quota', 'tokens per', 'over capacity')):
            raise HTTPException(
                status_code=503,
                detail='The AI provider is rate-limited or busy right now. Please wait about a minute and try again.',
            ) from exc
        raise HTTPException(status_code=500, detail=f'Generation failed. Check backend configuration/logs. Run ID: {run_id}')
    finally:
        if temp_dir:
            cleanup_repo(temp_dir)
