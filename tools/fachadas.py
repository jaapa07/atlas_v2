"""The set pieces that stand outdoors (castle, windmill, mushrooms, ice throne, archive, mountains), painted by tools/moveis.py.

Same units as the furniture: 100 = 1 world unit, standing on y = 0 with x = 0 in the middle.
"""
from scipy.spatial import Delaunay
from paredes import moon
from moveis import *

R = {}                                                                     # id -> (width, height, lies on the floor, recipe, pixels per unit)


def mv(name, w, h, flat=False, k=None):
    def put(f):
        R[name] = (w, h, flat, f, k)
        return f
    return put


SAND = ['#ecdfc6', '#e0d0b2', '#f4ead6', '#d6c6a8', '#e6d6ba']
SJ = '#8f7d5c'
LIME = ['#fbf4e4', '#f3e9d4', '#fffaf0', '#eee2ca']
TILE = ['#d8583a', '#c94a30', '#e56a48', '#b8402a']
IVY = ['#3f7a3a', '#5a9a48', '#7ab85a', '#4a8a44']
ICE = ['#e9f6fd', '#c9e6f6', '#a5d0ec', '#86b8e2', '#f6fcff']


def cone(t, x, y0, y1, w, cols=TILE, seed=3, rows=8, bend=0.17, tile=30, shade=0.34):
    """A pointed roof of paper tiles, from its tip y0 down to y1."""
    half = lambda y: max(1.6, w / 2 * (y - y0) / (y1 - y0))
    at = lambda u, y: (x + u * half(y), y + bend * half(y) * np.sqrt(max(0.0, 1 - u * u)))
    U = np.linspace(-1, 1, 29)
    t.sh([(x, y0 - 4)] + [at(u, y1 + 3) for u in U[::-1]], tn(cols[0], 0.42), seed, 7)
    r, d = np.random.default_rng(seed), (y1 - y0) / rows
    for j in reversed(range(rows)):
        a, b = y0 + d * j, y0 + d * (j + 1)
        n = max(2, int(round(np.pi * half(b) / tile)))
        e = np.linspace(-1, 1, n + 1) + (1 / n if j % 2 else 0)
        e = np.sin(np.unique(np.clip(np.concatenate([[-1], e, [1]]), -1, 1)) * np.pi / 2)
        for u0, u1 in zip(e, e[1:]):
            if u1 - u0 > 0.02:
                low = [at(u1 + (u0 - u1) * v, b - d * 0.22 + d * 0.34 * np.sin(np.pi * v)) for v in np.linspace(0, 1, 7)]
                t.sh([at(u0, a - d * 0.12), at(u1, a - d * 0.12)] + low, rgb(cols[int(r.integers(len(cols)))]) * r.uniform(0.95, 1.06), int(r.integers(99)), 2.6)
    t.dark([(x, y0), at(0.25, y1), at(0.7, y1), at(1.0, y1)], shade, 18)
    return t.soft([(x, y0 + 8), at(-0.72, y1 - 6), at(-0.4, y1 - 4)], '#fff3d8', 0.2, 12, False)


def merlons(t, x0, x1, y, w=54, h=46, gap=41, pal=SAND, joint=SJ, seed=3):
    x, i = x0, 0
    while x + w <= x1 + 1:
        t.rc(x, y - h, x + w, y + 5, joint, seed + i, 2, 4, grain='pedra').rc(x + 1.4, y - h + 1, x + w * 0.56, y + 3, pal[i % len(pal)], i, 2, 1.8, grain='pedra', force=1.4).rc(x + w * 0.58, y - h + 1, x + w - 1.4, y + 3, pal[(i + 2) % len(pal)], i + 5, 2, 1.8, grain='pedra', force=1.4)
        t.rc(x - 5, y - h - 10, x + w + 5, y - h + 3, '#fbf2de', i + 2, 3, 4, grain='pedra')
        x, i = x + w + gap, i + 1
    return t


def ivy(t, x, y, w, h, n=60, seed=3, l=17, pal=IVY):
    """A patch of leaves that climbs from (x, y): thicker below."""
    r = np.random.default_rng(seed)
    v = r.random(n) ** 1.5
    u = r.normal(0, 0.34, n) * (1.1 - 0.7 * v)
    p = np.stack([x + u * w + np.sin(v * 7 + seed) * w * 0.12, y - v * h], 1)
    p = p[np.argsort(p[:, 1])]
    return t.leaf(p, l, r.uniform(0.2, np.pi - 0.2, n), l * 0.56, pal, seed)


def tufts(t, xs, y, seed=3, l=24, pal=('#4f9a3f', '#6fb84e', '#3f8436')):
    r = np.random.default_rng(seed)
    p = np.array([(x + r.uniform(-9, 9), y) for x in xs for _ in range(6)])
    return t.leaf(p, l, -np.pi / 2 + r.normal(0, 0.5, len(p)), l * 0.24, list(pal), seed)


def lit_window(t, x, y, w, h, point=0.2, stone='#fbf2de', bars=True):
    """An arched window with the light on, standing on (x, y)."""
    A = lambda a, b, dy=0: [(u, v + dy) for u, v in arch(x, y, a, b, point)]
    t.sh(A(w + 26, h + 16, 3), SJ, 3, 4, grain='pedra').sh(A(w + 20, h + 12, 2), stone, 4, 1.4, grain='pedra', force=1.5).sh(A(w + 4, h + 3), '#5a3f28', 5, 0.8)
    t.sh(A(w, h), '#f4b84a', 5, 0.6).sh(A(w * 0.74, h * 0.82), '#ffe08a', 5, 0.4, edge=0.2)
    if bars:
        t.ln([(x, y), (x, y - h + 3)], 4, '#6d4a2a', 3, 1.4).ln([(x - w / 2, y - h * 0.46), (x + w / 2, y - h * 0.46)], 4, '#6d4a2a', 3, 1.4)
    return t.rc(x - w / 2 - 18, y - 2, x + w / 2 + 18, y + 9, stone, 4, 2.4, 4, grain='pedra')


def voussoirs(t, w, h, th, n=13, base=0, cols=('#fbf2de', '#eadcc0'), key=None):
    """Stones around a round-headed opening w x h, with its jambs."""
    r0, cy = w / 2, base - (h - w / 2)
    for d in (-1, 1):
        m = max(2, int(round((h - w / 2) / 44)))
        for i in range(m):
            a, b = cy + (base - cy) * i / m, cy + (base - cy) * (i + 1) / m
            e = th * (1.12 if i % 2 else 0.94)
            t.rc(*sorted((d * r0, d * (r0 + e)))[:1], a + 0.8, sorted((d * r0, d * (r0 + e)))[1], b - 0.8, cols[(i + (d > 0)) % 2], i + 2, 2, 3.4, grain='pedra', force=1.4)
    for i in range(n):
        a0, a1 = np.pi * i / n + 0.012, np.pi * (i + 1) / n - 0.012
        e = r0 + th * (1.12 if i % 2 else 0.98)
        q = [(np.cos(a) * r_, cy - np.sin(a) * r_) for r_, a in ((r0, a0), (e, a0), (e, (a0 + a1) / 2), (e, a1), (r0, a1), (r0, (a0 + a1) / 2))]
        t.sh(q, cols[i % 2], i + 3, 3.4, grain='pedra', force=1.4)
    if key:
        t.sh([(-17, cy - r0 + 2), (17, cy - r0 + 2), (25, cy - r0 - th * 1.5), (-25, cy - r0 - th * 1.5)], G4, 4, 4).sh([(-13, cy - r0), (13, cy - r0), (20, cy - r0 - th * 1.5 + 4), (-20, cy - r0 - th * 1.5 + 4)], G1, 5, 0.8)
    return t


def torch(t, x, y):
    """A wall torch; its flame is a separate piece."""
    t.sh([(x - 5, y + 14), (x + 5, y + 14), (x + 8, y - 34), (x - 8, y - 34)], '#6d4326', 4, 4, grain='madeira').rc(x - 12, y - 42, x + 12, y - 30, '#3f434d', 4, 3, 3).rc(x - 9, y - 6, x + 9, y + 2, '#3f434d', 5, 2, 2.4)
    return t.ln([(x - 16, y + 26), (x, y + 18), (x, y + 4)], 5, '#3f434d', 4, 2.4, True)


# ------------------------------------------------------------------ the castle

