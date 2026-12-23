# New layout: islands; 5 mainland palatinates +30%; 7 border margraviates = 25% of land; 1 eastern duchy
import io, contextlib, heapq, json
src = open('dots.py').read().split("S = g['S']; X0, Y0, PS")[0]
G = {'__name__': 'x'}
with contextlib.redirect_stdout(io.StringIO()): exec(compile(src, 'dots', 'exec'), G)
np = G['np']; ndi = G['ndi']; g = G['g']; Lw = G['Lw']; cost = G['cost']; N8 = G['N8']; main = G['main']; grow = G['grow']
H, W = Lw.shape
lake = ndi.binary_dilation(ndi.binary_opening(Lw == 2, iterations=2), iterations=2) & (Lw == 2)
D = lambda m: int((m & ~lake).sum()) * 4
isl = {nm: m for nm, w, m in g['ISL']}
TOTAL = D(main) + sum(D(m) for m in isl.values())
print(f'dry land {TOTAL:,}')
# ---- palatinates, each about 30% larger, regrown from their most interior point
pals = {}; taken = np.zeros((H, W), bool)
old = {n: m for n, w, m in g['PALS']}; old['C1'] = g['county']
for nm in ('C1', 'Pal M', 'Pal L', 'Pal N', 'Pal H'):
    m0 = old[nm]; tgt = 1.3 * D(m0)
    dt = ndi.distance_transform_edt(np.pad(m0, 1))[1:-1, 1:-1]; y, x = np.unravel_index(np.argmax(dt), dt.shape)
    MOVE = {'Pal H': (685, 262), 'Pal M': (325, 290)}                 # user: H north and a little east; M north-west of duchy N
    if nm in MOVE:
        tx_, ty_ = MOVE[nm]; rm_ = ndi.distance_transform_edt(main & ~taken & (Lw == 1))
        cy_, cx_ = np.nonzero(rm_ >= 6); k_ = np.argmin((cx_ - tx_) ** 2 + (cy_ - ty_) ** 2); x, y = int(cx_[k_]), int(cy_[k_])
        print(f'{nm} seat moved to ({x},{y})')
    av = main & ~taken; q = int(tgt / 4)
    for _ in range(8):
        m = grow((int(x), int(y)), q, av); a = D(m)
        if abs(a - tgt) / tgt < 0.01: break
        q = int(q * tgt / max(a, 1))
    pals[nm] = m; taken |= m
    print(f'{nm}: {D(m0):,} -> {a:,} km2 (+{100 * (a / D(m0) - 1):.0f}%)')
# ---- borders: 7 margraviates + 1 duchy (old E1-E3), grown inward together from their current land
M = {r[1]: r[5].copy() for r in g['rows'] if r[0] == 'M'}
regions = [('S1', M['S1']), ('S2', M['S2']), ('S3', M['S3']), ('S4', M['S4']), ('E1', M['E4']), ('N1', M['N1']), ('N2', M['N2']),
           ('DE', M['E1'] | M['E2'] | M['E3'])]
