"""enfont.py: the English pair font in lt.bin, and the encoder for English text (docs/re/font.md).

The game draws one 18x18 lt.bin glyph per text word at a fixed 16 px advance (EBOOT 0x4E9A0: byte x = col * 8 in a
4bpp buffer; glyph rows read from byte SKEW on, see pack_cell). English puts two letters in each cell: every letter
gets an 8 px half from display column LEFT (ink in columns 0-6 of the half, the shadow may use column 7). A line of text is cut into aligned pairs from its first character; each
distinct pair used anywhere gets its own glyph, allocated from FIRST upward (glyphs below FIRST keep the game's
digits, symbols and the ids the renderer special-cases).

    python -X utf8 tools/enfont.py sample OUT.png "text" [--zoom 3]     # render text as the game would
    python -X utf8 tools/enfont.py letters OUT.png                      # every letter, zoomed

Library:
    Font()                       letter bitmaps (0..15 values, 18 rows x 8 columns) from fonts/LETTERS (OFL)
    PairTable(font)              .encode(line) -> words (allocates new pairs), .build(lt) -> new lt.bin bytes
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TTF = ROOT / "fonts" / "spleen-8x16.otf"   # Spleen 8x16 (BSD-2-Clause), a pixel font: drawn without anti-aliasing
SIZE = 16          # px size the font is rendered at (its native size: one font unit = one pixel)
BASELINE = 13      # row of the baseline inside the 18 px cell
INK = 7            # ink columns per half cell
LEFT = 1           # first ink column of the left letter (the JP font leaves display columns 0 and 17 blank)
SKEW = 2           # the blitter (EBOOT 0x30C30) reads glyph g's display rows from byte g*CELL + SKEW: pack_cell
FIRST, LAST = 0x0200, 0x0E2B   # glyph ids free for pairs (lt.bin has 0x0E2C cells)
CELL = 162
SHADOW = 3         # value of the lower-right shadow (the game's font uses 1-4 there)
PRINTABLE = [chr(c) for c in range(0x20, 0x7F)] + ["…", "—", "’", "“", "”", "‘"]

# Hand-drawn letters: Spleen's T * … are 8 px wide (one over INK) and it has no em dash.
# Rows = cell rows from the first key; "@" = 15, "#" = 12, ":" = 6, else 0. Spleen's rows: caps 3-12, x-height
# 6-12, hyphen 8, period 11-12, descenders to 15.
_T = [" @@@@@@"] + ["   @@  "] * 9
_star = [" @   @ ", "  @@@  ", "@@@@@@@", "  @@@  ", " @   @ "]
_ell = ["@  @  @"] * 2
_dash = ["@@@@@@@"]
PIXEL = {"T": (3, _T), "*": (5, _star), "…": (11, _ell), "—": (8, _dash)}
_VAL = {"@": 15, "#": 12, ":": 6}


class Font:
    def __init__(self, ttf=TTF, size=SIZE):
        from PIL import Image, ImageDraw, ImageFont
        f = ImageFont.truetype(str(ttf), size)
        self.letters = {}
        for ch in PRINTABLE:
            im = Image.new("L", (40, 30), 0)
            d = ImageDraw.Draw(im)
            d.fontmode = "1"   # pixel font: whole pixels only
            d.text((10, BASELINE + 4), ch, font=f, fill=255, anchor="ls")
            box = im.getbbox()
            px = [[0] * 8 for _ in range(18)]
            if box:
                x0, _, x1, _ = box
                w = x1 - x0
                if w > INK:
                    im = im.crop((x0, 0, x1, 30)).resize((INK, 30), Image.LANCZOS)
                    x0, w = 0, INK
                left = (INK - w) // 2
                for y in range(18):
                    for x in range(w):
                        v = im.getpixel((x0 + x, y + 4))
                        px[y][left + x] = min(15, (v * 15 + 127) // 255)
            if ch in PIXEL:
                top, rows = PIXEL[ch]
                px = [[0] * 8 for _ in range(18)]
                for y, row in enumerate(rows):
                    for x, c in enumerate(row):
                        px[top + y][x] = _VAL.get(c, 0)
            self.letters[ch] = px

    def cell(self, a, b):
        """18x18 values for the pair (a, b), with the lower-right shadow."""
        ink = [[0] * 18 for _ in range(18)]
        for i, ch in enumerate((a, b)):
            src = self.letters[ch]
            for y in range(18):
                for x in range(8):
                    if LEFT + 8 * i + x < 18:
                        ink[y][LEFT + 8 * i + x] = src[y][x]
        out = [row[:] for row in ink]
        for y in range(1, 18):
            for x in range(1, 18):
                if out[y][x] < SHADOW and ink[y - 1][x - 1] >= 8:
                    out[y][x] = SHADOW
        return out


def pack_cell(px):
    """18x18 display values -> the glyph's CELL bytes. The blitter copies 9 contiguous bytes per display row
    starting SKEW bytes into the glyph (the JP font is stored that way), so display row y is bytes SKEW + 9y...
    The last SKEW bytes of row 17 (display columns 14-17) would fall in the next glyph and are dropped; the first
    SKEW bytes (the previous glyph's row 17 tail) stay blank."""
    b = bytearray(CELL + SKEW)
    for y in range(18):
        for x in range(0, 18, 2):
            b[SKEW + y * 9 + x // 2] = (px[y][x] & 15) | ((px[y][x + 1] & 15) << 4)
    return bytes(b[:CELL])


class PairTable:
    def __init__(self, font=None):
        self.font = font or Font()
        self.ids = {}   # (a, b) -> glyph id

    def pair(self, a, b):
        if a not in self.font.letters or b not in self.font.letters:
            raise ValueError(f"no letter for {(a + b)!r}")
        k = (a, b)
        if k not in self.ids:
            g = FIRST + len(self.ids)
            if g > LAST:
                raise OverflowError(f"more than {LAST - FIRST + 1} letter pairs")
            self.ids[k] = g
        return self.ids[k]

    def encode(self, line):
        """One line of English (no breaks) -> glyph words, two letters per word."""
        if len(line) % 2:
            line += " "
        return [self.pair(line[i], line[i + 1]) for i in range(0, len(line), 2)]

    def build(self, lt):
        out = bytearray(lt)
        for (a, b), g in self.ids.items():
            out[g * CELL:(g + 1) * CELL] = pack_cell(self.font.cell(a, b))
        import datasum   # lt.bin ends in the checksum trailer too (an unsealed lt.bin = black screen at boot)
        return datasum.seal(bytes(out))


def render(px_cells, zoom=1):
    """Cells (18x18 value lists) side by side at the game's 16 px advance, as a PIL image (white on grey)."""
    from PIL import Image
    w = 16 * len(px_cells) + 2
    im = Image.new("RGB", (w, 18), (90, 60, 80))
    for i, c in enumerate(px_cells):
        for y in range(18):
            for x in range(18):
                v = c[y][x]
                if v:
                    t = v / 15
                    col = (255, 255, 255) if v >= 5 else (40, 20, 30)
                    bg = im.getpixel((16 * i + x, y))
                    a = t if v >= 5 else 0.7
                    im.putpixel((16 * i + x, y), tuple(int(bg[k] * (1 - a) + col[k] * a) for k in range(3)))
    return im.resize((w * zoom, 18 * zoom), Image.NEAREST) if zoom > 1 else im


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    zoom = int(sys.argv[sys.argv.index("--zoom") + 1]) if "--zoom" in sys.argv else 3
    if "--zoom" in sys.argv:
        args.remove(str(zoom))
    f = Font()
    if args[0] == "letters":
        text = "".join(PRINTABLE)
    else:
        text = args[2]
    if len(text) % 2:
        text += " "
    render([f.cell(text[i], text[i + 1]) for i in range(0, len(text), 2)], zoom).save(args[1])
