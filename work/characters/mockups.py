# Simple colour-blocked mock-ups of the Merrivane household, built from docs/design/characters.md.
# Writes SVG files; render.js turns them into PNG.  python3 mockups.py && node render.js
import math, os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- palettes (from the design sheets)
LOOK = {
    'A': dict(name='Look A: auburn hair, grey eyes', hair='#6E2E1A', hair_hi='#A4472A', eye='#7D8992',
              skin='#EBC6A6', skin_sh='#C99A7C', freckles=True),
    'B': dict(name='Look B: black hair, green eyes', hair='#1A1618', hair_hi='#3C3238', eye='#4C7C47',
              skin='#EFD9CA', skin_sh='#CDAE9B', freckles=False),
    'C': dict(name='Look C: ash-brown hair, blue eyes', hair='#6B5B4B', hair_hi='#9C896F', eye='#84ADCB',
              skin='#ECCFB6', skin_sh='#CBA98D', freckles=False),
}
HOUSE = {
    'A': dict(name='House colours A: forest green & brass', main='#2F4A35', dark='#1C2E21', light='#5A785D',
              metal='#B8945A', metal_dk='#7C6238'),
    'C': dict(name='House colours C: oxblood & tarnished silver', main='#5E1C1E', dark='#3B1112', light='#8A3D3C',
              metal='#A6ABA7', metal_dk='#6D726E'),
}
INK = '#1B1516'
SHIRT = '#EDE7DA'
LEATHER = '#5A3A26'
LEATHER_DK = '#3A261A'
CHARCOAL = '#2C2A2E'
TROUSER = '#3B3B42'
MOURN = '#121112'


# ---------------------------------------------------------------- drawing helpers
def smooth(pts, closed=True, t=0.5):
    """Catmull-Rom through the points, as an SVG path"""
    n = len(pts)
    if n < 3: return 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    P = pts + pts[:3] if closed else [pts[0]] + pts + [pts[-1]]
    d = f'M{P[1][0]:.1f},{P[1][1]:.1f}' if closed else f'M{pts[0][0]:.1f},{pts[0][1]:.1f}'
    rng = range(1, n + 1) if closed else range(1, n)
    for i in rng:
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        c1 = (p1[0] + (p2[0] - p0[0]) * t / 3, p1[1] + (p2[1] - p0[1]) * t / 3)
        c2 = (p2[0] - (p3[0] - p1[0]) * t / 3, p2[1] - (p3[1] - p1[1]) * t / 3)
        d += f' C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}'
    return d + (' Z' if closed else '')


def shape(pts, fill, stroke=INK, sw=1.6, curve=True, extra=''):
    d = smooth(pts) if curve else 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts) + ' Z'
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" {extra}/>'


def line(pts, stroke, sw=1.6, curve=True, extra=''):
    d = smooth(pts, closed=False) if curve else 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    return f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round" {extra}/>'


def circle(x, y, r, fill, stroke=INK, sw=1.2, extra=''):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>'


def ell(x, y, rx, ry, fill, stroke=INK, sw=1.2, extra=''):
    return f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>'


def mirror(pts):
    return [(-x, y) for x, y in pts]


def both(pts, fill, **kw):
    return shape(pts, fill, **kw) + shape(mirror(pts), fill, **kw)


def mix(c1, c2, a):
    c1 = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]; c2 = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return '#' + ''.join(f'{round(x * (1 - a) + y * a):02X}' for x, y in zip(c1, c2))


# ---------------------------------------------------------------- face (shared)
def face(h, skin, sh, eye, brow, female=False, age=0, tired=0.0, freckles=False, jaw=1.0, eyes_shut=False):
    """head from y=0 (crown) to y=h (chin), centred on x=0"""
    w = h * (0.33 if female else 0.36)
    head = [(0, 0), (0.86 * w, 0.08 * h), (1.0 * w, 0.34 * h), (0.98 * w, 0.56 * h),
            (0.82 * w * jaw, 0.79 * h), (0.36 * w, 0.97 * h), (0, h)]
    head = head + mirror(head[1:-1])[::-1]
    s = ell(w * 0.98, 0.53 * h, 0.09 * h, 0.13 * h, skin) + ell(-w * 0.98, 0.53 * h, 0.09 * h, 0.13 * h, skin)
    s += shape(head, skin)
    # cheek and jaw shading (angular, Arcane-leaning)
    s += shape([(0.95 * w, 0.58 * h), (0.78 * w * jaw, 0.80 * h), (0.4 * w, 0.95 * h), (0.62 * w, 0.78 * h)], sh, stroke='none', extra='opacity="0.55"')
    s += shape(mirror([(0.95 * w, 0.58 * h), (0.78 * w * jaw, 0.80 * h), (0.4 * w, 0.95 * h), (0.62 * w, 0.78 * h)]), sh, stroke='none', extra='opacity="0.35"')
    ey = 0.5 * h; ex = 0.42 * w; ew = 0.075 * h; eh = 0.034 * h
    for sx in (-1, 1):
        if tired: s += ell(sx * ex, ey + 0.045 * h, ew * 1.05, eh * 1.1, sh, stroke='none', extra=f'opacity="{tired}"')
        if eyes_shut:
            s += line([(sx * ex - ew, ey), (sx * ex, ey + eh * 0.7), (sx * ex + ew, ey)], INK, 1.4)
        else:
            s += ell(sx * ex, ey, ew, eh, '#F4EFE6', sw=1.1)
            s += circle(sx * ex, ey, eh * 0.95, eye, stroke='none')
            s += circle(sx * ex, ey, eh * 0.45, '#141012', stroke='none')
            s += circle(sx * ex - eh * 0.3, ey - eh * 0.35, eh * 0.22, '#FFFFFF', stroke='none')
            s += line([(sx * ex - ew, ey - eh * 0.3), (sx * ex, ey - eh * 1.15), (sx * ex + ew, ey - eh * 0.3)], INK, 1.6)
        by = ey - 0.075 * h
        s += line([(sx * (ex - ew * 1.1), by + 0.01 * h), (sx * ex, by - 0.012 * h), (sx * (ex + ew * 1.15), by + 0.006 * h)], brow, 0.028 * h)
    s += line([(0.02 * h, 0.53 * h), (0.045 * h, 0.67 * h), (-0.025 * h, 0.70 * h)], sh, 1.6)
    mw = 0.085 * h if not female else 0.07 * h
    s += line([(-mw, 0.81 * h), (0, 0.815 * h), (mw, 0.805 * h)], '#7E4A40', 1.6)
    if female: s += line([(-mw * 0.7, 0.835 * h), (mw * 0.7, 0.835 * h)], '#B5705F', 1.4, extra='opacity="0.7"')
    if age:
        for sx in (-1, 1):
            s += line([(sx * (ex + ew * 1.2), ey - 0.01 * h), (sx * (ex + ew * 1.5), ey + 0.02 * h)], sh, 1.0)
            s += line([(sx * 0.12 * h, 0.7 * h), (sx * 0.17 * h, 0.79 * h)], sh, 1.2)
    if freckles:
        import random
        r = random.Random(7)
        for _ in range(14):
            sx = r.choice((-1, 1)); x = sx * (0.18 * h + r.random() * 0.14 * h); y = 0.58 * h + r.random() * 0.08 * h
            s += circle(x, y, 0.006 * h + r.random() * 0.004 * h, '#B97A55', stroke='none', extra='opacity="0.8"')
    return s, w


