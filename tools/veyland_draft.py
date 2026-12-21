#!/usr/bin/env python3
"""Veyland physical draft v2 for Atlas Desk.

- Coastlines roughened exactly like Atlas Desk's land tool (its fbm noise, roughness 62 mainland, 45 islands).
- An elevation model (mountain ridges, a lake-country basin, an eastward tilt inland), drained by a priority flood:
  every river runs downhill to the sea or into a lake; lakes are the basins the flood fills.
- Rivers drawn from flow accumulation (rain-weighted), from small tributaries to the great rivers.
- Mountain, hill, volcano and vegetation stamps placed from the terrain.
Outputs map2/land.png, map2/paint.png, map2/vec.json, and preview.png (rough check).
"""
import json, math, random, os, heapq
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = HERE + '/map7'
os.makedirs(OUT, exist_ok=True)
W, H = 2800, 1800
random.seed(11)
RNG = np.random.default_rng(11)

# ---------- Atlas Desk noise, ported (hash2 / vnoise / fbm) ----------
M = 0xffffffff


def hash2(x, y, s):
    x = x.astype(np.int64) & M
    y = y.astype(np.int64) & M
    h = ((x * 374761393) & M) ^ ((y * 668265263) & M) ^ ((s * 1442695041) & M)
    h = ((h ^ (h >> 13)) * 1274126177) & M
    return (h ^ (h >> 16)) / 4294967296.0


def vnoise(x, y, s):
    xi, yi = np.floor(x), np.floor(y)
    xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    xi, yi = xi.astype(np.int64), yi.astype(np.int64)
    a, b = hash2(xi, yi, s), hash2(xi + 1, yi, s)
    c, d = hash2(xi, yi + 1, s), hash2(xi + 1, yi + 1, s)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v


def fbm(x, y, oct=5):
    x, y = np.asarray(x, float), np.asarray(y, float)
    s, a, f, n = np.zeros(np.broadcast(x, y).shape), .5, 1., 0.
    for i in range(oct):
        s = s + a * vnoise(x * f, y * f, i)
        n += a; f *= 2.07; a *= .5
    return s / n


def roughen(pts, rough):
    """Atlas Desk roughenLoop: 3 px steps, pushed along the normal by fbm(x/80, y/80, 6)."""
    out = []
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n = max(1, math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / 3))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    P = np.array(out)
    t = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    tl = np.hypot(t[:, 0], t[:, 1]); tl[tl == 0] = 1
    d = (fbm(P[:, 0] / 80, P[:, 1] / 80, 6) - .5) * 2.4 * rough * 44
    return list(zip(P[:, 0] - t[:, 1] / tl * d, P[:, 1] + t[:, 0] / tl * d))


# ---------- land ----------
mainland = [(300, 330), (360, 250), (450, 200), (520, 240), (600, 190), (700, 215), (790, 180), (880, 230),
            (960, 200), (1060, 215), (1120, 170), (1200, 200), (1290, 250), (1350, 220), (1440, 230), (1520, 195),
            (1620, 215), (1720, 180), (1820, 215), (1900, 190), (2000, 240), (2100, 215), (2200, 250), (2300, 220),
            (2400, 270), (2480, 250), (2550, 330), (2590, 420), (2560, 500), (2470, 540), (2420, 610), (2470, 660),
            (2560, 700), (2600, 800), (2560, 900), (2600, 1000), (2540, 1080), (2500, 1180), (2440, 1250),
            (2470, 1330), (2400, 1400), (2300, 1430), (2200, 1500), (2080, 1520), (1980, 1470), (1900, 1450),
            (1830, 1500), (1780, 1600), (1720, 1670), (1640, 1650), (1600, 1560), (1500, 1540), (1400, 1570),
            (1300, 1550), (1200, 1600), (1080, 1590), (980, 1540), (880, 1520), (780, 1480), (680, 1460),
            (600, 1420), (520, 1380), (460, 1300), (420, 1220), (400, 1130), (330, 1060), (260, 1000), (300, 940),
            (340, 880), (300, 800), (330, 720), (250, 660), (200, 600), (260, 540), (240, 460), (280, 400)]
img = Image.new('L', (W, H), 0)
dr = ImageDraw.Draw(img)
dr.polygon(roughen(mainland, 62 / 50), fill=1)
main = np.asarray(img).copy()


def blob(cx, cy, r, n=16):
    return [(cx + math.cos(2 * math.pi * i / n) * r * random.uniform(.75, 1.25),
             cy + math.sin(2 * math.pi * i / n) * r * random.uniform(.65, 1.15)) for i in range(n)]


# archipelagos: (centre, half-size, count, radius range)
clusters = [((170, 790), (110, 250), 11, (28, 62)),     # western archipelago
            ((380, 1630), (170, 100), 7, (28, 55)),     # volcanic isles (south-west)
            ((2250, 1610), (260, 120), 10, (28, 70)),   # south-eastern islands
            ((1480, 115), (230, 45), 5, (28, 55)),      # northern isles by the ice
            ((2700, 860), (50, 220), 6, (26, 48))]      # eastern isles
