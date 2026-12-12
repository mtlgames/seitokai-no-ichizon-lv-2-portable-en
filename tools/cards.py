"""cards.py: the 75 collectible cards (pr 21-95, 8bpp 256 x 256 swizzled, palette pr idx + 103) in English.

Each card (docs/re/graphics.md §Cards) carries three Japanese items, redrawn from script/gfx/cards.tsv:
  effect  rows 161-183, x 19-147: up to 3 lines of dark text over the card's light glow (inpainted, then drawn)
  name    the white plate, x 38-124, rows 197-207 (ink box centred, descenders inside)
  bar     the black stats bar, x 27-137, rows 211-217: "NO.00  ATK/ 0  DEF/ 1" (white)

    python -X utf8 tools/cards.py check                 # every row fits (exit 1 if not), prints each fit
    python -X utf8 tools/cards.py show PR... --out DIR  # original | English, zoom 3, one PNG per card
    python -X utf8 tools/cards.py crops --out DIR       # zoomed Japanese crops for transcription (card art + text)
    python -X utf8 tools/cards.py qa --out DIR          # JP | EN text strips, 8 cards a sheet, for visual QA
    python -X utf8 tools/cards.py thumbs --out DIR      # grid thumbnail atlases pr 16-20, original over English

TSV columns: pr, no, atk, def, name_jp, name_en, effect_jp, effect_en (`name_en` empty = card left Japanese).
In effect_en, `|` forces a line break; otherwise lines are wrapped and balanced.
"""
import argparse
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import prgfx  # noqa: E402

TSV = os.path.join(gfx.ROOT, "script", "gfx", "cards.tsv")
CARDS = range(21, 96)

EFFECT = (19, 159, 147, 184)          # x0, y0, x1, y1 (inclusive) cleared and drawn into
EFFECT_W = EFFECT[2] - EFFECT[0] + 1
# (font size, line pitch, first baseline, max lines): tried in order until the text fits
EFFECT_FITS = [(9, 7, 168, 3), (9, 6, 166, 4), (8, 6, 166, 4)]
INK = (40, 40, 40, 255)
FRAME = (148, 151)                    # the frame's vertical inner edge beside the effect text (constant per column)
NAME = (38, 197, 124, 207)            # inside the white plate (row 207 is white too: room for descenders)
NAME_SIZES = (11, 10, 9)
BAR = (28, 211, 136, 217)
BAR_SIZE = 9
WHITE = (255, 255, 255, 255)
SCALE = 4                             # supersampling for the small text


TALL = {26, 95}                       # their Japanese effect has a 4th line (rows 184-189)
# pr 34: the whip's tip (rows 185-187) was left as a fragment under the cleared box: clear it with the box
TALL |= {34}
# Grey art runs behind the lettering: clear only the dark neutral ink (+1 px), not every non-white pixel, so the art
# stays whole instead of being whitened into cut pieces (polish: card pr 81)
INK_ONLY = {81}


def effect_box(idx):
    return EFFECT[:3] + (190,) if idx in TALL else EFFECT


def rows():
    return [r for r in gfx.read_tsv(TSV) if r["name_en"]]


def font(size):
    return ImageFont.truetype(gfx.FONT, size * SCALE)


