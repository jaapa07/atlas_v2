"""Paints the floors of the rooms: assets/pisos/<floor>.webp (run: python tools/pisos.py [names]).

The outline of each floor (its cut edge, holes between islands) still comes from the vector drawing in
assets/art/scenery; what is drawn here is only the picture glued on it.
"""
import glob
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pisos_lib import *
import pisos_lib as L

OUT = f'{ROOT}/assets/pisos'


def outline(name):
    f = glob.glob(f'{ROOT}/assets/art/scenery/*/{name}.svg')[0]
    t = open(f).read()
    d = (re.search(r'id="outline"\s+d="([^"]+)"', t) or re.search(r'd="([^"]+)"\s+id="outline"', t)).group(1)
    tok = re.findall(r'[MLCQHVZz]|-?[\d.]+', d)
    polys, cur, i, p, cmd = [], [], 0, (0, 0), 'M'
    while i < len(tok):
        if tok[i].isalpha():
            cmd = tok[i]
            i += 1
            if cmd in 'Zz':
                polys.append(cur)
                cur = []
                continue
        n = {'M': 2, 'L': 2, 'C': 6, 'Q': 4, 'H': 1, 'V': 1}[cmd]
        v = [float(a) for a in tok[i:i + n]]
        i += n
        if cmd == 'H':
            v = [v[0], p[1]]
        if cmd == 'V':
            v = [p[0], v[0]]
        if cmd in 'MLHV':
            cur.append(tuple(v))
        else:
            q = [p] + [(v[k], v[k + 1]) for k in range(0, n, 2)]
            for t_ in np.linspace(0, 1, 17)[1:]:
                b = q
                while len(b) > 1:
                    b = [((1 - t_) * a[0] + t_ * c[0], (1 - t_) * a[1] + t_ * c[1]) for a, c in zip(b, b[1:])]
                cur.append(b[0])
        p = tuple(v[-2:])
        if cmd == 'M':
            cmd = 'L'
    if cur:
        polys.append(cur)
    m = np.zeros((H, W), np.float32)
    for q in polys:
        m = np.maximum(m, poly(np.array(q) * S))
    return m


u = lambda *v: [a * S for a in v]          # drawing units → pixels
line = lambda f, n=120, x0=0, x1=4160: np.array([(x * S, f(x) * S) for x in np.linspace(x0, x1, n)])


def wavy(seed, amp, n=9):
    r = np.random.default_rng(seed)
    k = r.uniform(-1, 1, n + 1)
    return lambda x: amp * float(np.interp(x, np.linspace(0, 4160, n + 1), k))


# ------------------------------------------------------------------ palettes
SAND = ['#f0cf8e', '#eac27c', '#e3b66c', '#f3d79c']
GRASS = ['#4f8a3c', '#5d9a45', '#6ba94e', '#7cb858', '#93c763', '#3f7a3a']
STONE = ['#e6cfa2', '#dcc090', '#d2b484', '#eedbb3', '#d9b795', '#cdb899', '#e2c49a']
WOOD = ['#c98f52', '#c0854a', '#d39b5d', '#b87c43', '#cc9156']


def rose(img, cx, cy, R, sq=0.62):
    """Compass rose inlaid in the stones."""
    E = lambda r: ellipse(cx, cy, r, r * sq)
    paste(img, E(R), rgb('#b98a4a'), 5, 4, 0.42, 0.7)
    paste(img, E(R * 0.955), rgb('#f3e4c1'), 6, 2, 0.3, 0.3)
    ring = np.clip(E(R * 0.87) - E(R * 0.80), 0, 1)
    paste(img, ring, rgb('#2f5688'), 7, 2, 0.25, 0.5)
    t = np.linspace(0, 2 * np.pi, 33)[:-1]
    for k, a in enumerate(t):
        r0, r1 = R * 0.885, R * (0.94 if k % 4 else 0.945)
        c, s = np.cos(a), np.sin(a) * sq
        paste(img, stroke([(cx + c * r0, cy + s * r0), (cx + c * r1, cy + s * r1)], 5 if k % 4 == 0 else 2.6), rgb('#8a5a34'), k, 1, 0.1, 0.2)

    def star(n, r1, r2, off, a_, b_):
        for k in range(n):
            a = off + k * 2 * np.pi / n
            tip = (cx + np.cos(a) * r1, cy + np.sin(a) * r1 * sq)
            for sgn, col in ((-1, a_), (1, b_)):
                b = a + sgn * np.pi / n
                paste(img, poly(np.array([(cx, cy), (cx + np.cos(b) * r2, cy + np.sin(b) * r2 * sq), tip])), rgb(col[k % len(col)]), 9 + k, 2.2, 0.3, 0.45)
    star(8, R * 0.60, R * 0.17, np.pi / 8, ['#d9a441'], ['#b57f2e'])
    star(4, R * 0.66, R * 0.2, np.pi / 4, ['#5f8fc0'], ['#3d6a9e'])
    star(4, R * 0.92, R * 0.2, -np.pi / 2, ['#d6503f', '#35629a', '#35629a', '#35629a'], ['#a93629', '#234a7c', '#234a7c', '#234a7c'])
    paste(img, E(R * 0.135), rgb('#d9a441'), 31, 3, 0.4, 0.8)
    paste(img, E(R * 0.075), rgb('#fff0c4'), 32, 2, 0.3, 0.5)


def weeds(img, m, n, seed, pal=GRASS):
    """Grass that grows in the joints."""
    j = 1 - m
    keep = np.clip(noise(seed, 7) * 1.6 - 0.2, 0, 1) * (j > 0.6)
    tufts(img, keep, n, pal, seed, (5, 13), (2, 5), 0.8, (2.0, 3.6))


def chao_praca():
    lab = cobbles(11, 47, 1.45)
    img, m = lay(lab, STONE, '#8d6c48', 5, 9, 9, 1.0, 12, 'pedra', vary=0.055)
    weeds(img, m, 26000, 5)
    # a kerb of long stones crosses the square
    f = lambda x: 540 - 44 * np.sin(np.pi * x / 4160)
    band = poly(np.concatenate([line(lambda x: f(x) - 34), line(lambda x: f(x) + 34)[::-1]]))
    k = (np.clip(xx / (92), 0, 1e9)).astype(np.int32)
    kerb, _ = lay(k, ['#c39a69', '#b98f60', '#cda574', '#b58a63'], '#6d4c34', 5, 6, 7, 1, 21, 'pedra', 0.05)
    paste(img, band, kerb, 4, 4, 0.42, 0.6)
    rose(img, 2080 * S, 1060 * S, 452 * S)
    ring = np.clip(ellipse(2080 * S, 1060 * S, 640 * S, 400 * S) - ellipse(2080 * S, 1060 * S, 600 * S, 374 * S), 0, 1)
    paste(img, ring, rgb('#b9875a'), 8, 2.4, 0.3, 0.5, 'pedra')
    flowers(img, spots((noise(77, 9) > 0.55) & (m < 0.5) & (ring < .1), 46, 3, 30), ['#fff6e6', '#f7c9d3', '#ffe28a'], 4, (3, 4.6))
    return img


def verdure(seed, dark=0.0):
    """Meadow: sheets of green, cut tufts, light pools."""
    f = noise(seed, 8, 5)
    img = layers(f, [-0.55, -0.1, 0.35, 0.8], ['#4c8740', '#569346', '#61a04b', '#6cac51', '#79b757'], seed, 3, 0.26, 0.32, 'papel')
    return img


def path(img, top, bot, seed, cols=('#c79a64', '#bb8d58', '#d1a771'), ruts=True):
    """A trodden way between two lines, with the grass hanging over its edges."""
    m = poly(np.concatenate([top, bot[::-1]]))
    f = noise(seed, 6, 3) + (yy / H) * 0.4
    dirt = layers(f, [-0.3, 0.25, 0.7], [cols[1], cols[0], cols[2], cols[0]], seed + 1, 2.4, 0.2, 0.25, 'pedra', 1.1)
    # hollow: the way lies under the meadow
    dirt *= 1 - (blur(shift(1 - m, 4, 8), 5) * 0.42)[..., None]
    img[:] = img * (1 - m[..., None]) + dirt * m[..., None]
    return m


def edge_tufts(img, pts, n, seed, pal=GRASS, up=True, l=(10, 24)):
    r = np.random.default_rng(seed)
    P = np.asarray(pts)
    i = r.integers(0, len(P) - 1, n)
    t = r.random(n)[:, None]
    q = P[i] * (1 - t) + P[i + 1] * t + r.normal(0, 3.0, (n, 2))
    pal = np.array([rgb(c) for c in pal])
    c = pal[r.integers(0, len(pal), n)] * r.uniform(0.88, 1.1, (n, 1))
    a = (-np.pi / 2 if up else np.pi / 2) + r.normal(0, 0.6, n)
    return leaves(img, q, r.uniform(*l, n), a, r.uniform(3, 6, n), c, seed=seed)


def chao_trilha():
    img = verdure(31)
    w1, w2 = wavy(3, 60), wavy(8, 56)
    top, bot = line(lambda x: 720 + 40 * np.sin(x / 520) + w1(x)), line(lambda x: 1235 + 34 * np.sin(x / 610 + 1) + w2(x))
    m = path(img, top, bot, 33)
    inner = poly(np.concatenate([top + (0, 26), (bot - (0, 26))[::-1]]))
    pebbles(img, spots(inner, 34, 5, 70), ['#d9c7a8', '#c2ad8c', '#b9a184', '#e4d5ba', '#a99a8a'], 6, (5, 15))
    g = np.clip(1 - m, 0, 1)
    tufts(img, g * np.clip(0.42 + noise(41, 10), 0.04, 1), 5200, GRASS, 42, (10, 26))
    edge_tufts(img, top + (0, -3), 620, 43, up=False, l=(8, 19))
    edge_tufts(img, bot + (0, 5), 760, 44, up=True, l=(10, 26))
    flowers(img, spots((g > 0.9) & (noise(45, 8) > 0.1), 60, 6, 40), ['#fff7ea', '#ffe07a', '#f4b6cf', '#c9b5f0', '#ff9d7a'], 7, (4.5, 7.5))
    return img


def ripples(seed, pal, bx=5, by=9, n=8, thick=3.4, shadow=0.26, edge=0.42, grain='areia', tilt=1.3):
    """Dunes or drifts: long sheets lying one over the other."""
    f = noise(seed, bx, by, 2) * 0.62 - (yy / H - 0.5) * tilt
    q = np.quantile(f[::8, ::8], np.linspace(0.06, 0.94, n))
    return layers(f, q, [pal[i % len(pal)] for i in range(n + 1)], seed, thick, shadow, edge, grain, 1.0)


def footprints(img, pts, col, seed=1, r=7):
    for k, (x, y) in enumerate(pts):
        m = ellipse(x, y, r * 1.25, r * 0.62, 0.1, k, 24)
        d = np.clip(m - shift(m, 1.6, 2.2), 0, 1)
        mix(img, rgb(col), m * 0.42)
        img *= 1 - (d * 0.32)[..., None]


def cross(img, x, y, R, col='#cf4634'):
    for a in (0.72, -0.72):
        d = np.array([np.cos(a), np.sin(a) * 0.8]) * R
        paste(img, stroke([(x - d[0], y - d[1]), (x + d[0], y + d[1])], R * 0.36), rgb(col), 3, 2, 0.4, 0.6)


def chao_dunas():
    img = drifts(51, 11, ['#e9bd74', '#f0c981', '#ecc279', '#f4d394', '#e7b96e', '#f1cc87'], 44, face='#c98f4c', faces=1)
    footprints(img, [(u(720 + i * 70)[0], u(1050 + (i % 2) * 46 + i * 9)[0]) for i in range(9)], '#b98544', r=8)
    cross(img, 2520 * S, 1290 * S, 24, '#3f9d94')
    pebbles(img, spots(np.ones((H, W)), 26, 9, 120), ['#d9a866', '#c79354', '#efd3a0', '#b98a5a'], 9, (3, 9))
    return img


def ice(img, cx, cy, rx, ry, seed):
    m = ellipse(cx, cy, rx, ry, 0.05, seed)
    paste(img, ellipse(cx, cy, rx * 1.09, ry * 1.12, 0.06, seed), rgb('#ffffff'), seed, 3.4, 0.24, 0.5, 'neve')
    d = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    p = layers(noise(seed + 2, 12, 6) * 0.5 + d / 60, [0.35, 0.9, 1.5], ['#c7e6f2', '#a9d6ea', '#8cc5e0', '#7ab8d8'], seed, 1.6, 0.14, 0.4)
    for k in range(5):
        g = np.random.default_rng(seed + k)
        x, y = cx + g.uniform(-.6, .6) * rx, cy + g.uniform(-.5, .5) * ry
        mix(p, (255, 255, 255), stroke([(x, y), (x + rx * .22, y - ry * .22)], g.uniform(2, 6)) * 0.55)
    p *= 1 - (blur(shift(1 - m, 4, 6), 4) * 0.34)[..., None]
    img[:] = img * (1 - m[..., None]) + p * m[..., None]


