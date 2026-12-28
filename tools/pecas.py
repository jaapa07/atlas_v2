"""Paints the objects that stand on the floors: assets/pecas/*.webp + pecas.json (run: python tools/pecas.py [names]).

Each keeps the box (viewBox) of the drawing it replaces, so rooms do not change. A recipe is painted twice, over white
and over black: the difference between both gives its exact transparency, whatever tools it used.
"""
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
import pisos_lib as L
import paredes as P
from pisos_lib import *
from paredes import arch, bit, books, column, crystal, cluster, disc, drape, glyph, lantern, line, mushroom, root, rr, shape, star, sun, timber, TEAL, ICE, GOLD

K = 1.25          # pixels per drawing unit
M = 110           # margin around the box, for branches and flags that stick out
OUT = f'{ROOT}/assets/pecas'
KIT = f'{ROOT}/assets/plates/kit'
INK = (58, 38, 36)


def tela(w, h):
    L.size(w, h)
    for mod in (P, sys.modules[__name__]):
        mod.W, mod.H, mod.xx, mod.yy = L.W, L.H, L.xx, L.yy


def box_of(name):
    t = open(f'{ROOT}/assets/art/scenery/{name}.svg').read()
    return [float(v) for v in re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', t).groups()]


def make(name):
    """Returns {part: entry} for the manifest of pieces."""
    base = name.split(':')[0]
    vw, vh = box_of(ALIAS.get(base, base))
    tela(round(vw * K) + 2 * M, round(vh * K) + 2 * M)
    fn = RECIPES[name]
    res = []
    for bg in (0, 255):
        img = np.full((H, W, 3), bg, np.float32)
        fn(img, W / 2, H - M)
        res.append(np.clip(img, 0, 255))
    file = name.replace('/', '-').replace(':', '.') + '.webp'
    return base, name.split(':')[1] if ':' in name else 'main', cutout(res, file, K, M), [vw, vh]


def cutout(res, file, k, margin):
    """From the same picture over black and over white: transparency, contour and tight crop. Returns the manifest entry."""
    a = 1 - (res[1] - res[0]).mean(-1) / 255
    col = res[0] / np.maximum(a, 1e-3)[..., None]
    a = np.clip((a - 0.44) / 0.46, 0, 1)
    col = np.clip(col, 0, 255)
    # a thin warm contour, as in every other cut-out, and colour carried under the transparent pixels
    solid = (a > 0.5).astype(np.uint8)
    d = cv2.distanceTransform(1 - solid, cv2.DIST_L2, 5)
    rim = np.clip(2.1 - d, 0, 1) * (1 - a)
    near = blur((a > 0.8).astype(np.float32), 2)
    under = np.stack([blur(col[..., c] * (a > 0.8), 2) / np.maximum(near, 1e-3) for c in range(3)], -1)
    col = np.where((a > 0.8)[..., None], col, np.where((near > 0.02)[..., None], under, INK))
    inner = np.clip(1.6 - cv2.distanceTransform(solid, cv2.DIST_L2, 5), 0, 1) * 0.5
    col = col * (1 - inner[..., None]) + np.array(INK, np.float32) * inner[..., None]
    A = np.maximum(a, rim)
    col = np.where((d > 0.5)[..., None], np.array(INK, np.float32), col)
    ys, xs = np.where(A > 0.02)
    x0, x1, y0, y1 = max(0, xs.min() - 2), min(L.W, xs.max() + 3), max(0, ys.min() - 2), min(L.H, ys.max() + 3)
    o = np.dstack([np.clip(col, 0, 255)[..., ::-1], A * 255]).astype(np.uint8)[y0:y1, x0:x1]
    cv2.imwrite(f'{OUT}/{file}', o, [cv2.IMWRITE_WEBP_QUALITY, 88])
    return dict(file=file, x=round((x0 - margin) / k, 2), y=round((y0 - margin) / k, 2), w=round((x1 - x0) / k, 2), h=round((y1 - y0) / k, 2))


def cut(img, file, cx, base, h=None, w=None, flip=False, tone=1.0):
    """Puts one of the painted cut-outs on the picture, standing on (cx, base)."""
    p = cv2.imread(f'{KIT}/{file}.webp', -1).astype(np.float32)[..., [2, 1, 0, 3]]
    k = h / p.shape[0] if h else w / p.shape[1]
    p[..., :3] *= p[..., 3:] / 255
    p = cv2.resize(p, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    if flip:
        p = p[:, ::-1]
    x, y = int(cx - p.shape[1] / 2), int(base - p.shape[0])
    X0, Y0, X1, Y1 = max(0, x), max(0, y), min(W, x + p.shape[1]), min(H, y + p.shape[0])
    q = p[Y0 - y:Y1 - y, X0 - x:X1 - x]
    a = np.clip(q[..., 3:] / 255, 0, 1)
    img[Y0:Y1, X0:X1] = img[Y0:Y1, X0:X1] * (1 - a) + q[..., :3] * tone


hexa = tuple_hex_ = P.tuple_hex


def tone(h, k):
    return hexa(rgb(h) * k)


# ------------------------------------------------------------------ plants

def blob(img, x, y, rx, ry, col, seed, thick=5, n=11, depth=0.16):
    """A tuft of foliage: a sheet cut in scallops."""
    r = np.random.default_rng(seed)
    t = np.linspace(0, 2 * np.pi, n * 12, endpoint=False)
    k = 1 - depth * np.abs(np.sin(t * n / 2 + r.random() * 6)) ** 0.7 + 0.05 * np.sin(t * 2 + r.random() * 6)
    return shape(img, np.stack([x + np.cos(t) * rx * k, y + np.sin(t) * ry * k], 1), col, seed, thick, 0.46, 0.55, 'papel', 1.3)


def sprinkle(img, x, y, rx, ry, n, pal, seed, l=(13, 26), w=(7, 12), up=True):
    """Single leaves glued over a tuft, more of them where the light falls."""
    r = np.random.default_rng(seed)
    pal = np.array([rgb(c) for c in pal])
    a, d = r.random(n) * 6.283, np.sqrt(r.random(n))
    Q = np.stack([x + np.cos(a) * d * rx * 0.93, y + np.sin(a) * d * ry * 0.93], 1)
    lit_ = np.clip(0.55 - (Q[:, 0] - x) / rx * 0.35 - (Q[:, 1] - y) / ry * 0.5, 0, 1)
    c = pal[np.clip((lit_ * (len(pal) - 1) + r.normal(0, 0.7, n)).round().astype(int), 0, len(pal) - 1)] * r.uniform(0.92, 1.08, (n, 1))
    ang = np.arctan2(Q[:, 1] - y, Q[:, 0] - x) + r.normal(0, 0.7, n)
    return leaves(img, Q, r.uniform(*l, n), ang, r.uniform(*w, n), c, 0.2, 0.34, seed)


def trunk(img, x, base, w, h, col, seed=1, lean=0.0, roots=True):
    r = np.random.default_rng(seed)
    t = np.linspace(0, 1, 30)
    cx = x + lean * t ** 1.6 + np.sin(t * 5 + seed) * w * 0.06
    hw = w / 2 * (1.0 - 0.42 * t + (0.95 * np.exp(-t * 11) if roots else 0))
    y = base - t * h
    q = np.concatenate([np.stack([cx - hw, y], 1), np.stack([cx + hw, y], 1)[::-1]])
    shape(img, q, col, seed, 6, 0.5, 0.6, 'madeira', 1.7)
    for k in range(7):
        a, b = sorted(r.integers(0, 29, 2))
        if b - a > 5:
            o = r.uniform(-0.75, 0.75)
            line(img, np.stack([cx + hw * o, y], 1)[a:b], 2.2, tone(col, 0.6 if k % 2 else 1.28), 3, 0.6, edge=0.1, shadow=0.1)
    return cx[-1], y[-1]


def broad_tree(img, cx, base, h, pal, bark, seed, blossoms=None, lamps=0, moss=False, n_leaves=520):
    r = np.random.default_rng(seed)
    R = h * 0.27
    tx, ty = trunk(img, cx, base, h * 0.125, h * 0.56, bark, seed, r.uniform(-20, 20))
    for s, a, l in ((-1, 0.9, 0.30), (1, 0.75, 0.32), (-1, 0.35, 0.36), (1, 0.2, 0.38)):      # boughs
        y0 = base - h * (0.36 + 0.05 * r.random())
        root(img, [(cx, y0), (cx + s * h * l * 0.42 * np.sin(a) * 2, y0 - h * l * 0.5), (cx + s * h * l * np.sin(a) * 1.25, y0 - h * l * 0.95)], h * 0.045, h * 0.014, bark, seed + int(a * 10), 4)
    c = [(-0.98, -0.58, 0.72), (1.0, -0.55, 0.70), (-0.55, -1.02, 0.82), (0.62, -1.05, 0.80), (0.0, -0.64, 0.95), (0.02, -1.42, 0.84), (-0.76, -0.24, 0.52), (0.80, -0.22, 0.50), (-0.28, -1.05, 0.62), (0.30, -0.86, 0.60), (-0.05, -1.30, 0.55)]
    oy = base - h * 0.42
    for i, (x, y, k) in enumerate(c):
        X, Y, rx, ry = cx + x * R, oy + y * R, R * k * 0.78, R * k * 0.64
        j = min(len(pal) - 2, i // 3)
        if moss and i < 8:
            for m in range(int(r.integers(2, 5))):
                mx = X + r.uniform(-0.7, 0.7) * rx
                ln = r.uniform(26, 74)
                shape(img, [(mx - 5, Y + ry * 0.6), (mx + 5, Y + ry * 0.6), (mx + r.uniform(-3, 3), Y + ry * 0.75 + ln)], ['#8fae4a', '#a9c25a', '#78993f'][m % 3], seed + m, 2.4)
        blob(img, X, Y, rx, ry, tone(pal[j], r.uniform(0.95, 1.05)), seed * 7 + i, 6, 12)
        sprinkle(img, X, Y, rx, ry, int(n_leaves * k * k * 0.16), pal[j:j + 4], seed + 31 * i)
    if blossoms:
        P_ = [(cx + r.normal(0, 0.62) * R * 1.2, oy - R * 0.72 + r.normal(0, 0.52) * R) for _ in range(46)]
        P_ = [p for p in P_ if ((p[0] - cx) / (R * 1.45)) ** 2 + ((p[1] - oy + R * 0.72) / (R * 1.1)) ** 2 < 1]
        flowers(img, P_, blossoms, seed, (8, 13))
    for i in range(lamps):
        lx, ly = cx + (-1) ** i * R * (0.62 + 0.24 * i), oy + R * (0.42 + 0.12 * i)
        lantern(img, lx, ly + 16, 0.92, '#3b3022')
    if moss:
        for i in range(3):
            mushroom(img, cx - 34 + i * 30, base - 2 - (i % 2) * 5, 0.72 + 0.14 * (i % 2), ['#54c9b4', '#7f7be0', '#e3a13c'][i], seed + i)
    P0 = np.stack([r.uniform(cx - h * 0.13, cx + h * 0.13, 44), np.full(44, base + 2.0) + r.uniform(-4, 3, 44)], 1)
    leaves(img, P0, r.uniform(13, 28, 44), -np.pi / 2 + r.normal(0, 0.5, 44), r.uniform(4, 7, 44), np.array([rgb(pal[2 + i % 3]) for i in range(44)]), 0.3, 0.3, seed)
    return img


MOSS = ['#1f5a48', '#2a6d50', '#3a8255', '#549a58', '#79b25a', '#a4c964']
LEAF = ['#2f6f3a', '#3f8442', '#57994a', '#74b152', '#98c85f', '#c0dc78']
ROSE = ['#a8476f', '#c25c86', '#d9769d', '#ea96b5', '#f6b6cb', '#fcd6e0']


def pine(img, cx, base, h, w, pal, bark, seed, snow=None, tiers=7):
    """Cut in tiers of pointed boughs; with snow, a white sheet lies on each of them."""
    r = np.random.default_rng(seed)
    trunk(img, cx, base, w * 0.13, h * 0.3, bark, seed)
    for i in range(tiers):
        u = i / (tiers - 1)
        y = base - h * (0.13 + 0.72 * u)
        hw = w / 2 * (1 - 0.80 * u ** 1.05)
        ht = h * (0.27 - 0.07 * u)
        for side in range(2):                                              # a darker sheet behind, a lighter one in front
            k = 0.9 if side else 1.0
            n = max(5, int(13 * (1 - 0.6 * u)))
            X = np.linspace(-1, 1, 2 * n + 1)
            ed = np.array([(cx + x * hw * k, y - 15 * (1 - abs(x)) * 0.2 + (13 if j % 2 == 0 else -5) * (1.15 - 0.4 * abs(x)) - abs(x) * 5 + r.uniform(-3, 3) - side * 7) for j, x in enumerate(X)])
            q = np.concatenate([[(cx, y - ht)], [(cx + hw * k * 0.42, y - ht * 0.42)], ed[::-1], [(cx - hw * k * 0.42, y - ht * 0.42)]])
            shape(img, q, tone(pal[min(len(pal) - 1, side + (1 if u > 0.5 else 0))], r.uniform(0.95, 1.05)), seed + 5 * i + side, 5, 0.5, 0.6, 'papel', 1.3)
        N = int(46 * (1 - 0.62 * u))
        xs = r.uniform(-0.9, 0.9, N)
        Q = np.stack([cx + xs * hw * 0.86, y - r.random(N) * ht * 0.62 * (1 - np.abs(xs)) - 3], 1)
        leaves(img, Q, r.uniform(14, 26, N), np.pi / 2 - xs * 1.1 + r.normal(0, 0.2, N), r.uniform(4, 7, N), np.array([rgb(pal[int(v)]) for v in np.clip(1.6 - xs * 1.2 + r.normal(0, 0.8, N), 0, len(pal) - 1)]), 0.1, 0.3, seed + i)
        if snow:
            n = 9
            X = np.linspace(-0.86, 0.80, n)
            low = np.array([(cx + x * hw, y - 12 - (1 - abs(x)) * ht * 0.10 - (9 if j % 2 else -2) + r.uniform(-4, 4)) for j, x in enumerate(X)])
            top = [(cx + hw * 0.36, y - ht * 0.50), (cx, y - ht * 1.0), (cx - hw * 0.38, y - ht * 0.50)]
            Y0 = [tuple(p) for p in low]
            shape(img, Y0 + top, snow[0], seed + 40 + i, 5, 0.42, 0.7, 'neve', 1.1)
            shape(img, [(cx + hw * 0.10, y - ht * 0.32), (cx + hw * 0.70, y - 17), (cx + hw * 0.34, y - ht * 0.44), (cx, y - ht * 0.9)], snow[1], seed + 60 + i, 1, 0.1, 0.4, 'neve')
    return img


def frond(img, x, y, ang, l, pal, seed, bend=1.0, w=30, n=22):
    """A palm or fern leaf: a drooping rib with leaflets on both sides."""
    r = np.random.default_rng(seed)
    t = np.linspace(0, 1, n)
    dx, dy = np.cos(ang), np.sin(ang)
    X = x + dx * l * t
    Y = y + dy * l * t + bend * l * 0.62 * t ** 2.1
    T = np.stack([np.gradient(X), np.gradient(Y)], 1)
    T /= np.hypot(T[:, 0], T[:, 1])[:, None]
    line(img, np.stack([X, Y], 1), 4.6, pal[0], seed, 2)
    Q, LN, A, WD, C = [], [], [], [], []
    for i in range(1, n):
        for s in (-1, 1):
            a = np.arctan2(T[i, 1], T[i, 0]) + s * (0.95 - 0.35 * t[i])
            Q.append((X[i], Y[i]))
            LN.append(w * (0.45 + 1.0 * np.sin(np.pi * min(1, t[i] * 0.86 + 0.14))) * r.uniform(0.9, 1.1))
            A.append(a)
            WD.append(8.6 * (1 - 0.35 * t[i]))
            C.append(rgb(pal[(2 if s < 0 else 1) + int(r.random() < 0.3)]))
    return leaves(img, np.array(Q), np.array(LN), np.array(A), np.array(WD), np.array(C), 0.12, 0.36, seed)


PALM = ['#4f7a34', '#5f9440', '#86b84c', '#aad062']


def r_palmeira(img, cx, base, seed=4):
    r = np.random.default_rng(seed)
    n = 17
    t = np.linspace(0, 1, n + 1)
    X, Y = cx - 36 + 92 * t ** 1.7, base - 6 - t * 470
    for i in range(n):                                                     # rings of the trunk, one inside another
        w = 52 - 24 * t[i]
        c = ['#b98a55', '#a87a48', '#c4965f'][i % 3]
        shape(img, [(X[i] - w / 2 + 3, Y[i] + 4), (X[i] + w / 2 - 3, Y[i] + 4), (X[i + 1] + w / 2 + 3, Y[i + 1] - 2), (X[i + 1] - w / 2 - 3, Y[i + 1] - 2)], c, seed + i, 4, 0.5, 0.7, 'madeira', 1.6)
    tx, ty = X[-1], Y[-1] + 2
    for k, a in enumerate((-0.25, np.pi + 0.22, -0.75, np.pi + 0.80, 0.18, np.pi - 0.12, -1.15, np.pi + 1.25, -1.62)):
        frond(img, tx, ty, a, r.uniform(176, 214) * (0.86 if k > 5 else 1), PALM if k % 2 else ['#3f6d31', '#4f8639', '#76aa46', '#9cc65a'], seed + 9 * k, 0.9 if k < 6 else 0.5, 40)
    for d in ((-15, 12), (11, 15), (-2, 23)):
        disc(img, tx + d[0], ty + d[1], 13, 13, '#8a5a30', 3, 3.4)
    P0 = np.stack([r.uniform(cx - 84, cx + 34, 40), np.full(40, base + 1.0)], 1)
    leaves(img, P0, r.uniform(12, 30, 40), -np.pi / 2 + r.normal(0, 0.55, 40), r.uniform(4, 7, 40), np.array([rgb(['#8aa84a', '#a9bf5c', '#6f9440'][i % 3]) for i in range(40)]), 0.3, 0.3, seed)


def r_samambaia(img, cx, base, pal=('#2f6d48', '#3f8a55', '#62ac60', '#8fcb6c'), seed=3):
    r = np.random.default_rng(seed)
    for k, a in enumerate((-0.32, np.pi + 0.34, -0.78, np.pi + 0.74, -1.12, np.pi + 1.10, -1.5, -1.76)):
        frond(img, cx + r.uniform(-8, 8), base - 4, a, (150, 146, 156, 160, 158, 150, 148, 120)[k], list(pal), seed + k, 0.62 if k < 4 else 0.32, 27, 20)
    P0 = np.stack([r.uniform(cx - 40, cx + 40, 22), np.full(22, base + 1.0)], 1)
    leaves(img, P0, r.uniform(12, 26, 22), -np.pi / 2 + r.normal(0, 0.6, 22), r.uniform(5, 8, 22), np.array([rgb(pal[1 + i % 3]) for i in range(22)]), 0.3, 0.3, seed)
    grass(img, cx, base, 250, 54, ['#3f8436', '#4f9a3f', '#6fb84e', '#8ac85a'], 6, (12, 30))


def rock(img, cx, base, w, h, pal, seed, moss=None, n=13):
    """A boulder folded from one sheet: facets, lighter as they turn to the light (upper left). pal goes from dark to light."""
    from scipy.spatial import Delaunay
    r = np.random.default_rng(seed)
    t = np.linspace(np.pi, 0, n)
    k = r.uniform(0.88, 1.08, n)
    k[[0, -1]] = 1
    out = np.stack([cx + np.cos(t) * w / 2 * k, base - np.sin(t) ** 0.72 * h * k], 1)
    out[[0, -1], 1] = base
    ti = np.linspace(np.pi * 0.95, np.pi * 0.05, max(4, n // 2))
    ring = np.stack([cx - w * 0.05 + np.cos(ti) * w / 2 * r.uniform(0.55, 0.72, len(ti)), base - h * (0.16 + 0.52 * np.sin(ti)) * r.uniform(0.88, 1.1, len(ti))], 1)
    core = np.stack([cx + w * np.array([-0.16, 0.10]), base - h * np.array([0.34, 0.26])], 1)
    foot = np.stack([cx + np.linspace(-0.34, 0.34, max(3, n // 3)) * w, np.full(max(3, n // 3), base)], 1)
    P_ = np.concatenate([out, ring, core, foot])
    Z = np.concatenate([np.zeros(len(out)), r.uniform(0.5, 0.7, len(ring)), [0.95, 0.9], np.full(len(foot), 0.55)]) * min(w, h) * 0.62
    shape(img, out, pal[0], seed, 6, 0.45, 0.6, 'pedra', 1.4)
    m = poly(out)
    pc = np.array([rgb(c) for c in pal])
    for q in Delaunay(P_).simplices:
        A, B, C = P_[q]
        c = (A + B + C) / 3
        if m[min(H - 1, max(0, int(c[1]))), min(W - 1, max(0, int(c[0])))] < 0.5:
            continue
        u, v = np.append(B - A, Z[q[1]] - Z[q[0]]), np.append(C - A, Z[q[2]] - Z[q[0]])
        nn = np.cross(u, v)
        nn *= np.sign(nn[2] or 1) / max(1e-3, np.linalg.norm(nn))
        s = np.clip(0.52 + 0.62 * (nn @ np.array([-0.55, -0.62, 0.0])) + r.normal(0, 0.05), 0, 1) * (len(pal) - 1)
        i = int(min(len(pal) - 2, s))
        shape(img, [A, B, C], tuple_hex_(pc[i] * (1 - s + i) + pc[i + 1] * (s - i)), seed + int(c[0]) % 97, 0.9, 0.08, 0.35, 'pedra', 1.4)
    if moss:
        X = np.linspace(out[2, 0], out[-4, 0], 40)
        up = np.interp(X, out[:, 0], out[:, 1])
        lo = up + h * (0.13 + 0.13 * np.abs(np.sin(np.arange(40) * 0.62)))
        shape(img, np.concatenate([np.stack([X, up - 3], 1), np.stack([X, lo], 1)[::-1]]), moss[0], seed + 20, 4, 0.45, 0.7)
        N = 110
        i = r.integers(0, 40, N)
        Q = np.stack([X[i] + r.uniform(-6, 6, N), up[i] + r.uniform(0, 1, N) * (lo - up)[i]], 1)
        leaves(img, Q, r.uniform(9, 18, N), -np.pi / 2 + r.normal(0, 0.8, N), r.uniform(4, 7, N), np.array([rgb(moss[int(v)]) for v in r.integers(0, len(moss), N)]), 0.3, 0.3, seed)
    return img


def r_pedra_musgo(img, cx, base):
    rock(img, cx, base, 262, 166, ['#5f5d5a', '#7d7a73', '#98958a', '#b3af9f', '#cfcab8'], 5, MOSS[2:])
    flowers(img, [(cx - 74, base - 118), (cx + 10, base - 152), (cx + 58, base - 134)], ['#b9b2ff', '#fff7ea'], 4, (7, 10))
    grass(img, cx, base, 268, 60, ['#3f8436', '#4f9a3f', '#6fb84e', '#8ac85a'], 6, (12, 36))


def r_rocha_tinta(img, cx, base):
    rock(img, cx, base, 440, 268, ['#24405e', '#33587b', '#457599', '#5f94b5', '#86b6cf'], 9, None, 15)
    X = np.linspace(cx - 128, cx + 138, 160)
    r = np.random.default_rng(3)
    u = (X - cx) / 220
    top = base - 262 * (1 - np.abs(u) ** 2.3) + 10
    low = top + 20 + 5 * np.sin(X / 13)
    for x, w, l in ((-96, 13, 74), (-58, 15, 128), (-14, 12, 62), (22, 16, 148), (62, 12, 84), (104, 14, 112)):      # ink running down
        low = low + l * np.exp(-((X - cx - x) / w) ** 4)
    shape(img, np.concatenate([np.stack([X, top], 1), np.stack([X, low], 1)[::-1]]), '#1b2440', 8, 5, 0.45, 0.9)
    line(img, np.stack([X, top + 9], 1)[24:70], 4, '#6f88bd', 3, 0.6, edge=0.2, shadow=0.1)
    for x, l in ((-62, 76), (18, 92)):
        line(img, [(cx + x, base - 214), (cx + x, base - 214 + l)], 3, '#6f88bd', 3, 0.6, edge=0.2, shadow=0.1)
    for x, y, s, c in ((-168, 12, 17, '#f0756a'), (150, 12, 15, '#f7c65d'), (176, 34, 10, '#f7c65d')):
        star(img, cx + x, base - y - 8, s, c, 4, 5, 0.46, 3)
    for x, k in ((-196, 0.8), (118, 1.0), (196, 0.7)):
        frond(img, cx + x, base, -1.4, 58 * k, ['#2f7f74', '#3f9a86', '#5cb79a', '#86d0ac'], int(x) % 97 + 5, 0.1, 13, 12)


def r_coral(img, cx, base, cols=('#ef6f63', '#f59a55'), seed=6):
    r = np.random.default_rng(seed)
    rock(img, cx + 6, base, 240, 56, ['#a8946c', '#c9b48a', '#e2d2a8', '#f3e8c8'], seed, None, 9)

    def grow(x, y, l, a, w, col, dep):
        e = (x + np.sin(a) * l, y - np.cos(a) * l)
        root(img, [(x, y), ((x + e[0]) / 2 + r.uniform(-4, 4), (y + e[1]) / 2), e], w, w * 0.78, col, dep + 3, 4)
        disc(img, e[0], e[1], w * 0.5, w * 0.5, col, dep, 2.5)
        if dep:
            for d in (-0.48, 0.44) if dep > 1 or r.random() < 0.8 else (0.1,):
                grow(e[0], e[1], l * r.uniform(0.70, 0.84), a + d + r.normal(0, 0.10), w * 0.74, col, dep - 1)
        else:
            disc(img, e[0], e[1], w * 0.36, w * 0.36, '#ffe3c2', 3, 1.5)
    grow(cx + 52, base - 30, 58, 0.34, 25, cols[1], 3)
    grow(cx - 26, base - 34, 84, -0.14, 34, cols[0], 3)
    star(img, cx - 98, base - 12, 20, '#f7c65d', 4, 5, 0.46, 3)
    disc(img, cx + 104, base - 14, 17, 13, '#fbe7d2', 5, 3)
    disc(img, cx + 104, base - 14, 8, 7, '#fffdf4', 5, 2)


def r_raiz(img, cx, base):
    """A burrow between roots."""
    r = np.random.default_rng(8)
    t = np.linspace(np.pi, 0, 40)
    for g, c in ((372, '#5b4029'), (344, '#6e4e33'), (316, '#80603f')):
        k = 1 + 0.035 * np.sin(t * 9 + g)
        q = np.stack([cx + np.cos(t) * g * k, base - np.sin(t) ** 0.8 * g * 1.18 * k], 1)
        shape(img, q, c, g, 6, 0.5, 0.6, 'pedra', 1.5)
    q = np.stack([cx + np.cos(t) * 232, base - np.sin(t) ** 0.85 * 300], 1)
    shape(img, q, '#1c130d', 3, 2, 0.2, 0.2)
    for g, c in ((206, '#241910'), (150, '#33231a')):
        q = np.stack([cx + np.cos(t) * g, base - np.sin(t) ** 0.85 * g * 1.24], 1)
        shape(img, q, c, 3, 1, 0.2, 0.2)
    line(img, [(cx, base - 300), (cx, base - 178)], 3, '#0f0a07', 2, 1, edge=0.1)
    P.halo(img, cx, base - 140, 190, '#d98a35', 0.62)
    lantern(img, cx, base - 128, 1.5, '#2c2018')
    for k, (a, b, w) in enumerate(((-1.0, -1.22, 74), (1.0, 1.2, 70), (-0.62, -0.92, 52), (0.60, 0.95, 54), (-0.2, -0.45, 44), (0.24, 0.42, 42))):
        s = np.sign(a)
        y1 = base - 360 + abs(a) * 120
        root(img, [(cx + a * 90, y1 - 26), (cx + a * 190 + s * 40, y1 + 42), (cx + b * 250, base - 130), (cx + b * 268 + s * 22, base + 2)], w, w * 0.52, ['#9a6c44', '#8a5e39', '#a87a4e'][k % 3], 10 + k, 7)
    for k, x in enumerate((-330, -300, 296, 330)):
        mushroom(img, cx + x, base, 1.0 + 0.3 * (k % 2), ['#d8604a', '#54c9b4', '#e3a13c', '#7f7be0'][k], k)
    N = 150
    a = r.uniform(0.12, np.pi - 0.12, N)
    Q = np.stack([cx + np.cos(a) * 356, base - np.sin(a) ** 0.8 * 412 + r.uniform(0, 34, N)], 1)
    leaves(img, Q, r.uniform(14, 30, N), -np.pi / 2 + r.normal(0, 0.8, N), r.uniform(5, 9, N), np.array([rgb(MOSS[int(v)]) for v in r.integers(2, 6, N)]), 0.3, 0.3, 4)


# ------------------------------------------------------------------ ice and stone

def r_cristal(img, cx, base):
    rock(img, cx, base, 330, 70, ['#423f50', '#5c5769', '#7b758a', '#9d97ac'], 5, None, 11)
    cluster(img, cx - 74, base - 26, 1.75, TEAL, 5, 4)
    cluster(img, cx + 84, base - 22, 1.5, ['#6fb6e6', '#a9dcf6', '#eefaff', '#4a8fce'], 9, 4)
    cluster(img, cx + 4, base - 18, 2.9, TEAL, 3, 5)
    for k, x in enumerate((-128, -34, 60, 132)):
        rock(img, cx + x, base, 74, 34, ['#565264', '#747086', '#98929f', '#b7b1bd'], 11 + k, None, 8)


def r_parede_gelo(img, cx, base):
    """A palisade of ice prisms that closes the way."""
    r = np.random.default_rng(5)
    n = 6
    for lay_, (y, k) in enumerate(((0, 1.0), (0, 0.72))):
        for i in range(n - lay_):
            x = cx - 190 + (i + 0.5 + lay_ * 0.5) * 380 / n
            hh = (430 + 40 * np.sin(i * 2.1 + 1)) * k * r.uniform(0.94, 1.04)
            crystal(img, x, base + 4, hh, 92, r.uniform(-0.03, 0.03), [['#86b6ee', '#bfdcfb', '#f4fbff', '#6d94e0'], ['#9fc6f4', '#d3e8fd', '#ffffff', '#86a8ea']][lay_], 7 * i + 50 * lay_)
    for i in range(7):                                                     # cracks and glints
        x, y = cx + r.uniform(-150, 130), base - r.uniform(70, 210)
        line(img, [(x, y), (x + 13, y - 24), (x + 6, y - 40), (x + 22, y - 66)], 2.4, '#ffffff', 3, 0.5, edge=0.1, shadow=0.1)
    t = np.linspace(0, 1, 50)
    X = cx - 226 + t * 452
    shape(img, np.concatenate([np.stack([X, base - 34 - 13 * np.sin(t * 21) - 9 * np.sin(t * 47)], 1), [(cx + 226, base + 3), (cx - 226, base + 3)]]), '#f0f6ff', 9, 5, 0.4, 0.8, 'neve')


def r_coluna(img, cx, base):
    column(img, cx, 116, base - 520, base, '#dfb066', '#1f8f86', 5, 0, 1.36, 'areia')
    for j, c in enumerate(('#b4502c', '#f0d08a', '#1f7f8a')):
        bit(img, cx - 62, base - 446 + j * 17, cx + 62, base - 431 + j * 17, c, j, 3, 2, grain='areia')
    for a in np.linspace(-1, 1, 7):
        shape(img, [(cx + a * 52 - 11, base - 452), (cx + a * 92, base - 540 - 12 * (1 - abs(a))), (cx + a * 52 + 11, base - 452)], '#1f8f86' if int(round((a + 1) * 3)) % 2 else '#f0d08a', 4, 4, grain='areia')
    for j, g in enumerate((0, 2, 6, 4)):
        glyph(img, g, cx, base - 354 + j * 86, 72, ['#8a5a24', '#1f7f8a'][j % 2], j)
    line(img, [(cx + 40, base - 210), (cx + 24, base - 184), (cx + 34, base - 160), (cx + 16, base - 128)], 3, '#7a4f22', 3, 0.8, edge=0.1)


# ------------------------------------------------------------------ furniture

def eyes(img, x, y, r_=6):
    for d in (-1, 1):
        disc(img, x + d * r_ * 1.05, y, r_, r_, '#fffdf4', 3, 1)
        disc(img, x + d * r_ * 1.05 + 1.5, y + 1, r_ * 0.45, r_ * 0.45, '#241a20', 3, 0.5)


def bookcase(img, cx, base, w, h, seed, shelves, wood='#8f5a35', arched=True, extras=True):
    top = base - h
    if arched:
        q = arch(cx, base, w, h, -0.62)
        shape(img, q, wood, seed, 7, 0.5, 0.8, 'madeira', 1.7)
        shape(img, arch(cx, base - 22, w - 46, h - 48, -0.62), '#3a2114', seed, 1, 0.3, 0.2, 'madeira')
    else:
        bit(img, cx - w / 2, top, cx + w / 2, base, wood, seed, 6, 7, 0.8, grain='madeira', force=1.7)
        bit(img, cx - w / 2 + 22, top + 24, cx + w / 2 - 22, base - 22, '#33200f', seed, 2, 1, 0.3, grain='madeira')
    x0, x1 = cx - w / 2 + 25, cx + w / 2 - 25
    step = (h - (92 if arched else 46)) / shelves
    r = np.random.default_rng(seed)
    for j in range(shelves):
        y = base - 24 - j * step
        books(img, x0 + 3, x1 - 3, y, step * 0.86, seed * 9 + j)
        if extras and j in (1, 3 if shelves > 3 else 2):
            eyes(img, x0 + (x1 - x0) * r.uniform(0.25, 0.75), y - step * 0.52)
    inner = rr(x0 - 2, top, x1 + 2, base - 22, 2)
    img *= 1 - (np.clip(blur(shift(1 - inner, 9, 12), 7), 0, 1) * inner * 0.4)[..., None]
    for j in range(shelves):
        y = base - 24 - j * step
        bit(img, x0 - 8, y, x1 + 8, y + 13, tone(wood, 1.12), seed + j, 2, 4, 0.8, grain='madeira', force=1.6)
    bit(img, cx - w / 2 - 9, base - 24, cx + w / 2 + 9, base + 2, tone(wood, 0.88), seed, 4, 5, 0.8, grain='madeira', force=1.6)
    return img


def r_estante_arquivo(img, cx, base):
    bookcase(img, cx, base, 440, 770, 5, 5)
    line(img, arch(cx, base - 24, 418, 742, -0.62), 6, GOLD, 4, 2.4, edge=0.8)
    star(img, cx, base - 742, 25, GOLD, 5, 4)
    for d in (-1, 1):
        disc(img, cx + d * 200, base - 60, 9, 9, GOLD, 4, 3)


def r_estante_porao(img, cx, base):
    bookcase(img, cx, base, 420, 596, 14, 4, '#7d4c2a', False)
    bit(img, cx - 226, base - 610, cx + 226, base - 584, '#8f5a35', 4, 5, 6, 0.8, grain='madeira', force=1.6)
    r = np.random.default_rng(4)
    for k, (x, c) in enumerate(((-150, '#5f8f86'), (-104, '#b98a3e'), (118, '#8d5a72'))):
        w, h = 34, r.uniform(58, 78)
        bit(img, cx + x, base - 610 - h, cx + x + w, base - 610, c, k, 9, 3, 0.9)
        bit(img, cx + x + 8, base - 620 - h, cx + x + w - 8, base - 608 - h, '#c9a877', k, 3, 2)
        bit(img, cx + x + 6, base - 610 - h * 0.62, cx + x + w - 6, base - 610 - h * 0.3, '#f0e2bd', 3, 2, 1)


def r_pilha(img, cx, base):
    r = np.random.default_rng(9)
    y = base
    pal = ['#8f2f2c', '#2f5a6e', '#c08a35', '#39736b', '#5c3a5e', '#b5472f', '#33466e', '#7b4a2c']
    for k in range(7):
        w, h = 360 - k * 26 + r.uniform(-20, 20), r.uniform(36, 50)
        x = cx + r.uniform(-22, 22) - w / 2
        c = pal[k]
        bit(img, x, y - h, x + w, y, tone(c, 0.86), k, 7, 6, 0.8)
        side = k % 2
        a, b = (x + 14, x + w + 4) if side else (x - 4, x + w - 14)
        bit(img, a, y - h + 7, b, y - 7, '#efe0b8', k + 3, 3, 1.4, 0.5)               # the page block
        for j in range(4):
            bit(img, a + 4, y - h + 11 + j * (h - 22) / 4, b - 4, y - h + 12.6 + j * (h - 22) / 4, '#cdb98c', 1, 0, 0.4, 0.1, 0.1)
        bit(img, (x - 2) if side else (x + w - 26), y - h, (x + 28) if side else (x + w + 2), y, c, k + 5, 6, 3, 0.8)
        for d in (0.2, 0.7):
            bit(img, (x + 2) if side else (x + w - 24), y - h + h * d, (x + 25) if side else (x + w - 1), y - h + h * d + 4, GOLD, 2, 0, 0.8)
        y -= h - 1
    shape(img, [(cx - 120, y + 3), (cx - 84, y - 26), (cx + 62, y - 20), (cx + 96, y + 3)], '#f6ecd0', 4, 3)
    shape(img, [(cx - 74, y - 16), (cx - 58, y - 44), (cx + 74, y - 34), (cx + 60, y - 6)], '#fff8e4', 5, 3)
    for j in range(3):
        line(img, [(cx - 44 + j * 3, y - 34 + j * 8), (cx + 46 + j * 2, y - 28 + j * 8)], 2.4, '#8d7a62', 3, 0.4, edge=0.1, shadow=0.1)
    line(img, [(cx + 92, y - 2), (cx + 126, y - 86)], 5, '#d9b56a', 4, 2)
    frond(img, cx + 104, y - 30, -1.18, 84, ['#c9d6e8', '#dfe8f4', '#f4f8fd', '#ffffff'], 5, 0.1, 12, 14)


def r_cortina(img, cx, base):
    drape(img, cx - 196, cx + 196, base - 900, base - 6, '#a41f2f', 5, 0.6, 8, side=-1)
    bit(img, cx - 214, base - 934, cx + 214, base - 886, '#8c1a29', 3, 10, 7, 0.7)
    n = 7
    for i in range(n):
        x = cx - 210 + (i + 0.5) * 420 / n
        t = np.linspace(0, np.pi, 16)
        q = np.stack([x - np.cos(t) * 30, base - 890 + np.sin(t) * 40], 1)
        shape(img, q, '#b52638', i + 3, 4)
        line(img, q, 6, GOLD, i + 3, 2)
        disc(img, x, base - 846, 6, 9, GOLD, i, 2)
    bit(img, cx - 218, base - 900, cx + 218, base - 884, GOLD, 3, 5, 4, 0.8)


def r_vela(img, cx, base):
    disc(img, cx, base - 11, 45, 13, '#b07d2c', 3, 4, edge=0.8)
    disc(img, cx, base - 16, 38, 10, '#e0ae4e', 4, 2, edge=0.8)
    shape(img, [(cx - 6, base - 18), (cx - 10, base - 40), (cx - 5, base - 62), (cx + 5, base - 62), (cx + 10, base - 40), (cx + 6, base - 18)], '#d9a441', 5, 4, edge=0.8)
    disc(img, cx, base - 40, 13, 6, '#f0c566', 5, 3, edge=0.8)
    shape(img, [(cx - 30, base - 74), (cx + 30, base - 74), (cx + 20, base - 58), (cx - 20, base - 58)], '#e0ae4e', 6, 4, edge=0.8)
    bit(img, cx - 17, base - 202, cx + 17, base - 72, '#f6ead0', 7, 6, 4, 0.6)
    for x, a, b in ((-16, 0, 46), (-5, 0, 24), (12, 0, 66)):                # wax running down
        shape(img, [(cx + x - 5, base - 200), (cx + x + 5, base - 200), (cx + x + 4, base - 200 + b), (cx + x, base - 194 + b), (cx + x - 4, base - 200 + b)], '#fffaf0', 3, 2.4, edge=0.7)
    disc(img, cx, base - 202, 17, 6, '#fffaf0', 8, 2)
    line(img, [(cx, base - 200), (cx + 1, base - 214)], 3.4, '#3a2418', 2, 1)
    for rx, ry, dy, c in ((15, 34, 0, '#ff8f24'), (11, 25, 6, '#ffc23f'), (6, 15, 13, '#fff3c4')):
        t = np.linspace(0, 2 * np.pi, 44)
        s = 0.5 - 0.5 * np.cos(t)
        shape(img, np.stack([cx + np.sin(t) * rx * (0.35 + 0.95 * s), base - 232 + dy - ry * np.cos(t)], 1), c, 5, 1, 0, 0.2, force=0.3)


def r_vaso(img, cx, base):
    shape(img, [(cx - 52, base - 74), (cx + 52, base - 74), (cx + 36, base), (cx - 36, base)], '#b9603a', 4, 5, 0.5, 0.7, 'pedra')
    cut(img, 'flor_1', cx + 2, base - 62, w=150)
    bit(img, cx - 60, base - 88, cx + 60, base - 66, '#cc7347', 5, 6, 5, 0.8, grain='pedra')
    for k in range(5):
        glyph(img, 1 if k % 2 else 5, cx - 40 + k * 20, base - 40, 17, '#f0cf9a', k)


def r_arbusto(img, cx, base):
    r = np.random.default_rng(4)
    for i, (x, y, rx, ry) in enumerate(((-74, 48, 74, 54), (78, 46, 72, 52), (0, 74, 86, 66), (-36, 40, 68, 44), (42, 38, 70, 42))):
        blob(img, cx + x, base - y, rx, ry, LEAF[min(3, i // 2 + 1)], i + 3, 5, 11)
        sprinkle(img, cx + x, base - y, rx, ry, 70, LEAF[i // 2:i // 2 + 4], i + 20, (12, 22), (7, 11))
    flowers(img, [(cx + r.normal(0, 62), base - 58 + r.normal(0, 26)) for _ in range(13)], ['#fff7ea', '#f7a8c4', '#ffe07a'], 5, (7, 11))


def r_nuvem(img, cx, base):
    cut(img, 'nuvem_a', cx, base - 8, w=446)


def r_duna(img, cx, base):
    t = np.linspace(0, 1, 90)
    for k, (dx, w, h, sh, c, d) in enumerate(((0, 640, 236, 0.42, '#eec07a', '#c98a48'), (-128, 400, 128, 0.58, '#f4cd8c', '#d29a56'), (150, 350, 96, 0.40, '#f7d59a', '#d8a462'))):
        s = np.clip(t / sh, 0, 1)
        y = np.where(t < sh, s * s * (3 - 2 * s) * (0.35 + 0.65 * s), np.clip(1 - (t - sh) / (1 - sh), 0, 1) ** 1.25)
        X = cx + dx - w / 2 + t * w
        shape(img, np.stack([X, base - h * y], 1), c, 4 + k, 5, 0.45, 0.8, 'areia', 1.4)
        xc = cx + dx - w / 2 + sh * w
        for j in range(1, 6):                                              # wind ripples on the lit side
            u = np.linspace(0.12, 0.92, 40)
            yy_ = np.interp(xc - w * sh * (1 - u) * 0.96, X, h * y) * (1 - j * 0.16)
            line(img, np.stack([xc - w * sh * (1 - u) * 0.96 + j * 5, base - yy_ + 3 * np.sin(u * 22 + j)], 1), 2.4, tone(c, 0.90 if j % 2 else 1.06), 3, 0.5, edge=0.1, shadow=0.05, grain='areia')
        u = np.linspace(0, 1, 40)
        ridge = np.stack([xc + w * (0.13 * u + 0.055 * np.sin(u * 6.283)), base - h * (1 - u) ** 1.1], 1)
        right = np.stack([X[t >= sh], (base - h * y)[t >= sh]], 1)
        shape(img, np.concatenate([right, ridge[::-1]]), d, 14 + k, 1.4, 0.2, 0.5, 'areia', 1.4)


# ------------------------------------------------------------------ houses

def dome(img, cx, y, w, h, col, seed=3, ribs=5):
    t = np.linspace(np.pi, 0, 40)
    q = np.stack([cx + np.cos(t) * w / 2 * (1 + 0.10 * np.sin(t) ** 3), y - np.sin(t) ** 0.8 * h * 0.86 - np.clip(np.sin(t) - 0.9, 0, 1) * h * 1.4], 1)
    s = np.ones_like(img) * rgb(col) * (1.12 - 0.34 * np.clip((xx - cx + w * 0.3) / w, 0, 1))[..., None]
    paste(img, poly(q), s, seed, 6, 0.5, 0.7, tex=True)
    for a in np.linspace(-0.8, 0.8, ribs):
        u = np.linspace(0, 1, 20)
        line(img, np.stack([cx + a * w / 2 * np.cos(u * np.pi / 2) ** 0.7, y - np.sin(u * np.pi / 2) ** 0.8 * h * 0.9], 1), 3, '#e9c76a', seed, 1.4, edge=0.6)
    bit(img, cx - w / 2 - 6, y - 8, cx + w / 2 + 6, y + 8, GOLD, 4, 6, 4, 0.8)
    line(img, [(cx, y - h * 0.98), (cx, y - h * 1.24)], 5, GOLD, 4, 2)
    disc(img, cx, y - h * 1.08, 9, 9, GOLD, 4, 3)


def window(img, cx, y, w, h, seed=3, frame='#d9c39a', glass='#ffd97c'):
    shape(img, arch(cx, y + 6, w + 18, h + 14), frame, seed, 4, 0.45, 0.8, 'pedra')
    shape(img, arch(cx, y, w, h), '#35506e', seed, 1, 0.3, 0.2)
    shape(img, arch(cx, y, w - 6, h - 5), glass, seed, 1, 0, 0.2, force=0.4)
    line(img, [(cx, y - h + 4), (cx, y)], 3, frame, 3, 1, edge=0.3)
    line(img, [(cx - w / 2 + 2, y - h * 0.45), (cx + w / 2 - 2, y - h * 0.45)], 3, frame, 3, 1, edge=0.3)


def door(img, cx, y, w, h, col, seed=3, frame='#d9c39a'):
    shape(img, arch(cx, y, w + 24, h + 16), frame, seed, 5, 0.5, 0.8, 'pedra')
    shape(img, arch(cx, y, w, h), col, seed + 1, 2, 0.4, 0.6, 'madeira', 1.5)
    for a in (-0.25, 0, 0.25):
        line(img, [(cx + a * w, y - h * 0.84), (cx + a * w, y - 3)], 2.4, tone(col, 0.6), 3, 0.7, edge=0.1, shadow=0.1)
    disc(img, cx + w * 0.32, y - h * 0.42, 5, 5, GOLD, 3, 2)


def kite(img, x, y, s, a, b, seed=3, tail=None):
    q = [(x, y - s), (x + s * 0.72, y), (x, y + s * 1.05), (x - s * 0.72, y)]
    shape(img, q, a, seed, 3, 0.4, 0.8)
    shape(img, [q[0], q[1], (x, y)], b, seed + 1, 0.6, 0, 0.4)
    shape(img, [(x, y), q[2], q[3]], b, seed + 2, 0.6, 0, 0.4)


def masonry(img, x0, y0, x1, y1, pal, seed, taper=0.0, joint='#a58e6a'):
    """A block of small ashlar, a little narrower at the top."""
    lab, _ = courses(seed, 24, 32, 40, 66)
    wall, _ = lay(lab, pal, joint, 3, 4, 5, 0.8, seed, 'pedra', 0.035)
    k = (x1 - x0) * taper / 2
    c, w = (x0 + x1) / 2, (x1 - x0) / 2
    m = poly(np.array([(x0, y1), (x0 + k, y0), (x1 - k, y0), (x1, y1)]))
    wall *= (1.08 - 0.30 * np.clip((xx - c + w * 0.4) / (2 * w), 0, 1))[..., None]
    return paste(img, m, wall, seed, 7, 0.5, 0.6)


WHITE = ['#f4ead2', '#efe2c6', '#f8f0dc', '#eadcbd']


def r_casa_pipa(img, cx, base):
    for k, (dx, y, a, b) in enumerate(((-150, 640, '#f2b53a', '#f7d27a'), (8, 694, '#e5533d', '#f7b733'), (150, 630, '#3f86c4', '#8fc3ea'))):
        line(img, [(cx + dx * 0.25, base - 330), (cx + dx * 0.8, base - y + 40), (cx + dx, base - y)], 2.6, '#8d7a62', 3, 0.8, edge=0.1, shadow=0.1)
        kite(img, cx + dx, base - y, 48, a, b, 5 + k)
    masonry(img, cx - 160, base - 262, cx + 160, base, WHITE, 5, 0.05)
    bit(img, cx - 172, base - 276, cx + 172, base - 254, '#e2cfa4', 4, 5, 5, 0.8, grain='pedra')
    dome(img, cx, base - 276, 270, 152, '#3f86c4')
    for d in (-1, 1):
        masonry(img, cx + d * 142 - 36, base - 330, cx + d * 142 + 36, base, WHITE, 9, 0.02)
        dome(img, cx + d * 142, base - 330, 84, 66, '#4f98d2', 6, 3)
        window(img, cx + d * 142, base - 232, 26, 46)
    door(img, cx, base, 74, 132, '#2f6ca8')
    for d in (-1, 1):
        window(img, cx + d * 70, base - 96, 32, 56)
    disc(img, cx, base - 204, 24, 24, '#e2cfa4', 4, 4)
    disc(img, cx, base - 204, 17, 17, '#ffd97c', 4, 1, edge=0.2)
    star(img, cx, base - 204, 15, '#e5533d', 4, 4, 0.34, 1)
    cut(img, 'flor_1', cx - 112, base + 3, w=96)
    cut(img, 'flor_1', cx + 108, base + 3, w=88, flip=True)


def r_torre_vento(img, cx, base):
    masonry(img, cx - 92, base - 620, cx + 92, base, WHITE, 7, 0.34)
    for y in (180, 400):
        bit(img, cx - 98 + y * 0.05, base - y - 12, cx + 98 - y * 0.05, base - y + 8, '#e2cfa4', 4, 5, 5, 0.8, grain='pedra')
    bit(img, cx - 82, base - 640, cx + 82, base - 616, '#e2cfa4', 4, 5, 6, 0.8, grain='pedra')
    for i in range(6):
        bit(img, cx - 78 + i * 28, base - 660, cx - 60 + i * 28, base - 636, '#f4ead2', i, 3, 4, 0.8, grain='pedra')
    masonry(img, cx - 40, base - 712, cx + 40, base - 640, WHITE, 11)
    dome(img, cx, base - 712, 104, 84, '#3f86c4', 5, 3)
    hub = (cx, base - 560)
    for i in range(8):                                                     # paper sails
        a = i * np.pi / 4 + 0.2
        d, n = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
        c = np.array(hub)
        shape(img, np.stack([c + d * 12, c + d * 118 + n * 6, c + d * 104 + n * 52, c + d * 40 + n * 30]), ['#e5533d', '#f7d27a', '#3f86c4', '#fff6e0'][i % 4], i + 4, 4, 0.45, 0.8)
    disc(img, *hub, 17, 17, GOLD, 5, 4, edge=0.9)
    disc(img, *hub, 8, 8, '#fff0c4', 5, 2)
    door(img, cx, base, 66, 116, '#2f6ca8')
    window(img, cx, base - 218, 38, 66)
    window(img, cx, base - 330, 30, 48)
    cut(img, 'flor_1', cx - 74, base + 3, w=84)


def r_palafita(img, cx, base):
    r = np.random.default_rng(6)
    for x in (-206, -84, 84, 206):
        timber(img, cx + x - 14, base - 262, cx + x + 14, base, 5, '#8a5a36', 5)
    for a, b in ((-206, -84), (84, 206), (-84, 84)):
        line(img, [(cx + a, base - 60), (cx + b, base - 210)], 9, '#7a4c2c', 5, 4, grain='madeira')
    bit(img, cx - 262, base - 282, cx + 262, base - 252, '#a87046', 6, 4, 7, 0.8, grain='madeira', force=1.6)
    for i in range(10):
        bit(img, cx - 176 + i * 35, base - 480, cx - 142 + i * 35, base - 280, ['#c25a41', '#b44f38', '#cb6a4c'][i % 3], i, 3, 3, 0.6, grain='madeira', force=1.6)
    bit(img, cx - 184, base - 486, cx + 180, base - 470, '#8a5a36', 5, 3, 4, grain='madeira')
    door(img, cx - 62, base - 280, 66, 128, '#2f6c8a', 4, '#e9d7ae')
    window(img, cx + 66, base - 340, 54, 66, 5, '#e9d7ae')
    # thatched roof in three layers
    for k, (w, y0, y1) in enumerate(((560, 470, 540), (440, 520, 596), (300, 576, 662))):
        X = np.linspace(-1, 1, 41)
        low = np.stack([cx + X * w / 2, base - y0 + 9 * np.abs(np.sin(np.arange(41) * 1.7)) + 4], 1)
        q = np.concatenate([low, [(cx + w * 0.30, base - y1), (cx - w * 0.30, base - y1)]])
        shape(img, q, ['#b98f47', '#cda45a', '#dcb86e'][k], 5 + k, 6, 0.5, 0.7, 'madeira', 1.4)
        N = 80
        x = r.uniform(-0.94, 0.94, N)
        leaves(img, np.stack([cx + x * w / 2 * 0.9, base - y1 + r.uniform(4, (y1 - y0) * 0.6, N)], 1), r.uniform(24, 44, N), np.pi / 2 - x * 0.5, r.uniform(4, 7, N), np.array([rgb(['#a87f3a', '#d6ae62', '#e8c884'][int(v)]) for v in r.integers(0, 3, N)]), 0.05, 0.25, k)
    line(img, [(cx, base - 660), (cx, base - 716)], 5, '#7a4c2c', 3, 2)
    shape(img, [(cx + 2, base - 716), (cx + 66, base - 700), (cx + 2, base - 678)], '#e5533d', 4, 3)
    lantern(img, cx + 176, base - 402, 1.0)
    for i in range(4):                                                     # railing and a drying net
        timber(img, cx + 196 + i * 18, base - 336, cx + 204 + i * 18, base - 280, 4, '#8a5a36', 3)
    bit(img, cx + 186, base - 346, cx + 264, base - 334, '#a87046', 5, 3, 4, grain='madeira')
    for d in (-22, 22):
        line(img, [(cx - 62 + d, base - 256), (cx - 62 + d, base)], 8, '#a87046', 4, 4, grain='madeira')
    for i in range(7):
        line(img, [(cx - 84, base - 30 - i * 34), (cx - 40, base - 30 - i * 34)], 7, '#c08a55', 4, 3, grain='madeira')


# ------------------------------------------------------------------ lantern of the forest, in its parts

def lamp_box(img, cx, y, glass, lit_):
    shape(img, [(cx - 38, y - 44), (cx + 38, y - 44), (cx + 28, y + 40), (cx - 28, y + 40)], glass, 3, 2, 0.3, 0.3, force=0.4)
    if lit_:
        disc(img, cx, y + 6, 15, 24, '#fff6cf', 3, 0.6, shadow=0, edge=0.2, force=0.2)
    for d in (-1, 0, 1):
        line(img, [(cx + d * 38, y - 44), (cx + d * 28, y + 40)], 5, '#5a3d22', 4, 2.4, grain='madeira')
    line(img, [(cx - 33, y - 4), (cx + 33, y - 4)], 4, '#5a3d22', 4, 2, grain='madeira')


def r_lant_post(img, cx, base):
    trunk(img, cx, base, 40, 300, '#7a5230', 5, 0)
    root(img, [(cx + 4, base - 250), (cx + 30, base - 276), (cx + 44, base - 300)], 15, 8, '#7a5230', 4, 4)
    shape(img, [(cx - 66, base - 376), (cx - 14, base - 430), (cx + 14, base - 430), (cx + 66, base - 376)], '#3f7f4c', 5, 5, 0.5, 0.8)
    shape(img, [(cx - 46, base - 392), (cx - 10, base - 428), (cx + 4, base - 428), (cx - 12, base - 392)], '#62a455', 6, 1.4, 0.2, 0.6)
    disc(img, cx, base - 436, 9, 11, GOLD, 4, 3)
    bit(img, cx - 42, base - 292, cx + 42, base - 276, '#5a3d22', 4, 4, 4, grain='madeira')
    mushroom(img, cx - 32, base + 1, 0.8, '#e3a13c', 3)
    r = np.random.default_rng(4)
    leaves(img, np.stack([r.uniform(cx - 48, cx + 48, 26), np.full(26, base + 1.0)], 1), r.uniform(12, 28, 26), -np.pi / 2 + r.normal(0, 0.5, 26), r.uniform(4, 7, 26), np.array([rgb(MOSS[2 + i % 4]) for i in range(26)]), 0.3, 0.3, 4)


RECIPES = {
    'bosque/arvore_musgo': lambda i, x, b: broad_tree(i, x, b, 770, MOSS, '#6d4a2e', 5, None, 1, True, 620),
    'bosque/arvore_musgo_b': lambda i, x, b: broad_tree(i, x, b, 740, ['#24604f', '#33775a', '#4b8d5b', '#6ba55d', '#94bf64', '#bcd67c'], '#7a5434', 12, ['#b9b2ff', '#dcd6ff'], 2, True, 600),
    'bosque/arvore_musgo_c': lambda i, x, b: broad_tree(i, x, b, 780, ['#1d4f4c', '#27635a', '#357b63', '#4c9468', '#6fae6a', '#9cc873'], '#5f4330', 23, None, 0, True, 640),
    'vila/arvore_b': lambda i, x, b: broad_tree(i, x, b, 590, ROSE, '#80553a', 7, ['#fff1f4', '#ffe3ea'], 0, False, 560),
    'espelhos/pinheiro_gelo': lambda i, x, b: pine(i, x, b, 640, 372, ['#1f4f5c', '#2b6670', '#3b7f84', '#5a9c9c'], '#5a4238', 5, ('#f2f7ff', '#c4d7f2')),
    'espelhos/pinheiro_gelo_b': lambda i, x, b: pine(i, x, b, 610, 340, ['#2c3f6e', '#3a5486', '#4d6da0', '#6f90bd'], '#4d3b3c', 11, ('#ffffff', '#cdd6f4'), 6),
    'deserto/palmeira': r_palmeira, 'bosque/samambaia': r_samambaia, 'bosque/pedra_musgo': r_pedra_musgo, 'arquipelago/rocha_tinta': r_rocha_tinta,
    'arquipelago/coral_prop': r_coral, 'arquipelago/coral_prop_b': lambda i, x, b: r_coral(i, x, b, ('#e86f9c', '#a77be0'), 15),
    'bosque/raiz': r_raiz, 'ferrovia/cristal': r_cristal, 'espelhos/parede_gelo': r_parede_gelo, 'deserto/coluna': r_coluna,
    'arquivo/estante': r_estante_arquivo, 'porao/estante': r_estante_porao, 'arquivo/pilha_livros': r_pilha, 'teatro/cortina_prop': r_cortina,
    'porao/vela': r_vela, 'vila/vaso': r_vaso, 'vila/arbusto': r_arbusto, 'cidade/nuvem_prop': r_nuvem, 'deserto/duna': r_duna,
    'cidade/casa_pipa': r_casa_pipa, 'cidade/torre_vento': r_torre_vento, 'arquipelago/palafita': r_palafita,
    'bosque/lanterna:post': r_lant_post, 'bosque/lanterna:off': lambda i, x, b: lamp_box(i, x, b - 334, '#6d7a78', False), 'bosque/lanterna:on': lambda i, x, b: lamp_box(i, x, b - 334, '#ffd45e', True),
}
ALIAS = {'bosque/arvore_musgo_b': 'bosque/arvore_musgo', 'bosque/arvore_musgo_c': 'bosque/arvore_musgo', 'espelhos/pinheiro_gelo_b': 'espelhos/pinheiro_gelo', 'arquipelago/coral_prop_b': 'arquipelago/coral_prop'}


# ------------------------------------------------------------------ second batch: things people made

def nail(img, x, y, k=1.0, col='#d9b46a'):
    disc(img, x, y, 4.2 * k, 4.2 * k, col, 3, 1.8)


def plank(img, x0, y0, x1, y1, col, seed, r=3, thick=4):
    bit(img, x0, y0, x1, y1, col, seed, r, thick, 0.7, grain='madeira', force=1.7)
    q = np.random.default_rng(seed)
    long = (x1 - x0) > (y1 - y0)
    for _ in range(3):                                                     # grain lines
        if long:
            a, y = q.uniform(x0 + 6, x1 - 30), q.uniform(y0 + 5, y1 - 5)
            line(img, [(a, y), (a + 16, y + q.uniform(-1.5, 1.5)), (min(x1 - 5, a + q.uniform(30, 90)), y)], 1.7, tone(col, 0.66), 2, 0.4, edge=0.1, shadow=0.05)
        else:
            a, x = q.uniform(y0 + 6, y1 - 30), q.uniform(x0 + 5, x1 - 5)
            line(img, [(x, a), (x + q.uniform(-1.5, 1.5), a + 16), (x, min(y1 - 5, a + q.uniform(30, 90)))], 1.7, tone(col, 0.66), 2, 0.4, edge=0.1, shadow=0.05)


def grass(img, cx, base, w, n, pal, seed=3, l=(12, 28)):
    r = np.random.default_rng(seed)
    leaves(img, np.stack([r.uniform(cx - w / 2, cx + w / 2, n), np.full(n, base + 1.0)], 1), r.uniform(*l, n), -np.pi / 2 + r.normal(0, 0.5, n), r.uniform(4, 7, n), np.array([rgb(pal[i % len(pal)]) for i in range(n)]), 0.3, 0.3, seed)


def r_barril(img, cx, base):
    h, r0, dr = 206, 60, 17
    v = np.linspace(0, 1, 26)
    hw = r0 + dr * np.sin(np.pi * v)
    Y = base - 4 - v * (h - 14)
    q = np.concatenate([np.stack([cx - hw, Y], 1), np.stack([cx + hw, Y], 1)[::-1]])
    shape(img, q, '#6d4326', 3, 6, 0.5, 0.6, 'madeira')
    n = 7
    for i in range(n):
        a, b = np.sin(np.pi * ((i / n) - 0.5)), np.sin(np.pi * (((i + 1) / n) - 0.5))
        s = np.concatenate([np.stack([cx + hw * a + 1, Y], 1), np.stack([cx + hw * b - 1, Y], 1)[::-1]])
        shape(img, s, tone(['#b9793f', '#a96c37', '#c48548'][i % 3], 1.10 - 0.07 * i), 5 + i, 2, 0.3, 0.8, 'madeira', 1.7)
    for y in (0.13, 0.33, 0.68, 0.88):
        w = r0 + dr * np.sin(np.pi * y) + 3
        X = np.linspace(-1, 1, 30)
        c = base - 4 - y * (h - 14)
        up = np.stack([cx + X * w, c - 7 + 6 * np.sqrt(1 - X * X * 0.98)], 1)
        shape(img, np.concatenate([up, up[::-1] + [0, 13]]), '#5d6470' if y in (0.13, 0.88) else '#6b7380', 4, 3, 0.45, 0.9)
        for u in (-0.72, 0.0, 0.72):
            nail(img, cx + u * w, c + 6 * np.sqrt(1 - u * u) - 1, 0.7, '#c9ced6')
    disc(img, cx, base - h + 8, r0 + 5, 17, '#7d4c2a', 4, 4, grain='madeira')
    disc(img, cx, base - h + 7, r0 - 4, 12, '#c98a4c', 5, 1.5, grain='madeira', force=1.6)
    for d in (-26, 0, 26):
        line(img, [(cx + d, base - h - 3), (cx + d * 1.05, base - h + 17)], 2, '#7d4c2a', 2, 0.6, edge=0.1, shadow=0.05)


def r_caixote(img, cx, base):
    s = 184
    x0, y0 = cx - s / 2, base - s
    bit(img, x0, y0, x0 + s, base, '#6d4326', 3, 5, 6, 0.5, grain='madeira')
    for i in range(5):
        plank(img, x0 + 10, y0 + 10 + i * 33.4, x0 + s - 10, y0 + 40 + i * 33.4, ['#d09a5c', '#c48c4f', '#dba768'][i % 3], 5 + i, 2, 2)
    for a in ((x0 + 18, base - 18, x0 + s - 18, y0 + 18),):
        d = np.array([a[2] - a[0], a[3] - a[1]], np.float32)
        d /= np.hypot(*d)
        n = np.array([-d[1], d[0]]) * 13
        p, q = np.array(a[:2]), np.array(a[2:])
        shape(img, [p - n, q - n, q + n, p + n], '#b67b42', 8, 4, 0.5, 0.8, 'madeira', 1.7)
    for (a, b, c, d) in ((x0, y0, x0 + 24, base), (x0 + s - 24, y0, x0 + s, base), (x0, y0, x0 + s, y0 + 24), (x0, base - 24, x0 + s, base)):
        plank(img, a, b, c, d, '#b97f45' if c - a > 30 else '#a86f39', int(a + b) % 90 + 3, 3, 5)
    for X in (x0 + 12, x0 + s - 12):
        for Y in (y0 + 12, base - 12):
            nail(img, X, Y)
    bit(img, cx - 66, base - 74, cx - 14, base - 36, '#f3e6c4', 6, 2, 2, 0.8)
    star(img, cx - 40, base - 55, 15, '#d8483a', 3, 4, 0.34, 1)
    shape(img, [(cx + 34, y0 + 42), (cx + 56, y0 + 68), (cx + 43, y0 + 68), (cx + 43, y0 + 96), (cx + 25, y0 + 96), (cx + 25, y0 + 68), (cx + 12, y0 + 68)], '#c9412f', 4, 1.6, 0.3, 0.6)


def r_placa(img, cx, base):
    timber(img, cx - 12, base - 176, cx + 12, base, 5, '#8a5a34', 5)
    y0, y1 = base - 276, base - 176
    q = [(cx - 98, y0 + 6), (cx + 52, y0), (cx + 104, (y0 + y1) / 2), (cx + 52, y1), (cx - 98, y1 - 4), (cx - 84, (y0 + y1) / 2)]
    shape(img, q, '#8a5a34', 3, 6, 0.5, 0.7, 'madeira', 1.7)
    k = np.array([cx, (y0 + y1) / 2])
    shape(img, (np.array(q) - k) * [0.91, 0.82] + k, '#dba765', 5, 2, 0.3, 0.8, 'madeira', 1.7)
    disc(img, cx - 38, k[1], 33, 33, GOLD, 4, 4, edge=0.8)
    disc(img, cx - 38, k[1], 26, 26, '#fff6df', 5, 1.4)
    star(img, cx - 38, k[1], 24, '#2f6ca8', 4, 4, 0.30, 1.4)
    shape(img, [(cx - 44, k[1]), (cx - 38, k[1] - 22), (cx - 32, k[1])], '#d8483a', 4, 1)
    shape(img, [(cx + 4, k[1] - 7), (cx + 38, k[1] - 7), (cx + 38, k[1] - 20), (cx + 70, k[1]), (cx + 38, k[1] + 20), (cx + 38, k[1] + 7), (cx + 4, k[1] + 7)], '#8c3a26', 4, 2, 0.3, 0.7)
    for x, y in ((cx - 80, y0 + 14), (cx + 46, y0 + 11), (cx - 80, y1 - 13), (cx + 46, y1 - 11)):
        nail(img, x, y, 0.8)
    grass(img, cx, base, 86, 34, LEAF[1:], 4)
    cut(img, 'flor_1', cx + 24, base + 3, w=62)


def r_poste(img, cx, base):
    iron = '#33406b'
    for w, y0, y1 in ((66, 0, 14), (52, 14, 28), (36, 28, 58)):
        bit(img, cx - w / 2, base - y1, cx + w / 2, base - y0, iron, 4, 4, 4, 0.8)
    shape(img, [(cx - 11, base - 56), (cx + 11, base - 56), (cx + 6, base - 372), (cx - 6, base - 372)], '#3d4c7d', 5, 4, 0.5, 0.8)
    for y, w in ((78, 17), (150, 13), (298, 12), (372, 17)):
        bit(img, cx - w, base - y - 5, cx + w, base - y + 5, GOLD, 4, 4, 3, 0.9)
    for s in (-1, 1):                                                      # curls that hold the lamp
        u = np.linspace(0, 1, 30)
        line(img, np.stack([cx + s * (6 + 34 * np.sin(u * 2.6)), base - 318 - 52 * u + 14 * np.sin(u * 5)], 1), 5, iron, 4, 2.4, edge=0.7)
        disc(img, cx + s * 23, base - 366, 6, 6, GOLD, 3, 2)
    bit(img, cx - 30, base - 386, cx + 30, base - 374, iron, 4, 4, 4, 0.8)
    shape(img, [(cx - 27, base - 386), (cx + 27, base - 386), (cx + 36, base - 448), (cx - 36, base - 448)], iron, 5, 4, 0.5, 0.8)
    shape(img, [(cx - 21, base - 391), (cx + 21, base - 391), (cx + 29, base - 443), (cx - 29, base - 443)], '#ffd56a', 5, 1, 0.1, 0.3, force=0.4)
    disc(img, cx, base - 416, 12, 18, '#fff6cf', 3, 0.6, shadow=0, edge=0.2, force=0.2)
    for d in (-1, 1):
        line(img, [(cx + d * 8, base - 390), (cx + d * 11, base - 444)], 4, iron, 4, 1.6, edge=0.6)
    shape(img, [(cx - 44, base - 446), (cx + 44, base - 446), (cx + 14, base - 478), (cx - 14, base - 478)], '#d8483a', 6, 5, 0.5, 0.8)
    shape(img, [(cx - 32, base - 451), (cx - 11, base - 474), (cx + 2, base - 474), (cx - 8, base - 451)], '#ef7a5e', 6, 1, 0.1, 0.5)
    disc(img, cx, base - 484, 8, 10, GOLD, 4, 3, edge=0.9)
    grass(img, cx, base, 92, 26, LEAF[1:], 4, (9, 20))


def r_laje(img, cx, base):
    """Six carved flagstones, seen from above."""
    r = np.random.default_rng(6)
    y0 = base - 500
    for k in range(6):
        x, y = cx - 400 + 134 + (k % 3) * 266, y0 + 125 + (k // 3) * 250
        j = r.uniform(-7, 7, (8, 2))
        a, b = 116, 106
        o = np.array([(-a, -b + 20), (-a + 20, -b), (a - 20, -b), (a, -b + 20), (a, b - 20), (a - 20, b), (-a + 20, b), (-a, b - 20)]) + j
        shape(img, o + [x, y], '#a87c47', k, 9, 0.55, 0.6, 'pedra', 1.5)
        shape(img, o * 0.93 + [x - 2, y - 4], ['#e4bd80', '#dcb274', '#ecc88e'][k % 3], k + 9, 3, 0.35, 0.9, 'pedra', 1.6)
        shape(img, o * 0.74 + [x - 2, y - 3], '#d2a565', k + 3, 0.8, 0.1, 0.5, 'pedra', 1.5)
        glyph(img, [6, 0, 2, 5, 1, 4][k], x - 2, y - 3, 128, '#1f8f8c', k)


def r_areia(img, cx, base):
    """Quicksand: rings of sand going down in a spiral."""
    cy = base - 250
    for i, (k, c) in enumerate(((1.0, '#e9bd76'), (0.86, '#dca863'), (0.72, '#cd9450'), (0.57, '#bb803f'), (0.42, '#a66c31'), (0.27, '#8c5726'), (0.13, '#6d401b'))):
        t = np.linspace(0, 2 * np.pi, 120)
        w = 1 + 0.035 * np.sin(t * 5 + i * 1.4) + 0.02 * np.sin(t * 9 + i)
        q = np.stack([cx + np.cos(t) * 392 * k * w + i * 3, cy + np.sin(t) * 242 * k * w + i * 5], 1)
        shape(img, q, c, i + 3, 5 if i == 0 else 3, 0.4 if i == 0 else 0.1, 0.8, 'areia', 1.5)
    for s in range(3):
        t = np.linspace(0.6, 10.5, 200)
        rr_ = 0.97 - t / 11.6
        line(img, np.stack([cx + 8 + np.cos(t + s * 2.09) * 380 * rr_, cy + 12 + np.sin(t + s * 2.09) * 232 * rr_], 1), 6, '#f6d79b', s, 1.6, edge=0.6, shadow=0.2, grain='areia')
    pebbles(img, [(cx + np.cos(a) * 350, cy + np.sin(a) * 212) for a in np.linspace(0.2, 6, 9)], ['#cfa66a', '#b98d55'], 4, (6, 12))
    line(img, [(cx + 60, cy + 20), (cx + 130, cy - 46)], 9, '#8a5a34', 3, 4, grain='madeira')


def r_sol_base(img, cx, base):
    column(img, cx, 128, base - 150, base, '#dcae68', '#1f8f86', 5, 0, 1.3, 'areia')
    glyph(img, 0, cx, base - 72, 74, '#a8641f', 4)
    disc(img, cx, base - 158, 148, 40, '#b98743', 4, 7, grain='areia')
    disc(img, cx, base - 166, 144, 37, '#e8c286', 5, 3, grain='areia', force=1.5)
    disc(img, cx, base - 166, 116, 28, GOLD, 5, 1.6, edge=0.8)
    disc(img, cx, base - 166, 108, 25, '#f6dba6', 6, 0.8, grain='areia', force=1.5)
    for a in np.linspace(0, 2 * np.pi, 13)[:-1]:
        shape(img, np.stack([cx + np.cos(a + np.array([-0.05, 0.05, 0.0])) * np.array([128, 128, 106]), base - 166 + np.sin(a + np.array([-0.05, 0.05, 0.0])) * np.array([32, 32, 25])], 1), '#1f7f8a', 3, 1, 0.2, 0.6)


def r_sol(img, cx, base, tipx, shadow, gem):
    shape(img, [(cx - 6, base - 168), (cx + 6, base - 160), (cx + shadow, base - 166 + abs(shadow) * 0.07 - 4)], '#a9793d', 3, 0.6, 0, 0.2, 'areia')
    shape(img, [(cx - 20, base - 160), (cx + 34, base - 160), (cx + tipx, base - 262)], '#c9702a', 4, 5, 0.5, 0.8, 'madeira', 1.4)
    shape(img, [(cx - 12, base - 164), (cx + 8, base - 164), (cx + tipx - 1, base - 248)], '#ee9a48', 5, 1, 0.1, 0.6)
    if gem:
        disc(img, cx + tipx, base - 266, 12, 12, '#2fb8a8', 4, 3, edge=0.9)
        disc(img, cx + tipx - 3, base - 270, 4, 4, '#d8fff4', 3, 0.6)


def r_tenda(img, cx, base):
    h, w = 440, 496
    apex = np.array([cx, base - h])
    for i in range(8):                                                     # striped cloth, each strip a sheet
        a, b = -1 + i / 4, -1 + (i + 1) / 4
        c = '#1f9a94' if i % 2 else '#fbeed2'
        sag = lambda u: np.array([cx + u * w / 2, base - 6 + 12 * (1 - abs(u))])
        P0, P1 = sag(a), sag(b)
        n = np.linspace(0, 1, 12)[:, None]
        L_ = apex + (P0 - apex) * n + np.array([1, 0]) * (18 * np.sign(a + 1e-3) * np.sin(n * np.pi) * -abs(a))
        R_ = apex + (P1 - apex) * n + np.array([1, 0]) * (18 * np.sign(b - 1e-3) * np.sin(n * np.pi) * -abs(b))
        k = 1.06 - 0.26 * max(0, (a + b) / 2) - (0.05 if i % 2 else 0)
        shape(img, np.concatenate([L_, R_[::-1]]), tone(c, k), i + 3, 5, 0.45, 0.8, 'papel', 1.3)
    q = np.stack([cx + np.array([-86, -64, -30, 0, 30, 64, 86]), base - np.array([0, 116, 190, 226, 190, 116, 0])], 1)
    shape(img, q, '#3c2413', 5, 1.4, 0.4, 0.2)
    P.halo(img, cx, base - 60, 120, '#ffb24e', 0.75)
    lantern(img, cx, base - 128, 1.0, '#2c2018')
    for s in (-1, 1):                                                      # curtains tied back
        shape(img, [(cx, base - 226), (cx + s * 34, base - 180), (cx + s * 66, base - 104), (cx + s * 58, base - 78), (cx + s * 92, base), (cx + s * 122, base), (cx + s * 92, base - 118), (cx + s * 40, base - 206)], '#c9412f', 6, 4, 0.5, 0.8)
        disc(img, cx + s * 68, base - 86, 9, 9, GOLD, 4, 3)
    t = np.linspace(0, 1, 60)
    for s in (-1, 1):                                                      # scalloped trim
        A = apex + (np.array([cx + s * w / 2, base - 6]) - apex) * t[:, None]
        A[:, 0] += -s * 18 * np.sin(t * np.pi)
        line(img, A, 8, GOLD, 4, 3, edge=0.8)
    for i in range(12):
        x = cx - w / 2 + (i + 0.5) * w / 12
        if abs(x - cx) > 96:
            shape(img, [(x - 19, base - 22), (x + 19, base - 22), (x + 12, base - 4), (x, base + 2), (x - 12, base - 4)], '#e2a33c' if i % 2 else '#c9412f', i, 3, 0.4, 0.8)
    line(img, [(cx, base - h + 6), (cx, base - h - 54)], 6, '#8a5a34', 4, 3)
    shape(img, [(cx + 2, base - h - 54), (cx + 62, base - h - 38), (cx + 2, base - h - 18)], '#c9412f', 4, 3)
    disc(img, cx, base - h - 58, 7, 7, GOLD, 3, 3)
    shape(img, [(cx - 104, base + 2), (cx - 84, base - 16), (cx + 84, base - 16), (cx + 104, base + 2)], '#8c2f3a', 5, 3, 0.4, 0.8)
    line(img, [(cx - 88, base - 7), (cx + 88, base - 7)], 4, '#f0c566', 3, 0.8)


def r_refletor(img, cx, base):
    iron = '#2f3446'
    top = (cx, base - 392)
    for x in (-122, 0, 122):
        line(img, [top, (cx + x, base - 6)], 11, iron, 4, 4, edge=0.8)
        disc(img, cx + x, base - 6, 11, 7, '#1d2130', 3, 3)
    line(img, [(cx - 62, base - 196), (cx + 62, base - 196)], 6, '#474e66', 4, 3, edge=0.7)
    disc(img, cx, base - 392, 19, 14, GOLD, 4, 4, edge=0.9)
    A = np.array([cx + 10, base - 500])
    d, n = np.array([-0.94, 0.34]), np.array([0.34, 0.94])                 # points to the left and down
    P_ = lambda u, v: A + d * u + n * v
    line(img, [P_(16, 92), (cx, base - 392), P_(-60, 78)], 9, iron, 4, 3, edge=0.7)
    shape(img, [P_(-92, -52), P_(-104, -20), P_(-104, 24), P_(-92, 56), P_(80, 74), P_(80, -74)], '#c98d2d', 5, 7, 0.5, 0.9)
    shape(img, [P_(-92, -52), P_(-100, -22), P_(80, -22), P_(80, -74)], '#efbf57', 5, 1, 0.1, 0.6)
    for u in (-66, -40, -14):                                              # vents
        shape(img, [P_(u, -46), P_(u + 9, -47), P_(u + 9, 44), P_(u, 43)], '#8f5f1d', 4, 1, 0.2, 0.4)
    shape(img, [P_(66, -84), P_(86, -84), P_(86, 84), P_(66, 84)], '#e6ad3e', 4, 5, 0.5, 0.9)
    q = np.stack([P_(88 + np.cos(a) * 18, np.sin(a) * 72) for a in np.linspace(0, 2 * np.pi, 40)])
    shape(img, q, '#6f7f95', 5, 2, 0.3, 0.6)
    shape(img, [P_(88, -78), P_(142, -112), P_(150, -70), P_(100, -52)], iron, 6, 4, 0.5, 0.8)
    shape(img, [P_(88, 78), P_(140, 108), P_(148, 66), P_(100, 52)], iron, 7, 4, 0.5, 0.8)


def r_refletor_lit(img, cx, base):
    A = np.array([cx + 10, base - 500])
    d, n = np.array([-0.94, 0.34]), np.array([0.34, 0.94])
    P_ = lambda u, v: A + d * u + n * v
    for a in np.linspace(-0.8, 0.8, 7):                                    # paper rays
        shape(img, [P_(104, a * 58 - 7), P_(104, a * 58 + 7), P_(150 + 14 * (1 - abs(a)), a * 104)], '#ffe28a', 3, 2, 0.2, 0.4, force=0.4)
    for k, c in ((1.0, '#ffc94f'), (0.78, '#ffe48f'), (0.5, '#fffbe0')):
        q = np.stack([P_(90 + np.cos(a) * 18 * k, np.sin(a) * 72 * k) for a in np.linspace(0, 2 * np.pi, 40)])
        shape(img, q, c, 5, 1, 0.1, 0.4, force=0.3)


def r_poltronas(img, cx, base):
    bit(img, cx - 398, base - 26, cx + 398, base - 8, '#7d4c2a', 3, 4, 6, 0.8, grain='madeira')
    for i in range(4):
        x = cx - 300 + i * 200
        back = np.array([(-78, -96), (-82, -250), (-62, -318), (-24, -346), (24, -346), (62, -318), (82, -250), (78, -96)], np.float32)
        shape(img, back + [x, base], GOLD, i, 7, 0.5, 0.9)
        shape(img, back * [0.90, 0.955] + [x, base - 7], '#9c1c2f', i + 4, 3, 0.4, 0.7, 'papel', 1.4)
        shape(img, back * [0.62, 0.80] + [x, base - 40], '#bb2b3f', i + 5, 3, 0.35, 0.9, 'papel', 1.4)
        for dx, dy in ((-28, -262), (28, -262), (0, -222), (-28, -182), (28, -182)):
            for s in (-1, 1):
                line(img, [(x + dx, base + dy), (x + dx + s * 22, base + dy + 30)], 2, '#7c1524', 2, 0.5, edge=0.1, shadow=0.1)
            disc(img, x + dx, base + dy, 5, 5, '#e3b04b', 3, 2)
        star(img, x, base - 318, 15, GOLD, 4, 5, 0.46, 2)
        t = np.linspace(-1, 1, 20)
        seat = np.concatenate([np.stack([x + t * 76, base - 128 - 12 * (1 - t * t)], 1), np.stack([x + t[::-1] * 80, np.full(20, base - 66.0) + 10 * (1 - t * t)], 1)])
        shape(img, seat, '#a92438', i + 6, 6, 0.5, 0.9, 'papel', 1.4)
        shape(img, np.concatenate([np.stack([x + t * 70, base - 126 - 10 * (1 - t * t)], 1), np.stack([x + t[::-1] * 70, np.full(20, base - 106.0)], 1)]), '#d24a58', i + 7, 1, 0.1, 0.6)
    for i in range(5):
        x = cx - 400 + i * 200 + (14 if i == 0 else -14 if i == 4 else 0)
        bit(img, x - 13, base - 150, x + 13, base - 2, '#8a5a34', i, 5, 5, 0.8, grain='madeira', force=1.6)
        bit(img, x - 18, base - 170, x + 18, base - 146, '#a86f39', i + 3, 9, 5, 0.9, grain='madeira', force=1.6)
        disc(img, x, base - 120, 8, 8, GOLD, 4, 3)


def r_painel_frame(img, cx, base):
    for s in (-1, 1):
        timber(img, cx + s * 210 - 9, base - 478, cx + s * 210 + 9, base, 4, '#8a5a34', 5)
        bit(img, cx + s * 210 - 34, base - 12, cx + s * 210 + 34, base, '#7d4c2a', 3, 4, 4, grain='madeira')
        line(img, [(cx + s * 210, base - 90), (cx + s * 236, base - 6)], 7, '#7d4c2a', 3, 3, grain='madeira')
    timber(img, cx - 226, base - 496, cx + 226, base - 470, 6, '#a86f39', 7)
    for s in (-1, 1):
        disc(img, cx + s * 226, base - 483, 13, 13, GOLD, 4, 5, edge=0.9)
        for d in (150, 60):
            disc(img, cx + s * d, base - 483, 8, 8, '#6b7380', 4, 3)


def r_painel_flat(img, cx, base):
    x0, x1, y0, y1 = cx - 184, cx + 184, base - 446, base - 22
    for x in (cx - 150, cx + 150):
        line(img, [(x, base - 476), (x, y0 + 4)], 3.4, '#d9c08a', 3, 1.4)
    bit(img, x0, y0, x1, y1, GOLD, 3, 4, 6, 0.9)
    k = np.clip((yy - y0) / (y1 - y0), 0, 1)[..., None]
    paste(img, rr(x0 + 9, y0 + 9, x1 - 9, y1 - 9, 2), rgb('#232a66') * (1 - k) + rgb('#7a4f9e') * k, 4, 1, 0.2, 0.3)
    r = np.random.default_rng(4)
    P.halo(img, cx + 92, y0 + 86, 110, '#ffe9b0', 0.5)
    disc(img, cx + 92, y0 + 86, 44, 44, '#ffeeb8', 4, 2)
    for dx, dy, q in ((-10, -8, 9), (12, 10, 7), (-14, 16, 5)):
        disc(img, cx + 92 + dx, y0 + 86 + dy, q, q, '#f0d488', 3, 0.7)
    for _ in range(22):
        u, v = r.uniform(x0 + 28, x1 - 28), r.uniform(y0 + 26, y0 + 220)
        if np.hypot(u - cx - 92, v - y0 - 86) > 66:
            star(img, u, v, r.uniform(5, 12), '#ffe9a8', 3, int(r.choice([4, 5])), 0.4, 1.4)
    for i, (h, c) in enumerate(((236, '#3d3a7d'), (186, '#4f4592'), (140, '#6a55a8'), (92, '#37306a'))):     # hills
        X = np.linspace(x0 + 9, x1 - 9, 60)
        Y = y1 - h - 26 * np.sin((X - x0) / (54 + 13 * i) + i * 1.9)
        shape(img, np.concatenate([np.stack([X, Y], 1), [(x1 - 9, y1 - 9), (x0 + 9, y1 - 9)]]), c, i + 5, 4, 0.45, 0.7)
    for x, h, c in ((-132, 120, '#241f4a'), (-96, 88, '#2b2557'), (128, 108, '#241f4a')):
        for j in range(3):
            w = 60 - j * 14
            y = y1 - 50 - j * h * 0.30
            shape(img, [(cx + x - w / 2, y), (cx + x + w / 2, y), (cx + x, y - h * 0.5)], c, j + 3, 2, 0.35, 0.7)
    for x in (-40, 34):                                                    # houses with lit windows
        bit(img, cx + x - 22, y1 - 66, cx + x + 22, y1 - 20, '#2b2557', 3, 2, 3)
        shape(img, [(cx + x - 30, y1 - 64), (cx + x + 30, y1 - 64), (cx + x, y1 - 96)], '#8c3a5a', 3, 3)
        bit(img, cx + x - 7, y1 - 52, cx + x + 7, y1 - 34, '#ffd56a', 3, 1, 0.8)
    bit(img, x0, y1 - 12, x1, y1 + 4, GOLD, 3, 4, 4, 0.9)


def r_lua(img, cx, base):
    top = base - 800
    line(img, [(cx - 60, top - 10), (cx - 60, top + 330)], 4, '#d9c08a', 3, 1.4)
    line(img, [(cx + 140, top - 10), (cx + 140, top + 130)], 4, '#d9c08a', 3, 1.4)
    line(img, [(cx - 190, top - 10), (cx - 190, top + 250)], 4, '#d9c08a', 3, 1.4)
    c = np.array([cx + 10, base - 300])
    a = np.linspace(0.877, 2 * np.pi - 0.877, 90)                          # both arcs meet at the horns
    o = np.stack([c[0] + np.cos(a) * 216, c[1] - np.sin(a) * 216], 1)
    b = np.linspace(2 * np.pi - 1.202, 1.202, 90)
    inn = np.stack([c[0] + 74 + np.cos(b) * 178, c[1] - np.sin(b) * 178], 1)
    q = np.concatenate([o, inn])
    shape(img, q, '#c98d2d', 3, 9, 0.55, 0.9)
    k = np.array([c[0] - 110, c[1]])
    for i, (s, col) in enumerate(((0.955, '#f0c45c'), (0.90, '#f8d884'))):
        shape(img, (q - k) * s + k, col, 4 + i, 2, 0.3, 0.7, 'papel', 1.3)
    e = np.linspace(0.15, np.pi - 0.15, 24)                                # sleeping face
    line(img, np.stack([c[0] - 118 + np.cos(e) * 28, c[1] - 44 + np.sin(e) * 15], 1), 6, '#7a4a1c', 3, 1.4, edge=0.3)
    for j in range(4):
        x = c[0] - 118 + np.cos(0.5 + j * 0.7) * 28
        line(img, [(x, c[1] - 44 + np.sin(0.5 + j * 0.7) * 15), (x + (x - c[0] + 118) * 0.3, c[1] - 18)], 4, '#7a4a1c', 2, 0.8, edge=0.2)
    line(img, np.stack([c[0] - 100 + np.cos(e) * 40, c[1] + 52 + np.sin(e) * 20], 1), 6, '#7a4a1c', 3, 1.4, edge=0.3)
    disc(img, c[0] - 146, c[1] + 26, 23, 16, '#f39a77', 3, 0.8)
    cut(img, 'nuvem_a', cx + 60, base - 40, w=330)
    star(img, cx + 140, top + 176, 48, '#c98d2d', 4, 5, 0.46, 6)
    star(img, cx + 140, top + 174, 40, '#ffe08a', 5, 5, 0.46, 2)
    star(img, cx - 190, top + 284, 34, '#c98d2d', 4, 5, 0.46, 5)
    star(img, cx - 190, top + 282, 28, '#fff0b4', 5, 5, 0.46, 2)


def r_arara(img, cx, base):
    for s in (-1, 1):
        line(img, [(cx + s * 306, base - 610), (cx + s * 306, base - 30)], 13, GOLD, 4, 5, edge=0.9)
        line(img, [(cx + s * 306 - 52, base - 22), (cx + s * 306 + 40, base - 22)], 13, '#b07d2c', 4, 5, edge=0.9)
        for d in (-46, 36):
            disc(img, cx + s * 306 + d, base - 12, 14, 14, '#2c2030', 4, 4)
            disc(img, cx + s * 306 + d, base - 12, 6, 6, '#c9ced6', 4, 2)
        disc(img, cx + s * 306, base - 620, 14, 14, '#f0c566', 4, 5, edge=0.9)
    line(img, [(cx - 306, base - 590), (cx + 306, base - 590)], 12, '#e2ae4a', 5, 6, edge=0.9)

    def hanger(x):
        line(img, [(x, base - 566), (x, base - 584), (x + 9, base - 598), (x, base - 604)], 4, '#6b7380', 3, 2)
        line(img, [(x - 52, base - 530), (x, base - 562), (x + 52, base - 530)], 8, '#a86f39', 3, 3, grain='madeira')
    def cloth(x, w0, w1, y0, y1, col, dark, seed, folds=5, hem=GOLD, neck=True):
        t = np.linspace(-1, 1, 41)
        lo = np.stack([x + t * w1, base - y1 + 9 * np.cos(t * folds * np.pi)], 1)
        shape(img, np.concatenate([[(x - w0, base - y0 + 10), (x - w0 * 0.42, base - y0 - 14), (x + w0 * 0.42, base - y0 - 14), (x + w0, base - y0 + 10)], lo[::-1]]), col, seed, 6, 0.5, 0.8, 'papel', 1.4)
        for i in range(folds):
            u = -0.8 + 1.6 * (i + 0.5) / folds
            shape(img, [(x + u * w0 * 0.8, base - y0 + 34), (x + u * w1 + 9, base - y1 - 3), (x + u * w1 - 9, base - y1 - 3)], dark, seed + i, 0.8, 0, 0.3)
        line(img, lo + [0, -10], 6, hem, 3, 2, edge=0.8)
        if neck:
            shape(img, [(x - w0 * 0.34, base - y0 - 12), (x + w0 * 0.34, base - y0 - 12), (x, base - y0 + 40)], dark, seed, 1, 0.2, 0.4)
    for x in (-206, -62, 82, 214):
        hanger(cx + x)
    cloth(cx - 206, 54, 84, 540, 120, '#b3202f', '#841522', 3)
    disc(img, cx - 206, base - 520, 12, 12, GOLD, 3, 3)
    cloth(cx - 62, 38, 40, 540, 330, '#8f6fd0', '#6c4cae', 5, 3, '#d9c6ff')
    cloth(cx - 62, 38, 92, 348, 150, '#a88ae2', '#7d5fbd', 6, 7, '#fff0ff', False)
    bit(img, cx - 104, base - 356, cx - 20, base - 338, GOLD, 3, 4, 3, 0.9)
    cloth(cx + 82, 58, 60, 540, 270, '#e2a93a', '#b87f22', 7, 4, '#8c3a26')
    for y in (470, 420, 370, 320):
        disc(img, cx + 82, base - y, 6, 6, '#8c3a26', 3, 2.4)
    cloth(cx + 214, 52, 72, 540, 190, '#26667a', '#184656', 8, 5, '#bfe6e0')
    P.mask_face(img, cx + 214, base - 470, 34, '#fbeed2', True, 3)
    # hat box and a feathered hat on top
    bit(img, cx - 250, base - 90, cx - 120, base - 22, '#d9768f', 3, 8, 5, 0.8)
    bit(img, cx - 258, base - 104, cx - 112, base - 82, '#f0a5b6', 3, 7, 5, 0.8)
    line(img, [(cx - 185, base - 100), (cx - 185, base - 24)], 8, '#fff0e2', 3, 2)


def r_espelho(img, cx, base):
    for s in (-1, 1):
        shape(img, [(cx + s * 196, base - 190), (cx + s * 170, base - 190), (cx + s * 180, base), (cx + s * 196, base)], '#8a5a34', 4, 5, 0.5, 0.8, 'madeira', 1.6)
    timber(img, cx - 226, base - 214, cx + 226, base - 184, 5, '#a86f39', 7)
    bit(img, cx - 190, base - 186, cx + 190, base - 118, '#b97f45', 6, 4, 5, 0.8, grain='madeira', force=1.6)
    for s in (-1, 1):
        bit(img, cx + s * 95 - 80, base - 176, cx + s * 95 + 80, base - 128, '#c98f55', 7, 4, 3, 0.8, grain='madeira', force=1.6)
        disc(img, cx + s * 95, base - 152, 8, 8, GOLD, 3, 3)
    shape(img, arch(cx, base - 212, 360, 470), '#c98d2d', 4, 7, 0.5, 0.9)
    shape(img, arch(cx, base - 222, 326, 442), '#efc465', 4, 2, 0.3, 0.8)
    k = np.clip((xx - cx + 160 + (yy - base + 640)) / 640, 0, 1)[..., None]
    paste(img, poly(arch(cx, base - 236, 262, 400)), rgb('#e3f3fb') * (1 - k) + rgb('#8fb9d6') * k, 5, 1.6, 0.35, 0.4)
    m = poly(arch(cx, base - 236, 258, 396))[..., None]
    for a, w in ((-60, 34), (6, 14)):
        g = np.clip(1 - np.abs((xx - cx) + (yy - base + 430) * 0.75 - a) / w, 0, 1)[..., None] > 0.2
        img[:] = img * (1 - m * g * 0.34) + 255 * m * g * 0.34
    for a in np.linspace(-0.30, np.pi + 0.30, 11):                          # light bulbs
        x = cx + np.cos(a) * 148 if 0 <= a <= np.pi else cx + np.sign(np.cos(a)) * 148
        y = base - 500 - np.sin(np.clip(a, 0, np.pi)) * 156 + (0 if 0 <= a <= np.pi else 116)
        disc(img, x, y, 14, 14, '#ffd05a', 4, 3)
        disc(img, x - 2, y - 2, 8, 8, '#fff8dc', 4, 0.8)
    for s in (-1, 1):
        disc(img, cx + s * 148, base - 300, 14, 14, '#ffd05a', 4, 3)
        disc(img, cx + s * 148 - 2, base - 302, 8, 8, '#fff8dc', 4, 0.8)
    # powder, brushes, perfume
    bit(img, cx - 176, base - 250, cx - 116, base - 212, '#e88aa5', 3, 6, 4, 0.8)
    disc(img, cx - 146, base - 254, 34, 10, '#fbd3de', 4, 3)
    bit(img, cx + 112, base - 262, cx + 150, base - 212, '#7f7be0', 3, 8, 4, 0.8)
    disc(img, cx + 131, base - 272, 9, 10, GOLD, 3, 3)
    for j, x in enumerate((58, 72, 88)):
        line(img, [(cx + x, base - 214), (cx + x + (j - 1) * 8, base - 262)], 5, '#d8483a' if j % 2 else '#2f9a94', 3, 2)
    shape(img, [(cx - 90, base - 214), (cx - 70, base - 246), (cx - 8, base - 240), (cx - 30, base - 208)], '#fff6df', 5, 2)


def r_caixa_ponto(img, cx, base):
    t = np.linspace(np.pi, 0, 50)
    q = lambda a, b: np.stack([cx + np.cos(t) * a, base - np.sin(t) ** 0.8 * b], 1)
    shape(img, q(244, 306), '#b07d2c', 3, 8, 0.5, 0.9)
    shape(img, q(230, 290), '#a41f2f', 4, 2, 0.3, 0.7, 'papel', 1.4)
    for i in range(9):
        a = np.pi * (i + 0.5) / 9
        c = np.array([cx + np.cos(a) * 208, base - np.sin(a) ** 0.8 * 264])
        disc(img, c[0], c[1], 13, 13, '#ffd05a', 4, 3)
        disc(img, c[0] - 2, c[1] - 2, 7, 7, '#fff8dc', 4, 0.8)
    shape(img, q(178, 228), GOLD, 5, 4, 0.4, 0.9)
    shape(img, q(166, 214), '#1d1424', 5, 1, 0.3, 0.2)
    for d in (-40, 40):                                                    # someone who whispers the lines
        disc(img, cx + d, base - 104, 17, 20, '#fffdf4', 4, 1.4)
        disc(img, cx + d + 3, base - 100, 7, 9, '#241a20', 4, 0.6)
    shape(img, [(cx - 84, base), (cx - 72, base - 62), (cx + 66, base - 68), (cx + 78, base)], '#f6ecd0', 5, 4)
    for j in range(4):
        line(img, [(cx - 54, base - 50 + j * 12), (cx + 48 - (j % 2) * 18, base - 53 + j * 12)], 3, '#8d7a62', 3, 0.5, edge=0.1, shadow=0.1)
    bit(img, cx - 250, base - 12, cx + 250, base + 2, '#7d4c2a', 3, 4, 5, 0.8, grain='madeira')


def suitcase(img, x0, y0, x1, y1, col, seed, strap='#d9a35c', stickers=()):
    c = (x0 + x1) / 2
    line(img, [(c - 34, y0 + 2), (c - 30, y0 - 19), (c + 30, y0 - 19), (c + 34, y0 + 2)], 9, '#6d4326', seed, 3, edge=0.8)
    bit(img, x0, y0, x1, y1, tone(col, 0.72), seed, 10, 7, 0.8, grain='papel', force=1.6)
    bit(img, x0 + 6, y0 + 6, x1 - 6, y1 - 6, col, seed + 1, 7, 1.4, 0.7, grain='papel', force=1.6)
    line(img, [(x0 + 3, (y0 + y1) / 2 - 6), (x1 - 3, (y0 + y1) / 2 - 6)], 5, tone(col, 0.6), 3, 1, edge=0.4)
    for x in (x0 + (x1 - x0) * 0.2, x1 - (x1 - x0) * 0.2):
        bit(img, x - 9, y0 - 2, x + 9, y1 + 1, strap, seed + 2, 3, 3, 0.9, force=1.5)
        bit(img, x - 12, (y0 + y1) / 2 - 16, x + 12, (y0 + y1) / 2 + 6, GOLD, 3, 3, 2.4, 0.9)
    for x, y, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        shape(img, [(x, y), (x + sx * 26, y), (x, y + sy * 26)], '#d9a35c', 4, 2.4, 0.4, 0.9)
    stitches(img, [(x0 + 12, y0 + 13), (x1 - 12, y0 + 13)], '#f3dcae', 2.4, 10, 8, 0.6)
    for x, y, k, c_ in stickers:
        if k:
            star(img, x, y, 20, c_, 4, 5, 0.46, 1.4)
        else:
            bit(img, x - 20, y - 14, x + 20, y + 14, c_, 4, 3, 1.4, 0.8)
            line(img, [(x - 12, y), (x + 12, y)], 3, '#fff6df', 3, 0.5, edge=0.1, shadow=0.1)


def r_mala(img, cx, base):
    suitcase(img, cx - 178, base - 138, cx + 178, base, '#a8392e', 5, stickers=((cx - 40, base - 46, 0, '#2f7f8a'), (cx + 44, base - 100, 1, '#f3c65a')))
    suitcase(img, cx - 128, base - 252, cx + 112, base - 144, '#2f5f86', 9, stickers=((cx + 8, base - 182, 0, '#d8893a'),))
    suitcase(img, cx - 70, base - 316, cx + 60, base - 256, '#c08a35', 14, '#8a5a34')
    shape(img, [(cx + 118, base - 150), (cx + 152, base - 144), (cx + 158, base - 92), (cx + 124, base - 98)], '#f6ecd0', 4, 2)
    line(img, [(cx + 100, base - 170), (cx + 128, base - 148)], 3, '#d9c08a', 3, 1)


def r_banco_estacao(img, cx, base):
    iron = '#2f4a44'
    for s in (-1, 1):
        x = cx + s * 226
        line(img, [(x + s * 6, base - 300), (x, base - 150), (x + s * 20, base - 4)], 14, iron, 4, 5, edge=0.8)
        line(img, [(x - s * 88, base - 126), (x - s * 74, base - 60), (x - s * 96, base - 4)], 12, iron, 4, 4, edge=0.8)
        line(img, [(x + s * 4, base - 128), (x - s * 94, base - 128)], 12, iron, 5, 4, edge=0.8)
        t = np.linspace(0, 5.2, 60)
        line(img, np.stack([x - s * 42 + np.cos(t) * (32 - 4.6 * t), base - 74 + np.sin(t) * (32 - 4.6 * t)], 1), 7, '#3f625a', 4, 2.4, edge=0.7)
        line(img, [(x + s * 2, base - 196), (x - s * 70, base - 196), (x - s * 84, base - 176)], 11, iron, 5, 4, edge=0.8)
        disc(img, x + s * 6, base - 306, 11, 11, GOLD, 4, 4, edge=0.9)
    for i, y in enumerate((286, 246, 206)):
        plank(img, cx - 288, base - y - 15, cx + 288, base - y + 15, ['#b9753d', '#a86835', '#c4824a'][i], 5 + i, 6, 5)
        for s in (-1, 1):
            nail(img, cx + s * 228, base - y)
    for i, y in enumerate((146, 126)):
        plank(img, cx - 294, base - y - 12, cx + 294, base - y + 12, ['#a86835', '#c4824a'][i], 9 + i, 6, 6)
    suitcase(img, cx + 90, base - 234, cx + 236, base - 140, '#8c3a3a', 6)
    shape(img, [(cx - 208, base - 142), (cx - 186, base - 172), (cx - 70, base - 166), (cx - 92, base - 136)], '#f6ecd0', 5, 3)
    for j in range(3):
        line(img, [(cx - 180 + j * 2, base - 162 + j * 8), (cx - 96 + j * 2, base - 158 + j * 8)], 2.6, '#8d7a62', 3, 0.4, edge=0.1, shadow=0.1)


def r_relogio(img, cx, base):
    iron, lite = '#2f5a50', '#3f7a6c'
    for w, y0, y1 in ((124, 0, 18), (96, 18, 38), (62, 38, 84)):
        bit(img, cx - w / 2, base - y1, cx + w / 2, base - y0, iron, 4, 5, 5, 0.8)
    shape(img, [(cx - 17, base - 80), (cx + 17, base - 80), (cx + 11, base - 560), (cx - 11, base - 560)], lite, 5, 5, 0.5, 0.8)
    for y, w in ((104, 25), (300, 18), (330, 22), (360, 18), (548, 24)):
        bit(img, cx - w, base - y - 6, cx + w, base - y + 6, GOLD, 4, 5, 4, 0.9)
    bit(img, cx - 112, base - 486, cx + 112, base - 430, iron, 4, 7, 6, 0.8)
    bit(img, cx - 104, base - 478, cx + 104, base - 438, '#1f8f8a', 5, 5, 1.4, 0.7)
    for j, w in enumerate((150, 104)):
        line(img, [(cx - w / 2, base - 466 + j * 17), (cx + w / 2, base - 466 + j * 17)], 6, '#eafff8', 3, 1, edge=0.2, shadow=0.2)
    for s in (-1, 1):
        t = np.linspace(0, 4.6, 50)
        line(img, np.stack([cx + s * (54 - np.cos(t) * (32 - 5 * t)), base - 540 + np.sin(t) * (32 - 5 * t)], 1), 7, iron, 4, 3, edge=0.8)
    c = (cx, base - 668)
    for R, col, th in ((114, iron, 9), (103, GOLD, 4), (92, '#fff8e6', 2)):
        disc(img, *c, R, R, col, 5, th, edge=0.9)
    for i in range(12):
        a = i * np.pi / 6
        d = np.array([np.sin(a), -np.cos(a)])
        w = 7 if i % 3 == 0 else 4
        line(img, [np.array(c) + d * (66 if i % 3 == 0 else 74), np.array(c) + d * 83], w, '#3b3436', 3, 1, edge=0.2)
    line(img, [c, (c[0] + 4, c[1] - 66)], 7, '#2b2630', 3, 2)
    line(img, [c, (c[0] + 42, c[1] + 24)], 9, '#2b2630', 3, 2)
    disc(img, *c, 9, 9, '#d8483a', 4, 3)
    shape(img, [(cx - 26, base - 776), (cx + 26, base - 776), (cx, base - 806)], GOLD, 4, 4, 0.5, 0.9)


def r_armadura(img, cx, base):
    steel, lite, dark = '#aab4c4', '#dbe3ee', '#77829a'
    bit(img, cx - 98, base - 52, cx + 98, base, '#7d4c2a', 4, 5, 7, 0.8, grain='madeira', force=1.6)
    bit(img, cx - 86, base - 64, cx + 86, base - 46, '#a86f39', 5, 4, 5, 0.8, grain='madeira', force=1.6)
    bit(img, cx - 40, base - 40, cx + 40, base - 14, GOLD, 4, 3, 2.4, 0.9)
    # halberd
    line(img, [(cx + 92, base - 62), (cx + 92, base - 408)], 9, '#8a5a34', 4, 4, grain='madeira')
    shape(img, [(cx + 92, base - 448), (cx + 82, base - 400), (cx + 102, base - 400)], lite, 4, 3, 0.4, 0.9)
    shape(img, [(cx + 88, base - 398), (cx + 54, base - 412), (cx + 48, base - 360), (cx + 88, base - 370)], steel, 5, 4, 0.5, 0.9)
    for s in (-1, 1):
        shape(img, [(cx + s * 10, base - 196), (cx + s * 48, base - 196), (cx + s * 42, base - 128), (cx + s * 14, base - 128)], dark, 4, 5, 0.5, 0.8)
        shape(img, [(cx + s * 13, base - 130), (cx + s * 44, base - 130), (cx + s * 38, base - 84), (cx + s * 16, base - 84)], steel, 5, 4, 0.5, 0.9)
        disc(img, cx + s * 28, base - 130, 17, 15, lite, 4, 4, edge=0.9)
        shape(img, [(cx + s * 10, base - 88), (cx + s * 42, base - 88), (cx + s * 58, base - 64), (cx + s * 8, base - 64)], dark, 6, 4, 0.5, 0.9)
    for i in range(3):                                                     # skirt of plates
        w = 58 + i * 5
        bit(img, cx - w, base - 226 + i * 15, cx + w, base - 206 + i * 15, steel if i % 2 else lite, 5 + i, 6, 3.4, 0.9)
    q = [(cx - 54, base - 214), (cx - 66, base - 300), (cx - 38, base - 326), (cx + 38, base - 326), (cx + 66, base - 300), (cx + 54, base - 214)]
    shape(img, q, steel, 5, 6, 0.5, 0.9)
    shape(img, [(cx - 48, base - 222), (cx - 58, base - 298), (cx - 34, base - 318), (cx, base - 318), (cx, base - 222)], lite, 6, 1, 0.1, 0.7)
    star(img, cx, base - 268, 24, GOLD, 4, 4, 0.36, 2.4)
    for s in (-1, 1):
        for i in range(3):                                                 # shoulders and arms
            disc(img, cx + s * (72 + i * 3), base - 304 + i * 15, 25 - i * 3, 18, lite if i == 0 else steel, 4 + i, 4, edge=0.9)
        shape(img, [(cx + s * 62, base - 262), (cx + s * 92, base - 262), (cx + s * 94, base - 208), (cx + s * 68, base - 208)], steel, 6, 4, 0.5, 0.9)
        disc(img, cx + s * 82, base - 200, 16, 17, dark, 5, 4, edge=0.9)
    shape(img, arch(cx, base - 322, 74, 92), steel, 6, 6, 0.5, 0.9)
    shape(img, arch(cx - 9, base - 326, 48, 80), lite, 6, 1, 0.1, 0.7)
    shape(img, [(cx - 40, base - 372), (cx + 40, base - 372), (cx + 26, base - 326), (cx, base - 312), (cx - 26, base - 326)], dark, 7, 4, 0.5, 0.9)
    bit(img, cx - 28, base - 364, cx + 28, base - 355, '#14131c', 3, 3, 0.8, 0.2)
    for x in (-14, 0, 14):
        bit(img, cx + x - 2.4, base - 346, cx + x + 2.4, base - 326, '#2b2f3d', 3, 1, 0.6, 0.2)
    frond(img, cx + 2, base - 408, -2.5, 78, ['#8c1a29', '#a41f2f', '#c9412f', '#e8604c'], 5, 0.7, 24, 16)
    frond(img, cx + 2, base - 408, -2.0, 66, ['#8c1a29', '#a41f2f', '#c9412f', '#e8604c'], 6, 0.9, 22, 14)
    # shield
    q = np.array([(-40, -46), (0, -54), (40, -46), (36, 10), (0, 48), (-36, 10)], np.float32)
    shape(img, q + [cx - 92, base - 216], GOLD, 5, 6, 0.5, 0.9)
    shape(img, q * 0.84 + [cx - 92, base - 217], '#2f5f9e', 5, 1.6, 0.3, 0.7)
    star(img, cx - 92, base - 220, 24, '#ffe08a', 4, 5, 0.46, 2)


def r_prisma(img, cx, base):
    column(img, cx, 92, base - 306, base, '#eef0fa', '#b9a6e8', 5, 5, 1.5, 'pedra')
    for i, c in enumerate(('#ef6f63', '#f7a94c', '#f7dc6b', '#7fce7f', '#64b8ea', '#9a86e6')):       # the spectrum, cut in strips
        a = -0.52 + i * 0.13
        d = np.array([np.cos(a), np.sin(a)])
        n = np.array([-d[1], d[0]]) * 5.5
        p = np.array([cx + 22, base - 380 + i * 5])
        shape(img, [p - n * 0.5, p + d * 124 - n, p + d * 132, p + d * 124 + n, p + n * 0.5], c, i, 2.4, 0.3, 0.8)
    disc(img, cx, base - 312, 47, 12, GOLD, 4, 4, edge=0.9)
    t = [(cx, base - 476), (cx - 60, base - 332), (cx + 60, base - 332)]
    shape(img, t + [], '#a9c4f2', 5, 6, 0.5, 0.9)
    shape(img, [t[0], t[1], (cx - 6, base - 322)], '#e4f0ff', 5, 1, 0.1, 0.7)
    shape(img, [t[0], (cx - 6, base - 322), t[2]], '#c5b4f0', 6, 1, 0.1, 0.6)
    shape(img, [(cx, base - 452), (cx - 34, base - 356), (cx - 12, base - 350)], '#ffffff', 6, 0.6, 0, 0.4)


def r_iglu(img, cx, base):
    r = np.random.default_rng(5)
    R, Hh = 262, 330
    t = np.linspace(np.pi, 0, 60)
    dome_ = np.stack([cx + np.cos(t) * R, base - np.sin(t) ** 0.86 * Hh], 1)
    shape(img, dome_, '#8fb0e6', 3, 8, 0.5, 0.7, 'neve')
    n = 6
    for j in range(n):                                                     # courses of ice blocks
        v0, v1 = j / n, (j + 1) / n
        y0, y1 = base - v0 * Hh * 0.97, base - v1 * Hh * 0.97
        hw = lambda v: R * np.sqrt(max(0.0, 1 - (v ** 1.16) ** 2)) * 0.985
        m = max(2, 9 - j)
        for i in range(m + (j % 2)):
            a = -1 + (2 * i - (j % 2)) / m
            b = a + 2 / m
            a, b = np.clip([a, b], -1, 1)
            if b - a < 0.05:
                continue
            s = lambda u: np.sin(u * np.pi / 2)
            q = [(cx + s(a) * hw(v0) + 3, y0 - 2), (cx + s(b) * hw(v0) - 3, y0 - 2), (cx + s(b) * hw(v1) - 3, y1 + 4), (cx + s(a) * hw(v1) + 3, y1 + 4)]
            shape(img, q, tone(['#e8f1ff', '#d8e6fc', '#f4f9ff', '#c9dbf8'][int(r.integers(4))], 1.02 - 0.14 * max(0, a)), int(r.integers(90)), 3, 0.3, 0.9, 'neve', 1.2)
    # tunnel entrance
    shape(img, arch(cx - 20, base, 214, 206), '#7f9fdc', 5, 7, 0.5, 0.8, 'neve')
    k = np.linspace(np.pi, 0, 8)
    for i in range(7):
        a, b = k[i] - 0.03, k[i + 1] + 0.03
        q = [(cx - 20 + np.cos(a) * 104, base - 100 - np.sin(a) * 104), (cx - 20 + np.cos(b) * 104, base - 100 - np.sin(b) * 104), (cx - 20 + np.cos(b) * 68, base - 100 - np.sin(b) * 68), (cx - 20 + np.cos(a) * 68, base - 100 - np.sin(a) * 68)]
        shape(img, q, ['#f4f9ff', '#d8e6fc'][i % 2], i, 3, 0.35, 0.9, 'neve', 1.2)
    for s in (-1, 1):
        for i in range(2):
            bit(img, cx - 20 + (s * 86) - 18, base - 100 + i * 50 + 2, cx - 20 + (s * 86) + 18, base - 100 + i * 50 + 48, ['#e8f1ff', '#d3e2fb'][i], i + 5, 4, 3, 0.9, grain='neve')
    shape(img, arch(cx - 20, base, 136, 166), '#2a1a14', 5, 1, 0.3, 0.2)
    P.halo(img, cx - 20, base - 50, 110, '#ffa53e', 0.95)
    lantern(img, cx - 20, base - 96, 0.95, '#2c2018')
    for x, w, h in ((-250, 150, 44), (214, 190, 52), (112, 110, 30)):      # drifts at the foot
        X = np.linspace(-1, 1, 30)
        shape(img, np.stack([cx + x + X * w / 2, base + 2 - (1 - X * X) ** 0.7 * h], 1), '#f4f8ff', int(w) % 50, 5, 0.4, 0.8, 'neve')
    line(img, [(cx + 40, base - Hh + 10), (cx + 40, base - Hh - 76)], 6, '#8a5a34', 4, 3)
    shape(img, [(cx + 42, base - Hh - 76), (cx + 108, base - Hh - 58), (cx + 42, base - Hh - 36)], '#e5533d', 4, 3)
    window(img, cx + 142, base - 150, 40, 50, 4, '#c9dbf8')


def r_naufragio(img, cx, base):
    r = np.random.default_rng(3)
    # mast and torn sail
    line(img, [(cx - 30, base - 150), (cx + 26, base - 548)], 17, '#7d4c2a', 4, 6, grain='madeira', force=1.6)
    line(img, [(cx - 112, base - 470), (cx + 150, base - 506)], 11, '#8a5a34', 4, 5, grain='madeira')
    q = [(cx - 104, base - 466), (cx + 146, base - 500), (cx + 170, base - 360), (cx + 132, base - 300), (cx + 112, base - 342), (cx + 74, base - 262), (cx + 40, base - 316), (cx + 4, base - 250), (cx - 34, base - 306), (cx - 74, base - 268), (cx - 96, base - 350)]
    shape(img, q, '#efe2c4', 5, 6, 0.5, 0.8, 'papel', 1.6)
    for i in range(3):
        shape(img, [(cx - 100 + i * 4, base - 440 + i * 50), (cx + 152 + i * 4, base - 474 + i * 50), (cx + 154 + i * 4, base - 456 + i * 50), (cx - 98 + i * 4, base - 422 + i * 50)], '#c94a3a', 6 + i, 0.8, 0.1, 0.5)
    bit(img, cx + 60, base - 420, cx + 104, base - 376, '#7fa9b4', 5, 3, 2.4, 0.8)
    stitches(img, [(cx + 62, base - 418), (cx + 102, base - 418), (cx + 102, base - 378), (cx + 62, base - 378), (cx + 62, base - 418)], '#fff6df', 2.6, 8, 7, 0.6)
    disc(img, cx - 20, base - 388, 32, 28, '#33324a', 4, 2)                # a jolly squid instead of a skull
    for d in (-11, 11):
        disc(img, cx - 20 + d, base - 392, 7, 8, '#fdf6e3', 3, 1)
        disc(img, cx - 19 + d, base - 391, 3, 4, '#1a1826', 3, 0.5)
    for d in (-22, -8, 7, 21):
        line(img, [(cx - 20 + d, base - 366), (cx - 20 + d * 1.3, base - 342)], 7, '#33324a', 3, 1.6)
    # hull, listing
    for i in range(6):
        v = i / 6
        L_, R_ = cx - 408 + 90 * v, cx + 424 - 96 * v
        t = np.linspace(0, 1, 30)
        y = lambda u, k: base - 196 + k * 33 + 46 * (2 * u - 1) ** 2 * -1 + (u - 0.5) * -46
        up = np.stack([L_ + (R_ - L_) * t, y(t, i)], 1)
        lo = np.stack([L_ + 14 + (R_ - L_ - 28) * t, y(t, i) + 34], 1)[::-1]
        shape(img, np.concatenate([up, lo]), ['#9a6238', '#8b5630', '#a86e40', '#7d4c2a'][i % 4], 4 + i, 5, 0.5, 0.8, 'madeira', 1.8)
    t = np.linspace(0, 1, 40)
    rim = np.stack([cx - 420 + 856 * t, base - 200 - 46 * (2 * t - 1) ** 2 - (t - 0.5) * 46], 1)
    line(img, rim, 17, '#c98f55', 4, 6, grain='madeira', force=1.6)
    for (x, y, a, b) in ((-196, 116, 62, 42), (116, 96, 48, 34)):          # holes with broken edges
        n = 11
        k = np.linspace(0, 2 * np.pi, n, endpoint=False)
        q = np.stack([cx + x + np.cos(k) * a * r.uniform(0.8, 1.2, n), base - y + np.sin(k) * b * r.uniform(0.8, 1.2, n)], 1)
        shape(img, q, '#1d2436', 5, 1, 0.3, 0.3)
    for x in (-20, 226, 292):
        disc(img, cx + x, base - 148 - x * 0.05, 21, 21, GOLD, 4, 4, edge=0.9)
        disc(img, cx + x, base - 148 - x * 0.05, 14, 14, '#26506a', 4, 1)
    # sand, coral and weeds around
    X = np.linspace(-1, 1, 60)
    shape(img, np.concatenate([np.stack([cx + X * 440, base - 26 - 18 * np.sin(X * 7) - 10 * np.sin(X * 15)], 1), [(cx + 440, base + 3), (cx - 440, base + 3)]]), '#e6cf9a', 5, 6, 0.45, 0.8, 'areia', 1.4)
    for x, k in ((-370, 1.2), (-330, 0.9), (340, 1.1), (384, 0.8), (40, 0.7)):
        frond(img, cx + x, base - 6, -1.45, 92 * k, ['#2f7f74', '#3f9a86', '#5cb79a', '#86d0ac'], int(x) % 97 + 3, 0.08, 17, 14)
    star(img, cx - 262, base - 20, 22, '#f0756a', 4, 5, 0.46, 4)
    star(img, cx + 200, base - 14, 17, '#f7c65d', 4, 5, 0.46, 3)


def r_farol(img, cx, base):
    rock(img, cx, base, 360, 108, ['#3a4a63', '#56698a', '#7488a8', '#9db0c9'], 7, None, 13)
    hw = lambda v: 88 - 34 * v
    y0, y1 = base - 74, base - 700
    n = 6
    for i in range(n):
        a, b = i / n, (i + 1) / n
        ya, yb = y0 + (y1 - y0) * a, y0 + (y1 - y0) * b
        c = '#fbf2de' if i % 2 else '#dd4b3b'
        q = [(cx - hw(a), ya), (cx + hw(a), ya), (cx + hw(b), yb), (cx - hw(b), yb)]
        shape(img, q, c, i + 3, 5, 0.45, 0.7, 'pedra', 1.6)
        shape(img, [(cx + hw(a) * 0.36, ya), (cx + hw(a), ya), (cx + hw(b), yb), (cx + hw(b) * 0.36, yb)], tone(c, 0.84), i + 9, 0.6, 0, 0.2, 'pedra', 1.6)
    door(img, cx - 4, base - 72, 58, 108, '#2f6ca8', 4, '#e2cfa4')
    for y, k in ((300, 1.0), (430, 0.9), (560, 0.8)):
        window(img, cx + (10 if y == 430 else -6), base - y, 30 * k, 50 * k, 4, '#e2cfa4')
    bit(img, cx - 86, base - 722, cx + 86, base - 698, '#2f4f86', 5, 5, 7, 0.8)
    for i in range(9):
        line(img, [(cx - 80 + i * 20, base - 720), (cx - 80 + i * 20, base - 752)], 5, '#3d63a3', 4, 2.4, edge=0.8)
    line(img, [(cx - 84, base - 752), (cx + 84, base - 752)], 7, '#3d63a3', 4, 3, edge=0.8)
    bit(img, cx - 46, base - 834, cx + 46, base - 722, '#26406e', 5, 4, 5, 0.8)
    for i in range(3):
        bit(img, cx - 40 + i * 28, base - 826, cx - 16 + i * 28, base - 728, '#a9cbe0', 4 + i, 2, 0.8, 0.5)
    shape(img, [(cx - 62, base - 832), (cx + 62, base - 832), (cx + 12, base - 902), (cx - 12, base - 902)], '#dd4b3b', 5, 6, 0.5, 0.8)
    shape(img, [(cx - 46, base - 838), (cx - 9, base - 898), (cx + 2, base - 898), (cx - 12, base - 838)], '#f27d63', 5, 1, 0.1, 0.6)
    disc(img, cx, base - 908, 10, 12, GOLD, 4, 4, edge=0.9)
    grass(img, cx + 90, base - 40, 90, 24, ['#5c8f4a', '#76a957', '#96c268'], 4, (10, 22))


def r_farol_luz(img, cx, base):
    for s in (-1, 1):
        for k, c in ((1.0, '#ffd667'), (0.62, '#fff0b0')):
            q = [(cx + s * 40, base - 790 - 14 * k), (cx + s * 200, base - 790 - 66 * k), (cx + s * 190, base - 790), (cx + s * 200, base - 790 + 66 * k), (cx + s * 40, base - 790 + 14 * k)]
            shape(img, q, c, 4, 2, 0.2, 0.5, force=0.4)
    bit(img, cx - 40, base - 826, cx + 40, base - 728, '#ffd667', 4, 3, 1, 0.4)
    disc(img, cx, base - 778, 28, 36, '#fffbe2', 4, 0.8, edge=0.2, shadow=0)
    for i in (-1, 1):
        line(img, [(cx + i * 14, base - 824), (cx + i * 14, base - 730)], 5, '#26406e', 4, 1.6, edge=0.6)


def r_toco(img, cx, base):
    v = np.linspace(0, 1, 20)
    hw = 92 + 30 * np.exp(-v * 7)
    Y = base - v * 176
    q = np.concatenate([np.stack([cx - hw, Y], 1), np.stack([cx + hw * 0.98, Y], 1)[::-1]])
    shape(img, q, '#7a5230', 4, 7, 0.5, 0.7, 'madeira', 1.8)
    for i in range(9):
        a = -0.88 + i * 0.22
        line(img, np.stack([cx + hw * a, Y], 1), 4, ['#5c3b20', '#96693f'][i % 2], i, 1, edge=0.2, shadow=0.15, grain='madeira')
    for a, b in ((-1, -1.36), (1, 1.36), (-0.4, -0.62), (0.45, 0.7)):
        root(img, [(cx + a * 86, base - 40), (cx + (a + b) / 2 * 96, base - 16), (cx + b * 104, base + 1)], 30, 12, '#7a5230', 5, 5)
    disc(img, cx, base - 180, 96, 27, '#8a5c36', 4, 5, grain='madeira')
    for k, c in ((0.90, '#e0b478'), (0.70, '#cf9d60'), (0.50, '#e0b478'), (0.31, '#cf9d60'), (0.14, '#b07d45')):
        disc(img, cx + 3, base - 181, 96 * k, 27 * k, c, 5, 0.8, grain='madeira', force=1.5)
    mushroom(img, cx - 106, base - 2, 1.5, '#d8604a', 3)
    mushroom(img, cx - 76, base, 1.0, '#e3a13c', 4)
    X = np.linspace(cx + 20, cx + 94, 20)
    shape(img, np.concatenate([np.stack([X, base - 182 + 22 * np.sqrt(np.clip(1 - ((X - cx) / 97) ** 2, 0, 1))], 1), np.stack([X, base - 140 + 14 * np.sin(X / 7)], 1)[::-1]]), MOSS[3], 5, 4, 0.45, 0.8)
    r = np.random.default_rng(4)
    N = 34
    leaves(img, np.stack([r.uniform(cx + 24, cx + 94, N), base - r.uniform(134, 168, N)], 1), r.uniform(9, 17, N), np.pi / 2 + r.normal(0, 0.8, N), r.uniform(4, 7, N), np.array([rgb(MOSS[int(v_)]) for v_ in r.integers(3, 6, N)]), 0.3, 0.3, 4)
    grass(img, cx + 60, base, 120, 26, MOSS[2:], 5)


def r_tronco(img, cx, base):
    X = np.linspace(cx - 262, cx + 268, 50)
    up = base - 152 + 7 * np.sin(X / 47)
    lo = np.full(50, base - 8.0) + 4 * np.sin(X / 31)
    shape(img, np.concatenate([np.stack([X, up], 1), np.stack([X, lo], 1)[::-1]]), '#7a5230', 4, 8, 0.5, 0.7, 'madeira', 1.8)
    for i in range(7):
        y = base - 134 + i * 18
        line(img, np.stack([X[2:-2], y + 5 * np.sin(X[2:-2] / 53 + i)], 1), 4, ['#5c3b20', '#96693f'][i % 2], i, 1, edge=0.2, shadow=0.15, grain='madeira')
    disc(img, cx + 96, base - 78, 30, 21, '#2a1a10', 4, 1.6)
    root(img, [(cx + 150, base - 140), (cx + 176, base - 176), (cx + 214, base - 190)], 22, 9, '#7a5230', 5, 5)
    disc(img, cx - 262, base - 80, 41, 73, '#8a5c36', 4, 6, grain='madeira')
    for k, c in ((0.88, '#e0b478'), (0.68, '#cf9d60'), (0.48, '#e0b478'), (0.28, '#b07d45')):
        disc(img, cx - 264, base - 80, 41 * k, 73 * k, c, 5, 0.8, grain='madeira', force=1.5)
    sel = slice(10, 44)
    shape(img, np.concatenate([np.stack([X[sel], up[sel] - 5], 1), np.stack([X[sel], up[sel] + 22 + 13 * np.abs(np.sin(X[sel] / 17))], 1)[::-1]]), MOSS[3], 5, 5, 0.45, 0.8)
    r = np.random.default_rng(4)
    N = 120
    i = r.integers(10, 44, N)
    leaves(img, np.stack([X[i] + r.uniform(-5, 5, N), up[i] + r.uniform(-2, 24, N)], 1), r.uniform(10, 20, N), -np.pi / 2 + r.normal(0, 0.9, N), r.uniform(4, 7, N), np.array([rgb(MOSS[int(v)]) for v in r.integers(2, 6, N)]), 0.3, 0.3, 4)
    for x, y, k, c in ((-120, 146, 1.2, '#d8604a'), (-92, 150, 0.8, '#d8604a'), (40, 152, 1.0, '#54c9b4')):
        mushroom(img, cx + x, base - y, k, c, 3)
    flowers(img, [(cx + 128, base - 150), (cx - 30, base - 148)], ['#b9b2ff', '#fff7ea'], 4, (8, 11))
    frond(img, cx - 176, base, -2.0, 74, MOSS[1:5], 4, 0.3, 16, 14)
    frond(img, cx + 236, base, -1.1, 82, MOSS[1:5], 5, 0.3, 17, 14)
    grass(img, cx, base, 480, 60, MOSS[2:], 6, (9, 22))


def r_casa_lanterna(img, cx, base):
    """A house that is a paper lantern."""
    r = np.random.default_rng(7)
    for w, y0, y1 in ((300, 0, 26), (270, 24, 46)):
        bit(img, cx - w / 2, base - y1, cx + w / 2, base - y0, '#6d4326', 4, 6, 7, 0.8, grain='madeira', force=1.7)
    v = np.linspace(0, 1, 26)
    hw = 118 + 34 * np.sin(np.pi * v) ** 0.8 + 12 * v
    Y = base - 44 - v * 430
    q = np.concatenate([np.stack([cx - hw, Y], 1), np.stack([cx + hw, Y], 1)[::-1]])
    m = poly(q)
    k = np.exp(-(((xx - cx) / 190) ** 2 + ((yy - base + 230) / 300) ** 2))[..., None]
    paste(img, m, rgb('#f5b64a') * (1 - k) + rgb('#fff3c2') * k, 5, 6, 0.5, 0.6)
    for j in range(1, 9):                                                  # ribs of the lantern
        i = int(j / 9 * 25)
        t = np.linspace(-1, 1, 24)
        line(img, np.stack([cx + t * hw[i], Y[i] + 9 * (1 - t * t)], 1), 4, '#c9822e', 4, 1.4, edge=0.4, shadow=0.25)
    for a in (-1, -0.5, 0.5, 1):
        line(img, np.stack([cx + hw * a, Y], 1), 9 if abs(a) == 1 else 6, '#7a4c2c', 4, 3, edge=0.6, grain='madeira')
    door(img, cx, base - 44, 88, 150, '#7d4c2a', 5, '#5c3b20')
    disc(img, cx, base - 290, 40, 40, '#6d4326', 4, 5, grain='madeira')
    disc(img, cx, base - 290, 31, 31, '#ffe08a', 5, 1)
    for a, b in (((-31, 0), (31, 0)), ((0, -31), (0, 31))):
        line(img, [(cx + a[0], base - 290 + a[1]), (cx + b[0], base - 290 + b[1])], 5, '#6d4326', 4, 1.6)
    X = np.linspace(cx - 140, cx + 140, 40)                                # bunting
    Yb = base - 400 + 28 * (1 - ((X - cx) / 140) ** 2)
    line(img, np.stack([X, Yb], 1), 3, '#8a5a34', 3, 1)
    for i in range(7):
        j = 3 + i * 5
        shape(img, [(X[j] - 13, Yb[j]), (X[j] + 13, Yb[j]), (X[j], Yb[j] + 26)], ['#d8604a', '#54a08f', '#e3a13c', '#7f7be0'][i % 4], i, 2.4, 0.4, 0.8)
    for l, (w, y0, h, c) in enumerate(((420, 470, 86, '#2f6b45'), (330, 530, 82, '#3f8455'), (220, 588, 84, '#58a062'))):      # leafy roof
        t = np.linspace(-1, 1, 33)
        lo = np.stack([cx + t * w / 2, base - y0 + 12 + 9 * np.abs(np.sin(np.arange(33) * 1.57)) + 10 * t * t], 1)
        shape(img, np.concatenate([lo, [(cx + w * 0.26, base - y0 - h), (cx - w * 0.26, base - y0 - h)]]), c, l + 4, 7, 0.5, 0.7)
        N = 90
        x = r.uniform(-0.95, 0.95, N)
        leaves(img, np.stack([cx + x * w / 2 * 0.92, base - y0 - r.uniform(-6, h * 0.8, N) * (1 - np.abs(x) * 0.6)], 1), r.uniform(20, 36, N), np.pi / 2 - x * 0.6 + r.normal(0, 0.2, N), r.uniform(8, 13, N), np.array([rgb(MOSS[int(u)]) for u in np.clip(r.integers(1, 4, N) + l, 0, 5)]), 0.2, 0.35, l)
    line(img, [(cx, base - 664), (cx, base - 700)], 6, GOLD, 4, 3)
    star(img, cx, base - 716, 20, GOLD, 4, 5, 0.46, 4)
    lantern(img, cx - 176, base - 396, 1.05)
    lantern(img, cx + 176, base - 396, 1.05)
    for s in (-1, 1):
        mushroom(img, cx + s * 158, base, 1.3, '#d8604a' if s < 0 else '#7f7be0', 3)
    grass(img, cx, base, 360, 60, MOSS[2:], 6)


def r_galhos_arch(img, cx, base):
    for s in (-1, 1):
        for k in range(3):
            x = cx + s * (172 - k * 13)
            root(img, [(x + s * 14, base), (x, base - 150), (x - s * 4, base - 300), (x - s * 58, base - 424 + k * 10), (cx - s * 20, base - 474 + k * 14)], 40 - k * 5, 24 - k * 4, ['#7a5230', '#8a5e39', '#6d4a2e'][k], 5 + k + (s > 0) * 7, 6)
    r = np.random.default_rng(6)
    a = r.uniform(0.02, np.pi - 0.02, 190)
    P0 = np.stack([cx + np.cos(a) * (190 + r.normal(0, 12, 190)), base - 268 - np.sin(a) * (206 + r.normal(0, 12, 190))], 1)
    leaves(img, P0, r.uniform(15, 30, 190), r.uniform(0, 6.28, 190), r.uniform(7, 12, 190), np.array([rgb(MOSS[int(v)]) for v in r.integers(1, 6, 190)]), 0.25, 0.35, 5)
    flowers(img, [(cx + np.cos(b) * 196, base - 268 - np.sin(b) * 212) for b in (0.35, 0.9, 2.1, 2.75)], ['#b9b2ff', '#fff7ea', '#f7a8c4'], 4, (9, 13))
    disc(img, cx, base - 470, 30, 30, GOLD, 4, 6, edge=0.9)
    star(img, cx, base - 470, 22, '#fff0b4', 4, 4, 0.36, 2)
    for s in (-1, 1):
        mushroom(img, cx + s * 206, base, 1.2, '#54c9b4' if s < 0 else '#e3a13c', 3)
        grass(img, cx + s * 180, base, 110, 24, MOSS[2:], 6)


def r_galhos_bars(img, cx, base):
    for i, x in enumerate((-116, -58, 0, 58, 116)):
        h = 330 + 34 * np.sin(i * 1.9 + 1)
        root(img, [(cx + x, base), (cx + x + (-1) ** i * 7, base - h * 0.5), (cx + x + (-1) ** i * 2, base - h)], 27, 17, ['#96693f', '#7a5230', '#8a5e39'][i % 3], i + 3, 5)
    for y in (108, 246):
        u = np.linspace(-1, 1, 40)
        line(img, np.stack([cx + u * 146, base - y + 9 * np.sin(u * 9 + y)], 1), 10, '#3f7f4c', 4, 4, edge=0.7)
        r = np.random.default_rng(y)
        N = 26
        x = r.uniform(-140, 140, N)
        leaves(img, np.stack([cx + x, base - y + r.uniform(-6, 6, N)], 1), r.uniform(14, 24, N), r.uniform(0, 6.28, N), r.uniform(7, 11, N), np.array([rgb(MOSS[int(v)]) for v in r.integers(2, 6, N)]), 0.25, 0.35, 5)
    disc(img, cx, base - 178, 25, 27, '#7a5230', 4, 5, grain='madeira')
    disc(img, cx, base - 182, 7, 7, '#1d130c', 3, 0.8)
    bit(img, cx - 3, base - 182, cx + 3, base - 164, '#1d130c', 3, 1, 0.6)


def r_vitoria(img, cx, base):
    cy = base - 84
    a = np.linspace(0.10, 2 * np.pi - 0.10, 100)
    for k, c, th in ((1.0, '#2f6b45', 6), (0.93, '#4f9a55', 3), (0.80, '#63ad5d', 1)):
        q = np.concatenate([[(cx + 14, cy)], np.stack([cx + np.cos(a) * 160 * k, cy + np.sin(a) * 78 * k], 1)])
        shape(img, q, c, 4, th, 0.45, 0.8, 'papel', 1.4)
    for b in np.linspace(0.45, 2 * np.pi - 0.45, 11):
        line(img, [(cx + 8, cy), (cx + np.cos(b) * 132, cy + np.sin(b) * 62)], 3, '#93cc74', 4, 0.8, edge=0.3, shadow=0.2)
    for k, (n, l, w, c) in enumerate(((9, 58, 23, '#e0688f'), (8, 46, 20, '#f193b0'), (6, 32, 16, '#fcc7d6'))):       # lotus
        for i in range(n):
            t = np.pi * (0.06 + 0.88 * (i + 0.5) / n)
            d = np.array([-np.cos(t), -np.sin(t) * 0.95])
            m = np.array([-d[1], d[0]])
            p = np.array([cx - 18, cy - 4 + k * 3])
            shape(img, [p, p + d * l * 0.55 + m * w * 0.6, p + d * l * 1.12, p + d * l * 0.55 - m * w * 0.6], c, i + k * 9, 2.6, 0.4, 0.8)
    disc(img, cx - 18, cy - 8, 12, 9, '#f7c65d', 4, 2)
    disc(img, cx + 84, cy + 28, 7, 5, '#c9ecf2', 4, 1.4)


def r_banco(img, cx, base):
    iron = '#2f3a5e'
    for s in (-1, 1):
        x = cx + s * 118
        line(img, [(x + s * 6, base - 164), (x, base - 84), (x + s * 12, base - 3)], 10, iron, 4, 4, edge=0.8)
        line(img, [(x - s * 44, base - 66), (x - s * 38, base - 3)], 9, iron, 4, 3, edge=0.8)
        line(img, [(x + s * 2, base - 108), (x - s * 40, base - 106), (x - s * 46, base - 74)], 8, iron, 4, 3, edge=0.8)
        disc(img, x + s * 7, base - 168, 7, 7, GOLD, 4, 3)
    for i, y in enumerate((156, 130, 104)):
        plank(img, cx - 160, base - y - 10, cx + 160, base - y + 10, ['#3f7fc0', '#356fad', '#4c8fd0'][i], 5 + i, 5, 4)
        for s in (-1, 1):
            nail(img, cx + s * 120, base - y, 0.7)
    for i, y in enumerate((74, 60)):
        plank(img, cx - 164, base - y - 8, cx + 164, base - y + 8, ['#356fad', '#4c8fd0'][i], 9 + i, 5, 5)


def r_cerca(img, cx, base):
    for y in (44, 100):
        plank(img, cx - 300, base - y - 9, cx + 300, base - y + 9, '#e6d3ab', 4, 4, 4)
    n = 11
    for i in range(n):
        x = cx - 278 + i * 556 / (n - 1)
        h = 142 + 8 * np.sin(i * 2.4)
        shape(img, [(x - 18, base), (x - 18, base - h + 20), (x, base - h), (x + 18, base - h + 20), (x + 18, base)], ['#fbf2de', '#f3e6c8', '#fff8ea'][i % 3], i, 5, 0.5, 0.8, 'madeira', 1.4)
        for y in (44, 100):
            nail(img, x, base - y, 0.6)
    r = np.random.default_rng(5)
    N = 90
    x = np.concatenate([r.normal(-190, 40, N // 2), r.normal(170, 52, N // 2)])
    leaves(img, np.stack([cx + x, base - r.uniform(0, 84, N)], 1), r.uniform(13, 26, N), r.uniform(0, 6.28, N), r.uniform(7, 11, N), np.array([rgb(LEAF[int(v)]) for v in r.integers(1, 6, N)]), 0.25, 0.35, 5)
    flowers(img, [(cx + a, base - b) for a, b in ((-214, 60), (-176, 40), (-196, 84), (150, 62), (188, 44), (206, 78))], ['#f7a8c4', '#fff7ea', '#ffe07a'], 4, (8, 12))
    grass(img, cx, base, 580, 80, LEAF[1:], 6, (9, 20))


def r_gaveteiro(img, cx, base):
    bit(img, cx - 158, base - 520, cx + 158, base - 4, '#3f5f50', 4, 6, 8, 0.8)
    bit(img, cx - 166, base - 528, cx + 166, base - 506, '#55786a', 4, 5, 6, 0.8)
    for i in range(4):
        y = base - 16 - i * 121
        bit(img, cx - 142, y - 112, cx + 142, y, '#2f493d', 5 + i, 4, 1, 0.3)
        bit(img, cx - 137, y - 107, cx + 137, y - 5, ['#6f9484', '#66897a', '#789d8c', '#6f9484'][i], 6 + i, 4, 3, 0.9)
        bit(img, cx - 44, y - 96, cx + 44, y - 66, GOLD, 4, 3, 2.4, 0.9)
        bit(img, cx - 38, y - 91, cx + 38, y - 71, '#fff6df', 5, 2, 0.6, 0.5)
        line(img, [(cx - 24, y - 81), (cx + (20 if i % 2 else 10), y - 81)], 3, '#8d7a62', 3, 0.4, edge=0.1, shadow=0.1)
        line(img, [(cx - 30, y - 48), (cx - 26, y - 32), (cx + 26, y - 32), (cx + 30, y - 48)], 8, '#e0b35a', 4, 3, edge=0.9)
    for x, y, a in ((-112, 506, -0.1), (96, 392, 0.2), (-126, 262, -0.25)):    # papers trying to escape
        c, s = np.cos(a), np.sin(a)
        q = np.array([(-30, -46), (30, -46), (30, 8), (-30, 8)]) @ np.array([[c, s], [-s, c]])
        shape(img, q + [cx + x, base - y], '#fff6df', 5, 3, 0.4, 0.8)
        line(img, np.array([(-18, -30), (18, -30)]) @ np.array([[c, s], [-s, c]]) + [cx + x, base - y], 3, '#8d7a62', 3, 0.4, edge=0.1, shadow=0.1)


def r_livros(img, cx, base):
    y = base
    for k, (w, h, c, dx) in enumerate(((280, 50, '#2f5a8e', 0), (236, 46, '#b5392e', -12), (206, 42, '#c9962f', 10))):
        x = cx + dx - w / 2
        bit(img, x, y - h, x + w, y, tone(c, 0.84), k, 7, 6, 0.8)
        bit(img, x - 3 + (14 if k % 2 else 0), y - h + 7, x + w - (14 if not k % 2 else -4), y - 7, '#efe0b8', k + 3, 3, 1.4, 0.5)
        for j in range(4):
            bit(img, x + 14, y - h + 12 + j * (h - 24) / 4, x + w - 14, y - h + 13.6 + j * (h - 24) / 4, '#cdb98c', 1, 0, 0.4, 0.1, 0.1)
        a = x if k % 2 else x + w - 30
        bit(img, a, y - h, a + 30, y, c, k + 5, 6, 3, 0.8)
        for d in (0.2, 0.7):
            bit(img, a + 1, y - h + h * d, a + 29, y - h + h * d + 5, GOLD, 2, 0, 0.8)
        y -= h - 1
    disc(img, cx + 6, y - 4, 34, 9, '#d9a441', 4, 3, edge=0.9)
    bit(img, cx - 9, y - 64, cx + 21, y - 6, '#f6ead0', 7, 5, 4, 0.6)
    shape(img, [(cx + 14, y - 62), (cx + 23, y - 62), (cx + 22, y - 32), (cx + 18, y - 26), (cx + 14, y - 32)], '#fffaf0', 3, 2.4)
    line(img, [(cx + 6, y - 62), (cx + 7, y - 74)], 3, '#3a2418', 2, 1)
    for rx, ry, dy, c in ((12, 28, 0, '#ff8f24'), (9, 20, 5, '#ffc23f'), (5, 12, 10, '#fff3c4')):
        t = np.linspace(0, 2 * np.pi, 44)
        s = 0.5 - 0.5 * np.cos(t)
        shape(img, np.stack([cx + 7 + np.sin(t) * rx * (0.35 + 0.95 * s), y - 92 + dy - ry * np.cos(t)], 1), c, 5, 1, 0, 0.2, force=0.3)


def r_teia(img, cx, base):
    x0, y0 = cx - 160, base - 322
    A = np.linspace(0.04, np.pi / 2 - 0.02, 7)
    Ls = [306, 268, 282, 256, 286, 262, 300]
    for a, l in zip(A, Ls):
        line(img, [(x0, y0), (x0 + np.cos(a) * l, y0 + np.sin(a) * l)], 4.4, '#f4efe2', 4, 1.6, edge=0.5)
    for k in (0.22, 0.38, 0.55, 0.73, 0.90):
        pts = []
        for i in range(6):
            p = np.array([x0 + np.cos(A[i]) * Ls[i] * k, y0 + np.sin(A[i]) * Ls[i] * k])
            q = np.array([x0 + np.cos(A[i + 1]) * Ls[i + 1] * k, y0 + np.sin(A[i + 1]) * Ls[i + 1] * k])
            m = (p + q) / 2 * 0.93 + np.array([x0, y0]) * 0.07
            u = np.linspace(0, 1, 9)[:, None]
            pts.append((1 - u) ** 2 * p + 2 * u * (1 - u) * m + u * u * q)
        line(img, np.concatenate(pts), 3.6, '#fffaf0', 4, 1.3, edge=0.4)
    for (i, k, c) in ((1, 0.73, '#d8483a'), (3, 0.55, '#e3a13c'), (5, 0.90, '#4c8fd0'), (2, 0.90, '#7fce7f')):      # clips caught in it
        disc(img, x0 + np.cos(A[i]) * Ls[i] * k, y0 + np.sin(A[i]) * Ls[i] * k, 9, 9, c, 4, 3)
    x, y = x0 + 196, y0 + 236
    line(img, [(x, y0 + 150), (x, y - 16)], 3, '#fffaf0', 3, 1)
    for s in (-1, 1):
        for d in (-12, -4, 5, 13):
            line(img, [(x, y + d * 0.5), (x + s * 20, y + d * 1.4 - 9), (x + s * 29, y + d * 2)], 3, '#33283c', 3, 1)
    disc(img, x, y, 17, 19, '#4a3a5c', 4, 4)
    eyes(img, x, y - 3, 6)


def gate_arch(img, cx, base, w, h, pal, seed=4):
    n = 11
    t = np.linspace(np.pi, 0, n + 1)
    Y = base - h + w / 2
    for i in range(n):
        a, b = t[i] - 0.012, t[i + 1] + 0.012
        R0, R1 = w / 2, w / 2 - 46
        q = [(cx + np.cos(a) * R0, Y - np.sin(a) * R0), (cx + np.cos(b) * R0, Y - np.sin(b) * R0), (cx + np.cos(b) * R1, Y - np.sin(b) * R1), (cx + np.cos(a) * R1, Y - np.sin(a) * R1)]
        shape(img, q, pal[i % len(pal)], seed + i, 6, 0.5, 0.8, 'pedra', 1.6)
    m = max(2, int((base - Y) / 52))
    for s in (-1, 1):
        for j in range(m):
            y1, y0_ = base - j * (base - Y) / m, base - (j + 1) * (base - Y) / m
            x = cx + s * (w / 2 - 23)
            bit(img, x - 25 - (j % 2) * 3, y0_ + 2, x + 25 + (j % 2) * 3, y1 - 1, pal[(j + (s > 0)) % len(pal)], seed + j, 5, 6, 0.8, grain='pedra', force=1.6)


def r_portao_arch(img, cx, base):
    gate_arch(img, cx, base, 440, 540, ['#a08670', '#8f7660', '#b0967e'])
    disc(img, cx, base - 516, 33, 33, GOLD, 4, 7, edge=0.9)
    star(img, cx, base - 516, 24, '#d8483a', 4, 4, 0.34, 2)
    for s in (-1, 1):
        lantern(img, cx + s * 196, base - 250, 1.15)


def r_portao_bars(img, cx, base):
    iron, lite = '#4b5468', '#79849c'
    for i, x in enumerate((-132, -88, -44, 0, 44, 88, 132)):
        h = 330 + 104 * np.sqrt(max(0, 1 - (x / 172) ** 2))
        line(img, [(cx + x, base - 2), (cx + x, base - h)], 11, iron if i % 2 else lite, i, 5, edge=0.9)
        shape(img, [(cx + x - 11, base - h + 4), (cx + x, base - h - 30), (cx + x + 11, base - h + 4)], GOLD, i, 4, 0.5, 0.9)
    for y in (70, 250):
        bit(img, cx - 158, base - y - 9, cx + 158, base - y + 9, iron, 4, 5, 5, 0.9)
    for s in (-1, 1):
        t = np.linspace(0, 5, 60)
        line(img, np.stack([cx + s * (42 + np.cos(t) * (36 - 5 * t)), base - 160 + np.sin(t) * (36 - 5 * t)], 1), 7, lite, 4, 3, edge=0.9)
    disc(img, cx, base - 160, 27, 29, GOLD, 4, 6, edge=0.9)
    disc(img, cx, base - 165, 7, 7, '#1d1a22', 3, 0.8)
    bit(img, cx - 3.4, base - 165, cx + 3.4, base - 144, '#1d1a22', 3, 1, 0.6)


def r_costura(img, cx, base):
    for s in (-1, 1):
        shape(img, [(cx + s * 268, base - 200), (cx + s * 236, base - 200), (cx + s * 246, base), (cx + s * 270, base)], '#8a5a34', 4, 6, 0.5, 0.8, 'madeira', 1.7)
    line(img, [(cx - 248, base - 60), (cx + 248, base - 60)], 13, '#7d4c2a', 4, 5, grain='madeira')
    timber(img, cx - 310, base - 226, cx + 310, base - 194, 5, '#a86f39', 8)
    for x in (-196, 18):                                                   # sewing frame
        timber(img, cx + x - 9, base - 420, cx + x + 9, base - 224, 5, '#96693f', 4)
        disc(img, cx + x, base - 426, 12, 12, GOLD, 4, 4)
    timber(img, cx - 214, base - 408, cx + 36, base - 390, 6, '#b97f45', 5)
    for i in range(7):
        line(img, [(cx - 172 + i * 27, base - 392), (cx - 172 + i * 27, base - 266)], 3, '#f6ecd0', 3, 1.2, edge=0.4)
    for j in range(5):
        bit(img, cx - 184 + j * 2, base - 268 + j * 9, cx + 8 - j * 2, base - 258 + j * 9, ['#fff6df', '#efe0b8'][j % 2], j, 2, 2, 0.7)
    for i, (x, c) in enumerate(((78, '#d8483a'), (122, '#2f8f8a'), (166, '#e3a13c'))):      # spools
        bit(img, cx + x - 15, base - 274, cx + x + 15, base - 226, c, i, 3, 4, 0.8)
        for j in range(4):
            line(img, [(cx + x - 14, base - 264 + j * 11), (cx + x + 14, base - 260 + j * 11)], 2, tone(c, 0.7), 2, 0.5, edge=0.1, shadow=0.1)
        for y in (278, 230):
            bit(img, cx + x - 20, base - y - 5, cx + x + 20, base - y + 5, '#c98f55', i, 3, 3, 0.8, grain='madeira')
    line(img, [(cx + 228, base - 226), (cx + 286, base - 432)], 7, '#c9ced6', 4, 3, edge=0.9)
    disc(img, cx + 286, base - 434, 8, 12, '#c9ced6', 4, 3)
    line(img, [(cx + 284, base - 436), (cx + 240, base - 372), (cx + 190, base - 300), (cx + 166, base - 252)], 3, '#e3a13c', 3, 1)
    shape(img, [(cx + 196, base - 40), (cx + 60, base - 40), (cx + 74, base - 4), (cx + 184, base - 4)], '#c9a877', 4, 5, 0.5, 0.8)
    for i, x in enumerate((84, 116, 150, 176)):
        line(img, [(cx + x, base - 36), (cx + x + (i - 1.5) * 9, base - 104 - i % 2 * 14)], 17, ['#fff6df', '#f3dcae', '#e8f1ff', '#fbd3de'][i], i, 4, edge=0.8)


def r_pipa(img, cx, base, whole=True):
    peg = (cx, base - 18)
    if whole:
        u = np.linspace(0, 1, 40)
        line(img, np.stack([cx + 9 * np.sin(u * 5), base - 30 - u * 300], 1), 3, '#8d7a62', 3, 1, edge=0.2)
        y = base - 418
        kite(img, cx, y, 96, '#f2b53a', '#f8d77c', 5)
        line(img, [(cx, y - 94), (cx, y + 98)], 4, '#8a5a34', 3, 1.4)
        line(img, [(cx - 67, y), (cx + 67, y)], 4, '#8a5a34', 3, 1.4)
        star(img, cx, y, 26, '#d8483a', 4, 5, 0.46, 3)
        for i in range(4):
            yb = y + 122 + i * 30
            x = cx + 9 * np.sin((base - 30 - yb) / 300 * 5)
            for s in (-1, 1):
                shape(img, [(x, yb), (x + s * 21, yb - 11), (x + s * 21, yb + 11)], ['#d8483a', '#2f8f8a', '#3f7fc0', '#e3a13c'][i], i, 2.4, 0.4, 0.8)
    else:
        line(img, [(cx, base - 30), (cx + 6, base - 58), (cx - 5, base - 84), (cx + 13, base - 104), (cx + 26, base - 96)], 3.4, '#8d7a62', 3, 1, edge=0.2)
    rock(img, cx, base, 66, 32, ['#7d6a52', '#a08a6c', '#c9b28f', '#e6d3ab'], 5, None, 9)
    line(img, [(cx, base - 22), (cx, base - 46)], 9, '#8a5a34', 3, 4, grain='madeira')


def r_estaca(img, cx, base):
    trunk(img, cx, base, 58, 196, '#8a5e39', 5, 0, False)
    disc(img, cx, base - 196, 18, 7, '#e0b478', 4, 2, grain='madeira')
    for y in (118, 130, 142):
        line(img, [(cx - 28, base - y - 3), (cx, base - y + 4), (cx + 28, base - y - 3)], 9, '#e9d7ae', y, 3, edge=0.8)
    grass(img, cx, base, 90, 24, LEAF[1:], 6, (9, 20))


def r_quadro(img, cx, base):
    for s in (-1, 1):
        line(img, [(cx + s * 96, base - 190), (cx + s * 124, base - 2)], 15, '#7d4c2a', 4, 6, grain='madeira', force=1.6)
    bit(img, cx - 156, base - 372, cx + 156, base - 152, '#8a5a34', 5, 6, 8, 0.8, grain='madeira', force=1.7)
    bit(img, cx - 140, base - 356, cx + 140, base - 168, '#d9a86a', 5, 3, 1, 0.4, grain='pedra')
    shape(img, [(cx - 176, base - 366), (cx + 176, base - 366), (cx + 128, base - 412), (cx - 128, base - 412)], '#c9412f', 5, 7, 0.5, 0.8)
    for i in range(6):
        shape(img, [(cx - 170 + i * 58, base - 366), (cx - 120 + i * 58, base - 366), (cx - 145 + i * 58, base - 346)], '#fbeed2' if i % 2 else '#e2a33c', i, 3, 0.4, 0.8)
    r = np.random.default_rng(3)
    for k, (x, y, w, h, c, p) in enumerate(((-84, 306, 78, 62, '#fff6df', '#d8483a'), (10, 316, 74, 56, '#f8dfa0', '#2f8f8a'), (92, 296, 62, 74, '#e8f1ff', '#e3a13c'), (-88, 220, 70, 56, '#fbd3de', '#3f7fc0'), (0, 226, 80, 64, '#fff6df', '#d8483a'), (92, 208, 66, 48, '#dff0d8', '#7f7be0'))):
        a = r.uniform(-0.12, 0.12)
        R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
        o = np.array([cx + x, base - y])
        shape(img, np.array([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]) @ R + o, c, k, 3, 0.4, 0.8)
        for j in range(3):
            line(img, np.array([(-w * 0.32, -h * 0.12 + j * 10), (w * (0.32 - 0.1 * (j % 2)), -h * 0.12 + j * 10)]) @ R + o, 2.6, '#8d7a62', 3, 0.4, edge=0.1, shadow=0.1)
        nail(img, *(np.array([0, -h * 0.38]) @ R + o), 1.2, p)
    grass(img, cx - 120, base, 80, 18, LEAF[1:], 6, (9, 20))
    grass(img, cx + 120, base, 80, 18, LEAF[1:], 7, (9, 20))


def r_poste_cais(img, cx, base):
    trunk(img, cx, base, 84, 420, '#7a5230', 5, 0, False)
    disc(img, cx, base - 420, 25, 9, '#e0b478', 4, 3, grain='madeira')
    for y in range(292, 344, 11):
        line(img, [(cx - 34, base - y - 4), (cx, base - y + 5), (cx + 34, base - y - 4)], 11, '#3f6fa0' if y % 2 else '#4f82b6', y, 3, edge=0.8)
    c = (cx + 62, base - 206)
    line(img, [(cx + 14, base - 296), c], 5, '#e9d7ae', 3, 2)
    for i in range(8):
        a, b = i * np.pi / 4, (i + 1) * np.pi / 4
        t = np.linspace(a, b, 8)
        q = np.concatenate([np.stack([c[0] + np.cos(t) * 52, c[1] + np.sin(t) * 52], 1), np.stack([c[0] + np.cos(t) * 27, c[1] + np.sin(t) * 27], 1)[::-1]])
        shape(img, q, '#e5533d' if i % 2 else '#fff6df', i, 5, 0.45, 0.9)
    for y, k in ((46, 1.0), (30, 0.8), (62, 0.7)):
        disc(img, cx - 24 + k * 20, base - y, 9 * k, 8 * k, '#d8d2c0', int(y), 3)
    frond(img, cx - 36, base, -1.7, 70, ['#2f7f74', '#3f9a86', '#5cb79a', '#86d0ac'], 5, 0.1, 14, 13)


def r_trem(img, cx, base):
    """The little express: engine and two cars."""
    rail = base - 6
    def wheel(x, R, col='#8c2f2a'):
        disc(img, x, rail - R, R, R, '#23222c', 4, 5, edge=0.8)
        disc(img, x, rail - R, R * 0.80, R * 0.80, col, 4, 1.6, edge=0.8)
        for a in np.linspace(0, np.pi, 5)[:-1]:
            d = np.array([np.cos(a), np.sin(a)]) * R * 0.74
            line(img, [np.array([x, rail - R]) - d, np.array([x, rail - R]) + d], R * 0.12, '#e9b84f', 3, 1, edge=0.4)
        disc(img, x, rail - R, R * 0.24, R * 0.24, GOLD, 4, 3, edge=0.9)
    def car(x0, x1, col, dark, seed):
        bit(img, x0, rail - 330, x1, rail - 74, dark, seed, 9, 8, 0.8)
        bit(img, x0 + 8, rail - 316, x1 - 8, rail - 84, col, seed + 1, 7, 1.4, 0.6, force=1.4)
        bit(img, x0 + 6, rail - 172, x1 - 6, rail - 160, GOLD, seed, 2, 2, 0.9)
        n = 4
        for i in range(n):
            x = x0 + (i + 0.5) * (x1 - x0) / n
            bit(img, x - 44, rail - 300, x + 44, rail - 186, GOLD, i, 8, 4, 0.9)
            bit(img, x - 36, rail - 292, x + 36, rail - 194, '#ffd97c', i + 3, 5, 0.8, 0.4, force=0.5)
            shape(img, [(x - 36, rail - 292), (x - 8, rail - 292), (x - 36, rail - 240)], '#c9412f', i, 1.6, 0.3, 0.7)
            shape(img, [(x + 36, rail - 292), (x + 8, rail - 292), (x + 36, rail - 240)], '#c9412f', i, 1.6, 0.3, 0.7)
        t = np.linspace(0, 1, 30)
        q = np.concatenate([np.stack([x0 - 16 + (x1 - x0 + 32) * t, rail - 324 - 46 * np.sin(np.pi * t) ** 0.35], 1), [(x1 + 16, rail - 320), (x0 - 16, rail - 320)]])
        shape(img, q, '#4a3144', seed + 3, 7, 0.5, 0.8)
        for u in (0.3, 0.7):
            bit(img, x0 + (x1 - x0) * u - 16, rail - 392, x0 + (x1 - x0) * u + 16, rail - 366, '#6b7380', seed, 4, 4, 0.8)
        bit(img, x0 - 6, rail - 84, x1 + 6, rail - 58, '#33283c', seed, 4, 5, 0.8)
        star(img, (x0 + x1) / 2, rail - 124, 27, GOLD, 4, 4, 0.36, 3)
        for u in (0.17, 0.31, 0.69, 0.83):
            wheel(x0 + (x1 - x0) * u, 38)
    L0 = cx - 910
    line(img, [(L0 + 540, rail - 66), (L0 + 600, rail - 66)], 13, '#33283c', 3, 4)
    line(img, [(L0 + 1130, rail - 66), (L0 + 1200, rail - 66)], 13, '#33283c', 3, 4)
    car(L0, L0 + 545, '#2f5f9e', '#1f3f70', 4)
    car(L0 + 595, L0 + 1140, '#1f8f86', '#15635e', 9)
    X = L0 + 1190                                                          # engine
    bit(img, X - 4, rail - 92, X + 610, rail - 56, '#33283c', 4, 5, 7, 0.8)
    bit(img, X, rail - 372, X + 196, rail - 84, '#8c1f2a', 5, 8, 8, 0.8)
    bit(img, X + 9, rail - 362, X + 187, rail - 94, '#c23340', 6, 6, 1.4, 0.7, force=1.4)
    bit(img, X + 32, rail - 336, X + 164, rail - 222, GOLD, 4, 8, 4, 0.9)
    bit(img, X + 41, rail - 327, X + 155, rail - 231, '#ffd97c', 4, 5, 0.8, 0.4, force=0.5)
    shape(img, [(X - 22, rail - 368), (X + 220, rail - 368), (X + 196, rail - 410), (X + 6, rail - 410)], '#4a3144', 5, 7, 0.5, 0.8)
    k = np.clip((yy - (rail - 300)) / 200, 0, 1)
    sh = (1.22 - 0.62 * np.abs(k - 0.28) ** 0.8 * 1.3)[..., None]
    paste(img, rr(X + 180, rail - 300, X + 560, rail - 100, 30), np.ones_like(img) * rgb('#2c4f58') * sh, 5, 8, 0.5, 0.9)
    for x in (230, 330, 430, 530):
        bit(img, X + x - 7, rail - 304, X + x + 7, rail - 97, GOLD, 4, 3, 3, 0.9)
    disc(img, X + 566, rail - 200, 30, 102, '#24404a', 5, 7)
    disc(img, X + 570, rail - 200, 23, 88, '#3b6a74', 5, 2)
    disc(img, X + 594, rail - 246, 30, 30, GOLD, 4, 6, edge=0.9)
    disc(img, X + 600, rail - 246, 21, 22, '#fff3bd', 4, 1.4)
    shape(img, [(X + 452, rail - 296), (X + 512, rail - 296), (X + 500, rail - 378), (X + 464, rail - 378)], '#24404a', 5, 7, 0.5, 0.8)
    shape(img, [(X + 440, rail - 372), (X + 524, rail - 372), (X + 540, rail - 412), (X + 424, rail - 412)], '#c23340', 5, 7, 0.5, 0.9)
    bit(img, X + 430, rail - 418, X + 534, rail - 406, GOLD, 4, 4, 4, 0.9)
    shape(img, arch(X + 296, rail - 290, 74, 72), GOLD, 5, 6, 0.5, 0.9)
    bit(img, X + 360, rail - 334, X + 392, rail - 292, '#d9a441', 5, 5, 4, 0.9)
    shape(img, [(X + 590, rail - 84), (X + 664, rail - 4), (X + 560, rail - 4), (X + 560, rail - 84)], '#c23340', 5, 6, 0.5, 0.8)
    for i in range(5):
        line(img, [(X + 584 - i * 3, rail - 80), (X + 646 - i * 21, rail - 8)], 5, GOLD, 4, 1.6)
    for x in (62, 176, 290):
        wheel(X + x, 58, '#a8322e')
    for x in (404, 482):
        wheel(X + x, 36, '#a8322e')
    line(img, [(X + 62, rail - 44), (X + 290, rail - 44), (X + 440, rail - 74)], 13, '#c9ced6', 4, 5, edge=0.9)
    for x in (62, 176, 290):
        disc(img, X + x, rail - 44, 9, 9, GOLD, 4, 3)


BATCH2 = {
    'vila/barril': r_barril, 'vila/caixote': r_caixote, 'vila/placa': r_placa, 'vila/poste': r_poste, 'deserto/laje': r_laje, 'deserto/areia_movedica': r_areia,
    'deserto/relogio_sol:base': r_sol_base, 'deserto/relogio_sol:stuck': lambda i, x, b: r_sol(i, x, b, 24, -96, False), 'deserto/relogio_sol:moving': lambda i, x, b: r_sol(i, x, b, 4, 98, True),
    'deserto/tenda': r_tenda, 'teatro/refletor:main': r_refletor, 'teatro/refletor:lit': r_refletor_lit, 'teatro/poltronas': r_poltronas,
    'teatro/painel:frame': r_painel_frame, 'teatro/painel:flat': r_painel_flat, 'teatro/lua_cenario': r_lua, 'teatro/arara': r_arara, 'teatro/espelho': r_espelho, 'teatro/caixa_ponto': r_caixa_ponto,
    'ferrovia/mala': r_mala, 'ferrovia/banco_estacao': r_banco_estacao, 'ferrovia/relogio_estacao': r_relogio, 'ferrovia/trem': r_trem, 'castelo/armadura': r_armadura,
    'espelhos/prisma_pedestal': r_prisma, 'espelhos/casa_iglu': r_iglu, 'arquipelago/naufragio': r_naufragio, 'arquipelago/farol_prop:main': r_farol, 'arquipelago/farol_prop:luz': r_farol_luz,
    'arquipelago/poste_cais': r_poste_cais, 'bosque/toco': r_toco, 'bosque/tronco': r_tronco, 'bosque/casa_lanterna:main': r_casa_lanterna,
    'bosque/portao_galhos:arch': r_galhos_arch, 'bosque/portao_galhos:bars': r_galhos_bars, 'bosque/vitoria_regia': r_vitoria, 'vila/banco': r_banco, 'vila/cerca': r_cerca, 'vila/estaca': r_estaca, 'vila/quadro': r_quadro,
    'porao/arquivo': r_gaveteiro, 'porao/livros': r_livros, 'porao/teia': r_teia, 'porao/portao:arch': r_portao_arch, 'porao/portao:bars': r_portao_bars,
    'arquivo/mesa_costura': r_costura, 'cidade/pipa:main': r_pipa, 'cidade/pipa:cut': lambda i, x, b: r_pipa(i, x, b, False),
}
RECIPES.update(BATCH2)


def job(n):
    cv2.setNumThreads(1)
    return make(n)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    path = f'{OUT}/pecas.json'
    db = json.load(open(path)) if os.path.exists(path) else {}
    with ProcessPoolExecutor(4) as ex:
        for base, part, e, (w, h) in ex.map(job, sys.argv[1:] or RECIPES):
            d = db.setdefault('scenery/' + base, dict(w=w, h=h, parts={}))
            d['parts'][part] = e
            print(base, part, e['w'], e['h'], os.path.getsize(f'{OUT}/{e["file"]}') // 1024, flush=True)
    json.dump(db, open(path, 'w'), indent=1, sort_keys=True)
