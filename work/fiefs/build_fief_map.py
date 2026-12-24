# Build the Atlas map "Edric's kingdom - fiefs": a copy of the kingdom region map with every territory as a filled
# shape (great fiefs, crown lands, palatinates, crown counties, counties, baronies) and their tags.
import io, contextlib, json, copy
from skimage import measure
src = open('counties.py').read(); src = src[:src.index("CTY = np.zeros((H, W), np.int16); info = []")]
G = {'__name__': 'x'}
with contextlib.redirect_stdout(io.StringIO()): exec(compile(src, 'counties_head', 'exec'), G)
globals().update({k: v for k, v in G.items() if not k.startswith('__')})
CZ = np.load('counties.npz'); CTY = CZ['CTY']; BZ = np.load('baronies.npz'); BAR = BZ['BAR']
own_all = Z['own_all']; cc = Z['ccounties']
K = 'scratchpad/veyland/kingdom26/'
OX, OY, SC = 34, 161, 2.6
kv = json.load(open(K + 'kid-vec6.json'))
UP = 4

def loops_of(mask):
    """smooth outer and hole loops of a parent-grid mask, in kingdom-map coordinates"""
    ys, xs = np.nonzero(mask)
    if len(ys) == 0: return []
    y0, y1, x0, x1 = ys.min() - 2, ys.max() + 3, xs.min() - 2, xs.max() + 3
    sub = mask[y0:y1, x0:x1].astype(float)
    big = np.kron(sub, np.ones((UP, UP)))
    big = ndi.gaussian_filter(big, 1.6)
    out = []
    for c in measure.find_contours(big, 0.5):
        c = measure.approximate_polygon(c, 0.5)
        if len(c) < 4: continue
        px = (c[:, 1] + 0.5) / UP + x0; py = (c[:, 0] + 0.5) / UP + y0
        X = (px - OX) * SC; Y = (py - OY) * SC
        out.append([[round(float(a), 1), round(float(b), 1)] for a, b in zip(X, Y)])
    return out

def interior_pt(mask):
    l, n = ndi.label(mask)
    if n == 0: return None
    m = l == (np.argmax(np.bincount(l.ravel())[1:]) + 1)
    ys, xs = np.nonzero(m); ya, xa = ys.min(), xs.min(); sub = m[ya:ys.max() + 1, xa:xs.max() + 1]
    dt = ndi.distance_transform_edt(np.pad(sub, 1))[1:-1, 1:-1]; y, x = np.unravel_index(np.argmax(dt), dt.shape)
    return ((x + xa + 0.5 - OX) * SC, (y + ya + 0.5 - OY) * SC)

base_line = {k: v for k, v in kv['lines'][1].items() if k not in ('pts', 'lid', 'vis', 'poly')}   # the kingdom map's own line style
def stroke(col, size, dash='solid', opacity=1.0):
    s = copy.deepcopy(base_line); s.update(col=col, size=size, dash=dash, opacity=opacity); return s
def hexc(rgb): return '#%02X%02X%02X' % tuple(int(v) for v in rgb)
def tint(rgb, white): return tuple(v * (1 - white) + 255 * white for v in rgb)

RANK = lambda n: 'arch' if n == 'Archduke' else 'duke' if n.startswith('Duke') else 'marg' if n[0] in 'SEN' else 'marq'
COL = {'arch': ((150, 40, 170), (90, 10, 110)), 'duke': ((30, 150, 60), (10, 80, 25)), 'marg': ((200, 40, 40), (120, 10, 10)), 'marq': ((40, 90, 210), (10, 40, 120))}
base_text = {k: v for k, v in kv['texts'][0].items() if k not in ('text', 'x', 'y', 'lid', 'vis')}
def text(t, x, y, size, col, outc, w=1.2, spacing=1, font=None):
    d = copy.deepcopy(base_text); d.update(text=t, x=round(x, 1), y=round(y, 1), size=size, col=col, spacing=spacing, out={'on': True, 'col': outc, 'a': 1, 'w': w})
    if font: d['font'] = font
    return d

shapes, texts = [], []
def add_shape(mask, fill_rgb=None, fill_op=0.0, st=None):
    L = loops_of(mask)
    if not L: return
    shapes.append({'ops': [{'op': 'add', 'loops': L}], 'stroke': st, 'fill': ({'mode': 'color', 'col': hexc(fill_rgb), 'opacity': fill_op} if fill_rgb else None), 'layer': 0})

taken = (CTY > 0) | (BAR > 0)
# 1. great lords' own land (fill only), then each great fief's outline
for n, f in F.items():
    fc, lc = COL[RANK(n)]
    add_shape(f & ~taken, fc, 0.30)
for n, f in F.items():
    fc, lc = COL[RANK(n)]
    add_shape(f, None, 0, stroke(hexc(lc), 4.5))