def wrap(text, size, width, max_lines):
    """-> lines, or None if it doesn't fit. Greedy fit, then balanced (same line count, least raggedness)."""
    f = font(size)
    w = lambda s: f.getlength(s) / SCALE  # noqa: E731
    out = []
    text = re.sub(r"\b(ATK|DEF) (?=[+-]\d)", "\\1\u00a0", text)   # never break "ATK | +1"
    for para in text.split("|"):
        words = [x for x in para.split(" ") if x]
        if not words:
            continue
        if any(w(x) > width for x in words):
            return None
        lines = [words[0]]
        for x in words[1:]:
            if w(lines[-1] + " " + x) <= width:
                lines[-1] += " " + x
            else:
                lines.append(x)
        n = len(lines)
        best = None   # balance: try every split into n lines (n <= 4, words <= ~30: cheap enough by DP)
        memo = {}

        def dp(i, k):
            if (i, k) in memo:
                return memo[i, k]
            if k == 1:
                s = " ".join(words[i:])
                r = (0.0, [s]) if w(s) <= width else (float("inf"), [])
                memo[i, k] = r
                return r
            res = (float("inf"), [])
            for j in range(i + 1, len(words)):
                s = " ".join(words[i:j])
                if w(s) > width:
                    break
                c, rest = dp(j, k - 1)
                cost = c + (width - w(s)) ** 2
                if cost < res[0]:
                    res = (cost, [s] + rest)
            memo[i, k] = res
            return res

        best = dp(0, n)[1] if n > 1 else lines
        out += best or lines
    return out if len(out) <= max_lines else None


def fit_effect(text):
    """-> (size, pitch, base, lines) of the first fit that holds the text, or None."""
    for size, pitch, base, n in EFFECT_FITS:
        lines = wrap(text, size, EFFECT_W - 2, n)
        if lines is not None:
            return size, pitch, base, lines
    return None


def fit_name(text):
    f = None
    for size in NAME_SIZES:
        f = font(size)
        if f.getlength(text) / SCALE <= NAME[2] - NAME[0] - 1:
            return size
    return None


def bar_text(r):
    """-> (left, right): the card number at the bar's left, the stats at its right (as the JP bar)."""
    return f"NO.{int(r['no']):02d}", f"ATK/ {r['atk']}   DEF/ {r['def']}"


def mask(w, h, draw):
    """Supersampled L mask of w x h: draw(ImageDraw, scale) -> float 0..1 array."""
    im = Image.new("L", (w * SCALE, h * SCALE), 0)
    draw(ImageDraw.Draw(im))
    return np.asarray(im.resize((w, h), Image.LANCZOS), float) / 255


def over(rgba, m, colour):
    """Composite colour with coverage m over an RGBA float array (in place)."""
    a = (m * colour[3] / 255)[..., None]
    rgba[..., :3] = rgba[..., :3] * (1 - a) + np.array(colour[:3], float) * a
    rgba[..., 3:] = rgba[..., 3:] * (1 - a) + 255 * a


def inpaint_dark(rgba, box, lum_max=238, iters=80, ink_only=False):
    """Remove dark lettering inside box (inclusive) by diffusing the surrounding light colours into it.
    ink_only: only the dark grey ink (lum < 140, neutral), so light art behind the text is kept."""
    x0, y0, x1, y1 = box
    reg = rgba[y0:y1 + 1, x0:x1 + 1]
    if ink_only:
        rgb = reg[..., :3]
        m = (rgb.mean(-1) < 165) & (rgb.max(-1) - rgb.min(-1) < 40)
    else:
        m = reg[..., :3].mean(-1) < lum_max
    for _ in range(1):
        g = m.copy()
        g[1:] |= m[:-1]
        g[:-1] |= m[1:]
        g[:, 1:] |= m[:, :-1]
        g[:, :-1] |= m[:, 1:]
        m = g
    known = ~m
    cur = reg.copy()
    for _ in range(iters):
        if known.all():
            break
        acc = np.zeros(reg.shape)
        ws = np.zeros(m.shape)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            k = np.roll(known, (dy, dx), (0, 1))
            acc += np.roll(cur, (dy, dx), (0, 1)) * k[..., None]
            ws += k
        fill = ~known & (ws > 0)
        cur[fill] = acc[fill] / ws[fill][:, None]
        known |= fill
    rgba[y0:y1 + 1, x0:x1 + 1] = cur