core = g['royal'] | g['grants']                                     # the capital's crown core: never a march
taken |= core
foreign = ~main & (Lw == 1)
for nm in isl: foreign &= ~isl[nm]
fb = ndi.binary_dilation(foreign, iterations=2)
blen = {nm: int((m & fb).sum()) for nm, m in regions}
print('foreign border px:', blen)
mt = 0.25 * TOTAL; ml = sum(v for k, v in blen.items() if k != 'DE')
DUKE_T = 0.0613 * TOTAL
CAP = 0.052 * TOTAL
quota = {nm: (DUKE_T if nm == 'DE' else mt * blen[nm] / ml) for nm, _ in regions}
def run(quota):
    lab = np.zeros((H, W), np.int8)
    for i, (nm, m) in enumerate(regions, 1): lab[m & ~taken] = i
    cnt = [D(lab == i + 1) / 4 for i in range(len(regions))]
    avail = main & ~taken
    pq = []
    for i in range(len(regions)):
        edge = (lab == i + 1) & ndi.binary_dilation(avail & (lab == 0), iterations=1)
        for y, x in np.argwhere(edge): heapq.heappush(pq, (0.0, i, int(x), int(y)))
    while pq:
        d, i, x, y = heapq.heappop(pq)
        if cnt[i] * 4 >= quota[regions[i][0]]: continue
        for dx, dy, w in N8:
            X, Y = x + dx, y + dy
            if 0 <= X < W and 0 <= Y < H and avail[Y, X] and lab[Y, X] == 0:
                lab[Y, X] = i + 1
                if not lake[Y, X]: cnt[i] += 1
                heapq.heappush(pq, (d + w * cost[Y, X], i, X, Y))
    # tidy: one piece each, fill pinholes
    for i in range(len(regions)):
        m = ndi.binary_fill_holes(lab == i + 1) & avail & (lab == 0) | (lab == i + 1)
        l2, n2 = ndi.label(m)
        if n2 > 1: m = l2 == np.argmax(np.bincount(l2.ravel())[1:]) + 1
        lab[(lab == i + 1) & ~m] = 0; lab[m] = i + 1
    return lab
def capq(quota, fixed=()):
    for _ in range(10):
        over = {nm: quota[nm] - CAP for nm in quota if nm != 'DE' and quota[nm] > CAP}
        if not over: return
        ex = sum(over.values())
        for nm in over: quota[nm] = CAP
        free_m = [nm for nm in quota if nm != 'DE' and nm not in over and nm not in fixed and quota[nm] < CAP]
        fl = sum(blen[nm] for nm in free_m)
        for nm in free_m: quota[nm] += ex * blen[nm] / fl
boxed = set()
capq(quota)
for it in range(6):
    lab = run(quota)
    got = {nm: D(lab == i + 1) for i, (nm, _) in enumerate(regions)}
    short = {nm: quota[nm] - got[nm] for nm in got if nm != 'DE' and got[nm] < 0.98 * quota[nm]}
    if not short: break
    free_m = [nm for nm in got if nm != 'DE' and nm not in short and nm not in boxed]
    deficit = sum(short.values()); fl = sum(blen[nm] for nm in free_m)
    for nm in short: quota[nm] = got[nm]
    for nm in free_m: quota[nm] += deficit * blen[nm] / fl
    boxed |= set(short); capq(quota, boxed)
    print(f'pass {it}: boxed in {list(short)}, {deficit:,.0f} km2 passed on')
# ---- shave S2's inland (northern) edge a little (8 km)
iS2 = [nm for nm, _ in regions].index('S2') + 1; SCx, SCy = g['SC']
inner = main & ~taken & (lab == 0)
dIn = ndi.distance_transform_edt(~inner)
need = 4                                                          # user: a tiny bit, 4 px = 8 km
print(f'second city to S2 before: {2 * ndi.distance_transform_edt(lab != iS2)[SCy, SCx]:.0f} km')
before = D(lab == iS2)
if need:
    cut = (lab == iS2) & (dIn <= need); lab[cut] = 0
    l2, n2 = ndi.label(lab == iS2)
    if n2 > 1: lab[(lab == iS2) & (l2 != np.argmax(np.bincount(l2.ravel())[1:]) + 1)] = 0
print(f'S2 shaved {need * 2:.0f} km off its inland edge: {before:,} -> {D(lab == iS2):,} km2; second city to S2 now: {2 * ndi.distance_transform_edt(lab != iS2)[SCy, SCx]:.0f} km')
# ---- crown lands round the capital: 13.2% of the land with the palatinates
CROWN_T = 0.132 * TOTAL - sum(D(m) for m in pals.values())
av = main & ~taken & (lab == 0) | core
CAPX, CAPY = 374, 690; q = int(CROWN_T / 4)
for _ in range(8):
    crown = grow((CAPX, CAPY), q, av); a = D(crown)
    if abs(a - CROWN_T) / CROWN_T < 0.005: break
    q = int(q * CROWN_T / max(a, 1))
