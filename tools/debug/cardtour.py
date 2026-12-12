"""cardtour.py: every collectible card in the card screen's CARD DETAILS panel, from a cold boot.

    python -X utf8 tools/debug/cardtour.py [--iso build/seitokai2_en.iso] [--out work/qa/cardtour] [--routes 1-5]

Warps to the route-end card screen (scene card_screen), marks all 75 cards owned (warp.CARD_OWNED_S: the screen
re-reads the flags on entry, so they are set once it is up), then walks the 3 x 5 grid in a snake and shoots the
screen per card: OUT/r<route>_<row><col>.png (row 0 G, 1 N, 2 E). Only route 1 works yet (see ROUTE note).
Card id = 15 * (route - 1) + 5 * row + col = pr 21 + id (tools/cards.py).
"""
import argparse, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
import warp  # noqa: E402
from pspdbg import Dbg, ROOT  # noqa: E402


def own_all(d):
    for c in range(warp.N_CARDS):
        d.w8(d.base + warp.DATA + warp.CARD_OWNED_S + c, 1)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--iso', default=os.path.join(ROOT, 'build', 'seitokai2_en.iso'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'work', 'qa', 'cardtour'))
    ap.add_argument('--routes', default='1-5', help='e.g. 1-5 or 3')
    a = ap.parse_args(argv)
    lo, _, hi = a.routes.partition('-')
    routes = range(int(lo), int(hi or lo) + 1)
    warp.SC_DIR = warp.BUILT_SC if os.path.abspath(a.iso) != os.path.abspath(warp.ISO) else warp.ORIG_SC
    os.makedirs(a.out, exist_ok=True)
    for r in routes:
        d = Dbg(a.iso, os.path.join(a.out, '_run'))
        try:
            ctx = warp.boot_script(d, 1)
            d.w32(ctx + 4, d.u32(ctx) + warp.map_pc(1, 0x3df18))
            warp.run_keys(d, '10 circle;400 -')
            own_all(d)
            warp.run_keys(d, '10 right;40 -;10 left;60 -')
            tour(d, r, a.out)
        finally:
            d.close()
            shutil.rmtree(os.path.join(a.out, '_run'), ignore_errors=True)
    print(f'shots in {a.out}')
    return 0


# The route a warped card screen shows is not mapped: VM ctx +0x1486 (the FFEF operand) and screen state
# 0x18CD30 +0xB2 don't change it (+0xB0 is the screen's state machine); only route 1 can be toured so far.


def tour(d, r, out):
    """Snake through the 3 x 5 grid from the top-left card, one shot per card."""
    for row in range(3):
        cols = range(5) if row % 2 == 0 else range(4, -1, -1)
        for i, col in enumerate(cols):
            if i:
                warp.run_keys(d, '10 %s;40 -' % ('right' if row % 2 == 0 else 'left'))
            d.shot(os.path.abspath(os.path.join(out, f'r{r}_{row}{col}.png')))
        if row < 2:
            warp.run_keys(d, '10 down;40 -')


if __name__ == '__main__':
    sys.exit(main())
