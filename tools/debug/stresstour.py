"""stresstour.py: the load list with the stress saves (phase 8 "stress saves"), English build | original, for visual QA.

    python -X utf8 tools/debug/stresstour.py [--iso build/seitokai2_en.iso] [--out work/qa/stressqa] [--only NAME]

For each tour below: `save.py shot SAVE ROUTE` on the English build and on the original ISO (one shot per key
press), then OUT/sheets/<name>_<n>.png = English | original of the picked shots, 1:1. Then:
qa_gate.py init OUT/manifest.tsv OUT/sheets --glob "*.png" --build ISO, and the review (OUT/prompt.md).
Saves (work/saves, tools/debug/save.py): stress_full = 100 slots, play time 99:59; e_chapters = stress_full with
slots 1-10 set to every load-list label (save.py set: chapter=0..6 in slots 1-7, state=0 / 2 / 3 in slots 8-10:
Prologue, Route 1-5, Epilogue, clear data, deck in progress, 妄想中). The CG album (cg_all), sound mode (snd_all) and the card deck have their own tours
(work/qa/albumqa, menuqa, gfxqa).
"""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from skill import SKILL  # noqa: E402
import warp  # noqa: E402  (sys.path has tools/debug: this file's folder)

LOAD = "2000 -;10 start;290 -;10 start;200 -;10 circle;240 -"      # title -> Continue -> load list
# name, save, route after LOAD, the shot numbers to sheet (save.py shot numbers each key press: 00, 02, ..)
TOURS = [
    ("full", "stress_full", ";".join(["10 rtrigger;60 -"] * 9) + ";10 down;60 -;10 down;60 -;10 right;60 -",
     ("06", "08", "24", "28")),
    ("chapters", "e_chapters", "10 down;60 -", ("06", "08")),
    # load slot 2 (Route 1, resumes sc 1), then START -> Save: the same list on the save screen's pink atlas
    ("chapters_save", "e_chapters", "10 right;30 -;10 circle;120 -;10 circle;900 -;10 circle;600 -;"
     "10 start;120 -;10 up;30 -;10 circle;240 -", ("10", "20")),
]


def shoot(save, route, iso, out):
    if os.path.isdir(out) and any(f.endswith(".png") for f in os.listdir(out)):
        return
    cmd = [sys.executable, "-X", "utf8", os.path.join(HERE, "save.py"), "shot", os.path.join(ROOT, "work", "saves", save),
           route, "--iso", iso, "--out", out]
    subprocess.run(cmd, check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--iso", default=os.path.join(ROOT, "build", "seitokai2_en.iso"))
    ap.add_argument("--out", default=os.path.join(ROOT, "work", "qa", "stressqa"))
    ap.add_argument("--only")
    a = ap.parse_args()
    sheets = os.path.join(a.out, "sheets")
    os.makedirs(sheets, exist_ok=True)
    for name, save, route, picks in TOURS:
        if a.only and name != a.only:
            continue
        en, jp = os.path.join(a.out, "en", name), os.path.join(a.out, "jp", name)
        shoot(save, LOAD + ";" + route, a.iso, en)
        shoot(save, LOAD + ";" + route, warp.ISO, jp)
        for p in picks:
            subprocess.run([sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "sheet.py"),
                            os.path.join(en, p + ".png"), "--compare", os.path.join(jp, p + ".png"), "--div", "1",
                            "--out", os.path.join(sheets, f"{name}_{p}.png")], check=True, stdout=subprocess.DEVNULL)
    print("sheets in", sheets)
    return 0


if __name__ == "__main__":
    sys.exit(main())