def hand(x, y, h, fill, sw=1.3):
    return ell(x, y, 0.085 * h, 0.12 * h, fill, sw=sw)


def arm(sx, sh_x, sh_y, el, wr, wd, fill, h, cuff=None, cuff_h=0.18):
    """a hanging arm: shoulder (sh_x, sh_y), elbow and wrist as (x, y), width wd"""
    s = sx
    pts = [(s * (sh_x - wd * 0.2), sh_y), (s * (sh_x + wd * 0.75), sh_y + wd * 0.5), (s * (el[0] + wd * 0.5), el[1]),
           (s * (wr[0] + wd * 0.4), wr[1]), (s * (wr[0] - wd * 0.45), wr[1]), (s * (el[0] - wd * 0.5), el[1]),
           (s * (sh_x - wd * 0.6), sh_y + wd * 0.9)]
    out = shape(pts, fill)
    if cuff:
        out += shape([(s * (wr[0] + wd * 0.48), wr[1] - cuff_h * h), (s * (wr[0] + wd * 0.45), wr[1]),
                      (s * (wr[0] - wd * 0.5), wr[1]), (s * (wr[0] - wd * 0.52), wr[1] - cuff_h * h)], cuff, curve=False)
    return out


# ---------------------------------------------------------------- characters
# Each returns (svg, height in px). Local frame: x centred, y=0 at the crown, feet at y=H.

