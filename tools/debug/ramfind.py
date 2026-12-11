"""ramfind.py: find a byte pattern (or a Japanese string in game encoding) in PSP RAM after a route.

    python -X utf8 tools/debug/ramfind.py STATE PATTERN [--keys "10 start;120 -"] [--iso ISO] [--out work/qa/ramfind]

PATTERN: hex bytes, or text prefixed with "jp:" (encoded with tbl/jp.tbl). Prints every hit as an absolute
address and as module-relative (address - module base, the vaddr used in docs/re/*.md), then OUT/final.png.
Used to find where the save-slot label is copied from (phase 5: docs/re/font.md §Save labels).
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
from pspdbg import Dbg  # noqa: E402
import warp  # noqa: E402

RAM = (0x08800000, 0x0A000000)
CHUNK = 0x10000


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('state'); ap.add_argument('pattern')
    ap.add_argument('--keys', default='60 -'); ap.add_argument('--out', default='work/qa/ramfind')
    ap.add_argument('--iso', default=warp.ISO)
    a = ap.parse_args()
    if a.pattern.startswith('jp:'):
        from tbl import Table
        pat = Table.load('tbl/jp.tbl').encode(a.pattern[3:])
    else:
        pat = bytes.fromhex(a.pattern)
    print('pattern', pat.hex())
    os.makedirs(a.out, exist_ok=True)
    d = Dbg(a.iso, os.path.join(a.out, '_run'), state=os.path.abspath(a.state))
    try:
        B = d.base
        for frames, k in warp.psp.parse_route(a.keys.replace(';', '\n')):
            d.r.press(k)
            d.wait(frames)
            d.r.press(set())
        d.shot(os.path.abspath(os.path.join(a.out, 'final.png')))
        prev = b''
        for addr in range(RAM[0], RAM[1], CHUNK):
            try:
                blk = d.read(addr, CHUNK)
            except Exception as e:  # unmapped or refused
                print(f'{addr:#x}: {e}'); prev = b''; continue
            buf = prev + blk
            base = addr - len(prev)
            i = buf.find(pat)
            while i >= 0:
                if i + len(pat) > len(prev):
                    print(f'hit {base + i:#x}  rel {base + i - B:#x}')
                i = buf.find(pat, i + 1)
            prev = blk[-(len(pat) - 1):] if len(pat) > 1 else b''
    finally:
        d.close()


if __name__ == '__main__':
    main()
