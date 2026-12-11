"""bphit.py: which screens run a piece of EBOOT code. From a savestate, press keys and report breakpoint hits.

    python -X utf8 tools/debug/bphit.py STATE ADDR[,ADDR..] [--keys "10 start;120 -;..."] [--out work/qa/bphit]

STATE: a work/states/*.ppst (tools/debug/warp.py writes one per scene). ADDR: EBOOT vaddrs (module-relative, as
in docs/re/*.md). After each key step the run continues to a breakpoint or the step's frames; every hit prints
frame, address, ra and a0-a3 (no shot while stopped: PPSSPP refuses), then OUT/final.png. Used to find where the EBOOT save labels
and card titles are drawn (phase 5).
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pspdbg import Dbg  # noqa: E402
import warp  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('state'); ap.add_argument('addrs')
    ap.add_argument('--keys', default='60 -'); ap.add_argument('--out', default='work/qa/bphit')
    ap.add_argument('--iso', default=warp.ISO)
    ap.add_argument('--read', type=lambda s: int(s, 0), default=0,
                    help='N: ADDRs are data; break on any read of the N bytes there (memory breakpoint) instead')
    ap.add_argument('--save', help='STATE is "-": cold boot with this save folder (save.py plain saves) instead')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.save:
        import save
        d, _ = save.plain_dbg(a.out, a.save, os.path.abspath(a.iso))
    else:
        d = Dbg(a.iso, os.path.join(a.out, '_run'), state=os.path.abspath(a.state))
    hits = 0
    try:
        B = d.base
        addrs = [int(x, 0) for x in a.addrs.split(',')]
        for x in addrs:
            if a.read:
                d.wbp(B + x, a.read, read=True, write=False)
            else:
                d.bp(B + x)
        for frames, k in warp.psp.parse_route(a.keys.replace(';', '\n')):
            d.r.press(k)
            end = d.frame() + frames
            while d.frame() < end:
                s = d.run_until_bp(end - d.frame())
                if s is None:
                    break
                r = d.regs()
                print(f"frame {d.frame()} hit {d.pc() - B:#x} ra {r['ra'] - B:#x} "
                      f"a0 {r['a0']:#x} a1 {r['a1']:#x} a2 {r['a2']:#x} a3 {r['a3']:#x} keys {k or '-'}")
                hits += 1
                if hits >= 40:
                    return
            d.r.press(set())
        d.shot(os.path.abspath(os.path.join(a.out, 'final.png')))
    finally:
        d.close()
        print(f"{hits} hits")


if __name__ == '__main__':
    main()
