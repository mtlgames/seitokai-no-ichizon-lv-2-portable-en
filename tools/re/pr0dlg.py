"""pr0dlg.py: the system dialogs drawn from pr 0 pieces (docs/re/graphics.md §pr 0).

    python -X utf8 tools/re/pr0dlg.py records            # the 43 dialog records: box, [10], [11], piece ids
    python -X utf8 tools/re/pr0dlg.py pieces             # the 72 pieces: x, y, w, h in the pr 0 atlas
    python -X utf8 tools/re/pr0dlg.py sheet OUT.png      # every piece cropped with its id (palette pr 103), zoom 2
"""
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prgfx  # noqa: E402

RECORDS, N_RECORDS = 0x12A294, 43     # u16[20]: 2, 0, box x, y, w, h, 0 x4, [10], [11], pieces[8] (0x48 = end)
SIZES, POSITIONS, N_PIECES = 0x125648, 0x1258C8, 72   # sprite set 4 (table 0x127700): u16 (w, h, w, h), u16 (x, y)


def eboot():
    return open(prgfx.EBOOT, "rb").read()


def records(e=None):
    e = e or eboot()
    out = []
    for m in range(N_RECORDS):
        v = struct.unpack_from("<20H", e, RECORDS + 40 * m)
        out.append(dict(box=v[2:6], a=v[10], kind=v[11], pieces=[p for p in v[12:20] if p != 0x48]))
    return out


def pieces(e=None):
    e = e or eboot()
    return [struct.unpack_from("<2H", e, POSITIONS + 4 * k) + struct.unpack_from("<2H", e, SIZES + 8 * k)
            for k in range(N_PIECES)]


def main(argv):
    if argv[0] == "records":
        for m, r in enumerate(records()):
            print(m, "box", r["box"], "a", hex(r["a"]), "kind", r["kind"], "pieces", [hex(p) for p in r["pieces"]])
    elif argv[0] == "pieces":
        for k, p in enumerate(pieces()):
            print(k, hex(k), "x y w h", p)
    elif argv[0] == "sheet":
        from PIL import Image, ImageDraw
        prgfx.LAYOUT.setdefault(0, (4, 512, 256, True, 103))
        im = prgfx.rgba(open(prgfx.PR, "rb").read(), 0)
        W, half = 360, (N_PIECES + 1) // 2
        sheet = Image.new("RGBA", (W * 2, 18 * half), (60, 60, 90, 255))
        d = ImageDraw.Draw(sheet)
        for k, (x, y, w, h) in enumerate(pieces()):
            col, r = divmod(k, half)
            d.text((col * W + 2, r * 18 + 3), str(k), fill=(255, 255, 0, 255))
            sheet.alpha_composite(im.crop((x, y, x + w, y + h)), (col * W + 24, r * 18 + 1))
        sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(argv[1])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
