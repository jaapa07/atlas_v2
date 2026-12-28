"""Cuts the painted figures out of their sheets and doubles their resolution (run: python tools/figuras.py MODELS [id …], or --lascas [id …] to clean the outlines only).

MODELS is a folder with the Real-ESRGAN ncnn models (realesrgan-x4plus and realesrgan-x4plus-anime, from the project's releases); needs ncnn, opencv and scipy.
Each figure is enlarged four times and brought back to twice its size, so the line stays crisp on large screens and in the portraits.
The action sheet (leap) came with a useless cut-out, but its painting is whole over white paper: there the paper is removed instead.
Results: assets/plates/figura/<id>.webp and figuras.json with the size each one has in the game.
"""
import json
import os
import sys

import cv2
import numpy as np
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f'{ROOT}/assets/plates/figura'
SHEETS = {
    'tomo': 'idle blink jump land run0 run1 run2 run3 wind hit hurt victory',
    'npcA': 'odila gaspar tecla brochura capivara biscoita pipoca jabuti faisca castanho lume clepsidra dromo tique rabiola fole',
    'npcB': 'bri cortina ponto lantejoula coral saveiro faroleiro apito prata bitoca iglu gelinha quartzo folio vazia luna',
    'party': 'tomo ferrolho fennec andorinha veu pinca turfa prisma rosinha',
    'leap': 'tomo-act ferrolho-act fennec-act andorinha-act veu-act pinca-act turfa-act prisma-act rosinha-act',
    'boss': 'traca_rainha guardiao colosso maestro mascara_dupla leviata locomotiva regente encadernador',
    'cast': 'traca_rainha-act guardiao-act colosso-act maestro-act mascara_dupla-act leviata-act locomotiva-act regente-act encadernador-act',
}
HOLES = {  # white paper seen through the figures of the action sheet: points inside each cell
    'tomo-act': [(108, 149), (242, 330), (222, 337)], 'ferrolho-act': [(271, 170), (303, 173)], 'fennec-act': [(163, 156), (209, 235), (330, 273)], 'andorinha-act': [(144, 212)],
    'pinca-act': [(331, 91), (306, 125), (315, 144), (330, 166)], 'prisma-act': [(75, 176), (345, 189)], 'rosinha-act': [(163, 59), (199, 57)], 'turfa-act': [(366, 342)],
}


# Shreds of paper that stayed on the outline: how light (t) and how grey (s) they are, only inside `em`, never inside `fora`; furo: points of closed holes. In drawing units.
LASCAS = {
    'pinca-act': dict(t=196, s=62, fora=[(196, 146, 316, 262), (150, 225, 270, 300), (150, 44, 284, 92)], furo=[(102, 142), (108, 150), (312, 148), (288, 78), (104, 136)]),
    'fennec-act': dict(t=200, s=52, em=[(250, 50, 276, 75), (112, 284, 126, 300), (170, 198, 192, 214), (190, 152, 218, 176), (328, 206, 352, 222)], furo=[(202, 162), (340, 214), (205, 166), (180, 209)]),
}


def shreds(im, spec):
    a, c = im[..., 3].astype(np.float32), im[..., :3].astype(np.float32)
    H, W = a.shape
    lo, hi = c.min(2), c.max(2)
    pale = (cv2.GaussianBlur(lo, (0, 0), 1) > spec.get('t', 200)) & (cv2.GaussianBlur(hi - lo, (0, 0), 1) < spec.get('s', 58))
    where = np.full((H, W), 'em' not in spec)
    for boxes, v in ((spec.get('em', []), True), (spec.get('fora', []), False)):
        for x0, y0, x1, y1 in boxes:
            where[int(y0 * 2):int(y1 * 2), int(x0 * 2):int(x1 * 2)] = v
    ok = np.pad(pale & where, 1).astype(np.uint8)
    g = np.pad(a < 128, 1, constant_values=True).astype(np.uint8)
    for x, y in spec.get('furo', []):
        w = slice(int(y * 2) - 2, int(y * 2) + 5), slice(int(x * 2) - 2, int(x * 2) + 5)
        g[w] |= ok[w]
    while True:                                                              # from the outside inwards, through the paper
        h = g | (cv2.dilate(g, np.ones((3, 3), np.uint8)) & ok)
        if (h == g).all():
            break
        g = h
    gone = (g > 0)[1:-1, 1:-1] & (a >= 128)
    m = cv2.dilate(gone.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))).astype(np.float32)
    im = im.copy()
    im[..., 3] = (a * np.clip(1 - cv2.GaussianBlur(m, (0, 0), 1.0) * 1.35, 0, 1)).round()
    return im


