"""Paints the enemies as layered cut paper: assets/pecas/enemies-*.webp (run: python tools/inimigos.py [names]).

Every part keeps the place it had in the original drawing (same units, same joints), so the rigs that move them do not change.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
import pecas as Q
from pecas import *
from pisos_lib import *

E = {}                                                                     # name -> (scale, {part: recipe})
MG = 40


def spline(p, n=9):
    """Closed curve through the points."""
    p = np.asarray(p, np.float32)
    a, b, c, d = np.roll(p, 1, 0), p, np.roll(p, -1, 0), np.roll(p, -2, 0)
    t = np.linspace(0, 1, n, endpoint=False)[:, None, None]
    s = 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
    return s.transpose(1, 0, 2).reshape(-1, 2)


def curve(p, n=12):
    """Open curve through the points."""
    p = np.asarray(p, np.float32)
    e = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    a, b, c, d = e[:-3], e[1:-2], e[2:-1], e[3:]
    t = np.linspace(0, 1, n, endpoint=False)[:, None, None]
    s = 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
    return np.concatenate([s.transpose(1, 0, 2).reshape(-1, 2), p[-1:]])


def ring(x, y, rx, ry, a0=0.0, a1=2 * np.pi, n=60):
    t = np.linspace(a0, a1, n)
    return np.stack([x + np.cos(t) * rx, y + np.sin(t) * ry], 1)


class T:
    """A sheet measured in the units of the original drawing."""

    def __init__(s, img, k):
        s.i, s.k = img, k

    def q(s, p):
        return np.asarray(p, np.float32) * s.k + MG

    def sh(s, p, col, seed=1, th=3.4, sm=False, shadow=0.45, edge=0.8, grain='papel', force=1.2):
        shape(s.i, s.q(spline(p) if sm else p), col, seed, th, shadow, edge, grain, force)
        return s

    def el(s, x, y, rx, ry, col, seed=1, th=2.4, **o):
        return s.sh(ring(x, y, rx, ry), col, seed, th, **o)

    def ln(s, p, w, col, seed=1, th=2.2, sm=False, **o):
        line(s.i, s.q(curve(p) if sm else p), w * s.k, col, seed, th, **{'edge': 0.6, 'shadow': 0.35, **o})
        return s

    def nest(s, p, cols, seed=1, ks=(1, 0.88, 0.74, 0.6), f=None, th=4, sm=True, **o):
        """Sheets one over another, each smaller and nearer to the light."""
        p = spline(p) if sm else np.asarray(p, np.float32)
        c = np.array(f if f is not None else p.mean(0) + (p.min(0) - p.mean(0)) * 0.16)
        for j, col in enumerate(cols):
            s.sh((p - c) * ks[j] + c, col, seed + j, th if j == 0 else 2.0, **o)
        return s

    def blobs(s, C, col, seed=1, th=4, dx=0, dy=0, dr=0, **o):
        """Union of circles: clouds, foam, wool."""
        m = np.zeros(L.xx.shape, np.float32)
        for x, y, r in C:
            m = np.maximum(m, ellipse((x + dx) * s.k + MG, (y + dy) * s.k + MG, (r + dr) * s.k, (r + dr) * s.k))
        paste(s.i, m, rgb(col), seed, th, 0.45, 0.8, 'papel', 1.2)
        return s

    def leaf(s, P_, l, a, w, pal, seed=1, shadow=0.35, bend=0.15):
        P_ = np.asarray(P_, np.float32)
        r = np.random.default_rng(seed)
        n = len(P_)
        L_, A, W_ = (np.broadcast_to(np.asarray(v, np.float32), (n,)).copy() for v in (l, a, w))
        c = np.array([rgb(pal[int(v)]) for v in r.integers(0, len(pal), n)]) * r.uniform(0.95, 1.05, (n, 1))
        leaves(s.i, s.q(P_), L_ * s.k, A, W_ * s.k, c, bend, shadow, seed)
        return s

    def plume(s, region, pal, seed=1, l=16, w=9, ang=0.0, step=(8, 7), jit=0.12, inset=0.9, sm=True):
        """Rows of feathers, scales or fur over a region, tips pointing to `ang`; the front rows lie over the back ones."""
        p = spline(region) if sm else np.asarray(region, np.float32)
        c = p.mean(0)
        p = (p - c) * inset + c
        m = cv2.fillPoly(np.zeros(L.xx.shape, np.uint8), [s.q(p).astype(np.int32)], 1)
        d, n = np.array([np.cos(ang), np.sin(ang)]), np.array([-np.sin(ang), np.cos(ang)])
        R = float(np.ptp(p, 0).max())
        r = np.random.default_rng(seed)
        out = []
        for i, u in enumerate(np.arange(R, -R, -step[0])):
            for v in np.arange(-R, R, step[1]):
                x = c + d * u + n * (v + (step[1] / 2 if i % 2 else 0)) + r.normal(0, 0.6, 2)
                tip = s.q(x + d * l * 0.7).astype(int)
                b = s.q(x).astype(int)
                if 0 <= tip[0] < W and 0 <= tip[1] < H and 0 <= b[0] < W and 0 <= b[1] < H and m[tip[1], tip[0]] and m[b[1], b[0]]:
                    out.append(x)
        if out:
            s.leaf(out, l, ang + r.normal(0, jit, len(out)), w, pal, seed)
        return s

    def star(s, x, y, R, col, n=5, k=0.46, th=2.4, seed=3):
        star(s.i, *(s.q((x, y))), R * s.k, col, seed, n, k, th)
        return s

    def turn(s, x, y, a):
        """Draws the rest turned by `a` around (x, y)."""
        R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]], np.float32)
        class F(T):
            def q(z, p):
                return ((np.asarray(p, np.float32) - [x, y]) @ R + [x, y]) * z.k + MG
        return F(s.i, s.k)

    def flip(s, w):
        """Draws the rest mirrored around x = w / 2."""
        class F(T):
            def q(z, p):
                p = np.array(p, np.float32)
                p[..., 0] = w - p[..., 0]
                return p * z.k + MG
        return F(s.i, s.k)


# ------------------------------------------------------------------ faces

DARK = '#2a1f28'


def face(t, mood, eyes, r, mouth=None, iris='#f0a92e', white='#fff8e8', lid=None, ink=DARK, look=None, tilt=0.30, brow=True, mark=None):
    """eyes: [(x, y)…]; mouth: (kind, x, y, w)."""
    mark = mark or ink
    cx = np.mean([e[0] for e in eyes]) if len(eyes) > 1 else (look if look is not None else eyes[0][0] - 10)
    for j, (x, y) in enumerate(eyes):
        s = 1 if x < cx else -1                                            # side of the nose
        if mood == 'hurt':
            a = [(x - s * r * 0.75, y - r * 0.72), (x + s * r * 0.62, y), (x - s * r * 0.75, y + r * 0.72)]
            t.ln(a, r * 0.62, white if mark == ink else ink, 3, 1.4, shadow=0.3)
            t.ln(a, r * 0.40, mark, 4, 1.0, shadow=0.1)
            continue
        t.el(x, y, r * 1.14, r * 1.18, ink, 3, 2.0, edge=0.3)
        t.el(x, y, r * 0.97, r * 1.01, white, 4, 0.8, edge=0.3, shadow=0.1)
        ix, iy = x + s * r * 0.20, y + r * 0.14
        t.el(ix, iy, r * 0.62, r * 0.68, '#e2472f' if mood == 'angry' else iris, 5, 0.9, shadow=0.2)
        t.el(ix + s * r * 0.05, iy, r * 0.34, r * 0.42, '#1c141c', 6, 0.5, shadow=0.1, edge=0.1)
        t.el(ix - r * 0.24, iy - r * 0.28, r * 0.17, r * 0.18, '#ffffff', 6, 0.4, shadow=0, edge=0.1)
        k = tilt + (0.16 if mood == 'angry' else 0)
        q = ring(x, y, r * 1.2, r * 1.24, np.pi, 2 * np.pi, 24)            # upper lid, lower on the side of the nose
        cut_ = -0.42 + (0.2 if mood == 'angry' else 0)
        lo = [(x + s * r * 1.2, y + r * (cut_ + k)), (x - s * r * 1.2, y + r * (cut_ - k))]
        q = np.array([p for p in q if (p[1] - y) < r * (cut_ + k * (p[0] - x) / (s * r))])
        if len(q) > 3:
            t.sh(np.concatenate([q, lo if s > 0 else lo[::-1]] if q[0, 0] < q[-1, 0] else [q, lo]), lid or ink, 5, 1.4, shadow=0.35, edge=0.5)
        if brow:
            y0 = y + r * (cut_ - 0.34)
            d = np.array([s, k]) / np.hypot(1, k)
            n = np.array([-d[1], d[0]]) * s
            c = np.array([x, y0])
            w = r * (0.30 if mood == 'angry' else 0.24)
            t.sh([c + d * r * 1.35 - n * w * 1.25, c + d * r * 1.35 + n * w * 0.9, c - d * r * 1.25 + n * w * 0.3, c - d * r * 1.3 - n * w * 0.3], mark, 6, 1.8, shadow=0.35, edge=0.4)
    if mood == 'hurt' and len(eyes) > 1:                                   # a drop of sweat
        x, y = max(eyes)[0] + r * 1.7, eyes[0][1] - r * 1.1
        t.sh([(x, y - r * 0.8), (x + r * 0.42, y + r * 0.05), (x + r * 0.26, y + r * 0.44), (x - r * 0.26, y + r * 0.44), (x - r * 0.42, y + r * 0.05)], '#9adcf2', 4, 1.6)
    if not mouth:
        return
    kind, x, y, w = mouth
    if mood == 'hurt' and kind != 'none':
        t.el(x, y + 1, w * 0.30, w * 0.34, ink, 5, 1.2, shadow=0.2, edge=0.3)
        t.el(x, y + 1 + w * 0.12, w * 0.18, w * 0.14, '#e0605a', 5, 0.5, shadow=0, edge=0.2)
        return
    if mood == 'angry' and kind in ('zig', 'frown', 'line'):
        kind = 'teeth'
    if kind == 'zig':
        X = np.linspace(-0.5, 0.5, 7) * w
        t.ln([(x + u, y + (w * 0.10 if i % 2 else -w * 0.10)) for i, u in enumerate(X)], w * 0.11, mark, 5, 1.2, shadow=0.15)
    elif kind == 'frown':
        t.ln(ring(x, y + w * 0.34, w * 0.5, w * 0.42, np.pi * 1.12, np.pi * 1.88, 20), w * 0.13, mark, 5, 1.2, shadow=0.15)
    elif kind == 'smile':
        t.ln(ring(x, y - w * 0.32, w * 0.5, w * 0.44, np.pi * 0.10, np.pi * 0.90, 20), w * 0.12, mark, 5, 1.2, shadow=0.15)
    elif kind == 'line':
        t.ln([(x - w / 2, y + w * 0.04), (x, y - w * 0.03), (x + w / 2, y + w * 0.05)], w * 0.12, mark, 5, 1.2, shadow=0.15)
    elif kind == 'teeth':                                                  # a snarl
        up, lo = ring(x, y + w * 0.22, w * 0.56, w * 0.40, np.pi * 1.06, np.pi * 1.94, 18), ring(x, y + w * 0.16, w * 0.52, w * 0.16, 0.05 * np.pi, 0.95 * np.pi, 14)
        t.sh(np.concatenate([up, lo]), ink, 5, 1.6, shadow=0.25, edge=0.3)
        n = 5
        for i in range(n):
            a = up[2 + i * 14 // (n - 1)] if i < n else up[-2]
            t.sh([(a[0] - w * 0.085, a[1] + w * 0.03), (a[0] + w * 0.085, a[1] + w * 0.03), (a[0], a[1] + w * 0.22)], '#fffaf0', i, 0.8, shadow=0.1, edge=0.3)
    elif kind == 'fangs':
        t.ln(ring(x, y - w * 0.32, w * 0.5, w * 0.44, np.pi * 0.10, np.pi * 0.90, 20), w * 0.11, mark, 5, 1.2, shadow=0.15)
        for d in (-1, 1):
            t.sh([(x + d * w * 0.20, y + w * 0.05), (x + d * w * 0.36, y + w * 0.0), (x + d * w * 0.27, y + w * 0.28)], '#fffaf0', 4, 1.2)


def faces(name, *a, moods=('neutral', 'hurt'), **o):
    for m in moods:
        E[name][1]['face_' + m] = (lambda t, m=m: face(t, m, *a, **o))


def foe(name, k=2.0, **parts):
    E[name] = (k, dict(parts))


# ------------------------------------------------------------------ helpers of many

def clockface(t, x, y, r, seed=3, hands=((0, 0.78), (2.0, 0.55)), rim=GOLD):
    t.el(x, y, r * 1.16, r * 1.16, tone(rim, 0.8), seed, 5, edge=0.9)
    t.el(x, y, r * 1.07, r * 1.07, rim, seed + 1, 1.6, edge=0.9)
    t.el(x, y, r * 0.93, r * 0.93, '#fff6e0', seed + 2, 1.4)
    for i in range(12):
        a = i * np.pi / 6
        b = 0.62 if i % 3 == 0 else 0.72
        t.ln([(x + np.sin(a) * r * b, y - np.cos(a) * r * b), (x + np.sin(a) * r * 0.82, y - np.cos(a) * r * 0.82)], r * (0.085 if i % 3 == 0 else 0.05), DARK, 3, 0.7, shadow=0.1, edge=0.2)
    for a, l in hands:
        t.ln([(x - np.sin(a) * r * 0.14, y + np.cos(a) * r * 0.14), (x + np.sin(a) * r * l, y - np.cos(a) * r * l)], r * 0.10, '#33283c', 4, 1.4)
    t.el(x, y, r * 0.12, r * 0.12, '#d8483a', 4, 1.6)


def blade(t, p0, p1, w, seed=1, k=1.0):
    p0, p1 = np.array(p0, np.float32), np.array(p1, np.float32)
    d = (p1 - p0) / np.linalg.norm(p1 - p0)
    l = np.linalg.norm(p1 - p0)
    n = np.array([-d[1], d[0]])
    n = n if n[1] < 0 else -n                                              # n looks up
    t.sh([p0 + n * w * 0.5, p0 + d * l * 0.45 + n * w * 0.62, p1 - d * l * 0.10 + n * w * 0.34, p1, p0 + d * l * 0.5 - n * w * 0.52, p0 - n * w * 0.55], tone('#8f9db3', k), seed, 4, edge=0.9)
    t.sh([p0 + n * w * 0.44, p0 + d * l * 0.45 + n * w * 0.55, p1 - d * l * 0.11 + n * w * 0.30, p1 - d * 3, p0 + d * l * 0.5 + n * w * 0.02, p0 + n * w * 0.0], tone('#dfe7f1', k), seed + 1, 1.2, shadow=0.15, edge=0.9)
    t.ln([p0 + d * l * 0.18 + n * w * 0.28, p0 + d * l * 0.62 + n * w * 0.30], w * 0.07, '#ffffff', 3, 0.5, shadow=0, edge=0.2)
    for u in (0.24, 0.31, 0.38):
        t.ln([p0 + d * l * u - n * w * 0.14, p0 + d * l * (u + 0.02) - n * w * 0.40], w * 0.07, tone('#6d7c94', k), 3, 0.5, shadow=0.1, edge=0.2)


def bow(t, x, y, s, a, b):
    for d in (-1, 1):
        t.sh([(x, y), (x + d * s, y - s * 0.62), (x + d * s * 0.82, y), (x + d * s, y + s * 0.62)], a, 3 + d, 2.4)
    t.el(x, y, s * 0.26, s * 0.30, b, 4, 2)


# ------------------------------------------------------------------ city of kites

def ts_body(t):
    for f in (t, t.flip(220)):
        f.nest([(109, 103), (95, 110), (77, 136), (74, 156), (87, 168), (102, 161), (109, 136)], ['#c98a1c', '#f2b92f', '#ffd865'], 3, (1, 0.90, 0.70), (88, 142), 5)
        f.el(91, 148, 10.5, 12.5, '#5a3512', 5, 1.2, shadow=0.35)
        f.el(91, 149, 7.4, 9.2, '#8a5520', 6, 0.6, shadow=0.2)
        f.ln([(100, 118), (88, 126)], 3.2, '#d8483a', 4, 1.2).ln([(103, 124), (91, 133)], 3.2, '#d8483a', 5, 1.2)
    t.el(110, 101, 11, 11, '#a82c22', 4, 4).el(110, 100, 8.6, 8.6, '#e5533d', 5, 1.4).ln([(104, 103), (116, 97)], 2.8, '#7c1d16', 4, 0.8)


def ts_head(t):
    t.nest(ring(110, 76, 20, 20.5), ['#c98a1c', '#f2b92f', '#ffd865'], 3, (1, 0.9, 0.66), (105, 70), 4, False)
    t.sh([(98, 60), (101, 47), (107, 56), (111, 43), (115, 56), (122, 48), (122, 60), (110, 63)], '#d8483a', 5, 3)
    for x in (95.5, 124.5):
        t.el(x, 84, 3.6, 2.6, '#f0885a', 4, 0.6, shadow=0)


foe('tesoura', 2.2, wing_front=lambda t: blade(t, (113, 101), (12, 42), 17, 3), wing_back=lambda t: blade(t, (107, 101), (208, 42), 17, 6, 0.9), body=ts_body, head=ts_head)
faces('tesoura', [(102.5, 75), (117.5, 75)], 7.2, ('zig', 110, 88.5, 14), lid='#c98a1c')

CLOUD = [(44, 98, 27), (72, 72, 32), (130, 64, 36), (172, 92, 29), (62, 116, 25), (108, 108, 34), (150, 114, 27)]


def nv_body(t):
    for f, d in ((t, 0), (t.flip(222), 6)):
        q = np.array([(66, 134), (52, 160), (64, 157), (57, 178), (82, 150), (70, 153), (80, 134)])
        f.sh(q, '#d08a16', 3, 4).sh((q - q.mean(0)) * 0.72 + q.mean(0), '#ffd84f', 4, 1.4)
    t.blobs(CLOUD, '#7f90c4', 3, 5, 0, 7, 0).blobs(CLOUD, '#b9c6e8', 4, 3, 0, 1, 0)
    t.blobs([(x, y, r * 0.86) for x, y, r in CLOUD], '#dde6f8', 5, 2, -1, -3)
    t.blobs([(70, 68, 21), (127, 57, 25), (170, 84, 16), (44, 92, 15)], '#ffffff', 6, 2, -2, -3)
    for x, y, r, s in ((46, 104, 15, 1), (172, 100, 16, -1), (128, 44, 11, 1)):
        a = np.linspace(0, 8.4, 60)
        t.ln(np.stack([x + s * np.cos(a) * r * (1 - a / 10), y + np.sin(a) * r * (1 - a / 10)], 1), 2.6, '#93a3d2', 4, 1.1, shadow=0.2)
    for x in (78, 146):
        t.el(x, 106, 7.5, 5, '#d8b9ec', 4, 0.7, shadow=0.1)


foe('nuvem', 2.2, body=nv_body)
faces('nuvem', [(95, 90), (128, 90)], 11, ('zig', 111.5, 114, 24), iris='#7d8cf0', lid='#8f9fd0')


def pr_body(t):
    a, b, c, d, o = (100, 8), (180, 90), (100, 170), (20, 90), (100, 90)
    t.sh([a, b, c, d], '#8c2a22', 3, 6)
    for p, q, s, m in ((a, d, '#e5483a', 0), (a, b, '#f7bd34', 1), (d, c, '#f08a3a', 1), (b, c, '#e5483a', 0)):
        P_ = np.array([o, p, q], np.float32)
        g = P_.mean(0)
        t.sh((P_ - g) * 0.93 + g, s, 4 + m, 2, edge=0.9)
        for i in range(3):
            u = 0.22 + i * 0.24
            e0, e1 = np.array(o) + (np.array(p) - o) * u, np.array(o) + (np.array(q) - o) * u
            if m:
                t.ln([e0 * 0.94 + e1 * 0.06, e1 * 0.94 + e0 * 0.06], 4, tone(s, 1.18), 3, 0.7, shadow=0.1)
            else:
                for v in np.linspace(0.16, 0.84, i + 2):
                    t.el(*(e0 * (1 - v) + e1 * v), 3, 3, '#ffd9a0', 3, 0.7, shadow=0.1)
    t.ln([(100, 11), (100, 167)], 4, '#8a5a34', 3, 2, grain='madeira').ln([(23, 90), (177, 90)], 4, '#8a5a34', 4, 2, grain='madeira')
    t.sh([(136, 98), (143, 107), (138, 113), (149, 119), (141, 126), (133, 118), (128, 121), (130, 108)], '#3c1714', 5, 0.8, shadow=0.4)
    for x, y in ((130, 103), (134, 111), (139, 119)):
        t.ln([(x - 2, y + 7), (x + 13, y - 3)], 2.2, '#fff1d6', 3, 0.9)
    t.sh([(52, 112), (70, 108), (74, 125), (57, 129)], '#3f86c4', 5, 2)
    for p in (((54, 115), (71, 111)), ((57, 126), (73, 122))):
        t.ln(p, 1.8, '#dff0ff', 3, 0.5, shadow=0)
    t.ln([(100, 168), (96, 184), (104, 202), (97, 220), (102, 238)], 2.6, '#8d7a62', 3, 1, sm=True)
    bow(t, 98, 184, 12, '#3f86c4', '#f7bd34')
    bow(t, 103, 206, 11, '#2f9a8c', '#e5483a')
    bow(t, 98, 227, 10, '#f7bd34', '#3f86c4')


foe('pipa_rasgada', 2.0, body=pr_body)
faces('pipa_rasgada', [(82, 91), (118, 91)], 11, ('frown', 100, 116, 20), lid='#a5322a')


def cv_body(t):
    t.sh([(90, 92), (104, 92), (103, 232), (91, 232)], '#fff1da', 3, 4, grain='papel')
    for i in range(9):
        y = 112 + i * 14
        t.sh([(91, y), (104, y - 9), (104, y - 2), (91, y + 7)], '#e5483a' if i % 2 else '#2f9a8c', i, 0.8, shadow=0.1)
    t.sh([(76, 226), (118, 226), (124, 239), (70, 239)], '#a82c22', 4, 4).sh([(80, 228), (114, 228), (118, 234), (76, 234)], '#e5533d', 5, 1)
    for s in (-1, 1):
        t.sh([(97, 170), (97 + s * 26, 158), (97 + s * 34, 172), (97 + s * 14, 182)], '#5fa84d', 4 + s, 3, sm=True)


def cv_head(t):
    o = np.array([97, 90], np.float32)
    for i, (c, l) in enumerate((('#2f6fc0', '#86b6ee'), ('#e5483a', '#f79a80'), ('#f2b32c', '#ffe08a'), ('#3f9a52', '#9ad48a'))):
        a = i * np.pi / 2
        R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
        f = lambda P_: np.array(P_, np.float32) @ R + o
        t.sh(f([(0, 0), (0, -74), (46, -28)]), tone(c, 0.86), i, 4)
        t.sh(f([(1, -6), (1, -70), (43, -28)]), c, i + 4, 1.0, shadow=0.15)
        t.sh(f([(0, 0), (0, -74), (19, -56), (14, -20)]), l, i + 8, 2.2)
        for u, v in ((24, -34), (30, -27), (22, -23)):
            p = f([(u, v)])[0]
            t.el(p[0], p[1], 2.3, 2.3, '#fff8e4', 3, 0.7, shadow=0.1)
    t.el(97, 90, 24, 24, '#c98a1c', 4, 5).el(97, 90, 21, 21, '#fff3d6', 5, 1.6)


def dizzy(t, mood):
    if mood == 'hurt':
        return face(t, 'hurt', [(88, 87), (106, 87)], 7, ('smile', 97, 101, 12))
    for x in (87.5, 106.5):
        a = np.linspace(0, 11.5, 70)
        t.el(x, 87, 8, 8, '#fffdf4', 3, 1.2)
        t.ln(np.stack([x + np.cos(a) * 0.62 * a * 0.98, 87 + np.sin(a) * 0.62 * a * 0.98], 1), 1.5, DARK, 4, 0.7, shadow=0, edge=0.1)
    t.ln([(88, 101), (92, 104), (97, 101), (102, 104), (106, 101)], 2, DARK, 4, 0.8, sm=True, shadow=0)


foe('catavento', 2.0, body=cv_body, head=cv_head, face_neutral=lambda t: dizzy(t, 'neutral'), face_hurt=lambda t: dizzy(t, 'hurt'))


def bl_body(t):
    prof = spline([(85, 7), (128, 18), (157, 56), (161, 102), (143, 147), (110, 176), (85, 180), (60, 176), (27, 147), (9, 102), (13, 56), (42, 18)])
    t.sh(prof, '#b5476a', 3, 6)
    Y = np.linspace(10, 178, 40)
    hw = np.array([max(1.0, np.max(np.abs(prof[np.abs(prof[:, 1] - y) < 5][:, 0] - 85))) for y in Y]) - 2
    n = 7
    cols = ['#f17f9c', '#fff0ea', '#f7a6b8', '#fbd0d8', '#f7a6b8', '#fff0ea', '#e0688f']
    for i in range(n):
        a, b = np.sin(np.pi * (i / n - 0.5)), np.sin(np.pi * ((i + 1) / n - 0.5))
        t.sh(np.concatenate([np.stack([85 + hw * a + 0.7, Y], 1), np.stack([85 + hw * b - 0.7, Y], 1)[::-1]]), cols[i], i + 3, 1.8, edge=0.9, shadow=0.3)
    t.sh(ring(48, 48, 13, 21, 0, 6.28), '#ffffff', 5, 0.8, shadow=0.05)
    X = np.linspace(-1, 1, 41)
    y0 = np.interp(148, Y, hw)
    t.sh(np.concatenate([np.stack([85 + X * y0, 146 + 7 * (1 - X * X)], 1), np.stack([85 + X * y0, 156 + 7 * (1 - X * X) + 3.4 * np.abs(np.sin(X * 11))], 1)[::-1]]), '#f2b92f', 5, 2.4)
    t.star(34, 124, 8, '#ffd865').star(138, 60, 7, '#ffd865').star(126, 128, 5, '#ffffff', 4, 0.36)
    t.sh([(70, 176), (100, 176), (106, 200), (64, 200)], '#c98a1c', 4, 4).sh([(73, 178), (90, 178), (88, 197), (69, 197)], '#f7c850', 5, 1)
    t.ln([(85, 200), (92, 210), (79, 222), (88, 238)], 3, '#8a5a34', 4, 1.6, sm=True)


foe('balao', 2.0, body=bl_body)
faces('balao', [(65, 98), (105, 98)], 13, ('frown', 85, 128, 26), iris='#c44d86', lid='#c25c7e')

WHITE_ = ['#ffffff', '#f3f7fd', '#e6eef9', '#d8e3f3']


def gv_wing(t, k=1.0):
    P_ = [(152, 118), (128, 72), (96, 40), (50, 10), (60, 34), (74, 58), (96, 88), (126, 116)]
    t.sh(P_, tone('#9fb2d0', k), 3, 5, True)
    for i in range(7):                                                     # long feathers
        u = i / 6
        p = np.array([140 - 62 * u, 100 - 58 * u])
        t.leaf([p], 62 - 6 * u, np.pi * (1.02 + 0.20 * u), 13, [tone('#c6d3e8', k), tone('#b3c3de', k)], i, 0.4)
    for i in range(8):
        u = i / 7
        t.leaf([(146 - 72 * u, 100 - 68 * u)], 36, np.pi * (0.98 + 0.22 * u), 12, [tone(c, k) for c in WHITE_[:3]], i + 9, 0.4)
    t.nest([(152, 118), (130, 76), (98, 44), (52, 12), (92, 52), (126, 92)], [tone('#ffffff', k)], 5, (1,), None, 3)
    t.ln([(140, 96), (112, 62), (66, 22)], 2, tone('#c6d3e8', k), 3, 0.8, sm=True, shadow=0.1)


def gv_body(t):
    for a, b in ((130, 154), (161, 155)):
        t.ln([(a, b), (a - 3, 182), (a - 13, 189)], 4.4, '#e08a26', 3, 2).ln([(a - 3, 182), (a + 7, 189)], 4, '#e08a26', 4, 2)
    t.leaf([(222, 120), (222, 124), (220, 128)], [58, 62, 54], [-0.32, 0.02, 0.34], 17, ['#7f93b8', '#93a6c8'], 3, 0.4)
    B = [(88, 112), (108, 84), (150, 76), (200, 82), (232, 112), (224, 136), (194, 152), (150, 158), (108, 150), (88, 132)]
    t.nest(B, ['#a9bad8', '#eef3fb'], 4, (1, 0.94), (150, 112), 5)
    t.plume(B, WHITE_, 5, 21, 13, 0.12, (13, 11), 0.08, 0.86)
    t.sh([(96, 122), (112, 146), (150, 153), (186, 146), (150, 140), (118, 132)], '#ffffff', 6, 1.6, True)


def gv_head(t):
    for q, s in (([(66, 90), (30, 78), (12, 79), (30, 88), (64, 98)], 3), ([(64, 99), (32, 104), (13, 113), (34, 113), (66, 108)], 6)):
        t.sh(q, '#8f9db3', s, 4, edge=0.9)
        c = np.array(q, np.float32)
        t.sh((c - c.mean(0)) * [0.84, 0.56] + c.mean(0) - [0, 1], '#e6edf6', s + 1, 1, shadow=0.1, edge=0.9)
    t.nest(ring(93, 98, 29, 28), ['#a9bad8', '#f3f7fd', '#ffffff'], 4, (1, 0.93, 0.72), (87, 90), 5, False)
    t.leaf([(108, 76), (102, 72), (96, 71)], [26, 24, 18], [-0.7, -1.05, -1.4], 9, ['#7f93b8', '#c6d3e8'], 4, 0.4)
    t.el(66, 98, 9, 9, '#a82c22', 4, 3).el(65, 97, 6.6, 6.6, '#e5533d', 5, 1.2).ln([(61, 99), (70, 95)], 2, '#7c1d16', 3, 0.6)


foe('gaivota', 1.9, wing_back=lambda t: gv_wing(t.flip(326), 0.9), body=gv_body, head=gv_head, wing_front=lambda t: gv_wing(t.turn(152, 116, 0.62)))
faces('gaivota', [(90, 90)], 10, None, iris='#f0a92e', lid='#9fb2d0', look=60)


# ------------------------------------------------------------------ desert of clocks

def am_body(t):
    wood, lite = '#8f5426', '#c8823e'
    for x in (32, 128):
        t.ln([(x, 28), (x, 194)], 8, wood, 3, 3, grain='madeira')
        for y in (52, 76, 111, 146, 170):
            t.el(x, y, 7, 5.4, lite, 4, 2, grain='madeira')
    U = spline([(42, 30), (118, 30), (118, 56), (102, 86), (84, 106), (76, 106), (58, 86), (42, 56)])
    D_ = U * [1, -1] + [0, 221]
    for G in (U, D_):
        t.sh(G, '#7fa6bd', 4, 4).sh((G - G.mean(0)) * 0.93 + G.mean(0), '#d6eaf2', 5, 1, shadow=0.1)
    t.sh([(53, 49), (80, 45), (107, 50), (99, 82), (84, 104), (76, 104), (61, 82)], '#e0a13a', 5, 2.4, True, grain='areia').sh([(58, 53), (80, 49), (100, 53), (92, 74), (80, 88), (66, 74)], '#f7cd70', 6, 1, True, shadow=0.1, grain='areia')
    t.ln([(80, 104), (80, 156)], 3, '#f7cd70', 4, 0.8, grain='areia')
    t.sh([(48, 190), (60, 170), (80, 152), (100, 170), (112, 190)], '#e0a13a', 5, 2.4, True, grain='areia').sh([(58, 189), (68, 174), (80, 161), (90, 174), (98, 189)], '#f7cd70', 6, 1, True, shadow=0.1, grain='areia')
    t.ln([(50, 40), (49, 58), (57, 74)], 3.4, '#ffffff', 3, 0.7, sm=True, shadow=0).ln([(50, 180), (49, 162), (57, 146)], 3.4, '#ffffff', 3, 0.7, sm=True, shadow=0)
    for y, s in ((21, 1), (201, -1)):
        t.sh([(20, y - 9), (140, y - 9), (140, y + 9), (20, y + 9)], wood, 4, 5, grain='madeira').sh([(23, y - 6), (137, y - 6), (137, y + 3), (23, y + 3)], lite, 5, 1.2, grain='madeira')
        t.sh([(30, y + s * 9), (130, y + s * 9), (124, y + s * 15), (36, y + s * 15)], tone(lite, 0.9), 6, 2.4, grain='madeira')
        for x in (36, 58, 80, 102, 124):
            t.star(x, y - 1, 4.6, '#ffd865', 4, 0.4, 1.4)
    t.sh([(70, 104), (90, 104), (90, 117), (70, 117)], GOLD, 4, 3)


foe('ampulheta', 2.1, body=am_body)
faces('ampulheta', [(67.5, 65), (92.5, 65)], 10, ('frown', 80, 86, 17), iris='#b5601c', lid='#b87a24')


def ct_body(t):
    pal = ['#1f6b4c', '#2f8a5c', '#46a56c', '#6cc07f']
    for f, a in ((t, [(50, 122), (26, 122), (16, 104), (17, 76), (28, 62), (40, 72), (42, 98), (50, 102)]), (t, [(120, 104), (134, 106), (152, 98), (157, 72), (150, 47), (138, 45), (130, 62), (132, 82), (120, 86)])):
        f.nest(a, pal[:3], 3, (1, 0.82, 0.52), None, 4)
    C = np.concatenate([[(47, 200)], ring(85, 82, 38, 42, np.pi, 2 * np.pi, 30), [(123, 200)]])
    t.sh(C, pal[0], 4, 6)
    for i in range(6):                                                     # ribs
        a, b = -1 + i / 3, -1 + (i + 1) / 3
        X = lambda u: 85 + 36 * np.sin(u * np.pi / 2)
        Y = lambda u: 82 - 40 * np.sqrt(max(0, 1 - np.sin(u * np.pi / 2) ** 2))
        m = (a + b) / 2
        t.sh([(X(a) + 0.8, 200), (X(a) + 0.8, Y(a) + 6), (X(m), Y(m) + 1), (X(b) - 0.8, Y(b) + 6), (X(b) - 0.8, 200)], pal[[1, 2, 3, 3, 2, 1][i]], i, 2, shadow=0.35, edge=0.9)
    r = np.random.default_rng(4)
    for x, y in [(30, 78), (24, 96), (34, 108), (146, 60), (141, 78), (150, 90), (56, 60), (110, 58), (52, 134), (70, 142), (101, 146), (118, 136), (60, 164), (86, 172), (110, 168), (52, 186), (98, 190)]:
        a = r.uniform(-2.6, -0.5)                                          # map pins for thorns
        t.ln([(x, y), (x + np.cos(a) * 8, y + np.sin(a) * 8)], 1.5, '#eef3f6', 3, 0.8)
        t.el(x + np.cos(a) * 9, y + np.sin(a) * 9, 2.7, 2.7, ['#e5483a', '#f7bd34', '#f4f7fb'][int(r.integers(3))], 3, 1.6)
    for i in range(7):                                                     # paper flower
        a = i * 2 * np.pi / 7
        t.leaf([(88, 34)], 23, a, 15, ['#e5483a', '#f2685a'], i, 0.4)
    for i in range(6):
        t.leaf([(88, 34)], 14, i * np.pi / 3 + 0.3, 10, ['#f7907a'], i, 0.35)
    t.el(88, 34, 6, 6, '#ffd04a', 4, 2)
    t.sh([(34, 194), (136, 194), (130, 218), (40, 218)], '#a5522c', 4, 5, grain='pedra').sh([(30, 190), (140, 190), (140, 201), (30, 201)], '#c86f3e', 5, 4, grain='pedra')
    for i in range(7):
        t.sh([(38 + i * 14, 212), (45 + i * 14, 204), (52 + i * 14, 212)], '#f2c98a', i, 1, shadow=0.15)


foe('cacto', 2.0, body=ct_body)
faces('cacto', [(71, 91), (99, 91)], 11, ('zig', 85, 114, 22), iris='#e0912a', lid='#1f6b4c')


def beetle_leg(t, a, b, c, col='#4a2816', w=5.4):
    t.ln([a, b, c], w, col, 3, 2.6).el(*b, w * 0.6, w * 0.6, tone(col, 1.35), 4, 1.4)


def ev_body(t):
    for a, b, c in (((64, 146), (50, 154), (42, 172)), ((100, 154), (94, 166), (97, 178)), ((142, 154), (150, 166), (147, 178)), ((182, 142), (196, 152), (200, 168))):
        beetle_leg(t, a, b, c)
    S_ = [(40, 122), (50, 74), (88, 40), (130, 31), (176, 45), (206, 84), (208, 126), (186, 151), (140, 161), (88, 159), (52, 148)]
    t.nest(S_, ['#7d3f12', '#c06a1f', '#dc8a33', '#eda651'], 3, (1, 0.94, 0.80, 0.62), (112, 80), 6)
    t.ln([(66, 58), (60, 100), (76, 152)], 4, '#8c4a18', 4, 1.2, sm=True).ln([(190, 60), (200, 104), (180, 148)], 4, '#8c4a18', 4, 1.2, sm=True)
    for x, y, r in ((70, 88, 6), (72, 118, 8), (186, 86, 8), (187, 118, 6), (102, 44, 5), (156, 44, 5), (100, 148, 5), (156, 148, 5)):
        t.el(x, y, r, r, '#f7c46a', 4, 1.6)
        t.el(x, y, r * 0.5, r * 0.5, '#8c4a18', 5, 0.6)
    clockface(t, 127, 97, 38)
    t.sh([(56, 78), (78, 52), (104, 40), (84, 56), (66, 80)], '#ffd9a0', 6, 0.8, True, shadow=0.1)


def ev_head(t):
    for p in ([(26, 96), (16, 82), (20, 68), (10, 62)], [(38, 92), (32, 76), (38, 62), (30, 54)]):
        t.ln(p, 3.6, '#4a2816', 3, 2, sm=True).el(*p[-1], 4.6, 4.6, '#f2b92f', 4, 2)
    t.nest(ring(37, 117, 30, 27), ['#3f2012', '#6d3a1c', '#8c5128'], 3, (1, 0.90, 0.64), (32, 108), 5, False)
    for s in (-1, 1):
        t.sh([(37 + s * 6, 138), (37 + s * 17, 136), (37 + s * 15, 148), (37 + s * 5, 146)], '#f2dfb8', 4 + s, 2.4)


foe('escaravelho', 2.0, body=ev_body, head=ev_head)
faces('escaravelho', [(26.5, 111), (47.5, 111)], 9.4, ('line', 37, 130, 18), iris='#ffc23f', lid='#3f2012')


def cf_body(t):
    C = curve([(70, 142), (98, 113), (130, 92), (165, 79), (200, 78), (224, 90), (218, 109), (192, 120), (172, 133), (173, 151), (194, 166), (222, 171), (248, 170)], 14)
    t.ln(C, 27, '#a86c10', 3, 5, edge=0.9).ln(C, 23, '#f2b92f', 4, 1.2, edge=0.9, shadow=0.15).ln(C, 9, '#ffd865', 5, 0.6, shadow=0, edge=0.2)
    d = np.gradient(C, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    for i, u in enumerate(np.arange(14, s[-1] - 16, 7.4)):
        j = int(np.searchsorted(s, u))
        n = np.array([-d[j, 1], d[j, 0]])
        n = n if j < 70 else n
        l = 12 if i % 4 == 0 else 6
        t.ln([C[j] + n * 11, C[j] + n * (11 - l)], 1.8 if i % 4 else 2.4, '#5a3512' if i % 4 else '#c9352a', 3, 0.5, shadow=0, edge=0.1)
    t.sh([(232, 156), (258, 156), (258, 186), (232, 186)], '#8f1f1a', 4, 4).sh([(235, 159), (252, 159), (252, 182), (235, 182)], '#e5483a', 5, 1).el(243, 171, 4, 4, '#ffe2b0', 4, 1.4)


def cf_head(t):
    t.ln([(24, 141), (10, 140)], 3, '#e5483a', 3, 1).ln([(11, 140), (2, 133)], 2.6, '#e5483a', 3, 1).ln([(11, 140), (2, 148)], 2.6, '#e5483a', 3, 1)
    H_ = [(16, 141), (28, 122), (54, 111), (78, 114), (84, 140), (78, 166), (54, 168), (28, 160)]
    t.nest(H_, ['#a86c10', '#f2b92f', '#ffd865'], 4, (1, 0.90, 0.66), (50, 132), 5)
    t.ln([(20, 147), (40, 155), (62, 154)], 2.6, '#7a4a0c', 3, 0.8, sm=True, shadow=0)
    for x in (30, 44):
        t.sh([(x - 3, 151), (x + 3.4, 153), (x, 163)], '#fffaf0', 4, 1.6)
    for y in (122, 140, 158):
        t.ln([(76, y), (83, y)], 2.2, '#5a3512', 3, 0.5, shadow=0)
    t.el(24, 136, 1.7, 1.7, '#7a4a0c', 3, 0.5)


foe('cobra_fita', 2.0, body=cf_body, head=cf_head)
faces('cobra_fita', [(50, 132)], 10.4, None, iris='#4fae5a', lid='#c98a1c', look=20)


def mc_wing(t, k=1.0):
    O = [(2, 27), (40, 25), (76, 38), (100, 56), (106, 78), (94, 88), (72, 112), (58, 94), (38, 88), (14, 94), (16, 60)]
    t.sh(O, tone('#6a3f8f', k), 3, 5)
    c = np.array([62, 60])
    pg = (np.array(O, np.float32) - c) * 0.90 + c
    t.sh(pg, tone('#fff6e0', k), 4, 1.6)
    m = lambda u, v: np.array([22 + u * 66 + v * 2, 33 + u * 15 + v * 48])      # the page follows the wing
    t.sh([m(-0.06, -0.02), m(0.98, -0.02), m(1.0, 0.17), m(-0.04, 0.17)], tone('#e5483a', k), 5, 1.4)
    for x in (0.12, 0.34, 0.56, 0.78):
        t.el(*m(x, 0.0), 2.6, 2.6, '#8f9db3', 3, 1.4)
    for j in range(3):
        for i in range(6):
            a, b = m(0.02 + i * 0.16, 0.30 + j * 0.23), m(0.13 + i * 0.16, 0.45 + j * 0.23)
            if a[1] + (b[1] - a[1]) > 88 + (i - 2) * 3:
                continue
            col = '#f2b92f' if (i, j) == (3, 1) else '#d9cdb4'
            t.sh([a, m(0.13 + i * 0.16, 0.30 + j * 0.23), b, m(0.02 + i * 0.16, 0.45 + j * 0.23)], tone(col, k), 3, 0.7, shadow=0.1)
    t.ln(ring(*m(0.235, 0.375), 8, 7, 0.3, 6.6, 30), 2, '#e5483a', 3, 0.7, shadow=0)
    for e in ((14, 94), (58, 94), (4, 29)):
        t.ln([(102, 74), ((102 + e[0]) / 2, (74 + e[1]) / 2 - 7), e], 3.4, tone('#8a5fb3', k), 3, 1.6, sm=True)


def mc_body(t):
    for s in (-1, 1):
        t.ln([(120 + s * 12, 132), (120 + s * 16, 150), (120 + s * 10, 154)], 4, '#2c1a3f', 3, 2).ln([(120 + s * 16, 150), (120 + s * 22, 154)], 3.4, '#2c1a3f', 3, 2)
    B = [(120, 74), (146, 88), (152, 112), (138, 134), (120, 140), (102, 134), (88, 112), (94, 88)]
    t.nest(B, ['#2c1a3f', '#553579'], 3, (1, 0.94), (120, 106), 5).plume(B, ['#5f3d86', '#6d4a98', '#553579'], 4, 11, 6, np.pi / 2, (7, 6), 0.25, 0.92)
    t.nest([(120, 98), (134, 104), (136, 120), (120, 134), (104, 120), (106, 104)], ['#a98acb', '#c7aee0'], 5, (1, 0.74), (118, 112), 2)


def mc_head(t):
    for s in (-1, 1):
        t.sh([(120 + s * 10, 60), (120 + s * 28, 34), (120 + s * 27, 72)], '#2c1a3f', 3, 4).sh([(120 + s * 15, 60), (120 + s * 25.5, 44), (120 + s * 24, 66)], '#d987a8', 4, 1.2)
    t.nest(ring(120, 77, 26, 25), ['#2c1a3f', '#5f3d86', '#7a56a6'], 4, (1, 0.92, 0.66), (114, 70), 5, False)
    t.leaf([(114, 54), (120, 52), (126, 54)], [13, 16, 13], [-1.9, -1.57, -1.25], 6, ['#8a63b8'], 4, 0.4)


foe('morcego', 2.1, wing_front=mc_wing, wing_back=lambda t: mc_wing(t.flip(240), 0.92), body=mc_body, head=mc_head)
faces('morcego', [(110.5, 74), (129.5, 74)], 8.4, ('fangs', 120, 92, 18), iris='#ffc23f', lid='#2c1a3f')


def cu_body(t):
    wood, mid, lite = '#6b3a1c', '#93562a', '#b9743c'
    for x in (105, 177):                                                   # chains and pine cones
        for y in range(256, 288, 7):
            t.el(x, y, 3.4, 4.4, GOLD, 3, 1.4)
        t.nest([(x, 280), (x + 13, 292), (x + 9, 312), (x, 319), (x - 9, 312), (x - 13, 292)], [wood], 4, (1,), None, 3.4)
        t.plume([(x, 282), (x + 12, 293), (x + 8, 311), (x, 318), (x - 8, 311), (x - 12, 293)], [mid, lite], 5, 9, 8, np.pi / 2, (6, 6), 0.05, 1.0)
    t.ln([(140, 250), (140, 268)], 3, GOLD, 3, 1.2).el(140, 278, 13, 13, '#a8761e', 4, 3).el(139, 277, 9.5, 9.5, '#f7c850', 5, 1)
    t.sh([(56, 104), (226, 104), (226, 250), (56, 250)], wood, 3, 6, grain='madeira')
    for i in range(7):
        t.sh([(60 + i * 23.3, 108), (81.5 + i * 23.3, 108), (81.5 + i * 23.3, 244), (60 + i * 23.3, 244)], [mid, '#a06230', '#8a4f26'][i % 3], i, 1.4, shadow=0.3, grain='madeira', force=1.7)
    t.sh([(44, 240), (238, 240), (228, 260), (54, 260)], wood, 4, 5, grain='madeira').sh([(48, 242), (234, 242), (231, 249), (51, 249)], lite, 5, 1.2, grain='madeira')
    t.sh([(140, 20), (226, 106), (54, 106)], mid, 5, 2, grain='madeira')
    t.sh([(112, 104), (112, 72), (126, 58), (156, 58), (170, 72), (170, 104)], '#23130b', 4, 1.6, shadow=0.4)
    t.sh([(104, 102), (178, 102), (174, 111), (108, 111)], lite, 5, 3, grain='madeira')
    for s, f in ((1, t), (-1, t.flip(281))):                               # shingled roof
        for j in range(8):
            a, b = np.array([140, 14]), np.array([18, 116])
            u0, u1 = j / 8, (j + 1.25) / 8
            d = (b - a) / np.linalg.norm(b - a)
            n = np.array([d[1], -d[0]]) * -1
            p, q = a + (b - a) * u0, a + (b - a) * min(1, u1)
            f.sh([p, q, q + n * 17, (p + q) / 2 + n * 21, p + n * 17], ['#4a2a1a', '#5d3622', '#4f2e1c'][j % 3], j, 3, grain='madeira')
    t.sh([(140, 2), (152, 18), (140, 34), (128, 18)], lite, 4, 3.4, grain='madeira').el(140, 18, 5, 5, '#d8483a', 4, 1.8)
    for f in (t, t.flip(282)):                                             # carved leaves down the sides
        f.leaf([(66, 122), (64, 146), (66, 172), (64, 198), (67, 222)], 30, [2.2, 2.6, 2.1, 2.6, 2.2], 15, ['#5f8f42', '#78a851', '#4d7a38'], 4, 0.45)
        f.leaf([(68, 134), (68, 160), (68, 186), (68, 210)], 22, [0.7, 0.5, 0.7, 0.5], 12, ['#8fbb5c', '#6d9d49'], 5, 0.4)
        f.el(76, 238, 5, 5, '#d8483a', 4, 2).el(86, 236, 4, 4, '#e5673d', 4, 2)
    clockface(t, 141, 180, 40, 4, ((-0.9, 0.55), (0.72, 0.8)))


def cu_bird(t):
    t.leaf([(128, 86), (128, 90), (130, 94)], [24, 22, 18], [2.85, 3.15, 3.4], 9, ['#127a74', '#1f9a90'], 3, 0.4)
    t.nest([(120, 88), (132, 72), (152, 66), (170, 74), (172, 90), (156, 102), (134, 102)], ['#0f615e', '#1f9a90', '#4fc0b2'], 4, (1, 0.92, 0.66), (146, 80), 4)
    t.leaf([(150, 88), (147, 91), (144, 94)], [26, 23, 18], [2.95, 2.8, 2.6], 10, ['#0f7a74', '#2fae9f'], 4, 0.45)
    t.leaf([(158, 68), (154, 67), (150, 67)], [17, 18, 14], [-1.1, -1.5, -1.9], 6, ['#f2b92f', '#e5673d'], 5, 0.4)
    t.sh([(168, 72), (200, 74), (170, 84)], '#d08a16', 4, 3).sh([(169, 73), (197, 74), (170, 78)], '#ffd04a', 5, 1)


foe('cuco', 1.6, body=cu_body, bird=cu_bird)
faces('cuco', [(158, 77)], 8.4, None, moods=('neutral', 'angry', 'hurt'), iris='#d8483a', lid='#0f615e', look=180)


# ------------------------------------------------------------------ more helpers

def normals(P_):
    d = np.gradient(np.asarray(P_, np.float32), axis=0)
    d /= np.maximum(1e-4, np.linalg.norm(d, axis=1))[:, None]
    return np.stack([-d[:, 1], d[:, 0]], 1)


def taper(t, P_, w0, w1, col, seed=1, th=3.4, lite=None, sm=True, **o):
    """A limb that gets thinner (or thicker) along a curve; a lighter sheet on the side of the light."""
    C = curve(P_) if sm else np.asarray(P_, np.float32)
    n = normals(C)
    w = np.linspace(w0, w1, len(C))[:, None] / 2
    tip = C[-1:] + (C[-1:] - C[-2:-1]) / max(1e-3, np.linalg.norm(C[-1] - C[-2])) * w1 * 0.5
    t.sh(np.concatenate([C + n * w, tip, (C - n * w)[::-1]]), col, seed, th, **o)
    if lite:
        s = np.sign(n[:, 1].mean() + n[:, 0].mean() + 1e-3)
        t.sh(np.concatenate([C - s * n * w * 0.72, (C + s * n * w * 0.10)[::-1]]), lite, seed + 1, 1.0, shadow=0.12, **o)
    return C


def accordion(t, P_, W_, pal, n, seed=1, th=2.8, sm=True):
    """A body folded like paper lanterns: bulging segments, the first ones on top."""
    C = curve(P_, 16) if sm else np.asarray(P_, np.float32)
    N = normals(C)
    w = np.interp(np.linspace(0, 1, len(C)), np.linspace(0, 1, len(W_)), W_) / 2
    k = np.linspace(0, len(C) - 1, n + 1).astype(int)
    for i in range(n - 1, -1, -1):
        a, b = k[i], k[i + 1]
        m = (a + b) // 2
        q = [C[a] + N[a] * w[a] * 0.84, C[m] + N[m] * w[m] * 1.06, C[b] + N[b] * w[b] * 0.84, C[b] - N[b] * w[b] * 0.84, C[m] - N[m] * w[m] * 1.06, C[a] - N[a] * w[a] * 0.84]
        t.sh(q, pal[i % len(pal)], seed + i, th, shadow=0.42, edge=0.9)
        t.ln([C[m] + N[m] * w[m] * 0.92, C[m] - N[m] * w[m] * 0.92], 1.5, tone(pal[i % len(pal)], 0.80), 3, 0.6, shadow=0.1, edge=0.3)
    return C


def wing(t, O, pal, seed=1, spots=(), veins=None, root=None, th=4.4, ks=(1, 0.86, 0.66)):
    """A wing in layers with veins and spots; `root` is where it is attached."""
    root = np.array(root if root is not None else O[0], np.float32)
    t.nest(O, pal[:len(ks)], seed, ks, root, th)
    p = spline(O)
    for u in (veins if veins is not None else np.linspace(0.2, 0.8, 5)):
        e = p[int(u * len(p)) % len(p)]
        c = root + (e - root) * 0.55 + np.array([-(e - root)[1], (e - root)[0]]) * 0.06
        t.ln([root + (e - root) * 0.12, c, root + (e - root) * 0.93], 1.7, tone(pal[0], 0.86), 3, 0.7, sm=True, shadow=0.1, edge=0.3)
    for x, y, r, a, b in spots:
        t.el(x, y, r * 1.25, r * 1.25, tone(pal[0], 0.8), 3, 2).el(x, y, r, r, a, 4, 1.2).el(x, y, r * 0.55, r * 0.55, b, 5, 0.9).el(x - r * 0.2, y - r * 0.25, r * 0.18, r * 0.18, '#ffffff', 5, 0.4, shadow=0)


def feelers(t, items, col, tip, w=3.2, r=5):
    for p in items:
        t.ln(p, w, col, 3, 2, sm=True).el(*p[-1], r, r, tone(tip, 0.8), 4, 2.4).el(p[-1][0] - 0.6, p[-1][1] - 0.8, r * 0.7, r * 0.7, tip, 5, 0.8)


def cheeks(t, pts, col='#f0885a', r=4.4):
    for x, y in pts:
        t.el(x, y, r * 1.3, r * 0.9, col, 4, 0.6, shadow=0, edge=0.2)


# ------------------------------------------------------------------ forest

def vg_body(t):
    for a, b, c in (((104, 124), (96, 138), (88, 143)), ((114, 128), (108, 144), (100, 149)), ((124, 129), (124, 146), (116, 152))):
        t.ln([a, b, c], 3.4, '#22371c', 3, 2, sm=True)
    accordion(t, [(80, 100), (100, 102), (118, 110), (134, 122)], [34, 44, 42, 24], ['#4d7a35', '#6a9a45', '#3f6a2d', '#5b8a3c'], 6, 3)


def vg_glow(t):
    P_ = [(114, 125), (128, 111), (148, 107), (166, 116), (170, 127), (164, 139), (146, 146), (126, 140)]
    t.nest(P_, ['#c98a1c', '#f7c43f', '#ffe27a', '#fff6c8'], 3, (1, 0.90, 0.68, 0.40), (145, 125), 5)
    for x in (128, 141, 154):
        t.ln([(x, 112 + abs(x - 143) * 0.16), (x + 3, 126), (x, 141 - abs(x - 143) * 0.16)], 1.7, '#d99a26', 3, 0.7, sm=True, shadow=0.1)
    t.sh([(112, 116), (122, 112), (124, 139), (112, 134)], '#6d4a2e', 4, 3).el(171, 127, 4, 5, '#6d4a2e', 4, 2.4)


VG = ['#8fc4b2', '#cdeae0', '#f2fbf6']


def vg_head(t):
    feelers(t, [[(62, 72), (60, 54), (70, 37)], [(82, 74), (84, 58), (98, 46)]], '#22371c', '#ffd04a')
    t.nest(ring(70, 94, 27, 26), ['#2c4a22', '#5b8a3c', '#7dab54'], 3, (1, 0.92, 0.70), (63, 84), 5, False)
    cheeks(t, [(50, 103), (90, 103)], '#e8b64a', 3.6)


foe('vagalume', 2.4, wing_back=lambda t: wing(t, [(94, 80), (100, 52), (124, 30), (156, 24), (170, 33), (164, 58), (140, 74), (112, 84)], VG, 3), body=vg_body, glow=vg_glow,
    wing_front=lambda t: wing(t, [(94, 88), (92, 60), (74, 34), (44, 20), (26, 24), (26, 44), (44, 66), (72, 82)], VG, 5), head=vg_head)
faces('vagalume', [(59.5, 91), (81, 91)], 10, ('frown', 70, 110, 17), iris='#e0912a', lid='#2c4a22')


def gl_body(t):
    wood, mid, lite = '#4f311c', '#7d5230', '#a87546'
    for q, s in (([(70, 66), (64, 24), (84, 58)], 3), ([(88, 60), (112, 28), (100, 68)], 4), ([(66, 118), (28, 84), (68, 100)], 5), ([(66, 154), (18, 140), (66, 138)], 6), ([(68, 186), (34, 182), (66, 172)], 7), ([(98, 104), (138, 74), (104, 122)], 8), ([(98, 144), (144, 126), (104, 156)], 9), ([(98, 184), (134, 178), (104, 170)], 10)):
        c = np.array(q, np.float32)
        t.sh(c, wood, s, 4, grain='madeira').sh((c - c.mean(0)) * [0.72, 0.60] + c.mean(0) - [0, 1.5], lite, s, 1, shadow=0.1, grain='madeira')
    T_ = [(58, 198), (62, 130), (64, 84), (74, 52), (92, 50), (102, 82), (103, 130), (108, 198)]
    t.sh(np.concatenate([curve(T_)]), wood, 3, 6, grain='madeira', force=1.8)
    q = curve(T_)
    t.sh((q - [82, 130]) * [0.86, 0.96] + [81, 131], mid, 4, 1.6, grain='madeira', force=1.8)
    t.sh((q - [74, 124]) * [0.40, 0.88] + [74, 126], lite, 5, 1, shadow=0.15, grain='madeira', force=1.8)
    for x, a, b in ((68, 74, 96), (98, 78, 100), (72, 146, 186), (90, 150, 194), (100, 140, 170)):
        t.ln([(x, a), (x + 2, (a + b) / 2), (x - 1, b)], 1.9, wood, 3, 0.6, sm=True, shadow=0.1)
    t.el(92, 170, 7, 9, wood, 4, 1.4).el(92, 170, 4, 5.6, '#2a180c', 5, 0.6)
    r = np.random.default_rng(3)
    N = 26
    t.leaf(np.stack([r.uniform(62, 78, N), r.uniform(56, 98, N) - 4], 1), r.uniform(9, 15, N), r.uniform(1.2, 2.6, N), 6, MOSS[2:], 4)
    t.leaf([(102, 98), (104, 100)], [40, 26], [0.02, 0.5], 17, ['#6fae4a', '#8cc45e'], 5, 0.45)
    t.ln([(104, 99), (136, 100)], 1.4, '#3f7a34', 3, 0.6, shadow=0.1)
    t.leaf([(62, 104)], [22], [2.6], 11, ['#5b9a44'], 6, 0.45)
    for x, y, c in ((112, 196, '#d8604a'), (54, 196, '#e3a13c')):
        mushroom(t.i, *t.q((x, y)), 1.0, c, 3)


foe('galho', 2.2, body=gl_body)
faces('galho', [(71, 110), (92, 110)], 10.5, ('zig', 81.5, 131, 19), iris='#f0a92e', lid='#4f311c')


def lg_seg(t, x, y, r, a, b, seed):
    t.ln([(x - 8, y + r - 3), (x - 11, y + r + 11), (x - 16, y + r + 14)], 4.4, '#5a3512', 3, 2, sm=True).ln([(x + 9, y + r - 4), (x + 10, y + r + 10), (x + 5, y + r + 14)], 4.4, '#5a3512', 3, 2, sm=True)
    t.el(x, y, r, r, tone(a, 0.72), seed, 5)
    n = 7
    for i in range(n):                                                     # pleats
        u, v = np.sin(np.pi * (i / n - 0.5)), np.sin(np.pi * ((i + 1) / n - 0.5))
        s = np.linspace(-1, 1, 20)
        k = np.sqrt(1 - s * s)
        t.sh(np.concatenate([np.stack([x + r * 0.95 * k * u, y + r * 0.95 * s], 1), np.stack([x + r * 0.95 * k * v, y + r * 0.95 * s], 1)[::-1]]), [a, b][i % 2], seed + i, 1.6, shadow=0.35)
    t.el(x - r * 0.05, y - r * 0.62, r * 0.17, r * 0.17, '#58a05a', 4, 1.8)


def lg_head(t):
    feelers(t, [[(52, 48), (48, 28), (60, 12)], [(74, 48), (78, 30), (96, 21)]], '#5a3512', '#e5483a', 3.6, 6.4)
    t.nest(ring(62, 84, 43, 41), ['#b5731a', '#f7bd34', '#ffd865', '#ffe79a'], 3, (1, 0.93, 0.74, 0.44), (50, 68), 6, False)
    cheeks(t, [(34, 96), (90, 96)], '#f0885a', 6)


def lg_tail(t):
    lg_seg(t, 221, 117, 26, '#f2a02c', '#f9c45c', 3)
    lg_seg(t, 192, 112, 30, '#f08a2c', '#f7ae4a', 5)


def lg_body(t):
    lg_seg(t, 154, 105, 34, '#f2a02c', '#f9c45c', 7)
    lg_seg(t, 113, 98, 38, '#f08a2c', '#f7ae4a', 9)


foe('lagarta', 2.0, tail=lg_tail, body=lg_body, head=lg_head)
faces('lagarta', [(47, 80), (76, 80)], 13, ('fangs', 62, 106, 26), iris='#4fae5a', lid='#c98a1c')

OWL = ['#6b4528', '#7d5432', '#8f623c', '#a37248']


def cj_body(t):
    for x in (84, 116):
        for d in (-6, 0, 6):
            t.ln([(x, 184), (x + d, 197)], 4.4, '#e0912a', 3, 2)
    B = [(100, 26), (132, 34), (146, 66), (148, 116), (142, 160), (120, 186), (100, 189), (80, 186), (58, 160), (52, 116), (54, 66), (68, 34)]
    for s in (-1, 1):
        t.sh([(100 + s * 16, 40), (100 + s * 44, 10), (100 + s * 44, 58)], '#4a2e1a', 3, 4).sh([(100 + s * 26, 40), (100 + s * 41, 20), (100 + s * 41, 50)], '#c98a5a', 4, 1.2)
    t.nest(B, ['#4a2e1a', '#7d5432'], 3, (1, 0.94), (100, 108), 6)
    t.plume(B, OWL, 4, 17, 11, np.pi / 2, (11, 9), 0.08, 0.92)
    b = [(100, 88), (126, 96), (134, 130), (122, 168), (100, 178), (78, 168), (66, 130), (74, 96)]
    t.nest(b, ['#d9b48a'], 5, (1,), None, 3).plume(b, ['#f0dcb8', '#e6c99e', '#d9b48a', '#f7e8cc'], 6, 14, 10, np.pi / 2, (9, 8), 0.05, 0.96)
    for s in (-1, 1):                                                      # facial discs
        t.nest(ring(100 + s * 19, 66, 25, 26), ['#5d3a20', '#d9a870', '#f0d2a0'], 4, (1, 0.90, 0.74), (100 + s * 17, 66), 3, False)
        t.leaf([(100 + s * 8, 46), (100 + s * 14, 42)], [26, 24], [-1.57 + s * 0.75, -1.57 + s * 0.95], 10, ['#8f623c', '#6b4528'], 5, 0.4)
    t.sh([(92, 78), (108, 78), (100, 98)], '#c97a16', 4, 3).sh([(94, 79), (102, 79), (99, 92)], '#f7b733', 5, 0.8)


def cj_lamp(t):
    t.ln(ring(100, 102, 9, 9, np.pi, 2 * np.pi, 20), 3, GOLD, 3, 1.6)
    t.sh([(80, 122), (120, 122), (112, 106), (88, 106)], '#26407a', 4, 4).sh([(83, 120), (100, 120), (97, 108), (90, 108)], '#3f62a8', 5, 1)
    t.sh([(82, 122), (118, 122), (114, 151), (86, 151)], '#c98a1c', 5, 3).sh([(86, 125), (114, 125), (111, 149), (89, 149)], '#ffd865', 6, 1, shadow=0.1)
    t.sh([(100, 126), (106, 137), (100, 148), (94, 137)], '#ffffff', 6, 1, True, shadow=0.1).sh([(100, 131), (103, 138), (100, 145), (97, 138)], '#ff9a3c', 6, 0.7, True, shadow=0)
    t.sh([(80, 150), (120, 150), (117, 160), (83, 160)], '#26407a', 4, 3.4)


def cj_wing(t):
    O = [(66, 80), (44, 76), (22, 92), (10, 124), (18, 134), (40, 130), (62, 120)]
    t.nest(O, ['#4a2e1a', '#6b4528'], 3, (1, 0.92), (60, 92), 4)
    for j, (n, l, w, k) in enumerate(((6, 46, 12, 0), (5, 32, 11, 1), (4, 20, 10, 2))):
        for i in range(n):
            a = 1.75 + (n - 1 - i) * 0.24
            t.leaf([(62 - i * 3.4, 86 + i * 1.2)], l - i * 1.5, a, w, [OWL[k], OWL[k + 1]], i + j * 7, 0.42)


foe('coruja', 2.3, wing_back=lambda t: cj_wing(t.flip(200)), body=cj_body, lamp=cj_lamp, wing_front=cj_wing)
faces('coruja', [(81, 66), (119, 66)], 15.5, None, iris='#f2a02c', lid='#5d3a20')


def tt_body(t):
    for x in (60, 92, 124, 156):
        t.sh([(x - 7, 148), (x + 8, 148), (x + 5, 167), (x - 9, 167)], '#6d4a34', int(x), 3).el(x - 2, 166, 8, 3.4, '#8a6148', 4, 1.6)
    t.sh([(176, 146), (196, 160), (184, 150), (178, 134)], '#6d4a34', 3, 3, True)
    base = np.concatenate([ring(110, 152, 74, 108, np.pi, 2 * np.pi, 60)])
    t.sh(base, '#5d4130', 3, 7)
    n = 7
    for i in range(n - 1, -1, -1):                                         # bands of the shell, front ones on top
        u0, u1 = -1 + 2 * i / n, -1 + 2 * (i + 1.25) / n
        a, b = np.arccos(np.clip(-u0, -1, 1)), np.arccos(np.clip(-min(1, u1), -1, 1))
        up = np.stack([110 - np.cos(np.linspace(a, b, 14)) * 71, 151 - np.sin(np.linspace(a, b, 14)) * 104], 1)
        t.sh(np.concatenate([up, [(up[-1, 0] + 3, 151), (up[0, 0] + 3, 151)]]), ['#a07a56', '#8b6646', '#b18a64'][i % 3], i, 3.4, shadow=0.5, edge=0.9)
        xm, h = (up[0, 0] + up[-1, 0]) / 2, 151 - max(up[0, 1], up[-1, 1])
        for j in range(int(h // 15)):
            t.sh(ring(xm + 1, 146 - j * 15, 6.4, 5.6), ['#c9a47c', '#d8b68e'][(i + j) % 2], j, 1.6, shadow=0.3)
    r = np.random.default_rng(4)
    a = np.linspace(np.pi * 1.12, np.pi * 1.86, 30)
    up = np.stack([110 + np.cos(a) * 75, 152 + np.sin(a) * 110], 1)
    t.sh(np.concatenate([up, (up + np.stack([np.zeros(30), 16 + 13 * np.abs(np.sin(np.arange(30) * 0.7))], 1))[::-1]]), MOSS[2], 5, 4)
    N = 120
    i = r.integers(0, 30, N)
    t.leaf(up[i] + np.stack([r.uniform(-4, 4, N), r.uniform(-3, 22, N)], 1), r.uniform(8, 16, N), -np.pi / 2 + r.normal(0, 0.9, N), r.uniform(4, 6.4, N), MOSS[2:], 5)
    for x, y, k, c in ((92, 46, 1.6, '#d8604a'), (112, 43, 1.1, '#e3a13c'), (150, 66, 1.2, '#d8604a'), (66, 72, 0.9, '#54c9b4')):
        mushroom(t.i, *t.q((x, y)), k, c, 3)
    flowers(t.i, [t.q(p) for p in ((78, 60), (134, 54), (166, 90))], ['#fff7ea', '#b9b2ff'], 4, (8, 11))


def tt_head(t):
    t.sh([(28, 104), (32, 80), (42, 82), (44, 108)], '#6d4a34', 3, 3.4, True).sh([(32, 100), (35, 87), (40, 88), (40, 104)], '#d99a86', 4, 1, True)
    H_ = [(58, 106), (56, 150), (36, 154), (16, 144), (9, 128), (22, 112), (38, 102)]
    t.nest(H_, ['#6d4a34', '#b18a64', '#cda57e'], 4, (1, 0.91, 0.66), (32, 122), 5)
    t.el(12, 129, 5, 4.4, '#3b2430', 4, 2).el(11, 127.6, 1.6, 1.4, '#ffffff', 4, 0.5, shadow=0)
    t.ln([(18, 143), (28, 147), (40, 144)], 2.2, DARK, 3, 0.8, sm=True, shadow=0)


foe('tatu', 2.2, body=tt_body, head=tt_head)
faces('tatu', [(33, 122)], 10.5, None, iris='#5aa84f', lid='#6d4a34', look=0)


def gh_legs(t):
    for s in (-1, 1):
        x = lambda u: 150 + s * u
        t.sh([(x(34), 200), (x(48), 200), (x(74), 252), (x(60), 252)], '#7d8798', 3 + s, 4, edge=0.9).sh([(x(38), 200), (x(42), 200), (x(66), 252), (x(62), 252)], '#dfe5ee', 4, 0.8, shadow=0.1)
        t.el(x(66), 253, 10, 7, '#2c2030', 4, 3).el(x(64), 251, 4, 2.6, '#5d4a66', 4, 0.6, shadow=0)
    t.ln([(106, 226), (194, 226)], 5, '#9aa4b5', 3, 2.4)


def gh_body(t):
    t.sh(np.concatenate([ring(50, 122, 12, 12, np.pi, 1.5 * np.pi, 8), ring(250, 122, 12, 12, 1.5 * np.pi, 2 * np.pi, 8), ring(250, 194, 12, 12, 0, 0.5 * np.pi, 8), ring(50, 194, 12, 12, 0.5 * np.pi, np.pi, 8)]), '#6b3a1c', 3, 7, grain='madeira', force=1.8)
    t.sh([(43, 116), (257, 116), (257, 200), (43, 200)], '#a86a38', 4, 1.4, grain='madeira', force=1.8)
    t.sh([(52, 124), (248, 124), (248, 193), (52, 193)], '#17573f', 5, 1.6).sh([(56, 128), (244, 128), (244, 189), (56, 189)], '#2f8a62', 6, 0.9, shadow=0.1)
    for i in range(13):
        x = 66 + i * 14.2
        t.ln([(x, 129), (x, 188)], 0.9 if i % 4 else 1.6, '#9ad8b8', 3, 0.4, shadow=0, edge=0.1)
    for j in range(4):
        t.ln([(57, 142 + j * 13), (243, 142 + j * 13)], 0.9 if j % 2 else 1.6, '#9ad8b8', 3, 0.4, shadow=0, edge=0.1)
    t.sh([(43, 103), (257, 103), (257, 116), (43, 116)], '#f2cf6a', 4, 3, grain='madeira')
    for i in range(27):
        t.ln([(50 + i * 7.8, 116), (50 + i * 7.8, 108 if i % 5 else 105)], 1.4, '#6b3a1c', 3, 0.4, shadow=0, edge=0.1)
    for x, y in ((44, 122), (256, 122), (44, 196), (256, 196)):
        t.el(x, y, 4, 4, GOLD, 4, 2)
    t.sh([(72, 134), (92, 131), (95, 152), (75, 155)], '#fff6e0', 4, 2).ln([(77, 140), (90, 138)], 1.4, '#8d7a62', 3, 0.4, shadow=0).ln([(78, 146), (89, 144)], 1.4, '#8d7a62', 3, 0.4, shadow=0)
    t.sh([(214, 168), (236, 172), (231, 187), (212, 184)], '#f7a8c4', 5, 2)


def gh_blade(t):
    t.sh([(250, 110), (242, 132), (150, 126), (58, 100), (50, 84), (150, 96)], '#7d8798', 3, 5, True, edge=0.9)
    t.sh([(246, 112), (150, 98), (54, 78), (52, 88), (150, 110), (244, 122)], '#e6ebf3', 4, 1.4, edge=0.9)
    t.sh([(64, 100), (150, 124), (236, 130), (236, 127), (150, 118), (62, 94)], '#ffffff', 5, 0.7, shadow=0, edge=0.9)
    q = np.array([(4, 58), (14, 50), (56, 64), (60, 78), (50, 88), (8, 76)])
    t.sh(q, '#1c3a7a', 5, 6, True).sh((q - [32, 69]) * [0.86, 0.62] + [31, 66], '#3a66c0', 6, 1.2, True)
    for x in (18, 28, 38):
        t.ln([(x, 59 + (x - 18) * 0.24), (x - 3, 77 + (x - 18) * 0.24)], 2.6, '#1c3a7a', 3, 1)
    t.sh([(54, 64), (64, 66), (60, 92), (50, 88)], GOLD, 4, 3)
    t.el(246, 119, 15, 15, '#8f1f1a', 4, 5).el(246, 118, 11.5, 11.5, '#e5483a', 5, 1.4).ln([(239, 122), (253, 114)], 3, '#7c1d16', 3, 1)


foe('guilhotina', 1.8, legs=gh_legs, body=gh_body, blade=gh_blade)
faces('guilhotina', [(124, 158), (176, 158)], 17, ('line', 150, 183, 44), moods=('neutral', 'angry', 'hurt'), iris='#f0a92e', lid='#17573f')

LAMP = ['#4a3285', '#7a5cc0', '#b49ae6']


def ml_back(t):
    for f, s in ((t, 3), (t.flip(320), 9)):
        wing(f, [(130, 100), (112, 60), (62, 30), (10, 32), (4, 58), (26, 92), (70, 116), (112, 122)], LAMP, s, [(44, 60, 13, '#ffd04a', '#e5673d')])
        wing(f, [(128, 140), (92, 136), (62, 166), (58, 200), (74, 222), (96, 214), (116, 184)], ['#3a2670', '#6a4bb0', '#a488dd'], s + 3, [(80, 186, 10, '#ffd04a', '#e5673d')])
        for i in range(6):
            f.el(20 + i * 12, 40 + i * 3 + (i % 2) * 5 - i * i * 0.2, 2.6, 2.6, '#e9ddff', 3, 0.7, shadow=0.1)


def ml_front(t):
    for f, s in ((t, 3), (t.flip(320), 9)):
        wing(f, [(142, 118), (120, 88), (78, 72), (38, 74), (30, 86), (52, 108), (90, 132), (128, 142)], ['#5b3f9c', '#9478d8', '#d6c4f7'], s, [(76, 98, 11, '#ffd04a', '#fff6c8')])


def ml_body(t):
    t.sh([(126, 88), (194, 88), (208, 206), (112, 206)], '#c98a1c', 3, 6).sh([(131, 92), (189, 92), (201, 203), (119, 203)], '#ffd865', 4, 1.2, shadow=0.1)
    t.sh([(143, 92), (177, 92), (184, 203), (136, 203)], '#fff0b0', 5, 1, shadow=0.1)
    for a, b in ((143, 136), (177, 184)):
        t.ln([(a, 92), (b, 203)], 3, '#a8701a', 4, 1.6)
    F = [(160, 108), (174, 138), (170, 162), (160, 170), (150, 162), (146, 138)]
    t.nest(F, ['#ff9a3c', '#ffc94f', '#fff8dc'], 5, (1, 0.72, 0.42), (160, 150), 2.4)
    t.sh([(118, 90), (202, 90), (190, 70), (130, 70)], '#1c3470', 4, 6).sh([(124, 86), (160, 86), (158, 73), (134, 73)], '#3a5cae', 5, 1.2)
    t.sh([(108, 198), (212, 198), (208, 216), (112, 216)], '#1c3470', 4, 6).sh([(112, 200), (206, 200), (204, 206), (113, 206)], '#3a5cae', 5, 1.2)
    for x in (128, 160, 192):
        t.star(x, 209, 5, '#ffd04a', 4, 0.4, 1.6)


def ml_head(t):
    for f in (t, t.flip(320)):
        C = curve([(146, 40), (136, 26), (118, 20), (104, 26)])
        f.ln(C, 3.6, '#4a3285', 3, 2)
        N_ = normals(C)
        for i in range(8, len(C), 4):
            f.ln([C[i] - N_[i] * 6, C[i] + N_[i] * 6], 1.7, '#8f74cc', 3, 1)
    R = [(160, 28), (184, 34), (196, 56), (188, 78), (160, 88), (132, 78), (124, 56), (136, 34)]
    t.nest(R, ['#8f74cc', '#c9b6f0', '#e6dafb'], 4, (1, 0.92, 0.68), (152, 48), 5)
    a = np.linspace(0, 2 * np.pi, 34)[:-1]
    t.leaf(np.stack([160 + np.cos(a) * 30, 60 + np.sin(a) * 25], 1), 11, a, 6, ['#d6c4f7', '#b8a2ea', '#efe6ff'], 5, 0.3)
    t.sh([(148, 30), (152, 16), (160, 25), (168, 16), (172, 30)], '#ffd04a', 5, 3)


foe('mariposa_lampiao', 1.7, wing_back=ml_back, body=ml_body, wing_front=ml_front, head=ml_head)
faces('mariposa_lampiao', [(145, 58), (175, 58)], 12.5, ('fangs', 160, 77, 20), iris='#7a5cc0', lid='#8f74cc')


# ------------------------------------------------------------------ cellar

def tr_wing(t, A, B, k, seed):
    pal = [tone(c, k) for c in ('#6f54a8', '#a78cdc', '#cdbaf2')]
    wing(t, A, pal, seed, th=4.4)
    wing(t, B, pal, seed + 4, th=4.4)
    r = np.random.default_rng(seed)
    p = spline(A)
    c = p.mean(0)
    for _ in range(7):                                                     # crumbs of text it has eaten
        x, y = c + r.normal(0, 1, 2) * [14, 17]
        t.ln([(x - 5, y + 2), (x + 5, y - 2)], 1.7, tone('#6f54a8', k), 3, 0.4, shadow=0, edge=0.1)
    for u in (0.35, 0.52, 0.66):                                           # bites on the edge
        e = p[int(u * len(p))]
        t.el(*(c + (e - c) * 0.97), 4, 4, tone('#4a3580', k), 3, 0.8, shadow=0.2)


def tr_body(t):
    for a, b, c in (((66, 130), (58, 146), (50, 152)), ((92, 134), (92, 150), (86, 156)), ((118, 134), (120, 150), (128, 156)), ((142, 132), (148, 148), (156, 152))):
        t.ln([a, b, c], 3.8, '#2c2433', 3, 2, sm=True)
    t.sh([(44, 118), (150, 116), (186, 122), (190, 132), (182, 138), (50, 137)], '#2f3446', 3, 6).sh([(52, 122), (150, 119), (180, 125), (150, 126), (54, 127)], '#565f7a', 4, 1.2)
    t.sh([(50, 116), (56, 98), (76, 91), (140, 93), (160, 102), (165, 118)], '#8f1f2a', 4, 6, True).sh([(56, 111), (64, 99), (80, 94), (138, 96), (154, 104), (150, 109)], '#d8404a', 5, 1.4, True).sh([(66, 102), (82, 97), (128, 98), (122, 102)], '#ff8a86', 6, 0.7, True, shadow=0)
    t.el(150, 112, 8, 8, '#c9d2e0', 4, 3).el(150, 111, 5, 5, '#8f9db3', 5, 1)
    for i in range(3):                                                     # tail of loose staples
        x = 166 + i * 9
        t.sh([(x, 116 + i * 1.5), (x + 7, 117 + i * 1.5), (x + 6, 133 - i), (x - 1, 134 - i)], ['#dfe5ee', '#b8c2d2'][i % 2], i, 2.4, edge=0.9)
    for x in (72, 80, 88):
        t.ln([(x, 117), (x, 123)], 2, '#eef2f8', 3, 1)


def tr_head(t):
    feelers(t, [[(34, 80), (24, 54), (28, 17)], [(54, 82), (60, 54), (84, 31)]], '#4a3580', '#f2b0d0', 3.4, 6.4)
    a = np.linspace(0, 2 * np.pi, 30)[:-1]
    t.leaf(np.stack([43 + np.cos(a) * 24, 103 + np.sin(a) * 23], 1), 12, a, 7, ['#a78cdc', '#8a6cc4', '#cdbaf2'], 5, 0.35)
    t.nest(ring(43, 103, 28, 27), ['#7a5cb8', '#cdbaf2', '#e9defc'], 3, (1, 0.92, 0.66), (36, 94), 4, False)
    cheeks(t, [(21, 112), (66, 112)], '#f2a0c4', 4)


foe('traca', 2.3, wing_back=lambda t: tr_wing(t, [(120, 98), (124, 66), (152, 36), (190, 24), (208, 30), (206, 62), (184, 92), (150, 108)], [(140, 112), (170, 104), (194, 116), (196, 140), (182, 154), (160, 144)], 0.92, 3), body=tr_body,
    wing_front=lambda t: tr_wing(t, [(82, 104), (92, 78), (74, 46), (44, 22), (22, 24), (16, 48), (24, 76), (50, 96)], [(84, 108), (56, 112), (32, 130), (36, 150), (58, 154), (80, 136)], 1.0, 8), head=tr_head)
faces('traca', [(31.5, 101), (55, 101)], 10.6, ('zig', 43, 119, 19), iris='#f2a02c', lid='#7a5cb8')


def cl_body(t):
    n = 6
    for i in range(n - 1, -1, -1):                                         # a paper clip that became a spring
        y = 119 + i * 13.6
        s = 1 if i % 2 else -1
        x0, x1 = 50, 112
        q = np.concatenate([[(81 - s * 30, y)], [(81 + s * 30, y)], ring(81 + s * 31, y + 6.8, 11, 6.8, -np.pi / 2, np.pi / 2, 14) if s > 0 else ring(81 + s * 31, y + 6.8, 11, 6.8, 1.5 * np.pi, 0.5 * np.pi, 14)])
        t.ln(q, 9.4, '#5d6a80', i, 3.4, edge=0.9).ln(q, 6.8, '#aebace', i + 3, 0.9, shadow=0.1, edge=0.9).ln(q - [0, 1.7], 2, '#ffffff', i + 5, 0.4, shadow=0, edge=0.1)
    t.ln([(48, 198), (116, 198)], 9, '#5d6a80', 4, 3, edge=0.9).ln([(50, 197), (114, 197)], 5.4, '#cfd8e6', 5, 0.8, shadow=0.1)


def cl_tag(t):
    t.ln([(62, 108), (60, 120), (64, 126)], 4, GOLD, 3, 1.6)
    q = np.array([(24, 42), (138, 42), (138, 62), (127, 114), (30, 114), (24, 104)])
    t.sh(q, '#a8895a', 3, 6).sh((q - [80, 78]) * 0.94 + [80, 78], '#fff3d6', 4, 1.4)
    for y in (99, 105):
        t.ln([(36, y), (100 - (y - 99) * 3, y)], 1.7, '#b9a67e', 3, 0.5, shadow=0, edge=0.1)
    t.ln([(33, 46), (33, 110)], 1.7, '#e58a86', 3, 0.5, shadow=0, edge=0.1)
    C = [(18, 46), (20, 30), (42, 17), (80, 13), (118, 17), (140, 31), (142, 46), (80, 42)]
    t.nest(C, ['#5d6a80', '#aebace', '#dfe6f0'], 4, (1, 0.92, 0.66), (66, 26), 6)
    t.sh([(17, 41), (80, 36), (143, 41), (143, 51), (80, 46), (17, 51)], '#c9352a', 5, 3.4, True)
    for x in (34, 57, 80, 103, 126):
        t.el(x, 44, 2.6, 2.6, '#ffd04a', 4, 1.4)
    t.ln(ring(128, 62, 7, 8), 3, GOLD, 4, 2).ln([(80, 14), (84, 4), (92, 2)], 3.4, '#5d6a80', 3, 2, sm=True)
    cheeks(t, [(40, 88), (108, 86)], '#f0a27a', 5)


foe('clipe', 2.2, body=cl_body, tag=cl_tag)
faces('clipe', [(55, 72), (95, 72)], 13, ('frown', 75, 95, 22), iris='#3f86c4', lid='#c9b48a')


def spiky(cx, cy, R, r_, n, seed, sy=0.92):
    r = np.random.default_rng(seed)
    a = np.linspace(0, 2 * np.pi, 2 * n, endpoint=False)
    k = np.where(np.arange(2 * n) % 2 == 0, R * r.uniform(0.86, 1.06, 2 * n), r_ * r.uniform(0.94, 1.06, 2 * n))
    return np.stack([cx + np.cos(a) * k, cy + np.sin(a) * k * sy], 1)


def br_body(t):
    S_ = spiky(91, 86, 82, 48, 15, 5)
    for x, y, r in ((20, 40, 9), (164, 30, 7), (160, 134, 8), (26, 138, 6)):
        t.el(x, y, r, r, '#141a38', 3, 4).el(x - r * 0.2, y - r * 0.25, r * 0.5, r * 0.5, '#3a4a8c', 4, 0.9, shadow=0.1)
    t.sh(S_, '#141a38', 3, 6).sh((S_ - [91, 86]) * 0.86 + [90, 85], '#22306a', 4, 2.4).sh((S_ - [91, 86]) * [0.70, 0.70] + [88, 82], '#34489a', 5, 2)
    for p in ring(91, 86, 60, 54)[::7]:                                    # drops thrown out
        t.el(*p, 2.6, 2.6, '#5a72c8', 3, 0.9, shadow=0.15)
    t.sh([(62, 118), (72, 116), (71, 136), (66, 146), (61, 136)], '#22306a', 5, 2.4, True).sh([(112, 116), (124, 118), (122, 132), (117, 142), (112, 132)], '#22306a', 5, 2.4, True)


foe('borrao', 2.4, body=br_body, gloss=lambda t: t.sh([(62, 72), (66, 60), (78, 52), (88, 51), (76, 60), (70, 70)], '#e6ecff', 3, 1, True, shadow=0.1).el(96, 55, 4, 4, '#e6ecff', 4, 0.8, shadow=0.1))
faces('borrao', [(73, 87), (109, 87)], 15, ('zig', 91, 113, 28), iris='#e2472f', lid='#141a38', mark='#f4f7ff')


# ------------------------------------------------------------------ theatre

def ft_body(t):
    O = [(56, 240), (58, 180), (60, 110), (70, 62), (98, 32), (136, 26), (166, 44), (180, 78), (176, 108), (150, 124), (122, 134), (122, 180), (120, 240)]
    q = curve(O)
    t.sh([(116, 112), (150, 118), (190, 108), (178, 132), (152, 152), (118, 156)], '#5a1420', 4, 4, True).sh([(120, 122), (150, 126), (176, 122), (150, 142), (122, 146)], '#e0605a', 5, 1.2, True)
    for x in (134, 148, 162):
        t.sh([(x - 5, 119), (x + 5, 118), (x, 128)], '#fffaf0', 4, 1.2)
    t.sh(q, '#7c1524', 3, 7)
    t.sh((q - [110, 130]) * [0.93, 0.97] + [110, 131], '#c22d3e', 4, 1.6)
    m = cv2.fillPoly(np.zeros(L.xx.shape, np.uint8), [t.q((q - [110, 130]) * [0.90, 0.95] + [110, 131]).astype(np.int32)], 1)
    A, B = [], []
    for j, y in enumerate(np.arange(34, 238, 6.4)):                        # knitting
        for x in np.arange(60, 182, 7.2):
            p = t.q((x, y + 4)).astype(int)
            if m[p[1], p[0]]:
                (A if (y // 26) % 3 else B).append((x, y))
    for P_, pal in ((A, ['#d8404f', '#c93444']), (B, ['#fff0d8', '#f7dfb8'])):
        P_ = np.array(P_, np.float32)
        t.leaf(P_ + [-0.4, 6], 8.4, -np.pi / 2 - 0.42, 4.4, pal, 5, 0.22, 0)
        t.leaf(P_ + [0.4, 6], 8.4, -np.pi / 2 + 0.42, 4.4, pal, 6, 0.22, 0)
    r = np.random.default_rng(3)
    for i in range(11):                                                    # yarn hair
        a = -2.5 + i * 0.17
        t.ln([(112, 34), (112 + np.cos(a) * 16, 32 + np.sin(a) * 18), (112 + np.cos(a) * 30 + r.uniform(-4, 4), 30 + np.sin(a) * 27)], 4, ['#7f6bd6', '#a493ea', '#6552b8'][i % 3], i, 2, sm=True)
    t.sh([(52, 226), (124, 226), (124, 242), (52, 242)], '#f2b92f', 4, 4)
    for i in range(7):
        t.ln([(58 + i * 10, 228), (58 + i * 10, 240)], 2, '#c98a1c', 3, 0.7, shadow=0.1)


def buttons(t, mood, eyes, r=13):
    for j, (x, y) in enumerate(eyes):
        s = 1 if j == 0 else -1
        t.el(x, y, r, r, '#3a2f5c' if j else '#2f6a72', 3, 4).el(x, y, r * 0.80, r * 0.80, '#7f6bd6' if j else '#58b8b4', 4, 1.2)
        if mood == 'hurt':
            for q in ([(x - r * 0.55, y - r * 0.55), (x + r * 0.55, y + r * 0.55)], [(x + r * 0.55, y - r * 0.55), (x - r * 0.55, y + r * 0.55)]):
                t.ln(q, r * 0.26, '#fff6df', 4, 1.6)
        else:
            for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                t.el(x + dx * r * 0.24, y + dy * r * 0.24, r * 0.13, r * 0.13, DARK, 4, 0.4, shadow=0)
            t.ln([(x - r * 0.24, y - r * 0.24), (x + r * 0.24, y + r * 0.24)], r * 0.12, '#fff6df', 4, 0.6, shadow=0.1).ln([(x + r * 0.24, y - r * 0.24), (x - r * 0.24, y + r * 0.24)], r * 0.12, '#fff6df', 4, 0.6, shadow=0.1)
        t.sh([(x - s * r * 1.2, y - r * 1.55), (x + s * r * 1.2, y - r * 0.92), (x + s * r * 1.1, y - r * 0.60), (x - s * r * 1.2, y - r * 1.25)], DARK, 5, 2.2)


foe('fantoche', 2.0, body=ft_body, face_neutral=lambda t: buttons(t, 'neutral', [(112, 72), (149, 68)]), face_hurt=lambda t: buttons(t, 'hurt', [(112, 72), (149, 68)]))


def lq_body(t):
    o = np.array([110, 190], np.float32)
    f = lambda a, r: o + np.array([np.cos(a), np.sin(a)]) * r
    a0, a1, n = -np.pi / 2 - 0.86, -np.pi / 2 + 0.86, 10
    A = np.linspace(a0, a1, n + 1)
    for a in A:
        t.ln([o, f(a, 92)], 4.4, '#8a5a34', 3, 2, grain='madeira')
    for i in range(n):                                                     # pleats, lit on one side
        a, m, b = A[i], (A[i] + A[i + 1]) / 2, A[i + 1]
        t.sh([f(a, 66), f(a, 166), f(m, 177), f(m, 66)], '#a01c34', i, 3.4).sh([f(m, 66), f(m, 177), f(b, 166), f(b, 66)], '#d43a52', i + 3, 2)
    for r0, r1, c in ((132, 152, '#f2b92f'), (136, 148, '#ffd865')):
        t.sh([f(a, r1) for a in np.linspace(a0, a1, 40)] + [f(a, r0) for a in np.linspace(a1, a0, 40)], c, 4, 2 if r0 < 135 else 0.9)
    for i in range(9):
        p = f(A[i] * 0.5 + A[i + 1] * 0.5 + 0.09, 142)
        t.el(*p, 4, 4, '#d43a52', 3, 1.4).el(*p, 1.8, 1.8, '#ffe9b0', 3, 0.5, shadow=0)
    t.sh([f(a, 70) for a in np.linspace(a0, a1, 40)] + [f(a, 62) for a in np.linspace(a1, a0, 40)], '#f2b92f', 5, 2.4)
    cheeks(t, [(80, 142), (140, 142)], '#ff9ab0', 6)
    t.el(110, 190, 11, 11, '#c98a1c', 4, 4).el(109, 189, 7.5, 7.5, '#ffd865', 5, 1)
    t.sh([(104, 200), (116, 200), (112, 246), (108, 246)], '#5a2436', 4, 3.4)
    bow(t, 110, 208, 17, '#f7a8c4', '#e0688f')
    for s in (-1, 1):                                                      # ballet shoes
        t.sh([(110 + s * 3, 243), (110 + s * 10, 243), (110 + s * 25, 253), (110 + s * 23, 258), (110 + s * 3, 257)], '#f7a8c4', 5 + s, 3, True)
        t.ln([(110 + s * 5, 246), (110 + s * 14, 236)], 2.2, '#fbd3de', 3, 1)


foe('leque', 2.0, body=lq_body)
faces('leque', [(93, 122), (127, 122)], 11.5, ('smile', 110, 150, 22), iris='#c44d86', lid='#7c1524')


def sn_body(t):
    t.ln(ring(100, 30, 15, 15, np.pi * 0.95, np.pi * 2.05, 24), 8, '#8a5a12', 3, 4).ln(ring(100, 30, 15, 15, np.pi * 0.95, np.pi * 2.05, 24), 4, GOLD, 4, 0.9)
    t.sh([(92, 20), (100, 2), (108, 20)], '#8f9db3', 4, 3.4, edge=0.9)
    for x, y, a in ((60, 62, 3.75), (46, 104, 3.35), (38, 160, 3.25)):     # spikes of the third call
        for s in (1, -1):
            d = np.array([np.cos(a) * s, np.sin(a)])
            n = np.array([-d[1], d[0]])
            p = np.array([100 + (x - 100) * s, y])
            t.sh([p + n * 10, p + d * 34, p - n * 10], '#6d7c94', 3, 4, edge=0.9).sh([p + n * 7, p + d * 30, p + n * 0.5], '#e6edf6', 4, 0.9, shadow=0.1)
    t.el(100, 212, 20, 19, '#5a2412', 4, 6).el(96, 208, 12, 11, '#94482a', 5, 1.4)
    B = np.array([(100, 28), (128, 36), (146, 66), (152, 110), (158, 154), (184, 194), (16, 194), (42, 154), (48, 110), (54, 66), (72, 36)])
    q = np.concatenate([curve(B[[6, 7, 8, 9, 10, 0, 1, 2, 3, 4, 5]])])
    t.sh(q, '#8a5a12', 3, 7)
    for k, c, dx in ((0.93, '#d99a26', 0), (0.74, '#f2bd45', -7), (0.46, '#ffdc80', -14)):
        t.sh((q - [100, 120]) * [k, 0.95 - (0.93 - k) * 0.35] + [100 + dx, 119], c, 4, 1.6, shadow=0.2)
    for y, w in ((70, 47), (78, 49)):
        t.ln([(100 - w, y), (100, y + 8), (100 + w, y)], 2.6, '#a8701a', 3, 0.8, sm=True, shadow=0.15)
    for i in range(5):
        t.star(64 + i * 18, 60 + 5 * np.sin(np.pi * i / 4), 5.6, '#fff0b8', 5, 0.46, 1.4)
    t.sh([(12, 188), (188, 188), (196, 208), (4, 208)], '#7c1524', 4, 6).sh([(16, 190), (184, 190), (186, 197), (14, 197)], '#d8404f', 5, 1.2)
    for i in range(11):
        t.el(22 + i * 15.6, 202, 3, 3, '#ffd04a', 4, 1.4)


foe('sineta', 2.0, body=sn_body)
faces('sineta', [(80, 118), (120, 118)], 14, ('frown', 100, 148, 28), iris='#c9352a', lid='#8a5a12')


def hf_body(t):
    iron = '#2f3446'
    t.ln([(124, 158), (112, 202)], 7, iron, 3, 3).ln([(136, 158), (150, 202)], 7, iron, 3, 3).ln([(100, 203), (164, 203)], 8, iron, 4, 3.4)
    for a, b in (((150, 92), (184, 84)), ((158, 116), (196, 116))):
        t.ln([a, b], 5, iron, 3, 2.4)
    t.nest(ring(116, 116, 56, 58), ['#8a5a12', '#d99a26', '#f2bd45'], 3, (1, 0.93, 0.66), (104, 96), 7, False)
    for i in range(4):
        x = 118 + i * 12
        h = 34 - i * 7
        t.sh([(x, 116 - h), (x + 5, 116 - h + 3), (x + 5, 116 + h - 3), (x, 116 + h)], '#7a4e10', i, 1, shadow=0.2)
    t.nest(ring(64, 113, 33, 48), ['#8a5a12', '#f2bd45'], 4, (1, 0.92), (64, 113), 6, False)
    t.nest(ring(63, 113, 27, 41), ['#ffe48f', '#fff4c4', '#fffdf0'], 5, (1, 0.86, 0.62), (62, 110), 1.6, False)


def door_(t, P_, seed):
    q = np.array(P_, np.float32)
    c = q.mean(0)
    t.sh(q, '#241a2c', seed, 5).sh((q - c) * 0.86 + c - [1, 1], '#4a3850', seed + 1, 1.4)
    for u in (0.33, 0.66):
        a, b = q[0] * (1 - u) + q[1] * u, q[3] * (1 - u) + q[2] * u
        t.ln([a * 0.9 + b * 0.1, b * 0.9 + a * 0.1], 2.2, '#7a6484', 3, 0.9)


foe('holofote', 2.1, wing_back=lambda t: door_(t, [(116, 68), (176, 16), (200, 72), (134, 98)], 3), body=hf_body, wing_front=lambda t: door_(t, [(72, 148), (104, 148), (124, 210), (66, 200)], 6))
faces('holofote', [(53.5, 102), (75, 102)], 9.6, ('frown', 64, 131, 19), iris='#e2472f', lid='#c98a1c')


def ms_body(t):
    B = [(110, 24), (148, 34), (172, 70), (178, 112), (162, 156), (134, 188), (110, 202), (86, 188), (58, 156), (42, 112), (48, 70), (72, 34)]
    t.nest(B, ['#a8701a', '#f2b92f', '#ffd865', '#ffe79a'], 3, (1, 0.94, 0.80, 0.52), (94, 88), 7)
    for s, c in ((-1, '#d8404f'), (1, '#4c6fc0')):                         # harlequin make-up
        x = 110 + s * 26
        t.sh([(x, 62), (x + 12, 92), (x, 126), (x - 12, 92)], c, 4, 1.4, shadow=0.2)
    for x, y in ((90, 48), (110, 58), (130, 48)):
        t.sh([(x, y - 7), (x + 6, y), (x, y + 7), (x - 6, y)], '#d8404f' if x == 110 else '#4c6fc0', 4, 1.2)
    t.ln([(118, 28), (112, 44), (122, 54), (114, 70), (119, 80)], 2.2, '#8a5a12', 3, 0.6, shadow=0.1)
    cheeks(t, [(66, 128), (154, 128)], '#f0885a', 9)
    t.el(110, 40, 10, 10, '#8f1f2a', 4, 4).el(108, 38, 6.4, 6.4, '#ff6a6a', 5, 1)


def ms_ear(t, seed):                                                       # tips of a jester's hat
    q = [(74, 90), (44, 88), (14, 64), (8, 76), (18, 104), (44, 122), (72, 122)]
    t.nest(q, ['#4a3285', '#8a6cc4', '#b49ae6'], seed, (1, 0.88, 0.60), (48, 100), 5)
    for x, y in ((56, 98), (38, 94), (46, 110)):
        t.sh([(x, y - 5), (x + 4, y), (x, y + 5), (x - 4, y)], '#ffd865', 4, 1)
    t.el(10, 68, 9, 9, '#a8701a', 4, 4).el(9, 66.5, 6.4, 6.4, '#ffd865', 5, 1).ln([(5, 70), (15, 70)], 2, '#7a4e10', 3, 0.5, shadow=0)


def laugh(t, mood):
    if mood == 'hurt':
        return face(t, 'hurt', [(82, 96), (138, 96)], 16, ('smile', 110, 144, 40))
    for x in (82, 138):
        t.ln(ring(x, 106, 17, 17, np.pi * 1.06, np.pi * 1.94, 24), 6.4, DARK, 4, 1.8, shadow=0.25)
        for a in (-2.5, -1.57, -0.64):
            t.ln([(x + np.cos(a) * 19, 106 + np.sin(a) * 19), (x + np.cos(a) * 26, 106 + np.sin(a) * 26)], 3, DARK, 4, 1, shadow=0.15)
    up, lo = ring(110, 116, 46, 26, 0.06 * np.pi, 0.94 * np.pi, 30), ring(110, 120, 44, 46, 0.06 * np.pi, 0.94 * np.pi, 30)
    t.sh(np.concatenate([up, lo[::-1]]), '#5a1420', 5, 2.4, shadow=0.3)
    for i in range(8):
        a, b = up[2 + i * 3], up[5 + i * 3]
        t.sh([a, b, b + [0, 9], a + [0, 9]], '#fffaf0', i, 1, shadow=0.15)
    t.sh(ring(110, 160, 16, 6), '#e0605a', 6, 0.9, shadow=0.1)


foe('mascara_riso', 2.0, wing_back=lambda t: ms_ear(t.flip(220), 4), body=ms_body, wing_front=lambda t: ms_ear(t, 7), face_neutral=lambda t: laugh(t, 'neutral'), face_hurt=lambda t: laugh(t, 'hurt'))

NIGHT = ['#1a1320', '#2e2338', '#43344f', '#5d4a6b']


def ec_body(t):
    for s in (-1, 1):
        t.sh([(162 + s * 8, 300), (162 + s * 36, 300), (162 + s * 38, 368), (162 + s * 4, 368)], NIGHT[0], 3, 6).sh([(162 + s * 14, 302), (162 + s * 26, 302), (162 + s * 26, 356), (162 + s * 14, 356)], NIGHT[2], 4, 1)
        t.el(162 + s * 22, 368, 21, 8, NIGHT[1], 4, 4)
    B = [(120, 160), (200, 160), (222, 200), (218, 260), (212, 308), (164, 316), (106, 308), (100, 260), (104, 200)]
    t.nest(B, [NIGHT[0], NIGHT[1], NIGHT[2]], 3, (1, 0.93, 0.62), (146, 220), 7)
    for x in (118, 140, 184, 204):
        t.ln([(x, 250), (x - 3, 306)], 3, NIGHT[0], 3, 1, shadow=0.2)
    t.sh([(94, 176), (128, 158), (162, 172), (200, 156), (236, 182), (214, 196), (162, 200), (112, 196)], '#6b2a4a', 5, 6, True).sh([(104, 178), (132, 166), (162, 178), (196, 166), (222, 182), (162, 190)], '#94406a', 6, 1.4, True)
    q = np.array([(118, 206), (186, 198), (190, 238), (124, 246)])
    t.sh(q, '#fff3d6', 5, 4).ln([(128, 222), (140, 216), (150, 226), (162, 216), (178, 222)], 4, '#c9352a', 4, 1.2, sm=True, shadow=0.1).el(152, 204, 4.4, 4.4, '#c9352a', 4, 2.4)


def ec_head(t):
    t.leaf([(150, 48), (156, 44), (164, 46)], [36, 46, 34], [-1.85, -1.35, -0.95], 17, [NIGHT[0], NIGHT[1], NIGHT[2]], 3, 0.45)
    t.nest([(152, 34), (194, 48), (214, 92), (208, 136), (178, 166), (150, 172), (120, 166), (92, 136), (88, 92), (108, 48)], NIGHT, 4, (1, 0.93, 0.74, 0.40), (128, 78), 7)
    t.sh([(98, 104), (150, 94), (204, 104), (200, 132), (150, 140), (102, 132)], NIGHT[0], 5, 1.4, True, shadow=0.2)


def ec_arm(t, w):
    if w:                                                                  # a stage hook in the shape of a pointer
        t.ln([(224, 286), (276, 234)], 12, '#6b4a6e', 4, 4).ln([(226, 282), (274, 234)], 4, '#a583aa', 5, 0.9, shadow=0.1)
        t.sh([(262, 226), (298, 210), (290, 252)], '#c9d2e0', 4, 4, edge=0.9)
    f = t if w else t.flip(324)
    taper(f, [(196, 178), (222, 214), (228, 254), (222, 284)], 44, 32, NIGHT[1], 3, 6, NIGHT[2])
    f.nest(ring(222, 284, 18, 17), [NIGHT[0], NIGHT[2]], 4, (1, 0.82), (218, 280), 5, False)


def slits(t, mood):
    if mood == 'hurt':
        return face(t, 'hurt', [(128, 117), (174, 117)], 13, None)
    for x, s in ((130, 1), (172, -1)):
        k = 9 if mood == 'angry' else 4.4
        c = '#ff5a4a' if mood == 'angry' else '#ffe9f4'
        t.sh([(x - 17, 117 - s * 5), (x, 113 - k * 0.6), (x + 17, 117 + s * 5), (x, 117 + k)], '#b52a5a' if mood == 'angry' else '#94406a', 4, 1.4, True, shadow=0.1)
        t.sh([(x - 13, 117 - s * 4), (x, 115 - k * 0.4), (x + 13, 117 + s * 4), (x, 117 + k * 0.6)], c, 5, 0.8, True, shadow=0, force=0.3)


foe('eco', 1.6, arm_l=lambda t: ec_arm(t, False), body=ec_body, head=ec_head, arm_r=lambda t: ec_arm(t, True), **{'face_' + m: (lambda t, m=m: slits(t, m)) for m in ('neutral', 'angry', 'hurt')})

PINE = ['#8a5a30', '#d9a565', '#f0c78c']


def joint(t, x, y, r=10):
    t.el(x, y, r, r, PINE[0], 4, 3.4).el(x - 1, y - 1, r * 0.74, r * 0.74, PINE[1], 5, 0.9).el(x, y, r * 0.24, r * 0.24, '#5a3512', 4, 0.6, shadow=0)


def ctr_body(t):
    t.sh([(56, 14), (264, 14), (264, 28), (56, 28)], PINE[0], 3, 5, grain='madeira').sh([(150, -4), (172, -4), (172, 44), (150, 44)], PINE[0], 4, 5, grain='madeira').sh([(60, 17), (260, 17), (260, 21), (60, 21)], PINE[1], 5, 0.8, grain='madeira', shadow=0.1)
    for a, b in (((62, 26), (78, 214)), ((258, 26), (250, 214)), ((150, 40), (150, 64)), ((172, 40), (172, 64))):
        t.ln([a, b], 1.9, '#e9dfc8', 3, 1)
    for x in (134, 188):
        t.sh([(x - 9, 326), (x + 9, 326), (x + 7, 400), (x - 7, 400)], PINE[1], 3, 5, grain='madeira', force=1.6)
        joint(t, x, 366, 9)
        t.sh([(x - 22 if x < 160 else x - 12, 398), (x + 12 if x < 160 else x + 22, 398), (x + 14 if x < 160 else x + 26, 414), (x - 26 if x < 160 else x - 14, 414)], '#2c2030', 4, 5, True)
    t.sh([(118, 184), (204, 184), (210, 240), (216, 336), (104, 336), (112, 240)], '#1f3f5e', 4, 7).sh([(124, 188), (198, 188), (203, 240), (208, 330), (112, 330), (118, 240)], '#356a94', 5, 1.6)
    t.sh([(138, 184), (182, 184), (160, 226)], '#fff6df', 5, 2.4).sh([(152, 190), (168, 190), (164, 222), (160, 232), (156, 222)], '#c9352a', 6, 2.4)
    t.sh([(110, 234), (210, 234), (211, 246), (109, 246)], '#c98a3c', 5, 3.4)
    for x in (130, 190):
        t.el(x, 240, 6, 6, '#ffd04a', 4, 2.4)
    for x, c in ((122, '#f2b92f'), (176, '#e8f1ff')):
        t.sh([(x, 262), (x + 30, 262), (x + 28, 300), (x + 2, 300)], '#2a5678', 6, 2).ln([(x + 2, 266), (x + 28, 266)], 1.6, '#8fb9d6', 3, 0.5, shadow=0)
    t.ln([(140, 250), (142, 268)], 5, '#c9352a', 3, 2)
    for x, c in ((186, '#d8483a'), (194, '#f2b92f')):                      # pencils in the pocket
        t.sh([(x - 3, 250), (x, 242), (x + 3, 250), (x + 3, 270), (x - 3, 270)], c, 3, 2)


def ctr_head(t):
    for a, b in (((106, 40), (124, 84)), ((216, 40), (198, 84))):
        t.ln([a, b], 1.9, '#e9dfc8', 3, 1)
    H_ = [(118, 84), (202, 84), (206, 140), (198, 182), (122, 182), (114, 140)]
    t.sh(H_, PINE[0], 4, 7, grain='madeira', force=1.6)
    t.sh((np.array(H_) - [160, 132]) * [0.93, 0.95] + [159, 132], PINE[1], 5, 1.4, grain='madeira', force=1.6).sh((np.array(H_) - [160, 120]) * [0.62, 0.58] + [150, 116], PINE[2], 6, 0.9, shadow=0.1, grain='madeira', force=1.6)
    t.sh([(136, 158), (184, 158), (180, 184), (140, 184)], PINE[2], 6, 3, grain='madeira')      # the jaw that opens
    t.ln([(140, 164), (180, 164)], 3, DARK, 4, 0.9, shadow=0)
    t.sh([(154, 140), (166, 140), (169, 154), (151, 154)], '#c97a4a', 5, 3, True)
    cheeks(t, [(126, 154), (194, 154)], '#e5673d', 6)
    t.sh([(98, 84), (222, 84), (222, 94), (98, 94)], '#241a2c', 5, 4).sh([(106, 86), (112, 62), (140, 48), (182, 48), (208, 62), (214, 86)], '#3b2c46', 6, 6, True).sh([(118, 78), (128, 60), (152, 52), (168, 54), (140, 66)], '#5d4a6b', 6, 1.2, True, shadow=0.1)
    t.el(160, 46, 6, 6, '#c9352a', 4, 3)


def ctr_arm(t, right):
    f = t if right else t.flip(322)
    if right:
        t.ln([(262, 28), (252, 216)], 1.9, '#e9dfc8', 3, 1)
    taper(f, [(208, 194), (224, 224)], 21, 18, PINE[1], 3, 5, PINE[2], sm=False, grain='madeira')
    taper(f, [(224, 224), (244, 252)], 18, 15, PINE[1], 4, 5, PINE[2], sm=False, grain='madeira')
    joint(f, 208, 192, 11)
    joint(f, 225, 224, 9)
    if right:
        t.ln([(246, 258), (290, 212)], 9, '#8a5a30', 4, 4, grain='madeira')
        t.sh([(276, 200), (300, 180), (322, 204), (298, 226)], '#5d6a80', 4, 6, edge=0.9).sh([(282, 200), (300, 186), (310, 197), (292, 212)], '#c9d2e0', 5, 1.2, edge=0.9)
    else:
        t.ln([(62, 28), (74, 216)], 1.9, '#e9dfc8', 3, 1)
        t.sh([(36, 244), (80, 244), (80, 318), (36, 318)], '#7c1524', 4, 6).sh([(40, 247), (77, 247), (77, 312), (40, 312)], '#d8404f', 5, 1.2)
        for y in (262, 274, 286):
            t.ln([(47, y), (70, y)], 3, '#ffd865', 3, 0.7, shadow=0.1)
    joint(f, 246, 258, 14)


foe('contrarregra', 1.6, arm_l=lambda t: ctr_arm(t, False), body=ctr_body, head=ctr_head, arm_r=lambda t: ctr_arm(t, True))
faces('contrarregra', [(139, 124), (181, 124)], 14.5, None, moods=('neutral', 'angry', 'hurt'), iris='#3f86c4', lid='#b57d42')


# ------------------------------------------------------------------ sea

def facets(t, tris, seed=3, th=1.4):
    for i, (q, c) in enumerate(tris):
        t.sh(q, c, seed + i, th, shadow=0.18, edge=0.9)


def pv_body(t):
    A, B_, C, D_, F_, G = (28, 111), (78, 80), (150, 84), (180, 110), (150, 140), (84, 142)
    t.sh([(174, 111), (212, 78), (204, 110), (212, 142)], '#a8341c', 3, 5).sh([(176, 110), (211, 80), (203, 109)], '#f7845a', 4, 1).sh([(176, 111), (203, 111), (211, 140)], '#e5563a', 5, 1)
    t.sh([(118, 140), (108, 168), (128, 142)], '#c9452a', 4, 3)
    t.sh([A, B_, C, D_, F_, G], '#173a7a', 3, 7)
    m = (104, 108)
    facets(t, [([A, B_, m], '#5fa0ea'), ([B_, C, m], '#8cc0f7'), ([C, D_, m], '#3f7fd6'), ([D_, F_, m], '#2459b0'), ([F_, G, m], '#2f6cc6'), ([G, A, m], '#1f4f9e')])
    t.sh([B_, (112, 58), C, (120, 86)], '#173a7a', 4, 3).sh([(82, 80), (112, 62), (118, 82)], '#6fb0f2', 5, 1)
    for i in range(4):
        t.ln([(116 + i * 13, 96 + i), (112 + i * 13, 122)], 1.8, '#bfe0ff', 3, 0.6, shadow=0.1)
    t.ln([(32, 113), (44, 119), (56, 119)], 2.4, DARK, 3, 0.8, shadow=0)


def pv_wing(t, P_, folds, k, seed):
    o, tip = np.array(P_[0], np.float32), [np.array(p, np.float32) for p in P_[1:]]
    t.sh(P_, tone('#2f6cc6', k), seed, 5)
    n = len(tip) - 1
    for i in range(n):
        m = tip[i] * 0.5 + tip[i + 1] * 0.5
        t.sh([o, tip[i], m], tone('#e3f1ff', k), seed + i, 1.6).sh([o, m, tip[i + 1]], tone('#8cc0f7', k), seed + i + 5, 1)


foe('peixe_voador', 2.3, wing_back=lambda t: pv_wing(t, [(116, 92), (146, 26), (162, 30), (174, 46), (162, 56), (182, 70), (152, 88), (132, 100)], 3, 0.92, 3), body=pv_body,
    wing_front=lambda t: pv_wing(t, [(110, 114), (92, 126), (66, 176), (82, 176), (96, 194), (106, 172), (124, 130)], 3, 1, 6))
faces('peixe_voador', [(63, 103)], 11.5, None, iris='#f0a92e', lid='#173a7a', look=20)


def av_body(t):
    for i, x in enumerate((46, 64, 82, 100, 118, 136, 154)):               # ribbons
        y = np.linspace(112, 224 + 10 * np.sin(i * 2.2), 9)
        C = np.stack([x + 6 * np.sin(y / 15 + i * 1.3) * np.linspace(0.3, 1, 9), y], 1)
        c, d = (('#f7a48c', '#ffd9c8'), ('#e0688f', '#fbb8cc'), ('#fff0e4', '#ffffff'))[i % 3]
        taper(t, C, 10, 5, c, i, 3, d)
        for j in (3, 5, 7):
            t.el(*C[j], 2.4, 2.4, '#fff8e8', 3, 1)
    B = np.concatenate([ring(100, 110, 78, 92, np.pi, 2 * np.pi, 40), [(178, 118), (22, 118)]])
    t.sh(B, '#a8342c', 3, 7)
    for k, c, dy in ((0.93, '#e5604c', 0), (0.76, '#f4836a', -3), (0.52, '#fba98e', -10)):
        t.sh((B - [100, 112]) * k + [100 - (0.93 - k) * 26, 112 + dy], c, 4, 1.8, shadow=0.25)
    for a in np.linspace(-1.05, 1.05, 7):                                  # embroidery
        p = np.array([100 + np.sin(a) * 58, 104 - np.cos(a) * 66])
        t.el(*p, 4, 4, '#ffd865', 3, 1.4).el(*p, 1.7, 1.7, '#c9352a', 4, 0.4, shadow=0)
    n = 9
    for i in range(n):                                                     # lace
        x = 24 + (i + 0.5) * 152 / n
        t.sh(ring(x, 113, 10, 14, 0, np.pi, 14), '#fff0e4', i, 3).el(x, 119, 2.6, 2.6, '#e0688f', 4, 0.8)
    t.sh([(20, 104), (180, 104), (182, 115), (18, 115)], '#ffd865', 5, 3)
    t.sh([(92, 22), (100, 0), (108, 22)], '#ffd865', 4, 3.4).el(100, 21, 8, 6, '#c98a1c', 4, 2.4)
    t.sh([(44, 78), (56, 50), (82, 32), (66, 52), (56, 76)], '#ffe0d2', 6, 0.8, True, shadow=0)


foe('agua_viva', 2.0, body=av_body)
faces('agua_viva', [(79, 76), (121, 76)], 13, ('smile', 100, 96, 22), iris='#7a4fc0', lid='#a8342c')


def gt_body(t):
    for s in (-1, 1):
        t.el(90 + s * 58, 207, 13, 8, '#0f1630', 3, 4).el(90 + s * 55, 205, 7, 4, '#34489a', 4, 0.8, shadow=0.1)
        t.ln([(90 + s * 62, 164), (90 + s * 80, 176), (90 + s * 80, 192)], 9, '#16204a', 4, 4, sm=True)
    B = [(90, 6), (104, 44), (136, 88), (160, 130), (160, 170), (132, 204), (90, 214), (48, 204), (20, 170), (20, 130), (44, 88), (76, 44)]
    q = spline(B)
    t.sh(q, '#0f1630', 4, 7)
    for k, c, dx, dy in ((0.93, '#1f2d66', 0, 2), (0.78, '#2f4390', -5, 2), (0.54, '#4560b8', -12, -2)):
        t.sh((q - [90, 130]) * k + [90 + dx, 130 + dy], c, 5, 1.8, shadow=0.25)
    t.sh([(56, 128), (54, 98), (68, 72), (82, 54), (72, 82), (66, 112)], '#b8cbff', 6, 1, True, shadow=0).el(58, 142, 4, 5, '#b8cbff', 6, 0.8, shadow=0)
    for x, y, r in ((132, 116, 6), (142, 138, 4), (122, 98, 3.4)):
        t.el(x, y, r, r, '#6d88dc', 4, 1).el(x - 1, y - 1.4, r * 0.4, r * 0.4, '#e3ebff', 4, 0.4, shadow=0)


foe('gota', 2.2, body=gt_body)
faces('gota', [(68, 150), (112, 150)], 14.5, ('smile', 90, 180, 26), iris='#5fb0f0', lid='#0f1630', mark='#f4f7ff')


def cm_body(t):
    t.sh([(118, 116), (138, 118), (166, 108), (158, 128), (174, 142), (150, 146), (140, 158), (122, 146)], '#a8341c', 3, 4).sh([(122, 122), (138, 124), (156, 116), (148, 130), (160, 140), (144, 140), (124, 142)], '#f7845a', 4, 1.2)
    P_ = [(100, 98), (112, 128), (120, 160), (118, 196), (116, 226), (132, 244), (152, 240)]
    accordion(t, P_, [54, 52, 44, 34, 26, 17, 8], ['#f7a48c', '#fff0e4', '#ef7d66', '#ffd0be'], 17, 3)
    for i, (x, h) in enumerate(((80, 26), (94, 32), (109, 30), (122, 20))):
        t.sh([(x - 8, 56), (x + (i - 1.5) * 5, 54 - h), (x + 9, 56)], '#a8341c', i, 3.4).sh([(x - 5, 56), (x + (i - 1.5) * 4.4, 58 - h), (x + 3, 56)], '#f7845a', i, 0.9, shadow=0.1)
    H_ = [(74, 60), (100, 48), (126, 58), (132, 84), (118, 108), (92, 114), (74, 104), (48, 112), (28, 112), (26, 98), (50, 92), (68, 84)]
    t.nest(H_, ['#b5523c', '#f7a48c', '#ffc9b6'], 4, (1, 0.92, 0.66), (94, 78), 6)
    for i in range(3):
        t.ln([(42 + i * 9, 96 - i), (44 + i * 9, 110 - i)], 2, '#d9705a', 3, 0.6, shadow=0.1)
    t.el(29, 104, 3, 5, '#6d2a20', 4, 1).leaf([(120, 74), (124, 82), (122, 92)], [22, 24, 20], [-0.5, 0.0, 0.5], 9, ['#f7845a', '#ffd0be'], 5, 0.4)


foe('cavalo_marinho', 2.1, body=cm_body)
faces('cavalo_marinho', [(97, 77)], 13, None, iris='#2f9a8c', lid='#b5523c', look=40)


def cn_body(t):
    o = np.array([110, 164], np.float32)
    n = 9
    A = np.linspace(-np.pi - 0.06, 0.06, n + 1)
    R = lambda a: 100 + 34 * np.sin(-a) ** 2
    f = lambda a, k=1.0: o + np.array([np.cos(a), np.sin(a)]) * R(a) * k * [0.98, 1]
    t.sh([f(a) for a in np.linspace(A[0], A[-1], 80)], '#a8763a', 3, 7)
    for i in range(n):                                                     # ribs of the shell
        a, b = A[i], A[i + 1]
        m = (a + b) / 2
        for k, c in ((1.0, ['#ffe9cf', '#ffd6c2'][i % 2]), (0.80, ['#fff6e6', '#ffe6d8'][i % 2]), (0.56, ['#fbd3c4', '#f7bfae'][i % 2])):
            arc = [f(x, k * (0.985 if j in (0, 8) else 1.035)) for j, x in enumerate(np.linspace(a + 0.012, b - 0.012, 9))]
            t.sh([o + (f(a) - o) * 0.10] + arc + [o + (f(b) - o) * 0.10], c, i, 2.4 if k == 1 else 1.2, shadow=0.35 if k == 1 else 0.15, edge=0.9)
    cheeks(t, [(66, 136), (154, 136)], '#f0885a', 7)
    t.sh([(8, 160), (212, 160), (198, 190), (150, 199), (70, 199), (22, 190)], '#a8341c', 4, 7, True).sh([(16, 163), (204, 163), (192, 184), (150, 192), (70, 192), (28, 184)], '#ef7d66', 5, 1.6, True)
    t.el(110, 172, 54, 12, '#0f1630', 5, 1.6).el(106, 170, 40, 7, '#2f4390', 6, 0.8, shadow=0.1).el(88, 168, 12, 2.6, '#b8cbff', 6, 0.5, shadow=0)
    for x in (30, 48, 172, 190):
        t.el(x, 180, 5, 4, '#ffd0be', 4, 1.6)
    t.ln([(150, 170), (178, 96)], 3.4, '#c9a877', 3, 2)
    t.leaf([(164, 134), (168, 122), (172, 110), (176, 100)], [34, 32, 28, 22], [-1.2, -1.2, -1.2, -1.2], 15, ['#dfe8f4', '#ffffff'], 4, 0.4)


foe('concha', 2.1, body=cn_body)
faces('concha', [(86, 116), (134, 116)], 15, ('frown', 110, 144, 26), iris='#7a4fc0', lid='#a8763a')

BLOT = ['#a8586a', '#f2a5a8', '#fbc9c6']


def mb_body(t):
    t.sh([(114, 322), (150, 322), (148, 392), (112, 392)], '#1f2f56', 3, 6).sh([(120, 324), (134, 324), (132, 380), (119, 380)], '#3a5490', 4, 1).sh([(100, 384), (150, 384), (150, 402), (96, 402)], '#2c2030', 4, 5, True)
    t.sh([(172, 322), (206, 322), (202, 356), (178, 356)], '#1f2f56', 3, 6).sh([(182, 354), (198, 354), (195, 402), (187, 402)], '#8a5a30', 4, 5, grain='madeira')
    B = [(108, 172), (212, 172), (230, 230), (236, 330), (160, 336), (84, 330), (92, 230)]
    t.sh(B, BLOT[0], 4, 7).sh((np.array(B) - [160, 250]) * [0.94, 0.96] + [160, 250], BLOT[1], 5, 1.6)
    t.sh([(146, 174), (174, 174), (178, 330), (142, 330)], '#fff3d6', 5, 2)
    r = np.random.default_rng(3)
    for x, y, a in ((116, 214, 15), (204, 200, 13), (112, 272, 12), (206, 262, 16), (124, 306, 8), (212, 312, 9)):
        q = np.stack([x + np.cos(u := np.linspace(0, 6.283, 14, endpoint=False)) * a * r.uniform(0.65, 1.15, 14), y + np.sin(u) * a * 0.8 * r.uniform(0.65, 1.15, 14)], 1)
        t.sh(q, '#2a3a78', 4, 1.4, True, shadow=0.2)
    for y in (198, 224, 250, 276):
        t.el(160, y, 5.4, 5.4, '#ffd04a', 4, 2.4)
    t.sh([(82, 290), (238, 290), (238, 308), (82, 308)], '#8f1f1a', 5, 4).sh([(142, 284), (178, 284), (178, 314), (142, 314)], '#c98a1c', 5, 4).sh([(149, 291), (171, 291), (171, 307), (149, 307)], '#5a1420', 5, 1)
    for s in (-1, 1):
        t.sh([(160 + s * 18, 170), (160 + s * 56, 170), (160 + s * 44, 206), (160 + s * 14, 226)], '#c9505c', 6, 4)
        t.sh([(160 + s * 44, 166), (160 + s * 74, 172), (160 + s * 72, 190), (160 + s * 42, 184)], '#ffd04a', 6, 4)


def mb_head(t):
    t.nest([(160, 66), (200, 76), (216, 112), (206, 150), (178, 172), (142, 172), (114, 150), (104, 112), (120, 76)], BLOT, 4, (1, 0.93, 0.64), (146, 102), 7)
    t.sh([(120, 140), (160, 152), (200, 140), (196, 168), (176, 186), (160, 190), (144, 186), (124, 168)], '#3b2c46', 5, 4, True).sh([(132, 154), (160, 162), (188, 154), (176, 176), (160, 180), (144, 176)], '#5d4a6b', 6, 1.2, True, shadow=0.1)
    t.sh([(80, 74), (160, 84), (240, 74), (206, 40), (160, 12), (114, 40)], '#a89a7a', 5, 7).sh([(90, 72), (160, 80), (230, 72), (200, 42), (160, 19), (120, 42)], '#fff6df', 6, 1.4).sh([(160, 20), (160, 79), (92, 72), (121, 43)], '#efe0b8', 6, 0.8, shadow=0.1)
    t.el(160, 50, 17, 16, '#1f2f56', 5, 2.4)
    for d in (-6, 6):
        t.el(160 + d, 47, 4.4, 5, '#fff6df', 5, 0.8)
    t.ln([(150, 60), (170, 60)], 3.4, '#fff6df', 4, 0.8)
    t.leaf([(212, 58), (216, 54)], [48, 40], [-0.9, -0.55], 15, ['#c9352a', '#e8604c'], 5, 0.4)


def patch(t, mood):
    t.ln([(104, 86), (216, 80)], 4, DARK, 3, 1.4)
    t.sh([(120, 88), (156, 86), (154, 108), (138, 118), (124, 108)], DARK, 4, 3.4, True).sh([(126, 91), (146, 90), (140, 98), (130, 100)], '#5d4a6b', 5, 0.8, True, shadow=0)
    face(t, mood, [(184, 106)], 15, ('zig' if mood == 'neutral' else 'teeth', 160, 141, 26), iris='#f0a92e', lid=BLOT[0], look=160)


def mb_arm(t, right):
    f = t if right else t.flip(320)
    if right:                                                              # a fountain-pen rapier
        t.ln([(236, 286), (298, 206)], 5.4, '#8f9db3', 4, 3, edge=0.9).sh([(290, 206), (306, 190), (302, 214)], '#ffd04a', 5, 3)
        t.ln(ring(238, 282, 15, 15, 2.6, 5.6, 20), 5, GOLD, 4, 3)
    taper(f, [(206, 184), (228, 220), (238, 262)], 40, 28, BLOT[0], 3, 6, BLOT[1])
    f.sh([(222, 254), (254, 248), (256, 266), (226, 272)], '#ffd04a', 5, 3.4)
    f.nest(ring(240, 282, 15, 14), [BLOT[0], BLOT[2]], 4, (1, 0.84), (236, 278), 4.4, False)
    if not right:
        for i in range(3):
            t.ln(ring(82, 296, 13, 19 - i * 4), 3.4, '#d9b978', i, 1.8)


foe('mata_borrao', 1.6, arm_l=lambda t: mb_arm(t, False), body=mb_body, head=mb_head, arm_r=lambda t: mb_arm(t, True), **{'face_' + m: (lambda t, m=m: patch(t, m)) for m in ('neutral', 'angry', 'hurt')})

OCTO = ['#3f2a7a', '#6b4fc0', '#9a80e4', '#c4b0f7']


def tentacle(t, P_, w, seed, flip=False):
    C = taper(t, P_, w, w * 0.34, OCTO[0], seed, 6)
    N_ = normals(C)
    W_ = np.linspace(w, w * 0.34, len(C))[:, None] / 2
    s = -1 if flip else 1
    t.sh(np.concatenate([C + N_ * W_ * 0.86, (C - N_ * W_ * 0.86)[::-1]]), OCTO[1], seed + 1, 1.4, shadow=0.15)
    t.sh(np.concatenate([C + s * N_ * W_ * 0.80, (C + s * N_ * W_ * 0.05)[::-1]]), '#f2b6d6', seed + 2, 1, shadow=0.15)
    for i in range(5, len(C) - 2, max(3, len(C) // 9)):
        t.el(*(C[i] + s * N_[i] * W_[i] * 0.42), W_[i, 0] * 0.30, W_[i, 0] * 0.30, '#fff0f8', i, 1.4)
    return C


def pl_body(t):
    for P_, w, s, f in (([(118, 256), (112, 300), (98, 340), (90, 372)], 44, 3, False), ([(222, 256), (232, 300), (244, 340), (254, 372)], 44, 6, True), ([(150, 262), (156, 306), (146, 344), (138, 376)], 44, 9, False), ([(192, 262), (196, 306), (208, 344), (218, 376)], 44, 12, True)):
        tentacle(t, P_, w, s, f)


def pl_head(t):
    H_ = [(170, 26), (222, 44), (258, 96), (266, 160), (250, 222), (214, 262), (170, 270), (126, 262), (90, 222), (74, 160), (82, 96), (118, 44)]
    t.nest(H_, OCTO, 4, (1, 0.94, 0.76, 0.44), (136, 96), 8)
    for x, y, r in ((222, 90, 12), (238, 124, 8), (210, 62, 7), (102, 206, 8), (236, 200, 9), (116, 230, 6)):
        t.el(x, y, r, r, '#f2b6d6', 4, 1.6).el(x - 1, y - 1, r * 0.55, r * 0.55, '#fbd9ea', 5, 0.7, shadow=0.1)
    cheeks(t, [(108, 206), (232, 206)], '#f08ab8', 10)
    t.sh([(126, 40), (140, 2), (160, 24), (170, -4), (182, 24), (202, 2), (214, 40)], '#c98a1c', 5, 6).sh([(132, 38), (142, 12), (160, 30), (170, 6), (181, 30), (198, 12), (208, 38)], '#ffd865', 6, 1.4)
    for x, c in ((142, '#d8404f'), (170, '#3f86c4'), (198, '#d8404f')):
        t.el(x, 33, 5, 5, c, 4, 1.8)


def pl_arm(t, right):
    f = t if right else t.flip(341)
    tentacle(f, [(222, 236), (258, 262), (282, 296), (288, 330)], 38, 4, True)
    f.sh([(266, 322), (308, 322), (304, 338), (270, 338)], '#8a5a30', 4, 5, grain='madeira').sh([(276, 300), (298, 300), (300, 324), (274, 324)], '#c98a4c', 5, 4, True, grain='madeira')
    f.sh([(262, 336), (312, 336), (312, 350), (262, 350)], '#d9a565', 5, 4, grain='madeira').sh([(264, 348), (310, 348), (310, 361), (264, 361)], '#c9352a' if right else '#2a3a78', 6, 3)


foe('polvo', 1.6, arm_l=lambda t: pl_arm(t, False), body=pl_body, head=pl_head, arm_r=lambda t: pl_arm(t, True))
faces('polvo', [(138, 164), (202, 164)], 23, ('smile', 170, 224, 34), moods=('neutral', 'angry', 'hurt'), iris='#f0a92e', lid=OCTO[0])


# ------------------------------------------------------------------ railway

STEEL = ['#4d586c', '#8f9db3', '#c3cddb', '#eef3f9']


def bi_body(t):
    x0, x1, y0, y1 = 36, 184, 68, 153
    R_ = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    e = []
    for y in np.linspace(y1, y0, 6)[:-1]:                                  # bites of the punch
        e += [(x0, y), *ring(x0, y - 8.5, 5.6, 5.6, np.pi / 2, -np.pi / 2, 10)]
    r = []
    for y in np.linspace(y0, y1, 9)[:-1]:
        r += [(x1, y), (x1 - 5, y + (y1 - y0) / 16)]
    q = np.array([(x0, y0)] + r + [(x1, y1)] + e, np.float32)
    t.sh(q, '#15606c', 3, 7).sh((q - [110, 110]) * [0.955, 0.93] + [110, 109], '#57bcc6', 4, 1.6)
    t.sh([(52, 78), (143, 78), (143, 144), (52, 144)], '#e8f7ee', 5, 1.4, shadow=0.2)
    for a, b in (((52, 78), (143, 78)), ((52, 144), (143, 144))):
        t.ln([a, b], 2.4, '#1f8391', 4, 0.8, shadow=0.1)
    for y in np.arange(74, 150, 8.6):
        t.ln([(150, y), (150, y + 4.6)], 2.6, '#0f4650', 3, 0.6, shadow=0.1)
    for y, w in ((86, 18), (98, 13), (112, 18), (124, 9), (136, 15)):
        t.ln([(158, y), (158 + w, y)], 3, '#0f4650', 3, 0.7, shadow=0.1)
    t.ln([(60, 140), (128, 140)], 2, '#1f8391', 3, 0.5, shadow=0)
    for i, w in enumerate((3, 1.6, 4, 1.6, 2.6, 1.6, 4, 2)):               # bar code
        t.ln([(62 + i * 6.4, 83), (62 + i * 6.4, 91)], w, '#2a3a4a', 3, 0.4, shadow=0, edge=0.1)
    t.star(133, 88, 7, '#e5673d', 5, 0.46, 1.4)
    t.el(133, 134, 6, 6, '#3f93a0', 4, 0.8, shadow=0).el(133, 134, 3.6, 3.6, '#e8f7ee', 4, 0.4, shadow=0)


def strip(t, P_, w, seed):                                                 # a roll of tickets
    P_ = np.array(P_, np.float32)
    d = (P_[1] - P_[0]) / np.linalg.norm(P_[1] - P_[0])
    n = np.array([-d[1], d[0]]) * w / 2
    L_ = np.linalg.norm(P_[1] - P_[0])
    t.sh([P_[0] + n, P_[0] - n, P_[1] - n + d * 6, P_[1] - d * 2, P_[1] + n + d * 6], '#15606c', seed, 5)
    m = int(L_ // 19)
    for i in range(m):
        a, b = P_[0] + d * (i * L_ / m + 1), P_[0] + d * ((i + 1) * L_ / m - 1)
        t.sh([a + n * 0.80, a - n * 0.80, b - n * 0.80, b + n * 0.80], ['#8fd8de', '#57bcc6'][i % 2], seed + i, 1.6, shadow=0.25)
        c = (a + b) / 2
        t.star(*c, 4.4, '#15606c', 5, 0.46, 0.7)


foe('bilhete', 2.3, wing_back=lambda t: strip(t, [(144, 92), (190, 46)], 25, 3), body=bi_body, wing_front=lambda t: strip(t, [(82, 146), (50, 194)], 26, 6))
faces('bilhete', [(82, 107), (114, 107)], 12, ('zig', 98, 129, 21), iris='#e2472f', lid='#1f8391')


def spark(cx, cy, R, r_, n, rot=0.0, jag=None):
    a = np.arange(2 * n) * np.pi / n - np.pi / 2 + rot
    k = np.where(np.arange(2 * n) % 2 == 0, R, r_).astype(np.float32)
    if jag is not None:
        k[::2] *= np.resize(jag, n)
    return np.stack([cx + np.cos(a) * k, cy + np.sin(a) * k], 1)


def fs_body(t):
    for k, c, th, j in ((1.0, '#1c5a8c', 7, 0), (0.88, '#3fb0d8', 1.6, 0), (0.70, '#a6ecf7', 2.4, 0)):
        t.sh(spark(100, 100, 84 * k, 36 * k, 8, 0, (1, 0.62, 0.86, 0.62)), c, 3, th)
    t.sh(spark(100, 100, 56, 28, 8, np.pi / 8, (0.8, 1)), '#ffd04a', 4, 2.4).nest(ring(100, 102, 31, 30), ['#ffe27a', '#fff6cc', '#fffdf2'], 4, (1, 0.86, 0.60), (94, 94), 2.4, False)
    for x, y in ((66, 44), (138, 48), (60, 152), (142, 150)):
        t.sh(spark(x, y, 8, 3, 4), '#fff6cc', 4, 1.4)


def bolt(t, P_, c, seed):
    q = np.array(P_, np.float32)
    m = q.mean(0)
    t.sh(q, c[0], seed, 5).sh((q - m) * [0.80, 0.70] + m, c[1], seed + 1, 1.4).sh((q - m) * [0.56, 0.34] + m - [0, 2], c[2], seed + 2, 0.9, shadow=0.1)


BOLT = [(68, 92), (38, 78), (42, 90), (0, 88), (32, 104), (26, 112), (66, 112)]

foe('faisca_trilho', 2.3, wing_back=lambda t: bolt(t.flip(200), BOLT, ('#a8701a', '#f7b733', '#ffe27a'), 4), body=fs_body, wing_front=lambda t: bolt(t, BOLT, ('#c98a1c', '#ffd04a', '#fff3b8'), 7))
faces('faisca_trilho', [(87, 97), (113, 97)], 10.4, ('smile', 100, 115, 18), iris='#2f8fd0', lid='#e0a02a')


def pf_body(t):
    S_ = [(62, 108), (118, 108), (118, 196), (92, 238), (88, 238), (62, 196)]
    t.sh(S_, STEEL[0], 3, 7, edge=0.9).sh([(66, 110), (112, 110), (110, 194), (89, 228), (68, 194)], STEEL[1], 4, 1.4, edge=0.9).sh([(68, 110), (86, 110), (86, 216), (70, 192)], STEEL[2], 5, 0.9, shadow=0.1)
    for i in range(6):                                                     # thread
        y, k = 120 + i * 15, 1 if i < 5 else 0.72
        x0, x1 = 90 - 37 * k, 90 + 37 * k
        t.sh([(x0, y + 3), (x0 + 3, y - 3), (x1 - 3, y + 8), (x1, y + 14), (x1 - 4, y + 16), (x0 + 4, y + 7)], STEEL[0], i, 3.4, shadow=0.5, edge=0.9)
        t.sh([(x0 + 3, y + 2), (x0 + 5, y - 1), (x1 - 5, y + 9), (x1 - 4, y + 12)], STEEL[3], i, 0.9, shadow=0.1, edge=0.3)
    H_ = [(58, 34), (122, 34), (156, 64), (156, 114), (24, 114), (24, 64)]
    t.sh(H_, STEEL[0], 4, 7, edge=0.9)
    t.sh([(61, 38), (119, 38), (149, 64), (31, 64)], STEEL[3], 5, 1.4, edge=0.9)
    for (a, b), c in zip(((28, 58), (59, 121), (122, 152)), (STEEL[2], '#dbe3ee', STEEL[1])):
        t.sh([(a, 66), (b, 66), (b, 110), (a, 110)], c, 6, 1.2, edge=0.9)
    t.sh([(66, 46), (114, 46), (117, 56), (63, 56)], '#2c3444', 5, 1.4, shadow=0.1).ln([(66, 55), (114, 55)], 1.6, '#ffffff', 4, 0.4, shadow=0)
    r = np.random.default_rng(3)
    for x, y, a in ((36, 104, 7), (146, 72, 5), (104, 180, 5), (74, 150, 4)):  # rust
        q = np.stack([x + np.cos(u := np.linspace(0, 6.283, 12, endpoint=False)) * a * r.uniform(0.6, 1.2, 12), y + np.sin(u) * a * 0.7 * r.uniform(0.6, 1.2, 12)], 1)
        t.sh(q, '#c9703a', 4, 0.8, True, shadow=0.1)


foe('parafuso', 2.2, body=pf_body)
faces('parafuso', [(68, 84), (112, 84)], 13, ('line', 90, 106, 20), iris='#e0912a', lid=STEEL[0])


def cv2_body(t):
    for x, s in ((88, 1), (124, -1)):                                      # smoke cut from paper
        C = [(x, 40), (x + s * 7, 28), (x - s * 5, 16), (x + s * 5, 2)]
        t.ln(C, 9, '#6d7486', 3, 3, sm=True).ln(C, 4.4, '#b8bfcd', 4, 0.8, sm=True, shadow=0.1)
    P_ = [(100, 34), (134, 44), (158, 62), (184, 106), (178, 146), (168, 172), (100, 178), (32, 172), (20, 142), (16, 108), (46, 62), (70, 44)]
    q = np.array(P_, np.float32)
    t.sh(q, '#12141c', 3, 8)
    I = [(74, 84), (128, 80), (52, 116), (102, 118), (150, 118), (70, 150), (132, 152)]
    pts = np.concatenate([(q - [100, 108]) * 0.94 + [100, 107], I])
    sub = cv2.Subdiv2D((-400, -400, 1200, 1200))
    for p in pts:
        sub.insert((float(p[0]), float(p[1])))
    r = np.random.default_rng(5)
    for tr in sub.getTriangleList():
        v = tr.reshape(3, 2)
        if (np.abs(v) > 500).any() or cv2.pointPolygonTest(q.reshape(-1, 1, 2), tuple(map(float, v.mean(0))), False) < 0:
            continue
        c = v.mean(0)
        k = float(np.clip(0.55 - (c - [92, 92]) @ [0.45, 0.89] / 170 + r.uniform(-0.16, 0.16), 0, 1))
        t.sh((v - c) * 0.985 + c, tone('#4a5066', 0.52 + k * 0.95), int(c[0]), 1.1, shadow=0.2, edge=0.9)
    for C in ([(36, 118), (50, 126), (46, 140), (62, 150), (60, 164)], [(164, 112), (152, 126), (158, 142), (142, 152), (146, 168)], [(98, 40), (104, 54), (96, 62), (104, 72)]):
        t.ln(C, 7, '#7c1d10', 4, 0.9, shadow=0.1).ln(C, 4.4, '#ff7a2a', 5, 0.6, shadow=0, edge=0.1).ln(C, 1.8, '#ffe27a', 5, 0.4, shadow=0, edge=0)
    for x, y in ((28, 176), (170, 178), (14, 170)):
        t.sh([(x - 7, y + 4), (x - 4, y - 5), (x + 5, y - 6), (x + 8, y + 3)], '#343848', 4, 2.4, edge=0.9)


foe('carvao', 2.3, body=cv2_body)
faces('carvao', [(76, 108), (124, 108)], 16, ('frown', 100, 138, 28), iris='#ff5a1f', white='#ffdf8a', lid='#12141c', mark='#ff9a3c')


def ls_body(t):
    for s in (-1, 1):
        t.ln([(90 + s * 28, 206), (90 + s * 40, 252)], 8, '#2c3444', 3, 3.4).el(90 + s * 41, 253, 9, 5, '#2c3444', 4, 2.4)
    t.ln(ring(90, 40, 31, 30, np.pi, 2 * np.pi, 30), 9, '#4a2e1a', 3, 4).ln(ring(90, 40, 31, 30, np.pi, 2 * np.pi, 30), 4.4, '#a8683c', 4, 0.9)
    t.sh([(46, 66), (134, 66), (134, 184), (46, 184)], '#7c1d16', 4, 5)
    q = np.array([(52, 72), (128, 72), (128, 180), (52, 180)], np.float32)
    t.nest(q, ['#2f9a8c', '#5fd0b8', '#a6f0dc'], 5, (1, 0.84, 0.60), (90, 122), 1.4, False)
    t.nest(ring(90, 128, 33, 42), ['#c4f7e6', '#effff8'], 6, (1, 0.76), (86, 122), 1, False, shadow=0.1)
    for x in (52, 128):
        t.ln([(x, 68), (x, 184)], 5, STEEL[0], 4, 2.4, edge=0.9)
    C = np.array([(34, 38), (146, 38), (130, 72), (50, 72)], np.float32)
    t.sh(C, STEEL[0], 4, 7, edge=0.9).sh([(40, 41), (140, 41), (127, 68), (53, 68)], STEEL[1], 5, 1.4, edge=0.9).sh([(42, 42), (92, 42), (88, 60), (52, 62)], STEEL[2], 6, 0.9, shadow=0.1)
    for i in range(5):
        t.el(48 + i * 21, 54, 3, 3, '#2c3444', 3, 1)
    B = np.array([(44, 178), (136, 178), (156, 214), (24, 214)], np.float32)
    t.sh(B, STEEL[0], 4, 7, edge=0.9).sh([(48, 181), (132, 181), (148, 210), (32, 210)], STEEL[1], 5, 1.4, edge=0.9).sh([(50, 182), (96, 182), (90, 200), (42, 200)], STEEL[2], 6, 0.9, shadow=0.1)
    t.sh([(30, 200), (150, 200), (154, 209), (26, 209)], '#c9352a', 5, 1.6)
    t.ln([(134, 100), (148, 100), (148, 148), (134, 148)], 4, '#c98a1c', 3, 2)      # the lever that changes the colour
    t.el(148, 124, 8, 8, '#8f1f1a', 4, 3).el(147, 123, 5.4, 5.4, '#e5483a', 5, 0.8)


foe('lanterna_sinal', 2.1, body=ls_body)
faces('lanterna_sinal', [(74, 116), (106, 116)], 12.5, ('frown', 90, 146, 24), iris='#2f8f6c', lid='#1f7a68')

BOX = ['#8a5a2c', '#c98f54', '#e0ad72', '#f2cd98']


def corrug(t, a, b, seed=3):
    """The wavy core of cardboard, seen on a cut edge."""
    a, b = np.array(a, np.float32), np.array(b, np.float32)
    d = b - a
    n = np.array([-d[1], d[0]]) / np.linalg.norm(d)
    m = int(np.linalg.norm(d) // 5)
    t.ln([a + d * i / m + n * (2.2 if i % 2 else -2.2) for i in range(m + 1)], 1.6, BOX[0], seed, 0.5, shadow=0.1, edge=0.2)


def fc_body(t):
    for x in (108, 164):
        t.sh([(x, 316), (x + 32, 316), (x + 34, 384), (x - 2, 384)], '#26304a', 3, 6).sh([(x + 4, 318), (x + 17, 318), (x + 16, 376), (x + 3, 376)], '#46557c', 4, 1).sh([(x - 8 if x < 130 else x - 2, 380), (x + 34, 380), (x + (36 if x < 130 else 44), 397), (x - 12 if x < 130 else x - 4, 397)], '#1a1a26', 4, 5, True)
    B = np.array([(92, 164), (224, 164), (232, 330), (86, 330)], np.float32)
    t.sh([(222, 166), (240, 152), (247, 312), (230, 330)], BOX[0], 3, 5).sh(B, BOX[0], 4, 7).sh([(96, 168), (220, 168), (227, 326), (91, 326)], BOX[1], 5, 1.6)
    t.sh([(100, 172), (156, 172), (152, 320), (96, 320)], BOX[2], 6, 1, shadow=0.15)
    t.sh([(148, 166), (170, 166), (171, 328), (147, 328)], '#d9c49a', 6, 1.4, shadow=0.2)                  # packing tape
    for y in (186, 236, 286):
        t.ln([(150, y), (168, y - 6)], 1.4, '#f2e4c0', 3, 0.4, shadow=0, edge=0.1)
    corrug(t, (92, 325), (226, 325))
    t.sh([(96, 168), (148, 168), (132, 208), (104, 196)], '#b57d42', 5, 4).sh([(220, 168), (170, 168), (188, 208), (214, 196)], '#b57d42', 5, 4)      # flaps as lapels
    t.sh([(146, 170), (174, 170), (168, 188), (178, 236), (160, 254), (142, 236), (152, 188)], '#26406a', 6, 3.4).sh([(151, 173), (165, 173), (162, 186), (156, 186)], '#4a6fae', 6, 1).sh([(153, 192), (161, 190), (166, 232), (159, 242), (150, 232)], '#3a5c98', 6, 1)
    for i, y in enumerate((206, 222)):
        t.ln([(147, y + 6), (173, y - 4)], 3, '#ffd04a', 4, 0.8)
    t.nest(ring(118, 262, 25, 18, 0, 2 * np.pi, 40), ['#c9352a'], 4, (1,), None, 0.8, False, shadow=0).el(118, 262, 20, 13.5, BOX[2], 4, 0.6, shadow=0).ln([(104, 266), (132, 258)], 4, '#c9352a', 4, 0.6, shadow=0)
    t.sh([(186, 214), (214, 214), (214, 232), (186, 232)], '#fff6df', 5, 2.4).ln([(190, 220), (210, 220)], 2, '#26406a', 4, 0.5, shadow=0).ln([(190, 226), (204, 226)], 2, '#26406a', 4, 0.5, shadow=0)
    for i, x in enumerate((186, 202)):                                     # this side up
        t.sh([(x + 5, 262), (x + 12, 272), (x + 8, 272), (x + 8, 292), (x + 2, 292), (x + 2, 272), (x - 2, 272)], '#7a4e24', 4, 0.8, shadow=0.1)


def fc_head(t):
    H_ = [(104, 64), (210, 64), (214, 166), (100, 166)]
    t.sh([(208, 66), (222, 58), (226, 152), (213, 166)], BOX[0], 3, 4).sh(H_, BOX[0], 4, 7).sh([(108, 68), (206, 68), (209, 162), (105, 162)], BOX[1], 5, 1.6).sh([(110, 90), (160, 90), (158, 158), (109, 158)], BOX[2], 6, 1, shadow=0.12)
    corrug(t, (106, 160), (208, 160))
    t.sh([(150, 122), (166, 122), (172, 138), (146, 138)], '#b57d42', 5, 3, True)
    t.sh([(118, 143), (158, 137), (200, 143), (192, 155), (174, 149), (158, 147), (142, 149), (126, 155)], '#5a3a1c', 5, 3.4, True).sh([(126, 144), (152, 141), (140, 147)], '#8a5a30', 6, 0.8, True, shadow=0)
    t.sh([(88, 70), (226, 70), (240, 86), (76, 86)], '#12182a', 5, 6, True).sh([(92, 73), (160, 71), (150, 79), (90, 81)], '#3a466c', 6, 1, True, shadow=0.1)
    t.sh([(94, 72), (86, 48), (118, 32), (196, 32), (228, 48), (220, 72)], '#1c2744', 6, 6, True).sh([(100, 58), (112, 42), (150, 36), (168, 37), (130, 50)], '#3f4e7c', 6, 1.2, True, shadow=0.1)
    t.sh([(96, 62), (218, 62), (218, 72), (96, 72)], '#c9352a', 6, 2.4)
    t.sh([(138, 40), (176, 40), (174, 58), (157, 64), (140, 58)], '#ffd04a', 6, 3).star(157, 50, 7, '#c9352a', 5, 0.46, 1)


def fc_arm(t, right):
    if right:
        t.sh([(238, 284), (266, 218), (282, 226), (250, 290)], STEEL[0], 4, 5, edge=0.9).sh([(243, 280), (268, 225), (274, 228), (248, 284)], STEEL[3], 5, 1, edge=0.9)
        t.sh([(242, 288), (292, 238), (302, 252), (250, 298)], STEEL[0], 5, 5, edge=0.9).sh([(248, 286), (290, 245), (295, 251), (252, 291)], STEEL[2], 6, 1, edge=0.9)
        t.el(270, 238, 4.4, 4.4, '#2c3444', 4, 1)
        taper(t, [(203, 184), (222, 216), (232, 254), (236, 276)], 34, 26, BOX[0], 3, 6, BOX[2])
        t.sh([(218, 252), (246, 246), (249, 260), (222, 266)], '#fff6df', 5, 3)
        t.nest(ring(240, 280, 15, 14), [BOX[0], BOX[2]], 4, (1, 0.82), (236, 276), 4.4, False).el(250, 284, 7, 7, '#c9352a', 5, 2.4)
    else:
        t.sh([(46, 268), (92, 262), (104, 334), (58, 344)], '#c9352a', 4, 5).sh([(49, 274), (91, 268), (101, 330), (60, 339)], '#fff6df', 5, 1.4)
        for i in range(4):
            t.ln([(56 + i * 2, 288 + i * 12), (90 + i * 2, 283 + i * 12)], 2.2, ['#c9352a', '#8d7a62'][min(1, i)], 3, 0.5, shadow=0, edge=0.1)
        taper(t, [(104, 184), (88, 212), (80, 246), (82, 272)], 34, 26, BOX[0], 3, 6, BOX[2])
        t.sh([(66, 250), (96, 250), (96, 264), (66, 264)], '#fff6df', 5, 3)
        t.nest(ring(82, 278, 15, 14), [BOX[0], BOX[2]], 4, (1, 0.82), (78, 274), 4.4, False)


foe('fiscal', 1.7, body=fc_body, arm_l=lambda t: fc_arm(t, False), head=fc_head, arm_r=lambda t: fc_arm(t, True))
faces('fiscal', [(135, 108), (181, 108)], 15, None, moods=('neutral', 'angry', 'hurt'), iris='#3f86c4', lid=BOX[0])


def cf2_body(t):
    for x in (96, 224):
        t.sh([(x - 15, 336), (x + 15, 336), (x + 18, 362), (x - 18, 362)], STEEL[0], 3, 5, edge=0.9).sh([(x - 21, 358), (x + 21, 358), (x + 21, 372), (x - 21, 372)], '#c98a1c', 4, 4)
    q = np.array([(60, 80), (260, 80), (264, 84), (264, 338), (260, 342), (60, 342), (56, 338), (56, 84)], np.float32)
    t.sh(q, STEEL[0], 4, 9, edge=0.9).sh((q - [160, 211]) * 0.95 + [160, 210], STEEL[1], 5, 1.6, edge=0.9).sh([(66, 90), (74, 88), (74, 332), (66, 330)], STEEL[3], 5, 0.8, shadow=0.1)
    t.sh([(76, 98), (244, 98), (244, 324), (76, 324)], '#12141c', 5, 2, shadow=0.1).sh([(82, 104), (238, 104), (238, 318), (82, 318)], '#23283a', 6, 1.2, shadow=0.1)
    t.sh([(86, 108), (234, 108), (222, 122), (98, 122)], '#343c56', 6, 0.8, shadow=0.1).sh([(86, 108), (98, 122), (98, 306), (86, 316)], '#2c3348', 6, 0.8, shadow=0.1)
    r = np.random.default_rng(4)
    G_ = sorted([(x + r.uniform(-4, 4), y) for y, n in ((262, 3), (276, 5), (290, 7), (304, 9)) for x in np.linspace(160 - n * 8, 160 + n * 8, n)], key=lambda p: p[1])
    for i, (x, y) in enumerate(G_):                                        # treasure
        t.el(x, y, 13, 8.6, '#8a5a12', i, 3).el(x - 0.6, y - 1.4, 10.4, 6.2, ['#ffd04a', '#f7b733', '#ffe27a'][i % 3], i, 1).el(x - 0.6, y - 1.4, 5, 2.9, '#c98a1c', i, 0.5, shadow=0)
    for x, y, c in ((122, 284, '#d8404f'), (204, 292, '#3f86c4'), (166, 252, '#54c9b4')):
        t.sh([(x, y - 9), (x + 9, y), (x, y + 9), (x - 9, y)], tone(c, 0.7), 4, 3).sh([(x, y - 6), (x + 6, y), (x, y + 6), (x - 6, y)], c, 5, 0.9)
    for x, y in ((67, 91), (253, 91), (67, 331), (253, 331)):
        t.el(x, y, 5, 5, STEEL[0], 4, 2).el(x - 0.6, y - 0.8, 3, 3, STEEL[3], 4, 0.5)


def cf2_armor(t):
    q = np.array([(74, 92), (246, 92), (250, 96), (250, 324), (246, 328), (74, 328), (70, 324), (70, 96)], np.float32)
    t.sh(q, STEEL[0], 4, 9, edge=0.9).sh((q - [160, 210]) * 0.95 + [160, 209], STEEL[2], 5, 1.6, edge=0.9)
    t.sh([(84, 106), (236, 106), (236, 314), (84, 314)], STEEL[1], 5, 1.4, edge=0.9).sh([(90, 112), (230, 112), (230, 308), (90, 308)], '#dbe3ee', 6, 1.2, edge=0.9)
    t.sh([(92, 114), (150, 114), (104, 306), (92, 306)], '#f4f8fc', 6, 0.7, shadow=0.1)
    for y in (124, 296):
        t.ln([(104, y), (216, y)], 4, STEEL[1], 4, 1.2)
    t.nest(ring(160, 208, 54, 54), ['#8a5a12', '#f2b92f', '#ffd865'], 5, (1, 0.90, 0.80), (152, 198), 6, False).nest(ring(160, 208, 40, 40), ['#0f615e', '#2f9a8c', '#5fd0b8'], 6, (1, 0.92, 0.60), (152, 198), 2, False)
    for i in range(12):
        a = i * np.pi / 6
        d = np.array([np.cos(a), np.sin(a)])
        t.ln([np.array([160, 208]) + d * 28, np.array([160, 208]) + d * (36 if i % 3 else 38)], 2 if i % 3 else 4, '#fff6df', 3, 0.7, shadow=0.1)
    for a in (0.5, 0.5 + 2.094, 0.5 + 4.188):
        d = np.array([np.cos(a), np.sin(a)])
        t.ln([(160, 208), np.array([160, 208]) + d * 24], 7, '#8a5a12', 4, 3).el(*(np.array([160, 208]) + d * 24), 6, 6, '#ffd04a', 5, 2)
    t.el(160, 208, 9, 9, '#ffd04a', 5, 2.4).el(158, 206, 4, 4, '#fff3b8', 5, 0.6, shadow=0)
    t.sh([(216, 170), (234, 170), (234, 246), (216, 246)], STEEL[0], 5, 5, edge=0.9).sh([(219, 173), (227, 173), (227, 243), (219, 243)], STEEL[3], 6, 1)
    for x, y in ((82, 104), (238, 104), (82, 316), (238, 316)):
        t.el(x, y, 5, 5, '#c98a1c', 4, 2.4)


def cf2_arm(t):
    accordion(t, [(74, 208), (44, 214), (34, 240), (42, 266)], [34, 32, 30, 28], [STEEL[1], STEEL[2]], 7, 3)
    t.sh([(18, 254), (72, 254), (80, 268), (76, 290), (54, 296), (52, 284), (42, 284), (38, 296), (16, 290), (12, 268)], '#8a5a12', 4, 5).sh([(22, 257), (68, 257), (75, 268), (72, 285), (57, 290), (54, 279), (39, 279), (35, 290), (20, 285), (17, 268)], '#f2b92f', 5, 1.2)


foe('cofre', 1.7, body=cf2_body, arm_l=cf2_arm, armor=cf2_armor, arm_r=lambda t: cf2_arm(t.flip(320)),
    head=lambda t: t.ln(ring(160, 74, 28, 26, np.pi, 2 * np.pi, 24), 11, STEEL[0], 3, 4, edge=0.9).ln(ring(160, 74, 28, 26, np.pi, 2 * np.pi, 24), 5, STEEL[2], 4, 1, shadow=0.1).sh([(112, 70), (208, 70), (204, 92), (116, 92)], '#8a5a12', 4, 5).sh([(116, 73), (204, 73), (201, 87), (119, 87)], '#f2b92f', 5, 1.2).star(160, 80, 6, '#fff6df', 5, 0.46, 1))


def bite(t, mood):
    face(t, mood, [(126, 160), (194, 160)], 21, None, iris='#f0a92e', lid=STEEL[0], mark='#f4f7ff')
    if mood == 'hurt':
        t.el(160, 222, 15, 17, '#5a1420', 5, 1.4).el(160, 229, 9, 7, '#e0605a', 5, 0.6, shadow=0)
        return
    n = 7
    for i in range(n):                                                     # teeth of coins
        x = 160 + (i - (n - 1) / 2) * 19
        for y, k in ((208 + 2.4 * abs(i - 3), 1), (232 - 2.0 * abs(i - 3), 0.94)):
            t.el(x, y, 9.4, 11, '#8a5a12', i, 2.4).el(x - 0.6, y - 0.8, 7, 8.4, tone('#ffd865', k), i, 0.8)


for m_ in ('neutral', 'angry', 'hurt'):
    E['cofre'][1]['face_' + m_] = lambda t, m=m_: bite(t, m)


# ------------------------------------------------------------------ mirrors and snow

GLASS = ['#3f5f8c', '#9cc0dc', '#cfe6f2', '#f4fbff']


def shard(t, P_, seed=3, gold=(), cuts=()):
    q = np.array(P_, np.float32)
    c = q.mean(0)
    t.sh(q, GLASS[0], seed, 7, edge=0.9).sh((q - c) * 0.93 + c, GLASS[1], seed + 1, 1.4, edge=0.9)
    for tri, k in cuts:                                                    # planes that reflect different things
        t.sh(tri, k, seed + 2, 0.9, shadow=0.12, edge=0.5)
    for a, b in gold:                                                      # what is left of the frame
        a, b = np.array(a, np.float32), np.array(b, np.float32)
        d = (b - a) / np.linalg.norm(b - a)
        n = np.array([-d[1], d[0]])
        t.sh([a - n * 7, b - n * 7, b + n * 7 - d * 5, b + n * 2, a + n * 7 + d * 4], '#8a5a12', 4, 4).sh([a - n * 4 + d * 3, b - n * 4 - d * 3, b + n * 3 - d * 5, a + n * 3 + d * 5], '#f2b92f', 5, 1)
        for u in np.linspace(0.18, 0.82, max(2, int(np.linalg.norm(b - a) // 17))):
            t.el(*(a + (b - a) * u), 3, 3, '#ffe79a', 5, 1)


def cc_body(t):
    P_ = [(50, 38), (112, 48), (158, 58), (174, 140), (128, 174), (90, 204), (54, 164), (28, 130)]
    shard(t, P_, 3, [((44, 40), (164, 60)), ((26, 132), (50, 36))],
          [([(60, 52), (108, 58), (60, 126), (42, 126)], GLASS[2]), ([(108, 58), (124, 61), (74, 150), (60, 126)], GLASS[3]), ([(150, 70), (164, 136), (126, 166), (138, 110)], '#7fa8cc'), ([(126, 166), (92, 192), (74, 164), (104, 152)], GLASS[2])])
    t.sh([(120, 178), (112, 160), (120, 148), (112, 140), (124, 150), (118, 160), (128, 170)], GLASS[0], 4, 0.6, shadow=0)


foe('caco', 2.2, wing_back=lambda t: shard(t, [(116, 60), (172, 34), (174, 56), (160, 72), (166, 96)], 4, (), [([(124, 62), (164, 42), (158, 66)], GLASS[3])]), body=cc_body,
    wing_front=lambda t: shard(t, [(62, 144), (76, 178), (52, 184), (44, 194), (16, 192), (34, 168)], 5, (), [([(60, 154), (66, 174), (34, 184)], GLASS[3])]))
faces('caco', [(80, 104), (124, 104)], 15, ('frown', 102, 136, 25), iris='#7a4fc0', lid=GLASS[0])

SNOW = ['#8fb4d4', '#dcecf7', '#f3faff', '#ffffff']


def fl_body(t):
    o = np.array([110, 110], np.float32)
    for i in range(6):
        a = np.pi / 2 + i * np.pi / 3
        d, n = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
        t.ln([o + d * 34, o + d * 97], 13, '#3f7fb0', i, 5).ln([o + d * 34, o + d * 95], 7.4, '#9fd4ee', i, 1)
        for r_, l in ((62, 21), (80, 14)):
            for s in (-1, 1):
                q = [o + d * r_, o + d * (r_ + l * 0.62) + n * s * l]
                t.ln(q, 9, '#3f7fb0', i, 3.4).ln(q, 4.6, '#cdeefb', i, 0.9)
        p = o + d * 98
        t.sh([p + d * 13, p + n * 9, p - d * 11, p - n * 9], '#3f7fb0', i, 4).sh([p + d * 9, p + n * 6, p - d * 7, p - n * 6], '#ffffff', i, 1)
    t.sh(spark(110, 110, 56, 46, 12), '#3f7fb0', 4, 6).sh(spark(110, 110, 52, 43, 12), '#cdeefb', 5, 1.4)
    t.nest(ring(110, 110, 42, 42), ['#8fc4e4', '#eaf7fe', '#ffffff'], 6, (1, 0.93, 0.66), (102, 100), 3, False)
    cheeks(t, [(80, 122), (140, 122)], '#f2a0b8', 5)


def dart(t, seed):                                                         # icicles it throws
    for P_ in ([(74, 138), (44, 130), (20, 178), (58, 164)], [(60, 126), (30, 124), (34, 150)]):
        q = np.array(P_, np.float32)
        c = q.mean(0)
        t.sh(q, '#3f7fb0', seed, 5, edge=0.9).sh((q - c) * 0.78 + c, '#9fd4ee', seed + 1, 1.2).sh((q - c) * [0.44, 0.60] + c - [2, 2], '#ffffff', seed + 2, 0.7, shadow=0.1)


foe('floco', 2.1, wing_back=lambda t: dart(t.turn(110, 110, np.pi), 4), body=fl_body, wing_front=lambda t: dart(t, 7))
faces('floco', [(93, 104), (127, 104)], 13, ('frown', 110, 131, 23), iris='#3f8fd0', lid='#5fa0cc')


def es_body(t):
    A, B_ = [(36, 32), (62, 22), (90, 19), (118, 22), (144, 32)], (98, 234)
    t.sh(A + [(136, 74), (122, 128), (108, 190), B_, (84, 190), (62, 132), (44, 78)], '#2a5f98', 3, 8, edge=0.9)
    F_ = [([(41, 36), (64, 27), (72, 92), (48, 78)], '#dff4fd'), ([(64, 27), (92, 24), (94, 104), (72, 92)], '#a9dcf4'), ([(92, 24), (118, 27), (116, 88), (94, 104)], '#7cc0e6'), ([(118, 27), (139, 36), (132, 74), (116, 88)], '#5a9fd0'),
          ([(48, 80), (72, 94), (82, 160), (65, 132)], '#c9ecfa'), ([(72, 94), (94, 106), (95, 222), (82, 160)], '#8fd0ee'), ([(94, 106), (116, 90), (105, 188), (95, 222)], '#62aede'), ([(116, 90), (132, 76), (118, 128), (106, 180)], '#4a8cc4')]
    for i, (q, c) in enumerate(F_):
        t.sh(q, c, 4 + i, 1.4, shadow=0.15, edge=0.9)
    t.sh([(50, 42), (58, 38), (66, 92), (76, 148), (68, 126), (56, 82)], '#ffffff', 5, 0.7, shadow=0)
    r = np.random.default_rng(3)
    for i, x in enumerate(np.linspace(38, 142, 9)):                        # frost on the ceiling side
        t.sh([(x - 8, 28 - 7 * np.sin(np.pi * i / 8)), (x + 8, 28 - 7 * np.sin(np.pi * i / 8)), (x + 1, 46 + r.uniform(-4, 9) - 6 * np.sin(np.pi * i / 8))], '#ffffff', i, 2.4)
    t.ln([(34, 31), (62, 21), (90, 18), (118, 21), (146, 31)], 9, '#f3faff', 4, 3.4, sm=True)


def es_wing(t, seed):
    O = [(64, 40), (38, 20), (4, 24), (18, 40), (6, 52), (24, 58), (18, 76), (42, 68), (56, 80), (66, 62)]
    q = np.array(O, np.float32)
    t.sh(q, '#2a5f98', seed, 5, edge=0.9).sh((q - [44, 48]) * 0.86 + [45, 48], '#8fd0ee', seed + 1, 1.4)
    for e in ((8, 26), (10, 53), (22, 73), (54, 76)):
        t.sh([(66, 46), np.array(e, np.float32) * 0.9 + [6, 5], (62, 56)], '#dff4fd', seed + 2, 0.9, shadow=0.2)


foe('estalactite', 2.1, wing_back=lambda t: es_wing(t.flip(180), 4), body=es_body, wing_front=lambda t: es_wing(t, 7))
faces('estalactite', [(76, 72), (110, 72)], 12.5, ('frown', 93, 97, 20), iris='#7a4fc0', lid='#2a5f98')

NAVY = ['#161a3a', '#262c5e', '#363f80', '#4d59a4']


def pg_body(t):
    for s in (-1, 1):
        w = [(90 + s * 46, 104), (90 + s * 58, 122), (90 + s * 82, 172), (90 + s * 62, 158), (90 + s * 50, 176)]
        t.sh(w, NAVY[0], 3, 5).sh([(90 + s * 48, 108), (90 + s * 57, 124), (90 + s * 74, 162), (90 + s * 58, 150)], NAVY[2 if s < 0 else 1], 4, 1.4)
        f = [(90 + s * 5, 238), (90 + s * 32, 238), (90 + s * 44, 250), (90 + s * 20, 253), (90 + s * 2, 250)]
        t.sh(f, '#b5601c', 4, 4).sh((np.array(f) - [90 + s * 22, 245]) * [0.82, 0.62] + [90 + s * 21, 244], '#f7a93c', 5, 1)
    B = [(90, 22), (126, 58), (142, 92), (148, 160), (146, 212), (124, 240), (56, 240), (34, 212), (32, 160), (38, 92), (54, 58)]
    t.sh(B, NAVY[0], 4, 8)
    t.sh([(90, 28), (54, 62), (42, 94), (37, 160), (39, 210), (58, 236), (90, 236)], NAVY[2], 5, 1.6).sh([(90, 28), (126, 62), (138, 94), (143, 160), (141, 210), (122, 236), (90, 236)], NAVY[1], 5, 1.6)
    t.sh([(90, 28), (60, 62), (48, 96), (76, 70)], NAVY[3], 6, 1, shadow=0.15)
    W_ = [(90, 74), (118, 100), (128, 158), (124, 206), (106, 230), (74, 230), (56, 206), (52, 158), (62, 100)]
    t.sh(W_, '#8f9db8', 5, 3.4).sh((np.array(W_) - [90, 156]) * 0.95 + [90, 156], '#fdfaf0', 6, 1.2).sh([(90, 84), (112, 104), (120, 158), (117, 202), (103, 224), (90, 224)], '#dfe6f2', 6, 0.9, shadow=0.1)
    for y, w in ((168, 13), (186, 16), (204, 12)):
        t.ln([(90 - w, y - 3), (90, y + 3), (90 + w, y - 3)], 2.6, '#9fb0cc', 4, 0.8, shadow=0.15)
    cheeks(t, [(58, 104), (122, 104)], '#f2a0b8', 5)
    t.sh([(74, 98), (90, 92), (106, 98), (90, 122)], '#b5601c', 5, 4).sh([(78, 99), (90, 95), (102, 99), (90, 107)], '#ffc94f', 6, 1).sh([(79, 102), (90, 109), (90, 118)], '#f7a93c', 6, 0.8, shadow=0.1)
    t.sh([(58, 128), (90, 138), (122, 128), (122, 140), (96, 150), (84, 150), (58, 140)], '#8f1f2a', 5, 4, True).sh([(62, 131), (90, 141), (118, 131), (112, 139), (90, 146), (68, 139)], '#d8404f', 6, 1.2, True).sh([(104, 142), (118, 138), (122, 172), (106, 172)], '#d8404f', 6, 3)
    for i in range(3):
        t.ln([(108 + i * 5, 170), (108 + i * 5, 177)], 2.2, '#fff6df', 4, 0.8)


foe('pinguim', 2.1, body=pg_body)
faces('pinguim', [(71, 83), (109, 83)], 13, None, iris='#4f8fd8', lid=NAVY[0])


def ball(t, x, y, r_, seed=3):
    t.nest(ring(x, y, r_, r_ * 0.98), ['#6f9cc4', '#cfe4f3', '#eef8fe', '#ffffff'], seed, (1, 0.94, 0.80, 0.50), (x - r_ * 0.26, y - r_ * 0.3), 7, False)


def bn_body(t):
    for s in (-1, 1):
        C = [(100 + s * 32, 132), (100 + s * 58, 118), (100 + s * 80, 92)]
        t.ln(C, 7.4, '#5a3a22', 3, 3.4).ln([C[2], (100 + s * 92, 88)], 4.4, '#5a3a22', 3, 2).ln([C[2], (100 + s * 82, 76)], 4.4, '#5a3a22', 3, 2).ln([(100 + s * 66, 111), (100 + s * 76, 116)], 4.4, '#5a3a22', 3, 2)
        t.ln(np.array(C) - [0, 1.2], 2.6, '#a3724a', 4, 0.7, shadow=0.1)
    ball(t, 100, 210, 58)
    ball(t, 100, 134, 43, 5)
    for x, y, a in ((100, 192, 8), (100, 216, 9), (100, 240, 8)):          # mirror shards as buttons
        t.sh([(x - a, y - 2), (x - 1, y - a), (x + a, y - 1), (x + 2, y + a)], GLASS[0], 4, 3).sh([(x - a * 0.6, y - 1), (x - 1, y - a * 0.66), (x + a * 0.6, y - 1), (x + 1, y + a * 0.6)], GLASS[2], 5, 0.8)
    ball(t, 100, 70, 38, 7)
    t.sh([(64, 100), (100, 110), (136, 100), (138, 114), (100, 124), (62, 114)], '#8f1f2a', 5, 5, True).sh([(68, 103), (100, 113), (132, 103), (130, 111), (100, 120), (70, 111)], '#e0506a', 6, 1.2, True)
    for x in (78, 100, 122):
        t.ln([(x, 107 + (4 if x == 100 else 1)), (x - 1, 117 + (4 if x == 100 else 1))], 3.4, '#ffd0d8', 6, 0.6, shadow=0)
    t.sh([(112, 114), (128, 112), (130, 156), (112, 156)], '#e0506a', 6, 4).sh([(113, 140), (130, 140), (130, 146), (113, 146)], '#ffd0d8', 6, 0.7, shadow=0)
    for i in range(4):
        t.ln([(114 + i * 5, 154), (114 + i * 5, 163)], 2.4, '#ffd0d8', 5, 1)
    t.sh([(60, 34), (140, 34), (140, 44), (60, 44)], '#12141c', 5, 5).sh([(72, 0), (128, 0), (126, 38), (74, 38)], '#1c2034', 5, 6).sh([(76, 3), (92, 3), (92, 26), (77, 26)], '#46507a', 6, 0.9, shadow=0.1)
    t.sh([(73, 24), (127, 24), (127, 34), (73, 34)], '#c9352a', 6, 1.8)
    t.sh([(98, 18), (116, 14), (120, 30), (106, 34)], GLASS[0], 6, 2.4).sh([(102, 20), (114, 17), (116, 28), (107, 30)], GLASS[2], 6, 0.8)
    t.sh([(96, 74), (104, 70), (138, 82), (102, 84)], '#b5501c', 6, 4).sh([(99, 75), (105, 73), (130, 81), (103, 81)], '#ff9a3c', 6, 1)


foe('boneco_neve', 2.0, body=bn_body)
faces('boneco_neve', [(83, 62), (117, 62)], 11, ('zig', 98, 94, 20), iris='#c9352a', lid='#6f9cc4')

YETI = ['#5f8fb8', '#bcd9ec', '#e4f3fb', '#ffffff']


def fur(t, region, seed=3, l=26, w=11, step=(17, 11), ang=np.pi / 2, inset=0.94):
    t.nest(region, YETI[:2], seed, (1, 0.94), None, 7).plume(region, ['#cfe6f3', '#e4f3fb', '#f6fcff', '#bcd9ec'], seed + 2, l, w, ang, step, 0.14, inset)


def it_body(t):
    for x in (122, 200):
        fur(t, [(x - 26, 318), (x + 26, 318), (x + 28, 372), (x + 22, 392), (x - 22, 392), (x - 28, 372)], 3, 22, 10, (14, 10))
        t.nest(ring(x, 389, 31, 13), ['#33507c', '#6f9cc4'], 4, (1, 0.86), (x - 5, 385), 5, False)
        for d in (-16, 0, 16):
            t.sh([(x + d - 6, 388), (x + d + 6, 388), (x + d, 400)], '#26304a', 4, 2.4)
    B = [(96, 166), (128, 146), (192, 146), (224, 166), (240, 230), (246, 300), (232, 340), (160, 350), (88, 340), (74, 300), (80, 230)]
    fur(t, B, 5, 30, 13, (19, 13))
    b = [(160, 186), (196, 200), (206, 250), (194, 296), (160, 308), (126, 296), (114, 250), (124, 200)]
    t.nest(b, ['#5f8fb8', '#8fbcdc', '#a9d0ea'], 6, (1, 0.93, 0.66), (146, 226), 4)
    for y, w in ((226, 22), (246, 26), (266, 22)):
        t.ln([(160 - w, y - 4), (160, y + 4), (160 + w, y - 4)], 4, '#5f8fb8', 4, 1, sm=True, shadow=0.2)


def it_head(t):
    for s in (-1, 1):
        H_ = [(160 + s * 34, 66), (160 + s * 50, 46), (160 + s * 74, 12), (160 + s * 72, 44), (160 + s * 56, 76)]
        t.sh(curve(H_) if s > 0 else curve(H_), '#26304a', 3, 5).sh([(160 + s * 42, 64), (160 + s * 54, 46), (160 + s * 70, 24), (160 + s * 66, 46), (160 + s * 54, 70)], '#6f86b4', 4, 1.2, True)
    H_ = [(160, 34), (200, 44), (226, 84), (228, 126), (206, 160), (160, 174), (114, 160), (92, 126), (94, 84), (120, 44)]
    t.nest(H_, YETI[:2], 4, (1, 0.94), None, 8)
    a = np.linspace(0, 2 * np.pi, 46)[:-1]
    for k, l, w, s in ((0.97, 27, 15, 5), (0.72, 25, 14, 6)):
        t.leaf(np.stack([160 + np.cos(a) * 58 * k, 106 + np.sin(a) * 60 * k], 1), l, a * 0.86 + 0.22, w, ['#cfe6f3', '#e4f3fb', '#ffffff', '#bcd9ec'], s, 0.38)
    F_ = [(160, 84), (188, 82), (206, 102), (204, 138), (184, 158), (160, 162), (136, 158), (116, 138), (114, 102), (132, 82)]
    t.nest(F_, ['#33507c', '#5f8fb8', '#8fbcdc'], 5, (1, 0.93, 0.66), (146, 108), 4)
    t.leaf([(138, 70), (150, 62), (162, 60), (174, 64), (184, 72)], [32, 36, 38, 34, 30], [1.9, 1.7, 1.55, 1.4, 1.2], 16, ['#ffffff', '#e4f3fb'], 7, 0.45)
    t.sh([(152, 122), (168, 122), (174, 132), (160, 139), (146, 132)], '#26304a', 6, 2.4, True).el(156, 126, 4, 2, '#8fa4c8', 6, 0.5, shadow=0)


def it_arm(t, seed):
    A = [(104, 168), (72, 186), (52, 232), (48, 284), (60, 312), (92, 312), (100, 284), (108, 230)]
    fur(t, A, seed, 28, 13, (17, 12), np.pi / 2 + 0.12)
    t.nest(ring(76, 306, 25, 18), ['#33507c', '#6f9cc4'], 4, (1, 0.86), (70, 300), 4.4, False)
    for i in range(4):
        x = 58 + i * 12
        t.sh([(x - 5, 312), (x + 5, 312), (x - 1, 332)], '#26304a', 4 + i, 3).sh([(x - 2, 313), (x + 2, 313), (x - 1, 325)], '#8fa4c8', 5, 0.6, shadow=0)


def it_armor(t):
    B = [(92, 176), (122, 152), (198, 152), (228, 176), (240, 300), (222, 308), (212, 332), (196, 306), (180, 336), (162, 308), (144, 336), (126, 306), (108, 332), (96, 308), (80, 300)]
    t.sh(B, '#24568c', 4, 8, edge=0.9)
    F_ = [([(98, 180), (124, 158), (158, 158), (140, 214)], '#eaf9ff'), ([(158, 158), (196, 158), (222, 180), (178, 214)], '#9fd8f2'), ([(98, 180), (140, 214), (120, 262), (88, 292)], '#bfe8f8'), ([(222, 180), (178, 214), (200, 262), (232, 292)], '#5aa8dc'),
          ([(158, 158), (178, 214), (160, 250), (140, 214)], '#cdeefb'), ([(140, 214), (160, 250), (158, 304), (120, 262)], '#8fd0ee'), ([(178, 214), (160, 250), (162, 304), (200, 262)], '#74bfe6'), ([(120, 262), (158, 304), (144, 326), (124, 300), (108, 324), (88, 294)], '#a9dcf4'), ([(200, 262), (162, 304), (180, 326), (198, 300), (212, 324), (232, 294)], '#4a92cc')]
    for i, (q, c) in enumerate(F_):
        t.sh(q, c, 4 + i, 1.6, shadow=0.15, edge=0.9)
    for q in ([(110, 180), (122, 170), (130, 200), (120, 214)], [(150, 168), (155, 166), (150, 200)], [(108, 232), (113, 226), (106, 262)]):
        t.sh(q, '#ffffff', 5, 0.6, shadow=0)


foe('ieti', 1.7, body=it_body, arm_l=lambda t: it_arm(t, 3), armor=it_armor, head=it_head, arm_r=lambda t: it_arm(t.flip(320), 8))
faces('ieti', [(138, 108), (182, 108)], 15, ('fangs', 160, 148, 30), moods=('neutral', 'angry', 'hurt'), iris='#f0a92e', lid='#33507c')


def ef_body(t):
    for a, b in (((132, 318), (90, 390)), ((168, 318), (210, 390)), ((150, 326), (150, 394))):
        t.ln([a, b], 9, '#5a3512', 3, 4, grain='madeira').ln([a, b], 4, '#a8683c', 4, 0.8, shadow=0.1, grain='madeira').el(*b, 8, 5, '#c98a1c', 4, 3)
    F_ = ring(150, 180, 102, 156, 0, 2 * np.pi, 90)
    t.nest(F_, ['#7a4e10', '#d99a26', '#f7c43f'], 4, (1, 0.96, 0.90), (150, 180), 9, False)
    n = 30
    for i in range(n):                                                     # carved leaves around the glass
        a = i * 2 * np.pi / n
        t.leaf([(150 + np.cos(a) * 85, 180 + np.sin(a) * 139)], [27], [a + 1.15], 12, ['#ffe27a', '#f2b92f'], i, 0.45)
    t.nest(ring(150, 180, 79, 133, 0, 2 * np.pi, 90), ['#7a4e10', '#3f5f8c', '#8fb8dc', '#b9dcf0'], 5, (1, 0.965, 0.93, 0.70), (126, 130), 3, False)
    t.sh([(96, 120), (122, 72), (142, 60), (92, 200), (84, 176)], '#eaf7fe', 6, 0.7, shadow=0).sh([(150, 58), (164, 58), (98, 226), (92, 212)], '#eaf7fe', 6, 0.7, shadow=0)
    t.sh([(204, 206), (212, 224), (174, 292), (164, 294)], '#d9effa', 6, 0.6, shadow=0)
    C = [(196, 96), (186, 112), (194, 124), (180, 138), (186, 150)]         # a crack
    t.ln(C, 2.4, '#33507c', 4, 0.5, shadow=0).ln([(194, 124), (208, 132)], 2, '#33507c', 4, 0.5, shadow=0).ln([(186, 112), (174, 108)], 2, '#33507c', 4, 0.5, shadow=0)
    for x, y, c in ((50, 180, '#d8404f'), (250, 180, '#d8404f'), (150, 334, '#3f86c4'), (78, 74, '#3f86c4'), (222, 74, '#3f86c4'), (78, 288, '#3f86c4'), (222, 288, '#3f86c4')):
        t.el(x, y, 13, 13, '#7a4e10', 4, 4).el(x, y, 9.6, 9.6, c, 5, 1.2).el(x - 3, y - 3.4, 3, 3, '#ffffff', 5, 0.5, shadow=0)


def ef_arm(t, seed):                                                       # scrolls of the frame
    C = [(74, 198), (44, 204), (24, 222), (18, 246), (32, 262), (48, 256), (46, 242), (36, 242)]
    taper(t, C, 25, 8, '#7a4e10', seed, 6)
    taper(t, np.array(C) - [0.6, 1], 17, 4, '#f2b92f', seed + 1, 1.4)
    t.leaf([(58, 206), (40, 214), (26, 230)], [27, 25, 20], [-2.3, -2.7, 2.8], 12, ['#ffe27a', '#f7c43f'], seed, 0.45)


def ef_head(t):
    t.sh([(112, 38), (118, 10), (134, 26), (150, -2), (166, 26), (182, 10), (188, 38)], '#7a4e10', 4, 6).sh([(118, 35), (122, 18), (135, 32), (150, 7), (165, 32), (178, 18), (182, 35)], '#ffd865', 5, 1.4)
    t.el(150, 26, 10, 12, '#5a1f7a', 5, 3.4).el(149, 24, 7, 9, '#b46fe0', 6, 1).el(147, 21, 2.4, 3, '#ffffff', 6, 0.5, shadow=0)
    for x in (118, 182):
        t.el(x, 11, 5, 5, '#d8404f', 5, 2.4)


foe('espelho_falante', 1.7, body=ef_body, arm_l=lambda t: ef_arm(t, 3), head=ef_head, arm_r=lambda t: ef_arm(t.flip(300), 6))
faces('espelho_falante', [(120, 168), (180, 168)], 22, ('smile', 150, 226, 40), moods=('neutral', 'angry', 'hurt'), iris='#7a4fc0', lid='#33507c')


# ------------------------------------------------------------------ archive

def gv2_body(t):
    out = np.concatenate([[(36, 208), (36, 84)], ring(78, 82, 42, 50, np.pi, 1.5 * np.pi, 14), ring(122, 82, 42, 50, 1.5 * np.pi, 2 * np.pi, 14), [(164, 84), (164, 208), (128, 208), (128, 98)], ring(114, 98, 14, 12, 0, -np.pi / 2, 8), ring(86, 98, 14, 12, 1.5 * np.pi, np.pi, 8), [(72, 98), (72, 208)]])
    t.sh(out, STEEL[0], 3, 8, edge=0.9)
    t.sh((out - [100, 120]) * [0.95, 0.97] + [100, 119], STEEL[1], 4, 1.6, edge=0.9)
    t.sh(np.concatenate([[(42, 200), (42, 86)], ring(79, 84, 37, 45, np.pi, 1.5 * np.pi, 14), ring(121, 84, 37, 45, 1.5 * np.pi, 1.9 * np.pi, 14), [(140, 82), (120, 72), (80, 72), (60, 84), (56, 98), (56, 200)]]), STEEL[2], 5, 1, shadow=0.15)
    t.ln([(47, 196), (47, 88), (54, 62), (76, 45), (112, 44)], 4, '#ffffff', 5, 0.7, sm=True, shadow=0)
    for s in (-1, 1):
        x = 100 + s * 46
        for d in (-1, 1):
            t.sh([(x - 4 + d * 4, 200), (x + 4 + d * 8, 200), (x + d * 30, 216), (x + d * 12, 218)], STEEL[0], 4, 4, edge=0.9).sh([(x - 1 + d * 5, 203), (x + 2 + d * 8, 203), (x + d * 23, 213)], STEEL[3], 5, 0.8, shadow=0.1)
        for y in (128, 150, 172):
            t.ln([(x - 11, y), (x + 11, y - 3)], 2, STEEL[0], 3, 0.6, shadow=0.1)
    t.sh([(64, 134), (136, 130), (138, 156), (66, 160)], '#fff6df', 5, 4).ln([(74, 142), (128, 139)], 2.4, '#8d7a62', 4, 0.5, shadow=0, edge=0.1).ln([(74, 150), (116, 148)], 2.4, '#8d7a62', 4, 0.5, shadow=0, edge=0.1)


foe('grampo_vivo', 2.1, body=gv2_body)
faces('grampo_vivo', [(80, 60), (120, 60)], 14, ('zig', 100, 83, 22), iris='#e0912a', lid=STEEL[0])


def gl2_body(t):
    P_ = [(110, 62), (152, 70), (186, 98), (204, 138), (210, 166), (194, 176), (178, 166), (162, 178), (144, 168), (124, 178), (104, 168), (84, 178), (66, 168), (48, 178), (32, 168), (14, 174), (12, 152), (18, 126), (36, 96), (68, 70)]
    t.nest(P_, ['#8ea4c4', '#dfe8f4', '#f6faff', '#ffffff'], 4, (1, 0.95, 0.82, 0.54), (88, 104), 8)
    t.sh([(40, 116), (54, 92), (78, 78), (62, 98), (50, 122)], '#ffffff', 6, 1.4, True, shadow=0.1)
    for x, y, r_ in ((184, 146, 8), (36, 148, 6), (164, 104, 5)):          # bubbles
        t.el(x, y, r_, r_, '#b9cbe4', 5, 1).el(x - 1, y - 1.4, r_ * 0.62, r_ * 0.62, '#ffffff', 5, 0.6, shadow=0)
    cheeks(t, [(66, 138), (154, 138)], '#f7a8c4', 8)
    t.sh([(82, 66), (138, 66), (142, 80), (78, 80)], '#a8441c', 5, 4, True)
    t.sh([(86, 38), (134, 38), (138, 72), (82, 72)], '#a8441c', 5, 6).sh([(90, 41), (130, 41), (133, 69), (87, 69)], '#f28a2c', 6, 1.4)
    for i in range(5):
        t.ln([(93 + i * 8.6, 44), (92 + i * 9, 67)], 3, '#c9601c' if i > 1 else '#ffb45a', 6, 0.8, shadow=0.15)
    t.sh([(95, 42), (106, 4), (114, 4), (125, 42)], '#a8441c', 5, 5, True).sh([(99, 38), (107, 9), (111, 9), (110, 38)], '#ffb45a', 6, 1, True)
    t.sh([(104, 10), (110, -4), (118, 8), (116, 18), (106, 18)], '#ffffff', 6, 2.4, True)


foe('cola', 2.2, body=gl2_body)
faces('cola', [(86, 116), (134, 116)], 16, ('smile', 110, 144, 32), iris='#f28a2c', lid='#8ea4c4')


def bv_body(t):
    t.sh([(52, 38), (206, 38), (192, 62), (36, 62)], '#a8465c', 3, 7)
    t.sh([(56, 41), (126, 41), (122, 60), (43, 60)], '#fbc4cc', 4, 1.2).sh([(126, 41), (200, 41), (189, 60), (122, 60)], '#8fc4ee', 4, 1.2)
    t.sh([(206, 38), (216, 150), (204, 174), (190, 62)], '#1c3f78', 3, 7).sh([(203, 48), (211, 148), (203, 165), (193, 66)], '#2f66b0', 4, 1.2)
    A, B_ = np.array([(38, 60), (122, 60), (124, 174), (18, 174)], np.float32), np.array([(120, 60), (192, 60), (206, 174), (122, 174)], np.float32)
    t.sh(A, '#a8465c', 4, 6).sh((A - [76, 117]) * 0.95 + [76, 117], '#f08a9c', 5, 1.4).sh([(44, 66), (84, 66), (70, 168), (26, 168)], '#fba9b6', 6, 0.9, shadow=0.12)
    t.sh(B_, '#1c3f78', 4, 6).sh((B_ - [160, 117]) * 0.95 + [160, 117], '#3f86d0', 5, 1.4).sh([(127, 66), (156, 66), (160, 168), (130, 168)], '#66a6e6', 6, 0.9, shadow=0.12)
    t.sh([(104, 58), (138, 58), (142, 176), (100, 176)], '#fff6df', 6, 3.4).ln([(108, 60), (105, 174)], 2, '#c9352a', 5, 0.6, shadow=0).ln([(134, 60), (137, 174)], 2, '#1c3f78', 5, 0.6, shadow=0)
    t.star(121, 78, 9, '#f2b92f', 5, 0.46, 1.6)
    r = np.random.default_rng(3)
    for x, y in ((14, 172), (30, 178), (212, 176), (48, 180), (196, 180), (6, 180)):      # crumbs
        q = [(x + r.uniform(-7, -3), y + 1), (x + r.uniform(-3, 2), y - r.uniform(4, 7)), (x + r.uniform(3, 7), y), (x + 1, y + 4)]
        t.sh(q, ['#f08a9c', '#5d6a80'][int(x) % 2], 4, 2.4, True)
    for x, y in ((52, 158), (180, 160), (170, 78)):
        t.ln([(x - 8, y), (x + 8, y - 5)], 4, '#3b3448', 3, 0.5, shadow=0, edge=0.1)


foe('borracha_viva', 2.2, body=bv_body)
faces('borracha_viva', [(74, 108), (164, 108)], 18, ('line', 121, 142, 34), iris='#f0a92e', lid='#5a3448')


def ag_body(t):
    T_ = [(6, 123), (60, 108), (120, 92), (146, 86), (164, 88), (172, 99), (164, 112), (146, 116), (120, 116), (60, 120)]
    t.sh(T_, STEEL[0], 3, 6, True, edge=0.9)
    t.sh([(16, 120.5), (60, 111), (120, 96), (146, 90), (162, 92), (166, 99), (150, 103), (120, 106), (60, 116)], STEEL[2], 4, 1.2, True, edge=0.9)
    t.sh([(24, 118.4), (60, 111.4), (118, 97.4), (142, 92), (120, 100), (60, 114)], '#ffffff', 5, 0.7, True, shadow=0)
    t.nest(ring(152, 101, 12.5, 7.4, 0, 2 * np.pi, 30), ['#2c3444', '#12141c'], 5, (1, 0.82), None, 1, False)
    for i in range(4):                                                     # thread wound around it
        x = 74 + i * 6
        t.ln([(x, 105 - i * 1.7), (x + 4, 122 - i * 0.8)], 5, ['#c9352a', '#e8604c'][i % 2], i, 2)


def thread(t, C, seed, w=6):
    C = curve(C, 16)
    t.ln(C, w * 1.7, '#8f1f1a', seed, 4).ln(C, w, '#e5483a', seed + 1, 1, shadow=0.1)
    N_ = normals(C)
    for i in range(2, len(C) - 1, 3):                                      # twist of the yarn
        t.ln([C[i] - N_[i] * w * 0.42 - [1.4, 0], C[i] + N_[i] * w * 0.42 + [1.4, 0]], 1.4, '#ffb0a0', seed, 0.4, shadow=0, edge=0.1)


def bobbin(t, x, y, a):
    f = t.turn(x, y, a)
    f.sh([(x - 15, y - 17), (x + 15, y - 17), (x + 15, y - 11), (x - 15, y - 11)], '#8a5a30', 4, 3, grain='madeira').sh([(x - 15, y + 11), (x + 15, y + 11), (x + 15, y + 17), (x - 15, y + 17)], '#8a5a30', 4, 3, grain='madeira')
    f.sh([(x - 11, y - 11), (x + 11, y - 11), (x + 11, y + 11), (x - 11, y + 11)], '#8f1f1a', 5, 3)
    for i in range(5):
        f.ln([(x - 10, y - 8 + i * 4), (x + 10, y - 7 + i * 4)], 3, ['#e5483a', '#ff7a66'][i % 2], i, 0.9)


foe('agulha', 2.3, wing_back=lambda t: thread(t, [(158, 98), (152, 66), (176, 34), (206, 30), (212, 52), (190, 78), (160, 99)], 3), body=ag_body,
    wing_front=lambda t: (thread(t, [(158, 104), (176, 122), (178, 142), (192, 154)], 5), bobbin(t, 196, 168, 0.35)))
faces('agulha', [(105, 100), (130, 95)], 10.5, None, iris='#e2472f', lid=STEEL[0])


def et_body(t):
    P_ = [(36, 48), (168, 48), (192, 100), (168, 152), (36, 152)]
    t.sh(P_, '#a8824a', 4, 7).sh((np.array(P_) - [110, 100]) * [0.955, 0.93] + [110, 99.6], '#fbe7bc', 5, 1.6)
    t.ln([(160, 60), (52, 60), (52, 140), (160, 140)], 3.4, '#c9352a', 4, 1).ln([(156, 66), (58, 66), (58, 134), (156, 134)], 1.4, '#c9352a', 4, 0.5, shadow=0)
    for y, w in ((74, 30), (126, 44)):
        t.ln([(66, y), (66 + w, y)], 2.4, '#8d7a62', 3, 0.5, shadow=0, edge=0.1)
    t.sh([(124, 118), (150, 114), (152, 129), (126, 133)], '#e58a86', 5, 0.7, shadow=0.1)
    t.nest(ring(170, 100, 13, 13), ['#8a5a12', '#f2b92f'], 5, (1, 0.80), (168, 98), 3, False).el(170, 100, 5.4, 5.4, '#4a2e1a', 5, 0.8, shadow=0)
    C = [(170, 100), (186, 96), (198, 106), (208, 98), (217, 104)]
    t.ln(C, 7, '#8f1f1a', 4, 3.4, sm=True).ln(C, 3.6, '#e5483a', 5, 0.8, sm=True, shadow=0.1)
    t.sh([(210, 98), (222, 92), (220, 112), (212, 110)], '#e5483a', 5, 2.4)


def corner(t, P_, seed):                                                   # folded paper wings
    a, b, c = (np.array(p, np.float32) for p in P_)
    m = (b + c) / 2
    t.sh([a, b, c], '#a8824a', seed, 5)
    k = (a + b + c) / 3
    s = lambda p: (p - k) * 0.84 + k
    t.sh([s(a), s(b), s(m)], '#fff3d6', seed + 1, 1.2).sh([s(a), s(m), s(c)], '#f0d298', seed + 2, 1.2)
    for u in (0.35, 0.6, 0.82):
        p = a + (b - a) * u
        q = a + (c - a) * u
        t.ln([p * 0.84 + q * 0.16, p * 0.6 + q * 0.4], 1.8, '#c9352a', 3, 0.5, shadow=0, edge=0.1)


foe('etiqueta', 2.2, wing_back=lambda t: corner(t, [(194, 26), (144, 56), (182, 84)], 3), body=et_body, wing_front=lambda t: corner(t, [(24, 194), (68, 142), (92, 174)], 6))
faces('etiqueta', [(84, 96), (124, 96)], 13.5, ('frown', 104, 124, 24), iris='#3f86c4', lid='#a8824a')


def ts2_body(t):
    for s in (-1, 1):
        O = curve([(160 + s * 14, 210), (160 + s * 46, 244), (160 + s * 62, 300), (160 + s * 58, 356), (160 + s * 46, 392)])
        I = curve([(160 + s * 14, 392), (160 + s * 22, 350), (160 + s * 24, 300), (160 + s * 14, 260), (160 + s * 0, 228)])
        q = np.concatenate([O, I])
        c = q.mean(0)
        t.sh(q, '#7c1d16', 3 + s, 8).sh((q - c) * [0.80, 0.94] + c, '#d8402f', 4, 1.6)
        t.sh(np.concatenate([curve([(160 + s * 24, 232), (160 + s * 44, 268), (160 + s * 50, 320)]), curve([(160 + s * 42, 320), (160 + s * 36, 272), (160 + s * 20, 238)])]) if s < 0 else np.concatenate([curve([(182, 240), (192, 276), (192, 330)]), curve([(186, 330), (184, 278), (176, 244)])]), '#ff8a70', 5, 0.8, shadow=0)
        for y in (316, 334, 352):
            x = 160 + s * 40
            t.ln([(x - 13, y), (x + 13, y - 2)], 3, '#7c1d16', 4, 1, shadow=0.2)
        t.sh([(160 + s * 10, 384), (160 + s * 50, 384), (160 + s * 58, 400), (160 + s * 6, 400)], '#241a2c', 4, 5, True)
    t.sh([(122, 172), (198, 172), (190, 232), (160, 246), (130, 232)], STEEL[0], 4, 7, edge=0.9).sh([(128, 176), (192, 176), (185, 228), (160, 239), (135, 228)], STEEL[1], 5, 1.4, edge=0.9)
    t.nest(ring(160, 206, 32, 32), [STEEL[0], STEEL[2], STEEL[3]], 5, (1, 0.88, 0.60), (152, 198), 5, False)
    t.nest(ring(160, 206, 15, 15), ['#8a5a12', '#f2b92f', '#ffe27a'], 6, (1, 0.80, 0.42), (156, 202), 3, False).ln([(151, 212), (169, 200)], 4, '#7a4e10', 5, 0.8, shadow=0)


def ts2_head(t):
    H_ = [(160, 92), (194, 100), (212, 130), (208, 164), (184, 182), (136, 182), (112, 164), (108, 130), (126, 100)]
    t.nest(H_, [STEEL[0], STEEL[1], STEEL[2], STEEL[3]], 4, (1, 0.94, 0.80, 0.44), (140, 116), 7)
    t.sh([(118, 112), (124, 82), (140, 98), (160, 70), (180, 98), (196, 82), (202, 112), (160, 104)], '#8a5a12', 5, 5).sh([(123, 107), (127, 91), (140, 104), (160, 79), (180, 104), (193, 91), (197, 107), (160, 99)], '#ffd04a', 6, 1.3)
    for x, y in ((160, 90), (130, 101), (190, 101)):
        t.el(x, y, 4, 4, '#d8404f', 6, 1.4)
    t.el(122, 168, 4, 4, STEEL[0], 5, 1).el(198, 168, 4, 4, STEEL[0], 5, 1)


def ts2_arm(t, seed):
    blade(t, (150, 176), (12, 64), 32, seed)


foe('tesourao', 1.7, body=ts2_body, arm_l=lambda t: ts2_arm(t, 3), head=ts2_head, arm_r=lambda t: blade(t, (178, 186), (308, 64), 32, 6))
faces('tesourao', [(139, 138), (181, 138)], 15.5, ('zig', 160, 168, 28), moods=('neutral', 'angry', 'hurt'), iris='#e0912a', lid=STEEL[0])

WOOD_ = ['#5a2f16', '#9a5a2c', '#c07a40', '#dba064']


def cb_body(t):
    for x in (116, 204):
        t.sh([(x - 18, 392), (x + 18, 392), (x + (12 if x < 160 else 26), 414), (x - (26 if x < 160 else 12), 414)], '#241a2c', 4, 5, True)
    B = np.array([(84, 216), (236, 216), (250, 340), (70, 340)], np.float32)
    t.sh(B, WOOD_[0], 4, 8, grain='madeira', force=1.6).sh((B - [160, 278]) * 0.95 + [160, 278], WOOD_[1], 5, 1.6, grain='madeira', force=1.6).sh([(92, 222), (140, 222), (130, 334), (80, 334)], WOOD_[2], 6, 0.9, shadow=0.12, grain='madeira', force=1.6)
    t.sh([(76, 226), (244, 226), (245, 238), (75, 238)], '#c98a1c', 5, 3)
    t.sh([(106, 254), (214, 250), (217, 306), (109, 310)], '#a8824a', 5, 4).sh([(110, 258), (210, 254), (213, 302), (113, 306)], '#fff3d6', 6, 1.2)
    t.ln([(120, 270), (150, 267), (146, 276), (176, 268)], 3, '#2a3a78', 5, 0.6, sm=True, shadow=0).ln([(120, 290), (172, 286)], 2.4, '#8d7a62', 5, 0.5, shadow=0, edge=0.1)
    t.ln(ring(190, 288, 13, 13), 3, '#c9352a', 5, 0.6, shadow=0).star(190, 288, 7, '#c9352a', 5, 0.46, 0.6)
    t.sh([(58, 334), (262, 334), (266, 352), (54, 352)], WOOD_[0], 5, 6, grain='madeira').sh([(62, 337), (258, 337), (260, 347), (60, 347)], WOOD_[3], 6, 1, grain='madeira')
    t.sh([(60, 350), (260, 350), (264, 396), (56, 396)], '#7c1d16', 5, 6).sh([(64, 353), (256, 353), (259, 391), (61, 391)], '#d8402f', 6, 1.4)
    for i in range(9):                                                     # carved rubber
        x = 76 + i * 21
        t.sh([(x, 360), (x + 11, 360), (x + 8, 372), (x + 13, 384), (x + 2, 384), (x + 4, 372)], '#a82a1c', i, 0.9, shadow=0.2)
    for x, y, r_ in ((82, 402, 6), (164, 404, 8), (238, 402, 5)):
        t.el(x, y, r_, r_ * 1.2, '#a82a1c', 4, 2.4)


def cb_head(t):
    t.nest([(142, 136), (178, 136), (186, 166), (204, 196), (202, 224), (118, 224), (116, 196), (134, 166)], WOOD_[:3], 4, (1, 0.93, 0.62), (142, 186), 6, grain='madeira')
    t.sh([(122, 196), (198, 196), (200, 208), (120, 208)], '#c98a1c', 5, 3, True)
    t.nest([(160, 48), (198, 60), (216, 98), (208, 134), (182, 154), (138, 154), (112, 134), (104, 98), (122, 60)], WOOD_, 5, (1, 0.94, 0.78, 0.44), (140, 80), 8, grain='madeira')
    t.sh([(126, 72), (136, 60), (152, 56), (142, 66), (132, 80)], '#fbe0b8', 6, 0.8, True, shadow=0)
    t.sh([(118, 58), (130, 28), (146, 46), (160, 18), (174, 46), (190, 28), (202, 58), (160, 48)], '#7c1d16', 5, 5).sh([(123, 54), (132, 37), (146, 52), (160, 27), (174, 52), (188, 37), (197, 54), (160, 43)], '#f2b92f', 6, 1.3)


def cb_arm(t):
    taper(t, [(88, 262), (62, 268), (50, 294), (54, 314)], 30, 25, WOOD_[0], 3, 6, WOOD_[2], grain='madeira')
    t.sh([(34, 304), (76, 300), (78, 314), (36, 318)], '#ffd04a', 5, 3)
    q = np.array([(22, 314), (92, 314), (96, 344), (18, 344)], np.float32)     # an ink pad
    t.sh(q, '#12141c', 4, 6).sh((q - [57, 329]) * [0.90, 0.78] + [57, 328], '#343c56', 5, 1.2).sh([(28, 336), (86, 336), (90, 350), (24, 350)], '#2a3a78', 5, 3)


foe('carimbo_mor', 1.6, body=cb_body, arm_l=cb_arm, head=cb_head, arm_r=lambda t: cb_arm(t.flip(320)))
faces('carimbo_mor', [(138, 100), (182, 100)], 17, ('line', 160, 134, 32), moods=('neutral', 'angry', 'hurt'), iris='#c9352a', lid=WOOD_[0])


# ------------------------------------------------------------------ Solara, queen of the lighthouse

SUN_ = ['#7c1d10', '#c9401f', '#ee6a2a', '#ff9a3c']


def sl_back(t):
    for f, s in ((t, 3), (t.flip(400), 11)):
        U = [(176, 156), (164, 96), (120, 44), (64, 24), (10, 30), (6, 66), (28, 120), (84, 158)]
        f.nest(U, ['#a8701a', '#f2b92f', '#ffd865', '#fff0b0'], s, (1, 0.95, 0.80, 0.60), (150, 140), 6)
        f.nest([(172, 176), (120, 160), (60, 170), (28, 208), (40, 250), (96, 252), (146, 222)], ['#a8501a', '#ee8a2c', '#ffb04a'], s + 3, (1, 0.94, 0.72), (150, 190), 6)
        p = spline(U)
        for u in np.linspace(0.34, 0.82, 9):
            e = p[int(u * len(p))]
            c = np.array([96, 88])
            f.el(*(c + (e - c) * 0.90), 5, 5, '#c9401f', s, 1.4).el(*(c + (e - c) * 0.90), 2.2, 2.2, '#fff6cc', s, 0.5, shadow=0)


def sl_front(t):
    for f, s in ((t, 3), (t.flip(400), 11)):
        U = [(172, 178), (160, 124), (126, 80), (76, 54), (22, 48), (26, 92), (54, 136), (106, 168)]
        wing(f, U, SUN_[:3], s, (), root=(170, 176), th=6, ks=(1, 0.93, 0.76))
        D = [(160, 186), (108, 176), (72, 196), (54, 238), (62, 292), (106, 272), (146, 236)]
        wing(f, D, [SUN_[0], SUN_[1], SUN_[2]], s + 4, (), root=(158, 190), th=6, ks=(1, 0.92, 0.72))
        for R, c, w in ((25, '#3f1238', 3), (20, '#7a2a5c', 1.2)):         # the eye of the wing is a sun
            f.el(94, 116, R, R, c, s, w)
        f.sh(spark(94, 116, 18, 9, 8), '#ffd04a', s, 1.6).el(94, 116, 8, 8, '#fff6cc', s, 0.8)
        f.sh(spark(100, 234, 17, 8, 8), '#ffd04a', s, 1.8).el(100, 234, 7, 7, '#fff6cc', s, 0.8)
        for u in (0.40, 0.48, 0.56, 0.64, 0.72):
            p = spline(U)
            e = p[int(u * len(p))]
            f.sh(spark(*(np.array([94, 112]) + (e - [94, 112]) * 0.86), 6, 2.6, 4), '#ffe27a', s, 1)


def sl_body(t):
    for x, a in ((158, -8), (184, -2), (216, 2), (242, 8)):
        t.ln([(x, 338), (x + a, 370)], 6, '#3f1238', 3, 3)
    B = [(150, 188), (160, 156), (200, 144), (240, 156), (250, 188), (258, 250), (270, 338), (236, 352), (200, 356), (164, 352), (130, 338), (142, 250)]
    t.nest(B, [SUN_[0], SUN_[1], SUN_[2]], 4, (1, 0.95, 0.66), (178, 226), 8)
    for i, (y, w) in enumerate(((334, 66), (304, 60), (274, 55))):         # tiers of the robe
        q = np.concatenate([[(200 - w - 4, y - 22), (200 + w + 4, y - 22)], [(200 + w + 6 - k * (2 * w + 12) / 10, y + (9 if k % 2 else 0) + 5 * np.sin(np.pi * k / 10)) for k in range(11)]])
        t.sh(q, [SUN_[1], SUN_[2]][i % 2], i, 3.4)
        t.ln([(200 - w - 3, y - 14), (200, y - 9), (200 + w + 3, y - 14)], 3, '#ffd865', 4, 0.9, sm=True, shadow=0.15)
    t.sh([(160, 200), (240, 200), (200, 286)], '#3f1238', 5, 3.4).sh([(168, 204), (232, 204), (200, 274)], '#7a2a5c', 6, 1.2)
    t.sh(spark(200, 234, 27, 14, 12), '#a8701a', 5, 3).sh(spark(200, 234, 23, 12, 12), '#ffd04a', 6, 1.2).nest(ring(200, 234, 11, 11), ['#f28a2c', '#fff0b0'], 6, (1, 0.72), None, 1.4, False)
    a = np.linspace(np.pi * 0.05, np.pi * 0.95, 13)
    t.leaf(np.stack([200 + np.cos(a) * 34, 154 + np.sin(a) * 9], 1), 30, a, 14, ['#fff6df', '#ffe9b8', '#ffffff'], 5, 0.45)     # ruff


def sl_head(t):
    for s in (-1, 1):
        C = [(200 + s * 20, 78), (200 + s * 40, 54), (200 + s * 46, 28), (200 + s * 36, 6)]
        t.ln(C, 4.4, '#3f1238', 3, 2.4, sm=True).sh(spark(200 + s * 35, 5, 10, 5, 8), '#a8701a', 4, 3).el(200 + s * 35, 5, 5, 5, '#ffe27a', 5, 1)
    t.nest([(200, 66), (232, 72), (248, 98), (244, 130), (222, 148), (178, 148), (156, 130), (152, 98), (168, 72)], ['#c98a4c', '#ffe9c4', '#fff6e4'], 4, (1, 0.94, 0.70), (184, 92), 6)
    a = np.linspace(-np.pi * 0.98, -np.pi * 0.02, 15)
    t.leaf(np.stack([200 + np.cos(a) * 37, 98 + np.sin(a) * 28], 1), 24, a, 13, ['#ffd04a', '#f7a93c', '#ffe27a'], 5, 0.4)
    cheeks(t, [(168, 124), (232, 124)], '#f0885a', 6)
    t.sh([(162, 74), (158, 40), (176, 56), (188, 28), (200, 50), (212, 28), (224, 56), (242, 40), (238, 74), (200, 66)], '#8a4a10', 5, 6).sh([(168, 69), (164, 50), (178, 63), (188, 38), (200, 58), (212, 38), (222, 63), (236, 50), (232, 69), (200, 61)], '#ffd04a', 6, 1.5)
    t.el(200, 58, 6.4, 6.4, '#8f1f1a', 5, 2.4).el(199, 57, 4, 4, '#ff5a4a', 6, 0.6)
    for x in (178, 222):
        t.el(x, 65, 3.4, 3.4, '#3f86c4', 6, 1.2)


def sl_scepter(t):                                                         # a lighthouse lamp
    t.ln([(298, 172), (306, 342)], 9, '#7c1d10', 3, 4).ln([(297, 172), (305, 340)], 4, '#ee6a2a', 4, 0.9, shadow=0.1)
    for y in (196, 236, 276, 316):
        x = 298 + (y - 172) * 8 / 170
        t.ln([(x - 6, y - 3), (x + 6, y + 3)], 4, '#ffd04a', 4, 1.4)
    t.sh(spark(298, 128, 44, 28, 12), '#c98a1c', 3, 4).sh(spark(298, 128, 38, 25, 12), '#ffe27a', 4, 1.2)
    t.sh([(274, 158), (322, 158), (316, 174), (280, 174)], '#7c1d10', 5, 4).sh([(278, 161), (318, 161), (313, 170), (283, 170)], '#ee6a2a', 6, 1)
    t.sh([(280, 108), (316, 108), (318, 158), (278, 158)], '#8a4a10', 5, 3).sh([(284, 111), (312, 111), (314, 155), (282, 155)], '#fff0b0', 6, 1).el(298, 133, 11, 14, '#ffffff', 6, 0.8, shadow=0.1)
    for x in (291, 305):
        t.ln([(x, 110), (x, 156)], 2.6, '#8a4a10', 5, 0.8)
    t.sh([(272, 108), (324, 108), (314, 94), (298, 80), (282, 94)], '#7c1d10', 5, 5, False).sh([(279, 105), (317, 105), (309, 96), (298, 86), (287, 96)], '#ee6a2a', 6, 1.1)


def sl_armor(t):                                                           # giant staples clamped over the robe
    for x0, x1, y in ((140, 260, 184), (134, 266, 234), (128, 272, 282)):
        P_ = [(x0, y + 20), (x0, y), (x1, y), (x1, y + 20)]
        t.ln(P_, 19, '#8a5a12', 3, 7, edge=0.9).ln(P_, 12.4, '#ffd04a', 4, 1.4, edge=0.9).ln([(x0 + 6, y - 3), (x1 - 6, y - 3)], 3, '#fff6cc', 5, 0.6, shadow=0)


foe('solara', 1.6, wing_back=sl_back, body=sl_body, armor=sl_armor, scepter=sl_scepter, wing_front=sl_front, head=sl_head)
faces('solara', [(181, 104), (219, 104)], 14, ('frown', 200, 132, 26), moods=('neutral', 'angry', 'hurt'), iris='#e0722a', lid='#c98a4c')


# ------------------------------------------------------------------ the pyramid's skeletons

ROLL = ['#8f6430', '#d9b06a', '#f0d197', '#fbe8bd']                         # papyrus
KRAFT = BOX
CHALK = ['#9a8672', '#e2d3b8', '#f5ead4', '#fffaf0']                       # white card
SOCK = '#38262a'


def bone(t, a, b, w, pal, seed=3, knob=1.0):
    """A long bone with its two double heads."""
    a, b = np.array(a, np.float32), np.array(b, np.float32)
    d = (b - a) / max(1e-3, np.linalg.norm(b - a))
    n = np.array([-d[1], d[0]])
    if knob:
        for c, s in ((a, 1), (b, -1)):
            for k in (-1, 1):
                t.el(*(c + n * k * w * 0.42 + d * s * 1.5), w * 0.50 * knob, w * 0.50 * knob, pal[0], seed, 3.4)
    t.sh([a + n * w * 0.5, b + n * w * 0.5, b - n * w * 0.5, a - n * w * 0.5], pal[0], seed, 4)
    if knob:
        for c, s in ((a, 1), (b, -1)):
            for k in (-1, 1):
                t.el(*(c + n * k * w * 0.42 + d * s * 1.5 - [0.8, 0.8]), w * 0.40 * knob, w * 0.40 * knob, pal[1 if k > 0 else 2], seed + 1, 1)
    t.sh([a + n * w * 0.36, b + n * w * 0.36, b - n * w * 0.36, a - n * w * 0.36], pal[1], seed + 1, 1.2, edge=0.7)
    s = 1 if n[0] + n[1] < 0 else -1
    t.sh([a + n * w * 0.30 * s, b + n * w * 0.30 * s, b - n * w * 0.02 * s, a - n * w * 0.02 * s], pal[2], seed + 2, 0.7, shadow=0.08)


def ribs(t, x, y, pal, n=4, w=44, step=16, seed=3):
    """The spine with its ribs, open on the front."""
    for i in range(n + 1):
        t.el(x, y + i * step, 9, 7.5, pal[0], seed, 3).el(x - 1, y + i * step - 1, 6.6, 5.2, pal[2], seed + 1, 0.8)
    for i in range(n):
        k = 1 - 0.13 * i
        for s in (-1, 1):
            C = [(x + s * 5, y + 4 + i * step), (x + s * w * 0.66 * k, y + 1 + i * step), (x + s * w * k, y + 12 + i * step), (x + s * w * 0.62 * k, y + 19 + i * step)]
            t.ln(C, 10.5, pal[0], seed + i, 3.4, sm=True).ln(np.array(C) - [0.6, 1.2], 6.4, pal[1 if s > 0 else 2], seed + i, 0.9, sm=True, shadow=0.12)


def skull(t, x, y, pal, seed=3, k=1.0, jaw=True):
    """Three-quarter skull looking right; the eyes sit at (x - 14, y + 6) and (x + 32, y + 6)."""
    q = lambda P_: [(x + a * k, y + b * k) for a, b in P_]
    if jaw:
        t.sh(q([(-24, 40), (44, 40), (48, 58), (38, 72), (-10, 72), (-24, 60)]), pal[0], seed, 5, True).sh(q([(-20, 42), (41, 42), (44, 57), (35, 68), (-8, 68), (-20, 58)]), pal[1], seed + 1, 1.2, True)
    C = [(-62, -6), (-52, -46), (-14, -66), (28, -62), (58, -34), (62, 4), (54, 28), (46, 42), (14, 48), (-16, 46), (-34, 34), (-56, 24)]
    t.nest(q(C), pal, seed + 2, (1, 0.93, 0.76, 0.42), (x - 18 * k, y - 26 * k), 7)
    t.sh(q([(18, 20), (25, 30), (20, 34), (12, 31)]), SOCK, 5, 1.6)                                # nose
    for i in range(6):                                                                              # teeth, upper row and lower row
        t.sh(q([(-12 + i * 9.4, 39), (-4 + i * 9.4, 39), (-5 + i * 9.4, 50 - abs(i - 3) * 0.8), (-11 + i * 9.4, 50 - abs(i - 3) * 0.8)]), pal[3], seed + i, 2.2, shadow=0.5)
        if jaw:
            t.sh(q([(-8 + i * 8.4, 52), (-1 + i * 8.4, 52), (-2 + i * 8.4, 60), (-7 + i * 8.4, 60)]), pal[2], seed + i, 1.6, shadow=0.4)


def sockets(t, eyes, r):
    for x, y in eyes:
        t.el(x, y, r * 1.22, r * 1.30, '#7a5638', 3, 1.4, shadow=0, edge=0.2).el(x, y, r * 1.12, r * 1.20, SOCK, 4, 0.6, shadow=0)


def leg(t, a, b, c, pal, w=13, foot=None, seed=3):
    bone(t, a, b, w, pal, seed)
    bone(t, b, c, w * 0.92, pal, seed + 1)
    f = foot or pal
    t.sh([(c[0] - 13, c[1] - 6), (c[0] + 12, c[1] - 8), (c[0] + 30, c[1] + 4), (c[0] + 32, c[1] + 13), (c[0] - 14, c[1] + 13)], f[0], seed, 5, True).sh([(c[0] - 9, c[1] - 3), (c[0] + 11, c[1] - 5), (c[0] + 26, c[1] + 5), (c[0] + 26, c[1] + 9), (c[0] - 10, c[1] + 9)], f[1], seed + 1, 1, True)


def hand(t, x, y, pal, a=0.0, seed=3):
    f = t.turn(x, y, a)
    for i in range(3):
        f.ln([(x - 2, y - 8 + i * 8), (x + 13, y - 9 + i * 8)], 8.4, pal[0], seed + i, 2.6).ln([(x, y - 8.6 + i * 8), (x + 12, y - 9.6 + i * 8)], 4.8, pal[2], seed + i, 0.7, shadow=0.1)
    f.el(x - 4, y, 11, 13, pal[0], seed, 3.4).el(x - 5, y - 1, 8.4, 10.2, pal[1], seed + 1, 1)


def rolled(t, x, y, r_, pal, seed=3):
    """The end of a roll of papyrus: a spiral."""
    t.el(x, y, r_, r_, pal[0], seed, 3).el(x, y, r_ * 0.84, r_ * 0.84, pal[2], seed + 1, 0.9)
    a = np.linspace(0, 4.6 * np.pi, 60)
    t.ln(np.stack([x + np.cos(a) * r_ * 0.76 * (1 - a / 16), y + np.sin(a) * r_ * 0.76 * (1 - a / 16)], 1), r_ * 0.12, pal[0], seed, 0.5, shadow=0, edge=0.2)


def marks(t, pts, col='#a8763c', w=1.9):
    """Little made-up signs written on the papyrus."""
    for i, (x, y) in enumerate(pts):
        g = [[(-5, 3), (-2, -3), (1, 3), (4, -3)], [(-4, -4), (4, -4), (0, 4), (-4, -4)], [(-4, 0), (4, 0)], [(0, -5), (0, 5)], [(-4, 3), (0, -4), (4, 3)]][i % 5]
        t.ln([(x + a, y + b) for a, b in g], w, col, 3, 0.4, shadow=0, edge=0.15)


# --- Esqueleto de Papiro: rolls of papyrus tied with a red ribbon
def ep_body(t):
    leg(t, (128, 288), (118, 334), (116, 382), ROLL)
    leg(t, (166, 288), (176, 334), (174, 382), ROLL, seed=6)
    ribs(t, 146, 200, ROLL)
    for x in (120, 172):
        rolled(t, x, 284, 15, ROLL)
    t.sh([(112, 268), (182, 268), (188, 288), (166, 304), (128, 304), (106, 288)], ROLL[0], 3, 5, True).sh([(116, 271), (178, 271), (182, 287), (163, 299), (131, 299), (112, 287)], ROLL[1], 4, 1.2, True)
    marks(t, [(130, 284), (146, 288), (162, 284)])
    t.sh([(110, 256), (184, 252), (186, 268), (112, 272)], '#8f1f1a', 5, 4).sh([(113, 259), (181, 255), (183, 264), (115, 268)], '#e2574a', 6, 1)
    t.sh([(112, 262), (96, 300), (84, 330), (98, 326), (104, 340), (116, 306), (124, 268)], '#8f1f1a', 5, 4).sh([(114, 266), (100, 302), (91, 322), (102, 319), (106, 330), (114, 304), (120, 270)], '#d84a3c', 6, 1)
    t.el(114, 264, 9, 9, '#8f1f1a', 5, 3).el(113, 263, 6, 6, '#f08a6a', 6, 0.8)
    t.sh([(120, 176), (170, 172), (184, 204), (160, 214), (128, 216), (108, 206)], ROLL[0], 4, 5, True).sh([(123, 180), (167, 176), (177, 201), (158, 208), (130, 210), (114, 202)], ROLL[2], 5, 1.2, True)
    marks(t, [(130, 194), (146, 190), (162, 194)])


def ep_head(t):
    skull(t, 146, 106, ROLL, 3)
    for x, y, a in ((88, 74, -0.5), (100, 56, -0.3)):
        rolled(t, x, y, 11, ROLL, 5)
    t.sh([(82, 88), (92, 58), (150, 42), (200, 62), (211, 84), (150, 66)], '#8f1f1a', 5, 4, True).sh([(88, 82), (96, 62), (150, 47), (196, 65), (204, 77), (150, 59)], '#e2574a', 6, 1, True)
    t.sh([(88, 74), (54, 66), (36, 84), (58, 86), (52, 102), (92, 88)], '#8f1f1a', 5, 4).sh([(86, 77), (56, 71), (45, 81), (64, 82), (60, 93), (90, 85)], '#d84a3c', 6, 1)
    t.leaf([(150, 48)], 62, -1.9, 17, ['#3f8a72'], 5).leaf([(154, 48)], 54, -1.35, 15, ['#6fb88a'], 6)
    marks(t, [(120, 78), (180, 82), (104, 112)], '#c49a58')
    sockets(t, [(132, 112), (178, 112)], 15)


def ep_arm(t, right):
    if right:
        t.ln([(224, 330), (262, 148)], 15, '#6d4320', 3, 5, grain='madeira').ln([(224, 326), (261, 152)], 7, '#c08a50', 4, 1, grain='madeira')          # cardboard hatchet
        t.sh([(238, 206), (246, 160), (276, 140), (300, 150), (304, 186), (290, 214), (264, 218)], KRAFT[0], 3, 7).sh([(243, 202), (250, 164), (276, 146), (294, 154), (298, 185), (286, 208), (264, 212)], KRAFT[2], 4, 1.4)
        t.ln([(296, 152), (301, 186), (288, 210)], 9, '#fff6df', 5, 1.6)
        corrug(t, (244, 200), (251, 166))
        t.ln([(240, 214), (262, 176)], 5, '#8f1f1a', 5, 2).ln([(246, 176), (266, 212)], 5, '#e2574a', 5, 2)
        bone(t, (190, 196), (214, 232), 13, ROLL)
        bone(t, (214, 232), (232, 264), 12, ROLL, 5)
        hand(t, 234, 272, ROLL, -0.3)
    else:
        bone(t, (106, 196), (80, 226), 13, ROLL)
        bone(t, (80, 226), (72, 262), 12, ROLL, 5)
        hand(t, 70, 274, ROLL, 1.6)


foe('esqueleto_papiro', 1.9, body=ep_body, arm_l=lambda t: ep_arm(t, False), head=ep_head, arm_r=lambda t: ep_arm(t, True))
faces('esqueleto_papiro', [(132, 112), (178, 112)], 15, None, moods=('neutral', 'angry'), iris='#6ff0cf', white=SOCK, lid=ROLL[1])
faces('esqueleto_papiro', [(132, 112), (178, 112)], 15, None, moods=('hurt',), mark='#ffeccb')


# --- Guarda de Papelao: folded cardboard, striped headcloth, box-lid shield and a ruler for a sword
def eg_body(t):
    leg(t, (124, 292), (114, 336), (112, 382), KRAFT, 15, ('#1f4a7a', '#3f86c4'))
    leg(t, (170, 292), (182, 336), (180, 382), KRAFT, 15, ('#1f4a7a', '#3f86c4'), 6)
    ribs(t, 146, 226, KRAFT, 3, 36)
    t.sh([(104, 268), (190, 268), (200, 292), (188, 330), (168, 312), (147, 338), (126, 312), (106, 330), (94, 292)], '#173a5e', 3, 5)
    for i, x in enumerate((104, 125, 147, 169, 190)):
        t.sh([(x - 9, 274), (x + 9, 274), (x + 8, 306 + (18 if i == 2 else 4)), (x, 314 + (18 if i == 2 else 4)), (x - 8, 306 + (18 if i == 2 else 4))], ['#ffd04a', '#3f86c4'][i % 2], 4 + i, 2)
    t.sh([(96, 258), (198, 258), (202, 278), (92, 278)], '#8a5a12', 5, 4).sh([(100, 261), (194, 261), (197, 274), (97, 274)], '#ffd04a', 6, 1)
    t.el(147, 268, 10, 10, '#8f1f1a', 5, 2.4).el(146, 267, 6.6, 6.6, '#f0705c', 6, 0.7)
    t.sh([(92, 178), (202, 174), (210, 214), (196, 252), (100, 254), (84, 216)], KRAFT[0], 3, 7).sh([(97, 183), (198, 179), (204, 213), (192, 247), (104, 249), (90, 215)], KRAFT[1], 4, 1.4).sh([(100, 186), (146, 184), (146, 246), (108, 246), (94, 214)], KRAFT[2], 5, 0.9, shadow=0.12)
    t.sh([(140, 181), (156, 180), (156, 248), (140, 248)], '#dcc79c', 6, 1.4, shadow=0.2)
    corrug(t, (100, 249), (194, 247))
    for i, x in enumerate((172, 184)):
        t.sh([(x + 4, 206), (x + 10, 215), (x + 7, 215), (x + 7, 232), (x + 1, 232), (x + 1, 215), (x - 2, 215)], '#7a4e24', 4, 0.8, shadow=0.1)
    for i, (r1, r2, c) in enumerate(((64, 30, '#173a5e'), (59, 26, '#3f86c4'), (50, 20, '#ffd04a'), (41, 14, '#e2574a'), (33, 9, '#fff6df'))):    # collar
        t.sh(ring(148, 172, r1, r2 + 12, 0, np.pi, 30), c, 3 + i, 4 if i == 0 else 1.4)


def eg_head(t):
    N = [(74, 178), (66, 120), (82, 64), (118, 38), (166, 34), (204, 58), (220, 112), (226, 172), (198, 184), (192, 120), (104, 120), (102, 188)]
    t.sh(N, '#173a5e', 3, 7, True)
    for i, (a, b) in enumerate((((84, 64), (72, 178)), ((98, 50), (88, 184)), ((206, 64), (218, 172)), ((196, 54), (206, 178)))):
        t.ln([a, ((a[0] + b[0]) / 2 - (6 if a[0] < 146 else -6), 116), b], 9, ['#ffd04a', '#3f86c4'][i % 2], 4 + i, 1.4, sm=True)
    skull(t, 148, 112, KRAFT, 3, 0.94)
    corrug(t, (128, 178), (178, 178))
    t.sh([(86, 104), (90, 66), (120, 44), (166, 40), (200, 62), (212, 100), (180, 82), (148, 76), (116, 82)], '#173a5e', 5, 6, True)
    for i, x in enumerate((104, 124, 146, 168, 190)):
        y = 58 + abs(x - 148) * 0.24
        t.ln([(148 + (x - 148) * 0.62, 46 + abs(x - 148) * 0.13), (x, y + 24)], 9.6, ['#ffd04a', '#3f86c4'][i % 2], 5 + i, 1.3)
    t.sh([(88, 100), (118, 80), (148, 74), (180, 80), (210, 98), (208, 108), (180, 91), (148, 85), (118, 91), (90, 110)], '#8a5a12', 6, 3, True).sh([(94, 99), (120, 83), (148, 77), (178, 83), (204, 97), (178, 87), (148, 81), (120, 87)], '#ffe07a', 6, 0.8, True)
    t.el(150, 62, 13, 13, '#8a5a12', 6, 3.4).el(149, 61, 9.4, 9.4, '#ffd04a', 6, 1).el(149, 61, 4.4, 4.4, '#e2574a', 6, 0.8)
    sockets(t, [(135, 118), (178, 118)], 14)


def eg_arm(t, right):
    if right:                                                              # sword made of a ruler
        t.sh([(228, 262), (258, 92), (276, 78), (286, 98), (254, 268)], '#8a5a12', 3, 6).sh([(233, 258), (262, 96), (274, 85), (280, 99), (250, 263)], '#ffdf7a', 4, 1.4)
        for i in range(16):
            u = i / 16
            x, y = 236 + 27 * u, 250 - 150 * u
            t.ln([(x, y), (x + (11 if i % 4 == 0 else 6), y + 2)], 1.9, '#5a3512', 3, 0.4, shadow=0, edge=0.1)
        t.ln([(212, 252), (268, 264)], 12, '#173a5e', 4, 5).ln([(214, 251), (266, 262)], 6, '#3f86c4', 5, 1)
        bone(t, (196, 200), (218, 236), 15, KRAFT)
        bone(t, (218, 236), (232, 272), 14, KRAFT, 5)
        hand(t, 234, 282, KRAFT, -0.2)
        t.sh([(176, 180), (210, 176), (222, 198), (206, 216), (180, 208)], '#8a5a12', 5, 5, True).sh([(181, 184), (208, 181), (216, 197), (204, 210), (184, 204)], '#ffd04a', 6, 1.1, True)
    else:                                                                  # shield: the lid of a box
        bone(t, (102, 200), (74, 226), 15, KRAFT)
        bone(t, (74, 226), (62, 262), 14, KRAFT, 5)
        S_ = [(14, 206), (92, 196), (100, 300), (58, 334), (20, 306)]
        t.sh(S_, KRAFT[0], 3, 8).sh([(21, 212), (86, 203), (93, 296), (58, 325), (27, 301)], KRAFT[1], 4, 1.5).sh([(25, 216), (56, 212), (58, 318), (30, 298)], KRAFT[2], 5, 0.9, shadow=0.12)
        t.sh([(14, 246), (96, 238), (97, 252), (15, 260)], '#dcc79c', 5, 1.6, shadow=0.2)
        t.el(56, 254, 25, 25, '#8a5a12', 5, 4).el(55, 253, 20.5, 20.5, '#ffd04a', 6, 1.1).star(55, 253, 17, '#e2574a', 8, 0.5, 1.8).el(55, 253, 6.4, 6.4, '#fff6df', 6, 1)
        t.sh([(94, 180), (120, 178), (124, 204), (104, 216), (86, 202)], '#8a5a12', 5, 5, True).sh([(98, 184), (117, 183), (119, 202), (104, 210), (91, 200)], '#ffd04a', 6, 1.1, True)


foe('esqueleto_guarda', 1.9, body=eg_body, arm_l=lambda t: eg_arm(t, False), head=eg_head, arm_r=lambda t: eg_arm(t, True))
faces('esqueleto_guarda', [(135, 118), (178, 118)], 14, None, moods=('neutral', 'angry'), iris='#ffb13a', white=SOCK, lid=KRAFT[1])
faces('esqueleto_guarda', [(135, 118), (178, 118)], 14, None, moods=('hurt',), mark='#ffeccb')


# --- Escriba Rasurado: white card, black wig, robe full of crossed-out lines and a staff with an inkwell
def es_body(t):
    leg(t, (130, 320), (124, 350), (122, 384), CHALK, 12, ('#5a3512', '#b07a44'))
    leg(t, (168, 320), (174, 350), (174, 384), CHALK, 12, ('#5a3512', '#b07a44'), 6)
    R_ = [(116, 178), (182, 176), (200, 250), (218, 352), (184, 362), (150, 366), (112, 364), (82, 354), (98, 250)]
    t.sh(R_, '#6a5a88', 3, 7, True).nest(R_, ['#d8cde8', '#f3edf8'], 4, (0.94, 0.72), (140, 240), 1.4)
    r = np.random.default_rng(4)
    for i in range(7):
        y = 236 + i * 17
        x0, x1 = 112 - i * 2.4, 184 + i * 3.2
        t.ln([(x0 + r.uniform(0, 8), y), ((x0 + x1) / 2, y + r.uniform(-2, 2)), (x1 - r.uniform(0, 14), y + 1)], 3.4, '#8a7aa8', 3, 0.5, shadow=0, edge=0.1)
        if i % 2:
            t.ln([(x0 + 10, y - 5), (x0 + 34, y + 5), (x0 + 40, y - 5), (x0 + 62, y + 5)], 3, '#26204a', 4, 0.7, shadow=0.1)
    for x, y, R in ((186, 318, 17), (108, 338, 13), (170, 286, 8)):
        t.sh(spiky(x, y, R, R * 0.66, 9, int(x)), '#1c1a40', 5, 1.6, True, shadow=0.2)
    t.sh([(102, 238), (198, 232), (202, 250), (100, 256)], '#1f5a55', 5, 4).sh([(105, 242), (195, 236), (198, 246), (104, 251)], '#4fc0a8', 6, 1)
    for i, (r1, r2, c) in enumerate(((56, 26, '#1f5a55'), (51, 22, '#4fc0a8'), (42, 17, '#ffd04a'), (34, 12, '#fff6df'))):
        t.sh(ring(149, 174, r1, r2 + 12, 0, np.pi, 30), c, 3 + i, 4 if i == 0 else 1.4)
    t.sh([(96, 250), (122, 248), (122, 262), (96, 264)], ROLL[0], 5, 4).sh([(100, 252), (118, 251), (118, 306), (100, 308)], ROLL[2], 5, 3)            # scroll at the belt
    marks(t, [(109, 266), (109, 280), (109, 294)])


def es_head(t):
    W_ = [(80, 172), (74, 112), (86, 64), (122, 38), (170, 38), (208, 62), (222, 110), (222, 166), (196, 172), (188, 116), (110, 116), (108, 178)]
    t.sh(W_, '#141022', 3, 7, True)
    for i in range(5):
        for s, x0 in ((-1, 78), (1, 200)):
            t.ln([(x0 + i * 6.4 + (6 if s < 0 else 0), 92 + abs(i - 2) * 3), (x0 + i * 6.4 + (4 if s < 0 else 2), 164)], 4.4, ['#2c2646', '#443a68'][i % 2], 3 + i, 1, shadow=0.15)
            t.el(x0 + i * 6.4 + (4 if s < 0 else 2), 168, 4, 4.4, ['#ffd04a', '#4fc0a8'][i % 2], 4, 1.8)
    skull(t, 148, 112, CHALK, 3, 0.94)
    t.sh([(88, 108), (90, 70), (120, 46), (170, 44), (204, 66), (212, 102), (180, 88), (148, 84), (116, 88)], '#141022', 5, 6, True)
    for i in range(9):
        x = 100 + i * 12.2
        t.ln([(148 + (x - 148) * 0.56, 50 + abs(x - 148) * 0.14), (x, 82 + abs(x - 148) * 0.24)], 4.6, ['#2c2646', '#443a68'][i % 2], 3 + i, 1, shadow=0.15)
    t.sh([(90, 98), (118, 80), (148, 75), (180, 80), (208, 94), (207, 101), (180, 88), (148, 83), (118, 88), (92, 106)], '#8a5a12', 6, 2.6, True).sh([(97, 97), (120, 83), (148, 78), (178, 83), (202, 94), (178, 86), (148, 81), (120, 86)], '#ffd04a', 6, 0.7, True)
    t.el(149, 77, 8, 8, '#1f5a55', 6, 2.4).el(148, 76, 5, 5, '#8ff0dc', 6, 0.7)
    t.sh([(188, 74), (232, 22), (244, 12), (240, 32), (198, 80)], '#8a2f4a', 5, 3).sh([(192, 73), (234, 24), (238, 26), (197, 76)], '#f08aa4', 6, 0.8)      # quill behind the ear
    sockets(t, [(135, 118), (178, 118)], 14)
    t.sh(spiky(100, 140, 9, 5.5, 8, 5), '#1c1a40', 5, 1.2, True, shadow=0.1)


def es_arm(t, right):
    sl = lambda P_, s: t.sh(P_, '#6a5a88', 4, 6, True).nest(P_, ['#d8cde8', '#f3edf8'], 5, (0.90, 0.62), s, 1.2)
    if right:
        t.ln([(240, 384), (252, 118)], 14, '#5a3512', 3, 5, grain='madeira').ln([(240, 380), (251, 122)], 6.6, '#c98f54', 4, 1, grain='madeira')
        for y in (178, 330):
            t.ln([(240, y), (256, y + 1)], 8, '#ffd04a', 5, 3)
        t.sh([(222, 74), (284, 74), (292, 122), (278, 134), (228, 134), (214, 122)], '#1a2a55', 4, 6).sh([(227, 78), (279, 78), (286, 120), (275, 129), (231, 129), (220, 120)], '#3a5cae', 5, 1.4).sh([(230, 82), (246, 82), (242, 124), (228, 118)], '#8fb4ee', 6, 0.9, shadow=0.1)
        t.sh([(236, 56), (270, 56), (272, 74), (234, 74)], '#1a2a55', 5, 4).el(253, 57, 19, 6.4, '#8a5a12', 5, 3).el(253, 56, 14, 4, '#141022', 6, 0.8)
        t.sh([(253, 56), (262, 20), (286, -2), (284, 24), (264, 56)], '#8a2f4a', 5, 4).sh([(257, 54), (265, 24), (281, 8), (279, 24), (262, 53)], '#f08aa4', 6, 1)
        t.el(253, 104, 11, 11, '#8a5a12', 5, 2.4).el(252, 103, 7, 7, '#ffd04a', 6, 0.8)
        sl([(182, 186), (206, 186), (234, 232), (238, 268), (206, 262), (184, 220)], (196, 204))
        hand(t, 236, 274, CHALK, -0.3)
    else:
        sl([(116, 186), (94, 190), (66, 230), (58, 262), (88, 266), (112, 226)], (94, 206))
        t.sh([(20, 236), (82, 226), (90, 300), (28, 310)], ROLL[0], 3, 4).sh([(24, 241), (79, 232), (85, 296), (32, 305)], ROLL[3], 4, 1.2)               # tablet with the last line scratched out
        marks(t, [(40, 254), (54, 252), (68, 250), (42, 270), (56, 268), (70, 266)], '#26204a', 2.2)
        t.ln([(38, 286), (48, 280), (54, 290), (64, 278), (76, 286)], 4.4, '#b8262a', 4, 1)
        hand(t, 72, 272, CHALK, 2.7)


foe('esqueleto_escriba', 1.9, body=es_body, arm_l=lambda t: es_arm(t, False), head=es_head, arm_r=lambda t: es_arm(t, True))
faces('esqueleto_escriba', [(135, 118), (178, 118)], 14, None, moods=('neutral', 'angry'), iris='#c78cff', white=SOCK, lid=CHALK[1])
faces('esqueleto_escriba', [(135, 118), (178, 118)], 14, None, moods=('hurt',), mark='#ffeccb')


# --- Ladino de Recorte: hood folded out of an air-mail envelope, cloak cut with scissors, paper knife
def stripes(t, a, b, w, n, seed=3):
    """The slanted red and blue border of an air-mail envelope."""
    a, b = np.array(a, np.float32), np.array(b, np.float32)
    d = (b - a) / n
    e = np.array([-d[1], d[0]]) / np.linalg.norm(d) * w / 2
    t.sh([a + e, b + e, b - e, a - e], '#fffaf0', seed, 1.4)
    for i in range(n):
        p = a + d * (i + 0.12)
        t.sh([p + e + d * 0.3, p + e + d * 0.86, p - e + d * 0.56, p - e], ['#d8352e', '#2f62b8'][i % 2], seed + i, 0.7, shadow=0.1)


def el_body(t):
    C_ = [(112, 176), (184, 172), (212, 240), (232, 330), (206, 318), (196, 344), (172, 322), (150, 350), (126, 322), (104, 346), (92, 318), (60, 336), (84, 246)]
    leg(t, (128, 304), (116, 344), (112, 384), CHALK, 13, ('#26304a', '#46557c'))
    leg(t, (168, 304), (182, 344), (182, 384), CHALK, 13, ('#26304a', '#46557c'), 6)
    t.sh(C_, '#123a3a', 3, 7).sh((np.array(C_) - (146, 240)) * 0.94 + (146, 240), '#1f6460', 4, 1.6)
    t.sh([(116, 184), (146, 182), (142, 318), (126, 312), (106, 330), (96, 310), (72, 322), (90, 250)], '#2f8a80', 5, 1, shadow=0.12)
    ribs(t, 158, 204, CHALK, 3, 28, 15)
    t.sh([(104, 262), (202, 256), (206, 272), (102, 280)], '#5a3512', 5, 4).sh([(107, 265), (199, 260), (202, 268), (106, 275)], '#b07a44', 6, 1)
    t.sh([(166, 254), (188, 252), (190, 280), (168, 282)], '#8a5a12', 6, 3).sh([(171, 259), (184, 258), (185, 275), (172, 276)], '#ffd04a', 6, 0.8)
    t.sh([(100, 272), (128, 270), (132, 306), (102, 308)], '#1a2a55', 5, 4).sh([(104, 284), (127, 283), (129, 302), (105, 304)], '#3a5cae', 6, 1).sh([(107, 264), (122, 263), (122, 274), (107, 275)], '#8a5a12', 6, 2.4)      # stolen inkwell
    t.sh([(108, 170), (188, 166), (206, 194), (176, 212), (146, 218), (114, 212), (92, 194)], '#8f1f1a', 5, 6, True).nest([(108, 170), (188, 166), (206, 194), (176, 212), (146, 218), (114, 212), (92, 194)], ['#d8453c', '#ee7a62'], 6, (0.90, 0.60), (134, 186), 1.2)
    t.sh([(96, 196), (70, 214), (48, 250), (66, 246), (70, 262), (100, 222)], '#8f1f1a', 5, 5).sh([(94, 201), (74, 217), (60, 240), (70, 238), (74, 250), (96, 220)], '#d8453c', 6, 1.1)


def el_head(t):
    H_ = [(66, 150), (62, 92), (84, 48), (150, 8), (214, 48), (234, 96), (230, 150), (196, 186), (110, 188)]
    t.sh(H_, '#8a5a2c', 3, 8).sh((np.array(H_) - (148, 104)) * 0.95 + (148, 104), '#d9a765', 4, 1.6)
    t.sh([(72, 146), (68, 94), (88, 52), (146, 18), (140, 60), (98, 100), (96, 168)], '#ecc488', 5, 1, shadow=0.14)
    for a, b in (((74, 96), (146, 20)), ((150, 20), (224, 98))):
        stripes(t, a, b, 13, 8)
    t.el(150, 124, 63, 60, '#241a22', 5, 4)
    skull(t, 152, 122, CHALK, 3, 0.80)
    t.sh([(86, 118), (92, 80), (150, 60), (208, 80), (218, 118), (184, 96), (150, 90), (116, 96)], '#8a5a2c', 6, 6).sh([(91, 109), (96, 83), (150, 65), (204, 83), (212, 109), (184, 90), (150, 84), (116, 90)], '#e0b071', 6, 1.2)
    t.sh([(98, 82), (150, 64), (202, 82), (150, 108)], '#8a5a2c', 6, 4).sh([(104, 82), (150, 67), (196, 82), (150, 103)], '#f3d3a0', 6, 1)       # the flap of the envelope
    t.sh(spiky(150, 99, 14, 12, 9, 4, 1.0), '#7a1218', 6, 4, True).el(149, 98, 9, 9, '#d8352e', 6, 1).star(149, 98, 6, '#ff9a86', 5, 0.46, 0.8)
    sockets(t, [(141, 127), (178, 127)], 12.5)


def el_arm(t, right):
    if right:
        t.sh([(240, 262), (252, 178), (266, 146), (274, 168), (262, 264)], STEEL[0], 3, 5, edge=0.9).sh([(245, 258), (256, 180), (266, 156), (266, 200), (256, 260)], STEEL[2], 4, 1, edge=0.9).sh([(259, 258), (266, 200), (266, 156), (270, 170), (263, 259)], STEEL[3], 5, 0.8, edge=0.9)
        for y in (196, 216, 236):
            t.ln([(249, y + 4), (268, y - 5)], 1.9, STEEL[0], 3, 0.5, shadow=0, edge=0.2)
        t.sh([(232, 256), (270, 260), (266, 304), (236, 302)], '#7a3a08', 4, 5).sh([(236, 260), (265, 263), (262, 299), (240, 298)], '#f0a030', 5, 1.2)
        bone(t, (190, 200), (212, 236), 13, CHALK)
        bone(t, (212, 236), (232, 268), 12, CHALK, 5)
        hand(t, 240, 278, CHALK, -0.2)
        t.sh([(172, 180), (204, 178), (222, 212), (208, 236), (182, 222)], '#123a3a', 5, 5).sh([(177, 184), (201, 183), (215, 212), (206, 228), (186, 217)], '#2f8a80', 6, 1.1)
    else:
        bone(t, (106, 200), (78, 228), 13, CHALK)
        bone(t, (78, 228), (66, 262), 12, CHALK, 5)
        hand(t, 62, 274, CHALK, 1.9)
        t.sh([(122, 180), (92, 182), (68, 214), (82, 238), (112, 224)], '#123a3a', 5, 5).sh([(118, 184), (95, 187), (75, 214), (84, 230), (108, 218)], '#2f8a80', 6, 1.1)


foe('esqueleto_ladino', 1.9, body=el_body, arm_l=lambda t: el_arm(t, False), head=el_head, arm_r=lambda t: el_arm(t, True))
faces('esqueleto_ladino', [(141, 127), (178, 127)], 12.5, None, moods=('neutral', 'angry'), iris='#ffe04a', white=SOCK, lid=CHALK[1])
faces('esqueleto_ladino', [(141, 127), (178, 127)], 12.5, None, moods=('hurt',), mark='#ffeccb')


# ------------------------------------------------------------------ run

def make_foe(job):
    cv2.setNumThreads(1)
    name, part = job
    k, parts = E[name]
    vw, vh = [float(v) for v in re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', open(f'{ROOT}/assets/art/enemies/{name}.svg').read()).groups()]
    Q.tela(round(vw * k) + 2 * MG, round(vh * k) + 2 * MG)
    global W, H
    W, H = L.W, L.H
    res = []
    for bg in (0, 255):
        img = np.full((L.H, L.W, 3), bg, np.float32)
        parts[part](T(img, k))
        res.append(np.clip(img, 0, 255))
    e = Q.cutout(res, f'enemies-{name}.{part}.webp', k, MG)
    return name, part, e, (vw, vh)


if __name__ == '__main__':
    path = f'{Q.OUT}/pecas.json'
    db = json.load(open(path))
    only = sys.argv[1:] or list(E)
    with ProcessPoolExecutor(4) as ex:
        for name, part, e, (w, h) in ex.map(make_foe, [(n, p) for n in only for p in E[n][1]]):
            db.setdefault('enemies/' + name, dict(w=w, h=h, parts={}))['parts'][part] = e
    json.dump(db, open(path, 'w'), indent=1, sort_keys=True)
    print(len(only), 'enemies')
