"""routecard.py: union 0319-0323, the five route title cards ("1st route" .. "5th route" + the route's name) in English.

    python -X utf8 tools/routecard.py show OUTDIR [--zoom N]   # OUTDIR/<fid>_jp.png / _en.png

Each card is one plain union image (512 x 272, 8bpp, palette at 0x0, one gzip group at 0x1800; screen = x 0-479):
a white page, the council seal and a grey "Nth route" watermark in the route's pastel, and the route's name centred
in one line (rows ~119-154): kanji in the route's colour, kana in grey (96, 96, 96), both with a white outline.
The seal and watermark are the same on all five cards, only recoloured, so the background under one card's title is
first rebuilt from the other cards where their titles leave it bare (per-pixel palette-index mapping learned from
the pixels bare on both), and what no card shows is inpainted (OpenCV Telea). The English (script/gfx/routecard.tsv;
the names as cardscreen.tsv's title.1-5) is drawn in M PLUS Rounded 1c Black: {braced} words in the route's colour,
the rest grey, white outline, then quantised to the card's own palette (the file keeps its size: the group is
re-packed in its slot, unionatlas.pack).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import combo  # noqa: E402
import gfx  # noqa: E402
import unionatlas  # noqa: E402

FIDS = (319, 320, 321, 322, 323)
TSV = "routecard.tsv"
FONT = combo.FONT
SS = 4
SCREEN_W = 480                 # x 480-511 is off screen
GREY = (96, 96, 96, 255)       # the kana colour
WHITE = (255, 255, 255, 255)
BAND = (100, 176)              # rows searched for the old title
CORE_DIL = 4                   # px added round the old title's ink (its white outline and anti-aliasing)
DIGITS = (160, 150)            # x < 160 and y > 150: the "Nth" numerals differ per card: never borrowed
CAP = 27                       # English cap height px, at most (the old kanji are ~34 px tall)
STROKE = 2.5                   # white outline px
MAX_W = 450                    # widest line (centred on CENTRE_X)
SQUEEZE = 0.8                  # narrowest horizontal squeeze before the letters shrink
CENTRE_X, CENTRE_Y = 240, 136  # the old title's ink is centred about here


def rows():
    return {int(r["fid"]): r for r in gfx.read_tsv(os.path.join(gfx.GFX, TSV))}


def load(fid):
    d = unionatlas.read(fid)
    g = unionatlas.groups(d, fid)[0]
    return d, g, unionatlas.palette(d, g), unionatlas.indices(d, g)


def theme(rgb):
    """The route's colour: the commonest saturated colour in the title band."""
    band = rgb[BAND[0]:BAND[1], :SCREEN_W].reshape(-1, 3).astype(int)
    sat = band.max(1) - band.min(1)
    cs, n = np.unique(band[(sat > 90) & (band.min(1) < 150)], axis=0, return_counts=True)
    return tuple(int(v) for v in cs[n.argmax()]) + (255,)


def title_mask(rgb, colour):
    """Old title ink (route colour or grey kana, within the band), dilated by CORE_DIL."""
    import cv2
    a = rgb.astype(int)
    near_c = np.abs(a - np.array(colour[:3])).sum(-1) < 90
    near_g = np.abs(a - np.array(GREY[:3])).sum(-1) < 60
    core = near_c | near_g
    core[:BAND[0]] = core[BAND[1]:] = False
    core[:, SCREEN_W - 10:] = False
    k = np.ones((2 * CORE_DIL + 1,) * 2, np.uint8)
    return cv2.dilate(core.astype(np.uint8), k) > 0


def backgrounds():
    """{fid: RGB array with the old title removed}."""
    import cv2
    cards = {}
    for fid in FIDS:
        d, g, pal, idx = load(fid)
        rgb = np.ascontiguousarray(pal[idx][..., :3].astype(np.uint8))
        cards[fid] = (pal, idx, rgb, title_mask(rgb, theme(rgb)))
    h, w = cards[FIDS[0]][1].shape
    yy, xx = np.mgrid[:h, :w]
    keep_out = ((xx < DIGITS[0]) & (yy > DIGITS[1])) | (xx >= SCREEN_W)
    out = {}
    for k in FIDS:
        pal, idx, rgb, mk = cards[k]
        res = rgb.copy()
        filled = np.zeros((h, w), bool)
        for j in FIDS:
            if j == k:
                continue
            _, idx_j, _, mj = cards[j]
            both = ~mk & ~mj & ~keep_out
            cnt = np.bincount(idx_j[both].astype(int) * 256 + idx[both], minlength=65536).reshape(256, 256)
            best, tot = cnt.argmax(1), cnt.sum(1)
            conf = cnt.max(1) / np.maximum(tot, 1)
            tgt = mk & ~mj & ~filled & ~keep_out
            ys, xs = np.where(tgt)
            src = idx_j[ys, xs]
            ok = (tot[src] >= 3) & (conf[src] > 0.6)
            ys, xs = ys[ok], xs[ok]
            res[ys, xs] = pal[best[idx_j[ys, xs]]][:, :3]
            filled[ys, xs] = True
        left = (mk & ~filled).astype(np.uint8) * 255
        out[k] = cv2.inpaint(res, left, 4, cv2.INPAINT_TELEA)
    return out


