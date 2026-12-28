"""Paints what flies about in a battle: impact stars, lettering, shields, drops, the doodles of the margins (run: python tools/efeitos.py [asset:part …]).

Each piece keeps the box it had in the drawing (x, y, width and height in the drawing's units), so the game places it as before.
Results go to assets/pecas with the painted objects, and tools/rasterize.ts puts them in place of the drawn parts.
"""
from moveis import *

R = {}                                                                     # 'asset:part' -> (box, pixels per unit, recipe)
B = {'vfx/efeitos': dict(estrela=(4, 4, 194, 198), pof=(219, 19, 331, 162), exato=(690, 0, 221, 220), recorte_a=(946, 14, 70, 62), recorte_b=(1034, 8, 62, 60), recorte_c=(1114, 18, 62, 58), recorte_d=(1190, 14, 66, 57),
                         escudo=(1348, 14, 204, 213), escudo_trinca=(1386, 55, 130, 140), traco=(2, 258, 650, 150), brilho=(668, 244, 184, 184), poeira=(886, 321, 174, 132), grampo=(1096, 316, 148, 98), gota=(1294, 284, 113, 162),
                         marco=(21, 498, 338, 285), respingo=(434, 554, 202, 186), coracao=(682, 619, 157, 147), fumaca=(896, 652, 150, 94), nota=(1084, 618, 108, 142), exato_en=(690, 0, 221, 220), pof_en=(219, 19, 331, 162)),
     'vfx/gravura': dict(selo=(0, 0, 200, 200), alerta=(0, 0, 200, 200), gota=(34, 5, 132, 191), lasca=(8, 4, 189, 184), pagina=(18, 13, 164, 174)),
     'batalha/arremessos': dict(borracha=(15, 25, 119, 95), tachinha=(181, 15, 97, 100)),
     'batalha/marginalia': dict(boneco=(48, 18, 86, 189), peixe=(214, 66, 193, 87), coruja=(439, 24, 114, 178), gato=(603, 44, 183, 158), estrela=(808, 14, 184, 177)),
     'characters/rosinha': dict(star=(0, 0, 160, 160)), 'characters/prisma': dict(mouth_talk=(3, 98, 52, 14))}
SIZE = {'vfx/efeitos': (1600, 800), 'vfx/gravura': (200, 200), 'batalha/arremessos': (300, 120), 'batalha/marginalia': (1000, 220), 'characters/rosinha': (160, 160), 'characters/prisma': (240, 200)}


def ef(name, k=1.7):
    def put(f):
        a, p = name.split(':')
        R[name] = (B[a][p], k, f)
        return f
    return put


GLYPH = {  # cut with scissors: 10 wide, 14 high
    'P': [[(0, 0), (7, 0), (10, 2.4), (10, 6.4), (7, 9), (3.6, 9), (3.6, 14), (0, 14)], [(3.6, 3), (6, 3), (6.8, 3.8), (6.8, 5.4), (6, 6.2), (3.6, 6.2)]],
    'O': [[(3, 0), (7, 0), (10, 3), (10, 11), (7, 14), (3, 14), (0, 11), (0, 3)], [(4, 3.2), (6, 3.2), (6.8, 4.2), (6.8, 9.8), (6, 10.8), (4, 10.8), (3.2, 9.8), (3.2, 4.2)]],
    'F': [[(0, 0), (9.4, 0), (9.4, 3.2), (3.6, 3.2), (3.6, 5.6), (8, 5.6), (8, 8.6), (3.6, 8.6), (3.6, 14), (0, 14)]],
    'E': [[(0, 0), (9.4, 0), (9.4, 3.2), (3.6, 3.2), (3.6, 5.4), (8.2, 5.4), (8.2, 8.4), (3.6, 8.4), (3.6, 10.8), (9.6, 10.8), (9.6, 14), (0, 14)]],
    'X': [[(0, 0), (3.9, 0), (5.2, 3.6), (6.6, 0), (10.4, 0), (7.2, 6.8), (10.6, 14), (6.7, 14), (5.2, 10), (3.7, 14), (-.2, 14), (3.2, 6.8)]],
    'A': [[(3.4, 0), (7, 0), (10.4, 14), (6.8, 14), (6.3, 11.4), (4, 11.4), (3.5, 14), (0, 14)], [(5.15, 4.4), (5.8, 8.6), (4.5, 8.6)]],
    'T': [[(0, 0), (10, 0), (10, 3.2), (6.8, 3.2), (6.8, 14), (3.2, 14), (3.2, 3.2), (0, 3.2)]],
    '!': [[(0.2, 0), (4.2, 0), (3.4, 9.2), (1, 9.2)], [(0.5, 10.6), (3.9, 10.6), (3.9, 14), (0.5, 14)]],
    'W': [[(0, 0), (3.4, 0), (4.4, 8.4), (5.6, 2.6), (8, 2.6), (9.2, 8.4), (10.2, 0), (13.6, 0), (11, 14), (8, 14), (6.8, 8.2), (5.6, 14), (2.6, 14)]],
    'R': [[(0, 0), (7, 0), (10, 2.4), (10, 6.2), (8, 8.4), (10.4, 14), (6.6, 14), (4.8, 9), (3.6, 9), (3.6, 14), (0, 14)], [(3.6, 3), (6, 3), (6.8, 3.8), (6.8, 5.4), (6, 6.2), (3.6, 6.2)]],
    'C': [[(3, 0), (7, 0), (10, 2.8), (10, 5.2), (6.8, 5.2), (6.8, 4.2), (6, 3.2), (4, 3.2), (3.2, 4.2), (3.2, 9.8), (4, 10.8), (6, 10.8), (6.8, 9.8), (6.8, 8.8), (10, 8.8), (10, 11.2), (7, 14), (3, 14), (0, 11), (0, 3)]],
}
WIDE = {'!': 4.4, 'W': 13.6, 'X': 10.4, 'A': 10.4}


