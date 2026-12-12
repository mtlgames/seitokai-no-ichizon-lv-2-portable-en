"""shotdiff.py: compare two shot directories PNG by PNG (same file names), for re-tours.

    python -X utf8 tools/debug/shotdiff.py OLD_DIR NEW_DIR [--glob "*.png"]

A stale visual-QA manifest (qa_gate.py: the build changed since the sheets were made) can keep its verdicts only
if the screens it shows are unchanged on the new build. Re-run the tour that made the raw shots into NEW_DIR, then
this: every shot in OLD_DIR that is pixel-identical in NEW_DIR is "same"; any other is "DIFF" (bounding box of the
change) or "missing". Exit 0 only if every old shot is the same, so `qa_gate.py init --build` is fair; otherwise
rebuild the sheets from NEW_DIR and review the changed ones again.
"""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageChops


def compare(old: Path, new: Path, pattern: str = "*.png"):
    rows = []
    for a in sorted(old.glob(pattern)):
        b = new / a.name
        if not b.exists():
            rows.append((a.name, "missing", ""))
            continue
        ia, ib = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
        if ia.size != ib.size:
            rows.append((a.name, "DIFF", f"size {ia.size} -> {ib.size}"))
            continue
        box = ImageChops.difference(ia, ib).getbbox()
        rows.append((a.name, "same" if box is None else "DIFF", "" if box is None else f"bbox {box}"))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("old", type=Path)
    ap.add_argument("new", type=Path)
    ap.add_argument("--glob", default="*.png")
    args = ap.parse_args()
    rows = compare(args.old, args.new, args.glob)
    if not rows:
        print(f"no {args.glob} in {args.old}")
        return 1
    bad = [r for r in rows if r[1] != "same"]
    for r in bad:
        print("\t".join(r))
    print(f"{len(rows)} shots: {len(rows) - len(bad)} same, {len(bad)} changed or missing")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
