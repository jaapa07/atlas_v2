"""Paints what Tomo wears and holds, in the ink of his paintings (run: python tools/trajes.py [names]).

Units are those of his figures (assets/plates/figura). Each piece hangs from a point of the body (src/render/figura.ts says where on every pose).
Results: assets/plates/traje/<name>.webp, three pixels to a unit, and trajes.json with their sizes.
"""
import json
import sys
import pecas as Q
from pecas import *
from pisos_lib import *
from inimigos import MG, curve, ring, spline
from objetos import O

K, OUTLINE, INK_ = 6, 2.3, '#18121c'
GOLD_ = ['#7a4a12', '#d9962a', '#f6c544', '#ffe98e']
R = {}


def tr(name, w, h):
    def put(f):
        R[name] = (w, h, f)
        return f
    return put


def ink(t, p, w=1.0, sm=True, a=.95):
    """A line of ink with thin ends."""
    q = t.q(curve(p) if sm else p)
    n = len(q)
    m = np.zeros(L.xx.shape, np.float32)
    for i in range(n - 1):
        k = np.sin(np.pi * (i + .5) / (n - 1)) ** .5
        m = np.maximum(m, stroke(q[i:i + 2], max(1, w * t.k * k)))
    mix(t.i, rgb(INK_), m * a * t.m)


def gold(t, p, sm=False, seed=3, k=1.0):
    """A plate of gold: dark rim, body, and the light that slides over its upper left."""
    P_ = spline(p) if sm else np.asarray(p, np.float32)
    c = P_.mean(0)
    t.sh(P_, INK_, seed, .6, shadow=.2, edge=.1)
    t.sh((P_ - c) * (1 - .10 * k) + c, GOLD_[1], seed + 1, .3, force=1.0, edge=.5)
    t.sh((P_ - c) * (1 - .30 * k) + c - (.35, .45), GOLD_[2], seed + 2, .2, shadow=.12, edge=.2)


def disc_(t, x, y, r, gem='#d23a32', deep='#22336e'):
    """The compass rose of the Atlas in enamel."""
    t.el(x, y, r, r, INK_, 3, .8).el(x, y, r * .93, r * .93, GOLD_[1], 4, .3).el(x - r * .05, y - r * .06, r * .86, r * .86, GOLD_[2], 5, .2)
    t.el(x, y, r * .70, r * .70, INK_, 5, .1, shadow=.1).el(x, y, r * .65, r * .65, deep, 6, .2, shadow=.2)
    t.soft(ring(x - r * .1, y - r * .22, r * .42, r * .3), '#6f8fe0', .45, .8, False)
    for n, rr_, kk, c in ((4, .60, .30, INK_), (4, .545, .27, '#fff3c4')):
        t.star(x, y, r * rr_, c, 5, n, kk, .15)
    for i in range(4):                                                        # the shaded half of each ray
        a = i * np.pi / 2 - np.pi / 2
        t.sh([(x, y), (x + np.cos(a) * r * .54, y + np.sin(a) * r * .54), (x + np.cos(a + np.pi / 4) * r * .15, y + np.sin(a + np.pi / 4) * r * .15)], '#e0a63a', 3, .05, shadow=0, edge=0)
    t.el(x, y, r * .15, r * .15, INK_, 4, .1).el(x, y, r * .11, r * .11, gem, 4, .1)
    t.shine(ring(x - r * .48, y - r * .55, r * .26, r * .12), .75, .5, False)


@tr('prop_rosa', 30, 30)
def _(t):
    disc_(t, 15, 15, 13)


@tr('prop_diadem', 112, 78)
def _(t):
    c = np.array((66, 44), np.float32)
    band = curve([(8, 72), (22, 60), (40, 51), (66, 46), (84, 48), (102, 57)])
    def spike(at, tip, w, seed):
        a, b = np.array(at, np.float32), np.array(tip, np.float32)
        d = (b - a) / np.hypot(*(b - a))
        n = np.array((-d[1], d[0]))
        l = np.hypot(*(b - a))
        gold(t, [a - n * w, a + d * l * .45 - n * w * .92, b, a + d * l * .45 + n * w * .92, a + n * w, a - d * 4], True, seed, .8)
        ink(t, [a + d * l * .12, a + d * l * .80], .7, False, .5)
    for at, tip, w in (((20, 62), (4, 36), 5.4), ((34, 55), (22, 22), 6.2), ((50, 50), (46, 12), 6.6), ((82, 49), (90, 16), 5.8), ((95, 54), (108, 32), 4.8)):
        spike(at, tip, w, int(at[0]))
    spike((66, 40), (66, -1), 8, 9)
    t.ln(band, 9.6, INK_, 3, .4).ln(band, 6.6, GOLD_[1], 4, .3).ln(band - (.4, 1.0), 3.2, GOLD_[2], 5, .1, shadow=0).ln(band - (.8, 1.9), 1.0, GOLD_[3], 5, .05, shadow=0)
    for x, y in ((28, 57), (46, 49.5), (86, 49)):
        t.el(x, y, 2.6, 2.6, INK_, 3, .1).el(x, y, 1.9, 1.9, '#58c7d8', 3, .1)
    disc_(t, c[0], c[1] + 1, 17.5)


