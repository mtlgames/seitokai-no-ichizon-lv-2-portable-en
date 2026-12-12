"""banner.py: union 0250 / 0251, the hand-lettered paper banner in sc 3's event CG (日本掌握 / 通貨統一), in English.

    python -X utf8 tools/banner.py show OUTDIR [--zoom N]   # OUTDIR/<fid>_jp.png / _en.png, 1225_thumb_*.png

Both files are the same CG (512 x 272, 8bpp, own 256-colour palette, one gzip group) with different brush lettering
down a slanted paper banner, so their difference is exactly the two inks: a pixel is this file's ink where it is
darker than the sibling by more than DIFF, or where both are dark next to such pixels (the overlap). The doodles
under the text are kept (0250's dots, 0251's cat: ink components wholly inside KEEP). Ink the sibling lacks is
replaced by the sibling's pixel; the overlap is inpainted (Telea). The English (script/gfx/banner.tsv, lines split on
`/`; `-word` = a small connecting word) is then written down the banner in Permanent Marker, one line across the
banner per entry, each line as large as its width allows (squeezed to no less than MIN_SQUEEZE), rotated to the
banner's slant, the block spread over the
rows the kanji used, in the kanji's own ink colour; the changed pixels are quantised to the file's palette.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import caption  # noqa: E402
import gfx  # noqa: E402
import unionatlas  # noqa: E402

FIDS = (250, 251)
SIBLING = {250: 251, 251: 250}
TSV = "banner.tsv"
FONT = os.path.join(gfx.ROOT, "fonts", "PermanentMarker-Regular.ttf")
SS = 4
DIFF = 30                       # how much darker than the sibling (mean rgb) a pixel must be to be ink
PAPER = 170                     # ... where the sibling is at least this bright (paper); palettes differ slightly
RECT = (180, 0, 330, 271)       # x0 y0 x1 y1: the banner's box; nothing outside it changes
KEEP = {250: (298, 232, 322, 271), 251: (250, 227, 330, 271)}   # doodles kept (components wholly inside)
SPAN = {250: (22, 262), 251: (22, 222)}    # rows the English block fills (the kanji's rows, above the doodles)
AXIS = ((234.0, 20.0), (263.0, 255.0))     # two points on the banner's centre line (x, y)
HALF = 36                       # px either side of the centre line that are paper (the edges are ~38 out)
HALF_OWN = 46                   # ... where ink one file has and the other lacks is looked for (strokes reach 44)
BRIGHT = 235                    # mean rgb: a pixel at least this bright is left as it is (rim of the hole)
BANNER_TOP = 14                 # rows above: the hand holding it (the kanji start at row 16)
DARK = 120                      # mean rgb below which a banner pixel is ink
RIM = 215                       # ... and its anti-aliased rim, next to such ink
MAXW = 68                       # widest line across the banner, px
MAX_SIZE = 40                   # font size cap, px
MIN_SQUEEZE = 0.55
SMALL = 0.7                     # size of a line written `-word` (a small connecting word), x MAX_SIZE
MAX_GAP = 14                    # px between lines; more spare rows -> the block is centred in SPAN
# The CG album (union 1225: 5 groups of 66 x 38 thumbnails, 7 a row) shows 0250 at group 2, row 1, column 5. The
# thumbnail is the CG's 480 x 272 frame scaled bicubic (mean error 6 rgb against the original, the palette's rounding).
# 0251 has no thumbnail.
THUMB_FID, THUMB_OF = 1225, 250
THUMB = (2, 330, 38, 395, 75)   # group x0 y0 x1 y1
THUMB_SRC_W = 480
THUMB_EPS = 6                   # rgb change below which a thumbnail pixel keeps its original index


def angle():
    (x0, y0), (x1, y1) = AXIS
    return float(np.degrees(np.arctan2(x1 - x0, y1 - y0)))   # > 0: the banner leans right going down


def centre_x(y):
    (x0, y0), (x1, y1) = AXIS
    return x0 + (y - y0) * (x1 - x0) / (y1 - y0)


def lines(fid):
    r = [r for r in gfx.read_tsv(os.path.join(gfx.GFX, TSV)) if int(r["fid"]) == fid]
    assert len(r) == 1, fid
    return r[0]["en"].split("/")


def load(fid):
    d = unionatlas.read(fid)
    g = unionatlas.groups(d, fid)[0]
    pal = unionatlas.palette(d, g)
    idx = unionatlas.indices(d, g)
    return d, pal, idx


def rgba_of(fid):
    _, pal, idx = load(fid)
    return pal[idx].astype(float)


def in_rect(shape):
    m = np.zeros(shape, bool)
    x0, y0, x1, y1 = RECT
    m[y0:y1 + 1, x0:x1 + 1] = True
    return m


def banner(shape, half=HALF):
    """Bool mask of the paper: within `half` px of the centre line, below the hand."""
    ys, xs = np.mgrid[0:shape[0], 0:shape[1]]
    m = np.abs(xs - centre_x(ys)) <= half
    m[:BANNER_TOP] = False
    return m


def inks(fid):
    """(own, overlap) bool masks: this file's ink the sibling lacks, and ink both files share; doodles excluded."""
    import cv2
    a, b = rgba_of(fid)[..., :3], rgba_of(SIBLING[fid])[..., :3]
    la, lb = a.mean(-1), b.mean(-1)
    paper = banner(la.shape)
    wide = banner(la.shape, HALF_OWN)
    own = wide & (lb - la > DIFF) & (lb > PAPER)
    other = wide & (la - lb > DIFF) & (la > PAPER)
    # ink both files share: dark in both, in a dark region that touches either file's own ink (the art's own dark
    # lines, the clip and the hand's outline touch neither), with its anti-aliased rim
    core = paper & (la < RIM) & (lb < RIM)
    n, lab, _, _ = cv2.connectedComponentsWithStats(core.astype(np.uint8), connectivity=8)
    touch = np.unique(lab[caption.grow(own | other, 1) & core])
    core = np.isin(lab, touch[touch > 0]) & (la < DARK) & (lb < DARK)
    both = paper & (la < RIM) & (lb < RIM) & caption.grow(core, 2)
    ink = own | both
    n, lab, st, _ = cv2.connectedComponentsWithStats(ink.astype(np.uint8), connectivity=8)
    x0, y0, x1, y1 = KEEP[fid]
    for k in range(1, n):
        x, y, w, h = st[k, :4]
        if x >= x0 and y >= y0 and x + w - 1 <= x1 and y + h - 1 <= y1:
            ink[lab == k] = False
    return ink & ~both, ink & both


