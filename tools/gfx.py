"""gfx.py: English graphics text -> the edited image resources the build swaps in (docs/re/graphics.md).

    python -X utf8 tools/gfx.py preview OUT.png [--zoom N]    # every redrawn image as the game colours it

Library: pr_edits() -> {pr resource index: bytes} for tools/prgfx.replace.
Text lives in script/gfx/*.tsv (UTF-8, header row; `en` empty = keep the Japanese slot).
"""
import csv
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prgfx  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "fonts", "PT_Sans-Narrow-Web-Bold.ttf")
NAMEPLATES = os.path.join(ROOT, "script", "gfx", "nameplates.tsv")

# pr 13 nameplate slots (measured from the JP image: ink rows 0-15 of each 18-row slot, centred on x 49.5)
NP_SLOT_H, NP_CENTRE, NP_MAXW = 18, 49.5, 98
NP_SIZE, NP_BASE = 16, 13        # font px size, baseline row inside the slot
SHADOW_ALPHA = 0.73              # the JP nameplate shadow: black, ~0xBB alpha, 1 px down-right


def read_tsv(path):
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    for r in rows:
        assert None not in r.values(), f"{path}: short row {r}"
    return rows


def text_mask(text, size, maxw, h, base, centre, width):
    """Anti-aliased text mask (float 0..1) of `width` x h, centred on x=centre, squeezed to maxw if wider."""
    f = ImageFont.truetype(FONT, size)
    tw = int(np.ceil(f.getlength(text))) + 2
    im = Image.new("L", (tw, h), 0)
    ImageDraw.Draw(im).text((1, base), text, font=f, fill=255, anchor="ls")
    box = im.getbbox()
    if box:
        im = im.crop((box[0], 0, box[2], h))
    if im.width > maxw:
        im = im.resize((maxw, h), Image.LANCZOS)
    out = Image.new("L", (width, h), 0)
    out.paste(im, (int(round(centre - im.width / 2)), 0))
    return np.asarray(out, float) / 255


def shadowed(mask):
    """White text over a 1 px down-right black shadow -> RGBA uint8 array."""
    sh = np.zeros_like(mask)
    sh[1:, 1:] = mask[:-1, :-1] * SHADOW_ALPHA
    a = mask + sh * (1 - mask)
    rgb = np.where(a[..., None] > 0, (mask / np.maximum(a, 1e-6))[..., None] * 255, 0)
    return np.concatenate([np.repeat(rgb, 3, -1), a[..., None] * 255], -1).clip(0, 255).astype(np.uint8)


def nameplates(pr):
    idx = 13
    arr = prgfx.indices(pr, idx).copy()
    pal = prgfx.palette(pr, idx)
    w = arr.shape[1]
    for r in read_tsv(NAMEPLATES):
        if not r["en"]:
            continue
        y = int(r["slot"]) * NP_SLOT_H
        m = text_mask(r["en"], NP_SIZE, NP_MAXW, NP_SLOT_H, NP_BASE, NP_CENTRE, w)
        arr[y:y + NP_SLOT_H] = prgfx.quantize(Image.fromarray(shadowed(m), "RGBA"), pal)
    return {idx: prgfx.pack(idx, arr, pr)}


