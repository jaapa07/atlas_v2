"""Small living things and whatever drifts in the air (pigeons, gulls, butterflies, smoke, pages, leaves), painted by tools/moveis.py.

Same units as the furniture: 100 = 1 world unit, y grows downwards and the origin is the foot (or the joint) of the piece, in the
middle of the bottom edge. They are painted at a higher density because they are tiny on the screen.
"""
from moveis import *

R = {}                                                                     # id -> (width, height, lies on the floor, recipe, pixels per unit)
KB = 3.6


def mv(name, w, h, flat=False, k=KB):
    def put(f):
        R[name] = (w, h, flat, f, k)
        return f
    return put


BIRDS = {  # body, light, dark, wing, bars of the wing, head, neck, second neck, beak, feet
    'pombo_cinza': ('#a9b2c2', '#cfd6e1', '#7b869a', '#8e99ad', '#4d566a', '#8893a8', '#5fae96', '#9a78b8', '#e6a65a', '#dd6a55'),
    'pombo_castanho': ('#cbb294', '#ead9c2', '#97795a', '#b08f6c', '#6d4f36', '#b89a78', '#8fbf9e', '#c98f9e', '#e6a65a', '#dd6a55'),
    'pombo_branco': ('#f1ebdf', '#ffffff', '#c3b9a8', '#d9d1c2', '#a3947f', '#fbf7ee', '#a8d2bd', '#e5b9c6', '#eeb06a', '#dd6a55'),
    'gaivota': ('#fbf8f0', '#ffffff', '#c9d1da', '#aebccb', '#3b4454', '#ffffff', '#fbf8f0', '#fbf8f0', '#f2b33d', '#f0a13a'),
}


def bird(kind):
    body, light, dark, wing, bars, head, neck, neck2, beak, feet = BIRDS[kind]
    gull = kind == 'gaivota'

    @mv(f'{kind}_corpo', 64, 40)
    def _(t):
        for x, s in ((-3, 1), (5, 2)):
            t.ln([(x, -12), (x + 1, -1.6)], 1.7, feet, s, 0.8, shadow=0.2)
            for d in (-3.4, 0.4, 3.6):
                t.ln([(x + 1, -1.8), (x + 1 + d, -0.6)], 1.2, feet, s, 0.5, shadow=0.1)
        for i, (a, c) in enumerate(((4, dark), (0, wing), (-4, dark if not gull else light))):  # tail
            t.sh([(-13, -20 + a * .4), (-29, -16 + a), (-30, -12.6 + a), (-13, -13 + a * .3)], c, i + 2, 1.5)
        t.sh([(-17, -16), (-10, -24.5), (2, -28.5), (13, -27), (18.5, -20), (16, -12.5), (6, -8), (-6, -8.6)], body, 4, 2.4, True, force=1.3)
        t.sh([(2, -12), (10, -20), (18, -20), (16, -12.4), (6, -8.2), (-6, -8.8)], light, 5, 0.9, True, shadow=0.18, edge=0.4)
        t.soft([(-12, -12), (4, -9), (12, -11), (2, -7)], dark, 0.35, 5)
        for x, y in ((9, -21), (12.4, -17.6), (8, -16.4), (12, -13.6)):
            t.ln([(x - 1.6, y), (x, y + 1.3), (x + 1.6, y)], 0.8, dark, 3, 0.2, shadow=0.05)

    @mv(f'{kind}_cabeca', 34, 34)
    def _(t):                                                                # origin: where the neck meets the body
        t.sh([(-7, 0), (-6, -9), (-1, -14.5), (6, -13), (7.4, -6), (7, 1), (0, 4)], neck, 3, 1.8, True)
        t.sh([(-5.4, -2), (-4, -7.6), (6.6, -6), (6.8, -1), (1, 1.6)], neck2, 4, 0.7, True, shadow=0.12, edge=0.5)
        t.sh([(-3.6, -13), (-1.4, -20), (5, -22.4), (10.6, -19.4), (11.4, -14), (6.6, -9.8), (0, -9.6)], head, 5, 1.8, True)
        t.soft([(0, -20), (6, -21.4), (9, -18), (3, -17)], '#ffffff', 0.4, 3)
        t.sh([(10, -17.6), (17.4 if gull else 15.8, -14.4), (16.4 if gull else 14.8, -13), (10, -13)], beak, 6, 1.3)
        t.ln([(10.6, -15), (15.6, -14)], 0.6, '#8a5a2a', 3, 0.2, shadow=0.05)
        t.el(6.8, -16.6, 2.2, 2.3, '#fff7e0' if not gull else '#f6c94a', 4, 0.6).el(7.2, -16.5, 1.25, 1.4, '#241712', 4, 0.4).el(7.6, -17.1, 0.5, 0.5, '#ffffff', 4, 0.1)

    @mv(f'{kind}_asa', 50, 26)
    def _(t):                                                                # origin: the shoulder, at the right end of the wing
        for i in range(5):                                                   # long feathers
            y = -10.6 + i * 1.9
            t.sh([(2, y - 3), (-16 - i * 2.2, y - 1.2 + i * .7), (-21 - i * 2, y + 1.4 + i * .8), (-14, y + 3.4)], bars if i in ((3, 4) if not gull else (2, 3, 4)) else wing, i + 2, 1.1, True, shadow=0.35)
        t.sh([(5, -10), (0, -17.4), (-9, -17), (-17, -11), (-9, -5.6), (1, -4.6)], wing, 6, 1.7, True, force=1.3)
        t.sh([(4, -10.6), (0, -16), (-6, -15.8), (-10, -12), (-4, -8.4)], tn(wing, 1.12), 7, 0.8, True, shadow=0.16)
        for k, (x, y) in enumerate(((-1, -12.4), (-5.4, -11), (-9.6, -9.4), (-2.6, -8.4), (-6.6, -7.2))):
            t.ln([(x - 2, y - .4), (x, y + 1.6), (x + 2, y - .4)], 0.8, dark, 3, 0.2, shadow=0.05)
        if not gull:
            t.ln([(-6.4, -6), (-14, -8.4)], 1.7, bars, 4, 0.4, shadow=0.1)