def ink_colour(fid):
    own, _ = inks(fid)
    px = rgba_of(fid)[..., :3][own]
    dark = px[px.mean(-1) < 60]
    return tuple(int(v) for v in np.median(dark, 0))


def clean(fid):
    """RGBA float with the kanji gone, and the mask of pixels that changed."""
    own, both = inks(fid)
    sib = rgba_of(SIBLING[fid])
    out = rgba_of(fid)
    bright = out[..., :3].mean(-1) >= BRIGHT
    cover = caption.grow(own, 1) & ~caption.grow(both, 1)
    sib_ink = caption.grow(inks(SIBLING[fid])[0], 2)   # the sibling's own ink and its rim: never copied
    take = cover & ~sib_ink & ~bright
    out[take] = sib[take]
    near = caption.grow(own | both, 2) & banner(own.shape, HALF_OWN) & ~bright
    hole = (own | both | near) & ~take
    out = caption.inpaint(out, hole, 4)
    return out, take | hole


def layout(fid):
    """[(text, size, squeeze, centre_y)] for each line."""
    f_cache = {}
    rows = []
    for t in lines(fid):
        size = MAX_SIZE
        if t.startswith("-"):           # a small connecting word
            t, size = t[1:], round(MAX_SIZE * SMALL)
        while True:
            f = f_cache.setdefault(size, ImageFont.truetype(FONT, size * SS))
            x0, y0, x1, y1 = f.getbbox(t, anchor="ls")
            w, h = (x1 - x0) / SS, (y1 - y0) / SS
            sq = min(1.0, MAXW / w)
            if sq >= MIN_SQUEEZE:
                break
            size -= 1
        rows.append([t, size, sq, h])
    lo, hi = SPAN[fid]
    total = sum(r[3] for r in rows)
    gap = min(MAX_GAP, (hi - lo - total) / max(1, len(rows) - 1))
    assert gap >= 3, (fid, "lines too tall for the banner", total, hi - lo)
    y = lo + ((hi - lo) - (total + gap * (len(rows) - 1))) / 2
    out = []
    for t, size, sq, h in rows:
        out.append((t, size, sq, y + h / 2))
        y += h + gap
    return out