isl = Image.new('L', (W, H), 0)
di = ImageDraw.Draw(isl)
volc_isles = []
grow = ndi.binary_dilation(main > 0, iterations=40)
for ci, ((cx, cy), (hx, hy), k, (r0, r1)) in enumerate(clusters):
    placed, tries = 0, 0
    while placed < k and tries < 400:
        tries += 1
        a, rr = random.uniform(0, 2 * math.pi), math.sqrt(random.random())
        x, y = cx + math.cos(a) * hx * rr, cy + math.sin(a) * hy * rr
        r = random.uniform(r0, r1)
        if not (r + 10 < x < W - r - 10 and r + 10 < y < H - r - 10) or grow[int(y), int(x)]:
            continue
        di.polygon(roughen(blob(x, y, r), 45 / 50), fill=1)
        if ci == 1: volc_isles.append((x, y, r))
        placed += 1
land = np.maximum(main, np.asarray(isl)).astype(np.uint8)
# tidy like Atlas Desk: give tiny specks back to what surrounds them
for val in (1, 0):
    lab, n = ndi.label(land == val)
    sizes = ndi.sum(np.ones_like(land), lab, range(1, n + 1))
    small = np.isin(lab, np.where(sizes < 60)[0] + 1)
    land[small] = 1 - val

# ---------- elevation model on a 4 px grid ----------
CS = 4
GW, GH = W // CS, H // CS
lg = land.reshape(GH, CS, GW, CS).mean((1, 3)) > .5
X, Y = np.meshgrid((np.arange(GW) + .5) * CS, (np.arange(GH) + .5) * CS)
coast = ndi.distance_transform_edt(lg) * CS


def dseg(px, py, pts):
    d = np.full(px.shape, 1e9)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        vx, vy = x1 - x0, y1 - y0
        t = np.clip(((px - x0) * vx + (py - y0) * vy) / (vx * vx + vy * vy), 0, 1)
        d = np.minimum(d, np.hypot(px - x0 - t * vx, py - y0 - t * vy))
    return d


# warp coordinates so ridges wander
Xw = X + (fbm(X / 260 + 7.1, Y / 260, 4) - .5) * 160
Yw = Y + (fbm(X / 260, Y / 260 + 3.3, 4) - .5) * 160
RIDGES = {  # name: (polyline, height, half width px). Separate ranges with passes between them.
    'coastal_n': ([(360, 300), (400, 450), (430, 620)], 1.0, 38),
    'coastal_s': ([(455, 770), (470, 930), (515, 1090)], .85, 34),
    'northern': ([(600, 320), (780, 300), (920, 320)], .5, 32),
    'border': ([(995, 500), (1005, 580), (1015, 660), (1025, 725)], .62, 16),
    'spine_n': ([(1720, 230), (1740, 400), (1725, 560)], 1.5, 55),
    'spine_c': ([(1745, 700), (1720, 830), (1735, 930)], 1.2, 46),
    'volcanic': ([(1650, 1010), (1705, 1090), (1775, 1170)], 1.15, 32),
    'south_w': ([(560, 1170), (700, 1200), (860, 1215)], 1.0, 40),
    'south_c': ([(1010, 1225), (1160, 1215), (1310, 1200)], 1.1, 42),
    'south_e': ([(1450, 1235), (1560, 1230), (1640, 1215)], .9, 36),
    'eastern': ([(2240, 380), (2340, 600), (2420, 830)], .5, 75),
    'southeast': ([(2100, 1250), (2230, 1300), (2330, 1370)], .7, 38),
    'ne': ([(2270, 270), (2390, 330)], .85, 30),
    'prairie_hills': ([(1980, 880), (2080, 990)], .42, 45),
}
ridge = {}
peaks = .7 + .6 * fbm(X / 60 + 1.7, Y / 60, 4)
for name, (pts, h, w) in RIDGES.items():
    d = dseg(Xw if name not in ('border',) else X, Yw if name not in ('border',) else Y, pts)
    ridge[name] = h * np.exp(-(d / w) ** 2) * peaks
RG = sum(ridge.values())

# ---------- lakes: irregular shapes grown from skeletons (a bent main axis plus side arms) ----------
lr = random.Random(23)


def skeleton(cx, cy, length, ang, arms):
    n = 4
    step = length / n
    x, y, a = cx - math.cos(ang) * length / 2, cy - math.sin(ang) * length / 2, ang
    main = [(x, y)]
    for _ in range(n):
        a += lr.uniform(-.45, .45)
        x, y = x + math.cos(a) * step, y + math.sin(a) * step
        main.append((x, y))
    lines = [main]
    for _ in range(arms):
        k = lr.randint(1, n - 1)
        bx, by = main[k]
        ba = ang + lr.choice([-1, 1]) * lr.uniform(.7, 1.4)
        al = length * lr.uniform(.25, .5)
        arm = [(bx, by)]
        for _ in range(2):
            ba += lr.uniform(-.4, .4)
            bx, by = bx + math.cos(ba) * al / 2, by + math.sin(ba) * al / 2
            arm.append((bx, by))
        lines.append(arm)
    return lines


