"""cardpoke.py: show card titles on the card screen without owning cards (phase 5 box measuring, phase 8 QA).

    python -X utf8 tools/debug/cardpoke.py [--state work/states/card_screen.ppst] [--iso ISO] [--ids 0,1,2..]
                                          [--keys "10 triangle;200 -"] [--out work/qa/cardpoke]

Loads the card-screen state, dumps the deck table (EBOOT 0x1804C8: u16 card id per {deck*0x280 + slot*8}; ids
< 0x6B have a title in the EBOOT table 0x140110, others show card.80), writes IDS into the current deck's slots,
runs KEYS and shoots OUT/NN.png after each wait step.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pspdbg import Dbg  # noqa: E402
import warp  # noqa: E402

DECK = 0x1804C8        # u16 card id at + deck*0x280 + slot*8
CUR = 0x18C6F0         # lui 0x19; addiu -0x3910: +0x34 u8 deck, +0x32 u16 slot


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--state', default='work/states/card_screen.ppst')
    ap.add_argument('--iso', default=warp.ISO)
    ap.add_argument('--ids', default='')
    ap.add_argument('--keys', default='10 triangle;200 -')
    ap.add_argument('--out', default='work/qa/cardpoke')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    d = Dbg(os.path.abspath(a.iso), os.path.join(a.out, '_run'), state=os.path.abspath(a.state))
    try:
        B = d.base + warp.DATA       # both statics are in the data segment (docs/re/script.md §Runtime addresses)
        deck = d.u8(B + CUR + 0x34)
        row = B + DECK + deck * 0x280
        print(f'deck {deck} slot {d.u16(B + CUR + 0x32)}; ids', [hex(d.u16(row + i * 8)) for i in range(16)])
        print('deck table:', d.read(row, 0x80).hex(' '))
        print('cursor block:', d.read(B + CUR, 0x40).hex(' '))
        for i, x in enumerate(int(v, 0) for v in a.ids.split(',') if v):
            d.w16(row + i * 8, x)
        for i, (frames, k) in enumerate(warp.psp.parse_route(a.keys.replace(';', '\n'))):
            d.r.press(k); d.wait(frames); d.r.press(set())
            if not k:
                d.shot(os.path.abspath(os.path.join(a.out, f'{i:02d}.png')))
    finally:
        d.close()


if __name__ == '__main__':
    main()
