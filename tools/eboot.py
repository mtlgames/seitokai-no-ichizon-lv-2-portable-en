"""eboot.py: decrypt, patch and re-sign PSP_GAME/SYSDIR/EBOOT.BIN (pyeboot: pip install pyeboot).

The shipped EBOOT is a `~PSP` encrypted ELF. pyeboot.decrypt gives the plain ELF (byte-identical to PPSSPP's
dump without the dump's 351 trailing bytes); pyeboot.sign re-encrypts it (tag D91605F0, as sign_np does), and the
signed file decrypts back to the patched ELF (tests/test_eboot.py). A PSP or Vita boots only the signed file.

Patches (file offset = vaddr + 0xC0, segment 0):
  SCRIPT_BUF  0x1B3BC `lui $a0, 0x12` -> the script buffer size alloc(0x120000) (docs/re/script.md); raised to fit
              the largest built sc file.
  SC_TABLE    0x12AF98: 32 x {u16 start sector, u16 sector count} of each sc file inside sc.cpk's content area
              (0x800 sectors from ContentOffset). The game reads sc files by these sectors (0x54B84), not through
              the CPK's ITOC: a resized sc file needs this table rewritten (else New Game hangs on a black screen).
"""
import os
import struct
import tempfile

SEG0 = 0xC0
SCRIPT_BUF = 0x1B3BC
SC_TABLE = 0x12AF98
LUI_A0 = 0x3C040000


def decrypt(signed):
    import pyeboot
    with tempfile.TemporaryDirectory() as d:
        src, dst = os.path.join(d, "in.bin"), os.path.join(d, "out.elf")
        open(src, "wb").write(signed)
        pyeboot.decrypt(src, dst)
        return open(dst, "rb").read()


def sign(elf):
    import pyeboot
    with tempfile.TemporaryDirectory() as d:
        src, dst = os.path.join(d, "in.elf"), os.path.join(d, "out.bin")
        open(src, "wb").write(elf)
        pyeboot.sign(src, dst, "1")
        out = open(dst, "rb").read()
    if out[:4] != b"~PSP":
        raise RuntimeError("pyeboot.sign did not produce a ~PSP file")
    return out


def word(elf, vaddr):
    return struct.unpack_from("<I", elf, SEG0 + vaddr)[0]


def put_word(elf, vaddr, old, new):
    if word(elf, vaddr) != old:
        raise ValueError(f"EBOOT {vaddr:#x}: {word(elf, vaddr):08x}, expected {old:08x}")
    struct.pack_into("<I", elf, SEG0 + vaddr, new)


def sc_table(elf):
    """[(start sector, sector count)] x 32 from SC_TABLE."""
    return [struct.unpack_from("<HH", elf, SEG0 + SC_TABLE + 4 * i) for i in range(32)]


# QA-only patches (build.py --debug; never in a release): (vaddr, original word, new word, what)
DEBUG = [
    (0x439B8, 0x2887006B, 0x34070001, "card list: show every card's title (slti $a3,$a0,0x6b -> ori $a3,$zero,1)"),
]


def patch_debug(elf):
    elf = bytearray(elf)
    for vaddr, old, new, _ in DEBUG:
        put_word(elf, vaddr, old, new)
    return bytes(elf)


def patch_strings(elf, glyph=None, utf8=None):
    """Write English EBOOT strings (docs/re/text.md). glyph: {(table, index): [words]} (no FFFF); each table's
    strings are repacked back to back inside the table's original string area (pooled room: the save labels have
    0x120 bytes, the card titles 0x4FA) and its pointers rewritten; entries not given keep their original words.
    utf8: {file offset: bytes} written in place, NUL-filled to the original room (extract's `max` + 1)."""
    import sctext
    elf = bytearray(elf)
    glyph = glyph or {}
    items = sctext.eboot_glyph_strings(bytes(elf))
    for name, *_ in sctext.GLYPH_TABLES:
        tab = sorted((o, i, p, n) for nm, i, p, o, n in items if nm == name)
        start, end = tab[0][0], max(o + 2 * n + 2 for o, _, _, n in tab)
        if not any((name, i) in glyph for _, i, _, _ in tab):
            continue
        blob = bytearray()
        for o, i, p, n in tab:
            words = glyph.get((name, i))
            raw = bytes(elf[o:o + 2 * n]) if words is None else struct.pack(f"<{len(words)}H", *words)
            new = start + len(blob)
            blob += raw + b"\xff\xff"
            old = struct.unpack_from("<I", elf, p)[0]
            if old != o - SEG0:
                raise ValueError(f"EBOOT {name}.{i:02d}: pointer {old:#x}, expected {o - SEG0:#x}")
            struct.pack_into("<I", elf, p, new - SEG0)
        if start + len(blob) > end:
            raise ValueError(f"EBOOT {name} strings: {len(blob)} bytes, room {end - start}")
        elf[start:end] = blob + b"\0" * (end - start - len(blob))
    rooms = {off: r for off, _, r in sctext.eboot_utf8_strings(bytes(elf))}
    for o, data in (utf8 or {}).items():
        room = rooms[o]
        if len(data) >= room:
            raise ValueError(f"EBOOT utf8 {o:#x}: {len(data)} bytes, room {room - 1}")
        elf[o:o + room] = data + b"\0" * (room - len(data))
    return bytes(elf)


def patch(elf, sc_sizes):
    """ELF bytes -> patched ELF bytes. sc_sizes: the 32 sc file sizes in ID order, as tools/cpk.py lays them out
    (each padded to 0x800 from ContentOffset)."""
    elf = bytearray(elf)
    need = max(0x12, (max(sc_sizes) + 0xFFFF) >> 16)
    if need != 0x12:
        put_word(elf, SCRIPT_BUF, LUI_A0 | 0x12, LUI_A0 | need)
    if len(sc_sizes) != 32:
        raise ValueError("need all 32 sc sizes")
    pos = 0
    for i, n in enumerate(sc_sizes):
        cnt = (n + 0x7FF) // 0x800
        struct.pack_into("<HH", elf, SEG0 + SC_TABLE + 4 * i, pos, cnt)
        pos += cnt
    return bytes(elf)
