#!/usr/bin/env python3
"""Generate a first-draft physical map of Veyland for Atlas Desk (land.png, paint.png, vec.json)."""
import json, math, random, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.dirname(os.path.abspath(__file__)) + '/map'
os.makedirs(OUT, exist_ok=True)
W, H = 2800, 1800
rng = np.random.default_rng(7)
random.seed(7)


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


_WARP = {}


def warp_fields(amp, scale, seed):
    k = (amp, scale, seed)
    if k not in _WARP:
        a = noise(scale, 5, seed); b = noise(scale, 5, seed + 100)
        _WARP[k] = (a / a.std() * amp, b / b.std() * amp)
    return _WARP[k]


def poly_field(polys, blur, amp=0, scale=200, seed=11):
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    for p in polys:
        d.polygon([tuple(q) for q in p], fill=255)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(blur)) if blur else im, np.float32) / 255
    if amp:
        dx, dy = warp_fields(amp, scale, seed)
        yy, xx = np.mgrid[:H, :W]
        xs = np.clip((xx + dx).astype(np.int32), 0, W - 1); ys = np.clip((yy + dy).astype(np.int32), 0, H - 1)
        a = a[ys, xs]
    return a


# ---------- land ----------
continent = [(330, 260), (470, 170), (600, 230), (900, 240), (1150, 190), (1450, 230), (1750, 200), (2050, 250),
             (2350, 230), (2520, 330), (2600, 470), (2470, 560), (2380, 640), (2470, 720), (2540, 1000),
             (2450, 1220), (2300, 1420), (2050, 1520), (1900, 1440), (1800, 1480), (1700, 1660), (1600, 1650),
             (1550, 1560), (1300, 1560), (1050, 1600), (820, 1520), (600, 1450), (430, 1300), (380, 1080),
             (250, 980), (300, 880), (330, 700), (200, 600), (260, 520)]
islands = [
    # western archipelago
    [(150, 620), (200, 600), (215, 650), (170, 680)], [(120, 760), (175, 740), (190, 800), (140, 820)],
    [(185, 880), (230, 870), (240, 920), (195, 935)], [(110, 950), (150, 935), (160, 980), (120, 990)],
    # volcanic islands, south-west
    [(330, 1560), (400, 1540), (420, 1600), (350, 1620)], [(450, 1640), (510, 1630), (520, 1680), (460, 1690)],
    [(250, 1660), (300, 1650), (305, 1700), (260, 1705)],
    # south-eastern islands
    [(2080, 1610), (2200, 1590), (2230, 1660), (2100, 1690)], [(2290, 1560), (2380, 1540), (2400, 1600), (2310, 1620)],
    [(2420, 1450), (2480, 1440), (2490, 1490), (2430, 1500)],
    # northern isles by the ice
    [(1300, 120), (1420, 100), (1450, 150), (1320, 165)], [(1550, 110), (1640, 100), (1660, 140), (1570, 150)],
]
f = poly_field([continent], 6, 55, 220, 21) + 0.35 * noise(70, 4, 1)
f_isl = poly_field(islands, 4, 14, 60, 31) + 0.3 * noise(40, 3, 2)
land = ((f > .5) | (f_isl > .55)).astype(np.uint8)

# lakes (inland water, code 2)
lake_polys = [
    [(1250, 470), (1380, 430), (1470, 500), (1450, 600), (1330, 640), (1240, 580)],   # great lake (sailable)
    [(1180, 650), (1250, 630), (1280, 690), (1210, 720)],
    [(1300, 700), (1400, 680), (1430, 760), (1330, 790)],                            # second big lake
    [(1490, 640), (1540, 625), (1560, 680), (1505, 700)],
    [(1150, 560), (1190, 545), (1200, 590), (1160, 600)],
    [(1420, 820), (1470, 810), (1480, 850), (1430, 860)],
    [(1220, 780), (1260, 770), (1265, 805), (1225, 812)],
]
lf = poly_field(lake_polys, 4, 22, 70, 41) + 0.25 * noise(40, 3, 3)
lakes = (lf > .5) & (land == 1)
# scatter small lakes in the lake country
for _ in range(45):
    cx, cy = random.uniform(1130, 1580), random.uniform(430, 900)
    r = random.uniform(4, 11)
    yy, xx = np.ogrid[:H, :W]
    lakes |= (((xx - cx) ** 2 + ((yy - cy) * 1.3) ** 2) < r * r) & (land == 1)
