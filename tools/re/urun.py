"""urun.py: on one screen row of a column-probe shot (GFX_PROBE=ucol:FID:K:Y0:Y1), the runs where the code colour
steps +1 per pixel (a 1:1 sprite). Use when ucol.py's band boxes merge (probed bars, a short code period).

    python -X utf8 tools/re/urun.py SHOT.png FID K Y [X0 X1] [--err 30]

Each run: its screen x range, width and first / last code. A sprite's atlas x0 = first code (mod n, n printed);
pick the multiple of n that lands on the Japanese ink (unionatlas.py show) - width is exact.
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gfx  # noqa: E402
import unionatlas  # noqa: E402


def main(argv):
    err = int(argv[argv.index("--err") + 1]) if "--err" in argv else 30
    pos = [a for i, a in enumerate(argv) if a != "--err" and (i == 0 or argv[i - 1] != "--err")]
    shot, fid, k, y = pos[0], int(pos[1]), int(pos[2]), int(pos[3])
    x0, x1 = (int(pos[4]), int(pos[5])) if len(pos) > 5 else (0, 479)
    d = unionatlas.read(fid)
    pal = unionatlas.palette(d, unionatlas.groups(d)[k])
    pick = gfx.code_colours(pal, 64)
    n = len(pick)
    cols = pal[pick][:, :3].astype(int)
    row = np.asarray(Image.open(shot).convert("RGB"), int)[y]
    dist = ((row[:, None, :] - cols[None]) ** 2).sum(-1)
    code, ok = dist.argmin(-1), dist.min(-1) < err * err
    print(f"code period n = {n}")
    x = x0
    while x <= x1:
        if not ok[x]:
            x += 1
            continue
        s = x
        while x + 1 <= x1 and ok[x + 1] and code[x + 1] == (code[x] + 1) % n:
            x += 1
        if x - s >= 3:
            print(f"screen x {s}-{x} (w {x - s + 1}) codes {code[s]}..{code[x]}")
        x += 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