@tr('prop_bolsa', 62, 66)
def _(t):
    for x, c, d in ((17, '#f4e2b4', '#b98a4c'), (27, '#a9c4e8', '#5a78ac')):   # rolled maps
        t.sh([(x - 5, 26), (x - 7, 3), (x + 5, 1), (x + 6, 26)], INK_, 3, .5).sh([(x - 3.6, 26), (x - 5.4, 4.6), (x + 3.6, 2.8), (x + 4.4, 26)], c, 4, .3)
        t.el(x - 1, 4, 5.4, 2.6, INK_, 3, .1).el(x - 1, 4, 4.2, 1.7, d, 3, .1)
    body = [(6, 20), (32, 14), (57, 21), (58, 50), (52, 61), (32, 64), (11, 61), (4, 50)]
    t.sh(body, INK_, 3, 1, True).sh((spline(body) - (32, 40)) * .945 + (32, 40), '#8f4e24', 4, .5, True, force=1.4)
    t.soft([(40, 30), (58, 30), (54, 62), (34, 64)], '#3c1c10', .42, 5)
    flap = [(5, 17), (32, 10), (58, 18), (57, 33), (44, 42), (32, 47), (19, 42), (6, 33)]
    t.sh(flap, INK_, 5, 1, True).sh((spline(flap) - (32, 28)) * .93 + (32, 28), '#c98238', 6, .4, True, force=1.4)
    t.soft([(8, 18), (30, 12), (34, 22), (10, 30)], '#ffe0a0', .42, 4)
    t.stitch([(10, 32), (20, 38.5), (32, 42.5), (44, 38.5), (54, 32)], '#ffe2a0', 1.0, 3, 2.4, .2, True)
    disc_(t, 32, 43, 8.6)
    for x in (10, 53):
        t.rc(x - 3.4, 12, x + 3.4, 24, INK_, 3, 2, .4).rc(x - 2.2, 13.2, x + 2.2, 22.8, GOLD_[2], 3, 1.4, .2)


@tr('prop_manto', 184, 178)
def _(t):
    hem = [(178, 146), (164, 158), (146, 160), (131, 170), (112, 166), (95, 175), (76, 168), (58, 174), (40, 163), (22, 163), (5, 149)]
    out = np.concatenate([curve([(64, 8), (44, 36), (24, 84), (5, 149)])[:-1], curve(hem[::-1])[:-1], curve([(178, 146), (160, 84), (142, 38), (120, 8), (92, 2), (64, 8)])])
    t.sh(out, INK_, 3, 1.2).sh((out - (92, 90)) * .972 + (92, 90), '#27479a', 4, .5, force=1.5)
    for a, b, c, al in (((78, 10), (52, 90), (34, 160), .5), ((92, 8), (86, 90), (84, 168), .42), ((108, 10), (124, 92), (136, 164), .5), ((68, 12), (40, 80), (16, 150), .35)):  # folds
        x = curve([a, b, c])
        t.soft(np.concatenate([x - (5, 0), (x + (9, 0))[::-1]]), '#111d4c', al, 3.2, False)
        t.soft(np.concatenate([x - (15, 0), (x - (8, 0))[::-1]]), '#6d92ee', al * .8, 3.0, False)
        ink(t, [np.array(a) + (2, 8), b, np.array(c) - (0, 6)], .9, True, .55)
    band = curve([(9, 141), (24, 154), (41, 154), (58, 164.5), (76, 158.5), (95, 165), (112, 156.5), (130, 160), (145, 150.5), (161, 148.5), (173, 138)])
    t.ln(band, 5.0, INK_, 3, .2, shadow=.1).ln(band, 3.2, GOLD_[2], 4, .2, shadow=0).ln(band - (0, .7), 1.0, GOLD_[3], 5, .05, shadow=0)
    for x, y, r in ((40, 118, 8), (66, 138, 5), (106, 132, 7), (140, 122, 5.4), (88, 92, 4.4), (56, 78, 4), (124, 74, 4.6)):
        t.star(x, y, r, '#ffe9a0', 4, 4, .26, .2)
    collar = curve([(60, 14), (76, 22), (93, 25), (110, 22), (124, 14)])
    t.ln(collar, 6.4, INK_, 3, .3).ln(collar, 4.2, GOLD_[2], 4, .2)


def pin(name, light, body, deep):
    @tr(name, 26, 38)
    def _(t):
        for s in (-1, 1):
            q = np.array([(1.5, 14), (9.5, 14), (12, 34), (7.4, 30.6), (3.4, 35)], np.float32) * (s, 1) + (13, 0)
            t.sh(q, INK_, 3, .6).sh((q - q.mean(0)) * .76 + q.mean(0), deep if s > 0 else body, 4, .2)
        t.el(13, 13, 11, 11, INK_, 3, .8).el(13, 13, 10, 10, GOLD_[1], 4, .2).el(12.4, 12.3, 9, 9, GOLD_[2], 4, .2)
        g = np.array([(13, 4.6), (19.6, 13), (13, 21.4), (6.4, 13)], np.float32)
        t.sh(g, INK_, 4, .2).sh((g - (13, 13)) * .82 + (13, 13), body, 5, .1)
        t.sh([(13, 6.2), (7.6, 13), (13, 13)], light, 5, .05, shadow=0, edge=0).sh([(13, 13), (18.4, 13), (13, 19.8)], deep, 5, .05, shadow=0, edge=0)


