"""Political overlay for the Veyland physical draft.

Reads the physical draft (land.png, paint.png, vec.json from tools/veyland_draft.py),
adds state borders as editable Atlas Desk lines plus state labels, and writes a new
map folder. Usage: python3 veyland_states.py PHYSDIR OUTDIR
"""
import json, math, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
land = np.asarray(Image.open(f'{SRC}/land.png'))
paint = np.asarray(Image.open(f'{SRC}/paint.png').convert('RGBA')).astype(int)
H, W = land.shape
vec = json.load(open(f'{SRC}/vec.json'))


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


def fbm(x, y, s=0, oct=4):
    t, amp, f, n = 0., .5, 1., 0.
    for _ in range(oct):
        t += amp * vnoise(x * f, y * f, s); n += amp; amp *= .5; f *= 2
    return t / n


# ---------- glacier frontier: the south edge of the painted glacier ----------
gl = (paint[..., 0] > 215) & (paint[..., 1] > 220) & (paint[..., 2] > 228) & (paint[..., 3] > 120)
gl[620:] = False
gl = ndi.gaussian_filter(gl.astype(float), 14) > .5
lab, n = ndi.label(gl)
gl = lab == (np.argmax(ndi.sum(gl, lab, range(1, n + 1))) + 1)
cols = np.nonzero(gl.any(0))[0]
GX0, GX1 = cols.min(), cols.max()
edge_x = np.arange(GX0, GX1 + 1, 10)
edge_y = np.array([np.nonzero(gl[:, x])[0].max() for x in edge_x], float)
edge_y = ndi.median_filter(edge_y, 7)
edge_y = ndi.gaussian_filter1d(edge_y, 2.5) + 8          # sit just outside the ice


def gedge(x):
    return float(np.interp(x, edge_x, edge_y))


frontier = [(GX0 + 5, 40)] + [(x, y) for x, y in zip(edge_x, edge_y)] + [(GX1 - 5, 40)]

# ---------- holy city-state of the Sun: a small enclave at the continent's centre ----------
HC = (1400, 950)
holy = []
for i in range(24):
    a = i / 24 * 2 * math.pi
    r = 42 * (1 + .18 * math.sin(3 * a + .7) + .08 * math.sin(5 * a))
    holy.append((HC[0] + math.cos(a) * r * 1.15, HC[1] + math.sin(a) * r * .9))
holy.append(holy[0])
H_TOP = min(holy, key=lambda p: abs(p[0] - 1392) + p[1] * .2 * 0 + (0 if p[1] < HC[1] else 1e9))
H_BOT = min(holy, key=lambda p: abs(p[0] - 1405) + (0 if p[1] > HC[1] else 1e9))

# ---------- borders (shared polylines between neighbours) ----------
K_L1 = [(1290, gedge(1290)), (1330, 450), (1362, 520), (1370, 600), (1375, 680), (1365, 750), (1345, 835), H_TOP]  # down the lake's midline
K_L2 = [H_BOT, (1395, 1060), (1410, 1150), (1385, 1212)]
L_P = [(1728, gedge(1728)), (1740, 400), (1726, 560), (1742, 700), (1722, 830), (1738, 930), (1745, 958)]
K_F = [(330, 1140), (430, 1150), (560, 1172), (700, 1200), (860, 1214), (935, 1222)]
K_D = [(935, 1222), (1010, 1226), (1160, 1215), (1310, 1200), (1385, 1212)]
L_D = [(1385, 1212), (1450, 1236), (1560, 1231), (1612, 1226)]
F_D = [(935, 1222), (905, 1340), (885, 1470), (870, 1600), (860, 1720)]
L_V = [(1612, 1226), (1592, 1110), (1615, 1000), (1745, 958)]
P_V = [(1745, 958), (1838, 990), (1885, 1075), (1872, 1140)]
P_S = [(1872, 1140), (2000, 1160), (2140, 1140), (2300, 1120), (2460, 1105), (2600, 1085), (2720, 1080)]
V_S = [(1872, 1140), (1850, 1242)]
V_D = [(1850, 1242), (1735, 1262), (1612, 1226)]
D_S = [(1850, 1242), (1895, 1380), (1925, 1520), (1945, 1720)]
BORDERS = [K_L1, K_L2, L_P, K_F, K_D, L_D, F_D, L_V, P_V, P_S, V_S, V_D, D_S]


