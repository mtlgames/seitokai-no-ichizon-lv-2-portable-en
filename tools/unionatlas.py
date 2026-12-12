"""unionatlas.py: union.cpk multi-image files (menu atlases 1219-1231 and others; docs/re/graphics.md §union atlases).

Layout: k 0x400-byte RGBA palettes at the start (palette i colours group i; a file may carry more, e.g. 1229),
then gzip image groups ({u32 n, u32 hdr, u32 ends[n]}, as prgfx.gz_parse), each 8bpp, swizzled, 512 px wide
(except WIDTHS: pass the file id to groups / pack), each at a 0x400-aligned offset. Groups sit at
fixed offsets; an edited group is re-packed in place (level 9, zero-padded to the next section), so every offset
stays and the file keeps its size; the checksum trailer is resealed.

    python -X utf8 tools/unionatlas.py list ID..              # groups: offset, chunks, size, palette offset
    python -X utf8 tools/unionatlas.py show ID OUTDIR [--zoom N] # OUTDIR/ID_gK.png, each group as the game colours it

Library: groups(d) -> [Group]; indices(d, g) -> 2-D array; palette(d, g) -> (256, 4); pack(d, {k: arr}) -> bytes.
"""
import os
import struct
import sys
from collections import namedtuple

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import datasum  # noqa: E402
import prgfx  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNION = os.path.join(ROOT, "work", "cpk", "union")
W = 512
# Groups that are not 512 wide (the header has no width; 1224 g1 = the sound-mode list, 256 x 512: decoded at 512 its
# title rows land on top of each other)
WIDTHS = {(1224, 1): 256}

Group = namedtuple("Group", "off n hdr size end slot pal w")


def path(fid):
    return os.path.join(UNION, "%04d.bin" % fid)


def read(fid):
    return open(path(fid), "rb").read()


def groups(d, fid=None):
    """fid picks a group's width from WIDTHS (default W)."""
    found = []
    for s in range(0, len(d) - 32, 16):
        n, hdr = struct.unpack_from("<II", d, s)
        # hdr = 8 + 4n rounded up to 16 (1230 g0: n 8, hdr 0x30); 0x40 also seen with fewer chunks
        if 0 < n <= 16 and hdr in (0x10, 0x20, 0x30, 0x40) and hdr >= 8 + 4 * n and \
                d[s + hdr + 16:s + hdr + 19] == b"\x1f\x8b\x08":
            ends = struct.unpack_from("<%dI" % n, d, s + 8)
            found.append((s, n, hdr, s + ends[-1]))
    out = []
    for i, (s, n, hdr, end) in enumerate(found):
        nxt = found[i + 1][0] if i + 1 < len(found) else len(d) - 16
        _, chunks = prgfx.gz_parse(d[s:end])
        out.append(Group(s, n, hdr, sum(map(len, chunks)), end, nxt - s, 0x400 * i, WIDTHS.get((fid, i), W)))
    return out


def palette(d, g):
    return np.frombuffer(d[g.pal:g.pal + 0x400], np.uint8).reshape(256, 4).astype(int)


def indices(d, g):
    _, chunks = prgfx.gz_parse(d[g.off:g.end])
    raw = b"".join(chunks)
    h = len(raw) // g.w
    return np.frombuffer(prgfx._swz(raw, g.w, h, True), np.uint8).reshape(h, g.w).copy()


def rgba(d, g):
    from PIL import Image
    return Image.fromarray(palette(d, g)[indices(d, g)].astype(np.uint8), "RGBA")


def pack(d, edits, fid=None):
    """edits {group index: 2-D index array} -> the new sealed file, same size and offsets (ValueError if a group
    no longer fits its slot)."""
    gs = groups(d, fid)
    out = bytearray(d)
    for k, arr in edits.items():
        g = gs[k]
        arr = np.asarray(arr, np.uint8)
        assert arr.shape == (g.size // g.w, g.w), (arr.shape, g)
        hdr, chunks = prgfx.gz_parse(d[g.off:g.end])
        raw = prgfx._swz(arr.tobytes(), g.w, arr.shape[0], False)
        out[g.off:g.off + g.slot] = prgfx.gz_pack(raw, g.n, hdr, g.slot, [len(c) for c in chunks])
    return datasum.seal(bytes(out))


def main(argv):
    if argv[0] == "list":
        for fid in map(int, argv[1:]):
            d = read(fid)
            for k, g in enumerate(groups(d, fid)):
                print(f"{fid} g{k}: off {g.off:#x} n {g.n} {g.w} x {g.size // g.w} end {g.end:#x} slot {g.slot:#x} "
                      f"pal {g.pal:#x}")
    elif argv[0] == "show":
        from PIL import Image
        fid, out = int(argv[1]), argv[2]
        z = int(argv[argv.index("--zoom") + 1]) if "--zoom" in argv else 1
        os.makedirs(out, exist_ok=True)
        d = read(fid)
        for k, g in enumerate(groups(d, fid)):
            im = rgba(d, g)
            bg = Image.new("RGBA", im.size, (200, 80, 110, 255))
            bg.alpha_composite(im)
            bg.resize((im.width * z, im.height * z), Image.NEAREST).save(os.path.join(out, f"{fid}_g{k}.png"))
    elif argv[0] == "roundtrip":
        for fid in map(int, argv[1:]):
            d = read(fid)
            gs = groups(d, fid)
            new = pack(d, {k: indices(d, g) for k, g in enumerate(gs)}, fid)
            assert len(new) == len(d) and datasum.ok(new), fid
            assert all((indices(new, g2) == indices(d, g)).all() for g, g2 in zip(gs, groups(new, fid))), fid
            print(fid, "ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
