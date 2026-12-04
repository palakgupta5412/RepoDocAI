"""Figures for the minor-project report (Times New Roman, page width ~5.6 in).
Data-driven figures read research/results/raw; diagrams are drawn here.
Run: .venv/Scripts/python.exe scripts/make_report_figures.py  -> research/report/figures/*.png
"""
import json
import random
import statistics as st
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
NL = chr(10)
from matplotlib.patches import FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'research' / 'results' / 'raw'
OUT = ROOT / 'research' / 'report' / 'figures'
OUT.mkdir(parents=True, exist_ok=True)
GRAY, ORANGE, BLUE, NAVY = '#8d949b', '#e4572e', '#2f6690', '#0f1b2d'
plt.rcParams.update({'font.family': 'serif', 'font.serif': ['Times New Roman', 'DejaVu Serif'], 'font.size': 9,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.linewidth': 0.7})
random.seed(7)

gens = [json.loads(p.read_text(encoding='utf-8')) for p in (RAW / 'gen').glob('*.json')]
judges = [json.loads(p.read_text(encoding='utf-8')) for p in (RAW / 'judge').glob('*.json')]


def cells(method, mode, budget=12000):
    return {g['repo']: g for g in gens if g['method'] == method and g['mode'] == mode and g['budget'] == budget and g['rep'] == 0 and g['success']}


def metric(g, key):
    s = g['scores']
    return {'api': s['api_coverage'], 'env': s['env_recall'], 'path': s['grounding']['path_validity'], 'cmd': s['command']['rate']}[key]


def mean_ci(vals, n=3000):
    v = [x for x in vals if x is not None]
    if len(v) < 2:
        return (v[0] if v else 0), 0, 0
    boots = sorted(st.mean(random.choices(v, k=len(v))) for _ in range(n))
    m = st.mean(v)
    return m, m - boots[int(.025 * n)], boots[int(.975 * n) - 1] - m


def new(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_axis_off()
    return fig, ax


def box(ax, x, y, w, h, text, fc='#eef2f5', ec='#333', fs=8.5, bold=False, color='#111'):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.06', fc=fc, ec=ec, lw=0.8))
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fs, fontweight='bold' if bold else 'normal', color=color, linespacing=1.25)


def arrow(ax, x1, y1, x2, y2, text=None, off=0.07):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle='-|>', lw=0.9, color='#222'))
    if text:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + off, text, ha='center', va='bottom', fontsize=7.5, style='italic')


def save(fig, name):
    fig.savefig(OUT / name, dpi=250, bbox_inches='tight', pad_inches=0.04)
    plt.close(fig)


# ---------- Figure 1.1 overview ----------
fig, ax = new(6.0, 2.5)
ax.set_xlim(0, 10)
ax.set_ylim(0, 4.2)
box(ax, 0.05, 1.45, 2.5, 1.3, 'Public GitHub' + NL + 'repository URL' + NL + 'and chosen mode', '#eef2f5', bold=True, fs=8.5)
box(ax, 3.3, 0.9, 3.2, 2.4, 'RepoDoc AI' + NL + NL + 'repository analysis' + NL + 'public interface inventory' + NL + 'budgeted evidence selection' + NL + 'grounded generation' + NL + 'reference checking', '#fdeee8')
for i, t in enumerate(['README', 'User manual', 'Maintenance audit']):
    y = 2.75 - i * 1.3
    box(ax, 7.6, y, 2.3, 0.95, t, '#dceaf5', bold=True)
    arrow(ax, 6.5, 2.1, 7.6, y + 0.47)
arrow(ax, 2.55, 2.1, 3.3, 2.1)
save(fig, 'fig_1_1_overview.png')

# ---------- Figure 3.1 tokens per run ----------
fig, ax = plt.subplots(figsize=(5.6, 2.8))
names = ['RepoAgent', 'CodeWiki', 'RepoDoc', 'RepoDoc AI\n(one document)']
vals = [4704, 5311, 780, 6.2]
cols = [GRAY, GRAY, GRAY, ORANGE]
bars = ax.bar(names, vals, color=cols, width=0.55)
ax.set_yscale('log')
ax.set_ylabel('Tokens per run (thousands, log scale)')
for b, v in zip(bars, vals):
    ax.text(b.get_x() + b.get_width() / 2, v * 1.15, f'{v:,.1f}K' if v < 100 else f'{v:,.0f}K', ha='center', fontsize=8.5)