# (centre x, centre y, length, angle, arms, width, depth)
BIG = [(2010, 335, 210, .1, 1, 20, .1),                    # snowy north: one large lake, well inland
       (1360, 620, 280, 1.05, 2, 30, .1),                   # lake country: one huge lake...
       (1520, 935, 170, 2.6, 1, 16, .08), (1600, 740, 170, 1.9, 1, 17, .08), (1160, 870, 160, 1.3, 1, 15, .08),  # ...and three large
       (720, 640, 140, 1.2, 0, 11, .06), (2130, 640, 150, .6, 1, 13, .06)]   # two near-large minor lakes
OVAL = {1, 4, 6}                                           # compact shapes: the huge lake, the south-western large lake, the prairie lake
LAKES = []
for k, (cx, cy, L, a, arms, w, dep) in enumerate(BIG):
    if k in OVAL:
        hl = L * .3                                        # a short straight axis: an ellipse-like stadium
        LAKES.append(([[(cx - math.cos(a) * hl, cy - math.sin(a) * hl), (cx + math.cos(a) * hl, cy + math.sin(a) * hl)]],
                      w * 1.9, dep, True))
    else:
        LAKES.append((skeleton(cx, cy, L, a, arms), w, dep, False))
nbig = 5
spots = []
tries = 0
while len(LAKES) < len(BIG) + 8 and tries < 20000:          # eight small lakes, spread out
    tries += 1
    px, py = lr.uniform(250, 2550), lr.uniform(220, 1500)
    gi, gj = int(py // CS), int(px // CS)
    if not lg[gi, gj] or RG[gi, gj] > .25 or coast[gi, gj] < 90:
        continue
    if 860 < px < 1920 and py > 1240:                         # deserts
        continue
    if any(math.hypot(px - c[0], py - c[1]) < c[2] * .6 + 120 for c in BIG):
        continue
    if any(math.hypot(px - q[0], py - q[1]) < 260 for q in spots):
        continue
    spots.append((px, py))
    if len(spots) == 3:                                    # one small lake is a plain oval too
        a0, hl = lr.uniform(0, math.pi), lr.uniform(8, 16)
        LAKES.append(([[(px - math.cos(a0) * hl, py - math.sin(a0) * hl), (px + math.cos(a0) * hl, py + math.sin(a0) * hl)]],
                      lr.uniform(12, 16), .05, True))
    else:
        sk = skeleton(px, py, lr.uniform(30, 70), lr.uniform(0, math.pi), lr.choice([0, 1]))
        ww = lr.uniform(6, 9)
        LAKES.append((sk, ww, .05, False))
LAKES.append(([[(2330, 1000), (2330.01, 1000)]], 30, .05, True))   # one roughly circular lake, on the eastern plains
# lake geometry on the grid: distance to the skeleton, with a wavy width for irregular shores
Xl = X + (fbm(X / 40 + 5, Y / 40, 4) - .5) * 30
Yl = Y + (fbm(X / 40, Y / 40 + 5, 4) - .5) * 30
wmod = .55 + .9 * fbm(X / 25 + 2, Y / 25 + 2, 3)
LD = []


def oval_dist(xx, yy, ln, w):
    """Compact lake: distance to a short axis, scaled by width, with rough shores (bigger lakes, bigger bays)."""
    (x0, y0), (x1, y1) = ln[0], ln[-1]
    sf = max(1.0, w / 30)
    xs = xx + (fbm(xx / (22 * sf) + 8, yy / (22 * sf), 4) - .5) * 20 * sf + (fbm(xx / 5 + 3, yy / 5, 3) - .5) * 7
    ys = yy + (fbm(xx / (22 * sf), yy / (22 * sf) + 8, 4) - .5) * 20 * sf + (fbm(xx / 5, yy / 5 + 3, 3) - .5) * 7
    vx, vy = x1 - x0, y1 - y0
    t = np.clip(((xs - x0) * vx + (ys - y0) * vy) / max(vx * vx + vy * vy, 1e-6), 0, 1)
    return np.hypot(xs - x0 - t * vx, ys - y0 - t * vy) / (w * (.85 + .3 * fbm(xx / (14 * sf), yy / (14 * sf), 3)))


for (lines, w, dep, oval) in LAKES:
    if oval:
        LD.append((oval_dist(X, Y, lines[0], w), dep))
        continue
    d = np.full(X.shape, 1e9)
    for ln in lines:
        d = np.minimum(d, dseg(Xl, Yl, ln))
    LD.append((d / (w * wmod), dep))


# lake shapes: where the wavy distance to the skeleton is under 1; drop any lake that would touch another
lakeg = np.zeros(X.shape, bool)
kept = 0
kept_idx = []
for k, (dn, dep) in enumerate(LD):
    m = (dn < 1.0) & lg
    if m.sum() < 4:
        print('lake', k, 'too small'); continue
    if (ndi.binary_dilation(m, iterations=3) & lakeg).any():
        print('lake', k, 'touches another'); continue   # would touch another lake
    if (ndi.binary_dilation(m, iterations=12) & ~lg).any():
        print('lake', k, 'too near the coast: skipped')
        continue                                   # no lake near the sea: it would read as a bay
    lakeg |= m
    kept += 1
    kept_idx.append(k)
print('lakes kept', kept, 'of', len(LD))
SINK = (~lg) | lakeg                               # the sea and the lakes: where rivers end


def cost_distance(cost):
    P = np.full(GH * GW, np.inf)
    P[SINK.ravel()] = 0.0
    hp = [(0.0, int(i)) for i in np.flatnonzero((SINK & ndi.binary_dilation(~SINK, structure=np.ones((3, 3)))).ravel())]
    heapq.heapify(hp)
    cflat = cost.ravel()
    while hp:
        p, i = heapq.heappop(hp)
        if p > P[i]:
            continue
        y0, x0 = divmod(i, GW)
        for dy, dx in ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)):
            yy, xx = y0 + dy, x0 + dx
            if 0 <= yy < GH and 0 <= xx < GW:
                j = yy * GW + xx
                q = p + (cflat[i] + cflat[j]) * (.7071 if dx and dy else .5)
                if q < P[j]:
                    P[j] = q
                    heapq.heappush(hp, (q, j))
    return P.reshape(GH, GW)


