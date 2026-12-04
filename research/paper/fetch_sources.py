"""Fetch title, authors, date and abstract of every arXiv reference (for citation accuracy and the overlap check).
Run: python research/paper/fetch_sources.py   -> research/paper/source_corpus.json
"""
import html
import json
import re
import urllib.request
from pathlib import Path

IDS = ['2604.26523', '2402.16667', '2510.24428', '2303.12570', '2005.11401', '2312.10997', '2307.03172', '2107.03374',
       '1909.09436', '2102.04664', '2009.08366', '2406.11612', '2210.03629', '2604.06793', '2309.15217', '2606.30524',
       '2306.05685', '2303.16634', '1908.10084', '2302.12173', '2508.10925']
out = {}
for i in IDS:
    try:
        x = urllib.request.urlopen(f'https://arxiv.org/abs/{i}', timeout=40).read().decode('utf8', 'ignore')
    except Exception as e:  # noqa: BLE001
        out[i] = {'error': str(e)}
        print(i, 'ERROR', e)
        continue
    t = re.search(r'<meta name="citation_title" content="(.*?)"', x, re.S)
    a = re.findall(r'<meta name="citation_author" content="(.*?)"', x)
    d = re.findall(r'<meta name="citation_date" content="(.*?)"', x)
    ab = re.search(r'<meta name="citation_abstract" content="(.*?)"', x, re.S)
    out[i] = {'title': html.unescape(t.group(1)) if t else None, 'authors': [html.unescape(s) for s in a],
              'date': d[0] if d else None, 'abstract': html.unescape(ab.group(1)).replace('\n', ' ') if ab else None}
    print(i, '|', out[i]['title'], '|', len(a), 'authors |', out[i]['date'])
Path(__file__).with_name('source_corpus.json').write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding='utf-8')
