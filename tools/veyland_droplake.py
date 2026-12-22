"""Remove a lake and the streams that feed it, turning them back into land.

Usage: python3 veyland_droplake.py SRCDIR OUTDIR X Y
Lakes are closed basins, so the water connected to the lake at (X, Y) is the lake plus its own
inflowing streams; removing all of it keeps the rule that every river ends in a lake or the sea.
The paint under the removed water takes the colour of the nearest land around it.
"""
import os, shutil, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

SRC, OUT, X, Y = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
os.makedirs(OUT, exist_ok=True)
land = np.asarray(Image.open(f'{SRC}/land.png')).copy()
paint = np.asarray(Image.open(f'{SRC}/paint.png').convert('RGBA')).copy()
lab, _ = ndi.label(land == 2, structure=np.ones((3, 3)))
assert lab[Y, X], 'no inland water at that point'
gone = lab == lab[Y, X]
land[gone] = 1
# paint: copy the nearest pixel that is land and not water-coloured, then soften the seam
src = (land == 1) & ~gone & ~ndi.binary_dilation(lab > 0, iterations=2)
_, (iy, ix) = ndi.distance_transform_edt(~src, return_indices=True)
fill = paint[iy, ix]
soft = np.stack([ndi.gaussian_filter(fill[..., c].astype(float), 3) for c in range(4)], -1)
area = ndi.binary_dilation(gone, iterations=2)
paint[area] = soft[area].round().astype(np.uint8)
Image.fromarray(land).save(f'{OUT}/land.png')
Image.fromarray(paint, 'RGBA').save(f'{OUT}/paint.png')
shutil.copy(f'{SRC}/vec.json', f'{OUT}/vec.json')
print('water px removed', int(gone.sum()), '=', int(gone.sum()) * 4, 'km2')
