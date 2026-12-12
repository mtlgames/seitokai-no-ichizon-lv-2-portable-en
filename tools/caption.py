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
FIDS = STAMPS + BARS + (1197, 1198, 1187, 1192, 1193, 1194, 1195, 1196, 1209)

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
    """Layers [(colour, mask)] bottom first over an opaque RGBA base -> RGBA float. Ink on a transparent base pixel
    would be lost (the sprite area is wider than what it shows): refused."""
    clear = base_rgba[..., 3] == 0
    for _, m in layers:
        assert not ((m > 0.1) & clear).any(), "text runs off the opaque image"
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


# ---- captions over CG art -------------------------------------------------------------------------------------------
# The old caption is found by its outline / fill colour (each file has its own 256-colour palette, so the siblings that
# share a CG differ by palette noise and can't be diffed), grown over its white edge, holes filled; under it the CG is
# taken from a sibling where that sibling is bare there, else inpainted (Telea). The English goes in the same place.

def fill_holes(m):
    import cv2
    ff = (~m).astype(np.uint8)
    flood = np.zeros((m.shape[0] + 2, m.shape[1] + 2), np.uint8)
    cv2.floodFill(ff, flood, (0, 0), 2)
    return m | (ff == 1)


def colour_mask(rgba, target, tol, rect):
    x0, y0, x1, y1 = rect
    m = np.zeros(SCREEN, bool)
    sub = rgba[y0:y1 + 1, x0:x1 + 1]
    m[y0:y1 + 1, x0:x1 + 1] = (np.abs(sub[..., :3] - np.array(target)).sum(-1) < tol) & (sub[..., 3] == 255)
    return m


def caption_mask(rgba, c):
    m = colour_mask(rgba, c["colour"], c["tol"], c["rect"])
    return grow(fill_holes(grow(m, c["grow"])), 1)


def rect_mask(rect):
    m = np.zeros(SCREEN, bool)
    if rect:
        m[rect[1]:rect[3] + 1, rect[0]:rect[2] + 1] = True
    return m


def rgba_of(fid):
    _, pal, canvas, _ = load(fid)
    return pal[canvas].astype(float)


BLUE, RED, PURPLE = (24, 16, 168, 255), (208, 8, 8, 255), (140, 18, 128, 255)
STYLE = {"blue": [(WHITE, 3), (BLUE, 0)],
         "red": [(WHITE, 4), (RED, 2.5), (WHITE, 0)],
         "purple": [(WHITE, 4), (PURPLE, 2.5), (WHITE, 0)]}
# rect = where the old caption's colour is looked for; lines = [(size, baseline)]; x = ("c", centre) / ("l", left)
CG = {1192: dict(colour=(20, 10, 165), tol=120, rect=(196, 118, 360, 156), grow=3, sibling=1193,
                 exclude=(128, 80, 196, 155), style="blue", size=32, lines=[152], x=("l", 207)),
      1193: dict(colour=(208, 4, 4), tol=150, rect=(150, 108, 340, 157), grow=2, sibling=1192,
                 exclude=(128, 80, 196, 155), style="red", size=17, lines=[132, 151], x=("l", 156)),
      1195: dict(colour=(144, 16, 128), tol=75, rect=(120, 108, 350, 157), grow=2, sibling=None,   # tol 75: not
                 # the dark-red bow (150, 30, 45) under it
                 exclude=None, style="purple", size=16, lines=[132, 151], x=("l", 131))}
CG[1194] = CG[1193]
INSET_X1 = 356                       # right limit for ink: the insets show x 119-360 (white frame 2 px), the rest of
                                     # the 288-wide tile area is transparent
BADGE = (128, 28, 184, 61)          # 1194's gold (笑) badge, inside its black border; per-row gradient (col 128)
BADGE_TEXT = (16, 52)                # size, baseline (black, Rounded Black)
BLACK = (2, 2, 2, 255)


