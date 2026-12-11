"""sclayout.py: rebuild one sc file with new text (insertion; docs/re/script.md).

relayout(data, msgs, choices) -> sealed file bytes
    msgs:    {message index: [u16 words]}  replaces the words between a message's `FFF0 no spk FFFF` header and its
             FFFB/FFFD terminator (the words may themselves hold FFFE line breaks and `FFFB FFF0 no spk FFFF` page
             breaks: the message table points at the first FFF0 only)
    choices: {(record, option): [u16 words]}  replaces one choice option's text (before its `FFFF 0000 label`)

Jumps are label indices, so only three tables hold bytecode offsets: the label table (0x8000), the message table
(0x90) and the choice records. Each offset x moves by the growth of every replaced span that ends at or before x;
an offset strictly inside a replaced span is an error. The file is re-padded to a 0x1000 multiple with at least
16 bytes for the checksum trailer (the original rule: every file is align(last nonzero byte + 16, 0x1000)) and
resealed (tools/datasum.py). No edits -> the original bytes (tests/test_insert.py)."""
import bisect
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import datasum  # noqa: E402
import sctext  # noqa: E402
from scvm import BASE  # noqa: E402


def code_end(data):
    """Bytecode end (file offset, even): the last nonzero byte before the trailer, rounded up to a word."""
    n = len(data[:-16].rstrip(b"\0"))
    return n + (n & 1)


def relayout(data, msgs=None, choices=None):
    msgs, choices = msgs or {}, choices or {}
    s, mruns, cruns = sctext.sc_strings(data)
    spans = []  # (start, end, new words), bytecode offsets relative to BASE
    for _, i, a, e, *_ in mruns:
        if i in msgs:
            spans.append((a, e, msgs.pop(i)))
    for _, ri, oi, a, e, _ in cruns:
        if (ri, oi) in choices:
            spans.append((a, e, choices.pop((ri, oi))))
    if msgs or choices:
        raise KeyError(f"no such message/choice: {sorted(msgs)[:5]} {sorted(choices)[:5]}")
    spans.sort()
    ends, cum, delta = [], [], 0
    out = bytearray(data[:BASE + s.code_start])
    pos = s.code_start
    end = code_end(data) - BASE
    for a, e, ws in spans:
        out += data[BASE + pos:BASE + a]
        for w in ws:
            if not 0 <= w <= 0xFFFF:
                raise ValueError(f"word {w!r} out of range")
        out += sctext.pack(ws)
        pos = e
        delta += 2 * len(ws) - (e - a)
        ends.append(e)
        cum.append(delta)
    out += data[BASE + pos:BASE + end]

    def move(x):
        k = bisect.bisect_right(ends, x)
        if k < len(spans) and spans[k][0] < x < spans[k][1]:
            raise ValueError(f"offset {x:#x} points inside a replaced span")
        return x + (cum[k - 1] if k else 0)

    for i, t in enumerate(s.labels):
        struct.pack_into("<I", out, BASE + 4 * i, move(t))
    for i, t in enumerate(s.msgs):
        struct.pack_into("<I", out, 0x80 + s.tab_rel + 4 * i, move(t))
    for i, r in enumerate(s.recs):
        if s.labels[r[0]] != r[1]:
            raise ValueError(f"record {i}: off {r[1]:#x} != label {r[0]}")
        new = [r[0]] + [move(x) if x else 0 for x in r[1:4]] + list(r[4:])
        struct.pack_into("<8I", out, 0x80 + s.rec_rel + 32 * i, *new)
    size = (len(out) + 16 + 0xFFF) & ~0xFFF
    out += bytes(size - len(out))
    return datasum.seal(bytes(out))