for kind in BIRDS:
    bird(kind)


@mv('ave_asa', 60, 26)
def _(t):                                                                    # a gull seen far away: one wing, the shoulder at the left end
    t.sh([(-28, -9), (-12, -20), (6, -21), (28, -9), (10, -14), (-10, -9), (-26, -5)], '#f7f4ec', 4, 1.6, True)
    t.sh([(8, -19.6), (28, -9), (12, -14.6)], '#4a5468', 5, 0.8, True, shadow=0.1)
    t.sh([(-26, -7), (-10, -15), (6, -17), (10, -14.4), (-10, -9)], '#c4cfdb', 6, 0.5, True, shadow=0.1)


@mv('ave_corpo', 40, 16)
def _(t):
    t.sh([(-17, -6), (-6, -11), (8, -11.4), (15, -8), (18, -6.4), (12, -4.4), (-4, -3.6), (-17, -3)], '#fffdf6', 4, 1.6, True)
    t.sh([(14, -8.4), (19.4, -6.2), (14, -5)], '#f2b33d', 5, 0.8)
    t.el(10.6, -8.6, 0.9, 0.9, '#2a1c14', 4, 0.2)


FLIES = {'amarela': ('#ffd84f', '#f39a2c', '#7a3f16', '#fff3b8'), 'creme': ('#fff4da', '#f0c98a', '#8a5a34', '#ffffff'), 'laranja': ('#f98f3c', '#d8482c', '#4a1f18', '#ffe08a'),
         'rosa': ('#f7a3cc', '#d85a9e', '#6a2450', '#ffe3f1'), 'azul': ('#7cc8f5', '#3a86d6', '#1f3566', '#e2f5ff')}