def text_layers(lines, style, size, x, maxw):
    """Style layers for all lines: every line's outer stroke first, its fill last."""
    out = []
    for colour, s in STYLE[style]:
        for t, base in zip(*lines):
            if x[0] == "c":
                out.append((colour, line(t, ROUNDED, size, x[1], base, maxw, stroke=s)))
            else:
                out.append((colour, line(t, ROUNDED, size, None, base, maxw, stroke=s, left=x[1])))
    return out


def cg_clean(fid, rgba, c):
    """-> (background with the old caption removed, its mask)."""
    m = caption_mask(rgba, c)
    bg = rgba.copy()
    if c["sibling"]:
        sib = rgba_of(c["sibling"])
        # the sibling's own caption, grown past its white edge: copying that edge in left pale smears
        ok = m & ~grow(caption_mask(sib, CG[c["sibling"]]), 3) & ~rect_mask(c["exclude"])
        bg[ok] = sib[ok]
        m_left = m & ~ok
    else:
        m_left = m
    return inpaint(bg, m_left, 5), m


def cg_caption(fid, pal, canvas, cover):
    c = CG[fid]
    old = pal[canvas].astype(float)
    bg, m = cg_clean(fid, old, c)
    (lines,) = text(fid)[:1]
    maxw = INSET_X1 - c["x"][1] if c["x"][0] == "l" else 2 * (INSET_X1 - c["x"][1])
    layers = text_layers((lines, c["lines"]), c["style"], c["size"], c["x"], maxw)
    changed = m.copy()
    if fid == 1194:
        x0, y0, x1, y1 = BADGE
        fill_rows(bg, BADGE, x0)
        (badge,) = text(fid)[1]
        layers.append((BLACK, line(badge, ROUNDED, BADGE_TEXT[0], (x0 + x1 + 1) / 2, BADGE_TEXT[1], x1 - x0 - 4)))
        changed |= rect_mask(BADGE)
    new = paint(bg, layers)
    for _, mk in layers:
        changed |= mk > 0
    return quantise(pal, new, canvas, changed & cover)


# 1196: 1195 faded to sepia under a big red brush caption. Rebuilt as the faded English 1195 (a linear RGB map fitted on
# the pixels both files show bare) under red English.
INSET_INNER = (121, 26, 358, 157)    # the 242 x 136 insets (x 119-360, y 24-159) inside their white frame
RED_BIG = dict(size=30, lines=[66, 106], cx=239.5, maxw=228)
RED_FILL, RED_EDGE = (222, 26, 26, 255), (255, 255, 255, 255)


def sepia_fit(src, dst, ok):
    a = np.concatenate([src[ok][:, :3], np.ones((ok.sum(), 1))], 1)
    m, *_ = np.linalg.lstsq(a, dst[ok][:, :3], rcond=None)
    return m


def red_mask(rgba):
    r, g, b = rgba[..., 0], rgba[..., 1], rgba[..., 2]
    return grow(fill_holes(grow((r - np.maximum(g, b) > 90) & (rgba[..., 3] == 255), 3)), 1)


def faded(fid, pal, canvas, cover):
    old = pal[canvas].astype(float)
    _, p95, c95, cov95 = load(1195)
    src_old = p95[c95].astype(float)
    new95 = redraw(1195)[1]
    src_new = p95[new95].astype(float)
    red = red_mask(old)
    bare = cover & cov95 & ~red & ~grow(caption_mask(src_old, CG[1195]), 2) & (old[..., 3] == 255)
    inner = rect_mask(INSET_INNER)                                           # inside the 2 px white frame
    bare &= inner
    m = sepia_fit(src_old, old, bare)
    rgb = np.concatenate([src_new[..., :3], np.ones(SCREEN + (1,))], -1) @ m
    bg = old.copy()
    redo = (red | grow(caption_mask(src_old, CG[1195]) | (new95 != c95), 3)) & cover & inner
    bg[redo, :3] = rgb[redo].clip(0, 255)
    (lines,) = text(1196)
    rb = RED_BIG
    layers = [(RED_EDGE, line(t, ROUNDED, rb["size"], rb["cx"], base, rb["maxw"], stroke=3))
              for t, base in zip(lines, rb["lines"])]
    layers += [(RED_FILL, line(t, ROUNDED, rb["size"], rb["cx"], base, rb["maxw"]))
               for t, base in zip(lines, rb["lines"])]
    new = paint(bg, layers)
    changed = redo.copy()
    for _, mk in layers:
        changed |= mk > 0
    return quantise(pal, new, canvas, changed & cover)