GFX = os.path.join(ROOT, "script", "gfx")
SYSMENU = os.path.join(GFX, "sysmenu.tsv")
# Text styles, measured from the JP images. Layers bottom to top: bg (the whole box), outline (the text stroked
# `stroke` px), fill (the text). Colours are RGBA. pad (left, right): blank columns kept inside the cleared box,
# where two sprite rects overlap (pr 12: help lines x 0-167 / copyright from x 165; pr 6: hints to x 337 / route
# labels from x 336), so neither shows the other's ink.
STYLE = {
    # pr 12 system menu: help lines white at alpha 204 (the engine adds the shadow); S.SHOT bar dark grey on the
    # pill; copyright white, 1 px black outline
    "help": dict(size=12, base=9, stroke=0, pad=(0, 3), fill=(255, 255, 255, 204)),
    "bar": dict(size=12, base=9, stroke=0, pad=(2, 0), fill=(52, 48, 48, 255), bg=(255, 255, 255, 179)),
    "copy": dict(size=14, base=14, stroke=1, pad=(3, 0), fill=(255, 255, 255, 255), outline=(0, 0, 0, 255)),
    # pr 6 card screen: route titles white, 2 px pink outline; hints black; route labels white
    "title": dict(size=19, base=19, stroke=2, pad=(0, 0), fill=(255, 255, 255, 255), outline=(235, 98, 117, 255)),
    "hint": dict(size=11, base=9, stroke=0, pad=(0, 2), fill=(0, 0, 0, 255)),
    "route": dict(size=13, base=10, stroke=0, pad=(6, 10), fill=(255, 255, 255, 255)),   # hints to ~340, 済 from 385
    # pr 15 card-combo names (Show List): highlighted pink, white outline (JP 2 px; 1 px here, 2 px merges the
    # Latin letters); plain white, 2 px grey outline. Cells 134 x 20 touch (row 3's ink runs x 1-401): 1 px pads.
    "combo_hi": dict(size=15, base=14, stroke=1, pad=(1, 1), fill=(235, 98, 117, 255), outline=(255, 255, 255, 255)),
    "combo": dict(size=15, base=14, stroke=2, pad=(1, 1), fill=(255, 255, 255, 255), outline=(105, 105, 105, 255)),
}
STYLE.update({
    # union 1219 title menu (rects 12 rows, ink rows +1..+10, plain anti-aliased): selected white, others pink;
    # copyright line white, pink outline
    "menu_sel": dict(size=13, base=10, stroke=0, pad=(0, 0), fill=(255, 255, 255, 255)),
    "menu": dict(size=13, base=10, stroke=0, pad=(0, 0), fill=(235, 104, 131, 255)),
    "tcopy": dict(size=12, base=12, stroke=1, pad=(0, 0), fill=(255, 255, 255, 255), outline=(235, 104, 131, 255)),
    # union 1221 option screen (plain anti-aliased): values 14-row rects, brown / white (selected, on the pill);
    # voice-list names 12-row rects, orange / white (selected); setting labels 14-row rects, left (JP ink from +2),
    # orange / white
    "opt_val": dict(size=12, base=10, stroke=0, pad=(0, 0), fill=(111, 89, 81, 255)),
    "opt_val_sel": dict(size=12, base=10, stroke=0, pad=(0, 0), fill=(255, 255, 255, 255)),
    "opt_name": dict(size=12, base=9, stroke=0, pad=(1, 0), fill=(237, 111, 61, 255)),
    "opt_name_w": dict(size=12, base=9, stroke=0, pad=(1, 0), fill=(255, 255, 255, 255)),
    "opt_label": dict(size=13, base=11, stroke=0, pad=(2, 0), fill=(237, 111, 61, 255)),
    "opt_label_w": dict(size=13, base=11, stroke=0, pad=(2, 0), fill=(255, 255, 255, 255)),
    # union 1222 / 1223 save / load list: the slot's chapter label, dark grey, 14-row rects, left
    "slot": dict(size=13, base=11, stroke=0, pad=(0, 0), fill=(79, 66, 66, 255)),
    # union 1224 g1 sound-mode music list: white (the game tints unselected rows black), 248 x 14 rects centred;
    # also g2's CG album label (60 x 14, tinted dark on the bottom bar)
    "song": dict(size=13, base=11, stroke=0, pad=(0, 0), fill=(255, 255, 255, 255)),
})
# Which TSV redraws which pr resource (palette: prgfx.LAYOUT).
ITEMS = {12: "sysmenu.tsv", 6: "cardscreen.tsv", 15: "combos.tsv"}
# union.cpk atlases: {file id: {group: TSV}} (tools/unionatlas.py; palette i colours group i)
UNION_ITEMS = {1219: {1: "title.tsv"}, 1221: {1: "options.tsv"}, 1222: {1: "saveload.tsv"},
               1223: {1: "saveload.tsv"},   # 1222 save / 1223 load: the same image, other palettes
               1224: {1: "sound.tsv", 2: "cgmode.tsv"}}   # 1224 g1 is 256 wide (unionatlas.WIDTHS)
