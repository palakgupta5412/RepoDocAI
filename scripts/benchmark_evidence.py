"""Offline evidence-recovery microbenchmark. No LLM quality claims or API calls."""
import importlib.util
import json
import statistics
import sys
import tempfile
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from app.services.git_service import analyze_repo_structure, select_evidence, cached_analysis, _cache

spec = importlib.util.spec_from_file_location('baseline', ROOT / 'research/baseline/git_service.py')
baseline = importlib.util.module_from_spec(spec)
spec.loader.exec_module(baseline)


def run():
    cases = []
    for padding in (0, 200, 500):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'main.py').write_text('from fastapi import FastAPI\napp = FastAPI()\n' + '# irrelevant padding\n' * padding + '@app.get("/inventory")\ndef list_inventory():\n    return []\n')
            (root / 'package.json').write_text(json.dumps({'scripts': {'start': 'node server.js'}}))
            expected = ['"/inventory"', 'list_inventory', 'node server.js']
            old = baseline.analyze_repo_structure(directory)
            new = analyze_repo_structure(directory)
            old_context = '\n\n'.join(old['code_snippets'])[:2000]
            for mode in ('readme', 'user_manual', 'recommendations'):
                before = old_context if mode == 'readme' else ''
                after = select_evidence(new, mode, 2000)['context']
                cases.append({'padding_lines': padding, 'mode': mode, 'gold_facts': expected,
                              'baseline_recovered': sum(f in before for f in expected),
                              'improved_recovered': sum(f in after for f in expected),
                              'baseline_context_bytes': len(before.encode()),
                              'improved_context_bytes': len(after.encode())})
    # Separate local cache-stage test, not end-to-end generation acceleration.
    cold, warm = [], []
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        for index in range(100):
            (root / f'module_{index}.py').write_text(f'def function_{index}():\n    return {index}\n')
        for _ in range(20):
            _cache.clear()
            start = perf_counter()
            cached_analysis(root, 'synthetic-cache-fixture', 'fixed-commit')
            cold.append((perf_counter() - start) * 1000)
            start = perf_counter()
            cached_analysis(root, 'synthetic-cache-fixture', 'fixed-commit')
            warm.append((perf_counter() - start) * 1000)
    total = len(cases) * 3
    result = {'scope': 'Synthetic source-evidence recovery, NOT generated-document factual accuracy.',
              'context_budget_bytes': 2000, 'cases': cases,
              'baseline_recovered': sum(c['baseline_recovered'] for c in cases),
              'improved_recovered': sum(c['improved_recovered'] for c in cases), 'gold_fact_occurrences': total,
              'cache_microbenchmark': {'fixture_files': 100, 'repeats': 20,
                                       'cold_median_ms': statistics.median(cold),
                                       'warm_median_ms': statistics.median(warm),
                                       'cold_samples_ms': cold, 'warm_samples_ms': warm},
              'limitations': ['Three synthetic repositories; modes reuse the same facts.',
                             'Byte budgets do not establish matched provider token budgets.',
                             'No model outputs, human judgments, setup execution, or network timing.',
                             'Cache test excludes cloning, LLM generation, and network latency.']}
    output = ROOT / 'research/results/offline_evidence_results.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k not in {'cases', 'cache_microbenchmark'}}, indent=2))
    print('Cache medians (ms):', statistics.median(cold), statistics.median(warm))


if __name__ == '__main__':
    run()