@mv('castelo_fachada', 2960, 680, k=1.0)
def _(t):
    far = ['#d9d2c8', '#cdc6be', '#e2dcd2', '#c6bfb8']
    t.stones(-292, -560, 292, -330, far, 5, 30, 58, '#93897c')            # the keep, further away
    merlons(t, -292, 292, -560, 50, 40, 39, far, '#93897c')
    lit_window(t, 0, -432, 62, 92, 0.3)
    for x in (-352, 352):
        t.tower(x, -590, -330, 128, 132, far, '#93897c', int(x) % 9 + 3, 30, 5, 0.08)
        cone(t, x, -760, -584, 176, ['#5f86b8', '#5078aa', '#7096c6'], 5, 5, 0.12)
        lit_window(t, x, -470, 32, 60, 0.2)
    t.stones(-1470, -384, 1470, 0, SAND, 7, 32, 66, SJ)                    # curtain wall
    t.dark(rect(-1470, -384, 1470, -330), 0.16, 26)
    for x in (-1100, -590, 590, 1100):
        t.soft([(x - 130, -330), (x + 130, -330), (x + 90, -90), (x - 90, -90)], '#fff3d4', 0.3, 70)
    r_ = np.random.default_rng(4)
    for i in range(54):                                                    # some stones stand out
        x, y = r_.uniform(-1440, 1440), r_.uniform(-330, -70)
        if abs(x) > 190 and min(abs(abs(x) - c) for c in (355, 590, 850)) > 70:
            t.rc(x - 27, y - 13, x + 27, y + 13, SAND[i % 5], i, 4, 4, grain='pedra', force=1.6)
    t.stones(-1470, -52, 1470, 2, ['#c9b896', '#bba985', '#d6c6a4'], 9, 26, 84, '#7a6a4c')     # plinth
    t.rc(-1470, -60, 1470, -48, '#e9dcc0', 5, 3, 4, grain='pedra')
    t.rc(-1470, -398, 1470, -378, '#fbf2de', 4, 4, 7, grain='pedra')
    merlons(t, -1462, 1470, -396, 54, 48, 41)
    for x in (-1100, -590, 590, 1100):
        lit_window(t, x, -150, 68, 118, 0.22)
        for i in range(5):                                                 # flower boxes
            t.el(x - 34 + i * 17, -152 - (i % 2) * 5, 7.6, 7.4, ['#e5533d', '#f2b632', '#e86f9a'][i % 3], i, 2).el(x - 34 + i * 17, -152 - (i % 2) * 5, 2.6, 2.6, '#fff6d8', 3, 0.4)
        t.leaf([(x - 40 + i * 11, -146) for i in range(8)], 15, np.linspace(2.6, 0.5, 8), 6, IVY, 4).rc(x - 47, -146, x + 47, -128, '#a8713c', 4, 3, 4, grain='madeira')
    for x in (-850, 850):                                                  # round towers
        t.tower(x, -430, 0, 300, 322, SAND, SJ, 5 + (x > 0), 32, 8, 0.07, shade=0.4)
        t.sh(np.concatenate([[(x - 166, -20)], [(x + 166 * np.sin(u), -20 + 14 * np.cos(u)) for u in np.linspace(-np.pi / 2, np.pi / 2, 24)], [(x + 166, 6), (x - 166, 6)]]), '#c9b896', 5, 4, grain='pedra')
        for y, w, c in ((-428, 344, '#fbf2de'), (-452, 360, '#e9dcc0')):
            u = np.linspace(-1, 1, 25)
            b = y + 12 * np.sqrt(1 - u * u)
            t.sh(np.concatenate([np.stack([x + u * w / 2, b - 13], 1), np.stack([x + u * w / 2, b + 13], 1)[::-1]]), c, 5, 6, grain='pedra')
        cone(t, x, -690, -458, 410, TILE, 5 + (x > 0), 9, 0.09, 34)
        lit_window(t, x, -262, 56, 104, 0.22)
        lit_window(t, x, -84, 44, 78, 0.22)
        ivy(t, x - 118 * np.sign(x), 4, 74, 330, 90, 7 + (x > 0))
    pennon(t, -355, -352, 96, 214, '#c22f3a', 3)
    pennon(t, 355, -352, 96, 214, '#27539a', 5)
    A = lambda w, h, dy=0: [(u, v + dy) for u, v in arch(0, 0, w, h, 0.0)]  # the gate
    t.sh(A(330, 382), SJ, 4, 7, grain='pedra')
    voussoirs(t, 224, 318, 46, 13, 0, key=True)
    t.sh(A(224, 318), '#3a2820', 5, 1).sh(A(196, 296), '#57402e', 5, 0.8)
    t.sh(A(150, 250, -14), '#e59a3c', 5, 0.8, edge=0.3).sh(A(132, 238, -14), '#fbd07a', 5, 0.6, edge=0.2).sh(A(98, 206, -14), '#ffe9ae', 5, 0.4, edge=0.1)
    t.sh([(-112, 0), (-75, -14), (75, -14), (112, 0)], '#a58a62', 5, 0.8, grain='pedra').sh([(-38, 0), (-26, -14), (26, -14), (38, 0)], '#c22f3a', 5, 0.6)
    for d in (-1, 1):                                                      # doors folded back into the passage
        for i in range(3):
            x0, x1 = 112 - i * 12.6, 112 - (i + 1) * 12.6 + 1
            f = lambda x: -14 * (112 - x) / 37
            t.sh([(d * x0, f(x0)), (d * x0, -232 + f(x0) * 0.6), (d * x1, -240 + f(x1) * 0.2), (d * x1, f(x1))], ['#8a5630', '#9a6238', '#7a4a28'][i], i + 3, 2.4, grain='madeira', force=1.7)
        for y in (-60, -180):
            t.ln([(d * 111, y), (d * 76, y - 5)], 7, '#4a4a55', 3, 2)
    for i in range(-5, 6):                                                 # portcullis
        y1 = -262 + abs(i) * 4
        t.sh([(i * 19 - 4, -318), (i * 19 + 4, -318), (i * 19 + 4, y1), (i * 19, y1 + 12), (i * 19 - 4, y1)], '#4a4f5c', 3, 2.4)
    t.ln([(-98, -288), (98, -288)], 7, '#4a4f5c', 3, 2.4)
    t.stones(-168, -12, 168, 6, ['#fbf2de', '#eadcc0'], 5, 18, 70, SJ)
    compass(t, 0, -352, 34)
    for x in (-222, 222):
        torch(t, x, -232)
    for x, h in ((-1290, 380), (-690, 260), (-460, 200), (470, 220), (700, 300), (1290, 380)):
        ivy(t, x, 4, 110, h, int(h * 0.42), int(abs(x)) % 13, 18)
    tufts(t, np.arange(-1430, 1431, 95), 5, 5)


@mv('chama', 60, 84)
def _(t):
    t.fire(0, -6, 1.16)


@mv('trono', 350, 420)
def _(t):
    t.stones(-160, -22, 160, 0, ['#f1ece2', '#e2dccf', '#fbf7ee'], 4, 22, 60, '#8f8778').stones(-128, -44, 128, -20, ['#fbf7ee', '#eae4d8', '#f4efe4'], 6, 24, 54, '#8f8778')
    t.sh([(-52, 0), (-44, -44), (44, -44), (52, 0)], '#7c1c2c', 4, 1.6).sh([(-47, 0), (-39, -44), (39, -44), (47, 0)], '#c22f45', 5, 0.6).ln([(-40, 0), (-33, -44)], 3, G1, 3, 0.6).ln([(40, 0), (33, -44)], 3, G1, 3, 0.6)
    q = np.array([(-74, -46), (-78, -272), (-66, -300), (-38, -330), (0, -372), (38, -330), (66, -300), (78, -272), (74, -46)])
    c = np.array([0, -200])
    t.sh(q, G4, 4, 7).sh((q - c) * 0.955 + c, G2, 5, 1.4, force=1.6).sh((q - c) * 0.80 + c, G3, 5, 1).sh((q - c) * 0.76 + c, '#4a2458', 6, 0.8).sh((q - c) * 0.72 + c, '#8a4aa8', 6, 1)
    for j in range(4):                                                     # buttoned velvet
        for i in range(-1, 2):
            t.el(i * 30 + (15 if j % 2 else 0) - (8 if j % 2 else 0), -272 + j * 38, 4.6, 4.6, G1, 4, 2)
    compass(t, 0, -326, 25)
    for x in (-78, 78):
        t.el(x, -290, 14, 14, G4, 4, 4).el(x, -290, 11.4, 11.4, G1, 5, 0.8)
    t.sh([(-13, -372), (0, -398), (13, -372), (0, -358)], '#7c1c1c', 4, 3).sh([(-9, -373), (0, -393), (9, -373), (0, -363)], '#f0605a', 5, 0.6)
    t.sh([(-86, -118), (-76, -140), (76, -140), (86, -118)], '#4a2458', 5, 4, True).sh([(-80, -120), (-72, -138), (72, -138), (80, -120)], '#a060c0', 6, 1, True)
    t.rc(-84, -122, 84, -46, G4, 5, 4, 5).rc(-81, -119, 81, -49, G2, 6, 3, 1).rc(-62, -106, 62, -62, G3, 5, 3, 0.8).rc(-59, -103, 59, -65, '#8a4aa8', 5, 3, 0.8).star(0, -84, 17, G1, 4, 8, 0.5, 1.2)
    for d in (-1, 1):
        t.rc(d * 92 - 16, -176, d * 92 + 16, -44, G4, 4, 6, 6).rc(d * 92 - 13, -173, d * 92 + 13, -47, G2, 5, 5, 1).el(d * 92, -178, 20, 14, G4, 5, 5).el(d * 92, -179, 17, 11, G1, 6, 0.8).el(d * 92, -132, 7, 7, '#d8483a', 4, 2).ln([(d * 92, -112), (d * 92, -60)], 5, G3, 4, 1)
    t.end(0.12)


@mv('arco', 360, 460)
def _(t):
    A = lambda w, h: [(u, v) for u, v in arch(0, 0, w, h, 0.0)]
    solid = t.m
    t.stones(-158, -372, -84, 0, SAND, 4, 32, 58, SJ).stones(84, -372, 158, 0, SAND, 6, 32, 58, SJ).stones(-158, -374, 158, -262, SAND, 8, 32, 62, SJ)
    t.dark(rect(-158, -372, 158, -330), 0.14, 20)
    t.rc(-172, -388, 172, -368, '#fbf2de', 4, 4, 6, grain='pedra')
    merlons(t, -168, 172, -386, 46, 38, 27)
    voussoirs(t, 168, 290, 38, 11, 0, key=True)
    pennon(t, 0, -352, 58, 112, '#27539a', 3)
    for x in (-128, 128):
        torch(t, x, -200)
        t.rc(x - 40, -20, x + 40, 2, '#c9b896', 5, 3, 5, grain='pedra')
    ivy(t, -140, 4, 60, 210, 54, 5, 16)
    ivy(t, 146, 4, 50, 130, 34, 8, 16)
    t.end(0.10)