# 1187: ドラゴン美少女, the name over a pixel-art RPG monster: crisp (unsmoothed) pink with a dark edge.
PIXEL = dict(colour=(224, 96, 112), tol=140, rect=(186, 44, 294, 72), grow=1, size=12, base=65, cx=240)
PINK, PINK_EDGE = (232, 98, 116, 255), (64, 26, 34, 255)


def pixel_name(fid, pal, canvas, cover):
    old = pal[canvas].astype(float)
    c = PIXEL
    m = grow(colour_mask(old, c["colour"], c["tol"], c["rect"]), c["grow"])
    bg = inpaint(old, m, 3)
    (t,), = text(fid)
    fill = line(t, NARROW, c["size"], c["cx"], c["base"], 100) > 0.45
    edge = grow(fill, 1)
    new = paint(bg, [(PINK_EDGE, edge.astype(float)), (PINK, fill.astype(float))])
    return quantise(pal, new, canvas, (m | edge) & cover)


# 1209: the show's logo 笑っちゃいけない (white, black edge) over a big red 生徒会 (yellow, then black edge) with a
# furigana badge, on sky. Logo pixels (dark or saturated red / yellow, holes filled) are inpainted; the English logo
# goes on top: a small white line over a big red one.
LOGO_RECT = (120, 40, 360, 150)
LOGO_SMALL = dict(size=16, base=76, cx=232, maxw=200)
LOGO_BIG = dict(size=32, base=114, cx=239.5, maxw=226)
YELLOW = (250, 206, 40, 255)


def logo_mask(rgba):
    x0, y0, x1, y1 = LOGO_RECT
    r, g, b = rgba[..., 0], rgba[..., 1], rgba[..., 2]
    m = (rgba[..., :3].max(-1) < 90) | ((r > 150) & (b < 100) & (r - b > 90))
    m &= rect_mask(LOGO_RECT) & (rgba[..., 3] == 255)
    return grow(fill_holes(grow(m, 2)), 2)


def logo(fid, pal, canvas, cover):
    old = pal[canvas].astype(float)
    m = logo_mask(old)
    bg = inpaint(old, m, 7)
    (small,), (big,) = text(fid)
    s, b = LOGO_SMALL, LOGO_BIG
    layers = [(BLACK, line(small, ROUNDED, s["size"], s["cx"], s["base"], s["maxw"], stroke=3)),
              (WHITE, line(small, ROUNDED, s["size"], s["cx"], s["base"], s["maxw"])),
              (BLACK, line(big, ROUNDED, b["size"], b["cx"], b["base"], b["maxw"], stroke=5)),
              (YELLOW, line(big, ROUNDED, b["size"], b["cx"], b["base"], b["maxw"], stroke=2.5)),
              (RED_FILL, line(big, ROUNDED, b["size"], b["cx"], b["base"], b["maxw"]))]
    new = paint(bg, layers)
    changed = m.copy()
    for _, mk in layers:
        changed |= mk > 0
    return quantise(pal, new, canvas, changed & cover)


RECIPE = {**{f: stamp for f in STAMPS}, **{f: bar for f in BARS}, 1197: web, 1198: shiritori,
          1192: cg_caption, 1193: cg_caption, 1194: cg_caption, 1195: cg_caption, 1196: faded,
          1187: pixel_name, 1209: logo}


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
