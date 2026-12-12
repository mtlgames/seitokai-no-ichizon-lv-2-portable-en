"""cardtour.py: every collectible card in the card screen's CARD DETAILS panel, from a cold boot.

    python -X utf8 tools/debug/cardtour.py [--iso build/seitokai2_en.iso] [--out work/qa/cardtour] [--routes 1-5]

Warps to the route-end card screen (scene card_screen), marks all 75 cards owned (warp.CARD_OWNED_S: the screen
re-reads the flags on entry, so they are set once it is up), then walks the 3 x 5 grid in a snake and shoots the
screen per card: OUT/r<route>_<row><col>.png (row 0 G, 1 N, 2 E). The route is poked (PAGE_S) once the screen
is up; all 25 card combos are marked seen (COMBO_SEEN_S), so Show List (TRIANGLE) shows every name.
Card id = 15 * (route - 1) + 5 * row + col = pr 21 + id (tools/cards.py).
"""
import argparse, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
import warp  # noqa: E402
from pspdbg import Dbg, ROOT  # noqa: E402


# Show List (TRIANGLE): 25 card-combo names (pr 15), in 5 pages of 5. Seen bits: u8[5] at card screen state
# 0x18CD30 + 0x114 + page, bit = row (draw loop EBOOT 0x5B590; unseen rows draw ?????? = pr 15 cell 25).
COMBO_SEEN_S = 0x18CE44
PAGE_S = 0x18CE4D            # state + 0x11D: the route shown (u8, 0-4): title, grid and list page


def own_all(d):
    for c in range(warp.N_CARDS):
        d.w8(d.base + warp.DATA + warp.CARD_OWNED_S + c, 1)
    for p in range(5):
        d.w8(d.base + warp.DATA + COMBO_SEEN_S + p, 0x1F)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--iso', default=os.path.join(ROOT, 'build', 'seitokai2_en.iso'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'work', 'qa', 'cardtour'))
    ap.add_argument('--routes', default='1-5', help='e.g. 1-5 or 3')
    ap.add_argument('--keys', help='instead of the tour: run these keys on the screen (cards owned), a shot after '
                    'each ";shot" step, e.g. "10 triangle;120 -;shot;10 down;40 -;shot" -> OUT/keys_NN.png')
    a = ap.parse_args(argv)
    if a.keys:
        routes = [int(a.routes[0])]
    else:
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
            d.w8(d.base + warp.DATA + PAGE_S, r - 1)
            warp.run_keys(d, '10 right;40 -;10 left;60 -')
            if a.keys:
                keys(d, a.keys, a.out)
            else:
                tour(d, r, a.out)
        finally:
            d.close()
            shutil.rmtree(os.path.join(a.out, '_run'), ignore_errors=True)
    print(f'shots in {a.out}')
    return 0


# The route a warped card screen shows: screen state 0x18CD30 + 0x11D (PAGE_S); VM ctx +0x1486 (the FFEF operand)
# and state +0xB2 don't change it (+0xB0 is the screen's state machine).


def keys(d, route, out):
    """Run a route string in parts split at 'shot' steps; a shot after each part (and at the end)."""
    for n, part in enumerate(route.split(';shot')):
        part = part.strip(';')
        if part:
            warp.run_keys(d, part)
        d.shot(os.path.abspath(os.path.join(out, f'keys_{n:02d}.png')))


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