def fly(kind):
    a, b, rim, dot = FLIES[kind]

    @mv(f'borboleta_{kind}', 30, 34)
    def _(t):                                                                # the right side, the joint in the middle of the left edge
        X, Y = -13, -17
        P_ = lambda pts: [(X + x, Y + y) for x, y in pts]
        t.sh(P_([(0, 1), (9, 2), (15, 8), (13, 15), (7, 15), (2, 8)]), rim, 3, 1.4, True).sh(P_([(1.4, 2.4), (8.6, 3.4), (13, 8.4), (11.4, 13), (7.6, 13), (3, 7.4)]), b, 4, 0.7, True, shadow=0.15)
        t.sh(P_([(0, 0), (6, -11), (18, -16), (25, -12), (23, -3), (12, 3)]), rim, 5, 1.8, True).sh(P_([(1.6, -0.8), (7, -9.6), (17.6, -13.6), (22.4, -11), (20.6, -4), (11.6, 1)]), a, 6, 0.8, True, shadow=0.15, force=1.3)
        t.sh(P_([(2, -1.4), (7, -8), (12, -8), (12, -2), (8, 0)]), b, 5, 0.4, True, shadow=0.08, edge=0.3)
        for e in ((20, -11), (18, -7), (19, -14)):
            t.ln(P_([(4, -2), e]), 0.7, rim, 3, 0.2, shadow=0.04)
        for x, y, r in ((20.6, -8.8, 1.5), (18.4, -4.4, 1.2), (10.8, 9.6, 1.6)):
            t.el(X + x, Y + y, r, r, dot, 4, 0.4)


for kind in FLIES:
    fly(kind)


@mv('borboleta_corpo', 14, 34)
def _(t):
    for s in (-1, 1):
        t.ln([(s * .6, -25), (s * 2.4, -30), (s * 4.4, -32)], 0.8, '#3a2418', 3, 0.3, True, shadow=0.1)
        t.el(s * 4.6, -32, 0.9, 0.9, '#3a2418', 3, 0.3)
    t.sh([(-1.7, -24), (0, -26.4), (1.7, -24), (2, -16), (1, -5), (0, -2), (-1, -5), (-2, -16)], '#5a3a26', 4, 1.2, True)
    for y in (-19, -15, -11):
        t.ln([(-1.7, y), (1.7, y)], 0.8, '#8a6238', 3, 0.2, shadow=0.05)


@mv('fumaca', 80, 64, k=2.6)
def _(t):                                                                    # a curl of smoke
    t.blobs([(-16, -26, 17), (4, -34, 20), (20, -24, 14), (0, -20, 16)], '#d9d2c6', 3, 3)
    t.blobs([(-15, -27, 14.4), (4, -35, 17.4), (19, -25, 11.6), (0, -21, 14)], '#fffaf0', 5, 1.6)
    a = np.linspace(0, 4.4, 26)
    t.ln(np.stack([5 + np.cos(a + 2.2) * (11 - a * 2), -35 + np.sin(a + 2.2) * (10 - a * 1.8)], 1), 1.6, '#cfc6b6', 3, 0.5, shadow=0.12)
    a = np.linspace(0, 3.6, 20)
    t.ln(np.stack([-16 - np.cos(a) * (8 - a * 1.7), -26 + np.sin(a) * (7 - a * 1.4)], 1), 1.4, '#cfc6b6', 3, 0.5, shadow=0.12)


@mv('vela', 100, 150, k=2.2)
def _(t):                                                                    # a candlestick; its flame is a piece of its own
    t.el(0, -7, 30, 7.6, '#8a5f22', 3, 4).el(0, -10, 28, 6.6, '#d9a441', 4, 2.4).el(-3, -11.4, 20, 3.6, '#f3cd74', 5, 0.6)
    t.ln(np.stack([33 + np.cos(np.linspace(-2.2, 2.2, 18)) * 8, -12 + np.sin(np.linspace(-2.2, 2.2, 18)) * 7], 1), 3, '#c08a32', 4, 1.6)
    t.sh([(-4, -12), (-7, -26), (-3.6, -38), (3.6, -38), (7, -26), (4, -12)], '#d09a3a', 5, 2.4, True).el(0, -26, 9, 3.4, '#f0c566', 5, 1.6)
    t.sh([(-19, -48), (19, -48), (13, -37), (-13, -37)], '#d9a441', 6, 2.8).el(0, -48, 19, 4, '#f3cd74', 5, 1)
    t.rc(-11, -122, 11, -46, '#f3e3c0', 7, 3, 3.2)
    t.sh([(4, -121), (11, -121), (11, -46), (5, -46)], '#dcc49a', 5, 0.4, shadow=0.06, edge=0.2)
    for x, a, b in ((-9.6, -122, -88), (-2.6, -122, -104), (6.6, -122, -76)):
        t.sh([(x - 3.2, a), (x + 3.4, a), (x + 2.8, b), (x, b + 4), (x - 2.4, b)], '#fffaee', 4, 1.4, True)
    t.el(0, -122, 11, 3.4, '#fffaee', 5, 1).el(0, -122, 6, 1.7, '#ffdf9a', 5, 0.3)
    t.ln([(0, -121), (0.6, -130)], 2, '#3a2418', 2, 0.5)