def edric(L, Hs, H=720):
    h = H / 7.5; g = []
    w = h * 0.36
    # legs and boots
    leg = [(-0.6 * h, 3.0 * h), (-0.44 * h, 5.4 * h), (-0.36 * h, 6.95 * h), (-0.12 * h, 6.95 * h), (-0.15 * h, 5.4 * h), (-0.03 * h, 3.85 * h)]
    g.append(both(leg, TROUSER))
    boot = [(-0.42 * h, 6.0 * h), (-0.4 * h, 7.3 * h), (-0.5 * h, 7.5 * h), (-0.08 * h, 7.5 * h), (-0.1 * h, 7.25 * h), (-0.12 * h, 6.0 * h)]
    g.append(both(boot, LEATHER_DK, curve=False))
    for sx in (-1, 1):
        for k in range(5):
            yy = 6.15 * h + k * 0.2 * h
            g.append(circle(sx * 0.27 * h - 0.06 * h, yy, 2.2, Hs['metal'], sw=0.6) + circle(sx * 0.27 * h + 0.06 * h, yy, 2.2, Hs['metal'], sw=0.6))
    # shirt, waistcoat
    g.append(shape([(-0.5 * h, 1.45 * h), (0.5 * h, 1.45 * h), (0.55 * h, 3.0 * h), (-0.55 * h, 3.0 * h)], SHIRT, curve=False))
    wc = [(-0.36 * h, 1.55 * h), (-0.05 * h, 2.25 * h), (0.05 * h, 2.25 * h), (0.36 * h, 1.55 * h), (0.62 * h, 1.7 * h), (0.6 * h, 3.0 * h), (0.0, 3.28 * h), (-0.6 * h, 3.0 * h), (-0.62 * h, 1.7 * h)]
    g.append(shape(wc, Hs['main'], curve=False))
    for k in range(4): g.append(circle(0.06 * h, 2.4 * h + k * 0.22 * h, 3.0, Hs['metal']))
    # loosened cravat
    g.append(shape([(-0.14 * h, 1.3 * h), (0.14 * h, 1.3 * h), (0.06 * h, 1.62 * h), (0.1 * h, 2.05 * h), (-0.04 * h, 2.1 * h), (-0.06 * h, 1.62 * h)], CHARCOAL, curve=False))
    # belt with holster and tool pouches
    g.append(shape([(-0.62 * h, 3.02 * h), (0.62 * h, 3.02 * h), (0.63 * h, 3.2 * h), (-0.63 * h, 3.2 * h)], LEATHER, curve=False))
    g.append(shape([(-0.1 * h, 3.0 * h), (0.1 * h, 3.0 * h), (0.1 * h, 3.22 * h), (-0.1 * h, 3.22 * h)], Hs['metal'], curve=False))
    g.append(shape([(0.42 * h, 3.15 * h), (0.75 * h, 3.15 * h), (0.72 * h, 3.95 * h), (0.48 * h, 4.0 * h)], LEATHER_DK))   # holster
    g.append(shape([(0.5 * h, 2.95 * h), (0.68 * h, 2.9 * h), (0.72 * h, 3.2 * h), (0.5 * h, 3.22 * h)], '#3B2C24'))        # pistol grip
    g.append(circle(0.6 * h, 3.05 * h, 3.5, Hs['metal']))
    for px in (-0.55, -0.32):
        g.append(shape([(px * h, 3.15 * h), ((px + 0.2) * h, 3.15 * h), ((px + 0.19) * h, 3.6 * h), ((px + 0.01) * h, 3.6 * h)], LEATHER, curve=False))
    # coat: short open engineer's coat, charcoal, house-colour lining at the lapels
    coat_l = [(-0.28 * h, 1.3 * h), (-1.0 * h, 1.5 * h), (-1.02 * h, 2.4 * h), (-0.92 * h, 4.35 * h), (-0.42 * h, 4.4 * h),
              (-0.5 * h, 3.25 * h), (-0.48 * h, 2.2 * h)]
    g.append(shape(coat_l, CHARCOAL, curve=False)); g.append(shape(mirror(coat_l), CHARCOAL, curve=False))
    lap = [(-0.28 * h, 1.32 * h), (-0.5 * h, 1.55 * h), (-0.5 * h, 2.25 * h), (-0.4 * h, 2.4 * h)]
    g.append(shape(lap, Hs['main'], curve=False)); g.append(shape(mirror(lap), Hs['main'], curve=False))
    g.append(line([(-0.92 * h, 4.3 * h), (-0.44 * h, 4.33 * h)], Hs['light'], 2.5))
    # strap of the tool roll across the chest
    g.append(shape([(0.62 * h, 1.55 * h), (0.78 * h, 1.62 * h), (-0.4 * h, 3.05 * h), (-0.56 * h, 2.95 * h)], LEATHER, curve=False))
    g.append(shape([(0.02 * h, 2.3 * h), (0.16 * h, 2.3 * h), (0.16 * h, 2.44 * h), (0.02 * h, 2.44 * h)], Hs['metal'], curve=False))
    # arms (coat sleeves), house-colour turned-back cuffs, fingerless gloves, black mourning band on the left arm
    for sx in (-1, 1):
        g.append(arm(sx, 0.95 * h, 1.48 * h, (1.12 * h, 3.0 * h), (1.1 * h, 3.95 * h), 0.34 * h, CHARCOAL, h, cuff=Hs['main'], cuff_h=0.22))
        g.append(hand(sx * 1.1 * h, 4.1 * h, h, LEATHER))
    g.append(shape([(-1.3 * h, 2.05 * h), (-0.84 * h, 2.0 * h), (-0.84 * h, 2.22 * h), (-1.3 * h, 2.27 * h)], MOURN, curve=False))
    # neck, head
    g.append(shape([(-0.17 * h, 0.8 * h), (0.17 * h, 0.8 * h), (0.19 * h, 1.4 * h), (-0.19 * h, 1.4 * h)], L['skin'], curve=False))
    f, w = face(h, L['skin'], L['skin_sh'], L['eye'], L['hair'], tired=0.45, freckles=L['freckles'], jaw=0.95)
    g.append(f)
    # tousled hair
    hair = [(-1.08 * w, 0.55 * h), (-1.12 * w, 0.22 * h), (-0.8 * w, -0.05 * h), (-0.15 * w, -0.12 * h), (0.55 * w, -0.08 * h), (1.02 * w, 0.08 * h),
            (1.12 * w, 0.42 * h), (1.04 * w, 0.58 * h), (0.94 * w, 0.32 * h), (0.72 * w, 0.24 * h), (0.55 * w, 0.36 * h), (0.32 * w, 0.2 * h),
            (0.08 * w, 0.37 * h), (-0.16 * w, 0.22 * h), (-0.42 * w, 0.35 * h), (-0.62 * w, 0.2 * h), (-0.86 * w, 0.32 * h), (-0.96 * w, 0.46 * h)]
    g.append(shape(hair, L['hair']))
    g.append(line([(-0.6 * w, 0.02 * h), (0.1 * w, -0.05 * h), (0.7 * w, 0.06 * h)], L['hair_hi'], 3))
    # magnifier goggles pushed up on the hair
    g.append(line([(-1.08 * w, 0.2 * h), (-0.5 * w, 0.02 * h), (0.5 * w, 0.02 * h), (1.08 * w, 0.2 * h)], LEATHER_DK, 5))
    for sx in (-1, 1):
        g.append(circle(sx * 0.34 * w, 0.03 * h, 0.13 * h, Hs['metal'], sw=1.5) + circle(sx * 0.34 * w, 0.03 * h, 0.085 * h, '#2B3B42', sw=1.0))
        g.append(circle(sx * 0.34 * w - 0.03 * h, 0.0, 0.025 * h, '#9FC3CF', stroke='none'))
    return ''.join(g), H


