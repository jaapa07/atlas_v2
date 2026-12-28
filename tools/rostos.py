"""Gives the painted figures more faces (run: python tools/rostos.py [id …]).

Each figure has one painted expression. Knowing where its eyes and its smile are, this closes, narrows or widens the eyes on the painting
itself (the skin around an eye is carried over it and the new lid is drawn with the ink of the old one) and opens the mouth for talking.
Every figure gets small sheets that the game lays over the painting: assets/plates/rosto/<id>.webp with the six faces side by side and
<id>.boca.webp with the mouth half open and open. rostos.json says where they go, and where the head and the feet of each figure are.
"""
import json
import os
import sys

import cv2
import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.linalg import spsolve

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG, OUT = f'{ROOT}/assets/plates/figura', f'{ROOT}/assets/plates/rosto'
FACES = ['pisca', 'feliz', 'aflito', 'bravo', 'dor', 'susto']

# All in drawing units of the figure (x to the right, y down).
# cabeca: centre and radius of the head, for the portraits and the neck (busto: what the portrait shows, when it is not that). pe: the x it stands on (else the middle of what touches the ground); sobe: how far it is off the ground.
# olhos: (x, y, half width, half height, tilt in degrees), the ink around the eye included; the first one is the near eye, on the side of the ear.
# boca: the left end, the middle and the right end of the line of the smile. fecha: the outline of a mouth that is painted open; labio: a point with the colour that closes it.
# uso: 'l' long lashes, 'b' the figure has clear eyebrows of its own, 'g' glasses in front (nothing is drawn over the frame), 'n' dark fur around the eye;
# traco: the colour of the lids' line, when it is not ink; apaga: ellipses (x, y, half width, half height) of make-up that goes away with the open eye;
# pele: a point with the colour of the lids, when the rim of the eye does not have it (pele2 for the far eye); aro: rings (x, y, rx, ry, thickness) that stay in front.
MARCAS = json.load(open(f'{ROOT}/tools/rostos.json'))


def smooth(im, mask, lid=None):
    """What the skin would look like without the eye: colours flow in from its rim (or from `lid`, a colour picked on the face)."""
    H, W = mask.shape
    rim = (cv2.dilate(mask.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0) & ~mask & (im[..., 3] > 200)
    c = im[..., :3].astype(np.float64)
    if not rim.any():
        return c
    med = np.median(c[rim], 0) if lid is None else np.asarray(lid, np.float64)
    far = np.abs(c @ [.11, .59, .3] - med @ [.11, .59, .3]) > 42            # brows, outlines and lashes that touch the rim do not count
    base = np.where((far & rim)[..., None], med, c)
    base[(im[..., 3] <= 200) & ~mask] = med
    idx = -np.ones((H, W), int)
    ys, xs = np.where(mask)
    idx[ys, xs] = np.arange(len(ys))
    n = len(ys)
    rows, cols, vals, b = [], [], [], np.zeros((n, 3))
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        y, x = np.clip(ys + dy, 0, H - 1), np.clip(xs + dx, 0, W - 1)
        j = idx[y, x]
        ins = j >= 0
        rows += [np.arange(n)[ins]]
        cols += [j[ins]]
        vals += [-np.ones(ins.sum())]
        b[~ins] += base[y[~ins], x[~ins]]
    A = sparse.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), (n, n)) + sparse.identity(n) * 4
    out = c.copy()
    A = A.tocsc()
    for k in range(3):
        out[ys, xs, k] = spsolve(A, b[:, k])
    return out