def word(t, text, cx, cy, h, cols, turn_=0.0, gap=1.5, arch=0.0, back=None, wob=0.0, squeeze=1.0):
    """Letters cut out of paper: a backing sheet that joins them, their thickness and their face."""
    u = h / 14
    total = sum(WIDE.get(c, 10) + gap for c in text) - gap
    x = -total / 2
    rr_ = np.random.default_rng(len(text) * 7)
    places = []
    for i, c in enumerate(text):
        w = WIDE.get(c, 10)
        m = x + w / 2
        a = turn_ + rr_.uniform(-wob, wob) + arch * m / total * 2
        lift = arch * h * 0.9 * (m / total * 2) ** 2 * 0.5
        o = np.array([m * u * squeeze, lift + rr_.uniform(-wob, wob) * h * .5])
        ca, sa = np.cos(turn_), np.sin(turn_)
        o = np.array([cx + o[0] * ca - o[1] * sa, cy + o[0] * sa + o[1] * ca])
        ca, sa = np.cos(a), np.sin(a)
        cs = [np.array([(o[0] + (px - w / 2) * u * squeeze * ca - (py - 7) * u * sa, o[1] + (px - w / 2) * u * squeeze * sa + (py - 7) * u * ca) for px, py in g], np.float32) for g in GLYPH[c]]
        places.append(cs)
        x += w + gap

    def glue(cs, col, grow, seed, th, dx=0, dy=0, force=1.2):
        cut_ = np.cumsum([len(c) for c in cs])[:-1]
        g = max(0, int(round(grow * t.k)))

        def draw(m, q):
            ps = np.split(q, cut_)
            cv2.fillPoly(m, ps, 255, cv2.LINE_AA, 4)
            if g:
                cv2.polylines(m, ps, True, 255, g, cv2.LINE_AA, 4)
        t.put(draw, t.q(np.concatenate(cs) + (dx, dy)), g, col, seed, th, 0.45, 0.8, 'papel', force)
    if back:
        every = [c for cs in places for c in cs]
        glue(every, back, h * .30, 3, 3.4)
    for i, cs in enumerate(places):
        glue(cs, cols[1], h * .10, i, 2.6, 0, h * .035)
    for i, cs in enumerate(places):
        glue(cs, cols[0] if isinstance(cols[0], str) else cols[0][i % len(cols[0])], 0, i + 5, 1.4, 0, -h * .012, 1.5)


def burst(cx, cy, R0, k, n, a=0.0, sq=1.0, seed=0, jit=0.0):
    r = np.random.default_rng(seed)
    t = np.linspace(0, 2 * np.pi, n * 2, endpoint=False) + a
    d = np.where(np.arange(n * 2) % 2 == 0, R0, R0 * k) * (1 + r.uniform(-jit, jit, n * 2))
    return np.stack([cx + np.cos(t) * d, cy + np.sin(t) * d * sq], 1)


# ------------------------------------------------------------------ hits

@ef('vfx/efeitos:estrela')
def _(t):
    for R0, k, n, a, c, s, j in ((95, .62, 13, .1, '#d8432a', 1, .1), (80, .60, 13, .22, '#ff9430', 2, .08), (62, .56, 11, .05, '#ffd645', 3, .05), (40, .5, 9, .2, '#fff8dc', 4, 0)):
        t.sh(burst(97, 99, R0, k, n, a, 1, s, j), c, s + 2, 4 if s < 3 else 2.4, force=1.4)
    for i in range(6):
        a = i * np.pi / 3 + .5
        x, y = 97 + np.cos(a) * 88, 99 + np.sin(a) * 88
        t.sh(turn([(x - 3, y - 7), (x + 5, y), (x - 3, y + 7)], -a, (x, y)), ['#ffe27a', '#ffffff'][i % 2], i, 1.6)


def boom(t, text, h, sq):
    t.sh(burst(165, 81, 160, .80, 17, .12, .48, 4, .06), '#23407c', 3, 5).sh(burst(165, 80, 148, .80, 17, .12, .47, 4, .06), '#ffd34a', 4, 2.4, force=1.4).sh(burst(165, 80, 132, .82, 17, .2, .44, 5, .04), '#ff9a2e', 5, 1.4, shadow=.2)
    for i in range(20):
        a = i * np.pi / 10
        t.el(165 + np.cos(a) * 118, 80 + np.sin(a) * 50, 2.6, 2.6, '#ffe48c', 3, .4)
    word(t, text, 163, 82, h, (['#ff4f3a', '#ff6a3a', '#ff4f3a', '#ff6a3a'], '#7c1420'), -.06, 1.3, .16, '#fffbea', .05, sq)


@ef('vfx/efeitos:pof')
def _(t):
    boom(t, 'POF!', 74, 1.18)


@ef('vfx/efeitos:pof_en')
def _(t):
    boom(t, 'POW!', 70, 1.1)


