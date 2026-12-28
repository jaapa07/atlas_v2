"""Paints the walls of the closed rooms: assets/plates/parede/<wall>.webp (run: python tools/paredes.py [names]).

105 pixels per world unit; the last row stands on the floor and the picture is mirrored past its sides. Openings (windows, arcades) are left
transparent so that the painted view behind them can slide by.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
import pisos_lib as L

L.size(2560, 700)
from pisos_lib import *

OUT = f'{ROOT}/assets/plates/parede'
GOLD, DARK = '#d9a441', '#3a2418'


def rr(x0, y0, x1, y1, r=5):
    """Rounded rectangle."""
    m = np.zeros((H, W), np.uint8)
    x0, y0, x1, y1 = [int(round(v)) for v in (x0, y0, x1, y1)]
    r = int(min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    cv2.rectangle(m, (x0 + r, y0), (x1 - r, y1), 255, -1)
    cv2.rectangle(m, (x0, y0 + r), (x1, y1 - r), 255, -1)
    for a, b in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        cv2.circle(m, (a, b), r, 255, -1, cv2.LINE_AA)
    return blur(m.astype(np.float32) / 255, 0.6)


def bit(img, x0, y0, x1, y1, col, seed=1, r=3, thick=2.4, edge=0.5, shadow=0.4, grain='papel', force=1.0):
    """A small rounded card: cheap, made for books, bricks, boards and jars."""
    x0, y0, x1, y1 = [int(round(v)) for v in (x0, y0, x1, y1)]
    p = int(thick * 4 + 4)
    X0, Y0, X1, Y1 = max(0, x0 - p), max(0, y0 - p), min(W, x1 + p), min(H, y1 + p)
    if X1 - X0 < 3 or Y1 - Y0 < 3 or x1 <= x0 or y1 <= y0:
        return img
    m = np.zeros((Y1 - Y0, X1 - X0), np.uint8)
    r = int(min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    a, b, c, d = x0 - X0, y0 - Y0, x1 - X0 - 1, y1 - Y0 - 1
    cv2.rectangle(m, (a + r, b), (c - r, d), 255, -1)
    cv2.rectangle(m, (a, b + r), (c, d - r), 255, -1)
    if r:
        for u, v in ((a + r, b + r), (c - r, b + r), (a + r, d - r), (c - r, d - r)):
            cv2.circle(m, (u, v), r, 255, -1, cv2.LINE_AA)
    return stick(img, (slice(Y0, Y1), slice(X0, X1)), cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 0.5), rgb(col) if isinstance(col, str) else col, seed, thick, shadow, edge, grain, force)


def shape(img, pts, col, seed=1, thick=3, shadow=0.4, edge=0.5, grain='papel', force=1.0):
    return paste(img, poly(np.asarray(pts, np.float32)), rgb(col) if isinstance(col, str) else col, seed, thick, shadow, edge, grain, force)


def disc(img, x, y, rx, ry, col, seed=1, thick=2.4, wob=0.0, **o):
    return paste(img, ellipse(x, y, rx, ry, wob, seed, 60), rgb(col) if isinstance(col, str) else col, seed, thick, **o)


def line(img, pts, w, col, seed=1, thick=2.4, **o):
    return paste(img, stroke(pts, w), rgb(col), seed, thick, **o)


def arch(cx, base, w, h, point=0.0):
    """Outline of an arched opening; point > 0 makes it ogival."""
    r = w / 2
    t = np.linspace(np.pi, 0, 41)
    ry = r * (1 + point)
    x = cx + np.cos(t) * r * (1 - point * 0.25 * np.sin(t) ** 2 * np.abs(np.cos(t)))
    return np.concatenate([[(cx - r, base)], np.stack([x, base - (h - ry) - np.sin(t) * ry], 1), [(cx + r, base)]])


def column(img, x, w, y0, y1, col, trim=GOLD, seed=1, flutes=5, cap=1.5, grain='pedra'):
    c = rgb(col)
    u = (xx - x) / (w / 2)
    s = np.ones((H, W, 3), np.float32) * c * (1.1 - 0.30 * np.clip(u, -1, 1) ** 2 - 0.14 * np.clip(u, -1, 1))[..., None]
    if flutes:
        mul(s, 1 + 0.07 * np.sin(u * np.pi * flutes))
    paste(img, rr(x - w / 2, y0, x + w / 2, y1, 2), s, seed, 7, 0.5, 0.35, grain, tex=True)
    for k, (d, hh, yy_) in enumerate(((1.12, 9, y0 + 34), (cap, 16, y0 + 20), (cap * 1.12, 12, y0 + 4), (1.25, 12, y1 - 30), (cap, 20, y1 - 14))):
        bit(img, x - w / 2 * d, yy_ - hh / 2, x + w / 2 * d, yy_ + hh / 2, (rgb(trim) if k in (0,) else c * 1.03), seed + k, 5, 4, 0.6, 0.45, grain)
    return img


def books(img, x0, x1, base, hmax, seed, pal=None):
    """A shelf of spines standing (and now and then lying or leaning)."""
    r = np.random.default_rng(seed)
    pal = pal or ['#8f2f2c', '#b5472f', '#2f5a6e', '#39736b', '#c08a35', '#5c3a5e', '#7b4a2c', '#d8c08a', '#33466e', '#9c5a34', '#54663a']
    x = x0
    while x < x1 - 7:
        if r.random() < 0.07 and x1 - x > 60:   # a small pile lying down
            w, y = r.uniform(38, 54), base
            for _ in range(int(r.integers(2, 5))):
                h = r.uniform(8, 13)
                if base - y + h > hmax * 0.9:
                    break
                o = r.uniform(-3, 3)
                bit(img, x + 3 + o, y - h, x + 3 + w + o, y, pal[r.integers(len(pal))], int(r.integers(999)), 2, 1.8)
                y -= h
            x += w + 7
            continue
        w, h = r.uniform(8, 19), hmax * r.uniform(0.68, 0.97)
        if r.random() < 0.05:
            x += w * 1.4
            continue
        w = min(w, x1 - x)
        c = pal[r.integers(len(pal))]
        bit(img, x, base - h, x + w - 0.8, base, rgb(c) * r.uniform(0.88, 1.12), int(r.integers(999)), 2.4, 1.8, 0.6, 0.45)
        if w > 10:
            for f in ((0.14, 0.2) if r.random() < 0.6 else (0.12, 0.82)):
                bit(img, x + 1, base - h * (1 - f) - 1.6, x + w - 2, base - h * (1 - f) + 1.6, GOLD if r.random() < 0.7 else '#f0dfb6', 3, 0, 0.6, 0.3, 0.2)
        x += w
    return img


def flame(img, x, y, k=1.0):
    """Candle flame: drawn last, over the graded light."""
    for rx, ry, dy, c, a in ((9, 17, 0, '#ff9d2e', 0.92), (6, 12, 3, '#ffd25a', 0.95), (3, 7, 6, '#fff6d2', 1)):
        t = np.linspace(0, 2 * np.pi, 30)
        q = np.stack([x + np.sin(t) * rx * k * (0.5 + 0.5 * (np.cos(t) * -0.5 + 0.5)) * 1.3, y + dy * k - ry * k * np.cos(t)], 1)
        mix(img, rgb(c), poly(q) * a)
    return img


def grade(img, amb, lamps, tone=(1.0, 0.98, 0.95), top=0.35):
    """Ambient light, darker towards the ceiling, plus a warm pool around each lamp (x, y, radius, force, colour)."""
    g = amb * (1 - top * np.clip(1 - yy / (H * 0.62), 0, 1) ** 1.4)
    l = g[..., None] * np.array(tone, np.float32)
    for x, y, r, a, c in lamps:
        d2 = ((xx - x) ** 2 + ((yy - y) * 1.05) ** 2) / (r * r)
        l = l + (np.exp(-d2 * 1.9) * a + np.exp(-d2 * 14) * a * 0.55)[..., None] * rgb(c) / 255
    img *= l
    return img


def halo(img, x, y, r, col, a=0.6):
    """Glow in the air in front of the wall (screen)."""
    k = (np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (r * r) * 2.2) * a)[..., None] * rgb(col)
    img[:] = 255 - (255 - np.clip(img, 0, 255)) * (1 - k / 255)
    return img


def save(name, img, alpha=None, q=82):
    os.makedirs(OUT, exist_ok=True)
    im = np.clip(img, 0, 255).astype(np.uint8)[..., ::-1]
    if alpha is not None:
        im = np.dstack([im, np.clip(alpha * 255, 0, 255).astype(np.uint8)])
    cv2.imwrite(f'{OUT}/{name}.webp', im, [cv2.IMWRITE_WEBP_QUALITY, q])
    return name, os.path.getsize(f'{OUT}/{name}.webp') // 1024


STONES = ['#b59c7e', '#a88f72', '#c2aa8b', '#9c8268', '#b0946f', '#a59a86']
TIMBER = ['#9a6238', '#8b5630', '#a86e40', '#7d4c2a']


def timber(img, x0, y0, x1, y1, seed=1, col=None, thick=6):
    """A squared beam with its grain, some knots and nail heads."""
    r = np.random.default_rng(seed)
    c = rgb(col or TIMBER[seed % 4])
    bit(img, x0, y0, x1, y1, c, seed, 5, thick, 0.7, 0.5, 'madeira', 1.5)
    long_x = x1 - x0 > y1 - y0
    for k in range(3):
        if long_x:
            y = y0 + (y1 - y0) * r.uniform(0.2, 0.85)
            a = x0 + (x1 - x0) * r.uniform(0.02, 0.6)
            bit(img, a, y, min(x1 - 6, a + (x1 - x0) * r.uniform(0.1, 0.35)), y + 1.6, c * 0.62, 1, 0, 0.6, 0.1, 0.1)
        else:
            x = x0 + (x1 - x0) * r.uniform(0.2, 0.85)
            a = y0 + (y1 - y0) * r.uniform(0.02, 0.6)
            bit(img, x, a, x + 1.6, min(y1 - 6, a + (y1 - y0) * r.uniform(0.1, 0.35)), c * 0.62, 1, 0, 0.6, 0.1, 0.1)
    return img


def lantern(img, x, y, k=1.0, metal='#3b3436'):
    """Hanging lantern: cap, glass and base; returns the lamp for grade()."""
    line(img, [(x, y - 60 * k), (x, y - 26 * k)], 3, metal, 1, 2)
    shape(img, [(x - 20 * k, y - 16 * k), (x - 7 * k, y - 30 * k), (x + 7 * k, y - 30 * k), (x + 20 * k, y - 16 * k)], metal, 2, 3)
    shape(img, [(x - 15 * k, y - 16 * k), (x + 15 * k, y - 16 * k), (x + 11 * k, y + 18 * k), (x - 11 * k, y + 18 * k)], '#ffd778', 3, 2, edge=0.3)
    for d in (-1, 0, 1):
        line(img, [(x + d * 15 * k, y - 16 * k), (x + d * 11 * k, y + 18 * k)], 2.4, metal, 4, 1)
    bit(img, x - 14 * k, y + 17 * k, x + 14 * k, y + 23 * k, metal, 5, 2, 2)
    return (x, y, 250 * k, 1.05, '#ffc873')


# ------------------------------------------------------------------ walls

def porao():
    r = np.random.default_rng(3)
    lab, _ = courses(7, 40, 54, 60, 118)
    img, _ = lay(warp(lab, 4, 5), STONES, '#4a372a', 5, 9, 9, 1, 5, 'pedra', 0.06)
    lamps = []
    for k, cx in enumerate((250, 940, 1630, 2320)):     # cellar niches with shelves
        q = arch(cx, H - 60, 330, 430)
        paste(img, stroke(q, 62), rgb('#8f7759'), 3, 6, 0.5, 0.6, 'pedra')
        P = q[1:-1]
        for i in range(0, len(P) - 1, 3):               # voussoirs
            a = P[i]
            d = np.array([a[0] - cx, min(0, a[1] - (H - 60 - 265))])
            d = d / (np.hypot(*d) + 1e-6)
            line(img, [a - d * 30, a + d * 30], 3, '#59442f', 3, 1, edge=0.1)
        inside = np.ones((H, W, 3), np.float32) * rgb('#5b412d')
        paste(img, poly(q), inside, 9, 2, 0.2, 0.2, 'madeira', tex=True)
        img *= 1 - (np.clip(blur(shift(1 - poly(q), 16, 20), 12), 0, 1) * poly(q) * 0.6)[..., None]
        for s, y in enumerate((H - 292, H - 176)):
            if k % 2 == 0:
                books(img, cx - 146, cx + 146, y, 92, 20 * k + s)
            else:
                x = cx - 138
                while x < cx + 118:                      # jars and bottles
                    w, h = r.uniform(24, 40), r.uniform(44, 82)
                    c = ['#5f8f86', '#b98a3e', '#8d5a72', '#6a8f55', '#a9643c', '#6d86a8'][int(r.integers(6))]
                    bit(img, x, y - h, x + w, y, c, int(r.integers(99)), 8, 2.6, 0.9)
                    bit(img, x + w * 0.24, y - h - 11, x + w * 0.76, y - h + 2, '#c9a877', 2, 3, 2)
                    bit(img, x + w * 0.2, y - h * 0.62, x + w * 0.8, y - h * 0.3, '#f0e2bd', 3, 2, 1.2)
                    x += w + r.uniform(5, 16)
            timber(img, cx - 160, y, cx + 160, y + 15, 3 + s, thick=4)
        bit(img, cx - 120, H - 130, cx - 26, H - 60, '#96643a', 4, 4, 4, 0.6, 0.5, 'madeira', 1.4)   # a crate
        for d in (-108, -76, -44):
            bit(img, cx + d - 2, H - 128, cx + d + 1, H - 62, '#5f3c20', 5, 0, 0.8)
        disc(img, cx + 72, H - 92, 34, 40, '#a8794a', 6, 4, grain='madeira')                          # a cask
        for d in (-20, 14):
            bit(img, cx + 40, H - 92 + d, cx + 105, H - 85 + d, '#4d4a4c', 7, 2, 1.6)
    for x in (-10, 595, 1285, 1975, 2570):
        timber(img, x - 27, 40, x + 27, H, 5 + x // 100, thick=8)
        line(img, [(x - 92, 74), (x - 20, 168)], 24, '#8b5630', 8, 6, grain='madeira')
        line(img, [(x + 92, 74), (x + 20, 168)], 24, '#8b5630', 9, 6, grain='madeira')
        lamps.append(lantern(img, x + 58, 236, 1.1))
    timber(img, -10, 28, W + 10, 78, 3, thick=8)
    timber(img, -10, H - 60, W + 10, H - 34, 6, '#7d4c2a', 5)
    grade(img, 0.60, [(x, y, 330, 0.85, c) for x, y, _, _, c in lamps])
    for x, y, *_ in lamps:
        halo(img, x, y, 90, '#ffbe5c', 0.75)
    return save('porao', img)


def azulejo(img, x0, y0, x1, y1, s=62, seed=1, a='#2f5f9e', b='#7ea6cf'):
    """Hand-painted tiles: every one carries a quarter of the rosette."""
    r = np.random.default_rng(seed)
    for j in range(int((y1 - y0) // s)):
        for i in range(int((x1 - x0) // s)):
            x, y = x0 + i * s, y0 + j * s
            bit(img, x + 1, y + 1, x + s - 1, y + s - 1, rgb('#f3efe2') * r.uniform(0.95, 1.03), int(r.integers(99)), 3, 2, 0.6, 0.3)
    n_i, n_j = int((x1 - x0) // s), int((y1 - y0) // s)
    big = np.zeros((H, W), np.float32)
    thin = np.zeros((H, W), np.float32)
    for j in range(0, n_j + 1):
        for i in range(0, n_i + 1):
            cx, cy = x0 + i * s, y0 + j * s
            if (i + j) % 2 == 0:
                for t in range(8):
                    w = t * np.pi / 4
                    l = s * (0.86 if t % 2 == 0 else 0.56)
                    d, n = np.array([np.cos(w), np.sin(w)]), np.array([-np.sin(w), np.cos(w)])
                    c = np.array([cx, cy])
                    big = np.maximum(big, poly(np.stack([c + d * s * 0.12, c + d * l * 0.55 + n * s * 0.12, c + d * l, c + d * l * 0.55 - n * s * 0.12])))
                thin = np.maximum(thin, np.clip(ellipse(cx, cy, s * 0.34, s * 0.34) - ellipse(cx, cy, s * 0.27, s * 0.27), 0, 1))
            else:
                thin = np.maximum(thin, np.clip(ellipse(cx, cy, s * 0.42, s * 0.42) - ellipse(cx, cy, s * 0.33, s * 0.33), 0, 1))
                big = np.maximum(big, ellipse(cx, cy, s * 0.13, s * 0.13))
    box = np.zeros((H, W), np.float32)
    box[int(y0):int(y0 + n_j * s), int(x0):int(x0 + n_i * s)] = 1
    paste(img, thin * box, rgb(b), seed + 3, 1, 0.12, 0.3)
    paste(img, big * box, rgb(a), seed + 4, 1.2, 0.15, 0.35)
    return img


def sun(img, x, y, R, a, b, seed=1, n=12, face=None):
    for k in range(n * 2):
        w, l = k * np.pi / n, R * (1 if k % 2 == 0 else 0.74)
        d, m = np.array([np.cos(w), np.sin(w)]), np.array([-np.sin(w), np.cos(w)])
        c = np.array([x, y])
        shape(img, np.stack([c + d * R * 0.36 + m * R * 0.1, c + d * l, c + d * R * 0.36 - m * R * 0.1]), a if k % 2 == 0 else b, seed + k, 2)
    disc(img, x, y, R * 0.44, R * 0.44, a, seed + 40, 3)
    disc(img, x, y, R * 0.34, R * 0.34, b, seed + 41, 2)
    return img


def moon(img, x, y, R, col, seed=1):
    t = np.linspace(-np.pi / 2, np.pi / 2, 30)
    o = np.stack([x + np.cos(t) * R, y + np.sin(t) * R], 1)
    i = np.stack([x + np.cos(t) * R * 0.38, y + np.sin(t) * R], 1)[::-1]
    return shape(img, np.concatenate([o, i]), col, seed, 3)


def star(img, x, y, R, col, seed=1, n=4, k=0.32, thick=1.8):
    q = [(x + np.cos(i * np.pi / n - np.pi / 2) * R * (1 if i % 2 == 0 else k), y + np.sin(i * np.pi / n - np.pi / 2) * R * (1 if i % 2 == 0 else k)) for i in range(2 * n)]
    return shape(img, q, col, seed, thick)


def azul():
    img = np.ones((H, W, 3), np.float32) * rgb('#2c6f7c')
    skin(img, 3, 1.2)
    s = 56                       # fish-scale paper on the upper wall
    for j in range(9, -1, -1):
        for i in range(-1, W // s + 2):
            x, y = i * s + (j % 2) * s / 2, 26 + j * 40
            disc(img, x, y, s * 0.53, s * 0.6, ['#2f7c88', '#28697a', '#368a92', '#2a7280'][(i * 3 + j) % 4], i + 9 * j + 9, 2, shadow=0.35)
    lamps = []
    bit(img, -10, 408, W + 10, 430, GOLD, 5, 3, 4)
    azulejo(img, 0, 430, W + 40, 430 + 62 * 4, 62, 2)
    bit(img, -10, H - 32, W + 10, H + 4, '#1f4a5c', 6, 3, 5)
    bit(img, -10, H - 38, W + 10, H - 30, GOLD, 5, 2, 2)
    for k, cx in enumerate((320, 960, 1600, 2240)):
        q = arch(cx, H - 30, 300, 470, 0.35)
        paste(img, stroke(q, 58), rgb('#1f5264'), 3, 7, 0.5, 0.7)
        paste(img, stroke(arch(cx, H - 30, 318, 484, 0.35), 7), rgb(GOLD), 4, 3, 0.4, 0.8)
        paste(img, poly(arch(cx, H - 30, 246, 440, 0.35)), rgb('#12384c'), 5, 2, 0.3, 0.4)
        in_ = poly(arch(cx, H - 30, 246, 440, 0.35))
        img *= 1 - (np.clip(blur(shift(1 - in_, 14, 18), 10), 0, 1) * in_ * 0.5)[..., None]
        moon(img, cx - 26, H - 288, 66, '#e8dfb8', 6)
        for a, b, R in ((58, -300, 13), (34, -236, 9), (76, -232, 7), (-74, -350, 8), (12, -372, 10)):
            star(img, cx + a, H + b, R, '#f3e3a6', 7)
        for j, y in enumerate((H - 170, H - 126, H - 82)):       # paper waves
            X = np.linspace(cx - 123, cx + 123, 60)
            Y = y + 9 * np.sin((X - cx) / 19 + j * 2)
            m = poly(np.concatenate([np.stack([X, Y], 1), [(cx + 123, H - 30), (cx - 123, H - 30)]]))
            paste(img, m, rgb(['#1f6478', '#2b7f8c', '#3f9ca0'][j]), 8 + j, 3)
            line(img, np.stack([X, Y + 3], 1), 3, '#d6f0e6', 3, 1, edge=0.2)
    for x in (0, 640, 1280, 1920, 2560):
        column(img, x, 62, 20, H - 20, '#3d8b92', GOLD, 4)
        lamps.append(lantern(img, x + (70 if x < 2500 else -70), 250, 1.05, '#8a6424'))
    bit(img, -10, -6, W + 10, 26, '#1f5264', 4, 3, 7)
    bit(img, -10, 24, W + 10, 33, GOLD, 4, 2, 3)
    grade(img, 0.66, [(x, y, 340, 0.72, '#ffd08a') for x, y, *_ in lamps] + [(cx, H - 280, 150, 0.35, '#cfe6ff') for cx in (320, 960, 1600, 2240)], (0.95, 1, 1.02))
    for x, y, *_ in lamps:
        halo(img, x, y, 86, '#ffc56b', 0.7)
    return save('azul', img)


def damask(img, a, b, y0, y1, s=118, seed=3):
    """Wallpaper with a repeated flower of two tones."""
    m = np.zeros((H, W), np.float32)
    for j in range(-1, int((y1 - y0) / s * 1.7) + 2):
        for i in range(-1, W // s + 2):
            cx, cy = i * s + (j % 2) * s / 2, y0 + j * s * 0.62
            for t in range(6):
                w = t * np.pi / 3 + np.pi / 6
                d, n = np.array([np.cos(w), np.sin(w)]), np.array([-np.sin(w), np.cos(w)])
                c = np.array([cx, cy])
                l = s * 0.34
                m = np.maximum(m, poly(np.stack([c + d * 5, c + d * l * 0.5 + n * l * 0.24, c + d * l, c + d * l * 0.5 - n * l * 0.24])))
            m = np.maximum(m, ellipse(cx, cy, 5, 5))
            m = np.maximum(m, stroke([(cx, cy + s * 0.3), (cx - 7, cy + s * 0.37), (cx, cy + s * 0.44), (cx + 7, cy + s * 0.37)], 3, True))
    m[:int(y0)] = 0
    m[int(y1):] = 0
    return paste(img, m, rgb(b), seed, 1, 0.12, 0.3)


def ouro():
    img = np.ones((H, W, 3), np.float32) * rgb('#a83227')
    skin(img, 5, 1.1)
    damask(img, None, '#c4513a', 0, 470)
    lamps = []
    for i in range(-1, W // 128 + 1):                 # panelling
        x = i * 128
        bit(img, x + 2, 470, x + 126, H - 26, '#7c241d', 3 + i, 4, 4, 0.6)
        bit(img, x + 20, 494, x + 108, H - 48, '#96332a', 8 + i, 6, 3, 0.6)
        star(img, x + 64, 573, 26, GOLD, 5, 4, 0.36)
    bit(img, -10, 456, W + 10, 476, GOLD, 5, 3, 4)
    bit(img, -10, H - 28, W + 10, H + 6, '#5a1a18', 6, 3, 5)
    for k, cx in enumerate((320, 960, 1600, 2240)):
        q = arch(cx, 452, 236, 340)
        paste(img, stroke(q, 40), rgb(GOLD), 3, 7, 0.5, 0.9)
        paste(img, stroke(arch(cx, 452, 250, 352), 6), rgb('#f3cf7a'), 4, 2, 0.3, 0.8)
        paste(img, poly(arch(cx, 452, 204, 322)), rgb('#5a1520'), 5, 2, 0.3, 0.4)
        in_ = poly(arch(cx, 452, 204, 322))
        img *= 1 - (np.clip(blur(shift(1 - in_, 13, 16), 9), 0, 1) * in_ * 0.5)[..., None]
        sun(img, cx, 284, 84, '#f0bd4e', '#cf7f2c', 6)
        bit(img, cx - 130, 446, cx + 130, 462, '#f0c566', 7, 4, 5)
    for x in (0, 640, 1280, 1920, 2560):
        column(img, x, 66, 18, H - 18, '#d79a3e', '#fbe3a0', 4)
        lamps.append(lantern(img, x + (76 if x < 2500 else -76), 240, 1.05, '#6b2a14'))
    bit(img, -10, -6, W + 10, 24, '#7c241d', 4, 3, 7)
    bit(img, -10, 22, W + 10, 33, GOLD, 4, 2, 3)
    grade(img, 0.70, [(x, y, 340, 0.72, '#ffcf86') for x, y, *_ in lamps] + [(cx, 300, 170, 0.3, '#ffdf9a') for cx in (320, 960, 1600, 2240)], (1.02, 0.98, 0.92))
    for x, y, *_ in lamps:
        halo(img, x, y, 86, '#ffc56b', 0.7)
    return save('ouro', img)


def root(img, pts, w0, w1, col, seed=1, thick=7):
    """A root: a tapering strip along a smooth path, with bark lines."""
    P = np.asarray(pts, np.float32)
    n = 60
    s = np.linspace(0, len(P) - 1, n)
    Q = np.stack([np.interp(s, range(len(P)), P[:, k]) for k in (0, 1)], 1)
    for _ in range(9):
        Q[1:-1] = (Q[:-2] + Q[1:-1] * 2 + Q[2:]) / 4
    d = np.gradient(Q, axis=0)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1) / (np.hypot(d[:, 0], d[:, 1])[:, None] + 1e-6)
    r = np.random.default_rng(seed)
    wob = 1 + 0.10 * np.interp(np.arange(n), np.linspace(0, n, 12), r.uniform(-1, 1, 12))
    w = (np.linspace(w0, w1, n) * wob)[:, None] / 2
    shape(img, np.concatenate([Q + nrm * w, (Q - nrm * w)[::-1]]), col, seed, thick, 0.5, 0.6, 'madeira', 1.5)
    for k in (-0.45, 0.05, 0.5):
        a, b = sorted(r.integers(2, n - 3, 2))
        if b - a > 6:
            line(img, (Q + nrm * w * k)[a:b], 2, tuple_hex(rgb(col) * 0.66), 3, 0.6, edge=0.1, shadow=0.1)
    return Q


def tuple_hex(c):
    return '#%02x%02x%02x' % tuple(int(v) for v in np.clip(c, 0, 255))


def mushroom(img, x, y, k, cap, seed=1):
    shape(img, [(x - 5 * k, y), (x - 3.4 * k, y - 26 * k), (x + 3.4 * k, y - 26 * k), (x + 5 * k, y)], '#f0e6cc', seed, 2.4)
    t = np.linspace(np.pi, 2 * np.pi, 24)
    shape(img, np.concatenate([np.stack([x + np.cos(t) * 19 * k, y - 24 * k + np.sin(t) * 17 * k], 1), [(x + 8 * k, y - 20 * k), (x - 8 * k, y - 20 * k)]]), cap, seed + 1, 3)
    for a, b in ((-8, -31), (3, -35), (10, -28)):
        disc(img, x + a * k, y + b * k, 2.6 * k, 2.2 * k, '#fff6da', 3, 0.8)


def crystal(img, x, y, l, w, ang, pal, seed=1):
    """A faceted crystal growing from (x, y)."""
    d, n = np.array([np.sin(ang), -np.cos(ang)]), np.array([np.cos(ang), np.sin(ang)])
    c = np.array([x, y], np.float32)
    a, b, tip = c + n * -w / 2, c + n * w / 2, c + d * l
    sa, sb, mid = a + d * l * 0.70, b + d * l * 0.64, c + d * l * 0.60 + n * w * 0.08
    shape(img, [a, sa, tip, sb, b], pal[0], seed, 4, 0.45, 0.7)
    shape(img, [a, sa, mid, c + n * w * 0.06], pal[1], seed + 1, 1, 0.1, 0.5)
    shape(img, [sa, tip, mid], pal[2], seed + 2, 1, 0.1, 0.6)
    shape(img, [mid, tip, sb], pal[3], seed + 3, 1, 0.1, 0.4)
    return img


def cluster(img, x, y, k, pal, seed=1, n=6):
    r = np.random.default_rng(seed)
    for i in np.argsort(-np.abs(np.linspace(-1, 1, n))):
        u = np.linspace(-1, 1, n)[i]
        crystal(img, x + u * 34 * k, y + 4, k * (112 - 52 * abs(u)) * r.uniform(0.8, 1.12), k * r.uniform(24, 34), u * 0.62 + r.uniform(-0.08, 0.08), pal, seed + 5 * int(i))
    return img


TEAL = ['#58c6d2', '#8fe4e6', '#dbfaf6', '#3596b4']
ICE = ['#8cb8f0', '#c3defc', '#f2faff', '#7d8fe0']


def strata(seed, cx, cy, pal, slope=1.6, n=6, grain='pedra', thick=5, warp_=0.0):
    f = noise(seed, cx, cy, 4) + (yy / H - 0.5) * slope
    qs = np.quantile(f, np.linspace(0.08, 0.9, n))
    return layers(f, qs, pal, seed, thick, 0.5, 0.6, grain, 1.2)


def raiz():
    r = np.random.default_rng(12)
    img = strata(21, 7, 5, ['#4b3322', '#5d412b', '#6e4e33', '#5a3e2a', '#7c5a3b', '#694a31', '#84603f'], 1.2, 7, 'pedra')
    pebbles(img, spots(np.ones((H, W)), 58, 4, 90), ['#9a8469', '#86745e', '#a8927a', '#7d6c5a'], 3, (9, 26), 0.72)
    lamps = []
    for k, (cx, w) in enumerate(((420, 190), (1290, 230), (2130, 180))):       # burrows with a round door
        y = H - 28
        disc(img, cx, y - w * 0.56, w * 0.68, w * 0.72, '#3a2618', 3 + k, 6, 0.05)
        disc(img, cx, y - w * 0.52, w * 0.55, w * 0.58, ['#3f7f63', '#b05a34', '#3e6f93'][k], 5 + k, 5, grain='madeira', force=1.6)
        for a in (-0.3, -0.1, 0.1, 0.3):
            line(img, [(cx + a * w, y - w * 1.02), (cx + a * w, y - 6)], 2.4, '#26382f' if k == 0 else '#4a2416' if k == 1 else '#1f3a50', 3, 1, edge=0.1)
        disc(img, cx, y - w * 0.66, w * 0.17, w * 0.17, '#5a3b22', 6, 3)
        disc(img, cx, y - w * 0.66, w * 0.125, w * 0.125, '#ffd36e', 7, 2)
        line(img, [(cx, y - w * 0.78), (cx, y - w * 0.54)], 3, '#5a3b22', 8, 1)
        line(img, [(cx - w * 0.12, y - w * 0.66), (cx + w * 0.12, y - w * 0.66)], 3, '#5a3b22', 8, 1)
        disc(img, cx + w * 0.36, y - w * 0.40, 7, 7, GOLD, 9, 3)
        lamps.append((cx, y - w * 0.66, 210, 0.7, '#ffcf72'))
    for k, (x0, x1, w) in enumerate(((60, 210, 92), (700, 640, 120), (905, 1010, 60), (1600, 1700, 112), (1820, 1760, 54), (2400, 2330, 100), (2560, 2520, 60))):
        ys = np.linspace(-30, H + 20, 7)
        xs = np.linspace(x0, x1, 7) + r.normal(0, 34, 7)
        Q = root(img, np.stack([xs, ys], 1), w, w * 0.62, ['#8a5e39', '#7a5130', '#956a42'][k % 3], 20 + k)
        for b in range(3):                                                 # side roots
            i = int(r.integers(12, 46))
            s = r.choice((-1, 1))
            q = Q[i] + np.array([[0, 0], [s * 60, 34], [s * 130, 44 + r.normal(0, 26)], [s * r.uniform(170, 250), 96 + r.normal(0, 40)]])
            root(img, q, w * 0.42, 6, ['#8a5e39', '#7a5130', '#956a42'][(k + b) % 3], 50 + 7 * k + b, 4)
    for i in range(34):                                                    # rootlets from the ceiling
        x, l = r.uniform(0, W), r.uniform(50, 170)
        root(img, [(x, -8), (x + r.normal(0, 12), l * 0.5), (x + r.normal(0, 22), l)], 9, 2, '#a4774c', 100 + i, 2.4)
    for k, (x, y) in enumerate(((330, 250), (1060, 210), (1490, 268), (2020, 226), (2480, 300))):
        lamps.append(lantern(img, x, y, 1.05, '#4a3a22'))
    m = np.clip((yy - (H - 46 + 14 * np.sin(xx / 71) + 9 * np.sin(xx / 31 + 1))) + 0.5, 0, 1)
    paste(img, m, rgb('#4f7a3e'), 8, 5, 0.5, 0.7)
    tufts(img, (yy > H - 60).astype(np.float32), 1500, ['#5f8f45', '#7bab52', '#4a7a40', '#96bf5e'], 5, (14, 34))
    glow_ = []
    for k in range(17):
        x = r.uniform(20, W - 20)
        c = ['#54c9b4', '#d8604a', '#e3a13c', '#7f7be0'][int(r.integers(4))]
        for j in range(int(r.integers(1, 4))):
            mushroom(img, x + j * 24 - 20, H - 12 - r.uniform(0, 12), r.uniform(0.7, 1.4), c, 7 * k + j)
        if c == '#54c9b4':
            glow_.append(x)
    grade(img, 0.62, lamps + [(x, H - 40, 120, 0.4, '#8ff0d2') for x in glow_], (0.98, 1.0, 0.88), 0.25)
    for x, y, rr_, *_ in lamps:
        halo(img, x, y, 70 if rr_ < 230 else 96, '#ffc45e', 0.65)
    for x in glow_:
        halo(img, x, H - 38, 58, '#6ff0d0', 0.4)
    return save('raiz', img)


def cave_hole(cx, cy, w, h, seed):
    return ellipse(cx, cy, w, h, 0.22, seed, 200)


def gruta():
    r = np.random.default_rng(6)
    img = strata(33, 8, 4, ['#1c4458', '#23536a', '#2b647c', '#255a70', '#35758c', '#2d687f', '#3f8398'], 1.0, 7)
    pebbles(img, spots(np.ones((H, W)), 40, 9, 120), ['#4b8ea2', '#3a7c92', '#5a9fae'], 5, (10, 30), 0.7)
    alpha = np.ones((H, W), np.float32)
    lamps = []
    for k, (cx, cy, w, h) in enumerate(((560, 330, 250, 190), (1370, 300, 330, 205), (2180, 335, 230, 180))):
        for g, c in ((1.30, '#3f8398'), (1.19, '#2b647c'), (1.09, '#5aa5b4')):
            paste(img, cave_hole(cx, cy, w * g, h * g, 5 + k), rgb(c), 6 + k, 6, 0.5, 0.8, 'pedra')
        hole = cave_hole(cx, cy, w, h, 5 + k)
        img *= 1 - (np.clip(blur(hole, 5) - hole, 0, 1) * 0.5)[..., None]
        alpha *= 1 - hole
        lamps.append((cx, cy + 20, w * 1.9, 0.85, '#bff2ff'))
        X = np.linspace(cx - w * 0.8, cx + w * 0.8, 9)
        for i, x in enumerate(X):                                         # stalactites across the opening
            l = h * r.uniform(0.18, 0.55)
            y0 = cy - h * 1.05
            q = poly(np.array([(x - 34, y0 - 130), (x + 34, y0 - 130), (x + 24, y0), (x + r.uniform(-4, 4), y0 + l + 40), (x - 24, y0)]))
            paste(img, q, rgb('#2f6d84'), i, 4, 0.4, 0.7, 'pedra')
            alpha = np.maximum(alpha, q)
    for i in range(38):
        x, l, w = r.uniform(0, W), r.uniform(50, 190), r.uniform(18, 42)
        shape(img, [(x - w, -6), (x + w, -6), (x + r.uniform(-6, 6), l)], ['#2b647c', '#35758c', '#1f4e64'][i % 3], i, 5, 0.5, 0.7, 'pedra')
    alpha[:12] = 1
    m = np.clip(yy - (H - 58 + 17 * np.sin(xx / 97) + 11 * np.sin(xx / 41 + 2)) + 0.5, 0, 1)
    paste(img, m, rgb('#3b7b8e'), 12, 6, 0.5, 0.8, 'pedra')
    alpha = np.maximum(alpha, m)

    def coral(x, y, l, a, w, col, dep):
        e = (x + np.sin(a) * l, y - np.cos(a) * l)
        line(img, [(x, y), e], w, col, dep, 3)
        disc(img, e[0], e[1], w * 0.62, w * 0.62, col, dep, 2)
        np.maximum(alpha, np.maximum(stroke([(x, y), e], w), ellipse(e[0], e[1], w * 0.62, w * 0.62)), out=alpha)
        if dep > 0:
            for d in (-0.5, 0.42):
                coral(e[0], e[1], l * 0.74, a + d + r.normal(0, 0.12), w * 0.76, col, dep - 1)
    for k in range(9):
        x = 120 + k * 290 + r.uniform(-50, 50)
        c = ['#f0756a', '#f2a24e', '#e86f9c', '#f7c65d'][k % 4]
        coral(x, H - 26, r.uniform(40, 58), r.normal(0, 0.1), 15, c, 3)
        for j in range(2):
            star(img, x + 70 + j * 46, H - 26 - j * 7, 15, '#f7c65d', k, 5, 0.46, 2.4)
    for i in range(26):                                                    # glowing shells
        x, y = r.uniform(0, W), r.uniform(70, H - 90)
        if alpha[int(y), int(x)] > 0.5:
            disc(img, x, y, 6, 6, '#a9fff0', i, 2)
            lamps.append((x, y, 46, 0.5, '#9affe6'))
    grade(img, 0.72, lamps, (0.95, 1.0, 1.03), 0.3)
    for x, y, rr_, a, c in lamps:
        if rr_ < 60:
            halo(img, x, y, 24, '#9affe6', 0.55)
    return save('gruta', img, alpha)


def glyph(img, k, x, y, s, col, seed=1):
    """Signs of the pyramid (invented for the atlas): sun, wave, hourglass, bird, eye, star, spiral, feather, jar, stairs."""
    o = dict(edge=0.5, shadow=0.35)
    if k == 0:
        disc(img, x, y, s * 0.26, s * 0.26, col, seed, 2, **o)
        for a in np.linspace(0, 2 * np.pi, 9)[:-1]:
            line(img, [(x + np.cos(a) * s * 0.34, y + np.sin(a) * s * 0.34), (x + np.cos(a) * s * 0.48, y + np.sin(a) * s * 0.48)], s * 0.09, col, seed, 1.6, **o)
    elif k == 1:
        for d in (-0.24, 0.02, 0.28):
            X = np.linspace(-0.46, 0.46, 30)
            line(img, np.stack([x + X * s, y + (d + 0.08 * np.sin(X * 20)) * s], 1), s * 0.09, col, seed, 1.6, **o)
    elif k == 2:
        shape(img, [(x - s * 0.3, y - s * 0.42), (x + s * 0.3, y - s * 0.42), (x, y)], col, seed, 2, **o)
        shape(img, [(x - s * 0.3, y + s * 0.42), (x + s * 0.3, y + s * 0.42), (x, y)], col, seed, 2, **o)
        for d in (-0.46, 0.46):
            line(img, [(x - s * 0.38, y + d * s), (x + s * 0.38, y + d * s)], s * 0.09, col, seed, 1.6, **o)
    elif k == 3:
        shape(img, [(x - s * 0.44, y - s * 0.12), (x - s * 0.14, y - s * 0.34), (x + s * 0.06, y - s * 0.1), (x + s * 0.46, y + s * 0.12), (x + s * 0.02, y + s * 0.2), (x - s * 0.18, y + s * 0.02)], col, seed, 2, **o)
        for d in (-0.06, 0.08):
            line(img, [(x + d * s, y + s * 0.16), (x + d * s, y + s * 0.44)], s * 0.07, col, seed, 1.4, **o)
    elif k == 4:
        t = np.linspace(0, np.pi, 24)
        shape(img, np.concatenate([np.stack([x - np.cos(t) * s * 0.46, y - np.sin(t) * s * 0.26], 1), np.stack([x + np.cos(t) * s * 0.46, y + np.sin(t) * s * 0.22], 1)]), col, seed, 2, **o)
        disc(img, x, y, s * 0.15, s * 0.15, '#6b3f1e', seed, 1.4)
    elif k == 5:
        star(img, x, y, s * 0.46, col, seed, 5, 0.42, 2)
    elif k == 6:
        t = np.linspace(0, 4.4 * np.pi, 80)
        line(img, np.stack([x + np.cos(t) * s * 0.032 * t, y + np.sin(t) * s * 0.032 * t], 1), s * 0.09, col, seed, 1.6, **o)
    elif k == 7:
        t = np.linspace(0, 1, 20)
        shape(img, np.concatenate([np.stack([x - np.sin(t * np.pi) * s * 0.2, y + (t - 0.5) * s * 0.9], 1), np.stack([x + np.sin(t * np.pi) * s * 0.2, y + (t - 0.5) * s * 0.9], 1)[::-1]]), col, seed, 2, **o)
        line(img, [(x, y - s * 0.4), (x, y + s * 0.5)], s * 0.05, '#6b3f1e', seed, 0.8, edge=0.1)
    elif k == 8:
        shape(img, [(x - s * 0.12, y - s * 0.44), (x + s * 0.12, y - s * 0.44), (x + s * 0.12, y - s * 0.26), (x + s * 0.32, y - s * 0.02), (x + s * 0.18, y + s * 0.42), (x - s * 0.18, y + s * 0.42), (x - s * 0.32, y - s * 0.02), (x - s * 0.12, y - s * 0.26)], col, seed, 2, **o)
    else:
        shape(img, [(x - s * 0.44, y + s * 0.4), (x - s * 0.44, y + s * 0.12), (x - s * 0.16, y + s * 0.12), (x - s * 0.16, y - s * 0.14), (x + s * 0.12, y - s * 0.14), (x + s * 0.12, y - s * 0.4), (x + s * 0.44, y - s * 0.4), (x + s * 0.44, y + s * 0.4)], col, seed, 2, **o)
    return img


def piramide():
    r = np.random.default_rng(4)
    lab, _ = courses(9, 74, 92, 150, 260)
    img, _ = lay(lab, ['#dba85c', '#d29c50', '#e3b36a', '#c99148', '#dfae62'], '#7a4f22', 5, 8, 10, 1, 5, 'areia', 0.05)
    y0 = 236
    for y, h, c in ((y0 - 16, 12, '#c98a3a'), (y0 + 124, 12, '#c98a3a')):
        bit(img, -10, y, W + 10, y + h, c, 3, 3, 4, grain='areia')
    band = rr(-10, y0 - 4, W + 10, y0 + 124, 0)
    paste(img, band, rgb('#1f8f86'), 5, 3, 0.35, 0.4, 'areia')
    x, k = 20, 0
    while x < W:                                                          # frieze of glyph tablets
        bit(img, x, y0 + 8, x + 100, y0 + 112, ['#f0d08a', '#eec67a', '#f4d99a'][k % 3], k, 6, 4, 0.7, grain='areia')
        glyph(img, int(r.integers(10)), x + 50, y0 + 60, 78, ['#b4502c', '#1f7f8a', '#8a5a24', '#2f5f93'][k % 4], k)
        x += 114
        k += 1
    for i in range(-1, W // 64 + 1):                                      # teeth under the band
        shape(img, [(i * 64, y0 + 136), (i * 64 + 64, y0 + 136), (i * 64 + 32, y0 + 172)], '#b4502c' if i % 2 else '#1f7f8a', i + 3, 3, grain='areia')
    lamps = []
    for k, cx in enumerate((160, 800, 1440, 2080)):
        column(img, cx, 88, 30, H - 10, '#e0b066', '#1f8f86', 6 + k, 0, 1.42, 'areia')
        for j, c in enumerate(('#b4502c', '#f0d08a', '#1f7f8a')):
            bit(img, cx - 47, 84 + j * 15, cx + 47, 97 + j * 15, c, j, 3, 2, grain='areia')
        for a in np.linspace(-1, 1, 7):                                    # lotus capital
            shape(img, [(cx + a * 40 - 9, 76), (cx + a * 74, 16), (cx + a * 40 + 9, 76)], '#1f8f86' if abs(a) % 0.6 < 0.3 else '#f0d08a', 4, 3, grain='areia')
        for j in range(3):
            glyph(img, (3 * k + j * 4) % 10, cx, 262 + j * 104, 56, '#8a5a24', j)
    for k, cx in enumerate((480, 1120, 1760, 2400)):                      # braziers
        y = H - 178
        shape(img, [(cx - 46, y), (cx + 46, y), (cx + 26, y + 34), (cx - 26, y + 34)], '#8a4a22', 5, 5)
        bit(img, cx - 54, y - 10, cx + 54, y + 4, GOLD, 6, 5, 4)
        bit(img, cx - 9, y + 32, cx + 9, H - 40, '#8a4a22', 7, 4, 4)
        bit(img, cx - 36, H - 44, cx + 36, H - 24, GOLD, 8, 5, 4)
        lamps.append((cx, y - 40, 420, 0.95, '#ffbe5c'))
    grade(img, 0.62, lamps, (1.02, 0.97, 0.88), 0.3)
    for x, y, *_ in lamps:
        halo(img, x, y, 130, '#ffb044', 0.7)
        for d, k in ((-20, 1.9), (18, 1.7), (0, 2.7)):
            flame(img, x + d, y + 32 - (k - 1.7) * 14, k)
    return save('piramide', img)


def picture(path, w, h, x=0.5, y=0.5, zoom=1.0):
    """A crop of one of the paintings, for mirrors and frames."""
    im = cv2.imread(f'{ROOT}/assets/plates/hd/{path}.webp')[..., ::-1].astype(np.float32)
    ih, iw = im.shape[:2]
    s = min(iw / w, ih / h) / zoom
    cw, ch = int(w * s), int(h * s)
    a, b = int((iw - cw) * x), int((ih - ch) * y)
    return cv2.resize(im[b:b + ch, a:a + cw], (int(w), int(h)), interpolation=cv2.INTER_AREA)


def caverna():
    r = np.random.default_rng(8)
    lab = cobbles(17, 120, 0.9, 1)
    img, _ = lay(lab, ['#a9c6ee', '#bcd6f6', '#98b6e4', '#b3b6ea', '#cfe4fb', '#a4a8e0'], '#3f4f8e', 5, 6, 22, 1.5, 7, 'neve', 0.05)
    alpha = np.ones((H, W), np.float32)
    lamps = []
    for k, (cx, cy, w, h) in enumerate(((900, 300, 300, 185), (1960, 310, 250, 180))):
        n = 13
        t, a = np.linspace(0, 2 * np.pi, n + 1)[:-1] + r.normal(0, 0.09, n), r.uniform(0.74, 1.12, n)
        for g, col in ((1.34, '#8ea6dc'), (1.21, '#c9dcfa'), (1.09, '#eef6ff')):
            j = g * a * r.uniform(0.97, 1.05, n)
            shape(img, np.stack([cx + np.cos(t) * w * j, cy + np.sin(t) * h * j], 1), col, 5 + k, 7, 0.5, 0.8, 'neve')
        hole = poly(np.stack([cx + np.cos(t) * w * 0.94 * a, cy + np.sin(t) * h * 0.94 * a], 1))
        alpha *= 1 - hole
        lamps.append((cx, cy, w * 1.8, 0.45, '#d9c6ff'))
    for i in range(46):                                                    # icicles
        x, l, w = r.uniform(0, W), r.uniform(40, 200), r.uniform(12, 30)
        q = poly(np.array([(x - w, -6), (x + w, -6), (x + r.uniform(-3, 3), l)]))
        paste(img, q, rgb(['#cfe4fb', '#b4cff4', '#e8f3ff'][i % 3]), i, 4, 0.45, 0.8, 'neve')
        paste(img, poly(np.array([(x - w * 0.2, -6), (x + w * 0.5, -6), (x + 1, l * 0.86)])), rgb('#93b4ea'), i, 0.8, 0.1, 0.4, 'neve')
        alpha = np.maximum(alpha, q)
    for k, x in enumerate((90, 560, 1300, 1560, 2330)):
        cluster(img, x, H - 22, r.uniform(1.6, 2.5), ICE if k % 2 else TEAL, 10 * k, 7)
        lamps.append((x, H - 120, 260, 0.2, '#cfe6ff' if k % 2 else '#a8fff2'))
    m = np.clip(yy - (H - 46 + 14 * np.sin(xx / 103) + 9 * np.sin(xx / 47 + 2)) + 0.5, 0, 1)
    paste(img, m, rgb('#e9f1fd'), 12, 6, 0.4, 0.9, 'neve')
    alpha = np.maximum(alpha, m)
    grade(img, 0.74, lamps, (0.96, 0.98, 1.06), 0.3)
    return save('caverna', img, alpha)


def espelhos():
    img = np.ones((H, W, 3), np.float32) * rgb('#c9cbea')
    skin(img, 5, 1.1)
    damask(img, None, '#d9dcf4', 30, 520, 132)
    lamps = []
    for i in range(-1, W // 128 + 1):
        x = i * 128
        bit(img, x + 2, 548, x + 126, H - 26, '#a9acd6', 3 + i, 4, 4, 0.7)
        bit(img, x + 18, 568, x + 110, H - 44, '#bcc0e4', 8 + i, 6, 3, 0.7)
    bit(img, -10, 534, W + 10, 552, '#eef0fb', 5, 3, 5)
    bit(img, -10, H - 28, W + 10, H + 6, '#7f83b8', 6, 3, 5)
    for k, cx in enumerate((320, 960, 1600, 2240)):                       # tall mirrors that show another place
        w, h, base = 300, 470, H - 56
        q = arch(cx, base, w, h)
        paste(img, stroke(q, 52), rgb('#8f93c8'), 3, 8, 0.5, 0.8)
        paste(img, stroke(q, 40), rgb('#e6c877'), 4, 4, 0.4, 0.9)
        paste(img, stroke(arch(cx, base, w - 22, h - 11), 8), rgb('#fff1c4'), 5, 2, 0.3, 0.8)
        pic = np.zeros_like(img)
        iw, ih = 276, 460
        p = picture('scene7', iw, ih, (0.18, 0.5, 0.72, 0.36)[k], 0.2, 1.15)[:, ::-1]
        p = cv2.GaussianBlur(p, (0, 0), 1.6)
        p = p * 0.62 + np.array([214, 222, 255], np.float32) * 0.38
        pic[base - ih:base, cx - iw // 2:cx + iw // 2] = p
        for a, ww in ((-60, 44), (10, 16)):                                # light across the glass
            b = np.clip(1 - np.abs((xx - cx - a) + (yy - 380) * 0.55) / ww, 0, 1)
            mix(pic, (255, 255, 255), b * 0.38)
        inner = poly(arch(cx, base, w - 26, h - 12))
        paste(img, inner, pic, 6, 1, 0.1, 0.2)
        img *= 1 - (np.clip(blur(shift(1 - inner, 8, 10), 7), 0, 1) * inner * 0.35)[..., None]
        star(img, cx, base - h - 16, 34, '#fff1c4', 7, 4, 0.34, 4)
        lamps.append((cx, 360, 260, 0.25, '#e6e2ff'))
    for x in (0, 640, 1280, 1920, 2560):
        column(img, x, 74, 18, H - 18, '#e3e5f7', '#e6c877', 4, 5, 1.45, 'neve')
        for d in (-1, 1):                                                  # candelabra
            line(img, [(x, 300), (x + d * 24, 318), (x + d * 40, 296)], 5, '#d2ab55', 3, 3)
            bit(img, x + d * 40 - 5, 268, x + d * 40 + 5, 298, '#fff6e2', 3, 2, 2)
        disc(img, x, 300, 12, 12, '#e6c877', 5, 3)
        lamps.append((x, 268, 330, 0.26, '#ffe0a8'))
    bit(img, -10, -6, W + 10, 24, '#a9acd6', 4, 3, 7)
    bit(img, -10, 22, W + 10, 33, '#e6c877', 4, 2, 3)
    grade(img, 0.76, lamps, (0.98, 0.98, 1.05), 0.25)
    for x in (0, 640, 1280, 1920, 2560):
        for d in (-1, 1):
            halo(img, x + d * 40, 254, 52, '#ffd592', 0.6)
            flame(img, x + d * 40, 258, 0.85)
    return save('espelhos', img)


IRON = '#2f4a44'


def estacao():
    """An open arcade of iron and glass: the snowy viaduct shows through."""
    img = np.ones((H, W, 3), np.float32) * rgb(IRON)
    alpha = np.zeros((H, W), np.float32)
    r = np.random.default_rng(3)
    lamps = []
    lab, _ = courses(7, 24, 30, 58, 92)                                   # parapet of bricks
    wall, _ = lay(lab, ['#a65a41', '#97503a', '#b5684b', '#8c4a37'], '#5a3a30', 4, 4, 5, 0.9, 5, 'pedra', 0.05)
    p = rr(-10, H - 118, W + 10, H + 10, 0)
    paste(img, p, wall, 5, 2, 0.2, 0.2)
    alpha = np.maximum(alpha, p)
    for y, h, c in ((H - 132, 20, '#d9c6a2'), (H - 18, 24, '#6d5a4c')):
        bit(img, -10, y, W + 10, y + h, c, 4, 4, 5, grain='pedra')
        alpha = np.maximum(alpha, rr(-10, y, W + 10, y + h, 4))
    xs = [40, 536, 1032, 1528, 2024, 2520]
    for a, b in zip([xs[0] - 496] + xs, xs + [xs[-1] + 496]):              # arched trusses
        m_ = (a + b) / 2
        for R, w, c in ((248, 20, IRON), (214, 9, '#46685f')):
            t = np.linspace(np.pi, 0, 60)
            q = np.stack([m_ + np.cos(t) * R, 250 - np.sin(t) * R * 0.62], 1)
            line(img, q, w, c, 5, 4)
            alpha = np.maximum(alpha, stroke(q, w))
        for s in np.linspace(0.12, 0.88, 11) * np.pi:
            q = [(m_ - np.cos(s) * 214, 250 - np.sin(s) * 214 * 0.62), (m_ - np.cos(s) * 248, 250 - np.sin(s) * 248 * 0.62)]
            line(img, q, 6, '#46685f', 6, 2)
            alpha = np.maximum(alpha, stroke(q, 6))
        for d in (-1, 1):                                                  # rosettes in the spandrels
            c = (m_ + d * 206, 122)
            ringm = np.clip(ellipse(*c, 26, 26) - ellipse(*c, 18, 18), 0, 1)
            paste(img, ringm, rgb('#c79a45'), 5, 3)
            alpha = np.maximum(alpha, ringm)
            star(img, c[0], c[1], 15, '#c79a45', 5, 4)
            alpha = np.maximum(alpha, ellipse(*c, 7, 7))
    roof = rr(-10, -10, W + 10, 74, 0)
    alpha = np.maximum(alpha, roof)
    bit(img, -10, -10, W + 10, 60, '#365a52', 3, 0, 6)
    bit(img, -10, 56, W + 10, 72, '#c79a45', 4, 3, 4)
    for i in range(-1, W // 46 + 2):                                       # wooden lace of the canopy
        x = i * 46
        q = np.array([(x, 66), (x + 44, 66), (x + 44, 96), (x + 22, 122), (x, 96)])
        shape(img, q, '#efe2c2' if i % 2 else '#e2cfa4', i + 4, 4)
        alpha = np.maximum(alpha, poly(q))
        disc(img, x + 22, 94, 6, 6, IRON, 3, 0.8)
    for k, x in enumerate(xs):
        column(img, x, 40, 74, H - 6, IRON, '#c79a45', 5 + k, 5, 1.7, 'papel')
        alpha = np.maximum(alpha, rr(x - 36, 74, x + 36, H, 4))
        for d in (-1, 1):
            q = [(x, 330), (x + d * 34, 316), (x + d * 58, 330), (x + d * 58, 346)]
            line(img, q, 6, IRON, 5, 3)
            alpha = np.maximum(alpha, stroke(q, 6))
            lx = x + d * 58
            alpha = np.maximum(alpha, poly(np.array([(lx - 20, 362), (lx - 7, 346), (lx + 7, 346), (lx + 20, 362), (lx + 13, 402), (lx - 13, 402)])))
            _ = lantern(img, lx, 378, 0.95, '#26352f')
            lamps.append((lx, 378, 190, 0.5, '#ffd08a'))
    grade(img, 0.86, lamps, (0.98, 0.99, 1.02), 0.25)
    for x, y, *_ in lamps:
        halo(img, x, y, 60, '#ffc969', 0.6)
        alpha = np.maximum(alpha, np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / 42 ** 2 * 2.2) * 0.5)
    return save('estacao', img, alpha)


def tunel():
    r = np.random.default_rng(9)
    img = strata(44, 9, 6, ['#3c3a44', '#4a4751', '#565260', '#4d4a58', '#625d6b', '#57525f', '#6d6774'], 1.0, 7)
    pebbles(img, spots(np.ones((H, W)), 66, 2, 84), ['#7c7684', '#6b6675', '#8a8390'], 3, (9, 26), 0.72)
    lamps = []
    for k, (x, y, a) in enumerate(((300, 420, 0.3), (980, 300, -0.4), (1300, 520, 0.1), (1900, 360, 0.5), (2440, 470, -0.3))):   # veins of crystal in the rock
        q = ellipse(x, y, 130, 62, 0.2, k, 80)
        paste(img, q, rgb('#2c2a36'), k, 5, 0.4, 0.5, 'pedra')
        pal = TEAL if k % 2 else ['#a07fe0', '#c8aef5', '#f1e4ff', '#7457bd']
        cluster(img, x - 44, y + 40, 0.72, pal, 7 * k + 1, 5)
        cluster(img, x + 36, y + 44, 0.95, pal, 7 * k + 3, 6)
        lamps.append((x, y, 210, 0.55, '#9af3ee' if k % 2 else '#d9b8ff'))
    for k, x in enumerate((60, 700, 1340, 1980, 2500)):                   # pit props
        for d in (-1, 1):
            timber(img, x + d * 60 - 19, 76, x + d * 60 + 19, H, 5 + k + d, thick=8)
        for d in (-1, 1):
            line(img, [(x + d * 60, 180), (x + d * 158, 74)], 24, '#8b5630', 7, 6, grain='madeira', force=1.5)
        timber(img, x - 200, 40, x + 200, 86, 9 + k, thick=9)
        for d in (-1, 1):
            for y in (100, 124):
                disc(img, x + d * 60, y, 5, 5, '#4b4650', 3, 2)
        l = lantern(img, x, 178, 1.15)
        lamps.append((l[0], l[1], 340, 0.85, '#ffc36a'))
    for x0 in (420, 1080, 1720, 2300):                                    # sacks, pickaxe, barrel at the foot
        disc(img, x0, H - 34, 46, 42, '#a78a5e', 3, 5, 0.05)
        disc(img, x0 + 62, H - 26, 36, 32, '#967a50', 4, 5, 0.05)
        line(img, [(x0 - 74, H - 6), (x0 - 44, H - 128)], 9, '#9a6238', 5, 4, grain='madeira')
        t = np.linspace(-1, 1, 20)
        shape(img, np.concatenate([np.stack([x0 - 44 + t * 48, H - 132 + 17 * t ** 2], 1), np.stack([x0 - 44 + t[::-1] * 44, H - 120 + 15 * t[::-1] ** 2], 1)]), '#8d93a0', 6, 4)
    m = np.clip(yy - (H - 26 + 11 * np.sin(xx / 83) + 7 * np.sin(xx / 37 + 2)) + 0.5, 0, 1)
    paste(img, m, rgb('#5e5964'), 12, 6, 0.5, 0.8, 'pedra')
    grade(img, 0.58, lamps, (0.98, 0.98, 1.02), 0.3)
    for x, y, rr_, *_ in lamps:
        if rr_ > 300:
            halo(img, x, y, 96, '#ffbe5c', 0.7)
    return save('tunel', img)


def vagao():
    """Inside a carriage: the country slides past the windows."""
    img = np.ones((H, W, 3), np.float32) * rgb('#8a5230')
    skin(img, 4, 1.4, grain='madeira')
    alpha = np.ones((H, W), np.float32)
    lamps = []
    for i in range(-1, W // 53 + 1):                                       # tongue-and-groove boards
        bit(img, i * 53 + 1, 60, i * 53 + 52, H - 30, ['#9a5d37', '#91562f', '#a3653d', '#8a502c'][i % 4], i + 5, 3, 3, 0.6, 0.4, 'madeira', 1.4)
    for i in range(-1, W // 160 + 1):                                      # lower panels
        x = i * 160
        bit(img, x + 3, H - 196, x + 157, H - 22, '#1f5b52', 3 + i, 5, 4, 0.7)
        bit(img, x + 22, H - 172, x + 138, H - 46, '#2a7466', 5 + i, 7, 3, 0.7)
        q = [(x + 80, H - 150), (x + 112, H - 109), (x + 80, H - 68), (x + 48, H - 109)]
        shape(img, q, GOLD, 5, 2.4)
        shape(img, [(x + 80, H - 138), (x + 102, H - 109), (x + 80, H - 80), (x + 58, H - 109)], '#2a7466', 6, 1)
    bit(img, -10, H - 210, W + 10, H - 190, GOLD, 5, 4, 5)
    bit(img, -10, H - 28, W + 10, H + 6, '#4e2c18', 6, 3, 5, grain='madeira')
    for k, cx in enumerate((320, 960, 1600, 2240)):
        x0, x1, y0, y1 = cx - 205, cx + 205, 150, H - 226
        for g, c, th in ((34, '#6b3c20', 7), (20, GOLD, 4), (12, '#8a5230', 3)):
            paste(img, rr(x0 - g, y0 - g, x1 + g, y1 + g, 46 + g), rgb(c), 4, th, 0.5, 0.8, 'madeira' if c != GOLD else 'papel')
        hole = rr(x0, y0, x1, y1, 46)
        bars = np.maximum(rr(cx - 6, y0 - 4, cx + 6, y1 + 4, 0), rr(x0 - 4, y0 + 78, x1 + 4, y0 + 88, 0))
        paste(img, bars, rgb('#6b3c20'), 5, 3, 0.3, 0.8, 'madeira')
        alpha = np.minimum(alpha, 1 - hole * (1 - bars))
        for d in (-1, 1):                                                  # tied curtains
            e = cx + d * 214
            t = np.linspace(0, 1, 40)
            wv = 92 * (1 - np.sin(np.clip(t / 0.66, 0, 1) * np.pi / 2) ** 2 * 0.78) + np.clip(t - 0.66, 0, 1) * 96
            q = np.concatenate([[(e, y0 - 26)], np.stack([e - d * wv, y0 - 26 + t * (y1 - y0 + 44)], 1), [(e, y1 + 18)]])
            m = poly(q)
            u = (xx - e) * -d / 92
            c = np.ones_like(img) * rgb('#a8322e') * (1 + 0.16 * np.sin(u * 21 + yy / 160))[..., None]
            paste(img, m, c, 7, 5, 0.5, 0.5, tex=True)
            alpha = np.maximum(alpha, m)
            yb = y0 - 26 + 0.66 * (y1 - y0 + 44)
            line(img, [(e, yb - 6), (e - d * 28, yb + 5)], 11, GOLD, 8, 3)
            disc(img, e - d * 26, yb + 14, 6, 9, GOLD, 8, 2)
        bit(img, x0 - 40, y0 - 46, x1 + 40, y0 - 30, GOLD, 9, 7, 4)
    for x in (0, 640, 1280, 1920, 2560):                                   # brass wall lamps
        bit(img, x - 15, 236, x + 15, 312, GOLD, 5, 9, 4)
        line(img, [(x, 280), (x, 252)], 6, '#b07d2c', 5, 2)
        shape(img, [(x - 30, 232), (x + 30, 232), (x + 18, 184), (x - 18, 184)], '#ffe6b0', 5, 4)
        lamps.append((x, 214, 330, 0.8, '#ffcf86'))
    bit(img, -10, -10, W + 10, 64, '#6b3c20', 3, 0, 7, grain='madeira', force=1.4)
    bit(img, -10, 60, W + 10, 74, GOLD, 3, 3, 4)
    for i in range(-1, W // 90 + 1):                                       # luggage net
        for d in (0, 1):
            line(img, [(i * 90 + d * 90, 78), (i * 90 + 90 - d * 90, 122)], 2, '#e2c98f', 3, 1.2)
    bit(img, -10, 118, W + 10, 128, GOLD, 4, 4, 5)
    grade(img, 0.70, lamps, (1.0, 0.97, 0.92), 0.2)
    for x, y, *_ in lamps:
        halo(img, x, y, 92, '#ffc56b', 0.7)
    return save('vagao', img, alpha)


def drape(img, x0, x1, y0, y1, col, seed=1, pinch=None, folds=9, alpha=None, side=0):
    """A velvet curtain: folds that deepen downwards; pinch = height (0..1) where a cord gathers it to one side."""
    n = 60
    t = np.linspace(0, 1, n)
    w = x1 - x0
    k = np.ones(n) if pinch is None else np.where(t < pinch, 1 - 0.66 * np.sin(np.clip(t / pinch, 0, 1) * np.pi / 2) ** 2.2, 0.34 + 0.34 * np.sin(np.clip((t - pinch) / (1 - pinch), 0, 1) * np.pi / 2))
    y = y0 + t * (y1 - y0)
    if side >= 0:
        a, b = np.full(n, float(x0)), x0 + w * k
    else:
        a, b = x1 - w * k, np.full(n, float(x1))
    hem = 7 * np.sin(np.linspace(0, folds * 2 * np.pi, 90))
    q = np.concatenate([np.stack([a, y], 1), np.stack([np.linspace(a[-1], b[-1], 90), y1 + hem], 1), np.stack([b, y], 1)[::-1]])
    A, B = np.interp(yy[:, 0], y, a)[:, None], np.interp(yy[:, 0], y, b)[:, None]
    u = (xx - A) / np.maximum(B - A, 1)
    s = 0.5 + 0.5 * np.sin(u * folds * 2 * np.pi + 0.6 * np.sin(yy / 90 + seed))
    c = np.ones_like(img) * rgb(col) * (0.62 + 0.62 * s ** 1.3)[..., None]
    m = poly(q)
    paste(img, m, c, seed, 8, 0.55, 0.4, tex=True)
    if pinch is not None:
        yb, xe = y0 + pinch * (y1 - y0), (x0 if side >= 0 else x1)
        e = x0 + w * 0.36 if side >= 0 else x1 - w * 0.36
        line(img, [(xe, yb - 8), ((xe + e) / 2, yb + 7), (e, yb + 2)], 13, GOLD, 5, 4)
        bit(img, (xe + e) / 2 - 7, yb + 8, (xe + e) / 2 + 7, yb + 40, GOLD, 5, 4, 3)
    return m


def mask_face(img, x, y, R, col, happy=True, seed=1):
    t = np.linspace(0, np.pi, 30)
    q = np.concatenate([[(x - R, y - R * 0.66), (x, y - R * 0.52), (x + R, y - R * 0.66)], np.stack([x + np.cos(t) * R * (1 - 0.1 * np.sin(t)), y - R * 0.1 + np.sin(t) * R * 1.2], 1)])
    shape(img, q, col, seed, 4)
    for d in (-1, 1):
        e = np.linspace(0, np.pi, 16)
        k = -1 if happy else 1
        shape(img, np.stack([x + d * R * 0.42 + np.cos(e) * R * 0.25, y + k * np.sin(e) * R * 0.2], 1), '#3a1416', seed, 1)
    s = np.linspace(0.1 * np.pi, 0.9 * np.pi, 20)
    m = np.stack([x + np.cos(s) * R * 0.56, y + R * (0.34 + 0.34 * np.sin(s)) if happy else y + R * (0.86 - 0.34 * np.sin(s))], 1)
    line(img, m, R * 0.17, '#3a1416', seed, 1)


def bastidores():
    img = np.ones((H, W, 3), np.float32) * rgb('#7a2233')
    skin(img, 5, 1.1)
    damask(img, None, '#93304a', 0, 480, 124)
    lamps = []
    for i in range(-1, W // 128 + 1):
        x = i * 128
        bit(img, x + 2, 486, x + 126, H - 26, '#6b3a22', 3 + i, 4, 4, 0.6, grain='madeira', force=1.4)
        bit(img, x + 20, 508, x + 108, H - 48, '#85502f', 8 + i, 6, 3, 0.6, grain='madeira', force=1.4)
    bit(img, -10, 470, W + 10, 490, GOLD, 5, 3, 5)
    bit(img, -10, H - 28, W + 10, H + 6, '#43200f', 6, 3, 5, grain='madeira')
    for k, cx in enumerate((420, 1060, 1700, 2340)):                      # framed posters
        for g, c, th in ((24, GOLD, 7), (12, '#8c5a22', 3), (6, '#f1e2bd', 2)):
            bit(img, cx - 88 - g, 168 - g, cx + 88 + g, 408 + g, c, 4, 7, th, 0.8)
        bit(img, cx - 80, 176, cx + 80, 400, ['#24486b', '#b8542f', '#2f6b57', '#5a3a72'][k], 5, 4, 2)
        if k == 0:
            mask_face(img, cx - 26, 262, 42, '#f3dfae', True, 5)
            mask_face(img, cx + 34, 306, 36, '#d98b6a', False, 6)
        elif k == 1:
            sun(img, cx, 284, 70, '#f6cf6a', '#f0a63c', 5)
        elif k == 2:
            moon(img, cx - 20, 274, 56, '#f3e3b0', 5)
            for a, b in ((36, -40), (52, 18), (22, 52)):
                star(img, cx + a, 274 + b, 13, '#f3e3b0', 6)
        else:
            star(img, cx, 278, 72, '#f0bd4e', 5, 8, 0.45, 3)
            disc(img, cx, 278, 22, 22, '#fff0c4', 6, 2)
        for d in range(3):
            bit(img, cx - 60 + d * 8, 366 + d * 9, cx + 60 - d * 8, 370 + d * 9, '#f1e2bd', 5, 2, 0.8)
    for k, x in enumerate((-30, 610, 1250, 1890, 2530)):                   # velvet drapes between them
        drape(img, x - 96, x + 156, 30, H - 34, '#a41f2f', 5 + k, 0.62, 8, side=1 if k % 2 else -1)
        lx = x + (250 if k % 2 == 0 else 236)
        if 0 < lx < W:
            bit(img, lx - 10, 270, lx + 10, 330, GOLD, 5, 8, 4)
            for d in (-1, 1):
                line(img, [(lx, 306), (lx + d * 20, 314), (lx + d * 26, 292)], 5, GOLD, 3, 3)
                bit(img, lx + d * 26 - 5, 266, lx + d * 26 + 5, 294, '#fff2d6', 3, 2, 2)
            lamps.append((lx, 262, 330, 0.8, '#ffcf8a'))
    for i in range(-1, W // 64 + 1):                                       # gold fringe under the pelmet
        x = i * 64
        t = np.linspace(0, np.pi, 16)
        shape(img, np.concatenate([np.stack([x + 32 - np.cos(t) * 32, 48 + np.sin(t) * 34], 1)]), '#8c1a29', i + 3, 4)
        line(img, np.stack([x + 32 - np.cos(t) * 32, 50 + np.sin(t) * 34], 1), 6, GOLD, i + 3, 2)
    bit(img, -10, -10, W + 10, 48, '#8c1a29', 3, 0, 6)
    bit(img, -10, 38, W + 10, 52, GOLD, 3, 3, 4)
    grade(img, 0.68, lamps, (1.02, 0.96, 0.95), 0.25)
    for x, y, *_ in lamps:
        for d in (-1, 1):
            halo(img, x + d * 26, y - 6, 52, '#ffc56b', 0.6)
            flame(img, x + d * 26, y - 4, 0.85)
    return save('bastidores', img)


def estantes():
    img = np.ones((H, W, 3), np.float32) * rgb('#5a3521')
    skin(img, 4, 1.4, grain='madeira')
    lamps = []
    step = 320
    for k in range(8):
        cx = k * step + step / 2
        x0, x1 = cx - 128, cx + 128
        paste(img, poly(arch(cx, H - 40, 272, H - 96)), rgb('#3a2114'), 5 + k, 2, 0.2, 0.2, 'madeira')
        in_ = poly(arch(cx, H - 40, 260, H - 106))
        ys = [168, 268, 366, 462, 556, H - 44]
        for j, y in enumerate(ys):
            hw = 128 if y - 90 > 190 else 128 * np.sqrt(max(0.05, 1 - ((190 - (y - 70)) / 134) ** 2))
            if j == 2 and k % 4 == 1:                                      # a globe on one shelf
                books(img, x0, cx - 52, y, 82, 40 * k + j)
                disc(img, cx, y - 42, 34, 34, '#2f7f94', 5, 4)
                shape(img, [(cx - 20, y - 58), (cx + 6, y - 66), (cx + 12, y - 44), (cx - 8, y - 30)], '#7fae5a', 6, 1.4)
                line(img, [(cx - 40, y - 62), (cx + 40, y - 22)], 3, GOLD, 5, 1.4)
                bit(img, cx - 22, y - 9, cx + 22, y, GOLD, 5, 3, 2)
                books(img, cx + 50, x1, y, 82, 41 * k + j)
            elif j == 3 and k % 4 == 3:                                    # rolled maps in pigeonholes
                for a in range(6):
                    for b in range(2):
                        disc(img, x0 + 24 + a * 42, y - 20 - b * 38, 16, 16, ['#f0dfb6', '#e4cc98', '#d9b97c'][(a + b) % 3], a + b, 2.4)
                        disc(img, x0 + 24 + a * 42, y - 20 - b * 38, 6, 6, '#8d6b42', a, 1)
            else:
                books(img, cx - hw + 4, cx + hw - 4, y, 82 if j else 74, 30 * k + j)
            bit(img, x0 - 6, y, x1 + 6, y + 13, '#8f5a35', 3 + j, 2, 4, 0.8, grain='madeira', force=1.5)
        img *= 1 - (np.clip(blur(shift(1 - in_, 8, 13), 8), 0, 1) * in_ * 0.45)[..., None]
        frame = np.clip(poly(arch(cx, H - 34, 296, H - 84)) - in_, 0, 1)
        paste(img, frame, rgb('#8a5230'), 6 + k, 6, 0.5, 0.8, 'madeira', 1.5)
        paste(img, stroke(arch(cx, H - 34, 292, H - 88), 5), rgb(GOLD), 4, 2, 0.3, 0.8)
        star(img, cx, 62, 20, GOLD, 5, 4)
    for k in range(9):
        x = k * step
        column(img, x, 44, 20, H - 12, '#96603a', GOLD, 4 + k, 5, 1.5, 'madeira')
        if k % 2 == 1:
            lamps.append(lantern(img, x, 262, 1.15, '#7a5520'))
    for x0 in (560, 1830):                                                 # library ladders
        for d in (0, 54):
            line(img, [(x0 + d, H - 8), (x0 + d + 62, 180)], 9, '#c08a4e', 5, 5, grain='madeira')
        for i in range(9):
            u = i / 9 + 0.05
            line(img, [(x0 + 62 * u, H - 8 - u * (H - 188)), (x0 + 54 + 62 * u, H - 8 - u * (H - 188))], 7, '#d39b5d', 6, 3, grain='madeira')
    bit(img, -10, -10, W + 10, 24, '#6b3f24', 3, 0, 7, grain='madeira')
    bit(img, -10, 20, W + 10, 32, GOLD, 3, 3, 4)
    bit(img, -10, H - 34, W + 10, H + 6, '#6b3f24', 6, 3, 6, grain='madeira')
    grade(img, 0.70, [(x, y, 380, 0.75, '#ffcf86') for x, y, *_ in lamps], (1.02, 0.98, 0.92), 0.22)
    for x, y, *_ in lamps:
        halo(img, x, y, 96, '#ffc56b', 0.7)
    return save('estantes', img)


JOBS = {k: v for k, v in list(globals().items()) if k in ('porao', 'azul', 'ouro', 'raiz', 'gruta', 'piramide', 'caverna', 'espelhos', 'estacao', 'tunel', 'vagao', 'bastidores', 'estantes')}


def job(k):
    cv2.setNumThreads(1)
    return JOBS[k]()


if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex:
        for x in ex.map(job, sys.argv[1:] or JOBS):
            print(x, flush=True)
