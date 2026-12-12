"""eye.py: union 1230, the 杉崎EYE 発動 timed choice (FF0B / FF0A; docs/re/graphics.md §1230) in English.

    python -X utf8 tools/eye.py show OUTDIR [--zoom N]   # OUTDIR/1230_g<k>_jp.png / _en.png, each group as coloured

After one of Ken's lecherous lines the script runs FF0B + FF0A: a "杉崎EYE 発動" banner (g1: two white pieces with
a soft black shadow, the second under the end of the first), then a 5-second countdown (g0 digits) between two
faint bands: 理 . 性 around CLOSE UP (top, cyan) and 本 . 能 around LOW ANGLE (bottom, magenta). The word is split
over the two flank pieces, so the English is too: REA . SON, INST . INCT (script/gfx/eye.tsv). Flank pieces keep
the original's translucent fill colour and glow; banner pieces are white with the same shadow.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import combo  # noqa: E402
import gfx  # noqa: E402
import ride  # noqa: E402
import unionatlas  # noqa: E402

FID = 1230
TSV = "eye.tsv"
SS = combo.SS
BANNER_FONT = combo.FONT                 # M PLUS Rounded 1c Black
FLANK_FONT = gfx.FONT                    # PT Sans Narrow Bold
MARGIN = 3
SHADOW_OFF, SHADOW_BLUR, SHADOW_A = 4, 1.5, 170   # the original: black, ~4 px down-right, soft, alpha up to ~170
GLOW = 2                                 # flank glow px (the original's faint halo)


def rows():
    return gfx.read_tsv(os.path.join(gfx.GFX, TSV))


def fitted(text, font, w, h, margin, squeeze):
    """Supersampled mask (w x h) of `text` as large as fits the room (squeezed down to `squeeze`), centred."""
    f = ImageFont.truetype(font, 100 * SS)
    box = f.getbbox(text, anchor="ls")
    im = Image.new("L", (box[2] - box[0] + 8 * SS, box[3] - box[1] + 8 * SS), 0)
    ImageDraw.Draw(im).text((4 * SS - box[0], 4 * SS - box[1]), text, font=f, fill=255, anchor="ls")
    im = im.crop(im.getbbox())
    rw, rh = (w - 2 * margin) * SS, (h - 2 * margin) * SS
    scale = rh / im.height
    sx = min(1.0, rw / (im.width * scale))
    if sx < squeeze:
        scale *= sx / squeeze
        sx = squeeze
    tw, th = max(1, int(im.width * scale * sx)), max(1, int(im.height * scale))
    im = im.resize((tw, th), Image.LANCZOS)
    out = Image.new("L", (w * SS, h * SS), 0)
    out.paste(im, ((w * SS - tw) // 2, (h * SS - th) // 2))
    return out


def flank_colour(rgba):
    """The piece's fill: its commonest colour among the most opaque pixels."""
    vis = rgba[rgba[..., 3] > 0].astype(int)
    top = vis[vis[:, 3] >= vis[:, 3].max() - 4]
    cs, n = np.unique(top, axis=0, return_counts=True)
    return tuple(int(v) for v in cs[n.argmax()])


def piece(r, old_rgba):
    x0, y0, x1, y1 = (int(r[c]) for c in ("x0", "y0", "x1", "y1"))
    w, h = x1 - x0 + 1, y1 - y0 + 1
    if r["style"] == "flank":
        c = flank_colour(old_rgba)
        m = fitted(r["en"], FLANK_FONT, w, h, MARGIN + GLOW + 1, 0.75)   # the blurred halo spreads ~GLOW + 1
        glow = m.filter(ImageFilter.MaxFilter(2 * GLOW * SS + 1)).filter(ImageFilter.GaussianBlur(GLOW * SS / 2))
        halo = (c[0], c[1], c[2], max(8, c[3] // 4))
        return combo.over([(halo, combo.down(glow)), (c, combo.down(m))], (h, w))
    m = fitted(r["en"], BANNER_FONT, w - SHADOW_OFF, h - SHADOW_OFF, MARGIN + 2, 0.6)   # + room for the blur
    m2 = Image.new("L", (w * SS, h * SS), 0)
    m2.paste(m, (0, 0))
    sh = Image.new("L", (w * SS, h * SS), 0)
    sh.paste(m, (SHADOW_OFF * SS, SHADOW_OFF * SS))
    sh = sh.filter(ImageFilter.GaussianBlur(SHADOW_BLUR * SS))
    return combo.over([((0, 0, 0, SHADOW_A), combo.down(sh)), ((255, 255, 255, 255), combo.down(m2))], (h, w))


def group_edits(d=None):
    d = d or unionatlas.read(FID)
    gs = unionatlas.groups(d, FID)
    arrs, used = {}, {}
    for r in rows():
        k = int(r["group"])
        g = gs[k]
        pal = unionatlas.palette(d, g)
        a = arrs.setdefault(k, unionatlas.indices(d, g).copy())
        x0, y0, x1, y1 = (int(r[c]) for c in ("x0", "y0", "x1", "y1"))
        if r["style"] == "clear":   # a leftover piece of the Japanese (発動's top strokes): transparent
            a[y0:y1 + 1, x0:x1 + 1] = int(np.argmin(pal[:, 3]))
            continue
        px = piece(r, pal[a[y0:y1 + 1, x0:x1 + 1]])
        allowed = used.setdefault(k, set(np.unique(unionatlas.indices(d, g)).tolist()))
        a[y0:y1 + 1, x0:x1 + 1] = ride.quantize_to(px, pal, allowed)
    return arrs


def rects():
    """[(group, x0, y0, x1, y1)]: the only pixels this module may change."""
    return [(int(r["group"]),) + tuple(int(r[c]) for c in ("x0", "y0", "x1", "y1")) for r in rows()]


def edits():
    """{"1230": file bytes} for gfx.union_edits."""
    d = unionatlas.read(FID)
    return {str(FID): unionatlas.pack(d, group_edits(d), FID)}


def main(argv):
    if argv and argv[0] == "show":
        out = argv[1]
        z = int(argv[argv.index("--zoom") + 1]) if "--zoom" in argv else 1
        os.makedirs(out, exist_ok=True)
        d = unionatlas.read(FID)
        new = edits()[str(FID)]
        for k in sorted({int(r["group"]) for r in rows()}):
            for tag, data in (("jp", d), ("en", new)):
                im = unionatlas.rgba(data, unionatlas.groups(data, FID)[k])
                bg = Image.new("RGBA", im.size, (60, 60, 60, 255))
                bg.alpha_composite(im)
                bg.resize((bg.width * z, bg.height * z), Image.NEAREST).save(os.path.join(out, f"{FID}_g{k}_{tag}.png"))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