def lisette(L, Hs, H=652):
    h = H / 7.0; g = []
    w = h * 0.33
    # long hair behind the shoulders
    g.append(shape([(-1.15 * w, 0.3 * h), (-1.35 * w, 1.6 * h), (-1.25 * w, 2.75 * h), (-0.5 * w, 2.9 * h), (0.5 * w, 2.9 * h),
                    (1.25 * w, 2.75 * h), (1.35 * w, 1.6 * h), (1.15 * w, 0.3 * h)], L['hair']))
    # boots under the skirt hem
    g.append(both([(-0.35 * h, 6.75 * h), (-0.37 * h, 7.0 * h), (-0.08 * h, 7.0 * h), (-0.1 * h, 6.75 * h)], LEATHER_DK, curve=False))
    # skirt: A-line walking skirt, ankle length, with a lighter draped overskirt
    g.append(shape([(-0.5 * h, 2.65 * h), (0.5 * h, 2.65 * h), (1.05 * h, 6.6 * h), (1.1 * h, 6.82 * h), (-1.1 * h, 6.82 * h), (-1.05 * h, 6.6 * h)], Hs['main'], curve=False))
    for k in (-0.55, -0.2, 0.2, 0.55): g.append(line([(k * 0.6 * h, 2.9 * h), (k * 1.6 * h, 6.75 * h)], Hs['dark'], 1.6))
    g.append(shape([(-0.52 * h, 2.65 * h), (0.52 * h, 2.65 * h), (0.85 * h, 4.3 * h), (0.3 * h, 4.75 * h), (-0.35 * h, 4.55 * h), (-0.85 * h, 4.2 * h)], Hs['light']))
    g.append(line([(-0.85 * h, 4.2 * h), (-0.35 * h, 4.55 * h), (0.3 * h, 4.75 * h), (0.85 * h, 4.3 * h)], Hs['metal'], 2.2))
    # bodice with a row of buttons, high white collar
    bod = [(-0.36 * h, 1.18 * h), (0.36 * h, 1.18 * h), (0.68 * h, 1.45 * h), (0.55 * h, 2.6 * h), (0.0, 2.85 * h), (-0.55 * h, 2.6 * h), (-0.68 * h, 1.45 * h)]
    g.append(shape(bod, Hs['main'], curve=False))
    g.append(shape([(-0.16 * h, 1.0 * h), (0.16 * h, 1.0 * h), (0.2 * h, 1.3 * h), (-0.2 * h, 1.3 * h)], SHIRT, curve=False))
    for k in range(7): g.append(circle(0, 1.4 * h + k * 0.19 * h, 2.6, Hs['metal']))
    # belt, chatelaine with a locket-watch and a small pouch
    g.append(shape([(-0.55 * h, 2.5 * h), (0.55 * h, 2.5 * h), (0.53 * h, 2.66 * h), (-0.53 * h, 2.66 * h)], LEATHER, curve=False))
    g.append(line([(0.3 * h, 2.62 * h), (0.32 * h, 3.15 * h)], Hs['metal'], 1.6))
    g.append(circle(0.32 * h, 3.25 * h, 0.09 * h, Hs['metal'], sw=1.4) + circle(0.32 * h, 3.25 * h, 0.055 * h, '#EFE8D8', sw=0.8))
    g.append(shape([(-0.45 * h, 2.62 * h), (-0.18 * h, 2.62 * h), (-0.2 * h, 3.0 * h), (-0.43 * h, 3.0 * h)], LEATHER))
    # sleeves with a small puff at the shoulder
    for sx in (-1, 1):
        g.append(arm(sx, 0.62 * h, 1.4 * h, (0.82 * h, 2.6 * h), (0.85 * h, 3.55 * h), 0.24 * h, Hs['main'], h, cuff=SHIRT, cuff_h=0.12))
        g.append(ell(sx * 0.68 * h, 1.5 * h, 0.2 * h, 0.16 * h, Hs['light']))
        g.append(hand(sx * 0.85 * h, 3.68 * h, h, L['skin']))
    g.append(shape([(-0.15 * h, 0.78 * h), (0.15 * h, 0.78 * h), (0.16 * h, 1.05 * h), (-0.16 * h, 1.05 * h)], L['skin'], curve=False))
    f, w = face(h, L['skin'], L['skin_sh'], L['eye'], L['hair'], female=True, freckles=L['freckles'], jaw=0.9)
    g.append(f)
    # front hair: side-swept fringe, locks framing the face, half-up with a black mourning ribbon
    g.append(shape([(-1.12 * w, 0.7 * h), (-1.15 * w, 0.2 * h), (-0.7 * w, -0.06 * h), (0.2 * w, -0.1 * h), (0.95 * w, 0.06 * h), (1.15 * w, 0.4 * h),
                    (1.12 * w, 1.05 * h), (0.95 * w, 0.62 * h), (0.85 * w, 0.3 * h), (0.3 * w, 0.18 * h), (-0.4 * w, 0.32 * h), (-0.85 * w, 0.4 * h), (-0.95 * w, 0.75 * h)], L['hair']))
    g.append(line([(-0.5 * w, 0.0), (0.3 * w, -0.04 * h), (0.85 * w, 0.12 * h)], L['hair_hi'], 3))
    kx, ky = 1.02 * w, 0.06 * h                                         # black mourning bow at the back of the half-up hair
    g.append(shape([(kx, ky), (kx + 0.5 * w, ky - 0.2 * h), (kx + 0.55 * w, ky + 0.06 * h)], MOURN, curve=False) + shape([(kx, ky), (kx - 0.42 * w, ky - 0.22 * h), (kx - 0.3 * w, ky + 0.02 * h)], MOURN, curve=False))
    g.append(shape([(kx, ky), (kx + 0.1 * w, ky + 0.02 * h), (kx + 0.28 * w, ky + 0.45 * h), (kx + 0.16 * w, ky + 0.46 * h)], MOURN, curve=False))
    g.append(circle(kx + 0.02 * w, ky, 0.03 * h, MOURN))
    return ''.join(g), H


