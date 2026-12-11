"""gfx.py: English graphics text -> the edited image resources the build swaps in (docs/re/graphics.md).

    python -X utf8 tools/gfx.py preview OUT.png [--zoom N]    # every redrawn image as the game colours it

Library: pr_edits() -> {pr resource index: bytes} for tools/prgfx.replace.
Text lives in script/gfx/*.tsv (UTF-8, header row; `en` empty = keep the Japanese slot).
"""
import csv
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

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
        rows = list(csv.DictReader(f, delimiter="\t"))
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


def pr_edits(pr=None):
    pr = pr or open(prgfx.PR, "rb").read()
    return nameplates(pr)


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
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