NB = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
N = GW * GH
cost = (1 + 40 * RG) * (.25 + 2.2 * np.clip(fbm(X / 55 + 4, Y / 55, 4) - .25, 0, 1)
                        + .8 * np.clip(fbm(X / 18 + 1, Y / 18 + 6, 3) - .3, 0, 1))
cost[dseg(X, Y, [(880, 545), (950, 600), (1075, 645), (1150, 670)]) < 8] = .6   # the Merrivane gorge
P = cost_distance(cost)
E = .0035 * P + RG
E += .022 * fbm(X / 30 + 3, Y / 30, 3) + .008 * fbm(X / 10, Y / 10 + 8, 2)       # relief that makes rivers meander
E += .08 * np.exp(-(((X - 1300) / 220) ** 2 + ((Y - 1370) / 120) ** 2))       # desert plateau (canyons)
gm = np.exp(-(dseg(X, Y, [(950, 600), (1075, 645)]) / 10) ** 2)
E = E * (1 - gm) + (.0035 * P + .01) * gm
E[SINK] = 0
# priority flood from the sea and the lake shores: the drainage tree
Ef = E.ravel().copy()
seen = SINK.ravel().copy()
down = np.full(N, -1, np.int64)
heap = [(0.0, int(i)) for i in np.flatnonzero((SINK & ndi.binary_dilation(~SINK, structure=np.ones((3, 3)))).ravel())]
heapq.heapify(heap)
order = []
while heap:
    e, i = heapq.heappop(heap)
    order.append(i)
    y, x = divmod(i, GW)
    for dy, dx in NB:
        yy, xx = y + dy, x + dx
        if 0 <= yy < GH and 0 <= xx < GW:
            j = yy * GW + xx
            if not seen[j]:
                seen[j] = True
                ne = max(Ef[j], e + 1e-6)
                Ef[j] = ne
                down[j] = i
                heapq.heappush(heap, (ne, j))
Ef = Ef.reshape(GH, GW)
depth = Ef - E
flats = (depth > .004) & lg & ~lakeg
print('flat cells outside lakes', int(flats.sum()))

# ---------- climate zones (paint) ----------


def noise(scale_px, octaves=4, seed=0):
    r = np.random.default_rng(seed)
    acc = np.zeros((H, W), np.float32)
    amp, tot, s = 1.0, 0.0, scale_px
    for _ in range(octaves):
        gw, gh = max(2, int(W / s) + 2), max(2, int(H / s) + 2)
        g = (r.random((gh, gw)) * 255).astype(np.uint8)
        im = Image.fromarray(g).resize((int(gw * s), int(gh * s)), Image.BICUBIC).crop((0, 0, W, H))
        acc += amp * (np.asarray(im, np.float32) / 255 - .5)
        tot += amp; amp *= .5; s /= 2
    return acc / tot


_wa = noise(160, 5, 51); _wb = noise(160, 5, 151)
WDX, WDY = _wa / _wa.std() * 70, _wb / _wb.std() * 70
YY, XX = np.mgrid[:H, :W]
WXS = np.clip((XX + WDX).astype(np.int32), 0, W - 1)
WYS = np.clip((YY + WDY).astype(np.int32), 0, H - 1)
NZ = noise(120, 4, 5)


def zone_mask(polys, blur=30):
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    for p in polys:
        d.polygon(p, fill=255)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(blur)) if blur else im, np.float32) / 255
    return a[WYS, WXS]


paint = np.zeros((H, W, 4), np.float32)


def zone(polys, rgb, alpha=.78, blur=30, jitter=.25):
    m = zone_mask(polys, blur) + jitter * NZ
    m = np.clip((m - .35) / .3, 0, 1) * alpha
    for c in range(3):
        paint[..., c] = paint[..., c] * (1 - m) + rgb[c] * m
    paint[..., 3] = np.maximum(paint[..., 3], m * 255)
    return m


