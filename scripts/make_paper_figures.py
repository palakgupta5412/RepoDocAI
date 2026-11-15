"""Column-width (3.4 in) figures for the IEEE-style paper, computed from research/results/raw/gen and judge.

Run: .venv/Scripts/python.exe scripts/make_paper_figures.py   -> research/paper/figures/*.png
"""
import json
import random
import statistics as st
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'research' / 'results' / 'raw'
OUT = ROOT / 'research' / 'paper' / 'figures'
OUT.mkdir(parents=True, exist_ok=True)
GRAY, ORANGE, BLUE = '#8d949b', '#e4572e', '#2f6690'
random.seed(7)
plt.rcParams.update({'font.family': 'serif', 'font.size': 7.5, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.linewidth': 0.6, 'xtick.major.width': 0.6, 'ytick.major.width': 0.6})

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


# ---------- Fig 1: architecture ----------
fig, ax = plt.subplots(figsize=(3.4, 4.1))
ax.set_xlim(0, 10)
ax.set_ylim(0, 12.6)
ax.axis('off')


def box(x, y, w, h, text, fc, ec='#333', fs=6.6, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.05,rounding_size=0.18', fc=fc, ec=ec, lw=0.7))
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fs, fontweight='bold' if bold else 'normal', linespacing=1.15)


def arrow(x1, y1, x2, y2):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle='-|>', lw=0.7, color='#333'))


box(1.2, 11.3, 7.6, 1.0, 'GitHub URL + mode\n(README | manual | audit)', '#eef2f5', bold=True)
box(1.2, 9.7, 7.6, 1.1, 'Shallow clone (bounded, read-only;\ncode is never executed)', '#eef2f5')
box(0.2, 7.0, 9.6, 2.1, '', '#fdeee8')
ax.text(5, 8.85, 'Deterministic analysis', ha='center', fontsize=6.8, fontweight='bold', color=ORANGE)
box(0.5, 7.2, 2.8, 1.3, 'Python AST\nJS/TS exports\n& routes', '#ffffff', fs=6)
box(3.6, 7.2, 2.8, 1.3, 'package.json\nscripts, deps,\nenv-var names', '#ffffff', fs=6)
box(6.7, 7.2, 2.8, 1.3, 'Evidence units\n(path, lines,\nkind, id)', '#ffffff', fs=6)
box(0.2, 4.7, 4.6, 1.8, 'Public-API inventory\n(names only, 30% of budget)', '#fff3cd', bold=False)
box(5.2, 4.7, 4.6, 1.8, 'Mode-aware evidence\nselection (byte budget,\nfile diversity)', '#fff3cd')
box(1.2, 2.9, 7.6, 1.2, 'Grounded prompt: cite [path:lines],\n"not established" for unknowns', '#e3f0fa')
box(1.2, 1.3, 7.6, 1.1, 'LLM (single call, key fallback)', '#e3f0fa')
box(0.2, -0.4, 9.6, 1.2, 'Document + grounding report\n(path / citation validity, tokens, time)', '#e6f4ea', bold=True)
arrow(5, 11.3, 5, 10.8)
arrow(5, 9.7, 5, 9.1)
arrow(3.4, 7.0, 2.5, 6.5)
arrow(6.6, 7.0, 7.5, 6.5)
arrow(2.5, 4.7, 3.6, 4.1)
arrow(7.5, 4.7, 6.4, 4.1)
arrow(5, 2.9, 5, 2.4)
arrow(5, 1.3, 5, 0.8)
ax.set_ylim(-0.6, 12.6)
fig.tight_layout(pad=0.2)
fig.savefig(OUT / 'fig1_architecture.png', dpi=300)
plt.close(fig)

# ---------- Fig 2: objective metrics ----------
fig, axes = plt.subplots(2, 1, figsize=(3.4, 3.9), sharey=True)
keys = [('api', 'API' + chr(10) + 'coverage'), ('env', 'Env-var' + chr(10) + 'recall'), ('path', 'Path' + chr(10) + 'validity'), ('cmd', 'Command' + chr(10) + 'validity')]
for ax, (mode, title) in zip(axes, [('readme', 'README mode'), ('user_manual', 'User-manual mode')]):
    for i, (method, color, label) in enumerate([('baseline', GRAY, 'Baseline'), ('v2', ORANGE, 'RepoDoc AI (v2)')]):
        vals = [mean_ci([metric(g, k) for g in cells(method, mode).values()]) for k, _ in keys]
        xs = [j + (i - .5) * 0.36 for j in range(len(keys))]
        ax.bar(xs, [v[0] * 100 for v in vals], 0.34, color=color, label=label,
               yerr=[[v[1] * 100 for v in vals], [v[2] * 100 for v in vals]], capsize=1.5, error_kw={'lw': 0.6})
    ax.set_xticks(range(len(keys)))
    ax.set_xticklabels([n for _, n in keys])
    ax.set_title(title, fontsize=7.5, pad=2)
    ax.set_ylim(0, 108)
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, frameon=False, fontsize=6.8, loc='upper center', ncol=2, bbox_to_anchor=(0.55, 1.0))
axes[0].set_ylabel('%')
axes[1].set_ylabel('%')
fig.tight_layout(pad=0.4, rect=(0, 0, 1, 0.95))
fig.savefig(OUT / 'fig2_objective_metrics.png', dpi=300)
plt.close(fig)

