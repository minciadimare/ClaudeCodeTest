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
HC = (1165, 1000)   # where Edric's kingdom, the eastern neighbour and the federation meet
holy = []
for i in range(24):
    a = i / 24 * 2 * math.pi
    r = 42 * (1 + .18 * math.sin(3 * a + .7) + .08 * math.sin(5 * a))
    holy.append((HC[0] + math.cos(a) * r * 1.15, HC[1] + math.sin(a) * r * .9))
holy.append(holy[0])

# ---------- borders (shared polylines between neighbours) ----------
# Edric's kingdom (K): east border down the midline of Ulmstead's lake, south border ~880 px;
# the three borders end on the Holy City's ring.
# the land it gave up goes to the eastern neighbour (L) and the trading federation (F).
def ring_at(deg):  # the point of the holy ring in a direction (0 = east, 90 = south)
    return min(holy, key=lambda p: abs(math.degrees(math.atan2(p[1] - HC[1], p[0] - HC[0])) - deg))


J2 = (1160, 1218)                                       # N/L/D meeting point
J3 = (470, 875)                                         # K/N/F meeting point, on the coastal range
J4 = (935, 1222)                                        # N/F/D meeting point
K_L = [(1110, gedge(1110)), (1140, 470), (1158, 560), (1165, 650), (1145, 740), (1115, 790), (1096, 850), (1096, 910), ring_at(-125)]  # west of Ulmstead's lake
# N: the new landlocked kingdom between Edric's kingdom and the federation; the federation keeps the coast
K_N = [ring_at(180), (1060, 960), (940, 905), (790, 885), (640, 878), J3]
K_F = [J3, (380, 868), (290, 860)]
N_F = [J3, (478, 960), (498, 1060), (530, 1150), (560, 1172), (700, 1200), (860, 1214), J4]
N_L = [ring_at(90), (1170, 1130), J2]
N_D = [J2, (1010, 1226), J4]
F_D = [J4, (905, 1340), (885, 1470), (870, 1600), (860, 1720)]
L_D = [J2, (1310, 1200), (1385, 1212), (1450, 1236), (1560, 1231), (1612, 1226)]
L_P = [(1728, gedge(1728)), (1740, 400), (1726, 560), (1742, 700), (1722, 830), (1738, 930), (1745, 958)]
L_V = [(1612, 1226), (1592, 1110), (1615, 1000), (1745, 958)]
P_V = [(1745, 958), (1838, 990), (1885, 1075), (1872, 1140)]
P_S = [(1872, 1140), (2000, 1160), (2140, 1140), (2300, 1120), (2460, 1105), (2600, 1085), (2720, 1080)]
V_S = [(1872, 1140), (1850, 1242)]
V_D = [(1850, 1242), (1735, 1262), (1612, 1226)]
D_S = [(1850, 1242), (1895, 1380), (1925, 1520), (1945, 1720)]
BORDERS = [K_L, K_N, K_F, N_F, N_L, N_D, F_D, L_D, L_P, L_V, P_V, P_S, V_S, V_D, D_S]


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


lines, WIG = [], []
for i, b in enumerate(BORDERS):
    WIG.append(wiggle(b, 9, 3 + i))
    for run in on_land_runs(WIG[-1]):
        lines.append(line(run, '#B0322A', 11, opacity=.38))          # soft band
        lines.append(line(run, '#4A100C', 3, 'dashed'))               # the border itself
hp = wiggle(holy, 4, 77, 5)
lines.append(line(hp, '#E8B830', 10, opacity=.55, poly=True))
lines.append(line(hp, '#6A4A08', 3, 'dashed', poly=True))
fp = wiggle(frontier, 5, 41)
for run in on_land_runs(fp):
    lines.append(line(run, '#1E2A38', 5, 'dotted', opacity=1))     # tribal lands: a frontier, not a border

# ---------- territories: land cut by the borders, then coloured ----------
from PIL import ImageDraw
bar = Image.new('L', (W, H), 0); bd = ImageDraw.Draw(bar)
for P in WIG + [hp, fp]:
    bd.line([tuple(map(float, q)) for q in P], fill=1, width=5)