def rosette(t, text, h, sq):
    for x, a in ((74, .34), (146, -.34)):                                    # ribbons
        q = [(x - 19, 138), (x + 19, 138), (x + 19, 212), (x, 198), (x - 19, 212)]
        t.sh(turn(q, -a, (x, 138)), '#a3202c', 3, 3.4).sh(turn([(x - 12, 140), (x + 12, 140), (x + 12, 198), (x, 188), (x - 12, 198)], -a, (x, 138)), '#e2483a', 4, 1)
    b = np.linspace(0, 2 * np.pi, 18, endpoint=False)
    t.blobs([(110 + np.cos(v) * 82, 98 + np.sin(v) * 82, 18) for v in b], '#b98a2c', 3, 4.4)
    t.blobs([(110 + np.cos(v) * 81, 97 + np.sin(v) * 81, 14.4) for v in b], '#ffd357', 4, 1.6)
    t.el(110, 98, 82, 82, '#c02c36', 5, 2.6).el(110, 98, 74, 74, '#fff4d6', 5, 1.6)
    t.sh(burst(110, 98, 70, .36, 8, 0), '#e0a02c', 4, 2.4).sh(burst(110, 98, 60, .36, 8, 0), '#ffd75e', 5, 1).sh(burst(110, 98, 44, .5, 8, np.pi / 8), '#fff0b4', 6, .8, shadow=.15)
    q = np.array([(2, 82), (218, 60), (219, 112), (3, 134)], np.float32)
    for s, x0, x1 in ((-1, -2, 26), (1, 194, 222)):
        y = lambda x: 82 - (x - 2) * 22 / 216
        t.sh([(x0, y(x0) + 14), (x1, y(x1) + 14), (x1, y(x1) + 62), (x0, y(x0) + 62), (x0 + (12 if s < 0 else 0), y(x0) + 38)] if s < 0 else [(x0, y(x0) + 14), (x1, y(x1) + 14), (x1 - 12, y(x1) + 38), (x1, y(x1) + 62), (x0, y(x0) + 62)], '#8c1626', 3, 3)
    q = np.array([(14, 76), (206, 56.4), (206, 110), (14, 130)], np.float32)
    t.sh(q, '#8c1626', 4, 4).sh((q - (110, 93)) * (.985, .9) + (110, 93), '#ef4a3c', 5, 1.4, force=1.4)
    for d in (-21.5, 21.5):
        t.ln([(20, 102.6 + d), (200, 84.2 + d)], 1.6, '#ffd98c', 3, .5, shadow=.1)
    word(t, text, 110, 93.6, h, ('#fffbe8', '#7c1420'), -.1016, 1.5, 0, None, 0, sq)


@ef('vfx/efeitos:exato', 2)
def _(t):
    rosette(t, 'EXATO!', 31, 1.16)


@ef('vfx/efeitos:exato_en', 2)
def _(t):
    rosette(t, 'PERFECT!', 28, .98)


def scrap(name, w, h, c, q, fold):
    @ef(f'vfx/efeitos:{name}', 2)
    def _(t):
        q_ = np.array(q, np.float32) * (w, h)
        t.sh(q_, tn(c, 1.06), 3, 2, force=1.4)
        t.sh([np.array(p) * (w, h) for p in fold], tn(c, .74), 4, .5, shadow=.1, edge=.4)


scrap('recorte_a', 70, 62, '#ffce3d', [(.1, .16), (.8, .04), (.95, .74), (.26, .95)], [(.8, .04), (.95, .74), (.26, .95), (.56, .46)])
scrap('recorte_b', 62, 60, '#ee4a38', [(.06, .2), (.62, .03), (.95, .5), (.5, .96), (.12, .78)], [(.62, .03), (.95, .5), (.5, .96), (.44, .48)])
scrap('recorte_c', 62, 58, '#3b7ad6', [(.08, .06), (.94, .22), (.76, .92), (.16, .8)], [(.94, .22), (.76, .92), (.16, .8), (.5, .5)])
scrap('recorte_d', 66, 57, '#fff4da', [(.06, .3), (.5, .03), (.95, .2), (.82, .9), (.2, .95)], [(.95, .2), (.82, .9), (.2, .95), (.52, .52)])


@ef('vfx/efeitos:escudo')
def _(t):
    out = lambda k: np.array([(102 + x * k, 104 + y * k) for x, y in [(-88, -78), (-44, -84), (0, -96), (44, -84), (88, -78), (90, -20), (74, 36), (42, 78), (0, 104), (-42, 78), (-74, 36), (-90, -20)]])
    t.sh(out(1), '#9c6f22', 3, 5, True).sh(out(.955), '#f1c14c', 4, 2, True, force=1.4).sh(out(.80), '#8a5f1c', 5, 1, True, shadow=.2)
    L_ = out(.77)
    t.sh(L_, '#2f6fc4', 4, 1.4, True, force=1.3)
    s = spline(L_)
    t.sh(np.concatenate([s[s[:, 0] >= 102], [(102, 180), (102, 34)]])[np.argsort(np.arctan2(*(np.concatenate([s[s[:, 0] >= 102], [(102, 180), (102, 34)]]) - (112, 104)).T[::-1]))], '#1f4f98', 5, .6, shadow=.08, edge=.2)
    t.sh(burst(102, 100, 54, .34, 8, 0), '#7c5214', 4, 3.4).sh(burst(102, 100, 50, .34, 8, 0), '#ffd75e', 5, 1.2)
    for i in range(8):
        a = i * np.pi / 4
        b = a + np.pi / 8
        t.sh([(102, 100), (102 + np.cos(a) * 49, 100 + np.sin(a) * 49), (102 + np.cos(b) * 17, 100 + np.sin(b) * 17)], '#d8982c', i, .3, shadow=.05, edge=.2)
    t.el(102, 100, 9, 9, '#fff6d8', 5, 1.4)
    for x, y in ((-76, -66), (76, -66), (-78, -14), (78, -14), (-60, 38), (60, 38), (0, 88), (0, -84)):
        t.el(102 + x, 104 + y, 5, 5, '#fff0b8', 4, 1.6)


