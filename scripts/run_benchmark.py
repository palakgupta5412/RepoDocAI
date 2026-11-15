"""RepoDoc AI benchmark runner.

Compares three methods on real public repositories:
  baseline  frozen original system (research/baseline, commit df7cfac): 5 file prefixes, 2000-char cap
  v1        structured evidence (AST + manifests), byte-budgeted, no API inventory
  v2        v1 + compact public-API inventory + grounded prompt (current backend)
plus a context-budget sweep for v2. Raw results are cached under research/results/raw so the
run is resumable; delete a file to re-run that cell.

Usage (from repo root, with backend/.env containing GEMINI_API_KEY):
  .venv/Scripts/python.exe scripts/run_benchmark.py --workers 3
  .venv/Scripts/python.exe scripts/run_benchmark.py --repos pallets/click --modes readme --no-sweep
"""
import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
sys.path.insert(0, str(ROOT / 'scripts'))
from dotenv import load_dotenv  # noqa: E402
load_dotenv(ROOT / 'backend' / '.env')
from app.services import ai_service  # noqa: E402
from app.services.git_service import analyze_repo_structure  # noqa: E402
from repodoc_metrics import gold_facts, score_document  # noqa: E402
from app.services import llm as llm_layer  # noqa: E402
from langchain_core.runnables import RunnableLambda  # noqa: E402

REPOS = [  # (owner/name, language group)
    ('pallets/itsdangerous', 'py'), ('pallets/markupsafe', 'py'), ('miguelgrinberg/microblog', 'py'),
    ('miguelgrinberg/flasky', 'py'), ('pallets/click', 'py'), ('psf/requests', 'py'),
    ('expressjs/express', 'js'), ('sahat/hackathon-starter', 'js'), ('bradtraversy/proshop_mern', 'js'),
    ('axios/axios', 'js'), ('lukeed/polka', 'js'), ('sindresorhus/got', 'js'),
]
SWEEP_BUDGETS = [2000, 4000, 8000, 24000]
MAIN_BUDGET = 12000
RAW = ROOT / 'research' / 'results' / 'raw'
CLONES = ROOT / 'tmp' / 'bench_repos'
_print_lock = threading.Lock()


def log(*a):
    with _print_lock:
        print(*a, flush=True)


def load_baseline():
    spec = importlib.util.spec_from_file_location('baseline_ai', ROOT / 'research/baseline/ai_service.py')
    ai = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ai)
    spec = importlib.util.spec_from_file_location('baseline_git', ROOT / 'research/baseline/git_service.py')
    git = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(git)
    return ai, git


BASE_AI, BASE_GIT = load_baseline()
_last_usage = threading.local()
_last_wait = threading.local()


def recording_llm_factory(*_args, **_kwargs):
    """Stands in for the baseline's hard-coded Gemini client: same frozen prompts, but routed through the
    shared provider layer (so every method uses the same provider/model/keys) and records provider usage."""
    llm = llm_layer.FallbackLLM(temperature=0.3, max_tokens=8192, timeout=120)

    def call(prompt):
        res = llm.invoke(prompt)
        _last_usage.value = getattr(res, 'usage_metadata', None) or {}
        _last_wait.value = llm.wait_s
        return res
    return RunnableLambda(call)


BASE_AI.ChatGoogleGenerativeAI = recording_llm_factory
os.environ.setdefault('GEMINI_API_KEY', 'unused-baseline-presence-check')  # baseline only checks that the variable exists


def clone(slug):
    dest = CLONES / slug.replace('/', '__')
    if not dest.exists():
        CLONES.mkdir(parents=True, exist_ok=True)
        subprocess.run(['git', 'clone', '--depth', '1', '--quiet', f'https://github.com/{slug}', str(dest)], check=True, timeout=300)
    sha = subprocess.run(['git', '-C', str(dest), 'rev-parse', 'HEAD'], capture_output=True, text=True, check=True).stdout.strip()
    return dest, sha


CALLS = {'n': 0, 'max': 10**9}
_calls_lock = threading.Lock()


class CallBudgetExceeded(RuntimeError):
    pass