# ------------------------------------------------------------------ the windmill and the threshing floor

@mv('moinho', 430, 640)
def _(t):
    t.tower(0, -424, 0, 268, 366, LIME, '#a89a7a', 5, 29, 9, 0.07, shade=0.42)
    t.sh(np.concatenate([[(-192, -14)], [(192 * np.sin(u), -14 + 13 * np.cos(u)) for u in np.linspace(-np.pi / 2, np.pi / 2, 24)], [(192, 6), (-192, 6)]]), '#cbbb9a', 5, 4, grain='pedra')
    u = np.linspace(-1, 1, 25)
    b = -424 + 10 * np.sqrt(1 - u * u)
    t.sh(np.concatenate([np.stack([u * 148, b - 13], 1), np.stack([u * 148, b + 11], 1)[::-1]]), '#a8713c', 5, 6, grain='madeira', force=1.6)
    cone(t, 0, -612, -434, 336, TILE, 4, 8, 0.09, 30)
    t.ln([(0, -610), (0, -630)], 5, G3, 4, 2).el(0, -632, 9, 9, G1, 4, 3)
    A = lambda w, h, x=0: [(x + p, v) for p, v in arch(0, 0, w, h, 0.0)]    # door
    voussoirs(t, 104, 176, 22, 11, 0, ('#e9dcc0', '#d4c4a2'))
    t.sh(A(104, 176), '#3f2616', 4, 1)
    for i in range(4):
        x0, x1 = -50 + i * 25, -50 + (i + 1) * 25
        top = lambda x: -124 - np.sqrt(max(0, 52 ** 2 - x * x)) + 4
        t.sh([(x0 + 0.7, -2), (x0 + 0.7, top(x0)), ((x0 + x1) / 2, top((x0 + x1) / 2)), (x1 - 0.7, top(x1)), (x1 - 0.7, -2)], ['#9a6238', '#a8713c', '#8a5630', '#a8713c'][i], i + 3, 2.4, grain='madeira', force=1.7)
    for y in (-34, -108):
        t.ln([(-48, y), (34, y)], 7, '#4a4a55', 3, 2.4).el(36, y, 5, 5, '#4a4a55', 3, 2)
    t.el(36, -72, 6, 6, G1, 4, 3).el(0, -138, 12, 12, '#4a3018', 4, 2).el(0, -138, 9.4, 9.4, '#ffd97a', 5, 0.6).ln([(0, -147), (0, -129)], 2.4, '#4a3018', 3, 0.5).ln([(-9, -138), (9, -138)], 2.4, '#4a3018', 3, 0.5)
    for x, y in ((104, -236), (-108, -262)):
        t.el(x, y, 34, 36, '#6d4326', 4, 5, grain='madeira').el(x, y, 28, 30, '#c48c4f', 5, 1, grain='madeira').el(x, y, 21, 23, '#f4b84a', 5, 0.8).el(x - 2, y - 2, 14, 16, '#ffe08a', 5, 0.4).ln([(x, y - 22), (x, y + 22)], 4, '#8a5630', 3, 1.4).ln([(x - 20, y), (x + 20, y)], 4, '#8a5630', 3, 1.4)
        t.rc(x - 32, y + 34, x + 32, y + 48, '#a8713c', 4, 3, 4, grain='madeira')
        for i in range(4):
            t.el(x - 21 + i * 14, y + 31 - (i % 2) * 4, 7, 7, ['#e5533d', '#f2b632', '#e86f9a', '#fff3da'][i], i, 1.8)
    ivy(t, 160, 4, 60, 250, 60, 6, 17)
    sack_at(t, -128, 6, 0.9)
    t.pot(-74, 6, 1.5, 4).pot(80, 6, 1.4, 7)
    tufts(t, np.linspace(-190, 190, 6), 6, 4)


def sack_at(t, x, y, k):
    o = t.o.copy()
    t.o = t.o + np.array([x, y], np.float32) * t.k
    sack(t, '#f3e6c8', None, None, k).leaf([(0, -26 * k), (0, -36 * k), (0, -46 * k)], 13 * k, np.array([-0.8, -2.3, -1.57]), 5 * k, ['#e0a63a'], 3)
    t.o = o
    return t


@mv('moinho_pas', 580, 580, True)
def _(t):
    for i in range(4):
        a = i * np.pi / 2 + 0.42
        f = lambda p: turn(p, -a)
        w = lambda y: 15 + 0.16 * (-y)                                     # the sail widens towards its tip
        for j in range(5):
            y0, y1 = -62 - j * 41, -62 - (j + 1) * 41
            c = '#d8483a' if (i + j) % 4 == 1 else ['#fff6e2', '#f6ead0'][j % 2]
            t.sh(f([(4, y0), (4 + w(y0), y0), (4 + w(y1), y1), (4, y1)]), tn(c, 0.62), j + i, 3).sh(f([(6, y0 - 2), (2 + w(y0), y0 - 2), (2 + w(y1), y1 + 2), (6, y1 + 2)]), c, j + i + 3, 0.8, force=1.5)
        for j in range(6):
            y = -62 - j * 41
            t.ln(f([(-6, y), (8 + w(y), y)]), 5, '#8a5630', 3, 2, grain='madeira')
        t.ln(f([(4 + w(-58), -58), (4 + w(-270), -270)]), 5, '#8a5630', 3, 2, grain='madeira')
        t.ln(f([(0, 0), (0, -276)]), 12, '#5a3a24', 4, 4, grain='madeira').ln(f([(0, 0), (0, -274)]), 7, '#a8713c', 5, 0.8, grain='madeira')
    t.el(0, 0, 30, 30, '#5a3a24', 4, 6, grain='madeira').el(0, 0, 26, 26, '#a8713c', 5, 1, grain='madeira').el(0, 0, 13, 13, G4, 4, 3).el(0, 0, 10, 10, G1, 5, 0.8)


@mv('feno', 200, 170)
def _(t):
    r_ = np.random.default_rng(3)
    q = np.concatenate([ring(-44, -72, 46, 70, np.pi / 2, 3 * np.pi / 2, 24), ring(42, -72, 46, 72, -np.pi / 2, np.pi / 2, 24)])
    t.sh(q, '#8a6420', 4, 7).sh((q - q.mean(0)) * 0.965 + q.mean(0), '#e3b444', 5, 1.4, force=1.6)
    for i in range(46):                                                    # straw along the bale
        y = -72 + 66 * np.sin(r_.uniform(-1.4, 1.4))
        x = r_.uniform(-78, 10)
        t.ln([(x, y), (x + r_.uniform(16, 40), y + r_.uniform(-3, 3))], 2.4, ['#f7d678', '#c9942e', '#ffe9a0', '#d8a63a'][i % 4], i, 0.7)
    for x in (-52, -8):
        t.ln([(x + 46 * np.sin(u) * 0.34, -72 - 72 * np.cos(u)) for u in np.linspace(np.pi, 2 * np.pi, 20)], 5, '#8a5630', 3, 2)
    t.el(42, -72, 47, 71, '#a87a26', 5, 3)
    for k in np.linspace(0.96, 0.14, 8):                                    # rolled face
        t.el(42, -72, 46 * k, 70 * k, ['#eec25a', '#f9dc88'][int(k * 20) % 2], int(k * 40), 1.6)
    t.ln([(42 + 46 * u / 26 * np.cos(u * 1.0) * 0.98, -72 + 70 * u / 26 * np.sin(u * 1.0) * 0.98) for u in np.linspace(1, 26, 160)], 2.4, '#b8862a', 3, 0.6)
    for a in r_.uniform(0, 2 * np.pi, 22):
        t.ln([(42 + 40 * np.cos(a), -72 + 62 * np.sin(a)), (42 + 55 * np.cos(a + 0.1), -72 + 82 * np.sin(a + 0.1))], 2.2, '#e9bc4c', 3, 0.6)
    tufts(t, (-70, -30, 20, 70), 2, 4, 16, ('#e3b444', '#f7d678', '#c9942e'))


