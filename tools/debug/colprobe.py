"""colprobe.py: build an ISO whose pair font has probe cells, to measure where the game draws each lt.bin column.

    python -X utf8 tools/debug/colprobe.py [--out build/qa/colprobe.iso] [--text "LINE1[n]LINE2[n]LINE3"]
    python -X utf8 tools/debug/warp.py --script 0:0 --keys "10 circle;300 -;10 circle;300 -;10 circle;300 -" \
        --shot-every 150 --iso build/qa/colprobe.iso --out work/qa/colprobe --no-state     # frame _005 has the box

Pair ('#', k), k a base-18 digit (0-9, a-h), is one vertical line at cell column k (rows 2-8 value 15, 9-15 value
8), nothing else. Every other pair is the normal font. The text replaces 0000:m00001 (the first prologue line).
Findings so far: docs/re/font.md §Column mapping.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import enfont  # noqa: E402

DIGITS = "0123456789abcdefgh"
DEFAULT = ("".join(f"#{DIGITS[k]}" for k in range(0, 9)) + "ab[n]"
           + "".join(f"#{DIGITS[k]}" for k in range(9, 18)) + "ab[n]#3 w#b me#0 w#h A")
_cell = enfont.Font.cell


def probe_cell(self, a, b):
    if a == "#" and b in DIGITS:
        px = [[0] * 18 for _ in range(18)]
        for y in range(2, 16):
            px[y][DIGITS.index(b)] = 15 if y < 9 else 8
        return px
    return _cell(self, a, b)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "build" / "qa" / "colprobe.iso"))
    ap.add_argument("--text", default=DEFAULT)
    a = ap.parse_args()
    enfont.Font.cell = probe_cell
    import build
    sys.argv = ["build.py", "--out", a.out, "--qa", f"0000:m00001={a.text}"]
    return build.main()


if __name__ == "__main__":
    sys.exit(main())