def with_retry(fn, tries=8):
    for attempt in range(tries):
        try:
            with _calls_lock:
                if CALLS['n'] >= CALLS['max']:
                    raise CallBudgetExceeded(f"call cap {CALLS['max']} reached")
                CALLS['n'] += 1
            return fn()
        except CallBudgetExceeded:
            raise
        except Exception as exc:  # noqa: BLE001 - retained as failure record if all attempts fail
            text = str(exc)
            if attempt == tries - 1 or not any(k in text for k in ('429', 'RESOURCE_EXHAUSTED', 'rate_limit', 'Rate limit', '503', 'UNAVAILABLE', 'timed out', 'Timeout', 'DeadlineExceeded', '500', 'getaddrinfo', 'ConnectError')):
                raise
            time.sleep(15 * (attempt + 1))


def run_cell(slug, sha, repo_dir, method, mode, budget, rep, analyses, gold):
    name = f"{slug.replace('/', '__')}__{method}__{mode}__{budget}__r{rep}.json"
    out = RAW / 'gen' / name
    if out.exists():
        return json.loads(out.read_text(encoding='utf-8'))
    repo_name = slug.split('/')[1]
    rec = {'repo': slug, 'commit': sha, 'method': method, 'mode': mode, 'budget': budget, 'rep': rep,
           'success': False, 'model': llm_layer.model_name(), 'provider': llm_layer.provider()}
    try:
        started = perf_counter()
        if method == 'baseline':
            _last_usage.value = {}
            doc = with_retry(lambda: BASE_AI.generate_multi_mode_docs(repo_name, analyses['old'], mode))
            usage = dict(_last_usage.value)
            rec.update({'generation_ms': max(0.0, (perf_counter() - started) * 1000 - getattr(_last_wait, 'value', 0.0) * 1000), 'input_tokens': usage.get('input_tokens'),
                        'output_tokens': usage.get('output_tokens'), 'total_tokens': usage.get('total_tokens'),
                        'reasoning_tokens': (usage.get('output_token_details') or {}).get('reasoning'),
                        'context_bytes': len(('\n'.join(analyses['old'].get('file_tree', [])))[:3000].encode()) +
                        (len(('\n\n'.join(analyses['old'].get('code_snippets', [])))[:2000].encode()) if mode == 'readme' else 0),
                        'prompt_version': 'baseline-original'})
        else:
            share = 0.0 if method == 'v1' else ai_service.DEFAULT_INDEX_SHARE
            doc, m = with_retry(lambda: ai_service.generate_docs_with_metrics(repo_name, analyses['new'], mode, '', budget, share))
            rec.update({k: m.get(k) for k in ('generation_ms', 'selection_ms', 'input_tokens', 'output_tokens', 'total_tokens',
                                              'context_bytes', 'index_bytes', 'selected_units', 'available_units', 'prompt_version')})
        rec['doc'] = doc
        rec['scores'] = score_document(doc, gold, mode)
        rec['success'] = True
    except Exception as exc:  # noqa: BLE001
        rec.update({'error_type': type(exc).__name__, 'error': str(exc)[:400]})
    out.parent.mkdir(parents=True, exist_ok=True)
    if rec['success']:  # failures are never cached, so a rerun retries them
        out.write_text(json.dumps(rec, indent=1), encoding='utf-8')
    else:
        (RAW / 'failures.log').open('a', encoding='utf-8').write(json.dumps({k: rec.get(k) for k in ('repo', 'method', 'mode', 'budget', 'error_type', 'error')}) + chr(10))
    log(f"[{'ok ' if rec['success'] else 'ERR'}] {slug:32s} {method:8s} {mode:12s} budget={budget:<6d} "
        f"{(rec.get('generation_ms') or 0) / 1000:6.1f}s in={rec.get('input_tokens')} out={rec.get('output_tokens')}")
    return rec


JUDGE_PROMPT = """You are an expert software documentation reviewer.
Compare TWO documentation versions (Doc A and Doc B) for the same repository and score them on SUBJECTIVE QUALITY dimensions only.
Focus on the reader experience, not factual completeness or accuracy.
Use the full 0-10 scale: reserve 8-10 for clearly better, 4-6 for mixed, 0-3 for clearly worse. Avoid clustering both in 6-8.
Repository: {repo}
Doc A:
{a}
=== END DOC A ===
Doc B:
{b}
=== END DOC B ===
Evaluate BOTH on: clarity, readability, conciseness, richness, structure (each 0-10). Assign different scores unless truly equal.
Output JSON only: {{"doc_a": {{"clarity":0,"readability":0,"conciseness":0,"richness":0,"structure":0}}, "doc_b": {{...}}, "winner": "A"|"B"|"tie"}}"""