def text_alpha(fid, shape):
    """Float 0..1 mask (screen) of the English, rotated to the banner."""
    hh, ww = shape
    big = Image.new("L", (ww * SS, hh * SS), 0)
    for t, size, sq, cy in layout(fid):
        f = ImageFont.truetype(FONT, size * SS)
        x0, y0, x1, y1 = f.getbbox(t, anchor="ls")
        pad = 8 * SS
        tmp = Image.new("L", (x1 - x0 + 2 * pad, y1 - y0 + 2 * pad), 0)
        ImageDraw.Draw(tmp).text((pad - x0, pad - y0), t, font=f, fill=255, anchor="ls")
        if sq < 1:
            tmp = tmp.resize((max(1, round(tmp.width * sq)), tmp.height), Image.LANCZOS)
        tmp = tmp.rotate(angle(), resample=Image.BICUBIC, expand=True)
        cx = centre_x(cy)
        big.paste(tmp, (round(cx * SS - tmp.width / 2), round(cy * SS - tmp.height / 2)), tmp)
    return np.asarray(big.resize((ww, hh), Image.BOX), float) / 255


def redraw(fid):
    _, pal, idx = load(fid)
    bg, changed = clean(fid)
    a = text_alpha(fid, idx.shape)
    box = in_rect(idx.shape)
    assert (a[~box] < 0.02).all(), (fid, "text runs out of the banner box")
    a[~box] = 0
    col = np.array(ink_colour(fid), float)
    bg[..., :3] = col * a[..., None] + bg[..., :3] * (1 - a[..., None])
    mask = (changed | (a > 0.02)) & box
    return caption.quantise(pal, bg, idx, mask)


def scaled(fid, idx):
    """The CG's visible 480 x 272 frame from index canvas `idx`, scaled as the album thumbnails are (bicubic)."""
    _, pal, _ = load(fid)
    im = Image.fromarray(pal[idx][:, :THUMB_SRC_W, :3].astype(np.uint8))
    return np.asarray(im.resize((THUMB[3] - THUMB[1] + 1, THUMB[4] - THUMB[2] + 1), Image.BICUBIC), float)


def thumb():
    """Union 1225 (CG album thumbnails) group THUMB[0] with 0250's thumbnail in English: where the redraw changes the
    scaled CG (grown by a pixel), the scaled English CG itself, quantised to the group's own palette (shared by 16
    thumbs); elsewhere the original pixels. (Adding the difference to the original thumbnail instead left grey kanji
    residue: the original is not exactly this rescale.)"""
    import cv2
    d = unionatlas.read(THUMB_FID)
    g = unionatlas.groups(d, THUMB_FID)[THUMB[0]]
    idx, pal = unionatlas.indices(d, g), unionatlas.palette(d, g)
    _, x0, y0, x1, y1 = THUMB
    en = scaled(THUMB_OF, redraw(THUMB_OF))
    changed = np.abs(en - scaled(THUMB_OF, load(THUMB_OF)[2])).max(-1) > THUMB_EPS
    changed = cv2.dilate(changed.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    rgba = pal[idx].astype(float)
    rgba[y0:y1 + 1, x0:x1 + 1, :3] = en
    mask = np.zeros(idx.shape, bool)
    mask[y0:y1 + 1, x0:x1 + 1] = changed
    return caption.quantise(pal, rgba, idx, mask)


def rects(fid=None):
    """[(group, x0, y0, x1, y1)]: the only pixels this module may change."""
    return [THUMB] if fid == THUMB_FID else [(0, *RECT)]


def edits():
    out = {str(fid): unionatlas.pack(load(fid)[0], {0: redraw(fid)}, fid) for fid in FIDS}
    out[str(THUMB_FID)] = unionatlas.pack(unionatlas.read(THUMB_FID), {THUMB[0]: thumb()}, THUMB_FID)
    return out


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
        for tag, data in (("jp", unionatlas.read(THUMB_FID)), ("en", new[str(THUMB_FID)])):
            k, x0, y0, x1, y1 = THUMB
            im = unionatlas.rgba(data, unionatlas.groups(data, THUMB_FID)[k]).crop((x0, y0, x1 + 1, y1 + 1))
            zz = max(z, 4)
            im.resize((im.width * zz, im.height * zz), Image.NEAREST).save(
                os.path.join(out, f"{THUMB_FID}_thumb_{tag}.png"))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
