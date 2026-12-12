"""pr0.py: the system dialogs (save / load / install) in English: the pr 0 atlas and the EBOOT dialog records.

    python -X utf8 tools/pr0.py check              # lay out, report each line's width and box, fail on overflow
    python -X utf8 tools/pr0.py sheet OUT.png      # the new atlas with every piece outlined (zoom 2)

How the game draws a dialog (docs/re/graphics.md §pr 0): record m (EBOOT 0x12A294, u16[20]) gives the box
(x, y, w, h), [10] the x offset of the main line inside the box (text starts at box x + 16 + [10]), [11] the
kind, [12..19] the main line's piece ids (sprite set 4, 0x48 = end). The kind's handler (table 0x14049C) adds
yes / no buttons (pieces 0x12 / 0x13) and fixed lines of pieces at fixed x (HELPER_LINES). Japanese builds lines
from grammar fragments, so the English gives each record's main line one piece of its own (ids no helper uses),
and a helper line its whole text in its first piece with the rest zero width (the draw loop adds each piece's
width, so a 0-wide piece draws nothing). Sprite set 3 (headers, sizes 0x1255C8) shares the atlas: its rects stay
where they are, redrawn in English. Digits 0-9 (the KB / MB numbers) are fixed at x 248, y 80, 10 px each.

Library: edits(pr) -> {0: resource bytes};  patch(elf) -> elf with the records and set-4 rects rewritten
(eboot.put, logged);  RANGES = the EBOOT file-offset ranges it may write (tools/romcheck.py).
"""
import os
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eboot  # noqa: E402
import gfx  # noqa: E402
import prgfx  # noqa: E402

TSV = os.path.join(gfx.GFX, "dialogs.tsv")
IDX, W, H, ROW = 0, 512, 256, 16
RECORDS, N_RECORDS, REC = 0x12A294, 43, 40
SIZES, POSITIONS, N_PIECES = 0x125648, 0x1258C8, 72       # sprite set 4: u16 (w, h, w, h), u16 (x, y)
SET3_SIZES, SET3_POS = 0x1255C8, 0x125888                   # sprite set 3: same atlas, rects kept
DIGITS = (248, 80, 100, 16)
END = 0x48
SIZE, BASE, FILL = 16, 13, (255, 255, 255, 255)            # PT Sans Narrow Bold 16 px on the JP baseline
CENTRE = 240                                                 # every JP box is centred on x 240
MARGIN = 12                                                  # px a fixed line keeps from the box's right edge
RANGES = [range(eboot.SEG0 + RECORDS, eboot.SEG0 + RECORDS + REC * N_RECORDS),
          range(eboot.SEG0 + SIZES, eboot.SEG0 + SIZES + 8 * N_PIECES),
          range(eboot.SEG0 + POSITIONS, eboot.SEG0 + POSITIONS + 4 * N_PIECES)]

# Fixed lines each kind draws: kind -> [(x, [piece | ("num", digits)])] (EBOOT 0x4FA20 .. 0x50354).
SPACE_SAVE = [(0x73, [0x27, 0x10, 0x2A]), (0x73, [("num", 3), 0x2C, 0x2B, 0x28])]             # 0x4FA20
MEDIA_WARN = [(0x78, [0x10, 0x25]), (0x78, [0x26])]                                            # 0x4FB08
SPACE_INSTALL = [(0x7D, [0x40]), (0x7D, [0x10, 0x2A, ("num", 2), 0x2D, 0x2E]), (0x7D, [0x2F, 0x28])]   # 0x4FB90
REINSTALL = [(0x89, [0x43, 0x3E, 0x44]), (0x89, [0x45, 0x3F, 0x16])]                           # 0x4FC90
HELPER_LINES = {
    2: MEDIA_WARN, 3: SPACE_SAVE, 4: SPACE_SAVE, 5: SPACE_SAVE + [(0x88, [0x1F])],
    6: SPACE_SAVE + [(0x78, [0x30, 0x31, 0x32, 0x16])], 7: SPACE_INSTALL, 8: SPACE_INSTALL, 9: REINSTALL,
    10: MEDIA_WARN, 11: [(0x8C, [0x33]), (0x8C, [0x35])], 12: [(0x89, [0x38, 0x39]), (0x89, [0x3A, 0x3B])],
}
BUTTONS, BUTTON_W = (0x12, 0x13), 48