@mv('barraca', 400, 330)
def _(t):
    for x in (-124, 124):
        t.beam(x - 8, -262, x + 8, 0, '#8b5630', 5 + (x > 0), 5)
    t.rc(-116, -244, 116, -92, '#3f5f9a', 4, 3, 2).rc(-112, -240, 112, -96, '#4f76b8', 5, 2, 0.8)
    for i in range(6):                                                      # back cloth
        t.rc(-108 + i * 37, -240, -90 + i * 37, -96, '#5f88c8', i, 1, 0.5)
    for x, y, k in ((-74, -132, 1.0), (72, -138, 0.92)):                    # targets
        for r_, c in ((31, '#5a3a24'), (28, '#fff6e2'), (20, RED), (12, '#fff6e2'), (5, G1)):
            t.el(x, y, r_ * k, r_ * k, c, 4, 3 if r_ == 31 else 0.8)
    t.shelf(-108, 108, -178, '#c48c4f')
    for x, c in ((-88, TEAL_), (-58, YEL), (88, RED), (60, '#8a5ab0')):
        t.jar(x, -178, 24, 32, c, int(abs(x)) % 7 + 1)
    for x, y, r_, c in ((0, -196, 20, '#8a5a34'), (0, -196, 17, '#c9905a'), (-11, -236, 7, '#8a5a34'), (11, -236, 7, '#8a5a34'), (0, -222, 17, '#8a5a34'), (0, -222, 14.6, '#c9905a'), (0, -217, 7, '#f3dcb8')):
        t.el(x, y, r_, r_, c, 4, 2.4 if c == '#8a5a34' else 0.8)             # the bear that everybody wants
    t.dots([(-5, -226), (5, -226), (0, -220)], 2, '#33283c', 0.4).sh([(-10, -206), (-10, -198), (0, -202)], RED, 4, 1).sh([(10, -206), (10, -198), (0, -202)], RED, 4, 1)
    t.rc(-140, -92, 140, 0, '#5a3a24', 4, 3, 6, grain='madeira')            # counter
    for i in range(9):
        t.rc(-137 + i * 30.6, -84, -137 + i * 30.6 + 29.4, -4, [PINE, '#b67b42', '#d6a062'][i % 3], i + 3, 2, 2.4, grain='madeira', force=1.7)
    t.rc(-112, -74, 112, -16, '#1f3f74', 5, 4, 4).rc(-108, -70, 108, -20, '#3a6cb4', 6, 3, 0.8).stitch([(-101, -63), (101, -63), (101, -27), (-101, -27), (-101, -63)], G1, 2.2, 7, 5)
    for x in (-68, 0, 68):
        compass(t, x, -45, 18)
    t.sh([(-152, -92), (-140, -108), (140, -108), (152, -92)], '#d6a062', 6, 3, grain='madeira').rc(-154, -96, 154, -84, '#c9964f', 5, 4, 5, grain='madeira', force=1.6)
    for i in range(3):
        t.star(-96 + i * 30, -114, 11, tn(['#d8483a', '#3a6cb4', '#2f8f86'][i], 0.6), 4, 5, 0.46, 3).star(-96 + i * 30, -114, 9, ['#e86a52', '#5a94d0', '#4fae9e'][i], 5, 5, 0.46, 0.6)
    n = 8                                                                   # awning
    for i in range(n):
        x0, x1 = -172 + 344 * i / n, -172 + 344 * (i + 1) / n
        u0, u1 = x0 * 0.80, x1 * 0.80
        c = RED if i % 2 == 0 else '#fff6e2'
        t.sh([(u0, -318), (u1, -318), (x1, -258), (x0, -258)], tn(c, 0.98), i, 3)
        a = np.linspace(0, np.pi, 10)
        t.sh(np.concatenate([[(x0, -260), (x1, -260)], np.stack([(x0 + x1) / 2 + np.cos(a) * (x1 - x0) / 2, -246 + np.sin(a) * 22], 1)]), tn(c, 0.9), i + 4, 4)
    t.rc(-142, -326, 142, -312, '#a8713c', 4, 4, 5, grain='madeira').ln([(-170, -258), (170, -258)], 2.6, G1, 3, 0.8)
    pennon(t, 172, -236, 48, 128, '#27539a', 3)


# ------------------------------------------------------------------ the mushroom valley

def cog(t, x, y, sw, sh_, r_, ch, col, dot, seed=1, stem='#f7ecd2'):
    q = np.array([(x - sw * 0.40, y - sh_), (x + sw * 0.40, y - sh_), (x + sw * 0.46, y - sh_ * 0.45), (x + sw * 0.66, y - 2), (x + sw * 0.3, y + 2), (x - sw * 0.3, y + 2), (x - sw * 0.66, y - 2), (x - sw * 0.46, y - sh_ * 0.45)])
    c = np.array([x, y - sh_ * 0.45])
    t.sh(q, tn(stem, 0.55), seed, 5, True).sh((q - c) * [0.9, 0.97] + c, stem, seed + 1, 1.2, True, force=1.5)
    for u in (-0.22, 0.02, 0.24):
        t.ln([(x + sw * u, y - sh_ * 0.8), (x + sw * u * 1.1, y - sh_ * 0.4), (x + sw * u * 1.7, y - 8)], 1.6, tn(stem, 0.84), 3, 0.3, True, shadow=0.1)
    a, b = np.linspace(np.pi, 2 * np.pi, 40), np.linspace(0, np.pi, 24)
    top = y - sh_ + r_ * 0.05
    t.el(x, top + r_ * 0.05, r_ * 0.9, r_ * 0.17, '#a88f62', seed, 4).el(x, top + r_ * 0.05, r_ * 0.86, r_ * 0.14, '#efdcb4', seed, 0.8)
    for i in range(13):                                                     # gills
        u = -0.84 + 1.68 * i / 12
        t.ln([(x + u * r_ * 0.3, top - r_ * 0.02), (x + u * r_, top + r_ * 0.05 + r_ * 0.13 * np.sqrt(1 - u * u))], 1.8, '#c9b080', 3, 0.3)
    dome = lambda k, dx, dy: np.concatenate([np.stack([x + dx + np.cos(a) * r_ * k, top + dy + np.sin(a) * ch * k], 1), np.stack([x + dx + np.cos(b) * r_ * k * 0.97, top + dy + np.sin(b) * r_ * 0.13 * k], 1)])
    t.sh(dome(1.0, 0, 0), tn(col, 0.46), seed + 2, 7).sh(dome(0.96, 0, -r_ * 0.015), col, seed + 3, 1.4, force=1.6).sh(dome(0.74, -r_ * 0.09, -ch * 0.13), tn(col, 1.12), seed + 4, 1, force=1.6).sh(dome(0.44, -r_ * 0.2, -ch * 0.32), tn(col, 1.24), seed + 5, 0.8, force=1.6)
    if dot:
        for u, v, k in ((-0.62, 0.30, 0.13), (-0.22, 0.62, 0.15), (0.26, 0.74, 0.12), (0.10, 0.30, 0.16), (0.60, 0.42, 0.13), (-0.86, 0.08, 0.08), (0.88, 0.10, 0.09), (-0.30, 0.10, 0.09), (0.50, 0.08, 0.08), (-0.52, 0.72, 0.07)):
            f = np.sqrt(max(0.1, 1 - u * u))
            t.el(x + u * r_ * 0.95, top - v * ch * 0.96, r_ * k * (0.45 + 0.55 * f), r_ * k * 0.86, tn(dot, 0.66), seed, 3.4).el(x + u * r_ * 0.95, top - v * ch * 0.96, r_ * k * (0.45 + 0.55 * f) * 0.86, r_ * k * 0.74, dot, seed + 1, 0.8)
    return t.dark([(x + r_ * 0.35, top - ch * 0.94), (x + r_ * 0.8, top - ch * 0.6), (x + r_ * 1.02, top), (x + r_ * 0.6, top + r_ * 0.1), (x + r_ * 0.72, top - ch * 0.4)], 0.32, r_ * 0.2)


for nm, c, d in (('vermelho', '#e2483a', '#fff6e2'), ('amarelo', '#f2b92c', '#fffaf0'), ('azul', '#3f6fc0', '#cfe8fa'), ('branco', '#f3ecdc', None)):
    R[f'cog_{nm}'] = (180, 180, False, lambda t, c=c, d=d: tufts(cog(t, 0, 0, 44, 98, 78, 70, c, d, 4), (-26, 24), 2, 4, 18), None)


@mv('cog_moita', 200, 150)
def _(t):
    cog(t, -48, -4, 20, 40, 32, 28, '#c9905a', '#fbe3c0', 7)
    cog(t, 0, 0, 34, 78, 56, 50, '#e2483a', '#fff6e2', 4)
    cog(t, 58, 0, 24, 48, 38, 34, '#f2b92c', '#fffaf0', 6)
    tufts(t, (-60, -20, 30, 74), 2, 5, 18)


@mv('cog_gigante', 460, 460)
def _(t):
    cog(t, 0, 0, 138, 306, 206, 124, '#7c4fae', '#fbe27a', 5)
    t.sh([(-62, -246), (62, -246), (86, -206), (58, -214), (36, -200), (12, -212), (-12, -200), (-38, -214), (-60, -200), (-86, -206)], '#c9b080', 4, 4, True).sh([(-58, -248), (58, -248), (78, -214), (54, -221), (34, -208), (12, -219), (-12, -208), (-36, -221), (-56, -208), (-78, -214)], '#fff6de', 5, 0.8, True)
    t.rc(-74, -124, 74, -94, '#5a3a24', 4, 8, 6, grain='madeira').rc(-71, -121, 71, -97, '#a8713c', 5, 7, 1, grain='madeira', force=1.7)
    for x in (-52, -28, 28, 52):
        t.el(x, -109, 4, 4, G2, 3, 2)
    t.rc(-19, -130, 19, -84, G4, 4, 5, 5).rc(-16, -127, 16, -87, G1, 5, 4, 0.8).el(0, -112, 5.4, 5.4, '#4a3018', 4, 0.6).sh([(-3, -110), (3, -110), (5, -96), (-5, -96)], '#4a3018', 4, 0.6)
    ivy(t, 56, 2, 40, 96, 26, 5, 14)
    tufts(t, (-86, -50, 10, 60, 90), 3, 5, 26)
    cog(t, -96, 2, 16, 30, 24, 22, '#e2483a', '#fff6e2', 9)


@mv('cog_luz', 180, 150)
def _(t):
    for x, sw, sh_, r_ in ((-46, 13, 42, 29), (52, 16, 58, 36), (0, 22, 86, 52)):
        cog(t, x, 0, sw, sh_, r_, r_ * 0.86, '#35cdb8', '#eafff8', int(x) % 7 + 2, '#dff6ee')
        t.soft([(x - r_ * 0.6, -sh_ - r_ * 0.2), (x - r_ * 0.3, -sh_ - r_ * 0.66), (x + r_ * 0.1, -sh_ - r_ * 0.7), (x - r_ * 0.1, -sh_ - r_ * 0.3)], '#f2fffb', 0.75, 7)
    tufts(t, (-60, -10, 40, 70), 2, 5, 16, ('#1f7a72', '#2f9a86', '#4fc0a4'))


