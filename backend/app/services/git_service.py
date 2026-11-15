"""Bounded deterministic analysis; repository code is never executed."""
import ast
import copy
import hashlib
import json
import os
import re
import shutil
import tempfile
import threading
from collections import OrderedDict
from pathlib import Path

IGNORED_DIRS = {'.git', 'node_modules', 'venv', '.venv', '__pycache__', 'dist', 'build', '.next', '.pytest_cache'}
ALLOWED_EXTENSIONS = {'.py', '.js', '.jsx', '.ts', '.tsx', '.json', '.md', '.toml', '.txt', '.yaml', '.yml'}
MAX_FILE_BYTES, MAX_FILES, MAX_EVIDENCE = 128_000, 2000, 4000
ANALYZER_VERSION = 'structured-v2'
NON_API_PARTS = {'test', 'tests', '__tests__', 'docs', 'doc', 'examples', 'example', 'scripts', 'benchmarks', 'fixtures'}
JS_EXPORT = re.compile(r'export\s+(?:default\s+)?(?:async\s+)?(?:function\*?|class|const|let|var)\s+([A-Za-z_$][\w$]*)|(?:module\.)?exports\.([A-Za-z_$][\w$]*)\s*=')
JS_ROUTE = re.compile(r"\b(?:app|router|server)\.(get|post|put|patch|delete)\(\s*['\"`]([^'\"`]+)['\"`]")


def is_api_path(rel):
    parts = rel.lower().split('/')
    name = parts[-1]
    return not (set(parts[:-1]) & NON_API_PARTS or name.startswith('test_')
                or name.endswith(('_test.py', '.test.js', '.spec.js', '.test.ts', '.spec.ts')))
_cache = OrderedDict()
_cache_lock = threading.Lock()


def clone_repo(repo_url):
    import git
    temp_dir = tempfile.mkdtemp(prefix='repodoc_')
    try:
        # GitPython's kill_after_timeout option is unsupported on Windows.
        git.Repo.clone_from(repo_url, temp_dir, depth=1)
        return temp_dir
    except Exception as exc:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise RuntimeError('Repository clone failed or timed out.') from exc


def repository_commit(repo_path):
    import git
    return git.Repo(repo_path).head.commit.hexsha


def cached_analysis(repo_path, repo_url, commit):
    """Immutable analysis LRU; caller obtains actual HEAD from a fresh clone.

    Acquisition is still needed to discover freshness. No generated-output cache.
    """
    key = (repo_url, commit, ANALYZER_VERSION)
    with _cache_lock:
        if key in _cache:
            _cache.move_to_end(key)
            return copy.deepcopy(_cache[key]), True
    result = analyze_repo_structure(repo_path)
    with _cache_lock:
        _cache[key] = copy.deepcopy(result)
        _cache.move_to_end(key)
        while len(_cache) > 4:
            _cache.popitem(last=False)
    return result, False


