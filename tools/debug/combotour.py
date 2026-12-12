"""combotour.py: every card-combo reveal (union 1231 banner) from a cold boot, one shot per combo.

    python -X utf8 tools/debug/combotour.py [--iso build/seitokai2_en.iso] [--out work/qa/combotour] [--combos 0-24]

Title -> Extras -> Card Deck, all 75 cards owned and all combos seen (cardtour.own_all), the deck page set to the
combo's route (cardtour.PAGE_S), then the combo's three cards held (G, N, E: the EBOOT combo table at 0x12B3F0,
u16 x 4 per combo: card ids G, N, E, then the event), the "OK?" prompt confirmed: CHECKING... -> CHECK OK!! -> the
combo's title and reading on a stripe -> its daydream (sc 7-31). Shots OUT/c<NN>_check.png (CHECK OK!!) and
OUT/c<NN>.png (the title banner). The deck cursor starts on G column 4 and wraps.
"""
import argparse, os, shutil, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
import cardtour  # noqa: E402
import warp  # noqa: E402
from pspdbg import Dbg, ROOT  # noqa: E402

EBOOT = os.path.join(ROOT, 'work', 're', 'eboot', 'EBOOT.ELF')   # decrypted dump: code at file offset 0xC0
COMBO_TABLE = 0x12B3F0
EXTRAS_DECK = ('2000 -;10 start;290 -;10 start;200 -;10 down;20 -;10 down;20 -;10 down;30 -;10 circle;240 -;'
               '10 down;20 -;10 down;30 -;10 circle;240 -')


def combos():
    """[(g, n, e)] card ids of the 25 combos, route r's at 5 (r - 1) .. +4."""
    d = open(EBOOT, 'rb').read()[0xC0:]
    return [struct.unpack_from('<3H', d, COMBO_TABLE + 8 * i) for i in range(25)]


def moves(cur, want):
    """Key steps from column cur to want (5 columns, wrapping): the shorter way."""
    r, l = (want - cur) % 5, (cur - want) % 5
    return ['10 right;40 -'] * r if r <= l else ['10 left;40 -'] * l


def hold_keys(cards, route):
    base = 15 * (route - 1)
    cols = [cards[0] - base, cards[1] - base - 5, cards[2] - base - 10]
    assert all(0 <= c < 5 for c in cols), (cards, route)
    steps, cur = [], 4
    for row, c in enumerate(cols):
        if row:
            steps.append('10 down;40 -')
        steps += moves(cur, c) + ['10 circle;60 -']
        cur = c
    return ';'.join(steps)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--iso', default=os.path.join(ROOT, 'build', 'seitokai2_en.iso'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'work', 'qa', 'combotour'))
    ap.add_argument('--combos', default='0-24', help='e.g. 0-24 or 7')
    a = ap.parse_args(argv)
    lo, _, hi = a.combos.partition('-')
    table = combos()
    os.makedirs(a.out, exist_ok=True)
    for i in range(int(lo), int(hi or lo) + 1):
        route = i // 5 + 1
        d = Dbg(a.iso, os.path.join(a.out, '_run'))
        try:
            warp.run_keys(d, EXTRAS_DECK)
            cardtour.own_all(d)
            d.w8(d.base + warp.DATA + cardtour.PAGE_S, route - 1)
            warp.run_keys(d, '10 right;40 -;10 left;60 -')
            warp.run_keys(d, hold_keys(table[i], route) + ';90 -;10 circle;290 -')   # hold x3, the prompt: yes
            d.shot(os.path.abspath(os.path.join(a.out, f'c{i:02d}_check.png')))
            warp.run_keys(d, '130 -')
            d.shot(os.path.abspath(os.path.join(a.out, f'c{i:02d}.png')))
            print(f'combo {i:2d} route {route} cards {table[i]}')
        finally:
            d.close()
            shutil.rmtree(os.path.join(a.out, '_run'), ignore_errors=True)
    print(f'shots in {a.out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