def helena(L, Hs, H=660):
    h = H / 7.5; g = []
    w = h * 0.33
    pale = mix(L['skin'], '#E3E1DC', 0.45); pale_sh = mix(L['skin_sh'], '#9C9A9F', 0.35)
    grey = '#A9A6A2'
    g.append(shape([(-1.1 * w, 0.3 * h), (-1.25 * w, 1.6 * h), (-1.1 * w, 2.3 * h), (1.1 * w, 2.3 * h), (1.25 * w, 1.6 * h), (1.1 * w, 0.3 * h)], L['hair']))
    # nightgown to the floor
    g.append(shape([(-0.5 * h, 1.3 * h), (0.5 * h, 1.3 * h), (0.9 * h, 7.35 * h), (0.95 * h, 7.5 * h), (-0.95 * h, 7.5 * h), (-0.9 * h, 7.35 * h)], '#E6E0D2', curve=False))
    for k in (-0.5, -0.15, 0.2, 0.5): g.append(line([(k * 0.5 * h, 2.6 * h), (k * 1.5 * h, 7.4 * h)], '#C8C0AE', 1.4))
    g.append(shape([(-0.2 * h, 1.0 * h), (0.2 * h, 1.0 * h), (0.26 * h, 1.35 * h), (-0.26 * h, 1.35 * h)], '#F1ECE1', curve=False))
    # heavy shawl in the house colour, held closed at the chest
    shawl = [(-0.35 * h, 1.05 * h), (-0.95 * h, 1.4 * h), (-1.05 * h, 2.8 * h), (-0.75 * h, 3.6 * h), (-0.2 * h, 2.6 * h), (0.0, 2.1 * h),
             (0.2 * h, 2.6 * h), (0.75 * h, 3.6 * h), (1.05 * h, 2.8 * h), (0.95 * h, 1.4 * h), (0.35 * h, 1.05 * h)]
    g.append(shape(shawl, Hs['main']))
    for k in range(6): g.append(line([(-0.95 * h + k * 0.06 * h, 3.0 * h + k * 0.1 * h), (-0.82 * h + k * 0.06 * h, 3.6 * h)], Hs['light'], 1.3))
    for k in range(6): g.append(line([(0.95 * h - k * 0.06 * h, 3.0 * h + k * 0.1 * h), (0.82 * h - k * 0.06 * h, 3.6 * h)], Hs['light'], 1.3))
    # thin arms in loose white sleeves; one hand holds the shawl (loose rings)
    g.append(arm(-1, 0.75 * h, 1.5 * h, (0.85 * h, 2.9 * h), (0.82 * h, 3.85 * h), 0.24 * h, '#E6E0D2', h))
    g.append(hand(-0.82 * h, 3.98 * h, h, pale))
    g.append(hand(0.06 * h, 2.15 * h, h, pale))
    g.append(circle(0.02 * h, 2.2 * h, 0.035 * h, 'none', stroke=Hs['metal'], sw=2.0))
    g.append(shape([(-0.14 * h, 0.78 * h), (0.14 * h, 0.78 * h), (0.15 * h, 1.05 * h), (-0.15 * h, 1.05 * h)], pale, curve=False))
    f, w = face(h, pale, pale_sh, L['eye'], L['hair'], female=True, age=1, tired=0.8, jaw=0.85)
    g.append(f)
    # long loose hair with grey streaks, brought over one shoulder
    g.append(shape([(-1.12 * w, 0.75 * h), (-1.1 * w, 0.2 * h), (-0.6 * w, -0.06 * h), (0.3 * w, -0.08 * h), (1.0 * w, 0.1 * h), (1.18 * w, 0.5 * h),
                    (1.5 * w, 1.4 * h), (1.6 * w, 2.4 * h), (1.15 * w, 2.5 * h), (1.0 * w, 1.4 * h), (0.92 * w, 0.55 * h), (0.6 * w, 0.18 * h),
                    (0.0, 0.1 * h), (-0.6 * w, 0.2 * h), (-0.92 * w, 0.5 * h)], L['hair']))
    g.append(line([(0.7 * w, 0.02 * h), (1.1 * w, 0.4 * h), (1.38 * w, 1.3 * h), (1.45 * w, 2.3 * h)], grey, 2.5))
    g.append(line([(-0.5 * w, 0.02 * h), (-0.95 * w, 0.25 * h), (-1.05 * w, 0.6 * h)], grey, 2.2))
    return ''.join(g), H


def ambrose(L, Hs, H=740):
    h = H / 7.5; g = []
    w = h * 0.35
    skin = '#E8C9B0'; skin_sh = '#B98F78'; hair = '#C9C6C0'
    # striped trousers, black shoes
    leg = [(-0.55 * h, 3.0 * h), (-0.38 * h, 5.4 * h), (-0.3 * h, 7.25 * h), (-0.1 * h, 7.25 * h), (-0.13 * h, 5.4 * h), (-0.03 * h, 3.85 * h)]
    g.append(both(leg, '#45454C'))
    for sx in (-1, 1):
        for k in range(3): g.append(line([(sx * (0.45 - 0.13 * k) * h, 3.4 * h), (sx * (0.3 - 0.07 * k) * h, 7.2 * h)], '#5E5E66', 1.2))
    g.append(both([(-0.36 * h, 7.2 * h), (-0.4 * h, 7.5 * h), (-0.06 * h, 7.5 * h), (-0.09 * h, 7.2 * h)], '#141214', curve=False))
    # tails of the coat behind the legs
    g.append(both([(-0.55 * h, 2.95 * h), (-0.72 * h, 5.45 * h), (-0.42 * h, 5.5 * h), (-0.3 * h, 3.2 * h)], '#18171B', curve=False))
    # shirt, house-colour waistcoat with watch chain, white tie
    g.append(shape([(-0.45 * h, 1.4 * h), (0.45 * h, 1.4 * h), (0.5 * h, 3.0 * h), (-0.5 * h, 3.0 * h)], SHIRT, curve=False))
    wc = [(-0.3 * h, 1.5 * h), (0.0, 2.15 * h), (0.3 * h, 1.5 * h), (0.55 * h, 1.65 * h), (0.55 * h, 3.0 * h), (0.0, 3.2 * h), (-0.55 * h, 3.0 * h), (-0.55 * h, 1.65 * h)]
    g.append(shape(wc, Hs['main'], curve=False))
    for k in range(4): g.append(circle(0, 2.3 * h + k * 0.2 * h, 2.6, Hs['metal']))
    g.append(line([(-0.4 * h, 2.6 * h), (-0.2 * h, 2.85 * h), (0.0, 2.7 * h)], Hs['metal'], 1.6))
    g.append(circle(-0.42 * h, 2.65 * h, 0.07 * h, Hs['metal'], sw=1.2) + circle(-0.42 * h, 2.65 * h, 0.04 * h, '#EFE8D8', sw=0.6))
    g.append(shape([(-0.13 * h, 1.28 * h), (0.0, 1.36 * h), (0.13 * h, 1.28 * h), (0.13 * h, 1.44 * h), (0.0, 1.38 * h), (-0.13 * h, 1.44 * h)], '#F4F1EA', curve=False))
    # tailcoat front (cut away at the waist)
    tc = [(-0.26 * h, 1.25 * h), (-0.92 * h, 1.45 * h), (-0.95 * h, 2.4 * h), (-0.6 * h, 3.0 * h), (-0.48 * h, 2.95 * h), (-0.42 * h, 2.2 * h)]
    g.append(shape(tc, '#1F1E23', curve=False)); g.append(shape(mirror(tc), '#1F1E23', curve=False))
    lap = [(-0.26 * h, 1.27 * h), (-0.44 * h, 1.5 * h), (-0.43 * h, 2.15 * h)]
    g.append(shape(lap, '#2E2D34', curve=False)); g.append(shape(mirror(lap), '#2E2D34', curve=False))
    for sx in (-1, 1):
        g.append(arm(sx, 0.85 * h, 1.45 * h, (1.0 * h, 3.0 * h), (0.98 * h, 3.95 * h), 0.3 * h, '#1F1E23', h, cuff=SHIRT, cuff_h=0.07))
        g.append(hand(sx * 0.98 * h, 4.1 * h, h, '#F3F1EC'))
    g.append(shape([(-0.15 * h, 0.8 * h), (0.15 * h, 0.8 * h), (0.16 * h, 1.3 * h), (-0.16 * h, 1.3 * h)], skin, curve=False))
    g.append(shape([(-0.2 * h, 1.12 * h), (0.2 * h, 1.12 * h), (0.22 * h, 1.3 * h), (-0.22 * h, 1.3 * h)], SHIRT, curve=False))
    f, w = face(h * 1.02, skin, skin_sh, '#7B8A9A', '#8E8B86', age=1, jaw=0.8)
    g.append(f)
    # slicked-back silver hair, high temples, short sideburns
    g.append(shape([(-1.05 * w, 0.55 * h), (-1.08 * w, 0.2 * h), (-0.7 * w, -0.04 * h), (0.1 * w, -0.08 * h), (0.8 * w, 0.0), (1.08 * w, 0.2 * h),
                    (1.05 * w, 0.55 * h), (0.95 * w, 0.3 * h), (0.6 * w, 0.14 * h), (0.0, 0.1 * h), (-0.6 * w, 0.14 * h), (-0.95 * w, 0.3 * h)], hair))
    for k in range(4): g.append(line([(-0.7 * w + k * 0.4 * w, 0.1 * h), (-0.5 * w + k * 0.45 * w, -0.04 * h)], '#9F9B94', 1.4))
    return ''.join(g), H


