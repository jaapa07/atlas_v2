"""Solara, the guardian of the lighthouse: her sister Luna's painting in the colours of fire, with suns where the moons were (run: python tools/solara.py).

Writes assets/plates/figura/solara.webp and its entry in figuras.json; her face comes from the same marks as Luna's (tools/rostos.json).
"""
from efeitos import *

FIG = f'{ROOT}/assets/plates/figura'
k = 2                                                                      # pixels per drawing unit, as the other figures


def layer(w, h, draw):
    """A painted piece with its exact transparency, from the same picture over black and over white."""
    Q.tela(w, h)
    A.W, A.H, A.xx, A.yy = L.W, L.H, L.xx, L.yy
    res = []
    for bg in (0, 255):
        img = np.full((L.H, L.W, 3), bg, np.float32)
        draw(F(img, k * SS, (0, 0), True))
        res.append(np.clip(img, 0, 255))
    a = np.clip(1 - (res[1] - res[0]).mean(2) / 255, 0, 1)
    return (res[0] / np.maximum(a, .004)[..., None])[..., ::-1], a          # the kit paints in RGB, the files are BGR


SS = 2


def rays(cx, cy, r0, r1, r2, n, turn=0., bend=.1):
    """The outline of a ring of flames: long and short ones in turn, each a little bent."""
    q = []
    for i in range(n):
        a, r, s = turn + i * 2 * np.pi / n, r1 if i % 2 == 0 else r2, np.pi / n
        q += [(cx + np.cos(a - s) * r0, cy + np.sin(a - s) * r0), (cx + np.cos(a - s * .42) * (r0 + (r - r0) * .42), cy + np.sin(a - s * .42) * (r0 + (r - r0) * .42)),
              (cx + np.cos(a + bend) * r, cy + np.sin(a + bend) * r), (cx + np.cos(a + s * .5) * (r0 + (r - r0) * .36), cy + np.sin(a + s * .5) * (r0 + (r - r0) * .36))]
    return q


def suns(t):
    x, y = 114, 47                                                         # over the wing, where the crescent was
    t.sh(rays(x, y, 26, 46.5, 37, 16, .06), '#b3641a', 3, 2.2).sh(rays(x, y, 24, 43, 34, 16, .06), '#f6b13a', 4, .6, force=1.5)
    t.sh(rays(x, y, 22, 34, 29, 16, .2, .16), '#ee6a2a', 5, .8)
    t.el(x, y, 25, 25, '#a8551a', 3, 1.4).el(x, y, 23.6, 23.6, '#ffc64a', 4, .8, force=1.6)
    v = np.linspace(0, 2 * np.pi, 40)
    t.ln(np.stack([x + np.cos(v) * 18.6, y + np.sin(v) * 18.6], 1), 1.6, '#d98a26', 3, .5, True)
    a = np.linspace(-.4, 5.2, 46)
    t.ln(np.stack([x + np.cos(a) * (14.4 - a * 2.1), y + np.sin(a) * (14.4 - a * 2.1)], 1), 2.6, '#c8691c', 4, .7, True)
    for i in range(8):
        t.el(x + np.cos(i * np.pi / 4 + .4) * 18.6, y + np.sin(i * np.pi / 4 + .4) * 18.6, 1.7, 1.7, '#fff0b4', 3, .6)
    for x, y, r, n in ((118, 107.6, 15.2, 12), (103, 200, 10.2, 10)):      # on the wings
        t.sh(rays(x, y, r, r * 1.55, r * 1.3, n, .2), '#b8661c', 3, 1.1).sh(rays(x, y, r * .96, r * 1.42, r * 1.2, n, .2), '#ffd35c', 4, .4, force=1.4)
        t.el(x, y, r, r, '#c2701e', 3, .9).el(x, y, r * .9, r * .9, '#ffb93c', 4, .5, force=1.5).el(x, y, r * .56, r * .56, '#ee6a2a', 5, .7).el(x, y, r * .28, r * .28, '#ffe9a0', 3, .5)


def fire(im):
    """Teal to vermilion and amber, white down to honey, blue stones to ruby; gold stays gold."""
    bgr = im[..., :3].astype(np.float32) / 255
    h, s, v = cv2.split(cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV))
    step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    to = lambda hue, sat, val: cv2.cvtColor(cv2.merge([np.broadcast_to(hue, h.shape).astype(np.float32), np.clip(sat, 0, 1).astype(np.float32), np.clip(val, 0, 1).astype(np.float32)]), cv2.COLOR_HSV2BGR)
    cool = step(62, 100, h) * (1 - step(206, 220, h)) * step(.02, .08, s)  # everything on the green and blue side, the pale ends of the feathers too
    blue = step(206, 220, h) * (1 - step(262, 276, h)) * step(.12, .3, s)
    plain = (1 - cool) * (1 - blue) * (1 - step(.14, .30, s))
    deep = step(.10, .42, s)                                               # how much colour the feather had
    flame = to(6 + 25 * step(.34, .97, v) + 3 * (1 - deep), (.68 + .30 * deep) * (1.08 - .18 * step(.78, 1, v)), .10 + v * (.93 + .05 * (1 - deep)))
    ruby = to(np.float32(352), s * 1.25 + .1, v)
    honey = bgr * np.float32([.76, .92, 1.0]) * (1 - .10 * (1 - v))[..., None]
    gold = to(np.minimum(h, 44), np.clip(s * 1.08, 0, 1), v)
    rest = np.clip(1 - cool - blue - plain, 0, 1)
    out = gold * rest[..., None] + flame * cool[..., None] + ruby * blue[..., None] + honey * plain[..., None]
    return np.concatenate([np.clip(out * 255, 0, 255), im[..., 3:].astype(np.float32)], 2)


if __name__ == '__main__':
    im = cv2.imread(f'{FIG}/luna.webp', cv2.IMREAD_UNCHANGED)
    H, W = im.shape[:2]
    gone = np.zeros((H, W), np.uint8)                                      # the crescent and the star beside it
    cv2.fillPoly(gone, [np.int32(np.float32([(60, 0), (131, 0), (131, 45), (156, 60), (156, 80), (140, 86.2), (128, 88), (112, 88.4), (98, 84.6), (86, 83.4), (66, 82)]) * k)], 255)
    out = fire(im)
    out[..., 3] *= 1 - cv2.GaussianBlur(gone, (0, 0), 1) / 255.
    c, a = layer(W * SS, H * SS, suns)
    c = cv2.resize((c * a[..., None]).astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)
    a = cv2.resize(a.astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)[..., None]
    b = out[..., 3:] / 255
    al = a + b * (1 - a)
    rgb = (c + out[..., :3] * b * (1 - a)) / np.maximum(al, .004)
    cv2.imwrite(f'{FIG}/solara.webp', np.clip(np.concatenate([rgb, al * 255], 2), 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 92])
    f = f'{FIG}/figuras.json'
    d = json.load(open(f))
    d['solara'] = dict(d['luna'])
    json.dump(d, open(f, 'w'), indent=1, sort_keys=True)
    print(W, H)
