"""prgfx.py: pr.bin images for redrawing (docs/re/graphics.md §pr.bin layouts): decode with the right layout and
palette, encode edited pixels back, and replace a resource in place (same size, so the EBOOT offset table at
0x12AAD0 stays valid; pr.bin is resealed with the checksum trailer like sc/union files).

    python -X utf8 tools/prgfx.py show IDX OUT.png [--zoom N]     # the image as the game colours it
    python -X utf8 tools/prgfx.py roundtrip                       # decode -> encode gives the same bytes, every layout

Library:
    LAYOUT[idx] = (bpp, width, height, swizzled, palette resource)
    indices(pr, idx) -> 2-D numpy array of palette indices;  pack(idx, arr) -> resource bytes
    palette(pr, idx) -> (n, 4) RGBA array;  quantize(rgba, pal) -> indices (nearest premultiplied colour)
    replace(pr, {idx: bytes}) -> new sealed pr.bin
"""
import os
import struct
import sys
import zlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import datasum  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PR = os.path.join(ROOT, "work", "iso", "PSP_GAME", "USRDIR", "DATA", "pr.bin")
EBOOT = os.path.join(ROOT, "work", "re", "eboot", "text.bin")
TABLE = 0x12AAD0

# Measured layouts (raw resources only). Palette: the resource the game colours it with (white text, black alpha
# shadow ramp; 99-101 are the same ramp in magenta / cyan / green).
LAYOUT = {
    0: (4, 512, 256, True, 103),   # system dialog pieces (tools/pr0.py): sprite sets 3 and 4, digits at (248, 80)
    6: (8, 512, 256, True, 116),   # card screen atlas (gz): route titles, button hints, route labels, 済 stamp
    12: (8, 512, 272, True, 102),  # system menu atlas (gz): SAVE..TITLE, help lines, S.SHOT button bar, copyright
    15: (8, 512, 360, True, 118),  # card-combo names (gz x4): 24 + ?????? in 3 columns x 9 rows of 20; rows 0-179
                                   # the highlighted style, 180-359 the plain one (Show List on the card screen)
    13: (4, 128, 512, True, 97),   # speaker nameplates: 28 slots of 128 x 18, text centred on x ~50, <= 100 px
}
# the 75 collectible cards (gz x2): card pr N is coloured by palette pr N + 103 (tools/cards.py)
LAYOUT.update({i: (8, 256, 256, True, i + 103) for i in range(21, 96)})
# the card-screen grid thumbnails (gz x2): pr 16-20 = 15 cards each (card 15 * (N - 16) + cell), cells 44 x 58 in
# a 5 x 3 grid, palette pr N + 103 (tools/cards.py thumbs)
LAYOUT.update({i: (8, 256, 176, True, i + 103) for i in range(16, 21)})


def is_gz(res):
    """A gzip resource: {u32 n, u32 hdr, u32 ends[n]} padded to hdr; at hdr the first chunk (docs/re/graphics.md)."""
    n, hdr = struct.unpack_from("<II", res)
    return 0 < n <= 8 and hdr in (0x10, 0x20) and res[hdr + 0x10:hdr + 0x13] == b"\x1f\x8b\x08"


def gz_parse(res):
    """-> (hdr, [decompressed chunks]). Chunk k = 16-byte block {u32 size, 0, 0, 0} at S_k, then the gzip stream;
    S_0 = hdr, S_k+1 = ends[k] = the 16-aligned end of chunk k's stream."""
    n, hdr = struct.unpack_from("<II", res)
    ends = struct.unpack_from("<%dI" % n, res, 8)
    out, s = [], hdr
    for k in range(n):
        size = struct.unpack_from("<I", res, s)[0]
        d = zlib.decompressobj(31)
        data = d.decompress(res[s + 0x10:ends[k]])
        assert len(data) == size and d.eof, (k, len(data), size)
        out.append(data)
        s = ends[k]
    return hdr, out