@mv('casa_cogumelo', 540, 520)
def _(t):
    t.rc(96, -470, 138, -340, '#7a4a34', 4, 3, 5).stones(98, -468, 136, -340, BRICK, 5, 18, 26, '#7a4a34').rc(88, -480, 146, -462, '#a8713c', 5, 3, 5)
    q = np.array([(-128, -250), (128, -250), (138, -120), (162, -8), (60, 4), (-60, 4), (-162, -8), (-138, -120)])
    c = np.array([0, -120])
    t.sh(q, '#a89068', 3, 7, True).sh((q - c) * 0.965 + c, '#fbf1da', 4, 1.6, True, force=1.6)
    for u in (-0.8, -0.62, 0.6, 0.78):
        t.ln([(u * 124, -236), (u * 132, -120), (u * 154, -10)], 2.4, '#d9c49a', 3, 0.4, True)
    t.dark([(74, -250), (134, -250), (166, -4), (104, 0)], 0.24, 30)
    voussoirs(t, 116, 190, 21, 11, 0, ('#c9b896', '#b3a27e'))
    A = lambda w, h: [(p, v) for p, v in arch(0, 0, w, h, 0.0)]
    t.sh(A(116, 190), '#3f2616', 4, 1)
    for i in range(4):
        x0, x1 = -56 + i * 28, -56 + (i + 1) * 28
        top = lambda x: -132 - np.sqrt(max(0, 58 ** 2 - x * x)) + 4
        t.sh([(x0 + 0.7, -2), (x0 + 0.7, top(x0)), ((x0 + x1) / 2, top((x0 + x1) / 2)), (x1 - 0.7, top(x1)), (x1 - 0.7, -2)], ['#2f8f6a', '#37a07a', '#2a8260', '#37a07a'][i], i + 3, 2.4, grain='madeira', force=1.7)
    t.ln([(-52, -44), (30, -44)], 7, G3, 3, 2.4).ln([(-52, -124), (30, -124)], 7, G3, 3, 2.4).el(38, -82, 7, 7, G1, 4, 3).el(0, -146, 14, 14, G4, 4, 2.4).el(0, -146, 11, 11, '#ffd97a', 5, 0.6)
    for x, y in ((-104, -156), (106, -156)):
        t.el(x, y, 36, 38, '#6d4326', 4, 5, grain='madeira').el(x, y, 30, 32, '#c48c4f', 5, 1, grain='madeira').el(x, y, 23, 25, '#f4b84a', 5, 0.8).el(x - 2, y - 2, 15, 17, '#ffe08a', 5, 0.4).ln([(x, y - 24), (x, y + 24)], 4, '#8a5630', 3, 1.4).ln([(x - 22, y), (x + 22, y)], 4, '#8a5630', 3, 1.4)
    a, b = np.linspace(np.pi, 2 * np.pi, 50), np.linspace(0, np.pi, 30)
    t.el(0, -246, 212, 34, '#8f774c', 5, 4).el(0, -247, 206, 30, '#efdcb4', 5, 0.8)
    for i in range(21):
        u = -0.92 + 1.84 * i / 20
        t.ln([(u * 120, -256), (u * 204, -247 + 28 * np.sqrt(1 - u * u))], 2.6, '#c9b080', 3, 0.4)
    dome = lambda k, dx, dy: np.concatenate([np.stack([dx + np.cos(a) * 250 * k, -262 + dy + np.sin(a) * 186 * k], 1), np.stack([dx + np.cos(b) * 242 * k, -262 + dy + np.sin(b) * 26 * k], 1)])
    t.sh(dome(1, 0, 0), '#7c1c1c', 4, 9).sh(dome(0.968, 0, -4), '#dd4234', 5, 1.6, force=1.6).sh(dome(0.78, -20, -22), '#e85a48', 6, 1.2, force=1.6).sh(dome(0.5, -52, -56), '#f07460', 6, 1, force=1.6)
    for x, y, r_ in ((-176, -302, 26), (-112, -384, 30), (-24, -330, 33), (30, -418, 26), (104, -352, 31), (184, -300, 25), (-216, -266, 13), (68, -284, 17), (-78, -278, 16), (150, -262 - 6, 12), (-48, -434, 14), (222, -268, 11)):
        f = np.sqrt(max(0.12, 1 - (x / 250) ** 2))
        t.el(x, y, r_ * (0.45 + 0.55 * f), r_ * 0.88, '#b8a88a', 4, 4).el(x, y - 1, r_ * (0.45 + 0.55 * f) * 0.9, r_ * 0.8, '#fff8e8', 5, 1)
    t.dark([(120, -430), (214, -360), (252, -262), (150, -240), (190, -320)], 0.34, 44)
    lantern_(t, -72, -196, 0.8)
    t.board(178, -78, 186, 0, '#8a5630', 4, 2, 4)                            # the letter box
    cog(t, 206, 2, 20, 74, 33, 30, '#3f6fc0', '#cfe8fa', 6)
    t.rc(194, -48, 218, -34, '#4a3018', 4, 2, 1).letter(206, -46, 24, 14, 0.1, seal=RED)
    t.pot(-176, 6, 1.7, 4).pot(-138, 8, 1.3, 9)
    tufts(t, np.linspace(-220, 230, 8), 6, 5, 26)


def lantern_(t, x, y, k):
    p = t.q((x, y))
    lantern(t.i, p[0], p[1], k * t.k, '#8a6424')
    t.m = np.maximum(t.m, rr(*t.q((x - 18 * k, y - 34 * k)), *t.q((x + 18 * k, y + 26 * k)), 4))
    return t


# ------------------------------------------------------------------ the ice throne

def spike(t, x, y, w, h, lean=0.0, seed=1, pal=ICE):
    """A blade of ice standing on (x, y)."""
    p = lambda u, v: (x + u * w + lean * v * h, y - v * h)
    out = [p(-0.5, 0), p(-0.5, 0.62), p(-0.12, 1.0), p(0.5, 0.7), p(0.5, 0)]
    t.sh(out, '#5f93c8', seed, 5).sh([p(-0.46, 0.0), p(-0.46, 0.61), p(-0.11, 0.97), p(-0.06, 0.58), p(-0.08, 0)], pal[0], seed + 1, 0.8, grain='neve').sh([p(-0.08, 0), p(-0.06, 0.58), p(-0.11, 0.97), p(0.22, 0.83), p(0.2, 0)], pal[1], seed + 2, 0.8, grain='neve').sh([p(0.2, 0), p(0.22, 0.83), p(0.46, 0.69), p(0.46, 0)], pal[3], seed + 3, 0.8, grain='neve')
    return t.soft([p(-0.38, 0.1), p(-0.38, 0.56), p(-0.26, 0.56), p(-0.24, 0.1)], '#ffffff', 0.7, 3, False)


@mv('trono_gelo', 360, 500)
def _(t):
    for x, w, h, l, i in ((-118, 52, 250, -0.10, 3), (118, 52, 236, 0.10, 5), (-84, 60, 330, -0.05, 7), (84, 60, 312, 0.05, 9), (-44, 64, 400, -0.02, 11), (44, 64, 384, 0.02, 13), (0, 74, 458, 0, 15)):
        spike(t, x, -30, w, h, l, i)
    t.sh([(-86, -120), (-92, -262), (-52, -318), (0, -336), (52, -318), (92, -262), (86, -120)], '#4f83c0', 4, 4).sh([(-80, -120), (-86, -258), (-48, -311), (0, -328), (48, -311), (86, -258), (80, -120)], '#b9dcf6', 5, 1, grain='neve')
    for p, c in (([(-80, -120), (-86, -258), (-20, -200)], '#d9eefb'), ([(-86, -258), (-48, -311), (0, -328), (-20, -200)], '#f4fbff'), ([(0, -328), (48, -311), (86, -258), (-20, -200)], '#d8ccf6'), ([(86, -258), (80, -120), (-20, -200)], '#a3cbee')):
        t.sh(p, c, 5, 0.8, grain='neve', edge=0.4)
    t.star(0, -262, 30, '#5f93c8', 4, 6, 0.42, 2.4).star(0, -262, 26, '#ffffff', 5, 6, 0.42, 0.8)
    t.sh([(-104, -124), (-88, -146), (88, -146), (104, -124)], '#eaf6ff', 5, 4, grain='neve')
    for x0, x1, c in ((-106, -40, '#d9eefb'), (-40, 30, '#b9dcf4'), (30, 106, '#8fbfe8')):
        t.sh([(x0, -124), (x1, -124), (x1 + 4, -30), (x0 - 2, -30)], c, 5, 1.4, grain='neve', force=1.5)
    for d in (-1, 1):                                                        # arms
        t.sh([(d * 98, -30), (d * 104, -196), (d * 122, -212), (d * 148, -190), (d * 146, -30)], '#5f93c8', 4, 6).sh([(d * 102, -34), (d * 107, -192), (d * 122, -205), (d * 126, -34)], '#eef8ff' if d < 0 else '#c4e0f4', 5, 0.8, grain='neve').sh([(d * 126, -34), (d * 122, -205), (d * 143, -187), (d * 142, -34)], '#b3d8f2' if d < 0 else '#86b4e0', 5, 0.8, grain='neve')
    t.sh([(-168, -30), (-152, -48), (152, -48), (168, -30)], '#f4fbff', 5, 3, grain='neve').rc(-172, -32, 172, 0, '#6f9fd0', 4, 5, 6, grain='neve')
    for i in range(6):
        t.rc(-168 + i * 56.4, -28, -168 + i * 56.4 + 54, -4, ['#cfe8f8', '#b4d8f0', '#e4f4fd'][i % 3], i, 4, 1.6, grain='neve')
    q = [(22, -142), (18, -172), (31, -158), (42, -180), (53, -158), (66, -172), (62, -142)]   # the foil crown left on the seat
    t.sh(q, G4, 4, 4).sh((np.array(q) - (42, -156)) * 0.86 + (42, -156), G1, 5, 0.8).dots([(18, -174), (42, -182), (66, -174)], 4, G1, 2).dots([(32, -148), (42, -148), (52, -148)], 2.8, RED, 0.8)
    for x, y, r_ in ((-128, -300, 11), (134, -330, 9), (-24, -420, 10), (100, -170, 7)):
        t.star(x, y, r_, '#ffffff', 4, 4, 0.24, 0.8)