def tobias(L, Hs, H=712):
    h = H / 7.5; g = []
    w = h * 0.38
    skin = '#E3B79B'; skin_sh = '#B98A70'; hair = '#5E5348'   # fair, weathered and ruddy
    # carbine slung on the back (barrel over the right shoulder)
    g.append(shape([(0.55 * h, 0.4 * h), (0.68 * h, 0.35 * h), (0.95 * h, 2.6 * h), (0.82 * h, 2.65 * h)], '#2C2A2A', curve=False))
    # trousers with a house-colour stripe, tall riding boots
    leg = [(-0.7 * h, 3.0 * h), (-0.5 * h, 5.4 * h), (-0.42 * h, 6.95 * h), (-0.12 * h, 6.95 * h), (-0.16 * h, 5.4 * h), (-0.04 * h, 3.85 * h)]
    g.append(both(leg, '#34343A'))
    g.append(both([(-0.66 * h, 3.3 * h), (-0.6 * h, 3.3 * h), (-0.44 * h, 5.6 * h), (-0.5 * h, 5.6 * h)], Hs['main'], curve=False))
    g.append(both([(-0.52 * h, 5.3 * h), (-0.48 * h, 7.3 * h), (-0.58 * h, 7.5 * h), (-0.08 * h, 7.5 * h), (-0.1 * h, 7.25 * h), (-0.12 * h, 5.3 * h)], '#2A1E17', curve=False))
    # militia shell jacket (to the waist), two rows of buttons, standing collar
    jk = [(-0.3 * h, 1.2 * h), (0.3 * h, 1.2 * h), (1.15 * h, 1.5 * h), (0.9 * h, 2.4 * h), (0.75 * h, 3.15 * h), (0.0, 3.25 * h), (-0.75 * h, 3.15 * h), (-0.9 * h, 2.4 * h), (-1.15 * h, 1.5 * h)]
    g.append(shape(jk, Hs['main'], curve=False))
    g.append(shape([(-0.3 * h, 1.05 * h), (0.3 * h, 1.05 * h), (0.32 * h, 1.28 * h), (-0.32 * h, 1.28 * h)], Hs['dark'], curve=False))
    for k in range(5):
        for sx in (-1, 1): g.append(circle(sx * 0.25 * h, 1.5 * h + k * 0.32 * h, 3.2, Hs['metal']))
    # cross belts with a buckle plate; sword belt
    g.append(shape([(-0.95 * h, 1.5 * h), (-0.78 * h, 1.45 * h), (0.75 * h, 3.1 * h), (0.58 * h, 3.15 * h)], LEATHER, curve=False))
    g.append(shape([(0.95 * h, 1.5 * h), (0.78 * h, 1.45 * h), (-0.75 * h, 3.1 * h), (-0.58 * h, 3.15 * h)], LEATHER, curve=False))
    g.append(shape([(-0.11 * h, 2.2 * h), (0.11 * h, 2.2 * h), (0.11 * h, 2.4 * h), (-0.11 * h, 2.4 * h)], Hs['metal'], curve=False))
    g.append(shape([(-0.78 * h, 3.08 * h), (0.78 * h, 3.08 * h), (0.78 * h, 3.28 * h), (-0.78 * h, 3.28 * h)], LEATHER_DK, curve=False))
    # sabre at the left hip
    g.append(shape([(-0.78 * h, 3.2 * h), (-0.7 * h, 3.2 * h), (-0.98 * h, 6.0 * h), (-1.06 * h, 5.98 * h)], '#3A3A40', curve=False))
    g.append(shape([(-0.86 * h, 2.85 * h), (-0.62 * h, 2.9 * h), (-0.64 * h, 3.25 * h), (-0.86 * h, 3.25 * h)], Hs['metal']))
    # arms: left sleeve plain; right arm in a shockwave gauntlet to the elbow
    g.append(arm(-1, 1.1 * h, 1.52 * h, (1.28 * h, 3.0 * h), (1.25 * h, 3.95 * h), 0.4 * h, Hs['main'], h, cuff=Hs['dark'], cuff_h=0.14))
    g.append(hand(-1.25 * h, 4.12 * h, h, skin))
    g.append(arm(1, 1.1 * h, 1.52 * h, (1.28 * h, 3.0 * h), (1.25 * h, 3.95 * h), 0.4 * h, Hs['main'], h))
    gaunt = [(1.02 * h, 3.0 * h), (1.55 * h, 3.0 * h), (1.6 * h, 3.9 * h), (1.5 * h, 4.35 * h), (1.0 * h, 4.35 * h), (0.92 * h, 3.9 * h)]
    g.append(shape(gaunt, '#55585C', curve=False))
    for k in range(3): g.append(shape([(1.0 * h, 3.15 * h + k * 0.3 * h), (1.57 * h, 3.15 * h + k * 0.3 * h), (1.57 * h, 3.25 * h + k * 0.3 * h), (1.0 * h, 3.25 * h + k * 0.3 * h)], Hs['metal'], curve=False))
    g.append(circle(1.28 * h, 3.55 * h, 0.11 * h, '#2B2B2E', sw=1.4) + circle(1.28 * h, 3.55 * h, 0.06 * h, '#7FC9E0', stroke='none', extra='opacity="0.85"'))
    g.append(shape([(-0.2 * h, 0.8 * h), (0.2 * h, 0.8 * h), (0.24 * h, 1.15 * h), (-0.24 * h, 1.15 * h)], skin, curve=False))
    f, w = face(h * 1.04, skin, skin_sh, '#6B5A45', hair, age=1, jaw=1.1)
    g.append(f)
    # beard, moustache, cropped receding hair, scar across the left brow
    g.append(shape([(-1.0 * w, 0.62 * h), (-0.85 * w, 0.92 * h), (-0.35 * w, 1.1 * h), (0.35 * w, 1.1 * h), (0.85 * w, 0.92 * h), (1.0 * w, 0.62 * h),
                    (0.7 * w, 0.85 * h), (0.25 * w, 0.88 * h), (-0.25 * w, 0.88 * h), (-0.7 * w, 0.85 * h)], hair))
    g.append(shape([(-0.32 * w, 0.8 * h), (0.0, 0.76 * h), (0.32 * w, 0.8 * h), (0.36 * w, 0.88 * h), (0.0, 0.83 * h), (-0.36 * w, 0.88 * h)], '#4A4038'))
    g.append(shape([(-1.02 * w, 0.42 * h), (-0.95 * w, 0.1 * h), (-0.4 * w, -0.06 * h), (0.4 * w, -0.06 * h), (0.95 * w, 0.1 * h), (1.02 * w, 0.42 * h),
                    (0.9 * w, 0.22 * h), (0.4 * w, 0.12 * h), (-0.4 * w, 0.12 * h), (-0.9 * w, 0.22 * h)], hair))
    g.append(line([(-0.75 * w, 0.32 * h), (-0.35 * w, 0.62 * h)], '#E7B8A0', 2.2))
    return ''.join(g), H


