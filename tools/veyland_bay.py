"""Carve the capital's bay on the west coast and shorten the southern coastal range.

Usage: python3 veyland_bay.py SRCDIR OUTDIR   (SRCDIR = physical draft 8, from veyland_ice.py)
The bay sits where the river leaves the gap between the two coastal ranges. The southern coastal
range loses its northern end, so the valley behind the port opens up; the new end tapers to hills.
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
land = np.asarray(Image.open(f'{SRC}/land.png')).copy()
vec = json.load(open(f'{SRC}/vec.json'))
H, W = land.shape


def hash2(x, y, s=0):
    h = np.sin(x * 127.1 + y * 311.7 + s * 74.7) * 43758.5453
    return h - np.floor(h)


def vnoise(x, y, s=0):
    xi, yi = np.floor(x), np.floor(y)
    xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    a, b = hash2(xi, yi, s), hash2(xi + 1, yi, s)
    c, d = hash2(xi, yi + 1, s), hash2(xi + 1, yi + 1, s)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v


def fbm(x, y, s=0, oct=5):
    t, amp, f, n = 0., .5, 1., 0.
    for _ in range(oct):
        t += amp * vnoise(x * f, y * f, s); n += amp; amp *= .5; f *= 2
    return t / n


# ---------- the bay: a basin set back from the coast, opening to the sea through a narrow mouth ----------
BC, RX, RY = (372, 752), 50, 44
Y, X = np.mgrid[0:H, 0:W].astype(float)
e = ((X - BC[0]) / RX) ** 2 + ((Y - BC[1]) / RY) ** 2
rough = (fbm(X / 30, Y / 30, 5) - .5) * .9 + (fbm(X / 9, Y / 9, 11, 3) - .5) * .35   # rough shores like the Land tool
mouth = (X > 270) & (X < BC[0]) & (np.abs(Y - BC[1] + 4) < 13 + rough * 14)    # about 50 km wide
bay = ((e < 1 + rough) & (X < BC[0] + RX + 20) & (np.abs(Y - BC[1]) < RY + 25)) | mouth
lab, _ = ndi.label(bay)
bay = np.isin(lab, np.unique(lab[BC[1] - 5:BC[1] + 5, BC[0] - 5:BC[0] + 5]))   # one connected bay
land[bay] = 0
# tidy: tiny specks of land or water left behind go to what surrounds them
for val, other in ((1, 0), (0, 1)):
    l2, n = ndi.label(land == val if val else land == 0)
    sizes = ndi.sum(np.ones_like(land), l2, range(1, n + 1))
    small = np.isin(l2, np.where(sizes < 60)[0] + 1)
    land[small] = other
Image.fromarray(land).save(f'{OUT}/land.png')
Image.open(f'{SRC}/paint.png').save(f'{OUT}/paint.png')

# ---------- stamps: nothing in the bay; the southern coastal range now starts further south ----------
HILL = {'grayMountain': 'greenHills', 'greenMountain': 'greenHills', 'brownMountain': 'brownHills',
        'snowyMountain': 'snowyHills'}
MOUNT = set(HILL) | {'greenHills', 'brownHills', 'snowyHills', 'cliffs'}
CUT_Y0, CUT_Y1, TAPER = 730, 880, 915        # mountains from y 730 to 880 go; up to 915 they become hills
out, cut, tapered = [], 0, 0
for s in vec['stamps']:
    x, y = int(min(W - 1, max(0, s['x']))), int(min(H - 1, max(0, s['y'])))
    if land[y, x] == 0:
        continue
    if s['kind'] in MOUNT and 380 < s['x'] < 560:
        if CUT_Y0 < s['y'] < CUT_Y1:
            cut += 1; continue
        if CUT_Y1 <= s['y'] < TAPER and s['kind'] in HILL:
            s = dict(s, kind=HILL[s['kind']], size=round(s['size'] * .8)); tapered += 1
    out.append(s)
vec['stamps'] = out
json.dump(vec, open(f'{OUT}/vec.json', 'w'))
print('bay px', int(bay.sum()), 'mountains cut', cut, 'tapered', tapered)