@mv('tapete_arco_iris', 190, 340, True)
def _(t):
    for i, c in enumerate(('#e8576f', '#f79a4a', '#f7d24e', '#6ac07a', '#4aa6dc', '#8a6ad0')):
        x = -78 + i * 26
        t.rc(x, -160, x + 27, 160, tn(c, 0.66), i, 1, 1.4).rc(x + 1, -158, x + 26, 158, c, i + 3, 1, 0.8, force=1.8)
        for y in np.linspace(-150, 150, 11):
            t.ln([(x + 3, y), (x + 24, y + 1)], 1.6, tn(c, 0.86), 3, 0.3)
    for y in (-158, 158):
        for i in range(20):
            t.ln([(-76 + i * 8.2, y), (-76 + i * 8.2, y + 9 * np.sign(y))], 3, '#fff3da', i % 5, 0.8)
    t.stitch([(-82, -150), (-82, 150)], '#fff3da', 2.4, 8, 6).stitch([(82, -150), (82, 150)], '#fff3da', 2.4, 8, 6)


# ------------------------------------------------------------------ the archive

@mv('fichario', 330, 350)
def _(t):
    for x in (-116, 116):                                                    # the faded map on its frame
        t.beam(x - 6, -334, x + 6, -140, '#8b5630', 4 + (x > 0), 4)
    t.sh([(-104, -320), (104, -320), (108, -192), (52, -186), (-20, -194), (-106, -188)], '#a88a5a', 4, 4).sh([(-101, -317), (101, -317), (104, -196), (52, -190), (-20, -198), (-102, -192)], '#f1e2bc', 5, 0.8, force=1.7)
    t.sh([(-74, -262), (-58, -292), (-18, -296), (4, -272), (-14, -242), (-50, -236)], '#c4cfae', 4, 0.6, True, edge=0.3).ln([(12, -262), (34, -284), (62, -278), (84, -296)], 2.4, '#d0a99a', 3, 0.4, True, shadow=0.1).stitch([(-44, -258), (10, -240), (56, -232)], '#c9806a', 2.4, 5, 7, 0.4, True)
    t.ln([(28, -230), (40, -218)], 2.4, '#d8b0a4', 3, 0.3).ln([(40, -230), (28, -218)], 2.4, '#d8b0a4', 3, 0.3)
    t.beam(-134, -338, 134, -322, '#a8713c', 6, 5)
    t.board(-140, -150, 140, 0, '#6d4326', 4, 4, 7)
    for r_ in range(3):
        for c in range(5):
            x0, y0 = -134 + c * 54, -142 + r_ * 45
            if (r_, c) == (0, 4):
                continue
            t.rc(x0, y0, x0 + 52, y0 + 42, '#5a3520', 3 + c, 3, 1, grain='madeira').rc(x0 + 2, y0 + 2, x0 + 50, y0 + 40, ['#b67b42', '#a8713c', '#c08a50'][(r_ + c) % 3], 4 + c + r_, 3, 2.4, grain='madeira', force=1.7)
            t.rc(x0 + 13, y0 + 7, x0 + 39, y0 + 19, G3, 4, 1.4, 1.4).rc(x0 + 15, y0 + 9, x0 + 37, y0 + 17, '#fff3d6', 5, 1, 0.5).ln([(x0 + 18, y0 + 28), (x0 + 26, y0 + 33), (x0 + 34, y0 + 28)], 4, G1, 4, 2, True)
    t.sh([(82, -142), (134, -142), (134, -100), (82, -100)], '#2f1c12', 4, 0.6)
    for i in range(6):                                                       # the drawer that would not close
        t.sh(turn(rect(88 + i * 3, -176 + i * 5, 134 + i * 3, -120 + i * 3), 0.05 * (i % 3 - 1), (110, -140)), ['#fff6de', '#fbe08a', '#fff6de', '#cfe5e8', '#fbe3c0', '#fff6de'][i], i, 2.4)
    t.rc(84, -122, 152, -78, '#5a3520', 4, 3, 5, grain='madeira').rc(87, -119, 149, -81, '#c08a50', 5, 3, 1, grain='madeira', force=1.7).rc(102, -112, 134, -98, G3, 4, 1.4, 1.4).rc(104, -110, 132, -100, '#fff3d6', 5, 1, 0.5).ln([(108, -91), (118, -86), (128, -91)], 4, G1, 4, 2, True)
    t.board(-148, -160, 148, -146, '#a8713c', 5, 3, 5)
    t.rc(-104, -168, -56, -158, '#33283c', 4, 2, 3).rc(-101, -170, -59, -163, '#c22f3a', 5, 1, 0.8)
    t.sh([(-46, -160), (-14, -160), (-18, -174), (-42, -174)], '#c22f3a', 4, 3).sh([(-36, -173), (-24, -173), (-25, -194), (-35, -194)], '#8a5630', 5, 2.4, grain='madeira').el(-30, -200, 12, 11, '#5a3a24', 4, 3).el(-30, -200, 10, 9, '#c48c4f', 5, 0.8)
    for i in range(5):
        t.rc(20 + (i % 2) * 5, -165 - i * 4.4, 66 + (i % 3) * 3, -160 - i * 4.4, ['#fff6de', '#fbe08a', '#fbe3c0'][i % 3], i, 0.6, 1.4)
    t.end(0.12)


@mv('porta_livros', 380, 440)
def _(t):
    for d in (-1, 1):
        t.board(d * 126 - 52, -372, d * 126 + 52, 0, '#8a5a34', 4 + (d > 0), 3, 7).rc(d * 126 - 43, -360, d * 126 + 43, -10, '#2f1c12', 5, 2, 0.8, grain='madeira')
        for j in range(5):
            y = -12 - j * 71
            t.spines(d * 126 - 40, d * 126 + 40, y, 58, j * 3 + (11 if d > 0 else 0)).board(d * 126 - 45, y, d * 126 + 45, y + 9, '#a8713c', j + 3, 1, 3)
    t.rc(-74, -352, 74, 0, '#1d1420', 4, 2, 1).sh([(8, -350), (72, -350), (72, -2), (8, -2)], '#f4b84a', 5, 0.6, edge=0.2).sh([(26, -350), (72, -350), (72, -2), (26, -2)], '#ffe08a', 5, 0.4, edge=0.1)
    t.sh([(-74, -352), (18, -338), (18, 12), (-74, 0)], '#5a3520', 4, 6, grain='madeira')        # the door, ajar
    for i in range(4):
        x0, x1 = -72 + i * 22, -72 + (i + 1) * 22
        f = lambda x: (x + 74) / 92
        t.sh([(x0 + 0.6, -350 + 14 * f(x0)), (x1 - 0.6, -350 + 14 * f(x1)), (x1 - 0.6, 10 * f(x1) - 2), (x0 + 0.6, 10 * f(x0) - 2)], ['#b67b42', '#a8713c', '#c08a50', '#a8713c'][i], i + 4, 2.4, grain='madeira', force=1.7)
    for y in (-70, -280):
        t.ln([(-72, y), (12, y + (4 if y > -200 else 6))], 8, '#4a4a55', 3, 2.6)
    t.el(4, -160, 8, 8, G4, 4, 4).el(4, -160, 6, 6, G1, 5, 0.6)
    t.rc(-52, -236, -4, -196, '#fff6de', 4, 2, 2.4).ln([(-28, -230), (-28, -202)], 9, RED, 3, 0.8).ln([(-42, -216), (-14, -216)], 9, RED, 3, 0.8)
    t.board(-188, -414, 188, -358, '#8a5a34', 6, 4, 8).board(-194, -424, 194, -408, '#b67b42', 5, 4, 5)
    t.rc(-92, -406, 92, -364, '#5a3a24', 4, 5, 4).rc(-88, -402, 88, -368, '#fff3da', 5, 4, 0.8).ln([(-68, -396), (-68, -374)], 8, RED, 3, 1).ln([(-79, -385), (-57, -385)], 8, RED, 3, 1)
    t.sh(turn(rect(-34, -393, 62, -377), 0.06, (14, -385)), '#e2b98a', 4, 2).rc(2, -392, 26, -377, '#fbe3c8', 5, 2, 0.6).dots([(9, -388), (19, -388), (9, -381), (19, -381)], 1.6, '#c9905a', 0.3)
    t.pile(-128, -424, [(60, 14, '#27437e', 0), (52, 12, '#d98a2a', 3)]).pile(120, -424, [(56, 13, '#2f8570', 0)]).end(0.10)


