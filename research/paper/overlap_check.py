"""Local text-overlap check (NOT iThenticate): compares the paper's sentences against every source text available locally.
It reports sentences that share a long run of identical words with any source, and the share of 6-word sequences found in sources.
Run: .venv/Scripts/python.exe research/paper/overlap_check.py
"""
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRATCH = Path(r'C:/Users/PALAKG~1/AppData/Local/Temp/claude')


def words(t):
    return re.findall(r"[a-z0-9]+(?:[-'][a-z0-9]+)*", t.lower())


# ---- paper text (without references)
node = subprocess.run(['node', '-e', "const p=require('./paper_text.js');const out=[p.abstract];for(const b of p.blocks){if(typeof b.x==='string')out.push(b.x);else if(Array.isArray(b.x))out.push(...b.x);if(b.c)out.push(b.c);if(b.title)out.push(b.title);if(b.lines&&b.t==='alg')out.push(b.lines.join(' '));}console.log(JSON.stringify(out));"],
                      cwd=HERE, capture_output=True, text=True, encoding='utf-8')
paper = json.loads(node.stdout)
paper = [re.sub(r'\[\[\w+\]\]', '', t) for t in paper]
sentences = [s.strip() for t in paper for s in re.split(r'(?<=[.!?])\s+(?=[A-Z])', t) if len(words(s)) >= 8]

# ---- sources
sources = {}
corp = json.loads((HERE / 'source_corpus.json').read_text(encoding='utf-8'))
for k, v in corp.items():
    if v.get('abstract'):
        sources[f'abstract {k}'] = v['abstract']
for f in SCRATCH.glob('**/ref2.txt'):
    sources['RepoDoc full text'] = f.read_text(encoding='utf-8', errors='ignore').replace('\x00', '')
    break
import pymupdf  # noqa: E402
for name, path in [('own report (pdf)', ROOT / 'research/report/RepoDocAI_Minor_Project_Report.pdf'), ('previous paper draft pdf', ROOT / 'output/pdf/RepoDocAI_Research_Draft.pdf'),
                   ('springer-style draft pdf', ROOT / 'output/pdf/RepoDocAI_Springer_Style_Draft.pdf')]:
    if path.exists():
        sources[name] = '\n'.join(p.get_text() for p in pymupdf.open(path))
for md in ['research/PAPER_DRAFT.md', 'research/PAPER_SPRINGER_STYLE_DRAFT.md', 'research/FINAL_PAPER_DRAFT.md']:
    if (ROOT / md).exists():
        sources[md] = (ROOT / md).read_text(encoding='utf-8')
cls = Path(r'C:/Users/Palak Gupta/Desktop/RagBased_Research paper_final.docx')
if cls.exists():
    x = zipfile.ZipFile(cls).read('word/document.xml').decode('utf8')
    sources['classmate paper'] = ' '.join(re.findall(r'<w:t[^>]*>(.*?)</w:t>', x))
guide = ROOT / 'research/study_guide/RepoDocAI_Study_Guide.pdf'
if guide.exists():
    sources['study guide'] = '\n'.join(p.get_text() for p in pymupdf.open(guide))

N = 6
shingles = {}
tokens = {}
for name, text in sources.items():
    w = words(text)
    tokens[name] = w
    shingles[name] = {tuple(w[i:i + N]) for i in range(len(w) - N + 1)}


def longest_run(sw, sw_set_name):
    """longest consecutive run of words of sentence sw that also appears consecutively in source."""
    src = tokens[sw_set_name]
    best = 0
    idx = {}
    for i, w in enumerate(src):
        idx.setdefault(w, []).append(i)
    for i in range(len(sw)):
        for j in idx.get(sw[i], []):
            k = 0
            while i + k < len(sw) and j + k < len(src) and sw[i + k] == src[j + k]:
                k += 1
            best = max(best, k)
    return best


report = []
total_sh = hit_sh = 0
for s in sentences:
    w = words(s)
    sh = [tuple(w[i:i + N]) for i in range(len(w) - N + 1)]
    total_sh += len(sh)
    found = {n for n, S in shingles.items() if any(x in S for x in sh)}
    hit_sh += sum(1 for x in sh if any(x in S for S in shingles.values()))
    if found:
        best = max(((longest_run(w, n), n) for n in found))
        report.append((best[0], best[1], s))
report.sort(reverse=True)
EXTERNAL = [n for n in sources if n.startswith('abstract') or n in ('RepoDoc full text', 'classmate paper')]
ext_hit = 0
ext_report = []
for s_ in sentences:
    w_ = words(s_)
    sh_ = [tuple(w_[i:i + N]) for i in range(len(w_) - N + 1)]
    ext_hit += sum(1 for x in sh_ if any(x in shingles[n] for n in EXTERNAL))
    fnd = [n for n in EXTERNAL if any(x in shingles[n] for x in sh_)]
    if fnd:
        b_ = max((longest_run(w_, n), n) for n in fnd)
        ext_report.append((b_[0], b_[1], s_))
ext_report.sort(reverse=True)
print(f'EXTERNAL sources only: 6-word sequences shared = {ext_hit}/{total_sh} = {100 * ext_hit / max(1, total_sh):.1f}%')
for run, src, s_ in ext_report[:12]:
    print(f'   ext [{run:2d} words | {src}] {s_[:150]}')
print(f'sentences checked: {len(sentences)}   6-word sequences shared with any source: {hit_sh}/{total_sh} = {100 * hit_sh / max(1, total_sh):.1f}%')
print('sources compared:', ', '.join(sources))
print('\nlongest identical word runs per sentence (top 40):')
for run, src, s in report[:40]:
    print(f'[{run:2d} words | {src}] {s[:170]}')
json.dump([{'run': r, 'source': n, 'sentence': s} for r, n, s in report], open(HERE / 'overlap_report.json', 'w', encoding='utf-8'), indent=1)
