# Counties under each great lord (baronies not drawn yet; baronet/knight land shows as the lord's own)
import io, contextlib, heapq
src = open('dots.py').read().split("S = g['S']; X0, Y0, PS")[0]
G = {'__name__': 'x'}
with contextlib.redirect_stdout(io.StringIO()): exec(compile(src, 'dots', 'exec'), G)
np = G['np']; ndi = G['ndi']; g = G['g']; Lw = G['Lw']; cost = G['cost']; N8 = G['N8']; main = G['main']
H, W = Lw.shape
lake = ndi.binary_dilation(ndi.binary_opening(Lw == 2, iterations=2), iterations=2) & (Lw == 2)
D = lambda m: int((m & ~lake).sum()) * 4
isl = {nm: m for nm, w, m in g['ISL']}
Z = np.load('fiefs2.npz'); own_all = Z['own_all']; mqn = Z['mqn']; big = Z['big']
foreign = ~main & (Lw == 1)
for nm in isl: foreign &= ~isl[nm]
fb = ndi.binary_dilation(foreign, iterations=2)
F = {'Archduke': big, 'Duke E': own_all == 8, 'Duke N': own_all == 50, 'Duke C': own_all == 51}
for i, nm in enumerate(['S1', 'S2', 'S3', 'S4', 'E1', 'N1', 'N2'], 1): F[nm] = own_all == i
F['M17'] = isl['Q24']; F['M18'] = isl['Q25']          # island marquisates (Q24/Q25 in the old work)
for i in range(1, 17): F[f'M{i}'] = mqn == i
KEEP = {'Archduke': .619, 'Duke E': .760, 'Duke N': .518, 'Duke C': .611, 'S1': .747, 'S2': .633, 'S3': .602, 'S4': .648, 'E1': .738,
        'N1': .594, 'N2': .601, 'M17': .417, 'M18': .472}
for i, k in enumerate([34.1, 68.2, 50.0, 53.8, 47.8, 31.2, 57.2, 58.6, 55.4, 41.5, 61.8, 61.1, 54.3, 61.2, 45.6, 43.8], 1): KEEP[f'M{i}'] = k / 100
AREA = {'Archduke': 151296, 'Duke E': 140000, 'Duke N': 135212, 'Duke C': 131996, 'S1': 32024, 'S2': 106936, 'S3': 104256, 'S4': 31112,
        'E1': 117188, 'N1': 70916, 'N2': 91856, 'M17': 20280, 'M18': 19180}
for i, a in enumerate([19340, 56700, 47372, 59260, 40724, 47032, 51928, 64984, 22872, 36160, 40708, 52740, 53868, 56364, 56796, 46452], 1): AREA[f'M{i}'] = a
for n in F: assert abs(D(F[n]) - AREA[n]) < 50, (n, D(F[n]), AREA[n])
GR = {n: AREA[n] * (1 - KEEP[n]) for n in F}; GT = sum(GR.values())
def alloc(N):
    raw = {n: N * g_ / GT for n, g_ in GR.items()}; c = {n: int(r) for n, r in raw.items()}
    while sum(c.values()) < N: m = max(raw, key=lambda n: raw[n] - c[n]); c[m] += 1
    return c
NC, NB = alloc(188), alloc(615)
# author: counties inside the three duchies are 12% bigger; every other county shrinks so that the total county land is unchanged
TOT = {n: GR[n] * .92 - NB[n] * 400 for n in F}
DUCHY = ('Duke E', 'Duke N', 'Duke C'); TD = sum(TOT[n] for n in DUCHY); TA = sum(TOT.values())
SCALE = {n: 1.12 if n in DUCHY else 1 - 0.12 * TD / (TA - TD) for n in F}
print(f'county land {TA:,.0f}; in duchies {TD:,.0f}; other counties scaled by {SCALE["S1"]:.4f}')
OLDNAME = {'E1': 'E4', 'M17': 'Q24', 'M18': 'Q25'}   # renamed by the author; seeds keep the old names
BORDER = {'S1': 1, 'S2': 2, 'S3': 2, 'S4': 1, 'E1': 2, 'N1': 1, 'N2': 1, 'Duke E': 2}   # counties allowed on the active border
SEAT = {'Duke N': (476, 354), 'Duke C': (704, 568)}
rng = np.random.default_rng(188)
bstrip = {n: F[n] & fb for n in F}
print('lords touching the foreign border (px):', {n: int(b.sum()) for n, b in bstrip.items() if b.sum()})