def chao_neve():
    img = drifts(61, 9, ['#e2ebf7', '#eef4fc', '#e6eefa', '#f4f8fe', '#dfe9f7', '#edf3fc'], 50, 'neve', 4, 0.8, 0.24, 0.13, '#b9cdec', 1, 0.35)
    ice(img, 1010 * S, 1100 * S, 320 * S, 96 * S, 4)
    ice(img, 3010 * S, 600 * S, 390 * S, 104 * S, 7)
    footprints(img, [(u(1500 + i * 74)[0], u(900 + (i % 2) * 44)[0]) for i in range(8)], '#9db8dc', r=8)
    r = np.random.default_rng(3)
    s = np.zeros((H, W), np.float32)
    for _ in range(420):
        x, y = r.integers(4, W - 4), r.integers(4, H - 4)
        s[y, x] = r.uniform(0.5, 1)
    mix(img, (255, 255, 255), np.clip(blur(s, 0.9) * 5, 0, 1))
    pebbles(img, spots(np.ones((H, W)), 18, 9, 160), ['#bfcfe6', '#a9bcd8', '#d6e2f2'], 9, (4, 10))
    return img


def kite(img, cx, cy, R):
    sq = 0.82
    a = [(cx, cy - R * sq), (cx + R * .82, cy), (cx, cy + R * sq), (cx - R * .82, cy)]
    paste(img, poly([(cx + (x - cx) * 1.12, cy + (y - cy) * 1.12) for x, y in a]), rgb('#b07a34'), 3, 4, 0.4, 0.6)
    for k, c in enumerate(['#f6c945', '#ee9f3a', '#e2674f', '#f7dd7c']):
        paste(img, poly([(cx, cy), a[k], a[(k + 1) % 4]]), rgb(c), k + 5, 2, 0.28, 0.5)
    for k, a_ in enumerate(np.linspace(0, 1, 5)):
        x, y = cx + np.sin(a_ * 7) * R * .16, cy + R * sq * 1.12 + a_ * R * .75
        if k:
            for s in (-1, 1):
                paste(img, poly([(x, y), (x + s * R * .17, y - R * .09), (x + s * R * .17, y + R * .09)]), rgb(['#4f93c9', '#e2674f', '#f6c945', '#58ab7c'][k - 1]), k, 1.6, 0.35, 0.5)
    return img


IVORY = ['#efe5d3', '#e8dbc6', '#f3ecdf', '#e2d6c4', '#ece0d2', '#dfd8d2', '#f0e3cd']


def slabs_ivory(seed):
    lab, _ = courses(seed, 62, 84, 92, 168)
    lab = warp(lab, seed + 1, 5)
    img, m = lay(lab, IVORY, '#8fa3b4', 5, 8, 8, 0.95, seed + 2, 'pedra', 0.028, hue=0.55)
    weeds(img, m, 15000, seed + 3, ['#7fb069', '#93c17a', '#6aa05c'])
    return img, m


def chao_cidade():
    img, m = slabs_ivory(71)
    ring = np.clip(ellipse(2080 * S, 1000 * S, 520 * S, 340 * S) - ellipse(2080 * S, 1000 * S, 478 * S, 312 * S), 0, 1)
    paste(img, ellipse(2080 * S, 1000 * S, 480 * S, 313 * S), rgb('#bfdcee'), 3, 2, 0.2, 0.3)
    paste(img, ring, rgb('#5a9cc8'), 4, 3, 0.34, 0.6)
    for k in range(24):
        a = k * np.pi / 12
        pebbles(img, [(2080 * S + np.cos(a) * 499 * S, 1000 * S + np.sin(a) * 326 * S)], ['#f6dc92'], k, (4.6, 5))
    kite(img, 2080 * S, 960 * S, 190 * S)
    flowers(img, spots((noise(77, 9) > 0.5) & (m < 0.5), 40, 3, 40), ['#ffffff', '#bfe0f5', '#ffe28a'], 4, (3, 4.6))
    return img


def planks(seed, pal, joint='#5b3a22', hmin=36, hmax=46, wmin=330, wmax=760, vertical=False, nails='#6b4a30', vary=0.07):
    lab, ends = courses(seed, hmin, hmax, wmin, wmax, vertical)
    img, m = lay(lab, pal, joint, 3, 3, 5, 0.9, seed + 1, 'madeira', vary, force=1.25)
    if vertical:
        pass
    r = np.random.default_rng(seed)
    pts = []
    for x, y, w, h in ends:
        for px in (x + 9, x + w - 9):
            for py in (y + h * .28, y + h * .74):
                q = (py, px) if vertical else (px, py)
                if 4 < q[0] < W - 4 and 4 < q[1] < H - 4:
                    pts.append(q)
    n = np.zeros((H, W), np.uint8)
    for q in pts:
        cv2.circle(n, (int(q[0] * 16), int(q[1] * 16)), 34, 255, -1, cv2.LINE_AA, 4)
    n = n / 255.0
    mix(img, rgb(nails), n * 0.8)
    mix(img, (255, 236, 200), np.clip(n - shift(n, 1, 1), 0, 1) * 0.6)
    # knots
    for _ in range(26):
        x, y = r.random() * W, r.random() * H
        for q in (9, 6, 3):
            e = ellipse(x, y, q * 1.7, q * .8, .1, q, 30)
            mix(img, rgb('#6e4524'), e * 0.16)
    return img, m


def rug(img, cx, cy, rx, ry, bands, seed=1, fringe=True):
    """Braided oval rug, ring by ring."""
    if fringe:
        t = np.linspace(0, 2 * np.pi, 150, endpoint=False)
        r = np.random.default_rng(seed)
        for a in t:
            p0, p1 = (cx + np.cos(a) * rx * .985, cy + np.sin(a) * ry * .985), (cx + np.cos(a + r.normal(0, .008)) * (rx + 13), cy + np.sin(a) * (ry + 10))
            mix(img, rgb('#f3e2b8'), stroke([p0, p1], 2.4) * 0.95)
    tot = len(bands)
    for k, c in enumerate(bands):
        f = 1 - k / tot
        e = ellipse(cx, cy, rx * f, ry * f)
        a = np.arctan2((yy - cy) / ry, (xx - cx) / rx)
        d = np.hypot((xx - cx) / rx, (yy - cy) / ry)
        n = max(10, int(118 * f))
        braid = np.sin(a * n + np.sin(d * tot * 2 * np.pi) * 1.4)
        col = np.ones((H, W, 3), np.float32) * rgb(c)
        col *= (1 + braid * 0.075 + np.cos((d * tot % 1 - .5) * np.pi) * .1 - .06)[..., None]
        skin(col, seed + k, 0.8, grain='pano')
        paste(img, e, col, seed + k, 2.6 if k else 5, 0.34 if k else .46, 0.35)
    return img


def chao_madeira():
    img, _ = planks(81, ['#cf9a5e', '#c68f53', '#d8a568', '#bd8549', '#d09c63'])
    rug(img, 2080 * S, 740 * S, 900 * S, 300 * S, ['#a8433a', '#c9604a', '#e9b44c', '#f0c768', '#3f6ea5', '#5488bd', '#f4e6c6', '#d9745a'], 7)
    return img


# ------------------------------------------------------------------ casas: one floor for each kind of house
def star5(img, cx, cy, R, col, seed=1, n=5, k=0.42, sq=0.72, thick=2.2):
    a = -np.pi / 2 + np.arange(2 * n) * np.pi / n
    r = np.where(np.arange(2 * n) % 2 == 0, R, R * k)
    return paste(img, poly(np.stack([cx + np.cos(a) * r, cy + np.sin(a) * r * sq], 1)), rgb(col), seed, thick, 0.34, 0.6, 'pano')


