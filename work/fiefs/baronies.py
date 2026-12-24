# Baronies under each great lord (run after counties.py).
# 1. slices of the lord's land cut off from the rest by counties are filled entirely with baronies;
# 2. the rest lie in loose clusters of 2-4 spread over the lord's main land;
# 3. never on an active border (margraves and Duke E keep a clear band along it), never at the seat.
import io, contextlib, json, os
src = open('counties.py').read(); src = src[:src.index("CTY = np.zeros((H, W), np.int16); info = []")]
G = {'__name__': 'x'}
with contextlib.redirect_stdout(io.StringIO()): exec(compile(src, 'counties_head', 'exec'), G)
globals().update({k: v for k, v in G.items() if not k.startswith('__')})
CZ = np.load('counties.npz'); CTY = CZ['CTY']
BS = 400                                   # average barony, km2
BAR = np.zeros((H, W), np.int16); binfo = []; bid = 0
for n in F:
    ys_, xs_ = np.nonzero(F[n]); y0, y1, x0, x1 = max(ys_.min() - 3, 0), min(ys_.max() + 4, H), max(xs_.min() - 3, 0), min(xs_.max() + 4, W)
    f = F[n][y0:y1, x0:x1]; cst = cost[y0:y1, x0:x1]; lk = lake[y0:y1, x0:x1]; bs = bstrip[n][y0:y1, x0:x1]; fbc = fb[y0:y1, x0:x1]
    cm = (CTY[y0:y1, x0:x1] > 0) & f; dem = f & ~cm
    Dl = lambda m: int((m & ~lk).sum()) * 4
    sx, sy = (SEAT[n][0] - x0, SEAT[n][1] - y0) if n in SEAT else interior(f)
    rg = np.random.default_rng(sum(map(ord, OLDNAME.get(n, n))) * 104729)
    lab = np.zeros(f.shape, np.int16); nlab = 0; kinds = []
    # 1. cut-off slices
    l, k = ndi.label(dem); near = ndi.binary_dilation(cm)
    main = np.zeros_like(f)
    for i in range(1, k + 1):
        p = l == i
        if p[sy, sx] or (p & bs).any() or not (p & near).any(): main |= p; continue
        m_ = max(1, round(Dl(p) / BS))
        cells = tile(p, m_, rg, cst, lk)[0] if m_ > 1 else p.astype(np.int16)
        for j in range(1, m_ + 1): nlab += 1; lab[cells == j] = nlab; kinds.append('slice')
    nsl = nlab; R = NB[n] - nsl
    # 2. the rest, in the main land: tile it into barony-sized cells, pick them spread out
    if R > 0:
        yy, xx = np.ogrid[:f.shape[0], :f.shape[1]]
        zone = main & ((xx - sx) ** 2 + (yy - sy) ** 2 >= 15 ** 2)
        if bs.any(): zone &= ndi.distance_transform_edt(~fbc) >= 10           # 20 km clear of the active border
        nc = max(R + 1, round(Dl(zone) / BS))
        cells, sd = tile(zone, nc, rg, cst, lk)
        # loose clusters of 2-4 (a few single), spread over the lord's main land: each cluster starts at the cell
        # farthest from the seat and from the clusters already placed (with jitter), then grows into neighbouring cells
        cen_, ok_ = {}, []
        for j in range(1, nc + 1):
            c = cells == j
            if Dl(c) < 0.5 * BS: continue
            yy_, xx_ = np.nonzero(c); cen_[j] = (xx_.mean(), yy_.mean()); ok_.append(j)
        adj = {j: set() for j in ok_}
        for A_, B_ in ((cells[:, 1:], cells[:, :-1]), (cells[1:, :], cells[:-1, :])):
            mm = (A_ != B_) & (A_ > 0) & (B_ > 0)
            for p_, q_ in set(zip(A_[mm].tolist(), B_[mm].tolist())):
                if p_ in adj and q_ in adj: adj[p_].add(q_); adj[q_].add(p_)
        sizes_c = []
        while sum(sizes_c) < R: sizes_c.append(int(rg.choice([1, 2, 3, 4], p=[.12, .30, .33, .25])))
        sizes_c[-1] -= sum(sizes_c) - R
        free = set(ok_); P_ = np.array([cen_[j] for j in ok_]); dmin = np.hypot(P_[:, 0] - sx, P_[:, 1] - sy)
        idx = {j: i for i, j in enumerate(ok_)}; carry = 0
        for want in sizes_c:
            want += carry; carry = 0
            if not free: break
            sc_ = np.where([j in free for j in ok_], dmin * rg.uniform(0.6, 1.0, len(ok_)), -1)
            j0 = ok_[int(np.argmax(sc_))]; cl = [j0]; free.discard(j0)
            while len(cl) < want:
                nb_ = [q for c_ in cl for q in adj[c_] if q in free]
                if not nb_: carry = want - len(cl); break
                q = nb_[int(rg.integers(len(nb_)))]; cl.append(q); free.discard(q)
            for j in cl:
                nlab += 1; lab[cells == j] = nlab; kinds.append('main')
                dmin = np.minimum(dmin, np.hypot(P_[:, 0] - cen_[j][0], P_[:, 1] - cen_[j][1]))
    full = np.zeros((H, W), np.int16); full[y0:y1, x0:x1] = lab
    for j in range(1, nlab + 1):
        bid += 1; m = full == j; BAR[m] = bid
        binfo.append((bid, n, j, D(m), kinds[j - 1], int((lab == j)[bs].sum())))
    a = [b[3] for b in binfo if b[1] == n]
    print(f'{n:8s} baronies {nlab:3d} (planned {NB[n]:3d}; {nsl} in cut-off slices) avg {np.mean(a):4.0f} km2 range {min(a)}-{max(a)}; on active border: {sum(1 for b in binfo if b[1] == n and b[5])}', flush=True)
