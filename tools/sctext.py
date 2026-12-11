"""Text in the script files (sc.cpk) and the EBOOT: codec, string finders, the roundtrip and coverage checks.

Text is u16 LE glyph indices into lt.bin (tbl/jp.tbl). Codec (one token per u16 word):
  a character     = its glyph (the first code, for the two duplicated glyphs ― and 鎧)
  [n]             = FFFE (line break inside a message)
  [XXXX]          = any other word, hex (a glyph with no table entry, or the non-canonical duplicate)
`encode(decode(words)) == words` for every word sequence: the extraction roundtrip test.

Where text lives (docs/re/script.md, docs/re/text.md):
  sc file messages  FFF0 msgno speaker FFFF <text> FFFB|FFFD   (text = glyphs and FFFE only: verified over all 24,056)
  sc choice blocks  (<glyphs> FFFF 0000 label)* FFFF, at a label; records point at each option's text
  EBOOT             two pointer tables of FFFF-terminated glyph strings (save screen, card titles) and
                    NUL-terminated UTF-8 system-dialog strings (sceUtility save / install messages); PARAM.SFO TITLE
"""
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from scvm import Script  # noqa: E402

MSG, TEXT, LINE, WAIT, NOWAIT = 0xFFF0, 0xFFFF, 0xFFFE, 0xFFFB, 0xFFFD
HEX = re.compile(r"\[[0-9A-Fa-f]{4}\]")


class Codec:
    def __init__(self, path=ROOT / "tbl" / "jp.tbl"):
        self.dec, self.enc = {}, {}
        for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
            if not line or line.startswith("#"):
                continue
            key, _, val = line.partition("=")
            code = struct.unpack("<H", bytes.fromhex(key))[0]
            if len(val) != 1 or val in "[]":
                raise ValueError(f"jp.tbl: {line!r} is not one character")
            self.dec[code] = val
            self.enc.setdefault(val, code)

    def decode(self, words):
        out = []
        for w in words:
            ch = self.dec.get(w)
            if w == LINE:
                out.append("[n]")
            elif ch is not None and self.enc[ch] == w:
                out.append(ch)
            else:
                out.append(f"[{w:04X}]")
        return "".join(out)

    def encode(self, text):
        out, i = [], 0
        while i < len(text):
            if text.startswith("[n]", i):
                out.append(LINE)
                i += 3
            elif HEX.match(text, i):
                out.append(int(text[i + 1:i + 5], 16))
                i += 6
            else:
                if text[i] not in self.enc:
                    raise ValueError(f"no glyph for {text[i]!r} at {i} in {text!r}")
                out.append(self.enc[text[i]])
                i += 1
        return out


def words(data, off, n):
    return list(struct.unpack_from("<%dH" % n, data, off))


def pack(ws):
    return struct.pack("<%dH" % len(ws), *ws)


# ---------------------------------------------------------------- sc files

def choice_block(s, t):
    """The choice block at bytecode offset t: [(text_start, text_end, target_label)], or None if t is not one."""
    out, q = [], t
    while True:
        a = q
        while s.word(q) < 0xFEFF:
            q += 2
        if s.word(q) != TEXT:
            return None
        if q == a:
            return out or None
        if s.word(q + 2) != 0 or s.word(q + 4) >= len(s.labels):
            return None
        out.append((a, q, s.word(q + 4)))
        q += 6