# union.cpk files redrawn by their own module ({file id: module}; module.edits() -> {fid str: bytes},
# module.rects() or rects(fid) -> [(group, x0, y0, x1, y1)] that may change): 1229 = the 乗る / 乗らない choice
# art, 1230 = the 杉崎EYE timed choice, 1231 = the card-combo reveal banner, 319-323 = the route title cards (one
# module for all five: it rebuilds each card's background from the others), 492 / 493 = the boot notices,
# 250 / 251 = the hand-lettered banner in sc 3's event CG (tools/banner.py),
# 1184 + n = the caption layer (script FF33 0000 n; "MA" tile sprites, tools/caption.py)
UNION_CUSTOM = {1229: "ride", 1230: "eye", 1231: "combo", **{f: "routecard" for f in range(319, 324)},
                492: "notice", 493: "notice", 250: "banner", 251: "banner", 1225: "banner",
                **{f: "caption" for f in (1187, 1192, 1193, 1194, 1195, 1196, 1197, 1198, 1205, 1206, 1207, 1208,
                                          1209, 1216, 1217, 1218)}}


def union_fids():
    """Every union.cpk file id the build may change."""
    return set(UNION_ITEMS) | set(UNION_CUSTOM)


def place(text, size, base, stroke, w, h, align):
    """-> (fill, outline) float masks of w x h: text on baseline `base`, aligned l / r / c; wider text is squeezed
    to w (j = left, expected to squeeze)."""
    f = ImageFont.truetype(FONT, size)
    tw = int(np.ceil(f.getlength(text))) + 2 + 2 * stroke
    ims = []
    for s in (0, stroke):
        im = Image.new("L", (tw, h), 0)
        ImageDraw.Draw(im).text((1 + stroke, base), text, font=f, fill=255, anchor="ls",
                                stroke_width=s, stroke_fill=255)
        ims.append(im)
    box = ims[1].getbbox()
    ims = [im.crop((box[0], 0, box[2], h)) for im in ims]
    if ims[0].width > w:
        ims = [im.resize((w, h), Image.LANCZOS) for im in ims]
    x = {"r": w - ims[0].width, "c": (w - ims[0].width) // 2}.get(align, 0)
    out = []
    for im in ims:
        o = Image.new("L", (w, h), 0)
        o.paste(im, (x, 0))
        out.append(np.asarray(o, float) / 255)
    return out


def styled(st, fill, outline):
    """Masks -> RGBA uint8 array: bg, then outline, then fill, composited (premultiplied 'over')."""
    pm = np.zeros(fill.shape + (4,))
    for colour, mask in ((st.get("bg"), np.ones_like(fill)), (st.get("outline"), outline), (st.get("fill"), fill)):
        if colour is None:
            continue
        a = mask * colour[3] / 255
        src = np.stack([a * c for c in colour[:3]] + [a * 255], -1)
        pm = src + pm * (1 - a[..., None])
    alpha = pm[..., 3:]
    rgb = np.where(alpha > 0, pm[..., :3] * 255 / np.maximum(alpha, 1e-6), 0)
    return np.concatenate([rgb, alpha], -1).clip(0, 255).astype(np.uint8)


STAMP_BOX, STAMP_RED, STAMP_TEXT = (385, 125, 429, 174), (207, 5, 5, 255), "DONE"
# The route-label sprites (第Nルート, rows 130-190) show atlas columns up to ~390: the Japanese seal keeps its ink at
# x >= 391, and a ring reaching x 385 showed as a red "(" after "Route 2" / "Route 3" (visual QA work/qa/gfxqa).
STAMP_MINX = 391
STAMP_MINY = 130     # rows 125-129 of the seal box are the bottom of route title 5 (cardscreen.tsv title.5)


def stamp(arr, pal):
    """pr 6 済 seal (x 385-429, y 125-174, ink kept at x >= STAMP_MINX): a red hanko ring with DONE, white 1 px
    edge, slightly tilted."""
    x0, y0, x1, y1 = STAMP_BOX
    w, h, s = x1 - x0 + 1, y1 - y0 + 1, 4
    im = Image.new("L", (w * s, h * s), 0)
    d = ImageDraw.Draw(im)
    r = 17 * s                                        # outer edge + white rim end at x 392 .. 428
    cx, cy = (x1 + 1 - x0) * s - r - 2.5 * s, h * s / 2
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=255, width=3 * s)
    f = ImageFont.truetype(FONT, 11 * s)
    d.text((cx, cy), STAMP_TEXT, font=f, fill=255, anchor="mm")
    im = im.rotate(12, center=(cx, cy), resample=Image.BICUBIC).resize((w, h), Image.LANCZOS)
    ink = np.asarray(im, float) / 255
    edge = np.asarray(im.filter(ImageFilter.MaxFilter(3)), float) / 255
    px = styled(dict(fill=STAMP_RED, outline=(255, 255, 255, 255)), ink, edge)
    px[px[..., 3] < 16] = 0                           # resampling fringe (alpha ~4) would reach x 390
    q = prgfx.quantize(Image.fromarray(px, "RGBA"), pal)
    left = pal[q[:, :STAMP_MINX - x0]][..., 3]
    assert not left.any(), f"DONE seal ink left of STAMP_MINX: alpha max {left.max()} at cols {np.nonzero(left)[1]}"
    top = pal[q[:STAMP_MINY - y0]][..., 3]
    assert not top.any(), "DONE seal ink above STAMP_MINY"
    arr[STAMP_MINY:y1 + 1, x0:x1 + 1] = q[STAMP_MINY - y0:]   # rows 125-129 are route title 5's (drawn already)


