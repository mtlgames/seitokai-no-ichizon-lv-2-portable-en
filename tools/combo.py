"""combo.py: union 1231, the card-combo reveal banner (docs/re/graphics.md §1231) in English.

    python -X utf8 tools/combo.py show OUTDIR [--zoom N]   # OUTDIR/1231_g<k>_jp.png / _en.png, each group as coloured

When the three held cards of a combo are confirmed (card screen, EBOOT combo table 0x12B3F0), the game shows
CHECKING... / CHECK OK!! (g0, English already), then the combo's title on a stripe across the screen, its katakana
reading on a thinner stripe below, then the combo's daydream (sc 7-31). g1-g5 hold the 25 titles (5 rows of
320 x 40 each, ink centred on x 160; route r's combos = group r), g6-g10 their readings (5 rows of 320 x 22).
Titles: chunky rounded letters (M PLUS Rounded 1c Black), black outline and drop shadow; the original fills some
characters red (two tones, light lower half) and the rest white: in script/gfx/combo_banner.tsv a {braced} run is
red. Readings: the Hepburn romaji (D2: no macrons) in white with a black outline.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import ride  # noqa: E402
import unionatlas  # noqa: E402

FID = 1231
FONT = os.path.join(gfx.ROOT, "fonts", "MPLUSRounded1c-Black-latin.ttf")
TSV = "combo_banner.tsv"
SS = 4
W = 320                                  # sprite width (ink centred on x 160 in every row)
TITLE_H, READ_H = 40, 22                 # row pitch = sprite height
TITLE_CAP, READ_CAP = 22, 11             # cap height px
TITLE_STROKE, READ_STROKE = 2, 1.5
MARGIN = 3                               # blank px kept at the sprite's sides
SQUEEZE = 0.72                           # narrowest horizontal squeeze before the letters shrink
RED_TOP, RED_LOW = (255, 94, 120, 255), (255, 155, 175, 255)
WHITE, BLACK = (255, 255, 255, 255), (4, 0, 0, 255)
SHADOW = (4, 0, 0, 150)                  # the outline, 2 px down-right


def rows():
    return gfx.read_tsv(os.path.join(gfx.GFX, TSV))


def segments(text):
    """'{One} Last {Push}' -> [('One', True), (' Last ', False), ('Push', True)]."""
    out, red, cur = [], False, ""
    for c in text:
        if c in "{}":
            if cur:
                out.append((cur, red))
            cur, red = "", c == "{"
        else:
            cur += c
    if cur:
        out.append((cur, red))
    return out


def font_for(cap):
    f = ImageFont.truetype(FONT, 100)
    b = f.getbbox("H", anchor="ls")
    return ImageFont.truetype(FONT, max(6, int(round(100 * cap * SS / (b[3] - b[1])))))


def masks(text, h, cap, stroke):
    """-> (red, white) supersampled fill masks (Image L, W*SS x h*SS): the text on one line, centred, baseline so
    the caps sit mid-row; squeezed to fit W - 2 (MARGIN + stroke + 2), then shrunk."""
    segs = segments(text)
    plain = "".join(s for s, _ in segs)
    room = (W - 2 * (MARGIN + stroke + 2)) * SS
    while True:
        f = font_for(cap)
        tw = f.getlength(plain)
        sx = min(1.0, room / tw)
        if sx >= SQUEEZE or cap <= 6:
            break
        cap -= 0.5
    capb = f.getbbox("H", anchor="ls")
    base = (h * SS + (capb[3] - capb[1])) / 2 - 1 * SS        # caps centred (1 px up: room for the shadow)
    lay = []
    x = 0
    for s, red in segs:
        lay.append((x, s, red))
        x += f.getlength(s)
    full_w = int(np.ceil(x)) + 8 * SS
    out = []
    for want in (True, False):
        im = Image.new("L", (full_w, h * SS), 0)
        dr = ImageDraw.Draw(im)
        for x0, s, red in lay:
            if red == want:
                dr.text((4 * SS + x0, base), s, font=f, fill=255, anchor="ls")
        out.append(im)
    both = Image.fromarray(np.maximum(np.asarray(out[0]), np.asarray(out[1])))
    bx0, _, bx1, _ = both.getbbox()
    tw = max(1, int(round((bx1 - bx0) * sx)))
    res = []
    for im in out:
        im = im.crop((bx0, 0, bx1, h * SS)).resize((tw, h * SS), Image.LANCZOS)
        o = Image.new("L", (W * SS, h * SS), 0)
        o.paste(im, ((W * SS - tw) // 2, 0))
        res.append(o)
    return res


LEVELS = 8                             # alpha steps per mask: fewer edge shades -> the group fits its gzip slot


def down(im, levels=LEVELS):
    m = np.asarray(im.resize((im.width // SS, im.height // SS), Image.LANCZOS), float) / 255
    return np.round(m * levels) / levels


def over(layers, shape):
    """[(rgba colour or (h, w, 4) array, mask)] bottom first -> RGBA uint8 (premultiplied 'over')."""
    pm = np.zeros(shape + (4,))
    for colour, mask in layers:
        c = np.broadcast_to(np.asarray(colour, float), shape + (4,))
        a = mask * c[..., 3] / 255
        src = np.concatenate([c[..., :3] * a[..., None], a[..., None] * 255], -1)
        pm = src + pm * (1 - a[..., None])
    alpha = pm[..., 3:]
    rgb = np.where(alpha > 0, pm[..., :3] * 255 / np.maximum(alpha, 1e-6), 0)
    return np.concatenate([rgb, alpha], -1).clip(0, 255).round().astype(np.uint8)


def render(text, h, cap, stroke, shadow):
    """-> RGBA uint8 (h x W) of one title (shadow=True) or reading."""
    red, white = masks(text, h, cap, stroke)
    fill_ss = Image.fromarray(np.maximum(np.asarray(red), np.asarray(white)))
    edge_ss = fill_ss.filter(ImageFilter.MaxFilter(int(2 * stroke * SS) + 1))
    red, white, edge = down(red), down(white), down(edge_ss)
    layers = []
    if shadow:
        sh = Image.new("L", edge_ss.size, 0)
        sh.paste(edge_ss, (2 * SS, 2 * SS))
        layers.append((SHADOW, down(sh, 1)))
    layers.append((BLACK, edge))
    if red.any():
        ys = np.where(red.max(1) > 0.5)[0]
        mid = (ys.min() + ys.max()) / 2 if len(ys) else h / 2
        tone = np.where((np.arange(h) <= mid)[:, None, None], RED_TOP, RED_LOW).astype(float)
        tone = np.broadcast_to(tone, (h, W, 4))
        layers.append((tone, red))
    layers.append((WHITE, white))
    return over(layers, (h, W))


def items():
    """[(group, x0, y0, x1, y1, text, kind)] for every banner piece this module draws."""
    out = []
    for r in rows():
        g, j = int(r["group"]), int(r["row"])
        out.append((g, 0, TITLE_H * j, W - 1, TITLE_H * j + TITLE_H - 1, r["en"], "title"))
        out.append((g + 5, 0, READ_H * j, W - 1, READ_H * j + READ_H - 1, r["reading_en"], "reading"))
    return out


def group_edits(d=None):
    d = d or unionatlas.read(FID)
    gs = unionatlas.groups(d, FID)
    arrs, used = {}, {}
    for k, x0, y0, x1, y1, text, kind in items():
        g = gs[k]
        pal = unionatlas.palette(d, g)
        a = arrs.setdefault(k, unionatlas.indices(d, g).copy())
        h = y1 - y0 + 1
        px = render(text, h, TITLE_CAP, TITLE_STROKE, True) if kind == "title" else \
            render(text, h, READ_CAP, READ_STROKE, False)
        # only entries the original group uses: fewer distinct edge shades, so the group still fits its gzip slot
        allowed = used.setdefault(k, set(np.unique(unionatlas.indices(d, g)).tolist()))
        a[y0:y1 + 1, x0:x1 + 1] = ride.quantize_to(px, pal, allowed)
    return arrs


def rects():
    """[(group, x0, y0, x1, y1)]: the only pixels this module may change."""
    return [it[:5] for it in items()]


def edits():
    """{"1231": file bytes} for gfx.union_edits."""
    d = unionatlas.read(FID)
    return {str(FID): unionatlas.pack(d, group_edits(d), FID)}


def main(argv):
    if argv and argv[0] == "show":
        out = argv[1]
        z = int(argv[argv.index("--zoom") + 1]) if "--zoom" in argv else 1
        os.makedirs(out, exist_ok=True)
        d = unionatlas.read(FID)
        new = edits()[str(FID)]
        for k in sorted({it[0] for it in items()}):
            for tag, data in (("jp", d), ("en", new)):
                im = unionatlas.rgba(data, unionatlas.groups(data, FID)[k])
                bg = Image.new("RGBA", im.size, (120, 120, 120, 255))
                bg.alpha_composite(im)
                bg.resize((bg.width * z, bg.height * z), Image.NEAREST).save(os.path.join(out, f"{FID}_g{k}_{tag}.png"))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
