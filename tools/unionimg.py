"""Decode union.cpk image files (docs/re/graphics.md) to PNG.

File layout (all little-endian):
  0x000  256 x RGBA palette (8bpp indices)
  0x400  'MAP\\0' sprite header, or zeros for a plain image
  0x1800 u32 n, u32 hdr (0x10 or 0x20), then n x u32 chunk offsets ... ; gzip chunks follow
  last 16 bytes: checksum trailer (tools/datasum.py)

    python -X utf8 tools/unionimg.py OUTDIR FILE..      -> OUTDIR/<name>.png (+ <name>_tex.png for MAP sprites)
"""
import gzip
import os
import struct
import sys
import zlib

from PIL import Image


POS = 0x430  # MAP sprites: ntiles x (u16 x, u16 y) tile positions


def palette(d):
    return [tuple(d[i:i + 4]) for i in range(0, 0x400, 4)]


def chunks(d):
    """Decompressed gzip chunks found from 0x1800 on (each starts on a 16-byte boundary)."""
    out = []
    i = 0x1800
    end = len(d) - 16
    while i < end:
        if d[i:i + 3] == b'\x1f\x8b\x08':
            z = zlib.decompressobj(16 + zlib.MAX_WBITS)
            data = z.decompress(d[i:end])
            out.append((i, data))
            used = end - i - len(z.unused_data)
            i += (used + 15) // 16 * 16
        else:
            i += 16
    return out


def header_map(d):
    if d[0x400:0x404] != b'MAP\0':
        return None
    a, b, tw, th, cols, rows, texbytes, tilebytes = struct.unpack_from('<6HII', d, 0x404)
    return dict(a=a, ntiles=b, tw=tw, th=th, cols=cols, rows=rows, texbytes=texbytes, tilebytes=tilebytes)


def unswizzle(raw, rowbytes, h):
    """PSP swizzle: blocks of 16 bytes x 8 rows, left to right, top to bottom."""
    out = bytearray(len(raw))
    bw = rowbytes // 16
    i = 0
    for by in range(h // 8):
        for bx in range(bw):
            for r in range(8):
                o = (by * 8 + r) * rowbytes + bx * 16
                out[o:o + 16] = raw[i:i + 16]
                i += 16
    return bytes(out)


def indexed(data, w, pal, swz=True):
    h = len(data) // w
    if swz:
        data = unswizzle(data[:w * h], w, h)
    im = Image.frombytes('P', (w, h), bytes(data[:w * h]))
    flat = []
    for c in pal:
        flat += c[:3]
    im.putpalette(flat)
    alpha = bytes(pal[i][3] for i in range(256))
    rgba = im.convert('RGBA')
    a = Image.frombytes('L', (w, h), bytes(data[:w * h]).translate(alpha))
    rgba.putalpha(a)
    return rgba


def decode(d):
    """-> list of (suffix, RGBA image)."""
    pal = palette(d)
    m = header_map(d)
    cs = chunks(d)
    if not cs:
        return []
    raw = b''.join(c for _, c in cs)
    if m:
        tw, th, n = m['tw'], m['th'], m['ntiles']
        per_row = m['rows']  # header: 'cols' = tile rows, 'rows' = tiles per row (16 x 32 = 512 px)
        atlas = indexed(raw, tw * per_row, pal)  # one swizzled 512-wide texture, tiles row-major
        tiles = [atlas.crop((i % per_row * tw, i // per_row * th, i % per_row * tw + tw, i // per_row * th + th))
                 for i in range(per_row * (atlas.size[1] // th))]
        pos = [struct.unpack_from('<HH', d, POS + 4 * i) for i in range(n)]
        W = max(x for x, _ in pos) + tw
        H = max(y for _, y in pos) + th
        im = Image.new('RGBA', (W, H))
        for i, (x, y) in enumerate(pos):
            if i < len(tiles):
                im.paste(tiles[i], (x, y))
        return [('', im)]
    return [('', indexed(raw, 512, pal))]


if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for p in sys.argv[2:]:
        d = open(p, 'rb').read()
        if d[:3] == b'\xc8\xc3\xc1':
            continue
        name = os.path.splitext(os.path.basename(p))[0]
        try:
            ims = decode(d)
        except Exception as e:  # report, never drop silently
            print('skip', name, e)
            continue
        if not ims:
            print('skip', name, 'no gzip chunk')
        for suf, im in ims:
            im.save(os.path.join(out, name + suf + '.png'))
