"""Paints the pieces the menus are bound with: assets/plates/ui/*.webp (run: python tools/moldura.py [names]).

`capa` is the leather of the Atlas as a frame cut in nine (60 px corners, sides that repeat every 280 px), `cantos` its four brass corners
(160 px each), `fita_*` printed sticky tape, `pino` a pushpin and `rosa` the compass of the maps.
"""
from palco import *

OUT = f'{ROOT}/assets/plates/ui'


def cut(name, img, a, x0, y0, x1, y1, q=86):
    out = np.dstack([np.clip(img, 0, 255)[..., ::-1], np.clip(a, 0, 1) * 255]).astype(np.uint8)[y0:y1, x0:x1]
    cv2.imwrite(f'{OUT}/{name}.webp', out, [cv2.IMWRITE_WEBP_QUALITY, q])
    return name, out.shape[:2]


def under(img, a, dx=3, dy=6, blur=5, k=0.5):
    """The shadow a cut-out drops on whatever is below it."""
    s = cv2.GaussianBlur(np.roll(a, (dy, dx), (0, 1)), (0, 0), blur) * k
    t = np.clip(a + s * (1 - a), 0, 1)
    img = (img * a[..., None] + rgb('#24101c') * (s * (1 - a))[..., None]) / np.maximum(t, 1e-4)[..., None]
    return img, t


def capa_ui():
    n, t = 400, 46
    a = rr(3, 3, n - 3, n - 3, 22)
    img = leather(a, 5)
    hole = rr(t, t, n - t, n - t, 6)
    d = cv2.distanceTransform((hole < 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    lit(img, np.exp(-((d - 5) / 3) ** 2) * 0.35 - np.exp(-d / 3) * 0.75)
    i, j = 25, n - 25
    for p, q in (((i, i), (j, i)), ((i, j), (j, j)), ((i, i), (i, j)), ((j, i), (j, j))):
        stitches(img, [p, q], '#f2c860', 5, 22, 13, 2)
    return cut('capa', img, a * (1 - hole), 0, 0, n, n)


def cantos():
    img, a = np.zeros((H, W, 3), np.float32) + rgb('#8a5a12'), np.zeros((H, W), np.float32)
    n = 340
    for x, y, sx, sy in ((6, 6, 1, 1), (n - 6, 6, -1, 1), (6, n - 6, 1, -1), (n - 6, n - 6, -1, -1)):
        corner_piece(img, x, y, sx, sy, 5)
        p = np.array([(x + sx * u, y + sy * v) for u, v in ((0, 0), (150, 0), (128, 30), (92, 40), (64, 64), (40, 92), (30, 128), (0, 150))], np.float32)
        m = np.zeros((H * 4, W * 4), np.uint8)[:n * 4, :n * 4]
        cv2.fillPoly(m, [np.round(p * 4).astype(np.int32)], 255, cv2.LINE_AA)
        a[:n, :n] = np.maximum(a[:n, :n], cv2.resize(m, (n, n), interpolation=cv2.INTER_AREA) / 255.0)
    return cut('cantos', *under(img, a), 0, 0, n, n)


def fita(name, col, seed):
    def f():
        img = np.zeros((H, W, 3), np.float32) + rgb(col)
        w, h, x, y = 200, 54, 120, 50
        zig = [(-w / 2 + (5 if i % 2 else 0), -h / 2 + i * h / 6) for i in range(7)]
        q = np.array(zig + [(-u, -v) for u, v in zig]) + [x, y]
        m = np.zeros((400, 960), np.uint8)
        cv2.fillPoly(m, [np.round(q * 4).astype(np.int32)], 255, cv2.LINE_AA)
        a = np.zeros((H, W), np.float32)
        a[:100, :240] = cv2.resize(m, (240, 100), interpolation=cv2.INTER_AREA) / 255.0
        shape(img, q, col, seed, 1.6, 0.3, 0.4)
        for i in range(8):
            disc(img, x - w / 2 + 16 + i * 24, y, 4.4, 4.4, '#fff6df', seed, 0.4, shadow=0, edge=0.1)
        return cut(name, *under(img, a * 0.96, 2, 4, 3, 0.35), 10, 14, 230, 90)
    return f


def pino():
    img, a = np.zeros((H, W, 3), np.float32) + rgb('#b3261f'), np.zeros((H, W), np.float32)
    x, y = 60, 56
    disc(img, x, y, 30, 30, '#7d1518', 3, 2)
    disc(img, x, y - 1, 27, 27, '#c8332a', 4, 1)
    disc(img, x, y - 4, 15, 15, '#7d1518', 5, 3)
    disc(img, x - 1, y - 7, 14, 14, '#ec5a48', 6, 1.2)
    disc(img, x - 6, y - 12, 4.5, 4, '#ffd3c4', 7, 0.6, shadow=0)
    a = np.clip(30.5 - np.hypot(L.xx - x, L.yy - y), 0, 1).astype(np.float32)
    return cut('pino', *under(img, a, 5, 10, 5, 0.55), 20, 16, 112, 112)


def rosa():
    img = np.zeros((H, W, 3), np.float32) + rgb('#5a3a10')
    x, y, R = 170, 170, 150
    compass(img, x, y, R)
    a = np.clip(R + .5 - np.hypot(L.xx - x, L.yy - y), 0, 1).astype(np.float32)
    return cut('rosa', *under(img, a, 3, 8, 6, 0.45), 8, 8, 336, 344)


PIECES = dict(capa=capa_ui, cantos=cantos, pino=pino, rosa=rosa, fita_ouro=fita('fita_ouro', '#e9bf55', 3), fita_mar=fita('fita_mar', '#3f9aa3', 4), fita_rubi=fita('fita_rubi', '#d9543f', 5))

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for n in sys.argv[1:] or PIECES:
        print(*PIECES[n]())