land[lakes] = 2
Image.fromarray(land).save(f'{OUT}/land.png')

# ---------- paint (climate zones) ----------
paint = np.zeros((H, W, 4), np.float32)
nz = noise(120, 4, 5)


def zone(polys, rgb, alpha=.78, blur=30, jitter=.25):
    m = poly_field(polys, blur, 70, 160, 51) + jitter * nz
    m = np.clip((m - .35) / .3, 0, 1) * alpha
    for c in range(3):
        paint[..., c] = paint[..., c] * (1 - m) + rgb[c] * m
    paint[..., 3] = np.maximum(paint[..., 3], m * 255)


zone([[(0, 0), (W, 0), (W, H), (0, H)]], (150, 160, 105), .55, 0, 0)                          # base temperate
zone([[(260, 250), (1150, 230), (1150, 960), (420, 1120), (280, 900)]], (116, 146, 86), .8)        # NW kingdom, rainy
zone([[(280, 300), (520, 280), (560, 1100), (360, 1100)]], (78, 112, 68), .85, 25)                 # coastal rainforest
zone([[(900, 150), (2450, 150), (2500, 400), (1500, 380), (900, 360)]], (236, 240, 246), .92, 25)   # glaciers
zone([[(500, 200), (900, 200), (900, 330), (500, 330)]], (182, 186, 172), .7, 30)                   # northern tundra
zone([[(1850, 420), (2420, 420), (2440, 1100), (1850, 1120)]], (196, 182, 112), .8)                # prairies, steppes
zone([[(880, 1260), (1900, 1250), (1850, 1520), (900, 1560)]], (226, 198, 142), .9)                # southern deserts
zone([[(1180, 1290), (1450, 1290), (1430, 1430), (1190, 1440)]], (192, 120, 78), .85, 15)          # canyons
zone([[(400, 1180), (780, 1200), (780, 1480), (430, 1420)]], (172, 168, 98), .8, 25)               # Mediterranean SW
zone([[(2150, 1180), (2480, 1150), (2400, 1420), (2150, 1440)]], (172, 168, 98), .8, 25)           # Mediterranean SE
zone([[(1120, 800), (1300, 840), (1300, 940), (1120, 920)], [(1480, 720), (1600, 700), (1620, 820), (1500, 860)]],
     (96, 116, 92), .85, 18)                                                                           # fens, marshes
zone([[(1620, 980), (1800, 980), (1800, 1180), (1620, 1180)], [(220, 1520), (540, 1520), (540, 1720), (220, 1720)]],
     (88, 70, 66), .8, 18)                                                                             # volcanic areas

img = Image.fromarray(np.clip(paint, 0, 255).astype(np.uint8), 'RGBA')
d = ImageDraw.Draw(img)
WATER = (90, 150, 200, 255)


def river(pts, w):
    sm = []
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        for t in np.linspace(0, 1, 12, endpoint=False):
            sm.append((x0 + (x1 - x0) * t + random.uniform(-3, 3), y0 + (y1 - y0) * t + random.uniform(-3, 3)))
    sm.append(pts[-1])
    d.line(sm, fill=WATER, width=w, joint='curve')


