"""Two controlled live calls on synthetic source, never local project secrets.

Records usability and telemetry, not a statistical quality comparison.
Run from repository root using the backend virtual environment.
"""
import importlib.util
import json
import sys
from pathlib import Path
from time import perf_counter
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from app.services.ai_service import generate_docs_with_metrics
from app.services.git_service import analyze_repo_structure


def run():
    load_dotenv(ROOT / 'backend/.env')
    fixture = ROOT / 'research/fixtures/live_smoke'
    fixture.mkdir(parents=True, exist_ok=True)
    (fixture / 'main.py').write_text('from fastapi import FastAPI\napp = FastAPI()\n' + '# padding\n' * 200 + '@app.get("/inventory")\ndef list_inventory():\n    return []\n', encoding='utf-8')
    (fixture / 'package.json').write_text(json.dumps({'scripts': {'start': 'node server.js'}}), encoding='utf-8')
    spec = importlib.util.spec_from_file_location('baseline_git', ROOT / 'research/baseline/git_service.py')
    old_git = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old_git)
    spec = importlib.util.spec_from_file_location('baseline_ai', ROOT / 'research/baseline/ai_service.py')
    old_ai = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old_ai)
    # Preserve baseline prompts, but bound the smoke attempt to avoid retry hangs.
    provider = old_ai.ChatGoogleGenerativeAI
    old_ai.ChatGoogleGenerativeAI = lambda **kwargs: provider(**kwargs, timeout=30, max_retries=0)
    output = ROOT / 'research/results'
    output.mkdir(parents=True, exist_ok=True)
    records = []
    for method in ('baseline', 'improved'):
        started = perf_counter()
        record = {'method': method, 'mode': 'user_manual', 'fixture': 'synthetic only'}
        try:
            if method == 'baseline':
                text = old_ai.generate_multi_mode_docs('inventory-fixture', old_git.analyze_repo_structure(str(fixture)), 'user_manual')
                metrics = {'input_tokens': None, 'output_tokens': None}
            else:
                text, metrics = generate_docs_with_metrics('inventory-fixture', analyze_repo_structure(fixture), 'user_manual', context_bytes=2000)
            (output / f'live_{method}_manual.md').write_text(text, encoding='utf-8')
            record.update({'success': True, 'metrics': metrics, 'literal_command_present': 'node server.js' in text,
                           'note': 'String presence is not factual accuracy or setup success.'})
        except Exception as exc:
            record.update({'success': False, 'error_type': type(exc).__name__, 'error': str(exc)[:500]})
        record['elapsed_ms'] = (perf_counter() - started) * 1000
        records.append(record)
    (output / 'live_smoke_results.json').write_text(json.dumps(records, indent=2), encoding='utf-8')
    print(json.dumps(records, indent=2))


if __name__ == '__main__':
    run()
