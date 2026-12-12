"""caption.py: the caption layer (union 1184 + n, script op `FF33 0000 n`) in English.

    python -X utf8 tools/caption.py show OUTDIR [--zoom N] [FID ..]   # OUTDIR/<fid>_jp.png / _en.png (screen space)

Every file here is an "MA" tile sprite (tools/unionsprite.py: 32 x 16 tiles placed on the 480 x 272 screen, one 8bpp
texture with its own 256-colour palette). Each is composed to screen space, redrawn by its recipe, cut back into the
same tiles (unionsprite.decompose) and packed into its own slot (unionatlas.pack: same size). Text:
script/gfx/caption.tsv (id = fid.k, `|` = a line break); layout and colours below, per recipe:

- stamp (1216 終, 1217 続, 1218 完; the end-of-episode corner stamp, ~85 uses): white with 16 alpha levels (palette
  240 + k = alpha 17 k). Cleared to transparent and redrawn: big word(s) over the original rule, "Hekiyou Academy /
  Student Council" under it.
- bar (1205-1208, sc 2's RPG system-message bars): the old text is inpainted (Telea) out of the blue bar, the English
  drawn white with a thin dark edge, centred on the bar or as near as the corner ornament allows.
- web (1197 続きはWEBで! + a search box) and shiritori (1198 しりとりする生徒会): text on black, cleared and redrawn.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import combo  # noqa: E402
import gfx  # noqa: E402
import unionatlas  # noqa: E402
import unionsprite  # noqa: E402

TSV = "caption.tsv"
SS = 4                               # supersampling
NARROW = gfx.FONT                    # PT Sans Narrow Bold
ROUNDED = combo.FONT                 # M PLUS Rounded 1c Black
MIN_SQUEEZE = 0.8
SCREEN = unionsprite.SCREEN          # (272, 480)

STAMPS = (1216, 1217, 1218)
BARS = (1205, 1206, 1207, 1208)
FIDS = STAMPS + BARS + (1197, 1198)

# stamp: tiles cover x 416-479 on rows 176-223 and 256-271, x 384-479 on rows 224-255; two tiles are added at
# x 384 rows 192-223 (the texture row has 16 slots, 14 used), so rows 192-255 are full width and rows 176-191 are
# x 416-479 only. The Japanese is centred on x 438.5 (rule x 410-467, rows 230-231, kept).
STAMP_TILES = [(384, 192), (384, 208)]
STAMP_CX = 438.5
STAMP_MAXW = 79                      # x 399-478
STAMP_BIG = {1: [(42, 222)], 2: [(20, 196), (22, 222)]}   # lines -> [(font size, baseline)]
STAMP_THE_END = [(20, 191), (36, 222)]                     # "THE" small over a big "END"
STAMP_SUB = [(11, 242), (11, 254)]
RULE_ROWS = (230, 231)

# bar: the bar is x 120-359 y 74-109; the ornament fills its top-left corner up to x ~150
BAR_TEXT = (150, 76, 353, 102)       # x0 y0 x1 y1 of the old text (inpainted)
BAR_REF, BAR_CLEAN_X = 1205, 155     # 1205's text starts at x 156: its corner left of that is bare
BAR_CX, BAR_X0, BAR_X1 = 240, 154, 354
BAR_SIZE, BAR_BASE = 16, 94
BAR_EDGE = (16, 20, 44, 220)

# 1197
WEB_TITLE_CLEAR = (122, 60, 357, 95)
WEB_TITLE = (26, 87)                 # size, baseline (centred on the inset, x 239.5)
INSET_CX = 239.5
BOX = (174, 107, 276, 117)           # search box inside; left-aligned text from BOX_X
BOX_X, BOX_SIZE, BOX_BASE = 177, 10, 116
BUTTON = (283, 107, 304, 117)        # the 検索 button inside
BUTTON_SIZE = 9
DARK = (30, 30, 30, 255)
WHITE = (255, 255, 255, 255)

# 1198
SHIRI_CLEAR = (122, 27, 357, 156)
SHIRI = [(26, 86), (26, 117)]        # Rounded Black size, baseline per line
ORANGE, BROWN = (255, 192, 101, 255), (112, 80, 42, 255)


def rows():
    return gfx.read_tsv(os.path.join(gfx.GFX, TSV))


def text(fid):
    """English pieces of fid in id order: [[line, ..], ..]."""
    out = [(r["id"], r["en"]) for r in rows() if int(r["fid"]) == fid]
    return [en.split("|") for _, en in sorted(out, key=lambda x: int(x[0].split(".")[1]))]


def load(fid, original=False):
    """-> (file bytes, palette, screen canvas, covered mask); stamps get their extra tiles unless original."""
    d = unionatlas.read(fid)
    if fid in STAMPS and not original:
        d = unionsprite.add_tiles(d, STAMP_TILES)
    _, pal, _ = unionsprite.texture(d, fid)
    canvas, cover = unionsprite.compose(d, fid)
    return d, pal, canvas, cover


def line(t, font, size, cx, base, maxw, stroke=0.0, left=None):
    """Float 0..1 mask (screen) of one line: centred on cx (or starting at x `left`), baseline `base`, squeezed
    horizontally to maxw (no less than MIN_SQUEEZE). stroke > 0 -> the mask of the text grown by stroke px."""
    f = ImageFont.truetype(font, size * SS)
    tw = f.getlength(t)
    pad = int((stroke + 2) * SS)
    asc, desc = f.getmetrics()
    tmp = Image.new("L", (int(tw) + 2 * pad, asc + desc + 2 * pad), 0)
    ImageDraw.Draw(tmp).text((pad, pad + asc), t, font=f, fill=255, anchor="ls",
                             stroke_width=int(round(stroke * SS)), stroke_fill=255)
    sq = min(1.0, maxw * SS / tw)
    assert sq >= MIN_SQUEEZE, (t, size, tw / SS, maxw)
    if sq < 1:
        tmp = tmp.resize((max(1, round(tmp.width * sq)), tmp.height), Image.LANCZOS)
    big = Image.new("L", (SCREEN[1] * SS, SCREEN[0] * SS), 0)
    x = (left * SS - pad * sq) if left is not None else cx * SS - tmp.width / 2
    big.paste(tmp, (round(x), round(base * SS - pad - asc)))
    return np.asarray(big.resize((SCREEN[1], SCREEN[0]), Image.BOX), float) / 255


def width(t, font, size):
    return ImageFont.truetype(font, size * SS).getlength(t) / SS


def quantise(pal, rgba, old, mask):
    """New index canvas: old outside mask; inside, alpha 0 -> the transparent entry, else the nearest opaque one."""
    out = old.copy()
    ys, xs = np.where(mask)
    px = rgba[ys, xs].astype(float)
    t = px[:, 3] < 128
    out[ys[t], xs[t]] = unionsprite.transparent(pal)
    ok = np.where(pal[:, 3] == 255)[0]
    p = pal[ok, :3].astype(float)
    sel = np.where(~t)[0]
    for i in range(0, len(sel), 8192):
        s = sel[i:i + 8192]
        dd = ((px[s, None, :3] - p[None]) ** 2).sum(-1)
        out[ys[s], xs[s]] = ok[dd.argmin(1)]
    return out


def paint(base_rgba, layers):
    """Layers [(colour, mask)] bottom first over an opaque RGBA base -> RGBA float."""
    top = combo.over(layers, SCREEN).astype(float)
    a = top[..., 3:4] / 255
    out = base_rgba.astype(float).copy()
    out[..., :3] = top[..., :3] * a + out[..., :3] * (1 - a)
    return out


# ---- recipes -------------------------------------------------------------------------------------------------------

def stamp(fid, pal, canvas, cover):
    old_a = pal[canvas][..., 3].astype(float) / 255
    big, sub = text(fid)
    layout = STAMP_THE_END if fid == 1218 else STAMP_BIG[len(big)]
    a = np.zeros(SCREEN)
    a[RULE_ROWS[0]:RULE_ROWS[1] + 1] = old_a[RULE_ROWS[0]:RULE_ROWS[1] + 1]
    for t, (size, base) in zip(big, layout):
        a = np.maximum(a, line(t, NARROW, size, STAMP_CX, base, STAMP_MAXW))
    for t, (size, base) in zip(sub, STAMP_SUB):
        a = np.maximum(a, line(t, NARROW, size, STAMP_CX, base, STAMP_MAXW))
    assert (a[~cover] < 0.03).all(), (fid, "ink outside the tiles")
    a[~cover] = 0
    k = np.rint(a * 15).astype(int)
    out = np.where(k == 0, 0, 240 + k).astype(np.uint8)
    assert all(pal[240 + j, 3] == 17 * j for j in range(1, 16)) and pal[0, 3] == 0
    return np.where(cover, out, canvas)


def inpaint(rgba, mask, radius=3):
    import cv2
    rgb = np.ascontiguousarray(rgba[..., :3].astype(np.uint8))
    res = cv2.inpaint(rgb, mask.astype(np.uint8), radius, cv2.INPAINT_TELEA)
    out = rgba.astype(float).copy()
    out[..., :3] = res
    return out


def grow(mask, r):
    import cv2
    return cv2.dilate(mask.astype(np.uint8), np.ones((2 * r + 1, 2 * r + 1), np.uint8)) > 0


def bar(fid, pal, canvas, cover):
    old = pal[canvas].astype(float)
    x0, y0, x1, y1 = BAR_TEXT
    ink = np.zeros(SCREEN, bool)
    ink[y0:y1 + 1, x0:x1 + 1] = old[y0:y1 + 1, x0:x1 + 1, :3].min(-1) > 150
    # left of BAR_CLEAN_X the corner ornament is bright too: text there = what differs from 1205's bare corner
    _, rpal, rcanvas, _ = load(BAR_REF)
    ref = rpal[rcanvas].astype(float)
    diff = np.abs(old[..., :3] - ref[..., :3]).sum(-1) > 40
    ink[y0:y1 + 1, :BAR_CLEAN_X] |= diff[y0:y1 + 1, :BAR_CLEAN_X]
    m = grow(ink, 2)
    bg = inpaint(old, m)
    (t,), = text(fid)
    w = min(width(t, NARROW, BAR_SIZE), BAR_X1 - BAR_X0)
    left = min(max(BAR_X0, BAR_CX - w / 2), BAR_X1 - w)
    fill = line(t, NARROW, BAR_SIZE, None, BAR_BASE, BAR_X1 - BAR_X0, left=left)
    edge = line(t, NARROW, BAR_SIZE, None, BAR_BASE, BAR_X1 - BAR_X0, stroke=1, left=left)
    new = paint(bg, [(BAR_EDGE, edge), (WHITE, fill)])
    return quantise(pal, new, canvas, (m | (edge > 0)) & cover)


def fill_rows(rgba, rect, col):
    """Each row of rect (x0 y0 x1 y1) set to that row's colour at column col."""
    x0, y0, x1, y1 = rect
    rgba[y0:y1 + 1, x0:x1 + 1] = rgba[y0:y1 + 1, col:col + 1]