def text_masks(text, w, h):
    """-> (colour, grey) supersampled fill masks (w*SS x h*SS): one line centred on (CENTRE_X, CENTRE_Y)."""
    segs = combo.segments(text)
    plain = "".join(s for s, _ in segs)
    cap = CAP
    while True:
        f = combo.font_for(cap)
        sx = min(1.0, (MAX_W - 2 * STROKE) * SS / f.getlength(plain))
        if sx >= SQUEEZE or cap <= 10:
            break
        cap -= 0.5
    capb = f.getbbox("H", anchor="ls")
    base = CENTRE_Y * SS + (capb[3] - capb[1]) / 2
    lay, x = [], 0
    for s, hi in segs:
        lay.append((x, s, hi))
        x += f.getlength(s)
    full_w = int(np.ceil(x)) + 8 * SS
    layers = []
    for want in (True, False):
        im = Image.new("L", (full_w, h * SS), 0)
        dr = ImageDraw.Draw(im)
        for x0, s, hi in lay:
            if hi == want:
                dr.text((4 * SS + x0, base), s, font=f, fill=255, anchor="ls")
        layers.append(im)
    both = Image.fromarray(np.maximum(*(np.asarray(i) for i in layers)))
    bx0, _, bx1, _ = both.getbbox()
    tw = max(1, int(round((bx1 - bx0) * sx)))
    res = []
    for im in layers:
        im = im.crop((bx0, 0, bx1, h * SS)).resize((tw, h * SS), Image.LANCZOS)
        o = Image.new("L", (w * SS, h * SS), 0)
        o.paste(im, (CENTRE_X * SS - tw // 2, 0))
        res.append(o)
    return res


def down(im):
    return np.asarray(im.resize((im.width // SS, im.height // SS), Image.LANCZOS), float) / 255


def nearest(rgb, pal):
    """RGB (h, w, 3) -> indices of the nearest opaque palette entries."""
    ok = np.where(pal[:, 3] == 255)[0]
    p = pal[ok, :3].astype(float)
    flat = rgb.reshape(-1, 3).astype(float)
    out = np.empty(len(flat), np.int64)
    for i in range(0, len(flat), 8192):
        d = ((flat[i:i + 8192, None, :] - p[None]) ** 2).sum(-1)
        out[i:i + 8192] = ok[d.argmin(1)]
    return out.reshape(rgb.shape[:2]).astype(np.uint8)


def redraw(fid, bg):
    """-> index array of card fid in English (bg: its rebuilt background RGB)."""
    _, _, pal, idx = load(fid)
    old_rgb = pal[idx][..., :3]
    colour = theme(old_rgb)
    h, w = idx.shape
    hi, lo = text_masks(rows()[fid]["en"], w, h)
    fill_ss = Image.fromarray(np.maximum(np.asarray(hi), np.asarray(lo)))
    edge = down(fill_ss.filter(ImageFilter.MaxFilter(int(2 * STROKE * SS) + 1)))
    px = combo.over([(WHITE, edge), (colour, down(hi)), (GREY, down(lo))], (h, w))
    a = px[..., 3:4].astype(float) / 255
    rgb = (px[..., :3] * a + bg * (1 - a)).round()
    out = idx.copy()
    changed = (np.abs(rgb - old_rgb).sum(-1) > 0)
    changed[:, SCREEN_W:] = False
    ys, xs = np.where(changed)
    out[ys, xs] = nearest(rgb[ys, xs][None], pal)[0]
    return out


def rects():
    """[(group, x0, y0, x1, y1)]: the only pixels this module may change (same for all five cards)."""
    return [(0, 0, BAND[0] - CORE_DIL - 2, SCREEN_W - 1, BAND[1] + CORE_DIL + 2)]


def edits():
    """{"319": .., "323": file bytes} for gfx.union_edits."""
    bgs = backgrounds()
    res = {}
    for fid in FIDS:
        d = unionatlas.read(fid)
        res[str(fid)] = unionatlas.pack(d, {0: redraw(fid, bgs[fid])}, fid)
    return res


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
