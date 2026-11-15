"""Objective, source-checkable documentation metrics (no LLM involved).

Gold facts are extracted from the FULL cloned repository by code independent of the
generator's evidence selector, then compared with the generated Markdown.

Metrics (RepoDocBench-inspired, see research/BENCHMARK_METHOD.md):
  api_coverage        covered public APIs / all public APIs          (paper: Coverage)
  script_recall       documented package.json scripts / all scripts
  env_recall          documented env-var names / all env-var names
  command_validity    valid shell commands / checkable shell commands
  path_validity       existing file paths / mentioned file paths     (hallucination = 1 - this)
  citation_validity   resolving [path:a-b] citations / citations
  doc info            words, headings, code blocks, tables           (paper: Doc Information)
"""
import ast
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from app.services.grounding import check_grounding  # noqa: E402

SKIP_DIRS = {'.git', 'node_modules', 'venv', '.venv', '__pycache__', 'dist', 'build', '.next', 'coverage'}
NON_API = {'test', 'tests', '__tests__', 'docs', 'doc', 'examples', 'example', 'scripts', 'benchmarks', 'fixtures', 'e2e', 'bin'}
TEXT_EXT = {'.py', '.js', '.jsx', '.ts', '.tsx', '.json', '.md', '.toml', '.txt', '.yaml', '.yml', '.cfg', '.ini', '.sh', '.html'}


def all_files(repo):
    base = Path(repo)
    out = []
    for root, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            out.append((Path(root) / f).relative_to(base).as_posix())
    return sorted(out)


def _api_file(rel):
    parts = rel.lower().split('/')
    n = parts[-1]
    return not (set(parts[:-1]) & NON_API or n.startswith('test_') or n.endswith(('_test.py', '.test.js', '.spec.js', '.test.ts', '.spec.ts', '.d.ts', '.min.js')))


def gold_facts(repo):
    base = Path(repo)
    files = all_files(repo)
    apis, scripts, env = set(), set(), set()
    for rel in files:
        path = base / rel
        ext = path.suffix.lower()
        name = path.name
        if path.stat().st_size > 400_000:
            continue
        if name == 'package.json':
            try:
                scripts.update(json.loads(path.read_text(encoding='utf-8', errors='replace')).get('scripts', {}).keys())
            except ValueError:
                pass
            continue
        if name.lower() in {'.env.example', '.env.sample', '.env.template', 'example.env', 'env.example', '.env.dist'}:
            for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
                m = re.match(r'\s*(?:export\s+)?([A-Z][A-Z0-9_]*)\s*=', line)
                if m:
                    env.add(m[1])
            continue
        if ext not in {'.py', '.js', '.jsx', '.ts', '.tsx', '.mjs', '.cjs'}:
            continue
        try:
            src = path.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        in_api = _api_file(rel)
        if ext == '.py':
            env.update(re.findall(r'os\.(?:getenv|environ\.get)\(\s*[\'"]([A-Z][A-Z0-9_]*)[\'"]', src) if in_api else [])
            env.update(re.findall(r'os\.environ\[\s*[\'"]([A-Z][A-Z0-9_]*)[\'"]\s*\]', src) if in_api else [])
            if in_api:
                try:
                    tree = ast.parse(src)
                except SyntaxError:
                    continue
                for node in tree.body:
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not node.name.startswith('_'):
                        apis.add(node.name)
        else:
            if in_api:
                env.update(re.findall(r'process\.env\.([A-Z][A-Z0-9_]*)', src))
                apis.update(re.findall(r'(?:^|\n)\s*export\s+(?:default\s+)?(?:async\s+)?(?:function\*?|class|const|let|var)\s+([A-Za-z_$][\w$]*)', src))
                apis.update(re.findall(r'(?:^|\n)\s*(?:module\.)?exports\.([A-Za-z_$][\w$]*)\s*=', src))
                apis.update(re.findall(r'(?:^|\n)(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(', src))
                apis.update(re.findall(r'(?:^|\n)class\s+([A-Z][\w$]*)', src))
    apis = {a for a in apis if len(a) > 2 and not a.startswith('_')}
    return {'files': files, 'apis': sorted(apis), 'scripts': sorted(scripts), 'env_vars': sorted(env),
            'file_lines': {}}


def _mentioned(name, text):
    return re.search(r'(?<![A-Za-z0-9_$])' + re.escape(name) + r'(?![A-Za-z0-9_$])', text) is not None


CODE_BLOCK = re.compile(r'```[^\n]*\n(.*?)```', re.S)


def command_validity(doc, gold):
    """Check commands in fenced code blocks that we can verify against the repository."""
    files = set(gold['files'])
    scripts = set(gold['scripts'])
    checked, valid, bad = 0, 0, []
    for block in CODE_BLOCK.findall(doc):
        for raw in block.splitlines():
            line = raw.strip().lstrip('$').strip()
            m = re.match(r'(?:npm|pnpm|yarn)\s+run\s+([\w:.\-]+)', line)
            if m:
                checked += 1
                ok = m[1] in scripts
            elif re.match(r'(?:npm|pnpm|yarn)\s+(start|test)\b', line):
                checked += 1
                ok = line.split()[1] in scripts
            elif re.match(r'pip3?\s+install\s+-r\s+(\S+)', line):
                checked += 1
                ok = re.match(r'pip3?\s+install\s+-r\s+(\S+)', line)[1].lstrip('./') in files
            elif re.match(r'(?:python3?|node)\s+(?!-m\b)([\w./\-]+\.(?:py|js|mjs|ts))', line):
                target = re.match(r'(?:python3?|node)\s+(?!-m\b)([\w./\-]+\.(?:py|js|mjs|ts))', line)[1].lstrip('./')
                checked += 1
                ok = target in files
            else:
                continue
            valid += ok
            if not ok:
                bad.append(line[:80])
    return {'checked': checked, 'valid': valid, 'rate': round(valid / checked, 4) if checked else None, 'invalid': bad[:10]}


def doc_info(doc):
    return {'words': len(doc.split()),
            'headings': len(re.findall(r'(?m)^#{1,6}\s', doc)),
            'code_blocks': len(CODE_BLOCK.findall(doc)),
            'tables': len(re.findall(r'(?m)^\|[\s:\-|]+\|\s*$', doc)),
            'diagrams': len(re.findall(r'```mermaid', doc)),
            'looks_truncated': (not doc.rstrip().endswith(('.', '```', ')', '|', '*', '`', '!', ':', '-', '>'))) if doc.strip() else True}


def score_document(doc, gold, mode):
    api = [a for a in gold['apis'] if _mentioned(a, doc)]
    scr = [s for s in gold['scripts'] if _mentioned(s, doc)]
    env = [e for e in gold['env_vars'] if _mentioned(e, doc)]
    ground = check_grounding(doc, gold['files'])
    rate = lambda n, d: round(n / d, 4) if d else None  # noqa: E731  (None = undefined, never a perfect score)
    return {'api_total': len(gold['apis']), 'api_covered': len(api), 'api_coverage': rate(len(api), len(gold['apis'])),
            'script_total': len(gold['scripts']), 'script_recall': rate(len(scr), len(gold['scripts'])),
            'env_total': len(gold['env_vars']), 'env_recall': rate(len(env), len(gold['env_vars'])),
            'command': command_validity(doc, gold), 'grounding': ground, 'info': doc_info(doc)}