@ef('vfx/efeitos:escudo_trinca', 2)
def _(t):
    for p, w in (([(62, 2), (52, 28), (66, 44), (58, 68), (74, 92), (64, 112), (72, 138)], 11), ([(66, 44), (92, 38), (104, 20), (124, 16)], 8), ([(58, 68), (34, 76), (24, 96), (4, 100)], 8), ([(74, 92), (100, 98), (108, 116)], 7)):
        t.ln(p, w, '#fffdf2', 3, 2.6).ln(p, w * .5, '#27344f', 4, .5, shadow=.05)
    for x, y, r in ((22, 34, 8), (106, 66, 9), (36, 124, 7), (118, 132, 6), (88, 8, 6)):
        t.sh(turn([(x - r, y - r * .6), (x + r * .8, y - r), (x + r * .5, y + r)], x, (x, y)), ['#f1c14c', '#6fa8ec', '#fffdf2'][int(x) % 3], int(y), 2)


@ef('vfx/efeitos:traco', 1.5)
def _(t):
    x = np.linspace(0, 1, 60)
    y = 98 - np.sin(x * 2.5 + .25) * 74
    w = np.sin(np.clip(x * 1.05, 0, 1) ** .7 * np.pi) ** .8
    X = 16 + x * 612
    band = lambda up, dn, a=0, b=60: np.concatenate([np.stack([X, y - up * w], 1)[a:b], np.stack([X, y + dn * w], 1)[a:b][::-1]])
    r = np.random.default_rng(5)
    t.sh(band(27 + r.normal(0, 1.2, 60), 25 + r.normal(0, 1.6, 60)), '#16203f', 3, 4)
    t.sh(band(19, 10), '#2f56a6', 4, 1.4, force=1.6)
    t.sh(band(14, -2, 3, 55), '#6fa6f2', 5, .8, shadow=.1)
    t.sh(band(10, -6, 8, 46), '#eaf5ff', 5, .5, shadow=.08)
    for k in range(5):                                                       # hairs of the brush
        o = -14 + k * 8
        i = slice(22 + k * 3, 57)
        t.ln(np.stack([X[i], y[i] + o * w[i]], 1), 1.8, ['#0d1530', '#4c7cd0'][k % 2], k, .3, shadow=.05)
    for x_, y_, q in ((620, 92, 9), (640, 74, 5), (604, 128, 6), (28, 118, 6), (8, 100, 4), (560, 134, 4), (300, 8, 5), (332, 2, 3)):
        t.el(x_, y_, q, q * .9, '#16203f', int(x_), 2).el(x_ - q * .3, y_ - q * .3, q * .35, q * .3, '#6fa6f2', 3, .3)


@ef('vfx/efeitos:brilho', 1.5)
def _(t):
    t.sh(burst(92, 92, 52, .3, 4, np.pi / 4), '#f7a93a', 3, 2.4).sh(burst(92, 92, 90, .2, 4, 0), '#f3a52c', 4, 2.6).sh(burst(92, 92, 78, .2, 4, 0), '#ffe06a', 5, 1).sh(burst(92, 92, 50, .26, 4, 0), '#fffbe6', 6, .5, shadow=.08)
    for i in range(4):
        a = np.pi / 4 + i * np.pi / 2
        t.el(92 + np.cos(a) * 64, 92 + np.sin(a) * 64, 5, 5, '#fff3b0', i, 1.4)


def puff(t, balls, col, light, curls):
    t.blobs(balls, col, 3, 4)
    t.blobs([(x - 1, y - 2, r - 5) for x, y, r in balls], light, 5, 1.8)
    for x, y, r, s, a0 in curls:
        a = np.linspace(0, 4.6, 30)
        t.ln(np.stack([x + s * np.cos(a + a0) * r * (1 - a * .17), y + np.sin(a + a0) * r * (1 - a * .17)], 1), 2.8, col, 3, .7, shadow=.18)


@ef('vfx/efeitos:poeira')
def _(t):
    puff(t, [(38, 84, 34), (78, 56, 46), (124, 74, 42), (86, 96, 32), (150, 98, 22)], '#d8c29a', '#fff3d8', [(76, 54, 25, 1, 2.4), (126, 76, 21, -1, 2.2), (40, 86, 16, 1, 2)])


@ef('vfx/efeitos:fumaca')
def _(t):
    puff(t, [(32, 62, 28), (66, 40, 34), (104, 46, 30), (124, 66, 22), (76, 66, 24)], '#8f8aa6', '#d9d6ea', [(66, 40, 19, 1, 2.4), (105, 47, 16, -1, 2.2), (32, 63, 14, 1, 2)])


@ef('vfx/efeitos:grampo', 2)
def _(t):
    t.ln([(15, 88), (15, 14), (133, 14), (133, 88)], 19, '#5d6a80', 3, 4).ln([(14, 86), (14, 13), (132, 13), (132, 86)], 12, '#c3cddb', 4, 1).ln([(12, 82), (12, 11), (128, 11)], 4, '#ffffff', 5, .4, shadow=.05)
    for x in (15, 133):
        t.sh([(x - 9.5, 84), (x + 9.5, 84), (x + 1, 98)], '#8b98ad', 4, 1.4)


def drop(t, w, h, cols):
    c = w / 2
    q = lambda k, dy=0: np.array([(c + x * k * w / 2, h * .62 + dy + y * k * h * .62) for x, y in [(0, -1), (.22, -.62), (.56, -.18), (.86, .18), (.74, .46), (.4, .59), (0, .61), (-.4, .59), (-.74, .46), (-.86, .18), (-.56, -.18), (-.22, -.62)]])
    t.sh(q(1), cols[0], 3, 3.4, True).sh(q(.84, 1), cols[1], 4, 1.2, True, force=1.4).sh(q(.55, h * .07), cols[2], 5, .7, True, shadow=.12)
    a = np.linspace(2.5, 4.0, 12)
    t.ln(np.stack([c + np.cos(a) * w * .29, h * .66 + np.sin(a) * h * .2], 1), w * .07, '#ffffff', 5, .6, shadow=.08).el(c - w * .13, h * .86, w * .035, w * .035, '#ffffff', 5, .3)