bar = np.asarray(bar) > 0
STATES = {  # key: (name, tint, seed on the mainland)
    'K': ("Edric's kingdom", '#D23A30', (700, 600)), 'L': ('Eastern neighbour', '#2F6BD8', (1500, 750)),
    'P': ('Prairie power', '#F08C1A', (2200, 700)), 'F': ('Trading federation', '#18B0A0', (600, 1300)),
    'N': ('Inland kingdom', '#FF4FD8', (720, 1040)),
    'S': ('Southern monarchy', '#9A3FD0', (2300, 1250)), 'D': ('Desert state', '#E0C020', (1400, 1450)),
    'V': ('Volcanic state', '#202020', (1720, 1100)), 'H': ('Holy City of the Sun', '#F0C030', HC),
    'I': ('Island state', '#30C040', None), 'T': ('Glacier tribes', None, (1900, 300))}
KEYS = list(STATES)
lab_all, _ = ndi.label(land > 0)
mainland = lab_all == np.argmax(np.bincount(lab_all.ravel())[1:]) + 1
terr = np.zeros((H, W), np.int16)                       # 0 = unassigned, else index+1 into KEYS
cut, _ = ndi.label(mainland & ~bar)
for k, (_, _, seed) in STATES.items():
    if seed:
        c = cut[seed[1], seed[0]]
        assert c, f'seed of {k} is not inside a territory'      # else every unlabelled pixel would join it
        terr[cut == c] = KEYS.index(k) + 1
isl, n_isl = ndi.label((land > 0) & ~mainland)


def island_owner(cx, cy):
    if cy < 230: return 'T'                              # northern isles, under the ice
    if cx < 330: return 'K'                              # western archipelago
    if cx < 800 and cy > 1480: return 'F'                # volcanic isles
    if cx > 1950 and cy > 1420: return 'I'               # south-eastern islands: the island state
    if cx > 2550: return 'P'                             # eastern isles
    return None


ISLES = {}
for i, (sy, sx) in enumerate(ndi.find_objects(isl), 1):
    cx, cy = (sx.start + sx.stop) / 2, (sy.start + sy.stop) / 2
    k = island_owner(cx, cy)
    if k: terr[isl == i] = KEYS.index(k) + 1; ISLES.setdefault(k, []).append((cx, cy))
# slivers and the border pixels themselves go to the nearest assigned land
_, (iy, ix) = ndi.distance_transform_edt(terr == 0, return_indices=True)
terr = np.where(land > 0, terr[iy, ix], 0)
paint = paint.astype(float)
for k, (_, col, _) in STATES.items():
    if not col: continue
    m = ((terr == KEYS.index(k) + 1) & (land == 1)).astype(float)
    m = ndi.gaussian_filter(m, 1.2)[..., None] * .42
    rgb = np.array([int(col[i:i + 2], 16) for i in (1, 3, 5)], float)
    paint[..., :3] = paint[..., :3] * (1 - m) + rgb * m
if os.environ.get("TERR_OUT"): np.save(os.environ["TERR_OUT"], terr); json.dump(KEYS, open(os.environ["TERR_OUT"] + ".keys.json", "w"))   # optional: the territory raster, for analysis
AREA = {k: int((terr == KEYS.index(k) + 1).sum()) * 4 for k in KEYS}   # 1 px = 2 km x 2 km = 4 km2
tot = sum(AREA.values())
for k in KEYS:
    print(f"{STATES[k][0]:22s} {AREA[k]:>9,} km2  {100 * AREA[k] / tot:5.1f}%")

# ---------- labels ----------
TXT = {'font': 'IM Fell English SC', 'bold': False, 'size': 8, 'rot': 0, 'layer': 0, 'flipH': False, 'flipV': False,
       'col': '#F2F2F2', 'out': {'on': True, 'col': '#1E1A16', 'a': 1, 'w': 1},
       'shadow': {'on': False, 'dist': 4, 'soft': 5, 'dark': .45}, 'curve': 0, 'spacing': 0, 'lineH': 1,
       'align': 'center', 'opacity': 1, 'blend': 'normal', 'blur': False}


def text(s, x, y, size=8, **kw):
    t = dict(TXT, text=s, x=x, y=y, size=size); t.update(kw); return t


def dark(col, f=.42):
    return '#' + ''.join(f'{int(int(col[i:i + 2], 16) * f):02X}' for i in (1, 3, 5))


def state_lbl(k, name, sub, x, y, size):
    col = STATES[k][1]
    return [text(name, x, y, size, col='#FFF4E0', out={'on': True, 'col': dark(col), 'a': 1, 'w': 1.6}, spacing=4),
            text(sub, x, y + size * 2.9, 5, col='#FFF4E0', out={'on': True, 'col': dark(col, .3), 'a': 1, 'w': 1})]


