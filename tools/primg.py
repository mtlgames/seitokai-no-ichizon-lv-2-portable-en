"""pr.bin resources (docs/re/graphics.md): list them and render the images for the survey.

pr.bin offsets come from the EBOOT table at 0x12AAD0 (u32 file offsets, ascending). A gzip resource is
{u32 n, u32 hdr, ...} then n gzip chunks (16-aligned); the rest are raw (font-like blocks, palettes of 0x100 /
0x400 bytes at the end). Palette assignment is not known yet, so images render in grey, and the layout (4/8 bpp,
width, swizzle) is picked by image smoothness: good enough to read text, not for reinsertion.

    python -X utf8 tools/primg.py list
    python -X utf8 tools/primg.py render OUTDIR
"""
import os
import struct
import sys
import zlib

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from unionimg import unswizzle  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PR = os.path.join(ROOT, 'work/iso/PSP_GAME/USRDIR/DATA/pr.bin')
EBOOT = os.path.join(ROOT, 'work/re/eboot/text.bin')
TABLE = 0x12AAD0  # first entry 0 (the raw block at the start of pr.bin)


def offsets(size):
    e = open(EBOOT, 'rb').read()
    out, a = [], TABLE
    while True:
        v = struct.unpack_from('<I', e, a)[0]
        if out and v <= out[-1]:
            break
        out.append(v)
        a += 4
    return [o for o in out if o < size]


def resources():
    d = open(PR, 'rb').read()
    offs = offsets(len(d))
    bounds = offs + [len(d)]
    for i, o in enumerate(offs):
        yield i, o, d[o:bounds[i + 1]]


def gz_chunks(blob):
    out, i = [], 0
    while i < len(blob):
        if blob[i:i + 3] == b'\x1f\x8b\x08':
            z = zlib.decompressobj(16 + zlib.MAX_WBITS)
            out.append(z.decompress(blob[i:]))
            used = len(blob) - i - len(z.unused_data)
            i += (used + 15) // 16 * 16
        else:
            i += 16
    return out


def best_layout(raw):
    best = None
    for bpp in (4, 8):
        for w in (32, 64, 128, 256, 512):
            rb = w * bpp // 8
            if rb % 16 or len(raw) % rb:
                continue
            h = len(raw) // rb
            for swz in (1, 0):
                if swz and h % 8:
                    continue
                data = unswizzle(raw, rb, h) if swz else raw
                a = np.frombuffer(data, dtype=np.uint8)
                if bpp == 4:
                    a = np.stack([a & 15, a >> 4], axis=1).reshape(-1) * 17
                img = a.reshape(h, w).astype(np.int32)
                s = np.abs(np.diff(img, axis=0)).mean() + np.abs(np.diff(img, axis=1)).mean()
                if best is None or s < best[0]:
                    best = (s, bpp, w, swz, img)
    return best


if __name__ == '__main__':
    cmd = sys.argv[1]
    for i, o, blob in resources():
        ch = gz_chunks(blob[:0x40]) and gz_chunks(blob)
        if cmd == 'list':
            print('%3d %#8x %#7x %s' % (i, o, len(blob), 'gz x%d %s' % (len(ch), [len(c) for c in ch]) if ch else 'raw'))
        elif cmd == 'render' and ch:
            raw = b''.join(ch)
            s, bpp, w, swz, img = best_layout(raw)
            os.makedirs(sys.argv[2], exist_ok=True)
            Image.fromarray(img.clip(0, 255).astype(np.uint8)).save(
                os.path.join(sys.argv[2], 'pr%03d_%dbpp_w%d.png' % (i, bpp, w)))
