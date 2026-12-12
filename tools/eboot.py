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


# Every write the patchers make: (file offset, bytes before, bytes after, writer). build.py clears it, saves it next to
# the ISO, and romcheck.py hands it to romdiff.check (wrong original bytes, overlaps, overwrites fail).
LOG = []


def put(elf, off, data, by):
    data = bytes(data)
    LOG.append((off, bytes(elf[off:off + len(data)]), data, by))
    elf[off:off + len(data)] = data


def log_text():
    return "".join(f"{o:X} {a.hex()} {b.hex()} {by}\n" for o, a, b, by in LOG)


def put_word(elf, vaddr, old, new, by="word"):
    if word(elf, vaddr) != old:
        raise ValueError(f"EBOOT {vaddr:#x}: {word(elf, vaddr):08x}, expected {old:08x}")
    put(elf, SEG0 + vaddr, struct.pack("<I", new), by)


def sc_table(elf):
    """[(start sector, sector count)] x 32 from SC_TABLE."""
    return [struct.unpack_from("<HH", elf, SEG0 + SC_TABLE + 4 * i) for i in range(32)]


# QA-only patches (build.py --debug; never in a release): (vaddr, original word, new word, what)
DEBUG = [
    (0x439B8, 0x2887006B, 0x34070001, "card list: show every card's title (slti $a3,$a0,0x6b -> ori $a3,$zero,1)"),
]


# Backlog speaker names: the backlog draws each pr 13 nameplate slot through its own source rect, sized to the
# Japanese name (the text box's plate does not), so English names were cut at both ends (playtest, session 48).
# NP_SIZE: 28 x {u16 w, u16 h, u16 w, u16 h} (source and screen size, h 16); NP_POS: 28 x {u16 x, u16 y = 18 * slot}
# (source origin in the 128 x 512 plate image). Slots 15 and 26 already use x 0, w 100: every slot gets that rect.
NP_SIZE = 0x125D00
NP_POS = 0x125DE4
NP_SLOTS, NP_W = 28, 100
NP_RANGES_VADDR = ((NP_SIZE, NP_SIZE + 8 * NP_SLOTS), (NP_POS, NP_POS + 4 * NP_SLOTS))


def patch_nameplates(elf):
    elf = bytearray(elf)
    for s in range(NP_SLOTS):
        for k in (0, 4):
            va = NP_SIZE + 8 * s + k
            old = word(elf, va)
            if old >> 16 != 16:
                raise ValueError(f"nameplate size slot {s}: {old:08x}")
            if old != NP_W | 16 << 16:
                put_word(elf, va, old, NP_W | 16 << 16, "np_size")
        va = NP_POS + 4 * s
        old = word(elf, va)
        if old >> 16 != 18 * s:
            raise ValueError(f"nameplate pos slot {s}: {old:08x}")
        if old & 0xFFFF:
            put_word(elf, va, old, (18 * s) << 16, "np_pos")
    return bytes(elf)


def patch_debug(elf):
    elf = bytearray(elf)
    for vaddr, old, new, _ in DEBUG:
        put_word(elf, vaddr, old, new, "debug")
    return bytes(elf)


def patch_strings(elf, glyph=None, utf8=None):
    """Write English EBOOT strings (docs/re/text.md). glyph: {(table, index): [words]} (no FFFF); each table's
    strings are repacked back to back inside the table's original string area (the save labels have 0x120 bytes,
    the card titles 0x4FA; a string that doesn't fit spills into another table's leftover room) and its pointers
    rewritten; entries not given keep their original words.
    utf8: {file offset: bytes} written in place, NUL-filled to the original room (extract's `max` + 1)."""
    import sctext
    elf = bytearray(elf)
    glyph = glyph or {}
    items = sctext.eboot_glyph_strings(bytes(elf))
    tables, areas = [], {}
    for name, *_ in sctext.GLYPH_TABLES:
        tab = sorted((o, i, p, n) for nm, i, p, o, n in items if nm == name)
        areas[name] = [tab[0][0], tab[0][0], max(o + 2 * n + 2 for o, _, _, n in tab)]   # start, fill, end
        tables.append((name, tab))
    if not glyph:
        return _patch_utf8(elf, utf8)
    # Repack every table (a spill may land in another table's area). A string goes into its own table's area, else
    # (pooled room) into the space left in an earlier table's area: card titles that outgrow their 0x4FA bytes
    # spill into the save labels' area (save labels are never drawn: docs/re/font.md §Save labels).
    order = list(areas)
    old_bytes = bytes(elf)
    for name, tab in tables:
        for o, i, p, n in tab:
            words = glyph.get((name, i))
            raw = old_bytes[o:o + 2 * n] if words is None else struct.pack(f"<{len(words)}H", *words)
            raw += b"\xff\xff"
            for a in [name] + [x for x in order if x != name]:
                st = areas[a]
                if st[1] + len(raw) <= st[2]:
                    break
            else:
                room = sum(a[2] - a[0] for a in areas.values())
                raise ValueError(f"EBOOT {name}.{i:02d}: strings past the pooled room of {room} bytes")
            old = struct.unpack_from("<I", old_bytes, p)[0]
            if old != o - SEG0:
                raise ValueError(f"EBOOT {name}.{i:02d}: pointer {old:#x}, expected {o - SEG0:#x}")
            if st[1] != o:
                put(elf, p, struct.pack("<I", st[1] - SEG0), f"ptr:{name}.{i:02d}")
            st.append(raw)
            st[1] += len(raw)
    for a, (start, fill, end, *blobs) in areas.items():
        new = b"".join(blobs) + b"\0" * (end - fill)
        if new != elf[start:end]:
            put(elf, start, new, f"area:{a}")
    return _patch_utf8(elf, utf8)


def _patch_utf8(elf, utf8):
    import sctext
    rooms = {off: r for off, _, r in sctext.eboot_utf8_strings(bytes(elf))}
    for o, data in (utf8 or {}).items():
        room = rooms[o]
        if len(data) >= room:
            raise ValueError(f"EBOOT utf8 {o:#x}: {len(data)} bytes, room {room - 1}")
        put(elf, o, data + b"\0" * (room - len(data)), f"utf8:{o:x}")
    return bytes(elf)


def patch(elf, sc_sizes):
    """ELF bytes -> patched ELF bytes. sc_sizes: the 32 sc file sizes in ID order, as tools/cpk.py lays them out
    (each padded to 0x800 from ContentOffset)."""
    elf = bytearray(elf)
    need = max(0x12, (max(sc_sizes) + 0xFFFF) >> 16)
    if need != 0x12:
        put_word(elf, SCRIPT_BUF, LUI_A0 | 0x12, LUI_A0 | need, "script_buf")
    if len(sc_sizes) != 32:
        raise ValueError("need all 32 sc sizes")
    pos, table = 0, b""
    for n in sc_sizes:
        cnt = (n + 0x7FF) // 0x800
        table += struct.pack("<HH", pos, cnt)
        pos += cnt
    if table != elf[SEG0 + SC_TABLE:SEG0 + SC_TABLE + 128]:
        put(elf, SEG0 + SC_TABLE, table, "sc_table")
    return bytes(elf)