def grain(im, mask):
    """The tooth of the paper, as strong as it is around the eye."""
    c = im[..., :3].astype(np.float32).mean(2)
    hp = c - cv2.GaussianBlur(c, (0, 0), 2.2)
    rim = (cv2.dilate(mask.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0) & ~mask & (im[..., 3] > 220)
    n = cv2.GaussianBlur(np.random.default_rng(7).normal(size=c.shape).astype(np.float32), (0, 0), .9)
    return (n / n.std() * min(4.5, 1.2 * np.median(np.abs(hp[rim])) if rim.any() else 2))[..., None]


def stroke(shape, pts, w0, w1=None, n=80):
    """Coverage of a tapered line through the points."""
    pts = np.asarray(pts, np.float64)
    t = np.linspace(0, len(pts) - 1, n)
    e = np.concatenate([[2 * pts[0] - pts[1]], pts, [2 * pts[-1] - pts[-2]]])
    i = np.minimum(t.astype(int), len(pts) - 2)
    f = (t - i)[:, None]
    a, b, c, d = e[i], e[i + 1], e[i + 2], e[i + 3]
    p = .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)
    w1 = w0 if w1 is None else w1
    k = np.sin(np.linspace(0.12, np.pi - .12, n)) ** .55
    r = (w0 + (w1 - w0) * np.linspace(0, 1, n)) * k / 2
    S = 4
    m = np.zeros((shape[0] * S, shape[1] * S), np.uint8)
    for (x, y), q in zip(p, r):
        cv2.circle(m, (int((x + .5) * S), int((y + .5) * S)), max(1, int(round(q * S))), 255, -1, cv2.LINE_AA)
    return cv2.resize(m, (shape[1], shape[0]), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def faces(name):
    im = cv2.imread(f'{FIG}/{name}.webp', cv2.IMREAD_UNCHANGED)
    m = MARCAS[name]
    flags = m.get('uso', '')
    eyes = [tuple(np.array(e[:4], float) * 2) + (np.radians(e[4] if len(e) > 4 else 0), i == 0) for i, e in enumerate(m['olhos'])]
    pick = lambda q: np.median(im[int(q[1] * 2) - 4:int(q[1] * 2) + 5, int(q[0] * 2) - 4:int(q[0] * 2) + 5, :3].reshape(-1, 3), 0) if q else None
    lids = pick(m.get('pele')), pick(m.get('pele2') or m.get('pele'))
    x0 = int(max(0, min(e[0] - e[2] * 1.7 for e in eyes) - 6))
    x1 = int(min(im.shape[1], max(e[0] + e[2] * 1.7 for e in eyes) + 6))
    y0 = int(max(0, min(e[1] - e[3] * 2.1 for e in eyes) - 4))
    y1 = int(min(im.shape[0], max(e[1] + e[3] * 1.6 for e in eyes) + 6))
    im = im[y0:y1, x0:x1]
    H, W = im.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    al = im[..., 3].astype(np.float32) / 255
    inside = ndimage.distance_transform_edt(np.pad(al > .5, 1))[1:-1, 1:-1]   # how far from the rim of the figure (cut at the window, which is fine)
    ring = np.zeros((H, W), np.float32)
    for x, y, rx, ry, w in m.get('aro', []):
        d = np.sqrt(((xx - x * 2 + x0) / rx) ** 2 + ((yy - y * 2 + y0) / ry) ** 2) / 2
        ring = np.maximum(ring, np.clip((w / 2 / rx - np.abs(d - 1)) * rx * 2 + .8, 0, 1))
    band = (inside > .5) & (inside < 3.5)
    outline = np.percentile(im[..., :3][band].astype(np.float32), 25, 0) if band.any() else np.zeros(3)
    cells = []
    prep = []
    for ex, ey, rx, ry, ti, near in eyes:
        cx, cy = ex - x0, ey - y0
        lid = lids[0 if near else 1]
        ct, st = np.cos(ti), np.sin(ti)
        u = ((xx - cx) * ct + (yy - cy) * st) / rx
        v = (-(xx - cx) * st + (yy - cy) * ct) / ry
        d = np.sqrt(u * u + v * v)
        mask = d < 1
        for x, y, a, b in m.get('apaga', []) if near else []:
            mask = mask | (((xx - x * 2 + x0) / a / 2) ** 2 + ((yy - y * 2 + y0) / b / 2) ** 2 < 1)
        if near and not set('gn') & set(flags):                               # ink of the eye that sticks out of the ellipse: lashes, corners
            grey = im[..., :3].astype(np.float32) @ np.array([.11, .59, .3], np.float32)
            near_ink = (grey < np.percentile(grey[(d > 1) & (d < 1.6) & (al > .9)], 45) - 26) & (d < 1.42) & (al > .5) & (ring < .1) & (inside > 5)
            _, lab = cv2.connectedComponents((near_ink | mask).astype(np.uint8), connectivity=8)
            grown = lab == lab[int(np.clip(cy, 0, H - 1)), int(np.clip(cx, 0, W - 1))]
            grown = cv2.dilate((grown & ~mask).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
            wide = np.clip(cv2.GaussianBlur((mask | grown).astype(np.float32), (0, 0), 1.1) * 1.6 - .3, 0, 1) * (al > .5)
            mask = mask | grown
        else:
            wide = mask.astype(np.float32) if 'apaga' in m else None
        ink = im[..., :3][(d < 1) & (al > .8)].astype(np.float32)
        lum = ink @ np.array([.11, .59, .3], np.float32)
        dark = np.array(m['traco'], np.float32) if 'traco' in m else np.median(ink[lum <= np.percentile(lum, 14)], 0)
        skin = smooth(im, mask, lid) + (0 if lid is not None else grain(im, mask))
        at = lambda p, cx=cx, cy=cy, rx=rx, ry=ry, ct=ct, st=st: [(cx + a * rx * ct - b * ry * st, cy + a * rx * st + b * ry * ct) for a, b in p]
        if not near:                                                          # an eye on the rim of the head: the outline closes behind it
            rim = np.clip((5.2 - inside) / 1.6, 0, 1)[..., None]
            skin = skin * (1 - rim) + outline * rim
        prep.append((cx, cy, rx, ry, u, v, d, wide, dark, skin.astype(np.float32), at, near))
    for f in FACES:
        c, a = im[..., :3].astype(np.float32).copy(), np.zeros((H, W), np.float32)
        for cx, cy, rx, ry, u, v, d, wide, dark, skin, at, near in prep:
            s = 1 if near else -1                                             # towards the nose
            edge = np.clip((1 - d) * min(rx, ry) / 2.2, 0, 1)                 # soft rim
            w = max(2.6, ry * .19)

            def over(cov, col):
                nonlocal c, a
                c = c * (1 - cov[..., None]) + np.asarray(col, np.float32) * cov[..., None]
                a = np.maximum(a, cov)

            def line(p, w0, w1=None, col=dark, k=1.0):
                pts = at(p)
                sh = stroke((H, W), [(x, y + w0 * .45) for x, y in pts], w0 * 1.3, None if w1 is None else w1 * 1.3)
                over(cv2.GaussianBlur(sh, (0, 0), w0 * .3) * .28 * k, np.asarray(col) * .5)
                over(stroke((H, W), pts, w0, w1) * k, col)
            if f in ('pisca', 'feliz', 'dor'):
                over(edge if wide is None else np.maximum(edge, wide), skin)
                if f == 'pisca':
                    line([(-.92, .02), (-.5, .34), (0, .46), (.5, .36), (.92, .06)], w * 1.05)
                    if 'l' in flags and near:
                        line([(-.8, .16), (-1.12, .34)], w * .7)
                        line([(-.62, .3), (-.86, .56)], w * .7)
                elif f == 'feliz':
                    line([(-.95, .34), (-.55, -.12), (0, -.32), (.55, -.12), (.95, .34)], w * 1.2)
                    if 'l' in flags and near:
                        line([(-.82, .08), (-1.16, -.08)], w * .7)
                else:
                    line([(-.85 * s, -.52), (.72 * s, .02)], w * 1.15)
                    line([(.72 * s, .02), (-.8 * s, .52)], w * 1.05)
            elif f in ('bravo', 'aflito'):
                o, i = (-.98, -.22) if f == 'bravo' else (-.30, -.86)         # height of the lid at the outer and the inner corner
                t = (u * s + 1.1) / 2.2
                lid = o + (i - o) * t
                cov = np.clip((lid - v) * ry / 1.6 + .5, 0, 1) * edge
                over(cov, skin)
                line([(-1.02 * s, o + .06), (0, (o + i) / 2 - .04), (1.0 * s, i + .02)], w * 1.1, w * 1.1)
                if 'b' in flags:
                    pass
                elif f == 'bravo':
                    line([(-1.18 * s, o - .44), (0, (o + i) / 2 - .60), (1.08 * s, i - .46)], w * 1.25, w * 1.7)
                else:
                    line([(-1.12 * s, o - .62), (0, (o + i) / 2 - .80), (1.0 * s, i - .62)], w * 1.0, w * 1.35)
            elif 'g' not in flags:
                g = 1.2
                mx, my = (cx + (xx - cx) / g).astype(np.float32), (cy + (yy - cy) / g).astype(np.float32)
                big = cv2.remap(im[..., :3].astype(np.float32), mx, my, cv2.INTER_CUBIC)
                over(np.clip((g - d) * min(rx, ry) / 2.4, 0, 1), big)
                if 'b' not in flags:
                    line([(-1.0, -1.42), (0, -1.72), (1.0, -1.42)], w * 1.05)
        a = np.clip(a * 1.15, 0, 1) * np.clip((al - .35) / .4, 0, 1) * (1 - ring)
        cells.append(np.dstack([c.clip(0, 255), a * 255]))
    os.makedirs(OUT, exist_ok=True)
    sheet = np.hstack(cells).round().clip(0, 255).astype(np.uint8)
    cv2.imwrite(f'{OUT}/{name}.webp', sheet, [cv2.IMWRITE_WEBP_QUALITY, 88])
    return [x0 / 2, y0 / 2, W / 2, H / 2]


def mouth(name):
    """The mouth half open and open, hung from the line of the smile; or closed and half open, when the painting has it open (`fecha`)."""
    im = cv2.imread(f'{FIG}/{name}.webp', cv2.IMREAD_UNCHANGED)
    p = np.array(MARCAS[name]['boca'], float) * 2
    gape = np.array(MARCAS[name].get('fecha', []), float).reshape(-1, 2) * 2
    lip = MARCAS[name].get('labio')
    lip = np.median(im[int(lip[1] * 2) - 4:int(lip[1] * 2) + 5, int(lip[0] * 2) - 4:int(lip[0] * 2) + 5, :3].reshape(-1, 3), 0) if lip else None
    (ax, ay), (mx, my), (bx, by) = p
    span = np.hypot(bx - ax, by - ay)
    x0, y0 = int(max(0, min(ax, bx) - 8)), int(max(0, min(ay, by, my) - 10))
    x1, y1 = int(min(im.shape[1], max(ax, bx) + 9)), int(min(im.shape[0], max(ay, by, my) + span * .72 + 8))
    if len(gape):
        (gx0, gy0), (gx1, gy1) = gape.min(0) - 16, gape.max(0) + 17
        x0, y0, x1, y1 = int(max(0, min(x0, gx0))), int(max(0, min(y0, gy0))), int(min(im.shape[1], max(x1, gx1))), int(min(im.shape[0], max(y1, gy1)))
    im = im[y0:y1, x0:x1]
    H, W = im.shape[:2]
    p -= (x0, y0)
    skin, shut = None, np.zeros((H, W), np.float32)
    if len(gape):
        m = np.zeros((H, W), np.uint8)
        cv2.fillPoly(m, [np.round(gape - (x0, y0)).astype(np.int32)], 1)
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) > 0
        skin = (smooth(im, m, lip) + grain(im, m)).clip(0, 255).astype(np.float32)
        shut = np.clip(cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2) * 1.8 - .3, 0, 1)
    al = np.clip((im[..., 3].astype(np.float32) / 255 - .35) / .4, 0, 1)
    ink = np.array(MARCAS[name].get('tinta', (22, 20, 34)), np.float32)
    cells = []
    S = 4
    for depth in (0, .24) if len(gape) else (.24, .5):
        if not depth:                                                         # lips together
            c, k = skin.copy(), stroke((H, W), p, max(3.2, span * .07))[..., None]
            c = c * (1 - k) + ink * k
            cells.append(np.dstack([c, np.maximum(shut, k[..., 0]) * al * 255]))
            continue
        t = np.linspace(0, 1, 40)
        base = p[0] + (p[2] - p[0]) * t[:, None]
        sag = (p[1] - (p[0] + p[2]) / 2)
        nrm = np.array([-(p[2] - p[0])[1], (p[2] - p[0])[0]]) / span         # down, across the line
        a, b = .1, .93                                                        # the corners of the smile stay outside
        k = np.clip((t - a) / (b - a), 0, 1)
        bow = 4 * t * (1 - t)
        top = base + sag * bow[:, None] * .62
        low = base + sag * bow[:, None] + nrm * (span * depth * np.sin(np.pi * k) ** .62)[:, None]
        sel = (t >= a - .02) & (t <= b + .02)
        poly = np.concatenate([top[sel], low[sel][::-1]])
        fill = np.zeros((H * S, W * S), np.uint8)
        cv2.fillPoly(fill, [np.round((poly + .5) * S).astype(np.int32)], 255, cv2.LINE_AA)
        cen = p[1] + nrm * span * depth * .98
        tongue = np.zeros_like(fill)
        cv2.ellipse(tongue, tuple(int(v * S) for v in cen), (int(span * .3 * S), int(max(3, span * depth * .5) * S)), float(np.degrees(np.arctan2(*(p[2] - p[0])[::-1]))), 0, 360, 255, -1, cv2.LINE_AA)
        line = np.zeros_like(fill)
        w = max(1.7, span * .055)
        cv2.polylines(line, [np.round((poly + .5) * S).astype(np.int32)], True, 255, int(w * S), cv2.LINE_AA)
        f, g, l = (cv2.resize(v, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255 for v in (fill, tongue, line))
        yy = np.mgrid[0:H, 0:W][0][..., None].astype(np.float32)
        dark = np.array((44, 30, 112), np.float32) * (.72 + .5 * np.clip((yy - p[:, 1].min()) / (span * .6), 0, 1))
        c = dark * (1 - g) + np.array((118, 124, 226), np.float32) * g
        c = c * (1 - l) + ink * l
        k = np.maximum(f, l)
        if skin is not None:
            c, k = skin * (1 - k) + c * k, np.maximum(k, shut[..., None])
        cells.append(np.dstack([c, k[..., 0] * al * 255]))
    cv2.imwrite(f'{OUT}/{name}.boca.webp', np.hstack(cells).round().clip(0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 90])
    return [x0 / 2, y0 / 2, W / 2, H / 2]


def feet(name):
    """Where the figure stands: the middle of what touches the ground."""
    a = cv2.imread(f'{FIG}/{name}.webp', cv2.IMREAD_UNCHANGED)[..., 3] > 128
    ys = np.where(a.any(1))[0]
    xs = np.where(a[int(ys[-1] - a.shape[0] * .05):].any(0))[0]
    return round((xs[0] + xs[-1]) / 4, 1)


if __name__ == '__main__':
    path = f'{OUT}/rostos.json'
    os.makedirs(OUT, exist_ok=True)
    db = json.load(open(path)) if os.path.exists(path) else {}
    for name in sys.argv[1:] or sorted(v[:-5] for v in os.listdir(FIG) if v.endswith('.webp')):
        if not os.path.exists(f'{FIG}/{name}.webp'):
            continue
        m, r = MARCAS.get(name, {}), {}
        if 'olhos' in m:
            r['rosto'] = faces(name)
        if 'boca' in m:
            r['boca'] = mouth(name)
        for k in ('cabeca', 'busto'):
            if k in m:
                r[k] = m[k]
        r['pe'] = m.get('pe') or feet(name)
        if 'sobe' in m:
            r['sobe'] = m['sobe']
        db[name] = r
    with open(path, 'w') as f:
        f.write('{\n' + ',\n'.join(f' {json.dumps(k)}: {json.dumps(v)}' for k, v in sorted(db.items())) + '\n}\n')
    print(len(db), 'figures')
