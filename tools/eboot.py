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