@ef('vfx/efeitos:gota', 2)
def _(t):
    drop(t, 113, 162, ('#111a38', '#27418a', '#3f66c0'))


@ef('vfx/gravura:gota')
def _(t):
    drop(t, 132, 191, ('#125a66', '#2fb8b4', '#7fe6d8'))


@ef('vfx/efeitos:respingo')
def _(t):
    r = np.random.default_rng(11)
    a = np.linspace(0, 2 * np.pi, 11, endpoint=False)
    p = []
    for i, v in enumerate(a):
        L_ = r.uniform(74, 92)
        for d, k in ((-.17, .46), (-.07, .84), (0, 1), (.07, .84), (.17, .46), (.285, .42)):
            p.append((100 + np.cos(v + d) * L_ * k, 92 + np.sin(v + d) * L_ * k * .95))
    p = np.array(p)
    t.sh(p, '#111a38', 3, 3.6, True).sh((p - (100, 92)) * .80 + (99, 90), '#27418a', 4, 1.2, True, force=1.4)
    t.sh((p - (100, 92)) * .4 + (92, 82), '#4a72cc', 5, .7, True, shadow=.1)
    for i, v in enumerate(a[::2]):
        t.el(100 + np.cos(v + .25) * 90, 92 + np.sin(v + .25) * 84, 5 + i % 3 * 1.6, 5 + i % 3 * 1.4, '#111a38', i, 2)
    t.el(80, 66, 9, 6, '#ffffff', 5, .5).el(68, 78, 3.4, 3.4, '#ffffff', 5, .3)


@ef('vfx/efeitos:marco', 1.6)
def _(t):
    q = np.array([(16, 26), (318, 8), (326, 254), (28, 272)], np.float32)
    t.sh(q, '#7d5226', 3, 6).sh((q - (172, 140)) * .965 + (172, 140), '#f8e9c4', 4, 2, force=1.6)
    p = lambda pts: [(172 + (x - 172) * .998 + (y - 140) * .03, y - (x - 172) * .055) for x, y in pts]
    t.sh(p([(46, 40), (300, 40), (300, 200), (46, 200)]), '#8ecbf0', 4, .8, shadow=.12)
    t.el(*p([(256, 82)])[0], 26, 26, '#ffd85e', 5, 1.8)
    t.sh(p([(46, 172), (96, 118), (140, 158), (196, 92), (250, 150), (300, 118), (300, 200), (46, 200)]), '#5a9a5e', 5, 2.4).sh(p([(46, 190), (110, 154), (176, 182), (240, 150), (300, 176), (300, 200), (46, 200)]), '#8bc865', 6, 2)
    x, y = p([(196, 96)])[0]
    t.ln([(x, y), (x, y - 62)], 5, '#6b4426', 3, 1.6).sh([(x + 1, y - 62), (x + 52, y - 50), (x + 1, y - 34)], '#e2483a', 4, 2.4).sh([(x + 1, y - 48), (x + 26, y - 49), (x + 1, y - 34)], '#b5303a', 4, .4, shadow=.05)
    t.ln(p([(70, 184), (112, 170), (150, 176), (178, 140), (194, 104)]), 4.4, '#fff6d8', 3, .8, True)
    for i, x_ in enumerate((96, 172, 248)):
        t.star(*p([(x_, 232)])[0], 20, '#a8761f', i, 5, .5, 2.6).star(*p([(x_, 232)])[0], 16, '#ffce3d', i, 5, .5, .8)
    for x_, y_ in ((34, 40), (306, 22), (312, 240), (44, 258)):
        t.el(x_, y_, 6, 6, '#d8982c', 3, 2.4)


@ef('vfx/efeitos:coracao', 2)
def _(t):
    v = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    q = lambda k: np.stack([78 + 16 * np.sin(v) ** 3 * 4.5 * k, 70 - (13 * np.cos(v) - 5 * np.cos(2 * v) - 2 * np.cos(3 * v) - np.cos(4 * v)) * 4.4 * k], 1)
    t.sh(q(1), '#9c1c2c', 3, 4).sh(q(.9), '#ee3f43', 4, 1.6, force=1.4)
    h = q(.9)
    t.sh(np.concatenate([h[v < np.pi], [(78, 70 + 17 * 4.4 * .9)]]), '#c92c3a', 5, .4, shadow=.05, edge=.2)
    t.sh(q(.62), '#f7686a', 5, .8, shadow=.1).ln(np.stack([44 + np.cos(np.linspace(2.6, 4.4, 14)) * 18, 52 + np.sin(np.linspace(2.6, 4.4, 14)) * 18], 1), 7, '#ffe3df', 5, .6, shadow=.06)


@ef('vfx/efeitos:nota', 2)
def _(t):
    for c, d, w, th in (('#3a1c58', 0, 1, 3.4), ('#8f4fc8', -1.4, .66, .9)):
        t.sh([(34 - 6 * w, 22 + (1 - w) * 6), (100 + 3 * w, 6 + (1 - w) * 6), (100 + 3 * w, 6 + 27 * w), (34 - 6 * w, 22 + 27 * w)], c, 3, th)
        t.ln([(33 + d, 26), (33 + d, 114)], 11 * w, c, 4, th).ln([(98 + d, 14), (98 + d, 100)], 11 * w, c, 4, th)
        for x, y in ((20, 116), (84, 102)):
            t.sh(turn(ring(x + d, y + d, 19 * w, 14 * w), .32, (x, y)), c, 5, th)
    t.el(13, 111, 5, 3, '#e9d2ff', 3, .3).el(77, 97, 5, 3, '#e9d2ff', 3, .3)