@mv('ninho', 560, 480)
def _(t):
    r_ = np.random.default_rng(5)
    t.beam(-264, -470, 264, -438, '#8b5630', 5, 8)
    for x, l in ((-190, 96), (-150, 150), (-70, 60), (64, 70), (140, 160), (196, 90)):
        t.ln([(x, -440), (x + 4, -440 + l * 0.5), (x - 2, -440 + l)], 2.6, G2, 3, 0.8, True)
        t.sh(turn(rect(x - 12, -440 + l, x + 10, -440 + l + 15), r_.uniform(-0.5, 0.5), (x, -440 + l)), ['#fff6de', '#fbe3c0', '#dff0fb'][int(r_.integers(3))], 4, 2)
    t.ln([(-40, -440), (-24, -330)], 5, '#e9dcc0', 3, 2).ln([(40, -440), (28, -330)], 5, '#e9dcc0', 3, 2)
    paper = ['#fbf3de', '#ecdfc2', '#f6ebcf', '#dccba6', '#fffaf0', '#e6d7b4']
    t.el(0, -168, 158, 158, '#7a6544', 4, 6)
    for i in range(230):                                                      # a cocoon of gnawed pages
        a, k = i * 2.39996, np.sqrt(1 - 0.9 * i / 230)
        x, y = np.cos(a) * 160 * k, -168 + np.sin(a) * 158 * k
        w, h = r_.uniform(44, 78), r_.uniform(20, 32)
        t.sh(turn([(x - w / 2, y - h / 2), (x + w / 2, y - h / 2 + r_.uniform(-5, 5)), (x + w / 2 - 5, y + h / 2), (x - w / 2 + r_.uniform(0, 8), y + h / 2)], a + np.pi / 2 + r_.uniform(-0.35, 0.35), (x, y)), rgb(paper[int(r_.integers(6))]) * r_.uniform(0.94, 1.03), i % 97, 3)
        if i % 3 == 0:
            t.ln(turn([(x - w * 0.3, y), (x + w * 0.24, y)], a + np.pi / 2, (x, y)), 1.6, '#a8936a', 3, 0.2)
    t.el(18, -160, 62, 78, '#8a7048', 4, 3).el(18, -158, 55, 71, '#2a1d2a', 5, 1)
    for x in (2, 36):                                                         # who lives there
        t.el(x, -168, 11, 13, '#ffe9a0', 4, 1.4).el(x + 1, -166, 5, 7, '#2a1d2a', 4, 0.4).el(x - 2, -172, 2.6, 2.6, '#ffffff', 3, 0.3)
    for x, a, c in ((-218, 0.22, '#b67b42'), (222, -0.16, '#a8713c')):          # half-eaten drawers
        f = lambda p: turn(np.asarray(p, np.float32) + (x, -28), a, (x, -28))
        for i in range(3):
            t.sh(f(rect(-30 + i * 12, -44 - i * 3, 6 + i * 12, -10)), ['#fff6de', '#fbe08a', '#dff0fb'][i], i, 2.4)
        t.sh(f(rect(-42, -26, 42, 28)), '#5a3520', 4, 5, grain='madeira').sh(f(rect(-39, -23, 39, 25)), c, 5, 1, grain='madeira', force=1.7).sh(f(rect(-20, -14, 20, 2)), '#fff3d6', 5, 1).el(*f([(0, 13)])[0], 6, 5, G1, 4, 2)
        t.el(*f([(30, -20)])[0], 14, 13, '#2a1d2a', 4, 0.6).el(*f([(17, -25)])[0], 8, 8, '#2a1d2a', 4, 0.6)
    for i in range(34):
        x, y = r_.uniform(-250, 250), r_.uniform(-12, 2)
        t.sh(turn(rect(x - 16, y - 7, x + 16, y + 6), r_.uniform(-0.7, 0.7), (x, y)), paper[i % 6], i, 2.4)


@mv('capa_vazia', 520, 420)
def _(t):
    c, d = '#2f3644', '#5a6478'
    t.rc(-216, -24, 216, 0, '#8f8778', 4, 5, 6, grain='pedra')
    for i in range(6):
        t.rc(-212 + i * 71, -21, -212 + i * 71 + 69, -3, ['#cfc7b8', '#bdb5a6', '#dbd4c6'][i % 3], i + 2, 4, 1.8, grain='pedra')
    t.sh([(-82, -24), (-64, -44), (64, -44), (82, -24)], c, 4, 5).sh([(-74, -26), (-60, -41), (60, -41), (74, -26)], d, 5, 0.8)
    t.rc(-9, -384, 9, -40, c, 4, 4, 5).rc(-6, -382, 6, -42, d, 5, 3, 0.8).ln([(-146, -378), (146, -378)], 13, c, 4, 5).ln([(-146, -378), (146, -378)], 7, d, 5, 0.8)
    for x in (-150, 150):
        t.el(x, -378, 12, 12, G4, 4, 4).el(x, -378, 9.4, 9.4, G1, 5, 0.8)
    for x in (-96, 96):
        t.ln([(x, -376), (x * 0.94, -336)], 4, '#8d97a6', 3, 1.6)
    for s_ in (-1, 1):                                                        # two leather boards, open like wings
        q = np.array([(s_ * 14, -338), (s_ * 146, -352), (s_ * 156, -340), (s_ * 152, -108), (s_ * 140, -98), (s_ * 14, -84)])
        c_ = q.mean(0)
        t.sh(q, '#4a1a16', 4, 8).sh((q - c_) * 0.965 + c_, '#a8443a', 5, 1.6, force=1.8, grain='pano').sh((q - c_) * 0.82 + c_, '#7a2a24', 5, 0.8).sh((q - c_) * 0.79 + c_, '#b8564a', 6, 0.8, force=1.8, grain='pano')
        t.sh((q - c_) * 0.5 + c_, G3, 5, 1).sh((q - c_) * 0.46 + c_, '#a8443a', 6, 0.6, force=1.8, grain='pano').star(c_[0], c_[1], 26, G1, 4, 8, 0.4, 1.4)
        for x, y, u, v in ((150, -346, -1, 1), (147, -103, -1, -1)):
            t.sh([(s_ * x, y), (s_ * (x + u * 34), y + (2 if v > 0 else -2)), (s_ * (x + 2 * u), y + v * 34)], G4, 4, 4).sh([(s_ * (x - 2), y + 2 * v), (s_ * (x + u * 27), y + 3 * v), (s_ * (x - 1), y + v * 27)], G1, 5, 0.8)
    t.rc(-20, -350, 20, -76, '#3a1410', 4, 6, 6).rc(-16, -346, 16, -80, '#8a322a', 5, 5, 1)
    for y in (-316, -252, -188, -124):
        t.rc(-20, y - 7, 20, y + 7, G4, 4, 3, 3).rc(-18, y - 5, 18, y + 5, G1, 5, 2, 0.6)
    r_ = np.random.default_rng(6)
    for i in range(15):                                                       # golden threads streaming down
        x = -140 + i * 20
        t.ln([(x, -100 - 14 * abs(np.sin(i))), (x + r_.uniform(-26, 26), -66), (x * 1.32 + r_.uniform(-18, 18), -14)], 2.6, [G1, G2, '#fff0b0'][i % 3], 3, 0.9, True)
    for x, cc in ((-196, RED), (-162, YEL), (176, BLUE)):
        o = t.o.copy()
        t.o = t.o + np.array([x, -22], np.float32) * t.k
        t.spool(0, 0, 32, 42, cc)
        t.o = o
    t.ln([(236, -8), (196, -196)], 8, '#6f7a8a', 4, 3).ln([(236, -8), (196, -196)], 4, '#e4eaf2', 5, 0.6).el(197, -188, 2.6, 7, '#4a4f5c', 3, 0.4).ln([(197, -188), (170, -150), (204, -110), (172, -62), (176, -40)], 2.6, G1, 3, 0.8, True)


# ------------------------------------------------------------------ the mountains

def facets(t, out, pal, seed, n=60, lit=(-0.72, -0.55), ridge=None, snow=None):
    """A mountain folded from one sheet. `ridge` is the line of its crest: faces to the left of it catch the light."""
    out = np.asarray(out, np.float32)
    r = np.random.default_rng(seed)
    inside = lambda q: cv2.pointPolygonTest(out.reshape(-1, 1, 2), (float(q[0]), float(q[1])), False) > 0
    lo, hi = out.min(0), out.max(0)
    per = np.concatenate([np.linspace(a, b, max(2, int(np.hypot(*(b - a)) / 70)), endpoint=False) for a, b in zip(out, np.roll(out, -1, 0))])
    p = np.stack([r.uniform(lo[0], hi[0], n * 4), r.uniform(lo[1], hi[1], n * 4)], 1)
    p = np.array([q for q in p if inside(q)])[:n]
    pts = np.concatenate([per, p] + ([np.asarray(ridge, np.float32)] if ridge is not None else []))
    t.sh(out, tn(pal[0], 0.6), seed, 7)
    for tri in Delaunay(pts).simplices:
        q = pts[tri]
        c = q.mean(0)
        if not inside(c):
            continue
        k = 0.5
        if ridge is not None:
            rx = np.interp(c[1], np.asarray(ridge)[:, 1], np.asarray(ridge)[:, 0])
            k = 0.74 if c[0] < rx else 0.24
        k = np.clip(k + r.normal(0, 0.13), 0, 0.999)
        col = rgb(pal[int(k * len(pal))])
        if snow is not None and c[1] < snow(c[0]):
            col = rgb('#ffffff') * (0.80 + 0.2 * k) * np.array([0.95, 0.98, 1.03], np.float32)
        t.sh(c + (q - c) * 0.992, col, int(r.integers(99)), 1.3, edge=0.45, grain='pedra', force=1.2)
    return t


ROCK = ['#6f6a86', '#837e96', '#9a94a4', '#b3aaae', '#cdc2ba', '#e2d8ca']


