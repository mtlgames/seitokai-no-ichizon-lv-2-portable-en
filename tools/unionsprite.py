"""unionsprite.py: union.cpk "MA" tile sprites (CG captions 1187, 1192-1198, 1205-1209; docs/re/graphics.md).

    python -X utf8 tools/unionsprite.py list ID..                  # header: tiles, texture size, covered screen box
    python -X utf8 tools/unionsprite.py show ID.. OUTDIR [--zoom N] # OUTDIR/ID.png: the tiles composed on screen

Layout: palette at 0x0 (0x400 RGBA), the "MA" table at 0x400, the texture (one gzip group, 8bpp, swizzled, 512
wide) at 0x1800. Table: s16 "MA" (0x414D), 80, table bytes (0x30 + 4 x tiles), tiles, tile w (32), tile h (16),
texture tile rows, tiles per texture row (16); at 0x410 the texture w / h at s16 [6], [7]; at 0x430 each tile's
screen position (s16 x, s16 y). Tile i sits in the texture at (i % per_row * tw, i // per_row * th).

Library: header(d) -> Header; compose(d) -> (canvas index array 272 x 480, covered bool mask), with transparent
pixels outside the tiles; decompose(d, canvas) -> the texture index array with every tile re-cut from canvas
(same tiles, same positions), for unionatlas.pack(d, {0: tex}, fid).
"""
import os
import struct
import sys
from collections import namedtuple

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unionatlas  # noqa: E402

MAGIC = 0x414D
TABLE = 0x400
SCREEN = (272, 480)
Header = namedtuple("Header", "tiles tw th rows per_row tex_w tex_h pos")


def is_sprite(d):
    return len(d) > TABLE + 2 and struct.unpack_from("<h", d, TABLE)[0] == MAGIC


def header(d):
    v = struct.unpack_from("<8h", d, TABLE)
    assert v[0] == MAGIC, "not an MA sprite"
    tiles, tw, th, rows, per_row = v[3], v[4], v[5], v[6], v[7]
    assert v[2] == 0x30 + 4 * tiles, v
    w = struct.unpack_from("<8h", d, TABLE + 0x10)
    pos = [struct.unpack_from("<hh", d, TABLE + 0x30 + 4 * i) for i in range(tiles)]
    return Header(tiles, tw, th, rows, per_row, w[6], w[7], pos)


def add_tiles(d, positions):
    """-> d with tiles appended at screen positions [(x, y)] (each takes the next free texture slot; the table's
    tile count and byte size grow). Only the table changes: the texture keeps its size."""
    h = header(d)
    n = h.tiles + len(positions)
    assert n <= h.rows * h.per_row, (n, h.rows, h.per_row)
    assert TABLE + 0x30 + 4 * n <= 0x1800
    out = bytearray(d)
    struct.pack_into("<hh", out, TABLE + 4, 0x30 + 4 * n, n)
    for i, (x, y) in enumerate(positions):
        assert (x, y) not in h.pos, (x, y)
        struct.pack_into("<hh", out, TABLE + 0x30 + 4 * (h.tiles + i), x, y)
    return bytes(out)


def texture(d, fid=None):
    g = unionatlas.groups(d, fid)[0]
    return g, unionatlas.palette(d, g), unionatlas.indices(d, g)


def transparent(pal):
    return int(np.argmin(pal[:, 3]))


def compose(d, fid=None):
    h = header(d)
    _, pal, tex = texture(d, fid)
    canvas = np.full(SCREEN, transparent(pal), np.uint8)
    cover = np.zeros(SCREEN, bool)
    for i, (x, y) in enumerate(h.pos):
        if x + h.tw > SCREEN[1] or y + h.th > SCREEN[0]:
            continue                  # off screen (1184 / 1199: one dummy tile at x 480)
        tx, ty = i % h.per_row * h.tw, i // h.per_row * h.th
        canvas[y:y + h.th, x:x + h.tw] = tex[ty:ty + h.th, tx:tx + h.tw]
        cover[y:y + h.th, x:x + h.tw] = True
    return canvas, cover


def decompose(d, canvas, fid=None):
    h = header(d)
    _, _, tex = texture(d, fid)
    tex = tex.copy()
    for i, (x, y) in enumerate(h.pos):
        if x + h.tw > SCREEN[1] or y + h.th > SCREEN[0]:
            continue
        tx, ty = i % h.per_row * h.tw, i // h.per_row * h.th
        tex[ty:ty + h.th, tx:tx + h.tw] = canvas[y:y + h.th, x:x + h.tw]
    return tex


def rgba(d, canvas, fid=None):
    from PIL import Image
    _, pal, _ = texture(d, fid)
    return Image.fromarray(pal[canvas].astype(np.uint8), "RGBA")


def main(argv):
    if argv and argv[0] == "list":
        for fid in map(int, argv[1:]):
            d = unionatlas.read(fid)
            h = header(d)
            xs = [p[0] for p in h.pos]
            ys = [p[1] for p in h.pos]
            print(f"{fid}: {h.tiles} tiles {h.tw}x{h.th}, texture {h.tex_w}x{h.tex_h} ({h.rows} rows of "
                  f"{h.per_row}), screen x {min(xs)}-{max(xs) + h.tw - 1} y {min(ys)}-{max(ys) + h.th - 1}")
        return 0
    if argv and argv[0] == "show":
        from PIL import Image
        z = int(argv[argv.index("--zoom") + 1]) if "--zoom" in argv else 1
        args = [a for i, a in enumerate(argv[1:], 1) if a != "--zoom" and argv[i - 1] != "--zoom"]
        out = args[-1]
        os.makedirs(out, exist_ok=True)
        for fid in map(int, args[:-1]):
            d = unionatlas.read(fid)
            im = rgba(d, compose(d, fid)[0], fid)
            bg = Image.new("RGBA", im.size, (40, 40, 40, 255))
            bg.alpha_composite(im)
            bg.resize((bg.width * z, bg.height * z), Image.NEAREST).save(os.path.join(out, f"{fid}.png"))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
