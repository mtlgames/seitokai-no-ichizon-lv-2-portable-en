"""ride.py: union 1229, the 乗る / 乗らない countdown choice (FF0D / FF0C; docs/re/graphics.md §1229) in English.

    python -X utf8 tools/ride.py show OUTDIR [--zoom N]   # OUTDIR/1229_g<k>_jp.png / _en.png, each group as coloured

g0 holds the result art, cut into one sprite per Japanese character: 乗らない = four 104 x 103 pieces (rows 77-179,
x 0 / 104 / 208 / 312; shown top-left, top-right, bottom-left, bottom-right around Ken), 乗る = two pieces (rows
180-330, x 0-155 / 156-295; left and right of Ken). Each piece gets one English word (script/gfx/ride.tsv), chunky
rounded lettering (M PLUS Rounded 1c Black) with the original's fill and outline colours. g5 / g6 are the rings the
player picks with LEFT / RIGHT, each with its label bent around the ring's outer edge (centre RING_C, read clockwise,
letters' tops pointing outward); the ring band under the old label is restored from its clean mirror side.
Text is quantised only to palette entries the original piece uses: the game draws g0 with other palettes too (乗らない
shows blue), so blended edge pixels stay on entries every palette shades alike.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import unionatlas  # noqa: E402

FID = 1229
FONT = os.path.join(gfx.ROOT, "fonts", "MPLUSRounded1c-Black-latin.ttf")
TSV = "ride.tsv"
SS = 4                                   # supersampling
BIG_STROKE, BIG_MARGIN = 3, 5           # outline px; blank px kept inside each piece's rect
BIG_SQUEEZE = 0.75                       # narrowest horizontal squeeze before the word is scaled down instead
# rings: group -> (centre x, centre y, text-side angle span in degrees (screen, y down, 0 = right)); mirror x = 2 cx
RING_C = {5: (137.5, 137.5, (-31.7, 30.1)), 6: (137.5, 137.5, (123.1, 236.8))}   # ring ink x / y 34-241
RING_R = 105.5                           # ring band outer edge (band r 94-104): inside it, restore from the mirror side
RING_BASE, RING_CAP = 96, 33             # label baseline radius and cap height (old label ink r 89.5-135.7)
RING_STROKE = 3


def rows():
    return gfx.read_tsv(os.path.join(gfx.GFX, TSV))


def quantize_to(rgba, pal, allowed):
    """RGBA array -> palette indices, nearest among `allowed` only (premultiplied compare, as prgfx.quantize)."""
    allowed = np.array(sorted(allowed))
    sub = pal[allowed].astype(float)
    sub = np.concatenate([sub[:, :3] * sub[:, 3:] / 255, sub[:, 3:]], -1)
    a = rgba.astype(float)
    pm = np.concatenate([a[..., :3] * a[..., 3:] / 255, a[..., 3:]], -1)
    d = ((pm[..., None, :] - sub[None, None]) ** 2).sum(-1)
    return allowed[d.argmin(-1)].astype(np.uint8)


def piece_colours(rgba):
    """(fill, outline) RGBA of an original piece: the darkest opaque colour; the commonest visible colour well
    lighter than it (g0's fill is translucent, alpha 150, inside an opaque black outline)."""
    op = rgba[rgba[..., 3] == 255][:, :3].astype(int)
    outline = op[op.sum(1).argmin()]
    vis = rgba[rgba[..., 3] > 0].astype(int)
    cs, n = np.unique(vis, axis=0, return_counts=True)
    light = cs[:, :3].sum(1) > outline.sum() + 150
    fill = cs[light][n[light].argmax()]
    return tuple(int(v) for v in fill), tuple(int(v) for v in outline) + (255,)


def size(r):
    return int(r["x1"]) - int(r["x0"]) + 1, int(r["y1"]) - int(r["y0"]) + 1


def side_by_side(fill_c, out_c, fill, edge):
    """Fill and outline that don't overlap (the fill replaces the outline, as in the original: a translucent fill
    composited over black would come out dark) -> RGBA uint8."""
    ring = np.clip(edge - fill, 0, 1)
    wf, wo = fill * fill_c[3] / 255, ring * out_c[3] / 255
    alpha = wf + wo
    rgb = (wf[..., None] * np.array(fill_c[:3]) + wo[..., None] * np.array(out_c[:3])) / np.maximum(alpha, 1e-6)[..., None]
    return np.concatenate([rgb, alpha[..., None] * 255], -1).round().clip(0, 255).astype(np.uint8)


def word_ink(text):
    """The word's ink at font size 200 * SS (cropped) and that size's cap height."""
    f = ImageFont.truetype(FONT, 200 * SS)
    box = f.getbbox(text, anchor="ls")
    im = Image.new("L", (box[2] - box[0] + 8 * SS, box[3] - box[1] + 8 * SS), 0)
    ImageDraw.Draw(im).text((4 * SS - box[0], 4 * SS - box[1]), text, font=f, fill=255, anchor="ls")
    cap = f.getbbox("H", anchor="ls")
    return im.crop(im.getbbox()), cap[3] - cap[1]


def word_fit(text, w, h):
    """-> (scale, squeeze): cap height ~72 % of the room, squeezed to BIG_SQUEEZE, then scaled down to fit."""
    room_w, room_h = w - 2 * (BIG_MARGIN + BIG_STROKE), h - 2 * (BIG_MARGIN + BIG_STROKE)
    im, cap = word_ink(text)
    scale = room_h * 0.72 * SS / cap
    tw, th = im.width * scale, im.height * scale
    sx = min(1.0, max(BIG_SQUEEZE, room_w * SS / tw))
    return scale * min(1.0, room_w * SS / (tw * sx), room_h * SS / th), sx


def word_mask(text, w, h, scale, sx):
    """Supersampled fill mask (Image L, w x h x SS) of one word at `scale`, squeezed by sx, centred."""
    im, _ = word_ink(text)
    sx = min(sx, (w - 2 * (BIG_MARGIN + BIG_STROKE)) * SS / (im.width * scale))
    tw, th = int(im.width * scale * sx), int(im.height * scale)
    im = im.resize((tw, th), Image.LANCZOS)
    out = Image.new("L", (w * SS, h * SS), 0)
    out.paste(im, ((w * SS - tw) // 2, (h * SS - th) // 2))
    return out


def outlined(mask_ss, stroke):
    """Supersampled fill mask -> (fill, outline) float masks at 1:1 (outline = the fill dilated by `stroke`)."""
    edge = mask_ss.filter(ImageFilter.MaxFilter(2 * stroke * SS + 1))
    size = (mask_ss.width // SS, mask_ss.height // SS)
    return tuple(np.asarray(m.resize(size, Image.LANCZOS), float) / 255 for m in (mask_ss, edge))


def arc_mask(text, k, w, h, x0, y0):
    """Supersampled fill mask (w x h region at x0, y0 of group k) of `text` bent around ring k: letters centred on
    the old label's mid angle, baseline at RING_BASE, tops outward, read clockwise."""
    cx, cy, (a0, a1) = RING_C[k]
    f = ImageFont.truetype(FONT, 200 * SS)
    cap = f.getbbox("H", anchor="ls")
    scale = RING_CAP * SS / (cap[3] - cap[1])
    f = ImageFont.truetype(FONT, max(8, int(round(200 * SS * scale))))
    adv = [f.getlength(c) for c in text]
    r_mid = (RING_BASE + RING_CAP / 2) * SS
    span = np.degrees(sum(adv) / r_mid)
    sq = min(1.0, (a1 - a0) * 0.95 / span)                         # squeeze letters into the old label's angles
    assert sq >= 0.8, (text, span, a1 - a0)
    adv = [a * sq for a in adv]
    span *= sq
    out = Image.new("L", (w * SS, h * SS), 0)
    t = (a0 + a1) / 2 - span / 2
    for c, a in zip(text, adv):
        th = t + np.degrees(a / 2 / r_mid)                          # letter centre angle
        t += np.degrees(a / r_mid)
        if c == " ":
            continue
        g = Image.new("L", (int(a / sq) + 40 * SS, int(RING_CAP * 3 * SS)), 0)
        gx, gy = g.width / 2, g.height / 2 + RING_CAP * SS / 2         # baseline below the glyph's centre
        ImageDraw.Draw(g).text((gx, gy), c, font=f, fill=255, anchor="ms")
        if sq < 1:
            g = g.resize((max(1, int(g.width * sq)), g.height), Image.LANCZOS)
        g = g.rotate(-th - 90, resample=Image.BICUBIC, expand=True)   # tops point outward (PIL rotates CCW)
        rad = np.radians(th)
        px = (cx - x0 + 0.5) * SS + np.cos(rad) * r_mid - g.width / 2
        py = (cy - y0 + 0.5) * SS + np.sin(rad) * r_mid - g.height / 2
        out.paste(255, (int(round(px)), int(round(py))), g)
    return out


def group_edits(d=None):
    """{group k: index array} with every ride.tsv row drawn."""
    d = d or unionatlas.read(FID)
    gs = unionatlas.groups(d, FID)
    arrs, sets = {}, {}
    for r in rows():   # pieces of one word set (big.no.*, big.yes.*) share one letter size
        sets.setdefault(r["id"].rsplit(".", 1)[0], []).append(r)
    for r in rows():
        k = int(r["group"])
        g = gs[k]
        pal = unionatlas.palette(d, g)
        if k not in arrs:
            arrs[k] = unionatlas.indices(d, g).copy()
        a = arrs[k]
        x0, y0, x1, y1 = (int(r[c]) for c in ("x0", "y0", "x1", "y1"))
        w, h = x1 - x0 + 1, y1 - y0 + 1
        old = a[y0:y1 + 1, x0:x1 + 1].copy()
        allowed = set(np.unique(old).tolist()) | {int(np.argmin(pal[:, 3]))}
        if k in RING_C:
            cx, cy, _ = RING_C[k]
            yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
            inner = np.hypot(xx - cx, yy - cy) <= RING_R
            mx = (2 * cx - xx).astype(int)
            base = np.where(inner, unionatlas.indices(d, g)[yy, mx], int(np.argmin(pal[:, 3])))
            po = pal[old].astype(int)
            sat = po[(po[..., 3] == 255) & (np.ptp(po[..., :3], -1) > 60)][:, :3]   # the label's fill, not the ring
            cs, n = np.unique(sat, axis=0, return_counts=True)
            fill_c = tuple(int(v) for v in cs[n.argmax()]) + (255,)
            fill, edge = outlined(arc_mask(r["en"], k, w, h, x0, y0), RING_STROKE)
            st = dict(outline=(255, 255, 255, 255), fill=fill_c)
            bg = pal[base].astype(float)
            txt = gfx.styled(st, fill, edge).astype(float)
            ta = txt[..., 3:] / 255
            ba = bg[..., 3:] / 255
            oa = ta + ba * (1 - ta)
            rgb = (txt[..., :3] * ta + bg[..., :3] * ba * (1 - ta)) / np.maximum(oa, 1e-6)
            px = np.concatenate([rgb, oa * 255], -1).round().clip(0, 255)
            q = quantize_to(px, pal, allowed)
            a[y0:y1 + 1, x0:x1 + 1] = np.where((ta[..., 0] == 0), base, q)
        else:
            fill_c, out_c = piece_colours(pal[old])
            scale = min(word_fit(s["en"], *size(s))[0] for s in sets[r["id"].rsplit(".", 1)[0]])
            sx = max(BIG_SQUEEZE, min(1.0, word_fit(r["en"], w, h)[1]))
            fill, edge = outlined(word_mask(r["en"], w, h, scale, sx), BIG_STROKE)
            px = side_by_side(fill_c, out_c, fill, edge)
            a[y0:y1 + 1, x0:x1 + 1] = quantize_to(px, pal, allowed)
    return arrs


def rects():
    """[(group, x0, y0, x1, y1)]: the only pixels this module may change."""
    return [(int(r["group"]),) + tuple(int(r[c]) for c in ("x0", "y0", "x1", "y1")) for r in rows()]


def edits():
    """{"1229": file bytes} for gfx.union_edits."""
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