ax.set_ylim(1, 20000)
save(fig, 'fig_3_1_tokens.png')

# ---------- Figure 4.1 architecture ----------
def lab(ax, x, y, text):
    ax.text(x, y, text, ha='center', va='center', fontsize=7.2, style='italic', bbox=dict(fc='white', ec='none', pad=1.2))


fig, ax = new(6.0, 3.9)
ax.set_xlim(0, 10)
ax.set_ylim(0, 6.4)
ax.add_patch(FancyBboxPatch((0.05, 0.4), 2.3, 5.6, boxstyle='round,pad=0.02,rounding_size=0.08', fc='#f4f6f8', ec='#555', lw=0.8))
ax.text(1.2, 5.7, 'Client (browser)', ha='center', fontsize=9, fontweight='bold')
for i, t in enumerate(['URL form and' + NL + 'mode selector', 'Refinement' + NL + 'feedback box', 'Markdown preview,' + NL + 'run metrics panel', 'Copy and export' + NL + '(Markdown, PDF)', 'Recent repository' + NL + 'history']):
    box(ax, 0.2, 4.55 - i * 0.98, 2.0, 0.75, t, '#ffffff', fs=7.6)
ax.add_patch(FancyBboxPatch((3.5, 0.4), 3.4, 5.6, boxstyle='round,pad=0.02,rounding_size=0.08', fc='#fdeee8', ec='#555', lw=0.8))
ax.text(5.2, 5.7, 'Backend service (FastAPI)', ha='center', fontsize=9, fontweight='bold')
for i, t in enumerate(['Request validation', 'Shallow clone and cleanup', 'Deterministic analyzer', 'Inventory and evidence selector', 'Prompt builder', 'Grounding validator, telemetry']):
    box(ax, 3.65, 4.75 - i * 0.84, 3.1, 0.62, t, '#ffffff', fs=7.4)
ax.add_patch(FancyBboxPatch((8.0, 3.2), 1.95, 2.8, boxstyle='round,pad=0.02,rounding_size=0.08', fc='#e6f4ea', ec='#555', lw=0.8))
ax.text(8.97, 5.7, 'GitHub', ha='center', fontsize=9, fontweight='bold')
box(ax, 8.15, 3.6, 1.65, 1.5, 'Public' + NL + 'repository' + NL + '(read only)', '#ffffff', fs=7.6)
ax.add_patch(FancyBboxPatch((8.0, 0.4), 1.95, 2.5, boxstyle='round,pad=0.02,rounding_size=0.08', fc='#dceaf5', ec='#555', lw=0.8))
ax.text(8.97, 2.6, 'LLM provider', ha='center', fontsize=9, fontweight='bold')
box(ax, 8.15, 1.7, 1.65, 0.6, 'Gemini', '#ffffff', fs=7.6)
box(ax, 8.15, 0.8, 1.65, 0.6, 'Groq, keys 1..n', '#ffffff', fs=7.4)
arrow(ax, 2.35, 3.9, 3.5, 3.9)
lab(ax, 2.92, 4.12, 'request')
arrow(ax, 3.5, 2.0, 2.35, 2.0)
lab(ax, 2.92, 2.22, 'document')
arrow(ax, 6.9, 4.7, 8.0, 4.4)
lab(ax, 7.45, 4.85, 'clone')
arrow(ax, 6.9, 2.3, 8.0, 1.5)
lab(ax, 7.45, 2.15, 'prompt')
save(fig, 'fig_4_1_architecture.png')

# ---------- Figure 4.2 analysis and selection ----------
fig, ax = new(6.0, 3.2)
ax.set_xlim(0, 10)
ax.set_ylim(0, 5.2)
box(ax, 0.05, 2.0, 1.5, 1.2, 'Repository' + NL + 'files', '#eef2f5', bold=True)
box(ax, 2.0, 0.4, 3.0, 4.5, '', '#fdeee8')
ax.text(3.5, 4.55, 'Deterministic analyzer', ha='center', fontsize=8.6, fontweight='bold')
for i, t in enumerate(['Python syntax tree' + NL + '(functions, classes, routes)', 'Package manifests' + NL + '(scripts, dependencies)', 'JavaScript / TypeScript' + NL + '(exports, routes)', 'Environment variable' + NL + 'names (no values)']):
    box(ax, 2.15, 3.4 - i * 0.95, 2.7, 0.72, t, '#fff', fs=7.4)