def redraw(pr, idx, tsv):
    """Clear each TSV item's box and draw its English in its style; -> {idx: resource bytes}."""
    arr = prgfx.indices(pr, idx).copy()
    draw_items(arr, prgfx.palette(pr, idx), tsv)
    if idx == 6:   # after the route labels: their boxes reach into the seal's columns
        stamp(arr, prgfx.palette(pr, idx))
    return {idx: prgfx.pack(idx, arr, pr)}


def draw_items(arr, pal, tsv):
    """Draw every item of script/gfx/TSV into the index array (cleared box, English in its style)."""
    for r in read_tsv(os.path.join(GFX, tsv)):
        if not r["en"]:
            continue
        x0, y0, x1, y1 = (int(r[k]) for k in ("x0", "y0", "x1", "y1"))
        if r["style"] == "clear":   # a leftover piece of a Japanese line the English doesn't need: transparent
            arr[y0:y1 + 1, x0:x1 + 1] = int(np.argmin(pal[:, 3]))
            continue
        st = STYLE[r["style"]]
        lp, rp = st["pad"]
        fill, outline = (np.pad(m, ((0, 0), (lp, rp)))
                         for m in place(r["en"], st["size"], st["base"], st["stroke"], x1 - x0 + 1 - lp - rp,
                                        y1 - y0 + 1, r["align"]))
        px = styled(st, fill, outline)
        arr[y0:y1 + 1, x0:x1 + 1] = prgfx.quantize(Image.fromarray(px, "RGBA"), pal)
    return arr


def probe(pr, idx, blocks):
    """Rect probe: paint each (x0, y0, x1, y1, rgb) block (inclusive) in its nearest palette colour, to see in game
    which atlas pixels a sprite rect reaches. GFX_PROBE=1 python tools/build.py --out build/probe.iso"""
    arr = prgfx.indices(pr, idx).copy()
    pal = prgfx.palette(pr, idx)
    for x0, y0, x1, y1, rgb in blocks:
        d = ((pal[:, :3] - rgb) ** 2).sum(1) + (255 - pal[:, 3]) * 100
        arr[y0:y1 + 1, x0:x1 + 1] = int(d.argmin())
    return {idx: prgfx.pack(idx, arr, pr)}


PROBE_12 = [   # system menu atlas: the gaps around each Japanese item
    (211, 196, 222, 205, (255, 0, 0)), (316, 196, 324, 205, (0, 0, 255)), (346, 196, 358, 205, (0, 200, 0)),
    (393, 196, 398, 205, (255, 220, 0)),                       # S.SHOT button bar gaps
    (349, 234, 385, 250, (255, 0, 0)), (405, 214, 418, 230, (0, 0, 255)),   # copyright line 2 / line 1 tails
    (168, 253, 212, 263, (0, 200, 0)),                         # deck help line, left of the ink
] + [(20, 191 + 12 * k, 44, 198 + 12 * k, (255, 0, 255)) for k in range(3)]   # short help lines, left of the ink