MARKER = os.path.join(gfx.ROOT, "fonts", "PermanentMarker-Regular.ttf")
# pr 62 (No.41 Pulling Rank, 先輩風 "senpai wind"): the brush lettering 先輩 rides the wind beam in the art.
# Cleared inside a quad along the beam, then "Senpai" drawn on the same slant: white, cyan outline, soft cyan glow.
SENPAI = dict(quad=[(23, 108), (76, 84), (98, 113), (62, 152), (23, 152)], centre=(58, 121), angle=37, size=24,
              text="Senpai", fill=(250, 254, 255, 255), line=(40, 200, 240, 255), glow=(120, 225, 255, 255))


def inpaint_mask(rgba, m, iters=200):
    """Fill the pixels under bool mask m (full-size) by diffusing their known neighbours in."""
    known = ~m
    cur = rgba.copy()
    for _ in range(iters):
        if known.all():
            break
        acc = np.zeros(rgba.shape)
        ws = np.zeros(m.shape)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            k = np.roll(known, (dy, dx), (0, 1))
            acc += np.roll(cur, (dy, dx), (0, 1)) * k[..., None]
            ws += k
        fill = ~known & (ws > 0)
        cur[fill] = acc[fill] / ws[fill][:, None]
        known |= fill
    rgba[m] = cur[m]


def art_senpai(rgba, a=SENPAI):
    h, w = rgba.shape[:2]
    q = Image.new("L", (w, h), 0)
    ImageDraw.Draw(q).polygon(a["quad"], fill=255)
    inpaint_mask(rgba, np.asarray(q) > 0)
    f = ImageFont.truetype(MARKER, a["size"] * SCALE)
    big = (w * SCALE, h * SCALE)

    def layer(stroke):
        im = Image.new("L", big, 0)
        d = ImageDraw.Draw(im)
        cx, cy = a["centre"]
        d.text((cx * SCALE, cy * SCALE), a["text"], font=f, fill=255, anchor="mm",
               stroke_width=stroke * SCALE, stroke_fill=255)
        im = im.rotate(a["angle"], resample=Image.BICUBIC, center=(cx * SCALE, cy * SCALE))
        return np.asarray(im.resize((w, h), Image.LANCZOS), float) / 255

    from PIL import ImageFilter
    glow = Image.fromarray((layer(3) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))
    over(rgba, np.asarray(glow, float) / 255 * 0.8, a["glow"])
    over(rgba, layer(1), a["line"])
    over(rgba, layer(0), a["fill"])


ART = {62: art_senpai}


def render(pr, idx, r):
    """-> RGBA uint8 array of card idx with its English drawn in."""
    rgba = (prgfx.palette(pr, idx)[prgfx.indices(pr, idx)]).astype(float)
    if idx in ART:     # Japanese lettering inside the card art
        ART[idx](rgba)

    # effect: clear the old lettering, then draw the lines left-aligned
    box = effect_box(idx)
    inpaint_dark(rgba, box, ink_only=idx in INK_ONLY)
    x0, y0, x1, y1 = box      # some lines run into the frame's inner edge (x 148-149): repaint it from row y0
    rgba[y0:y1 + 1, FRAME[0]:FRAME[1] + 1] = rgba[y0, FRAME[0]:FRAME[1] + 1]
    fit = fit_effect(r["effect_en"])
    assert fit, f"pr {idx}: effect doesn't fit"
    size, pitch, base, lines = fit
    x0, y0, x1, y1 = box
    f = font(size)
    m = mask(x1 - x0 + 1, y1 - y0 + 1, lambda d: [
        d.text((1 * SCALE, (base - y0 + k * pitch) * SCALE), s, font=f, fill=255, anchor="ls")
        for k, s in enumerate(lines)])
    over(rgba[y0:y1 + 1, x0:x1 + 1], m, INK)

    # name: white plate interior, centred dark name
    x0, y0, x1, y1 = NAME
    rgba[y0:y1 + 1, x0:x1 + 1] = WHITE
    size = fit_name(r["name_en"])
    assert size, f"pr {idx}: name doesn't fit"
    f = font(size)
    w, h = x1 - x0 + 1, y1 - y0 + 1
    _l, top, _r, bottom = f.getbbox(r["name_en"], anchor="ms")    # ink rows about the baseline (descenders too)
    base = (h * SCALE - (bottom - top)) / 2 - top                  # ink centred in the plate, g / y tails inside
    m = mask(w, h, lambda d: d.text((w * SCALE / 2, base), r["name_en"], font=f, fill=255, anchor="ms"))
    over(rgba[y0:y1 + 1, x0:x1 + 1], m, INK)

    # stats bar: black interior, white text centred
    x0, y0, x1, y1 = BAR
    bar = rgba[y0:y1 + 1, x0:x1 + 1]
    bar[...] = rgba[y0 + 3, x0 - 1]
    f = font(BAR_SIZE)
    w, h = x1 - x0 + 1, y1 - y0 + 1
    left, right = bar_text(r)
    m = mask(w, h, lambda d: [d.text((4 * SCALE, (h - 0.5) * SCALE), left, font=f, fill=255, anchor="ls"),
                              d.text(((w - 5) * SCALE, (h - 0.5) * SCALE), right, font=f, fill=255, anchor="rs")])
    over(bar, m, WHITE)
    return rgba.clip(0, 255).astype(np.uint8)