def nell(L, Hs, H=620):
    h = H / 7.0; g = []
    w = h * 0.33
    skin = '#EECDB3'; skin_sh = '#CDA487'; hair = '#2B1D17'   # fair, freckled
    g.append(both([(-0.33 * h, 6.75 * h), (-0.36 * h, 7.0 * h), (-0.06 * h, 7.0 * h), (-0.08 * h, 6.75 * h)], '#161314', curve=False))
    # dress in the house's dark colour, long white apron
    g.append(shape([(-0.48 * h, 2.6 * h), (0.48 * h, 2.6 * h), (0.95 * h, 6.75 * h), (-0.95 * h, 6.75 * h)], Hs['dark'], curve=False))
    g.append(shape([(-0.6 * h, 1.2 * h), (0.6 * h, 1.2 * h), (0.52 * h, 2.65 * h), (-0.52 * h, 2.65 * h)], Hs['dark'], curve=False))
    g.append(shape([(-0.42 * h, 2.55 * h), (0.42 * h, 2.55 * h), (0.72 * h, 6.5 * h), (-0.72 * h, 6.5 * h)], '#F2EEE5', curve=False))
    g.append(shape([(-0.32 * h, 1.35 * h), (0.32 * h, 1.35 * h), (0.3 * h, 2.6 * h), (-0.3 * h, 2.6 * h)], '#F2EEE5', curve=False))
    for sx in (-1, 1): g.append(line([(sx * 0.32 * h, 1.36 * h), (sx * 0.45 * h, 1.15 * h)], '#E1DACB', 3))
    g.append(shape([(-0.15 * h, 1.0 * h), (0.15 * h, 1.0 * h), (0.18 * h, 1.22 * h), (-0.18 * h, 1.22 * h)], '#F2EEE5', curve=False))
    # chatelaine with the household keys
    g.append(line([(0.45 * h, 2.6 * h), (0.5 * h, 3.3 * h)], Hs['metal'], 2))
    for k in range(3): g.append(line([(0.5 * h, 3.3 * h), (0.42 * h + k * 0.08 * h, 3.62 * h)], Hs['metal'], 2.4))
    g.append(circle(0.5 * h, 3.3 * h, 0.05 * h, 'none', stroke=Hs['metal'], sw=2.2))
    # sleeves rolled to the elbow
    for sx in (-1, 1):
        g.append(arm(sx, 0.55 * h, 1.4 * h, (0.75 * h, 2.6 * h), (0.78 * h, 3.55 * h), 0.25 * h, skin, h))
        g.append(arm(sx, 0.55 * h, 1.4 * h, (0.75 * h, 2.6 * h), (0.75 * h, 2.6 * h), 0.27 * h, Hs['dark'], h))
        g.append(ell(sx * 0.75 * h, 2.58 * h, 0.17 * h, 0.08 * h, '#F2EEE5'))
        g.append(hand(sx * 0.78 * h, 3.68 * h, h, skin))
    g.append(shape([(-0.14 * h, 0.78 * h), (0.14 * h, 0.78 * h), (0.15 * h, 1.04 * h), (-0.15 * h, 1.04 * h)], skin, curve=False))
    # curls escaping the cap
    for sx in (-1, 1):
        for k in range(4): g.append(circle(sx * (0.95 * w + 0.05 * w * (k % 2)), 0.25 * h + k * 0.12 * h, 0.07 * h, hair, sw=1.0))
    f, w = face(h, skin, skin_sh, '#5A3A22', hair, female=True, freckles=True, jaw=0.9)
    g.append(f)
    g.append(shape([(-1.0 * w, 0.4 * h), (-0.9 * w, 0.12 * h), (0.0, 0.05 * h), (0.9 * w, 0.12 * h), (1.0 * w, 0.4 * h), (0.6 * w, 0.24 * h), (0.0, 0.2 * h), (-0.6 * w, 0.24 * h)], hair))
    # white mob cap with a frill
    g.append(shape([(-1.25 * w, 0.18 * h), (-1.1 * w, -0.12 * h), (-0.5 * w, -0.25 * h), (0.5 * w, -0.25 * h), (1.1 * w, -0.12 * h), (1.25 * w, 0.18 * h), (0.0, 0.08 * h)], '#F4F1EA'))
    g.append(line([(-1.2 * w, 0.17 * h), (-0.6 * w, 0.1 * h), (0.0, 0.07 * h), (0.6 * w, 0.1 * h), (1.2 * w, 0.17 * h)], '#D8D2C4', 3))
    return ''.join(g), H


