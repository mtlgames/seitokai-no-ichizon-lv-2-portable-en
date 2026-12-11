"""Disassemble one sc file: one line per instruction (label marks, op words, text decoded with tbl/jp.tbl).

    python -X utf8 tools/debug/scdis.py work/cpk/sc/0001.bin [--from PC] [--to PC] [--ops FF7F,FFEF] [--labels]
--ops: print only those ops (hex, comma-separated). --labels: print only the label table (index -> pc).
"""
import argparse, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from scvm import Script  # noqa: E402


def load_tbl():
    t = {}
    for ln in open(os.path.join(HERE, '..', '..', 'tbl', 'jp.tbl'), encoding='utf-8'):
        ln = ln.rstrip('\n')
        if '=' in ln and not ln.startswith('#'):
            k, _, v = ln.partition('=')
            if len(k) == 4:   # keys are the little-endian bytes of the glyph word
                try: t[struct.unpack('<H', bytes.fromhex(k))[0]] = v
                except ValueError: pass
    return t


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('file'); ap.add_argument('--from', dest='lo', type=lambda x: int(x, 0), default=0)
    ap.add_argument('--to', dest='hi', type=lambda x: int(x, 0), default=1 << 30)
    ap.add_argument('--ops', default=''); ap.add_argument('--labels', action='store_true')
    a = ap.parse_args(argv)
    s = Script(open(a.file, 'rb').read())
    if a.labels:
        for i, t in enumerate(s.labels): print(f'L{i} {t:#x}')
        return
    ops = {int(x, 16) for x in a.ops.split(',') if x}
    lab = {}
    for i, t in enumerate(s.labels): lab.setdefault(t, []).append(i)
    tbl = load_tbl(); text = []; tpc = None
    for pc, n in s.walk():
        if not (a.lo <= pc < a.hi): continue
        w = s.word(pc)
        if w < 0xFEFF:
            if tpc is None: tpc = pc
            text.append(tbl.get(w, '{%04X}' % w)); continue
        if text and not ops:
            print(f'{tpc:#07x}   "{"".join(text)}"')
        text = []; tpc = None
        if ops and w not in ops: continue
        words = struct.unpack_from('<%dH' % (n // 2), s.d, 0x8000 + pc)
        mark = ' '.join(f'L{i}' for i in lab.get(pc, []))
        print(f'{pc:#07x} {mark:>6} ' + ' '.join(f'{x:04X}' for x in words))


if __name__ == '__main__':
    main()