# the unassigned tip north of S1 and west of the crown counties belongs to the crown (it becomes part of CC1's land)
iS1 = [nm for nm, _ in regions].index('S1') + 1
fr_ = (main & ~taken & (lab == 0) | core) & ~crown
lf, nf = ndi.label(fr_); tip = np.zeros_like(crown)
for k_ in range(1, nf + 1):
    m_ = lf == k_; ys_, xs_ = np.nonzero(m_)
    if xs_.mean() < 420 and (ndi.binary_dilation(m_, iterations=2) & (lab == iS1)).any() and (ndi.binary_dilation(m_, iterations=2) & crown).any(): tip |= m_
print(f'tip north of S1 added to the crown: {D(tip):,} km2')
if tip.any():                                                       # keep the crown at 13.2%: regrow the block that much smaller
    T2 = CROWN_T - D(tip); q = int(T2 / 4)
    for _ in range(8):
        crown = grow((CAPX, CAPY), q, av & ~tip); a = D(crown)
        if abs(a - T2) / T2 < 0.005: break
        q = int(q * T2 / max(a, 1))
    crown |= tip; a = D(crown)
print(f'crown lands round the capital {a:,} km2 (target {CROWN_T:,.0f}); with palatinates {a + sum(D(m) for m in pals.values()):,} = {100 * (a + sum(D(m) for m in pals.values())) / TOTAL:.2f}%')
# ---- crown border with S1 and S2: measure it
S12 = (lab == [nm for nm, _ in regions].index('S1') + 1) | (lab == [nm for nm, _ in regions].index('S2') + 1)
bord = crown & ndi.binary_dilation(S12, iterations=1)
_, nb = ndi.label(bord, structure=np.ones((3, 3)))
by_, bx_ = np.nonzero(bord)
# length: thin the band and count, 8-connected step ~ 1.2 px
bord4 = crown & ndi.binary_dilation(S12, structure=ndi.generate_binary_structure(2, 1))
blen_km = int(bord4.sum() * 2 * 1.08)
print(f'crown border with S1+S2: ~{blen_km} km, {nb} piece(s), x {bx_.min()}-{bx_.max()}')
# ---- crown counties along the border with S1 and S2: 6 x ~7,100 km2, carved from the crown lands
NCC = 6; CC_A = 7100
dS = ndi.distance_transform_edt(~S12)
lo_, hi_ = 0.0, 200.0
for _ in range(30):                                                  # band depth so that tip + band = NCC x CC_A
    mid = (lo_ + hi_) / 2; band = crown & ((dS <= mid) | tip)
    if D(band) < NCC * CC_A: lo_ = mid
    else: hi_ = mid
band = crown & ((dS <= hi_) | tip)
l2, n2 = ndi.label(band, structure=np.ones((3, 3)))
if n2 > 1: band = (l2 == np.argmax(np.bincount(l2.ravel())[1:]) + 1) | np.isin(l2, np.unique(l2[tip & (l2 > 0)]))
print(f'band depth {hi_ * 2:.0f} km, area {D(band):,}, tip inside: {bool((band & tip).sum() == tip.sum())}')
# distance along the band from its western end, then equal-area slices
bridge = ndi.binary_dilation(band, iterations=3) & main
by2, bx2 = np.nonzero(band); w0 = int(np.argmin(bx2)); gd = np.full(band.shape, np.inf)
pq = [(0.0, int(bx2[w0]), int(by2[w0]))]; gd[by2[w0], bx2[w0]] = 0
while pq:
    d_, x_, y_ = heapq.heappop(pq)
    if d_ > gd[y_, x_]: continue
    for dx, dy, w in N8:
        X, Y = x_ + dx, y_ + dy
        if bridge[Y, X] and d_ + w < gd[Y, X]: gd[Y, X] = d_ + w; heapq.heappush(pq, (d_ + w, X, Y))
