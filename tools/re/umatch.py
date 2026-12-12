"""umatch.py: where on a union atlas group a screen sprite comes from (1:1 sprites): match the sprite's ink on a
shot against the atlas ink, by IoU over every offset.

    python -X utf8 tools/re/umatch.py SHOT.png FID K X,Y,W,H [--ink pink|white|dark] [--rows Y0:Y1]

X,Y,W,H = the sprite's screen box (e.g. from a column probe, tools/re/ucol.py); prints the best atlas (x, y) of
the box's top-left and the IoU. --ink picks which screen pixels count as ink (default pink: r - g > 60).
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import unionatlas  # noqa: E402

INK = {
    "pink": lambda c: (c[..., 0] - c[..., 1]) > 60,
    "white": lambda c: c.min(-1) > 235,
    "dark": lambda c: c.max(-1) < 90,
}


def main(argv):
    shot, fid, k = argv[0], int(argv[1]), int(argv[2])
    x, y, w, h = map(int, argv[3].split(","))
    ink = argv[argv.index("--ink") + 1] if "--ink" in argv else "pink"
    d = unionatlas.read(fid)
    g = unionatlas.groups(d, fid)[k]
    A = unionatlas.palette(d, g)[unionatlas.indices(d, g)]
    y0, y1 = (map(int, argv[argv.index("--rows") + 1].split(":")) if "--rows" in argv else (0, A.shape[0] - 1))
    scr = np.asarray(Image.open(shot).convert("RGB"), int)[y:y + h, x:x + w]
    m = INK[ink](scr)
    am = (A[..., 3] > 128) & INK[ink](A[..., :3])
    best = (0, None)
    for ay in range(max(0, y0), min(y1, A.shape[0] - h) + 1):
        for ax in range(0, A.shape[1] - w + 1):
            a = am[ay:ay + h, ax:ax + w]
            u = (a | m).sum()
            if u:
                iou = (a & m).sum() / u
                if iou > best[0]:
                    best = (iou, (ax, ay))
    print(f"screen box {x},{y},{w},{h} <- atlas {best[1]} IoU {best[0]:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