# ------------------------------------------------------------------ gravura

@ef('vfx/gravura:selo', 2)
def _(t):
    c = 100
    t.el(c, c, 98, 98, '#8a5f1c', 3, 4).el(c, c, 93, 93, '#ffd35a', 4, 1.6, force=1.3).el(c, c, 80, 80, '#9c6f22', 5, .8).el(c, c, 77, 77, '#23509a', 5, 1)
    for i in range(24):
        a = i * np.pi / 12
        t.el(c + np.cos(a) * 86.5, c + np.sin(a) * 86.5, 2.6, 2.6, '#8a5f1c', i, .6)
    t.el(c, c, 56, 56, '#3f7ad0', 5, .8)
    for n, R0, k, a0, a1, b in ((4, 58, .2, np.pi / 4, '#e8edf6', '#a9b8d0'), (4, 76, .18, 0, '#ffe07a', '#d8952a')):
        for i in range(n):
            a = a0 + i * 2 * np.pi / n
            tip = (c + np.cos(a) * R0, c + np.sin(a) * R0)
            for s, col in ((1, a1), (-1, b)):
                e = a + s * np.pi / n
                t.sh([(c, c), tip, (c + np.cos(e) * R0 * k * 1.4, c + np.sin(e) * R0 * k * 1.4)], col, i, 1.6 if s > 0 else .8)
    t.el(c, c, 9, 9, '#8a5f1c', 4, 1.6).el(c, c, 6.4, 6.4, '#fff6d8', 4, .5)


@ef('vfx/gravura:alerta')
def _(t):
    c = 100
    for i in range(12):
        a = i * np.pi / 6
        for w, col, th in ((13, '#a3202c', 3), (8, '#ff5a3c', .9)):
            t.ln([(c + np.cos(a + d) * 88, c + np.sin(a + d) * 88) for d in np.linspace(-.17, .17, 7)], w, col, i, th)
    for i in range(4):
        a = i * np.pi / 2
        q = turn([(c + 74, c), (c + 34, c - 17), (c + 42, c), (c + 34, c + 17)], -a, (c, c))
        t.sh(q, '#b56a14', i, 3).sh((q - q.mean(0)) * .74 + q.mean(0), '#ffd95a', i, .9)
    t.sh(burst(c, c, 26, .5, 8), '#ffb02e', 4, 2.4).el(c, c, 9, 9, '#fffbe6', 4, .6)


@ef('vfx/gravura:lasca')
def _(t):
    a, b, c, d, e = (10, 34), (180, 8), (126, 178), (66, 118), (74, 26)
    t.sh([a, b, c], '#2d3f8f', 3, 4)
    for p, col in (((a, e, d), '#f2fbff'), ((e, b, d), '#8fd8f4'), ((b, c, d), '#4f8fdc')):
        g = np.mean(p, 0)
        t.sh([g + (np.array(v) - g) * .95 for v in p], col, int(g[0]), .9, shadow=.1, force=1.4)
    t.ln([(34, 40), (66, 34)], 5, '#ffffff', 3, .3, shadow=.03)


@ef('vfx/gravura:pagina')
def _(t):
    t.sh([(6, 8), (118, 2), (158, 40), (156, 166), (10, 172)], '#c9a86a', 3, 4).sh([(10, 12), (116, 7), (153, 42), (151, 162), (14, 168)], '#fff3cf', 4, 1.2, force=1.6).sh([(118, 2), (121, 44), (158, 40)], '#e3a85c', 5, 2.4)
    t.rc(24, 30, 66, 70, '#8ecbf0', 4, 2, 1).sh([(24, 70), (40, 50), (52, 62), (66, 46), (66, 70)], '#6cb35c', 4, .8)
    for i, w in enumerate((30, 26, 32)):
        t.ln([(76, 38 + i * 13), (76 + w, 37 + i * 13)], 4, '#8a7a5a', 3, .4, shadow=.05)
    for i in range(6):
        t.ln([(24, 86 + i * 13), (136 - (i * 17) % 34, 84 + i * 13)], 4, '#8a7a5a', 3, .4, shadow=.05)


# ------------------------------------------------------------------ thrown at Tomo

