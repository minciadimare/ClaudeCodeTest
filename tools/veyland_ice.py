"""Ice the land north of the Veyland glaciers (and the northern isles).

Usage: python3 veyland_ice.py SRCDIR OUTDIR   (SRCDIR = output of veyland_draft.py)
Paints glacier colour over every land pixel between the glacier's south edge and the
north coast, ices the small islands off the north coast, removes trees there and turns
mountains and hills into their snowy kinds.
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
land = np.asarray(Image.open(f'{SRC}/land.png'))
paint = np.asarray(Image.open(f'{SRC}/paint.png').convert('RGBA')).astype(float)
vec = json.load(open(f'{SRC}/vec.json'))
H, W = land.shape
ICE = np.array([236, 240, 246, 235], float)

# the glacier: the largest bright patch in the north
gl = (paint[..., 0] > 215) & (paint[..., 1] > 220) & (paint[..., 2] > 228) & (paint[..., 3] > 120)
gl[620:] = False
gl = ndi.gaussian_filter(gl.astype(float), 14) > .5
lab, n = ndi.label(gl)
gl = lab == (np.argmax(ndi.sum(gl, lab, range(1, n + 1))) + 1)
cols = np.nonzero(gl.any(0))[0]
x0, x1 = cols.min(), cols.max()
ex = np.arange(x0, x1 + 1)
ey = np.array([np.nonzero(gl[:, x])[0].max() for x in ex], float)
ey = ndi.gaussian_filter1d(ndi.median_filter(ey, 61), 12) - 10   # general south edge, a little inside the ice

# land above that edge, plus the northern isles
Y = np.arange(H)[:, None]
edge = np.full(W, -1.)
edge[x0:x1 + 1] = ey
north = (Y <= edge[None, :]) & (land == 1)
main_lab, _ = ndi.label(land > 0)
mainland = main_lab == np.argmax(np.bincount(main_lab.ravel())[1:]) + 1
isl_lab, m = ndi.label((land > 0) & ~mainland)
for i, (sy, sx) in enumerate(ndi.find_objects(isl_lab), 1):
    if (sy.start + sy.stop) / 2 < 230:
        north |= isl_lab == i
# rivers on the ice become ice (they now start at the glacier's edge as meltwater); lakes stay
water = land == 2
lakes = ndi.binary_dilation(ndi.binary_opening(water, iterations=6), iterations=7) & water
river_ice = water & ~lakes & (Y <= edge[None, :])
land = land.copy(); land[river_ice] = 1
north |= river_ice
m = ndi.gaussian_filter(north.astype(float), 3) * (land == 1)
m = np.maximum(m, north * 1.0)[..., None]
paint = paint * (1 - m) + ICE * m
Image.fromarray(paint.round().clip(0, 255).astype(np.uint8), 'RGBA').save(f'{OUT}/paint.png')
Image.fromarray(land).save(f'{OUT}/land.png')

SNOWY = {'greenMountain': 'snowyMountain', 'brownMountain': 'snowyMountain', 'grayMountain': 'snowyMountain',
         'greenHills': 'snowyHills', 'brownHills': 'snowyHills'}
KEEP = {'snowyMountain', 'snowyHills', 'volcano', 'eruptingVolcano', 'cliffs'}
out, dropped = [], 0
for s in vec['stamps']:
    x, y = int(min(W - 1, max(0, s['x']))), int(min(H - 1, max(0, s['y'])))
    if north[y, x]:
        if s['kind'] in SNOWY: s = dict(s, kind=SNOWY[s['kind']])
        elif s['kind'] not in KEEP: dropped += 1; continue
    out.append(s)
vec['stamps'] = out
json.dump(vec, open(f'{OUT}/vec.json', 'w'))
print('iced px', int(north.sum()), 'river px iced', int(river_ice.sum()), 'stamps dropped', dropped)
