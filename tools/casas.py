"""Paints the inside of the houses: assets/plates/parede/casa_*.webp (run: python tools/casas.py [names]).

One picture per house: on the left the plain side wall (it is folded towards the viewer on both sides of the room), then the
back wall with everything that hangs on it, light included. The furniture stands in front of it (tools/moveis.py).
Units: 100 = 1 world unit; x = 0 is the middle of the room, y = 0 the floor, up is negative.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
import pecas as Q
import paredes as P
from pecas import *
from pisos_lib import *
from paredes import flame, grade, halo
from inimigos import T, curve, hexa, ring, spline
from objetos import O, G0, G1, G2, G3, G4, compass

PX = 1.05                       # pixels per unit on the walls
SIDE, BACK, HIGH = 990, 1840, 700
XL, XR, TOP = -1822, 880, -668  # what the canvas covers
WOOD = ['#a8713c', '#b67b42', '#9a6434', '#c08a4c']


def tn(c, k):
    return hexa(np.clip((rgb(c) if isinstance(c, str) else c) * k, 0, 255))


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def turn(p, a, c=(0, 0)):
    m = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
    return (np.asarray(p, np.float32) - c) @ m + c


class C(O):
    """The sheet with its origin on the floor. Small pieces only touch their own corner of the picture, so they are cheap.
    `m` (what has been glued so far) is kept only for cut-outs."""

    def __init__(s, img, k, o, cut=False):
        T.__init__(s, img, k)
        s.o = np.asarray(o, np.float32)
        s.m = np.zeros(img.shape[:2], np.float32) if cut else None

    def q(s, p):
        return np.asarray(p, np.float32) * s.k + s.o

    def put(s, draw, q, w, col, seed, th, shadow, edge, grain, force):
        pad = int(th * 5 + 8 + w)
        lo, hi = np.floor(q.min(0)).astype(int) - pad, np.ceil(q.max(0)).astype(int) + pad
        x0, y0, x1, y1 = max(0, lo[0]), max(0, lo[1]), min(s.i.shape[1], hi[0]), min(s.i.shape[0], hi[1])
        if x1 - x0 < 2 or y1 - y0 < 2:
            return s
        m = np.zeros((y1 - y0, x1 - x0), np.uint8)
        draw(m, np.round((q - [x0, y0]) * 16).astype(np.int32))
        m = m.astype(np.float32) / 255
        box = (slice(y0, y1), slice(x0, x1))
        if s.m is not None:
            s.m[box] = np.maximum(s.m[box], m)
        stick(s.i, box, m, rgb(col) if isinstance(col, str) else col, seed, th, shadow, edge, grain, force)
        return s

    def sh(s, p, col, seed=1, th=3.4, sm=False, shadow=0.45, edge=0.8, grain='papel', force=1.2):
        return s.put(lambda m, q: cv2.fillPoly(m, [q], 255, cv2.LINE_AA, 4), s.q(spline(p) if sm else p), 0, col, seed, th, shadow, edge, grain, force)

    def ln(s, p, w, col, seed=1, th=2.2, sm=False, shadow=0.35, edge=0.6, grain='papel', force=1.0):
        w = max(1, int(round(w * s.k)))
        return s.put(lambda m, q: cv2.polylines(m, [q], False, 255, w, cv2.LINE_AA, 4), s.q(curve(p) if sm else p), w, col, seed, th, shadow, edge, grain, force)

    def rc(s, x0, y0, x1, y1, col, seed=1, r=3, th=3, shadow=0.42, edge=0.7, grain='papel', force=1.2):
        r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
        a = np.linspace(0, np.pi / 2, 7)
        c = np.stack([np.cos(a), np.sin(a)], 1) * r
        p = [(x1 - r, y1 - r) + c, (x0 + r, y1 - r) + c[::-1] * [-1, 1], (x0 + r, y0 + r) - c, (x1 - r, y0 + r) + c[::-1] * [1, -1]]
        return s.sh(np.concatenate(p), col, seed, th, False, shadow, edge, grain, force)

    def many(s, ps, col, seed=1, th=1.6, shadow=0.3, edge=0.6, grain='papel', force=1.0):
        """Lots of equal little pieces glued in one go."""
        m = np.zeros(s.i.shape[:2], np.uint8)
        for p in ps:
            cv2.fillPoly(m, [np.round(s.q(p) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        m = m.astype(np.float32) / 255
        if s.m is not None:
            s.m = np.maximum(s.m, m)
        paste(s.i, m, rgb(col), seed, th, shadow, edge, grain, force)
        return s

    def wires(s, ls, w, col, seed=1, th=1.0, shadow=0.25, edge=0.4):
        m = np.zeros(s.i.shape[:2], np.uint8)
        for p in ls:
            cv2.polylines(m, [np.round(s.q(p) * 16).astype(np.int32)], False, 255, max(1, int(round(w * s.k))), cv2.LINE_AA, 4)
        m = m.astype(np.float32) / 255
        if s.m is not None:
            s.m = np.maximum(s.m, m)
        paste(s.i, m, rgb(col), seed, th, shadow, edge)
        return s

    def blobs(s, c, col, seed=1, th=4, dx=0, dy=0, dr=0, **o):
        m = np.zeros(s.i.shape[:2], np.uint8)
        for x, y, r in c:
            p = s.q((x + dx, y + dy))
            cv2.circle(m, (int(p[0] * 16), int(p[1] * 16)), int((r + dr) * s.k * 16), 255, -1, cv2.LINE_AA, 4)
        m = m.astype(np.float32) / 255
        if s.m is not None:
            s.m = np.maximum(s.m, m)
        paste(s.i, m, rgb(col), seed, th, 0.45, 0.8, 'papel', 1.2)
        return s

    def soft(s, p, col, a, b=6, sm=True):
        m = blur(poly(s.q(spline(p) if sm else p)), b * s.k / 2)
        mix(s.i, rgb(col), m * a * (1 if s.m is None else s.m))
        return s

    def dark(s, p, a=0.4, b=8, sm=False):
        """A shadow painted on what is already there."""
        m = blur(poly(s.q(spline(p) if sm else p)), b * s.k / 2) * (1 if s.m is None else s.m)
        s.i *= 1 - (m * a)[..., None] * np.array([0.92, 1.0, 0.94], np.float32)
        return s

    def beam(s, x0, y0, x1, y1, col='#8b5630', seed=1, th=6):
        a, b = s.q((x0, y0)), s.q((x1, y1))
        if s.m is not None:
            s.m = np.maximum(s.m, rr(*a, *b, 5))
        timber(s.i, *a, *b, seed, col, th)
        return s

    def spines(s, x0, x1, base, hmax, seed, pal=None):
        a, b = s.q((x0, base)), s.q((x1, base))
        books(s.i, a[0], b[0], a[1], hmax * s.k, seed, pal)
        return s

    def view(s, p, scene, at=(0.5, 0.5, 1.6), dim=1.0, tint=(1, 1, 1), shade=0.4):
        """One of the paintings seen through an opening."""
        q = s.q(p)
        x0, y0 = np.floor(q.min(0)).astype(int)
        x1, y1 = np.ceil(q.max(0)).astype(int)
        pic = np.zeros_like(s.i)
        im = P.picture(scene, x1 - x0, y1 - y0, *at) * dim * np.array(tint, np.float32)
        a, b, c, d = max(0, x0), max(0, y0), min(pic.shape[1], x1), min(pic.shape[0], y1)
        pic[b:d, a:c] = im[b - y0:d - y0, a - x0:c - x0]
        m = poly(q)
        if s.m is not None:
            s.m = np.maximum(s.m, m)
        paste(s.i, m, pic, 3, 1, 0.1, 0.1)
        s.i *= 1 - (np.clip(blur(shift(1 - m, 6 * s.k, 8 * s.k), 5 * s.k), 0, 1) * m * shade)[..., None]
        return s

    # -------------------------------------------------------------- coverings

    def base(s, col, seed=3, force=1.1):
        s.i[:] = rgb(col)
        skin(s.i, seed, force)
        return s

    def stripes(s, col, step=60, w=30, y0=TOP, y1=-100, th=0.8):
        return s.many([rect(x, y0, x + w, y1) for x in np.arange(XL, XR, step)], col, 4, th, 0.12, 0.25)

    def flowers(s, petals, heart='#f3c04a', leaf='#6f9a55', step=(60, 58), r=4.6, y0=-640, y1=-124, off=15):
        at = [(x + off, y, k) for i, x in enumerate(np.arange(XL, XR, step[0])) for k, y in enumerate(np.arange(y1 - (i % 2) * step[1] / 2, y0, -step[1]))]
        for d in (-1, 1):
            s.many([turn(ring(x + d * r * 1.9, y + r * 1.4, r * 1.5, r * 0.62), -d * 0.6, (x + d * r * 1.9, y + r * 1.4)) for x, y, _ in at], leaf, 3, 0.7, 0.2, 0.4)
        for c, pal in enumerate(petals):
            for a in np.arange(5) * 2 * np.pi / 5 - np.pi / 2:
                s.many([ring(x + np.cos(a) * r, y + np.sin(a) * r, r * 0.86, r * 0.86) for x, y, k in at if k % len(petals) == c], pal, 4, 0.8, 0.22, 0.5)
        return s.many([ring(x, y, r * 0.62, r * 0.62) for x, y, _ in at], heart, 5, 0.6, 0.2, 0.5)

    def lattice(s, col, star_, step=74, w=2.2, y0=-650, y1=-110):
        h = y1 - y0
        s.wires([[(x, y0), (x + h * 0.62, y1)] for x in np.arange(XL - h, XR, step)] + [[(x, y0), (x - h * 0.62, y1)] for x in np.arange(XL, XR + h, step)], w, col, 3, 0.6, 0.12, 0.3)
        d = step / 1.24
        return s.many([[(x, y - 7), (x + 5, y), (x, y + 7), (x - 5, y)] for j, y in enumerate(np.arange(y0 + d / 2, y1, d / 2)) for x in np.arange(XL + (j % 2) * step / 2 + (h * 0) , XR, step)], star_, 4, 0.8, 0.2, 0.5)

    def planks(s, pal, seed=3, h=46, y0=TOP, y1=0, w=(260, 620), across=True, joint='#3d2b22'):
        s.i[:] = rgb(joint)
        r = np.random.default_rng(seed)
        if across:
            for j, y in enumerate(np.arange(y1, y0 - h, -h)):
                x = XL - r.uniform(0, w[0])
                while x < XR:
                    e = x + r.uniform(*w)
                    c = rgb(pal[int(r.integers(len(pal)))]) * r.uniform(0.95, 1.05)
                    s.board(x + 0.9, y - h + 0.9, e - 0.9, y - 0.9, tn(c, 1), int(r.integers(99)), 2, 2.4)
                    s.dots([(x + 8, y - h * 0.3), (x + 8, y - h * 0.7)], 1.8, tn(c, 0.55), 0.6)
                    x = e
        else:
            x = XL
            while x < XR:
                e = x + h * r.uniform(0.85, 1.15)
                c = rgb(pal[int(r.integers(len(pal)))]) * r.uniform(0.95, 1.05)
                s.board(x + 0.9, y0, e - 0.9, y1, tn(c, 1), int(r.integers(99)), 2, 2.6)
                s.dots([((x + e) / 2, y) for y in (-560, -330, -90)], 1.8, tn(c, 0.55), 0.6)
                x = e
        return s

    def ashlar(s, pal, joint, seed=3, h=(44, 58), w=(70, 124), grain='pedra', bevel=8, vary=0.05):
        lab, _ = courses(seed, *h, *w)
        s.i[:], _ = lay(warp(lab, seed, 3), pal, joint, 4, 7, bevel, 0.95, seed, grain, vary)
        return s

    def wain(s, cols, rail, seed=5, h=110, w=52):
        """Boards on the lower part of the wall, with their rail and skirting."""
        s.rc(XL, -h, XR, 4, tn(cols[0], 0.5), 3, 0, 2)
        for i, x in enumerate(np.arange(XL, XR, w)):
            c = tn(cols[i % len(cols)], 0.95 + 0.09 * ((i * 7) % 5) / 4)
            s.rc(x + 0.8, -h + 2, x + w - 0.8, -4, c, seed + i % 23, 2, 2.4, grain='madeira', force=1.8)
            s.rc(x + 8, -h + 18, x + w - 8, -24, tn(c, 0.86), seed + i % 19, 3, 0.8, edge=0.5, grain='madeira', force=1.6).rc(x + 10.5, -h + 21, x + w - 10.5, -27, tn(c, 1.06), seed + i % 17, 2, 1.2, grain='madeira', force=1.8)
        s.rc(XL, -h - 6, XR, -h + 8, rail, 5, 3, 5, grain='madeira', force=1.6)
        s.rc(XL, -h - 4, XR, -h - 1, tn(rail, 1.22), 6, 1, 0.5)
        return s.rc(XL, -13, XR, 4, tn(rail, 0.82), 6, 2, 4, grain='madeira', force=1.6)

    def cornice(s, col='#8b5630', y=-598, braces=True):
        """Beams of the ceiling, posts in the corners."""
        s.beam(XL, y - 34, XR, y, col, 3, 8)
        for x in (-872, 872):
            s.beam(x - 17, y, x + 17, 4, tn(col, 0.95), 5, 6)
            if braces:
                d = 1 if x < 0 else -1
                s.ln([(x + d * 84, y + 4), (x + d * 8, y + 84)], 17, col, 7, 5, grain='madeira', force=1.6)
        return s

    # -------------------------------------------------------------- things that hang

    def window(s, x, y, w, h, frame='#b67b42', cur='#d8483a', scene='scene0', at=(0.5, 0.42, 2.0), dim=1.0, tint=(1, 1, 1), pot=True, seed=1):
        a, b = w / 2, h / 2
        s.rc(x - a - 13, y - b - 13, x + a + 13, y + b + 13, tn(frame, 0.55), seed, 5, 6, grain='madeira').rc(x - a - 10, y - b - 10, x + a + 10, y + b + 10, frame, seed + 1, 4, 1.4, grain='madeira', force=1.6)
        s.rc(x - a - 2, y - b - 2, x + a + 2, y + b + 2, tn(frame, 0.4), 3, 1, 0.6)
        s.view(rect(x - a, y - b, x + a, y + b), scene, at, dim, tint)
        s.soft([(x - a * 0.7, y - b), (x - a * 0.35, y - b), (x - a * 0.95, y + b * 0.8), (x - a, y + b * 0.3)], '#ffffff', 0.22, 3, False)
        s.soft([(x + a * 0.35, y - b), (x + a * 0.5, y - b), (x - a * 0.1, y + b), (x - a * 0.25, y + b)], '#ffffff', 0.18, 3, False)
        s.board(x - 3.6, y - b, x + 3.6, y + b, frame, 3, 1, 2.4).board(x - a, y - b * 0.28 - 3.4, x + a, y - b * 0.28 + 3.4, frame, 4, 1, 2.4)
        if cur:
            for d in (-1, 1):
                f = lambda u, v: (x + d * u, y + v)
                s.sh([f(a * 0.12, -b - 22), f(a + 22, -b - 22), f(a + 24, b * 0.2), f(a + 20, b + 4), f(a * 0.72, b + 4), f(a * 0.80, b * 0.42), f(a * 0.56, -b * 0.2)], cur, seed + 3, 4, True)
                for u0, u1, u2 in ((0.42, 0.72, 0.84), (0.72, 0.86, 0.96), (0.98, 0.98, 1.06)):
                    s.ln([f(a * u0, -b - 14), f(a * u1, -b * 0.1), f(a * u2, b * 0.4), f(a * (u2 + 0.02), b)], 2.6, tn(cur, 0.68), 3, 0.6, True)
                s.ln([f(a * 0.78, b * 0.36), f(a + 22, b * 0.30)], 7, G1, 4, 2).el(*f(a * 0.88, b * 0.35), 4.6, 4.6, G2, 4, 1.6)
            n = max(4, int(w / 24))
            for i in range(n):
                u = x - a - 20 + (w + 40) * (i + 0.5) / n
                s.sh(np.concatenate([[(u - (w + 40) / n / 2, y - b - 26)], [(u + np.cos(t) * (w + 40) / n / 2, y - b - 12 + np.sin(t) * 11) for t in np.linspace(np.pi, 0, 9)], [(u + (w + 40) / n / 2, y - b - 26)]]), cur if i % 2 == 0 else '#fff3da', seed + i, 2.2)
            s.ln([(x - a - 32, y - b - 27), (x + a + 32, y - b - 27)], 6, G2, 4, 3)
            for d in (-1, 1):
                s.el(x + d * (a + 34), y - b - 27, 6.4, 6.4, G1, 4, 2.6)
        s.rc(x - a - 24, y + b + 9, x + a + 24, y + b + 23, tn(frame, 1.12), 5, 3, 5, grain='madeira', force=1.6)
        if pot:
            s.pot(x + a * 0.3, y + b + 10, 0.8, seed)
        return s

    def pot(s, x, y, k=1.0, seed=1, cols=('#e86f9a', '#f2b632', '#fff3da')):
        r = np.random.default_rng(seed)
        n = 16
        s.leaf(np.stack([x + r.uniform(-13, 13, n) * k, np.full(n, y - 23 * k)], 1), 22 * k, -np.pi / 2 + r.normal(0, 0.75, n), 7 * k, LEAF[1:], seed)
        for i in range(5):
            a, b, c = x + (i - 2) * 8.4 * k, y - (37 + (4 - (i - 2) ** 2) * 3.4) * k, cols[i % len(cols)]
            for t in np.arange(5) * 2 * np.pi / 5:
                s.el(a + np.cos(t) * 4.2 * k, b + np.sin(t) * 4.2 * k, 3.6 * k, 3.6 * k, c, i, 1.1)
            s.el(a, b, 2.5 * k, 2.5 * k, G1 if c != '#f2b632' else '#c9642a', 3, 0.6)
        s.sh([(x - 15 * k, y - 21 * k), (x + 15 * k, y - 21 * k), (x + 11 * k, y), (x - 11 * k, y)], '#8c3f22', 5, 3).sh([(x - 12.6 * k, y - 19 * k), (x + 12.6 * k, y - 19 * k), (x + 9 * k, y - 2 * k), (x - 9 * k, y - 2 * k)], '#d9764a', 6, 0.8)
        return s.rc(x - 18 * k, y - 26 * k, x + 18 * k, y - 18.6 * k, '#e58f5e', 6, 2.5 * k, 2)

    def porthole(s, x, y, r, scene='scene5', at=(0.3, 0.62, 2.0), dim=1.0, tint=(1, 1, 1), metal=G2):
        s.el(x, y, r + 19, r + 19, tn(metal, 0.45), 3, 6).el(x, y, r + 16, r + 16, metal, 4, 1.6).el(x, y, r + 5, r + 5, tn(metal, 0.6), 5, 0.8)
        s.view(ring(x, y, r, r), scene, at, dim, tint)
        s.soft([(x - r * 0.8, y - r * 0.1), (x - r * 0.35, y - r * 0.78), (x - r * 0.05, y - r * 0.8), (x - r * 0.6, y + r * 0.15)], '#ffffff', 0.32, 4)
        s.dots([(x + np.cos(a) * (r + 10.5), y + np.sin(a) * (r + 10.5)) for a in np.arange(8) * np.pi / 4 + 0.39], 3.4, G0, 1.6)
        return s.rc(x + r + 10, y - 13, x + r + 27, y + 13, tn(metal, 0.8), 4, 4, 3)

    def cork(s, x, y, w, h, seed=1, frame='#a8713c', face='#d2a56a', n=7, thread='#c9402f', pic=None):
        a, b = w / 2, h / 2
        s.rc(x - a, y - b, x + a, y + b, tn(frame, 0.5), seed, 4, 6, grain='madeira').rc(x - a + 3, y - b + 3, x + a - 3, y + b - 3, frame, seed, 3, 1.4, grain='madeira', force=1.6).rc(x - a + 11, y - b + 11, x + a - 11, y + b - 11, face, seed, 2, 0.8, force=1.8)
        r = np.random.default_rng(seed)
        cols = ['#fff6de', '#fbe08a', '#bfe3e6', '#fff6de', '#f6c2b4', '#cfe5b0']
        pins = []
        m = int(np.ceil(np.sqrt(n * w / h)))
        for i in range(n):
            u, v = x - a + 20 + (w - 40) * ((i % m) + 0.5) / m + r.uniform(-4, 4), y - b + 18 + (h - 36) * ((i // m) + 0.5) / int(np.ceil(n / m)) + r.uniform(-3, 3)
            s.note(u, v, min(34, (w - 40) / m * 0.86), min(30, (h - 30) / np.ceil(n / m) * 0.9), r.uniform(-0.16, 0.16), cols[i % 6], i + seed)
            pins.append((u, v - min(30, (h - 30) / np.ceil(n / m) * 0.9) * 0.36))
        if thread:
            s.ln([pins[j] for j in range(0, len(pins), 2)], 1.6, thread, 3, 0.8)
        return s.dots(pins, 2.8, '#d8483a', 1.6)

    def note(s, x, y, w, h, a, col, kind=0):
        f = lambda p: turn(np.asarray(p, np.float32) + (x, y), a, (x, y))
        s.sh(f(rect(-w / 2, -h / 2, w / 2, h / 2)), col, kind % 9 + 1, 2.2)
        if kind % 3 == 0:
            for v in (-0.12, 0.08, 0.28):
                s.ln(f([(-w * 0.36, h * v), (w * (0.36 if v < 0.2 else 0.1), h * v)]), 1.7, '#9c8560', 3, 0.3)
        elif kind % 3 == 1:
            s.sh(f([(-w * 0.34, h * 0.32), (-w * 0.08, -h * 0.12), (w * 0.12, h * 0.32)]), '#5f9a6a', 4, 0.7).sh(f([(0, h * 0.32), (w * 0.2, 0), (w * 0.38, h * 0.32)]), '#3f7f86', 4, 0.7).el(*f([(w * 0.2, -h * 0.24)])[0], w * 0.09, w * 0.09, '#f0a63a', 3, 0.5)
        else:
            s.ln(f([(-w * 0.34, h * 0.2), (-w * 0.1, -h * 0.1), (w * 0.1, h * 0.18), (w * 0.34, -h * 0.14)]), 2, '#3a6cb4', 3, 0.4, True)
        return s

    def frame(s, x, y, w, h, col=G2, mat_='#f6ead0', seed=1, oval=False):
        """An empty picture frame; what goes inside is drawn by the caller."""
        a, b = w / 2, h / 2
        s.ln([(x - a * 0.5, y - b + 2), (x, y - b - 18), (x + a * 0.5, y - b + 2)], 1.8, '#6d4a2a', 3, 0.8).el(x, y - b - 18, 3, 3, G1, 3, 1.4)
        if oval:
            return s.el(x, y, a, b, tn(col, 0.5), seed, 6).el(x, y, a - 3, b - 3, col, seed, 1.4).el(x, y, a - 10, b - 10, tn(col, 0.6), 4, 0.8).el(x, y, a - 12, b - 12, mat_, 5, 0.6)
        s.rc(x - a, y - b, x + a, y + b, tn(col, 0.5), seed, 4, 6).rc(x - a + 3, y - b + 3, x + a - 3, y + b - 3, col, seed, 3, 1.4).rc(x - a + 10, y - b + 10, x + a - 10, y + b - 10, tn(col, 0.6), 4, 1, 0.8)
        return s.rc(x - a + 12, y - b + 12, x + a - 12, y + b - 12, mat_, 5, 1, 0.6)

    def kite(s, x, y, r, cols, seed=1, tail=((0, 0), (-8, 40), (10, 76), (-6, 112)), face=False, spar='#8a5a34'):
        a, b, c, d = cols
        K_ = [(x, y - r), (x + r * 0.76, y - r * 0.1), (x, y + r * 1.12), (x - r * 0.76, y - r * 0.1)]
        t = [(x + u, y + r * 1.1 + v * r / 60) for u, v in tail]
        s.ln(t, 2.2, '#7a5a3a', 3, 1, True)
        Z = curve(t)
        for i, u in enumerate((0.34, 0.62, 0.9)):
            p = Z[int(u * (len(Z) - 1))]
            for e in (-1, 1):
                s.sh([p, p + (e * r * 0.2, -r * 0.1), p + (e * r * 0.2, r * 0.1)], cols[i], i, 1.4)
        s.sh((np.array(K_) - (x, y)) * 1.06 + (x, y), tn(a, 0.45), seed, 5)
        o = (x, y - r * 0.1)
        for p, q, col in ((K_[3], K_[0], a), (K_[0], K_[1], b), (K_[1], K_[2], c), (K_[2], K_[3], d)):
            s.sh([o, p, q], col, seed + 1, 1.4)
        s.ln([K_[0], K_[2]], 2.6, spar, 3, 1.2, grain='madeira').ln([K_[3], (x, y - r * 0.16), K_[1]], 2.6, spar, 3, 1.2, True, grain='madeira').el(*o, 4, 4, G1, 3, 1.4)
        if face:
            s.el(x - r * 0.2, y - r * 0.3, 2.6, 3.4, '#3a2622', 3, 0.4).el(x + r * 0.2, y - r * 0.3, 2.6, 3.4, '#3a2622', 3, 0.4).ln([(x - r * 0.18, y + r * 0.14), (x, y + r * 0.28), (x + r * 0.18, y + r * 0.14)], 2.4, '#3a2622', 3, 0.4, True)
        return s

    def bunting(s, pts, cols, size=26, n=26, rope='#e9d6a8', seed=1):
        Z = np.asarray(curve(pts) if len(pts) > 2 else [np.linspace(pts[0][k], pts[1][k], 60) for k in (0, 1)], np.float32)
        Z = Z if Z.shape[1] == 2 else Z.T
        d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(Z, axis=0).T))])
        for i in range(n):
            u = d[-1] * (i + 0.5) / n
            p, q = [np.array([np.interp(u + e, d, Z[:, 0]), np.interp(u + e, d, Z[:, 1])]) for e in (-size * 0.42, size * 0.42)]
            m = (p + q) / 2 + np.array([(p[1] - q[1]) * 0.6, size * 1.15])
            s.sh([p, q, m], cols[i % len(cols)], i + seed, 2.4)
        return s.ln(Z, 3, rope, 3, 1.6)

    def shelf(s, x0, x1, y, col='#a8713c', seed=3):
        for x in (x0 + 14, x1 - 14):
            s.sh([(x - 4, y + 8), (x + 4, y + 8), (x + 4, y + 30), (x - 4, y + 22)], tn(col, 0.7), 4, 2.4)
        return s.dark(rect(x0 + 6, y + 12, x1 + 8, y + 30), 0.22, 8).board(x0, y, x1, y + 11, col, seed, 2, 4)

    def jar(s, x, y, w, h, col, seed=1, lid='#c9a06a', label=True):
        a = w / 2
        s.rc(x - a, y - h, x + a, y, tn(col, 0.52), seed, w * 0.24, 2.6).rc(x - a + 2, y - h + 2, x + a - 2, y - 2, col, seed + 1, w * 0.2, 0.8)
        s.rc(x - a + 2, y - h + 2, x + a - 2, y - h * 0.72, tn(col, 1.28), seed + 2, w * 0.18, 0.4)
        s.rc(x - a * 0.62, y - h - 8, x + a * 0.62, y - h + 2, lid, seed, 2.4, 2)
        if label:
            s.rc(x - a * 0.62, y - h * 0.58, x + a * 0.62, y - h * 0.24, '#fff3d6', 4, 1.4, 1).el(x, y - h * 0.41, w * 0.1, w * 0.1, tn(col, 0.7), 3, 0.3)
        return s.soft([(x - a * 0.72, y - h * 0.9), (x - a * 0.4, y - h * 0.9), (x - a * 0.5, y - h * 0.1), (x - a * 0.74, y - h * 0.14)], '#ffffff', 0.42, 1.4, False)

    def clock(s, x, y, r, rim=G2, face='#fff4d8', t=(10, 10), seed=1, nums=12):
        s.el(x, y, r, r, tn(rim, 0.48), seed, 5).el(x, y, r * 0.94, r * 0.94, rim, seed + 1, 1.4).el(x, y, r * 0.8, r * 0.8, tn(rim, 0.6), 4, 0.6).el(x, y, r * 0.76, r * 0.76, face, 5, 0.6)
        for i in range(nums):
            a = i * 2 * np.pi / nums
            u = np.array([np.sin(a), -np.cos(a)])
            s.ln([np.array([x, y]) + u * r * 0.6, np.array([x, y]) + u * r * (0.69 if i % 3 else 0.72)], 2 if i % 3 else 3.6, '#5a4030', 3, 0.3)
        for v, l, w in ((t[0] / 12 + t[1] / 720, 0.4, 4.2), (t[1] / 60, 0.58, 3)):
            u = np.array([np.sin(v * 2 * np.pi), -np.cos(v * 2 * np.pi)])
            s.ln([np.array([x, y]) - u * r * 0.1, np.array([x, y]) + u * r * l], w * max(0.6, r / 45), '#33283c', 3, 0.8)
        return s.el(x, y, r * 0.08 + 1, r * 0.08 + 1, '#d8483a', 3, 0.8)

    def cuckoo(s, x, y, k, roof, body, t=(3, 0), bird=True, seed=1):
        f = lambda p: np.asarray(p, np.float32) * k + (x, y)
        for u, l in ((-12, 74), (12, 92)):
            s.ln([f((u, 30)), f((u, l))], 1.6, '#8a6a3a', 3, 0.6)
            s.sh([f((u - 5, l)), f((u + 5, l)), f((u + 4, l + 16)), f((u, l + 20)), f((u - 4, l + 16))], '#6d4a2a', 4, 1.8)
        s.ln([f((0, 30)), f((5, 62))], 2, G2, 3, 0.8).el(*f((6, 66)), 7 * k, 7 * k, G1, 4, 1.8)
        s.rc(*f((-33, -34)), *f((33, 40)), tn(body, 0.5), seed, 4, 5, grain='madeira').rc(*f((-30, -31)), *f((30, 37)), body, seed + 1, 3, 1.2, grain='madeira', force=1.6)
        s.sh(f([(-46, -26), (0, -70), (46, -26), (38, -18), (0, -54), (-38, -18)]), tn(roof, 0.5), seed, 5).sh(f([(-42, -27), (0, -66), (42, -27), (36, -21.5), (0, -56), (-36, -21.5)]), roof, seed + 2, 1.2)
        s.sh(f([(-26, -22), (0, -47), (26, -22)]), tn(body, 0.86), 5, 1)
        if bird:
            s.sh(f([(-9, -24), (-9, -37), (0, -44), (9, -37), (9, -24)]), '#3a2218', 4, 0.6).el(*f((0, -29)), 7 * k, 6 * k, '#f2b632', 5, 1.4).sh(f([(5, -31), (13, -28), (5, -26)]), '#d8583a', 3, 0.6).el(*f((2, -31)), 1.2 * k + 0.3, 1.2 * k + 0.3, '#2f2420', 3, 0.2)
        s.clock(x, y + 9 * k, 21 * k, '#c9a06a', '#fff4d8', t, seed, 12 if k > 0.9 else 4)
        for d in (-1, 1):
            s.leaf([f((d * 26, 38))] * 3, 13 * k, np.array([0.5, 1.3, 2.2]) if d > 0 else np.array([2.6, 1.8, 0.9]), 5 * k, LEAF[1:], 3)
        return s

    def gear(s, x, y, r, n, col, seed=1, hole=0.36, spokes=5, a0=0.0):
        a = np.linspace(0, 2 * np.pi, n * 4, endpoint=False) + a0
        rr_ = np.where((np.arange(n * 4) // 2) % 2 == 0, r, r * (1 - 2.3 / n - 0.04))
        c = np.stack([np.cos(a), np.sin(a)], 1)
        s.sh(c * (rr_ + 2)[:, None] + (x, y), tn(col, 0.5), seed, 6, grain='madeira').sh(c * (rr_ - 2)[:, None] + (x, y), col, seed + 1, 1.4, grain='madeira', force=1.6)
        s.el(x, y, r * 0.74, r * 0.74, tn(col, 0.62), 4, 0.8)
        for i in range(spokes):
            w = a0 + i * 2 * np.pi / spokes
            s.ln([(x, y), (x + np.cos(w) * r * 0.76, y + np.sin(w) * r * 0.76)], r * 0.15, tn(col, 1.05), 5, 2, grain='madeira')
        return s.el(x, y, r * hole * 0.8, r * hole * 0.8, tn(col, 0.9), 5, 3, grain='madeira').el(x, y, r * 0.13, r * 0.13, G3, 5, 1.4).el(x, y, r * 0.08, r * 0.08, G0, 5, 0.6)

    def net(s, pts, col='#d8c79a', step=22, seed=1, floats=()):
        q = s.q(spline(pts))
        m = poly(q)
        x0, y0 = np.min(pts, 0)
        x1, y1 = np.max(pts, 0)
        h = y1 - y0
        g = np.zeros(s.i.shape[:2], np.uint8)
        for x in np.arange(x0 - h, x1 + h, step):
            for d in (-1, 1):
                p = s.q([(x, y0), (x + d * h * 0.35, y0 + h * 0.5), (x + d * h * 0.8, y1)])
                cv2.polylines(g, [np.round(p * 16).astype(np.int32)], False, 255, max(1, int(round(2 * s.k))), cv2.LINE_AA, 4)
        g = np.maximum(g.astype(np.float32) / 255 * m, stroke(np.concatenate([q, q[:1]]), 4 * s.k))
        if s.m is not None:
            s.m = np.maximum(s.m, g)
        paste(s.i, g, rgb(col), seed, 2, 0.35, 0.6)
        for x, y, r, c in floats:
            s.el(x, y, r, r, tn(c, 0.55), 3, 4).el(x, y, r - 2, r - 2, c, 4, 1).el(x - r * 0.3, y - r * 0.3, r * 0.3, r * 0.26, '#ffffff', 3, 0.3)
        return s

    def buoy(s, x, y, r, a='#d8483a', b='#fff6e2'):
        s.ln([(x - r * 0.8, y - r * 1.1), (x, y - r * 1.45), (x + r * 0.8, y - r * 1.1)], 3, '#e2cf9e', 3, 1.4, True)
        s.el(x, y, r, r, '#7c1c1c', 3, 5).el(x, y, r - 2.4, r - 2.4, a, 4, 1.4)
        for k in range(4):
            w = np.linspace(k * np.pi / 2 + 0.42, k * np.pi / 2 + 1.15, 9)
            s.sh(np.concatenate([np.stack([x + np.cos(w) * (r - 2.4), y + np.sin(w) * (r - 2.4)], 1), np.stack([x + np.cos(w) * r * 0.5, y + np.sin(w) * r * 0.5], 1)[::-1]]), b, 5, 0.8)
        return s

    def ringhole(s, x, y, r, under):
        """Clears the middle of a ring with a piece of wall."""
        return s.el(x, y, r, r, under, 3, 0.4, edge=0.1)

    def star5(s, x, y, r, col=G1, seed=3):
        return s.star(x, y, r, tn(col, 0.5), seed, 5, 0.46, 3).star(x, y, r * 0.86, col, seed + 1, 5, 0.46, 0.8)

    def glow(s, x, y, r, col='#ffcf7a', a=0.55):
        p = s.q((x, y))
        halo(s.i, p[0], p[1], r * s.k, col, a)
        return s

    def light(s, amb, lamps, tint=(1.0, 0.98, 0.94), top=0.26):
        """Dims the wall and gives it back around the lamps (x, y, radius, force, colour); the side wall fades towards the viewer."""
        grade(s.i, amb, [(*s.q((x, y)), r * s.k, a, c) for x, y, r, a, c in lamps], tint, top)
        s.i[:, :SIDE] *= np.linspace(0.62, 0.84, SIDE)[None, :, None]
        for c in (SIDE, SIDE + BACK - 1):                                   # the corners of the room
            s.i *= 1 - (0.26 * np.exp(-np.abs(xx - c) / 46))[..., None]
        return s


# ------------------------------------------------------------------ the houses

def biscoita(t):
    t.base('#f8e6c2').stripes('#f3d7a8').flowers(['#e2735e', '#f09a86'], leaf='#8fae62')
    t.wain(['#b9693f', '#c4754a', '#ad5f38'], '#d99155').cornice('#8b5630')
    t.window(-440, -285, 178, 158, '#c48c4f', '#d8483a', 'scene0', (0.62, 0.36, 1.7), seed=3)
    t.window(655, -290, 138, 132, '#c48c4f', '#2f8f86', 'scene0', (0.12, 0.42, 1.9), seed=8)
    t.shelf(196, 372, -372)                                                # tins and plates
    for i, c in enumerate(('#d8483a', '#3a6cb4', '#f2b632')):
        t.jar(222 + i * 30, -372, 26, 38 - i * 4, c, i + 2, G2)
    for i, c in enumerate(('#fff6e2', '#bfe0e6')):
        t.el(318 + i * 32, -392, 19, 19, '#8a6a4a', 3, 2.4).el(318 + i * 32, -392, 17.4, 17.4, c, 4, 0.8).el(318 + i * 32, -392, 11, 11, tn(c, 0.93), 5, 0.6).star(318 + i * 32, -392, 8, '#d8483a' if i else '#3a6cb4', 4, 6, 0.5, 0.6)
    t.ln([(196, -318), (372, -318)], 4, '#6d4a34', 3, 2)                   # hooks with the kitchen tools
    for i, (x, l) in enumerate(((216, 44), (246, 52), (278, 40), (310, 50), (344, 46))):
        t.ln([(x, -320), (x, -320 + l)], 4, ['#c9a06a', '#8d97a6', '#a8713c', '#8d97a6', '#c9a06a'][i], 3, 1.6)
        if i in (0, 3):
            t.el(x, -320 + l + 7, 9, 11, ['#c9a06a', 0, 0, '#aab4c0'][i], 4, 2)
        elif i == 1:
            for d in (-6, 0, 6):
                t.el(x + d * 0.8, -320 + l + 10, 3, 12, '#aab4c0', 4, 0.8)
        elif i == 2:
            t.el(x, -320 + l + 14, 17, 17, '#6d3a22', 4, 3).el(x, -320 + l + 14, 14, 14, '#d9764a', 5, 0.8)
        else:
            t.rc(x - 9, -320 + l - 2, x + 9, -320 + l + 20, '#a8713c', 4, 3, 2, grain='madeira')
    t.frame(-250, -380, 88, 76, '#a8713c', '#fff3da', 3)                   # sampler: a heart in cross stitch
    a = np.linspace(0, 2 * np.pi, 60)
    t.sh(np.stack([-250 + 17 * np.sin(a) ** 3, -380 - (13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)) * 1.02], 1), '#d8483a', 4, 1.6)
    for d in (-1, 1):                                                      # braids of garlic and herbs
        for j in range(5):
            t.el(-250 + d * 38 + (j % 2) * 7 - 3, -286 + j * 15, 8, 8.6, '#fbf1dc' if d < 0 else '#c9563a', j, 2)
        t.ln([(-250 + d * 38, -312), (-250 + d * 38, -292)], 2.6, '#8a6a3a', 3, 1)
        t.leaf([(-250 + d * 38, -296)] * 4, 18, np.array([-2.4, -1.8, -1.3, -0.7]), 5, LEAF[1:], 3)
    t.bunting([(-856, -560), (-560, -512), (-300, -548)], ['#d8483a', '#fff3da', '#2f8f86', '#f2b632'], 27, 19).bunting([(300, -548), (580, -512), (856, -560)], ['#d8483a', '#fff3da', '#2f8f86', '#f2b632'], 27, 19)
    return t.light(0.80, [(0, -70, 420, 0.42, '#ffb45c'), (-440, -330, 430, 0.42, '#ffdf9e'), (430, -260, 330, 0.18, '#ffd08a'), (655, -290, 230, 0.24, '#fff0c8')])


def gaspar(t):
    t.planks(['#7fa6a8', '#6f989d', '#8bb0ae', '#76a0a2'], 4, 46, joint='#2e4650')
    t.wain(['#4a6d7c', '#54798a', '#426272'], '#c9a46a').cornice('#6d4a34')
    X = np.linspace(-850, 850, 90)                                         # rope along the rail
    t.ln(np.stack([X, -132 + 4 * np.sin(X / 40)], 1), 7, '#e2cf9e', 4, 3)
    t.porthole(-440, -290, 74, 'scene5', (0.16, 0.62, 1.7)).porthole(440, -290, 74, 'scene5', (0.84, 0.66, 1.7))
    for i in range(8):                                                     # ship's wheel
        a = i * np.pi / 4
        t.ln([(0 + np.cos(a) * 16, -362 + np.sin(a) * 16), (np.cos(a) * 88, -362 + np.sin(a) * 88)], 9, '#a8713c', i, 3, grain='madeira').el(np.cos(a) * 88, -362 + np.sin(a) * 88, 7.4, 7.4, '#c48c4f', 4, 2)
    for R, w, c in ((66, 17, '#5a3a24'), (66, 12, '#b67b42'), (66, 3, G1)):
        a = np.linspace(0, 2 * np.pi, 90)
        t.ln(np.stack([np.cos(a) * R, -362 + np.sin(a) * R], 1), w, c, 4, 3 if w == 17 else 1, grain='madeira')
    t.el(0, -362, 21, 21, G4, 4, 4).el(0, -362, 18, 18, G1, 5, 1).star(0, -362, 15, '#2b5f9e', 5, 4, 0.34, 1)
    t.shelf(-262, -24, -196, '#8a5a34')                                    # newspaper hats
    for i, x in enumerate((-216, -144, -72)):
        t.sh([(x - 33, -196), (x - 27, -214), (x + 27, -214), (x + 33, -196)], '#cfc4a4', i + 3, 3).sh([(x - 27, -213), (x, -258), (x + 27, -213)], '#f3ead0', i + 5, 2.4).sh([(x, -258), (x + 27, -213), (x, -213)], '#ddd0ac', i + 6, 0.6)
        for v in (-222, -230, -238):
            t.ln([(x - 14 + (v + 222) * -0.3, v), (x + 12 + (v + 222) * 0.3, v)], 1.5, '#8a8272', 3, 0.2)
        t.rc(x - 30, -211, x + 30, -205, ['#d8483a', '#3a6cb4', '#f2b632'][i], 4, 1, 0.8)
    t.net([(-862, -566), (-700, -520), (-560, -560), (-592, -470), (-700, -408), (-800, -424), (-862, -480)], step=24, floats=((-800, -436, 15, '#e8734a'), (-700, -418, 17, '#f2b632'), (-604, -478, 14, '#e8734a')))
    t.star(-748, -486, 27, '#a83f22', 4, 5, 0.52, 3).star(-748, -486, 23, '#f08a5a', 5, 5, 0.52, 0.8)
    t.frame(230, -300, 128, 96, '#8a5a34', '#e7d3a2', 4)                   # chart of the bay
    t.sh([(182, -286), (206, -318), (238, -322), (262, -300), (246, -274), (206, -270)], '#9cbf7a', 5, 1, True).stitch([(196, -282), (228, -296), (270, -312)], '#c9402f', 2, 5, 4, 0.6, True).ln([(266, -316), (276, -306)], 3.4, '#c9402f', 3, 0.6).ln([(276, -316), (266, -306)], 3.4, '#c9402f', 3, 0.6)
    t.buoy(660, -348, 60).ringhole(660, -348, 31, '#7aa2a5').stitch([(620, -300), (660, -290), (700, -300)], '#e2cf9e', 2, 5, 4)
    t.bunting([(-300, -552), (0, -508), (300, -552)], ['#d8483a', '#f6ecd2', '#3a6cb4', '#f2b632'], 25, 24).bunting([(300, -552), (590, -500), (856, -556)], ['#3a6cb4', '#f6ecd2', '#d8483a', '#f2b632'], 25, 22)
    return t.light(0.78, [(0, -330, 520, 0.46, '#ffdca0'), (-640, -140, 230, 0.3, '#8fe0ee'), (-440, -290, 210, 0.2, '#e8f6ff'), (440, -290, 210, 0.2, '#e8f6ff')])


def rabiola(t):
    t.base('#bfdcec')
    r = np.random.default_rng(4)
    at = [(x + (j % 2) * 70, -170 - j * 74) for j in range(6) for x in np.arange(XL, XR, 140)]
    for dx, dy, rr_ in ((-13, 2, 9), (0, -4, 13), (14, 2, 10), (2, 5, 9)):
        t.many([ring(x + dx, y + dy, rr_, rr_ * 0.84) for x, y in at], '#eaf5fa', 3, 0.8, 0.1, 0.3)
    t.wires([[(x + 62, y + 24), (x + 70, y + 30), (x + 78, y + 24)] for x, y in at], 2, '#7fb0cc', 3, 0.3, 0.1)
    t.wain(['#f0cf8c', '#e8c27a', '#f4d79a'], '#3a7fae').cornice('#b67b42')
    t.window(20, -290, 162, 150, '#fff3da', '#f2b632', 'scene3', (0.3, 0.3, 1.7), seed=5, pot=True)
    t.kite(-700, -372, 62, ('#e5533d', '#f7c74e', '#c9342f', '#f09a3a'), 3, face=True)
    t.kite(-290, -400, 54, ('#f7c74e', '#fff3da', '#f0a63a', '#e9b93a'), 7, ((0, 0), (10, 40), (-8, 76), (8, 112)))
    t.kite(210, -392, 52, ('#3a6cb4', '#7fc0e0', '#2b5f9e', '#5a94d0'), 5)
    t.kite(690, -388, 60, ('#2f8f86', '#8fd6c0', '#1f7a72', '#4fae9e'), 9, ((0, 0), (12, 40), (-6, 80), (10, 112)), True)
    t.kite(440, -452, 40, ('#d8483a', '#fff3da', '#b8372f', '#f0a0a0'), 4, ((0, 0), (-6, 30), (8, 56), (-4, 84)))
    t.cork(-520, -226, 196, 128, 6, '#a8713c', '#d9ae74', 8)
    t.rc(368, -330, 566, -196, '#7a4f2c', 4, 4, 6, grain='madeira').rc(373, -325, 561, -201, '#5a3a24', 5, 2, 0.8, grain='madeira')   # rack of threads
    for j in range(2):
        for i in range(5):
            x, y, c = 394 + i * 36, -268 + j * 62, ['#d8483a', '#f2b632', '#3a6cb4', '#2f8f86', '#e86f9a', '#8a5ab0', '#f08a3a', '#fff3da', '#5cb76a', '#c9402f'][i + j * 5]
            t.rc(x - 14, y - 48, x + 14, y - 41, '#e2c08a', 4, 2, 1.8, grain='madeira').rc(x - 11, y - 42, x + 11, y - 6, tn(c, 0.6), 4, 3, 1.4).rc(x - 10, y - 41, x + 10, y - 7, c, 5, 3, 0.6)
            for v in (-34, -26, -18):
                t.ln([(x - 9, y + v + 2), (x + 9, y + v - 2)], 1.3, tn(c, 0.74), 3, 0.2)
            t.rc(x - 14, y - 7, x + 14, y, '#e2c08a', 4, 2, 1.8, grain='madeira')
        t.board(368, -270 + j * 62, 566, -262 + j * 62, '#a8713c', 5 + j, 2, 3)
    for i, (x, c) in enumerate(((-420, '#d8483a'), (-404, '#f2b632'), (-388, '#2f8f86'), (120, '#e86f9a'), (134, '#3a6cb4'))):
        t.ln([(x, -596), (x + 6, -540), (x - 5, -490), (x + 5, -440 - (i % 3) * 14)], 8, c, i + 2, 2.4, True)
    return t.light(0.86, [(-160, -340, 460, 0.32, '#ffe6b0'), (20, -290, 260, 0.24, '#f4fbff'), (560, -330, 360, 0.16, '#ffe6b0')], (1, 1, 1))


def fole(t):
    t.ashlar(['#e9ecee', '#dfe4e9', '#f1f1ee', '#d8dfe6', '#e6e2da'], '#a7b3c0', 5, (56, 66), (110, 170), bevel=7)
    t.rc(XL, -128, XR, 4, '#7f97b4', 4, 0, 5)
    for i, x in enumerate(np.arange(XL, XR, 96)):
        t.rc(x + 5, -114, x + 91, -20, '#5f7fa8', 4 + i % 7, 4, 2.4).rc(x + 13, -106, x + 83, -28, '#86a4c8', 5 + i % 7, 3, 1.2).star(x + 48, -67, 19, G1, 5, 4, 0.36, 1.2)
    t.rc(XL, -136, XR, -122, G2, 5, 3, 5).rc(XL, -13, XR, 4, '#4f6a90', 5, 2, 4)
    A = lambda w, h, b=-128: [(u, v) for u, v in arch(0, b, w, h, 0.0)]    # the great window behind the bell
    t.sh(A(352, 424), '#8fa3bb', 3, 7, grain='pedra').sh(A(330, 412), G2, 4, 2).sh(A(312, 402), '#5a4a30', 5, 0.8)
    t.view(A(304, 398), 'scene3', (0.42, 0.24, 1.25), 1.04)
    for x in (-51, 51):
        t.ln([(x, -128), (x, -508)], 7, G2, 4, 2.4)
    t.ln([(-150, -300), (150, -300)], 7, G2, 4, 2.4).el(0, -300, 17, 17, G4, 4, 3).el(0, -300, 14, 14, G1, 5, 0.8)
    for x in (-856, -330, 330, 856):                                       # pilasters
        t.rc(x - 27, -590, x + 27, -128, '#b9c6d4', 5, 2, 7, grain='pedra').rc(x - 21, -584, x + 21, -134, '#f3f4f2', 6, 2, 1.2, grain='pedra')
        for o in (-10, 0, 10):
            t.ln([(x + o, -560), (x + o, -156)], 2.4, '#c3ccd6', 3, 0.6)
        t.rc(x - 38, -600, x + 38, -574, G2, 4, 4, 5).rc(x - 36, -146, x + 36, -124, G2, 4, 4, 5)
    for k, (x, fur, ear, hat) in enumerate(((-690, '#b98a5a', '#8a6038', '#3a6cb4'), (-575, '#d9d2c4', '#a89f90', '#8c1f2a'), (-460, '#8f9aa8', '#5f6a78', '#2f7a5c'))):
        t.frame(x, -296, 98, 124, G2, ['#7fb0c4', '#c9a27a', '#9cbf9a'][k], 3 + k, True)
        for d in (-1, 1):
            t.el(x + d * 17, -322, 8, 10, ear, 4, 1.4)
        t.el(x, -258, 25, 19, hat, 4, 1.6).el(x, -300, 22, 24, fur, 5, 2).el(x, -290, 11, 8, tn(fur, 1.25), 5, 0.8).el(x, -294, 4, 3, '#3a2a26', 3, 0.4)
        t.el(x - 8, -305, 2.4, 3, '#2f2420', 3, 0.3).el(x + 8, -305, 2.4, 3, '#2f2420', 3, 0.3)
        t.rc(x - 17, -334, x + 17, -324, hat, 5, 2, 1.6).rc(x - 10, -350, x + 10, -330, hat, 5, 3, 1.6)
        t.rc(x - 26, -222, x + 26, -208, G2, 4, 3, 2.4).ln([(x - 16, -215), (x + 16, -215)], 2, '#7a5a24', 3, 0.2)
    t.rc(384, -366, 654, -180, '#5a3a24', 4, 5, 6, grain='madeira').rc(389, -361, 649, -185, '#b67b42', 5, 4, 1.4, grain='madeira').rc(401, -349, 637, -197, '#a9d4e6', 6, 2, 0.8)   # chart of the winds
    for p, c in (([(424, -300), (470, -330), (520, -316), (508, -282), (450, -276)], '#dcecb4'), ([(540, -296), (590, -316), (622, -286), (596, -256), (552, -262)], '#f2dca0'), ([(440, -238), (486, -252), (520, -232), (486, -212), (446, -214)], '#dcecb4')):
        t.sh(p, tn(c, 0.7), 5, 2, True).sh((np.array(p) - np.mean(p, 0)) * 0.94 + np.mean(p, 0), c, 6, 0.6, True)
    for y in (-322, -262, -222):
        t.ln([(414, y), (470, y - 12), (530, y + 6), (600, y - 10), (624, y - 20)], 3, '#ffffff', 3, 0.8, True)
    compass(t, 606, -226, 19)
    for d in (-1, 1):                                                      # banners
        x = d * 245
        t.ln([(x - 40, -562), (x + 40, -562)], 6, G2, 3, 2.4)
        q = np.array([(x - 34, -560), (x + 34, -560), (x + 34, -424), (x, -394), (x - 34, -424)])
        t.sh(q, '#1f4a7a', 4, 5).sh((q - q.mean(0)) * 0.93 + q.mean(0), '#3a78b8', 5, 1)
        t.ln([(x - 18, -470), (x - 4, -494), (x + 14, -482), (x + 6, -462), (x - 6, -470)], 5, '#fff3da', 4, 1.4, True).stitch([(x - 27, -552), (x - 27, -430), (x, -406), (x + 27, -430), (x + 27, -552)], G1, 2, 6, 5)
    t.rc(XL, -636, XR, -604, '#5f7fa8', 4, 3, 7).rc(XL, -608, XR, -598, G2, 4, 3, 4)
    return t.light(0.86, [(0, -330, 420, 0.24, '#f6fbff'), (0, -430, 420, 0.24, '#ffe2a8'), (-560, -330, 330, 0.18, '#ffe2a8'), (520, -300, 330, 0.18, '#ffe2a8')], (1, 1, 1.01))


def bri(t):
    t.base('#fbd9bd').stripes('#f8cdaa', 84, 42)
    at = [(x + 21 + (j % 2) * 42, -160 - j * 66, j) for j in range(7) for x in np.arange(XL, XR, 84)]
    for d in (-1, 1):                                                      # little birds
        t.many([[(x, y), (x + d * 7, y - 7), (x + d * 15, y - 5), (x + d * 8, y - 2)] for x, y, _ in at], '#e58a5e', 3, 0.7, 0.2, 0.4)
    t.many([ring(x, y + 1, 4, 3) for x, y, _ in at], '#e58a5e', 3, 0.6, 0.2, 0.4)
    t.wain(['#fff0d6', '#f8e4c2', '#fdf4e0'], '#d8583a').cornice('#b0703e')
    for x, y, a, b in ((-650, -372, '#d8483a', '#fff6e2'), (-480, -420, '#3a78b8', '#fff6e2'), (-310, -366, '#f2a53a', '#fff6e2')):   # windsocks
        t.ln([(x - 48, y - 40), (x - 48, y + 60)], 6, '#8a5a34', 3, 3, grain='madeira').el(x - 48, y - 42, 6, 6, G1, 3, 2)
        n = 5
        for i in range(n):
            u0, u1 = i / n, (i + 1) / n
            h0, h1 = 26 - 13 * u0, 26 - 13 * u1
            c0, c1 = y - 24 + 26 * u0 ** 1.4, y - 24 + 26 * u1 ** 1.4
            t.sh([(x - 42 + u0 * 118, c0 - h0), (x - 42 + u1 * 118 + 1, c1 - h1), (x - 42 + u1 * 118 + 1, c1 + h1), (x - 42 + u0 * 118, c0 + h0)], a if i % 2 == 0 else b, i + 3, 2.4)
        t.el(x - 42, y - 24, 6, 26, tn(a, 0.5), 4, 1.6)
        for k in range(3):
            t.ln([(x + 76, y - 4 + k * 5), (x + 94 + k * 4, y + 8 + k * 8)], 3, a, 3, 1)
    t.porthole(60, -296, 82, 'scene3', (0.7, 0.3, 1.7), metal='#c9824a')
    t.pot(16, -190, 0.9, 4).shelf(-28, 148, -190, '#c48c4f').pot(108, -190, 0.8, 9, ('#fff3da', '#7fc0e0', '#e86f9a'))
    t.ln([(330, -470), (520, -444), (720, -462), (850, -480)], 3, '#8a6a4a', 3, 1.4, True)   # snapshots on a string
    for i, (x, y) in enumerate(((372, -462), (446, -452), (522, -444), (600, -450), (680, -458), (760, -468))):
        f = lambda p: turn(np.array(p, np.float32) + (x, y), 0.06 * (-1) ** i, (x, y))
        t.sh(f(rect(-27, 4, 27, 66)), '#fffaf0', i + 2, 2.6)
        t.view(f(rect(-22, 9, 22, 52)), f'scene{[3, 0, 5, 1, 7, 2][i]}', (0.2 + 0.12 * i, 0.4, 1.8), 1, (1, 1, 1), 0.2)
        t.rc(x - 3.4, y - 7, x + 3.4, y + 12, '#d9a35c', 4, 1.4, 1.6)
    r = np.random.default_rng(3)
    for i in range(3):                                                     # feathers pinned on the wall
        x, y, c = 208 + i * 34, -432 + (i % 2) * 20, ['#e58a5e', '#7fb0cc', '#f2b632'][i]
        t.ln([(x, y - 34), (x, y + 36)], 2.4, '#8a6a4a', 3, 1).sh([(x, y - 40), (x + 11, y - 14), (x + 9, y + 18), (x, y + 28), (x - 9, y + 18), (x - 11, y - 14)], c, i + 2, 2.2, True).ln([(x, y - 34), (x, y + 38)], 1.8, '#fff3da', 3, 0.4)
    return t.light(0.86, [(-110, -340, 460, 0.32, '#ffdca0'), (60, -296, 240, 0.2, '#ffffff'), (540, -300, 380, 0.16, '#ffe0b0')], (1.0, 0.98, 0.95))


def moinho(t):
    t.ashlar(['#efe2c4', '#e8d8b6', '#f5ead2', '#e2d0aa'], '#b59c74', 8, (46, 58), (76, 130), bevel=6, vary=0.03)
    t.wain(['#a8713c', '#b67b42', '#9a6434'], '#7a4f2c', h=96)
    for x in (-872, -500, 500, 872):
        t.beam(x - 17, -598, x + 17, 0, '#8b5630', 5 + abs(x) % 7)
    for d in (-1, 1):
        t.ln([(d * 500, -420), (d * 640, -590)], 18, '#9a6238', 4, 5, grain='madeira', force=1.6).ln([(d * 500, -420), (d * 380, -590)], 18, '#8b5630', 5, 5, grain='madeira', force=1.6)
    t.beam(XL, -636, XR, -596, '#8b5630', 4, 8)
    t.window(-180, -312, 122, 120, '#a8713c', '#d8483a', 'scene0', (0.88, 0.5, 1.9), seed=4, pot=False).window(268, -330, 122, 120, '#a8713c', '#d8483a', 'scene0', (0.3, 0.4, 2.2), seed=7)
    t.ln([(-352, -372), (-352, -590)], 22, '#6d4326', 4, 5, grain='madeira', force=1.6)
    t.gear(-352, -372, 96, 14, '#b67b42', 4).gear(-352 - 128, -300, 46, 8, '#c9964f', 7, spokes=4, a0=0.2)
    t.shelf(588, 800, -300, '#a8713c')
    for i, (x, r_) in enumerate(((622, 26), (680, 21), (736, 28))):         # sieves and a sheaf of wheat
        t.el(x, -300 - r_, r_, r_, '#7a4f2c', 4, 3).el(x, -300 - r_, r_ - 4, r_ - 4, '#e9d6a8', 5, 0.8)
        for o in np.linspace(-0.6, 0.6, 5):
            t.ln([(x + o * r_, -300 - r_ - (r_ - 6) * np.sqrt(1 - o * o)), (x + o * r_, -300 - r_ + (r_ - 6) * np.sqrt(1 - o * o))], 1, '#b59a62', 3, 0.2)
    for i in range(17):
        a = -np.pi / 2 + (i - 8) * 0.075
        x, y = 690 + np.cos(a) * 96, -436 - np.sin(a) * -96
        t.ln([(690, -410), (x, y)], 2.2, '#d9a93f', 3, 0.7).leaf([(x, y)] * 3, 17, np.array([a - 0.3, a, a + 0.3]), 6, ['#f2c95a', '#e0a63a', '#c98a2a'], i)
    t.ln([(676, -430), (704, -430)], 8, '#d8483a', 3, 2)
    for i in range(9):
        t.ln([(690 + (i - 4) * 3, -412), (690 + (i - 4) * 7, -356)], 2.2, '#d9a93f', 3, 0.7)
    t.cork(-690, -330, 150, 104, 9, '#8a5a34', '#e2c08a', 5, None)
    return t.light(0.84, [(0, -330, 520, 0.40, '#ffdca0'), (-180, -312, 200, 0.16, '#fff4d8'), (268, -330, 200, 0.16, '#fff4d8')], (1, 0.99, 0.95))


def cogumelo(t):
    t.base('#f6e7ca')
    for i in range(61):                                                    # gills: the wall is the inside of a big mushroom
        a = np.pi * (i + 0.5) / 61
        p, w = np.array([0, -760.0]), 0.0135
        l = 2100
        t.sh([p + (np.cos(a - w) * 130, np.sin(a - w) * 130), p + (np.cos(a - w) * l, np.sin(a - w) * l), p + (np.cos(a + w * 0.4) * l, np.sin(a + w * 0.4) * l), p + (np.cos(a + w * 0.4) * 130, np.sin(a + w * 0.4) * 130)], '#ecd3a6' if i % 2 else '#f0dcb4', i + 2, 2.6)
    t.many([rect(XL, -120, -1000, -119)], '#f6e7ca', 1, 0)
    t.wain(['#a87a4e', '#b5865a', '#9b6d44'], '#6f9a55')
    t.beam(XL, -632, XR, -600, '#8a6a44', 4, 8)
    for x in (-872, 872):
        t.beam(x - 17, -600, x + 17, 4, '#8a6a44', 6)
    t.porthole(400, -306, 76, 'scene1', (0.55, 0.4, 1.8), 0.92, (1.0, 0.94, 1.02), '#9a6a3c')
    for k, (x0, x1, y) in enumerate(((-250, -40, -330), (-250, -40, -226))):
        t.shelf(x0, x1, y, '#9b6d44')
        for i in range(4):
            x = x0 + 32 + i * 48
            if (i + k) % 2 == 0:
                t.jar(x, y, 32, 46, ['#e0a63a', '#c9563a', '#7a9a4a', '#8a5ab0'][(i + k) % 4], i + k, '#8a6a44')
            else:
                p = t.q((x, y))
                mushroom(t.i, p[0], p[1], 1.3 * t.k, ['#d8483a', '#f2b632', '#3f9a8c', '#e86f9a'][(i + 2 * k) % 4], i + 4)
    r = np.random.default_rng(5)
    for i, x in enumerate((60, 96, 134, 172, 208)):                        # drying strings
        l = 66 + 26 * (i % 3)
        t.ln([(x, -600), (x, -600 + l + 90)], 2, '#8a6a4a', 3, 0.8)
        for j in range(4):
            y = -600 + l + j * 26
            a = np.linspace(np.pi, 2 * np.pi, 14)
            t.rc(x - 3, y, x + 3, y + 12, '#f3e6c8', 3, 1, 1).sh(np.stack([x + np.cos(a) * 12, y + 3 + np.sin(a) * 11], 1), ['#d9764a', '#c9a06a', '#d8483a'][(i + j) % 3], j + 2, 1.8)
    for x, c in ((-430, '#f2a53a'), (262, '#f2a53a')):                     # mushroom lamps
        t.ln([(x, -600), (x, -470)], 5, '#6f5a3a', 3, 2)
        a = np.linspace(np.pi, 2 * np.pi, 30)
        t.rc(x - 13, -452, x + 13, -420, '#fff0c4', 4, 6, 2)
        t.sh(np.concatenate([np.stack([x + np.cos(a) * 52, -446 + np.sin(a) * 50], 1), [(x + 40, -438), (x - 40, -438)]]), '#a8481c', 4, 5).sh(np.concatenate([np.stack([x + np.cos(a) * 48.6, -448 + np.sin(a) * 46], 1), [(x + 38, -442), (x - 38, -442)]]), c, 5, 1.2)
        t.dots([(x - 26, -466), (x - 4, -480), (x + 22, -468)], 6, '#fff6de', 1.6)
    t.bunting([(-850, -548), (-640, -500), (-470, -548)], ['#7aa85c', '#f2b632', '#d8483a', '#fff3da'], 25, 14).bunting([(330, -548), (590, -500), (850, -548)], ['#7aa85c', '#f2b632', '#d8483a', '#fff3da'], 25, 19)
    t.light(0.80, [(-430, -420, 380, 0.5, '#ffd08a'), (262, -420, 380, 0.5, '#ffd08a'), (-670, -320, 170, 0.3, '#8ff0e0'), (400, -306, 200, 0.12, '#e6d8ff')])
    return t.glow(-430, -424, 96, '#ffd890', 0.6).glow(262, -424, 96, '#ffd890', 0.6)


def relojoaria(t):
    t.base('#ecd2a0').lattice('#dcbb80', '#c98a4a')
    t.wain(['#2f7f86', '#3a8f94', '#287078'], '#e0b060').cornice('#8b5630', braces=False)
    for i in range(int((XR - XL) / 58) + 1):                               # striped awning
        x = XL + i * 58
        a = np.linspace(np.pi, 0, 10)
        t.sh(np.concatenate([[(x, -600)], np.stack([x + 29 + np.cos(a) * 29, -536 + np.sin(a) * 20], 1), [(x + 58, -600)]]), '#d8583a' if i % 2 == 0 else '#fff0d0', i % 17 + 2, 4)
    t.rc(XL, -606, XR, -592, G2, 4, 3, 4)
    for i, (x, y, k, roof, body, h) in enumerate(((-690, -372, 1.12, '#b8372f', '#a8713c', (3, 0)), (-560, -430, 1.0, '#2f7a5c', '#c48c4f', (7, 20)), (-440, -372, 1.08, '#3a5fa8', '#a8713c', (10, 10)), (-624, -232, 0.92, '#d98a2a', '#8a5a34', (1, 45)), (-498, -234, 0.92, '#7a3a8a', '#b67b42', (5, 30)), (-372, -240, 0.92, '#b8372f', '#8a5a34', (8, 5)))):
        t.cuckoo(x, y, k, roof, body, h, True, i + 2)
    t.clock(-250, -420, 46, '#c9824a', '#fff4d8', (4, 40), 3).clock(-90, -446, 38, '#7f97b4', '#eef6f8', (9, 15), 5).clock(80, -400, 54, G2, '#fff4d8', (12, 25), 7)
    t.porthole(90, -240, 56, 'scene2', (0.62, 0.5, 2.0), 1.0, (1, 1, 1), '#c9964f')
    t.gear(-232, -318, 34, 10, '#c9964f', 4, spokes=4).gear(-172, -300, 25, 8, '#8d97a6', 6, spokes=4, a0=0.3)
    t.frame(196, -386, 66, 88, '#8a5a34', '#f6e4bc', 5)
    compass(t, 196, -386, 21)
    t.cork(560, -282, 176, 142, 5, '#2f7f86', '#f0dcae', 6, None)
    t.clock(560, -430, 42, '#d8583a', '#fff4d8', (6, 0), 9)
    t.clock(764, -330, 48, '#6a4a8a', '#fff4d8', (2, 35), 8).gear(764, -218, 40, 11, '#c9964f', 9, spokes=5)
    return t.light(0.82, [(-150, -330, 480, 0.40, '#ffd896'), (420, -330, 420, 0.34, '#ffd896'), (90, -240, 150, 0.16, '#fff2d0')])


def ensaio(t):
    t.base('#e7a3a6').stripes('#dd9096', 70, 35)
    n = [(x + 17 + (j % 2) * 35, -170 - j * 70) for j in range(6) for x in np.arange(XL, XR, 70)]
    t.many([ring(x - 4, y + 7, 4.6, 3.6) for x, y in n], '#f6cfc4', 3, 0.6, 0.15, 0.4)
    t.wires([[(x, y + 6), (x, y - 9), (x + 7, y - 5)] for x, y in n], 2, '#f6cfc4', 3, 0.4, 0.15)
    t.wain(['#8c3a3f', '#983f45', '#7f3338'], '#e0b060').cornice('#7a3a34', braces=False)
    X = np.linspace(-268, 330, 90)                                         # the staff floats like a ribbon
    f = lambda x, o: -346 + 20 * np.sin((x + 268) / 130) + o * 17
    t.dark([(-270, -390), (330, -380), (330, -250), (-270, -270)], 0.10, 30)
    for o in range(5):
        t.ln(np.stack([X, f(X, o)], 1), 4.4, '#8a5f1c', 3, 3).ln(np.stack([X, f(X, o) - 0.5], 1), 2.6, G1, 4, 0.6)
    c = [(-196, -246), (-216, -230), (-228, -250), (-206, -268), (-178, -254), (-176, -300), (-190, -350), (-196, -398), (-180, -436), (-162, -418), (-172, -376), (-214, -336), (-222, -302), (-196, -284), (-168, -300), (-178, -324), (-200, -316)]
    t.ln(c, 17, '#7a4f12', 3, 6, True).ln(c, 11, G1, 4, 1.4, True).ln([(p[0] - 1.6, p[1] - 1.6) for p in c], 3, G0, 5, 0.4, True)
    for i, (x, o, fl) in enumerate(((-96, 3.2, 1), (-30, 1.4, 0), (34, 2.2, 1), (110, 0.6, 0), (176, 2.8, 1), (250, 1.6, 0))):
        y, col = f(x, o), ['#7c1c3a', '#22336f', '#1f5c50'][i % 3]
        t.ln([(x + 11, y), (x + 11, y - 56)], 5, col, 3, 1.6).el(x, y, 14, 10.4, col, 4, 2.6)
        if fl:
            t.sh([(x + 9, y - 58), (x + 30, y - 40), (x + 26, y - 22), (x + 24, y - 34), (x + 9, y - 44)], col, 5, 1.8)
    for d in (-1, 1):                                                      # velvet on both sides
        a, b = sorted((d * 880, d * 640))
        p, q = t.q((a, -604)), t.q((b, -6))
        drape(t.i, p[0], q[0], p[1], q[1], '#a3243a', 4, 0.6, 7, side=-d if d > 0 else 0)
    n_ = 13
    for i in range(n_):
        u = -760 + 1520 * i / n_
        a = np.linspace(np.pi, 0, 12)
        w = 1520 / n_
        t.sh(np.concatenate([[(u, -606)], np.stack([u + w / 2 + np.cos(a) * w / 2, -566 + np.sin(a) * 34], 1), [(u + w, -606)]]), '#a3243a', i, 4, force=1.5).ln(np.stack([u + w / 2 + np.cos(a) * w / 2, -566 + np.sin(a) * 34], 1), 5, G1, 3, 1.6)
    t.rc(XL, -612, XR, -596, G2, 4, 3, 5)
    t.cork(292, -214, 132, 92, 7, '#a8713c', '#f0d4a0', 5, None)
    for k, (x, h) in enumerate(((-420, True), (430, True), (-520, False))):  # theatre masks
        P.mask_face(t.i, *t.q((x, -398 if h else -340)), 32 * t.k, ['#f6d27a', '#fff3da', '#9fc4e6'][k], h, 4 + k)
    return t.light(0.80, [(-300, -400, 420, 0.40, '#ffd8a0'), (360, -400, 420, 0.40, '#ffd8a0'), (0, -330, 330, 0.18, '#fff0d0')])


def farol(t):
    t.ashlar(['#f3efe6', '#eae4d8', '#fbf8f0', '#e2dccf'], '#aeb6bd', 6, (50, 60), (90, 150), bevel=7, vary=0.03)
    t.rc(XL, -196, XR, -158, '#d8483a', 4, 0, 1.4, grain='pedra').rc(XL, -192, XR, -188, '#f08a78', 4, 0, 0.4)
    t.wain(['#3f78a8', '#4a86b6', '#376c9a'], '#fff3da').cornice('#3f6f98', braces=False)
    X = np.linspace(-860, 860, 90)
    t.ln(np.stack([X, -126 + 4 * np.sin(X / 38)], 1), 7, '#e2cf9e', 4, 3)
    t.porthole(-205, -322, 66, 'scene5', (0.2, 0.7, 1.9)).porthole(225, -322, 66, 'scene5', (0.62, 0.66, 1.9))
    t.rc(-590, -372, -330, -208, '#5a3a24', 4, 4, 6, grain='madeira').rc(-585, -367, -335, -213, '#b67b42', 5, 3, 1.4, grain='madeira').rc(-574, -356, -346, -224, '#a4d2de', 6, 2, 0.8)
    for p, c in (([(-548, -300), (-514, -334), (-470, -318), (-480, -280), (-526, -270)], '#f3dca6'), ([(-436, -270), (-410, -300), (-372, -286), (-380, -252), (-420, -246)], '#f3dca6')):
        t.sh(p, tn(c, 0.7), 5, 2, True).sh((np.array(p) - np.mean(p, 0)) * 0.92 + np.mean(p, 0), c, 6, 0.6, True)
    t.stitch([(-508, -290), (-470, -254), (-436, -254), (-404, -276)], '#c9402f', 2.4, 6, 5, 0.8, True)
    compass(t, -384, -326, 18)
    t.buoy(440, -352, 54).ringhole(440, -352, 28, '#efe9dd')
    t.ln([(740, -560), (740, -470)], 4, '#5a6470', 3, 1.6)
    p = t.q((740, -430))
    lantern(t.i, p[0], p[1], 1.5 * t.k, '#8a6424')
    for i, x in enumerate((-742, -706, -670)):                             # signal flags
        for j in range(4):
            c = [('#d8483a', '#fff6e2'), ('#3a6cb4', '#f2c84a'), ('#f2c84a', '#33283c'), ('#fff6e2', '#3a6cb4')][(i + j) % 4]
            y = -540 + j * 46
            t.rc(x - 15, y, x + 15, y + 30, c[0], i + j, 1, 2.2)
            t.sh(rect(x - 15, y + 10, x + 15, y + 20) if j % 2 else [(x - 15, y), (x + 15, y + 15), (x - 15, y + 30)], c[1], 4, 0.5)
        t.ln([(x - 15, -548), (x - 15, -350)], 2, '#e2cf9e', 3, 0.7)
    t.light(0.84, [(0, -290, 430, 0.42, '#fff0b8'), (-460, -350, 330, 0.30, '#ffdca0'), (740, -430, 260, 0.34, '#ffd08a')], (0.98, 1, 1.01))
    return t.glow(740, -430, 80, '#ffd890', 0.55)


def palafita(t):
    t.planks(['#7f9a86', '#8ea68e', '#74907e', '#99ae94'], 6, 62, across=False, joint='#33463e')
    t.wain(['#6a4f3a', '#785a42', '#5e4634'], '#c9a46a', h=92)
    r = np.random.default_rng(6)
    for j, (y, l) in enumerate(((-636, 104), (-642, 74), (-652, 50))):      # fringe of thatch
        n = 190
        x = np.linspace(XL, XR, n) + r.uniform(-5, 5, n)
        leaves(t.i, t.q(np.stack([x, np.full(n, float(y))], 1)), l * t.k * r.uniform(0.8, 1.2, n), np.pi / 2 + r.normal(0, 0.10, n), np.full(n, 11.0), np.array([rgb(['#e0b860', '#cfa24a', '#ecca7a', '#b98a3a'][i % 4]) for i in range(n)]), 0.1, 0.4, 3)
    for x in (-872, 0, 872):
        t.beam(x - 15, -560, x + 15, 4, '#8a6a4a', 5 + abs(x) % 5)
    t.porthole(-420, -316, 66, 'scene5', (0.06, 0.66, 1.8), metal='#b98a5a').porthole(470, -316, 66, 'scene5', (0.9, 0.62, 1.8), metal='#b98a5a')
    t.rc(-306, -330, -52, -186, '#5a3a24', 4, 4, 6, grain='madeira').rc(-301, -325, -57, -191, '#c48c4f', 5, 3, 1.4, grain='madeira').rc(-290, -314, -68, -202, '#e9d6a4', 6, 2, 0.8, force=1.7)
    for p, c in (([(-268, -270), (-240, -300), (-200, -290), (-206, -254), (-250, -244)], '#9cbf7a'), ([(-166, -246), (-140, -276), (-100, -262), (-108, -224), (-150, -218)], '#9cbf7a')):
        t.sh(p, tn(c, 0.6), 5, 1.6, True).sh((np.array(p) - np.mean(p, 0)) * 0.92 + np.mean(p, 0), c, 6, 0.5, True)
    t.stitch([(-230, -262), (-196, -236), (-166, -240), (-128, -250)], '#c9402f', 2.4, 6, 5, 0.8, True).ln([(-135, -257), (-121, -243)], 3.6, '#c9402f', 3, 0.7).ln([(-121, -257), (-135, -243)], 3.6, '#c9402f', 3, 0.7)
    t.net([(600, -520), (720, -486), (856, -520), (850, -330), (770, -236), (660, -262), (604, -360)], step=26, floats=((650, -270, 17, '#f08a5a'), (770, -246, 18, '#f2b632'), (838, -340, 15, '#f08a5a')))
    t.star(724, -400, 28, '#a83f22', 4, 5, 0.52, 3).star(724, -400, 24, '#f08a5a', 5, 5, 0.52, 0.8)
    a = np.linspace(np.pi, 2 * np.pi, 21)
    t.sh(np.concatenate([np.stack([688 + np.cos(a) * 22, -326 + np.sin(a) * 26], 1), [(688, -318)]]), '#c9675a', 4, 3)
    for u in np.linspace(-0.7, 0.7, 5):
        t.ln([(688, -322), (688 + u * 20, -326 - 24 * np.sqrt(1 - u * u))], 2, '#fbd3c2', 3, 0.5)
    for i, x in enumerate((60, 104, 148, 192, 236)):                       # wind chime of shells and glass
        l = 50 + 22 * (2 - abs(i - 2))
        t.ln([(x, -490), (x, -490 + l)], 1.8, '#e2cf9e', 3, 0.6)
        t.el(x, -490 + l, 11, 13, ['#f08a78', '#8fd6d0', '#fff3da', '#7fc0e0', '#f2c84a'][i], i + 2, 2.6).el(x - 3, -490 + l - 4, 3, 3, '#ffffff', 3, 0.3)
    t.ln([(44, -492), (148, -512), (252, -492)], 8, '#b98a5a', 4, 3, True, grain='madeira')
    return t.light(0.80, [(0, -350, 520, 0.44, '#ffdca0'), (-420, -316, 200, 0.18, '#eafcff'), (470, -316, 200, 0.18, '#eafcff')], (0.99, 1.0, 0.95))


def correio(t):
    t.planks(['#3f5f58', '#47695f', '#385650', '#4c7066'], 5, 58, across=False, joint='#16241f')
    t.wain(['#6d3a2a', '#7a4430', '#603224'], G2, h=118)
    t.rc(XL, -470, XR, -456, G2, 4, 3, 5)
    for x in np.arange(-846, 850, 188):
        t.ln([(x, -458), (x, -430)], 5, G2, 3, 2)
    for k, x in enumerate((-196, 196)):                                    # night outside the windows
        t.window(x, -300, 158, 146, '#8a5a34', None, 'scene6', (0.32 + 0.3 * k, 0.34, 1.7), 0.62, (0.72, 0.84, 1.25), False, 4 + k)
        for d in (-1, 1):
            u = x + d * 66
            t.sh([(u - 24, -382), (u + 24, -382), (u + 20 + d * 4, -300), (u + 10 + d * 12, -222), (u - 16 + d * 12, -222), (u - 14, -300)], '#a3243a', 4 + k, 3.4, True).ln([(u - 16 + d * 8, -272), (u + 20 + d * 4, -276)], 7, G1, 3, 2)
        t.rc(x - 100, -396, x + 100, -376, '#a3243a', 5, 4, 4).rc(x - 100, -380, x + 100, -374, G1, 5, 2, 1.6)
    r = np.random.default_rng(3)
    x = -838                                                               # parcels on the rack
    while x < 830:
        w, h = r.uniform(52, 104), r.uniform(36, 76)
        c = ['#c48c4f', '#b67b42', '#d9a35c', '#a8713c', '#8fb0a0', '#c9675a'][int(r.integers(6))]
        t.rc(x, -471 - h, x + w, -471, tn(c, 0.55), int(x) % 9 + 9, 3, 4).rc(x + 2, -469 - h, x + w - 2, -473, c, int(x) % 7 + 9, 2, 0.8)
        t.ln([(x + w * 0.4, -470 - h), (x + w * 0.4, -472)], 3, '#f6ecd2', 3, 0.7).ln([(x + 2, -471 - h * 0.5), (x + w - 2, -471 - h * 0.5)], 3, '#f6ecd2', 3, 0.7)
        t.rc(x + w * 0.62, -466 - h, x + w * 0.62 + 17, -446 - h, '#d8483a', 4, 1, 1).star(x + w * 0.62 + 8.5, -456 - h, 6, '#fff3da', 3, 5, 0.46, 0.4)
        x += w + r.uniform(4, 34)
    t.rc(XL, -636, XR, -600, '#2c4640', 4, 3, 7).rc(XL, -604, XR, -594, G2, 4, 3, 4)
    t.rc(384, -372, 640, -206, '#5a3a24', 4, 4, 6, grain='madeira').rc(389, -367, 635, -211, G2, 5, 3, 1.2).rc(398, -358, 626, -220, '#f0dcae', 6, 2, 0.8, force=1.7)   # map of the line
    t.ln([(414, -240), (460, -270), (512, -262), (556, -300), (608, -334)], 6, '#6d4a34', 3, 1.4, True).ln([(414, -240), (460, -270), (512, -262), (556, -300), (608, -334)], 2.4, '#d8483a', 3, 0.4, True)
    t.dots([(414, -240), (460, -269), (512, -263), (556, -299), (608, -334)], 6, '#fff6de', 2).sh([(420, -300), (446, -340), (472, -300)], '#7f9ac0', 4, 1).sh([(438, -328), (446, -340), (454, -328), (446, -322)], '#ffffff', 4, 0.4).sh([(560, -236), (590, -266), (616, -236)], '#7aa85c', 4, 1)
    t.clock(0, -330, 42, G2, '#fff4d8', (11, 55), 4)
    t.rc(-38, -252, 38, -196, '#7c1c1c', 4, 6, 5).rc(-34, -248, 34, -200, '#d8483a', 5, 5, 1).rc(-22, -238, 22, -232, '#3a1012', 4, 2, 0.6).sh([(-20, -224), (20, -224), (20, -204), (-20, -204)], '#fff6de', 4, 1).ln([(-20, -224), (0, -212), (20, -224)], 2, '#b39a6c', 3, 0.4)
    return t.light(0.78, [(-360, -390, 400, 0.52, '#ffcf86'), (360, -390, 400, 0.52, '#ffcf86'), (0, -330, 240, 0.14, '#ffe2a8')], (0.98, 1, 1.0))


ICEWALL = ['#cfe3f8', '#bcd6f2', '#dcecfb', '#aac9ec', '#c4d2f4']


def icicles(t, n, seed, l=(26, 110)):
    r = np.random.default_rng(seed)
    for i in range(n):
        x, h, w = r.uniform(XL, XR), r.uniform(*l), r.uniform(8, 17)
        t.sh([(x - w, -604), (x + w, -604), (x + r.uniform(-2, 2), -604 + h)], ['#dcecfb', '#c4dcf6', '#eef7ff'][i % 3], i, 3, grain='neve').ln([(x - w * 0.3, -600), (x - 1, -604 + h * 0.7)], 2.4, '#ffffff', 3, 0.3)
    return t


def iglu(t):
    t.ashlar(ICEWALL, '#7f9fd0', 6, (58, 70), (100, 160), 'neve', 11, 0.04)
    t.wain(['#a8713c', '#b67b42', '#9a6434'], '#d8483a', h=96)
    t.rc(XL, -640, XR, -598, '#eef6ff', 4, 3, 8, grain='neve')
    icicles(t, 60, 4)
    for x in (-872, 872):
        t.beam(x - 17, -604, x + 17, 4, '#9a6434', 5)
    A = lambda w, h: [(u, v) for u, v in arch(0, -112, w, h, 0.0)]         # the mirror of the prisms
    t.sh(A(212, 296), G4, 4, 7).sh(A(204, 291), G1, 5, 1.6).sh(A(184, 280), G3, 5, 0.8).sh(A(176, 276), '#dff0ff', 6, 0.8)
    m = [(-88, -112), (-88, -300), (-40, -372), (0, -388), (40, -372), (88, -300), (88, -112)]
    for p, c in (([(-88, -112), (-88, -300), (-10, -230)], '#c3e6ff'), ([(-88, -300), (-40, -372), (0, -388), (-10, -230)], '#e8d8ff'), ([(0, -388), (40, -372), (88, -300), (-10, -230)], '#fbe3f0'), ([(88, -300), (88, -112), (-10, -230)], '#c8f4e8'), ([(-88, -112), (88, -112), (-10, -230)], '#fdf0c8')):
        t.sh(p, c, 5, 0.8, edge=0.5)
    t.soft([(-70, -300), (-46, -340), (10, -160), (-14, -130)], '#ffffff', 0.45, 6, False).soft([(24, -356), (38, -350), (70, -220), (58, -210)], '#ffffff', 0.35, 5, False)
    for x, y, r_ in ((-52, -196, 9), (46, -258, 11), (18, -164, 7)):
        t.star(x, y, r_, '#ffffff', 4, 4, 0.26, 0.6)
    t.el(0, -414, 23, 23, G4, 4, 5).el(0, -414, 19, 19, '#8fdcf0', 5, 1).star(0, -414, 16, '#ffffff', 5, 6, 0.4, 1)
    for k, (x, y, s_) in enumerate(((-590, -300, 1.1), (-478, -316, 1.0), (-370, -296, 0.92))):    # the bear family
        t.frame(x, y, 96 * s_, 112 * s_, ['#a8713c', G2, '#3a78b8'][k], ['#bfe0f2', '#f6d8b0', '#cfe5c0'][k], 3 + k)
        for d in (-1, 1):
            t.el(x + d * 17 * s_, y - 16 * s_, 8 * s_, 8 * s_, '#e6eef6', 4, 1.4).el(x + d * 17 * s_, y - 16 * s_, 4 * s_, 4 * s_, '#b9c8da', 4, 0.4)
        t.sh([(x - 25 * s_, y + 43 * s_), (x - 20 * s_, y + 22 * s_), (x + 20 * s_, y + 22 * s_), (x + 25 * s_, y + 43 * s_)], ['#d8483a', '#2f7a5c', '#e86f9a'][k], 4, 1.4)
        t.el(x, y + 2 * s_, 23 * s_, 21 * s_, '#f8fbff', 5, 2).el(x, y + 10 * s_, 10 * s_, 7 * s_, '#dfe8f2', 5, 0.6).el(x, y + 6 * s_, 4.4 * s_, 3.2 * s_, '#33384a', 3, 0.4)
        t.el(x - 8 * s_, y - 2 * s_, 2.5, 3, '#2f2f40', 3, 0.3).el(x + 8 * s_, y - 2 * s_, 2.5, 3, '#2f2f40', 3, 0.3)
        t.rc(x - 24 * s_, y + 20 * s_, x + 24 * s_, y + 29 * s_, ['#f2c84a', '#d8483a', '#8fc3ea'][k], 5, 3, 1.4)
    t.window(560, -314, 150, 136, '#c48c4f', '#3a6cb4', 'scene7', (0.46, 0.34, 1.7), seed=5, pot=False)
    t.shelf(206, 372, -330, '#c48c4f').jar(236, -330, 32, 44, '#f2a53a', 3).jar(276, -330, 28, 36, '#d8483a', 4).jar(316, -330, 32, 46, '#8a5ab0', 5).pot(352, -330, 0.6, 6)
    P_ = [(-856, -536), (-560, -482), (-240, -538)]                        # a string of warm bulbs
    for pts in (P_, [(240, -538), (560, -482), (856, -536)]):
        Z = curve(pts)
        t.ln(Z, 2.6, '#33564e', 3, 1.2)
        for i, u in enumerate(np.linspace(0.04, 0.96, 11)):
            p = Z[int(u * (len(Z) - 1))]
            t.rc(p[0] - 3, p[1], p[0] + 3, p[1] + 6, '#33564e', 3, 1, 1).el(p[0], p[1] + 13, 6, 8, ['#ffd36a', '#ff9a7a', '#8fe0f0', '#ffe9b0'][i % 4], i, 1.6)
    return t.light(0.88, [(-160, -340, 460, 0.28, '#ffd8a0'), (0, -250, 200, 0.12, '#ffffff'), (280, -70, 260, 0.26, '#ffb45c'), (560, -314, 230, 0.14, '#ffffff')], (0.98, 1, 1.03))


def lapidacao(t):
    t.ashlar(['#c9cdf4', '#b8bfee', '#d8dbfa', '#aab4ea', '#cfd9f8'], '#7d84c8', 9, (54, 66), (90, 150), 'neve', 12, 0.05)
    t.wain(['#5f5a9a', '#6a65a8', '#544f8c'], '#d9c2f0', h=96)
    t.rc(XL, -640, XR, -598, '#e8e6fb', 4, 3, 8, grain='neve')
    icicles(t, 54, 9, (30, 130))
    for i, (x, k, pal) in enumerate(((-800, 1.1, ICE), (-300, 0.8, TEAL), (330, 0.9, ICE), (800, 1.2, TEAL))):   # crystals growing down from the ceiling
        for u in np.linspace(-1, 1, 5):
            p = t.q((x + u * 46 * k, -606))
            crystal(t.i, p[0], p[1], (118 - 56 * abs(u)) * k * t.k, 27 * k * t.k, np.pi + u * 0.5, pal, i * 9 + int(u * 4) + 8)
    t.window(110, -310, 156, 146, '#8a84c4', '#b48ad8', 'scene7', (0.66, 0.3, 1.8), seed=5, pot=False)
    for k, (x0, x1, y) in enumerate(((-560, -340, -350), (-560, -340, -242))):   # raw gems, sorted
        t.shelf(x0, x1, y, '#8a84c4')
        for i in range(5):
            x, c = x0 + 26 + i * 42, ['#e0576f', '#48c9b0', '#f2b632', '#6f8cf0', '#c07ae0', '#7ad0f0', '#f08a5a', '#8fd66a', '#e86fb0', '#5aa0e0'][i + k * 5]
            h, w = 34 + 8 * ((i + k) % 3), 15
            t.sh([(x - w, y), (x - w * 1.05, y - h * 0.55), (x - w * 0.3, y - h), (x + w * 0.6, y - h * 0.84), (x + w, y - h * 0.3), (x + w * 0.8, y)], tn(c, 0.5), i, 3).sh([(x - w * 0.86, y - 1), (x - w * 0.9, y - h * 0.54), (x - w * 0.26, y - h * 0.94), (x, y - h * 0.4)], tn(c, 1.25), i + 1, 0.6).sh([(x - w * 0.26, y - h * 0.94), (x + w * 0.54, y - h * 0.8), (x + w * 0.88, y - h * 0.3), (x, y - h * 0.4)], c, i + 2, 0.6).sh([(x, y - h * 0.4), (x + w * 0.88, y - h * 0.3), (x + w * 0.7, y - 1), (x - w * 0.86, y - 1)], tn(c, 0.8), i + 3, 0.6)
    t.rc(300, -372, 560, -208, '#4a4680', 4, 5, 6, grain='madeira').rc(306, -366, 554, -214, '#7a74b8', 5, 4, 1.2, grain='madeira')   # tools
    for i, x in enumerate(np.linspace(330, 530, 7)):
        t.el(x, -354, 3.4, 3.4, G1, 3, 1.4).ln([(x, -352), (x, -300)], 7, ['#c48c4f', '#a8713c'][i % 2], i, 2, grain='madeira')
        if i % 3 == 0:
            t.sh([(x - 15, -300), (x + 15, -300), (x + 13, -280), (x - 13, -280)], '#8d97a6', 4, 2.4)
        elif i % 3 == 1:
            t.sh([(x - 5, -302), (x + 5, -302), (x + 3, -244), (x, -236), (x - 3, -244)], '#aab4c0', 4, 2)
        else:
            t.el(x, -282, 15, 15, G3, 4, 2.6).el(x, -282, 11.5, 11.5, '#cfeaf6', 5, 0.8).soft([(x - 7, -284), (x - 2, -291), (x + 2, -289), (x - 5, -279)], '#ffffff', 0.7, 1.4)
    t.frame(690, -330, 116, 132, G2, '#fff3da', 4)                         # how to cut a stone
    for r_, c in ((40, '#8a84c4'), (37, '#e6e4fa')):
        a = np.arange(8) * np.pi / 4 + np.pi / 8
        t.sh(np.stack([690 + np.cos(a) * r_, -330 + np.sin(a) * r_], 1), c, 4, 0.8)
    a = np.arange(8) * np.pi / 4 + np.pi / 8
    for i in range(8):
        t.ln([(690 + np.cos(a[i]) * 37, -330 + np.sin(a[i]) * 37), (690 + np.cos(a[i] + 0.39) * 19, -330 + np.sin(a[i] + 0.39) * 19), (690 + np.cos(a[(i + 1) % 8]) * 37, -330 + np.sin(a[(i + 1) % 8]) * 37)], 1.6, '#6a65a8', 3, 0.3)
    return t.light(0.84, [(-460, -330, 400, 0.36, '#ffe0b0'), (440, -330, 400, 0.32, '#ffe0b0'), (110, -310, 230, 0.16, '#ffffff'), (660, -80, 230, 0.22, '#b8f4ff')], (0.99, 0.98, 1.03))


def restauro(t):
    t.base('#f0e0bc').lattice('#e2cc9c', '#b98a5a', 92)
    t.wain(['#6a3f5a', '#764866', '#5e3750'], G2).cornice('#7a4f34')
    t.window(-330, -312, 150, 146, '#8a5a34', '#7a4a9a', 'scene8', (0.2, 0.3, 1.8), 0.66, (0.80, 0.82, 1.2), False, 4)
    Z = curve([(-206, -470), (20, -436), (250, -470)])                     # pages hung to dry
    t.ln(Z, 3.4, '#8a6a4a', 3, 1.6)
    for i, u in enumerate(np.linspace(0.07, 0.93, 6)):
        p = Z[int(u * (len(Z) - 1))]
        f = lambda q: turn(np.array(q, np.float32) + p, 0.05 * (-1) ** i, p)
        t.sh(f(rect(-27, 2, 27, 78)), '#c9b283', i + 2, 3).sh(f(rect(-25.4, 3, 25.4, 76)), '#fff6de', i + 3, 0.6, force=1.7)
        if i % 2 == 0:
            for v in range(5):
                t.ln(f([(-18, 18 + v * 10), (18 - (v % 2) * 9, 18 + v * 10)]), 1.8, '#a8936a', 3, 0.2)
        else:
            t.sh(f([(-18, 58), (-4, 26), (8, 58)]), '#7aa85c', 4, 0.6).sh(f([(-2, 58), (10, 38), (20, 58)]), '#3f7f86', 4, 0.6).el(*f([(12, 24)])[0], 5, 5, '#f0a63a', 3, 0.4)
        for d in (-17, 17):
            t.rc(*(f([(d, 0)])[0] - (3, 8)), *(f([(d, 0)])[0] + (3, 9)), '#d9a35c', 4, 1.2, 1.4)
    t.cork(150, -262, 170, 118, 8, '#8a5a34', '#e2c08a', 6)
    t.shelf(330, 560, -378, '#8a5a34').spines(338, 470, -378, 58, 7).jar(500, -378, 30, 40, '#d8b24a', 3).jar(536, -378, 26, 34, '#8c1f2a', 5)
    t.rc(338, -308, 552, -206, '#5a3a24', 4, 4, 5, grain='madeira').rc(343, -303, 547, -211, '#a8713c', 5, 3, 1.2, grain='madeira')   # brushes, bone folders, thread
    for i, x in enumerate(np.linspace(360, 530, 8)):
        c = ['#c48c4f', '#fff3da', '#8a5a34', '#c9402f'][i % 4]
        t.ln([(x, -294), (x, -244)], 5, c, i, 1.6)
        if i % 2 == 0:
            t.rc(x - 5, -248, x + 5, -240, G2, 3, 1, 0.8).sh([(x - 5, -240), (x + 5, -240), (x + 3, -222), (x, -217), (x - 3, -222)], '#5a4030', 4, 1.2)
        else:
            t.sh([(x - 5, -246), (x + 5, -246), (x, -220)], '#fff6e6', 4, 1.2)
    t.frame(-560, -330, 128, 118, G2, '#5a3a5a', 5)                        # the seal of the restorers
    t.sh([(-598, -308), (-560, -318), (-522, -308), (-522, -346), (-560, -356), (-598, -346)], '#fff3da', 4, 2).ln([(-560, -356), (-560, -318)], 2, '#b39a6c', 3, 0.4).ln([(-586, -350), (-534, -312)], 4, G1, 4, 1.2)
    return t.light(0.80, [(-340, -350, 420, 0.38, '#ffd890'), (270, -350, 420, 0.42, '#ffd890'), (-330, -312, 170, 0.12, '#d8c8ff')], (1, 0.985, 0.95))


# ------------------------------------------------------------------ the castle (no side walls: it goes on past the view)

CASTLE = ['#c3cad8', '#b4bdce', '#d1d6e0', '#a7b2c6', '#bcc0cf']


def lancet(t, x, y, w, h, seed, pal, emblem):
    """Stained glass."""
    A = lambda a, b: [(u, v) for u, v in arch(x, y, a, b, 0.30)]
    t.sh(A(w + 40, h + 26), '#7d8aa4', 3, 7, grain='pedra').sh(A(w + 28, h + 18), '#e3e6ee', 4, 1.6, grain='pedra').sh(A(w + 8, h + 5), '#4a4560', 5, 0.8)
    q = t.q(A(w, h))
    r = np.random.default_rng(seed)
    pts = np.stack([x + r.uniform(-w / 2, w / 2, 58), y - r.uniform(0, h, 58)], 1)
    px = t.q(pts)
    x0, y0, x1, y1 = [int(v) for v in (*q.min(0), *q.max(0))]
    gx, gy = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
    d = (gx[..., None] - px[:, 0]) ** 2 + (gy[..., None] - px[:, 1]) ** 2
    lab = d.argmin(-1)
    d.sort(-1)
    lead = np.clip(1.6 - (np.sqrt(d[..., 1]) - np.sqrt(d[..., 0])) * 0.8, 0, 1)
    col = np.array([rgb(pal[i % len(pal)]) for i in range(58)])[lab] * (1.12 - 0.2 * r.random(58)[lab])[..., None]
    col = col * (1 - lead[..., None]) + rgb('#453c50') * lead[..., None]
    pic = np.zeros_like(t.i)
    pic[y0:y1, x0:x1] = col
    paste(t.i, poly(q), pic, 5, 0.8, 0.1, 0.2, tex=True)
    t.star(x, y - h * 0.62, w * 0.40, '#453c50', 5, 8, 0.5, 1.4).star(x, y - h * 0.62, w * 0.36, emblem, 6, 8, 0.5, 0.6).el(x, y - h * 0.62, w * 0.12, w * 0.12, '#fffbe0', 5, 0.8)
    return t.rc(x - w / 2 - 26, y - 2, x + w / 2 + 26, y + 14, '#e3e6ee', 4, 3, 5, grain='pedra')


def pennon(t, x, y, w, h, col, seed=3):
    q = np.array([(x - w / 2, y), (x + w / 2, y), (x + w / 2, y + h * 0.84), (x, y + h), (x - w / 2, y + h * 0.84)])
    c = q.mean(0)
    t.ln([(x - w / 2 - 9, y - 2), (x + w / 2 + 9, y - 2)], 7, G2, 3, 3)
    t.sh(q, tn(col, 0.5), seed, 6).sh((q - c) * [0.92, 0.955] + c, col, seed + 1, 1.2, force=1.5)
    for u in (-0.24, 0.2):
        t.dark([(x + w * u, y), (x + w * (u + 0.1), y), (x + w * (u + 0.1), y + h * 0.86), (x + w * u, y + h * 0.86)], 0.18, 9)
    t.stitch([(x - w * 0.4, y + 8), (x - w * 0.4, y + h * 0.80), (x, y + h * 0.94), (x + w * 0.4, y + h * 0.80), (x + w * 0.4, y + 8)], G1, 2.6, 8, 6, 1)
    compass(t, x, y + h * 0.4, w * 0.27)
    return t


def castle_base(t, seed):
    t.ashlar(CASTLE, '#78859e', seed, (48, 60), (84, 140), bevel=8, vary=0.04)
    t.rc(-1240, -110, 1240, 4, '#8a97b0', 4, 0, 6, grain='pedra')
    for i, x in enumerate(np.arange(-1240, 1240, 124)):
        t.rc(x + 5, -98, x + 119, -18, '#6f7d99', 4 + i % 6, 5, 2.4, grain='pedra').rc(x + 12, -91, x + 112, -25, '#a3aec4', 5 + i % 6, 4, 1.2, grain='pedra')
    return t.rc(-1240, -118, 1240, -104, '#dfe3ec', 4, 3, 5, grain='pedra').rc(-1240, -14, 1240, 4, '#6f7d99', 4, 2, 4, grain='pedra')


def salao(t):
    castle_base(t, 7)
    A = lambda w, h: [(u, v) for u, v in arch(0, 0, w, h, 0.12)]            # alcove of the throne
    t.sh(A(560, 560), '#8a97b0', 3, 8, grain='pedra').sh(A(530, 544), '#e8eaf1', 4, 2, grain='pedra').sh(A(494, 526), G2, 5, 2).sh(A(478, 518), '#4a2458', 6, 1)
    a = np.linspace(np.pi, 0, 15)
    for i in range(14):                                                    # folds of purple cloth from the crown down
        x0, x1 = -236 + 472 * i / 14, -236 + 472 * (i + 1) / 14
        y0, y1 = [-250 - np.sqrt(max(0, 1 - (x / 239) ** 2)) * 262 for x in (x0, x1)]
        t.sh([(x0, 0), (x0, y0), (x1, y1), (x1, 0)], ['#7a3f92', '#6a3482'][i % 2], i, 3, force=1.5)
    t.dark([(-236, 0), (-236, -300), (-150, -300), (-150, 0)], 0.35, 60).dark([(236, 0), (236, -300), (170, -300), (170, 0)], 0.25, 60)
    compass(t, 0, -424, 62)
    t.stitch([(-222, -12), (-222, -270), (-150, -420), (0, -500), (150, -420), (222, -270), (222, -12)], G1, 3.4, 11, 8, 1.4, True)
    glass = [['#3f7fc4', '#7fc0e8', '#e8b84a', '#c9405a', '#5aa86a', '#f2e2a0'], ['#c9405a', '#f0935a', '#f2d26a', '#6a5ab8', '#4fa8c0', '#fbe6c0']]
    lamps = []
    for i, x in enumerate((-970, -550, 550, 970)):
        lancet(t, x, -150, 176, 372, 5 + i, glass[i % 2], ['#ffe08a', '#bfeeff'][i % 2])
        lamps.append((x, -330, 240, 0.26, '#ffeecb'))
    for x in (-1180, -760, -340, 340, 760, 1180):                          # pillars with their banners
        t.rc(x - 39, -640, x + 39, 0, '#8391ad', 5, 2, 9, grain='pedra').rc(x - 31, -640, x + 31, -4, '#e6e8f0', 6, 2, 1.4, grain='pedra')
        for o in (-15, 0, 15):
            t.ln([(x + o, -600), (x + o, -70)], 3, '#b3bccd', 3, 0.7)
        t.rc(x - 53, -632, x + 53, -600, '#cfd5e2', 4, 5, 7, grain='pedra').rc(x - 46, -604, x + 46, -592, G2, 4, 3, 3)
        t.rc(x - 53, -52, x + 53, 2, '#cfd5e2', 4, 5, 7, grain='pedra').rc(x - 46, -62, x + 46, -50, G2, 4, 3, 3)
        pennon(t, x, -520, 74, 206, '#b8303a' if abs(x) != 760 else '#2f5fa8')
        for d in (-1, 1):                                                  # candles on the pillars
            t.ln([(x + d * 34, -236), (x + d * 58, -226), (x + d * 58, -246)], 5, G2, 3, 2).rc(x + d * 58 - 6, -276, x + d * 58 + 6, -246, '#fff6e2', 4, 2, 2).el(x + d * 58, -246, 11, 4, G1, 4, 2)
        lamps.append((x, -276, 280, 0.30, '#ffd08a'))
    t.rc(-1240, -668, 1240, -634, '#6f7d99', 4, 3, 7, grain='pedra').rc(-1240, -640, 1240, -628, G2, 4, 3, 4)
    grade(t.i, 0.80, [(*t.q((x, y)), r * t.k, a_, c) for x, y, r, a_, c in lamps + [(0, -330, 330, 0.30, '#ffe2b0')]], (0.99, 0.99, 1.02), 0.24)
    for x in (-1180, -760, -340, 340, 760, 1180):
        for d in (-1, 1):
            t.glow(x + d * 58, -290, 46, '#ffcf80', 0.55)
            p = t.q((x + d * 58, -286))
            flame(t.i, p[0], p[1], 0.8 * t.k)
    return t


def torre(t):
    castle_base(t, 12)
    t.el(-150, -352, 224, 224, '#6f7d99', 3, 8, grain='pedra').el(-150, -352, 214, 214, '#e6e8f0', 4, 1.6, grain='pedra')
    for i in range(20):
        a = i * np.pi / 10
        t.ln([(-150 + np.cos(a) * 192, -352 + np.sin(a) * 192), (-150 + np.cos(a) * 213, -352 + np.sin(a) * 213)], 3, '#9aa6bd', 3, 0.7)
    t.el(-150, -352, 188, 188, '#5a3a24', 4, 2, grain='madeira').el(-150, -352, 182, 182, '#a8713c', 5, 1, grain='madeira')
    t.view(ring(-150, -352, 168, 168), 'scene0', (0.52, 0.5, 1.12), 1.02)
    for a in (0, np.pi / 4, np.pi / 2, 3 * np.pi / 4):
        d = np.array([np.cos(a), np.sin(a)]) * 172
        t.ln([(-150 - d[0], -352 - d[1]), (-150 + d[0], -352 + d[1])], 8, '#a8713c', 4, 3, grain='madeira')
    t.el(-150, -352, 30, 30, '#5a3a24', 4, 3, grain='madeira').el(-150, -352, 26, 26, G2, 5, 1).star(-150, -352, 23, '#2b5f9e', 5, 4, 0.34, 1)
    for k, x in enumerate((-1000, 420, 980)):                              # niches full of books
        A = lambda w, h: [(u, v) for u, v in arch(x, -124, w, h, 0.0)]
        t.sh(A(260, 366), '#7d8aa4', 3, 7, grain='pedra').sh(A(244, 356), '#e3e6ee', 4, 1.4, grain='pedra').sh(A(212, 338), '#3a2418', 5, 1, grain='madeira')
        for j in range(3):
            y = -136 - j * 96
            t.spines(x - 96 + (18 if j == 2 else 0), x + 96 - (18 if j == 2 else 0), y, 78 if j < 2 else 66, 11 * k + j)
            t.board(x - 106, y, x + 106, y + 12, '#a8713c', j + 3, 2, 4)
    pennon(t, -680, -548, 118, 330, '#2f5fa8')
    pennon(t, 700, -548, 118, 330, '#b8303a')
    for x in (-840, -520, 220, 560, 840, 1160, -1180):
        t.beam(x - 17, -640, x + 17, -112, '#8b5630', 5 + abs(x) % 7)
    t.beam(-1240, -650, 1240, -606, '#8b5630', 4, 9)
    lamps = [(-150, -352, 330, 0.24, '#f4faff')]
    S = ((-560, -330), (182, -330), (806, -330), (-1140, -330))
    for x, y in S:                                                         # torches in their brackets
        t.rc(x - 13, y + 26, x + 13, y + 64, '#4a4a58', 4, 4, 4).sh([(x - 8, y + 40), (x + 8, y + 40), (x + 12, y - 10), (x - 12, y - 10)], '#7a4f2c', 5, 3, grain='madeira').rc(x - 15, y - 18, x + 15, y - 6, '#4a4a58', 4, 3, 3)
        lamps.append((x, y - 34, 330, 0.44, '#ffc070'))
    grade(t.i, 0.76, [(*t.q((x, y)), r * t.k, a_, c) for x, y, r, a_, c in lamps], (0.99, 0.99, 1.02), 0.26)
    for x, y in S:
        t.glow(x, y - 40, 92, '#ffbe68', 0.7)
        p = t.q((x, y - 34))
        flame(t.i, p[0], p[1], 1.9 * t.k)
    return t


HOUSES = dict(biscoita=biscoita, gaspar=gaspar, rabiola=rabiola, fole=fole, bri=bri, moinho=moinho, cogumelo=cogumelo, relojoaria=relojoaria, ensaio=ensaio, farol=farol,
              palafita=palafita, correio=correio, iglu=iglu, lapidacao=lapidacao, restauro=restauro)
HALLS = dict(salao=salao, torre=torre)


def job(n):
    cv2.setNumThreads(1)
    hall = n in HALLS
    Q.tela(2560 if hall else SIDE + BACK, HIGH)
    for mod in (sys.modules[__name__], sys.modules.get('objetos')):
        if mod:
            mod.W, mod.H, mod.xx, mod.yy = L.W, L.H, L.xx, L.yy
    t = C(np.ones((L.H, L.W, 3), np.float32) * 128, PX, (1280 if hall else SIDE + BACK / 2, HIGH - 4))
    (HALLS if hall else HOUSES)[n](t)
    return P.save(('castelo_' if hall else 'casa_') + n, t.i, None, 84)


if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex:
        for x in ex.map(job, sys.argv[1:] or [*HOUSES, *HALLS]):
            print(x, flush=True)
