"""palfind.py: which pr.bin palette colours an image, by matching an atlas crop against an in-game screenshot.

    python -X utf8 tools/palfind.py IDX BPP W H SHOT.png AX,AY,AW,AH SX,SY [--r 12] [--top 5]

IDX is the image resource (raw or gz), BPP/W/H its layout (swizzled). The atlas crop AX,AY,AW,AH is drawn at
about SX,SY on screen at 1:1; every offset within --r pixels is tried. Only fully opaque palette entries count,
so pick an element the game doesn't tint (text, a logo). Prints the best palettes, mean RGB error per pixel.
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prgfx  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("idx", type=int)
    ap.add_argument("bpp", type=int)
    ap.add_argument("w", type=int)
    ap.add_argument("h", type=int)
    ap.add_argument("shot")
    ap.add_argument("crop")
    ap.add_argument("at")
    ap.add_argument("--r", type=int, default=12)
    ap.add_argument("--top", type=int, default=5)
    a = ap.parse_args()
    pr = open(prgfx.PR, "rb").read()
    prgfx.LAYOUT[a.idx] = (a.bpp, a.w, a.h, True, None)
    img = prgfx.indices(pr, a.idx)
    ax, ay, aw, ah = map(int, a.crop.split(","))
    sx, sy = map(int, a.at.split(","))
    crop = img[ay:ay + ah, ax:ax + aw]
    shot = np.asarray(Image.open(a.shot).convert("RGB"), float)
    n = 16 if a.bpp == 4 else 256
    res = []
    for p in range(97, len(prgfx.offsets(pr)) - 1):
        raw = prgfx.resource(pr, p)
        if len(raw) < 4 * n:
            continue
        pal = np.frombuffer(raw[:4 * n], np.uint8).reshape(n, 4).astype(float)
        c = pal[crop]
        m = c[..., 3] >= 250
        if m.sum() < 20:
            continue
        best = None
        for dy in range(-a.r, a.r + 1):
            for dx in range(-a.r, a.r + 1):
                y, x = sy + dy, sx + dx
                if y < 0 or x < 0 or y + ah > shot.shape[0] or x + aw > shot.shape[1]:
                    continue
                d = np.abs(shot[y:y + ah, x:x + aw][m] - c[..., :3][m]).sum(1).mean()
                if best is None or d < best[0]:
                    best = (d, x, y)
        if best:
            res.append((round(best[0], 1), p, best[1], best[2], int(m.sum())))
    for r in sorted(res)[:a.top]:
        print("err %6.1f  palette pr %d  at %d,%d  (%d opaque px)" % r)


if __name__ == "__main__":
    main()