# Merrivane river: through the small border range (gorge), across Varn, into the lake country
river([(880, 540), (930, 590), (985, 610), (1015, 625), (1060, 640), (1110, 655), (1185, 670)], 5)
river([(470, 560), (420, 590), (330, 600)], 3)               # coastal rivers
river([(480, 820), (400, 860), (300, 880)], 3)
river([(1720, 700), (1900, 760), (2150, 820), (2420, 900), (2520, 960)], 5)   # great eastern river
river([(1700, 1100), (1850, 1250), (2000, 1380), (2100, 1500)], 4)
river([(800, 1180), (700, 1300), (600, 1420)], 3)            # south-west river
river([(1450, 620), (1600, 640), (1720, 700)], 4)            # lakes drain east
paint_arr = np.asarray(img).copy()
paint_arr[land == 2] = WATER
paint_arr[land == 0] = 0                                     # keep the sea clean
Image.fromarray(paint_arr, 'RGBA').save(f'{OUT}/paint.png')

# ---------- vec ----------
stamps = []


def ridge(pts, kinds, step=26, size=(70, 100), spread=10):
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for k in range(n):
            t = k / n
            x = x0 + (x1 - x0) * t + random.uniform(-spread, spread)
            y = y0 + (y1 - y0) * t + random.uniform(-spread, spread)
            if 0 <= int(x) < W and 0 <= int(y) < H and land[int(y), int(x)] == 1:
                stamps.append({'kind': random.choice(kinds) if isinstance(kinds, list) else kinds(y),
                               'x': round(x, 1), 'y': round(y, 1), 'size': random.randint(*size), 'rot': 0,
                               'flipH': random.random() < .5, 'flipV': False, 'layer': 0})


def scatter(box, kinds, n, size=(50, 75)):
    x0, y0, x1, y1 = box
    placed = 0
    for _ in range(n * 6):
        if placed >= n: break
        x, y = random.uniform(x0, x1), random.uniform(y0, y1)
        if land[int(y), int(x)] != 1: continue
        stamps.append({'kind': random.choice(kinds), 'x': round(x, 1), 'y': round(y, 1),
                       'size': random.randint(*size), 'rot': 0, 'flipH': random.random() < .5,
                       'flipV': False, 'layer': 0})
        placed += 1


ridge([(380, 330), (430, 520), (450, 720), (470, 900), (500, 1080)], ['greenMountain', 'greenMountain', 'grayMountain'])
ridge([(990, 540), (1005, 600), (1015, 660), (1020, 710)], ['greenHills', 'greenMountain'], 22, (55, 75), 6)
ridge([(1700, 260), (1720, 450), (1700, 650), (1730, 850), (1700, 1050), (1720, 1200)],
      lambda y: 'snowyMountain' if y < 520 else random.choice(['grayMountain', 'brownMountain']), 24, (80, 110), 14)
ridge([(560, 1170), (800, 1210), (1050, 1220), (1300, 1200), (1550, 1230), (1680, 1220)],
      ['brownMountain', 'brownMountain', 'grayMountain'], 26, (70, 95), 10)
ridge([(1640, 1000), (1700, 1080), (1760, 1150)], ['grayMountain'], 30, (85, 110), 8)        # volcanic stretch
ridge([(2250, 400), (2350, 600), (2420, 800)], ['brownHills', 'greenHills'], 30, (55, 75), 12)  # eastern uplands
scatter((300, 300, 540, 1080), ['pine'], 55)
scatter((560, 300, 1120, 950), ['deciduous', 'deciduous', 'pine', 'birch'], 70)
scatter((880, 480, 980, 640), ['deciduous', 'autumnTree'], 10)                                # Merrivane forest
scatter((1120, 800, 1300, 930), ['reeds', 'swampFronds'], 14, (45, 60))
scatter((1480, 710, 1610, 850), ['reeds', 'swampFronds'], 10, (45, 60))
scatter((1870, 440, 2400, 1090), ['grass', 'bush'], 40, (40, 60))
scatter((900, 1270, 1850, 1520), ['dunes'], 30, (60, 85))
scatter((1190, 1300, 1430, 1420), ['cliffs'], 10, (60, 80))
scatter((420, 1200, 760, 1440), ['sparseTree', 'fruitTree_orange', 'bush'], 18, (45, 60))
scatter((2160, 1190, 2420, 1400), ['sparseTree', 'fruitTree_lemon', 'bush'], 14, (45, 60))
scatter((900, 330, 1500, 380), ['snowyTree'], 10, (45, 60))
scatter((230, 1530, 530, 1710), ['grayMountain'], 4, (60, 80))