# 2. crown lands, crown counties, palatinates
crown = own_all == 40
add_shape(crown & (cc == 0), (255, 215, 0), 0.38, None)
add_shape(crown, None, 0, stroke('#966000', 4.5))
for i in range(1, int(cc.max()) + 1): add_shape(cc == i, (230, 160, 20), 0.5, stroke('#6E3C00', 2.0))
PC = {'C1': 'PC5', 'Pal M': 'PC1', 'Pal L': 'PC4', 'Pal N': 'PC3', 'Pal H': 'PC2'}
for j, nm in enumerate(['C1', 'Pal M', 'Pal L', 'Pal N', 'Pal H']): add_shape(own_all == 41 + j, (235, 175, 40), 0.5, stroke('#785000', 3.0))
# 3. counties and baronies
cnames = dict(zip(CZ['info'][:, 0].tolist(), CZ['names'].tolist()))
for cid, n in cnames.items():
    fc, lc = COL[RANK(n)]; add_shape(CTY == cid, tint(fc, .55), 0.55, stroke('#2A2A2A', 1.4))
bnames = dict(zip(BZ['info'][:, 0].tolist(), BZ['names'].tolist()))
for bid, n in bnames.items():
    fc, lc = COL[RANK(n)]; add_shape(BAR == bid, tint(fc, .25), 0.5, stroke(hexc(lc), 1.0))
print('shapes', len(shapes))
# tags
FONT = 'IM Fell English SC'
for n, f in F.items():
    fc, lc = COL[RANK(n)]; p = interior_pt(f & ~taken)
    t = n.replace('Archduke', 'ARCHDUCHY').replace('Duke', 'DUCHY')
    if p: texts.append(text(t, p[0], p[1], 11, '#FFFFFF', hexc(lc), 1.6, 3))
p = interior_pt(crown & (cc == 0)); texts.append(text('CROWN LANDS', p[0], p[1], 11, '#FFFFFF', '#785000', 1.6, 3))
for i in range(1, int(cc.max()) + 1):
    p = interior_pt(cc == i); texts.append(text(f'CC{i}', p[0], p[1], 6, '#FFFFFF', '#6E3C00', 1.2))
for j, nm in enumerate(['C1', 'Pal M', 'Pal L', 'Pal N', 'Pal H']):
    p = interior_pt(own_all == 41 + j); texts.append(text(PC[nm], p[0], p[1], 8, '#FFFFFF', '#785000', 1.4, 2))
for cid in cnames:
    p = interior_pt(CTY == cid); texts.append(text(f'C{cid}', p[0], p[1], 5, '#1E1E1E', '#FFFFFF', 1.2))
for bid in bnames:
    p = interior_pt(BAR == bid); texts.append(text(f'B{bid}', p[0], p[1], 3.2, '#FFFFFF', '#1E1E1E', 1.0))
print('texts', len(texts))
# the new map's vec: the kingdom map's objects, made local to this map (no link ids), plus the fief layer and a legend note
vec = copy.deepcopy(kv)
for T in ('stamps', 'lines', 'texts', 'notes', 'shapes'):
    for o in vec.get(T, []): o.pop('lid', None); o.pop('vis', None)
vec['shapes'] = vec.get('shapes', []) + shapes
vec['texts'] = vec['texts'] + texts
legend = ('<h2>Fiefs of Edric\'s kingdom</h2><p>Numbers run north to south, then west to east.</p><ul>'
          '<li><b>CROWN LANDS</b> (gold): royal demesne round the capital</li><li><b>CC1–CC6</b> (orange-gold): crown counties</li>'
          '<li><b>PC1–PC5</b> (amber): palatinates</li><li><b>ARCHDUCHY</b> (purple)</li><li><b>DUCHY E / N / C</b> (green)</li>'
          '<li><b>S1–S4, E1, N1, N2</b> (red): margraviates</li><li><b>M1–M16</b> mainland, <b>M17</b> northern island, <b>M18</b> western islands (blue): marquisates</li>'
          '<li><b>C1–C188</b> (pale tint of the lord\'s colour): counties held of a great lord</li>'
          '<li><b>B1–B615</b> (mid tint): baronies held of a great lord</li></ul>'
          '<p>Full colour inside a great fief: the lord\'s own land (with baronet and knight land). Merrivane, Varn and Ulmstead are not placed yet; B474–B479 are candidate sites for Merrivane.</p>')
vec['notes'] = vec.get('notes', []) + [{'x': 160.0, 'y': 160.0, 'title': 'Legend', 'html': legend}]
json.dump(vec, open(K + 'fief-vec.json', 'w'), separators=(',', ':'))
link = json.load(open(K + 'kid-link.json'))
rings = [[[round((x - OX) * SC, 1), round((y - OY) * SC, 1)] for x, y in r] for r in link['rings']]
json.dump({'parent': 'mmxyl7x8x052e', 'z': 1, 'oz': 1, 'x0': 0, 'y0': 0, 'rings': rings}, open(K + 'fief-link.json', 'w'))
print('vec bytes', len(json.dumps(vec, separators=(',', ':'))))