def wiggle(pts, amp, seed, step=6):
    """resample and push along the normal by smooth noise; ends stay put"""
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0); k = max(1, int(L / step))
        out += [(x0 + (x1 - x0) * i / k, y0 + (y1 - y0) * i / k) for i in range(k)]
    out.append(pts[-1])
    P = np.array(out, float)
    if len(P) < 3: return P
    tang = np.gradient(P, axis=0); tang /= np.linalg.norm(tang, axis=1, keepdims=True) + 1e-9
    nrm = np.stack([-tang[:, 1], tang[:, 0]], 1)
    d = (fbm(P[:, 0] / 70, P[:, 1] / 70, seed) - .5) * 2 * amp
    d += (fbm(P[:, 0] / 18, P[:, 1] / 18, seed + 9, 2) - .5) * amp * .5
    t = np.linspace(0, 1, len(P)); d *= np.minimum(1, np.minimum(t, 1 - t) * 8)   # pin the ends
    return P + nrm * d[:, None]


def on_land_runs(P, pad=2):
    """split a polyline into the runs that lie on land (lakes count as land)"""
    ok = [(0 <= int(y) < H and 0 <= int(x) < W and land[int(y), int(x)] != 0) for x, y in P]
    runs, cur = [], []
    for p, o in zip(P, ok):
        if o: cur.append(p)
        elif cur:
            runs.append(cur); cur = []
    if cur: runs.append(cur)
    return [r for r in runs if len(r) > 3]


SHADOW0 = {'on': False, 'dist': 4, 'soft': 5, 'dark': .45}
TWEAK0 = {'h': 0, 's': 100, 'b': 100, 'c': 100}


def line(pts, col, size, dash='solid', opacity=1., layer=0, poly=False):
    o = {'pts': [[round(float(x), 1), round(float(y), 1)] for x, y in pts], 'mode': 'color', 'tex': 'stoneWall',
         'col': col, 'size': size, 'dash': dash, 'opacity': opacity, 'cap': 'round', 'shadow': dict(SHADOW0),
         'tScale': 100, 'flipH': False, 'flipV': False, 'tweak': dict(TWEAK0), 'tOffset': 0, 'capOn': False,
         'capAt': 'ends', 'precision': 100, 'layer': layer}
    if poly: o['poly'] = True
    return o


lines = []
for i, b in enumerate(BORDERS):
    for run in on_land_runs(wiggle(b, 9, 3 + i)):
        lines.append(line(run, '#B0322A', 11, opacity=.38))          # soft band
        lines.append(line(run, '#4A100C', 3, 'dashed'))               # the border itself
hp = wiggle(holy, 4, 77, 5)
lines.append(line(hp, '#E8B830', 10, opacity=.55, poly=True))
lines.append(line(hp, '#6A4A08', 3, 'dashed', poly=True))
for run in on_land_runs(wiggle(frontier, 5, 41)):
    lines.append(line(run, '#1E2A38', 5, 'dotted', opacity=1))     # tribal lands: a frontier, not a border

# ---------- labels ----------
TXT = {'font': 'IM Fell English SC', 'bold': False, 'size': 8, 'rot': 0, 'layer': 0, 'flipH': False, 'flipV': False,
       'col': '#F2F2F2', 'out': {'on': True, 'col': '#1E1A16', 'a': 1, 'w': 1},
       'shadow': {'on': False, 'dist': 4, 'soft': 5, 'dark': .45}, 'curve': 0, 'spacing': 0, 'lineH': 1,
       'align': 'center', 'opacity': 1, 'blend': 'normal', 'blur': False}


def text(s, x, y, size=8, **kw):
    t = dict(TXT, text=s, x=x, y=y, size=size); t.update(kw); return t