def isle_lbl(k, s, x, y):  # a small tag in the owner's colour by each island group
    return text(s, x, y, 7, col='#FFF4E0', out={'on': True, 'col': dark(STATES[k][1], .55), 'a': 1, 'w': 1.6})


texts = [t for t in vec['texts'] if t['text'] in ('VEYLAND', 'Open ocean', 'Merrivane')]   # Varn left off until Merrivane is placed
texts += [dict(t, x=1035, y=830) for t in vec['texts'] if t['text'] == 'Ulmstead']   # west shore of its lake, on the border
texts += [text('(states final layout, over physical draft 9)', 1400, 1775, 6, col='#E8DFC8')]
texts += state_lbl('K', "EDRIC'S KINGDOM", 'north-western kingdom', 690, 600, 12)
texts += state_lbl('L', 'THE EASTERN NEIGHBOUR', 'across the lake country', 1450, 560, 10)
texts += state_lbl('P', 'THE PRAIRIE POWER', 'large inland state', 2180, 700, 12)
texts += state_lbl('N', 'THE INLAND KINGDOM', 'landlocked, government undecided', 740, 1030, 9)
texts += state_lbl('F', 'THE TRADING FEDERATION', 'league of city states, limited suffrage', 640, 1300, 9)
texts += state_lbl('S', 'THE SOUTHERN MONARCHY', 'absolute rule, iron-fisted nobility', 2250, 1230, 9)
texts += state_lbl('D', 'THE DESERT STATE', 'scattered: oases and caravan routes', 1380, 1380, 10)
texts += state_lbl('V', 'THE VOLCANIC STATE', 'geothermal power', 1735, 1060, 6)
texts += state_lbl('I', 'THE ISLAND STATE', 'insular state, government undecided', 2420, 1700, 9)
texts += [text('HOLY CITY OF THE SUN', 1310, 990, 6, col='#FFE6A0', out={'on': True, 'col': '#3A2A04', 'a': 1, 'w': 1.2}, spacing=2),
          text('pope and cardinals', 1310, 1010, 4, col='#FFF4E0', out={'on': True, 'col': '#1E1A16', 'a': 1, 'w': 1}),
          text('GLACIER TRIBES', 1950, 240, 10, col='#2E3E50', out={'on': True, 'col': '#F2F2F2', 'a': 1, 'w': 1}, spacing=4),
          text('many small tribes, no state', 1950, 272, 5, col='#2E3E50', out={'on': True, 'col': '#F2F2F2', 'a': 1, 'w': 1}),
          ]
# a dashed ring in the owner's colour round each island group, with its name on top
MAIN_D = ndi.distance_transform_edt(~mainland)
RING = {'K': "Edric's kingdom", 'F': 'Trading federation', 'P': 'Prairie power', 'I': 'Island state'}
def ring_round(m, cx, cy, pad, clear=12, n=180, gap=6):
    """an ellipse round the islands in m, pulled in along each ray to stay `clear` px off the mainland"""
    ys, xs = np.nonzero(m)
    rx, ry = (xs.max() - xs.min()) / 2 + pad, (ys.max() - ys.min()) / 2 + pad
    angs = np.linspace(0, 2 * math.pi, n, endpoint=False)
    R = []
    for a in angs:
        ca, sa = math.cos(a), math.sin(a)
        r_ell = 1 / math.sqrt((ca / rx) ** 2 + (sa / ry) ** 2)
        r_isl, r_main = 0., r_ell
        for r in np.arange(0, r_ell + 1, 1.):
            x, y = int(cx + ca * r), int(cy + sa * r)
            if not (0 <= x < W and 0 <= y < H): break
            if m[y, x]: r_isl = r
            if MAIN_D[y, x] < clear: r_main = min(r_main, r); break
        R.append(max(r_isl + gap, min(r_ell, r_main)))
    R = ndi.gaussian_filter1d(np.array(R), 2.5 if gap > 4 else 1, mode='wrap')
    ring = [(cx + math.cos(a) * r, cy + math.sin(a) * r) for a, r in zip(angs, R)]
    return ring + [ring[0]]


def ring_ok(ring, clear=6):
    return all(MAIN_D[min(H - 1, max(0, int(y))), min(W - 1, max(0, int(x)))] >= clear for x, y in ring)


