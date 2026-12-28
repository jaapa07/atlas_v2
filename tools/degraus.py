"""Paints the platforms of each region: assets/plates/degrau/*.webp (run: python tools/degraus.py [names]).

face_*  fronts anchored to the top edge, repeated sideways;  peca_*  one crate, book pile or storey, repeated both ways;
franja_* cut-out strips that hang over the edge;  topo_*  the upper sides. 100 units = 1 world unit, y grows downwards from the top.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
import casas as A
from casas import *
from fachadas import F, IVY, LIME, TILE, lit_window

KD = 1.3
DIR = f'{ROOT}/assets/plates/degrau'
R = {}                                                                     # name -> (width, height, transparent, recipe)


def dg(name, w, h, cut=False):
    def put(f):
        R[name] = (w, h, cut, f)
        return f
    return put


def cliff(t, pal, joint, seed, h=(46, 70), w=(66, 130), grain='pedra', bevel=13, wob=9, fade=0.34):
    """Rough natural stones, darker towards the ground."""
    lab, _ = courses(seed, *[int(v * KD) for v in h], *[int(v * KD) for v in w])
    t.i[:], _ = lay(warp(lab, seed, wob), pal, joint, 6, 8, bevel, 1.0, seed, grain, 0.07)
    t.i *= 1 - (np.clip(A.yy / t.i.shape[0], 0, 1) ** 1.2 * fade)[..., None]
    t.i *= 1 - (np.exp(-A.yy / (16 * KD)) * 0.42)[..., None]                # under the lip
    return t


@dg('face_relva', 800, 380)
def _(t):
    cliff(t, ['#a8865c', '#97764e', '#b8966a', '#8a6a46', '#a07e58', '#b09a78'], '#5a4028', 4)
    r = np.random.default_rng(3)
    for i in range(14):                                                      # tufts in the cracks
        x, y = r.uniform(20, 780), r.uniform(70, 330)
        t.leaf([(x + r.uniform(-8, 8), y) for _ in range(6)], 15, r.uniform(0.3, np.pi - 0.3, 6), 5, IVY, i)


@dg('face_areia', 800, 380)
def _(t):
    t.base('#d99a5a', 5)
    pal = ['#e9b878', '#d98f52', '#f0cc94', '#c9794a', '#e2a466', '#b8683e', '#eec08a', '#d58a50']
    x = np.linspace(-20, 820, 70)
    y0 = -20
    for i in range(11):
        h = [30, 44, 26, 52, 34][i % 5]
        top = y0 + 7 * np.sin(x / 90 + i * 1.7) + 4 * np.sin(x / 31 + i)
        t.sh(np.concatenate([np.stack([x, top], 1), [(820, 420), (-20, 420)]]), pal[i % 8], i + 3, 5, grain='areia', force=1.4)
        y0 += h
    for i, x0 in enumerate((120, 330, 520, 700)):
        t.ln([(x0, 60 + i * 20), (x0 + 12, 110 + i * 20), (x0 + 4, 160 + i * 18), (x0 + 18, 210 + i * 20)], 2.4, '#8a4a2a', 3, 0.4, True, shadow=0.1)
    t.i *= 1 - (np.clip(A.yy / t.i.shape[0], 0, 1) ** 1.3 * 0.3)[..., None]


@dg('face_piramide', 800, 380)
def _(t):
    cliff(t, ['#e6c48a', '#d9b276', '#efd29c', '#cda266', '#e0bb80'], '#8a6234', 7, (62, 66), (110, 170), 'pedra', 10, 2, 0.3)
    t.rc(-10, 14, 810, 78, '#c9964f', 4, 0, 4, grain='pedra').rc(-10, 20, 810, 72, '#f2d9a6', 5, 0, 1, grain='pedra')
    for i in range(13):
        P.glyph(t.i, t.k, *t.q((32 + i * 62, 46)), 17 * t.k, ['#2f7f8a', '#b8482f', '#2b5f9e', '#c98a2a'][i % 4], i) if False else t.star(32 + i * 62, 46, 15, ['#2f7f8a', '#b8482f', '#2b5f9e', '#c98a2a'][i % 4], i, [4, 6, 8][i % 3], 0.5, 1.6)


@dg('face_raiz', 800, 380)
def _(t):
    cliff(t, ['#6a5238', '#5c462e', '#786044', '#543e28', '#665040'], '#2c2016', 9, (50, 80), (70, 130), 'pedra', 14, 13, 0.36)
    r = np.random.default_rng(5)
    for i in range(8):
        x = 50 + i * 100 + r.uniform(-20, 20)
        p = np.array([(x, -10), (x + r.uniform(-30, 30), 90), (x + r.uniform(-60, 60), 190), (x + r.uniform(-90, 90), r.uniform(250, 380))])
        P.root(t.i, t.q(curve(p)), 26 * t.k, 5 * t.k, ['#9a7448', '#86623a', '#ab8454'][i % 3], i + 2, 6)
    for x, y, c in ((160, 190, '#e2483a'), (560, 150, '#f2b92c'), (690, 230, '#4fc0b0')):
        p = t.q((x, y))
        P.mushroom(t.i, p[0], p[1], 0.8 * t.k, c, 4)


@dg('face_castelo', 800, 380)
def _(t):
    cliff(t, ['#a9b3c6', '#98a3b9', '#bcc4d3', '#8c98b0', '#b1bacb'], '#55617a', 5, (44, 50), (76, 120), 'pedra', 9, 2, 0.26)
    t.rc(-10, 0, 810, 24, '#6f7d99', 4, 0, 5, grain='pedra').rc(-10, 0, 810, 19, '#e3e7ef', 5, 0, 1.4, grain='pedra').rc(-10, 30, 810, 38, G2, 5, 0, 2.4)


@dg('face_mina', 800, 380)
def _(t):
    cliff(t, ['#5f5a72', '#524d66', '#6e6882', '#474259', '#645c70'], '#231f30', 8, (48, 78), (64, 124), 'pedra', 15, 11, 0.34)
    r = np.random.default_rng(4)
    for i in range(9):                                                       # veins of ore
        x, y = 60 + i * 86 + r.uniform(-16, 16), r.uniform(70, 330)
        p = t.q((x, y))
        P.cluster(t.i, p[0], p[1], 0.34 * t.k, [TEAL, AMETHYST, AMBER][i % 3] if 'AMBER' in globals() else TEAL, i, 5)
    for x in (12, 268, 532, 788):
        t.beam(x - 14, -10, x + 14, 390, '#8b5630', int(x) % 7 + 3, 7)
    t.beam(-10, 4, 810, 34, '#a8713c', 5, 7)
    t.dots([(x + d, 19) for x in (12, 268, 532, 788) for d in (-6, 6)], 3.4, '#c9ced6', 1.8)


@dg('face_gelo', 800, 380)
def _(t):
    cliff(t, ['#a9cdee', '#93bbe4', '#c3def5', '#7fa9d8', '#b5d5f1', '#c9c4f0'], '#5a84bc', 6, (54, 86), (80, 150), 'neve', 15, 8, 0.24)
    r = np.random.default_rng(5)
    for i in range(26):
        x, y = r.uniform(10, 790), r.uniform(50, 350)
        t.ln([(x, y), (x + r.uniform(10, 26), y - r.uniform(14, 40))], 3, '#ffffff', 3, 0.3, shadow=0.0)
    for x, y, r_ in ((120, 150, 13), (420, 240, 11), (640, 120, 14), (300, 90, 9)):
        t.star(x, y, r_, '#ffffff', 4, 6, 0.3, 0.8)


@dg('face_praia', 800, 380)
def _(t):
    cliff(t, ['#8fa8b4', '#7d97a6', '#a5bbc2', '#6f8a9c', '#c0c8bc'], '#3f5a6c', 3, (46, 74), (70, 130), 'pedra', 14, 9, 0.3)
    r = np.random.default_rng(6)
    for i in range(9):
        x, y = r.uniform(30, 770), r.uniform(90, 340)
        if i % 3 == 0:
            t.star(x, y, 19, '#a83f22', i, 5, 0.52, 3).star(x, y, 16, '#f08a5a', i + 1, 5, 0.52, 0.8)
        else:
            t.el(x, y, 11, 9, '#8a9aa0', i, 3).el(x, y, 9, 7, '#f4ead8', i + 1, 0.8).el(x, y, 4, 3, '#6a7a80', i, 0.4)
    for i in range(12):
        x = 40 + i * 66
        t.leaf([(x + d * 7, 330 + 20 * (i % 2)) for d in range(-2, 3)], 40, -np.pi / 2 + np.linspace(-0.6, 0.6, 5), 8, ['#2f8f7a', '#4fb09a', '#1f7a6a'], i)


# ------------------------------------------------------------------ pieces that repeat both ways

@dg('peca_caixa', 130, 96)
def _(t):
    t.base('#3a2616')
    for i in range(5):
        t.rc(3 + i * 25, 3, 27 + i * 25, 93, ['#c48c4f', '#b67b42', '#d6a062', '#b8804a', '#c9945a'][i], i + 3, 2, 2.4, grain='madeira', force=1.8)
    for y in (12, 84):
        t.rc(2, y - 9, 128, y + 9, '#8b5630', 4, 2, 4, grain='madeira', force=1.7)
    t.sh([(14, 22), (24, 20), (116, 74), (106, 76)], '#8b5630', 5, 4, grain='madeira', force=1.7)
    for x in (10, 120):
        t.rc(x - 9, 2, x + 9, 94, '#9a6238', 6, 2, 4, grain='madeira', force=1.7)
        t.dots([(x, 11), (x, 85)], 3.2, '#c9ced6', 1.8)
    compass(t, 65, 48, 17)


@dg('peca_livros', 270, 92)
def _(t):
    t.base('#2a1a20')
    for j, (c, x0, x1) in enumerate((('#a8262c', 2, 264), ('#27539a', 7, 269))):
        y0 = 1 + j * 46
        t.rc(x0, y0, x1, y0 + 44, tn(c, 0.5), j + 3, 9, 5).rc(x0 + 2, y0 + 2, x1 - 2, y0 + 42, c, j + 4, 8, 1.2, force=1.7, grain='pano')
        for u in (0.09, 0.16, 0.84, 0.91):
            x = x0 + (x1 - x0) * u
            t.rc(x - 4, y0 + 1, x + 4, y0 + 43, G3, 4, 1, 2.4).rc(x - 2.4, y0 + 2, x + 2.4, y0 + 42, G1, 5, 1, 0.6)
        m = (x0 + x1) / 2
        t.rc(m - 58, y0 + 9, m + 58, y0 + 35, G4, 4, 4, 2).rc(m - 55, y0 + 12, m + 55, y0 + 32, '#fff3d6', 5, 3, 0.8)
        for v, l in ((18, 40), (26, 26)):
            t.ln([(m - l, y0 + v), (m + l, y0 + v)], 3, '#8a6a4a', 3, 0.3, shadow=0.05)
        t.star(m - 82, y0 + 22, 11, G1, 4, 8, 0.45, 1.4).star(m + 82, y0 + 22, 11, G1, 4, 8, 0.45, 1.4)


@dg('peca_andar', 150, 96)
def _(t):
    t.base('#f6e6c8')
    r = np.random.default_rng(3)
    for i in range(7):
        x, y = r.uniform(6, 144), r.uniform(20, 90)
        t.rc(x - 9, y - 4, x + 9, y + 4, ['#e0a884', '#d9986e'][i % 2], i, 2, 1.2, grain='pedra')
    t.rc(48, 14, 102, 82, '#8a5630', 4, 3, 4, grain='madeira').rc(52, 18, 98, 78, '#5fa6c9', 5, 2, 1).rc(52, 18, 98, 78, '#ffe08a', 5, 2, 0.6)
    t.ln([(75, 18), (75, 78)], 4, '#a8713c', 3, 1.6).ln([(52, 44), (98, 44)], 4, '#a8713c', 3, 1.6)
    for d in (-1, 1):
        x0 = 75 + d * 38
        t.rc(x0 - 11, 14, x0 + 11, 82, '#1f6a62', 4, 2, 4, grain='madeira').rc(x0 - 9, 16, x0 + 9, 80, '#3f9a92', 5, 2, 0.8, grain='madeira')
        for y in range(24, 78, 10):
            t.ln([(x0 - 7, y), (x0 + 7, y)], 2, '#1f6a62', 3, 0.3)
    t.leaf([(48 + i * 7, 84) for i in range(8)], 13, np.linspace(-2.7, -0.4, 8), 6, IVY, 3)
    for i in range(5):
        t.el(54 + i * 10.5, 79 - (i % 2) * 4, 5, 5, ['#e5533d', '#f2b632', '#e86f9a'][i % 3], i, 1.6)
    t.rc(44, 82, 106, 94, '#a8713c', 4, 2, 3, grain='madeira')


# ------------------------------------------------------------------ strips that hang over the edge

@dg('franja_relva', 800, 56, True)
def _(t):
    r = np.random.default_rng(4)
    x = np.linspace(-10, 810, 120)
    t.sh(np.concatenate([[(-10, -20)], np.stack([x, 17 + 7 * np.sin(x / 19) + 5 * np.sin(x / 7.3)], 1), [(810, -20)]]), '#3f7f36', 4, 5)
    n = 330
    p = np.stack([np.sort(r.uniform(-10, 810, n)), r.uniform(-6, 14, n)], 1)
    r.shuffle(p)
    t.leaf(p, 26, np.pi / 2 + r.normal(0, 0.45, n), 7, ['#4f9a3f', '#6fb84e', '#3f8436', '#8ac85a', '#5aa648'], 5)


@dg('franja_musgo', 800, 60, True)
def _(t):
    r = np.random.default_rng(6)
    x = np.linspace(-10, 810, 90)
    t.sh(np.concatenate([[(-10, -20)], np.stack([x, 18 + 9 * np.sin(x / 26) + 6 * np.sin(x / 9)], 1), [(810, -20)]]), '#2f6a4a', 4, 5)
    n = 280
    t.leaf(np.stack([r.uniform(-10, 810, n), r.uniform(-6, 18, n)], 1), 22, np.pi / 2 + r.normal(0, 0.6, n), 8, ['#3a8a5a', '#56a86a', '#2f7a58', '#7ac07a'], 5)


@dg('franja_neve', 800, 100, True)
def _(t):
    r = np.random.default_rng(3)
    for i in range(46):
        x, h, w = r.uniform(0, 800), r.uniform(26, 84), r.uniform(7, 14)
        t.sh([(x - w, -6), (x + w, -6), (x + r.uniform(-2, 2), h)], ['#a9d3f0', '#c9e4f7', '#dff0fb'][i % 3], i, 3, grain='neve').ln([(x - w * 0.3, 0), (x - 1, h * 0.7)], 2.2, '#ffffff', 3, 0.3, shadow=0.0)
    x = np.linspace(-10, 810, 90)
    for k, c in ((0, '#a8c4e2'), (4, '#ffffff')):
        t.sh(np.concatenate([[(-10, -30)], np.stack([x, 24 - k + 8 * np.sin(x / 34) + 5 * np.sin(x / 13)], 1), [(810, -30)]]), c, 4 + k, 5 if k == 0 else 1.4, grain='neve')


@dg('franja_telha', 800, 66, True)
def _(t):
    r = np.random.default_rng(5)
    for j in (1, 0):
        for i in range(-1, 28):
            x = i * 29.6 + (14.8 if j else 0)
            a = np.linspace(0, np.pi, 10)
            y = 6 + j * 24
            t.sh(np.concatenate([[(x, y - 34), (x + 29.6, y - 34)], np.stack([x + 14.8 + np.cos(a) * 14.4, y + 8 + np.sin(a) * 14], 1)]), rgb(TILE[int(r.integers(4))]) * r.uniform(0.95, 1.06), i + 5, 3.4)


@dg('franja_areia', 800, 44, True)
def _(t):
    x = np.linspace(-10, 810, 90)
    for k, c in ((0, '#c98a4a'), (5, '#f6d69a'), (13, '#ffe6b4')):
        t.sh(np.concatenate([[(-10, -30)], np.stack([x, 22 - k + 7 * np.sin(x / 41 + k * 0.2) + 5 * np.sin(x / 17)], 1), [(810, -30)]]), c, 4 + k, 5 if k == 0 else 2, grain='areia')


# ------------------------------------------------------------------ strips that stand on the front edge of a floor

@dg('beira_relva', 800, 52, True)
def _(t):
    r = np.random.default_rng(7)
    for k, (n, l, pal) in enumerate(((230, 34, ['#2f6f34', '#3a7d3a', '#2a6432']), (260, 27, ['#4f9a3f', '#5aa648', '#3f8436']), (240, 20, ['#6fb84e', '#8ac85a', '#a4d56a']))):
        t.leaf(np.stack([r.uniform(-6, 806, n), np.full(n, 55.0)], 1), l + 0.0, -np.pi / 2 + r.normal(0, 0.42, n), 6.4 - k * 0.6, pal, 3 + k)
    for i in range(11):
        x, y = 36 + i * 74 + r.uniform(-20, 20), r.uniform(20, 30)
        for a in np.arange(5) * 2 * np.pi / 5:
            t.el(x + np.cos(a) * 4.4, y + np.sin(a) * 4.4, 3.4, 3.4, ['#fff7ea', '#ffe07a', '#f4b6cf', '#c9b5f0'][i % 4], i, 0.8)
        t.el(x, y, 2.6, 2.6, '#f3b93f', 3, 0.6)


@dg('beira_neve', 800, 46, True)
def _(t):
    x = np.linspace(-10, 810, 100)
    for k, (h, c) in enumerate(((30, '#b9d2ee'), (23, '#dbe9f8'), (15, '#ffffff'))):
        y = 48 - h - (7 - k) * np.sin(x / (47 - k * 9) + k * 2) - 4 * np.sin(x / 17 + k)
        t.sh(np.concatenate([np.stack([x, y], 1), [(810, 60), (-10, 60)]]), c, 4 + k, 4 - k, grain='neve')


# ------------------------------------------------------------------ upper sides

@dg('topo_caixa', 480, 210)
def _(t):
    t.base('#3a2616')
    for j in range(5):
        x = -40 - (j % 2) * 70
        while x < 480:
            t.rc(x + 1, j * 42 + 1, x + 159, j * 42 + 41, ['#c48c4f', '#b67b42', '#d6a062', '#b8804a'][(j + int(x / 40)) % 4], j + 3, 2, 3, grain='madeira', force=1.8).dots([(x + 9, j * 42 + 12), (x + 9, j * 42 + 30), (x + 150, j * 42 + 12), (x + 150, j * 42 + 30)], 2.4, '#5a3a24', 0.8)
            x += 160


@dg('topo_pedra', 480, 210)
def _(t):
    lab, _ = courses(4, 52 * 1.3, 58 * 1.3, 90, 150)
    t.i[:], _ = lay(warp(lab, 3, 3), ['#d5dae4', '#c4cad8', '#e3e7ef', '#b8c0d0'], '#7a86a0', 4, 7, 8, 0.95, 4, 'pedra', 0.05)


@dg('topo_livros', 480, 210)
def _(t):
    t.base('#8f2126').rc(8, 8, 472, 202, G3, 4, 6, 3).rc(12, 12, 468, 198, '#a8262c', 5, 5, 1, grain='pano', force=1.8).rc(24, 24, 456, 186, G2, 5, 4, 2).rc(28, 28, 452, 182, '#b22d33', 6, 3, 0.8, grain='pano', force=1.8)
    compass(t, 240, 105, 52)
    for x, y in ((52, 52), (428, 52), (52, 158), (428, 158)):
        t.star(x, y, 17, G1, 4, 8, 0.45, 1.6)


@dg('topo_telha', 480, 210)
def _(t):
    t.base('#7c2a1a')
    r = np.random.default_rng(3)
    for j in range(8):
        for i in range(-1, 18):
            x, y = i * 28 + (14 if j % 2 else 0), 210 - j * 28
            a = np.linspace(0, np.pi, 9)
            t.sh(np.concatenate([[(x + 0.6, y - 32), (x + 27.4, y - 32)], np.stack([x + 14 + np.cos(a) * 13.6, y - 8 + np.sin(a) * 11], 1)]), rgb(TILE[int(r.integers(4))]) * r.uniform(0.95, 1.06), i + 5, 3)


def paint(name):
    cv2.setNumThreads(1)
    w, h, cut, fn = R[name]
    Q.tela(round(w * KD), round(h * KD))
    A.W, A.H, A.xx, A.yy = L.W, L.H, L.xx, L.yy
    img = np.full((L.H, L.W, 3), 128, np.float32)
    if cut:
        res = []
        for bg in (0, 255):
            img = np.full((L.H, L.W, 3), bg, np.float32)
            fn(F(img, KD, (0, 0), True))
            res.append(np.clip(img, 0, 255))
        a = np.clip((1 - (res[1] - res[0]).mean(-1) / 255 - 0.4) / 0.5, 0, 1)
        col = np.clip(res[0] / np.maximum(1 - (res[1] - res[0]).mean(-1) / 255, 1e-3)[..., None], 0, 255)
        near = blur((a > 0.8).astype(np.float32), 3)
        under = np.stack([blur(col[..., c] * (a > 0.8), 3) / np.maximum(near, 1e-3) for c in range(3)], -1)
        out = np.dstack([np.where((a > 0.8)[..., None], col, np.clip(under, 0, 255))[..., ::-1], a * 255]).astype(np.uint8)
    else:
        fn(F(img, KD, (0, 0), False))
        out = np.clip(img, 0, 255)[..., ::-1].astype(np.uint8)
    cv2.imwrite(f'{DIR}/{name}.webp', out, [cv2.IMWRITE_WEBP_QUALITY, 84])
    return name


if __name__ == '__main__':
    os.makedirs(DIR, exist_ok=True)
    only = [n for n in R if not sys.argv[1:] or any(n.startswith(a) for a in sys.argv[1:])]
    with ProcessPoolExecutor(4) as ex:
        print(len(list(ex.map(paint, only))), 'images')