# ---------- Fig 3: paired per-repo API coverage ----------
A, B = cells('baseline', 'readme'), cells('v2', 'readme')
repos = sorted([r for r in A if r in B and metric(A[r], 'api') is not None], key=lambda r: metric(B[r], 'api') - metric(A[r], 'api'))
fig, ax = plt.subplots(figsize=(3.4, 2.3))
for i, r in enumerate(repos):
    ax.plot([i, i], [metric(A[r], 'api') * 100, metric(B[r], 'api') * 100], color='#bbb', lw=1, zorder=1)
ax.scatter(range(len(repos)), [metric(A[r], 'api') * 100 for r in repos], color=GRAY, s=16, label='Baseline', zorder=2)
ax.scatter(range(len(repos)), [metric(B[r], 'api') * 100 for r in repos], color=ORANGE, s=16, label='RepoDoc AI (v2)', zorder=2)
ax.set_xticks(range(len(repos)))
ax.set_xticklabels([r.split('/')[1] for r in repos], rotation=40, ha='right', fontsize=6.3)
ax.set_ylabel('API coverage (%)')
ax.legend(frameon=False, fontsize=6.5, loc='upper left')
fig.tight_layout(pad=0.4)
fig.savefig(OUT / 'fig3_per_repo.png', dpi=300)
plt.close(fig)

# ---------- Fig 4: budget sweep (identical repos at every budget) ----------
budgets = sorted({g['budget'] for g in gens if g['method'] == 'v2' and g['mode'] == 'readme' and g['rep'] == 0})
common = set.intersection(*[set(cells('v2', 'readme', b)) for b in budgets])
fig, ax = plt.subplots(figsize=(3.4, 2.2))
xs, ys, es = [], [], []
for b in budgets:
    C = [g for r, g in cells('v2', 'readme', b).items() if r in common]
    xs.append(st.mean(g['input_tokens'] for g in C))
    m, lo, hi = mean_ci([metric(g, 'api') for g in C])
    ys.append(m * 100)
    es.append((lo * 100, hi * 100))
ax.errorbar(xs, ys, yerr=[[e[0] for e in es], [e[1] for e in es]], fmt='o-', color=ORANGE, ms=3.5, lw=1, capsize=2, elinewidth=0.6, label='RepoDoc AI (v2)')
for b, x, y in zip(budgets, xs, ys):
    ax.annotate(f'{b // 1000}K B', (x, y), textcoords='offset points', xytext=(3, -9), fontsize=6)
Bs = [g for r, g in cells('baseline', 'readme').items() if r in common]
bm = mean_ci([metric(g, 'api') for g in Bs])[0] * 100
ax.scatter([st.mean(g['input_tokens'] for g in Bs)], [bm], color=GRAY, s=22, label='Baseline', zorder=3)
ax.set_xlabel('Mean input tokens per document')
ax.set_ylabel('API coverage (%)')
ax.legend(frameon=False, fontsize=6.5, loc='lower right')
fig.tight_layout(pad=0.4)
fig.savefig(OUT / 'fig4_budget.png', dpi=300)
plt.close(fig)

# ---------- Fig 5: judge ----------
dims = ['clarity', 'readability', 'conciseness', 'richness', 'structure']
fig, axes = plt.subplots(1, 2, figsize=(3.4, 2.2), sharey=True)
for ax, (mode, title) in zip(axes, [('readme', 'README'), ('user_manual', 'Manual')]):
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
    ax.bar([i - .2 for i in range(5)], [ys_[d] for d in dims], 0.38, color=GRAY, label='Baseline')
    ax.bar([i + .2 for i in range(5)], [xs_[d] for d in dims], 0.38, color=ORANGE, label='v2')
    ax.set_xticks(range(5))
    ax.set_xticklabels([d.capitalize() for d in dims], rotation=45, ha='right', fontsize=6)
    ax.set_title(title, fontsize=7.5, pad=2)
    ax.set_ylim(0, 10)
axes[0].set_ylabel('Judge score (0-10)')
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, frameon=False, fontsize=6.5, loc='upper center', ncol=2, bbox_to_anchor=(0.55, 1.0))
fig.tight_layout(pad=0.4, rect=(0, 0, 1, 0.92))
fig.savefig(OUT / 'fig5_judge.png', dpi=300)
plt.close(fig)
print('figures ->', OUT, sorted(p.name for p in OUT.glob('*.png')))