tpos = gd[by2, bx2]; w_ = (~lake)[by2, bx2].astype(float)
o_ = np.argsort(tpos); cw = np.cumsum(w_[o_]); cuts = [cw[-1] * k / NCC for k in range(1, NCC)]
part = np.searchsorted(cuts, cw, side='right') + 1
ccl = np.zeros(band.shape, np.int16); ccl[by2[o_], bx2[o_]] = part
for i_ in range(1, NCC + 1):                                        # one piece each; strays to the neighbour
    l3, n3 = ndi.label(ccl == i_)
    if n3 > 1: keep = np.argmax(np.bincount(l3.ravel())[1:]) + 1; ccl[(l3 > 0) & (l3 != keep)] = 0
hole = band & (ccl == 0)
if hole.any():
    ix_ = ndi.distance_transform_edt(ccl == 0, return_distances=False, return_indices=True); ccl[hole] = ccl[ix_[0][hole], ix_[1][hole]]
order_c = sorted(range(1, NCC + 1), key=lambda i_: np.nonzero(ccl == i_)[1].mean())   # number west to east
ccounties = np.zeros_like(ccl)
for new_, old_ in enumerate(order_c, 1): ccounties[ccl == old_] = new_
print('crown counties (km2):', [D(ccounties == i_) for i_ in range(1, NCC + 1)], 'total', D(ccounties > 0), f'= {100 * D(ccounties > 0) / D(crown):.0f}% of the crown block')
print('crown block left for the demesne and the small fiefs:', D(crown & (ccounties == 0)))
# ---- a duchy in the north, same size as the eastern one
av2 = main & ~taken & (lab == 0) & ~crown
room = ndi.distance_transform_edt(av2); room[330:, :] = 0
y, x = np.unravel_index(np.argmax(room), room.shape)
tx_, ty_ = 476, 354                                                 # approved seat (moved ~85 km south-east by the user)
cy_, cx_ = np.nonzero(av2 & (ndi.distance_transform_edt(av2) >= 8)); k_ = np.argmin((cx_ - tx_) ** 2 + (cy_ - ty_) ** 2)
x, y = int(cx_[k_]), int(cy_[k_]); q = int(DUKE_T / 4)
for _ in range(8):
    dn = grow((int(x), int(y)), q, av2); a = D(dn)
    if abs(a - DUKE_T) / DUKE_T < 0.005: break
    q = int(q * DUKE_T / max(a, 1))
print(f'northern duchy: seat ({x},{y}), {a:,} km2 ({100 * a / TOTAL:.2f}%)')
# ---- third duchy round the centre of the kingdom, same size
av3 = av2 & ~dn
my_, mx_ = np.nonzero(main); tx_, ty_ = mx_.mean(), my_.mean()
cy_, cx_ = np.nonzero(av3 & (Lw == 1) & (ndi.distance_transform_edt(av3) >= 10)); k_ = np.argmin((cx_ - tx_) ** 2 + (cy_ - ty_) ** 2)
x, y = int(cx_[k_]), int(cy_[k_]); DC_T = 0.0601 * TOTAL; q = int(DC_T / 4)
for _ in range(8):
    dc = grow((x, y), q, av3); a = D(dc)
    if abs(a - DC_T) / DC_T < 0.002: break
    q = int(q * DC_T / max(a, 1))