def compete(region, seedsets, quotas, cst, lk):
    """multi-seed Dijkstra growth on a cropped grid; each label stops at its quota (dry pixels); leftovers to the nearest label"""
    h, w = region.shape; lab = np.zeros((h, w), np.int16); cnt = [0] * len(seedsets); pq = []
    for i, ss in enumerate(seedsets):
        for x, y in ss: pq.append((0.0, i, int(x), int(y)))
    heapq.heapify(pq)
    while pq:
        d, i, x, y = heapq.heappop(pq)
        if lab[y, x] or cnt[i] >= quotas[i]: continue
        lab[y, x] = i + 1; cnt[i] += 0 if lk[y, x] else 1
        for dx, dy, wt in N8:
            X, Y = x + dx, y + dy
            if 0 <= X < w and 0 <= Y < h and region[Y, X] and not lab[Y, X]: heapq.heappush(pq, (d + wt * cst[Y, X], i, X, Y))
    hole = region & (lab == 0)
    if hole.any():
        ix = ndi.distance_transform_edt(lab == 0, return_distances=False, return_indices=True); lab[hole] = lab[ix[0][hole], ix[1][hole]]
    lab[~region] = 0
    return lab
def interior(c):
    dt = ndi.distance_transform_edt(np.pad(c, 1))[1:-1, 1:-1]; y, x = np.unravel_index(np.argmax(dt), dt.shape); return int(x), int(y)
def onepiece(lab, n, spill):
    for i in range(1, n + 1):
        l3, n3 = ndi.label(lab == i)
        if n3 > 1: kp = np.argmax(np.bincount(l3.ravel())[1:]) + 1; lab[(l3 > 0) & (l3 != kp)] = spill
    return lab
def tile(f, n, rg, cst, lk):
    cand = np.argwhere(f & (ndi.distance_transform_edt(np.pad(f, 1))[1:-1, 1:-1] >= 3))
    sd = [tuple(map(int, cand[rg.integers(len(cand))][::-1]))]; dd = (cand[:, 1] - sd[0][0]) ** 2 + (cand[:, 0] - sd[0][1]) ** 2
    while len(sd) < n:
        j = int(np.argmax(dd)); sd.append((int(cand[j][1]), int(cand[j][0]))); dd = np.minimum(dd, (cand[:, 1] - cand[j][1]) ** 2 + (cand[:, 0] - cand[j][0]) ** 2)
    q = int((f & ~lk).sum() / n) + 1
    for _ in range(5):
        lr = compete(f, [[p] for p in sd], [q] * n, cst, lk)
        sd = [interior(lr == i) if (lr == i).any() else sd[i - 1] for i in range(1, n + 1)]
    return onepiece(compete(f, [[p] for p in sd], [q] * n, cst, lk), n, 0), sd