def pines(t, xs, y, seed=3, s=1.0, cols=('#1f5a4a', '#2a7058', '#3a8a64')):
    r = np.random.default_rng(seed)
    for x in xs:
        h, x, yy = r.uniform(70, 120) * s, x + r.uniform(-14, 14), y + r.uniform(-4, 8)
        t.rc(x - 3.4 * s, yy - h * 0.2, x + 3.4 * s, yy, '#6d4326', 3, 1, 2)
        for j in range(4):
            w, a = h * (0.34 - 0.07 * j), yy - h * (0.12 + 0.2 * j)
            t.sh([(x - w, a), (x, a - h * 0.34), (x + w, a), (x + w * 0.4, a + 4), (x, a - 1), (x - w * 0.4, a + 4)], cols[min(2, j)], int(r.integers(99)), 3)
    return t


@mv('montanha', 1560, 960, k=0.72)
def _(t):
    facets(t, [(120, 10), (300, -210), (390, -280), (470, -430), (545, -520), (610, -420), (680, -330), (770, 10)], ['#7f86a8', '#939ab8', '#a9b0c8', '#c0c6d6', '#d6dae4'], 5, 26, ridge=[(545, -520), (535, -300), (520, 10)], snow=lambda x: -400 + 24 * np.sin(x / 17))
    out = [(-760, 12), (-640, -120), (-560, -170), (-470, -310), (-372, -372), (-300, -520), (-214, -604), (-140, -760), (-40, -900), (20, -860), (92, -730), (170, -640), (236, -470), (330, -372), (410, -240), (520, -140), (640, 12)]
    facets(t, out, ROCK, 8, 92, ridge=[(-40, -900), (-20, -640), (40, -360), (10, 12)], snow=lambda x: -640 + 46 * np.sin(x / 31) + 26 * np.sin(x / 11))
    for x0, y0, x1, y1 in ((-300, -508, -210, -300), (150, -620, 196, -420), (-470, -300, -420, -140)):       # folds
        t.dark([(x0, y0), (x0 + 24, y0 + 6), (x1 + 30, y1), (x1 - 12, y1)], 0.26, 16)
    for i, (x, w, h) in enumerate(((-620, 380, 120), (-300, 460, 90), (60, 500, 104), (430, 520, 130))):       # foothills
        a = np.linspace(np.pi, 2 * np.pi, 30)
        t.sh(np.stack([x + np.cos(a) * w * 0.55, 14 + np.sin(a) * h], 1), ['#4f8a5a', '#5f9a5e', '#548f56', '#4a8458'][i], i + 3, 7).sh(np.stack([x - w * 0.05 + np.cos(a) * w * 0.44, 14 + np.sin(a) * h * 0.72], 1), ['#6aa866', '#78b46a', '#6cab62', '#62a064'][i], i + 5, 3)
    pines(t, np.arange(-700, 700, 74), 8, 5, 1.0)


@mv('observatorio', 640, 760)
def _(t):
    t.tower(0, -344, 0, 470, 516, SAND, SJ, 5, 32, 12, 0.08, shade=0.44)
    t.sh(np.concatenate([[(-268, -18)], [(268 * np.sin(u), -18 + 19 * np.cos(u)) for u in np.linspace(-np.pi / 2, np.pi / 2, 30)], [(268, 8), (-268, 8)]]), '#c9b896', 5, 5, grain='pedra')
    a = np.linspace(np.pi, 2 * np.pi, 60)                                      # copper dome
    t.sh(np.concatenate([np.stack([np.cos(a) * 238, -352 + np.sin(a) * 232], 1), [(238, -340), (-238, -340)]]), '#1f5c57', 4, 9)
    n = 10
    for i in range(n):
        u0, u1 = np.sin((i / n - 0.5) * np.pi), np.sin(((i + 1) / n - 0.5) * np.pi)
        b = np.linspace(0, np.pi / 2, 16)
        l, r_ = np.stack([u0 * 232 * np.cos(b), -350 - np.sin(b) * 224], 1), np.stack([u1 * 232 * np.cos(b), -350 - np.sin(b) * 224], 1)
        t.sh(np.concatenate([l + [0.8, 0], (r_ - [0.8, 0])[::-1]]), ['#4fae9e', '#5fbcaa', '#459f90'][i % 3], i + 3, 2.4, force=1.6)
        t.dots([tuple(np.array([(u0 + u1) / 2 * 232 * np.cos(v), -350 - np.sin(v) * 224])) for v in (0.2, 0.62, 1.0)], 3, '#e0b45a', 1.4)
    t.dark([(110, -540), (210, -460), (240, -346), (130, -346), (160, -450)], 0.4, 40).soft([(-170, -430), (-120, -510), (-60, -552), (-90, -480), (-150, -390)], '#e9fff4', 0.4, 22)
    q = np.array([(-46, -346), (-42, -470), (-28, -560), (28, -560), (42, -470), (46, -346)])                 # the slit, with the night inside
    t.sh(q, '#7a4a28', 4, 5).sh((q - (0, -450)) * [0.8, 0.95] + (0, -450), '#1c2450', 5, 1)
    for x, y, r_ in ((-14, -500, 7), (12, -440, 5), (-20, -412, 4), (18, -526, 4), (0, -380, 5)):
        t.star(x, y, r_, '#fff3b0', 4, 4, 0.3, 0.6)
    f = lambda p: turn(np.asarray(p, np.float32), 0.62, (0, -430))              # the great brass telescope
    for p, c, c2 in (([(-30, -424), (-30, -474), (110, -482), (110, -416)], G4, G2), ([(100, -410), (100, -488), (196, -496), (196, -402)], G4, G1)):
        P_ = np.array(p, np.float32) - (0, 19)
        t.sh(f(P_), c, 4, 7).sh(f((P_ - P_.mean(0)) * [0.96, 0.88] + P_.mean(0)), c2, 5, 1.2, force=1.5)
    for x, h in ((-34, 34), (98, 46), (190, 56)):
        t.sh(f([(x, -468 - h), (x + 15, -468 - h), (x + 15, -468 + h), (x, -468 + h)]), G4, 4, 5).sh(f([(x + 2, -466 - h), (x + 13, -466 - h), (x + 13, -470 + h), (x + 2, -470 + h)]), '#ffe9a0', 5, 0.8)
    t.soft(f([(-20, -486), (186, -508), (186, -498), (-20, -478)]), '#ffffff', 0.55, 4, False)
    u = np.linspace(-1, 1, 33)
    for y, w, c in ((-344, 508, '#fbf2de'), (-366, 492, '#e0b45a')):
        b = y + 17 * np.sqrt(1 - u * u)
        t.sh(np.concatenate([np.stack([u * w / 2, b - 12], 1), np.stack([u * w / 2, b + 12], 1)[::-1]]), c, 5, 6, grain='pedra')
    voussoirs(t, 128, 214, 28, 11, 6, key=True)                                 # door
    A = lambda w, h: [(p, v) for p, v in arch(0, 6, w, h, 0.0)]
    t.sh(A(128, 214), '#241a3a', 4, 1)
    for i in range(4):
        x0, x1 = -62 + i * 31, -62 + (i + 1) * 31
        top = lambda x: -144 - np.sqrt(max(0, 64 ** 2 - x * x)) + 4
        t.sh([(x0 + 0.7, 4), (x0 + 0.7, top(x0)), ((x0 + x1) / 2, top((x0 + x1) / 2)), (x1 - 0.7, top(x1)), (x1 - 0.7, 4)], ['#4a4a9a', '#5a5ab0', '#43438c', '#5a5ab0'][i], i + 3, 2.4, grain='madeira', force=1.7)
    t.ln([(-58, -46), (34, -46)], 8, G3, 3, 2.6).ln([(-58, -136), (34, -136)], 8, G3, 3, 2.6).el(44, -92, 8, 8, G1, 4, 3)
    p = t.q((-4, -166))
    moon(t.i, p[0], p[1], 15 * t.k, '#ffe08a')
    for x in (-158, 158):
        lit_window(t, x, -168, 58, 112, 0.2)
        t.star(x, -302, 15, G4, 4, 8, 0.5, 2.6).star(x, -302, 12, G1, 5, 8, 0.5, 0.6)
    ivy(t, -214, 6, 90, 280, 90, 6, 19)
    ivy(t, 226, 6, 60, 170, 46, 9, 18)
    t.pot(-104, 12, 1.7, 4).pot(106, 12, 1.7, 8)
    tufts(t, np.linspace(-250, 250, 7), 8, 5)


@mv('pedregulho', 290, 170)
def _(t):
    pal = ['#6d6a72', '#85807e', '#9d968c', '#b5ac9c', '#cdc4b0', '#e2dac6']
    for cx, w, h, s_, m in ((58, 124, 78, 7, None), (-24, 208, 132, 4, MOSS[2:])):
        p = t.q((cx, 2))
        rock(t.i, p[0], p[1], w * t.k, h * t.k, pal, s_, m)
    t.m = np.maximum(t.m, (t.i.max(-1) - t.i.min(-1) > 6).astype(np.float32))
    tufts(t, (-112, -70, 10, 84, 116), 5, 5, 26)
    for x, y, c in ((-96, -14, '#fff6e2'), (30, -10, '#f2b632'), (100, -12, '#e86f9a')):
        for a in np.arange(5) * 2 * np.pi / 5:
            t.el(x + np.cos(a) * 5.6, y + np.sin(a) * 5.6, 4.6, 4.6, c, 3, 1.4)
        t.el(x, y, 3.4, 3.4, G1, 3, 0.8)
