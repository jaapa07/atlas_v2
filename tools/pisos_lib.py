"""Paper floors: everything here is cut from sheets. Colours are RGB 0..255, images float32 (H, W, 3).

The lamp hangs at the upper left, as in the painted plates: edges that face it catch light, the opposite ones
fall into shade, and every sheet throws a soft shadow on what lies under it.
"""
import os
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = 0.6                     # pixels per drawing unit (160 units = 1 world unit)
W, H = round(4160 * S), round(1600 * S)
LX, LY = -0.62, -0.78
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
_mats = {}


def size(w, h):
    """Work on another canvas (walls are taller than floors)."""
    global W, H, yy, xx
    W, H = int(w), int(h)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def rgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


ALL = (slice(None), slice(None))


def mat(name, k=1.0, seed=0, ox=None, oy=None, box=ALL):
    """Material sheet around 0 over the canvas; ox/oy may be per-pixel offsets so that pieces do not share grain."""
    if name not in _mats:
        _mats[name] = cv2.imread(f'{ROOT}/assets/materiais/{name}.webp', 0).astype(np.float32) - 128
    t = _mats[name]
    a, b = (seed * 379) % 1024, (seed * 173) % 1024
    u = xx[box] * k + a + (0 if ox is None else ox)
    v = yy[box] * k + b + (0 if oy is None else oy)
    return cv2.remap(np.pad(t, ((0, 1), (0, 1)), 'wrap'), np.mod(u, 1024).astype(np.float32), np.mod(v, 1024).astype(np.float32), cv2.INTER_LINEAR)


