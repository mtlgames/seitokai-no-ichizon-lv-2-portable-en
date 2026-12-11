"""markercheck.py: on a --marker build, find any message or choice the insertion left Japanese.

    python -X utf8 tools/markercheck.py [--built build/sc] [--orig work/cpk/sc]

The pair font reuses JP glyph numbers (enfont: allocated from 0x200), so a glyph scan (jp_left.py) of a built sc
file cannot tell English from Japanese. Instead: every message page and choice option of each built file must
differ from every original text run of that file, and every original message number must still be there.
Exit 1 on any leftover.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import sctext  # noqa: E402


def runs(data):
    s, msgs, choices = sctext.sc_strings(data)
    out = []
    for _, i, a, e, msgno, spk, term in msgs:
        out.append(("m", msgno, tuple(sctext.words(data, 0x8000 + a, (e - a) // 2))))
    for _, ri, oi, a, e, lab in choices:
        out.append(("c", (ri, oi), tuple(sctext.words(data, 0x8000 + a, (e - a) // 2))))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--built", default=str(ROOT / "build" / "sc"))
    ap.add_argument("--orig", default=str(ROOT / "work" / "cpk" / "sc"))
    a = ap.parse_args()
    bad = 0
    total = 0
    for f in sorted(Path(a.orig).glob("*.bin")):
        o = runs(f.read_bytes())
        b = runs((Path(a.built) / f.name).read_bytes())
        jp = {w for _, _, w in o if len(w) > 1}
        left = [(k, n) for k, n, w in b if w in jp]
        miss = {n for k, n, _ in o if k == "m"} - {n for k, n, _ in b if k == "m"}
        total += len(b)
        for k, n in left[:5]:
            print(f"{f.stem}: {k} {n} still Japanese")
        if miss:
            print(f"{f.stem}: {len(miss)} message numbers missing, e.g. {sorted(miss)[:5]}")
        bad += len(left) + len(miss)
    print(f"{total} built runs, {bad} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