# ------------------------------------------------------------------ in the air (tinted by the game, so nearly white)

@mv('ar_folha', 44, 26, True, 3)
def _(t):
    a = np.linspace(0, np.pi, 18)
    q = np.concatenate([np.stack([-20 + 38 * a / np.pi, -10.4 * np.sin(a) ** .8], 1), np.stack([18 - 38 * a / np.pi, 9.4 * np.sin(a) ** .8], 1)])
    t.ln([(17, 0), (21.6, 1)], 1.8, '#9a9a9a', 3, 0.6)
    t.sh(q, '#ececec', 4, 1.8, force=1.4)
    t.sh(np.concatenate([np.stack([-20 + 38 * a / np.pi, -10 * np.sin(a) ** .8], 1), [(18, 0), (-20, 0)]]), '#ffffff', 5, 0.3, shadow=0.04, edge=0.2)
    t.ln([(-19, 0), (18, 0)], 1.1, '#a8a8a8', 3, 0.3, shadow=0.1)
    for x in (-12, -5, 2, 9):
        for s in (-1, 1):
            t.ln([(x + 5, 0), (x - 1, s * 6.2)], 0.7, '#b8b8b8', 3, 0.2, shadow=0.05)


@mv('ar_petala', 32, 24, True, 3)
def _(t):
    t.sh([(-14, 0), (-6, -8), (6, -9.4), (13, -5), (11, 0), (13, 5), (5, 9), (-7, 7.6)], '#f2f2f2', 4, 1.6, True, force=1.3)
    t.sh([(-13, 0), (-4, -5), (9, -5), (9, 0), (-2, 2)], '#ffffff', 5, 0.3, True, shadow=0.04, edge=0.2)
    for y in (-4, 0, 4):
        t.ln([(-10, y * .3), (4, y)], 0.7, '#cfcfcf', 3, 0.2, shadow=0.04)


@mv('ar_pagina', 56, 66, True, 3)
def _(t):                                                                    # a loose page of the archive
    t.sh([(-22, -28), (14, -29), (23, -20), (22, 27), (-23, 28)], '#ffffff', 4, 2, force=1.5)
    t.sh([(14, -29), (15, -19.6), (23, -20)], '#dedede', 5, 1.2)
    t.sh([(-17, -23), (-4, -23), (-4, -11), (-17, -11)], '#c9c9c9', 4, 0.6, shadow=0.1)
    t.star(-10.5, -17, 4.6, '#8f8f8f', 3, 8, 0.5, 0.4)
    for j, y in enumerate((-22, -17.6, -13.2)):
        t.ln([(0, y), (11 - j, y)], 1.3, '#9f9f9f', 3, 0.2, shadow=0.04)
    for j in range(7):
        t.ln([(-17, -5 + j * 4.5), (16 - (j * 7) % 9, -5 + j * 4.5)], 1.3, '#a9a9a9', 3, 0.2, shadow=0.04)


@mv('ar_floco', 24, 24, True, 3)
def _(t):                                                                    # snow: a little star punched out of paper
    for k in range(6):
        a = k * np.pi / 3
        c, s = np.cos(a), np.sin(a)
        t.ln([(0, 0), (c * 9.4, s * 9.4)], 2.4, '#ffffff', 3, 0.6, shadow=0.1)
        for d in (-.6, .6):
            t.ln([(c * 5.4, s * 5.4), (c * 5.4 + np.cos(a + d) * 3.4, s * 5.4 + np.sin(a + d) * 3.4)], 1.8, '#ffffff', 3, 0.4, shadow=0.08)
    t.el(0, 0, 3, 3, '#ffffff', 4, 0.6)
