"""Paints what Tomo picks up, opens, reads and walks through: assets/pecas/scenery-*.webp (run: python tools/objetos.py [names]).

Same units and same parts as the drawings they replace, so the game code does not change.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
import pecas as Q
from pecas import *
from pisos_lib import *
from inimigos import MG, T, curve, ring, spline
from paredes import moon

G0, G1, G2, G3, G4 = '#fff0b4', '#f7cf60', '#e0a63a', '#a8701f', '#6e4413'      # gold, from the light to the shadow
CREAM = ['#fffaec', '#f8ecce', '#e6d2a6', '#c9ae7a']


class O(T):
    """A sheet in the units of the drawing that remembers what was glued on it, so that light can fall on the whole piece."""

    def __init__(s, img, k):
        super().__init__(img, k)
        s.m = np.zeros(L.xx.shape, np.float32)

    def sh(s, p, col, seed=1, th=3.4, sm=False, shadow=0.45, edge=0.8, grain='papel', force=1.2):
        q = s.q(spline(p) if sm else p)
        s.m = np.maximum(s.m, poly(q))
        shape(s.i, q, col, seed, th, shadow, edge, grain, force)
        return s

    def ln(s, p, w, col, seed=1, th=2.2, sm=False, **o):
        q = s.q(curve(p) if sm else p)
        s.m = np.maximum(s.m, stroke(q, w * s.k))
        line(s.i, q, w * s.k, col, seed, th, **{'edge': 0.6, 'shadow': 0.35, **o})
        return s

    def rc(s, x0, y0, x1, y1, col, seed=1, r=3, th=3, **o):
        a, b = s.q((x0, y0)), s.q((x1, y1))
        s.m = np.maximum(s.m, rr(a[0], a[1], b[0], b[1], r * s.k))
        bit(s.i, a[0], a[1], b[0], b[1], col, seed, r * s.k, th, **{'edge': 0.7, 'shadow': 0.42, 'force': 1.2, **o})
        return s

    def board(s, x0, y0, x1, y1, col, seed=1, r=2, th=3):
        """A wooden board with its grain."""
        s.rc(x0, y0, x1, y1, col, seed, r, th, grain='madeira', force=1.7)
        q, long = np.random.default_rng(seed), (x1 - x0) > (y1 - y0)
        for _ in range(3):
            if long:
                a, y = q.uniform(x0 + 3, x0 + (x1 - x0) * 0.6), q.uniform(y0 + (y1 - y0) * 0.2, y1 - (y1 - y0) * 0.2)
                p = [(a, y), (a + (x1 - x0) * 0.1, y + q.uniform(-1, 1)), (min(x1 - 3, a + (x1 - x0) * q.uniform(0.2, 0.4)), y)]
            else:
                a, x = q.uniform(y0 + 3, y0 + (y1 - y0) * 0.6), q.uniform(x0 + (x1 - x0) * 0.2, x1 - (x1 - x0) * 0.2)
                p = [(x, a), (x + q.uniform(-1, 1), a + (y1 - y0) * 0.1), (x, min(y1 - 3, a + (y1 - y0) * q.uniform(0.2, 0.4)))]
            line(s.i, s.q(p), 1.7, tone(col, 0.66), 2, 0.4, edge=0.1, shadow=0.05)
        return s

    def stones(s, x0, y0, x1, y1, pal, seed=1, h=26, w=52, joint='#8f7a58'):
        """Courses of cut stone."""
        s.rc(x0, y0, x1, y1, joint, seed, 2, 4)
        q, n = np.random.default_rng(seed), max(1, round((y1 - y0) / h))
        dy = (y1 - y0 - 4) / n
        for j in range(n):
            x = x0 + 2 - (w * 0.5 if j % 2 else 0)
            while x < x1 - 4:
                e = x + w * q.uniform(0.85, 1.2)
                a, b = max(x, x0 + 2), min(e, x1 - 2)
                if b - a > 5:
                    s.rc(a + 0.8, y0 + 2 + j * dy + 0.8, b - 0.8, y0 + 2 + (j + 1) * dy - 0.8, rgb(pal[int(q.integers(len(pal)))]) * q.uniform(0.95, 1.05), int(q.integers(99)), 3, 2, grain='pedra', force=1.4)
                x = e
        return s

    def star(s, x, y, R, col, seed=1, n=4, k=0.34, th=2, rot=0.0):
        a = np.arange(2 * n) * np.pi / n - np.pi / 2 + rot
        r = np.where(np.arange(2 * n) % 2 == 0, R, R * k)
        return s.sh(np.stack([x + np.cos(a) * r, y + np.sin(a) * r], 1), col, seed, th)

    def dots(s, pts, r=3, col=G1, th=1.8):
        for x, y in pts:
            s.el(x, y, r, r, col, 3, th)
        return s

    def stitch(s, pts, col=G1, w=2.0, on=6, off=5, th=1.0, sm=False):
        stitches(s.i, s.q(curve(pts) if sm else pts), col, w * s.k, on * s.k, off * s.k, th)
        return s

    def leaf(s, pts, l, a, w, pal, seed=1, bend=0.25):
        P = s.q(pts)
        n = len(P)
        r = np.random.default_rng(seed)
        leaves(s.i, P, np.broadcast_to(np.asarray(l, np.float32) * s.k, (n,)) * r.uniform(0.85, 1.15, n), np.broadcast_to(np.asarray(a, np.float32), (n,)), np.full(n, w * s.k), np.array([rgb(pal[i % len(pal)]) for i in range(n)]), bend, 0.35, seed)
        return s

    def soft(s, p, col, a, blur_=6, sm=True):
        """Light or shadow painted on what is there, never outside of it."""
        m = blur(poly(s.q(spline(p) if sm else p)), blur_ * s.k / 2) * s.m
        mix(s.i, rgb(col), m * a)
        return s

    def shine(s, p, a=0.4, b=1.2, sm=True):
        return s.soft(p, '#ffffff', a, b, sm)

    def volume(s, a=0.18):
        """The lamp hangs up on the left: the far side of the piece is darker and a little warmer."""
        ys, xs = np.where(s.m > 0.5)
        u = (L.xx - (xs.min() + xs.max()) / 2) / max(1, (xs.max() - xs.min()) / 2)
        v = (L.yy - (ys.min() + ys.max()) / 2) / max(1, (ys.max() - ys.min()) / 2)
        g = a * (0.45 * u + 0.75 * v)
        s.i *= 1 - g[..., None] * np.array([0.85, 1.0, 1.05], np.float32) * s.m[..., None]
        return s


def compass(t, x, y, R, ring_=G2, face='#fff6dc', a='#d8483a', b='#2b5f9e'):
    """The emblem of the Atlas."""
    t.el(x, y, R, R, ring_, 4, 3).el(x, y, R * 0.8, R * 0.8, face, 5, 1.2)
    t.star(x, y, R * 0.56, '#c9a86a', 5, 4, 0.36, 0.8, np.pi / 4).star(x, y, R * 0.74, b, 6, 4, 0.28, 1.4)
    t.sh([(x - R * 0.15, y - R * 0.13), (x, y - R * 0.74), (x + R * 0.15, y - R * 0.13)], a, 7, 0.9).el(x, y, R * 0.13, R * 0.13, G1, 4, 1.2)
    return t


R = {}                                                                     # name[:part] -> (scale, recipe)


def rec(name, k=2.2):
    def put(f):
        R[name] = (k, f)
        return f
    return put


# ------------------------------------------------------------------ chest

def dome(k=1.0, dy=0.0):
    a = np.linspace(np.pi, 2 * np.pi, 48)
    x = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.7
    return np.concatenate([np.stack([110 + 99 * k * x, 60 + dy - 45 * k * np.abs(np.sin(a)) ** 0.8], 1), [(110 + 99 * k, 92), (110 - 99 * k, 92)]])


@rec('objetos/bau:box')
def _(t):
    t.rc(12, 87, 208, 193, '#3e1216', 3, 8, 6)
    for i, (a, b, c) in enumerate(((97, 126, '#bd473f'), (127, 157, '#ab3b37'), (158, 187, '#963030'))):
        t.board(18, a, 202, b, c, 4 + i)
    t.rc(9, 84, 211, 99, '#7a252c', 5, 4, 5).rc(14, 87, 206, 91, '#3a1014', 5, 2, 0.6)
    for x in (43, 162):
        t.rc(x, 84, x + 15, 193, G2, 5, 3, 3.4).rc(x + 3.5, 88, x + 6.5, 189, G0, 5, 1, 0.5).dots([(x + 7.5, y) for y in (106, 130, 154, 178)], 3)
    for X in (lambda v: v, lambda v: 220 - v):
        t.sh([(X(9), 195), (X(9), 158), (X(20), 158), (X(42), 185), (X(42), 195)], G2, 6, 3.4).dots([(X(17), 186)], 3)
    t.rc(89, 90, 131, 151, G3, 5, 9, 6).rc(93.5, 94, 126.5, 146.5, G1, 6, 7, 2)
    t.el(110, 113, 8.5, 8.5, '#3a2218', 4, 1).sh([(106, 117), (114, 117), (117.5, 137), (102.5, 137)], '#3a2218', 4, 0.8)
    t.shine([(97, 98), (107, 97), (99, 143), (96, 142)], 0.5).volume(0.2)


@rec('objetos/bau:lid')
def _(t):
    t.sh(dome(), '#3e1216', 3, 7)
    for i, (k, c) in enumerate(((0.95, '#963030'), (0.84, '#ab3b37'), (0.68, '#c14c44'), (0.48, '#d2635a'))):
        t.sh(dome(k, 2.0 * i), c, 4 + i, 2.4, grain='madeira', force=1.7)
    for x in (43, 162):
        u = abs(x + 7.5 - 110) / 99
        y = 60 - 45 * (1 - u ** (2 / 0.7)) ** 0.4
        t.rc(x, y - 3, x + 15, 90, G2, 5, 4, 3.4).rc(x + 3.5, y + 1, x + 6.5, 86, G0, 5, 1, 0.5).dots([(x + 7.5, y + 9), (x + 7.5, 60)], 3)
    t.rc(7, 78, 213, 95, G2, 6, 5, 5).rc(11, 80.5, 209, 84, G0, 5, 2, 0.6).dots([(x, 88) for x in (20, 74, 90, 130, 146, 200)], 2.4, G0, 1.2)
    t.rc(96, 70, 124, 101, G3, 6, 6, 5).rc(99, 73, 121, 98, G1, 6, 4, 1.6)
    compass(t, 110, 43, 19)
    t.shine([(24, 58), (44, 34), (84, 22), (60, 34), (34, 60)], 0.32, 3).volume(0.2)


# ------------------------------------------------------------------ things to pick up

@rec('objetos/nanquim')
def _(t):
    b = np.array([(20, 48), (42, 39), (88, 39), (110, 48), (121, 64), (122, 134), (110, 154), (65, 157), (20, 154), (8, 134), (9, 64)])
    c = np.array([65, 98])
    t.sh(b, '#7fb0c4', 3, 5, True).sh((b - c) * 0.93 + c, '#d9f0f5', 4, 1.4, True)
    t.sh([(14.5, 82), (30, 76), (48, 81), (66, 85), (84, 80), (102, 76), (116, 82), (117, 132), (106, 149), (65, 152), (24, 149), (13, 132)], '#1d2c69', 5, 1.6)
    t.ln([(15, 82), (31, 76), (48, 81), (66, 85), (84, 80), (102, 76), (115, 82)], 3.4, '#6f93ee', 4, 0.8, True)
    t.el(28, 94, 3.4, 3.4, '#5b7fdc', 3, 0.6).el(104, 98, 2.6, 2.6, '#5b7fdc', 3, 0.6)
    t.rc(27, 94, 103, 140, G2, 5, 6, 3.6).rc(31, 98, 99, 136, '#fff5dc', 6, 4, 1.2)
    t.sh([(65, 101), (76, 118), (74, 128), (65, 132), (56, 128), (54, 118)], '#22336f', 5, 1.6, True).el(61, 122, 2.4, 4, '#9db6ff', 3, 0.5)
    t.rc(42, 24, 88, 44, '#a9d2de', 4, 4, 3).rc(45, 5, 85, 26, '#a86a34', 5, 5, 4, grain='madeira', force=1.6).rc(41, 2, 89, 13, '#cf9552', 6, 5, 3, grain='madeira', force=1.6)
    t.rc(37, 32, 93, 41, G2, 5, 4, 3).rc(41, 34, 89, 36.4, G0, 5, 1, 0.5)
    t.shine([(17, 66), (26, 55), (24, 100), (22, 138), (16, 128)], 0.62).shine([(103, 58), (110, 62), (111, 74), (106, 70)], 0.5).volume(0.13)


def leaf_shape(k=1.0, side=0):
    a, b = np.array([27.0, 100.0]), np.array([102.0, 12.0])
    d = (b - a) / np.hypot(*(b - a))
    n, ln = np.array([-d[1], d[0]]), np.hypot(*(b - a))
    u = np.linspace(0, 1, 85)
    w = 33 * k * np.sin(np.pi * u ** 0.74) ** 0.85 * (0.94 + 0.11 * ((u * 9) % 1))
    lo, hi = a + d * (u * ln)[:, None] - n * w[:, None], a + d * (u * ln)[:, None] + n * w[:, None]
    ax = a + d * (u * ln)[:, None] + n * (3.5 * np.sin(np.pi * u))[:, None]
    return np.concatenate([lo, hi[::-1]]) if side == 0 else np.concatenate([lo if side < 0 else hi, ax[::-1]])


@rec('objetos/folha')
def _(t):
    t.ln([(8, 116), (18, 110), (30, 97)], 6, '#8a5417', 3, 3, True)
    t.sh(leaf_shape(1.09), '#8a5417', 3, 5).sh(leaf_shape(1.0, -1), '#fbda70', 4, 1.6).sh(leaf_shape(1.0, 1), '#e4a636', 5, 1.6)
    ax = leaf_shape(1, -1)[85:][::-1]
    t.ln(ax[4:-4], 3.2, '#9a5f17', 4, 1.4)
    lo, hi = leaf_shape(0.86, -1)[:85], leaf_shape(0.86, 1)[:85]
    for i in (12, 24, 37, 50, 62):
        t.ln([ax[i], (ax[i] * 0.4 + lo[i + 14] * 0.6), lo[min(84, i + 17)]], 1.9, '#c98c2c', 3, 0.7, True)
        t.ln([ax[i], (ax[i] * 0.4 + hi[i + 14] * 0.6), hi[min(84, i + 17)]], 1.9, '#a86d1c', 3, 0.7, True)
    t.shine([(30, 62), (44, 40), (66, 24), (52, 44), (36, 70)], 0.35, 3)


@rec('objetos/estrela')
def _(t):
    c = np.array([80.0, 86.0])
    a = np.arange(10) * np.pi / 5 - np.pi / 2
    P = c + np.stack([np.cos(a), np.sin(a)], 1) * np.where(np.arange(10) % 2 == 0, 76, 35)[:, None]
    t.sh((P - c) * 1.06 + c, '#8a5417', 3, 6)
    for i in range(10):
        p, q = P[i], P[(i + 1) % 10]
        e = (q - p)[::-1] * [1, -1]
        l = float(np.dot(e / np.hypot(*e), (-0.55, -0.83)))
        l = l if np.dot(e, (p + q) / 2 - c) > 0 else -l
        t.sh([c, p, q], hexa(rgb(G1) * (0.88 + 0.17 * l) + 26 * max(0, l)), 4 + i, 1.6)
    for i in range(0, 10, 2):
        t.ln([c, c + (P[i] - c) * 0.93], 1.6, '#fff3c0', 3, 0.5)
    t.el(80, 86, 15, 15, '#c9862a', 4, 3).el(80, 86, 11.5, 11.5, '#fffbe8', 5, 1.2).el(76.5, 82.5, 3.6, 3, '#ffffff', 3, 0.4)
    t.shine([(66, 44), (78, 22), (76, 50), (62, 62)], 0.4, 3)


@rec('objetos/ficha')
def _(t):
    t.el(80, 80, 76, 76, G4, 3, 6).el(80, 80, 73, 73, G2, 4, 2).el(80, 80, 64, 64, G3, 5, 0.8).el(80, 80, 61, 61, G1, 6, 2)
    t.dots([(80 + np.cos(i * np.pi / 14) * 68.5, 80 + np.sin(i * np.pi / 14) * 68.5) for i in range(28)], 2.2, G0, 0.8)
    t.el(80, 80, 47, 47, '#ffe9a0', 5, 1.4).star(80, 80, 40, '#d9a441', 5, 4, 0.4, 1, np.pi / 4).star(80, 80, 54, '#2b5f9e', 6, 4, 0.27, 2.4)
    t.sh([(72, 72), (80, 26), (88, 72)], '#d8483a', 7, 1).el(80, 80, 9, 9, '#fffbe8', 4, 1.8)
    t.shine([(24, 66), (40, 36), (70, 19), (48, 42), (32, 74)], 0.42, 4).volume(0.16)


@rec('objetos/pagina')
def _(t):
    q = [(12, 10), (60, 5), (148, 8), (152, 60), (149, 176), (134, 188), (120, 172), (104, 191), (88, 176), (70, 194), (54, 178), (36, 192), (22, 178), (9, 186), (8, 90)]
    c = np.array([80, 98])
    t.sh(q, '#a8834e', 3, 5).sh((np.array(q) - c) * 0.965 + c, '#f7e8c4', 4, 1.4, force=1.6)
    t.sh([(20, 130), (52, 112), (80, 128), (112, 108), (142, 120), (142, 158), (112, 166), (76, 158), (44, 168), (18, 160)], '#9fd0d6', 5, 1, True).ln([(22, 142), (56, 130), (84, 144), (118, 128), (138, 136)], 2, '#5f9fb0', 3, 0.5, True)
    t.sh([(28, 74), (44, 44), (60, 74)], '#7aa85c', 5, 1.8).sh([(44, 78), (62, 40), (80, 78)], '#5f8f4a', 6, 1.8).sh([(57, 51), (62, 40), (67, 51), (62, 56)], '#fff8e6', 6, 0.7)
    t.stitch([(30, 100), (56, 92), (84, 98), (106, 80), (118, 58)], '#c9402f', 3.2, 7, 5, 0.9, True)
    t.ln([(108, 34), (130, 56)], 6, '#c9402f', 4, 1.4).ln([(130, 34), (108, 56)], 6, '#c9402f', 5, 1.4)
    t.ln([(26, 24), (76, 21)], 3, '#a8875a', 3, 0.5).ln([(26, 32), (58, 30)], 3, '#a8875a', 3, 0.5)
    t.sh([(120, 7), (148, 8), (150, 38)], '#e2c892', 5, 2.4).volume(0.12)


@rec('objetos/pipinha')
def _(t):
    t.ln([(80, 120), (88, 138), (74, 152), (86, 168), (76, 190)], 2.6, '#7a4f2c', 3, 1.2, True)
    for x, y, c, a in ((85, 134, '#2f8f86', 0.5), (77, 153, '#f0b93a', -0.5), (83, 172, '#d8483a', 0.5)):
        for d in (-1, 1):
            t.sh([(x, y), (x + d * 13, y - 7 + d * a * 8), (x + d * 13, y + 7 + d * a * 8)], c, 4, 1.8)
    K = [(80, 4), (128, 56), (80, 122), (32, 56)]
    c = np.array([80, 58])
    t.sh((np.array(K) - c) * 1.07 + c, '#6d3a22', 3, 5)
    for p, q, col in ((K[3], K[0], '#ef6a50'), (K[0], K[1], '#f7c74e'), (K[1], K[2], '#d8483a'), (K[2], K[3], '#e0a02f')):
        t.sh([(80, 56), p, q], col, 5, 1.8)
    t.ln([(80, 6), (80, 120)], 3.4, '#8a5a34', 3, 1.6, grain='madeira').ln([(34, 56), (80, 52), (126, 56)], 3.4, '#8a5a34', 3, 1.6, True, grain='madeira')
    t.el(80, 54, 6, 6, G1, 3, 2).el(66, 42, 3.4, 4.4, '#3a2622', 3, 0.5).el(94, 42, 3.4, 4.4, '#3a2622', 3, 0.5).ln([(68, 68), (80, 76), (92, 68)], 3, '#3a2622', 3, 0.6, True).volume(0.12)


@rec('objetos/receita')
def _(t):
    t.sh([(10, 14), (170, 8), (174, 128), (14, 134)], '#a8834e', 3, 5).sh([(14, 18), (166, 12), (170, 124), (18, 130)], '#fff4d6', 4, 1.4, force=1.6)
    t.sh([(14, 18), (166, 12), (167, 32), (15, 38)], '#d8483a', 5, 1.4)
    for i in range(9):
        t.sh([(16 + i * 17, 38.4 - i * 0.65), (33 + i * 17, 37.8 - i * 0.65), (24.5 + i * 17, 45 - i * 0.65)], '#d8483a' if i % 2 == 0 else '#fbe3b4', 5, 1)
    t.sh([(32, 112), (30, 78), (72, 76), (74, 110)], '#e6a03c', 5, 2.4).sh([(24, 80), (30, 60), (52, 52), (72, 58), (78, 78)], '#fff8ea', 6, 2.6, True).el(52, 51, 6.5, 6.5, '#d8483a', 4, 2)
    for x in (39, 48, 57, 66):
        t.ln([(x, 83), (x + 0.6, 108)], 2, '#b8742a', 3, 0.6)
    for i, (a, b) in enumerate(((92, 156), (92, 146), (92, 158), (92, 138))):
        t.el(88, 60 + i * 15, 2.6, 2.6, '#2f8f86', 3, 0.8).ln([(96, 60 + i * 15), (b, 58 + i * 15)], 3, '#a8875a', 3, 0.5)
    t.sh([(6, 24), (28, 6), (36, 14), (13, 34)], '#8fc4c4', 5, 1.8).sh([(146, 6), (170, 20), (163, 30), (139, 15)], '#8fc4c4', 5, 1.8).volume(0.12)


@rec('objetos/bule')
def _(t):
    for x, d in ((28, 0), (38, 1)):
        t.ln([(x, 30), (x - 6, 20), (x + 2, 11), (x - 3, 2)], 3.6 - d, '#f4ead6', 3, 0.8, True)
    t.ln([(132, 62), (160, 60), (162, 92), (128, 112)], 11, '#1b3a72', 3, 4, True).ln([(132, 62), (159, 61), (160, 91), (128, 111)], 6, '#3a68ae', 4, 1.2, True)
    t.sh([(44, 70), (26, 40), (14, 36), (18, 48), (34, 104), (52, 112)], '#1b3a72', 4, 4, True).sh([(46, 76), (27, 46), (21, 43), (38, 100), (52, 106)], '#3a68ae', 5, 1.2, True)
    b = spline([(84, 44), (122, 54), (142, 88), (130, 124), (112, 140), (58, 140), (40, 124), (28, 88), (48, 54)])
    c = np.array([85, 92])
    t.sh(b, '#1b3a72', 3, 6).sh((b - c) * 0.94 + c, '#2f5fa8', 4, 1.4).sh((b - c - [10, 12]) * 0.78 + c - [6, 8], '#4478c2', 5, 0.8)
    t.dots([(58, 84), (84, 74), (112, 84), (70, 108), (98, 106), (124, 108), (46, 106)], 5.6, '#fff8e6', 1.4)
    t.rc(48, 133, 122, 146, G2, 5, 5, 4).sh([(50, 52), (60, 36), (84, 30), (110, 36), (120, 52)], '#1b3a72', 5, 4, True).sh([(56, 48), (64, 38), (84, 34), (106, 38), (114, 48)], '#3a68ae', 5, 1, True)
    t.rc(47, 48, 123, 57, G2, 5, 4, 3).el(85, 24, 9, 9, G1, 4, 4).el(82, 21, 3, 3, G0, 3, 0.5)
    t.shine([(42, 86), (52, 64), (66, 56), (56, 72), (48, 96)], 0.45, 3).volume(0.18)


@rec('objetos/balde')
def _(t):
    t.ln([(18, 44), (30, 14), (80, 2), (130, 14), (142, 44)], 6, '#5a6a78', 3, 3, True).rc(66, 0, 94, 11, '#b5793f', 4, 5, 3, grain='madeira')
    t.sh([(12, 42), (148, 42), (128, 164), (32, 164)], '#2c5f78', 3, 6)
    for i, (a, b, c) in enumerate(((44, 80, '#5fb3c4'), (82, 120, '#f6ecd2'), (122, 160, '#4a9fb4'))):
        u0, u1 = (a - 42) / 122, (b - 42) / 122
        t.sh([(16 + 20 * u0, a), (144 - 20 * u0, a), (144 - 20 * u1, b), (16 + 20 * u1, b)], c, 4 + i, 1.8)
    t.el(80, 42, 68, 15, '#2c5f78', 4, 4).el(80, 41, 62, 11, '#3f97d0', 5, 1).ln([(34, 41), (58, 38), (82, 42), (106, 38), (126, 41)], 2.6, '#c9ecfb', 3, 0.6, True)
    t.star(84, 101, 22, '#d9612e', 5, 5, 0.5, 3).star(84, 101, 17, '#f58a4a', 5, 5, 0.5, 1)
    t.dots([(84, 101), (84, 91), (75, 98), (93, 98), (79, 109), (89, 109)], 1.6, '#ffd9b0', 0.6)
    for x in (18, 142):
        t.el(x, 46, 5, 5, G1, 4, 2.4)
    t.shine([(30, 60), (42, 58), (50, 150), (42, 150)], 0.32, 3).volume(0.18)


@rec('objetos/chave_latao')
def _(t):
    t.ln([(66, 45), (172, 45)], 14, G4, 3, 5).ln([(66, 45), (171, 45)], 9, G1, 4, 1.4)
    for x, h in ((150, 26), (166, 20)):
        t.rc(x - 6, 45, x + 6, 48 + h, G4, 5, 2, 4).rc(x - 4, 44, x + 4, 45 + h, G1, 6, 1, 1)
    t.rc(66, 34, 76, 56, G2, 5, 3, 3).rc(82, 36, 88, 54, G2, 5, 2, 3)
    t.el(36, 45, 33, 33, G4, 3, 6).el(36, 45, 29, 29, G1, 4, 1.6).el(36, 45, 20, 20, '#7a4f1a', 5, 0.8).el(36, 45, 17, 17, '#2b5f9e', 5, 1).star(36, 45, 15, '#fff6dc', 5, 4, 0.32, 1.2)
    t.shine([(12, 38), (22, 22), (40, 16), (26, 28), (16, 44)], 0.5, 2).volume(0.14)


@rec('objetos/x0_pa_moinho')
def _(t):
    t.rc(53, 150, 67, 218, '#7a4f2c', 4, 3, 5, grain='madeira', force=1.6)
    t.sh([(20, 10), (100, 2), (102, 164), (22, 170)], '#6d4326', 3, 6, grain='madeira', force=1.6).sh([(26, 16), (94, 9), (96, 158), (28, 163)], '#fbf1d8', 4, 1.6, force=1.5)
    for y in (46, 84, 122):
        t.ln([(22, y + 1), (100, y - 5)], 5, '#a8713c', 4, 2.4, grain='madeira')
    t.ln([(61, 5), (62, 168)], 6, '#a8713c', 5, 3, grain='madeira')
    t.sh([(66, 126), (92, 123), (93, 150), (67, 152)], '#d8483a', 5, 2).stitch([(69, 129), (89, 127), (90, 147), (70, 149), (69, 129)], '#fff0c8', 1.6, 3.4, 3)
    t.el(60, 206, 9, 9, G1, 4, 3).volume(0.14)


@rec('objetos/x1_broto')
def _(t):
    for i, (x, y, r) in enumerate(((22, 40, 11), (118, 34, 13), (126, 88, 8), (14, 92, 8), (70, 6, 9))):
        t.star(x, y, r, '#fff6b8', 4 + i, 4, 0.3, 1.6)
    t.sh([(60, 164), (62, 96), (78, 96), (82, 164)], '#d9ece0', 4, 4).sh([(66, 162), (67, 98), (72, 98), (73, 162)], '#ffffff', 5, 0.6)
    a = np.linspace(np.pi, 2 * np.pi, 40)
    cap = lambda k, dy: np.concatenate([np.stack([70 + np.cos(a) * 54 * k, 96 + dy + np.sin(a) * 68 * k], 1), [(70 + 42 * k, 104 + dy), (70, 108 + dy), (70 - 42 * k, 104 + dy)]])
    t.sh(cap(1.04, 0), '#17716c', 3, 6).sh(cap(0.97, 0), '#35b7a8', 4, 1.6).sh(cap(0.80, -5), '#63d8c4', 5, 1).sh(cap(0.52, -14), '#a6f2de', 6, 0.8)
    t.dots([(44, 78), (64, 56), (92, 72), (106, 90), (76, 88)], 5.4, '#f4fff0', 1.6)
    for d in (-1, 1):
        t.sh([(70, 158), (70 + d * 16, 138), (70 + d * 46, 134), (70 + d * 34, 154)], '#3a7a3a', 5, 3.4, True).ln([(70 + d * 6, 154), (70 + d * 38, 139)], 2, '#8fce72', 4, 0.7)
    t.shine([(26, 82), (36, 56), (54, 40), (42, 62), (34, 88)], 0.5, 3).volume(0.1)


@rec('objetos/x1_cogumelo')
def _(t):
    t.sh([(46, 104), (114, 104), (120, 176), (108, 194), (52, 194), (40, 176)], '#c7ac7c', 3, 5, True).sh([(50, 106), (110, 106), (115, 174), (104, 189), (56, 189), (45, 174)], '#fdf3da', 4, 1.4, True)
    t.sh([(34, 104), (80, 118), (126, 104), (112, 124), (80, 130), (48, 124)], '#e8d4a8', 5, 2.4, True)
    a = np.linspace(np.pi, 2 * np.pi, 40)
    cap = lambda k, dy: np.concatenate([np.stack([80 + np.cos(a) * 77 * k, 100 + dy + np.sin(a) * 94 * k], 1), [(80 + 60 * k, 112 + dy), (80, 117 + dy), (80 - 60 * k, 112 + dy)]])
    t.sh(cap(1, 0), '#7c1c1c', 3, 6).sh(cap(0.945, 0), '#c9342f', 4, 1.6).sh(cap(0.78, -5), '#e04c42', 5, 0.9)
    for x, y, r in ((48, 62, 15), (96, 40, 13), (118, 78, 13), (78, 84, 9), (62, 30, 7)):
        t.el(x, y, r, r * 0.92, '#fff8e6', 4, 2.4)
    t.el(62, 148, 6, 8, '#2f2420', 3, 1).el(98, 148, 6, 8, '#2f2420', 3, 1).el(60, 145, 2.2, 2.6, '#ffffff', 3, 0.3).el(96, 145, 2.2, 2.6, '#ffffff', 3, 0.3)
    t.ln([(68, 163), (80, 172), (92, 163)], 3.4, '#7c2f2a', 3, 0.8, True).el(50, 160, 6, 4, '#f3a99a', 3, 0.3).el(110, 160, 6, 4, '#f3a99a', 3, 0.3)
    t.shine([(16, 78), (30, 42), (56, 20), (38, 50), (26, 86)], 0.32, 4).volume(0.12)


@rec('objetos/x2_ponteiro')
def _(t):
    t.sh([(80, 2), (106, 50), (90, 44), (90, 150), (70, 150), (70, 44), (54, 50)], G4, 3, 6).sh([(80, 11), (98, 43), (86, 38), (86, 148), (74, 148), (74, 38), (62, 43)], G1, 4, 1.6)
    t.ln([(80, 22), (80, 146)], 2, G0, 3, 0.6)
    for y in (74, 112):
        t.el(80, y, 15, 15, G4, 4, 4).el(80, y, 11.5, 11.5, G2, 5, 1.2).el(80, y, 6, 6, '#7a4f1a', 5, 0.6)
    n = 12
    a = np.linspace(0, 2 * np.pi, n * 4, endpoint=False)
    r = np.where((np.arange(n * 4) // 2) % 2 == 0, 35, 28)
    t.sh(np.stack([80 + np.cos(a) * r, 162 + np.sin(a) * r], 1), G4, 5, 5).sh(np.stack([80 + np.cos(a) * (r - 4), 162 + np.sin(a) * (r - 4)], 1), G2, 6, 1.4)
    t.el(80, 162, 19, 19, G1, 5, 1.4).el(80, 162, 9, 9, '#2f8f86', 4, 2.4).el(77, 159, 3, 2.6, '#d8fff4', 3, 0.4).volume(0.14)


@rec('objetos/x4_partitura')
def _(t):
    t.sh([(10, 8), (124, 4), (150, 32), (154, 190), (14, 196)], '#a8834e', 3, 5).sh([(15, 13), (121, 9), (146, 35), (149, 186), (19, 191)], '#fff4d6', 4, 1.4, force=1.6)
    t.sh([(121, 9), (123, 36), (146, 35)], '#dcc494', 5, 2.4)
    for y0 in (52, 116):
        for i in range(5):
            t.ln([(28, y0 + i * 9), (136, y0 - 2 + i * 9)], 1.7, '#8a6d48', 3, 0.3)
    n = '#2f2a48'
    for x, y in ((44, 80), (72, 72), (102, 60), (50, 146), (84, 134), (116, 124)):
        t.ln([(x + 7, y), (x + 7, y - 32)], 3, n, 3, 0.8).el(x, y, 9, 6.6, n, 4, 1.4)
    t.sh([(109, 28), (128, 40), (126, 52), (109, 40)], n, 4, 1).sh([(57, 113), (91, 101), (91, 110), (57, 122)], n, 4, 1)
    t.el(46, 178, 13, 13, '#8c1f2a', 4, 3).el(46, 178, 10, 10, '#d8483a', 5, 0.8).star(46, 178, 7.4, G1, 4, 5, 0.45, 0.8).volume(0.1)


@rec('objetos/x5_perola')
def _(t):
    def fan(cy, ry, up, k, col, seed, th):
        a = np.linspace(np.pi, 2 * np.pi, 91) if up else np.linspace(0, np.pi, 91)
        s = 1 + 0.045 * np.abs(np.sin(a * 5.5))
        t.sh(np.concatenate([np.stack([90 + np.cos(a) * 84 * k * s, cy + np.sin(a) * ry * k * s], 1), [(90, cy - (0 if up else 0))]]), col, seed, th)
    fan(78, 74, True, 1, '#8c3a3a', 3, 6), fan(78, 74, True, 0.94, '#ee9a86', 4, 1.4), fan(78, 74, True, 0.72, '#fbd3c2', 5, 1)
    for u in np.linspace(-0.8, 0.8, 7):
        t.ln([(90, 76), (90 + u * 74, 78 - 68 * np.sqrt(max(0, 1 - u * u)) * 0.98)], 2.6, '#c9675a', 3, 0.8)
    t.el(90, 88, 66, 16, '#7a3038', 5, 1).el(90, 92, 60, 13, '#e58f86', 5, 0.8)
    t.el(90, 78, 25, 25, '#b3a2cc', 4, 5).el(90, 78, 23, 23, '#f3ecff', 5, 1).el(86, 74, 17, 17, '#ffffff', 6, 0.5).el(98, 88, 8, 5, '#ffd9ec', 3, 0.3)
    def cup(k, col, seed, th):
        a, b = np.linspace(0, np.pi, 91), np.linspace(np.pi, 0, 40)
        s = 1 + 0.045 * np.abs(np.sin(a * 5.5))
        t.sh(np.concatenate([np.stack([90 + np.cos(a) * 85 * k * s, 86 + np.sin(a) * 68 * k * s], 1), np.stack([90 + np.cos(b) * 85 * k, 86 + np.sin(b) * 15 * k], 1)]), col, seed, th)
    cup(1, '#8c3a3a', 6, 6), cup(0.945, '#e87f6e', 7, 1.4)
    for u in np.linspace(-0.78, 0.78, 6):
        t.ln([(90 + u * 34, 102), (90 + u * 72, 92 + 56 * np.sqrt(max(0, 1 - u * u)))], 3, '#b8483f', 3, 0.9)
    t.shine([(24, 104), (40, 100), (60, 134), (46, 134)], 0.25, 3).volume(0.12)


@rec('objetos/x6_cristal_sinal')
def _(t):
    P = lambda v: t.q(np.array(v, np.float32))
    pal = ['#1b8f7a', '#46d0ac', '#b5f7dd', '#167064']
    for x, y, l, w, a, sd in ((46, 158, 92, 34, -0.36, 4), (92, 158, 104, 34, 0.32, 9), (68, 160, 154, 48, -0.03, 14)):
        p = P((x, y))
        crystal(t.i, p[0], p[1], l * t.k, w * t.k, a, pal, sd)
        d, n = np.array([np.sin(a), -np.cos(a)]), np.array([np.cos(a), np.sin(a)])
        t.m = np.maximum(t.m, poly(P([np.array([x, y]) - n * w / 2, np.array([x, y]) + d * l, np.array([x, y]) + n * w / 2])))
    t.sh([(20, 152), (118, 152), (128, 192), (12, 192)], G4, 5, 6).sh([(24, 156), (114, 156), (122, 187), (18, 187)], G2, 6, 1.4).rc(18, 150, 122, 160, G1, 5, 3, 3)
    t.el(70, 174, 11, 11, '#8c1f2a', 4, 3).el(70, 174, 8, 8, '#ff6a52', 5, 0.8).el(67, 171, 2.6, 2.4, '#ffe0d0', 3, 0.3).dots([(34, 174), (106, 174)], 4).volume(0.08)


@rec('objetos/x7_aurora')
def _(t):
    a, b, c, d, e, f = (80, 4), (134, 58), (122, 140), (82, 196), (32, 146), (24, 60)
    m1, m2, m3 = (78, 62), (92, 122), (62, 128)
    q = np.array([a, b, c, d, e, f], np.float32)
    k = np.array([80, 100])
    t.sh((q - k) * 1.05 + k, '#5a4a86', 3, 6)
    for i, (p, col) in enumerate((((a, b, m1), '#d9fff0'), ((a, m1, f), '#ffffff'), ((f, m1, m3, e), '#c4f3e4'), ((m1, m2, m3), '#fbe9ff'), ((m1, b, m2), '#a8e8f0'), ((b, c, m2), '#c3b2f2'), ((c, d, m2), '#a896e8'), ((m2, d, m3), '#f6bfe0'), ((m3, d, e), '#e79ccc'))):
        t.sh(p, col, 4 + i, 1.8)
    for x, y, r in ((142, 24, 14), (14, 28, 9), (146, 168, 10), (14, 176, 7)):
        t.star(x, y, r, '#fff6c8', 5, 4, 0.3, 1.8)
    t.shine([(40, 60), (64, 26), (60, 56), (44, 96)], 0.5, 3)


@rec('objetos/x8_ficha')
def _(t):
    t.sh([(10, 34), (148, 26), (154, 186), (18, 194)], '#a8834e', 3, 5).sh([(15, 39), (144, 31), (149, 181), (22, 189)], '#fff4d6', 4, 1.4, force=1.6)
    t.sh([(15, 39), (144, 31), (145, 62), (16, 70)], '#2f8f86', 5, 1.2).ln([(28, 56), (92, 52)], 5, '#d8f2e6', 4, 0.6)
    for i in range(4):
        t.ln([(28, 90 + i * 17), (104 - (i % 2) * 14, 86 + i * 17)], 3, '#b39a6c', 3, 0.4)
    t.el(116, 136, 24, 24, '#8c1f2a', 4, 3).el(116, 136, 20, 20, '#d8483a', 5, 0.8).ln([(105, 136), (113, 145), (129, 125)], 6, '#fff4e0', 4, 1.4)
    t.el(84, 174, 6, 6, '#8a6d48', 3, 0.6)
    t.ln([(116, 10), (116, 52), (128, 52), (128, 20), (106, 20), (106, 58)], 3.4, '#8d97a6', 4, 2, True)
    t.volume(0.1)


@rec('teatro/lantejoula_item')
def _(t):
    t.ln([(62, 60), (74, 78), (58, 98), (64, 118)], 3.6, '#c9402f', 3, 1.4, True)
    t.el(60, 56, 53, 53, G4, 3, 5).el(60, 56, 50, 50, G2, 4, 1.4).el(60, 56, 40, 40, G1, 5, 1).el(60, 56, 26, 26, '#ffe59a', 6, 0.8).el(60, 56, 9, 9, '#5a3414', 5, 1)
    for i in range(12):
        a = i * np.pi / 6
        t.ln([(60 + np.cos(a) * 29, 56 + np.sin(a) * 29), (60 + np.cos(a) * 38, 56 + np.sin(a) * 38)], 2.4, G0 if 5 < i < 11 else G3, 3, 0.6)
    t.shine([(18, 50), (30, 26), (54, 14), (40, 32), (26, 58)], 0.55, 3).star(94, 18, 13, '#fffbe0', 5, 4, 0.28, 1.6)


# ------------------------------------------------------------------ signs, targets and mechanisms

@rec('objetos/alvo')
def _(t):
    t.board(72, 120, 88, 218, '#8a5a34', 4, 3, 4)
    for r, c, th in ((78, '#7a1c1c', 6), (74, '#fff6de', 1.4), (57, '#d8483a', 2), (39, '#fff6de', 2), (22, '#2b5f9e', 2), (9, G1, 2)):
        t.el(80, 80, r, r, c, int(r), th)
    t.dots([(80 + np.cos(a) * 66, 80 + np.sin(a) * 66) for a in np.arange(8) * np.pi / 4 + 0.4], 2.6, G1, 1.2)
    t.shine([(20, 74), (34, 42), (62, 20), (44, 46), (30, 82)], 0.3, 4).volume(0.16)


@rec('objetos/marcador', 2)
def _(t):
    t.el(100, 286, 74, 13, '#3a2116', 3, 4).el(100, 285, 60, 8, '#1d0f0a', 4, 0.8)
    t.sh([(66, 286), (68, 220), (64, 140), (67, 62), (100, 28), (133, 62), (136, 140), (132, 220), (134, 286)], '#6d1418', 3, 6)
    t.sh([(70, 284), (72, 220), (68, 140), (71, 64), (100, 34), (129, 64), (132, 140), (128, 220), (130, 284)], '#c9342f', 4, 1.4, grain='papel', force=1.6)
    t.sh([(108, 284), (109, 220), (112, 140), (110, 46), (129, 64), (132, 140), (128, 220), (130, 284)], '#a82628', 5, 0.8)
    for x in (78, 122):
        t.stitch([(x, 282), (x + (1 if x < 100 else -1), 220), (x - (2 if x < 100 else -2), 140), (x, 70)], G1, 2.6, 8, 6, 1.4, True)
    for y in (222, 234):
        t.ln([(71, y), (100, y + 3), (129, y)], 4.4, G2, 4, 1.8, True)
    t.sh([(66, 62), (100, 27), (134, 62), (128, 68), (100, 40), (72, 68)], G2, 5, 3)
    compass(t, 100, 142, 32)
    t.ln([(100, 36), (106, 18), (126, 10), (144, 18)], 4.4, G2, 4, 2, True).el(145, 22, 7, 7, G1, 4, 3)
    for i, d in enumerate((-8, -4, 0, 4, 8)):
        t.ln([(145 + d * 0.5, 27), (145 + d * 1.3, 58 - abs(d))], 4, [G2, G1, G2, G1, G2][i], 4 + i, 1.4)
    t.rc(138, 29, 152, 34, '#c9342f', 4, 2, 1.6)
    t.shine([(74, 90), (82, 86), (84, 120), (80, 200), (75, 200)], 0.2, 3).volume(0.14)


@rec('objetos/saida:post', 2)
def _(t):
    t.ln([(110, 10), (110, 70)], 7, '#7a4f2c', 3, 3, grain='madeira').el(110, 9, 6, 6, G1, 4, 3)
    t.sh([(113, 15), (164, 28), (113, 44)], '#7c1c1c', 4, 3).sh([(114, 18), (155, 28), (114, 40)], '#e04c42', 5, 1)
    t.board(97, 92, 123, 316, '#8a5a34', 5, 3, 5)
    q = np.array([(16, 52), (166, 50), (208, 92), (166, 134), (16, 132), (33, 92)])
    k = np.array([108, 92])
    t.sh(q, '#6d4326', 3, 6, grain='madeira', force=1.7).sh((q - k) * [0.95, 0.88] + k, '#dfac69', 5, 1.6, grain='madeira', force=1.7)
    for y in (72, 112):
        t.ln([(36, y), (160, y)], 1.8, '#a8763e', 3, 0.5)
    t.sh([(76, 84), (126, 84), (126, 68), (168, 92), (126, 116), (126, 100), (76, 100)], '#8c2f22', 4, 2.6).sh([(80, 87), (129, 87), (129, 75), (159, 92), (129, 109), (129, 97), (80, 97)], '#d8483a', 5, 0.8)
    compass(t, 54, 92, 17)
    t.dots([(34, 60), (156, 59), (34, 124), (156, 125)], 3.2, '#8d97a6', 1.8)
    r = np.random.default_rng(5)
    t.leaf(np.stack([r.uniform(72, 148, 46), np.full(46, 317.0)], 1), r.uniform(14, 30, 46), -np.pi / 2 + r.normal(0, 0.45, 46), 5, LEAF[1:], 5)
    for x, y, c in ((80, 304, '#f2b632'), (92, 309, '#fff3da'), (140, 306, '#e5533d')):
        for a in np.arange(5) * 2 * np.pi / 5:
            t.el(x + np.cos(a) * 4, y + np.sin(a) * 4, 3.2, 3.2, c, 3, 1)
        t.el(x, y, 2.4, 2.4, G2 if c != '#f2b632' else '#c9642a', 3, 0.8)
    t.volume(0.12)


@rec('objetos/saida:fechada', 2)
def _(t):
    for (a, b, c, d), sd in ((((10, 60), (196, 126), (190, 142), (4, 76)), 4), (((14, 124), (196, 56), (203, 72), (20, 140)), 7)):
        A, B, C, D = [np.array(v, np.float32) for v in (a, b, c, d)]
        t.sh([A, B, C, D], '#7c1c1c', sd, 4).sh([A + 1.5, B + [-1, 2], C - 1.5, D + [1, -2]], '#e04c42', sd, 1)
        for u in np.arange(0.06, 0.96, 0.13):
            t.sh([A + (B - A) * u, A + (B - A) * (u + 0.055), D + (C - D) * (u + 0.02), D + (C - D) * (u - 0.035)], '#fff2d6', 4, 0.8)
    t.ln([(91, 152), (91, 134), (110, 122), (129, 134), (129, 152)], 9, '#5a6470', 3, 3, True).ln([(91, 152), (91, 134), (110, 122), (129, 134), (129, 152)], 4.4, '#c3ccd6', 4, 1, True)
    t.rc(80, 148, 140, 196, G4, 5, 9, 6).rc(84, 152, 136, 192, G1, 6, 6, 1.6).rc(88, 155, 132, 158, G0, 5, 1, 0.5)
    t.el(110, 167, 7, 7, '#3a2218', 4, 0.9).sh([(106.5, 170), (113.5, 170), (116, 185), (104, 185)], '#3a2218', 4, 0.7).dots([(90, 186), (130, 186), (90, 163), (130, 163)], 2.4, G0, 1)


@rec('objetos/seta_chao', 1.8)
def _(t):
    for i, (x, c, d) in enumerate(((8, '#fff3d2', '#b89a62'), (92, '#f8cd5a', '#a8701f'), (176, '#f07a45', '#93331c'))):
        q = np.array([(x, 10), (x + 42, 10), (x + 78, 70), (x + 42, 130), (x, 130), (x + 34, 70)], np.float32)
        k = q.mean(0)
        t.sh(q, d, 3 + i, 6).sh((q - k) * [0.86, 0.89] + k, c, 4 + i, 1.4)
        t.stitch([(x + 13, 19), (x + 38, 19), (x + 67, 70), (x + 38, 121), (x + 13, 121)], '#ffffff' if i else '#c9a86a', 2.4, 8, 6, 0.8)


@rec('objetos/escada', 1.5)
def _(t):
    for i, (x0, y0, c, d) in enumerate(((6, 272, '#27437e', '#152650'), (96, 186, '#b8372f', '#6d1418'), (192, 102, '#d89a34', '#7a4f1a'), (282, 16, '#2f8570', '#144a3e'))):
        y1 = y0 + 86
        t.rc(x0, y0, 416, y1, d, 3 + i, 8, 7).rc(x0 + 5, y0 + 5, 412, y0 + 20, c, 4 + i, 5, 1.6).rc(x0 + 5, y1 - 20, 412, y1 - 4, c, 5 + i, 5, 1.6)
        t.rc(x0 + 13, y0 + 17, 408, y1 - 17, CREAM[1], 6, 2, 0.8, force=1.6)
        for j in range(6):
            t.ln([(x0 + 16, y0 + 24 + j * 8), (406, y0 + 23 + j * 8)], 1.4, CREAM[3], 3, 0.3)
        t.rc(x0, y0, x0 + 22, y1, c, 6, 9, 4).rc(x0 + 2, y0 + 16, x0 + 20, y0 + 23, G1, 4, 1, 1.4).rc(x0 + 2, y1 - 23, x0 + 20, y1 - 16, G1, 4, 1, 1.4)
        t.sh([(388, y0 + 60), (400, y0 + 60), (400, y1 + 10), (394, y1 + 3), (388, y1 + 10)], '#d8483a' if i != 1 else '#2f8f86', 5, 2)
    t.volume(0.12)


@rec('objetos/placa_pressao:base', 2)
def _(t):
    t.el(110, 110, 103, 103, '#4a2c1c', 3, 5, grain='madeira').el(110, 110, 98, 98, '#8a5a34', 4, 1.6, grain='madeira', force=1.6)
    t.dots([(110 + np.cos(a) * 91, 110 + np.sin(a) * 91) for a in np.arange(12) * np.pi / 6 + 0.26], 3.4, G1, 1.6)
    t.el(110, 110, 84, 84, '#24130c', 5, 0.6)


def button(t, up):
    k = 1.0 if up else 0.80
    c = lambda h: hexa(rgb(h) * k)
    t.el(110, 110, 80, 80, c(G4), 3, 6 if up else 1.6).el(110, 110, 76, 76, c(G1), 4, 1.6).el(110, 110, 65, 65, c(G3), 5, 0.6).el(110, 110, 62, 62, c(G2), 6, 1.4)
    for i in range(24):
        a = i * np.pi / 12
        t.ln([(110 + np.cos(a) * 67, 110 + np.sin(a) * 67), (110 + np.cos(a) * 73.5, 110 + np.sin(a) * 73.5)], 2.2, c(G3), 3, 0.4)
    if up:
        t.shine([(44, 100), (60, 62), (98, 42), (72, 70), (54, 112)], 0.4, 5)
    else:
        t.star(110, 110, 58, '#fff3b0', 5, 8, 0.72, 1)


R['objetos/placa_pressao:up'] = (2, lambda t: button(t, True))
R['objetos/placa_pressao:down'] = (2, lambda t: button(t, False))


def floor_arrow(t, a, c, d):
    q = np.array([(0, -58), (36, -8), (15, -8), (15, 50), (-15, 50), (-15, -8), (-36, -8)], np.float32)
    m = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    k = np.array([0, -8])
    t.sh(q @ m.T + 110, d, 3, 4.4).sh(((q - k) * [0.82, 0.88] + k) @ m.T + 110, c, 4, 1.2)


for n, a, c, d in (('n', 0, '#e5533d', '#7c1c1c'), ('e', np.pi / 2, '#3a6cb4', '#152650'), ('s', np.pi, '#3a6cb4', '#152650'), ('w', -np.pi / 2, '#3a6cb4', '#152650')):
    R[f'objetos/placa_pressao:arrow_{n}'] = (2, lambda t, a=a, c=c, d=d: floor_arrow(t, a, c, d))


@rec('objetos/ponte', 1.25)
def _(t):
    r = np.random.default_rng(4)
    t.rc(6, 40, 634, 62, '#5a3a24', 3, 4, 4, grain='madeira').rc(6, 338, 634, 360, '#5a3a24', 3, 4, 4, grain='madeira')
    x, i = 4, 0
    while x < 632:
        w = min(r.uniform(44, 56), 636 - x)
        a, b = r.uniform(16, 26), r.uniform(374, 385)
        t.board(x + 1.5, a, x + w - 1.5, b, ['#c48c4f', '#d6a062', '#b67b42', '#cb9455'][i % 4], 5 + i, 3, 4)
        t.dots([(x + w / 2, 51), (x + w / 2, 349)], 3.6, '#8d97a6', 1.8)
        x, i = x + w, i + 1
    for y in (26, 374):
        X = np.linspace(2, 638, 40)
        t.ln(np.stack([X, y + 3 * np.sin(X / 34)], 1), 9, '#e2cf9e', 4, 4)
        for x in np.arange(12, 636, 17):
            t.ln([(x - 3, y - 4 + 3 * np.sin(x / 34)), (x + 3, y + 4 + 3 * np.sin(x / 34))], 2, '#a88d58', 3, 0.4)
    for x in (16, 624):
        for y in (24, 376):
            t.el(x, y, 15, 15, '#5a3a24', 4, 6, grain='madeira').el(x, y, 11, 11, '#b67b42', 5, 1.2, grain='madeira').el(x, y, 5, 5, '#8a5a34', 5, 0.6)


@rec('objetos/rasgo', 1.25)
def _(t):
    """A hole torn in the page: curled layers of paper around it and, below, the dark under the book with a few stars of dust."""
    r = np.random.default_rng(9)
    n = 58
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    j = r.uniform(-1, 1, n)
    e = lambda k, amp, s: np.stack([320 + np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.72 * (314 * k + (j * amp + r.uniform(-s, s, n))), 200 + np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.72 * (194 * k + (j * amp + r.uniform(-s, s, n)))], 1)
    t.sh(e(0.97, 6, 5), '#fff8e6', 3, 6, force=1.6).sh(e(0.90, 9, 5), '#e9d7ac', 4, 2.4, force=1.6).sh(e(0.835, 11, 5), '#c4a36c', 5, 2).sh(e(0.775, 12, 4), '#7d5c3c', 6, 1.4)
    q = e(0.72, 13, 3)
    t.sh(q, '#241d3a', 7, 0.6, force=0.8)
    for k, c in ((0.80, '#1b1733'), (0.58, '#14122a'), (0.34, '#0f0e22')):
        t.sh((q - [320, 200]) * k + [326, 208], c, 8, 0.6, edge=0.1, force=0.6)
    for x, y, R_ in ((196, 150, 9), (430, 246, 11), (318, 118, 6), (260, 262, 7), (470, 150, 7), (366, 200, 5)):
        t.star(x, y, R_, '#ffe9a6', 4, 4, 0.28, 0.6)
    for i in (4, 13, 21, 34, 44, 52):                                       # curled strips on the edge
        p = e(0.80, 10, 0)[i]
        d = (np.array([320, 200]) - p) / np.hypot(*(np.array([320, 200]) - p))
        m = np.array([-d[1], d[0]])
        t.sh([p - m * 15 - d * 6, p + m * 15 - d * 6, p + m * 5 + d * 32, p + d * 26 - m * 3], '#f3e4c0', i, 4)


@rec('teatro/luz_holofote', 1.1)
def _(t):
    a = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    for k, c, th in ((1.0, '#ffe08a', 2.4), (0.88, '#fff0b8', 1.6), (0.66, '#fffbe2', 1.2)):
        r = 190 * k * (1 + 0.03 * np.where(np.arange(72) % 2 == 0, 1, -1))
        t.sh(np.stack([200 + np.cos(a) * r, 200 + np.sin(a) * r], 1), c, 4, th, edge=0.3)


@rec('deserto/inscricao:shown', 1.6)
def _(t):
    t.el(110, 110, 102, 102, '#8a6a36', 3, 4, grain='pedra').el(110, 110, 97, 97, '#e3bf83', 4, 1.4, grain='pedra', force=1.6)
    t.el(110, 110, 88, 88, '#1b7f7c', 5, 1).el(110, 110, 82, 82, '#ecd0a0', 6, 0.8, grain='pedra', force=1.6)
    for i in range(12):
        x, y = 110 + np.sin(i * np.pi / 6) * 71, 110 - np.cos(i * np.pi / 6) * 71
        if i % 3 == 0:
            t.star(x, y, 11, '#1f9a94', 4, 4, 0.4, 1.4)
        else:
            t.el(x, y, 4.2, 4.2, '#2a9d9a', 3, 1)
    t.ln([(110, 116), (110, 54)], 13, '#125a58', 4, 3).ln([(110, 112), (152, 132)], 13, '#125a58', 4, 3).ln([(110, 114), (110, 58)], 7, '#48d2c4', 5, 1).ln([(112, 112), (148, 130)], 7, '#48d2c4', 5, 1)
    t.sh([(96, 62), (110, 42), (124, 62)], '#125a58', 5, 2.4).sh([(101, 60), (110, 47), (119, 60)], '#48d2c4', 5, 0.8).el(110, 112, 11, 11, G2, 4, 3).el(110, 112, 6, 6, '#fff0c0', 4, 0.8)


@rec('deserto/inscricao:hidden', 1.6)
def _(t):
    t.ln([(62, 112), (80, 98), (110, 93), (140, 98), (158, 112)], 7, '#c08f4a', 3, 0.8, True, shadow=0.1).ln([(110, 68), (110, 152)], 7, '#c08f4a', 3, 0.8, shadow=0.1)
    for a in (0.6, 1.6, 2.6, 3.8, 5.2):
        t.el(110 + np.cos(a) * 88, 110 + np.sin(a) * 88, 4, 3, '#c08f4a', 3, 0.6, shadow=0.1)


# ------------------------------------------------------------------ set pieces

LEFTP = [(74, 382), (76, 150), (110, 134), (170, 122), (240, 128), (296, 146), (330, 172), (330, 362), (290, 342), (230, 330), (160, 334), (110, 350)]
HOLE_L = [(120, 200), (150, 186), (170, 210), (200, 196), (230, 222), (214, 260), (240, 290), (196, 300), (170, 280), (140, 300), (118, 270), (130, 240)]
HOLE_R = [(400, 210), (430, 190), (460, 214), (500, 200), (540, 230), (520, 270), (548, 300), (500, 316), (470, 290), (430, 310), (410, 280), (420, 246)]
flipx = lambda q: [(660 - x, y) for x, y in q]
SAND = ['#e2cda0', '#d6bd8c', '#ecdab2', '#cfb381', '#dcc697']


@rec('vila/monumento:base', 1.5)
def _(t):
    t.stones(108, 590, 552, 618, ['#c9ae7c', '#bfa270', '#d4bc8c'], 4, 28, 60).stones(134, 562, 526, 592, SAND, 6, 30, 54)
    t.sh([(196, 564), (464, 564), (446, 408), (214, 408)], '#8f7a58', 3, 6, grain='pedra')
    for j in range(5):
        y0, y1 = 410 + j * 30.6, 410 + (j + 1) * 30.6
        w0, w1 = 116 + (y0 - 408) * 0.115, 116 + (y1 - 408) * 0.115
        n, o = (5, 0) if j % 2 else (4, 0)
        for i in range(n):
            a, b = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
            t.sh([(330 + a * w0 + 1, y0 + 1), (330 + b * w0 - 1, y0 + 1), (330 + b * w1 - 1, y1 - 1), (330 + a * w1 + 1, y1 - 1)], SAND[(i * 2 + j) % 5], i + j * 5, 2, grain='pedra', force=1.5)
    for x in (206, 454):
        d = 1 if x < 330 else -1
        t.sh([(x - 14, 562), (x + 14, 562), (x + 11 + d * 7, 410), (x - 11 + d * 7, 410)], '#f0dfb8', 5, 5, grain='pedra', force=1.4)
        for o in (-5, 0, 5):
            t.ln([(x + o, 556), (x + o + d * 7, 416)], 2, '#bfa270', 3, 0.5)
        t.rc(x - 19, 548, x + 19, 566, G2, 5, 3, 3)
    t.stones(176, 382, 484, 412, SAND, 8, 28, 50).rc(168, 376, 492, 388, G2, 5, 4, 4).rc(174, 378, 486, 381, G0, 5, 1, 0.5)
    t.sh([(244, 430), (416, 430), (408, 452), (416, 474), (244, 474), (252, 452)], '#7c1c1c', 4, 4).sh([(250, 434), (410, 434), (403, 452), (410, 470), (250, 470), (257, 452)], '#d8483a', 5, 1).stitch([(262, 440), (398, 440)], G1, 2, 7, 5).stitch([(262, 464), (398, 464)], G1, 2, 7, 5)
    t.star(330, 452, 13, G1, 5, 5, 0.45, 1.6)
    compass(t, 330, 520, 35)
    b = [(50, 388), (190, 352), (330, 328), (470, 352), (610, 388), (612, 416), (470, 380), (330, 356), (190, 380), (48, 416)]
    t.sh(b, '#4a1218', 3, 7).sh([(56, 392), (190, 357), (330, 334), (470, 357), (604, 392), (605, 408), (470, 373), (330, 349), (190, 373), (55, 408)], '#a8262c', 4, 1.6, force=1.6)
    t.stitch([(62, 402), (190, 366), (330, 342), (470, 366), (598, 402)], G1, 2.6, 9, 7, 1.2, True)
    for x, d in ((56, 1), (604, -1)):
        t.sh([(x - d * 6, 386), (x + d * 26, 380), (x + d * 22, 402), (x - d * 8, 418)], G2, 5, 3)
    r = np.random.default_rng(4)
    for c in (130, 530):
        t.leaf(np.stack([c + r.normal(0, 30, 60), np.full(60, 618.0)], 1), r.uniform(20, 44, 60), -np.pi / 2 + r.normal(0, 0.55, 60), 8, LEAF, int(c))
        for i in range(9):
            x, y, col = c + r.uniform(-36, 36), r.uniform(584, 612), ['#e5533d', '#f2b632', '#fff3da', '#e86f9a'][i % 4]
            for a in np.arange(5) * 2 * np.pi / 5:
                t.el(x + np.cos(a) * 6, y + np.sin(a) * 6, 5, 5, col, i, 1.6)
            t.el(x, y, 3.6, 3.6, G1 if i % 4 != 1 else '#c9642a', 3, 1)
    t.volume(0.1)


@rec('vila/monumento:pages_torn', 1.5)
def _(t):
    for f in (lambda q: q, flipx):
        for j in range(3):
            t.sh(f([(x - 6 + j * 2, y + 7 - j * 2.4) for x, y in LEFTP]), ['#b8976a', '#e9d9b2', '#c9ae7a'][j], 3 + j, 3 if j == 0 else 1)
        t.sh(f(LEFTP), '#fbf0d4', 6, 2, force=1.7)
        for u in np.linspace(0.12, 0.88, 6):
            t.ln(f([(76 + 254 * u, 150 - 24 * np.sin(np.pi * u) + 12 * u), (76 + 254 * u, 376 - 50 * np.sin(np.pi * u ** 0.9) + 8 * u)]), 1.3, '#c9dbe0', 3, 0.3)
        for v in np.linspace(0.12, 0.88, 5):
            t.ln(f([(82, 160 + 218 * v), (140, 134 + 208 * v), (230, 130 + 200 * v), (324, 172 + 188 * v)]), 1.3, '#c9dbe0', 3, 0.3, True)
        t.stitch(f([(88, 362), (88, 158), (170, 134), (240, 139), (318, 176)]), '#d9a441', 2.2, 9, 7, 0.8)
        t.soft(f([(290, 150), (330, 172), (330, 362), (296, 342)]), '#8a6a3e', 0.42, 16, False)
    for h in (HOLE_L, HOLE_R):
        c = np.mean(h, 0)
        t.sh(h, '#ffffff', 5, 2.4, force=1.6).sh((np.array(h) - c) * 0.93 + c, '#d9c69a', 6, 0.6).sh((np.array(h) - c) * 0.86 + c + 1.5, '#e8dcbc', 7, 0.5, force=1.7)
        t.stitch(np.concatenate([h, h[:1]]), '#c9402f', 2, 6, 6, 0.7)
    t.ln([(330, 170), (330, 362)], 5, '#a8834e', 3, 1.2)


def island(t, h, col, dark, seed=5):
    c = np.mean(h, 0)
    t.sh(h, dark, seed, 3.4).sh((np.array(h) - c) * 0.93 + c, col, seed + 1, 1.4, force=1.6)


@rec('vila/monumento:page_vila', 1.5)
def _(t):
    island(t, HOLE_L, '#cfe3a8', '#6f8f4a')
    t.sh([(124, 270), (150, 258), (178, 270), (206, 262), (232, 284), (196, 296), (170, 278), (142, 296)], '#6fb8cc', 5, 1.2, True)
    for x, y, c in ((146, 236, '#fff3da'), (172, 246, '#ffe2b0'), (198, 238, '#fff3da')):
        t.rc(x - 11, y - 14, x + 11, y + 8, c, 5, 1, 2).sh([(x - 15, y - 13), (x, y - 28), (x + 15, y - 13)], '#d8583a', 6, 2.2).rc(x - 3, y - 4, x + 3, y + 8, '#7a4f2c', 4, 1, 0.6)
    t.rc(166, 208, 180, 232, '#f0dfb8', 5, 1, 2).sh([(162, 209), (173, 192), (184, 209)], '#3a6cb4', 6, 2)
    t.el(214, 226, 8, 9, '#4f8f4a', 5, 2).el(134, 216, 7, 8, '#4f8f4a', 5, 2)


@rec('vila/monumento:page_bosque', 1.5)
def _(t):
    island(t, HOLE_R, '#a9cf86', '#3f6a3a')
    t.ln([(420, 300), (452, 282), (486, 294), (526, 276)], 7, '#d6b37c', 4, 1.4, True)
    for i, (x, y, r) in enumerate(((436, 230, 15), (466, 222, 17), (500, 236, 16), (522, 256, 12), (450, 258, 12))):
        t.rc(x - 3, y, x + 3, y + r + 8, '#7a4f2c', 4, 1, 1.4)
        t.blobs([(x, y - 2, r), (x - r * 0.7, y + 4, r * 0.65), (x + r * 0.7, y + 4, r * 0.65)], ['#2f6d48', '#4f9a55', '#3f8550'][i % 3], 4 + i, 3)
    t.rc(476, 262, 488, 278, G2, 4, 2, 2).rc(478.5, 264, 485.5, 275, '#fff3a8', 4, 1, 0.5)


@rec('vila/monumento:page_deserto', 1.5)
def _(t):
    t.sh([(84, 334), (80, 302), (112, 292), (150, 298), (184, 312), (186, 340), (150, 330), (116, 330)], '#a8763e', 5, 3, True).sh([(88, 330), (85, 306), (112, 297), (150, 302), (179, 315), (181, 334), (150, 325), (116, 325)], '#f3d79a', 6, 1.2, True)
    t.sh([(98, 324), (122, 294), (146, 322)], '#d99a4a', 5, 2).sh([(122, 294), (146, 322), (124, 324)], '#b87a35', 6, 0.7)
    t.star(164, 305, 11, '#f2a53a', 5, 8, 0.62, 1.4).el(164, 305, 5.6, 5.6, '#ffe08a', 4, 0.8)


@rec('vila/monumento:page_cidade', 1.5)
def _(t):
    t.sh([(472, 334), (476, 304), (510, 296), (550, 298), (578, 308), (576, 338), (544, 328), (508, 326)], '#4f7fb0', 5, 3, True).sh([(477, 329), (481, 308), (510, 300), (550, 302), (573, 311), (571, 332), (544, 323), (508, 321)], '#cfe6f5', 6, 1.2, True)
    for x, y, k in ((502, 317, 1), (546, 316, 0.9)):
        t.sh([(x - 17 * k, y), (x + 17 * k, y), (x, y + 10 * k)], '#b98d55', 5, 1.6).rc(x - 8 * k, y - 11 * k, x + 7 * k, y, '#fff3da', 4, 1, 1.4).sh([(x - 11 * k, y - 10 * k), (x, y - 20 * k), (x + 10 * k, y - 10 * k)], '#d8583a', 5, 1.4)
    t.sh([(524, 300), (531, 308), (524, 320), (517, 308)], '#f7c74e', 4, 1.6)


@rec('vila/monumento:page_teatro', 1.5)
def _(t):
    t.sh([(92, 196), (90, 156), (120, 145), (150, 145), (180, 152), (182, 190), (150, 183), (120, 185)], '#4a1218', 5, 3).sh([(97, 189), (95, 160), (121, 150), (150, 150), (175, 156), (177, 184), (150, 178), (121, 179)], '#2f2348', 6, 1)
    for d in (0, 1):
        x = (lambda v: v) if d == 0 else (lambda v: 272 - v)
        t.sh([(x(96), 158), (x(112), 153), (x(108), 172), (x(114), 182), (x(97), 187)], '#c9342f', 5, 1.8)
    moon(t.i, *t.q((132, 166)), 11 * t.k, rgb('#ffe9a6'), 4)
    t.star(150, 160, 5, '#fff3c0', 4, 4, 0.3, 0.8)


@rec('vila/monumento:page_arquipelago', 1.5)
def _(t):
    t.sh([(480, 152), (510, 145), (548, 145), (574, 156), (572, 197), (546, 187), (510, 186), (482, 193)], '#17345e', 5, 3).sh([(485, 156), (511, 150), (547, 150), (569, 160), (567, 190), (546, 182), (510, 181), (487, 187)], '#2f7fa8', 6, 1)
    for x, y, w in ((510, 172, 17), (550, 168, 14)):
        t.sh([(x - w, y), (x - w * 0.5, y - 8), (x + w * 0.5, y - 8), (x + w, y), (x, y + 4)], '#f3dca6', 5, 1.4, True).ln([(x, y - 6), (x + 2, y - 18)], 2.4, '#7a4f2c', 3, 0.8)
        t.leaf([(x + 2, y - 18)] * 5, 9, np.array([-3.0, -2.4, -1.5, -0.7, -0.1]), 4, ['#3f9a5c', '#5cb76a'], 4)
    t.ln([(490, 182), (505, 178), (520, 182), (535, 178), (560, 182)], 2, '#bfe9ee', 3, 0.5, True)


@rec('vila/monumento:page_ferrovia', 1.5)
def _(t):
    t.ln([(98, 314), (150, 303), (220, 303), (302, 320)], 9, '#6d4a34', 4, 1.6, True)
    for u in np.linspace(0.04, 0.96, 12):
        x = 98 + 204 * u
        y = 314 - 22 * np.sin(np.pi * u) * 0.62 + 6 * u
        t.ln([(x - 2, y - 7), (x + 2, y + 7)], 3, '#a87b4c', 3, 0.7)
    t.ln([(98, 311), (150, 300), (220, 300), (302, 317)], 2.2, '#c9d2dc', 3, 0.7, True)
    for x, w, c in ((178, 30, '#2f8f86'), (212, 30, '#3a6cb4')):
        t.rc(x, 280, x + w, 299, c, 5, 3, 2.4).rc(x + 4, 284, x + 11, 291, '#ffe08a', 4, 1, 0.5).rc(x + 17, 284, x + 24, 291, '#ffe08a', 4, 1, 0.5)
    t.rc(246, 283, 274, 301, '#c9342f', 5, 3, 2.4).rc(244, 270, 258, 290, '#8c1f2a', 5, 2, 2.2).rc(264, 272, 270, 284, '#33283c', 5, 1, 1.6)
    t.dots([(x, 302) for x in (186, 200, 220, 234, 252, 268)], 3.8, G1, 1.4)


@rec('vila/monumento:page_espelhos', 1.5)
def _(t):
    t.sh([(366, 322), (400, 286), (430, 252), (452, 276), (470, 290), (510, 242), (540, 284), (570, 322)], '#4a4a94', 5, 3).sh([(374, 319), (430, 257), (468, 295), (510, 248), (561, 319)], '#a9b4ec', 6, 1)
    t.sh([(430, 257), (452, 280), (438, 319), (404, 319)], '#7f8bd8', 6, 0.8).sh([(510, 248), (534, 281), (522, 319), (486, 319)], '#7f8bd8', 6, 0.8)
    t.sh([(430, 254), (446, 272), (436, 270), (430, 279), (420, 270), (413, 272)], '#ffffff', 5, 1.4).sh([(510, 244), (527, 266), (516, 262), (508, 272), (500, 262), (493, 265)], '#ffffff', 5, 1.4)
    p = t.q((476, 320))
    cluster(t.i, p[0], p[1], 0.36 * t.k, ICE, 5, 5)


@rec('vila/monumento:page_arquivo', 1.5)
def _(t):
    t.ln([(330, 168), (330, 362)], 9, '#a8701f', 3, 2.4).ln([(330, 168), (330, 362)], 5, G1, 4, 1)
    for i in range(7):
        t.ln([(314, 186 + i * 25), (346, 198 + i * 25)], 4, G2, 4, 1.6)
    t.star(330, 154, 46, G4, 5, 5, 0.46, 5).star(330, 154, 41, G1, 6, 5, 0.46, 1.4).el(330, 154, 10, 10, '#fffbe8', 4, 1.8)
    t.shine([(312, 140), (326, 122), (324, 142), (314, 152)], 0.5, 3)


@rec('vila/mapa_mundo', 1.6)
def _(t):
    for p in ([(74, 250), (40, 378)], [(346, 250), (380, 378)], [(210, 250), (210, 372)]):
        t.ln(p, 14, '#5a3a24', 3, 5, grain='madeira').ln(p, 8, '#a8713c', 4, 1.2, grain='madeira')
    t.ln([(56, 318), (364, 318)], 8, '#8a5a34', 4, 3, grain='madeira')
    t.rc(10, 8, 410, 280, '#4a2c1c', 3, 10, 7)
    for a in ((14, 12, 406, 30), (14, 258, 406, 276), (14, 12, 32, 276), (388, 12, 406, 276)):
        t.board(*a, '#b67b42', int(sum(a)) % 50, 3, 3)
    t.rc(32, 30, 388, 258, G2, 5, 3, 1.6).rc(37, 35, 383, 253, '#8fcad6', 6, 2, 0.8, force=1.4)
    for y in (60, 96, 214, 240):
        for x in range(50, 380, 44):
            t.ln([(x, y), (x + 8, y - 3), (x + 16, y)], 1.8, '#d9f2f4', 3, 0.4, True)
    land = np.array([(62, 226), (50, 176), (74, 132), (120, 112), (150, 70), (210, 54), (270, 60), (306, 92), (352, 116), (362, 164), (344, 208), (290, 230), (210, 244), (130, 246)])
    c = land.mean(0)
    t.sh(land, '#8a6a3e', 3, 4, True).sh((land - c) * 0.965 + c, '#dcecb4', 4, 1.2, True, force=1.6)
    t.sh([(128, 236), (122, 196), (160, 178), (196, 200), (190, 236)], '#f6dc9c', 5, 1, True).sh([(66, 172), (82, 124), (138, 118), (150, 154), (110, 172)], '#8fc076', 5, 1, True).sh([(238, 112), (250, 72), (292, 80), (310, 110), (280, 124)], '#dfe6fb', 5, 1, True)
    for q in ([(212, 150), (164, 146), (118, 142)], [(212, 150), (192, 192), (160, 212)], [(212, 150), (258, 144), (312, 126)], [(212, 150), (258, 186), (318, 196)], [(212, 150), (212, 112), (212, 78)], [(212, 150), (160, 172), (98, 190)], [(212, 78), (250, 80), (270, 92)]):
        t.stitch(q, '#c9402f', 2.4, 6, 5, 0.9, True)
    for x, y, r in ((92, 144, 13), (112, 130, 15), (130, 146, 12)):
        t.rc(x - 2, y, x + 2, y + r + 4, '#7a4f2c', 4, 1, 1).blobs([(x, y, r), (x - r * 0.6, y + 4, r * 0.6), (x + r * 0.6, y + 4, r * 0.6)], ['#3f8550', '#2f6d48'][int(x) % 2], int(x), 2.6)
    t.sh([(134, 226), (158, 190), (184, 226)], '#c98538', 5, 2.6).sh([(158, 190), (184, 226), (160, 226)], '#a8662a', 6, 0.7)
    t.rc(196, 136, 228, 162, '#fff3da', 5, 1, 2.6).sh([(190, 138), (212, 116), (234, 138)], '#d8583a', 6, 2.6).rc(207, 147, 217, 162, '#7a4f2c', 4, 1, 0.8)
    t.sh([(312, 92), (328, 112), (312, 138), (296, 112)], '#d8483a', 5, 2.4).sh([(312, 92), (328, 112), (312, 112)], '#f7c74e', 5, 0.8).ln([(312, 138), (318, 148), (310, 154)], 1.8, '#7a4f2c', 3, 0.7, True)
    t.sh([(82, 178), (112, 178), (112, 200), (97, 212), (82, 200)], '#7c1c3a', 5, 2.6, True).el(91, 190, 2.4, 3, '#fff3da', 3, 0.4).el(103, 190, 2.4, 3, '#fff3da', 3, 0.4).ln([(90, 199), (97, 203), (104, 199)], 2, '#fff3da', 3, 0.4, True)
    t.el(322, 204, 15, 9, '#f3dca6', 5, 2).el(346, 188, 9, 6, '#f3dca6', 5, 2).rc(319, 182, 326, 202, '#fff6de', 5, 1, 1.6).sh([(317, 183), (322.5, 174), (328, 183)], '#d8483a', 5, 1.2)
    t.ln([(236, 222), (296, 218)], 5, '#6d4a34', 4, 1).rc(248, 206, 264, 218, '#2f8f86', 5, 2, 1.8).rc(267, 205, 284, 217, '#c9342f', 5, 2, 1.8).dots([(252, 220), (261, 220), (271, 219), (280, 219)], 2.4, G1, 0.8)
    t.sh([(244, 114), (270, 72), (298, 114)], '#7f8bd8', 5, 2.4).sh([(270, 72), (282, 90), (274, 88), (268, 95), (259, 90)], '#ffffff', 5, 0.9)
    t.rc(196, 58, 228, 84, '#7a3a5a', 5, 2, 2.6)
    for i, c_ in enumerate(('#d8483a', G1, '#3a6cb4', '#5cb76a')):
        t.rc(199 + i * 6.8, 62, 204.5 + i * 6.8, 80, c_, 4, 1, 1)
    compass(t, 352, 66, 24)
    t.volume(0.08)


def gate(t, main, dark, light, door, trim, glow):
    """The two sealed doors of the village: an ogival portal with its columns and the sun compass."""
    f = lambda w, h, p=0.36, b=470: np.asarray(arch(220, b, w, h, p))
    t.rc(14, 450, 426, 476, dark, 3, 4, 6, grain='pedra').rc(20, 444, 420, 458, light, 4, 4, 3, grain='pedra')
    t.sh(f(356, 462), dark, 3, 7, grain='pedra').sh(f(340, 450), main, 4, 1.8, grain='pedra', force=1.4)
    for i in range(15):                                                    # voussoirs around the arch
        a = np.pi * (i + 0.5) / 15
        p = lambda R_: np.array([220 + np.cos(a) * R_, 214 - np.sin(a) * R_ * 1.2])
        t.ln([p(132), p(166)], 2.4, dark, 3, 0.6)
    t.stitch(f(322, 436)[2:-2], G1, 3, 10, 7, 1.4)
    t.sh(f(262, 396), G4, 5, 5).sh(f(252, 388), G1, 6, 1.6).sh(f(236, 376), dark, 7, 1)
    d = f(228, 370)
    t.sh(d, door, 8, 1, grain='madeira', force=1.7)
    for x in (144, 182, 258, 296):
        t.ln([(x, 460), (x, 190 if 170 < x < 270 else 232)], 2.4, tone(door, 0.6), 3, 0.6)
    t.ln([(220, 460), (220, 104)], 5, G2, 4, 1.8)
    for y in (338, 420):
        for a, b in ((110, 214), (226, 330)):
            t.rc(a, y - 8, b, y + 8, G4, 5, 3, 3).rc(a + 2, y - 5.5, b - 2, y + 5.5, G2, 6, 2, 0.8).dots([(a + 12 + k * 20, y) for k in range(5)], 3, G0, 1.2)
    t.el(220, 232, 80, 80, G4, 4, 6).el(220, 232, 75, 75, G1, 5, 1.6).el(220, 232, 63, 63, tone(door, 0.7), 6, 0.8).el(220, 232, 60, 60, door, 7, 0.8)
    t.star(220, 232, 46, G2, 5, 4, 0.4, 2, np.pi / 4).star(220, 232, 64, glow, 6, 4, 0.3, 2.6).star(220, 232, 42, '#fffbe8', 6, 4, 0.26, 1)
    t.el(220, 232, 14, 14, G1, 5, 3).el(216, 228, 5, 4, '#ffffff', 3, 0.4)
    for x in (206, 234):
        t.el(x, 372, 9, 9, G4, 4, 3).el(x, 372, 6, 6, G1, 5, 0.8)
    for x in (70, 370):
        t.rc(x - 25, 206, x + 25, 452, dark, 4, 4, 6, grain='pedra').rc(x - 20, 210, x + 20, 448, light, 5, 3, 1.4, grain='pedra', force=1.4)
        for o in (-11, 0, 11):
            t.ln([(x + o, 226), (x + o, 434)], 2.6, main, 3, 0.7)
        for y in (262, 330, 398):
            t.sh([(x, y - 21), (x + 13, y), (x, y + 21), (x - 13, y)], G4, 5, 3).sh([(x, y - 16), (x + 9.5, y), (x, y + 16), (x - 9.5, y)], glow, 6, 0.8)
        t.rc(x - 36, 184, x + 36, 208, G4, 5, 4, 5).rc(x - 32, 187, x + 32, 203, G1, 6, 3, 1.2).rc(x - 32, 432, x + 32, 456, G4, 5, 4, 5).rc(x - 28, 435, x + 28, 452, G2, 6, 3, 1.2)
        t.el(x, 172, 14, 14, G4, 4, 4).el(x, 172, 11, 11, glow, 5, 0.8).el(x - 3, 168, 4, 3, '#ffffff', 3, 0.4)
    t.volume(0.12)


R['vila/arco_ouro'] = (1.7, lambda t: gate(t, '#c65a35', '#5a1f22', '#eb9a5c', '#7a2440', G1, '#ffdd5e'))
R['vila/arco_azul'] = (1.7, lambda t: gate(t, '#2f8296', '#123a4e', '#76c4c8', '#233f7e', G1, '#8df3ea'))


@rec('vila/escadaria', 1.5)
def _(t):
    S = [(60, 300), (140, 250), (220, 200), (300, 150), (380, 100)]
    pal = ['#dcc59a', '#cdb384', '#e8d6ae', '#c4a878']
    for i, (x, y) in enumerate(S):
        t.stones(x, y + 10, 502, y + 66, pal, 3 + i, 25, 46)
    t.stones(60, 310, 502, 360, pal, 9, 25, 48)
    for i, (x, y) in enumerate(S):
        t.rc(x - 7, y - 4, (S[i + 1][0] + 4 if i < 4 else 508), y + 12, '#8f7a58', 5, 3, 5, grain='pedra').rc(x - 4, y - 2, (S[i + 1][0] + 2 if i < 4 else 505), y + 7, '#f6e9c8', 6, 2, 1, grain='pedra')
    a = arch(440, 358, 64, 92)
    t.sh(a, '#7a6444', 4, 2).sh((a - [440, 320]) * 0.84 + [440, 326], '#4a3526', 5, 0.8)
    for x, y in ((44, 296), (122, 246), (202, 196), (282, 146), (362, 96), (494, 96)):
        t.board(x - 5, y - 66, x + 5, y + (4 if x > 50 else 62), '#8a5a34', int(x) % 9 + 2, 2, 4).el(x, y - 70, 8, 8, G1, 4, 3)
    t.ln([(40, 236), (362, 36), (496, 36)], 12, '#5a3a24', 3, 5, grain='madeira').ln([(40, 235), (362, 35), (495, 35)], 7, '#c48c4f', 4, 1.2, grain='madeira')
    r = np.random.default_rng(7)
    for x, y in ((92, 300), (412, 100)):
        t.sh([(x - 17, y - 22), (x + 17, y - 22), (x + 12, y - 2), (x - 12, y - 2)], '#8c3f22', 5, 4).sh([(x - 14, y - 19), (x + 14, y - 19), (x + 10, y - 4), (x - 10, y - 4)], '#d9764a', 6, 1).rc(x - 20, y - 27, x + 20, y - 19, '#e58f5e', 6, 3, 2.4)
        t.leaf(np.stack([x + r.uniform(-14, 14, 24), np.full(24, y - 26.0)], 1), 20, -np.pi / 2 + r.normal(0, 0.7, 24), 7, LEAF[1:], int(x))
        for i in range(5):
            a, b = x + r.uniform(-18, 18), y - 38 + r.uniform(-10, 6)
            for k in np.arange(5) * 2 * np.pi / 5:
                t.el(a + np.cos(k) * 4.6, b + np.sin(k) * 4.6, 4, 4, ['#e86f9a', '#f2b632', '#fff3da'][i % 3], i, 1.2)
            t.el(a, b, 2.8, 2.8, G1, 3, 0.8)
    t.leaf(np.stack([r.uniform(56, 506, 120), np.full(120, 361.0)], 1), r.uniform(12, 26, 120), -np.pi / 2 + r.normal(0, 0.5, 120), 6, LEAF, 9)
    t.volume(0.08)


@rec('vila/onda', 1.25)
def _(t):
    X = np.linspace(4, 1196, 260)
    e = np.clip(np.minimum(X - 4, 1196 - X) / 150, 0, 1) ** 0.7
    for i, (a, h, c, ph) in enumerate(((20, 98, '#0f6f8c', 0.0), (18, 78, '#2196a8', 1.7), (15, 56, '#4fc0c4', 3.1), (11, 34, '#9be4dc', 4.6))):
        y = 150 - (h + a * np.sin(X / 62 + ph) + a * 0.4 * np.sin(X / 23 + ph * 2)) * e
        t.sh(np.concatenate([np.stack([X, y], 1), np.stack([X, np.minimum(150, y + 22 + 60 * e)], 1)[::-1]]), c, 4 + i, 4 if i == 0 else 2.4, force=1.5)
        t.ln(np.stack([X, y + 2], 1)[14:-14], 4 - i * 0.5, '#e9fbf6' if i < 3 else '#ffffff', 3, 0.9)
    r = np.random.default_rng(3)
    for _ in range(26):
        x = r.uniform(120, 1080)
        t.el(x, r.uniform(76, 128), r.uniform(3, 7), r.uniform(2, 4), '#f4fffb', 3, 0.6)


@rec('teatro/x4_vao', 1.1)
def _(t):
    t.rc(6, 6, 794, 954, '#3a2416', 3, 6, 5, grain='madeira')
    for a in ((10, 10, 790, 62), (10, 898, 790, 950), (10, 10, 62, 950), (738, 10, 790, 950)):
        t.board(*a, '#a8713c', int(sum(a)) % 40, 4, 4)
    t.rc(62, 62, 738, 898, '#130d1c', 5, 3, 0.8)
    for i, (k, c) in enumerate(((0.92, '#1b1428'), (0.74, '#150f20'), (0.52, '#0f0a18'))):
        t.rc(400 - 338 * k, 480 - 418 * k + i * 16, 400 + 338 * k, 480 + 418 * k, c, 6, 3, 0.6, edge=0.1)
    for i in range(6):
        w = 120 - i * 15
        t.rc(400 - w, 190 + i * 98, 400 + w, 212 + i * 98 - i * 2, hexa(rgb('#8a5a34') * (0.95 - i * 0.13)), 4 + i, 3, 3, grain='madeira')
    for x in (280, 520):
        d = 1 if x < 400 else -1
        t.ln([(x, 100), (x + d * 58, 720)], 9, '#d9c48c', 4, 3).el(x, 92, 20, 20, G4, 4, 5).el(x, 92, 15, 15, G1, 5, 1.4).el(x, 92, 6, 6, '#5a3414', 5, 0.8)
    for x in (100, 700):
        for y in (120, 300, 480, 660, 840):
            t.dots([(36 if x < 400 else 764, y)], 6, '#8d97a6', 3)


@rec('arquivo/escada_paginas', 1.1)
def _(t):
    for x in (200, 320):
        t.ln([(x, 900), (x, 74)], 20, '#4a2c1c', 3, 6, grain='madeira').ln([(x, 896), (x, 78)], 13, '#a8713c', 4, 1.4, grain='madeira')
        t.el(x, 70, 15, 15, G4, 4, 4).el(x, 70, 11, 11, G1, 5, 1.2)
    steps = [(60, 300, 860, 0), (220, 460, 780, 1), (60, 300, 700, 2), (220, 460, 620, 3), (60, 300, 540, 4), (220, 460, 460, 5), (80, 300, 380, 0), (220, 420, 310, 1), (110, 300, 250, 2), (220, 380, 196, 3), (150, 300, 150, 4)]
    cols = ['#a8262c', '#27437e', '#2f8570', '#d89a34', '#6a3f7a', '#b8562f']
    for x0, x1, y, c in reversed(steps):
        k = (x1 - x0) / 240
        d, h = 44 * k, 28 * k
        o = 1 if x0 > 150 else 0
        s_ = 20 * k
        t.sh([(x0, y), (x1, y), (x1 - s_ * (1 if o else -1), y - d), (x0 - s_ * (1 if o else -1), y - d)], '#7a5c34', y % 9, 4).sh([(x0 + 4, y - 3), (x1 - 4, y - 3), (x1 - 4 - s_ * (0.9 if o else -0.9), y - d + 4), (x0 + 4 - s_ * (0.9 if o else -0.9), y - d + 4)], '#fbeecb', y % 7, 1.2, force=1.6)
        t.rc(x0 - 3, y - 2, x1 + 3, y + h, hexa(rgb(cols[c]) * 0.5), 4, 4, 6).rc(x0, y + 1, x1, y + h - 3, cols[c], 5, 3, 1.4).rc(x0 + 12 * k, y + 1, x0 + 20 * k, y + h - 3, G1, 4, 1, 1).rc(x1 - 20 * k, y + 1, x1 - 12 * k, y + h - 3, G1, 4, 1, 1)
    t.ln([(262, 78), (262, 6)], 5, '#c9342f', 3, 1.6).sh([(248, 74), (276, 74), (282, 168), (262, 150), (242, 168)], '#6d1418', 4, 5).sh([(252, 78), (272, 78), (277, 158), (262, 143), (247, 158)], '#d8483a', 5, 1.2)
    t.stitch([(168, 118), (210, 70), (262, 58), (314, 70), (352, 118)], G1, 6, 16, 11, 2, True)


@rec('porao/casulo', 1.3)
def _(t):
    r = np.random.default_rng(5)
    for x, s_ in ((214, -34), (260, 0), (306, 30)):
        t.ln([(x + s_, 0), (x, 90), (x + s_ * 0.2, 130)], 5, '#d9c9a0', 3, 1.8, True)
    b = spline([(260, 88), (340, 118), (410, 210), (430, 330), (404, 470), (340, 580), (260, 616), (180, 580), (116, 470), (90, 330), (110, 210), (180, 118)])
    c = np.array([260, 356])
    t.sh(b, '#8a7248', 3, 8).sh((b - c) * 0.97 + c, '#e3d1a4', 4, 1.6, force=1.6)
    for i in range(34):                                                    # shredded pages glued around it
        a, d = i * 2.399, np.sqrt((i + 0.5) / 34) * 0.9
        x, y = 260 + np.cos(a) * 150 * d, 352 + np.sin(a) * 236 * d
        w, h, q = r.uniform(34, 54), r.uniform(24, 38), r.uniform(-0.7, 0.7)
        m = np.array([[np.cos(q), -np.sin(q)], [np.sin(q), np.cos(q)]])
        j = r.uniform(-5, 5, (6, 2))
        o = (np.array([(-w, -h), (w * 0.2, -h - 4), (w, -h), (w, h), (-w * 0.1, h + 5), (-w, h)]) + j) @ m.T + [x, y]
        col = ['#fbeecb', '#f0ddb0', '#e8d29e', '#fff6de', '#dcc28a'][i % 5]
        t.sh(o, col, i, 3.4, force=1.5)
        for v in (-0.35, 0.05, 0.42):
            t.ln([m @ np.array([-w * 0.7, h * v]) + [x, y], m @ np.array([w * r.uniform(0.2, 0.7), h * v]) + [x, y]], 2, '#a88d5e', 3, 0.3)
    for y0, k in ((210, 20), (330, 26), (450, 22), (540, 16)):              # silk threads
        w = 168 * np.sqrt(max(0.05, 1 - ((y0 - 352) / 262) ** 2))
        t.ln([(260 - w, y0), (260 - w * 0.3, y0 + k), (260 + w * 0.4, y0 - k * 0.3), (260 + w, y0 + k * 0.5)], 4, '#fffbea', 4, 1.6, True)
    t.el(286, 300, 46, 60, '#4a3822', 5, 0.8).el(289, 304, 40, 53, '#1d1410', 6, 0.6)
    t.el(276, 300, 7, 9, '#ff9d3a', 4, 0.6).el(302, 300, 7, 9, '#ff9d3a', 4, 0.6)
    t.volume(0.22)


@rec('porao/estante_caida', 1.3)
def _(t):
    m = lambda q: [((x * 0.965 + y * 0.262) + 6, (-x * 0.262 + y * 0.965) + 214) for x, y in q]
    t.sh(m([(0, 0), (520, 0), (520, 92), (0, 92)]), '#3a2116', 3, 7, grain='madeira').sh(m([(8, 8), (512, 8), (512, 84), (8, 84)]), '#24140d', 4, 1, grain='madeira')
    r = np.random.default_rng(3)
    x = 16
    while x < 500:
        w, h = r.uniform(12, 24), r.uniform(44, 66)
        if r.random() < 0.72 and all(abs(x - s_) > 18 for s_ in (136, 262, 388)):
            t.sh(m([(x, 82 - h), (x + w - 2, 82 - h + r.uniform(-3, 6)), (x + w - 2, 82), (x, 82)]), ['#a8262c', '#27437e', '#2f8570', '#d89a34', '#6a3f7a', '#d8c08a'][int(r.integers(6))], int(x), 2.4)
        x += w
    for s_ in (0, 132, 258, 384, 504):
        t.sh(m([(s_, 0), (s_ + 16, 0), (s_ + 16, 92), (s_, 92)]), '#a86f39', 5, 4, grain='madeira', force=1.7)
    for a, b in ((-4, 10), (82, 98)):
        t.sh(m([(-6, a), (528, a), (528, b), (-6, b)]), '#c48c4f', 6, 4, grain='madeira', force=1.7)
    for x, y, w, h, c, q in ((428, 262, 66, 20, '#a8262c', -0.05), (472, 284, 72, 22, '#27437e', 0.1), (90, 280, 60, 20, '#2f8570', -0.12)):
        k = np.array([[np.cos(q), -np.sin(q)], [np.sin(q), np.cos(q)]])
        o = np.array([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)])
        t.sh(o @ k.T + [x, y], c, 4, 4).sh((o * [0.98, 0.5]) @ k.T + [x + 3, y], '#fbeecb', 5, 0.8)
    for x, y, q in ((232, 46, 0.3), (60, 252, -0.4), (180, 288, 0.1)):
        k = np.array([[np.cos(q), -np.sin(q)], [np.sin(q), np.cos(q)]])
        t.sh(np.array([(-18, -22), (18, -22), (18, 22), (-18, 22)]) @ k.T + [x, y], '#fff3d2', 5, 3)
        for v in (-10, -2, 6):
            t.ln([k @ np.array([-11, v]) + [x, y], k @ np.array([9, v]) + [x, y]], 1.8, '#b39a6c', 3, 0.3)


JAR = [(92, 580), (90, 270), (112, 228), (162, 208), (200, 200), (202, 146), (318, 146), (320, 200), (358, 208), (408, 228), (430, 270), (428, 580)]


@rec('arquipelago/tinteiro_gigante:main', 1.3)
def _(t):
    q = np.array(JAR, np.float32)
    c = np.array([260, 400])
    t.sh(q, '#3f6f86', 3, 8).sh((q - c) * [0.965, 0.98] + c, '#bfe2ea', 4, 1.6).sh((q - c) * [0.84, 0.90] + c + [0, 10], '#e3f6f8', 5, 0.8)
    t.rc(182, 98, 338, 152, G4, 5, 8, 7).rc(188, 103, 332, 146, G1, 6, 6, 1.6).rc(188, 108, 332, 114, G0, 5, 2, 0.6).dots([(204 + i * 28, 130) for i in range(5)], 5, G2, 1.6)
    t.ln([(262, 206), (250, 280), (290, 334), (268, 420), (286, 470)], 5, '#2f4f62', 3, 0.8)
    for p in ([(250, 280), (214, 300), (200, 340)], [(290, 334), (336, 330), (360, 366)], [(268, 420), (236, 446)]):
        t.ln(p, 3.6, '#2f4f62', 3, 0.7)
    t.shine([(112, 290), (134, 250), (150, 246), (134, 300), (130, 520), (114, 540)], 0.75, 5).shine([(396, 270), (408, 280), (410, 380), (400, 380)], 0.55, 4).volume(0.12)


@rec('arquipelago/tinteiro_gigante:cheio', 1.3)
def _(t):
    t.sh([(98, 362), (150, 348), (210, 352), (270, 368), (330, 372), (380, 362), (422, 350), (420, 572), (100, 572)], '#101c46', 4, 3).sh([(100, 380), (150, 366), (210, 370), (270, 386), (330, 390), (380, 380), (420, 370), (418, 570), (102, 570)], '#1d2f6d', 5, 1)
    t.ln([(100, 364), (150, 350), (210, 354), (270, 370), (330, 374), (380, 364), (420, 353)], 7, '#6f93ee', 3, 1, True)
    t.sh([(256, 440), (290, 430), (298, 500), (286, 560), (304, 600), (252, 600), (264, 540), (254, 490)], '#101c46', 5, 3, True).ln([(272, 450), (280, 510), (272, 560)], 5, '#4766c4', 3, 0.8, True)
    for x, y, r in ((150, 430, 9), (180, 500, 13), (350, 440, 11), (376, 520, 8), (220, 470, 6)):
        t.el(x, y, r, r, '#3c57b0', 4, 0.8).el(x - r * 0.3, y - r * 0.3, r * 0.3, r * 0.3, '#a8c0ff', 3, 0.3)


@rec('arquipelago/tinteiro_gigante:tampa', 1.3)
def _(t):
    t.sh([(372, 584), (380, 552), (410, 532), (440, 526), (470, 532), (500, 552), (508, 584)], G4, 5, 7, True).sh([(380, 580), (388, 555), (414, 538), (440, 533), (466, 538), (492, 555), (500, 580)], G1, 6, 1.4, True)
    t.rc(366, 574, 514, 594, G2, 5, 7, 5).rc(372, 577, 508, 582, G0, 5, 2, 0.6).el(440, 524, 15, 13, G4, 4, 4).el(440, 523, 11, 9, G1, 5, 1).shine([(396, 562), (410, 545), (430, 539), (414, 552), (404, 570)], 0.5, 3)


def cardboard(t, q, holed):
    t.sh(q, '#6d4a2a', 3, 7).sh([(x + (4 if x < 170 else -4), y + (4 if y < 100 else 0)) for x, y in q], '#c79a62', 4, 1.6, force=1.6)
    for i in range(13):
        y = 62 + i * 27
        if holed and y > 236:
            w = 84 * np.sqrt(max(0, 1 - ((410 - y) / 170) ** 2)) + 8
            for a, b in ((26, 170 - w), (170 + w, 314)):
                if b - a > 6:
                    t.ln([(a, y), (b, y)], 5, '#a5773f', 3, 1.2)
        else:
            t.ln([(26, y), (314, y)], 5, '#a5773f', 3, 1.2)


@rec('ferrovia/parede_papelao:inteira', 1.4)
def _(t):
    cardboard(t, [(18, 38), (322, 38), (322, 412), (18, 412)], False)
    for p, s_ in ((((34, 52), (58, 44), (306, 398), (282, 408)), 4), (((306, 52), (282, 44), (34, 398), (58, 408)), 7)):
        t.sh(p, '#5a3a24', s_, 6, grain='madeira').sh((np.array(p) - np.mean(p, 0)) * [0.98, 0.985] * 0.985 + np.mean(p, 0), '#a8713c', s_ + 1, 1.4, grain='madeira', force=1.7)
    t.board(6, 26, 334, 54, '#8a5a34', 5, 4, 5).dots([(48, 68), (292, 68), (48, 384), (292, 384), (170, 226)], 6.5, '#aab4c0', 3)
    t.sh([(118, 118), (222, 112), (226, 170), (122, 176)], '#f7e8c4', 5, 3).sh([(134, 156), (152, 134), (152, 146), (206, 143), (207, 152), (153, 156), (153, 168)], '#c9402f', 5, 1.2).volume(0.12)


@rec('ferrovia/parede_papelao:furada', 1.4)
def _(t):
    a = np.linspace(np.pi, 2 * np.pi, 30)
    r = np.random.default_rng(6)
    hole = np.stack([170 + np.cos(a) * 82, 404 + np.sin(a) * 158], 1) + r.uniform(-5, 5, (30, 2))
    hole[0], hole[-1] = (88, 412), (252, 412)
    cardboard(t, np.concatenate([[(18, 412), (18, 38), (322, 38), (322, 412)], hole[::-1]]), True)
    t.sh(np.concatenate([hole, [(170, 412)]]), '#2a1a12', 5, 0.8).sh((np.concatenate([hole, [(170, 412)]]) - [170, 412]) * 0.82 + [176, 412], '#170d0a', 6, 0.6)
    for i in range(1, 29, 3):                                              # torn flaps of cardboard
        p = hole[i]
        d = p - np.array([170, 404])
        d = d / np.hypot(*d)
        m = np.array([-d[1], d[0]])
        t.sh([p - m * 13 - d * 5, p + m * 13 - d * 5, p + d * r.uniform(16, 28) + m * r.uniform(-6, 6)], '#e2bf88', i, 3)
    t.board(6, 26, 334, 54, '#8a5a34', 5, 4, 5).dots([(48, 68), (292, 68), (48, 384), (292, 384)], 6.5, '#aab4c0', 3)
    for x, y, k in ((70, 408, 16), (270, 409, 18), (100, 412, 9)):
        t.sh([(x - k, y + 3), (x - k * 0.6, y - k * 0.8), (x + k * 0.5, y - k), (x + k, y + 3)], '#8a6844', int(x), 3.4)
    t.volume(0.12)


# ------------------------------------------------------------------ run

def make_part(name):
    cv2.setNumThreads(1)
    k, fn = R[name]
    base, _, part = name.partition(':')
    vw, vh = Q.box_of(base)
    Q.tela(round(vw * k) + 2 * MG, round(vh * k) + 2 * MG)
    res = []
    for bg in (0, 255):
        img = np.full((L.H, L.W, 3), bg, np.float32)
        fn(O(img, k))
        res.append(np.clip(img, 0, 255))
    return base, part or 'main', Q.cutout(res, 'scenery-' + name.replace('/', '-').replace(':', '.') + '.webp', k, MG), (vw, vh)


if __name__ == '__main__':
    path = f'{Q.OUT}/pecas.json'
    only = [n for n in R if not sys.argv[1:] or any(n.startswith(a) for a in sys.argv[1:])]
    with ProcessPoolExecutor(4) as ex:
        done = list(ex.map(make_part, only))
    db = json.load(open(path))
    for base, part, e, (w, h) in done:
        db.setdefault('scenery/' + base, dict(w=w, h=h, parts={}))['parts'][part] = e
    json.dump(db, open(path, 'w'), indent=1, sort_keys=True)
    print(len(only), 'pieces')