def font():
    return ImageFont.truetype(gfx.FONT, SIZE)


def width(text):
    """Pixel width of a piece: the text's advance (spaces count), 1 px each side; 0 for empty text."""
    return int(np.ceil(font().getlength(text))) + 2 if text else 0


def render(text, w):
    """RGBA uint8 array w x ROW: the text drawn from x 1 (centred when w is wider than the text)."""
    im = Image.new("L", (w, ROW), 0)
    x = 1 + max(0, (w - width(text)) // 2)
    ImageDraw.Draw(im).text((x, BASE), text, font=font(), fill=255, anchor="ls")
    return gfx.styled(dict(fill=FILL), np.asarray(im, float) / 255, np.zeros((ROW, w)))


def read():
    """-> (recs [(records, fixed id or None, en)], pieces {id: en}, set3 {n: en})."""
    recs, pieces, set3 = [], {}, {}
    for r in gfx.read_tsv(TSV):
        r["en"] = r["en"].replace("~", " ")      # ~ = a space at either end (editors drop trailing spaces)
        kind, key = r["id"].split(":")
        if kind == "rec":
            ms, _, fixed = key.partition("=")
            recs.append(([int(m) for m in ms.split(",")], int(fixed, 16) if fixed else None, r["en"]))
        elif kind == "piece":
            pieces[int(key, 16)] = r["en"]
        else:
            set3[int(key)] = r["en"]
    return recs, pieces, set3


def orig(e):
    """-> (records [u16[20]], set-4 pieces [(x, y, w, h)], set-3 pieces) from an ELF segment image (offset = vaddr)."""
    recs = [list(struct.unpack_from("<20H", e, RECORDS + REC * m)) for m in range(N_RECORDS)]
    p4 = [struct.unpack_from("<2H", e, POSITIONS + 4 * k) + struct.unpack_from("<2H", e, SIZES + 8 * k)
          for k in range(N_PIECES)]
    p3 = [struct.unpack_from("<2H", e, SET3_POS + 4 * k) + struct.unpack_from("<2H", e, SET3_SIZES + 8 * k)
          for k in range(16)]
    return recs, p4, p3


def layout(e):
    """-> dict(records, rects {id: (x, y, w, h)}, texts {(x, y): (en, w)}, set3 {(x, y, w): en}, lines [report])."""
    recs, pieces, set3 = read()
    r0, p4, p3 = orig(e)
    helper = {p for lines in HELPER_LINES.values() for _x, ps in lines for p in ps if isinstance(p, int)}
    helper |= set(BUTTONS) | {0x11}
    free_ids = [k for k in range(N_PIECES) if k not in helper]
    # what each id shows
    show = dict(pieces)
    rec_id = {}
    for ms, fixed, en in recs:
        pid = fixed if fixed is not None else free_ids.pop(0)
        show[pid] = en
        for m in ms:
            rec_id[m] = pid
    assert sorted(rec_id) == list(range(N_RECORDS)), "dialogs.tsv: every record needs a line"
    for k in range(N_PIECES):
        show.setdefault(k, "")            # unused ids: zero width
    # reserved atlas areas: set 3's rects (kept, redrawn in place) and the digits
    used = {y: [] for y in range(0, H, ROW)}
    keep3 = {}
    for n, en in set3.items():
        x, y, w, h = p3[n]
        used[y].append((x, x + w))
        keep3[(x, y, w)] = en
    used[DIGITS[1]].append((DIGITS[0], DIGITS[0] + DIGITS[2]))
    # pack each distinct text once (widest first), first fit along the 16 rows
    rects, texts = {}, {}
    by_text = {}
    for k, en in show.items():
        if k == 0x11:
            rects[k] = p4[k][:2] + (p4[k][2], p4[k][3])
            continue
        w = BUTTON_W if k in BUTTONS else width(en)
        by_text.setdefault((en, w), []).append(k)
    for (en, w), ks in sorted(by_text.items(), key=lambda t: -t[0][1]):
        if w == 0:
            for k in ks:
                rects[k] = (0, 0, 0, ROW)
            continue
        spot = None
        for y in sorted(used):
            x = 0
            for a, b in sorted(used[y]):
                if a - x >= w:
                    break
                x = max(x, b)
            if x + w <= W:
                spot = (x, y)
                break
        if spot is None:
            raise ValueError(f"pr 0 atlas full: no room for {en!r} ({w} px)")
        used[spot[1]].append((spot[0], spot[0] + w))
        texts[spot] = (en, w)
        for k in ks:
            rects[k] = (spot[0], spot[1], w, ROW)
    # records: main line centred in a box centred on x 240, widened to fit the main line and the fixed lines
    out, report, problems = [], [], []
    for m, v in enumerate(r0):
        v = list(v)
        pid = rec_id[m]
        t = rects[pid][2]
        x, w = v[2], v[4]
        right = max([lx + sum(10 * p[1] if isinstance(p, tuple) else rects[p][2] for p in ps)
                     for lx, ps in HELPER_LINES.get(v[11], [])] or [0])
        need = max(w, t + 32, 2 * (right + MARGIN - CENTRE))
        need += need & 1
        v[4] = need
        v[2] = CENTRE - need // 2
        v[10] = (need - 32 - t) // 2
        v[12:20] = [pid] + [END] * 7
        out.append(v)
        report.append(f"{m:2} kind {v[11]:2} box x {v[2]} w {v[4]} (was {x} {w}) line {t} px, fixed lines to "
                      f"{right}: {show[pid]}")
        if v[2] < 8:
            problems.append(f"record {m}: box {v[2]}..{v[2] + v[4]} leaves the screen")
    return dict(records=out, rects=rects, texts=texts, set3=keep3, lines=report, problems=problems, show=show)


def atlas(pr, lay):
    """The pr 0 atlas: cleared, then every packed text and set 3's labels drawn; digits kept."""
    prgfx.LAYOUT.setdefault(IDX, (4, W, H, True, 103))
    old = prgfx.indices(pr, IDX)
    pal = prgfx.palette(pr, IDX)
    arr = np.zeros_like(old)
    x, y, w, h = DIGITS
    arr[y:y + h, x:x + w] = old[y:y + h, x:x + w]
    for (x, y), (en, w) in lay["texts"].items():
        arr[y:y + ROW, x:x + w] = prgfx.quantize(Image.fromarray(render(en, w), "RGBA"), pal)
    for (x, y, w), en in lay["set3"].items():
        arr[y:y + ROW, x:x + w] = prgfx.quantize(Image.fromarray(render(en, w), "RGBA"), pal)
    return arr


def edits(pr, e=None):
    e = e or open(prgfx.EBOOT, "rb").read()
    lay = layout(e)
    prgfx.LAYOUT.setdefault(IDX, (4, W, H, True, 103))
    return {IDX: prgfx.pack(IDX, atlas(pr, lay), pr)}


def patch(elf):
    elf = bytearray(elf)
    seg = bytes(elf[eboot.SEG0:])
    lay = layout(seg)
    for m, v in enumerate(lay["records"]):
        eboot.put(elf, eboot.SEG0 + RECORDS + REC * m, struct.pack("<20H", *v), "pr0.record")
    for k in range(N_PIECES):
        x, y, w, h = lay["rects"][k]
        eboot.put(elf, eboot.SEG0 + SIZES + 8 * k, struct.pack("<4H", w, h, w, h), "pr0.size")
        eboot.put(elf, eboot.SEG0 + POSITIONS + 4 * k, struct.pack("<2H", x, y), "pr0.pos")
    return elf


def main(argv):
    e = open(prgfx.EBOOT, "rb").read()
    lay = layout(e)
    if argv[0] == "check":
        print("\n".join(lay["lines"]))
        print("\n".join(lay["problems"]) or "ok: every dialog fits")
        return 1 if lay["problems"] else 0
    if argv[0] == "sheet":
        pr = open(prgfx.PR, "rb").read()
        arr = atlas(pr, lay)
        prgfx.LAYOUT.setdefault(IDX, (4, W, H, True, 103))
        im = prgfx.rgba(prgfx.replace(pr, {IDX: prgfx.pack(IDX, arr, pr)}), IDX)
        bg = Image.new("RGBA", im.size, (60, 60, 90, 255))
        bg.alpha_composite(im)
        d = ImageDraw.Draw(bg)
        for (x, y), (_en, w) in lay["texts"].items():
            d.rectangle((x, y, x + w - 1, y + ROW - 1), outline=(255, 200, 0, 255))
        bg.resize((W * 2, H * 2), Image.NEAREST).save(argv[1])
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