def web(fid, pal, canvas, cover):
    old = pal[canvas].astype(float)
    bg = old.copy()
    x0, y0, x1, y1 = WEB_TITLE_CLEAR
    bg[y0:y1 + 1, x0:x1 + 1, :3] = 0
    fill_rows(bg, BOX, BOX[2])
    fill_rows(bg, BUTTON, BUTTON[0])
    (title,), (query,), (button,) = text(fid)
    layers = [(WHITE, line(title, NARROW, WEB_TITLE[0], INSET_CX, WEB_TITLE[1], x1 - x0 - 10)),
              (DARK, line(query, NARROW, BOX_SIZE, None, BOX_BASE, BOX[2] - BOX_X - 1, left=BOX_X)),
              (DARK, line(button, NARROW, BUTTON_SIZE, (BUTTON[0] + BUTTON[2] + 1) / 2, BOX_BASE,
                          BUTTON[2] - BUTTON[0] + 1))]
    new = paint(bg, layers)
    changed = np.zeros(SCREEN, bool)
    for r in (WEB_TITLE_CLEAR, BOX, BUTTON):
        changed[r[1]:r[3] + 1, r[0]:r[2] + 1] = True
    return quantise(pal, new, canvas, changed & cover)


def shiritori(fid, pal, canvas, cover):
    old = pal[canvas].astype(float)
    bg = old.copy()
    x0, y0, x1, y1 = SHIRI_CLEAR
    bg[y0:y1 + 1, x0:x1 + 1, :3] = 0
    lines, = text(fid)
    maxw = x1 - x0 - 12
    layers = [(colour, line(t, ROUNDED, size, INSET_CX, base, maxw, stroke=s))
              for colour, s in ((BROWN, 3), (ORANGE, 2), (WHITE, 0))
              for (size, base), t in zip(SHIRI, lines)]
    new = paint(bg, layers)
    changed = np.zeros(SCREEN, bool)
    changed[y0:y1 + 1, x0:x1 + 1] = True
    return quantise(pal, new, canvas, changed & cover)


