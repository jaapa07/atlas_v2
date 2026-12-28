"""Paints the furniture and the larger set pieces: assets/moveis/*.webp + moveis.json (run: python tools/moveis.py [names]).

Every piece is one cut-out standing on y = 0 with x = 0 in its middle; 100 units = 1 world unit, up is negative. Rugs and
other pieces that lie on the floor are centred on the origin. src/render/moveis.ts says where each one goes.
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
import casas as A
from casas import *

K_ = 1.5                                                                   # pixels per unit
PAD = 48
DIR = f'{ROOT}/assets/moveis'
RED, BLUE, TEAL_, YEL, CREAM_ = '#d8483a', '#3a6cb4', '#2f8f86', '#f2b632', '#fff3da'
OAK, PINE, NUT = '#a8713c', '#c48c4f', '#6d4326'


class F(C):
    def put(s, draw, q, w, col, seed, th, *rest):
        return super().put(draw, q, w, col, seed, th * K_ / 1.1, *rest)

    def board(s, x0, y0, x1, y1, col, seed=1, r=2, th=3):
        """A wooden board; its grain shows only on the wide ones."""
        s.rc(x0, y0, x1, y1, col, seed, r, th, grain='madeira', force=1.7)
        w, h = x1 - x0, y1 - y0
        if min(w, h) > 15:
            r_ = np.random.default_rng(seed)
            for _ in range(2):
                u, v, l = r_.uniform(0.08, 0.5), r_.uniform(0.25, 0.75), r_.uniform(0.2, 0.4)
                p = [(x0 + w * u, y0 + h * v), (x0 + w * (u + l), y0 + h * v + 0.6)] if w > h else [(x0 + w * v, y0 + h * u), (x0 + w * v + 0.6, y0 + h * (u + l))]
                s.ln(p, 1.2, tn(col, 0.8), 2, 0.3, shadow=0.0, edge=0.0)
        return s

    def tower(s, x, y0, y1, w0, w1, pal, joint, seed=1, h=26, n=8, round_=0.0, grain='pedra', shade=0.34, force=1.4):
        """A wall that narrows from w1 (below) to w0 (above); round_ > 0 bends its courses like those of a round tower."""
        rnd = np.random.default_rng(seed)
        half = lambda y: (w0 + (w1 - w0) * (y - y0) / (y1 - y0)) / 2
        bend = lambda u, y: y + round_ * half(y) * np.sqrt(np.maximum(0, 1 - u * u))
        U = np.linspace(-1, 1, 25)
        edge = lambda y, e=0: np.stack([x + U * (half(y) + e), bend(U, y)], 1)
        s.sh(np.concatenate([edge(y0, 2), edge(y1, 2)[::-1]]), joint, seed, 6, grain=grain)
        rows = max(1, int(round((y1 - y0) / h)))
        for j in range(rows):
            a, b = y0 + (y1 - y0) * j / rows, y0 + (y1 - y0) * (j + 1) / rows
            cut = np.sort(np.concatenate([[-1, 1], (np.arange(1, n) * 2 / n - 1 + (1 / n if j % 2 else 0) + rnd.uniform(-0.22, 0.22, n - 1) / n)]))
            cut = np.clip(cut, -1, 1)
            if round_:
                cut = np.sin(cut * np.pi / 2)
            for i in range(len(cut) - 1):
                if cut[i + 1] - cut[i] < 0.03:
                    continue
                u = np.linspace(cut[i], cut[i + 1], 5)
                c = rgb(pal[int(rnd.integers(len(pal)))]) * rnd.uniform(0.95, 1.06)
                e = 1.1 / half(b)
                u = u + np.linspace(e, -e, 5)
                s.sh(np.concatenate([np.stack([x + u * half(a + 1), bend(u, a + 1.1)], 1), np.stack([x + u * half(b - 1), bend(u, b - 1.1)], 1)[::-1]]), c, int(rnd.integers(99)), 2, grain=grain, force=force)
        if shade:
            for u0, u1, a in ((0.25, 1.0, shade * 0.6), (0.62, 1.0, shade * 0.7)):
                s.dark([(x + half(y0) * u0, y0), (x + half(y0) * u1, y0), (x + half(y1) * u1, y1 + round_ * 20), (x + half(y1) * u0, y1 + round_ * 20)], a, 16)
            s.soft([(x - half(y0) * 0.86, y0), (x - half(y0) * 0.5, y0), (x - half(y1) * 0.5, y1), (x - half(y1) * 0.86, y1)], '#fff6df', 0.16, 14, False)
        return s

    def table(s, w, y=-84, d=20, col=PINE, x=0, th=11, legs=True, leg=None):
        """Table: legs, apron and a top seen a little from above."""
        a = w / 2
        leg = leg or tn(col, 0.86)
        if legs:
            for d_ in (-1, 1):
                s.board(x + d_ * (a - 26) - 5, y - 4, x + d_ * (a - 26) + 5, -9, tn(leg, 0.7), 3, 2, 3)
            for d_ in (-1, 1):
                s.board(x + d_ * (a - 12) - 7, y, x + d_ * (a - 12) + 7, 0, leg, 4, 2, 4)
        s.board(x - a + 8, y + 6, x + a - 8, y + 24, tn(col, 0.8), 5, 2, 3)
        s.sh([(x - a, y + 2), (x - a + d * 0.6, y - d), (x + a - d * 0.6, y - d), (x + a, y + 2)], tn(col, 1.1), 6, 4, grain='madeira', force=1.7)
        for u in (0.33, 0.66):
            s.ln([(x - a + d * 0.6 * u + 3, y + 2 - (d + 2) * u), (x + a - d * 0.6 * u - 3, y + 2 - (d + 2) * u)], 1.4, tn(col, 0.8), 3, 0.3)
        return s.board(x - a - 2, y, x + a + 2, y + th, col, 7, 3, 4)

    def cloth(s, w, y, d, h, col, trim, x=0, n=9, dots=None):
        """A tablecloth over the table, with folds and a scalloped hem."""
        a = w / 2
        s.sh([(x - a, y + 3), (x - a + d * 0.6, y - d), (x + a - d * 0.6, y - d), (x + a, y + 3)], tn(col, 1.04), 4, 3)
        e = np.concatenate([[(x - a, y)]] + [np.stack([x - a + w * (i + 0.5) / n - np.cos(t_ := np.linspace(0, np.pi, 8)) * w / n / 2, y + h + np.sin(t_) * 8], 1) for i in range(n)] + [[(x + a, y)]])
        s.sh(e, tn(trim, 0.62), 5, 4).sh(e * [1, 1] - [0, 3], trim, 5, 0.8).sh(np.concatenate([[(x - a, y)]] + [np.stack([x - a + w * (i + 0.5) / n - np.cos(t_ := np.linspace(0, np.pi, 8)) * w / n / 2, y + h - 10 + np.sin(t_) * 8], 1) for i in range(n)] + [[(x + a, y)]]), col, 6, 1)
        for i in range(1, n):
            u = x - a + w * i / n
            s.dark([(u - 5, y + 4), (u + 5, y + 4), (u + 5, y + h), (u - 5, y + h)], 0.24, 7)
        if dots:
            s.dots([(x - a + w * (i + 0.5) / n, y + h * 0.42) for i in range(n)], 4.6, dots, 1)
        return s

    def drawer(s, x0, y0, x1, y1, col, knob=G1, seed=3):
        s.rc(x0, y0, x1, y1, tn(col, 0.6), seed, 3, 1, grain='madeira').rc(x0 + 2, y0 + 2, x1 - 2, y1 - 2, col, seed + 1, 3, 2, grain='madeira', force=1.7)
        s.rc(x0 + 8, y0 + 7, x1 - 8, y1 - 7, tn(col, 0.86), seed + 2, 2, 0.6, grain='madeira').rc(x0 + 10, y0 + 9, x1 - 10, y1 - 9, tn(col, 1.08), seed + 3, 2, 0.8, grain='madeira', force=1.7)
        return s.el((x0 + x1) / 2, (y0 + y1) / 2, 4.6, 4.6, tn(knob, 0.6), 3, 2.4).el((x0 + x1) / 2, (y0 + y1) / 2, 3.6, 3.6, knob, 3, 0.6)

    def pile(s, x, y, items):
        """Books lying one over another: (width, height, colour, shift)."""
        for i, (w, h, c, o) in enumerate(items):
            a = x + o
            s.rc(a - w / 2, y - h, a + w / 2, y, tn(c, 0.55), i + 3, 2.4, 3).rc(a - w / 2 + 1.4, y - h + 1.4, a + w / 2 - 1.4, y - 1.4, c, i + 4, 2, 0.8)
            s.rc(a - w / 2 + 9, y - h * 0.76, a + w / 2 - 0.6, y - h * 0.24, '#f6e8c6', 5, 1, 0.6).rc(a - w / 2 + 3, y - h + 1.4, a - w / 2 + 6, y - 1.4, G1, 3, 0.5, 0.5)
            y -= h
        return s

    def candle(s, x, y, h=26, w=9, lit_=True):
        s.rc(x - w / 2, y - h, x + w / 2, y, '#fff6e2', 4, 2, 2)
        s.ln([(x, y - h), (x, y - h - 5)], 1.6, '#3a2622', 3, 0.3)
        return s.fire(x, y - h - 4, 0.36) if lit_ else s

    def fire(s, x, y, k=1.0, cols=('#e8541e', '#ff9a2a', '#ffd34e', '#fff6cf')):
        q = np.array([(0, -58), (9, -42), (19, -30), (23, -14), (16, 0), (0, 6), (-16, 0), (-23, -14), (-17, -28), (-10, -34), (-8, -46)], np.float32)
        for i, c in enumerate(cols):
            s.sh(q * k * (1 - 0.24 * i) + (x, y + 2 * k * i * 0), c, i + 3, 2 if i == 0 else 0.6, True, edge=0.4)
        return s

    def letter(s, x, y, w, h, a, col='#fff6de', seal=RED, seed=1):
        f = lambda p: turn(np.asarray(p, np.float32) + (x, y), a, (x, y))
        s.sh(f(rect(-w / 2, -h / 2, w / 2, h / 2)), tn(col, 0.72), seed, 2.4).sh(f(rect(-w / 2 + 1, -h / 2 + 1, w / 2 - 1, h / 2 - 1)), col, seed + 1, 0.6)
        s.ln(f([(-w / 2 + 2, -h / 2 + 2), (0, h * 0.12), (w / 2 - 2, -h / 2 + 2)]), 1.6, '#b39a6c', 3, 0.5)
        return s.el(*f([(0, h * 0.1)])[0], h * 0.15, h * 0.15, seal, 4, 1) if seal else s

    def gem(s, x, y, w, h, c, seed=1):
        P_ = lambda *q: [(x + u * w, y - v * h) for u, v in q]
        s.sh(P_((-1, 0), (-1.05, 0.55), (-0.3, 1), (0.6, 0.84), (1, 0.3), (0.8, 0)), tn(c, 0.5), seed, 2.6)
        s.sh(P_((-0.86, 0.03), (-0.9, 0.54), (-0.26, 0.94), (0, 0.4)), tn(c, 1.28), seed + 1, 0.5).sh(P_((-0.26, 0.94), (0.54, 0.8), (0.88, 0.3), (0, 0.4)), c, seed + 2, 0.5)
        return s.sh(P_((0, 0.4), (0.88, 0.3), (0.7, 0.03), (-0.86, 0.03)), tn(c, 0.78), seed + 3, 0.5)

    def spool(s, x, y, w, h, c, wood='#e2c08a'):
        s.rc(x - w / 2, y - h, x + w / 2, y - h * 0.86, tn(wood, 0.6), 4, 3, 2.6, grain='madeira').rc(x - w / 2 + 1, y - h + 1, x + w / 2 - 1, y - h * 0.86 - 1, wood, 5, 3, 0.6, grain='madeira')
        s.rc(x - w * 0.4, y - h * 0.87, x + w * 0.4, y - h * 0.13, tn(c, 0.6), 4, 4, 2).rc(x - w * 0.385, y - h * 0.86, x + w * 0.385, y - h * 0.14, c, 5, 4, 0.6)
        for v in np.linspace(0.22, 0.8, max(4, int(h / 9))):
            s.ln([(x - w * 0.37, y - h * v + w * 0.03), (x, y - h * v + w * 0.06), (x + w * 0.37, y - h * v + w * 0.02)], 1.6, tn(c, 0.76), 3, 0.3, True)
        s.rc(x - w / 2, y - h * 0.14, x + w / 2, y, tn(wood, 0.6), 4, 3, 2.6, grain='madeira').rc(x - w / 2 + 1, y - h * 0.14 + 1, x + w / 2 - 1, y - 1, wood, 5, 3, 0.6, grain='madeira')
        return s

    def chair(s, x=0, col=OAK, seat=RED, k=1.0):
        X = lambda v: x + v * k
        for d in (-1, 1):
            s.board(X(d * 24) - 4, -122 * k, X(d * 24) + 4, 0, tn(col, 0.74), 3, 2, 3)
        for y in (-112, -92, -72):
            s.board(X(-24), y * k - 5 * k, X(24), y * k + 5 * k, col, 5, 3, 3)
        for d in (-1, 1):
            s.el(X(d * 24), -124 * k, 5.4 * k, 5.4 * k, G2, 4, 2)
        s.sh([(X(-31), -46 * k), (X(-25), -60 * k), (X(25), -60 * k), (X(31), -46 * k)], tn(col, 1.1), 4, 3, grain='madeira').sh([(X(-27), -50 * k), (X(-23), -65 * k), (X(23), -65 * k), (X(27), -50 * k)], seat, 5, 2.6, True)
        s.board(X(-32), -48 * k, X(32), -40 * k, col, 6, 2, 3)
        for d in (-1, 1):
            s.board(X(d * 27) - 5, -40 * k, X(d * 27) + 5, 0, col, 7, 2, 4)
        return s.board(X(-24), -22 * k, X(24), -16 * k, tn(col, 0.9), 8, 2, 2)

    def cupboard(s, w, h, col, x=0, low=96, doors=2, crown=G2):
        """Dresser: doors below, open shelves above. Returns the heights of the shelves."""
        a = w / 2
        s.board(x - a + 6, -h, x + a - 6, -low + 4, col, 3, 4, 7).rc(x - a + 16, -h + 14, x + a - 16, -low, tn(col, 0.42), 4, 2, 0.8, grain='madeira')
        s.board(x - a, -low, x + a, -5, tn(col, 0.94), 5, 3, 6)
        for i in range(doors):
            x0, x1 = x - a + 9 + (w - 18) * i / doors + 2, x - a + 9 + (w - 18) * (i + 1) / doors - 2
            s.drawer(x0, -low + 12, x1, -14, col, seed=5 + i)
        s.board(x - a - 6, -low - 9, x + a + 6, -low + 3, tn(col, 1.12), 6, 3, 5).board(x - a - 4, -9, x + a + 4, 0, tn(col, 0.8), 7, 2, 4)
        s.board(x - a - 3, -h - 13, x + a + 3, -h + 4, tn(col, 1.06), 8, 4, 6)
        if crown:
            q = np.linspace(np.pi, 2 * np.pi, 30)
            s.sh(np.concatenate([np.stack([x + np.cos(q) * a * 0.62, -h - 12 + np.sin(q) * 22], 1)]), tn(col, 1.0), 9, 4, grain='madeira').el(x, -h - 20, 6.4, 6.4, tn(crown, 0.6), 3, 2).el(x, -h - 20, 5, 5, crown, 3, 0.6)
        n = max(2, int(round((h - low - 14) / 58)))
        step = (h - low - 16) / n
        ys = [-low - 10 - step * i for i in range(n)]
        for y in ys[1:]:
            s.board(x - a + 14, y, x + a - 14, y + 8, tn(col, 1.1), 9, 1, 3)
        return ys, step

    def end(s, a=0.16):
        return s.volume(a)

    def volume(s, a=0.18):
        ys, xs = np.where(s.m > 0.5)
        u = (L.xx - (xs.min() + xs.max()) / 2) / max(1, (xs.max() - xs.min()) / 2)
        v = (L.yy - (ys.min() + ys.max()) / 2) / max(1, (ys.max() - ys.min()) / 2)
        s.i *= 1 - (a * (0.55 * u + 0.6 * v))[..., None] * np.array([0.85, 1.0, 1.05], np.float32) * s.m[..., None]
        return s


R = {}                                                                     # id -> (width, height, lies on the floor, recipe)


def mv(name, w, h, flat=False):
    def put(f):
        R[name] = (w, h, flat, f)
        return f
    return put


BRICK = ['#c9704a', '#b86040', '#d6825a', '#ad5638', '#cf7a50']
ASH = ['#dcc9a4', '#cdb88f', '#e8d8b8', '#c4ad84']


# ------------------------------------------------------------------ kitchens and living rooms

@mv('lareira', 350, 660)
def _(t):
    t.tower(0, -655, -186, 176, 252, BRICK, '#7a4a34', 4, 25, 6)
    t.tower(0, -186, 0, 306, 316, ASH, '#8f7a58', 6, 27, 7)
    A_ = lambda w, h: [(u, v) for u, v in arch(0, 0, w, h, 0.0)]
    t.sh(A_(212, 150), '#8f7a58', 3, 4, grain='pedra')
    for i in range(13):                                                    # keystones
        a = np.pi * (i + 0.5) / 13
        q = lambda r_, b: (np.cos(b) * r_, -44 - np.sin(b) * r_)
        t.sh([q(82, a - 0.105), q(108, a - 0.105), q(108, a + 0.105), q(82, a + 0.105)], ['#e8dcc0', '#d9c8a2'][i % 2], i, 2.4, grain='pedra')
    t.sh(A_(162, 125), '#3a221a', 4, 1).sh(A_(140, 112), '#24140f', 5, 0.6)
    for x, a, c in ((-24, 0.10, '#7a4a2c'), (28, -0.12, '#6a3f26'), (2, 0.02, '#8a5a34')):   # logs
        y = -14 if c != '#8a5a34' else -30
        q = turn([(x - 46, y - 9), (x + 46, y - 9), (x + 46, y + 9), (x - 46, y + 9)], a, (x, y))
        t.sh(q, c, 4, 3, grain='madeira', force=1.7).el(*turn([(x + 46, y)], a, (x, y))[0], 6, 9, '#d9a86a', 5, 1)
    for x in (-58, 58):                                                    # andirons
        t.ln([(x, 0), (x, -36)], 5, '#4a4a55', 3, 2.4).el(x, -40, 7, 7, G2, 4, 2.4)
    t.board(-178, -204, 178, -180, '#8b5630', 5, 4, 7)
    t.rc(-172, -201, 172, -197, '#c48c4f', 5, 1, 0.5)
    for x in (-140, 140):
        t.sh([(x - 14, -180), (x + 14, -180), (x + 9, -150), (x - 9, -150)], '#8b5630', 5, 4, grain='madeira')
    t.sh([(-34, -204), (-30, -236), (-20, -252), (0, -260), (20, -252), (30, -236), (34, -204)], '#5a3a24', 4, 4, grain='madeira').clock(0, -230, 24, G2, '#fff4d8', (4, 0), 3)
    for x, c in ((-150, RED), (-124, BLUE)):                               # cups
        t.ln([(x + 9, -224), (x + 17, -220), (x + 9, -211)], 4, c, 3, 1.4, True).rc(x - 11, -230, x + 11, -204, tn(c, 0.6), 4, 5, 2.4).rc(x - 10, -229, x + 10, -205, c, 5, 5, 0.6).dots([(x - 4, -217), (x + 4, -217)], 2, CREAM_, 0.4)
    t.candle(-80, -204, 28).candle(-64, -204, 18).pot(82, -204, 0.95, 5).pile(142, -204, [(54, 13, '#2f7a5c', 0), (46, 12, '#d98a2a', -2), (40, 11, '#7a3a8a', 2)])
    t.frame(0, -400, 118, 96, G2, '#bfe0f2', 6)                            # a landscape over the fire
    t.sh([(-46, -372), (-22, -406), (-2, -380), (16, -414), (46, -372)], '#7aa85c', 4, 1).sh([(-46, -372), (-46, -384), (-10, -376), (20, -386), (46, -378), (46, -365), (-46, -365)], '#4f8f4a', 5, 0.8).el(28, -424, 7, 7, '#f7c74e', 3, 0.6)
    t.bunting([(-92, -520), (0, -492), (92, -520)], [RED, CREAM_, TEAL_, YEL], 22, 9)
    t.end(0.12)


@mv('fogo', 120, 110)
def _(t):
    t.fire(-28, -4, 1.05).fire(30, -4, 1.0).fire(0, -4, 1.55)


@mv('fogao', 200, 660)
def _(t):
    t.rc(44, -655, 76, -100, '#33363f', 3, 3, 4).rc(47, -655, 73, -100, '#5a606e', 4, 3, 0.8).soft([(52, -650), (59, -650), (59, -110), (52, -110)], '#ffffff', 0.25, 3, False)
    for y in (-560, -420, -280, -150):
        t.rc(40, y - 6, 80, y + 6, '#c9a043', 4, 3, 3)
    t.rc(-90, -112, 90, -14, '#262a35', 3, 8, 6).rc(-86, -108, 86, -18, '#434a5c', 4, 6, 1.4)
    for x in (-76, 76):
        t.sh([(x - 9, -16), (x + 9, -16), (x + 5, 0), (x - 5, 0)], '#262a35', 4, 3)
    t.rc(-68, -92, 18, -28, '#262a35', 5, 6, 2).rc(-64, -88, 14, -32, '#5a6278', 6, 5, 1).rc(-52, -78, 2, -44, '#1d1410', 5, 4, 0.8)
    t.fire(-34, -45, 0.42).fire(-16, -45, 0.36)
    t.ln([(-62, -98), (12, -98)], 6, G2, 4, 2.4)
    for i, y in enumerate((-82, -62, -42)):
        t.el(38 + (i % 2) * 0, y, 7, 7, '#c9a043', 4, 2.6).ln([(38, y), (38, y - 5)], 2, '#5a3a14', 3, 0.3)
        t.el(62, y, 7, 7, '#c9a043', 4, 2.6).ln([(62, y), (66, y - 3)], 2, '#5a3a14', 3, 0.3)
    t.sh([(-98, -112), (-88, -128), (88, -128), (98, -112)], '#5a6278', 5, 3).rc(-100, -114, 100, -104, '#c9a043', 5, 3, 4)
    t.rc(-78, -176, -14, -122, '#7c1c1c', 4, 9, 4).rc(-75, -173, -17, -125, RED, 5, 8, 1).rc(-82, -178, -10, -170, '#e8786a', 6, 3, 2.4).el(-46, -183, 6, 6, G1, 4, 2)   # stew pot
    for x in (-85, -7):
        t.el(x, -156, 6, 8, '#7c1c1c', 4, 2.4)
    t.soft([(-70, -164), (-60, -164), (-62, -132), (-70, -134)], '#ffffff', 0.4, 2)
    for i, x in enumerate((-60, -42, -28)):
        t.ln([(x, -194), (x - 7, -208), (x + 5, -222), (x - 3, -238 - 6 * (i % 2))], 4.4, '#f4f1ea', 3, 1.2, True)
    t.sh([(6, -126), (2, -146), (14, -160), (28, -160), (38, -148), (36, -126)], '#1f5c57', 4, 3.4, True).sh([(8, -128), (5, -146), (15, -157), (27, -157), (35, -147), (33, -128)], '#3f9a92', 5, 0.8, True).ln([(10, -160), (12, -176), (28, -176), (32, -160)], 3.4, '#c9a043', 3, 1.4, True)
    t.end(0.14)


@mv('armario_pratos', 176, 300)
def _(t):
    ys, st = t.cupboard(162, 256, '#b67b42')
    cols = [('#fff6e2', BLUE), ('#bfe0e6', RED), ('#fbe08a', TEAL_), ('#f6c2b4', '#7a3a8a')]
    for j, y in enumerate(ys):
        for i in range(3):
            a, b = cols[(i + j) % 4]
            x, r_ = -42 + i * 42, 21
            t.el(x, y - r_ - 1, r_, r_, tn(a, 0.6), i, 2.6).el(x, y - r_ - 1, r_ - 1.4, r_ - 1.4, a, i + 1, 0.6).el(x, y - r_ - 1, r_ * 0.62, r_ * 0.62, tn(a, 0.93), i + 2, 0.5).star(x, y - r_ - 1, r_ * 0.44, b, 4, 6, 0.5, 0.5)
    t.pile(-40, -266, [(46, 12, RED, 0), (40, 11, YEL, 3)]).jar(34, -266, 30, 34, '#d98a2a', 4)
    t.end()


def jars(t, w, h, col, seed, pal=('#d98a2a', '#8c1f2a', '#5f8f3a', '#7a4a9a', '#3a78a8', '#c9563a', '#e0b84a', '#2f8f86')):
    ys, st = t.cupboard(w, h, col)
    r_ = np.random.default_rng(seed)
    for j, y in enumerate(ys):
        x = -w / 2 + 34
        while x < w / 2 - 28:
            q = r_.uniform(23, 33)
            t.jar(x, y, q, r_.uniform(0.62, 0.84) * (st - 12), pal[int(r_.integers(len(pal)))], int(r_.integers(9)) + 1)
            x += q + r_.uniform(3, 7)
    return t


@mv('armario_potes', 156, 300)
def _(t):
    jars(t, 142, 256, '#a8713c', 4).end()


@mv('armario_potes_azul', 156, 300)
def _(t):
    jars(t, 142, 256, '#5f7fb0', 7).end()


@mv('armario_potes_baixo', 156, 250)
def _(t):
    jars(t, 142, 208, '#8a5a34', 9).end()


@mv('mesa_pao', 266, 170)
def _(t):
    t.table(246, -86, 24, PINE)
    t.cloth(252, -88, 24, 34, '#fff3da', RED, n=11, dots='#e58a7a')
    q = spline([(-72, -100), (-78, -118), (-56, -134), (-20, -138), (14, -132), (30, -116), (22, -100)])   # loaf
    c = q.mean(0)
    t.sh(q, '#8a4f1c', 4, 4).sh((q - c) * 0.93 + c, '#d9923f', 5, 1.2).sh((q - c) * [0.8, 0.6] + c - [2, 6], '#efb765', 6, 0.6)
    for x in (-50, -24, 2):
        t.ln([(x - 6, -112), (x + 6, -131)], 4, '#8a4f1c', 3, 1, True)
    t.jar(66, -98, 30, 36, '#c22f3a', 4, '#fff3da').el(94, -100, 16, 6, '#fff3da', 4, 2).sh([(82, -102), (84, -114), (104, -114), (106, -102)], '#f7d23e', 5, 2).dots([(90, -108), (98, -106)], 2, '#d9a92a', 0.3)
    t.pot(-102, -96, 0.86, 7).end(0.12)


@mv('mesa_vermelha', 226, 170)
def _(t):
    t.table(208, -84, 22, '#8a5a34')
    t.cloth(214, -86, 22, 40, RED, '#fff3da', n=9, dots=CREAM_)
    t.rc(-54, -138, 2, -96, '#1f5c57', 4, 12, 3.6).rc(-51, -135, -1, -99, '#4fae9e', 5, 11, 1).rc(-44, -143, -8, -134, '#1f5c57', 4, 4, 2.4).el(-26, -147, 5, 5, G1, 3, 2)
    t.sh([(0, -112), (22, -128), (26, -122), (4, -100)], '#1f5c57', 4, 2.4).ln([(-54, -128), (-70, -122), (-68, -108), (-54, -104)], 5, '#1f5c57', 4, 2, True)
    t.dots([(-38, -116), (-24, -120), (-12, -114)], 4, '#fff6de', 0.8)
    for x in (48, 80, -88):
        t.sh([(x - 13, -114), (x + 13, -114), (x + 9, -97), (x - 9, -97)], '#a8893f', 4, 2.6).sh([(x - 11.6, -113), (x + 11.6, -113), (x + 8, -98), (x - 8, -98)], '#fff3da', 5, 0.6).el(x, -114, 12, 3.4, '#8a5424', 5, 0.6)
    t.end(0.12)


@mv('mesa_peixe', 216, 170)
def _(t):
    t.table(196, -84, 22, '#8a5a34')
    t.cloth(202, -86, 22, 38, '#fff6ec', RED, n=9, dots=RED)
    q = spline([(-60, -120), (-40, -142), (-4, -146), (24, -132), (34, -118), (22, -102), (-10, -96), (-42, -100)])   # fish teapot
    c = q.mean(0)
    t.sh([(26, -118), (60, -142), (54, -118), (62, -98)], '#1b3a72', 4, 3).sh(q, '#1b3a72', 4, 4).sh((q - c) * 0.93 + c, '#4a86c8', 5, 1).sh((q - c) * [0.7, 0.5] + c + [0, 8], '#8fc3ea', 6, 0.6)
    t.ln([(-38, -138), (-24, -160), (0, -160), (10, -140)], 6, '#1b3a72', 4, 2.4, True).el(-40, -124, 5, 5, '#ffffff', 3, 0.8).el(-41, -124, 2.6, 2.6, '#1d1d30', 3, 0.3)
    for x, y in ((-18, -124), (-4, -130), (-8, -114), (8, -120)):
        t.ln([(x - 5, y - 4), (x, y), (x - 5, y + 4)], 2, '#dff0fb', 3, 0.4, True)
    for x in (76, -82):
        t.sh([(x - 13, -114), (x + 13, -114), (x + 9, -97), (x - 9, -97)], '#3a6cb4', 4, 2.6).sh([(x - 11.6, -113), (x + 11.6, -113), (x + 8, -98), (x - 8, -98)], '#dff0fb', 5, 0.6).el(x, -114, 12, 3.4, '#8a5424', 5, 0.6)
    t.end(0.12)


@mv('cadeira', 84, 140)
def _(t):
    t.chair().end(0.14)


@mv('cadeira_azul', 84, 140)
def _(t):
    t.chair(0, '#8a5a34', '#3a78b8').end(0.14)


@mv('banco', 84, 70)
def _(t):
    for x in (-24, 24):
        t.board(x - 5, -44, x + 5, 0, tn(OAK, 0.8), 4, 2, 4)
    t.board(-22, -20, 22, -14, tn(OAK, 0.7), 4, 2, 2).sh([(-36, -44), (-30, -56), (30, -56), (36, -44)], '#a3243a', 5, 4, True).board(-37, -46, 37, -37, OAK, 6, 3, 4).end(0.14)


@mv('estante', 160, 350)
def _(t):
    bookcase(t.i, *t.q((0, 0)), 140 * t.k, 322 * t.k, 5, 5, OAK, False, True)
    t.m = np.maximum(t.m, rr(*t.q((-70, -322)), *t.q((70, 0)), 5))
    t.board(-80, -334, 80, -316, tn(OAK, 1.12), 6, 4, 6).pot(-38, -334, 0.7, 5).end(0.14)


@mv('estante_baixa', 160, 250)
def _(t):
    bookcase(t.i, *t.q((0, 0)), 136 * t.k, 208 * t.k, 11, 3, '#8a5a34', False, False)
    t.m = np.maximum(t.m, rr(*t.q((-68, -208)), *t.q((68, 0)), 5))
    t.board(-78, -220, 78, -202, '#b67b42', 6, 4, 6).pile(-28, -220, [(54, 13, TEAL_, 0), (46, 11, RED, 3)]).end(0.14)


@mv('estante_roxa', 170, 350)
def _(t):
    bookcase(t.i, *t.q((0, 0)), 150 * t.k, 322 * t.k, 17, 5, '#7a4f34', False, False)
    t.m = np.maximum(t.m, rr(*t.q((-75, -322)), *t.q((75, 0)), 5))
    t.board(-86, -334, 86, -316, '#8f5f40', 6, 4, 6).pile(24, -334, [(60, 13, '#6a3482', 0), (52, 12, '#d98a2a', -3)]).end(0.14)


@mv('estante_barcos', 186, 250)
def _(t):
    t.board(-84, -218, 84, 0, OAK, 3, 4, 7).rc(-72, -206, 72, -12, '#3a2418', 4, 2, 0.8, grain='madeira')
    for j, y in enumerate((-12, -78, -144)):
        for i in range(2):                                                 # ships in bottles
            x, c = -36 + i * 72, [RED, BLUE, YEL, TEAL_, '#e86f9a', '#fff3da'][j * 2 + i]
            t.rc(x - 26, y - 42, x + 20, y - 4, '#5f93a8', 4, 14, 2.6).rc(x - 24.6, y - 40.6, x + 18.6, y - 5.4, '#cfeaf2', 5, 13, 0.6).rc(x + 18, y - 29, x + 31, y - 17, '#9fc9d6', 5, 2, 1.4).rc(x + 30, y - 30, x + 36, y - 16, '#a8713c', 5, 2, 1.4)
            t.rc(x - 22, y - 15, x + 16, y - 7, '#3f97c0', 4, 4, 0.5).sh([(x - 16, y - 18), (x + 10, y - 18), (x + 5, y - 10), (x - 11, y - 10)], '#7a4a2c', 5, 1).ln([(x - 3, y - 18), (x - 3, y - 38)], 1.8, '#5a3a24', 3, 0.5).sh([(x - 2, y - 37), (x + 9, y - 21), (x - 2, y - 21)], c, 4, 0.8).sh([(x - 4, y - 34), (x - 13, y - 21), (x - 4, y - 21)], '#fff6e2', 4, 0.8)
            t.soft([(x - 20, y - 34), (x - 4, y - 38), (x - 6, y - 34), (x - 19, y - 28)], '#ffffff', 0.7, 1.4)
        t.board(-78, y, 78, y + 10, tn(OAK, 1.12), j + 4, 2, 4)
    t.board(-92, -230, 92, -212, '#c48c4f', 6, 4, 6)
    t.el(-40, -254, 21, 21, '#1f5c8a', 4, 3).el(-40, -254, 19, 19, '#5aa6d8', 5, 0.8).sh([(-52, -260), (-42, -270), (-30, -262), (-36, -250), (-48, -248)], '#8fc070', 4, 0.6, True).ln([(-60, -240), (-20, -268)], 2.4, G2, 3, 0.8) if False else t.pile(-34, -230, [(58, 13, '#27437e', 0), (50, 11, '#d98a2a', 3)])
    t.end(0.14)


@mv('aquario', 200, 226)
def _(t):
    t.board(-88, -90, 88, -6, '#8a5a34', 3, 4, 6).drawer(-80, -80, -3, -16, '#a8713c').drawer(3, -80, 80, -16, '#a8713c', seed=8).board(-92, -8, 92, 0, '#6d4326', 4, 2, 3).board(-96, -98, 96, -84, '#c48c4f', 5, 3, 5)
    t.rc(-86, -196, 86, -98, '#2c5f78', 4, 5, 5).rc(-82, -192, 82, -100, '#7fd0e4', 5, 4, 1)
    t.sh([(-82, -170), (-40, -174), (0, -169), (40, -174), (82, -170), (82, -100), (-82, -100)], '#3fa8cc', 5, 0.8, force=1.5)
    t.soft([(-82, -130), (82, -130), (82, -100), (-82, -100)], '#12507a', 0.5, 20)
    pebbles(t.i, t.q([(x, -104 + 2 * np.sin(x)) for x in np.linspace(-76, 76, 26)]), ['#e9d6a4', '#d9b98a', '#f2e4bc', '#c9a27a'], 3, (5, 10), 0.7)
    for x, h, c in ((-66, 52, '#2f8f5a'), (-56, 38, '#4fae5a'), (58, 58, '#2f8f5a'), (68, 40, '#6ac070')):
        t.ln([(x, -102), (x - 6, -102 - h * 0.4), (x + 6, -102 - h * 0.7), (x - 2, -102 - h)], 6, c, 3, 1.6, True)
    t.sh([(-12, -104), (-12, -128), (-4, -128), (-4, -136), (2, -136), (2, -128), (14, -128), (14, -142), (20, -150), (26, -142), (26, -104)], '#e8b0a0', 4, 2, grain='pedra').sh([(0, -104), (0, -116), (6, -121), (12, -116), (12, -104)], '#7a3a4a', 4, 0.6)
    for x, y, k, a, b in ((-34, -150, 1.0, '#f58a3a', '#fff3da'), (46, -156, 0.86, '#f7cf4e', '#3a6cb4'), (-20, -122, 0.7, '#e8576f', '#fff3da')):
        d = 1 if x < 0 else -1
        X = lambda *q: [(x + u * k * d, y + v * k) for u, v in q]
        t.sh(X((-12, 0), (-24, -9), (-21, 0), (-24, 9)), tn(a, 0.8), 4, 1.4).sh(X((16, 0), (6, -9), (-8, -7), (-14, 0), (-8, 7), (6, 9)), a, 5, 1.8, True).ln(X((1, -8), (-1, 0), (1, 8)), 4 * k, b, 3, 0.5, True).el(*X((9, -2))[0], 2.4 * k, 2.4 * k, '#1d1d30', 3, 0.3)
    for x, y, r_ in ((-8, -160, 3), (-2, -168, 2), (30, -140, 3), (34, -150, 2), (64, -166, 3)):
        t.el(x, y, r_, r_, '#e4f8ff', 3, 0.5)
    t.soft([(-74, -188), (-60, -188), (-66, -112), (-74, -112)], '#ffffff', 0.45, 3, False).soft([(48, -188), (56, -188), (42, -120), (36, -120)], '#ffffff', 0.25, 3, False)
    t.board(-92, -212, 92, -192, '#a8713c', 5, 4, 5).rc(-60, -206, 60, -198, G1, 4, 2, 1).end(0.10)


def bed(t, col, trim, patches=None, head='#a8713c', motif=None):
    """A bed seen from its side, pillow on the right."""
    if head:
        t.board(112, -138, 128, 0, tn(head, 0.9), 4, 3, 5)
        q = np.concatenate([[(98, -8), (98, -118)], ring(114, -122, 16, 22, np.pi, 2 * np.pi, 14), [(130, -118), (130, -8)]])
        t.sh(q, tn(head, 0.55), 3, 5, grain='madeira').sh((q - q.mean(0)) * [0.8, 0.96] + q.mean(0), head, 4, 1.2, grain='madeira', force=1.7).el(114, -104, 8, 8, G1, 4, 2)
    t.board(-132, -86, -112, 0, tn(head or '#a8713c', 0.94), 5, 4, 6).el(-122, -90, 10, 10, G2, 4, 3)
    t.board(-120, -40, 116, -12, head or '#a8713c', 6, 3, 5).rc(-116, -66, 104, -36, '#f4ead2', 5, 8, 3)
    t.sh([(46, -62), (50, -86), (70, -94), (96, -90), (104, -72), (98, -60)], '#c9b896', 5, 3.4, True).sh([(50, -64), (54, -84), (72, -90), (94, -87), (100, -72), (95, -63)], '#fffaf0', 6, 0.8, True)
    q = [(-118, -30), (-120, -62), (-108, -76), (-40, -82), (30, -82), (52, -76), (56, -60), (54, -28), (30, -22), (6, -30), (-20, -22), (-48, -30), (-76, -22), (-100, -30)]
    t.sh(q, tn(col, 0.52), 4, 5, True).sh((np.array(q) - np.mean(q, 0)) * [0.975, 0.95] + np.mean(q, 0), col, 5, 1.2, True, force=1.5)
    if patches:
        for j in range(3):
            for i in range(7):
                x, y = -108 + i * 23, -74 + j * 16
                t.rc(x + 0.8, y + 0.8, x + 22.2, y + 15.2, patches[(i * 2 + j * 3) % len(patches)], i + j, 2, 1)
                t.stitch([(x + 3, y + 3), (x + 20, y + 3), (x + 20, y + 13), (x + 3, y + 13), (x + 3, y + 3)], '#fff6de', 0.9, 2.4, 2, 0.3)
    else:
        for x in (-92, -62, -32, -2, 28):
            t.ln([(x, -78), (x - 2, -52), (x + 1, -27)], 5, trim, 3, 0.7, True)
    t.sh([(34, -83), (56, -78), (60, -58), (57, -26), (42, -24), (44, -56)], '#fff6e6', 5, 2.4, True)
    return t


@mv('cama_azul', 274, 160)
def _(t):
    bed(t, '#3a78b8', '#bfe0f2').star5(-4, -54, 13, YEL).end(0.12)


@mv('cama_vermelha', 274, 160)
def _(t):
    bed(t, '#d8583a', '#fbd9a8', None, '#c48c4f').end(0.12)


@mv('cama_cogumelo', 290, 240)
def _(t):
    t.board(94, -130, 128, 0, '#f3e6c8', 4, 6, 5)
    a = np.linspace(np.pi, 2 * np.pi, 40)
    cap = lambda k, dy: np.concatenate([np.stack([92 + np.cos(a) * 88 * k, -128 + dy + np.sin(a) * 98 * k], 1), [(92 + 64 * k, -114 + dy), (92 - 64 * k, -114 + dy)]])
    t.sh(cap(1, 0), '#7c1c1c', 3, 7).sh(cap(0.95, -1), RED, 4, 1.6).sh(cap(0.76, -8), '#e8604e', 5, 0.8)
    for x, y, r_ in ((50, -168, 14), (100, -198, 13), (138, -152, 12), (88, -146, 9)):
        t.el(x, y, r_, r_ * 0.92, '#fff8e6', 4, 2.4)
    bed(t, '#e9c070', '#fff', ['#d8583a', '#f2c84a', '#4fae9e', '#e88aa0', '#7aa85c', '#8a5ab0', '#fff3da'], None).end(0.12)


# ------------------------------------------------------------------ workshops

@mv('bancada_pipa', 276, 210)
def _(t):
    t.table(252, -88, 22, '#c48c4f')
    t.board(-108, -36, 108, -28, tn(PINE, 0.8), 4, 2, 3)
    for i, (x, c) in enumerate(((-88, RED), (-66, YEL), (-44, TEAL_), (-22, '#e86f9a'), (60, BLUE), (82, CREAM_))):   # rolls of paper
        t.el(x, -47, 11, 11, tn(c, 0.55), i, 2.4).el(x, -47, 9.6, 9.6, c, i + 1, 0.6).el(x, -47, 4, 4, tn(c, 0.5), 3, 0.5)
    t.kite(-34, -150, 48, ('#f7c74e', '#e5533d', CREAM_, CREAM_), 3, ((0, 0), (16, 10), (34, 6), (54, 14)))
    for i, (x, c) in enumerate(((44, RED), (68, BLUE), (92, YEL))):        # paint pots
        t.rc(x - 11, -118, x + 11, -96, '#8d97a6', 4, 3, 2.6).el(x, -118, 11, 3.6, c, 4, 0.8).sh([(x - 9, -117), (x - 5, -106), (x - 1, -112), (x + 3, -103), (x + 8, -117)], c, 5, 0.6)
    t.ln([(92, -118), (104, -152)], 4, '#a8713c', 3, 1.6, grain='madeira').sh([(101, -150), (108, -148), (111, -166), (104, -164)], '#5a3a24', 4, 1)
    t.spool(-104, -96, 26, 32, TEAL_)
    t.sh([(14, -96), (18, -104), (30, -108), (34, -98)], '#aab4c0', 4, 1.6).ln([(30, -102), (52, -96)], 2.6, '#aab4c0', 3, 0.8)
    t.end(0.12)


@mv('carretel', 90, 110)
def _(t):
    t.ln([(24, -30), (42, -26), (38, -8), (45, -1)], 1.6, '#d99a1e', 3, 0.8, True).spool(0, 0, 74, 94, YEL).end(0.2)


@mv('sino', 290, 400)
def _(t):
    t.rc(-128, -20, 128, 0, '#8fa3bb', 3, 4, 5, grain='pedra').rc(-116, -38, 116, -18, '#c3cfdc', 4, 4, 4, grain='pedra')
    for d in (-1, 1):
        t.beam(d * 98 - 13, -336, d * 98 + 13, -36, '#3a6c9a', 4 + d, 6).rc(d * 98 - 19, -62, d * 98 + 19, -36, G2, 4, 3, 4).rc(d * 98 - 17, -330, d * 98 + 17, -314, G2, 4, 3, 3)
        t.ln([(d * 92, -262), (d * 50, -318)], 13, '#2f5f8a', 5, 4, grain='madeira')
    t.beam(-126, -344, 126, -318, '#3a6c9a', 6, 7)
    t.sh([(-140, -342), (0, -394), (140, -342), (128, -334), (0, -378), (-128, -334)], '#1f4a7a', 5, 6).sh([(-132, -343), (0, -391), (132, -343), (126, -338), (0, -381), (-126, -338)], '#5a94d0', 6, 1)
    t.el(0, -392, 9, 9, G1, 4, 3)
    t.ln([(0, -320), (0, -290)], 8, G3, 4, 3)
    q = np.array([(-22, -286), (-38, -262), (-46, -206), (-62, -168), (-76, -148), (76, -148), (62, -168), (46, -206), (38, -262), (22, -286)])
    c = np.array([0, -214])
    t.sh(q, G4, 4, 7).sh((q - c) * 0.95 + c, G2, 5, 1.6).sh((q - c) * [0.62, 0.86] + c - [10, 2], G1, 6, 0.8)
    t.rc(-82, -158, 82, -142, G4, 5, 6, 5).rc(-79, -155, 79, -145, G1, 6, 5, 1).rc(-44, -252, 44, -244, G3, 5, 2, 0.8)
    t.ln([(-26, -196), (-8, -222), (18, -214), (16, -194), (0, -190), (-2, -202)], 6, '#8a5f1c', 3, 0.8, True)
    t.soft([(-44, -240), (-32, -262), (-26, -240), (-40, -180), (-54, -168)], '#ffffff', 0.55, 4)
    t.el(0, -134, 12, 12, G4, 4, 3).el(0, -134, 9.6, 9.6, G2, 5, 0.8).ln([(0, -124), (0, -100)], 2.6, '#e9d6a8', 3, 0.8)
    t.sh([(-15, -102), (15, -102), (15, -54), (0, -64), (-15, -54)], '#1f4a7a', 4, 3).sh([(-13, -100), (13, -100), (13, -58), (0, -67), (-13, -58)], '#5aa6d8', 5, 0.8).ln([(-6, -80), (2, -90), (8, -80), (0, -76)], 3, '#fff6de', 3, 0.5, True)
    t.end(0.12)


@mv('escrivaninha', 210, 190)
def _(t):
    c = '#3f78a8'
    t.board(-90, -82, -34, 0, tn(c, 0.8), 4, 3, 5).board(34, -82, 90, 0, tn(c, 0.8), 5, 3, 5)
    for d in (-1, 1):
        for j in range(3):
            t.drawer(d * 62 - 25, -78 + j * 25, d * 62 + 25, -55 + j * 25, c, seed=j + 4)
    t.board(-34, -80, 34, -64, tn(c, 0.7), 6, 2, 3)
    t.sh([(-100, -84), (-90, -104), (90, -104), (100, -84)], tn(c, 1.25), 6, 4, grain='madeira', force=1.6).board(-102, -86, 102, -75, c, 7, 3, 4)
    t.sh([(-24, -90), (-18, -102), (28, -102), (34, -90)], '#fff6de', 4, 1.6).sh([(-14, -88), (-10, -99), (30, -98), (36, -88)], '#fbeecb', 5, 1.4)
    for v in (-91, -95):
        t.ln([(-4, v), (24, v)], 1.4, '#a8936a', 3, 0.2)
    t.rc(52, -116, 72, -94, '#22336f', 4, 4, 2.6).rc(55, -121, 69, -114, G1, 4, 2, 1.4).ln([(62, -116), (76, -154)], 2.6, '#fff3da', 3, 0.8).sh([(66, -128), (74, -160), (86, -172), (84, -150), (72, -128)], '#fff8ea', 4, 1.8, True)
    t.rc(-80, -98, -48, -92, G3, 4, 3, 3).ln([(-64, -98), (-64, -138)], 5, G2, 4, 2).sh([(-88, -134), (-78, -160), (-50, -160), (-40, -134)], '#1f5c57', 4, 4).sh([(-85, -136), (-76, -157), (-52, -157), (-43, -136)], '#4fae9e', 5, 0.8).rc(-84, -136, -44, -131, '#fff0b8', 4, 2, 0.8)
    t.end(0.12)


@mv('orgao', 170, 350)
def _(t):
    c = '#8a5a34'
    for i, x in enumerate(np.linspace(-58, 58, 7)):                        # pipes
        h = 178 - 13 * abs(i - 3) ** 1.35
        y1 = -138
        t.rc(x - 8.6, y1 - h, x + 8.6, y1, G4, i, 5, 3.4).rc(x - 7, y1 - h + 1.4, x + 7, y1, G2, i + 1, 4, 0.8).rc(x - 5, y1 - h + 3, x - 1.6, y1 - 6, G0, 4, 1, 0.4)
        t.sh([(x - 5.4, y1 - 32), (x + 5.4, y1 - 32), (x + 3.6, y1 - 44), (x - 3.6, y1 - 44)], '#4a2c10', 4, 0.6)
    t.board(-74, -140, 74, -4, c, 4, 4, 7).board(-80, -152, 80, -136, tn(c, 1.2), 5, 4, 5)
    for x in (-73, 73):
        t.beam(x - 8, -262, x + 8, -136, tn(c, 1.1), 5, 5).el(x, -268, 9, 9, G1, 4, 3)
    t.sh([(-80, -258), (0, -236), (80, -258), (80, -246), (0, -224), (-80, -246)], tn(c, 1.2), 6, 4, grain='madeira')
    t.board(-60, -124, 60, -100, tn(c, 0.55), 6, 2, 1)
    t.sh([(-70, -84), (-62, -98), (62, -98), (70, -84)], '#fff6e6', 5, 3).board(-72, -86, 72, -78, tn(c, 1.2), 5, 2, 4)
    for i in range(13):
        x = -60 + i * 10
        t.ln([(x * 1.06, -85), (x, -97)], 1.2, '#8a7a6a', 3, 0.2)
        if i % 7 not in (2, 6):
            t.sh([(x + 2.6, -89), (x + 7.4, -89), (x + 7, -97), (x + 3, -97)], '#33283c', 4, 0.8)
    t.rc(-30, -122, 30, -102, '#fff6de', 4, 1, 1.4).ln([(-24, -112), (24, -112)], 1.4, '#8a7a6a', 3, 0.2).ln([(-24, -117), (12, -117)], 1.4, '#8a7a6a', 3, 0.2)
    t.drawer(-62, -70, 62, -26, tn(c, 1.05)).board(-80, -8, 80, 0, tn(c, 0.8), 5, 2, 3)
    t.end(0.14)


# ------------------------------------------------------------------ the mill

GREY = ['#c9c2b4', '#b8b0a0', '#d8d2c6', '#aaa292']


def millstone(t, x, y, w, h, seed, rim='#8a8274'):
    a = np.linspace(0, np.pi, 40)
    side = np.concatenate([np.stack([x - np.cos(a) * w / 2, y + np.sin(a) * w * 0.10], 1), np.stack([x + np.cos(a) * w / 2, y - h + np.sin(a) * w * 0.10], 1)])
    t.sh(side, tn(rim, 0.6), seed, 6, grain='pedra').sh((side - side.mean(0)) * [0.98, 0.93] + side.mean(0), '#b8b0a0', seed + 1, 1.2, grain='pedra', force=1.7)
    for u in np.linspace(-0.86, 0.86, 11):
        t.ln([(x + w / 2 * u, y - h + np.sqrt(1 - u * u) * w * 0.10 + 3), (x + w / 2 * u, y + np.sqrt(1 - u * u) * w * 0.10 - 3)], 1.8, '#8f8778', 3, 0.4)
    t.el(x, y - h, w / 2, w * 0.10, tn(rim, 0.7), seed + 2, 0.8, grain='pedra').el(x, y - h, w / 2 - 3, w * 0.10 - 2, '#ddd7cb', seed + 3, 0.8, grain='pedra', force=1.7)
    for i in range(14):
        b = i * np.pi / 7
        t.ln([(x + np.cos(b) * w * 0.09, y - h + np.sin(b) * w * 0.02), (x + np.cos(b + 0.3) * w * 0.46, y - h + np.sin(b + 0.3) * w * 0.088)], 1.8, '#a59d8e', 3, 0.3)
    return t


@mv('mo', 330, 480)
def _(t):
    for d in (-1, 1):
        t.beam(d * 132 - 12, -388, d * 132 + 12, 0, '#8b5630', 4 + d, 7).ln([(d * 126, -300), (d * 74, -372)], 15, '#9a6238', 5, 5, grain='madeira')
    t.beam(-152, -398, 152, -370, '#8b5630', 6, 8)
    t.beam(-10, -470, 10, -250, '#a8713c', 5, 5)
    t.gear(0, -430, 62, 12, '#c9964f', 4, spokes=4)
    t.board(-122, -46, 122, 0, '#8a5a34', 4, 4, 7)
    for x in (-84, 0, 84):
        t.board(x - 34, -40, x + 34, -6, '#a8713c', int(x) % 7 + 3, 3, 3)
    millstone(t, 0, -52, 236, 44, 4)
    t.sh(np.concatenate([ring(0, -106, 112, 13, 0, np.pi, 24), ring(0, -100, 126, 18, np.pi, 0, 24)]), '#fffaf0', 5, 2)
    millstone(t, 0, -116, 204, 52, 9)
    t.sh([(-78, -318), (78, -318), (24, -214), (-24, -214)], '#5a3a24', 4, 7, grain='madeira')      # hopper
    for i in range(6):
        u0, u1 = i / 6, (i + 1) / 6
        a0, a1 = -74 + 148 * u0, -74 + 148 * u1
        b0, b1 = -22 + 44 * u0, -22 + 44 * u1
        t.sh([(a0 + 1, -315), (a1 - 1, -315), (b1 - 0.6, -217), (b0 + 0.6, -217)], ['#c48c4f', '#b67b42', '#d6a062'][i % 3], i, 2, grain='madeira', force=1.7)
    t.board(-84, -330, 84, -314, '#a8713c', 5, 3, 5).sh([(-60, -330), (-40, -346), (-6, -352), (30, -348), (62, -330)], '#e9b93a', 5, 3, True).dots([(-34, -338), (-12, -344), (10, -342), (34, -337), (-22, -334), (20, -334)], 3, '#c9912a', 0.6)
    t.rc(-14, -218, 14, -176, '#6d4326', 4, 3, 4, grain='madeira').ln([(0, -178), (0, -160)], 9, '#f2c84a', 3, 1)
    for d in (-1, 1):
        t.ln([(d * 124, -248), (d * 58, -262)], 11, '#8b5630', 5, 4, grain='madeira')
    t.sh([(96, -70), (128, -78), (150, -24), (122, -18)], '#8a5a34', 5, 4, grain='madeira').sh([(118, -26), (150, -32), (160, 0), (106, 0)], '#fffaf0', 5, 2.4, True)
    t.end(0.12)


@mv('alavanca', 90, 180)
def _(t):
    t.rc(-36, -56, 36, 0, '#4a4a58', 4, 5, 6).rc(-32, -52, 32, -4, '#7f8a9a', 5, 4, 1).rc(-22, -44, 22, -16, '#33283c', 5, 3, 0.8)
    t.dots([(-27, -47), (27, -47), (-27, -9), (27, -9)], 3, G1, 1.4).gear(0, -30, 19, 9, '#c9964f', 4, spokes=4)
    t.ln([(0, -30), (25, -138)], 11, '#5a3a24', 4, 5, grain='madeira').ln([(0, -30), (25, -138)], 6, '#c48c4f', 5, 0.8, grain='madeira')
    t.el(27, -148, 15, 15, '#7c1c1c', 4, 5).el(27, -148, 13, 13, RED, 5, 0.8).el(22, -153, 4.6, 4, '#ffd9cf', 3, 0.4).end(0.14)


def sack(t, col, mark, mc, k=1.0, seed=3, letters=False):
    f = lambda q: np.asarray(q, np.float32) * k
    if letters:
        for i, (x, y, a, c) in enumerate(((-22, -100, -0.4, CREAM_), (6, -108, 0.12, '#dff0fb'), (26, -98, 0.5, CREAM_), (-6, -96, -0.1, '#fbe3c0'))):
            t.letter(x * k, y * k, 40 * k, 28 * k, a, c, [RED, BLUE, RED, TEAL_][i], i + 2)
    q = f([(-24, -82), (-40, -66), (-47, -34), (-42, -6), (-20, 0), (20, 0), (42, -6), (47, -34), (40, -66), (24, -82)])
    c = q.mean(0)
    t.sh(q, tn(col, 0.52), seed, 5, True).sh((q - c) * 0.94 + c, col, seed + 1, 1.2, True, force=1.7)
    if not letters:
        t.sh(f([(-10, -78), (-26, -100), (-8, -96), (0, -106), (10, -96), (26, -99), (10, -78)]), tn(col, 0.9), 5, 3, True)
        t.rc(-16 * k, -84 * k, 16 * k, -75 * k, '#a8713c', 4, 3, 2.4)
    else:
        t.sh(f([(-30, -78), (-26, -88), (0, -83), (26, -88), (30, -78), (0, -72)]), tn(col, 0.84), 5, 3, True)
    for x, y in ((-25, -12), (23, -10), (-33, -30), (33, -34)):
        t.ln(f([(x * 0.7, -76), (x * 1.06, -52), (x, y)]), 1.5, tn(col, 0.8), 3, 0.3, True, shadow=0.1, edge=0.0)
    return t


@mv('saco_farinha', 110, 120)
def _(t):
    sack(t, '#f3e6c8', None, None)
    t.ln([(0, -14), (0, -54)], 3, '#c98a2a', 3, 0.8)
    for y in (-26, -36, -46):
        t.leaf([(0, y), (0, y)], 15, np.array([-0.7, -2.44]), 6, ['#e0a63a'], 3)
    t.leaf([(0, -52)], 13, -np.pi / 2, 6, ['#e0a63a'], 3).end(0.16)


@mv('saco_correio', 116, 136)
def _(t):
    sack(t, '#c9b48a', None, None, 1.06, 5, True)
    t.el(0, -40, 21, 21, '#7c1c1c', 4, 1.6).el(0, -40, 18.6, 18.6, RED, 5, 0.6).ln([(-10, -36), (0, -48), (10, -44), (10, -34), (-2, -33)], 4.4, G1, 4, 1, True).end(0.16)


@mv('escada_mao', 110, 540)
def _(t):
    for d in (-1, 1):
        t.beam(d * 40 - 7, -530, d * 40 + 7, 0, '#a8713c', 5 + d, 5)
    for i in range(12):
        t.board(-46, -40 - i * 42 - 6, 46, -40 - i * 42 + 6, '#c48c4f', i + 2, 3, 4)
    t.end(0.10)


# ------------------------------------------------------------------ mushrooms and music

@mv('banco_cogumelo', 90, 82)
def _(t):
    t.sh([(-15, -46), (15, -46), (21, 0), (-21, 0)], '#c7ac7c', 4, 4, True).sh([(-12, -46), (12, -46), (17, -2), (-17, -2)], '#fdf3da', 5, 0.8, True)
    a = np.linspace(np.pi, 2 * np.pi, 34)
    for k, c, th in ((1, '#7c1c1c', 5), (0.93, RED, 1.2), (0.68, '#e8604e', 0.6)):
        t.sh(np.concatenate([np.stack([np.cos(a) * 41 * k, -43 + np.sin(a) * 36 * k - (1 - k) * 8], 1), [(33 * k, -36 - (1 - k) * 8), (-33 * k, -36 - (1 - k) * 8)]]), c, 4, th)
    t.dots([(-22, -52), (0, -66), (21, -54)], 5.6, '#fff8e6', 1.4).end(0.14)


@mv('caixa_musica', 130, 200)
def _(t):
    t.board(-44, -92, 44, -80, '#a8713c', 4, 3, 4)
    for x in (-34, 34):
        t.board(x - 5, -80, x + 5, 0, '#8a5a34', 4, 2, 4)
    t.board(-34, -36, 34, -28, '#8a5a34', 5, 2, 3)
    t.sh([(-48, -134), (-42, -186), (42, -186), (48, -134)], '#4a2458', 4, 5).sh([(-43, -137), (-38, -182), (38, -182), (43, -137)], '#8f5ab0', 5, 1).sh([(-32, -139), (-28, -175), (28, -175), (32, -139)], '#dfeef8', 6, 0.8)
    t.soft([(-22, -172), (-10, -172), (-20, -142), (-28, -142)], '#ffffff', 0.7, 2, False)
    t.rc(-50, -136, 50, -92, '#4a2458', 4, 4, 5).rc(-46, -132, 46, -96, '#8f5ab0', 5, 3, 1).rc(-40, -126, 40, -102, '#a878c8', 6, 2, 0.6)
    t.star(-22, -114, 9, G1, 4, 5, 0.46, 1).star(22, -114, 9, G1, 4, 5, 0.46, 1).el(0, -114, 8, 8, G2, 4, 1.6)
    p = t.q((0, -136))
    mushroom(t.i, p[0], p[1], 0.92 * t.k, RED, 5)
    t.m = np.maximum(t.m, ellipse(*t.q((0, -152)), 19 * t.k, 22 * t.k))
    t.ln([(50, -112), (62, -112), (62, -98)], 4.4, G2, 4, 2).el(62, -95, 5.6, 5.6, RED, 4, 2)
    for x, y, c in ((-58, -176, '#7a3a9a'), (58, -168, '#2f8f86')):
        t.ln([(x + 5, y), (x + 5, y - 19)], 2.8, c, 3, 1).el(x, y, 6.4, 5, c, 4, 1.4)
    t.end(0.12)


@mv('piano', 300, 250)
def _(t):
    c, d = '#3f2a4a', '#5a3d68'
    q = [(-116, -106), (-122, -196), (-96, -232), (-40, -240), (20, -222), (60, -190), (112, -176), (120, -120), (118, -106)]
    t.sh(q, tn(c, 0.6), 3, 6, True).sh((np.array(q) - np.mean(q, 0)) * 0.95 + np.mean(q, 0), d, 4, 1, True).sh((np.array(q) - np.mean(q, 0)) * 0.84 + np.mean(q, 0), tn(d, 1.25), 5, 0.6, True)   # lid
    t.ln([(70, -106), (78, -186)], 5, G2, 4, 2)
    for i in range(12):
        t.ln([(-92 + i * 15, -112), (-88 + i * 13, -128 - (11 - i) * 3)], 1.4, G1, 3, 0.4)
    t.sh([(-126, -78), (-118, -114), (118, -114), (126, -78)], tn(c, 0.7), 4, 5).sh([(-120, -82), (-113, -110), (113, -110), (120, -82)], d, 5, 1)
    t.rc(-40, -146, 40, -108, G3, 4, 2, 3).rc(-37, -143, 37, -110, '#fff6de', 5, 1, 0.8).ln([(0, -143), (0, -110)], 1.6, '#c9b48a', 3, 0.4)
    for x in (-20, 18):
        for y in (-134, -126, -118):
            t.ln([(x - 13, y), (x + 13, y)], 1.4, '#8a7a6a', 3, 0.2)
    t.sh([(-108, -72), (-102, -90), (102, -90), (108, -72)], '#fffaf0', 5, 3)
    for i in range(22):
        x = -100 + i * 9.4
        t.ln([(x * 1.05, -73), (x, -89)], 1.2, '#9a8a80', 3, 0.2)
        if i % 7 not in (2, 6):
            t.sh([(x + 2.6, -79), (x + 7.4, -79), (x + 7, -89), (x + 3, -89)], '#2a2030', 4, 0.8)
    t.rc(-128, -76, 128, -60, tn(c, 0.8), 5, 4, 6).rc(-124, -73, 124, -69, tn(d, 1.3), 5, 1, 0.5)
    for x in (-108, 108):
        t.sh([(x - 11, -62), (x + 11, -62), (x + 6, -12), (x - 6, -12)], c, 4, 5).el(x, -6, 7, 7, G2, 4, 3)
    t.ln([(0, -60), (0, -14)], 8, c, 4, 3).rc(-20, -14, 20, -4, G2, 4, 3, 3)
    for x in (-32, 32):                                                    # stool
        t.board(x - 4, -34, x + 4, 0, tn(c, 1.2), 4, 2, 4)
    t.sh([(-46, -32), (-40, -48), (40, -48), (46, -32)], '#a3243a', 5, 4, True).rc(-47, -36, 47, -28, tn(c, 1.3), 4, 3, 3).end(0.10)


@mv('estante_musica', 84, 170)
def _(t):
    for x in (-24, 24):
        t.ln([(0, -46), (x, 0)], 5, '#4a4a58', 3, 3)
    t.ln([(0, -46), (0, -2)], 5, '#4a4a58', 3, 3).ln([(0, -112), (0, -40)], 5.4, G2, 4, 2.4)
    t.sh([(-34, -106), (-38, -156), (38, -156), (34, -106)], '#5a3a24', 4, 4, grain='madeira').sh([(-29, -110), (-33, -151), (-1, -153), (-1, -112)], '#fff6de', 5, 1).sh([(29, -110), (33, -151), (1, -153), (1, -112)], '#fff6de', 6, 1)
    for x in (-17, 17):
        for y in (-142, -133, -124):
            t.ln([(x - 11, y), (x + 11, y)], 1.3, '#8a7a6a', 3, 0.2)
        t.el(x - 4, -130, 2.6, 2, '#33283c', 3, 0.3).el(x + 6, -138, 2.6, 2, '#33283c', 3, 0.3)
    t.board(-38, -110, 38, -102, OAK, 5, 2, 3).end(0.14)


@mv('timpano', 140, 140)
def _(t):
    for x in (-40, 0, 40):
        t.ln([(x * 0.7, -46), (x, -4)], 7, '#4a4a58', 3, 3).el(x, -4, 6, 5, G2, 4, 2)
    a = np.linspace(0, np.pi, 40)
    q = np.concatenate([np.stack([np.cos(a) * 60, -94 + np.sin(a) * 68], 1)])
    t.sh(q, '#7a3a1c', 4, 6).sh((q - [0, -94]) * 0.95 + [0, -94], '#c9743a', 5, 1.2).sh((q - [0, -94]) * [0.5, 0.8] + [-14, -94], '#e29a58', 6, 0.6)
    for x in np.linspace(-52, 52, 6):
        t.ln([(x, -98), (x * 0.92, -72)], 4, G2, 4, 1.6)
    t.el(0, -98, 63, 15, G4, 4, 4).el(0, -100, 60, 13, '#fff6e2', 5, 0.8).el(0, -100, 34, 7, '#f1e2c4', 6, 0.4)
    t.ln([(-30, -108), (24, -128)], 4, PINE, 3, 1.4).el(-34, -106, 8, 7, '#d8483a', 4, 2).ln([(34, -106), (-8, -126)], 4, PINE, 3, 1.4).el(38, -104, 8, 7, '#d8483a', 4, 2)
    t.end(0.12)


@mv('harpa', 130, 220)
def _(t):
    t.sh([(-46, 0), (-42, -14), (42, -14), (46, 0)], G4, 4, 4).sh([(-42, -2), (-38, -11), (38, -11), (42, -2)], G2, 5, 0.8)
    neck, body = curve([(-44, -196), (-18, -206), (6, -186), (30, -178), (46, -160)]), curve([(2, -16), (30, -90), (46, -160)])
    for i in range(10):
        u = (i + 1) / 11
        a, b = neck[int(u * (len(neck) - 1))], body[int(u * (len(body) - 1))]
        t.ln([a, b], 1.7, '#fff6de', 3, 0.6)
    t.ln([(-30, -14), (-36, -100), (-44, -196)], 14, G4, 4, 5, True).ln([(-30, -14), (-36, -100), (-44, -196)], 9, G1, 5, 1, True)
    t.ln([(-44, -196), (-18, -206), (6, -186), (30, -178), (46, -160)], 15, G4, 4, 5, True).ln([(-44, -196), (-18, -206), (6, -186), (30, -178), (46, -160)], 10, G1, 5, 1, True)
    t.ln([(46, -160), (30, -90), (2, -16)], 17, '#5a3a24', 4, 5, True, grain='madeira').ln([(46, -160), (30, -90), (2, -16)], 11, '#c48c4f', 5, 1, True, grain='madeira')
    t.el(-46, -202, 10, 10, G1, 4, 3).star(-46, -202, 7, '#fffbe0', 4, 5, 0.46, 0.6).end(0.12)


@mv('podio', 160, 70)
def _(t):
    t.rc(-68, -22, 68, 0, '#6d2a34', 4, 4, 5).rc(-64, -19, 64, -3, '#8c3a45', 5, 3, 0.8)
    t.sh([(-62, -22), (-54, -38), (54, -38), (62, -22)], '#c22f45', 5, 3).rc(-60, -26, 60, -18, G2, 4, 2, 2.4).stitch([(-50, -30), (50, -30)], G1, 2, 6, 5).end(0.1)


# ------------------------------------------------------------------ clocks

@mv('bancada_relogio', 256, 210)
def _(t):
    c = '#2f7f86'
    t.board(-108, -84, -44, 0, tn(c, 0.86), 4, 3, 5).board(44, -84, 108, 0, tn(c, 0.86), 5, 3, 5)
    for d in (-1, 1):
        for j in range(4):
            t.drawer(d * 76 - 29, -80 + j * 19, d * 76 + 29, -62 + j * 19, c, seed=j + 3)
    t.sh([(-120, -86), (-110, -106), (110, -106), (120, -86)], tn(PINE, 1.08), 6, 4, grain='madeira', force=1.7).board(-122, -88, 122, -77, PINE, 7, 3, 4)
    t.gear(-84, -122, 24, 10, '#c9964f', 4, spokes=4).gear(-46, -112, 15, 8, '#8d97a6', 6, spokes=4)
    t.rc(-22, -140, 30, -98, '#5a3a24', 4, 4, 4, grain='madeira').clock(4, -119, 17, G2, '#fff4d8', (2, 50), 4)
    t.rc(44, -104, 74, -98, G3, 4, 2, 3).ln([(58, -102), (60, -148), (36, -164)], 4, G2, 4, 2).el(26, -160, 17, 17, G4, 4, 3).el(26, -160, 13.6, 13.6, '#cfeaf6', 5, 0.8).soft([(16, -164), (24, -171), (30, -169), (20, -156)], '#ffffff', 0.7, 1.4)
    t.jar(94, -98, 24, 30, '#d9a441', 4).ln([(70, -98), (84, -112)], 3, '#aab4c0', 3, 1).end(0.12)


@mv('relogio_pe', 130, 370)
def _(t):
    c = '#8a4a2c'
    t.board(-46, -54, 46, 0, c, 4, 4, 6).drawer(-36, -46, 36, -12, c).board(-52, -8, 52, 0, tn(c, 0.8), 4, 2, 3)
    t.board(-36, -232, 36, -52, tn(c, 1.06), 5, 3, 6).rc(-26, -222, 26, -64, G3, 4, 3, 1.6).rc(-23, -219, 23, -67, '#2a1a20', 5, 2, 0.8)
    t.ln([(0, -219), (8, -122)], 3, G1, 3, 1.4).el(9, -112, 16, 16, G4, 4, 3).el(9, -112, 13.6, 13.6, G1, 5, 0.6)
    for x, y in ((-12, -150), (14, -168)):
        t.ln([(x, -219), (x, y)], 1.4, G2, 3, 0.4).rc(x - 4, y, x + 4, y + 26, G2, 4, 2, 1.4)
    t.soft([(-20, -212), (-10, -212), (-16, -80), (-21, -80)], '#cfe6f6', 0.35, 3, False)
    t.board(-50, -326, 50, -230, c, 6, 4, 7).board(-56, -240, 56, -226, tn(c, 1.15), 5, 3, 4)
    t.sh([(-60, -322), (-40, -346), (-18, -352), (0, -362), (18, -352), (40, -346), (60, -322)], c, 5, 5, grain='madeira').rc(-60, -330, 60, -318, tn(c, 1.2), 6, 3, 4)
    t.clock(0, -280, 38, G2, '#fff4d8', (8, 20), 3).el(0, -364, 7, 7, G1, 4, 3).el(-52, -334, 6, 6, G1, 4, 2.4).el(52, -334, 6, 6, G1, 4, 2.4).end(0.14)


@mv('ampulheta', 130, 230)
def _(t):
    for x in (-44, 44):
        t.beam(x - 6, -204, x + 6, -14, OAK, 4, 4)
    q = np.array([(-36, -196), (-38, -158), (-26, -130), (-5, -110), (-26, -88), (-38, -60), (-36, -22), (36, -22), (38, -60), (26, -88), (5, -110), (26, -130), (38, -158), (36, -196)])
    c = np.array([0, -110])
    t.sh(q, '#5f93a8', 4, 4).sh((q - c) * [0.94, 0.97] + c, '#d9f0f5', 5, 0.8)
    t.sh([(-30, -158), (-10, -162), (12, -158), (30, -160), (22, -134), (3, -113), (-3, -113), (-22, -134)], '#e9b93a', 5, 0.8).ln([(0, -112), (0, -44)], 3, '#e9b93a', 3, 0.4).sh([(-33, -26), (-30, -40), (-12, -54), (0, -62), (12, -54), (30, -40), (33, -26)], '#e9b93a', 6, 0.8, True)
    t.soft([(-30, -190), (-22, -190), (-28, -150), (-32, -156)], '#ffffff', 0.7, 2).soft([(-28, -74), (-22, -82), (-26, -36), (-31, -38)], '#ffffff', 0.55, 2)
    for y in (-206, -4):
        t.rc(-56, y - 17, 56, y + 4, tn(OAK, 0.55), 4, 5, 5, grain='madeira').rc(-53, y - 14, 53, y + 1, PINE, 5, 4, 1, grain='madeira', force=1.7).dots([(x, y - 6) for x in (-44, 0, 44)], 3.4, G1, 1.4)
    t.end(0.14)


# ------------------------------------------------------------------ the sea

@mv('escada_caracol', 270, 660)
def _(t):
    n, rise, turn_ = 26, 25, 2 * np.pi / 13
    P_ = [(i, i * turn_ + 0.35, -10 - i * rise) for i in range(n)]
    pt = lambda a, y, r_: (np.cos(a) * r_, y + np.sin(a) * r_ * 0.19)

    def step(i, a, y, k):
        a0, a1 = a - turn_ * 0.56, a + turn_ * 0.56
        t.sh([(np.cos(a) * 6, y + 6), pt(a0, y + 9, 116), pt(a1, y + 9, 116), (np.cos(a) * 6, y + 6)], tn('#27506e', k), i, 3, grain='madeira')
        t.sh([(-6, y), pt(a0, y, 118), pt(a, y, 122), pt(a1, y, 118), (6, y)], tn('#6fa6cf', k), i, 2, grain='madeira', force=1.5).ln([pt(a0, y + 5, 118), pt(a, y + 5, 122), pt(a1, y + 5, 118)], 9, tn('#3f78a8', k), i, 1.4)
    for i, a, y in P_:
        if np.sin(a) < 0:
            step(i, a, y, 0.66)
    t.rc(-13, -655, 13, 0, '#c3ccd6', 4, 3, 6).rc(-10, -655, 10, 0, '#fbf8f0', 5, 2, 0.8)
    for y in range(-600, 0, 100):
        t.rc(-16, y - 6, 16, y + 6, G2, 4, 3, 3)
    front = [p for p in P_ if np.sin(p[1]) >= 0]
    for i, a, y in front:
        step(i, a, y, 0.9 + 0.14 * np.sin(a))
    for i, a, y in front:
        q = pt(a, y, 112)
        t.ln([q, (q[0], q[1] - 58)], 4, '#fbf8f0', 3, 2)
    for (i, a, y), (j, b, z) in zip(front, front[1:]):
        if j == i + 1:
            t.ln([pt(a, y - 58, 112), pt((a + b) / 2, (y + z) / 2 - 58, 114), pt(b, z - 58, 112)], 8, G2, 4, 2.4, True)
    t.end(0.10)


@mv('lente', 280, 410)
def _(t):
    t.rc(-92, -26, 92, 0, '#4a5564', 3, 5, 6).rc(-88, -22, 88, -4, '#7f8a9a', 4, 4, 1).sh([(-66, -26), (66, -26), (48, -96), (-48, -96)], '#4a5564', 4, 6).sh([(-60, -28), (60, -28), (44, -93), (-44, -93)], '#8d97a6', 5, 1)
    t.gear(0, -58, 25, 11, '#c9964f', 4, spokes=5).ln([(60, -56), (100, -56), (100, -34)], 7, '#4a5564', 4, 3).el(100, -30, 8, 8, RED, 4, 3)
    t.rc(-84, -116, 84, -94, G4, 5, 5, 5).rc(-81, -113, 81, -97, G1, 6, 4, 1)
    q = np.array([(-70, -116), (-92, -170), (-98, -214), (-92, -258), (-70, -312), (70, -312), (92, -258), (98, -214), (92, -170), (70, -116)])
    c = np.array([0, -214])
    t.sh(q, '#2f7f9a', 4, 7).sh((q - c) * 0.955 + c, '#9fe0ee', 5, 1.4)
    for i, v in enumerate(np.linspace(-0.88, 0.88, 11)):                   # prisms around the lamp
        w, y = 90 * np.sqrt(1 - (v * 0.72) ** 2), -214 + v * 96
        if abs(v) > 0.3:
            t.rc(-w, y - 6.4, w, y + 6.4, ['#d9f6fb', '#7fcfe4'][i % 2], i, 6, 1.4)
    t.el(0, -214, 58, 50, '#5fb9d2', 5, 2).el(0, -214, 53, 45, '#e8fbff', 6, 0.8).el(0, -214, 38, 32, '#fff0a8', 5, 1).el(0, -214, 25, 21, '#ffe06a', 5, 0.8).el(0, -214, 12, 10, '#ffffff', 5, 0.6)
    t.soft([(-78, -262), (-62, -286), (-56, -270), (-76, -200), (-84, -200)], '#ffffff', 0.6, 4)
    for x in (-84, 84):
        t.ln([(x, -114), (x * 1.16, -214), (x, -314)], 7, G2, 4, 3, True)
    t.rc(-82, -326, 82, -308, G4, 5, 5, 5).rc(-79, -323, 79, -311, G1, 6, 4, 1)
    a = np.linspace(np.pi, 2 * np.pi, 34)
    t.sh(np.stack([np.cos(a) * 76, -326 + np.sin(a) * 54], 1), '#7c1c1c', 4, 6).sh(np.stack([np.cos(a) * 71, -328 + np.sin(a) * 49], 1), RED, 5, 1.2)
    for x in (-34, 0, 34):
        t.ln([(x * 1.6, -328), (x * 0.6, -374)], 3, '#f08a78', 3, 0.6)
    t.ln([(0, -378), (0, -396)], 5, G2, 4, 2).el(0, -400, 8, 8, G1, 4, 3).end(0.08)


@mv('luneta', 190, 230)
def _(t):
    for x in (-56, 0, 56):
        t.ln([(0, -112), (x, 0)], 10, tn(OAK, 0.6), 4, 4, grain='madeira').ln([(0, -112), (x, -2)], 6, PINE, 5, 0.8, grain='madeira')
    t.ln([(-28, -50), (28, -50)], 4, G2, 3, 1.6).el(0, -114, 14, 14, G4, 4, 4).el(0, -114, 11, 11, G2, 5, 0.8)
    P2 = lambda q: turn(np.array(q, np.float32) + (0, -132), 0.46, (0, -132))
    t.sh(P2([(-74, -9), (-74, 9), (0, 12), (0, -12)]), G4, 4, 5).sh(P2([(-72, -7), (-72, 7), (0, 10), (0, -10)]), G2, 5, 0.8)
    t.sh(P2([(-4, -15), (-4, 15), (62, 18), (62, -18)]), '#22336f', 4, 5).sh(P2([(-2, -13), (-2, 13), (60, 16), (60, -16)]), '#3a6cb4', 5, 0.8)
    for x, w in ((-76, 7), (-36, 7), (-4, 9), (58, 10)):
        h = 11 if x < -40 else 13 if x < -10 else 17 if x < 20 else 21
        t.sh(P2([(x, -h), (x + w, -h), (x + w, h), (x, h)]), G1, 5, 2.6)
    t.soft(P2([(-68, -5), (56, -11), (56, -7), (-68, -2)]), '#ffffff', 0.5, 2, False).end(0.12)


@mv('rede', 350, 230)
def _(t):
    for x in (-150, 150):
        t.beam(x - 9, -214, x + 9, 0, '#8a6a4a', 5, 6).rc(x - 13, -178, x + 13, -160, '#e2cf9e', 4, 3, 3)
    q = np.concatenate([curve([(-138, -170), (-70, -128), (0, -114), (70, -128), (138, -170)]), curve([(138, -166), (84, -78), (0, -48), (-84, -78), (-138, -166)])])
    t.sh(q, '#7a5a3a', 4, 5).sh((q - q.mean(0)) * 0.96 + q.mean(0), '#e9d6a4', 5, 1, force=1.6)
    for i in range(9):
        t.ln([(-112 + i * 28, -152 + 26 * np.cos((i - 4) * 0.42)), (-100 + i * 25, -70 + 0 * i - 26 * abs(i - 4) / 4 * 0.9)], 1.8, '#b8955a', 3, 0.5)
    for u in (0.3, 0.6):
        Z = curve([(-128, -168), (-76, -128 + 46 * u), (0, -112 + 56 * u), (76, -128 + 46 * u), (128, -168)])
        t.ln(Z, 5, [RED, TEAL_][int(u > 0.5)], 3, 1)
    t.sh([(58, -138), (74, -158), (108, -164), (120, -148), (96, -128)], '#2f6f9e', 4, 3.4, True).sh([(63, -138), (77, -154), (105, -159), (114, -148), (94, -132)], '#7fc0e0', 5, 0.8, True)
    t.star(-40, -112, 21, '#a83f22', 4, 5, 0.52, 3).star(-40, -112, 18, '#f08a5a', 5, 5, 0.52, 0.8)
    hem = curve([(138, -166), (84, -78), (0, -48), (-84, -78), (-138, -166)])[::-1]
    for x in np.linspace(-96, 96, 17):
        y = np.interp(x, hem[:, 0], hem[:, 1])
        t.ln([(x, y - 3), (x + 1, y + 15)], 2.6, '#e2cf9e', 3, 0.8)
    t.end(0.10)


@mv('mesa_mapas', 240, 170)
def _(t):
    t.table(218, -86, 22, '#a8713c')
    t.sh([(-70, -106), (62, -108), (76, -88), (74, -46), (56, -52), (36, -44), (-54, -46), (-72, -52), (-82, -88)], '#a8834e', 4, 3.4).sh([(-68, -104), (60, -106), (73, -88), (71, -50), (56, -55), (36, -48), (-54, -50), (-70, -55), (-78, -88)], '#f3e2b4', 5, 0.8, force=1.6)
    t.sh([(-50, -84), (-30, -100), (0, -98), (6, -84), (-20, -74)], '#8fc4b4', 4, 0.8, True).sh([(16, -76), (36, -92), (56, -84), (48, -66), (24, -64)], '#8fc4b4', 4, 0.8, True).stitch([(-36, -84), (0, -72), (34, -78)], RED, 2.4, 5, 4, 0.6, True)
    for i, (x, c) in enumerate(((84, '#e9d6a4'), (92, '#f6ecd2'))):
        t.rc(x - 9, -146 + i * 8, x + 9, -98, tn(c, 0.6), 4, 6, 3).rc(x - 7.6, -144 + i * 8, x + 7.6, -99, c, 5, 5, 0.6).rc(x - 9, -122, x + 9, -116, RED, 4, 1, 1)
    p = t.q((-94, -130))
    lantern(t.i, p[0], p[1], 1.0 * t.k, '#8a6424')
    t.m = np.maximum(t.m, rr(*t.q((-114, -160)), *t.q((-74, -104)), 4))
    compass(t, 34, -100, 9)
    t.sh([(-60, 0), (-64, -44), (-24, -44), (-28, 0)], '#8a5a34', 4, 4, grain='madeira')
    for i, (x, h) in enumerate(((-56, 74), (-44, 66), (-32, 78))):
        t.rc(x - 5, -h, x + 5, -40, ['#e9d6a4', '#f6ecd2', '#dcc490'][i], i, 4, 2)
    t.rc(-66, -46, -22, -36, OAK, 5, 2, 3).end(0.12)


@mv('ancora', 150, 230)
def _(t):
    c, d = '#33485c', '#5f7f98'
    f = lambda q, a=0.16: turn(np.array(q, np.float32), a, (0, -20))
    a = np.linspace(0.12 * np.pi, 0.88 * np.pi, 30)
    arc = np.stack([np.cos(a) * 62, -74 + np.sin(a) * 62], 1)
    for w, col, th in ((19, c, 6), (12, d, 1.2)):
        t.ln(f(arc), w, col, 4, th).ln(f([(0, -14), (0, -178)]), w, col, 5, th)
    for s_ in (-1, 1):
        q = [(s_ * 58, -50), (s_ * 80, -62), (s_ * 62, -88), (s_ * 40, -64)]
        t.sh(f(q), c, 4, 4).sh(f((np.array(q) - np.mean(q, 0)) * 0.8 + np.mean(q, 0)), d, 5, 0.8)
    t.ln(f([(-42, -160), (42, -160)]), 15, '#5a3a24', 4, 5, grain='madeira').ln(f([(-40, -160), (40, -160)]), 9, OAK, 5, 0.8, grain='madeira')
    b = np.linspace(0, 2 * np.pi, 40)
    t.ln(f(np.stack([np.cos(b) * 17, -196 + np.sin(b) * 17], 1)), 9, c, 4, 4).ln(f(np.stack([np.cos(b) * 17, -196 + np.sin(b) * 17], 1)), 4.4, d, 5, 0.6)
    t.ln(f([(12, -190), (34, -150), (4, -120), (-18, -96), (10, -72), (22, -40), (44, -14)]), 8, '#8a6a3a', 4, 4, True).ln(f([(12, -190), (34, -150), (4, -120), (-18, -96), (10, -72), (22, -40), (44, -14)]), 5, '#e2cf9e', 5, 0.8, True)
    t.dots([tuple(f([(x, y)])[0]) for x, y in ((-3, -60), (4, -48), (-44, -48), (-36, -36))], 4.6, '#e8d8b8', 1.6).end(0.14)


@mv('mesa_barril', 130, 140)
def _(t):
    v = np.linspace(0, 1, 20)
    hw, Y = 34 + 11 * np.sin(np.pi * v), -v * 82
    t.sh(np.concatenate([np.stack([-hw, Y], 1), np.stack([hw, Y], 1)[::-1]]), NUT, 4, 6, grain='madeira')
    for i in range(6):
        a, b = np.sin(np.pi * (i / 6 - 0.5)), np.sin(np.pi * ((i + 1) / 6 - 0.5))
        t.sh(np.concatenate([np.stack([hw * a + 0.8, Y], 1), np.stack([hw * b - 0.8, Y], 1)[::-1]]), [PINE, '#b67b42', '#d6a062'][i % 3], i, 2, grain='madeira', force=1.7)
    for y in (-14, -66):
        w = 34 + 11 * np.sin(np.pi * -y / 82) + 2
        t.rc(-w, y - 5, w, y + 5, '#5d6470', 4, 2, 3)
    t.sh([(-56, -84), (-46, -100), (46, -100), (56, -84)], '#d6a062', 5, 4, grain='madeira', force=1.6).board(-58, -86, 58, -77, OAK, 6, 4, 4)
    t.rc(-32, -122, -8, -92, '#5d6470', 4, 4, 3).rc(-30, -120, -10, -94, '#aab4c0', 5, 3, 0.8).ln([(-8, -116), (2, -112), (-8, -98)], 4, '#5d6470', 3, 1.6, True).el(-20, -121, 11, 4, '#fff6e2', 4, 1)
    for i, (x, a) in enumerate(((16, -0.2), (28, 0.1), (40, 0.36))):
        t.sh(turn(rect(x - 8, -103, x + 8, -90), a, (x, -90)), '#fffaf0', i, 1.6).star(x, -97, 4, [RED, '#33283c', RED][i], 3, 4, 0.4, 0.3)
    t.end(0.14)


# ------------------------------------------------------------------ mail wagon

@mv('escaninho', 280, 290)
def _(t):
    c = '#8a5a34'
    t.board(-128, -262, 128, 0, c, 4, 5, 8).rc(-116, -250, 116, -66, '#2f1c12', 5, 2, 0.8, grain='madeira')
    r_ = np.random.default_rng(5)
    for j in range(4):
        for i in range(6):
            x, y = -116 + i * 38.7, -204 + j * 46
            for k in range(int(r_.integers(0, 5))):
                h = r_.uniform(20, 32)
                u = x + 6 + k * 5.6 + r_.uniform(0, 2)
                t.sh([(u, y - 2), (u + 1.6, y - h), (u + 20, y - h - 1), (u + 19, y - 2)], ['#fff6de', '#fbe3c0', '#dff0fb', '#f6c2b4', '#e4efc8'][int(r_.integers(5))], k + i, 1.6)
        t.board(-120, -206 + j * 46 + 1, 120, -198 + j * 46 + 1, tn(c, 1.2), j + 3, 1, 2.6)
    for i in range(7):
        t.board(-119 + i * 38.7, -254, -113 + i * 38.7, -62, tn(c, 1.12), i + 2, 1, 2.6)
    for j in range(4):
        for i in range(6):
            t.rc(-116 + i * 38.7 + 12, -204 + j * 46 + 0.6, -116 + i * 38.7 + 28, -204 + j * 46 + 6.6, G1, 4, 1, 0.8)
    for i in range(3):
        t.drawer(-118 + i * 79, -58, -118 + i * 79 + 77, -14, tn(c, 1.08), seed=i + 3)
    t.board(-136, -276, 136, -254, tn(c, 1.16), 6, 5, 6).board(-134, -10, 134, 0, tn(c, 0.8), 6, 2, 3)
    t.rc(-52, -290, 52, -260, '#7c1c1c', 4, 6, 4).rc(-49, -287, 49, -263, RED, 5, 5, 0.8).ln([(-20, -271), (-4, -281), (14, -278), (16, -270), (-2, -268)], 4.4, G1, 4, 1.2, True).star(36, -275, 7, G1, 4, 5, 0.46, 0.8).star(-36, -275, 7, G1, 4, 5, 0.46, 0.8)
    t.end(0.12)


@mv('mesa_triagem', 290, 190)
def _(t):
    t.table(264, -86, 24, '#3f78a8', leg='#355f88')
    r_ = np.random.default_rng(4)
    for x, n in ((-94, 6), (-56, 4), (24, 5)):                             # bundles of letters
        for k in range(n):
            t.rc(x - 19 + r_.uniform(-2, 2), -102 - k * 5.4, x + 19 + r_.uniform(-2, 2), -97 - k * 5.4, ['#fff6de', '#fbe3c0', '#dff0fb'][k % 3], k, 1, 1.4)
        t.rc(x - 3, -98 - n * 5.4, x + 3, -96, RED, 3, 0.5, 0.6)
    t.letter(66, -100, 40, 24, 0.18).letter(98, -96, 38, 24, -0.12, '#dff0fb', BLUE, 5)
    t.rc(-22, -108, 4, -96, '#5a3a24', 4, 2, 3).rc(-20, -110, 2, -104, '#c22f3a', 5, 1, 0.8)   # ink pad and stamp
    t.sh([(-24, -116), (6, -116), (2, -128), (-20, -128)], '#33283c', 4, 3).sh([(-16, -127), (-2, -127), (-3, -150), (-15, -150)], '#8a5a34', 5, 2.6, grain='madeira').el(-9, -156, 13, 12, '#5a3a24', 4, 3.4, grain='madeira').el(-9, -156, 11, 10, '#c48c4f', 5, 0.8, grain='madeira')
    t.rc(78, -146, 120, -108, '#8a5a34', 4, 3, 4).rc(80, -144, 118, -110, '#d6a062', 5, 2, 0.6).ln([(99, -145), (99, -109)], 3, CREAM_, 3, 0.6).ln([(79, -127), (119, -127)], 3, CREAM_, 3, 0.6)
    t.rc(-44, -72, 44, -34, '#2f5f8a', 4, 2, 3, grain='madeira').rc(-26, -60, 26, -54, '#1a2c44', 4, 2, 0.6).letter(-4, -58, 30, 14, 0.5, seal=None).end(0.12)


# ------------------------------------------------------------------ the ice

@mv('treno', 256, 150)
def _(t):
    t.ln([(-112, -56), (-122, -30), (-104, -8), (-60, -4), (100, -4)], 9, G4, 4, 4, True).ln([(-112, -56), (-122, -30), (-104, -8), (-60, -4), (100, -4)], 5, G1, 5, 0.8, True)
    for x in (-62, 0, 62):
        t.ln([(x, -8), (x + 6, -36)], 7, G3, 4, 3)
    q = [(-104, -62), (-86, -40), (84, -38), (104, -58), (110, -102), (92, -106), (78, -70), (-30, -66), (-74, -72), (-92, -88), (-110, -84)]
    t.sh(q, '#7c1c1c', 4, 6, True).sh((np.array(q) - np.mean(q, 0)) * 0.94 + np.mean(q, 0), RED, 5, 1.2, True)
    t.stitch([(-84, -52), (-20, -49), (74, -48), (94, -68)], G1, 2.6, 8, 6, 0.9, True)
    t.rc(-22, -92, 72, -66, '#1f5c57', 4, 9, 4).rc(-19, -89, 69, -69, '#4fae9e', 5, 8, 0.8)
    t.rc(-68, -110, -26, -70, '#22336f', 4, 3, 4).rc(-66, -108, -28, -72, '#5a86d0', 5, 2, 0.6).ln([(-47, -109), (-47, -71)], 5, YEL, 3, 0.8).ln([(-67, -90), (-27, -90)], 5, YEL, 3, 0.8)
    for d in (-1, 1):
        t.sh([(-47, -110), (-47 + d * 14, -120), (-47 + d * 14, -106)], YEL, 4, 1.8)
    t.ln([(-112, -72), (-126, -54), (-116, -40), (-124, -26)], 4, '#e2cf9e', 3, 1.4, True)
    t.star5(20, -52, 9, YEL).end(0.12)


@mv('bancada_gemas', 270, 210)
def _(t):
    c = '#6a65a8'
    t.table(244, -86, 24, '#8a84c4', leg=c)
    t.board(-104, -40, 104, -32, tn(c, 0.8), 4, 2, 3).gem(-72, -40, 15, 30, '#e0576f', 3).gem(-36, -40, 13, 24, '#f2b632', 5).gem(48, -40, 16, 32, '#48c9b0', 7).gem(84, -40, 12, 22, '#6f8cf0', 9)
    t.sh([(-60, -90), (-52, -104), (30, -104), (38, -90)], '#3a1f58', 4, 2.4).sh([(-56, -92), (-49, -102), (27, -102), (34, -92)], '#7a4a9a', 5, 0.6)
    for x, k, col in ((-40, 0.8, '#ff6f86'), (-14, 1.0, '#5ad8f0'), (12, 0.8, '#ffd24a')):
        t.gem(x, -94, 11 * k, 25 * k, col, int(x) % 5 + 3)
    t.rc(58, -100, 92, -94, G3, 4, 2, 3).ln([(76, -98), (80, -146), (50, -164)], 4.4, G2, 4, 2).el(40, -160, 19, 19, G4, 4, 3).el(40, -160, 15.6, 15.6, '#cfeaf6', 5, 0.8).soft([(29, -164), (38, -172), (46, -170), (34, -154)], '#ffffff', 0.7, 1.4)
    t.ln([(-100, -98), (-74, -114)], 5, PINE, 3, 2, grain='madeira').rc(-80, -126, -64, -108, '#8d97a6', 4, 2, 3)
    p = t.q((104, -96))
    cluster(t.i, p[0], p[1], 0.42 * t.k, TEAL, 5, 5)
    t.end(0.10)


@mv('roda_polir', 160, 170)
def _(t):
    for d in (-1, 1):
        t.ln([(d * 22, -88), (d * 58, 0)], 13, '#5f5a9a', 4, 5, grain='madeira')
    t.board(-52, -34, 52, -24, '#7a74b8', 5, 2, 4)
    t.el(0, -92, 52, 52, '#6f7488', 4, 6, grain='pedra').el(0, -92, 48, 48, '#c3c8d8', 5, 1.2, grain='pedra', force=1.7).el(0, -92, 34, 34, '#aeb4c8', 6, 0.8, grain='pedra').el(0, -92, 11, 11, G4, 4, 3).el(0, -92, 8, 8, G1, 5, 0.6)
    for a in np.arange(6) * np.pi / 3:
        t.ln([(np.cos(a) * 16, -92 + np.sin(a) * 16), (np.cos(a) * 31, -92 + np.sin(a) * 31)], 3, '#8f96ac', 3, 0.5)
    t.rc(-60, -70, 60, -46, '#4a4680', 4, 5, 5, grain='madeira').rc(-56, -67, 56, -50, '#8a84c4', 5, 4, 0.8, grain='madeira').rc(-50, -70, 50, -64, '#6fd0e8', 4, 2, 0.8)
    t.ln([(0, -24), (0, -8)], 5, '#5f5a9a', 3, 2).rc(-22, -8, 22, 0, '#7a74b8', 4, 2, 3)
    for i, (x, y) in enumerate(((52, -126), (64, -116), (60, -138), (72, -128), (48, -142))):
        t.star(x, y, 6 - i % 2, ['#fff3b0', '#ffd24a'][i % 2], 3, 4, 0.3, 0.8)
    t.end(0.12)


# ------------------------------------------------------------------ bindery

@mv('prensa', 210, 310)
def _(t):
    c, d = '#2f3644', '#5a6478'
    t.rc(-88, -36, 88, 0, tn(c, 0.8), 3, 5, 7).rc(-84, -32, 84, -4, d, 4, 4, 1).star(0, -18, 11, G1, 4, 5, 0.46, 1)
    for x in (-70, 70):
        t.rc(x - 14, -236, x + 14, -30, c, 4, 4, 6).rc(x - 10, -234, x + 10, -34, d, 5, 3, 1)
        for y in (-190, -130, -70):
            t.el(x, y, 6, 6, G2, 4, 2)
    t.sh([(-92, -232), (-80, -258), (-30, -270), (30, -270), (80, -258), (92, -232)], c, 5, 7).sh([(-86, -235), (-76, -254), (-28, -265), (28, -265), (76, -254), (86, -235)], d, 6, 1)
    compass(t, 0, -250, 14) if False else None
    t.rc(-10, -300, 10, -128, '#4a4a58', 4, 2, 4)
    for y in np.arange(-226, -132, 9):
        t.ln([(-10, y + 3), (10, y - 3)], 3, '#aab4c0', 3, 0.8)
    t.ln([(-78, -292), (78, -292)], 9, G4, 4, 4).ln([(-78, -292), (78, -292)], 5, G1, 5, 0.6)
    for x in (-82, 82):
        t.el(x, -292, 11, 11, '#7c1c1c', 4, 4).el(x, -292, 9, 9, RED, 5, 0.6)
    t.el(0, -292, 14, 14, G4, 4, 3).el(0, -292, 11, 11, G2, 5, 0.6)
    t.rc(-54, -132, 54, -112, c, 5, 3, 5).rc(-50, -129, 50, -115, d, 6, 2, 0.8)
    t.pile(0, -36, [(92, 19, '#a8262c', 0), (84, 17, '#27437e', 2), (90, 20, '#2f8570', -2), (80, 18, '#d98a2a', 0)])
    t.end(0.12)


@mv('bancada_cola', 280, 200)
def _(t):
    t.table(254, -86, 24, '#a8713c')
    t.board(-108, -40, 108, -32, tn(OAK, 0.8), 4, 2, 3).pile(-66, -40, [(60, 12, '#6a3482', 0), (54, 11, YEL, 2)]).spines(20, 98, -40, 40, 5)
    t.rc(-44, -118, 34, -96, '#5a1418', 4, 3, 4).rc(-42, -116, 32, -98, '#a8262c', 5, 2, 0.8).rc(-36, -112, 34, -102, '#f6e8c6', 5, 1, 0.6)     # the bandaged book
    for x in (-24, 10):
        t.rc(x - 6, -120, x + 6, -95, '#fffaf0', 4, 1, 1.4)
    t.ln([(-14, -112), (0, -104)], 5, '#fffaf0', 4, 1).ln([(0, -112), (-14, -104)], 5, '#fffaf0', 4, 1)
    for x, c in ((60, '#d8a24a'), (92, '#e9dcc0')):                        # glue pots
        t.rc(x - 14, -122, x + 14, -96, '#5a606e', 4, 4, 3).rc(x - 12, -120, x + 12, -98, '#8d97a6', 5, 3, 0.6).el(x, -121, 13, 4, c, 4, 1).sh([(x - 11, -120), (x - 8, -106), (x - 4, -112), (x + 1, -104), (x + 6, -120)], c, 5, 0.6)
    t.ln([(62, -122), (78, -158)], 4.4, PINE, 3, 1.8, grain='madeira')
    t.rc(-112, -128, -72, -96, '#e2c08a', 4, 3, 3).spool(-101, -128, 17, 22, RED).spool(-82, -128, 17, 22, BLUE)
    t.ln([(-62, -98), (-50, -104)], 4, '#fff6e6', 3, 1).end(0.12)


@mv('tear', 200, 230)
def _(t):
    t.board(-84, -86, 84, -74, '#c48c4f', 4, 3, 5).sh([(-86, -84), (-76, -100), (76, -100), (86, -84)], '#d6a062', 5, 3, grain='madeira')
    for x in (-70, 70):
        t.board(x - 6, -74, x + 6, 0, '#8a5a34', 4, 2, 4)
    t.board(-66, -30, 66, -22, '#8a5a34', 5, 2, 3)
    for x in (-62, 62):
        t.rc(x - 6, -206, x + 6, -94, '#8a5a34', 4, 3, 4, grain='madeira')
        for y in np.arange(-200, -100, 8):
            t.ln([(x - 6, y + 2), (x + 6, y - 2)], 2, '#c48c4f', 3, 0.4)
        t.el(x, -211, 8, 8, G2, 4, 2.4)
    t.board(-76, -188, 76, -174, '#c48c4f', 6, 3, 5)
    for x in (-36, -18, 0, 18, 36):
        t.ln([(x, -180), (x, -96)], 2.4, '#fff6de', 3, 0.8)
    for i in range(5):
        t.rc(-46, -108 - i * 7, 46, -102 - i * 7, ['#fffaf0', '#f3e6c8'][i % 2], i, 2, 1.8)
    for x in (-36, -18, 0, 18, 36):
        t.ln([(x, -139), (x, -102)], 2.8, RED, 3, 0.6)
    t.ln([(40, -122), (72, -132), (60, -150)], 1.8, RED, 3, 0.6, True).end(0.12)


# ------------------------------------------------------------------ lamps and rugs

def lamp(t, shade):
    t.ln([(0, -236), (0, -66)], 4.4, '#5a3a24', 3, 2.4)
    t.rc(-9, -82, 9, -62, G3, 4, 3, 3)
    q = [(-14, -66), (14, -66), (40, -30), (48, -14), (-48, -14), (-40, -30)]
    c = np.mean(q, 0)
    t.sh(q, tn(shade, 0.52), 4, 5, True).sh((np.array(q) - c) * [0.93, 0.9] + c, shade, 5, 1, True).sh((np.array(q) - c) * [0.52, 0.72] + c - [9, 2], tn(shade, 1.28), 6, 0.6, True)
    t.el(0, -13, 40, 6.4, '#ffe9a6', 4, 1.4).el(0, -11, 13, 11, '#fffbe2', 5, 1)
    return t.rc(-50, -18, 50, -11, G2, 4, 3, 1.6)


for nm, c in (('vermelha', RED), ('azul', '#3a78b8'), ('verde', '#2f8f6a'), ('amarela', '#e9a63a'), ('roxa', '#7a4a9a')):
    R[f'luminaria_{nm}'] = (120, 250, False, lambda t, c=c: lamp(t, c))


@mv('lustre', 360, 320)
def _(t):
    a = np.linspace(0, 2 * np.pi, 90)
    ring_ = lambda rx, ry, y: np.stack([np.cos(a) * rx, y + np.sin(a) * ry], 1)
    t.ln([(0, -330), (0, -196)], 5, '#7a4f12', 3, 2)
    for y in range(-326, -200, 16):
        t.sh(ring(0, y + 6, 6, 9, 16), G3, 3, 1.6).sh(ring(0, y + 6, 3, 5.4, 12), '#7a4f12', 4, 0.4)
    c = [(np.cos(u) * 138, -52 + np.sin(u) * 30, np.sin(u)) for u in np.arange(8) * np.pi / 4 + np.pi / 8]
    back, front = [p for p in c if p[2] < 0], [p for p in c if p[2] >= 0]
    for x, y, _ in back:
        t.ln([(0, -190), (x * 0.5, -150), (x, y - 6)], 4, G4, 3, 1.4, True)
    t.ln(ring_(138, 30, -52)[45:], 15, G4, 4, 4).ln(ring_(138, 30, -54)[45:], 9, G2, 5, 1)
    for x, y, _ in back:
        t.el(x, y - 12, 13, 5, G4, 4, 2.4).rc(x - 6, y - 44, x + 6, y - 12, '#fff3da', 5, 2, 2)
        t.fire(x, y - 48, 0.44)
    t.el(0, -196, 20, 16, G4, 4, 5).el(-1, -198, 17, 13, G1, 5, 1).el(0, -196, 8, 7, '#c22f45', 5, 1.6)
    for x, y, _ in front:
        t.ln([(0, -190), (x * 0.5, -146), (x, y - 6)], 5.4, G4, 3, 2, True).ln([(0, -191), (x * 0.5, -147), (x, y - 7)], 2.6, G1, 4, 0.5, True)
    t.ln(ring_(138, 30, -52)[:46], 19, G4, 4, 5).ln(ring_(138, 30, -54)[:46], 13, G2, 5, 1.2).ln(ring_(138, 30, -57)[:46], 4, G0, 6, 0.4)
    for i, u in enumerate(np.linspace(0.35, np.pi - 0.35, 9)):
        x, y = np.cos(u) * 138, -46 + np.sin(u) * 30
        t.sh([(x - 6, y), (x + 6, y), (x, y + 22)], tn(['#4fb8d8', '#c22f45', '#f2b632'][i % 3], 0.6), i, 3).sh([(x - 4, y + 1), (x + 4, y + 1), (x, y + 17)], ['#8fe0f2', '#e8566c', '#ffd96e'][i % 3], i, 0.6)
    for x, y, _ in front:
        t.el(x, y - 12, 15, 6, G4, 4, 3).el(x, y - 14, 13, 4.6, G1, 5, 0.6).rc(x - 7, y - 52, x + 7, y - 14, '#fff6e2', 5, 2, 2.4)
        t.fire(x, y - 56, 0.54)


@mv('porta', 100, 180)
def _(t):
    a = np.linspace(np.pi, 0, 22)
    arch = lambda w, h: np.concatenate([[(-w, 0)], np.stack([np.cos(a) * w, -h + w - np.sin(a) * w * 0.9], 1), [(w, 0)]])
    t.sh(arch(49, 178), '#5a3420', 3, 5, grain='madeira')
    for i in range(5):
        x0, x1 = -46 + i * 18.4, -46 + (i + 1) * 18.4
        p = [q for q in arch(45.5, 174) if x0 <= q[0] <= x1]
        top = lambda x: -174 + 45.5 - np.sqrt(max(0, 45.5 ** 2 - min(45.5, abs(x)) ** 2)) * 0.9
        t.sh([(x0 + 0.6, -3), (x0 + 0.6, top(x0 + 0.6)), *[tuple(q) for q in p], (x1 - 0.6, top(x1 - 0.6)), (x1 - 0.6, -3)], ['#c48c4f', '#b67b42', '#cf9a5a', '#b8804a', '#c9945a'][i], i + 3, 1.8, grain='madeira', force=1.8)
    for y in (-138, -34):
        t.rc(-48, y - 7, 30, y + 7, '#3b4652', 4, 6, 3).rc(-46, y - 5, 28, y + 5, '#5a6878', 5, 5, 0.8).dots([(-38, y), (-14, y), (12, y)], 3, '#c9ced6', 1.2)
    t.el(0, -112, 21, 21, '#6b3f22', 4, 3.4, grain='madeira').el(0, -112, 16.5, 16.5, '#5fa6c9', 5, 1).el(0, -112, 16.5, 16.5, '#ffe08a', 6, 0.5).ln([(0, -128), (0, -96)], 4, '#8b5630', 3, 1.4).ln([(-16, -112), (16, -112)], 4, '#8b5630', 3, 1.4)
    t.el(33, -78, 7.4, 7.4, G4, 4, 3.4).el(32, -79, 5.4, 5.4, G1, 5, 0.8)


def rug(t, r_, cols, star_=None):
    for i, (k, c) in enumerate(cols):
        t.el(0, 0, r_ * k, r_ * k, tn(c, 0.62), i + 3, 2.4 if i == 0 else 1).el(0, 0, r_ * k - 2.4, r_ * k - 2.4, c, i + 4, 0.8, force=1.8)
    a = np.linspace(0, 2 * np.pi, 80)
    t.stitch(np.stack([np.cos(a) * r_ * 0.95, np.sin(a) * r_ * 0.95], 1), '#fff3da', 2.6, 9, 7, 0.8)
    if star_:
        t.star(0, 0, r_ * 0.5, tn(star_, 0.6), 5, 8, 0.56, 1.6).star(0, 0, r_ * 0.47, star_, 6, 8, 0.56, 0.6)
    return t


@mv('tapete_vermelho', 330, 330, True)
def _(t):
    n = 72
    for i in range(n):
        a = i * 2 * np.pi / n
        t.ln([(np.cos(a) * 148, np.sin(a) * 148), (np.cos(a) * 160, np.sin(a) * 160)], 4, '#f3dcae', i % 5, 1)
    rug(t, 150, ((1, '#a8262c'), (0.88, '#f3dcae'), (0.80, '#c9342f'), (0.56, '#27437e'), (0.50, '#f3dcae')), RED)


@mv('tapete_compasso', 270, 270, True)
def _(t):
    rug(t, 130, ((1, '#2f8f86'), (0.86, '#f7cf60'), (0.76, '#fff3da')))
    t.star(0, 0, 74, '#d9a441', 5, 4, 0.4, 1, np.pi / 4).star(0, 0, 92, BLUE, 6, 4, 0.28, 1.6).sh([(-13, -12), (0, -92), (13, -12)], RED, 7, 0.8).el(0, 0, 13, 13, G1, 4, 1.6)


@mv('tapete_lilas', 270, 270, True)
def _(t):
    rug(t, 130, ((1, '#6a4a9a'), (0.86, '#d9c2f0'), (0.76, '#8f6ac0'), (0.5, '#efe4fb')), '#8fe0ee')


@mv('farinha', 380, 210, True)
def _(t):
    r_ = np.random.default_rng(3)
    a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    for k, c in ((1, '#e9dcc0'), (0.86, '#f8f0dc'), (0.6, '#fffaf0')):
        j = 1 + 0.12 * np.sin(a * 3 + 1) + 0.07 * np.sin(a * 7)
        t.sh(np.stack([np.cos(a) * 160 * k * j, np.sin(a) * 78 * k * j], 1), c, 4, 1.4, True, edge=0.4)
    for _ in range(26):
        x, y = r_.uniform(-184, 184), r_.uniform(-98, 98)
        t.el(x, y, r_.uniform(2, 6), r_.uniform(2, 4), '#fffaf0', 3, 0.6)


@mv('alcapao', 150, 150, True)
def _(t):
    t.rc(-70, -70, 70, 70, '#4a2c1c', 3, 4, 4, grain='madeira')
    for i in range(4):
        t.board(-64 + i * 32.4, -64, -64 + i * 32.4 + 30.6, 64, ['#a8713c', '#b67b42'][i % 2], i + 3, 2, 2.4)
    for y in (-40, 40):
        t.rc(-66, y - 7, 66, y + 7, '#5d6470', 4, 2, 2.4).dots([(x, y) for x in (-54, -18, 18, 54)], 3, '#c9ced6', 1)
    b = np.linspace(0, 2 * np.pi, 40)
    t.ln(np.stack([np.cos(b) * 13, np.sin(b) * 13], 1), 6, G4, 4, 3).ln(np.stack([np.cos(b) * 13, np.sin(b) * 13], 1), 3, G1, 5, 0.6)


# ------------------------------------------------------------------ run

def paint(name):
    cv2.setNumThreads(1)
    if name not in R:
        import bichos                                                      # small living things
        import fachadas                                                    # the pieces that stand outdoors
        R.update(fachadas.R)
        R.update(bichos.R)
    w, h, flat, fn, k = (*R[name], None)[:5]
    k = k or K_
    Q.tela(round(w * k) + 2 * PAD, round(h * k) + 2 * PAD)
    A.W, A.H, A.xx, A.yy = L.W, L.H, L.xx, L.yy
    o = (L.W / 2, L.H / 2 if flat else L.H - PAD)
    res = []
    for bg in (0, 255):
        img = np.full((L.H, L.W, 3), bg, np.float32)
        fn(F(img, k, o, True))
        res.append(np.clip(img, 0, 255))
    e = Q.cutout(res, f'../moveis/{name}.webp', k, 0)
    top = L.H / 2 - h * k / 2 if flat else L.H - PAD - h * k                # the box of the piece: w x h, x = 0 in its middle
    return name, dict(w=w, h=h, x=round(e['x'] - (L.W / 2 / k - w / 2), 2), y=round(e['y'] - top / k, 2), pw=e['w'], ph=e['h'])


if __name__ == '__main__':
    os.makedirs(DIR, exist_ok=True)
    import bichos
    import fachadas
    R.update(fachadas.R)
    R.update(bichos.R)
    path = f'{DIR}/moveis.json'
    only = [n for n in R if not sys.argv[1:] or any(n.startswith(a) for a in sys.argv[1:])]
    with ProcessPoolExecutor(4) as ex:
        done = dict(ex.map(paint, only))
    db = json.load(open(path)) if os.path.exists(path) else {}
    db.update(done)
    json.dump({k: v for k, v in db.items() if k in R}, open(path, 'w'), indent=1, sort_keys=True)
    print(len(only), 'pieces')