def judge_pair(slug, mode, doc_x, doc_y):
    """Order-swapped TQS comparison of method X (v2) vs Y (baseline)."""
    out = RAW / 'judge' / f"{slug.replace('/', '__')}__{mode}.json"
    if out.exists():
        return json.loads(out.read_text(encoding='utf-8'))
    judge_model = os.getenv('JUDGE_MODEL') or None  # set a DIFFERENT model family here to reduce self-preference bias
    llm = llm_layer.FallbackLLM(model=judge_model, temperature=0, max_tokens=4096, timeout=120)
    result_model = llm.model
    dims = ['clarity', 'readability', 'conciseness', 'richness', 'structure']
    result = {'repo': slug, 'mode': mode, 'x': 'v2', 'y': 'baseline', 'judge_model': result_model, 'orders': []}
    for first in ('x', 'y'):
        a, b = (doc_x, doc_y) if first == 'x' else (doc_y, doc_x)
        prompt = JUDGE_PROMPT.format(repo=slug.split('/')[1], a=a[:6000], b=b[:6000])
        try:
            text = with_retry(lambda: llm.invoke(prompt).content)
            if isinstance(text, list):
                text = ''.join(t.get('text', '') if isinstance(t, dict) else str(t) for t in text)
            data = json.loads(re.search(r'\{.*\}', text, re.S).group(0))
            sa, sb = data['doc_a'], data['doc_b']
            x_scores, y_scores = (sa, sb) if first == 'x' else (sb, sa)
            win = data.get('winner', 'tie')
            winner = 'tie' if win == 'tie' else ('x' if (win == 'A') == (first == 'x') else 'y')
            result['orders'].append({'first': first, 'x': {d: x_scores[d] for d in dims}, 'y': {d: y_scores[d] for d in dims}, 'winner': winner})
        except Exception as exc:  # noqa: BLE001
            result['orders'].append({'first': first, 'error': str(exc)[:200]})
    out.parent.mkdir(parents=True, exist_ok=True)
    if all('error' not in o for o in result['orders']):  # never cache failed judgements
        out.write_text(json.dumps(result, indent=1), encoding='utf-8')
    log(f'[judge] {slug} {mode}: ' + ', '.join(o.get('winner', 'ERR') for o in result['orders']))
    return result


def process_repo(slug, args):
    dest, sha = clone(slug)
    t = perf_counter()
    new = analyze_repo_structure(dest)
    new_ms = (perf_counter() - t) * 1000
    t = perf_counter()
    old = BASE_GIT.analyze_repo_structure(str(dest))
    old_ms = (perf_counter() - t) * 1000
    gold = gold_facts(dest)
    meta = {'repo': slug, 'commit': sha, 'files': len(gold['files']), 'gold_apis': len(gold['apis']),
            'gold_scripts': len(gold['scripts']), 'gold_env': len(gold['env_vars']),
            'analysis_ms_baseline': old_ms, 'analysis_ms_new': new_ms}
    (RAW / 'meta').mkdir(parents=True, exist_ok=True)
    (RAW / 'meta' / f"{slug.replace('/', '__')}.json").write_text(json.dumps(meta, indent=1), encoding='utf-8')
    log(f'== {slug} @ {sha[:8]} files={meta["files"]} gold_apis={meta["gold_apis"]} scripts={meta["gold_scripts"]} env={meta["gold_env"]}')
    analyses = {'old': old, 'new': new}
    cells = {}
    for rep in range(args.reps):
        for mode in args.modes:
            for method in args.methods:
                cells[(method, mode, MAIN_BUDGET, rep)] = run_cell(slug, sha, dest, method, mode, MAIN_BUDGET, rep, analyses, gold)
        if not args.no_sweep and slug in args.sweep_repos:
            for budget in args.sweep_budgets:
                run_cell(slug, sha, dest, 'v2', 'readme', budget, rep, analyses, gold)
    if not args.no_judge:
        for mode in args.modes:
            x, y = cells.get(('v2', mode, MAIN_BUDGET, 0)), cells.get(('baseline', mode, MAIN_BUDGET, 0))
            if x and y and x['success'] and y['success']:
                judge_pair(slug, mode, x['doc'], y['doc'])


