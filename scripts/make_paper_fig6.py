"""Column-width figure of document structure (headings and code blocks) for the paper. Output: research/paper/figures/fig6_structure.png"""
import json
import statistics as st
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'research' / 'results' / 'raw' / 'gen'
OUT = ROOT / 'research' / 'paper' / 'figures' / 'fig6_structure.png'
plt.rcParams.update({'font.family': 'serif', 'font.serif': ['Times New Roman', 'DejaVu Serif'], 'font.size': 7.5,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.linewidth': 0.6})
gens = [json.loads(p.read_text(encoding='utf-8')) for p in RAW.glob('*.json')]


def mean_info(method, mode, key):
    v = [g['scores']['info'][key] for g in gens if g['method'] == method and g['mode'] == mode and g['budget'] == 12000 and g['rep'] == 0 and g['success']]
    return st.mean(v)


fig, axes = plt.subplots(1, 3, figsize=(3.45, 2.0))
for ax, (key, title) in zip(axes, [('headings', 'Headings'), ('code_blocks', 'Code blocks'), ('words', 'Words')]):
    for i, (method, color, label) in enumerate([('baseline', '#8d949b', 'Original'), ('v2', '#e4572e', 'RepoDoc AI')]):
        vals = [mean_info(method, m, key) for m in ('readme', 'user_manual')]
        ax.bar([j + (i - .5) * 0.38 for j in range(2)], vals, 0.36, color=color, label=label)
    ax.set_xticks(range(2))
    ax.set_xticklabels(['README', 'Manual'], fontsize=6.5)
    ax.set_title(title, fontsize=7.5, pad=2)
    ax.tick_params(labelsize=6.5)
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, frameon=False, fontsize=6.8, loc='upper center', ncol=2)
fig.tight_layout(rect=(0, 0, 1, 0.9), pad=0.3)
fig.savefig(OUT, dpi=300, bbox_inches='tight', pad_inches=0.03)
print('wrote', OUT)