RECIPE = {**{f: stamp for f in STAMPS}, **{f: bar for f in BARS}, 1197: web, 1198: shiritori}


def redraw(fid):
    """-> (file bytes, new screen canvas)."""
    d, pal, canvas, cover = load(fid)
    new = RECIPE[fid](fid, pal, canvas, cover)
    assert not (new != canvas)[~cover].any()
    return unionatlas.pack(d, {0: unionsprite.decompose(d, new, fid)}, fid), new


def rects(fid=None):
    """[(group, x0, y0, x1, y1)] in texture space: the whole texture may change."""
    if fid is None:
        return [(0, 0, 0, 511, 95)]
    h = unionsprite.header(unionatlas.read(fid))
    return [(0, 0, 0, h.tex_w - 1, h.rows * h.th - 1)]


def edits():
    return {str(fid): redraw(fid)[0] for fid in FIDS}


def main(argv):
    if argv and argv[0] == "show":
        z = int(argv[argv.index("--zoom") + 1]) if "--zoom" in argv else 1
        args = [a for i, a in enumerate(argv[1:], 1) if a != "--zoom" and argv[i - 1] != "--zoom"]
        out, fids = args[0], [int(a) for a in args[1:]] or FIDS
        os.makedirs(out, exist_ok=True)
        for fid in fids:
            d, pal, canvas, _ = load(fid, original=True)
            new = redraw(fid)[1]
            for tag, c in (("jp", canvas), ("en", new)):
                im = Image.new("RGBA", (SCREEN[1], SCREEN[0]), (40, 40, 40, 255))
                im.alpha_composite(Image.fromarray(pal[c].astype(np.uint8), "RGBA"))
                im.resize((im.width * z, im.height * z), Image.NEAREST).save(os.path.join(out, f"{fid}_{tag}.png"))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