@ef('batalha/arremessos:borracha', 2)
def _(t):
    top, front, side = [(4, 44), (62, 6), (114, 34), (56, 72)], [(4, 44), (56, 72), (56, 92), (4, 64)], [(56, 72), (114, 34), (114, 54), (56, 92)]
    t.sh([(2, 43), (62, 3), (117, 33), (117, 56), (56, 95), (2, 66)], '#6d2a3a', 3, 3)
    t.sh(front, '#e5758c', 4, .6).sh(side, '#c9566f', 4, .6).sh(top, '#ffb0bd', 5, .8, force=1.5)
    mix_ = lambda a, b, k: (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
    for lo, hi, c1, c2, c3 in ((.42, 1.0, '#3f74cc', '#2c549c', '#234480'),):
        A, B_, C_, D_ = mix_(top[0], top[1], lo), mix_(top[0], top[1], hi), mix_(top[3], top[2], hi), mix_(top[3], top[2], lo)
        t.sh([A, B_, C_, D_], c1, 4, 1.4).sh([D_, C_, (C_[0], C_[1] + 20), (D_[0], D_[1] + 20)], c3, 4, 1.2)
        m = [mix_(A, B_, .3), mix_(A, B_, .5), mix_(D_, C_, .5), mix_(D_, C_, .3)]
        t.sh(m, '#fff6de', 5, .8)
    t.ln([(20, 40), (40, 27)], 4, '#ffe6ea', 3, .3, shadow=.03)


@ef('batalha/arremessos:tachinha', 2)
def _(t):
    t.ln([(48, 40), (48, 86)], 8, '#6d7a90', 3, 2.4).ln([(46.6, 40), (46.6, 84)], 3, '#eef3fa', 4, .3, shadow=.04).sh([(43, 84), (53, 84), (48, 100)], '#6d7a90', 3, 1)
    t.el(48, 31, 47, 19, '#7c1420', 3, 3.4).el(48, 28, 44, 16.5, '#e8443a', 4, 1.2).rc(26, 8, 70, 26, '#c22f36', 4, 6, 1.6).el(48, 11, 25, 10, '#ff6a58', 5, 1.4).el(38, 8, 9, 3.4, '#ffd6cc', 5, .4)


# ------------------------------------------------------------------ doodles that stand up in the margins

@ef('batalha/marginalia:boneco', 2)
def _(t):                                                                    # a chain-paper doll with a scarf
    body = [(43, 56), (56, 62), (78, 44), (84, 54), (60, 84), (56, 112), (74, 178), (56, 184), (43, 134), (30, 184), (12, 178), (30, 112), (26, 84), (2, 54), (8, 44), (30, 62)]
    t.sh(body, '#3b5f9e', 3, 3.4).sh((np.array(body) - (43, 110)) * (.86, .94) + (43, 110), '#6fa6e6', 4, 1, force=1.4)
    t.rc(29, 96, 57, 104, '#ffd45a', 4, 2, 1).el(43, 30, 27, 27, '#7d5226', 3, 3).el(43, 30, 24, 24, '#ffe3b8', 4, 1)
    t.sh([(20, 24), (26, 6), (43, 0), (60, 6), (67, 25), (54, 17), (43, 20), (32, 16)], '#d8552e', 5, 1.8, True)
    for x in (34, 52):
        t.el(x, 32, 3, 3.8, '#2a1c14', 3, .3)
    t.ln(ring(43, 36, 9, 7, .4, 2.74, 12), 2.6, '#8c2f2a', 3, .3, shadow=.03)
    t.rc(26, 53, 60, 64, '#e2483a', 5, 5, 2).sh([(54, 60), (66, 62), (70, 88), (58, 86)], '#c22f36', 5, 1.6)


@ef('batalha/marginalia:peixe')
def _(t):
    t.sh([(138, 44), (190, 6), (178, 44), (190, 82)], '#c9632a', 3, 3).sh([(146, 44), (178, 20), (170, 44), (178, 68)], '#ffa648', 4, 1)
    t.sh([(60, 14), (84, -2), (112, 12), (96, 22)], '#c9632a', 3, 2.4)
    q = np.array([(4, 46), (24, 24), (62, 10), (104, 16), (148, 44), (104, 72), (62, 78), (24, 66)], np.float32)
    t.sh(q, '#a84a20', 4, 3.4, True).sh((q - (74, 44)) * .92 + (74, 44), '#ff8c3a', 5, 1.2, True, force=1.4).sh([(12, 50), (50, 58), (100, 52), (134, 46), (104, 66), (60, 71), (26, 62)], '#ffd18a', 5, .6, True, shadow=.08)
    for x in (62, 86, 110):
        t.ln(ring(x - 14, 42, 13, 22, -1.15, 1.15, 14), 4, '#fff3da', 3, .7, shadow=.12)
    t.el(28, 38, 9, 9, '#fffaf0', 4, 1).el(26.6, 38, 5, 5.4, '#241712', 4, .4).el(25, 36, 1.6, 1.6, '#ffffff', 4, .1)
    t.ln([(6, 52), (14, 55), (20, 53)], 2.4, '#8c3a1a', 3, .3, shadow=.03)


@ef('batalha/marginalia:coruja', 2)
def _(t):
    b = np.array([(16, 34), (12, 4), (38, 18), (57, 14), (76, 18), (102, 4), (98, 34), (108, 90), (94, 144), (57, 164), (20, 144), (6, 90)], np.float32)
    t.sh(b, '#5a3b26', 3, 3.6, True).sh((b - (57, 90)) * .92 + (57, 90), '#a5754a', 4, 1.2, True, force=1.4)
    t.sh([(26, 80), (57, 70), (88, 80), (92, 118), (57, 152), (22, 118)], '#f3dcb2', 5, 1.2, True)
    for j in range(4):
        for i in range(4 - j % 2):
            x, y = 57 + (i - (3 - j % 2) / 2) * 17, 88 + j * 14
            t.ln([(x - 5, y - 2), (x, y + 4), (x + 5, y - 2)], 3, '#b98a56', 3, .4, shadow=.06)
    for s in (-1, 1):
        t.sh([(57 + s * 50, 66), (57 + s * 54, 110), (57 + s * 34, 140), (57 + s * 38, 92)], '#6f4a2e', 5, 2.4, True)
        t.el(57 + s * 21, 50, 21, 21, '#fff6de', 4, 1.6).el(57 + s * 21, 50, 14, 14, '#f3a93a', 5, .6).el(57 + s * 19, 50, 8, 9, '#241712', 5, .4).el(57 + s * 16, 46, 2.8, 2.8, '#ffffff', 5, .1)
        t.ln([(57 + s * 14, 160), (57 + s * 14, 174)], 8, '#e39a34', 3, 1.4)
    t.sh([(50, 58), (64, 58), (57, 74)], '#e3872c', 5, 2)


@ef('batalha/marginalia:gato')
def _(t):
    a = np.linspace(-1.2, 1.7, 24)
    t.ln(np.stack([150 + np.cos(a) * 24, 104 + np.sin(a) * 34], 1), 17, '#4a3f58', 3, 3).ln(np.stack([150 + np.cos(a) * 24, 104 + np.sin(a) * 34], 1), 11, '#8a7aa6', 4, .8)
    q = np.array([(12, 154), (10, 92), (22, 58), (20, 6), (54, 34), (76, 30), (98, 34), (132, 6), (130, 58), (142, 92), (140, 154)], np.float32)
    t.sh(q, '#4a3f58', 3, 4).sh((q - (76, 96)) * (.93, .94) + (76, 97), '#a897c6', 4, 1.4, force=1.4)
    for s in (-1, 1):
        t.sh([(76 + s * 50, 20), (76 + s * 46, 46), (76 + s * 28, 38)], '#f3a6c0', 5, .8)
        t.el(76 + s * 25, 74, 14, 15, '#fff6de', 4, 1.2).el(76 + s * 23, 75, 6, 11, '#2a1c34', 4, .4).el(76 + s * 21, 70, 2.4, 2.8, '#ffffff', 5, .1)
        for d in (-6, 3, 12):
            t.ln([(76 + s * 32, 98 + d * .5), (76 + s * 72, 94 + d)], 2.4, '#fff6de', 3, .4, shadow=.08)
    t.el(76, 104, 24, 15, '#e6dcf4', 5, .8).sh([(69, 94), (83, 94), (76, 102)], '#e2607c', 5, 1.2)
    t.ln([(76, 102), (70, 109), (64, 107)], 2.4, '#4a3f58', 3, .3, shadow=.03).ln([(76, 102), (82, 109), (88, 107)], 2.4, '#4a3f58', 3, .3, shadow=.03)
    for x in (46, 76, 106):
        t.ln([(x, 40), (x + (76 - x) * .1, 56)], 6, '#6f6090', 3, .6, shadow=.08)
    t.sh([(44, 154), (52, 128), (76, 122), (100, 128), (108, 154)], '#e6dcf4', 5, 1, True)


@ef('batalha/marginalia:estrela')
def _(t):
    t.star(92, 96, 92, '#a8761f', 3, 5, .54, 4).star(92, 96, 84, '#ffcf3f', 4, 5, .54, 1.4)
    for i in range(5):
        a = -np.pi / 2 + i * 2 * np.pi / 5
        b = a + np.pi / 5
        t.sh([(92, 96), (92 + np.cos(a) * 82, 96 + np.sin(a) * 82), (92 + np.cos(b) * 44, 96 + np.sin(b) * 44)], '#eea928', i, .4, shadow=.05, edge=.2)
    for s in (-1, 1):
        t.el(92 + s * 17, 92, 5.4, 7.4, '#3a2418', 4, .4).el(92 + s * 17 - 1.6, 89, 1.8, 2, '#ffffff', 4, .1).el(92 + s * 30, 106, 7, 4.6, '#f7825c', 4, .4)
    t.ln(ring(92, 102, 13, 11, .35, 2.79, 14), 3.4, '#8c3a1a', 3, .4, shadow=.04)


@ef('characters/rosinha:star', 2)
def _(t):
    c = 80
    for n, R0, a0, a1, b in ((4, 58, np.pi / 4, '#f7f1e0', '#cdbf9c'), (4, 79, 0, '#ffdf72', '#d08f28')):
        t.sh(burst(c, c, R0 + 1, .28, n, a0), '#7d5226', 3, 2.6)
        for i in range(n):
            a = a0 + i * 2 * np.pi / n
            for s, col in ((1, a1), (-1, b)):
                e = a + s * np.pi / n
                t.sh([(c, c), (c + np.cos(a) * R0 * .95, c + np.sin(a) * R0 * .95), (c + np.cos(e) * R0 * .25, c + np.sin(e) * R0 * .25)], col, i, .8)


@ef('characters/prisma:mouth_talk', 3)
def _(t):                                                                    # the chameleon's tongue
    t.ln([(4, 7), (18, 5), (34, 8), (50, 6)], 7, '#a3284e', 3, 1.6, True).ln([(4, 6.4), (18, 4.4), (34, 7.4), (50, 5.4)], 4, '#ff7fa4', 4, .5, True, shadow=.05).el(6, 7, 6, 5.4, '#ff6a94', 4, 1)


# ------------------------------------------------------------------ run

PD = 44


def paint(name):
    cv2.setNumThreads(1)
    (x, y, w, h), k, fn = R[name]
    Q.tela(round(w * k) + 2 * PD, round(h * k) + 2 * PD)
    A.W, A.H, A.xx, A.yy = L.W, L.H, L.xx, L.yy
    res = []
    for bg in (0, 255):
        img = np.full((L.H, L.W, 3), bg, np.float32)
        fn(F(img, k, (PD, PD), True))
        res.append(np.clip(img, 0, 255))
    e = Q.cutout(res, f'../pecas/{name.replace("/", "__").replace(":", ".")}.webp', k, PD)
    return name, dict(file=f'{name.replace("/", "__").replace(":", ".")}.webp', x=round(e['x'] + x, 2), y=round(e['y'] + y, 2), w=e['w'], h=e['h'])


if __name__ == '__main__':
    path = f'{ROOT}/assets/pecas/pecas.json'
    only = [n for n in R if not sys.argv[1:] or any(n.startswith(a) or n.split(':')[1].startswith(a) for a in sys.argv[1:])]
    with ProcessPoolExecutor(4) as ex:
        done = list(ex.map(paint, only))
    db = json.load(open(path))
    for name, e in done:
        a, p = name.split(':')
        db.setdefault(a, dict(w=SIZE[a][0], h=SIZE[a][1], parts={}))['parts'][p] = e
    json.dump(db, open(path, 'w'), indent=1, sort_keys=True)
    print(len(only), 'pieces')