TXT = {'font': 'IM Fell English SC', 'bold': False, 'rot': 0, 'layer': 0, 'flipH': False, 'flipV': False,
       'col': '#F2F2F2', 'out': {'on': True, 'col': '#1E1A16', 'a': 1, 'w': 1},
       'shadow': {'on': False, 'dist': 4, 'soft': 5, 'dark': .45}, 'curve': 0, 'spacing': 0, 'lineH': 1,
       'align': 'center', 'opacity': 1, 'blend': 'normal', 'blur': False}


def text(s, x, y, size=8, **kw):
    t = dict(TXT, text=s, x=x, y=y, size=size)
    t.update(kw)
    return t


texts = [
    text('VEYLAND', 1400, 60, 22, spacing=12, col='#E8DFC8'),
    text('(first draft: physical geography only)', 1400, 1770, 6, col='#E8DFC8'),
    text('Coastal range', 520, 420, 6, rot=-80),
    text('The great spine', 1640, 560, 8, rot=-85),
    text('Southern range', 1100, 1180, 7),
    text('The lake country', 1360, 400, 8),
    text('Fens', 1210, 880, 5), text('Fens', 1550, 800, 5),
    text('Glaciers', 1900, 260, 9, col='#3A4A5A', out={'on': True, 'col': '#F2F2F2', 'a': 1, 'w': 1}),
    text('Prairies and steppes', 2150, 760, 8),
    text('Southern deserts', 1600, 1400, 8),
    text('Canyons', 1310, 1460, 6),
    text('Mediterranean coast', 600, 1330, 6),
    text('Mediterranean coast', 2280, 1300, 6),
    text('Volcanic belt', 1820, 1080, 5),
    text('Volcanic isles', 400, 1735, 5),
    text('Western archipelago', 170, 560, 5),
    text('Open ocean', 140, 1250, 10, rot=-90, col='#BFD5E6'),
    text('Merrivane', 900, 515, 5, col='#FFE9A8'),
    text('Varn', 1065, 600, 5, col='#FFE9A8'),
    text('Ulmstead', 1210, 720, 5, col='#FFE9A8'),
    text('Edric\'s kingdom (borders not drawn)', 720, 260, 6, col='#FFE9A8'),
]
notes = [{'x': 2640, 'y': 120, 'title': 'About this draft',
          'html': '<p><b>First draft by Claude.</b> Physical geography only: coasts, mountain ranges, lakes, '
                  'rivers and climate zones. No borders or politics yet.</p>'
                  '<p>Scale: one grid square (50 px) = 100 km. The continent is about 4,600 km wide and '
                  '2,800 km tall, roughly the size of the United States.</p>'
                  '<ul><li><b>Coastal range</b> on the north-west coast catches the ocean rain (rain shadow).</li>'
                  '<li><b>The great spine</b> runs north to south; glaciers at its north end, a volcanic belt in the south.</li>'
                  '<li><b>Southern range</b> separates the temperate north from the deserts.</li>'
                  '<li><b>Merrivane</b> (approximate) is landlocked. Its river cuts through the small border range '
                  'into Varn, then on to the lake country around Ulmstead.</li></ul>'
                  '<p>Everything here is a proposal: redraw freely.</p>'}]
vec = {'stamps': stamps, 'lines': [], 'shapes': [], 'texts': texts, 'notes': notes}
json.dump(vec, open(f'{OUT}/vec.json', 'w'))
print('stamps', len(stamps), 'land%', round((land == 1).mean() * 100, 1), 'lakes px', int((land == 2).sum()))