def sc_strings(data):
    """Every text run of one sc file, in file order of kind:
    ('msg', index, start, end, msgno, speaker, terminator) and ('choice', record, option, start, end, label).
    start/end are bytecode offsets (relative to 0x8000) of the first text word and of the word after the last."""
    s = Script(data)
    msgs = []
    for i, pc in enumerate(s.msgs):
        if s.word(pc) != MSG or s.word(pc + 6) != TEXT:
            raise ValueError(f"message {i} at {pc:#x} is not FFF0 a b FFFF")
        q = a = pc + 8
        while s.word(q) not in (WAIT, NOWAIT):
            if s.word(q) >= 0xFEFF and s.word(q) != LINE:
                raise ValueError(f"message {i}: op {s.word(q):04X} inside text at {q:#x}")
            q += 2
        msgs.append(("msg", i, a, q, s.word(pc + 2), s.word(pc + 4), s.word(q)))
    blocks = {}
    for t in s.labels:
        if t < s.end and s.word(t) < 0xFEFF and t not in blocks:
            b = choice_block(s, t)
            if b is None:
                raise ValueError(f"label -> {t:#x} starts with a glyph but is no choice block")
            blocks[t] = b
    choices = []
    for ri, r in enumerate(s.recs):
        b = blocks.get(r[1])
        if b is None or [x[0] for x in b] != [x for x in r[1:4] if x]:
            raise ValueError(f"record {ri} {r[:4]} does not match the choice block at its label")
        for oi, (a, e, lab) in enumerate(b):
            choices.append(("choice", ri, oi, a, e, lab))
    if sum(len(b) for b in blocks.values()) != len(choices):
        raise ValueError("a choice block has no record")
    return s, msgs, choices


def sc_coverage(data):
    """Glyph words (< 0xFEFF, FFFE) the walk meets outside every extracted run, choice-block framing and the trailing
    zero padding: must be empty."""
    s, msgs, choices = sc_strings(data)
    covered = set()
    for m in msgs:
        covered.update(range(m[2], m[3], 2))
    for c in choices:
        covered.update(range(c[3], c[4] + 6, 2))  # text, FFFF 0000 label
    last = max(pc for pc, _ in s.walk() if s.word(pc) != 0 and pc < s.end - 16)
    return [pc for pc, _ in s.walk()
            if pc <= last and (s.word(pc) < 0xFEFF or s.word(pc) == LINE) and pc not in covered]


# ---------------------------------------------------------------- EBOOT (decrypted dump, work/re/eboot/EBOOT.ELF)

SEG0 = 0xC0  # segment 0 file offset (vaddr 0): file = vaddr + 0xC0
# Pointer tables of FFFF-terminated glyph strings: (name, table vaddr, entries, what). Found by xref of each string
# (disasm.py xref): every string has exactly one pointer, in these tables.
GLYPH_TABLES = [
    ("save", 0x140028, 13, "save/load screen labels"),
    ("card", 0x140110, 81, "card titles (13 empty slots)"),
]
# NUL-terminated UTF-8 strings (file offsets) shown through the system dialogs (sceUtility) and save data params.
UTF8 = [0x128858, 0x128DC8, 0x128DF0, 0x128E08, 0x128E48, 0x128F18, 0x128F80, 0x1290B0, 0x1290D8, 0x1290F0,
        0x1291B4, 0x129288, 0x129358, 0x1293B4, 0x1293E8, 0x12941C, 0x129450, 0x129480, 0x1294E0, 0x129540,
        0x129588]


def eboot_glyph_strings(elf):
    """-> [(table, index, ptr_file_off, str_file_off, n_words)]; the string runs to (excluding) its FFFF."""
    out = []
    for name, tab, n, _ in GLYPH_TABLES:
        for i in range(n):
            p = tab + 4 * i + SEG0
            v = struct.unpack_from("<I", elf, p)[0]
            o = v + SEG0
            k = 0
            while struct.unpack_from("<H", elf, o + 2 * k)[0] != 0xFFFF:
                k += 1
            out.append((name, i, p, o, k))
    return out


def eboot_utf8_strings(elf):
    """-> [(file_off, text, room)]; room = bytes up to the next non-zero byte (the NUL included)."""
    out = []
    for o in UTF8:
        e = elf.index(b"\0", o)
        r = e
        while elf[r] == 0:
            r += 1
        out.append((o, elf[o:e].decode("utf-8"), r - o))
    return out