def analyze_repo_structure(repo_path):
    base = Path(repo_path).resolve()
    paths, stack, env_vars, symbols, evidence, warnings = [], set(), set(), [], [], []
    api_index, routes, file_lines = {}, [], {}
    scanned = 0

    def add(path, start, end, kind, text):
        if len(evidence) >= MAX_EVIDENCE:
            return
        # Bound at complete line boundaries; metadata still identifies original range.
        bounded = []
        for line in text.splitlines():
            if sum(len(s) + 1 for s in bounded) + len(line) > 4000:
                break
            bounded.append(line)
        text = '\n'.join(bounded)
        if not text:
            return
        identity = f'{path}:{start}-{end}:{kind}:{text}'
        evidence.append({'id': hashlib.sha256(identity.encode()).hexdigest()[:12],
                         'path': path, 'start_line': start, 'end_line': end,
                         'kind': kind, 'text': text})

    for root, dirs, files in os.walk(base):
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_DIRS and not Path(root, d).is_symlink())
        for name in sorted(files):
            path = Path(root, name)
            if path.is_symlink():
                continue
            scanned += 1
            if scanned > MAX_FILES:
                warnings.append(f'Inventory limited to {MAX_FILES} files.')
                break
            rel = path.relative_to(base).as_posix()
            paths.append(rel)
            if name.startswith('.env'):
                if path.stat().st_size <= MAX_FILE_BYTES:
                    for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
                        match = re.match(r'\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=', line)
                        if match:
                            env_vars.add(match[1])
                continue
            if (path.suffix.lower() not in ALLOWED_EXTENSIONS and name != 'Dockerfile') or name.endswith(('lock.json', '-lock.yaml')):
                continue
            try:
                if path.stat().st_size > MAX_FILE_BYTES:
                    warnings.append(f'Skipped oversized file: {rel}')
                    continue
                source = path.read_text(encoding='utf-8', errors='replace')
                if '\x00' in source:
                    continue
            except OSError:
                warnings.append(f'Unreadable file: {rel}')
                continue
            lines = source.splitlines()
            file_lines[rel] = len(lines)
            if name == 'package.json':
                try:
                    package = json.loads(source)
                    stack.add('Node.js')
                    deps = {**package.get('dependencies', {}), **package.get('devDependencies', {})}
                    for dep, label in [('react', 'React'), ('express', 'Express.js'), ('next', 'Next.js'), ('tailwindcss', 'Tailwind CSS')]:
                        if dep in deps:
                            stack.add(label)
                    for script, command in package.get('scripts', {}).items():
                        line = next((i for i, value in enumerate(lines, 1) if json.dumps(script) + ':' in value), 1)
                        add(rel, line, line, 'command', f'package script {script}: {command}')
                    add(rel, 1, len(lines), 'manifest', json.dumps({'name': package.get('name'), 'dependencies': deps}, sort_keys=True))
                except (ValueError, TypeError, AttributeError):
                    warnings.append(f'Invalid package manifest: {rel}')
            elif name in {'requirements.txt', 'pyproject.toml'}:
                stack.add('Python')
                add(rel, 1, len(lines), 'manifest', source)
                for dep, label in [('fastapi', 'FastAPI'), ('flask', 'Flask'), ('langchain', 'LangChain')]:
                    if re.search(r'(?im)^\s*["\x27]?' + dep + r'(?:[\s\[=<>~"\x27]|$)', source):
                        stack.add(label)
            elif path.suffix == '.py':
                stack.add('Python')
                try:
                    tree = ast.parse(source)
                except SyntaxError:
                    warnings.append(f'Python parse failed: {rel}')
                    continue
                if is_api_path(rel):
                    names = []
                    for top in tree.body:
                        if isinstance(top, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not top.name.startswith('_'):
                            label = top.name
                            if isinstance(top, ast.ClassDef):
                                methods = [m.name for m in top.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and not m.name.startswith('_')][:6]
                                if methods:
                                    label += '(' + ', '.join(methods) + ')'
                            names.append(label)
                    if names:
                        api_index[rel] = names
                for node in ast.walk(tree):
                    if isinstance(node, (ast.Import, ast.ImportFrom)):
                        text = ast.get_source_segment(source, node) or ''
                        add(rel, node.lineno, node.end_lineno, 'import', text)
                        for dep, label in [('fastapi', 'FastAPI'), ('flask', 'Flask'), ('langchain', 'LangChain')]:
                            if re.search(r'\b' + dep + r'(?:\b|_)', text):
                                stack.add(label)
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        symbols.append(f'{rel}:{node.lineno}:{node.name}')
                        start = min([node.lineno] + [d.lineno for d in node.decorator_list])
                        end = min(node.end_lineno, start + 20)
                        decorators = [ast.unparse(d) for d in node.decorator_list]
                        kind = 'api' if any(re.search(r'\.(get|post|put|patch|delete|route)\(', d) for d in decorators) else 'symbol'
                        if kind == 'api' and is_api_path(rel):
                            routes.extend(f'{rel}: @{d}' for d in decorators if re.search(r'\.(get|post|put|patch|delete|route)\(', d))
                        add(rel, start, end, kind, '\n'.join(lines[start - 1:end]))
                    if isinstance(node, ast.Call) and ast.unparse(node.func) in {'os.getenv', 'os.environ.get'}:
                        if node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                            env_vars.add(node.args[0].value)
                    if isinstance(node, ast.Subscript) and ast.unparse(node.value) == 'os.environ':
                        if isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str):
                            env_vars.add(node.slice.value)
            elif path.suffix in {'.js', '.jsx', '.ts', '.tsx'}:
                for start in range(0, min(len(lines), 240), 30):
                    add(rel, start + 1, min(start + 30, len(lines)), 'source', '\n'.join(lines[start:start + 30]))
                env_vars.update(re.findall(r'(?:process\.env|import\.meta\.env)\.([A-Z][A-Z0-9_]*)', source))
                if is_api_path(rel):
                    exported = sorted({a or b for a, b in JS_EXPORT.findall(source)})
                    if exported:
                        api_index[rel] = exported[:40]
                    routes.extend(f'{rel}: {m.upper()} {r}' for m, r in JS_ROUTE.findall(source))
            elif name.lower() in {'readme.md', 'dockerfile', 'docker-compose.yml', 'compose.yaml'}:
                add(rel, 1, min(40, len(lines)), 'overview' if name.lower() == 'readme.md' else 'config', '\n'.join(lines[:40]))
        if scanned > MAX_FILES:
            break
    if len(evidence) >= MAX_EVIDENCE:
        warnings.append(f'Evidence limited to {MAX_EVIDENCE} units.')
    return {'file_tree': paths, 'tech_stack': sorted(stack), 'env_vars': sorted(env_vars),
            'ast_symbols': sorted(symbols), 'evidence': evidence,
            'api_index': api_index, 'routes': routes[:150], 'file_lines': file_lines,
            'code_snippets': [e['text'] for e in evidence[:5]], 'warnings': warnings,
            'analyzer_version': ANALYZER_VERSION}