def gz_pack(raw, n, hdr, slot, sizes=None):
    """raw -> a gzip resource of n chunks, padded with zeros to `slot` bytes (ValueError if it doesn't fit).
    sizes: each chunk's raw size; pass the original's (gz_parse): many split 0x8000 + the rest, and the game draws a
    texture garbled when the split moves (union 1197). Default: n equal chunks."""
    if sizes is None:
        assert len(raw) % n == 0
        sizes = [len(raw) // n] * n
    assert len(sizes) == n and sum(sizes) == len(raw), (sizes, len(raw))
    head = bytearray(hdr)
    struct.pack_into("<II", head, 0, n, hdr)
    body, ends = bytearray(), []
    pos = 0
    for size in sizes:
        c = zlib.compressobj(9, zlib.DEFLATED, 31)
        z = c.compress(raw[pos:pos + size]) + c.flush()
        pos += size
        body += struct.pack("<4I", size, 0, 0, 0) + z
        body += bytes(-len(body) % 16)
        ends.append(hdr + len(body))
    struct.pack_into("<%dI" % n, head, 8, *ends)
    out = bytes(head) + bytes(body)
    if len(out) > slot:
        raise ValueError(f"gz resource {len(out):#x} bytes, slot holds {slot:#x}")
    return out + bytes(slot - len(out))


def offsets(pr):
    e = open(EBOOT, "rb").read()
    out, a = [], TABLE
    while True:
        v = struct.unpack_from("<I", e, a)[0]
        if out and v <= out[-1]:
            break
        out.append(v)
        a += 4
    out = [o for o in out if o < len(pr)]
    return out + [len(pr) - 16]   # the last resource ends at the checksum trailer


def resource(pr, idx):
    o = offsets(pr)
    return pr[o[idx]:o[idx + 1]]


def _swz(raw, rowbytes, h, un):
    """PSP swizzle (16 bytes x 8 rows blocks); un=True unswizzles."""
    src = np.frombuffer(raw, np.uint8)
    blocks = src.reshape(h // 8, rowbytes // 16, 8, 16) if un else src.reshape(h // 8, 8, rowbytes // 16, 16)
    return (blocks.transpose(0, 2, 1, 3) if un else blocks.transpose(0, 2, 1, 3)).reshape(-1).tobytes()


def indices(pr, idx):
    bpp, w, h, swz, _ = LAYOUT[idx]
    raw = resource(pr, idx)
    if is_gz(raw):
        raw = b"".join(gz_parse(raw)[1])
    rowbytes = w * bpp // 8
    raw = raw[:rowbytes * h]
    if swz:
        raw = _swz(raw, rowbytes, h, True)
    b = np.frombuffer(raw, np.uint8).reshape(h, rowbytes)
    if bpp == 4:
        return np.stack([b & 15, b >> 4], 2).reshape(h, w)
    return b.copy()


def pack(idx, arr, pr=None):
    bpp, w, h, swz, _ = LAYOUT[idx]
    arr = np.asarray(arr, np.uint8)
    assert arr.shape == (h, w), arr.shape
    if bpp == 4:
        assert arr.max() < 16
        b = (arr[:, 0::2] | (arr[:, 1::2] << 4)).astype(np.uint8)
    else:
        b = arr
    raw = b.tobytes()
    if swz:
        raw = _swz(raw, w * bpp // 8, h, False)
    old = resource(pr if pr is not None else open(PR, "rb").read(), idx)
    if is_gz(old):
        hdr, chunks = gz_parse(old)
        full = b"".join(chunks)
        return gz_pack(raw + full[len(raw):], len(chunks), hdr, len(old), [len(c) for c in chunks])
    return raw + old[len(raw):]   # keep any bytes after the image (padding) as they were


def palette(pr, idx):
    p = resource(pr, LAYOUT[idx][4])
    n = 16 if LAYOUT[idx][0] == 4 else 256
    return np.frombuffer(p[:4 * n], np.uint8).reshape(n, 4).astype(int)


def rgba(pr, idx):
    from PIL import Image
    return Image.fromarray(palette(pr, idx)[indices(pr, idx)].astype(np.uint8), "RGBA")


def quantize(img, pal):
    """RGBA image -> nearest palette index per pixel, compared premultiplied (so transparent pixels of any colour
    map to the transparent entry)."""
    a = np.asarray(img.convert("RGBA"), float)
    pm = np.concatenate([a[..., :3] * a[..., 3:] / 255, a[..., 3:]], -1)
    pp = pal.astype(float)
    pp = np.concatenate([pp[:, :3] * pp[:, 3:] / 255, pp[:, 3:]], -1)
    d = ((pm[..., None, :] - pp[None, None]) ** 2).sum(-1)
    return d.argmin(-1).astype(np.uint8)


def replace(pr, edits):
    o = offsets(pr)
    out = bytearray(pr)
    for idx, data in edits.items():
        n = o[idx + 1] - o[idx]
        if len(data) != n:
            raise ValueError(f"pr {idx}: {len(data):#x} bytes, slot holds {n:#x}")
        out[o[idx]:o[idx] + n] = data
    return datasum.seal(bytes(out))


def main(argv):
    pr = open(PR, "rb").read()
    if argv[0] == "show":
        from PIL import Image
        im = rgba(pr, int(argv[1]))
        z = int(argv[argv.index("--zoom") + 1]) if "--zoom" in argv else 1
        bg = Image.new("RGBA", im.size, (200, 80, 110, 255))
        bg.alpha_composite(im)
        bg.resize((im.width * z, im.height * z), Image.NEAREST).save(argv[2])
    elif argv[0] == "roundtrip":
        for idx in LAYOUT:   # raw: same bytes; gz: re-compressed, so same decoded chunks and slot size
            old, new = resource(pr, idx), pack(idx, indices(pr, idx), pr)
            if is_gz(old):
                assert len(new) == len(old) and gz_parse(new)[1] == gz_parse(old)[1], idx
            else:
                assert new == old, idx
            print(f"pr {idx}: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