print(f'central duchy: kingdom centre ({tx_:.0f},{ty_:.0f}), seat ({x},{y}), {a:,} km2 ({100 * a / TOTAL:.2f}%)')
# ---- the 16 mainland marquisates: tile all land still free, sizes varied (lognormal, sd ~20%)
NQ = 16; rq = np.random.default_rng(16)
freeq = (main & ~taken & (lab == 0) | core) & ~crown & ~dn & ~dc
for m_ in pals.values(): freeq &= ~m_
avgq = D(freeq) / NQ
lq, nq_ = ndi.label(freeq); comp = [(k_, D(lq == k_)) for k_ in range(1, nq_ + 1)]
big_c = [(k_, a_) for k_, a_ in comp if a_ >= 0.35 * avgq]
print(f'free land {D(freeq):,} km2 in {nq_} pieces; {len(big_c)} big enough for a marquisate; avg target {avgq:,.0f}')
# seats per piece in proportion to area (largest remainder), at least 1
tot_b = sum(a_ for _, a_ in big_c); raw = [NQ * a_ / tot_b for _, a_ in big_c]; nseat = [max(1, int(r_)) for r_ in raw]
while sum(nseat) < NQ: j_ = int(np.argmax([r_ - n_ for r_, n_ in zip(raw, nseat)])); nseat[j_] += 1
while sum(nseat) > NQ: j_ = int(np.argmax([n_ - r_ for r_, n_ in zip(raw, nseat)])); nseat[j_] -= 1
mq = np.zeros(freeq.shape, np.int16); qn = 0
for (k_, a_), n_ in zip(big_c, nseat):
    pc = lq == k_; rmq = ndi.distance_transform_edt(pc); cand = np.argwhere(rmq >= 5)
    if len(cand) == 0: cand = np.argwhere(pc)
    sd_ = [tuple(map(int, cand[rq.integers(len(cand))][::-1]))]; dd_ = (cand[:, 1] - sd_[0][0]) ** 2 + (cand[:, 0] - sd_[0][1]) ** 2
    while len(sd_) < n_:
        j_ = int(np.argmax(dd_)); sd_.append((int(cand[j_][1]), int(cand[j_][0]))); dd_ = np.minimum(dd_, (cand[:, 1] - cand[j_][1]) ** 2 + (cand[:, 0] - cand[j_][0]) ** 2)
    for _ in range(4):                                              # relax: move each seat to the middle of its area
        lab_r = G['compete'](pc, sd_, [int(pc.sum() / n_)] * n_, cost)
        nsd = []
        for i_ in range(1, n_ + 1):
            cell = lab_r == i_
            if not cell.any(): nsd.append(sd_[i_ - 1]); continue
            dtc = ndi.distance_transform_edt(np.pad(cell, 1))[1:-1, 1:-1]; yy_, xx_ = np.unravel_index(np.argmax(dtc), dtc.shape); nsd.append((int(xx_), int(yy_)))
        sd_ = nsd
    wts = rq.lognormal(0, 0.2, n_); wts = wts / wts.sum()
    lab_q = G['compete'](pc, sd_, [int(pc.sum() * w_) for w_ in wts], cost)
    for i_ in range(1, n_ + 1):
        l3, n3 = ndi.label(lab_q == i_)
        if n3 > 1: keep = np.argmax(np.bincount(l3.ravel())[1:]) + 1; lab_q[(l3 > 0) & (l3 != keep)] = 0
    h_ = pc & (lab_q == 0)
    if h_.any(): ix_ = ndi.distance_transform_edt(lab_q == 0, return_distances=False, return_indices=True); lab_q[h_] = lab_q[ix_[0][h_], ix_[1][h_]]
    for i_ in range(1, n_ + 1): qn += 1; mq[pc & (lab_q == i_)] = qn