# numbers B1-B615, north to south and west to east (bands of 30 px)
import json, os
if os.path.exists('barony_numbers.json'):                           # fixed numbers: B1-B615 as first pinned
    FIXB = json.load(open('barony_numbers.json')); NUM = {b[0]: FIXB[f'{b[1]}|{b[2]}'] for b in binfo}
else:
    cen = {b[0]: np.argwhere(BAR == b[0]).mean(0) for b in binfo}
    order = sorted(cen, key=lambda i: (int(cen[i][0] // 30), cen[i][1])); NUM = {o: j for j, o in enumerate(order, 1)}
binfo = sorted([(NUM[b[0]],) + tuple(b[1:]) for b in binfo])
lut = np.zeros(bid + 1, np.int16)
for o, j in NUM.items(): lut[o] = j
BAR = lut[BAR]
a = np.array([b[3] for b in binfo])
print(f'baronies {len(binfo)}; total {a.sum():,} km2; avg {a.mean():.0f}, min {a.min()} max {a.max()}; in slices {sum(1 for b in binfo if b[4] == "slice")}')
tb = 0; mainb = [b for b in binfo if b[4] == 'main']
for b in mainb:
    m = BAR == b[0]; ring = ndi.binary_dilation(m) & ~m
    tb += bool((BAR[ring] > 0).any())
print(f'main-land baronies touching another barony: {tb} of {len(mainb)} ({tb / len(mainb):.0%})')
np.savez_compressed('baronies.npz', BAR=BAR, info=np.array([(b[0], b[2], b[3], b[5]) for b in binfo]), names=np.array([b[1] for b in binfo]), kinds=np.array([b[4] for b in binfo]))
# ---- render: counties pale, baronies a middle tint; a 2x copy carries the tags
from PIL import Image, ImageDraw, ImageFont
S = g['S']; X0, Y0, PS = g['X0'], g['Y0'], g['PS']
own_all = Z['own_all']; cc = Z['ccounties']
RANK = lambda n: 'arch' if n == 'Archduke' else 'duke' if n.startswith('Duke') else 'marg' if n[0] in 'SEN' else 'marq'
FILL = {'arch': ((150, 40, 170), (90, 10, 110)), 'duke': ((30, 150, 60), (10, 80, 25)), 'marg': ((200, 40, 40), (120, 10, 10)), 'marq': ((40, 90, 210), (10, 40, 120))}
PC = {'Pal M': 'PC1', 'Pal H': 'PC2', 'Pal N': 'PC3', 'Pal L': 'PC4', 'C1': 'PC5'}
for SC_, out, tags in ((1, 'scratchpad/baronies.jpg', False), (2, 'scratchpad/baronies-tags.jpg', True)):
    pv = Image.open(S + '/veyland/kingdom26/kid-preview.jpg').convert('RGBA')
    if SC_ != 1: pv = pv.resize((pv.width * SC_, pv.height * SC_), Image.LANCZOS)
    col = np.zeros((pv.height, pv.width, 4), np.uint8); P = PS * SC_
    def paint(m, fill, line, ew=2):
        ys, xs = np.nonzero(m); px = ((xs - X0) * P).astype(int); py = ((ys - Y0) * P).astype(int)
        ok = (px >= 0) & (px < pv.width) & (py >= 0) & (py < pv.height)
        q = np.zeros((pv.height, pv.width), bool); q[py[ok], px[ok]] = True
        q = ndi.binary_closing(ndi.binary_dilation(q, iterations=SC_), iterations=2 * SC_)
        col[q] = fill; col[q & ~ndi.binary_erosion(q, iterations=ew)] = line
    labels = []
    for n, f in F.items():
        fc, lc = FILL[RANK(n)]; paint(f, fc + (115,), lc + (255,), 3 * SC_); labels.append((n.replace('Archduke', 'ARCHDUCHY').replace('Duke', 'DUCHY'), f, lc, 26 * SC_))
    crown = own_all == 40
    paint(crown, (255, 215, 0, 150), (150, 95, 0, 255), 3 * SC_); labels.append(('CROWN', crown, (120, 70, 0), 26 * SC_))
    for i_ in range(1, int(cc.max()) + 1): paint(cc == i_, (230, 160, 20, 175), (110, 60, 0, 255), 2 * SC_); labels.append((f'CC{i_}', cc == i_, (110, 60, 0), 14 * SC_))
    for j, nm in enumerate(['C1', 'Pal M', 'Pal L', 'Pal N', 'Pal H']):
        paint(own_all == 41 + j, (235, 175, 40, 170), (120, 80, 0, 255)); labels.append((PC[nm], own_all == 41 + j, (120, 80, 0), 20 * SC_))
    for r, n in zip(CZ['info'], CZ['names']):
        fc, lc = FILL[RANK(str(n))]; paint(CTY == r[0], tuple(int(v * .45 + 255 * .55) for v in fc) + (170,), (40, 40, 40, 255), SC_)
    for b in binfo:
        fc, lc = FILL[RANK(b[1])]; paint(BAR == b[0], tuple(int(v * .75 + 255 * .25) for v in fc) + (150,), lc + (220,), SC_)
    img = Image.alpha_composite(pv, Image.fromarray(col, 'RGBA')); dr = ImageDraw.Draw(img)
    def tag(m, t, fs, fill, stroke, sw):
        ys, xs = np.nonzero(m); ya, xa = ys.min(), xs.min(); sub = m[ya:ys.max() + 1, xa:xs.max() + 1]
        dt = ndi.distance_transform_edt(np.pad(sub, 1))[1:-1, 1:-1]; y, x = np.unravel_index(np.argmax(dt), dt.shape)
        dr.text(((x + xa - X0) * P, (y + ya - Y0) * P), t, font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', fs), anchor='mm', fill=fill, stroke_width=sw, stroke_fill=stroke)
    for t, m, sc, fs in labels:
        l2, n2 = ndi.label(m & (CTY == 0) & (BAR == 0))
        if n2 == 0: continue
        tag(l2 == np.argmax(np.bincount(l2.ravel())[1:]) + 1, t, fs, 'white', sc, 4)
    for r in CZ['info']: tag(CTY == r[0], f'C{r[0]}', 14 * SC_ if not tags else 22, (25, 25, 25), (255, 255, 255), 2)
    if tags:
        for b in binfo: tag(BAR == b[0], f'B{b[0]}', 11, (255, 255, 255), (30, 30, 30), 2)
    img.convert('RGB').save(out, quality=88)
print('saved')