box(ax, 5.45, 2.0, 1.75, 1.2, 'Evidence units' + NL + 'path, lines,' + NL + 'kind, identifier', '#ffffff', fs=7.8)
box(ax, 7.55, 3.5, 2.4, 1.15, 'Public interface' + NL + 'inventory (names only,' + NL + '30% of budget)', '#fff3cd', fs=7.8)
box(ax, 7.55, 0.55, 2.4, 1.15, 'Mode-aware ranked' + NL + 'evidence (70% of' + NL + 'budget, file diversity)', '#fff3cd', fs=7.8)
box(ax, 7.55, 2.0, 2.4, 1.2, 'Context for the' + NL + 'prompt (within the' + NL + 'byte budget)', '#dceaf5', bold=True, fs=7.8)
arrow(ax, 1.55, 2.6, 2.0, 2.6)
arrow(ax, 5.0, 2.6, 5.45, 2.6)
arrow(ax, 7.2, 3.0, 7.55, 3.9)
arrow(ax, 7.2, 2.2, 7.55, 1.3)
arrow(ax, 8.75, 3.5, 8.75, 3.2)
arrow(ax, 8.75, 1.7, 8.75, 2.0)
save(fig, 'fig_4_2_analysis.png')

# ---------- Figure 4.3 context layout ----------
fig, ax = new(6.0, 2.5)
ax.set_xlim(0, 12)
ax.set_ylim(0, 4.2)
ax.add_patch(plt.Rectangle((0.2, 2.2), 2.0, 0.9, fc='#eef2f5', ec='#333', lw=0.8))
ax.text(1.2, 2.65, 'Instruction\ntemplate', ha='center', va='center', fontsize=8)
ax.add_patch(plt.Rectangle((2.2, 2.2), 2.8, 0.9, fc='#fff3cd', ec='#333', lw=0.8))
ax.text(3.6, 2.65, 'Inventory 30%\n(3,600 bytes)', ha='center', va='center', fontsize=8)
ax.add_patch(plt.Rectangle((5.0, 2.2), 6.5, 0.9, fc='#dceaf5', ec='#333', lw=0.8))
ax.text(8.25, 2.65, 'Selected evidence units 70% (8,400 bytes)', ha='center', va='center', fontsize=8)
ax.annotate('', xy=(11.5, 3.5), xytext=(2.2, 3.5), arrowprops=dict(arrowstyle='<->', lw=0.8))
ax.text(6.85, 3.6, 'context budget (default 12,000 bytes)', ha='center', fontsize=8, style='italic')
ax.text(0.2, 1.65, 'Example of an inventory line:', fontsize=8, style='italic')
ax.text(0.2, 1.15, 'git_service.py: analyze_repo_structure, select_evidence', fontsize=7.6, family='monospace')
ax.text(0.2, 0.7, 'main.py: @app.post("/api/generate-docs")', fontsize=7.6, family='monospace')
save(fig, 'fig_4_3_context.png')