def edits(pr):
    out, en = {}, {}
    for r in rows():
        idx = int(r["pr"])
        en[idx] = render(pr, idx, r)
        arr = prgfx.quantize(Image.fromarray(en[idx], "RGBA"), prgfx.palette(pr, idx))
        out[idx] = prgfx.pack(idx, arr, pr)
    out.update(thumb_edits(pr, en))
    return out


# Grid thumbnails (pr 16-20, docs/re/graphics.md §Cards): card pr 21 + c sits in atlas pr 16 + c // 15, cell c % 15
# (5 x 3 grid of 44 x 58: a 42 x 56 card with a 1 px white border, then a fixed 2 px shadow). The 40 x 54 interior
# is the card's box THUMB_BOX downscaled with LANCZOS (matches the game's at mean error ~7, palette noise).
THUMBS = range(16, 21)
THUMB_BOX = (2, 2, 162, 222)
THUMB_IN = (40, 54)
THUMB_DIFF = 12          # a thumbnail pixel is redrawn where English and Japanese downscales differ by more (sum RGB)


def thumb_cell(card):
    """card pr -> (atlas pr, x, y) of its thumbnail interior's top-left."""
    c = card - 21
    k = c % 15
    return 16 + c // 15, 44 * (k % 5) + 1, 58 * (k // 5) + 1


def downscale(px):
    return np.asarray(Image.fromarray(px, "RGBA").convert("RGB").resize(THUMB_IN, Image.LANCZOS, box=THUMB_BOX),
                      float)


def thumb_arrays(pr, en):
    """{atlas pr: palette indices} with each English card's thumbnail redrawn where its text changed."""
    out = {}
    for idx in sorted(en):
        t, x, y = thumb_cell(idx)
        if t not in out:
            out[t] = prgfx.indices(pr, t)
        jp = downscale((prgfx.palette(pr, idx)[prgfx.indices(pr, idx)]).astype(np.uint8))
        new = downscale(en[idx])
        changed = np.abs(new - jp).sum(-1) > THUMB_DIFF
        rgb = np.concatenate([new.clip(0, 255), np.full(new.shape[:2] + (1,), 255.0)], -1).astype(np.uint8)
        q = prgfx.quantize(Image.fromarray(rgb, "RGBA"), prgfx.palette(pr, t))
        cell = out[t][y:y + THUMB_IN[1], x:x + THUMB_IN[0]]
        cell[changed] = q[changed]
    return out


def thumb_edits(pr, en):
    return {t: prgfx.pack(t, arr, pr) for t, arr in thumb_arrays(pr, en).items()}