STATE = dict(col='#FFF1D6', out={'on': True, 'col': '#3A0E0A', 'a': 1, 'w': 1.4}, spacing=4)
GOV = dict(col='#FFF1D6', out={'on': True, 'col': '#1E1A16', 'a': 1, 'w': 1})
texts = [t for t in vec['texts'] if t['text'] in ('VEYLAND', 'Open ocean', 'Merrivane', 'Varn', 'Ulmstead')]
texts += [
    text('(states draft 1, over physical draft 7)', 1400, 1775, 6, col='#E8DFC8'),
    text("EDRIC'S KINGDOM", 800, 760, 13, **STATE),
    text('north-western kingdom', 800, 800, 5, **GOV),
    text('THE EASTERN NEIGHBOUR', 1560, 590, 10, **STATE),
    text('across the lake country', 1560, 620, 5, **GOV),
    text('THE PRAIRIE POWER', 2180, 700, 12, **STATE),
    text('large inland state', 2180, 738, 5, **GOV),
    text('THE TRADING FEDERATION', 620, 1300, 9, **STATE),
    text('league of city states, limited suffrage', 620, 1330, 5, **GOV),
    text('THE SOUTHERN MONARCHY', 2250, 1230, 9, **STATE),
    text('absolute rule, iron-fisted nobility', 2250, 1258, 5, **GOV),
    text('THE DESERT STATE', 1380, 1380, 10, **STATE),
    text('scattered: oases and caravan routes', 1380, 1410, 5, **GOV),
    text('THE VOLCANIC STATE', 1735, 1060, 6, **STATE),
    text('geothermal power', 1735, 1082, 4, **GOV),
    text('HOLY CITY OF THE SUN', 1400, 1030, 6, col='#FFE6A0', out={'on': True, 'col': '#3A2A04', 'a': 1, 'w': 1.2}, spacing=2),
    text('pope and cardinals', 1400, 1050, 4, **GOV),
    text('GLACIER TRIBES', 1950, 240, 10, col='#2E3E50', out={'on': True, 'col': '#F2F2F2', 'a': 1, 'w': 1}, spacing=4),
    text('many small tribes, no state', 1950, 272, 5, col='#2E3E50', out={'on': True, 'col': '#F2F2F2', 'a': 1, 'w': 1}),
]
def inside_holy(x, y, pad=8):
    a = math.atan2((y - HC[1]) / .9, (x - HC[0]) / 1.15)
    r = 42 * (1 + .18 * math.sin(3 * a + .7) + .08 * math.sin(5 * a))
    return math.hypot((x - HC[0]) / 1.15, (y - HC[1]) / .9) < r + pad


stamps = [s for s in vec['stamps'] if not inside_holy(s['x'], s['y'])] + [{'kind': 'city', 'x': HC[0], 'y': HC[1], 'size': 52, 'rot': 0, 'flipH': False, 'flipV': False, 'layer': 0}]
notes = [{'x': 2640, 'y': 120, 'title': 'States draft 1',
          'html': '<p><b>States draft 1 by Claude</b>, drawn over physical draft 7. Names are placeholders.</p>'
                  '<ul><li><b>Red dashed lines</b> are state borders. They follow ridges, lake midlines and desert edges.</li>'
                  '<li><b>Gold ring</b>: the Holy City of the Sun, an enclave at the centre between Edric\'s kingdom and the eastern neighbour.</li>'
                  '<li><b>Blue dotted line</b>: the edge of the glacier tribes\' lands. A frontier, not a state border.</li>'
                  '<li>Island ownership: western archipelago to Edric\'s kingdom, volcanic isles to the federation, '
                  'south-eastern islands to the southern monarchy, eastern isles to the prairie power, northern isles to the tribes.</li></ul>'
                  '<p>Borders are ordinary lines: move or redraw them freely.</p>'}]
json.dump({'stamps': stamps, 'lines': lines, 'shapes': vec.get('shapes', []), 'texts': texts, 'notes': notes},
          open(f'{OUT}/vec.json', 'w'))
for f in ('land.png', 'paint.png'):
    Image.open(f'{SRC}/{f}').save(f'{OUT}/{f}')
print('lines', len(lines), 'texts', len(texts), 'glacier x', GX0, GX1)
