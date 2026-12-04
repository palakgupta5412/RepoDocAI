"""Generates the tech-style slide backgrounds (cover, content, closing) as PNGs.
Run: .venv/Scripts/python.exe research/presentation/make_backgrounds.py
"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).resolve().parent / 'bg'
OUT.mkdir(exist_ok=True)
W, H = 3200, 1800
MONO = 'C:/Windows/Fonts/consola.ttf'
CYAN, ORANGE, AMBER = (56, 189, 248), (228, 87, 46), (242, 177, 52)


def vgrad(top, bottom):
    t = np.linspace(0, 1, H)[:, None, None]
    arr = (np.array(top)[None, None, :] * (1 - t) + np.array(bottom)[None, None, :] * t) * np.ones((H, W, 3))
    return Image.fromarray(arr.astype('uint8'), 'RGB').convert('RGBA')


def layer():
    return Image.new('RGBA', (W, H), (0, 0, 0, 0))


def grid(img, step=80, color=(40, 80, 120), alpha=34):
    l = layer()
    d = ImageDraw.Draw(l)
    for x in range(0, W, step):
        d.line([(x, 0), (x, H)], fill=color + (alpha,), width=1)
    for y in range(0, H, step):
        d.line([(0, y), (W, y)], fill=color + (alpha,), width=1)
    return Image.alpha_composite(img, l)


def traces(img, seed, region, n, color, glow=True, width=3, alpha=170, dark=True):
    """Orthogonal/45-degree circuit traces that start at the region's right/top edge and wander inward."""
    rnd = random.Random(seed)
    x0, y0, x1, y1 = region
    g, c = layer(), layer()
    gd, cd = ImageDraw.Draw(g), ImageDraw.Draw(c)
    dirs = [(-1, 0), (-1, 1), (-1, -1), (0, 1), (0, -1)]
    for _ in range(n):
        x, y = rnd.randint(int(x0 + (x1 - x0) * 0.55), x1), rnd.randint(y0, y1)
        pts = [(x, y)]
        dx, dy = -1, 0
        for _ in range(rnd.randint(4, 9)):
            if rnd.random() < 0.6:
                dx, dy = rnd.choice(dirs)
            step = rnd.randint(70, 220)
            x, y = x + dx * step, y + dy * step
            x, y = max(x0, min(x1, x)), max(y0, min(y1, y))
            pts.append((x, y))
        col = color if rnd.random() > 0.18 else ORANGE
        for a, b in zip(pts, pts[1:]):
            gd.line([a, b], fill=col + (alpha,), width=width + 5)
            cd.line([a, b], fill=col + (alpha,), width=width)
        r = rnd.choice([9, 12, 15])
        for p in (pts[0], pts[-1]):
            cd.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], outline=col + (255,), width=4, fill=(10, 20, 36, 255) if dark else (255, 255, 255, 255))
    out = img
    if glow:
        out = Image.alpha_composite(out, g.filter(ImageFilter.GaussianBlur(10)))
    return Image.alpha_composite(out, c)


def network(img, seed, region, n, color, alpha=120):
    rnd = random.Random(seed)
    x0, y0, x1, y1 = region
    pts = [(rnd.randint(x0, x1), rnd.randint(y0, y1)) for _ in range(n)]
    l = layer()
    d = ImageDraw.Draw(l)
    for i, a in enumerate(pts):
        for b in pts[i + 1:]:
            dist = math.dist(a, b)
            if dist < 360:
                d.line([a, b], fill=color + (int(alpha * (1 - dist / 360)),), width=2)
    for p in pts:
        r = rnd.choice([5, 7, 9])
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=color + (210,))
    return Image.alpha_composite(img, l)


def code(img, lines, x, y, size=30, color=(120, 190, 240), alpha=70, gap=1.6):
    l = layer()
    d = ImageDraw.Draw(l)
    f = ImageFont.truetype(MONO, size)
    for i, t in enumerate(lines):
        d.text((x, y + i * size * gap), t, font=f, fill=color + (alpha,))
    return Image.alpha_composite(img, l)


def vignette(img, strength=0.55):
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W * 0.35) / (W * 0.8)) ** 2 + ((yy - H * 0.45) / (H * 0.9)) ** 2)
    a = np.clip((r - 0.35) * strength * 2, 0, strength)
    l = np.zeros((H, W, 4), dtype='uint8')
    l[..., 3] = (a * 255).astype('uint8')
    l[..., :3] = (5, 10, 20)
    return Image.alpha_composite(img, Image.fromarray(l, 'RGBA'))


CODE = [
    'def build_context(repo, mode):',
    '    tree = ast.parse(read(repo))',
    '    inventory = public_names(tree)',
    '    evidence = rank(tree, budget=12_000)',
    '    prompt = ground(inventory, evidence)',
    '    return llm.invoke(prompt)',
    '',
    '{ "api_coverage": 0.544,',
    '  "env_recall":   1.000,',
    '  "path_validity": 0.831 }',
    '',
    'POST /api/generate-docs  200 OK',
    '[src/app.py:12-48] verified',
]

# ---------- cover ----------
img = vgrad((7, 14, 26), (14, 34, 58))
img = grid(img)
img = network(img, 3, (1950, 320, W - 80, 900), 24, CYAN)
img = traces(img, 11, (1950, 300, W, H - 60), 20, CYAN)
img = code(img, CODE, 2050, 1000, size=32, alpha=60)
img = code(img, ['0x7F3A  0x1C9E  0xB402  0x08D1', '0x55E0  0xA3F7  0x2B6C  0xD910'], 60, H - 130, size=26, alpha=45)
img = vignette(img)
img.convert('RGB').save(OUT / 'cover_bg.png')

# ---------- closing (variation) ----------
img = vgrad((7, 14, 26), (12, 30, 52))
img = grid(img)
img = network(img, 8, (2100, 900, W - 60, H - 100), 20, CYAN)
img = traces(img, 21, (2100, 700, W, H - 40), 14, CYAN)
img = traces(img, 5, (2100, 40, W, 520), 7, CYAN)
img = code(img, ['$ repodoc analyze github.com/<owner>/<repo>', '  -> README.md  OK', '  -> MANUAL.md  OK', '  -> AUDIT.md   OK'], 2150, 110, size=30, alpha=60)
img = vignette(img)
img.convert('RGB').save(OUT / 'closing_bg.png')

# ---------- content (light) ----------
img = Image.new('RGBA', (W, H), (255, 255, 255, 255))
l = layer()
d = ImageDraw.Draw(l)
for x in range(40, W, 64):
    for y in range(40, H, 64):
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(150, 165, 185, 55))
img = Image.alpha_composite(img, l)
img = traces(img, 31, (2560, 0, W, 430), 7, (47, 102, 144), glow=False, width=3, alpha=95, dark=False)
img = network(img, 12, (2700, 20, W - 40, 400), 11, (47, 102, 144), alpha=90)
img.convert('RGB').save(OUT / 'content_bg.png')
print('backgrounds ->', sorted(p.name for p in OUT.glob('*.png')))
