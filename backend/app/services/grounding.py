"""Runtime grounding checks on generated Markdown.

These are objective, source-checkable signals (does the cited file exist? does the
cited line range fit inside the file?). They do NOT prove a claim is semantically
correct; they catch fabricated paths and out-of-range citations.
"""
import re

CITATION = re.compile(r'\[([A-Za-z0-9_./\-]+\.[A-Za-z0-9]+):(\d+)(?:-(\d+))?\]')
CODE_SPAN = re.compile(r'`([^`\n]{2,120})`')
FILE_LIKE = re.compile(r'^(?:\./)?[A-Za-z0-9_.\-]+(?:/[A-Za-z0-9_.\-]+)*\.(?:py|js|jsx|ts|tsx|json|md|toml|txt|ya?ml|html|css|env|example|cfg|ini|sh)$')
DIR_LIKE = re.compile(r'^(?:\./)?[A-Za-z0-9_.\-]+(?:/[A-Za-z0-9_.\-]+)*/$')
# Files a doc may legitimately tell the reader to CREATE, so they are not fabrications.
CREATABLE = {'.env', '.env.local', '.env.example', 'requirements.txt', 'venv', '.venv'}


def _norm(path):
    return path[2:] if path.startswith('./') else path


def check_grounding(markdown, file_tree, file_lines=None):
    """Return citation validity and path-mention validity against a repository file list."""
    files = {_norm(p) for p in file_tree}
    dirs = set()
    for p in files:
        parts = p.split('/')
        dirs.update('/'.join(parts[:i]) for i in range(1, len(parts)))
    basenames = {p.rsplit('/', 1)[-1] for p in files}
    file_lines = file_lines or {}

    cites = CITATION.findall(markdown)
    valid_cites = 0
    bad_cites = []
    for path, start, end in cites:
        path = _norm(path)
        ok = path in files
        if ok and path in file_lines:
            ok = int(start) >= 1 and int(end or start) <= file_lines[path] and int(start) <= int(end or start)
        valid_cites += ok
        if not ok:
            bad_cites.append(f'{path}:{start}' + (f'-{end}' if end else ''))

    mentions, valid, bad = set(), 0, []
    for span in CODE_SPAN.findall(markdown):
        span = span.strip()
        if FILE_LIKE.match(span) or DIR_LIKE.match(span):
            mentions.add(_norm(span))
    for m in sorted(mentions):
        key = m.rstrip('/')
        ok = key in files or key in dirs or key in CREATABLE or ('/' not in key and key in basenames)
        valid += ok
        if not ok:
            bad.append(m)
    return {'citations_total': len(cites), 'citations_valid': valid_cites,
            'citation_validity': round(valid_cites / len(cites), 4) if cites else None,
            'path_mentions': len(mentions), 'paths_valid': valid,
            'path_validity': round(valid / len(mentions), 4) if mentions else None,
            'unverified_paths': bad[:20], 'invalid_citations': bad_cites[:20]}