# ---------- Figure 4.4 experimental procedure ----------
fig, ax = new(6.0, 3.1)
ax.set_xlim(0, 10)
ax.set_ylim(0, 5.4)
box(ax, 0.05, 2.0, 1.9, 1.4, '8 pinned public' + NL + 'repositories' + NL + '(4 Python, 4 JS)', '#eef2f5', bold=True, fs=7.8)
box(ax, 2.4, 2.0, 2.0, 1.4, 'Clone at a fixed' + NL + 'commit and extract' + NL + 'gold facts', '#fdeee8', fs=7.8)
box(ax, 4.9, 3.75, 2.2, 1.1, 'Original system:' + NL + 'README and manual', '#f4f4f4', fs=7.8)
box(ax, 4.9, 0.55, 2.2, 1.1, 'RepoDoc AI (v2):' + NL + 'README and manual', '#fff3cd', fs=7.8)
box(ax, 7.6, 3.75, 2.35, 1.1, 'Objective scoring:' + NL + 'coverage, recall,' + NL + 'validity, size, tokens', '#dceaf5', fs=7.6)
box(ax, 7.6, 0.55, 2.35, 1.1, 'Order-swapped judge:' + NL + 'clarity, readability,' + NL + 'conciseness, richness', '#dceaf5', fs=7.6)
box(ax, 5.2, 2.15, 4.75, 1.1, 'Paired differences and' + NL + 'bootstrap 95% intervals;' + NL + 'budget sweep on 4 repositories', '#e6f4ea', fs=7.8)
arrow(ax, 1.95, 2.7, 2.4, 2.7)
arrow(ax, 4.4, 3.0, 4.9, 4.2)
arrow(ax, 4.4, 2.4, 4.9, 1.1)
arrow(ax, 7.1, 4.3, 7.6, 4.3)
arrow(ax, 7.1, 1.1, 7.6, 1.1)
save(fig, 'fig_4_4_procedure.png')

# ---------- Figure 5.1 objective metrics ----------
fig, axes = plt.subplots(2, 1, figsize=(5.6, 4.6), sharey=True)
keys = [('api', 'Interface\ncoverage'), ('env', 'Environment\nvariable recall'), ('path', 'Path\nvalidity'), ('cmd', 'Command\nvalidity')]
for ax, (mode, title) in zip(axes, [('readme', 'README mode'), ('user_manual', 'User-manual mode')]):
    for i, (method, color, label) in enumerate([('baseline', GRAY, 'Original system'), ('v2', ORANGE, 'RepoDoc AI (v2)')]):
        vals = [mean_ci([metric(g, k) for g in cells(method, mode).values()]) for k, _ in keys]
        xs = [j + (i - .5) * 0.36 for j in range(len(keys))]
        ax.bar(xs, [v[0] * 100 for v in vals], 0.34, color=color, label=label, yerr=[[v[1] * 100 for v in vals], [v[2] * 100 for v in vals]], capsize=2, error_kw={'lw': 0.7})
    ax.set_xticks(range(len(keys)))
    ax.set_xticklabels([n for _, n in keys])
    ax.set_title(title, fontsize=9.5, pad=2)
    ax.set_ylim(0, 108)
    ax.set_ylabel('Percent')
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, frameon=False, fontsize=8.5, loc='upper center', ncol=2)
fig.tight_layout(rect=(0, 0, 1, 0.94))
save(fig, 'fig_5_1_objective.png')

# ---------- Figure 5.2 per repo ----------
A, B = cells('baseline', 'readme'), cells('v2', 'readme')
repos = sorted([r for r in A if r in B and metric(A[r], 'api') is not None], key=lambda r: metric(B[r], 'api') - metric(A[r], 'api'))
fig, ax = plt.subplots(figsize=(5.6, 3.0))
for i, r in enumerate(repos):
    ax.plot([i, i], [metric(A[r], 'api') * 100, metric(B[r], 'api') * 100], color='#bbb', lw=1.2, zorder=1)
ax.scatter(range(len(repos)), [metric(A[r], 'api') * 100 for r in repos], color=GRAY, s=28, label='Original system', zorder=2)
ax.scatter(range(len(repos)), [metric(B[r], 'api') * 100 for r in repos], color=ORANGE, s=28, label='RepoDoc AI (v2)', zorder=2)
ax.set_xticks(range(len(repos)))
ax.set_xticklabels([r.split('/')[1] for r in repos], rotation=35, ha='right')
ax.set_ylabel('Public interface coverage (%)')
ax.legend(frameon=False, fontsize=8.5, loc='upper left')
fig.tight_layout()
save(fig, 'fig_5_2_per_repo.png')