CTY = np.zeros((H, W), np.int16); info = []; cid = 0; SHAPES = {'plain': 0, 'long': 0, 'odd': 0}
for n in F:
    ys_, xs_ = np.nonzero(F[n]); y0, y1, x0, x1 = max(ys_.min() - 3, 0), min(ys_.max() + 4, H), max(xs_.min() - 3, 0), min(xs_.max() + 4, W)
    f = F[n][y0:y1, x0:x1]; cst = cost[y0:y1, x0:x1]; lk = lake[y0:y1, x0:x1]; bs = bstrip[n][y0:y1, x0:x1]; fbc = fb[y0:y1, x0:x1]
    Dl = lambda m: int((m & ~lk).sum()) * 4
    k = NC[n]; tot = GR[n] * .92 - NB[n] * 400; cs = tot / k
    rg = np.random.default_rng(sum(map(ord, OLDNAME.get(n, n))) * 7919)
    ncell = max(k + 2, round(Dl(f) / cs)); lr, sd = tile(f, ncell, rg, cst, lk)
    sx, sy = (SEAT[n][0] - x0, SEAT[n][1] - y0) if n in SEAT else interior(f)
    nb = BORDER.get(n, 0) if bs.any() else 0
    dfb = ndi.distance_transform_edt(~fbc) if bs.any() else None
    comp, ncomp = ndi.label(f); capa = {q_: Dl(comp == q_) for q_ in range(1, ncomp + 1)}
    cells = []
    for i in range(1, ncell + 1):
        c = lr == i; yy, xx = np.nonzero(c)
        if len(yy) == 0: continue
        cells.append(dict(i=i, a=Dl(c), comp=int(comp[c].max()), p=sd[i - 1], b=int((c & bs).sum()), ds=np.hypot(xx.mean() - sx, yy.mean() - sy), db=float(dfb[yy, xx].mean()) if bs.any() else 0, seat=bool(c[sy, sx])))
    def choose(order, m, picked):
        out = []
        for c in order:
            if len(out) >= m: break
            if c['a'] < 0.75 * cs: continue                                   # no slivers at the fief's tips
            used = sum(cs for p_ in picked + out if p_['comp'] == c['comp'])
            if capa[c['comp']] - used < 0.9 * cs: continue                      # room for a whole county on that piece of land
            out.append(c)
        return out
    if bs.any():   # border lords: counties to the rear; up to nb on the border, those touching it least
        inner = sorted([c for c in cells if c['b'] == 0 and not c['seat']], key=lambda c: -c['db'])
        edge = sorted([c for c in cells if c['b'] > 0 and not c['seat']], key=lambda c: c['b'])
        pick = choose(edge, nb, []); pick += choose(inner, k - len(pick), pick)
    else:
        pick = choose(sorted([c for c in cells if not c['seat']], key=lambda c: -c['ds']), k, [])
    assert len(pick) == k, (n, len(pick), k)
    # regrow: each county from its cell's middle to its own target size; the lord's land from the seat and the rest of the border
    w = rg.lognormal(0, .15, k); sizes = tot * SCALE[n] * w / w.sum()       # cells and picks use the unscaled size, so counties keep their places
    bcells = [c['i'] for c in pick if c['b']]
    # counties grow first (only against each other), kept off the seat and off the border except their own stretch
    block = np.zeros_like(f); yy, xx = np.ogrid[:f.shape[0], :f.shape[1]]; block |= (xx - sx) ** 2 + (yy - sy) ** 2 < 10 ** 2
    if bs.any(): block |= (dfb < 6) & ~np.isin(lr, bcells)
    seeds = [[c['p']] + ([(int(x), int(y)) for y, x in np.argwhere(bs & (lr == c['i']))] if c['b'] else []) for c in pick]
    lab = compete(f & ~block, seeds, [int(s_ / 4) for s_ in sizes], cst, lk)
    # no hole filling for the lord: undo the nearest-owner fill, then everything not a county is the lord's
    lab = onepiece(lab, k, 0)
    # shape variety: each county grows in its own metric. Most are ordinary; some are stretched along a random
    # direction; some follow their own coarse noise and come out lobed and irregular
    rs = np.random.default_rng(sum(map(ord, OLDNAME.get(n, n))) * 31)
    dirmul, cstj = [], []
    for j in range(k):
        kind = rs.choice(['plain', 'long', 'odd'], p=[.55, .27, .18]); SHAPES[kind] += 1
        th = rs.uniform(0, np.pi); a = rs.uniform(2.0, 4.0) if kind == 'long' else 1.0
        t = np.array([np.cos(th), np.sin(th)]); nv = np.array([-t[1], t[0]])
        dirmul.append([np.sqrt((np.dot((dx, dy), t) / np.hypot(dx, dy)) ** 2 / a + (np.dot((dx, dy), nv) / np.hypot(dx, dy)) ** 2 * a) for dx, dy, _ in N8])
        if kind == 'odd':
            nz = ndi.gaussian_filter(rs.random(f.shape), rs.uniform(3, 6)) + .6 * ndi.gaussian_filter(rs.random(f.shape), 1.5)
            nz = (nz - nz.min()) / (nz.max() - nz.min()); cstj.append(cst * (0.3 + 6 * nz ** 3))
        else: cstj.append(cst)
    rad = [np.sqrt(z_ / cs) for z_ in sizes]                      # bigger targets spread faster, so no county is shut in by its neighbours
    for _round in range(6):                                          # a county left >5% short gets a head start and the growth is redone
        lab2 = np.zeros_like(lab); cnt_ = [0] * k; pq = []
        for j in range(k):
            for x, y in seeds[j]: pq.append((0.0, j, x, y))
        heapq.heapify(pq)
        while pq:
            d, j, x, y = heapq.heappop(pq)
            if lab2[y, x] or cnt_[j] * 4 >= sizes[j] or block[y, x]: continue
            lab2[y, x] = j + 1; cnt_[j] += 0 if lk[y, x] else 1
            dm_, cj = dirmul[j], cstj[j]
            for q_, (dx, dy, wt) in enumerate(N8):
                X, Y = x + dx, y + dy
                if 0 <= X < f.shape[1] and 0 <= Y < f.shape[0] and f[Y, X] and not block[Y, X] and not lab2[Y, X]: heapq.heappush(pq, (d + wt * dm_[q_] * cj[Y, X] / rad[j], j, X, Y))
        short = [j for j in range(k) if cnt_[j] * 4 < 0.95 * sizes[j]]
        if not short: break
        for j in short: rad[j] *= 1.3
    lab = onepiece(lab2, k, 0); lab[f & (lab == 0)] = k + 1
    # small pockets of the lord's land shut in between counties (not the seat, not on the border) join the smallest neighbouring county
    l4, n4 = ndi.label(lab == k + 1)
    for q_ in range(1, n4 + 1):
        pk = l4 == q_
        if pk[sy, sx] or (pk & bs).any() or Dl(pk) > 600: continue
        nbr = np.unique(lab[ndi.binary_dilation(pk) & ~pk]); nbr = [v for v in nbr if 0 < v <= k]
        if nbr: lab[pk] = min(nbr, key=lambda v: Dl(lab == v))
    full = np.zeros((H, W), np.int16); full[y0:y1, x0:x1] = lab
    dm = lab == k + 1
    for j in range(1, k + 1):
        cid += 1; m = full == j; CTY[m] = cid
        info.append((cid, n, j, D(m), round(sizes[j - 1]), int((lab == j)[bs].sum())))
    ca = [c[3] for c in info if c[1] == n]
    msg = f'{n:8s} counties {k:2d} avg {np.mean(ca):5,.0f} (target {cs * SCALE[n]:5,.0f}) range {min(ca):,}-{max(ca):,}; lord shows {Dl(dm) / Dl(f):.0%} (target {1 - tot * SCALE[n] / Dl(f):.0%}); lord pieces {ndi.label(dm)[1]}'
    if bs.any(): msg += f'; border counties {sum(1 for c in info if c[1] == n and c[5])} (allowed {nb}); lord holds {int((bs & dm).sum()) / int(bs.sum()):.0%} of border'
    print(msg, flush=True)
