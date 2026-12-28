# Seamless material sheets for the paper look (periodic by construction): assets/materiais/*.webp (run: python tools/materiais.py).
# Each is a light map around 128: >128 brightens, <128 darkens.
import numpy as np, cv2, os, sys
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets/materiais') + '/'
N = 1024; yy, xx = np.mgrid[0:N, 0:N] / N
fx, fy = np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N)
def noise(seed, beta=1.0, lo=1, hi=512, ax=1.0, ay=1.0, ang=0.0):
    """periodic gaussian noise with a power-law spectrum, optionally stretched (ax, ay) and rotated"""
    r = np.random.default_rng(seed); W = np.fft.fft2(r.standard_normal((N, N))); a, b = np.cos(ang), np.sin(ang)
    u, v = (fx * a + fy * b) * ax, (-fx * b + fy * a) * ay; f = np.hypot(u, v); H = np.where((f >= lo) & (f <= hi), np.maximum(f, 1e-6) ** -beta, 0); n = np.real(np.fft.ifft2(W * H)); return (n - n.mean()) / n.std()
def blur(a, s): return cv2.GaussianBlur(np.tile(a, (3, 3)).astype(np.float32), (0, 0), s)[N:2 * N, N:2 * N]
def lit(h, k=1.0, ang=-2.2):  # light a height field from the upper left
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5; return -(gx * np.cos(ang) + gy * np.sin(ang)) * -k
def creases(seed, n=26, fmax=5, warp=.05):
    """crumpled sheet: many fold lines, as periodic triangle waves over a warped plane"""
    r = np.random.default_rng(seed); wx, wy = noise(seed + 1, 1.7, 1, 14) * warp, noise(seed + 2, 1.7, 1, 14) * warp; h = np.zeros((N, N))
    for _ in range(n):
        a, b = r.integers(-fmax, fmax + 1, 2)
        if a == 0 and b == 0: a = 1
        t = (a * (xx + wx) + b * (yy + wy) + r.random()) % 1; h += np.abs(t - .5) * r.uniform(.4, 1) / np.hypot(a, b) ** .6
    return h
def norm(a, s): a = a - a.mean(); return a / a.std() * s
def save(n, a): cv2.imwrite(OUT + n + '.webp', np.clip(128 + a, 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 86])
def fibres(seed, n=900, L=(18, 60)):
    r = np.random.default_rng(seed); im = np.zeros((N, N), np.float32)
    for _ in range(n):
        x, y, a, l = r.random() * N, r.random() * N, r.random() * 6.28, r.uniform(*L); c = r.uniform(-.03, .03); pts = []
        for i in range(8): pts.append((x, y)); x += np.cos(a) * l / 8; y += np.sin(a) * l / 8; a += c * l / 8
        P = np.array(pts)
        for ox in (-N, 0, N):
            for oy in (-N, 0, N): cv2.polylines(im, [np.round((P + (ox, oy)) * 8).astype(np.int32)], False, float(r.choice([1, 1, -1])), 1, cv2.LINE_AA, 3)
    return im
grain = noise(5, .1, 90, 500); mid = noise(6, 1.1, 10, 220); big = noise(7, 1.6, 1, 10)
# handmade paper: soft pulp, fibres, faint creases
save('papel', norm(lit(noise(11, 1.25, 6, 400)), 11) + norm(lit(blur(creases(12), 1.6)), 9) + fibres(13) * 7 + big * 4)
# crumpled card, for bigger faces
save('amassado', norm(lit(blur(creases(21, 34, 4, .07), 1.8)), 19) + norm(lit(noise(22, 1.3, 8, 400)), 7) + big * 5)
rip = np.sin(2 * np.pi * (yy * 26 + noise(31, 1.8, 1, 9) * .55 + xx * 2)) ; save('areia', norm(lit(blur(rip * (.6 + .4 * noise(32, 1.6, 1, 6)), 1.5)), 12) + grain * 7 + np.where(noise(33, .2, 60, 300) > 2.4, 26, 0) + big * 5)
save('neve', norm(lit(noise(41, 2.1, 1, 60)), 9) + norm(lit(blur(creases(42, 14, 3, .1), 3)), 7) + grain * 3 + np.where(noise(43, .1, 80, 400) > 2.7, 40, 0))
crk = blur((np.abs(noise(51, 1.5, 2, 40)) < .035).astype(np.float32), .8); save('pedra', norm(lit(noise(52, 1.4, 5, 400)), 13) - crk * 60 + np.roll(crk, (2, 2), (0, 1)) * 26 - np.where(noise(53, .5, 40, 200) > 2.3, 22, 0) + big * 7)
gr = noise(61, 1.0, 4, 500, 9.0, .5); knot = noise(62, 1.7, 1, 12); save('madeira', norm(gr + .5 * np.sin(2 * np.pi * (yy * 30 + knot * .55)), 13) + norm(lit(noise(63, .9, 20, 500, 6, .6)), 7) + big * 4)
weave = np.sin(2 * np.pi * xx * 128) * np.sin(2 * np.pi * yy * 128); save('pano', weave * 7 + norm(noise(71, 1.0, 4, 500, 1.0, .06), 9) + norm(noise(72, 1.0, 4, 500, .06, 1.0), 5) + big * 5)
r = np.random.default_rng(81); g = np.zeros((N, N), np.float32)
for i in range(9000):
    x, y, l, a = r.random() * N, r.random() * N, r.uniform(7, 22), r.normal(-1.57, .55); v = float(r.normal(0, 1))
    for ox in (-N, 0, N):
        for oy in (-N, 0, N): cv2.line(g, (int((x + ox) * 8), int((y + oy) * 8)), (int((x + ox + np.cos(a) * l) * 8), int((y + oy + np.sin(a) * l) * 8)), v, 3, cv2.LINE_AA, 3)
save('grama', norm(blur(g, .7), 17) + big * 9 + grain * 3)
# cracked skin of the painted plates: an irregular net of fine lines, each cell a hair lighter or darker than the next
from scipy.spatial import cKDTree
def cells(seed, n, jit=.42):
    r = np.random.default_rng(seed); g = (np.arange(n) + .5) / n; P = np.array([(a + r.uniform(-jit, jit) / n, b + r.uniform(-jit, jit) / n) for a in g for b in g]) % 1
    wx, wy = noise(seed + 5, 1.6, 2, 60) * .0035, noise(seed + 6, 1.6, 2, 60) * .0035
    d, i = cKDTree(P, boxsize=1).query(np.stack([(xx + wx) % 1, (yy + wy) % 1], -1).reshape(-1, 2), k=2); d = d.reshape(N, N, 2) * N; return d[..., 1] - d[..., 0], i.reshape(N, N, 2)[..., 0], r.standard_normal(n * n)
e, i, tone = cells(91, 30); fade = np.clip(.62 + .5 * noise(93, 1.6, 1, 12), .12, 1)
crack = np.clip(1 - e / 2.2, 0, 1); crack = blur(crack.astype(np.float32), .6)
save('craquele', (-crack * 40 + np.roll(crack, (2, 2), (0, 1)) * 22) * fade + tone[i] * 3.2 + norm(noise(94, .5, 40, 400), 5) - np.where(noise(95, .3, 60, 300) > 2.5, 26, 0))
save('mancha', norm(noise(97, 1.5, 3, 40), 30))