# ---------- Figure 5.3 budget sweep ----------
budgets = sorted({g['budget'] for g in gens if g['method'] == 'v2' and g['mode'] == 'readme' and g['rep'] == 0})
common = set.intersection(*[set(cells('v2', 'readme', b)) for b in budgets])
fig, ax = plt.subplots(figsize=(5.6, 2.9))
xs, ys, es = [], [], []
for b in budgets:
    C = [g for r, g in cells('v2', 'readme', b).items() if r in common]
    xs.append(st.mean(g['input_tokens'] for g in C))
    m, lo, hi = mean_ci([metric(g, 'api') for g in C])
    ys.append(m * 100)
    es.append((lo * 100, hi * 100))
ax.errorbar(xs, ys, yerr=[[e[0] for e in es], [e[1] for e in es]], fmt='o-', color=ORANGE, ms=4.5, lw=1.2, capsize=2.5, elinewidth=0.7, label='RepoDoc AI (v2)')
for b, x, y in zip(budgets, xs, ys):
    ax.annotate(f'{b // 1000} KB', (x, y), textcoords='offset points', xytext=(4, -11), fontsize=8)
Bs = [g for r, g in cells('baseline', 'readme').items() if r in common]
ax.scatter([st.mean(g['input_tokens'] for g in Bs)], [mean_ci([metric(g, 'api') for g in Bs])[0] * 100], color=GRAY, s=36, label='Original system', zorder=3)
ax.set_xlabel('Mean input tokens per document')
ax.set_ylabel('Public interface coverage (%)')
ax.legend(frameon=False, fontsize=8.5, loc='lower right')
fig.tight_layout()
save(fig, 'fig_5_3_budget.png')

# ---------- Figure 5.4 judge ----------
dims = ['clarity', 'readability', 'conciseness', 'richness', 'structure']
fig, axes = plt.subplots(1, 2, figsize=(5.6, 2.9), sharey=True)
for ax, (mode, title) in zip(axes, [('readme', 'README'), ('user_manual', 'User manual')]):
    xs_, ys_ = {}, {}
    for d in dims:
        xv, yv = [], []
        for j in judges:
            if j['mode'] != mode:
                continue
            ok = [o for o in j['orders'] if 'error' not in o]
            if len(ok) == 2:
                xv.append(st.mean(o['x'][d] for o in ok))
                yv.append(st.mean(o['y'][d] for o in ok))
        xs_[d], ys_[d] = st.mean(xv), st.mean(yv)
    ax.bar([i - .2 for i in range(5)], [ys_[d] for d in dims], 0.38, color=GRAY, label='Original system')
    ax.bar([i + .2 for i in range(5)], [xs_[d] for d in dims], 0.38, color=ORANGE, label='RepoDoc AI (v2)')
    ax.set_xticks(range(5))
    ax.set_xticklabels([d.capitalize() for d in dims], rotation=40, ha='right', fontsize=8)
    ax.set_title(title, fontsize=9.5, pad=2)
    ax.set_ylim(0, 10)
axes[0].set_ylabel('Judge score (0 to 10)')
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, frameon=False, fontsize=8.5, loc='upper center', ncol=2)
fig.tight_layout(rect=(0, 0, 1, 0.92))
save(fig, 'fig_5_4_judge.png')

# ---------- Figure 5.5 document structure ----------
def info(method, mode, key):
    return st.mean(g['scores']['info'][key] for g in cells(method, mode).values())


fig, axes = plt.subplots(1, 3, figsize=(5.8, 2.6))
for ax, (key, title) in zip(axes, [('headings', 'Headings'), ('code_blocks', 'Code blocks'), ('words', 'Words')]):
    groups = [('readme', 'README'), ('user_manual', 'Manual')]
    for i, (method, color, label) in enumerate([('baseline', GRAY, 'Original'), ('v2', ORANGE, 'v2')]):
        ax.bar([j + (i - .5) * 0.38 for j in range(2)], [info(method, m, key) for m, _ in groups], 0.36, color=color, label=label)
    ax.set_xticks(range(2))
    ax.set_xticklabels([n for _, n in groups], fontsize=8)
    ax.set_title(title, fontsize=9.5, pad=2)
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, ['Original system', 'RepoDoc AI (v2)'], frameon=False, fontsize=8.5, loc='upper center', ncol=2)
fig.tight_layout(rect=(0, 0, 1, 0.92))
save(fig, 'fig_5_5_structure.png')
print('figures:', sorted(p.name for p in OUT.glob('*.png')))