def check():
    bad = 0
    for r in rows():
        fit = fit_effect(r["effect_en"])
        name = fit_name(r["name_en"])
        ok = fit is not None and name is not None and r["no"].isdigit()
        bad += not ok
        desc = f"effect {fit[0]}px x{len(fit[3])}" if fit else "effect DOESN'T FIT"
        print(f"{'ok ' if ok else 'BAD'} pr {r['pr']:>2} no {r['no']:>2}  {desc:<18} name "
              f"{str(name) + 'px' if name else 'DOESNT FIT'}  {r['name_en']}")
    return 1 if bad else 0


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("check", "show", "crops", "qa", "thumbs"))
    ap.add_argument("pr", nargs="*", type=int)
    ap.add_argument("--out", default=os.path.join(gfx.ROOT, "work", "gfx", "cards"))
    a = ap.parse_args(argv)
    if a.cmd == "check":
        return check()
    pr = open(prgfx.PR, "rb").read()
    os.makedirs(a.out, exist_ok=True)
    if a.cmd == "crops":
        for idx in a.pr or CARDS:
            im = prgfx.rgba(pr, idx).crop((0, 0, 164, 224))
            im.resize((im.width * 3, im.height * 3), Image.LANCZOS).save(os.path.join(a.out, f"jp_{idx}.png"))
            im.crop((0, 155, 164, 224)).resize((164 * 6, 69 * 6), Image.LANCZOS).save(
                os.path.join(a.out, f"jp_{idx}_text.png"))
        return 0
    byid = {int(r["pr"]): r for r in rows()}
    if a.cmd == "thumbs":   # each grid atlas, original over English, zoom 3
        en = {idx: render(pr, idx, byid[idx]) for idx in byid}
        arrs = thumb_arrays(pr, en)
        for t in THUMBS:
            pal = prgfx.palette(pr, t).astype(np.uint8)
            jp, new = prgfx.rgba(pr, t), Image.fromarray(pal[arrs.get(t, prgfx.indices(pr, t))], "RGBA")
            sheet = Image.new("RGBA", (jp.width, jp.height * 2 + 4), (200, 80, 110, 255))
            sheet.alpha_composite(jp, (0, 0))
            sheet.alpha_composite(new, (0, jp.height + 4))
            sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(
                os.path.join(a.out, f"thumbs_{t}.png"))
        return 0
    if a.cmd == "qa":   # text strips, original | English, 8 cards a sheet (x3), for the visual reviewer
        ids = a.pr or sorted(byid)
        for s in range(0, len(ids), 8):
            strips = []
            for idx in ids[s:s + 8]:
                jp = prgfx.rgba(pr, idx).crop((0, 155, 164, 224))
                en = Image.fromarray(render(pr, idx, byid[idx]), "RGBA").crop((0, 155, 164, 224))
                st = Image.new("RGBA", (164 * 2 + 30, 69), (255, 0, 255, 255))
                ImageDraw.Draw(st).text((2, 2), str(idx), fill=(0, 0, 0, 255))
                st.paste(jp, (26, 0))
                st.paste(en, (194, 0))
                strips.append(st)
            sheet = Image.new("RGBA", (strips[0].width, 71 * len(strips)), (255, 0, 255, 255))
            for k, st in enumerate(strips):
                sheet.paste(st, (0, 71 * k))
            sheet.resize((sheet.width * 3, sheet.height * 3), Image.LANCZOS).save(
                os.path.join(a.out, f"qa_{ids[s]}-{ids[min(s + 7, len(ids) - 1)]}.png"))
        return 0
    for idx in a.pr or sorted(byid):
        jp = prgfx.rgba(pr, idx).crop((0, 0, 164, 224))
        en = Image.fromarray(render(pr, idx, byid[idx]), "RGBA").crop((0, 0, 164, 224))
        sheet = Image.new("RGBA", (164 * 2 + 4, 224), (255, 0, 255, 255))
        sheet.paste(jp, (0, 0))
        sheet.paste(en, (168, 0))
        sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(os.path.join(a.out, f"cmp_{idx}.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