def safe_process(slug, args):
    for attempt in range(2):
        try:
            return process_repo(slug, args)
        except Exception as exc:  # noqa: BLE001
            log(f'[repo-failed] {slug} attempt {attempt + 1}: {type(exc).__name__}: {str(exc)[:150]}')
            import shutil
            shutil.rmtree(CLONES / slug.replace('/', '__'), ignore_errors=True)


def plan_calls(slugs, args):
    n = 0
    for slug in slugs:
        tag = slug.replace('/', '__')
        for mode in args.modes:
            for method in args.methods:
                n += not (RAW / 'gen' / f'{tag}__{method}__{mode}__{MAIN_BUDGET}__r0.json').exists()
            if not args.no_judge and not (RAW / 'judge' / f'{tag}__{mode}.json').exists():
                n += 2
        if not args.no_sweep and slug in args.sweep_repos:
            for b in args.sweep_budgets:
                n += not (RAW / 'gen' / f'{tag}__v2__readme__{b}__r0.json').exists()
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repos', nargs='*', help='subset of owner/name')
    ap.add_argument('--modes', nargs='*', default=['readme', 'user_manual'])
    ap.add_argument('--reps', type=int, default=1)
    ap.add_argument('--workers', type=int, default=3)
    ap.add_argument('--methods', nargs='*', default=['baseline', 'v2'], choices=['baseline', 'v1', 'v2'])
    ap.add_argument('--sweep-repos', nargs='*', default=['pallets/itsdangerous', 'miguelgrinberg/microblog', 'expressjs/express', 'bradtraversy/proshop_mern'])
    ap.add_argument('--sweep-budgets', nargs='*', type=int, default=[2000, 4000, 8000])
    ap.add_argument('--max-calls', type=int, default=90, help='hard cap on provider calls (retries included)')
    ap.add_argument('--dry-run', action='store_true', help='print planned call count and exit; makes no API calls')
    ap.add_argument('--latency-probe', action='store_true', help='6 sequential calls (3 repos x baseline/v2) stored as rep 99; latency excludes pacing waits')
    ap.add_argument('--no-sweep', action='store_true')
    ap.add_argument('--no-judge', action='store_true')
    args = ap.parse_args()
    if not llm_layer.api_keys():
        sys.exit(f'No API key for provider {llm_layer.provider()!r}: set GROQ_API_KEYS=k1,k2,k3 (or GEMINI_API_KEY) in backend/.env')
    log(f'provider={llm_layer.provider()} model={llm_layer.model_name()} keys={len(llm_layer.api_keys())} judge={os.getenv("JUDGE_MODEL") or "same"}')
    default8 = ['pallets/itsdangerous', 'pallets/markupsafe', 'miguelgrinberg/microblog', 'pallets/click', 'expressjs/express', 'lukeed/polka', 'bradtraversy/proshop_mern', 'axios/axios']
    if args.latency_probe:
        CALLS['max'] = args.max_calls
        for slug in ['pallets/itsdangerous', 'miguelgrinberg/microblog', 'expressjs/express']:
            dest, sha = clone(slug)
            analyses = {'old': BASE_GIT.analyze_repo_structure(str(dest)), 'new': analyze_repo_structure(dest)}
            gold = gold_facts(dest)
            for method in ('baseline', 'v2'):
                run_cell(slug, sha, dest, method, 'readme', MAIN_BUDGET, 99, analyses, gold)
        log(f"latency probe done; provider calls used: {CALLS['n']}")
        return
    slugs = [s for s, _ in REPOS if s in (args.repos or default8)]
    planned = plan_calls(slugs, args)
    log(f'planned new provider calls: {planned} (cap {args.max_calls}; cached cells are free)')
    if args.dry_run:
        return
    CALLS['max'] = args.max_calls
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(lambda s: safe_process(s, args), slugs))
    log(f"done; provider calls used: {CALLS['n']}")


if __name__ == '__main__':
    main()