def pr_edits(pr=None):
    pr = pr or open(prgfx.PR, "rb").read()
    out = nameplates(pr)
    for idx, tsv in ITEMS.items():
        out.update(redraw(pr, idx, tsv))
    import cards   # the 75 collectible cards (script/gfx/cards.tsv); imports this module
    out.update(cards.edits(pr))
    import pr0     # the system dialogs' atlas (script/gfx/dialogs.tsv); build.py patches their EBOOT records too
    out.update(pr0.edits(pr))
    if os.environ.get("GFX_PROBE") == "1":
        out.update(probe(pr, 12, PROBE_12))
    elif os.environ.get("GFX_PROBE", "").startswith("stripe"):   # GFX_PROBE=stripe:IDX: every pixel of an atlas
        idx = int(os.environ["GFX_PROBE"].split(":")[1])         # -> index by x, to see where (if) it is drawn;
        # IDX needs a prgfx.LAYOUT entry (add one for the run: the palette doesn't matter here)
        a = prgfx.indices(pr, idx)
        out[idx] = prgfx.pack(idx, ((np.arange(a.shape[1])[None, :] // 4 * 37 + 1) % 255 + 1).repeat(
            a.shape[0], 0).astype(np.uint8), pr)
    return out


def code_colours(pal, n):
    """n palette indices of well-separated opaque colours, in a fixed order (the x code of a column probe)."""
    ok = [i for i in range(256) if pal[i, 3] == 255]
    pick = [ok[0]]
    while len(pick) < min(n, len(ok)):
        d = ((pal[ok][:, None, :3] - pal[pick][None, :, :3]) ** 2).sum(-1).min(1)
        pick.append(ok[int(d.argmax())])
    return pick


def column_probe(fid, k, y0, y1):
    """GFX_PROBE=ucol:FID:K:Y0:Y1 - rows y0..y1 of union FID group K: each column x painted in code colour
    x % n (n distinct colours), so a shot tells which atlas columns each sprite shows (decode: tools/re/ucol.py)."""
    import unionatlas
    d = unionatlas.read(fid)
    g = unionatlas.groups(d, fid)[k]
    a = unionatlas.indices(d, g)
    pick = code_colours(unionatlas.palette(d, g), 64)
    for x in range(a.shape[1]):
        a[y0:y1 + 1, x] = pick[x % len(pick)]
    return {str(fid): unionatlas.pack(d, {k: a}, fid)}


def union_edits():
    """{union file id str: bytes} for build.py: the redrawn menu atlases (UNION_ITEMS)."""
    import unionatlas
    out = {}
    for fid, groups in UNION_ITEMS.items():
        d = unionatlas.read(fid)
        gs = unionatlas.groups(d, fid)
        edits = {}
        for k, tsv in groups.items():
            edits[k] = draw_items(unionatlas.indices(d, gs[k]), unionatlas.palette(d, gs[k]), tsv)
        out[str(fid)] = unionatlas.pack(d, edits, fid)
    import importlib
    for name in dict.fromkeys(UNION_CUSTOM.values()):   # once per module (routecard covers five files)
        out.update(importlib.import_module(name).edits())
    p = os.environ.get("GFX_PROBE", "")
    if p.startswith("ucol:"):
        out.update(column_probe(*map(int, p.split(":")[1:])))
    return out


def main(argv):
    if argv[0] == "preview":
        pr = open(prgfx.PR, "rb").read()
        new = prgfx.replace(pr, pr_edits(pr))
        z = int(argv[argv.index("--zoom") + 1]) if "--zoom" in argv else 2
        ims = [prgfx.rgba(p, i) for i in prgfx.LAYOUT for p in (pr, new)]
        sheet = Image.new("RGBA", (sum(i.width for i in ims) + 8 * len(ims), max(i.height for i in ims)),
                          (200, 80, 110, 255))
        x = 0
        for im in ims:
            sheet.alpha_composite(im, (x, 0))
            x += im.width + 8
        sheet.resize((sheet.width * z, sheet.height * z), Image.NEAREST).save(argv[1])
    elif argv[0] == "upreview":   # upreview OUTDIR: each redrawn union group, as OUTDIR/<fid>_g<k>_en.png
        import unionatlas
        os.makedirs(argv[1], exist_ok=True)
        for fid, data in union_edits().items():
            for k in UNION_ITEMS.get(int(fid), {}):   # UNION_CUSTOM modules have their own `show`
                im = unionatlas.rgba(data, unionatlas.groups(data, int(fid))[k])
                bg = Image.new("RGBA", im.size, (60, 60, 60, 255))
                bg.alpha_composite(im)
                bg.save(os.path.join(argv[1], f"{fid}_g{k}_en.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
