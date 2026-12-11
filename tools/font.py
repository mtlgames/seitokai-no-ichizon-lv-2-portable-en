"""font.py: the game font lt.bin (18x18 glyphs, 4bpp, low nibble = left pixel, 162 bytes each, no header).

    python -X utf8 tools/font.py grid OUT.png [FIRST] [COUNT] [--cols 32]   # contact grid, index labels every row
Library: glyphs(data) -> list of 18x18 lists of 0..15; glyph_image(g, scale) -> PIL image."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LT = ROOT / "work" / "iso" / "PSP_GAME" / "USRDIR" / "DATA" / "lt.bin"
W = H = 18
SIZE = W * H // 2


def glyphs(data=None):
    data = data if data is not None else LT.read_bytes()
    out = []
    for g in range(len(data) // SIZE):
        b = data[g * SIZE:(g + 1) * SIZE]
        px = []
        for y in range(H):
            row = []
            for x in range(W // 2):
                c = b[y * (W // 2) + x]
                row += [c & 15, c >> 4]
            px.append(row)
        out.append(px)
    return out


def grid(out, first=0, count=512, cols=32):
    from PIL import Image, ImageDraw
    gs = glyphs()[first:first + count]
    rows = (len(gs) + cols - 1) // cols
    cw, ch, lab = W + 2, H + 2, 44
    im = Image.new("L", (lab + cols * cw, rows * ch), 0)
    d = ImageDraw.Draw(im)
    for i, g in enumerate(gs):
        r, c = divmod(i, cols)
        if c == 0:
            d.text((2, r * ch + 4), f"{first + i:04x}", fill=160)
        for y in range(H):
            for x in range(W):
                im.putpixel((lab + c * cw + x, r * ch + y), g[y][x] * 17)
    im.save(out)


if __name__ == "__main__":
    if sys.argv[1] == "grid":
        args = [a for a in sys.argv[2:] if not a.startswith("--")]
        cols = int(sys.argv[sys.argv.index("--cols") + 1]) if "--cols" in sys.argv else 32
        if "--cols" in sys.argv:
            args.remove(str(cols))
        grid(args[0], int(args[1], 0) if len(args) > 1 else 0, int(args[2], 0) if len(args) > 2 else 512, cols)