print('shapes:', SHAPES)
a = np.array([c[3] for c in info])
print(f'counties {len(info)}; avg {a.mean():,.0f} km2, min {a.min():,} max {a.max():,}; short of target by >10%:',
      [(c[1], c[2], c[3], c[4]) for c in info if c[3] < .9 * c[4]])
import json, os
if os.path.exists('county_numbers.json'):                          # fixed numbers: C1-C188 as first published
    FIX = json.load(open('county_numbers.json')); NUM = {c[0]: FIX[f'{c[1]}|{c[2]}'] for c in info}
else:                                                               # first run: north to south, west to east (bands of 60 px)
    cen = {c[0]: np.argwhere(CTY == c[0]).mean(0) for c in info}
    order = sorted(cen, key=lambda i: (int(cen[i][0] // 60), cen[i][1]))
    NUM = {cid_: j for j, cid_ in enumerate(order, 1)}
info = [(NUM[c[0]],) + tuple(c[1:]) for c in info]
CTY = np.where(CTY > 0, np.vectorize(lambda v: NUM.get(v, 0))(CTY), 0).astype(np.int16)
info.sort()
np.savez_compressed('counties.npz', CTY=CTY, info=np.array([(c[0], c[2], c[3], c[4], c[5]) for c in info]), names=np.array([c[1] for c in info]))
# ---- render
from PIL import Image, ImageDraw, ImageFont
S = g['S']; X0, Y0, PS = g['X0'], g['Y0'], g['PS']
pv = Image.open(S + '/veyland/kingdom26/kid-preview.jpg').convert('RGBA')
col = np.zeros((pv.height, pv.width, 4), np.uint8)
def paint(m, fill, line, ew=2):
    ys, xs = np.nonzero(m); px = ((xs - X0) * PS).astype(int); py = ((ys - Y0) * PS).astype(int)
    ok = (px >= 0) & (px < pv.width) & (py >= 0) & (py < pv.height)
    q = np.zeros((pv.height, pv.width), bool); q[py[ok], px[ok]] = True
    q = ndi.binary_closing(ndi.binary_dilation(q, iterations=1), iterations=2)
    col[q] = fill; col[q & ~ndi.binary_erosion(q, iterations=ew)] = line
RANK = lambda n: 'arch' if n == 'Archduke' else 'duke' if n.startswith('Duke') else 'marg' if n[0] in 'SEN' else 'marq'
FILL = {'arch': ((150, 40, 170), (90, 10, 110)), 'duke': ((30, 150, 60), (10, 80, 25)), 'marg': ((200, 40, 40), (120, 10, 10)), 'marq': ((40, 90, 210), (10, 40, 120))}
labels = []
for n, f in F.items():
    fc, lc = FILL[RANK(n)]; paint(f, fc + (115,), lc + (255,), 3); labels.append((n.replace('Archduke', 'ARCHDUCHY').replace('Duke', 'DUCHY'), f, lc, 26))
crown = own_all == 40; cc = Z['ccounties']
paint(crown, (255, 215, 0, 150), (150, 95, 0, 255), 3); labels.append(('CROWN', crown, (120, 70, 0), 26))
for i_ in range(1, int(cc.max()) + 1): paint(cc == i_, (230, 160, 20, 175), (110, 60, 0, 255), 2)
for j, nm in enumerate(['C1', 'Pal M', 'Pal L', 'Pal N', 'Pal H']):
    paint(own_all == 41 + j, (235, 175, 40, 170), (120, 80, 0, 255)); labels.append(({'Pal M': 'PC1', 'Pal H': 'PC2', 'Pal N': 'PC3', 'Pal L': 'PC4', 'C1': 'PC5'}[nm], own_all == 41 + j, (120, 80, 0), 20))
for i_ in range(1, int(cc.max()) + 1): labels.append((f'CC{i_}', cc == i_, (110, 60, 0), 14))
for c in info:
    fc, lc = FILL[RANK(c[1])]; m = CTY == c[0]
    paint(m, tuple(int(v * .45 + 255 * .55) for v in fc) + (170,), (40, 40, 40, 255), 1)
img = Image.alpha_composite(pv, Image.fromarray(col, 'RGBA')); dr = ImageDraw.Draw(img)
for t, m, sc, fs in labels:
    F_ = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', fs)
    l2, n2 = ndi.label(m & (CTY == 0)); m = l2 == np.argmax(np.bincount(l2.ravel())[1:]) + 1
    dt = ndi.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1]; y, x = np.unravel_index(np.argmax(dt), dt.shape)
    dr.text(((x - X0) * PS, (y - Y0) * PS), t, font=F_, anchor='mm', fill='white', stroke_width=4, stroke_fill=sc)
FC_ = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 14)
for c in info:                                                    # county tags: C + number, at each county's most interior point
    m = CTY == c[0]; ys, xs = np.nonzero(m); y0_, x0_ = ys.min(), xs.min()
    sub = m[y0_:ys.max() + 1, x0_:xs.max() + 1]
    dt = ndi.distance_transform_edt(np.pad(sub, 1))[1:-1, 1:-1]; y, x = np.unravel_index(np.argmax(dt), dt.shape)
    dr.text(((x + x0_ - X0) * PS, (y + y0_ - Y0) * PS), f'C{c[0]}', font=FC_, anchor='mm', fill=(25, 25, 25), stroke_width=2, stroke_fill=(255, 255, 255))
img.convert('RGB').save('scratchpad/counties.jpg', quality=88)
print('saved')
