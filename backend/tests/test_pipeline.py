import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app.schemas import RepoRequest
from app.services.git_service import analyze_repo_structure, select_evidence, cached_analysis, _cache
from app.services.ai_service import build_prompt, generate_docs_with_metrics


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / 'package.json').write_text(json.dumps({'description': 'react is mentioned but not installed', 'scripts': {'start': 'node index.js'}, 'dependencies': {'express': '5'}}))
        (self.root / 'service.py').write_text('import os\nfrom fastapi import FastAPI\napp = FastAPI()\n' + '# padding\n' * 400 + '@app.get("/late")\ndef late_endpoint():\n    return os.getenv("API_TOKEN")\n')
        (self.root / '.env').write_text('API_TOKEN=do-not-forward-this-secret\n')

    def tearDown(self):
        self.temp.cleanup()

    def test_structural_facts_beyond_prefix_and_manifest_precision(self):
        result = analyze_repo_structure(self.root)
        self.assertIn('FastAPI', result['tech_stack'])
        self.assertNotIn('React', result['tech_stack'])
        self.assertIn('API_TOKEN', result['env_vars'])
        self.assertTrue(any(e['kind'] == 'api' and '/late' in e['text'] for e in result['evidence']))
        self.assertNotIn('do-not-forward-this-secret', json.dumps(result))

    def test_budget_all_modes_and_braces_in_feedback(self):
        result = analyze_repo_structure(self.root)
        for mode in ('readme', 'user_manual', 'recommendations'):
            prompt, selection = build_prompt('fixture', result, mode, 'Use {literal} braces', 2000)
            self.assertIn('Use {literal} braces', prompt)
            self.assertIn('/late', prompt)
            self.assertEqual(selection['context_bytes'], len(selection['context'].encode()))
            self.assertLessEqual(selection['context_bytes'], 2000)

    def test_parse_error_and_oversize_reported(self):
        (self.root / 'broken.py').write_text('def broken(')
        (self.root / 'huge.py').write_text('x' * 130000)
        warnings = analyze_repo_structure(self.root)['warnings']
        self.assertTrue(any('parse failed' in w for w in warnings))
        self.assertTrue(any('oversized' in w for w in warnings))

    def test_commit_cache_invalidation_and_copy_isolation(self):
        _cache.clear()
        first, hit = cached_analysis(self.root, 'fixture', 'commit-a')
        self.assertFalse(hit)
        first['file_tree'].clear()
        second, hit = cached_analysis(self.root, 'fixture', 'commit-a')
        self.assertTrue(hit)
        self.assertTrue(second['file_tree'])
        _, hit = cached_analysis(self.root, 'fixture', 'commit-b')
        self.assertFalse(hit)

    def test_invalid_modes_rejected(self):
        with self.assertRaises(ValueError):
            RepoRequest(repo_url='https://github.com/a/b', mode='unknown')

    def test_provider_usage_exposed_without_estimation(self):
        result = analyze_repo_structure(self.root)
        fake = SimpleNamespace(content='Documentation', usage_metadata={'input_tokens': 100, 'output_tokens': 20, 'total_tokens': 120})
        with patch.dict('os.environ', {'GEMINI_API_KEY': 'test'}), patch('app.services.llm._build') as model:
            model.return_value.invoke.return_value = fake
            text, metrics = generate_docs_with_metrics('fixture', result, 'readme')
        self.assertEqual(text, 'Documentation')
        self.assertEqual(metrics['total_tokens'], 120)
        self.assertGreaterEqual(metrics['generation_ms'], 0)

    def test_api_integration_and_validation_without_network(self):
        import app.main as main
        from fastapi import HTTPException
        with self.assertRaises(HTTPException):
            main.generate_docs(RepoRequest(repo_url='https://github.com/a/b/tree/main'))
        result = analyze_repo_structure(self.root)
        with patch.object(main, 'clone_repo', return_value=str(self.root)), patch.object(main, 'repository_commit', return_value='abc123'), patch.object(main, 'cached_analysis', return_value=(result, False)), patch.object(main, 'cleanup_repo'), patch.object(main, 'generate_docs_with_metrics', return_value=('docs', {'generation_ms': 1})):
            response = main.generate_docs(RepoRequest(repo_url='https://github.com/a/b'))
        self.assertEqual(response.commit, 'abc123')
        self.assertEqual(response.metrics['quality_evaluation'], 'not_evaluated')
        self.assertGreaterEqual(response.metrics['total_ms'], 0)

    def test_stable_selection_and_source_ranges(self):
        first = analyze_repo_structure(self.root)
        second = analyze_repo_structure(self.root)
        self.assertEqual(first, second)
        for item in select_evidence(first)['selected']:
            self.assertTrue((self.root / item['path']).is_file())
            self.assertGreaterEqual(item['start_line'], 1)
            self.assertGreaterEqual(item['end_line'], item['start_line'])

    def test_api_inventory_lists_public_symbols_and_routes_within_budget(self):
        (self.root / 'lib.py').write_text('def public_fn():\n    pass\n\ndef _private():\n    pass\n\nclass Widget:\n    def run(self):\n        pass\n')
        (self.root / 'tests').mkdir()
        (self.root / 'tests' / 'test_lib.py').write_text('def test_only():\n    pass\n')
        result = analyze_repo_structure(self.root)
        self.assertIn('public_fn', result['api_index']['lib.py'])
        self.assertIn('Widget(run)', result['api_index']['lib.py'])
        self.assertNotIn('_private', ' '.join(result['api_index']['lib.py']))
        self.assertNotIn('tests/test_lib.py', result['api_index'])
        selection = select_evidence(result, 'readme', 3000, index_share=0.3)
        self.assertIn('Public API inventory', selection['context'])
        self.assertIn('public_fn', selection['context'])
        self.assertLessEqual(selection['context_bytes'], 3000)
        self.assertEqual(selection['context_bytes'], len(selection['context'].encode()))

    def test_grounding_flags_fabricated_paths_and_bad_citations(self):
        from app.services.grounding import check_grounding
        doc = 'Run `service.py` and see `src/ghost.py`. Defined in [service.py:1-3] and [service.py:900-901] and [nope.py:1-2].'
        report = check_grounding(doc, ['service.py', 'package.json'], {'service.py': 405})
        self.assertEqual(report['path_mentions'], 2)
        self.assertEqual(report['paths_valid'], 1)
        self.assertIn('src/ghost.py', report['unverified_paths'])
        self.assertEqual((report['citations_total'], report['citations_valid']), (3, 1))
        empty = check_grounding('No paths here.', ['a.py'])
        self.assertIsNone(empty['path_validity'])  # undefined, never a perfect score


if __name__ == '__main__':
    unittest.main()