CAST = [('Edric', edric, 'Edric Merrivane, 19'), ('Lisette', lisette, 'Lisette Merrivane, 17'), ('Helena', helena, 'Lady Helena Merrivane, 44'),
        ('Ambrose', ambrose, 'Ambrose Greaves, butler'), ('Tobias', tobias, 'Tobias Hale, master-at-arms'), ('Nell', nell, 'Nell, maid')]


def swatches(x, y, items):
    s = ''
    for i, (lab, col) in enumerate(items):
        s += f'<rect x="{x + i * 150}" y="{y}" width="40" height="26" fill="{col}" stroke="{INK}" stroke-width="1"/>'
        s += f'<text x="{x + i * 150 + 48}" y="{y + 12}" font-size="13" font-family="DejaVu Sans" fill="#2A2224">{lab}</text>'
        s += f'<text x="{x + i * 150 + 48}" y="{y + 26}" font-size="11" font-family="DejaVu Sans Mono" fill="#5A5052">{col}</text>'
    return s


def lineup(lk, hk):
    L, Hs = LOOK[lk], HOUSE[hk]
    W, Hh, ground = 1900, 1060, 900
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{Hh}" viewBox="0 0 {W} {Hh}">',
         '<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#E9E2D3"/><stop offset="1" stop-color="#CFC6B4"/></linearGradient></defs>',
         f'<rect width="{W}" height="{Hh}" fill="url(#bg)"/>',
         f'<line x1="40" y1="{ground}" x2="{W - 40}" y2="{ground}" stroke="#8C8272" stroke-width="2"/>',
         f'<text x="40" y="48" font-size="26" font-family="DejaVu Sans" font-weight="bold" fill="#2A2224">The Merrivane household: mock-up {lk}{hk}</text>',
         f'<text x="40" y="78" font-size="17" font-family="DejaVu Sans" fill="#4A4042">{L["name"]}  ·  {Hs["name"]}  ·  scale 1 cm = 4 px</text>']
    xs = [190, 480, 760, 1060, 1390, 1690]
    for (key, fn, label), x in zip(CAST, xs):
        body, H = fn(L, Hs)
        s.append(f'<g transform="translate({x},{ground - H})">{body}</g>')
        s.append(f'<text x="{x}" y="{ground + 30}" font-size="16" font-family="DejaVu Sans" text-anchor="middle" fill="#2A2224">{label}</text>')
    s.append(swatches(40, ground + 62, [('hair', L['hair']), ('eyes', L['eye']), ('skin', L['skin']), ('house', Hs['main']), ('house dark', Hs['dark']),
                                       ('house light', Hs['light']), ('metal', Hs['metal'])]))
    s.append('</svg>')
    return '\n'.join(s)


def faces_sheet():
    """the family busts in the three looks (house colours A)"""
    W, Hh = 1500, 1380
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{Hh}" viewBox="0 0 {W} {Hh}">',
         f'<rect width="{W}" height="{Hh}" fill="#E6DFD0"/>',
         '<text x="40" y="50" font-size="26" font-family="DejaVu Sans" font-weight="bold" fill="#2A2224">Merrivane family looks: busts (house colours A)</text>']
    for r, lk in enumerate('ABC'):
        L = LOOK[lk]; y0 = 90 + r * 425
        s.append(f'<text x="40" y="{y0 + 24}" font-size="19" font-family="DejaVu Sans" fill="#2A2224">{L["name"]}</text>')
        for c, (key, fn) in enumerate([('Edric', edric), ('Lisette', lisette), ('Helena', helena)]):
            body, H = fn(L, HOUSE['A'])
            hh = H / (7.0 if key == 'Lisette' else 7.5)
            x0 = 40 + c * 480; box = 440
            vb = f'{-1.4 * hh:.1f} {-0.35 * hh:.1f} {2.8 * hh:.1f} {2.5 * hh:.1f}'
            s.append(f'<rect x="{x0}" y="{y0 + 40}" width="{box}" height="{box * 2.5 / 2.8 * 0.85:.0f}" fill="#D9D0BE" stroke="#8C8272"/>')
            s.append(f'<svg x="{x0}" y="{y0 + 40}" width="{box}" height="{box * 2.5 / 2.8 * 0.85:.0f}" viewBox="{vb}" preserveAspectRatio="xMidYMin slice">{body}</svg>')
            s.append(f'<text x="{x0 + box / 2}" y="{y0 + 40 + box * 2.5 / 2.8 * 0.85 + 0:.0f}" dy="-8" font-size="15" font-family="DejaVu Sans" text-anchor="middle" fill="#FFFFFF" stroke="#2A2224" stroke-width="3" paint-order="stroke">{key}</text>')
    s.append('</svg>')
    return '\n'.join(s)


if __name__ == '__main__':
    for lk in 'ABC':
        for hk in 'AC':
            open(os.path.join(OUT, f'household-{lk}{hk}.svg'), 'w').write(lineup(lk, hk))
    open(os.path.join(OUT, 'family-looks.svg'), 'w').write(faces_sheet())
    print('svg written:', sorted(os.listdir(OUT)))
