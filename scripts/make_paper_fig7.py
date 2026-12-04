"""Manual-mode per-repository coverage and environment-variable recall (column width). Output: research/paper/figures/fig7_manual.png"""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'research' / 'results' / 'raw' / 'gen'
OUT = ROOT / 'research' / 'paper' / 'figures' / 'fig7_manual.png'
plt.rcParams.update({'font.family': 'serif', 'font.serif': ['Times New Roman', 'DejaVu Serif'], 'font.size': 7.5,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.linewidth': 0.6})
gens = [json.loads(p.read_text(encoding='utf-8')) for p in RAW.glob('*.json')]


def cell(method, repo):
    for g in gens:
        if g['repo'].split('/')[1] == repo and g['method'] == method and g['mode'] == 'user_manual' and g['budget'] == 12000 and g['rep'] == 0 and g['success']:
            return g


repos = ['axios', 'proshop_mern', 'click', 'express', 'markupsafe', 'microblog', 'polka', 'itsdangerous']
cov = {r: (cell('baseline', r)['scores']['api_coverage'] * 100, cell('v2', r)['scores']['api_coverage'] * 100) for r in repos}
env = {r: (cell('baseline', r)['scores']['env_recall'], cell('v2', r)['scores']['env_recall']) for r in repos}
repos.sort(key=lambda r: cov[r][1] - cov[r][0])
GRAY, ORANGE = '#8d949b', '#e4572e'
fig, axes = plt.subplots(2, 1, figsize=(3.4, 3.0), sharex=True)
for i, r in enumerate(repos):
    axes[0].plot([i, i], list(cov[r]), color='#bbb', lw=1, zorder=1)
axes[0].scatter(range(len(repos)), [cov[r][0] for r in repos], color=GRAY, s=16, label='Original system', zorder=2)
axes[0].scatter(range(len(repos)), [cov[r][1] for r in repos], color=ORANGE, s=16, label='RepoDoc AI', zorder=2)
axes[0].set_ylabel('API coverage (%)', fontsize=7)
axes[0].legend(frameon=False, fontsize=6.5, loc='upper left')
for i, r in enumerate(repos):
    if env[r][0] is not None:
        axes[1].plot([i, i], [env[r][0] * 100, env[r][1] * 100], color='#bbb', lw=1, zorder=1)
        axes[1].scatter([i], [env[r][0] * 100], color=GRAY, s=16, zorder=2)
        axes[1].scatter([i], [env[r][1] * 100], color=ORANGE, s=16, zorder=2)
axes[1].set_ylabel('Env-var recall (%)', fontsize=7)
axes[1].set_ylim(-8, 112)
axes[1].set_xticks(range(len(repos)))
axes[1].set_xticklabels(repos, rotation=40, ha='right', fontsize=6.5)
for ax in axes:
    ax.tick_params(labelsize=6.5)
fig.tight_layout(pad=0.3)
fig.savefig(OUT, dpi=300, bbox_inches='tight', pad_inches=0.03)
print('wrote', OUT)