ZONES = {
    'kingdom': [[(260, 250), (1150, 230), (1150, 960), (420, 1120), (280, 900)]],
    'rainforest': [[(240, 300), (530, 280), (570, 1100), (330, 1100)]],
    'glacier': [[(900, 120), (2450, 120), (2500, 400), (1500, 380), (900, 360)]],
    'tundra': [[(500, 170), (900, 170), (900, 330), (500, 330)]],
    'prairie': [[(1850, 420), (2420, 420), (2440, 1100), (1850, 1120)]],
    'desert': [[(880, 1260), (1900, 1250), (1850, 1520), (900, 1560)]],
    'canyon': [[(1180, 1290), (1450, 1290), (1430, 1430), (1190, 1440)]],
    'medSW': [[(400, 1180), (780, 1200), (780, 1480), (430, 1420)]],
    'medSE': [[(2150, 1180), (2480, 1150), (2400, 1420), (2150, 1440)]],
    'fens': [[(1120, 800), (1300, 840), (1300, 940), (1120, 920)], [(1480, 720), (1600, 700), (1620, 820), (1500, 860)]],
    'volcanic': [[(1620, 980), (1800, 980), (1810, 1190), (1630, 1180)], [(220, 1520), (560, 1520), (560, 1740), (220, 1740)]],
}
zone([[(0, 0), (W, 0), (W, H), (0, H)]], (150, 160, 105), .55, 0, 0)
masks = {}
masks['kingdom'] = zone(ZONES['kingdom'], (116, 146, 86), .8)
masks['rainforest'] = zone(ZONES['rainforest'], (78, 112, 68), .85, 25)
masks['glacier'] = zone(ZONES['glacier'], (236, 240, 246), .92, 25)
masks['tundra'] = zone(ZONES['tundra'], (182, 186, 172), .7, 30)
masks['prairie'] = zone(ZONES['prairie'], (196, 182, 112), .8)
masks['desert'] = zone(ZONES['desert'], (226, 198, 142), .9)
masks['canyon'] = zone(ZONES['canyon'], (192, 120, 78), .85, 15)
masks['medSW'] = zone(ZONES['medSW'], (172, 168, 98), .8, 25)
masks['medSE'] = zone(ZONES['medSE'], (172, 168, 98), .8, 25)
masks['fens'] = zone(ZONES['fens'], (96, 116, 92), .85, 18)
masks['volcanic'] = zone(ZONES['volcanic'], (88, 70, 66), .8, 18)
G = lambda m: m[CS // 2::CS, CS // 2::CS][:GH, :GW]   # sample a full-res mask on the grid

# ---------- rain and flow accumulation ----------
rain = (1.0 + .9 * G(masks['kingdom']) + .9 * G(masks['rainforest']) - .5 * G(masks['glacier'])
        - .45 * G(masks['prairie']) - 1.6 * G(masks['desert']) - .4 * G(masks['medSW']) - .4 * G(masks['medSE'])
        + .6 * np.clip(RG, 0, 1))
rain = np.clip(rain, .03, 3).ravel()
acc = np.where(lg.ravel(), rain, 0.0)
for i in reversed(order):
    j = down[i]
    if j >= 0:
        acc[j] += acc[i]
ACC = acc.reshape(GH, GW)

# ---------- rivers ----------
T = 55.0                                    # smallest drawn tributary (rain-weighted cells)
lake_flat = lakeg.ravel()
landf = lg.ravel()
glac = (G(masks['glacier']) > .45).ravel()
dry = (G(masks['desert']) > .4).ravel()
is_riv = landf & ~lake_flat & (acc >= np.where(dry, T * 130, T))
up_count = np.zeros(N, np.int64)
for i in np.flatnonzero(is_riv):
    j = down[i]
    if j >= 0 and is_riv[j]:
        up_count[j] += 1
heads = np.flatnonzero(is_riv & (up_count == 0))
# lake outlets also start rivers: a river cell fed by a lake cell
for i in np.flatnonzero(lake_flat):
    j = down[i]
    if j >= 0 and is_riv[j] and up_count[j] == 0:
        pass
visited = np.zeros(N, bool)
polys = []
for h0 in sorted(heads, key=lambda i: acc[i]):
    c = h0
    path = []
    # start at a lake shore if fed by a lake
    feeders = [k for k in ((c // GW + dy) * GW + c % GW + dx for dy, dx in NB
               if 0 <= c // GW + dy < GH and 0 <= c % GW + dx < GW) if down[k] == c and lake_flat[k]]
    if feeders:
        path.append(feeders[0])
    while True:
        path.append(c)
        if visited[c]:
            break
        visited[c] = True
        j = down[c]
        if j < 0:
            break
        if not landf[j] or lake_flat[j]:
            path.append(j)
            break
        c = j
    polys.append(path)


def chaikin(p, it=2):
    for _ in range(it):
        if len(p) < 3: return p
        q = [p[0]]
        for a, b in zip(p, p[1:]):
            q += [(.75 * a[0] + .25 * b[0], .75 * a[1] + .25 * b[1], .75 * a[2] + .25 * b[2]),
                  (.25 * a[0] + .75 * b[0], .25 * a[1] + .75 * b[1], .25 * a[2] + .25 * b[2] * 3)]
        q.append(p[-1])
        p = q
    return p


WATER = (90, 150, 200, 255)
rimg = Image.new('L', (W, H), 0)
rd = ImageDraw.Draw(rimg)
nriv = 0
for path in polys:
    pts = []
    for k in path:
        y, x = divmod(int(k), GW)
        jx = (fbm(np.array([x * .37]), np.array([y * .37 + 5]), 2)[0] - .5) * 3.0
        jy = (fbm(np.array([x * .37 + 9]), np.array([y * .37]), 2)[0] - .5) * 3.0
        pts.append(((x + .5) * CS + jx, (y + .5) * CS + jy, float(acc[k])))
    pts = chaikin(pts)
    nriv += 1
    for a, b in zip(pts, pts[1:]):
        gi = int(min(GH - 1, a[1] // CS)) * GW + int(min(GW - 1, a[0] // CS))
        if glac[gi] and acc[gi] < 2500:
            continue                         # small streams under the ice are not drawn
        w = .8 + .85 * math.log2(max(1.0, min(a[2], b[2]) / T))
        rd.line([a[:2], b[:2]], fill=255, width=max(1, int(round(min(w, 7.5)))))
rmask = np.asarray(rimg) > 0

# lakes at full resolution, smooth shores
lk = Image.fromarray((lakeg * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(2.5))
lakes = (np.asarray(lk) > 120) & (land == 1)
# oval and circular lakes: redraw at full resolution so their shores are smooth
for k in kept_idx:
    lines, w, dep, oval = LAKES[k]
    if not oval:
        continue
    (x0, y0), (x1, y1) = lines[0][0], lines[0][-1]
    r = w * 1.3 + 25 * max(1.0, w / 30)
    bx0, bx1 = max(0, int(min(x0, x1) - r)), min(W, int(max(x0, x1) + r))
    by0, by1 = max(0, int(min(y0, y1) - r)), min(H, int(max(y0, y1) + r))
    yy, xx = np.mgrid[by0:by1, bx0:bx1].astype(float)
    d = oval_dist(xx, yy, lines[0], w)
    sub = lakes[by0:by1, bx0:bx1]
    sub[:] = (d < 1) & (land[by0:by1, bx0:bx1] == 1)
land[lakes] = 2
land[rmask & (land == 1)] = 2
Image.fromarray(land).save(f'{OUT}/land.png')
pa = np.clip(paint, 0, 255).astype(np.uint8)
pa[land == 2] = WATER
pa[land == 0] = 0
Image.fromarray(pa, 'RGBA').save(f'{OUT}/paint.png')

# ---------- stamps ----------
stamps = []
taken = np.zeros((H, W), bool)


def fits(x, y, w, gap=1.0):
    pts = [(x, y), (x - .3 * w, y + .25 * w), (x + .3 * w, y + .25 * w), (x, y + .3 * w)]
    for px, py in pts:
        px, py = int(px), int(py)
        if not (0 <= px < W and 0 <= py < H) or land[py, px] != 1:
            return False
    return True


def add(kind, x, y, w, flip=None):
    stamps.append({'kind': kind, 'x': round(float(x), 1), 'y': round(float(y), 1), 'size': int(w), 'rot': 0,
                   'flipH': (random.random() < .5) if flip is None else flip, 'flipV': False, 'layer': 0})


def at(m, x, y):
    return m[min(H - 1, int(y)), min(W - 1, int(x))]


def rg_at(x, y):
    return RG[min(GH - 1, int(y // CS)), min(GW - 1, int(x // CS))]


def ridge_at(name, x, y):
    return ridge[name][min(GH - 1, int(y // CS)), min(GW - 1, int(x // CS))]


# mountains and hills from the terrain
for step, lo, hi, kindf in ((20, .55, 99, 'm'), (28, .22, .55, 'h')):
    for gy in np.arange(step / 2, H, step):
        for gx in np.arange(step / 2, W, step):
            x, y = gx + random.uniform(-step * .45, step * .45), gy + random.uniform(-step * .45, step * .45)
            r = rg_at(x, y)
            if not (lo <= r < hi) or random.random() > .85:
                continue
            north = y < 470 or at(masks['glacier'], x, y) > .3
            if kindf == 'm':
                w = 52 + 38 * min(1, r / 1.6) + random.uniform(-6, 6)
                if ridge_at('volcanic', x, y) > .5 and random.random() < .45:
                    kind = 'eruptingVolcano' if random.random() < .2 else 'volcano'
                elif north or r > 1.9:
                    kind = 'snowyMountain'
                elif any(ridge_at(k, x, y) > .3 for k in ('coastal_n', 'coastal_s', 'border', 'northern')):
                    kind = random.choice(['greenMountain', 'greenMountain', 'grayMountain'])
                elif any(ridge_at(k, x, y) > .3 for k in ('south_w', 'south_c', 'south_e', 'southeast')):
                    kind = random.choice(['brownMountain', 'brownMountain', 'grayMountain'])
                else:
                    kind = random.choice(['grayMountain', 'brownMountain', 'grayMountain'])
            else:
                w = 40 + random.uniform(-4, 8)
                dry = at(masks['prairie'], x, y) + at(masks['desert'], x, y) + at(masks['medSE'], x, y) + at(masks['medSW'], x, y)
                kind = 'snowyHills' if north else ('brownHills' if dry > .4 else 'greenHills')
            if fits(x, y, w):
                add(kind, x, y, w)
# volcanoes on the volcanic isles
for (x, y, r) in volc_isles[:4]:
    if fits(x, y, 46):
        add('volcano' if random.random() < .7 else 'eruptingVolcano', x, y, 46)


def scatter(mask, thr, kinds, step, size, prob=.8, patch=None):
    for gy in np.arange(step / 2, H, step):
        for gx in np.arange(step / 2, W, step):
            x, y = gx + random.uniform(-step * .45, step * .45), gy + random.uniform(-step * .45, step * .45)
            if at(mask, x, y) < thr or rg_at(x, y) > .3 or random.random() > prob or (at(masks['glacier'], x, y) > .15 and 'snowyTree' not in kinds):
                continue
            if patch is not None and fbm(np.array([x / patch[0]]), np.array([y / patch[0] + 4]), 3)[0] < patch[1]:
                continue
            w = random.uniform(*size)
            if fits(x, y, w):
                add(random.choice(kinds), x, y, w)


forest_core = np.clip(masks['kingdom'] - masks['rainforest'] - masks['tundra'], 0, 1)
merr = np.zeros((H, W), np.float32); merr[460:680, 820:990] = 1
# forests: dense stands (patchy, with clearings for farmland)
scatter(masks['rainforest'], .5, ['pine', 'pine', 'pine', 'deciduous'], 17, (30, 40), .9, (4.0, .44))
scatter(forest_core, .45, ['deciduous', 'deciduous', 'pine', 'birch'], 18, (28, 38), .9, (4.5, .53))
scatter(merr, .5, ['deciduous', 'autumnTree', 'pine', 'deciduous', 'pine', 'deciduous'], 15, (28, 36), .95)
scatter(masks['tundra'], .45, ['snowyTree', 'pine'], 24, (26, 34), .7, (3.5, .5))
# woods in the temperate lowlands outside the kingdom (north of the southern ranges, west of the prairies)
mid = np.clip(1 - masks['kingdom'] - masks['glacier'] - masks['prairie'] - masks['desert'] - masks['fens'], 0, 1) * (YY < 1150) * (XX < 1900)
scatter(mid, .5, ['deciduous', 'pine', 'birch'], 20, (28, 36), .85, (5.0, .59))
# forest-rich mountains: trees among and on the lower slopes of the wet ranges
def mountain_woods(names, kinds, step=18, prob=.55):
    for gy in np.arange(step / 2, H, step):
        for gx in np.arange(step / 2, W, step):
            x, y = gx + random.uniform(-step * .45, step * .45), gy + random.uniform(-step * .45, step * .45)
            v = max(ridge_at(k, x, y) for k in names)
            if not (.2 < v < .6) or random.random() > prob or at(masks['glacier'], x, y) > .15:
                continue
            w = random.uniform(26, 34)
            if fits(x, y, w):
                add(random.choice(kinds), x, y, w)
mountain_woods(('coastal_n', 'coastal_s'), ['pine', 'pine', 'deciduous'], 20, .35)
mountain_woods(('border',), ['deciduous', 'pine', 'autumnTree'], 15, .7)
mountain_woods(('northern', 'spine_c'), ['pine'], 22, .35)
mountain_woods(('southeast',), ['sparseTree', 'pine'], 22, .4)
scatter(masks['fens'], .5, ['reeds', 'swampFronds'], 30, (30, 40), .8)
scatter(masks['prairie'], .5, ['grass', 'grass', 'bush'], 60, (28, 38), .5)
scatter(masks['desert'] - masks['canyon'], .5, ['dunes'], 70, (50, 70), .55)
scatter(masks['canyon'], .5, ['cliffs'], 38, (40, 55), .85)
scatter(masks['medSW'], .5, ['sparseTree', 'fruitTree_orange', 'bush'], 42, (28, 38), .65)
scatter(masks['medSE'], .5, ['sparseTree', 'fruitTree_lemon', 'bush'], 42, (28, 38), .65)
scatter(np.clip(masks['prairie'] * 0 + (1 - masks['glacier']) * ((YY > 1000) & (XX > 1830) & (XX < 2150)), 0, 1),
        .5, ['sparseTree', 'bush'], 60, (28, 36), .35)
stamps.sort(key=lambda s: s['y'])

TXT = {'font': 'IM Fell English SC', 'bold': False, 'rot': 0, 'layer': 0, 'flipH': False, 'flipV': False,
       'col': '#F2F2F2', 'out': {'on': True, 'col': '#1E1A16', 'a': 1, 'w': 1},
       'shadow': {'on': False, 'dist': 4, 'soft': 5, 'dark': .45}, 'curve': 0, 'spacing': 0, 'lineH': 1,
       'align': 'center', 'opacity': 1, 'blend': 'normal', 'blur': False}


def text(s, x, y, size=8, **kw):
    t = dict(TXT, text=s, x=x, y=y, size=size)
    t.update(kw)
    return t


texts = [
    text('VEYLAND', 1400, 55, 22, spacing=12, col='#E8DFC8'),
    text('(draft 7: physical geography only)', 1400, 1775, 6, col='#E8DFC8'),
    text('Coastal range', 560, 520, 6, rot=-80),
    text('The great spine', 1820, 600, 8, rot=-85),
    text('Southern range', 1100, 1160, 7),
    text('The lake country', 1370, 420, 8),
    text('Fens', 1210, 885, 5), text('Fens', 1555, 805, 5),
    text('Glaciers', 1950, 255, 9, col='#3A4A5A', out={'on': True, 'col': '#F2F2F2', 'a': 1, 'w': 1}),
    text('Prairies and steppes', 2150, 760, 8),
    text('Southern deserts', 1640, 1400, 8),
    text('Canyons', 1310, 1465, 6),
    text('Mediterranean coast', 600, 1335, 6),
    text('Mediterranean coast', 2290, 1290, 6),
    text('Volcanic belt', 1840, 1100, 5),
    text('Volcanic isles', 390, 1745, 5),
    text('Western archipelago', 170, 520, 5),
    text('Eastern isles', 2700, 610, 5),
    text('Open ocean', 110, 1250, 10, rot=-90, col='#BFD5E6'),
    text('Merrivane', 890, 505, 5, col='#FFE9A8'),
    text('Varn', 1075, 595, 5, col='#FFE9A8'),
    text('Ulmstead', 1215, 720, 5, col='#FFE9A8'),
    text("Edric's kingdom (borders not drawn)", 760, 265, 6, col='#FFE9A8'),
]
notes = [{'x': 2640, 'y': 120, 'title': 'About this draft',
          'html': '<p><b>Draft 7 by Claude.</b> Physical geography only: coasts, mountain ranges, lakes, rivers and '
                  'climate zones. No borders or politics yet.</p>'
                  '<p>Scale: one grid square (50 px) = 100 km. Coasts roughened like the Land tool at roughness 62 '
                  '(mainland) and 45 (islands).</p>'
                  '<p>Rivers come from an elevation model: they start in the hills and mountains, run downhill, and end '
                  'in the sea or in a lake. Lakes are closed basins: rivers flow in, none flows out, and no lake connects to another.</p>'
                  '<ul><li><b>Coastal range</b> on the north-west coast catches the ocean rain.</li>'
                  '<li><b>The great spine</b> runs north to south; glaciers at its north end, a volcanic belt in the south.</li>'
                  '<li><b>Southern range</b> separates the temperate north from the deserts.</li>'
                  '<li><b>Merrivane</b> (approximate) is landlocked. Its river cuts a gorge through the small border range '
                  'into Varn, then on to the lake country around Ulmstead.</li></ul>'
                  '<p>Everything here is a proposal: redraw freely.</p>'}]
json.dump({'stamps': stamps, 'lines': [], 'shapes': [], 'texts': texts, 'notes': notes}, open(f'{OUT}/vec.json', 'w'))

# ---------- rough preview ----------
LAND_RGB = {0: (63, 120, 166), 1: (196, 186, 150), 2: (90, 150, 200)}
base = np.zeros((H, W, 3), np.uint8)
for k, c in LAND_RGB.items():
    base[land == k] = c
pv = Image.alpha_composite(Image.fromarray(base).convert('RGBA'), Image.fromarray(pa, 'RGBA')).convert('RGB')
pd = ImageDraw.Draw(pv)
COL = {'snowyMountain': (245, 245, 250), 'snowyHills': (230, 232, 238), 'greenMountain': (70, 100, 60),
       'grayMountain': (120, 120, 120), 'brownMountain': (130, 95, 60), 'greenHills': (95, 130, 70),
       'brownHills': (150, 120, 80), 'volcano': (60, 40, 35), 'eruptingVolcano': (200, 60, 30)}
for s in stamps:
    x, y, w = s['x'], s['y'], s['size']
    if s['kind'] in COL:
        hh = w * (.55 if 'Hills' in s['kind'] else .8)
        pd.polygon([(x - w / 2, y + w * .3), (x, y + w * .3 - hh), (x + w / 2, y + w * .3)], fill=COL[s['kind']], outline=(40, 35, 30))
    else:
        c = {'pine': (40, 75, 45), 'deciduous': (60, 100, 50), 'birch': (90, 120, 70), 'autumnTree': (150, 100, 40),
             'snowyTree': (200, 210, 210), 'dunes': (205, 170, 110), 'cliffs': (140, 80, 50)}.get(s['kind'], (100, 110, 70))
        r = w * .22
        pd.ellipse([x - r, y - r, x + r, y + r], fill=c)
pv.resize((1400, 900), Image.LANCZOS).save(HERE + '/preview2.png')
pv.crop((700, 350, 1700, 1000)).save(HERE + '/preview2_zoom.png')
kinds = {}
for s in stamps: kinds[s['kind']] = kinds.get(s['kind'], 0) + 1
print('stamps', len(stamps), kinds)
print('rivers', nriv, 'lake cells', int(lakeg.sum()), 'land%', round((land > 0).mean() * 100, 1))

# debug: where water pools (filled depressions)
dbg = np.zeros((GH, GW, 3), np.uint8)
dbg[lg] = (180, 180, 160)
dbg[~lg] = (60, 100, 150)
dbg[flats] = (220, 40, 40)
dbg[lakeg] = (40, 80, 220)
Image.fromarray(dbg).resize((1400, 900)).save(HERE + '/flats.png')