for k, tag in RING.items():
    ids = [i for i, (sy, sx) in enumerate(ndi.find_objects(isl), 1)
           if island_owner((sx.start + sx.stop) / 2, (sy.start + sy.stop) / 2) == k]
    m = np.isin(isl, ids)
    ys, xs = np.nonzero(m)
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    rings = [ring_round(m, cx, cy, 45)]
    if not ring_ok(rings[0]):                          # the group wraps round the coast: ring each island instead
        rings = []
        for i in ids:
            mi = isl == i; yy, xx = np.nonzero(mi)
            for pad, gap in ((14, 6), (8, 4), (6, 3)):       # tighter rings for islands close to the coast
                r1 = ring_round(mi, (xx.min() + xx.max()) / 2, (yy.min() + yy.max()) / 2, pad, clear=7, n=120, gap=gap)
                if ring_ok(r1, 4): rings.append(r1); break            # an island hugging the coast gets no ring: its tint shows the owner
    for ring in rings:
        lines.append(line(ring, STATES[k][1], 4, 'dashed', opacity=.95, poly=True))
    top = min((q for r in rings for q in r), key=lambda q: q[1])
    texts.append(isle_lbl(k, tag, top[0], top[1] - 14))


def inside_holy(x, y, pad=8):
    a = math.atan2((y - HC[1]) / .9, (x - HC[0]) / 1.15)
    r = 42 * (1 + .18 * math.sin(3 * a + .7) + .08 * math.sin(5 * a))
    return math.hypot((x - HC[0]) / 1.15, (y - HC[1]) / .9) < r + pad


CITIES = [  # (x, y, stamp width, name, note, labels above the stamp?)
    (374, 690, 84, 'THE CAPITAL', 'royal port on the bay; name to be decided', True),   # the bay's north shore
    (747, 717, 66, 'THE SECOND CITY', "industrial lake city; the Faith of the Way's main temple", False)]


def near_city(x, y):
    return any(abs(x - cx) < w * .7 and abs(y - cy) < w * .6 for cx, cy, w, *_ in CITIES)


stamps = [s for s in vec['stamps'] if not inside_holy(s['x'], s['y']) and not near_city(s['x'], s['y'])]
stamps += [{'kind': 'city', 'x': HC[0], 'y': HC[1], 'size': 52, 'rot': 0, 'flipH': False, 'flipV': False, 'layer': 0}]
stamps += [{'kind': 'city', 'x': x, 'y': y, 'size': w, 'rot': 0, 'flipH': False, 'flipV': False, 'layer': 0}
           for x, y, w, *_ in CITIES]
for x, y, w, name, sub, above in CITIES:
    ty, sy = (y - w * .494, y - w * .367) if above else (y + w * .55 + 6, y + w * .55 + 22)   # above: clear of the water below
    texts += [text(name, x, ty, 6, col='#FFF4E0', out={'on': True, 'col': '#3A0E0A', 'a': 1, 'w': 1.4}, spacing=2),
              text(sub, x, sy, 4, col='#FFF4E0', out={'on': True, 'col': '#1E1A16', 'a': 1, 'w': 1})]
notes = [{'x': 2640, 'y': 120, 'title': 'States final layout',
          'html': '<p><b>States final layout by Claude</b>, drawn over physical draft 9. Names are placeholders.</p>'
                  '<ul><li><b>Colour tints</b> show who owns what, islands included: each island takes its owner\'s colour.</li>'
                  '<li><b>Red dashed lines</b> are land borders. They are ordinary lines; the tints are painted, so '
                  'if you move a border, repaint the tint too (or ask Claude to regenerate).</li>'
                  '<li><b>Gold ring</b>: the Holy City of the Sun, where Edric\'s kingdom, the inland kingdom and the eastern neighbour meet.</li>'
                  '<li><b>Blue dotted line</b>: the edge of the glacier tribes\' lands. A frontier, not a border.</li></ul>'}]
json.dump({'stamps': stamps, 'lines': lines, 'shapes': vec.get('shapes', []), 'texts': texts, 'notes': notes},
          open(f'{OUT}/vec.json', 'w'))
Image.open(f'{SRC}/land.png').save(f'{OUT}/land.png')
Image.fromarray(paint.round().clip(0, 255).astype(np.uint8), 'RGBA').save(f'{OUT}/paint.png')
print('lines', len(lines), 'texts', len(texts), 'glacier x', GX0, GX1)
