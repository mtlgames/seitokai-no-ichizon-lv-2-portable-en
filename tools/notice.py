"""notice.py: union 0492 / 0493, the two boot notices (fiction disclaimer; the piracy notice), in English.

    python -X utf8 tools/notice.py show OUTDIR [--zoom N]   # OUTDIR/<fid>_jp.png / _en.png

Each notice is one plain union image (512 x 272, 8bpp, palette at 0x0 with 16 greys, one gzip group at 0x1800; screen
x 0-479, a pink bar at x 480-511 off screen): black Japanese text (14 px gothic, 18 px line pitch) on white. The text
band is cleared to white and script/gfx/notice.tsv's lines (in order; `-` = a blank line or no Japanese) are drawn
centred on x 240, 18 px apart, the block centred on the old ink's centre, in PT Sans Narrow Bold, anti-aliased, and
quantised to the image's own greys. The file keeps its size (unionatlas.pack; slack: 0492 ~290 bytes, 0493 ~1 KB).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import unionatlas  # noqa: E402

FIDS = (492, 493)
TSV = "notice.tsv"
SIZE = 16             # px; cap height ~11 (the Japanese is ~13 rows tall)
PITCH = 18            # the original line pitch
CENTRE_X = 240        # screen centre
MAX_W = 440           # widest line
BAND = (60, 210)      # rows that may change (the old text: 492 rows 121-152, 493 rows 84-187)
SCREEN_W = 480


def lines(fid):
    """English lines of notice fid, in order ("" = a blank line: `-` in the TSV)."""
    return ["" if r["en"] == "-" else r["en"]
            for r in gfx.read_tsv(os.path.join(gfx.GFX, TSV)) if int(r["fid"]) == fid]


def load(fid):
    d = unionatlas.read(fid)
    g = unionatlas.groups(d, fid)[0]
    return d, unionatlas.palette(d, g), unionatlas.indices(d, g)


def greys(pal):
    """[(index, level)] of the opaque grey palette entries."""
    return [(i, int(pal[i, 0])) for i in range(len(pal))
            if pal[i, 3] == 255 and pal[i, 0] == pal[i, 1] == pal[i, 2]]


def ink_rows(pal, idx):
    rgb = pal[idx][..., :3].astype(int)
    ink = rgb[:, :SCREEN_W].min(-1) < 250
    ys = np.where(ink.any(1))[0]
    return int(ys.min()), int(ys.max())


def mask(fid, h, w):
    """Float 0..1 ink mask of the English block (w x h)."""
    f = ImageFont.truetype(gfx.FONT, SIZE)
    ls = lines(fid)
    asc = f.getbbox("H", anchor="ls")[1]   # negative: cap top above the baseline
    y0, y1 = ink_rows(*load(fid)[1:])
    block = (len(ls) - 1) * PITCH - asc     # first cap top to last baseline
    base = round((y0 + y1) / 2 - block / 2 - asc)
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    for k, text in enumerate(ls):
        if not text:
            continue
        tw = f.getlength(text)
        assert tw <= MAX_W, (fid, text, tw)
        d.text((CENTRE_X - tw / 2, base + k * PITCH), text, font=f, fill=255, anchor="ls")
    return np.asarray(im, float) / 255


def redraw(fid):
    _, pal, idx = load(fid)
    h, w = idx.shape
    g = greys(pal)
    levels = np.array([v for _, v in g])
    ids = np.array([i for i, _ in g])
    m = mask(fid, h, w)
    want = 255 * (1 - m)
    out = idx.copy()
    band = out[BAND[0]:BAND[1] + 1, :SCREEN_W]
    q = ids[np.abs(want[BAND[0]:BAND[1] + 1, :SCREEN_W, None] - levels[None, None]).argmin(-1)]
    band[:] = q
    assert not m[:BAND[0]].any() and not m[BAND[1] + 1:].any()
    return out


def rects():
    """[(group, x0, y0, x1, y1)]: the only pixels this module may change."""
    return [(0, 0, BAND[0], SCREEN_W - 1, BAND[1])]


def edits():
    return {str(fid): unionatlas.pack(load(fid)[0], {0: redraw(fid)}, fid) for fid in FIDS}


def main(argv):
    if argv and argv[0] == "show":
        out = argv[1]
        z = int(argv[argv.index("--zoom") + 1]) if "--zoom" in argv else 1
        os.makedirs(out, exist_ok=True)
        new = edits()
        for fid in FIDS:
            for tag, data in (("jp", unionatlas.read(fid)), ("en", new[str(fid)])):
                im = unionatlas.rgba(data, unionatlas.groups(data, fid)[0])
                im.resize((im.width * z, im.height * z), Image.NEAREST).save(os.path.join(out, f"{fid}_{tag}.png"))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
