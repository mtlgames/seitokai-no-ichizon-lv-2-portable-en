"""ucol.py: decode a column-probe shot (GFX_PROBE=ucol:FID:K:Y0:Y1, tools/gfx.py column_probe): for each sprite
drawn from the probed rows, its screen box and the atlas columns (mod the code period) its left and right edges show.

    python -X utf8 tools/re/ucol.py SHOT.png FID K X,Y,W,H [--err 40] [--base UNPROBED.png]

Bands = runs of screen rows inside X,Y,W,H where some pixel matches a code colour (squared RGB error < err^2);
within a band, the matched columns' first / last screen x and their code (x mod n). Pixels drawn 1:1 only.
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gfx  # noqa: E402
import unionatlas  # noqa: E402


def main(argv):
    shot, fid, k = argv[0], int(argv[1]), int(argv[2])
    x, y, w, h = map(int, argv[3].split(","))
    err = int(argv[argv.index("--err") + 1]) if "--err" in argv else 40
    d = unionatlas.read(fid)
    pal = unionatlas.palette(d, unionatlas.groups(d)[k])
    pick = gfx.code_colours(pal, 64)
    cols = pal[pick][:, :3]
    im = np.asarray(Image.open(shot).convert("RGB"), int)[y:y + h, x:x + w]
    dist = ((im[..., None, :] - cols[None, None]) ** 2).sum(-1)
    code = dist.argmin(-1)
    hit = dist.min(-1) < err * err
    if "--base" in argv:   # the same screen on an unprobed build: only pixels the probe changed count
        base = np.asarray(Image.open(argv[argv.index("--base") + 1]).convert("RGB"), int)[y:y + h, x:x + w]
        hit &= np.abs(im - base).sum(-1) > 0
    rows = hit.sum(1) > 4
    band, out = None, []
    for r in range(h + 1):
        if r < h and rows[r]:
            band = band if band is not None else r
        elif band is not None:
            sub = hit[band:r]
            cs = np.nonzero(sub.any(0))[0]
            mid = band + (r - band) // 2
            line = [(int(c), int(code[mid, c])) for c in range(w) if hit[mid, c]]
            out.append((y + band, y + r - 1, x + int(cs[0]), x + int(cs[-1]), line[0][1], line[-1][1]))
            band = None
    for y0, y1, x0, x1, c0, c1 in out:
        print(f"screen rows {y0}-{y1} x {x0}-{x1} (w {x1 - x0 + 1}): left code {c0}, right code {c1}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