pin('pin1', '#b8fff6', '#2fc0c4', '#157a88')
pin('pin2', '#ffe08a', '#ff8a2a', '#c04a14')
pin('pin3', '#e6c8ff', '#a45ae0', '#6428a0')


@tr('prop_pena', 34, 164)
def _(t):
    x = 17
    nib = [(x, 2), (x + 5.2, 24), (x + 7.4, 38), (x + 4.4, 52), (x - 4.4, 52), (x - 7.4, 38), (x - 5.2, 24)]
    t.sh(nib, INK_, 3, .8).sh((np.array(nib) - (x, 30)) * (.76, .92) + (x, 30), '#c9d3e4', 4, .3, force=1.0)
    t.sh([(x, 6), (x + 3.4, 25), (x + 5.2, 38), (x + 3, 50), (x, 50)], '#8a97b4', 5, .1, shadow=0, edge=.1)
    t.shine([(x - 3.4, 26), (x - 1.8, 16), (x - 1.6, 40), (x - 4.2, 40)], .8, .6, False)
    ink(t, [(x, 6), (x, 34)], .8, False, .9)
    t.el(x, 36, 2.1, 2.1, INK_, 3, .1)
    t.sh([(x - 5.4, 50), (x + 5.4, 50), (x + 6.4, 68), (x - 6.4, 68)], INK_, 3, .6).sh([(x - 4, 51.4), (x + 4, 51.4), (x + 4.8, 67), (x - 4.8, 67)], '#2b57b4', 4, .2)
    t.shine([(x - 3.4, 52), (x - 1.4, 52), (x - 1.8, 66), (x - 4, 66)], .5, .6, False)
    t.el(x, 71, 15, 5.6, INK_, 3, .8).el(x, 70.6, 13.6, 4.2, GOLD_[1], 4, .2).el(x - .8, 69.8, 12, 2.7, GOLD_[2], 4, .1)
    t.sh([(x - 5.6, 74), (x + 5.6, 74), (x + 5, 140), (x - 5, 140)], INK_, 3, .8)
    for i in range(8):                                                        # the braid of the grip
        y = 79.6 + i * 7.6
        t.sh([(x, y - 3.1), (x + 3.2, y), (x, y + 3.1), (x - 3.2, y)], '#f7e6c2' if i % 2 else '#d8443a', 4, .1, shadow=.1)
    t.el(x, 143, 7.4, 6, INK_, 3, .6).el(x, 143, 6.2, 4.9, GOLD_[1], 4, .2).el(x - .8, 142, 4.8, 3.2, GOLD_[2], 4, .1)
    for a, b in (((x + 1, 147), (x + 8, 162)), ((x - 1, 147), (x - 6, 161))):   # tassel
        t.ln([a, ((a[0] + b[0]) / 2 + 1.5, 155), b], 3.8, INK_, 3, .1, True).ln([a, ((a[0] + b[0]) / 2 + 1.5, 155), b], 2.2, '#e2463a', 4, .1, True)


def make(name):
    w, h, fn = R[name]
    Q.tela(round(w * K) + 2 * MG, round(h * K) + 2 * MG)
    res = []
    for bg in (0, 255):
        img = np.full((L.H, L.W, 3), bg, np.float32)
        fn(O(img, K))
        res.append(np.clip(img, 0, 255))
    a = 1 - (res[1] - res[0]).mean(-1) / 255
    solid = a > .5
    col = res[0] / np.maximum(a, 1e-3)[..., None]
    d = cv2.distanceTransform((~solid).astype(np.uint8), cv2.DIST_L2, 5)
    A = np.clip((OUTLINE * .42 * K - d) / 1.6 + .5, 0, 1)                      # the ink around the piece
    col = np.where(solid[..., None], col, rgb(INK_).astype(np.float32))
    o = np.dstack([np.clip(col, 0, 255)[..., ::-1], A * 255]).astype(np.uint8)
    o = cv2.resize(o, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    os.makedirs(DIR, exist_ok=True)
    cv2.imwrite(f'{DIR}/{name}.webp', o, [cv2.IMWRITE_WEBP_QUALITY, 90])
    return dict(w=round(o.shape[1] / K * 2, 1), h=round(o.shape[0] / K * 2, 1), m=round(MG / K, 2))


DIR = f'{ROOT}/assets/plates/traje'
if __name__ == '__main__':
    import os
    path = f'{DIR}/trajes.json'
    db = json.load(open(path)) if os.path.exists(path) else {}
    for n in sys.argv[1:] or list(R):
        db[n] = make(n)
    json.dump(db, open(path, 'w'), indent=1, sort_keys=True)
    print(db)