def build_index_block(analysis, max_bytes):
    """Compact inventory of every public symbol/route; names only, so breadth is cheap."""
    lines = ['Directory layout (top level):']
    top = {}
    for path in analysis.get('file_tree', []):
        head = path.split('/')[0] if '/' in path else '.'
        top[head] = top.get(head, 0) + 1
    lines.append(', '.join(f'{k}/ ({v} files)' if k != '.' else f'root ({v} files)' for k, v in sorted(top.items())[:25]))
    lines.append('Public API inventory (path: symbols):')
    lines.extend(f'{p}: {", ".join(n)}' for p, n in sorted(analysis.get('api_index', {}).items()))
    if analysis.get('routes'):
        lines.append('Routes:')
        lines.extend(analysis['routes'])
    block, used = [], 0
    for line in lines:
        size = len(line.encode('utf-8')) + 1
        if used + size > max_bytes:
            block.append('... (inventory truncated by budget)')
            break
        block.append(line)
        used += size
    text = '\n'.join(block) + '\n\n'
    return text, len(text.encode('utf-8'))


def select_evidence(analysis, mode='readme', max_bytes=12000, index_share=0.0):
    """Mode-aware byte budget (not a claimed token count), with file diversity.

    index_share reserves part of the budget for a names-only public API inventory (v2).
    """
    index_text, index_used = '', 0
    if index_share > 0:
        index_text, index_used = build_index_block(analysis, int(max_bytes * index_share))
        max_bytes -= index_used
    priorities = {
        'readme': {'overview': 9, 'api': 8, 'command': 8, 'manifest': 7, 'symbol': 5},
        'user_manual': {'command': 10, 'config': 9, 'manifest': 8, 'api': 5, 'overview': 4},
        'recommendations': {'api': 9, 'symbol': 8, 'source': 7, 'config': 7, 'manifest': 6},
    }[mode]
    ranked = sorted(analysis.get('evidence', []), key=lambda e: (-priorities.get(e['kind'], 1), e['path'], e['start_line'], e['id']))
    selected, blocks, used, seen, selected_ids = [], [], 0, set(), set()
    for diversify in (True, False):
        for item in ranked:
            if item['id'] in selected_ids or (diversify and item['path'] in seen):
                continue
            block = f"[{item['path']}:{item['start_line']}-{item['end_line']}] ({item['kind']})\n{item['text']}\n\n"
            size = len(block.encode('utf-8'))
            if used + size > max_bytes:
                continue
            selected.append(item)
            blocks.append(block)
            used += size
            seen.add(item['path'])
            selected_ids.add(item['id'])
    return {'context': index_text + ''.join(blocks), 'selected': selected, 'context_bytes': used + index_used,
            'index_bytes': index_used, 'available_units': len(ranked), 'selected_units': len(selected)}


def cleanup_repo(repo_path):
    if os.path.exists(repo_path):
        shutil.rmtree(repo_path, ignore_errors=True)