def noise(seed, cx, cy=None, octs=3):
    """Smooth noise with about cx × cy bumps over the canvas, roughly −1..1."""
    cy = cx * H / W if cy is None else cy
    r = np.random.default_rng(seed)
    out = np.zeros((H, W), np.float32)
    amp = 1.0
    for o in range(octs):
        gx, gy = max(2, int(cx * 2 ** o) + 3), max(2, int(cy * 2 ** o) + 3)
        out += cv2.resize(r.standard_normal((gy, gx)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * amp
        amp *= 0.5
    return out / (out.std() + 1e-6) * 0.5


def blur(a, s):
    return cv2.GaussianBlur(a.astype(np.float32), (0, 0), s) if s > 0 else a


def shift(a, dx, dy):
    return cv2.warpAffine(a.astype(np.float32), np.float32([[1, 0, dx], [0, 1, dy]]), (a.shape[1], a.shape[0]), borderMode=cv2.BORDER_REPLICATE)


def mul(img, k):
    img *= k[..., None] if getattr(k, 'ndim', 0) == 2 else k
    return img


def mix(img, col, a):
    a = a[..., None] if getattr(a, 'ndim', 0) == 2 else a
    img += (np.asarray(col, np.float32) - img) * a
    return img


def lit(img, v, up=0.34, down=0.42):
    """v > 0 catches the lamp (cream), v < 0 turns away from it (warm dark)."""
    mix(img, (255, 248, 226), np.clip(v, 0, 1) * up)
    d = np.clip(-v, 0, 1) * down
    img *= 1 - d[..., None] * np.array([0.94, 1.0, 0.96], np.float32)
    return img


def skin(img, seed=1, force=1.0, ox=None, oy=None, grain='papel', box=ALL, hue=1.0):
    """Pulp, fine cracks and watercolour pools: the skin of the painted plates."""
    k = 1 + (mat(grain, 1, seed, ox, oy, box) * 0.0042 + mat('craquele', 1, seed + 3, ox, oy, box) * 0.0042) * force
    m = mat('mancha', 0.9, seed + 5, ox, oy, box) * 0.0013 * force * hue
    n = mat('mancha', 0.7, seed + 9, oy, ox, box) * 0.0013 * force
    img *= np.stack([k * (1 + m + n), k * (1 + n + m * 0.15), k * (1 - m * 1.1 + n * 0.6)], -1)
    return img


# ------------------------------------------------------------------ pieces laid side by side

def rounded(mask, r):
    if r <= 0:
        return mask
    d = cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 5)
    core = (d > r).astype(np.uint8)
    return cv2.distanceTransform(1 - core, cv2.DIST_L2, 5) <= r


def joints(lab, w, r):
    """Opens a joint of about w pixels between labels and rounds the corners by r."""
    k = np.ones((w, w), np.uint8)
    f = lab.astype(np.float32)
    m = cv2.dilate(f, k) == cv2.erode(f, k)
    m[:, :1] = m[:1] = True
    return blur(rounded(m, r), min(1.7, w * 0.27)) > 0.5


def warp(lab, seed, a, c=26):
    dx, dy = noise(seed, c) * a, noise(seed + 1, c) * a
    return cv2.remap(lab.astype(np.float32), (xx + dx).astype(np.float32), (yy + dy).astype(np.float32), cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE).astype(np.int32)


def cobbles(seed, cell, ax=1.35, relax=2):
    """Irregular stones: relaxed Voronoi cells, ax times wider than tall."""
    w = max(8, int(W / ax))
    r = np.random.default_rng(seed)
    n = int(w * H / cell ** 2)
    P = np.stack([r.random(n) * w, r.random(n) * H], 1).astype(np.float32)
    for _ in range(relax + 1):
        seedmap = np.ones((H, w), np.uint8)
        ij = np.clip(P[:, ::-1].astype(int), 0, (H - 1, w - 1))
        seedmap[ij[:, 0], ij[:, 1]] = 0
        _, lab = cv2.distanceTransformWithLabels(seedmap, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        c = np.bincount(lab.ravel(), minlength=lab.max() + 1).astype(np.float32)
        gy, gx = np.mgrid[0:H, 0:w]
        P = np.stack([np.bincount(lab.ravel(), gx.ravel()) / np.maximum(c, 1), np.bincount(lab.ravel(), gy.ravel()) / np.maximum(c, 1)], 1)[c > 0].astype(np.float32)
    return cv2.resize(lab.astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST).astype(np.int32)


def courses(seed, hmin, hmax, wmin, wmax, vertical=False):
    """Rows of slabs, bricks or planks with uneven widths."""
    r = np.random.default_rng(seed)
    w, h = (H, W) if vertical else (W, H)
    lab = np.zeros((h, w), np.int32)
    y, n = 0, 0
    ends = []
    while y < h:
        hh = int(r.uniform(hmin, hmax))
        x = -int(r.uniform(0, wmax))
        while x < w:
            ww = int(r.uniform(wmin, wmax))
            lab[y:y + hh, max(0, x):x + ww] = n
            ends.append((x, y, ww, hh))
            x += ww
            n += 1
        y += hh
    if vertical:
        lab = lab.T.copy()
    return lab, ends


def grid(sx, sy, x0=0, y0=0):
    i, j = ((xx - x0) // sx).astype(int), ((yy - y0) // sy).astype(int)
    i -= i.min()
    j -= j.min()
    return j * (i.max() + 1) + i, (i + j) % 2


def lay(lab, pal, joint, w=4, r=7, bevel=7, depth=1.0, seed=1, grain='papel', vary=0.09, pick=None, force=1.0, wash=0.05, hue=1.0):
    """Paints the pieces of a label map: tone and hue of their own, bevel, shadow in the joints."""
    n = int(lab.max()) + 1
    g = np.random.default_rng(seed)
    pal = np.array([rgb(c) for c in pal])
    idx = g.integers(0, len(pal), n) if pick is None else pick(n, g)
    col = pal[idx] * (1 + g.normal(0, vary, (n, 1))) * (1 + g.normal(0, vary * 0.35 * hue, (n, 3)))
    m = joints(lab, w, r)
    img = col[lab].astype(np.float32)
    ox, oy = g.integers(0, 1024, n)[lab].astype(np.float32), g.integers(0, 1024, n)[lab].astype(np.float32)
    skin(img, seed, force, ox, oy, grain, hue=hue)
    d = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5)
    hgt = np.sqrt(np.clip(d / bevel, 0, 1) * (2 - np.clip(d / bevel, 0, 1))) * bevel
    gx, gy = cv2.Sobel(blur(hgt, 0.8), cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(blur(hgt, 0.8), cv2.CV_32F, 0, 1, ksize=3) / 8
    lit(img, -(gx * LX + gy * LY) * -1.25 * depth)
    # joints: a warm dark bed, darker under the lower right side of each piece
    bed = np.ones((H, W, 3), np.float32) * rgb(joint)
    skin(bed, seed + 2, 1)
    sh = np.clip(blur(shift(m, 2.5, 3.5), 2.2), 0, 1)
    bed *= (1 - 0.5 * sh)[..., None]
    a = np.clip(blur(m, 0.7), 0, 1)[..., None]
    img = bed * (1 - a) + img * a
    if wash:
        mul(img, 1 + noise(seed + 40, 5) * wash)
    return img, m


# ------------------------------------------------------------------ layered sheets

def layers(f, cuts, pal, seed=1, thick=3.0, shadow=0.36, edge=0.5, grain='papel', force=1.0, base=None):
    """Topography of paper: f is cut at each level, and every level is one more sheet on the pile."""
    img = (np.ones((H, W, 3), np.float32) * rgb(pal[0])) if base is None else base
    skin(img, seed, force, grain=grain)
    for k, c in enumerate(cuts):
        m = np.clip((f - c) * 400 / max(1e-3, W / 26) + 0.5, 0, 1) if False else (f > c).astype(np.float32)
        paste(img, blur(m, 0.7), rgb(pal[min(k + 1, len(pal) - 1)]), seed + 11 * k, thick, shadow, edge, grain, force)
    return img


def paste(img, m, col, seed=1, thick=3.0, shadow=0.36, edge=0.5, grain='papel', force=1.0, tex=None, hue=1.0):
    """Glues one sheet of mask m (0..1) and colour (or picture) col on the image."""
    rows, cols = np.flatnonzero(m.max(1) > 0.004), np.flatnonzero(m.max(0) > 0.004)
    if not len(rows):
        return img
    p = int(thick * 5 + 6)
    box = (slice(max(0, rows[0] - p), min(m.shape[0], rows[-1] + p + 1)), slice(max(0, cols[0] - p), min(m.shape[1], cols[-1] + p + 1)))
    return stick(img, box, m[box], col, seed, thick, shadow, edge, grain, force, tex, hue)


def stick(img, box, m, col, seed=1, thick=3.0, shadow=0.36, edge=0.5, grain='papel', force=1.0, tex=None, hue=1.0):
    """The same as paste for a mask that only covers a box of the picture (small pieces are cheap this way)."""
    m = np.clip(m, 0, 1).astype(np.float32)
    sub = img[box]
    sh = np.clip(blur(shift(m, thick * 1.1, thick * 1.5), thick * 0.9), 0, 1) * (1 - m)
    sub *= 1 - (sh * shadow)[..., None] * np.array([0.92, 1, 0.9], np.float32)
    flat = np.ndim(col) == 1
    s = np.ones(m.shape + (3,), np.float32) * np.asarray(col, np.float32) if flat else col[box].copy()
    if flat or tex:
        skin(s, seed, force, grain=grain, box=box, hue=hue)
    t = max(1.0, thick * 0.5)
    up = np.clip(m - shift(m, t, t * 1.25), 0, 1)
    dn = np.clip(m - shift(m, -t, -t * 1.25), 0, 1)
    lit(s, blur(up, 0.5) * edge * 2 - blur(dn, 0.5) * edge * 1.3)
    a = m[..., None]
    sub[:] = sub * (1 - a) + s * a
    return img


def drifts(seed, n, pal, amp=46, grain='areia', bumps=5, edge=0.6, ao=0.34, fall=0.11, face=None, faces=0, hue=1.0, top=-0.06):
    """Dunes and snow drifts: long sheets, each lying in front of the one behind it."""
    r = np.random.default_rng(seed)
    img = np.ones((H, W, 3), np.float32) * rgb(pal[0])
    skin(img, seed, 1, grain=grain, hue=hue)
    X = np.arange(W)
    for k in range(n):
        g = cv2.resize(r.standard_normal((1, bumps + 3)).astype(np.float32), (W + 400, 1), interpolation=cv2.INTER_CUBIC)[0]
        y = H * (top + (k + 0.5) / n * 1.04) + g[200:200 + W] * amp * (0.6 + 0.6 * k / n)
        d = yy - y[None]
        m = np.clip(d + 0.5, 0, 1)
        img *= 1 - (np.exp(-np.clip(-d, 0, 200) / 11) * (1 - m) * ao)[..., None] * np.array([0.9, 1, 0.92], np.float32)
        s = np.ones((H, W, 3), np.float32) * rgb(pal[(k + 1) % len(pal)])
        skin(s, seed + 7 * k, 1, grain=grain, hue=hue)
        s *= (1.045 - fall * np.clip(d / 120, 0, 1.3))[..., None]
        mix(s, (255, 251, 236), np.exp(-np.clip(d, 0, 200) / 3.2) * edge)
        img = img * (1 - m[..., None]) + s * m[..., None]
        for _ in range(faces):  # the lee side of the crest, in shade
            x0, L = int(r.uniform(0, W * 0.85)), int(r.uniform(260, 620))
            D = r.uniform(34, 78)
            q = np.arange(x0, min(W, x0 + L), 6)
            if len(q) < 12:
                continue
            u = (q - x0) / L
            low = y[q] + D * np.sin(np.pi * u) ** 0.8 * (1 - 0.35 * u) + 1
            f = poly(np.concatenate([np.stack([q, y[q]], 1), np.stack([q, low], 1)[::-1]]))
            sh = np.ones((H, W, 3), np.float32) * rgb(face)
            skin(sh, seed + 90 + k, 1, grain=grain, hue=hue)
            img = img * (1 - f[..., None] * 0.62) + sh * f[..., None] * 0.62
            mix(img, (255, 246, 220), np.clip(f - shift(f, 0, -2.4), 0, 1) * 0.42)
    return img


def poly(pts, ss=16):
    m = np.zeros((H, W), np.uint8)
    pts = pts if isinstance(pts, list) and np.ndim(pts[0]) == 2 else [pts]
    cv2.fillPoly(m, [np.round(np.asarray(p, np.float32) * ss).astype(np.int32) for p in pts], 255, cv2.LINE_AA, 4)
    return m.astype(np.float32) / 255


def ellipse(cx, cy, rx, ry, wob=0.0, seed=0, n=160):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r = np.random.default_rng(seed)
    k = 1 + sum(wob / (i + 1) * np.sin(t * (i + 2) + r.random() * 6.28) for i in range(5)) if wob else 1
    return poly(np.stack([cx + np.cos(t) * rx * k, cy + np.sin(t) * ry * k], 1))


def stroke(pts, w, closed=False):
    m = np.zeros((H, W), np.uint8)
    cv2.polylines(m, [np.round(np.asarray(pts, np.float32) * 16).astype(np.int32)], closed, 255, max(1, int(round(w))), cv2.LINE_AA, 4)
    return m.astype(np.float32) / 255


def stitches(img, pts, col, w=4, on=16, off=11, thick=1.6):
    """A thread sewn along a line: the dashed paths of the atlas."""
    P = np.asarray(pts, np.float32)
    seg = np.hypot(*np.diff(P, axis=0).T)
    L = np.concatenate([[0], np.cumsum(seg)])
    m = np.zeros((H, W), np.float32)
    t = 0.0
    while t < L[-1]:
        u = np.linspace(t, min(L[-1], t + on), 6)
        q = np.stack([np.interp(u, L, P[:, 0]), np.interp(u, L, P[:, 1])], 1)
        m = np.maximum(m, stroke(q, w))
        t += on + off
    return paste(img, m, rgb(col), 3, thick, 0.4, 0.4)


# ------------------------------------------------------------------ small cut pieces scattered around

def leaves(img, P, L, A, wd, cols, bend=0.25, shadow=0.35, seed=0):
    """Pointed blades from the points P (n×2), lengths L, angles A, widths wd and colours cols (n×3)."""
    r = np.random.default_rng(seed)
    o = np.argsort(P[:, 1])
    sh = np.zeros((H, W), np.uint8)
    shapes = []
    for i in o:
        x, y = P[i]
        a, l, w = A[i], L[i], wd[i]
        d = np.array([np.cos(a), np.sin(a)])
        nrm = np.array([-d[1], d[0]])
        b = nrm * l * bend * r.uniform(-1, 1)
        base, tip = np.array([x, y]), np.array([x, y]) + d * l + b
        mid = np.array([x, y]) + d * l * 0.45 + b * 0.3
        shapes.append((i, np.stack([base - nrm * w * 0.3, mid - nrm * w * 0.5, tip, mid + nrm * w * 0.5, base + nrm * w * 0.3]), np.stack([base, mid, tip])))
    for i, q, _ in shapes:
        cv2.fillPoly(sh, [np.round((q + (2.2, 3.0)) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    mul(img, 1 - blur(sh / 255.0, 1.2) * shadow)
    buf = np.clip(img, 0, 255).astype(np.uint8).copy()
    for i, q, rib in shapes:
        c = cols[i]
        cv2.fillPoly(buf, [np.round(q * 16).astype(np.int32)], tuple(float(v) for v in np.clip(c, 0, 255)), cv2.LINE_AA, 4)
        cv2.fillPoly(buf, [np.round(np.stack([q[0], q[1], q[2], rib[1]]) * 16).astype(np.int32)], tuple(float(v) for v in np.clip(c * 1.13 + 9, 0, 255)), cv2.LINE_AA, 4)
    img[:] = buf
    return img


def tufts(img, mask, n, pal, seed=0, l=(9, 24), blades=(3, 7), spread=0.62, wd=(2.6, 5.0)):
    """Tufts of cut grass where the mask allows (0..1 density)."""
    r = np.random.default_rng(seed)
    pal = np.array([rgb(c) for c in pal])
    P, L, A, w, C = [], [], [], [], []
    tries = 0
    while tries < n:
        tries += 1
        x, y = r.random() * W, r.random() * H
        if r.random() > mask[int(y), int(x)]:
            continue
        c = pal[r.integers(len(pal))] * r.uniform(0.9, 1.1)
        for _ in range(r.integers(*blades)):
            P.append((x + r.normal(0, 3), y + r.normal(0, 2)))
            L.append(r.uniform(*l))
            A.append(-np.pi / 2 + r.normal(0, spread))
            w.append(r.uniform(*wd))
            C.append(c * r.uniform(0.92, 1.1))
    return leaves(img, np.array(P), np.array(L), np.array(A), np.array(w), np.array(C), seed=seed) if P else img


def spots(mask, n, seed, gap=0):
    """Random points where the mask is high, kept apart by gap pixels."""
    r = np.random.default_rng(seed)
    out = []
    for _ in range(n * 30):
        if len(out) >= n:
            break
        x, y = r.random() * W, r.random() * H
        if mask[int(y), int(x)] < 0.5 or any((x - a) ** 2 + ((y - b) * 1.6) ** 2 < gap ** 2 for a, b in out):
            continue
        out.append((x, y))
    return out


def flowers(img, pts, pal, seed=0, r0=(5, 8), petals=5, heart='#f3b93f'):
    r = np.random.default_rng(seed)
    for x, y in pts:
        c = rgb(pal[r.integers(len(pal))]) * r.uniform(0.94, 1.05)
        R, a0 = r.uniform(*r0), r.random() * 6.28
        x0, x1, y0, y1 = int(max(0, x - 26)), int(min(W, x + 26)), int(max(0, y - 22)), int(min(H, y + 24))
        if x1 - x0 < 8 or y1 - y0 < 8:
            continue
        s = 4
        m = np.zeros(((y1 - y0) * s, (x1 - x0) * s), np.uint8)
        for k in range(petals):
            a = a0 + k * 6.2832 / petals
            px, py = (x + np.cos(a) * R * 0.95 - x0) * s, (y + np.sin(a) * R * 0.66 - y0) * s
            cv2.ellipse(m, (int(px), int(py)), (int(R * 0.72 * s), int(R * 0.5 * s)), np.degrees(np.arctan2(np.sin(a) * 0.7, np.cos(a))), 0, 360, 255, -1, cv2.LINE_AA)
        m = cv2.resize(m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        sub = img[y0:y1, x0:x1]
        sub *= 1 - (blur(shift(m, 2, 3), 1.4) * (1 - m) * 0.45)[..., None]
        up = np.clip(m - shift(m, 1.2, 1.5), 0, 1)
        p = c + (255 - c) * (up * 0.5)[..., None]
        sub[:] = sub * (1 - m[..., None]) + p * m[..., None]
        h = np.zeros((y1 - y0, x1 - x0), np.uint8)
        cv2.ellipse(h, (int((x - x0) * 16), int((y - y0) * 16)), (int(R * 0.36 * 16), int(R * 0.27 * 16)), 0, 0, 360, 255, -1, cv2.LINE_AA, 4)
        h = (h / 255.0)[..., None]
        sub[:] = sub * (1 - h) + rgb(heart) * h
    return img


def pebbles(img, pts, pal, seed=0, r0=(4, 11), squash=0.62):
    r = np.random.default_rng(seed)
    for k, (x, y) in enumerate(pts):
        R = r.uniform(*r0)
        m = ellipse(x, y, R, R * squash, 0.13, seed + k, 28)
        x0, x1, y0, y1 = int(max(0, x - R * 2 - 6)), int(min(W, x + R * 2 + 8)), int(max(0, y - R * 2 - 6)), int(min(H, y + R * 2 + 8))
        m = m[y0:y1, x0:x1]
        c = rgb(pal[r.integers(len(pal))]) * r.uniform(0.9, 1.08)
        sub = img[y0:y1, x0:x1]
        sub *= 1 - (blur(shift(m, R * 0.22, R * 0.32), 1.6) * (1 - m) * 0.5)[..., None]
        up, dn = np.clip(m - shift(m, R * 0.34, R * 0.34), 0, 1), np.clip(m - shift(m, -R * 0.3, -R * 0.36), 0, 1)
        p = np.ones_like(sub) * c * (1 + mat('papel', 1, k)[y0:y1, x0:x1] * 0.005)[..., None]
        p += (np.array([255, 250, 232], np.float32) - p) * (blur(up, 1) * 0.42)[..., None]
        p *= 1 - (blur(dn, 1) * 0.34)[..., None]
        sub[:] = sub * (1 - m[..., None]) + p * m[..., None]
    return img


def finish(img, out=None, soft=0.12, name=None, quality=80):
    """A slow wash, a hint of shade towards the cut edges, and out."""
    img = np.clip(img, 0, 255)
    if out is not None:  # out: mask of the floor (1 inside): shade and light along its cut edge
        d = cv2.distanceTransform((out > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        mul(img, 1 - np.exp(-d / 26) * soft)
        e = np.clip(1 - d / 5, 0, 1)
        mix(img, (255, 246, 220), e * 0.55)
    img = np.clip(img, 0, 255).astype(np.uint8)
    if name:
        cv2.imwrite(name, img[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, quality])
    return img