def cuts(n, length, count):
    a = [0]
    for i in range(1, n):
        c = round(length * i / n)
        r = range(int(c - length // n * .19), int(c + length / n * .19))
        a.append(min(r, key=lambda j: count[j] + abs(j - c) * .08))
    return a + [length]


def cells(ink, n):
    """The cells of a sheet, cut where there is least paint."""
    cols = 3 if n == 9 else 4
    rows = n // cols
    ys = cuts(rows, ink.shape[0], ink.sum(1))
    for r in range(rows):
        band = ink[ys[r]:ys[r + 1]]
        xs = cuts(cols, ink.shape[1], band.sum(0))
        for c in range(cols):
            yield xs[c], ys[r], xs[c + 1], ys[r + 1]


NETS = {}


def sr(im, model, threads=4):
    """Four times larger, in overlapping tiles."""
    import ncnn
    if model not in NETS:
        net = ncnn.Net()
        net.opt.num_threads = threads
        net.load_param(f'{sys.argv[1]}/{model}.param')
        net.load_model(f'{sys.argv[1]}/{model}.bin')
        NETS[model] = net
    H, W = im.shape[:2]
    T, P = 160, 12
    src = im[..., ::-1].astype(np.float32) / 255
    out = np.zeros((H * 4, W * 4, 3), np.float32)
    for y in range(0, H, T):
        for x in range(0, W, T):
            y0, y1, x0, x1 = max(0, y - P), min(H, y + T + P), max(0, x - P), min(W, x + T + P)
            ex = NETS[model].create_extractor()
            t = np.ascontiguousarray(src[y0:y1, x0:x1].transpose(2, 0, 1))  # kept alive: the net reads it in place
            ex.input('data', ncnn.Mat(t))
            _, o = ex.extract('output')
            o = np.array(o).transpose(1, 2, 0)
            h, w = min(T, H - y), min(T, W - x)
            out[y * 4:(y + h) * 4, x * 4:(x + w) * 4] = o[(y - y0) * 4:(y - y0 + h) * 4, (x - x0) * 4:(x - x0 + w) * 4]
    return (out.clip(0, 1) * 255)[..., ::-1]


def bleed(c, solid):
    """Every pixel that is not solid takes the colour of the nearest solid one."""
    i = ndimage.distance_transform_edt(~solid, return_distances=False, return_indices=True)
    return c[i[0], i[1]]


def whiteness(im, blur):
    """How far each pixel is from white paper, and how yellow it is (cream feathers are, the paper is not)."""
    d = cv2.GaussianBlur((255 - im[..., :3].min(2)).astype(np.float32), (0, 0), blur)
    y = cv2.GaussianBlur(im[..., 2].astype(np.float32) - im[..., 0].astype(np.float32), (0, 0), blur)
    return d, y


def paper(cell, name):
    """The white paper of a cell of the action sheet: what is joined to its border, and the holes."""
    d, _ = whiteness(cell, .8)
    _, lab, _, _ = cv2.connectedComponentsWithStats((d < 26).astype(np.uint8), connectivity=4)
    keep = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    for x, y in HOLES.get(name, []):
        near = lab[max(0, y - 5):y + 6, max(0, x - 5):x + 6]
        keep |= set(np.unique(near)) - {0}
    return np.isin(lab, list(keep))


def figure(im, name, white=None):
    if white is not None:
        big = sr(im[..., :3], 'realesrgan-x4plus')
        d, yel = whiteness(big, 1.6)
        seed = cv2.resize(cv2.erode(white.astype(np.uint8), np.ones((3, 3))), None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST) > 0
        _, lab, _, _ = cv2.connectedComponentsWithStats((d < 27).astype(np.uint8), connectivity=4)
        m = np.isin(lab, list(set(np.unique(lab[seed])) - {0}))
        if name != 'veu-act':                                                # shreds of paper left on the outline
            soft = ((d < 62) & (yel < 31)).astype(np.uint8)
            g = m.astype(np.uint8)
            for _ in range(20):
                g = np.maximum(g, cv2.dilate(g, np.ones((3, 3), np.uint8)) & soft)
            m = g > 0
        inside = ndimage.distance_transform_edt(~m)
        a = np.clip((inside - 2.2) / 2.4, 0, 1) * 255
        c = bleed(big, inside > 7)
        k = np.clip((inside - 5) / 4, 0, 1)[..., None]
        c = c * (1 - k) + big * k
    else:
        al = im[..., 3].astype(np.float32)
        c = sr(bleed(im[..., :3], al > 225), 'realesrgan-x4plus')
        a = sr(np.repeat(np.clip((al - 24) / (244 - 24), 0, 1)[..., None] * 255, 3, 2), 'realesrgan-x4plus-anime').mean(2)
        a = np.clip((a - 40) / 175, 0, 1) * 255
        c = bleed(c, a > 200)
    half = lambda v: cv2.resize(v, (v.shape[1] // 2, v.shape[0] // 2), interpolation=cv2.INTER_AREA)
    return np.dstack([half(c.astype(np.float32)), half(a.astype(np.float32))]).clip(0, 255).round().astype(np.uint8)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    db_path = f'{OUT}/figuras.json'
    if sys.argv[1] == '--lascas':                                            # only the shreds, on figures that are ready
        for name in sys.argv[2:] or LASCAS:
            cv2.imwrite(f'{OUT}/{name}.webp', shreds(cv2.imread(f'{OUT}/{name}.webp', cv2.IMREAD_UNCHANGED), LASCAS[name]), [cv2.IMWRITE_WEBP_QUALITY, 92])
        sys.exit()
    only = sys.argv[2:]
    for sheet, line in SHEETS.items():
        ids = line.split()
        if only and sheet not in only and not any(i in only for i in ids):
            continue
        im = cv2.imread(f'{ROOT}/assets/plates/{sheet}.webp', cv2.IMREAD_UNCHANGED)
        action = sheet == 'leap'
        boxes = [(c * 418 + 3, r * 418 + 3, min(1254, c * 418 + 415), min(1254, r * 418 + 415)) for r in range(3) for c in range(3)] if action else cells((im[..., 3] > 45).astype(np.int64), len(ids))
        for name, (x0, y0, x1, y1) in zip(ids, boxes):
            if only and name not in only and sheet not in only:
                continue
            cell = im[y0:y1, x0:x1]
            white = paper(cell, name) if action else None
            ink = cv2.morphologyEx((~white).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0 if action else cell[..., 3] > 20
            ys, xs = np.where(ink.any(1))[0], np.where(ink.any(0))[0]
            bx = max(0, xs[0] - 1), max(0, ys[0] - 1), min(x1 - x0, xs[-1] + 2), min(y1 - y0, ys[-1] + 2)
            P = 8
            pad = lambda v, fill: cv2.copyMakeBorder(v[bx[1]:bx[3], bx[0]:bx[2]], P, P, P, P, cv2.BORDER_CONSTANT, value=fill)
            r = figure(pad(cell, (255, 255, 255, 0)), name, pad(white.astype(np.uint8), 1) > 0 if action else None)[P * 2:-P * 2, P * 2:-P * 2]
            r = shreds(r, LASCAS[name]) if name in LASCAS else r
            cv2.imwrite(f'{OUT}/{name}.webp', r, [cv2.IMWRITE_WEBP_QUALITY, 90])
            db = json.load(open(db_path)) if os.path.exists(db_path) else {}
            db[name] = dict(w=int(bx[2] - bx[0]), h=int(bx[3] - bx[1]))
            json.dump(db, open(db_path, 'w'), indent=1, sort_keys=True)
            print(name, r.shape, flush=True)
