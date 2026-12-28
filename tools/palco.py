"""Paints the open Atlas that every battle is staged on: assets/plates/palco/*.webp (run: python tools/palco.py [names]).

`<stage>.webp` is a spread of pages (15 × 9.375 world units, 1600 × 1000 px): old paper with the ground of a region glued on it, torn all
around, plus whatever grows on its rim. `capa.webp` is the binding seen from inside, `frente.webp` the front of the closed book and
`folha.webp` its first leaf; `mare`, `fila` and `onda` are the ink that floods a stage.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
import pisos_lib as L

import paredes as P
import pecas as Q
L.size(1600, 1000)
from pisos_lib import *

OUT = f'{ROOT}/assets/plates/palco'
CX = 800
P.W, P.H = L.W, L.H
shape, line, disc, star, mushroom, rr = P.shape, P.line, P.disc, P.star, P.mushroom, P.rr


def save(name, img, a):
    img = np.clip(img, 0, 255)
    ys, xs = np.flatnonzero(a.max(1) > 0.004), np.flatnonzero(a.max(0) > 0.004)
    out = np.dstack([img[..., ::-1], np.clip(a, 0, 1) * 255]).astype(np.uint8)
    cv2.imwrite(f'{OUT}/{name}.webp', out, [cv2.IMWRITE_WEBP_QUALITY, 80])
    return name, (xs[0], ys[0], xs[-1], ys[-1])


def torn(x0, y0, x1, y1, seed, a=6.0, b=2.4, grow=0.0):
    """A sheet torn by hand."""
    dx, dy = np.maximum(x0 - L.xx, L.xx - x1), np.maximum(y0 - L.yy, L.yy - y1)
    d = np.where((dx > 0) & (dy > 0), np.hypot(dx, dy), np.maximum(dx, dy)) + noise(seed, 34) * a + noise(seed + 1, 150) * b
    return np.clip(0.5 - (d - grow) / 1.6, 0, 1).astype(np.float32)


def tape(img, x, y, ang, w, h, col, seed):
    """Printed sticky tape."""
    c, s = np.cos(ang), np.sin(ang)
    R = np.array([[c, s], [-s, c]])
    zig = [(-w / 2 + (3 if i % 2 else 0), -h / 2 + i * h / 6) for i in range(7)]
    q = np.array(zig + [(-a - 0, -b) for a, b in zig]) @ R + [x, y]
    shape(img, q, col, seed, 1.6, 0.3, 0.4)
    for i in range(int(w // 13)):
        p = np.array([(-w / 2 + 9 + i * 13, 0)]) @ R + [x, y]
        disc(img, *p[0], 2.6, 2.6, '#fff6df', seed, 0.4, shadow=0, edge=0.1)


def rim(n, seed, x0, y0, x1, y1, corners=0.55):
    """Points along the torn edge, crowding towards the corners."""
    r = np.random.default_rng(seed)
    t = r.random(n)
    side = r.integers(0, 4, n)
    k = np.where(r.random(n) < corners, np.where(r.random(n) < 0.5, r.beta(1, 7, n), r.beta(7, 1, n)), t)
    x = np.where(side < 2, x0 + (x1 - x0) * k, np.where(side == 2, x0, x1)) + r.normal(0, 7, n)
    y = np.where(side < 2, np.where(side == 0, y0, y1), y0 + (y1 - y0) * k) + r.normal(0, 7, n)
    return np.stack([x, y], 1), r


GREENS = ['#2f6b3a', '#3f8a48', '#5ba655', '#86c462']
MOSSY = ['#1f4f38', '#2f6d48', '#4d9355', '#7fb860']


def d_leaves(img, box, seed, pal, n=230, flower=None, l=(16, 34)):
    p, r = rim(n, seed, *box)
    c = (p - [CX, 500]) / [800, 500]
    a = np.arctan2(c[:, 1], c[:, 0]) + r.normal(0, 0.7, n)
    leaves(img, p, r.uniform(*l, n), a, r.uniform(8, 13, n), np.array([rgb(pal[i]) for i in r.integers(0, len(pal), n)]) * r.uniform(0.9, 1.08, (n, 1)), 0.3, 0.4, seed)
    if flower:
        q, _ = rim(26, seed + 3, *box, 0.7)
        flowers(img, q, flower, seed, (8, 13))


def d_stones(img, box, seed, pal, n=46, r0=(6, 17)):
    p, _ = rim(n, seed, *box, 0.6)
    pebbles(img, p, pal, seed, r0)


def d_crystals(img, box, seed, pals, n=8):
    r = np.random.default_rng(seed)
    x0, y0, x1, y1 = box
    for i in range(n):
        P.cluster(img, [x0, x1][i % 2] + r.uniform(-14, 14), [y0 + r.uniform(60, 150), y1 - r.uniform(-10, 90), 500 + r.uniform(-90, 90)][(i // 2) % 3], r.uniform(0.55, 0.9), pals[i % len(pals)], seed + i, 5)


def d_snow(img, box, seed):
    p, r = rim(60, seed, *box, 0.65)
    for i, (x, y) in enumerate(p[np.argsort(p[:, 1])]):
        R = r.uniform(14, 36)
        disc(img, x, y, R, R * 0.56, ['#cfe0f2', '#eaf3fc', '#ffffff'][i % 3], seed + i, 3, 0.12)


def d_mushrooms(img, box, seed, n=9):
    r = np.random.default_rng(seed)
    x0, y0, x1, y1 = box
    for i in range(n):
        mushroom(img, [x0, x1][i % 2] + r.uniform(-26, 26), r.choice([y0 + r.uniform(20, 150), y1 - r.uniform(0, 150)]), r.uniform(1.5, 2.4), ['#d8604a', '#54c9b4', '#e3a13c'][i % 3], seed + i)


def braid(img, box, cols, seed):
    """A sewn border: cloth, gold thread and tassels in the corners."""
    x0, y0, x1, y1 = box
    q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    line(img, q, 26, cols[0], seed, 3)
    line(img, q, 16, cols[1], seed + 1, 1)
    stitches(img, q, cols[2], 4, 13, 9, 1.2)
    for x, y in q[:4]:
        disc(img, x, y, 23, 23, cols[0], seed, 4)
        star(img, x, y, 19, cols[2], seed, 8, 0.5, 1.6)


def shells(img, box, seed, n=12):
    p, r = rim(n, seed, *box, 0.8)
    for i, (x, y) in enumerate(p):
        if i % 3 == 0:
            star(img, x, y, r.uniform(17, 25), ['#e8604c', '#f7a93c'][i % 2], seed + i, 5, 0.46, 3)
        else:
            c, R = ['#ffd0be', '#fff0e0', '#f4a7b8'][i % 3], r.uniform(13, 19)
            a = np.linspace(np.pi, 2 * np.pi, 16)
            shape(img, np.stack([x + np.cos(a) * R, y + np.sin(a) * R * 0.9], 1).tolist() + [(x + R * 0.3, y + R * 0.3), (x - R * 0.3, y + R * 0.3)], c, seed + i, 3)
            for u in (-0.5, 0, 0.5):
                line(img, [(x, y + R * 0.2), (x + u * R * 1.2, y - R * 0.74)], 2, '#c98a78', 3, 0.6, shadow=0.1)


def gears(img, box, seed, col='#c98a3c', n=8):
    r = np.random.default_rng(seed)
    x0, y0, x1, y1 = box
    for i in range(n):
        x, y, R = [x0, x1][i % 2] + r.uniform(-20, 20), r.choice([y0 + r.uniform(0, 130), y1 - r.uniform(0, 130)]), r.uniform(18, 32)
        a = np.arange(40) * np.pi / 20
        k = np.where(np.arange(40) % 4 < 2, 1, 0.8)
        shape(img, np.stack([x + np.cos(a) * R * k, y + np.sin(a) * R * k], 1), ['#a86a2c', col, '#e0b050'][i % 3], seed + i, 4)
        disc(img, x, y, R * 0.42, R * 0.42, '#5a3818', seed, 1.4)


VIOLET = ['#a07fe0', '#c8aef5', '#f1e4ff', '#7457bd']
BOX = (152, 50, 1448, 950)          # the glued ground, in pixels
STAGES = {
    # floor, crop (centre in the picture, 0..1; negative: where a half that is mirrored starts), thread, tapes, what grows on the rim
    'vila': ('rua', 0.27, '#c9352a', ('#3f86c4', '#e3a13c'), lambda i, b: d_leaves(i, b, 3, GREENS, 260, ['#ff9ab0', '#fff7ea', '#ffd04a', '#8fb4ff'])),
    'porao': ('camara', 0.5, '#e3a13c', ('#8a6cc4', '#c9703a'), lambda i, b: d_stones(i, b, 5, ['#8a7a66', '#a8927a', '#6d5f52', '#c2ad90'], 60)),
    'bosque': ('trilha', 0.38, '#ffe27a', ('#54a878', '#d8604a'), lambda i, b: (d_leaves(i, b, 7, MOSSY, 300, ['#b9b2ff', '#fff7ea', '#ffd04a'], (18, 40)), d_mushrooms(i, b, 5))),
    'raiz': ('raiz', 0.5, '#7fe0c4', ('#3f8a72', '#8a5a30'), lambda i, b: (d_leaves(i, b, 9, ['#3f5a34', '#55753f', '#2f4a30'], 190, None), d_mushrooms(i, b, 9, 13))),
    'deserto': ('dunas', 0.32, '#c9352a', ('#2f9a8c', '#c9703a'), lambda i, b: (d_stones(i, b, 5, ['#d9a35c', '#c98a4a', '#efc98a', '#b8743c'], 56), d_leaves(i, b, 4, ['#5f8f5a', '#86a85c', '#c2b060'], 60, None, (18, 38)))),
    'piramide': ('piramide', 0.4, '#2f9a8c', ('#c9352a', '#2f9a8c'), lambda i, b: gears(i, b, 5)),
    'cidade': ('cidade', 0.5, '#3f86c4', ('#e5673d', '#3f86c4'), lambda i, b: d_leaves(i, b, 4, ['#6fae5a', '#8cc46a', '#4d8f56'], 130, ['#ff9ab0', '#fff7ea', '#ffd04a'])),
    'teatro': ('teatro', 0.5, '#ffd865', ('#8f1f3a', '#c98a1c'), lambda i, b: braid(i, b, ('#7c1524', '#c22d3e', '#ffd865'), 5)),
    'coxias': ('teatro', -0.02, '#ffd865', ('#5a4a8a', '#c98a1c'), lambda i, b: braid(i, b, ('#2c2350', '#5a4a9a', '#ffd865'), 5)),
    'arquipelago': ('porto', 0.4, '#1f7a8c', ('#e8604c', '#3fa8b8'), lambda i, b: (shells(i, b, 5, 18), d_leaves(i, b, 6, ['#3f9a72', '#5bbd84', '#2f7d64'], 60, None, (16, 34)))),
    'gruta': ('gruta', 0.5, '#7fe0f0', ('#3fa8b8', '#e8604c'), lambda i, b: (d_stones(i, b, 5, ['#3f5f86', '#5a7ea8', '#2f4a6c', '#7fa0c4'], 60), shells(i, b, 8, 10))),
    'ferrovia': ('estacao', 0.4, '#c9352a', ('#26406a', '#c9352a'), lambda i, b: (d_snow(i, b, 5), d_stones(i, b, 7, ['#2c3040', '#454a5c', '#5d6478'], 26, (6, 14)))),
    'vagao': ('vagao', 0.4, '#ffd865', ('#26406a', '#c98a1c'), lambda i, b: braid(i, b, ('#1c2f5a', '#2f5fa0', '#ffd865'), 7)),
    'espelhos': ('neve', 0.4, '#3f86c4', ('#7a5cc0', '#4fa8d8'), lambda i, b: (d_snow(i, b, 6), d_crystals(i, b, 5, [P.ICE, P.TEAL], 6))),
    'salao': ('salao', 0.4, '#7a5cc0', ('#7a5cc0', '#4fa8d8'), lambda i, b: d_crystals(i, b, 7, [P.ICE, VIOLET, P.TEAL], 10)),
    'arquivo': ('arquivo', 0.4, '#8f1f3a', ('#8f1f3a', '#c98a1c'), lambda i, b: braid(i, b, ('#5a1f3a', '#8f3a5a', '#ffd865'), 9)),
    'estantes': ('madeira', -0.03, '#ffd865', ('#c98a1c', '#2f6f6a'), lambda i, b: braid(i, b, ('#1f4a48', '#2f7a72', '#ffd865'), 9)),
}


def spread(name):
    floor, u, thread, tapes, deco = STAGES[name]
    sd = sum(map(ord, name))
    a = rr(20, 16, W - 20, H - 16, 16)
    img = np.ones((H, W, 3), np.float32) * rgb('#cdb488')
    skin(img, sd, 1.0)
    for k, c in enumerate(('#d9c49a', '#eadab4', '#f4e7c8')):              # leaves of the book, one over another
        g = 6 * (k + 1)
        paste(img, rr(20 + g, 16 + g * 0.8, W - 20 - g, H - 16 - g * 0.8, 14), rgb(c), sd + k, 1.8, 0.4, 0.6)
    d = cv2.distanceTransform((a > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    mul(img, 1 - np.exp(-d / 46) * 0.15)
    # notes in the margins: ruled lines, a dotted route, scales
    r = np.random.default_rng(sd)
    for s in (0, 1):
        x = 118 if s == 0 else W - 118
        for dx in (0, 6):
            line(img, [(x + dx, 34), (x + dx + r.uniform(-1, 1), H - 34)], 1.6, '#c96a5a', 3, 0.3, shadow=0, edge=0.1)
        for i in range(18):
            y = 60 + i * 52
            line(img, [(x - (12 if i % 3 else 22), y), (x - 3, y)], 1.8, '#a58a62', 3, 0.3, shadow=0, edge=0.1)
        q = np.array([(x - 70 + 26 * np.sin(j * 0.55 + s * 2) + (138 if s else 0) * 0.5, 90 + j * 26) for j in range(33)])
        stitches(img, q, '#b8976a', 2.6, 8, 8, 0.4)
    # the ground, torn and glued
    x0, y0, x1, y1 = BOX
    src = cv2.imread(f'{ROOT}/assets/pisos/chao_{floor}.webp')[..., ::-1].astype(np.float32)
    sh, sw = src.shape[:2]
    ch = min(sh, int((y1 - y0 + 40) / 1.11))
    cw = int(ch * (x1 - x0 + 40) / (y1 - y0 + 40))
    band = src[(sh - ch) // 2:(sh - ch) // 2 + ch]
    if u < 0:                                                              # the same half on both pages, for floors with something in the middle
        half = band[:, int(-u * sw):int(-u * sw) + cw // 2]
        crop = np.concatenate([half, half[:, ::-1]], 1)
    else:
        ox = int(np.clip(u * sw - cw / 2, 0, sw - cw))
        crop = band[:, ox:ox + cw]
    crop = cv2.resize(crop, (x1 - x0 + 40, y1 - y0 + 40), interpolation=cv2.INTER_CUBIC)
    full = np.ones((H, W, 3), np.float32) * 200
    full[y0 - 20:y1 + 20, x0 - 20:x1 + 20] = np.clip(crop, 0, 255)
    paste(img, torn(*BOX, sd, 7, 2.4, 11), rgb('#fff8e6'), sd, 5, 0.45, 0.7)
    paste(img, torn(*BOX, sd + 9, 6, 2.6, 0), full, sd, 1.6, 0.25, 0.4)
    i = 26
    stitches(img, [(x0 + i, y0 + i), (x1 - i, y0 + i), (x1 - i, y1 - i), (x0 + i, y1 - i), (x0 + i, y0 + i)], thread, 4.2, 20, 13, 1.6)
    deco(img, BOX)
    for (x, y, ang), c in zip(((x0 + 8, y0 + 6, -0.7), (x1 - 8, y0 + 6, 0.7), (x0 + 8, y1 - 6, 0.7), (x1 - 8, y1 - 6, -0.7)), tapes * 2):
        tape(img, x, y, ang, 118, 36, c, sd)
    # the fold in the middle: the pages dive into the spine
    dx = L.xx - CX
    mul(img, 1 - 0.36 * np.exp(-(dx / 2.6) ** 2) - 0.17 * np.exp(-(dx / 17) ** 2) - 0.07 * np.exp(-(np.maximum(dx, 0) / 110) ** 2) * (dx > 0))
    mix(img, (255, 248, 226), 0.13 * np.exp(-((dx + 74) / 44) ** 2))
    return save(name, img, a)


RED = ('#5a1218', '#8f1f28', '#a92a32')


def leather(a, seed, col=RED[1]):
    img = np.ones((H, W, 3), np.float32) * rgb(col)
    skin(img, seed, 1.5, grain='papel')
    img *= (1 + noise(seed, 90) * 0.045 + noise(seed + 2, 9) * 0.05)[..., None]
    d = cv2.distanceTransform((a > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    lit(img, np.exp(-((d - 7) / 5) ** 2) * 0.5 - np.exp(-d / 6) * 0.7)
    return img


def corner_piece(img, x, y, sx, sy, seed):
    """Brass corner of a binding."""
    q = lambda *p: [(x + sx * a, y + sy * b) for a, b in p]
    shape(img, q((0, 0), (150, 0), (128, 30), (92, 40), (64, 64), (40, 92), (30, 128), (0, 150)), '#8a5a12', seed, 5)
    shape(img, q((7, 7), (134, 7), (118, 25), (86, 34), (58, 58), (34, 86), (25, 118), (7, 134)), '#e0ab3a', seed + 1, 1.8)
    shape(img, q((14, 14), (100, 14), (74, 26), (48, 48), (26, 74), (14, 100)), '#f7d06a', seed + 2, 1)
    for a, b in ((24, 24), (104, 18), (18, 104)):
        disc(img, x + sx * a, y + sy * b, 8, 8, '#8a5a12', seed, 2.4)
        disc(img, x + sx * a - 1, y + sy * b - 1.4, 5, 5, '#ffe9a8', seed, 0.8)


def compass(img, x, y, R, seed=3):
    disc(img, x, y, R, R, '#5a3a10', seed, 6)
    disc(img, x, y, R * 0.95, R * 0.95, '#e0ab3a', seed, 2)
    disc(img, x, y, R * 0.84, R * 0.84, '#1c3a5e', seed, 1.6)
    disc(img, x, y, R * 0.80, R * 0.80, '#24527e', seed + 1, 1)
    for i in range(32):
        a = i * np.pi / 16
        k = 0.72 if i % 4 else 0.66
        line(img, [(x + np.cos(a) * R * k, y + np.sin(a) * R * k), (x + np.cos(a) * R * 0.78, y + np.sin(a) * R * 0.78)], 3 if i % 4 else 6, '#f2cf7a', 3, 1)
    for n, k0, c1, c2 in ((4, 0.52, '#c9d2e0', '#8fa0ba'), (4, 0.80, '#fff0c0', '#e0ab3a')):
        for i in range(n):
            a = i * np.pi / 2 + (np.pi / 4 if k0 < 0.6 else 0) - np.pi / 2
            tip = (x + np.cos(a) * R * k0, y + np.sin(a) * R * k0)
            for s, c in ((-1, c1), (1, c2)):
                b = (x + np.cos(a + s * np.pi / 4) * R * 0.17, y + np.sin(a + s * np.pi / 4) * R * 0.17)
                shape(img, [(x, y), b, tip], '#c9352a' if (i == 0 and k0 > 0.6 and s < 0) else '#8f1f1a' if (i == 0 and k0 > 0.6) else c, seed + i, 2)
    disc(img, x, y, R * 0.11, R * 0.11, '#8a5a12', seed, 3)
    disc(img, x - 1, y - 2, R * 0.07, R * 0.07, '#ffe9a8', seed, 1)


def capa(_):
    a = rr(4, 4, W - 4, H - 4, 26)
    img = leather(a, 5)
    shape(img, [(CX - 46, 4), (CX + 46, 4), (CX + 46, H - 4), (CX - 46, H - 4)], RED[0], 7, 2)
    paste(img, rr(54, 48, W - 54, H - 48, 12), rgb('#1f4a5a'), 9, 2, 0.4, 0.4)
    img2 = img.copy()
    for i in range(0, 40):                                                 # endpaper: waves
        q = [(x, i * 30 - 60 + 12 * np.sin(x / 42 + (i % 2) * np.pi)) for x in range(40, W - 30, 14)]
        line(img2, q, 4, ['#3f8496', '#7fc0c4', '#2c6474'][i % 3], i, 0.8, shadow=0.15)
    m = rr(60, 54, W - 60, H - 54, 10)[..., None]
    img = img * (1 - m) + img2 * m
    for x0, x1 in ((20, W - 20),):
        stitches(img, [(x0 + 8, 28), (x1 - 8, 28), (x1 - 8, H - 28), (x0 + 8, H - 28), (x0 + 8, 28)], '#f2c860', 5, 22, 13, 2)
    for x, y, sx, sy in ((4, 4, 1, 1), (W - 4, 4, -1, 1), (4, H - 4, 1, -1), (W - 4, H - 4, -1, -1)):
        corner_piece(img, x, y, sx, sy, 5)
    dx = L.xx - CX
    mul(img, 1 - 0.35 * np.exp(-(dx / 22) ** 2))
    return save('capa', img, a)


def frente(_):
    """The right half (800 px) is the front board; the left strip of it is the spine."""
    a = rr(0, 4, 796, H - 4, 22)
    img = leather(a, 8)
    shape(img, [(0, 4), (64, 4), (64, H - 4), (0, H - 4)], RED[0], 7, 2)
    for y in (120, 340, 660, 880):
        paste(img, rr(-20, y - 15, 70, y + 15, 8), rgb('#e0ab3a'), 4, 3)
    b = (98, 40, 762, H - 40)
    for g, w, c in ((0, 9, '#e0ab3a'), (18, 3, '#f2cf7a')):
        x0, y0, x1, y1 = b[0] + g, b[1] + g, b[2] - g, b[3] - g
        line(img, [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], w, c, 5, 1.6)
    compass(img, 430, 430, 236)
    r = np.random.default_rng(3)
    for s in (-1, 1):                                                      # laurels of folded paper around the plate
        for i in range(9):
            t = i / 8
            p = np.array([430 + s * (40 + 250 * np.sin(t * 1.5)), 790 - 150 * t * t])
            for k in (-1, 1):
                leaves(img, p[None], np.array([58.0 - 20 * t]), np.array([-np.pi / 2 + s * (0.3 + t * 0.9) + k * 0.6]), np.array([22.0]), np.array([rgb(['#e0ab3a', '#f7d06a'][(i + k) % 2])]), 0.2, 0.45, i)
    star(img, 430, 792, 40, '#f7d06a', 5, 5, 0.5, 3)
    for x, y, sx, sy in ((796, 4, -1, 1), (796, H - 4, -1, -1)):
        corner_piece(img, x, y, sx, sy, 5)
    return save('frente', img, a)


NAVY = ('#080c26', '#141f56', '#2a4390', '#5f86cf', '#c9defa')


def folha(_):
    """The first leaf, seen while the book opens: an old chart of the winds, in sepia."""
    a = rr(20, 16, W - 20, H - 16, 16)
    img = np.ones((H, W, 3), np.float32) * rgb('#efe0bb')
    skin(img, 12, 1.1)
    for i in range(1, 9):                                                  # meridians and parallels
        line(img, [(60, 60 + i * 98 + 6 * np.sin(i)), (740, 60 + i * 98 - 4)], 1.6, '#c9a873', i, 0.3, shadow=0, edge=0.1)
        line(img, [(60 + i * 76, 60), (60 + i * 76 + 3 * np.sin(i), 940)], 1.6, '#c9a873', i, 0.3, shadow=0, edge=0.1)
    for g, w, c in ((44, 7, '#a8763c'), (58, 2.4, '#c49a58')):
        line(img, [(g, g), (800 - g, g), (800 - g, H - g), (g, H - g), (g, g)], w, c, 3, 0.8, shadow=0.1)
    r = np.random.default_rng(4)
    for x, y, R in ((170, 190, 90), (640, 250, 110), (180, 800, 120), (620, 820, 84), (400, 150, 56)):      # coasts
        q = [(x + np.cos(t) * R * k, y + np.sin(t) * R * 0.72 * k) for t, k in zip(np.linspace(0, 2 * np.pi, 15)[:-1], r.uniform(0.7, 1.15, 14))]
        q += [q[0]]
        shape(img, q, '#e3c58a', 5, 2.4, 0.3, 0.4)
        line(img, q, 3, '#9a6a34', 6, 0.5, shadow=0, edge=0.1)
    x, y = 400, 520
    for R, w in ((236, 6), (222, 2), (176, 2), (98, 3)):
        line(img, [(x + np.cos(t) * R, y + np.sin(t) * R) for t in np.linspace(0, 2 * np.pi, 90)], w, '#9a6a34', 4, 0.6, shadow=0.1)
    for n, R, c1, c2, o in ((16, 176, '#d9bb82', '#b98a4e', np.pi / 16), (8, 206, '#c98a5a', '#e9cf9c', np.pi / 8), (4, 236, '#8f1f28', '#f4e2b8', 0), (4, 232, '#2f5f86', '#f4e2b8', np.pi / 4)):
        for i in range(n):
            t = i * 2 * np.pi / n + o - np.pi / 2
            for s, c in ((-1, c1), (1, c2)):
                shape(img, [(x, y), (x + np.cos(t + s * np.pi / n) * R * 0.24, y + np.sin(t + s * np.pi / n) * R * 0.24), (x + np.cos(t) * R, y + np.sin(t) * R)], c, i, 1.6, 0.25)
    disc(img, x, y, 26, 26, '#9a6a34', 5, 3)
    disc(img, x, y, 19, 19, '#f4e2b8', 5, 1)
    img[:, 800:] = img[:, :800][:, ::-1]
    d = cv2.distanceTransform((a > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    mul(img, (1 - np.exp(-d / 60) * 0.25) * (1 - 0.3 * np.exp(-(np.abs(L.xx - CX) / 40) ** 2)))
    return save('folha', img, a)


def ramp(v, pal):
    """Colours of `pal` along v in 0..1."""
    c = np.stack([rgb(p) for p in pal])
    u = np.clip(v, 0, 1) * (len(pal) - 1)
    i = np.clip(u.astype(int), 0, len(pal) - 2)
    return (c[i] + (c[i + 1] - c[i]) * (u - i)[..., None]).astype(np.float32)


def mare(_):
    """Half a spread under a sheet of ink, with a torn and foamy rim."""
    w, h = 800, 960
    src = cv2.imread(f'{ROOT}/assets/plates/kit/terra_mar.webp').astype(np.float32)[:h, 200:200 + w].mean(-1) / 255
    img = ramp((src - 0.24) * 1.55, NAVY)
    x, y = L.xx[:h, :w], L.yy[:h, :w]
    dx, dy = np.maximum(46 - x, x - (w - 46)), np.maximum(46 - y, y - (h - 46))
    d = np.where((dx > -90) & (dy > -90), np.hypot(np.maximum(dx + 90, 0), np.maximum(dy + 90, 0)) - 90, np.maximum(dx, dy)) + noise(3, 60)[:h, :w] * 20 + noise(5, 16)[:h, :w] * 6
    foam = np.exp(-((d + 9) / 5.0) ** 2)
    img = img * (1 - foam[..., None] * 0.85) + rgb('#dbe9ff') * foam[..., None] * 0.85
    dark = np.exp(-((d + 1) / 4) ** 2)
    img = img * (1 - dark[..., None] * 0.7) + rgb('#070a20') * dark[..., None] * 0.7
    a = np.clip(0.5 - d / 1.8, 0, 1) * 0.96
    out = np.dstack([img[..., ::-1], a * 255]).clip(0, 255).astype(np.uint8)
    cv2.imwrite(f'{OUT}/mare.webp', out, [cv2.IMWRITE_WEBP_QUALITY, 80])
    return 'mare', (0, 0, w, h)


def twice(name, w, h, fn):
    """Paints over black and over white to find what is transparent."""
    Q.tela(w, h)
    res = []
    for bg in (0, 255):
        img = np.full((h, w, 3), bg, np.float32)
        fn(img)
        res.append(np.clip(img, 0, 255))
    Q.cutout(res, f'../plates/palco/{name}.webp', 1, 0)
    Q.tela(1600, 1000)
    return name, (0, 0, w, h)


def arc(x, y, rx, ry, a0, a1, n=16):
    t = np.linspace(a0, a1, n)
    return np.stack([x + np.cos(t) * rx, y + np.sin(t) * ry], 1)


def fila(_):
    """A row of ink waves that sinks towards its ends."""
    w, h = 800, 150
    src = cv2.imread(f'{ROOT}/assets/plates/kit/banco_mar.webp', -1).astype(np.float32)[:, 300:300 + w]
    v, al = src[..., :3].mean(-1) / 255, src[..., 3] / 255
    img = ramp((v - 0.22) * 1.6, NAVY)
    x = np.arange(w, dtype=np.float32)
    e = np.clip(np.minimum(x - 3, w - 4 - x) / (w * 0.15), 0, 1)
    sink = (1 - np.sin(e * np.pi / 2) ** 0.8) * h * 0.92
    gx = np.repeat(x[None], h, 0)
    gy = np.arange(h, dtype=np.float32)[:, None] - sink[None]
    img, al = (cv2.remap(m, gx, gy.astype(np.float32), cv2.INTER_LINEAR, borderValue=0) for m in (img, al))
    al *= np.clip((h - np.arange(h)) / 26, 0, 1)[:, None] ** 0.7
    out = np.dstack([img[..., ::-1], al * 255]).clip(0, 255).astype(np.uint8)
    cv2.imwrite(f'{OUT}/fila.webp', out, [cv2.IMWRITE_WEBP_QUALITY, 82])
    return 'fila', (0, 0, w, h)


def onda(_):
    """The great ink wave of the Atlas technique, breaking to the right."""
    from inimigos import spline, curve
    C = [(6, 470), (40, 360), (110, 230), (220, 120), (350, 62), (480, 66), (580, 122), (628, 206), (622, 276), (584, 306), (590, 252), (556, 208), (498, 192), (448, 212), (424, 262), (436, 330), (490, 396), (580, 440), (690, 470)]

    def go(img):
        shape(img, spline([(180, 474), (240, 300), (330, 190), (440, 150), (560, 190), (610, 270), (560, 252), (500, 268), (480, 330), (540, 410), (640, 474)]), NAVY[3], 4, 6, 0.5)
        shape(img, spline(C), NAVY[0], 3, 8, 0.6)
        P0 = np.array(C, np.float32)
        for k, c, s in ((0.93, NAVY[1], 4), (0.80, NAVY[2], 5)):
            shape(img, spline((P0 - (330, 330)) * k + (330 - (1 - k) * 60, 330 + (1 - k) * 330)), c, s, 1.8, 0.25)
        for i, (o, w, c) in enumerate(((26, 7, NAVY[3]), (54, 5, NAVY[3]), (84, 4, NAVY[4]), (120, 4, NAVY[3]))):      # the water climbs the wave
            line(img, curve([(60 + o * 1.2, 450), (120 + o, 300 + o * 0.3), (226 + o * 0.8, 176 + o * 0.7), (350 + o * 0.4, 112 + o * 0.7), (470, 110 + o * 0.6), (560 - o * 0.3, 160 + o * 0.5)]), w, c, 5 + i, 1, shadow=0.15)
        r = np.random.default_rng(5)
        E = curve([(60, 330), (120, 214), (222, 110), (350, 52), (482, 56), (588, 116), (640, 206), (624, 292), (584, 318)], 5)
        for j, (x, y) in enumerate(E):                                    # foam
            R = 12 + 13 * np.sin(j / len(E) * np.pi) + r.uniform(-3, 4)
            disc(img, x, y, R, R * 0.94, '#8fb0ea', j, 3.4, shadow=0.35)
        for j, (x, y) in enumerate(E):
            R = 8 + 10 * np.sin(j / len(E) * np.pi) + r.uniform(-2, 3)
            disc(img, x - 2, y - 3, R, R * 0.92, '#f2f8ff', j, 1.6, shadow=0.15)
        for x, y, R in ((664, 262, 9), (676, 320, 7), (650, 356, 11), (618, 352, 7), (690, 224, 6), (640, 402, 6)):
            shape(img, spline([(x, y - R * 1.5), (x + R * 0.8, y + R * 0.2), (x, y + R), (x - R * 0.8, y + R * 0.2)]), NAVY[2], 5, 2.6)
        for i in range(9):                                                 # small waves at its foot
            x = 40 + i * 78
            shape(img, np.concatenate([arc(x, 476, 46, 58, np.pi, 1.85 * np.pi), [(x + 58, 446), (x + 36, 458), (x + 44, 476)]]), NAVY[1 + i % 2], i, 3.4, 0.5)
            line(img, arc(x, 476, 42, 54, 1.14 * np.pi, 1.82 * np.pi), 4.6, NAVY[4], i, 1, shadow=0.1)
    return twice('onda', 720, 480, go)


def job(n):
    cv2.setNumThreads(1)
    return OTHER[n](n) if n in OTHER else spread(n)


OTHER = dict(capa=capa, frente=frente, folha=folha, mare=mare, fila=fila, onda=onda)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    with ProcessPoolExecutor(4) as ex:
        for n, b in ex.map(job, sys.argv[1:] or [*OTHER, *STAGES]):
            print(n, *map(int, b))