def chao_ladrilho():
    """Kitchen tiles, cream and terracotta, with a small blue one at every other corner."""
    n = 80
    lab, par = grid(n, n, 2080 * S % n, 4)
    cnt = np.maximum(np.bincount(lab.ravel()), 1)
    img, _ = lay(lab, ['#f1dfb9', '#cf7350'], '#8d6a4c', 3, 5, 7, 1, 402, 'pedra', 0.035, hue=0.6, pick=lambda k, g: (np.bincount(lab.ravel(), par.ravel(), k) / cnt).round().astype(int))
    x0 = 2080 * S % n
    for i in range(-1, W // n + 2):
        for j in range(H // n + 2):
            if (i + j) % 2 == 0:
                x, y = x0 + i * n, 4 + j * n
                paste(img, poly([(x - 15, y), (x, y - 15), (x + 15, y), (x, y + 15)]), rgb(['#2f7f86', '#3b8f96', '#2a727a'][(i * 7 + j) % 3]), i + j + 9, 2, 0.34, 0.7, 'pedra')
    rug(img, 2080 * S, 800 * S, 600 * S, 236 * S, ['#2f6f6a', '#f4e6c6', '#c9483e', '#f0c768', '#c9483e', '#f4e6c6', '#2f6f6a'], 7)
    return img


def chao_conves():
    """The deck of a boat: washed boards, brass nails and a round mat of rope."""
    img, _ = planks(411, ['#9fb6bd', '#8fa9b3', '#adc2c6', '#839fac', '#b7c6c4', '#96b0b8'], '#33505c', 38, 50, 420, 900, nails='#d0a45c', vary=0.05)
    for k in range(13):
        rope(img, 2080 * S, 820 * S, (400 - k * 27) * S, 17, ['#e2c184', '#d9b472', '#ebcf9a'][k % 3] if k not in (2, 7) else ['#3f78a8', '#c9483e'][k == 7], 5 + k, 1)
    stitches(img, line(lambda x: 1420 + 26 * np.sin(x / 430), 160, 120, 4100), '#fff1cf', 5, 34, 24)
    return img


def chao_pinho():
    """A workshop: pale pine, a sky-blue rug and scraps of coloured paper."""
    img, _ = planks(421, ['#eed6aa', '#e6ca98', '#f3e0ba', '#dfc08d', '#ebd0a2'], '#a37f50', 40, 50, 380, 820, nails='#b08d5c', vary=0.04)
    rug(img, 1500 * S, 900 * S, 500 * S, 236 * S, ['#2f6fa8', '#f4ecd8', '#5fa6d8', '#8cc4e8', '#f4ecd8', '#f0b83c'], 9)
    star5(img, 1500 * S, 900 * S, 92 * S, '#d8483a', 4, 4, 0.36, 0.8)
    r = np.random.default_rng(5)
    for k in range(80):
        x, y, a, s = r.uniform(700, 3460) * S, r.uniform(330, 1560) * S, r.uniform(0, 6.3), r.uniform(7, 14)
        t = np.arange(3 + k % 2) * 2 * np.pi / (3 + k % 2) + a
        paste(img, poly(np.stack([x + np.cos(t) * s, y + np.sin(t) * s * 0.66], 1)), rgb(['#d8483a', '#3f78b8', '#f0b83c', '#3f9a72', '#e88a5a', '#fff6e2'][k % 6]), k, 1.6, 0.36, 0.5)
    return img


def chao_marmore():
    """Marble in diamonds, white and blue, with a compass rose inlaid in gold."""
    w, h = 104, 82
    u, v = np.floor(xx / w + yy / h).astype(int), np.floor(xx / w - yy / h).astype(int)
    lab = (u - u.min()) * 400 + (v - v.min())
    _, lab = np.unique(lab, return_inverse=True)
    lab = lab.reshape(H, W)
    par = (u + v) % 2
    cnt = np.maximum(np.bincount(lab.ravel()), 1)
    img, _ = lay(lab, ['#f3f4f7', '#a4bfdd'], '#7488a6', 3, 3, 7, 0.95, 432, 'pedra', 0.03, hue=0.5, pick=lambda k, g: (np.bincount(lab.ravel(), par.ravel(), k) / cnt).round().astype(int))
    r = np.random.default_rng(6)
    for k in range(70):                                                      # veins
        p = [(r.uniform(0, W), r.uniform(0, H))]
        a = r.uniform(-0.6, 0.6)
        for _ in range(5):
            a += r.normal(0, 0.4)
            p.append((p[-1][0] + np.cos(a) * 34, p[-1][1] + np.sin(a) * 20))
        mix(img, rgb('#8fa3bf'), blur(stroke(p, 2), 0.8) * 0.4)
    rose(img, 2080 * S, 900 * S, 330 * S, 0.7)
    return img


def chao_laje():
    """The mill: worn slabs under a dust of flour, with grains and the steps of the miller."""
    lab, _ = courses(441, 66, 88, 96, 168)
    img, m = lay(warp(lab, 9, 5), ['#d8c7a4', '#cbb890', '#e3d5b6', '#bfae8c', '#d3c3a6', '#c8b7a0'], '#7d6a4c', 5, 9, 9, 1, 442, 'pedra', 0.05)
    f = np.clip(noise(445, 7, 5) * 0.55 + 1.05 - np.hypot((xx - 2080 * S) / (900 * S), (yy - 700 * S) / (420 * S)), 0, 1)
    for c, a in ((0.25, 0.42), (0.55, 0.5), (0.8, 0.55)):
        k = blur((f > c).astype(np.float32), 1.6)
        mix(img, rgb('#fdf6e6'), k * a)
        mix(img, (120, 96, 70), np.clip(shift(k, 1.6, 2.4) - k, 0, 1) * 0.35)
    footprints(img, [((1560 + i * 96) * S, (960 + (i % 2) * 50 - i * 6) * S) for i in range(11)], '#c9b48c', r=9)
    r = np.random.default_rng(7)
    p = np.stack([r.normal(2080, 700, 420) * S, r.uniform(420, 1500, 420) * S], 1)
    a = r.uniform(0, 6.3, 420)
    leaves(img, p, r.uniform(6, 10, 420), a, r.uniform(3, 4.4, 420), np.array([rgb(c) for c in ('#e2a93c', '#d4962c', '#f0c05a')])[r.integers(0, 3, 420)], seed=3)
    return img


def chao_toco():
    """The inside of a stump: its rings, cracked, with moss at the rim and a few small mushrooms."""
    d = np.hypot(xx - 2080 * S, (yy - 760 * S) * 1.12) + noise(451, 6, 5) * 26 + noise(452, 22, 12) * 5
    r = np.random.default_rng(453)
    cuts = np.cumsum(np.r_[34, r.uniform(22, 58, 60)])
    lab = np.digitize(d, cuts).astype(np.int32)
    pal = ['#d9a96a', '#c8935a', '#e4bd84', '#bd8549', '#d3a066', '#ecca94']
    img, _ = lay(lab, pal, '#7a4f2a', 3, 1, 9, 0.9, 454, 'madeira', 0.05, force=1.3)
    for k in range(17):
        a = k * 2 * np.pi / 17 + r.normal(0, 0.1)
        d0, q = r.uniform(170, 420), []
        for i in range(9):                                                   # from the middle outwards, a little crooked
            a += r.normal(0, 0.035)
            d0 += r.uniform(26, 58)
            q.append((2080 * S + np.cos(a) * d0, 760 * S + np.sin(a) * d0 * 0.89))
        c = stroke(q, r.uniform(2.6, 5))
        mix(img, rgb('#5a3820'), c * 0.85)
        mix(img, (255, 232, 190), np.clip(shift(c, -1.5, -1.8) - c, 0, 1) * 0.4)
    rug(img, 2080 * S, 860 * S, 470 * S, 214 * S, ['#3a8255', '#f4e6c6', '#d8483a', '#f4e6c6', '#d8483a'], 8)
    e = np.clip((np.abs(xx - 2080 * S) / S - 1050) / 330, 0, 1) * np.clip(0.55 + noise(456, 9) * 0.7, 0, 1)
    tufts(img, e, 2600, ['#3f8442', '#57994a', '#74b152', '#98c85f', '#2f6f3a'], 5, (8, 18))
    return img


def herringbone(w, n, a=np.pi / 4):
    """Label map of a herringbone of boards n times longer than wide."""
    u, v = xx * np.cos(a) + yy * np.sin(a), -xx * np.sin(a) + yy * np.cos(a)
    i, j = np.floor(u / w).astype(int), np.floor(v / w).astype(int)
    k = np.mod(i - j, 2 * n)
    m = np.mod(j - i - 1, 2 * n)
    flat_ = k < n
    key = np.where(flat_, (j + 4000) * 20000 + (i - k + 4000) * 2, (i + 4000) * 20000 + (j - m + 4000) * 2 + 1)
    _, lab = np.unique(key, return_inverse=True)
    return lab.reshape(H, W).astype(np.int32)


def chao_parquet():
    """Herringbone parquet with the face of a clock inlaid in brass."""
    img, _ = lay(herringbone(33, 4), ['#c98f52', '#b87d45', '#d8a568', '#aa6e3a', '#cf9a5e', '#be8650'], '#6b4526', 3, 2, 5, 0.9, 462, 'madeira', 0.05, force=1.3)
    cx, cy, R, q = 2080 * S, 880 * S, 330 * S, 0.74
    E = lambda r: ellipse(cx, cy, r, r * q)
    t = np.linspace(0, 2 * np.pi, 24 * 4, endpoint=False)
    rr_ = np.where((np.arange(len(t)) // 2) % 2 == 0, R * 1.12, R * 0.99)
    paste(img, poly(np.stack([cx + np.cos(t) * rr_, cy + np.sin(t) * rr_ * q], 1)), rgb('#b98a3c'), 3, 4, 0.45, 0.8)
    paste(img, E(R * 0.93), rgb('#e9c25e'), 4, 2.4, 0.3, 0.7)
    paste(img, E(R * 0.86), rgb('#fbf0d4'), 5, 2, 0.3, 0.4)
    paste(img, np.clip(E(R * 0.60) - E(R * 0.57), 0, 1), rgb('#2f7f86'), 6, 1, 0.2, 0.4)
    for k in range(60):
        a = k * np.pi / 30
        c, s = np.cos(a), np.sin(a) * q
        r0 = 0.70 if k % 5 == 0 else 0.78
        paste(img, stroke([(cx + c * R * r0, cy + s * R * r0), (cx + c * R * 0.82, cy + s * R * 0.82)], (9 if k % 15 == 0 else 7) if k % 5 == 0 else 2.4), rgb('#1f5a62' if k % 15 else '#c9483e'), k, 1.4 if k % 5 == 0 else 0.6, 0.24, 0.4)
    for a, l, w in ((-2.35, 0.40, 13), (-0.62, 0.62, 9)):
        paste(img, stroke([(cx - np.cos(a) * R * 0.08, cy - np.sin(a) * R * 0.08 * q), (cx + np.cos(a) * R * l, cy + np.sin(a) * R * l * q)], w), rgb('#3a2a4a'), 7, 2.4, 0.4, 0.6)
    paste(img, E(R * 0.075), rgb('#e9c25e'), 9, 2.4, 0.4, 0.8)
    return img


def chao_mogno():
    """The rehearsal room: dark mahogany boards and a wine-red rug with a star."""
    img, _ = planks(471, ['#93503a', '#844533', '#a05c42', '#783c2d', '#8d4b38'], '#381a14', 40, 52, 460, 980, nails='#d0a45c', vary=0.05)
    rug(img, 2080 * S, 860 * S, 640 * S, 262 * S, ['#e0b65e', '#7c1c3a', '#a3243a', '#b83048', '#e0b65e', '#8c2040', '#8c2040'], 9)
    star5(img, 2080 * S, 860 * S, 150 * S, '#b98a3c', 4, 5, 0.42, 0.72, 2.6)
    star5(img, 2080 * S, 860 * S, 134 * S, '#f2cc6a', 5, 5, 0.42, 0.72, 1.2)
    return img


def chao_gelo():
    """The igloo: blocks of ice with snow in the joints, and a warm wool rug."""
    lab, _ = courses(481, 70, 92, 112, 190)
    img, m = lay(warp(lab, 6, 6), ['#d6e8f7', '#c2dcf3', '#e6f2fb', '#b4d3ef', '#cfe0f5', '#d9dcf6'], '#f6fbff', 7, 14, 13, 0.9, 482, 'neve', 0.03, hue=0.6)
    r = np.random.default_rng(8)
    for k in range(120):
        x, y, l = r.uniform(0, W), r.uniform(0, H), r.uniform(12, 40)
        mix(img, (255, 255, 255), stroke([(x, y), (x + l, y - l * 0.5)], r.uniform(1.6, 3.4)) * 0.6)
    for x, y, rx, ry in ((560, 1330, 420, 120), (3560, 1380, 460, 130), (3300, 420, 380, 70), (800, 450, 360, 70)):
        for k, c in ((1.0, '#dbe9f8'), (0.86, '#eef5fd'), (0.66, '#ffffff')):
            paste(img, ellipse(x * S, y * S, rx * k * S, ry * k * S, 0.12, int(x + k * 10)), rgb(c), int(x) + int(k * 9), 2.6, 0.26, 0.4, 'neve')
    rug(img, 2080 * S, 860 * S, 600 * S, 246 * S, ['#c9483e', '#f4e6c6', '#3f78b8', '#f4e6c6', '#e0963c', '#f4e6c6', '#c9483e'], 11)
    return img


# ------------------------------------------------------------------ vila
def chao_rua():
    lab, _ = courses(121, 50, 70, 70, 150)
    img, m = lay(warp(lab, 5, 5), STONE, '#8a6a48', 5, 8, 8, 1, 122, 'pedra', 0.05)
    weeds(img, m, 20000, 9)
    w1, w2 = wavy(5, 22), wavy(6, 22)
    top, bot = line(lambda x: 640 + 20 * np.sin(x / 700) + w1(x)), line(lambda x: 1268 + 22 * np.sin(x / 640 + 2) + w2(x))
    way = path(img, top, bot, 123, ('#cda06c', '#c1935f', '#d8ae7c'))
    for f, s in ((lambda x: 850 + 16 * np.sin(x / 480), 1), (lambda x: 1085 + 18 * np.sin(x / 520 + 1), 2)):  # wheel ruts
        k = stroke(line(f), 15)
        img *= 1 - (blur(k, 4) * 0.16)[..., None]
        mix(img, (255, 236, 200), blur(np.clip(shift(k, 0, 7) - k, 0, 1), 2) * 0.18)
    pebbles(img, spots(way, 46, 5, 60), ['#e0cba8', '#cbb491', '#b9a284', '#efe0c4'], 6, (4, 11))
    edge_tufts(img, top + (0, -2), 260, 43, up=False, l=(6, 14))
    edge_tufts(img, bot + (0, 4), 320, 44, up=True, l=(8, 18))
    stitches(img, line(lambda x: 955 + 45 * np.sin((x - 300) / 330), 140, 300, 2600), '#fff1cf', 6, 26, 18)
    cross(img, 2650 * S, 950 * S, 24)
    flowers(img, spots((noise(77, 9) > 0.4) & (way < .1) & (m < .5), 40, 3, 34), ['#fff6e6', '#f7c9d3', '#ffe28a'], 4, (3, 5))
    return img


def planter(img, x, y, w, h, seed):
    """A bed of flowers in a stone frame."""
    q = lambda d, r: rounded(((xx > x - d) & (xx < x + w + d) & (yy > y - d) & (yy < y + h + d)), r).astype(np.float32)
    paste(img, blur(q(12, 16), .7), rgb('#cbb08a'), seed, 6, 0.5, 0.7, 'pedra')
    paste(img, blur(q(1, 10), .7), rgb('#4b7a3a'), seed + 1, 2, 0.2, 0.2)
    img *= 1 - (q(1, 10) * blur(1 - q(1, 10), 5) * 0.5)[..., None]
    tufts(img, q(-3, 6), 420000 // 6, GRASS, seed, (8, 18), (3, 6), 0.9, (3, 6))
    flowers(img, spots(q(-9, 4), 46, seed, 17), ['#e4574a', '#f6c945', '#f4a7c3', '#fff3df', '#ef8a3c'], seed, (6.5, 9.5))


def chao_largo():
    lab, _ = courses(131, 84, 104, 120, 190)
    img, m = lay(warp(lab, 7, 3), ['#ecd9b4', '#e4cda3', '#f1e2c4', '#dcc59c', '#e8d2ae'], '#9c7d58', 5, 8, 9, 1, 132, 'pedra', 0.04)
    weeds(img, m, 14000, 19)
    X = lambda y, a, b: (a + (b - a) * y / 1600) * S
    q = lambda a, b, c, d: poly(np.array([(X(-40, a, c), -40 * S), (X(-40, b, d), -40 * S), (X(1640, b, d), 1640 * S), (X(1640, a, c), 1640 * S)]))
    paste(img, q(1470, 2690, 1220, 2940), rgb('#8f2a24'), 3, 5, 0.46, 0.4, 'pano')
    paste(img, q(1500, 2660, 1258, 2902), rgb('#e3b64f'), 4, 2, 0.3, 0.6, 'pano')
    paste(img, q(1540, 2620, 1306, 2854), rgb('#c93f34'), 5, 2, 0.3, 0.4, 'pano')
    paste(img, q(1640, 2520, 1420, 2740), rgb('#a92f2a'), 6, 1.6, 0.25, 0.3, 'pano')
    paste(img, q(1662, 2498, 1446, 2714), rgb('#d24a3c'), 7, 1.6, 0.25, 0.3, 'pano')
    for k, y in enumerate(range(90, 1600, 190)):  # stars woven along the way
        f = 0.78 + 0.34 * y / 1600
        c = (2080 * S, y * S)
        for j in range(4):
            a = j * np.pi / 2
            d = np.array([np.cos(a) * 1.25, np.sin(a) * 0.62]) * 62 * f * S * 1.5
            nrm = np.array([-np.sin(a) * 1.25, np.cos(a) * 0.62]) * 15 * f * S * 1.5
            paste(img, poly(np.array([np.array(c) + nrm, np.array(c) + d, np.array(c) - nrm])), rgb('#f2cc6a' if j % 2 else '#e3b64f'), k + j, 1.4, 0.3, 0.5, 'pano')
        for s in (-1, 1):
            x = 2080 + s * (500 + 120 * y / 1600)
            paste(img, poly(np.array([(x - 26, y), (x, y - 20), (x + 26, y), (x, y + 20)]) * S), rgb('#f2cc6a'), k, 1.4, 0.3, 0.5, 'pano')
    planter(img, 200 * S, 300 * S, 700 * S, 260 * S, 5)
    planter(img, 3260 * S, 300 * S, 700 * S, 260 * S, 8)
    return img


def rope(img, cx, cy, R, w, col, seed, turns=3):
    for k in range(turns):
        r = R - k * w * 1.02
        ring = np.clip(ellipse(cx, cy, r, r * .66) - ellipse(cx, cy, r - w, (r - w) * .66), 0, 1)
        a = np.arctan2((yy - cy) / .66, xx - cx)
        c = np.ones((H, W, 3), np.float32) * rgb(col) * (1 + 0.16 * np.sin(a * r * .55 + k))[..., None]
        paste(img, ring, c, seed + k, 3, 0.42, 0.7)


def chao_cais():
    img, _ = planks(141, ['#c99a63', '#bd8c56', '#d4a771', '#b2814d', '#c79a68', '#a9835c'], '#4b3222', 40, 54, 420, 900)
    pier, _ = planks(142, ['#c0905a', '#b4834e', '#cc9f68', '#a87a4a'], '#4b3222', 38, 48, 260, 620, vertical=True)
    m = poly(np.array([(3200, -10), (3680, -10), (3680, 600), (3200, 600)]) * S)
    paste(img, m, pier, 3, 3, 0.4, 0.4)
    stitches(img, line(lambda x: 1452 + 34 * np.sin(x / 430), 160, 120, 4100), '#fff1cf', 6, 34, 24)
    rope(img, 900 * S, 900 * S, 118 * S, 15, '#e2c184', 5)
    cross(img, 2230 * S, 1030 * S, 24)
    r = np.random.default_rng(4)
    for _ in range(9):  # drops and salt marks near the water
        x, y = r.uniform(60, W - 60), r.uniform(690, 760) * S
        mix(img, rgb('#6b8f9c'), ellipse(x, y, r.uniform(18, 46), r.uniform(5, 10), .2, _) * 0.2)
    return img


# ------------------------------------------------------------------ castelo e porão
def runner(img, x0, x1, y0, y1, vertical, body, trim, seed, motif):
    q = lambda d: poly(np.array([(x0 + d, y0 - (0 if vertical else -d)), (x1 - d, y0 - (0 if vertical else -d)), (x1 - d, y1 + (0 if vertical else -d)), (x0 + d, y1 + (0 if vertical else -d))]) * S)
    paste(img, q(0), rgb(body) * 0.72, seed, 5, 0.48, 0.4, 'pano')
    paste(img, q(22), rgb(trim), seed + 1, 1.8, 0.3, 0.6, 'pano')
    paste(img, q(46), rgb(body), seed + 2, 1.8, 0.3, 0.35, 'pano')
    paste(img, q(92), rgb(trim) * 0.92, seed + 3, 1.2, 0.2, 0.4, 'pano')
    paste(img, q(104), rgb(body) * 1.09, seed + 4, 1.2, 0.2, 0.3, 'pano')
    a, b = (y0, y1) if vertical else (x0, x1)
    c = (x0 + x1) / 2 if vertical else (y0 + y1) / 2
    for k, t_ in enumerate(np.arange(a + 90, b, 180)):
        cx, cy = (c, t_) if vertical else (t_, c)
        motif(img, cx * S, cy * S, k)
    return img


def lozenge(col, r, col2=None, sq=0.72):
    def f(img, x, y, k):
        P = lambda q: poly(np.array([(x - q, y), (x, y - q * sq), (x + q, y), (x, y + q * sq)]))
        paste(img, P(r), rgb(col), k, 1.6, 0.3, 0.5, 'pano')
        paste(img, P(r * 0.55), rgb(col2 or col) * (1 if col2 else 0.8), k + 1, 1.2, 0.2, 0.4, 'pano')
    return f


def chao_castelo():
    lab, _ = courses(151, 72, 92, 104, 176)
    img, m = lay(warp(lab, 5, 3), ['#e0d3b8', '#d6c7a8', '#e9dec6', '#cfc0a2', '#dbd0bd', '#d9c6a6'], '#8b7a62', 4, 7, 8, 1, 152, 'pedra', 0.04, hue=.7)
    runner(img, 1780, 2380, -20, 1640, True, '#b3352d', '#e6bb58', 7, lozenge('#e6bb58', 40, '#8f2a24'))
    return img


def chao_porao():
    img, _ = planks(161, ['#8b6242', '#7e5638', '#96704d', '#74502f', '#876043'], '#38261a', 38, 50, 360, 760, nails='#3c2a1c')
    x0, y0, x1, y1 = 1300, 560, 2860, 1320
    r = np.random.default_rng(2)
    for y in np.arange(y0 + 10, y1 - 6, 15):
        for x, s in ((x0, -1), (x1, 1)):
            mix(img, rgb('#ecd9ac'), stroke([(x * S, y * S), ((x + s * 40) * S, (y + r.normal(0, 5)) * S)], 2.6) * .95)
    q = lambda d: poly(np.array([(x0 + d, y0 + d), (x1 - d, y0 + d), (x1 - d, y1 - d), (x0 + d, y1 - d)]) * S)
    for d, c in ((0, '#7d2230'), (24, '#e2b75c'), (44, '#a5303a'), (96, '#24446b'), (128, '#e2b75c'), (142, '#b83c42')):
        paste(img, q(d), rgb(c), d, 4 if d == 0 else 1.6, 0.46 if d == 0 else 0.24, 0.4, 'pano')
    for k in range(-3, 4):
        lozenge('#e2b75c' if k % 2 else '#24446b', 58 if k else 76, '#f3dfae')(img, (2080 + k * 190) * S, 940 * S, k + 9)
    for k in range(-6, 7):
        for y in (y0 + 70, y1 - 70):
            lozenge('#e2b75c', 15)(img, (2080 + k * 112) * S, y * S, k + 30)
    sheets_of_paper(img, [(590, 1230, -.2), (3460, 460, .12), (3785, 1325, -.3), (3050, 250, .5)], 5)
    return img


def sheets_of_paper(img, places, seed, size=(62, 80), pal=('#f6ecd3', '#efe1c0', '#fbf3df')):
    """Written pages lying about."""
    r = np.random.default_rng(seed)
    for k, (x, y, a) in enumerate(places):
        w, h = size[0] * r.uniform(.85, 1.15) / 2, size[1] * r.uniform(.85, 1.15) / 2 * .8
        c, s = np.cos(a), np.sin(a)
        T = lambda u, v: (x * S + u * c - v * s, y * S + (u * s + v * c))
        paste(img, poly(np.array([T(-w, -h), T(w, -h), T(w, h), T(-w, h)])), rgb(pal[k % len(pal)]) * r.uniform(.95, 1.02), seed + k, 2.6, 0.4, 0.5)
        ink = np.zeros((H, W), np.float32) if k < 0 else None
        lines = int(h * 2 / 7) - 2
        P = [stroke([T(-w * .74, -h + 9 + 7 * j), T(w * (.74 if j % 4 != 3 else r.uniform(-.2, .5)), -h + 9 + 7 * j)], 1.2) for j in range(lines)] if lines > 0 else []
        if P:
            mix(img, rgb('#8a6a4c'), np.clip(np.sum(P, 0), 0, 1) * 0.55)
        del ink
    return img


def chao_camara():
    lab, par = grid(110, 88, 20, 6)
    img, m = lay(warp(lab, 9, 3), ['#8d7862', '#816d58', '#98846d', '#786450', '#8a7768'], '#3f3126', 5, 8, 8, 1, 172, 'pedra', 0.05)
    cx, cy = 2080 * S, 820 * S
    paste(img, ellipse(cx, cy, 1240 * S, 585 * S), rgb('#a48f70'), 3, 5, 0.46, 0.6, 'pedra')
    paste(img, ellipse(cx, cy, 1130 * S, 520 * S), rgb('#5f4d3e'), 4, 2, 0.2, 0.3, 'pedra')
    img *= 1 - (ellipse(cx, cy, 1130 * S, 520 * S) * blur(1 - ellipse(cx, cy, 1130 * S, 520 * S), 10) * .5)[..., None]
    for r_, w, c in ((1040, 14, '#b9a3e6'), (760, 9, '#8f7cc8')):
        k = np.clip(ellipse(cx, cy, r_ * S, r_ * .46 * S) - ellipse(cx, cy, (r_ - w) * S, (r_ * .46 - w * .7) * S), 0, 1)
        mix(img, rgb(c), np.clip(blur(k, 9) * 1.6, 0, 1) * .55)
        mix(img, (238, 226, 255), k * .9)
    r = np.random.default_rng(5)
    for k in range(20):  # letters of a forgotten alphabet
        a = k * np.pi / 10
        x, y = cx + np.cos(a) * 900 * S, cy + np.sin(a) * 414 * S
        p = [(x + r.uniform(-15, 15), y + r.uniform(-11, 11)) for _ in range(4)]
        g = stroke(p, 3)
        mix(img, rgb('#b9a3e6'), np.clip(blur(g, 4) * 1.4, 0, 1) * .6)
        mix(img, (244, 236, 255), g * .85)
    for x, y in ((1230, 585), (2930, 1085), (2730, 435), (1500, 1280)):
        pebbles(img, [(x * S, y * S)], ['#c9ccd8'], x, (12, 15))
    return img


def medallion(img, cx, cy, R, dark, mid, light, gold, seed, moon):
    sq = .62
    E = lambda r: ellipse(cx, cy, r, r * sq)
    paste(img, E(R), rgb(gold), seed, 5, .5, .8)
    paste(img, E(R * .955), rgb(dark), seed + 1, 2, .3, .3)
    for k in range(48):
        a = k * np.pi / 24
        pebbles(img, [(cx + np.cos(a) * R * .885, cy + np.sin(a) * R * .885 * sq)], [gold], k, (3.4, 3.8))
    for n, r1, r2, off, cols in ((12, .8, .3, np.pi / 12, (mid, dark)), (12, .74, .22, 0, (light, mid))):
        for k in range(n):
            a = off + k * 2 * np.pi / n
            tip = (cx + np.cos(a) * R * r1, cy + np.sin(a) * R * r1 * sq)
            for s, c in ((-1, cols[0]), (1, cols[1])):
                b = a + s * np.pi / n
                f = rgb(c) * (1.0 if s < 0 else (.82 if c != dark else 1.35))
                paste(img, poly(np.array([(cx, cy), (cx + np.cos(b) * R * r2, cy + np.sin(b) * R * r2 * sq), tip])), f, k, 1.8, .3, .4)
    paste(img, E(R * .27), rgb(gold), seed + 5, 3, .4, .8)
    paste(img, E(R * .22), rgb(dark) if moon else rgb('#ffb14e'), seed + 6, 2, .3, .4)
    if moon:
        paste(img, np.clip(E(R * .17) - ellipse(cx + R * .075, cy - R * .02, R * .145, R * .145 * sq), 0, 1), rgb('#d9f5e4'), seed + 7, 2, .3, .5)
    else:
        paste(img, E(R * .12), rgb('#ffe09a'), seed + 7, 2, .3, .5)


def tower_floor(seed, pal, joint, dark, mid, light, gold, moon):
    if moon:  # scales, like small waves
        sx, sy = 62, 40
        lab = np.zeros((H, W), np.int32)
        n = 1
        img = np.ones((H, W, 3), np.float32) * rgb(joint)
        r = np.random.default_rng(seed)
        P = np.array([rgb(c) for c in pal])
        a = np.mod(xx, sx) / sx
        for row in range(-1, H // sy + 2):
            off = (row % 2) * sx / 2
            u = np.mod(xx - off, sx) - sx / 2
            i = ((xx - off) // sx).astype(int)
            i -= i.min()
            y0 = row * sy
            m = ((u / (sx * .5)) ** 2 + ((yy - y0) / (sy * 1.32)) ** 2 < 1) & (yy >= y0 - 2)
            col = (P[r.integers(0, len(P), i.max() + 1)] * (1 + r.normal(0, .06, (i.max() + 1, 1))))[i]
            del a
            a = np.clip(1 - np.hypot(u / (sx * .5), (yy - y0) / (sy * 1.32)), 0, 1)
            img = np.where(m[..., None], col * (0.9 + .2 * np.clip(a * 2.2, 0, 1))[..., None], img)
            e = m & (a < .055)
            img = np.where(e[..., None], rgb(gold) * .95, img)
        del lab, n
        img = img.astype(np.float32)
        skin(img, seed, 1, grain='pedra')
    else:
        w, h = 78, 52
        u, v = xx / w + yy / h, xx / w - yy / h
        lab = (np.floor(u).astype(int) - int(np.floor(u.min()))) * 200 + (np.floor(v).astype(int) - int(np.floor(v.min())))
        _, lab2 = np.unique(lab, return_inverse=True)
        img, _ = lay(lab2.reshape(lab.shape), pal, joint, 4, 3, 7, 1, seed, 'pedra', .06)
    for y in (500, 1420):
        b = poly(np.array([(-10, y - 58), (4170, y - 58), (4170, y + 58), (-10, y + 58)]) * S)
        paste(img, b, rgb(gold), y, 3, .4, .6)
        paste(img, poly(np.array([(-10, y - 42), (4170, y - 42), (4170, y + 42), (-10, y + 42)]) * S), rgb(dark), y + 1, 1.5, .2, .3)
        for k in range(26):
            lozenge(light if k % 2 else gold, 13)(img, (80 + k * 160) * S, y * S, k)
    medallion(img, 2080 * S, 1090 * S, 520 * S, dark, mid, light, gold, seed, moon)
    return img


def chao_azul():
    return tower_floor(181, ['#3f86a0', '#357a96', '#4a93ab', '#2f6e8c', '#569fb2'], '#234a63', '#1f3d66', '#3f86b4', '#a8e0d2', '#e0bf6a', True)


def chao_ouro():
    return tower_floor(191, ['#c9633f', '#b95435', '#d6754a', '#a84a35', '#de8a55'], '#6a2a2a', '#6a2438', '#d98a3e', '#ffd680', '#e8b752', False)


# ------------------------------------------------------------------ bosque
def pond(img, m, seed, pal, rim=None, foam='#e9fbf4', k=1.0):
    """Water in sheets, deeper towards the middle."""
    if rim is not None:
        paste(img, blur(cv2.dilate(m, np.ones((15, 21), np.uint8)), 1.5), rgb(rim), seed, 4, .3, .5, 'pedra')
    d = cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5)
    f = d / (d.max() + 1) + noise(seed + 1, 7, 7) * .16
    p = layers(f, [.16, .34, .55, .78], pal, seed, 2.4, .2, .42, force=.8)
    e = noise(seed + 3, 9, 16, 2)
    for q in (-.5, 0, .5):
        mix(p, rgb(foam), blur((np.abs(e - q) < .018).astype(np.float32), .8) * .5)
    mix(p, rgb(foam), blur(((d > 3) & (d < 6.5)).astype(np.float32), .8) * .75)
    p *= 1 - (blur(shift(1 - m, 4, 7), 5) * .4)[..., None]
    a = np.clip(blur(m, .8), 0, 1)[..., None]
    img[:] = img * (1 - a) + p * a
    return d


def lilies(img, m, n, seed):
    r = np.random.default_rng(seed)
    d = cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5)
    for k, (x, y) in enumerate(spots((d > 26).astype(np.float32), n, seed, 60)):
        R = r.uniform(13, 24)
        leaf = ellipse(x, y, R, R * .6)
        a = r.uniform(-.6, .6)
        cut = poly(np.array([(x, y), (x + np.cos(a) * R * 1.3, y + np.sin(a) * R), (x + np.cos(a + .5) * R * 1.3, y + np.sin(a + .5) * R)]))
        paste(img, np.clip(leaf - cut, 0, 1), rgb(['#6fae55', '#5c9d4c', '#84bd60'][k % 3]), k, 2.2, .4, .6)
        if k % 3 == 0:
            flowers(img, [(x - 2, y - 3)], ['#ffd9e6', '#fff5f0'], k, (9, 10), 7)


def curve(d):
    """Flattens 'M x y C …' written in drawing units into pixels."""
    tok = re.findall(r'[MCLZ]|-?[\d.]+', d)
    out, p, i = [], None, 0
    while i < len(tok):
        c = tok[i]
        if c in 'MCLZ':
            i += 1
            cmd = c
            continue
        n = 6 if cmd == 'C' else 2
        v = [float(a) for a in tok[i:i + n]]
        i += n
        if cmd == 'C':
            q = [p, (v[0], v[1]), (v[2], v[3]), (v[4], v[5])]
            for s in np.linspace(0, 1, 25)[1:]:
                out.append(tuple((1 - s) ** 3 * np.array(q[0]) + 3 * (1 - s) ** 2 * s * np.array(q[1]) + 3 * (1 - s) * s * s * np.array(q[2]) + s ** 3 * np.array(q[3])))
            p = q[3]
        else:
            p = (v[0], v[1])
            out.append(p)
    return np.array(out, np.float32) * S


def chao_lagoa():
    img = verdure(201)
    P = curve('M1500 120 C2000 40 2900 60 3500 200 C3900 300 3900 620 3500 700 C2900 820 2000 780 1600 640 C1300 540 1200 220 1500 120')
    m = poly(P)
    top, bot = line(lambda x: 1022 + 26 * np.sin(x / 700)), line(lambda x: 1168 + 26 * np.sin(x / 640 + .6))
    w = path(img, top, bot, 203)
    g = np.clip(1 - w - blur(m, 14) * 2, 0, 1)
    tufts(img, g * np.clip(0.42 + noise(41, 10), 0.04, 1), 5200, GRASS, 42, (10, 26))
    pond(img, m, 204, ['#9fd8c0', '#6cc0b0', '#4aa7a4', '#348f96', '#2a7a88'], '#b9a37c')
    lilies(img, m, 15, 8)
    pebbles(img, [tuple(q + np.random.default_rng(k).normal(0, 5, 2)) for k, q in enumerate(P[::3])], ['#cdbb9a', '#b5a588', '#9d927f', '#ddd0b4'], 7, (8, 17))
    edge_tufts(img, P, 420, 45, up=True, l=(14, 34))
    edge_tufts(img, top, 420, 46, up=False, l=(7, 16))
    edge_tufts(img, bot + (0, 4), 480, 47, up=True, l=(9, 22))
    pebbles(img, spots(w, 20, 5, 70), ['#d9c7a8', '#c2ad8c', '#b9a184'], 6, (4, 10))
    flowers(img, spots((g > .9) & (noise(45, 8) > .1), 60, 6, 40), ['#fff7ea', '#ffe07a', '#c9b5f0', '#a9d8f2'], 7, (4.5, 7.5))
    return img


def logs(img, m, seed, cell=58):
    """A square paved with slices of trunk."""
    r = np.random.default_rng(seed)
    P = np.array([(c * cell + (q % 2) * cell / 2 + r.normal(0, 3), q * cell * .56 + r.normal(0, 2)) for q in range(int(H / (cell * .56)) + 1) for c in range(int(W / cell) + 2)], np.float32)
    sm = np.ones((round(H / .6), W), np.uint8)
    for k, (x, y) in enumerate(P):
        if 0 <= x < W and 0 <= y / .6 < sm.shape[0]:
            sm[int(y / .6), int(x)] = 0
    _, lab = cv2.distanceTransformWithLabels(sm, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    zy, zx = np.nonzero(sm == 0)
    cx, cy = np.zeros(lab.max() + 1, np.float32), np.zeros(lab.max() + 1, np.float32)
    cx[lab[zy, zx]], cy[lab[zy, zx]] = zx, zy * .6
    lab = cv2.resize(lab.astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST).astype(int)
    n = lab.max() + 1
    R = cell * r.uniform(.42, .5, n)
    d = np.hypot(xx - cx[lab], (yy - cy[lab]) / .6) / R[lab] * (1 + noise(seed + 3, 60) * .05)
    bed = np.ones((H, W, 3), np.float32) * rgb('#5b4128')
    skin(bed, seed, 1.3, grain='pedra')
    disc = blur((d < 1).astype(np.float32), .8)
    tone = r.uniform(.9, 1.08, n)[lab][..., None]
    bark = np.ones((H, W, 3), np.float32) * rgb('#80563a') * tone
    pal = np.array([rgb(c) for c in ('#dcab74', '#cf9a60', '#e5ba88', '#c58f58')])
    core = pal[r.integers(0, 4, n)][lab] * tone * (1 - .13 * np.clip(np.cos(d * 21 + r.uniform(0, 6, n)[lab]), 0, 1) ** 3)[..., None]
    skin(bark, seed + 1, 1.2, grain='pedra')
    skin(core, seed + 2, 1, grain='papel')
    paste(bed, disc, bark, 3, 3.4, .55, .5)
    paste(bed, blur((d < .85).astype(np.float32), .8), core, 4, 1.4, .2, .35)
    paste(img, m, bed, seed, 2, .2, .2)
    img *= 1 - (m * blur(1 - m, 8) * .5)[..., None]


def lantern_sign(img, x, y):
    """The lantern of the village, inlaid in the middle of the square inside a wreath of leaves."""
    E = lambda r: ellipse(x, y, r * S, r * .64 * S)
    paste(img, E(430), rgb('#6b4426'), 3, 5, .5, .7, 'madeira')
    paste(img, E(412), rgb('#e0b65e'), 4, 2, .3, .8)
    paste(img, E(392), rgb('#24523f'), 5, 2, .3, .4)
    r = np.random.default_rng(8)
    a = np.linspace(0, 2 * np.pi, 190, endpoint=False) + r.normal(0, .02, 190)
    q = r.uniform(332, 380, 190)
    P = np.stack([x + np.cos(a) * q * S, y + np.sin(a) * q * .64 * S], 1)
    leaves(img, P, r.uniform(15, 24, 190), a + np.pi / 2 + r.normal(0, .5, 190), r.uniform(6, 9, 190), np.array([rgb(c) for c in ('#5f9a4a', '#7fb858', '#4a8442', '#a4c964')])[r.integers(0, 4, 190)], seed=5)
    for k in range(12):
        t = k * np.pi / 6 + .26
        pebbles(img, [(x + np.cos(t) * 358 * S, y + np.sin(t) * 358 * .64 * S)], ['#e2483a', '#f2b92c'], k, (6, 7.5))
    paste(img, E(308), rgb('#e0b65e'), 6, 2.4, .36, .8)
    paste(img, E(292), rgb('#f6e7bf'), 7, 1.6, .25, .4)
    for k in range(16):                                                      # rays
        t = k * np.pi / 8
        c, d = np.cos(t), np.sin(t) * .64
        n = np.array([-np.sin(t), np.cos(t) * .64]) * 19 * S
        paste(img, poly(np.array([(x + c * 150 * S + n[0], y + d * 150 * S + n[1]), (x + c * 278 * S, y + d * 278 * S), (x + c * 150 * S - n[0], y + d * 150 * S - n[1])])), rgb(['#f4c95c', '#efb24a'][k % 2]), k, 1.4, .26, .5)
    T = lambda pts: poly(np.array([(x + u * S, y + v * .66 * S) for u, v in pts]))
    dark, brass, hi = '#3f3428', '#b98a3c', '#f0cc6c'
    paste(img, np.clip(ellipse(x, y - 236 * .66 * S, 40 * S, 38 * .66 * S) - ellipse(x, y - 236 * .66 * S, 24 * S, 22 * .66 * S), 0, 1), rgb(brass), 5, 2, .4, .7)
    paste(img, T([(-150, -132), (-60, -206), (60, -206), (150, -132)]), rgb(dark), 6, 3.4, .5, .6)
    paste(img, T([(-132, -138), (-54, -198), (54, -198), (132, -138)]), rgb('#3f8a62'), 7, 1.4, .2, .7)
    paste(img, T([(-128, -132), (128, -132), (96, 158), (-96, 158)]), rgb(dark), 8, 3.4, .5, .6)
    paste(img, T([(-110, -118), (110, -118), (82, 144), (-82, 144)]), rgb('#ffc94e'), 9, 1.4, .2, .4)
    mix(img, (255, 246, 200), np.exp(-(((xx - x) / (80 * S)) ** 2 + ((yy - y - 10) / (76 * .66 * S)) ** 2)) * .8)
    for u in (-44, 44):
        paste(img, T([(u - 6, -124), (u + 6, -124), (u * .76 + 5, 150), (u * .76 - 5, 150)]), rgb(dark), 4, 1.6, .3, .5)
    paste(img, T([(0, -62), (30, 14), (20, 62), (0, 78), (-20, 62), (-30, 14)]), rgb('#f0722e'), 5, 1.6, .3, .5)
    paste(img, T([(0, -18), (16, 26), (10, 58), (0, 66), (-10, 58), (-16, 26)]), rgb('#fff0b0'), 6, 1, .1, .4)
    paste(img, T([(-122, 150), (122, 150), (138, 190), (-138, 190)]), rgb(brass), 7, 3, .45, .7)
    paste(img, T([(-112, 156), (112, 156), (120, 172), (-120, 172)]), rgb(hi), 8, 1, .1, .5)
    return img


def chao_eira():
    """The threshing floor: rings of stone in the meadow, straw everywhere and a sheaf of wheat inlaid in the middle."""
    img = verdure(216)
    cx, cy, q = 2080 * S, 920 * S, .355
    R = 1560 * S
    d, a = np.hypot(xx - cx, (yy - cy) / q), np.arctan2((yy - cy) / q, xx - cx)
    m = ellipse(cx, cy, R, R * q, .008, 4)
    tufts(img, np.clip(1 - blur(m, 6) * 1.4, 0, 1) * np.clip(.42 + noise(41, 10), .04, 1), 3600, GRASS, 42, (10, 26))
    step = 118 * S * 1.35
    ring = np.floor(d / step).astype(int)
    n = np.maximum(6, (ring * 6.4 + 6).astype(int))
    seg = np.floor((a + np.pi + ring * .37) / (2 * np.pi) * n).astype(int) % n
    key = ring * 400 + seg
    _, lab = np.unique(key, return_inverse=True)
    st_, _ = lay(warp(lab.reshape(H, W).astype(np.int32), 5, 3), ['#dcc79c', '#cfb888', '#e6d5b0', '#c4ab7c', '#d6c19a'], '#7d6440', 4, 6, 8, 1, 217, 'pedra', .05)
    paste(img, m, st_, 5, 4, .45, .6)
    t = np.linspace(0, 2 * np.pi, 130, endpoint=False)
    rim = np.stack([cx + np.cos(t) * R * 1.004, cy + np.sin(t) * R * q * 1.01], 1)
    pebbles(img, [tuple(p) for p in rim], ['#d6c6a4', '#bfae8e', '#a89b84', '#e4d8bc'], 5, (12, 17))
    edge_tufts(img, rim + (0, 6), 380, 47, up=True, l=(9, 22))
    E = lambda r: ellipse(cx, cy, r * S, r * .62 * S)
    paste(img, E(400), rgb('#8a5a32'), 3, 4, .45, .7, 'madeira')
    paste(img, E(378), rgb('#c9563c'), 4, 2, .3, .5)
    paste(img, E(340), rgb('#f6e3b4'), 5, 2, .3, .4)
    gold = np.array([rgb(c) for c in ('#e2a93c', '#f0c05a', '#d4962c')])
    for k, u in enumerate(np.linspace(-1, 1, 9)):                            # the sheaf
        top = np.array([cx + u * 190 * S, cy - (190 - abs(u) * 50) * .72 * S])
        foot = np.array([cx - u * 80 * S, cy + 170 * .72 * S])
        mid = np.array([cx + u * 14 * S, cy + 40 * .72 * S])
        c = np.array([(1 - w) ** 2 * foot + 2 * w * (1 - w) * mid + w * w * top for w in np.linspace(0, 1, 16)])
        paste(img, stroke(c, 5), gold[2], k, 1.4, .3, .5)
        dirn = c[-1] - c[-4]
        ang = np.arctan2(dirn[1], dirn[0])
        pts = np.repeat(c[-7:], 2, 0)
        leaves(img, pts, np.full(14, 17.0), ang + np.tile([-.55, .55], 7), np.full(14, 7.0), gold[np.arange(14) % 2], seed=k)
    paste(img, poly(np.array([(cx - 46 * S, cy + 22 * S), (cx + 46 * S, cy + 22 * S), (cx + 40 * S, cy + 52 * S), (cx - 40 * S, cy + 52 * S)])), rgb('#c9483e'), 7, 2.6, .4, .6, 'pano')
    r = np.random.default_rng(9)
    k = 900
    w = np.sqrt(r.uniform(.05, 1.1, k)) * R
    b = r.uniform(0, 2 * np.pi, k)
    P = np.stack([cx + np.cos(b) * w, cy + np.sin(b) * w * q], 1)
    keep = np.hypot(P[:, 0] - cx, (P[:, 1] - cy) / .62) > 410 * S
    P, b = P[keep], b[keep]
    leaves(img, P, r.uniform(14, 34, len(P)), b + np.pi / 2 + r.normal(0, .6, len(P)), r.uniform(2, 3.4, len(P)), np.array([rgb(c) for c in ('#e9c767', '#d9b04a', '#f4dc92', '#c99b3c')])[r.integers(0, 4, len(P))], seed=11)
    flowers(img, spots((blur(m, 6) < .02) & (noise(45, 8) > .1), 44, 6, 40), ['#fff7ea', '#ffe07a', '#f4b6cf', '#ff9d7a'], 7, (4.5, 7.5))
    return img


def chao_aldeia():
    img = verdure(211)
    cx, cy, rx, ry = 2080 * S, 950 * S, 1700 * S, 520 * S
    m = ellipse(cx, cy, rx, ry, .012, 4)
    tufts(img, np.clip(1 - blur(m, 6) * 1.4, 0, 1) * np.clip(.42 + noise(41, 10), .04, 1), 3800, GRASS, 42, (10, 26))
    logs(img, m, 213)
    t = np.linspace(0, 2 * np.pi, 120)
    ring = np.stack([cx + np.cos(t) * rx * 1.004, cy + np.sin(t) * ry * 1.006], 1)
    pebbles(img, [tuple(p) for p in ring[::1]], ['#d6c6a4', '#bfae8e', '#a89b84', '#e4d8bc'], 5, (13, 18))
    edge_tufts(img, ring + (0, 6), 420, 47, up=True, l=(9, 22))
    lantern_sign(img, cx, cy + 10)
    flowers(img, spots((blur(m, 6) < .02) & (noise(45, 8) > .1), 50, 6, 40), ['#fff7ea', '#ffe07a', '#f4b6cf', '#c9b5f0'], 7, (4.5, 7.5))
    return img


def chao_raiz():
    f = noise(221, 6, 4)
    img = layers(f, [-.5, 0, .45], ['#5d4330', '#684b35', '#74543b', '#7f5d41'], 221, 3, .3, .3, 'pedra', 1.3)
    r = np.random.default_rng(6)
    R = [curve(d) for d in ('M0 300 C700 420 1300 200 2000 360 C2700 520 3400 300 4160 420', 'M0 1300 C800 1200 1500 1420 2200 1300 C2900 1180 3500 1400 4160 1280', 'M600 0 C700 500 500 1000 700 1600', 'M3500 0 C3300 600 3600 1100 3400 1600')]
    small = []
    for p in R:
        for k in range(3, len(p) - 4, 7):
            a = np.arctan2(*(p[k + 1] - p[k])[::-1]) + r.choice([-1, 1]) * r.uniform(.5, 1.1)
            q = [p[k]]
            for _ in range(9):
                a += r.normal(0, .22)
                q.append(q[-1] + np.array([np.cos(a), np.sin(a) * .7]) * 17)
            small.append(np.array(q))
    def root(p, w0, w1, seed):
        n = len(p)
        g = np.gradient(p, axis=0)
        nr = np.stack([-g[:, 1], g[:, 0]], 1) / (np.hypot(*g.T)[:, None] + 1e-6)
        w = np.linspace(w0, w1, n)[:, None] * (1 + .16 * np.sin(np.arange(n) * 1.3 + seed))[:, None]
        paste(img, poly(np.concatenate([p + nr * w, (p - nr * w)[::-1]])), rgb('#8d6540'), seed, 5, .5, .8, 'madeira', 1.4)
        for s, c in ((.45, '#6a4a2e'), (-.1, '#a87c52'), (-.5, '#7a5636')):
            mix(img, rgb(c), stroke(p + nr * w * s, 2.4) * .55)
    for k, q in enumerate(small):
        root(q, 7, 1.4, k)
    for k, p in enumerate(R):
        root(p, 21, 21, 50 + k)
    moss = np.clip(noise(225, 7) * 1.4 - .3, 0, 1)
    tufts(img, moss, 2600, ['#6f9a52', '#5c8a48', '#86ad5e', '#4c7a44'], 8, (5, 12), (4, 8), 1.0, (3, 5))
    for k, (x, y) in enumerate([(1200, 800), (1262, 842), (2900, 900), (2846, 938), (1980, 1120), (330, 900), (3850, 760), (2300, 640), (860, 1430)]):  # mushrooms that glow
        x, y, q = x * S, y * S, [20, 13, 22, 14, 16, 15, 18, 12, 15][k]
        mix(img, rgb('#9df0c8'), np.exp(-(((xx - x) / (q * 3)) ** 2 + ((yy - y) / (q * 2)) ** 2)) * .5)
        paste(img, ellipse(x, y, q, q * .66), rgb('#b8f2cf'), k, 3, .5, .7)
        paste(img, ellipse(x - q * .2, y - q * .14, q * .34, q * .22), rgb('#f2fff0'), k, 1, .1, .2)
    pebbles(img, spots(np.ones((H, W)), 40, 5, 90), ['#a58a6c', '#8f775c', '#b99d7c'], 6, (4, 12))
    return img


# ------------------------------------------------------------------ deserto
def chao_oasis():
    img = drifts(231, 10, ['#ecc27a', '#f2cd88', '#eec681', '#f5d69a', '#eabd74'], 34, face='#cf9a58', faces=1)
    lab, _ = courses(232, 74, 90, 110, 190)
    road, _ = lay(warp(lab, 5, 4), ['#e9c48c', '#dfb679', '#f0d09c', '#d6ab70', '#e6c497'], '#8f6338', 5, 9, 9, 1, 233, 'pedra', .05)
    w1, w2 = wavy(4, 14, 40), wavy(5, 14, 40)
    band = poly(np.concatenate([line(lambda x: 900 + w1(x), 200), line(lambda x: 1320 + w2(x), 200)[::-1]]))
    paste(img, band, road, 4, 4, .42, .5)
    r = np.random.default_rng(9)
    for k in range(16):  # sand blown over the paving
        x, y = r.uniform(0, W), r.choice([r.uniform(890, 960), r.uniform(1270, 1330)]) * S
        paste(img, ellipse(x, y, r.uniform(60, 190), r.uniform(10, 26), .2, k), rgb('#f0ca86'), k, 1.6, .16, .4, 'areia')
    P = curve('M1300 140 C1800 60 2500 80 3000 180 C3300 260 3260 520 2900 600 C2400 700 1700 680 1400 560 C1100 440 1050 220 1300 140')
    m = poly(P)
    pond(img, m, 235, ['#a6e6d2', '#6fd0c2', '#45b6b2', '#2f9ea2', '#268a94'], '#d9b27a')
    lilies(img, m, 8, 5)
    pebbles(img, [tuple(q + np.random.default_rng(k).normal(0, 6, 2)) for k, q in enumerate(P[::4])], ['#d9b98c', '#c4a274', '#b08e66', '#ecd6b0'], 7, (8, 17))
    edge_tufts(img, P, 360, 45, ['#6f9f4c', '#86b257', '#5a8c45', '#a3bf62'], up=True, l=(16, 40))
    return img


def glyph(img, x, y, k, col, a=.75):
    """Small carved signs: eye, wave, bird, sun, hourglass, step."""
    q = [lambda: [stroke([(x - 14, y), (x - 6, y - 7), (x + 6, y - 7), (x + 14, y), (x + 6, y + 6), (x - 6, y + 6)], 3, True), ellipse(x, y, 4, 4)],
         lambda: [stroke([(x - 16 + 8 * i, y + (-5 if i % 2 else 5)) for i in range(5)], 3), stroke([(x - 16 + 8 * i, y + 10 + (-5 if i % 2 else 5)) for i in range(5)], 3)],
         lambda: [poly(np.array([(x - 12, y + 6), (x - 4, y - 8), (x + 4, y - 8), (x + 14, y - 4), (x + 5, y + 6)])), stroke([(x - 2, y + 6), (x - 2, y + 13)], 3)],
         lambda: [ellipse(x, y, 7, 6)] + [stroke([(x + np.cos(b) * 10, y + np.sin(b) * 9), (x + np.cos(b) * 15, y + np.sin(b) * 13)], 2.6) for b in np.arange(8) * np.pi / 4],
         lambda: [poly(np.array([(x - 10, y - 11), (x + 10, y - 11), (x, y)])), poly(np.array([(x - 10, y + 11), (x + 10, y + 11), (x, y)]))],
         lambda: [stroke([(x - 13, y + 9), (x - 13, y + 2), (x - 4, y + 2), (x - 4, y - 5), (x + 5, y - 5), (x + 5, y - 11), (x + 13, y - 11)], 3)]][k % 6]()
    m = np.clip(np.sum(q, 0), 0, 1)
    mix(img, rgb(col), m * a)
    mix(img, (255, 240, 208), np.clip(shift(m, 1.6, 2) - m, 0, 1) * .5)


def chao_piramide():
    lab, ends = courses(241, 90, 104, 150, 230)
    img, _ = lay(warp(lab, 5, 2), ['#d9a765', '#cd9a58', '#e2b575', '#c18d4e', '#d4a46a'], '#6b4526', 5, 6, 9, 1, 242, 'pedra', .05)
    r = np.random.default_rng(3)
    for k, (x, y, w, h) in enumerate(ends):
        if r.random() < .34 and x > 0 and x + w < W and not 660 * S < y + h / 2 < 940 * S:
            glyph(img, x + w / 2, y + h / 2, int(r.integers(6)), '#7d4d28')
    b = lambda a, c: poly(np.array([(-10, a), (4170, a), (4170, c), (-10, c)]) * S)
    paste(img, b(690, 910), rgb('#e0b04e'), 3, 4, .45, .7)
    paste(img, b(712, 888), rgb('#2f9c98'), 4, 2, .3, .3, 'pedra')
    for k in range(14):
        x = 260 + 300 * k
        if k % 2 == 0:
            lozenge('#c8683a', 40, '#f2c866', .82)(img, x * S, 800 * S, k)
        else:
            glyph(img, x * S, 800 * S, k // 2, '#bff0e2', .85)
    return img


# ------------------------------------------------------------------ cidade
def chao_ilhas():
    img, m = slabs_ivory(251)
    f = line(lambda x: 980 + 26 * np.sin(x / 420), 200)
    k = stroke(f, 30)
    paste(img, k, rgb('#5a9cc8'), 3, 3, .34, .6)
    stitches(img, f, '#f6d878', 12, 52, 26, 2)
    flowers(img, spots((noise(77, 9) > .45) & (m < .5) & (k < .1), 44, 3, 40), ['#ffffff', '#bfe0f5', '#ffe28a'], 4, (3, 4.6))
    return img


# ------------------------------------------------------------------ teatro
def chao_teatro():
    img, _ = planks(261, ['#a05a3e', '#945037', '#ab6547', '#874830', '#9b5a43', '#a8604a'], '#3a1c20', 42, 52, 520, 1100, nails='#3f2320')
    cx, cy, R = 2080 * S, 1120 * S, 470 * S
    q = .58
    E = lambda r: ellipse(cx, cy, r, r * q)
    paste(img, E(R), rgb('#6e2433'), 3, 3, .4, .5)
    paste(img, E(R * .95), rgb('#e9bb56'), 4, 2, .3, .7)
    paste(img, E(R * .87), rgb('#8a3340'), 5, 2, .3, .3)
    for n, r1, r2, off, a_, b_ in ((8, .5, .2, np.pi / 8, '#d99a3e', '#b67a2c'), (4, .62, .2, np.pi / 4, '#f0c463', '#cf9a3c'), (4, .84, .19, 0, '#ffe49a', '#e2ae4a')):
        for k in range(n):
            a = off + k * 2 * np.pi / n
            for s, c in ((-1, a_), (1, b_)):
                b = a + s * np.pi / n
                paste(img, poly(np.array([(cx, cy), (cx + np.cos(b) * R * r2, cy + np.sin(b) * R * r2 * q), (cx + np.cos(a) * R * r1, cy + np.sin(a) * R * r1 * q)])), rgb(c), k, 2, .32, .5)
    # trapdoor
    b = lambda x0, y0, x1, y1: poly(np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]) * S)
    paste(img, b(1764, 364, 2396, 716), rgb('#d9a748'), 6, 2, .3, .7)
    door, _ = planks(263, ['#7d4232', '#73392c', '#874a38'], '#2d1518', 34, 40, 700, 900, nails='#d9a748')
    paste(img, b(1784, 384, 2376, 696), door, 7, 1.6, .2, .3)
    mix(img, rgb('#2d1518'), b(1784, 536, 2376, 544))
    paste(img, np.clip(ellipse(2300 * S, 440 * S, 20, 13) - ellipse(2300 * S, 440 * S, 13, 7.5), 0, 1), rgb('#f0c463'), 8, 2, .4, .8)
    for x in (940, 3220):
        cross(img, x * S, 740 * S, 24, '#f0c463')
    paste(img, b(-10, 6, 4170, 46), rgb('#e2ae4a'), 9, 3, .4, .8)
    img *= 1 - (np.clip((yy / H - .86) / .14, 0, 1) * .16)[..., None]
    return img


# ------------------------------------------------------------------ arquipélago
def shore(img, f, seed, below=False, pal=('#d8f3ee', '#8fd9d6', '#4fb9c4')):
    """The last wave of the tide: foam, then ever deeper water."""
    s = 1 if below else -1
    for k, (d, c) in enumerate(((0, '#fffdf4'), (34, pal[0]), (74, pal[1]), (128, pal[2]))):
        w = wavy(seed + k, 26, 16)
        e = line(lambda x: f(x) + s * d + w(x), 220)
        far = np.array([(W + 9, -9 if s < 0 else H + 9), (-9, -9 if s < 0 else H + 9)], np.float32)
        paste(img, poly(np.concatenate([e, far])), rgb(c), seed + k, 2.4, .2 if k else .3, .6, force=.8)


def shells(img, pts, seed):
    r = np.random.default_rng(seed)
    for k, (x, y) in enumerate(pts):
        R, a0 = r.uniform(9, 14), r.uniform(-.5, .5) - np.pi / 2
        c = rgb(['#f3b7a2', '#f7dcc0', '#e98f7c', '#f5e6d2'][k % 4])
        t = np.linspace(-1.15, 1.15, 13)
        fan = [(x, y)] + [(x + np.cos(a0 + v) * R * (1 + .07 * np.cos(v * 14)), y + np.sin(a0 + v) * R * .8) for v in t]
        paste(img, poly(np.array(fan)), c, k, 2.2, .45, .7)
        for v in t[2:-1:2]:
            mix(img, c * .74, stroke([(x, y), (x + np.cos(a0 + v) * R * .92, y + np.sin(a0 + v) * R * .74)], 1.3) * .7)


def star_fish(img, x, y, R, col, seed):
    t = np.arange(10) * np.pi / 5 + seed
    paste(img, blur(poly(np.stack([x + np.cos(t) * R * np.where(np.arange(10) % 2, .45, 1), y + np.sin(t) * R * .72 * np.where(np.arange(10) % 2, .45, 1)], 1)), .8), rgb(col), seed, 2.6, .45, .7)


BEACH = ['#f4dba6', '#f8e4b8', '#f1d59c', '#fae9c4', '#efd097']


def chao_porto():
    img = drifts(271, 8, BEACH, 30, bumps=4, face='#dcb984', faces=0, ao=.26, fall=.07)
    shore(img, lambda x: 205 + 26 * np.sin(x / 520), 272)
    shells(img, spots((yy > 300 * S) & (yy < 1180 * S), 16, 4, 130), 5)
    star_fish(img, 760 * S, 560 * S, 19, '#ee8f5a', 1)
    star_fish(img, 3380 * S, 860 * S, 17, '#e2725b', 2)
    footprints(img, [((1500 + i * 72) * S, (700 + (i % 2) * 44 + i * 6) * S) for i in range(10)], '#d0a468', r=7)
    dock, _ = planks(273, ['#d58d66', '#c97f59', '#df9b74', '#bd734f', '#d18a69'], '#5a3428', 40, 50, 420, 700, vertical=True, nails='#5a3428')
    b = poly(np.array([(-10, 1220), (4170, 1220), (4170, 1610), (-10, 1610)]) * S)
    paste(img, b, dock, 3, 6, .5, .6)
    paste(img, poly(np.array([(-10, 1204), (4170, 1204), (4170, 1262), (-10, 1262)]) * S), rgb('#a8623f'), 4, 4, .45, .7, 'madeira', 1.3)
    for k in range(9):
        rope(img, (240 + k * 460) * S, 1232 * S, 22, 6, '#ecd196', k, 2)
    return img


def corals(img, pts, seed, pal=('#e2725b', '#f09a78', '#d7598a', '#f3b84f')):
    r = np.random.default_rng(seed)
    for k, (x, y) in enumerate(pts):
        c = rgb(pal[k % len(pal)])
        for j in range(r.integers(4, 7)):
            a, l = -np.pi / 2 + r.normal(0, .7), r.uniform(16, 32)
            tip = np.array([x + np.cos(a) * l, y + np.sin(a) * l])
            q = stroke([(x, y), tuple((np.array([x, y]) * .4 + tip * .6) + r.normal(0, 2, 2)), tuple(tip)], 7)
            q = np.maximum(q, ellipse(*tip, 5.4, 5))
            paste(img, q, c * r.uniform(.9, 1.1), k + j, 2.4, .4, .7)


def island_edges(img, name, col='#8fd9d6', foam='#fffdf4', w=30):
    """Foam (or frost) along the inner cuts of a floor made of islands."""
    o = outline(name)
    gap = 1 - o
    gap[:int(60 * S)] = 0
    d = cv2.distanceTransform((gap < .5).astype(np.uint8), cv2.DIST_L2, 5) + noise(7, 30) * 5
    mix(img, rgb(col), np.clip(1 - np.abs(d - w * .75) / 9, 0, 1) * .5)
    paste(img, blur((d < w * .55).astype(np.float32), 1), rgb(foam), 5, 2.4, .25, .6)
    return img


def chao_ilhas_tinta():
    img = drifts(281, 9, BEACH, 34, bumps=5, face='#dcb984', faces=1, ao=.28, fall=.08)
    island_edges(img, 'chao_ilhas_tinta')
    shells(img, spots(np.ones((H, W)), 16, 4, 150), 5)
    corals(img, [(380 * S, 1290 * S), (3780 * S, 390 * S), (900 * S, 330 * S), (3350 * S, 1330 * S)], 5)
    star_fish(img, 1120 * S, 1180 * S, 18, '#ee8f5a', 1)
    star_fish(img, 3020 * S, 700 * S, 17, '#d7598a', 2)
    pebbles(img, spots(np.ones((H, W)), 26, 5, 110), ['#dcc49a', '#c9b08a', '#efe0c0', '#a9a095'], 6, (4, 11))
    return img


SEA_ROCK = ['#5f8fae', '#5482a2', '#6c9cba', '#4a7696', '#74a6bf']


def chao_tres():
    lab = cobbles(291, 74, 1.5)
    img, m = lay(lab, SEA_ROCK, '#27465f', 6, 12, 11, 1.1, 292, 'pedra', .05)
    tufts(img, np.clip(noise(295, 7) * 1.5 - .3, 0, 1) * (m < .5), 16000, ['#4fae96', '#6cc3a4', '#3b9683'], 8, (7, 17), (3, 6), .8, (3, 5))
    island_edges(img, 'chao_tres', '#7fd0dc', '#d9f6f4', 26)
    corals(img, [(280 * S, 1390 * S), (2060 * S, 270 * S), (3680 * S, 1290 * S), (900 * S, 420 * S), (3420 * S, 420 * S)], 5)
    shells(img, spots(m, 12, 4, 170), 5)
    return img


def chao_gruta():
    lab = cobbles(301, 88, 1.55)
    img, m = lay(lab, ['#5a86a6', '#4f7a9a', '#6793b1', '#466f8e', '#6b86a8'], '#223c54', 6, 14, 12, 1.1, 302, 'pedra', .05)
    for k, (x, y, a, b) in enumerate(((700, 1200, 250, 78), (3400, 700, 300, 90), (2000, 1410, 210, 64))):
        q = ellipse(x * S, y * S, a * S, b * S, .07, k)
        pond(img, q, 303 + k, ['#8fe0dc', '#5cc3cc', '#3aa3ba', '#2a86a6', '#226f92'], '#3f6684')
    stitches(img, [(2080 * S + np.cos(a) * 430 * S, 800 * S + np.sin(a) * 300 * S) for a in np.linspace(0, 2 * np.pi, 160)], '#f2d27c', 7, 26, 15, 2)
    r = np.random.default_rng(2)
    for k, (x, y) in enumerate(spots(m, 26, 6, 130)):  # glints of pearl
        mix(img, rgb('#aef3ee'), np.exp(-(((xx - x) / 12) ** 2 + ((yy - y) / 8) ** 2)) * .5)
        pebbles(img, [(x, y)], ['#d9fbf5', '#c4eef2'], k, (3.4, 5))
    corals(img, [(330 * S, 420 * S), (3860 * S, 1330 * S), (1280 * S, 1440 * S)], 7)
    return img


# ------------------------------------------------------------------ ferrovia
def rails(img, y1, y2, ties, y0, y3, seed):
    for k, x in enumerate(ties):
        q = poly(np.array([(x - 26, y0), (x + 26, y0), (x + 27, y3), (x - 27, y3)]) * S)
        paste(img, q, rgb(['#8a6040', '#7e5638', '#946a48'][k % 3]), seed + k, 4, .5, .7, 'madeira', 1.4)
        for y in (y1, y2):
            pebbles(img, [((x - 17) * S, (y - 24) * S), ((x + 17) * S, (y + 24) * S)], ['#aab2bf'], k, (3, 3.4))
    for y in (y1, y2):
        paste(img, poly(np.array([(-10, y - 15), (4170, y - 15), (4170, y + 15), (-10, y + 15)]) * S), rgb('#7d8592'), seed, 5, .5, .5)
        paste(img, poly(np.array([(-10, y - 9), (4170, y - 9), (4170, y + 5), (-10, y + 5)]) * S), rgb('#d5dbe3'), seed + 1, 1.2, .1, .9)


def ballast(seed, pal, joint):
    lab = cobbles(seed, 19, 1.25, 1)
    return lay(lab, pal, joint, 3, 4, 5, 1.1, seed + 1, 'pedra', .1)[0]


def snow_edge(img, f, seed, side=-1, w=60):
    a = wavy(seed, w * .6, 26)
    e = line(lambda x: f(x) + a(x), 260)
    e2 = line(lambda x: f(x) + side * w, 60)
    paste(img, blur(poly(np.concatenate([e, e2[::-1]])), 1), rgb('#f1f6fd'), seed, 4, .3, .7, 'neve', hue=.35)


def chao_estacao():
    lab, _ = courses(311, 78, 92, 120, 180)
    img, _ = lay(warp(lab, 5, 2), ['#aeb3c2', '#a2a8b8', '#bac0cd', '#979db0', '#b3afc0'], '#5b6076', 4, 7, 8, 1, 312, 'pedra', .035, hue=.7)
    b = lambda a, c: poly(np.array([(-10, a), (4170, a), (4170, c), (-10, c)]) * S)
    paste(img, b(-10, 556), ballast(313, ['#8d8f9c', '#7d7f8d', '#9c9dab', '#6f7180'], '#3d3f4d'), 3, 2, .2, .2)
    rails(img, 160, 400, [80 + 240 * k for k in range(18)], 96, 464, 5)
    paste(img, b(550, 650), rgb('#c9a15a'), 4, 6, .5, .8, 'pedra')
    paste(img, b(572, 628), rgb('#f2cd6a'), 5, 1.6, .2, .4, 'pedra')
    for k in range(52):
        pebbles(img, [((40 + k * 80) * S, 600 * S)], ['#fff0be'], k, (6.4, 7))
    snow_edge(img, lambda x: 560, 6, -1, 34)
    r = np.random.default_rng(8)
    for k in range(7):  # snow swept into heaps
        x, y = r.uniform(80, W - 80), r.uniform(1380, 1570) * S
        paste(img, ellipse(x, y, r.uniform(70, 190), r.uniform(14, 30), .16, k), rgb('#eef4fc'), k, 4, .3, .7, 'neve', hue=.35)
    return img


def chao_tunel():
    img = layers(noise(321, 7, 6), [-.45, .05, .5], ['#8a6c50', '#94765a', '#9e8063', '#a88a6c'], 321, 3, .3, .3, 'pedra', 1.3)
    b = poly(np.concatenate([line(lambda x: 818 + wavy(3, 16, 40)(x), 200), line(lambda x: 1186 + wavy(4, 16, 40)(x), 200)[::-1]]))
    paste(img, blur(b, 1), ballast(323, ['#8f8276', '#80746a', '#a09284', '#6f655d'], '#40352d'), 3, 3, .3, .3)
    rails(img, 900, 1100, [100 + 300 * k for k in range(14)], 850, 1150, 5)
    pebbles(img, spots(1 - b, 90, 5, 46), ['#b59a7c', '#a0876c', '#c6ad8e', '#7a6a5c'], 6, (4, 13))
    r = np.random.default_rng(4)
    for k, (x, y) in enumerate([(640, 390), (700, 400), (2640, 300), (2940, 1400), (3000, 1410), (1500, 1420), (3760, 420), (210, 1330)]):
        crystal(img, x * S, y * S, r.uniform(30, 52), k)
    coal = spots(1 - b, 60, 15, 40)
    pebbles(img, coal, ['#3b3844', '#4a4654', '#2f2c38'], 9, (3, 7))
    return img


def crystal(img, x, y, h, seed, pal=('#c8f3f7', '#8fdbe8', '#5fb9d6')):
    r = np.random.default_rng(seed)
    mix(img, rgb('#a6ecf5'), np.exp(-(((xx - x) / (h * 1.1)) ** 2 + ((yy - y + h * .3) / (h * .7)) ** 2)) * .4)
    for dx, s, lean in ((-.42, .62, -.3), (.4, .7, .28), (0, 1, 0.02)):
        w, l = h * .2 * s + 2, h * s
        bx, tx = x + dx * h * .5, x + dx * h * .5 + lean * l * .5
        tip, sh = (tx, y - l), y - l * .72
        paste(img, poly(np.array([(bx - w, y), (bx - w + lean * l * .36, sh), tip, (bx + lean * l * .36, sh + 3), (bx, y + 2)])), rgb(pal[0]), seed, 2, .3, .5)
        paste(img, poly(np.array([(bx, y + 2), (bx + lean * l * .36, sh + 3), tip, (bx + w + lean * l * .36, sh), (bx + w, y)])), rgb(pal[1 + int(r.integers(2))]), seed + 1, 2, .3, .5)


def chao_vagao():
    img, _ = planks(331, ['#9c6a45', '#8f5e3b', '#a87650', '#845536', '#97663f'], '#3d2416', 36, 46, 520, 980, nails='#d0a45c')
    runner(img, -40, 4200, 700, 1160, False, '#2f5570', '#e0b65e', 5, lozenge('#e0b65e', 46, '#b5483f'))
    return img


# ------------------------------------------------------------------ espelhos
def chao_x7_fenda_chao_neve():
    img = drifts(341, 9, ['#e2ebf7', '#eef4fc', '#e6eefa', '#f4f8fe', '#dfe9f7', '#edf3fc'], 50, 'neve', 4, .8, .24, .13, '#b9cdec', 1, .35)
    ice(img, 800 * S, 1120 * S, 300 * S, 94 * S, 4)
    ice(img, 3400 * S, 620 * S, 330 * S, 96 * S, 7)
    island_edges(img, 'chao_x7_fenda_chao_neve', '#8cc5e0', '#ffffff', 34)
    r = np.random.default_rng(6)
    for s, x0 in ((-1, 1890), (1, 2605)):  # cracks running from the rift
        for k in range(7):
            y = 140 + k * 215
            p = [(x0 * S, y * S)]
            a = (np.pi if s < 0 else 0) + r.normal(0, .3)
            for _ in range(5):
                a += r.normal(0, .5)
                p.append((p[-1][0] + np.cos(a) * r.uniform(12, 30), p[-1][1] + np.sin(a) * r.uniform(8, 20)))
            c = stroke(p, 3)
            mix(img, rgb('#6fa6cf'), c * .8)
            mix(img, (255, 255, 255), np.clip(shift(c, 1.4, 1.8) - c, 0, 1) * .8)
    footprints(img, [((1250 + i * 74) * S, (660 + (i % 2) * 44) * S) for i in range(7)], '#9db8dc', r=8)
    return img


def chao_salao():
    lab, par = grid(152, 100, 12, 0)
    img, m = lay(lab, ['#f5f3fa', '#c3c7dc'], '#8f94b4', 3, 4, 7, .9, 352, 'papel', .02, force=.5, hue=.4,
                 pick=lambda n, g: np.bincount(lab.ravel(), par.ravel(), n).astype(int) // np.maximum(np.bincount(lab.ravel(), minlength=n), 1))
    # polished: slanted bands of light and a faint rainbow
    d = xx + yy * .55
    for k, (x0, w, c, a) in enumerate(((300, 120, '#ffd4de', .34), (980, 150, '#dbf7d8', .3), (1660, 130, '#cfeaff', .36), (2200, 90, '#fff2c4', .32))):
        mix(img, rgb(c), np.exp(-((d - x0 - 200) / w) ** 2) * a)
        mix(img, (255, 255, 255), np.exp(-((d - x0 - 200) / (w * .16)) ** 2) * .4)
    r = np.random.default_rng(3)
    for x, y in spots(m, 34, 5, 90):
        s = r.uniform(5, 10)
        for a in (0, np.pi / 2):
            mix(img, (255, 255, 255), stroke([(x - np.cos(a) * s, y - np.sin(a) * s), (x + np.cos(a) * s, y + np.sin(a) * s)], 1.6) * .9)
    b = poly(np.array([(-10, -10), (4170, -10), (4170, 44), (-10, 44)]) * S)
    paste(img, b, rgb('#c9b2e4'), 5, 3, .4, .8)
    return img


# ------------------------------------------------------------------ arquivo
def pages(seed):
    """A floor made of pages laid like slabs."""
    r = np.random.default_rng(seed)
    img = np.ones((H, W, 3), np.float32) * rgb('#a87f50')
    skin(img, seed, 1.2, grain='madeira')
    pal = ['#f3e4c0', '#ecd9b0', '#f8edd2', '#e6cfa2', '#f0dfbd', '#ead3b0']
    P = [(c * 118 + (q % 2) * 59 + r.normal(0, 7), q * 82 + r.normal(0, 5)) for q in range(-1, H // 82 + 2) for c in range(-1, W // 118 + 2)]
    r.shuffle(P)
    for k, (x, y) in enumerate(P):
        w, h, a = r.uniform(58, 70), r.uniform(42, 50), r.normal(0, .07)
        c, s = np.cos(a), np.sin(a)
        T = lambda u, v: (x + u * c - v * s, y + u * s + v * c)
        paste(img, poly(np.array([T(-w, -h), T(w, -h), T(w, h), T(-w, h)])), rgb(pal[r.integers(len(pal))]) * r.uniform(.95, 1.03), k, 2.8, .42, .55)
        ink = np.zeros((H, W), np.uint8)
        kind = r.random()
        q = lambda p: np.round(np.array(p) * 16).astype(np.int32)
        if kind < .72:
            for j in range(8):
                e = .82 if j % 4 != 3 else r.uniform(-.1, .6)
                cv2.polylines(ink, [q([T(-w * .82, -h + 14 + j * 10.5), T(w * e, -h + 14 + j * 10.5)])], False, 120, 2, cv2.LINE_AA, 4)
        elif kind < .86:  # a sketched chart
            cv2.polylines(ink, [q([T(-w * .7 + i * w * .2, np.sin(i * 1.1 + k) * h * .4) for i in range(8)])], False, 170, 2, cv2.LINE_AA, 4)
            cv2.circle(ink, tuple(int(v) for v in q([T(w * .45, -h * .4)])[0]), 16 * 9, 170, 2, cv2.LINE_AA, 4)
        else:  # two columns
            for j in range(8):
                for u0, u1 in ((-.84, -.1), (.1, .84)):
                    cv2.polylines(ink, [q([T(w * u0, -h + 14 + j * 10.5), T(w * u1, -h + 14 + j * 10.5)])], False, 110, 2, cv2.LINE_AA, 4)
        ys, xs = slice(max(0, int(y - h - 9)), int(y + h + 9)), slice(max(0, int(x - w - 9)), int(x + w + 9))
        if y + h > 0 and x + w > 0:
            mix(img[ys, xs], rgb('#8b6443'), ink[ys, xs] / 255.0)
    return img


def chao_arquivo():
    img = pages(361)
    f = line(lambda x: 800 + 24 * np.sin(x / 560), 220)
    stitches(img, f, '#d9a441', 7, 26, 15, 2)
    return img


def chao_arquivo3():
    img = pages(371)
    return island_edges(img, 'chao_arquivo3', '#c99a4e', '#fff3d2', 16)


def chao_arquivo_vao():
    img = pages(381)
    return island_edges(img, 'chao_arquivo_vao', '#d9a441', '#fff3d2', 16)


FLOORS = {k: v for k, v in list(globals().items()) if k.startswith('chao_')}


def job(n):
    import time
    t = time.time()
    img = FLOORS[n]()
    finish(img, outline(n), name=f'{OUT}/{n}.webp')
    return n, f'{time.time() - t:.1f}s', os.path.getsize(f'{OUT}/{n}.webp') // 1024


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    cv2.setNumThreads(1)
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(job, sys.argv[1:] or FLOORS):
            print(*r, flush=True)
