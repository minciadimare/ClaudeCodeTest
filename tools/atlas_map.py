#!/usr/bin/env python3
"""Helpers for Atlas Desk cloud maps (see docs/atlas-desk-cloud.md). Needs Pillow.

  atlas_map.py new DIR W H                 blank map: DIR/land.png, DIR/paint.png, DIR/vec.json
  atlas_map.py land DIR POLYS.json [CODE]  fill polygons ([[[x,y],...], ...]) with land code (1 land, 2 inland water, 0 sea)
  atlas_map.py show DIR OUT.png            rough preview: land codes, paint, stamps as dots, texts as labels
  atlas_map.py info DIR                    sizes, land share, counts of vec objects
  atlas_map.py doc DIR ID NAME LAND PAINT VEC [--parent-json FILE]   print a maps/<id> document (asset ids as given)
"""
import json, os, sys, time
from PIL import Image, ImageDraw

LAND_RGB = {0: (63, 120, 166), 1: (196, 186, 150), 2: (90, 150, 200)}


def new(d, w, h):
    os.makedirs(d, exist_ok=True)
    Image.new('L', (w, h), 0).save(f'{d}/land.png')
    Image.new('RGBA', (w, h), (0, 0, 0, 0)).save(f'{d}/paint.png')
    json.dump({'stamps': [], 'lines': [], 'shapes': [], 'texts': [], 'notes': []}, open(f'{d}/vec.json', 'w'))


def land(d, polys_file, code=1):
    im = Image.open(f'{d}/land.png').convert('L')
    dr = ImageDraw.Draw(im)
    for poly in json.load(open(polys_file)):
        dr.polygon([tuple(p) for p in poly], fill=int(code))
    im.save(f'{d}/land.png')


def show(d, out):
    lm = Image.open(f'{d}/land.png').convert('L')
    w, h = lm.size
    lut = [LAND_RGB.get(i, (255, 0, 255)) for i in range(256)]
    base = Image.new('RGB', (w, h))
    px = lm.get_flattened_data() if hasattr(lm, 'get_flattened_data') else lm.getdata()
    base.putdata([lut[v] for v in px])
    if os.path.exists(f'{d}/paint.png'):
        base = Image.alpha_composite(base.convert('RGBA'), Image.open(f'{d}/paint.png').convert('RGBA')).convert('RGB')
    dr = ImageDraw.Draw(base)
    vec = json.load(open(f'{d}/vec.json')) if os.path.exists(f'{d}/vec.json') else {}
    for s in vec.get('stamps', []):
        dr.ellipse([s['x'] - 4, s['y'] - 4, s['x'] + 4, s['y'] + 4], fill=(40, 30, 20))
    for t in vec.get('texts', []):
        dr.text((t['x'], t['y']), t.get('text', ''), fill=(0, 0, 0), anchor='mm')
    for n in vec.get('notes', []):
        dr.rectangle([n['x'] - 5, n['y'] - 6, n['x'] + 5, n['y'] + 6], outline=(0, 0, 0), fill=(247, 243, 232))
    base.save(out)


def info(d):
    lm = Image.open(f'{d}/land.png').convert('L')
    hist = lm.histogram()
    tot = sum(hist)
    vec = json.load(open(f'{d}/vec.json'))
    print({'size': lm.size, 'sea%': round(hist[0] * 100 / tot, 1), 'land%': round(hist[1] * 100 / tot, 1),
           'water%': round(hist[2] * 100 / tot, 1), **{k: len(v) for k, v in vec.items() if isinstance(v, list)}})


def doc(d, mid, name, land_id, paint_id, vec_id, link=None):
    w, h = Image.open(f'{d}/land.png').size
    return {'id': mid, 'name': name, 'savedAt': int(time.time() * 1000), 'w': w, 'h': h, 'scale': {'v': 10, 'u': 'km'},
            'wrap': False, 'link': link, 'thumb': '', 'by': 'agent', 'land': land_id, 'paint': paint_id, 'vec': vec_id,
            'preview': None, 'previewAt': 0, 'landHash': '', 'paintHash': '', 'vecHash': ''}


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    cmd = a[0]
    if cmd == 'new':
        new(a[1], int(a[2]), int(a[3]))
    elif cmd == 'land':
        land(a[1], a[2], a[3] if len(a) > 3 else 1)
    elif cmd == 'show':
        show(a[1], a[2])
    elif cmd == 'info':
        info(a[1])
    elif cmd == 'doc':
        link = json.load(open(a[a.index('--parent-json') + 1])) if '--parent-json' in a else None
        print(json.dumps(doc(a[1], a[2], a[3], a[4], a[5], a[6], link), indent=1))
    else:
        sys.exit(__doc__)