# ---- one owner map; every scrap of free land left goes to its nearest neighbour
own_all = np.zeros(freeq.shape, np.int16)
own_all[lab > 0] = lab[lab > 0]; own_all[crown] = 40
for j_, m_ in enumerate(pals.values()): own_all[m_] = 41 + j_
own_all[dn] = 50; own_all[dc] = 51; own_all[mq > 0] = 100 + mq[mq > 0]
hole = main & (own_all == 0)
print(f'scraps given to neighbours: {D(hole):,} km2')
if hole.any(): ix_ = ndi.distance_transform_edt(own_all == 0, return_distances=False, return_indices=True); own_all[hole] = own_all[ix_[0][hole], ix_[1][hole]]
own_all[~main] = 0
for i_ in range(1, len(regions) + 1): lab[(own_all == i_)] = i_
crown = own_all == 40
for j_, k_ in enumerate(list(pals)): pals[k_] = own_all == 41 + j_
dn = own_all == 50; dc = own_all == 51
mqf = np.where(own_all > 100, own_all - 100, 0)
cen_q = [(np.nonzero(mqf == i_)[0].mean(), np.nonzero(mqf == i_)[1].mean()) for i_ in range(1, NQ + 1)]
oq = sorted(range(NQ), key=lambda i_: (int(cen_q[i_][0] // 120), cen_q[i_][1]))       # number north to south, west to east
mqn = np.zeros_like(mqf)
for new_, old_ in enumerate(oq, 1): mqn[mqf == old_ + 1] = new_
# ---- user: Duchy E, E1 and N2 each take ~5,000 km2 from M15, growing in from their shared borders
m15 = mqn == 15; GIVE_T = {8: 5000, 5: 3000, 7: 5000}; takers = [8, 5, 7]                   # lab ids: DE, E1, N2
cnt_ = {t: 0 for t in takers}; pq = []
for t in takers:
    for y_, x_ in np.argwhere(m15 & ndi.binary_dilation(own_all == t, iterations=1)): heapq.heappush(pq, (0.0, t, int(x_), int(y_)))
got_ = np.zeros(m15.shape, np.int16)
while pq:
    d_, t, x_, y_ = heapq.heappop(pq)
    if got_[y_, x_] or cnt_[t] * 4 >= GIVE_T[t]: continue
    got_[y_, x_] = t
    if not lake[y_, x_]: cnt_[t] += 1
    for dx, dy, w in N8:
        X, Y = x_ + dx, y_ + dy
        if m15[Y, X] and not got_[Y, X]: heapq.heappush(pq, (d_ + w * cost[Y, X], t, X, Y))
for t in takers:
    own_all[got_ == t] = t; lab[got_ == t] = t; mqn[got_ == t] = 0
l4, n4 = ndi.label(mqn == 15)                                      # M15 stays in one piece
if n4 > 1:
    keep = np.argmax(np.bincount(l4.ravel())[1:]) + 1; stray = (l4 > 0) & (l4 != keep)
    ix_ = ndi.distance_transform_edt(~(np.isin(own_all, takers) & ~stray), return_distances=False, return_indices=True)
    own_all[stray] = own_all[ix_[0][stray], ix_[1][stray]]; mqn[stray] = 0
    for t in takers: lab[stray & (own_all == t)] = t
    print('M15 cut-off piece', D(stray), 'km2 went to', {int(k): D(stray & (own_all == k)) for k in np.unique(own_all[stray])})
print('taken from M15 (km2):', {[nm for nm, _ in regions][t - 1]: D(got_ == t) for t in takers})
qa = [D(mqn == i_) for i_ in range(1, NQ + 1)]
print('marquisates M1-M16 (km2):', qa)
print(f'mainland marquisates: avg {np.mean(qa):,.0f} km2 ({100 * np.mean(qa) / TOTAL:.2f}%), largest {max(qa):,} (M{int(np.argmax(qa)) + 1}, {100 * max(qa) / TOTAL:.2f}%), smallest {min(qa):,} (M{int(np.argmin(qa)) + 1}, {100 * min(qa) / TOTAL:.2f}%)')
print(f'crown now {D(crown) + sum(D(m_) for m_ in pals.values()):,} = {100 * (D(crown) + sum(D(m_) for m_ in pals.values())) / TOTAL:.2f}% ; duchies N {D(dn):,} C {D(dc):,}')
area = {nm: D(lab == i + 1) for i, (nm, _) in enumerate(regions)}
ma = sum(v for k, v in area.items() if k != 'DE')
for k, v in area.items(): print(f'{k}: {v:,} km2 ({100 * v / TOTAL:.2f}%)')
print(f'margraviates together {ma:,} km2 = {100 * ma / TOTAL:.2f}% (target 25%)')
big = isl['AD2'] | isl['Pal'] | isl['Q23']
print(f'island archduchy {D(big):,} ({100 * D(big) / TOTAL:.2f}%), Q24 {D(isl["Q24"]):,}, Q25 {D(isl["Q25"]):,}')
pt = sum(D(m) for m in pals.values()); print(f'palatinates {pt:,} ({100 * pt / TOTAL:.2f}%)')
free = main & (own_all == 0); print(f'mainland still unassigned {D(free):,} ({100 * D(free) / TOTAL:.2f}%)')
np.savez_compressed('fiefs2.npz', own_all=own_all, mqn=mqn, lab=lab, crown=crown, ccounties=ccounties, dn=dn, dc=dc, **{k.replace(' ', '_'): v for k, v in pals.items()}, big=big)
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
    return q
labels = []
for i, (nm, _) in enumerate(regions, 1):
    m = lab == i
    paint(m, (30, 150, 60, 125) if nm == 'DE' else (200, 40, 40, 120), (10, 80, 25, 255) if nm == 'DE' else (120, 10, 10, 255))
    labels.append(('DUCHY E' if nm == 'DE' else nm, m, (10, 80, 25) if nm == 'DE' else (120, 10, 10)))
hq = paint(crown, (255, 215, 0, 150), (150, 95, 0, 255), 3); labels.append(('CROWN LANDS', crown, (120, 70, 0)))
for i_ in range(1, int(ccounties.max()) + 1):
    paint(ccounties == i_, (230, 160, 20, 175), (110, 60, 0, 255), 2); labels.append((f'CC{i_}', ccounties == i_, (110, 60, 0)))
for i_ in range(1, NQ + 1):
    paint(mqn == i_, (40, 90, 210, 115), (10, 40, 120, 255)); labels.append((f'M{i_}', mqn == i_, (10, 40, 120)))
paint(dn, (30, 150, 60, 125), (10, 80, 25, 255)); labels.append(('DUCHY N', dn, (10, 80, 25)))
paint(dc, (30, 150, 60, 125), (10, 80, 25, 255)); labels.append(('DUCHY C', dc, (10, 80, 25)))
for nm, m in pals.items():
    paint(m, (235, 175, 40, 170), (120, 80, 0, 255)); labels.append(({'Pal M': 'PC1', 'Pal H': 'PC2', 'Pal N': 'PC3', 'Pal L': 'PC4', 'C1': 'PC5'}[nm], m, (120, 80, 0)))   # palatinates PC1-PC5, north to south
paint(big, (150, 40, 170, 125), (90, 10, 110, 255)); labels.append(('ARCHDUCHY', big, (90, 10, 110)))
for nm in ('Q24', 'Q25'):
    paint(isl[nm], (40, 90, 210, 120), (10, 40, 120, 255)); labels.append(({'Q24': 'M17', 'Q25': 'M18'}[nm], isl[nm], (10, 40, 120)))
img = Image.alpha_composite(pv, Image.fromarray(col, 'RGBA')); dr = ImageDraw.Draw(img)
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 28)
for t, m, sc in labels:
    l2, n2 = ndi.label(m); m = l2 == np.argmax(np.bincount(l2.ravel())[1:]) + 1
    dt = ndi.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1]; y, x = np.unravel_index(np.argmax(dt), dt.shape)
    dr.text(((x - X0) * PS, (y - Y0) * PS), t, font=F, anchor='mm', fill='white', stroke_width=4, stroke_fill=sc)
pass
img.convert('RGB').save('scratchpad/fiefs2.jpg', quality=88)
print('saved')
