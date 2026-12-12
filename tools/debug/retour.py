"""retour.py: re-run every visual-QA tour on a new build and diff its raw shots against the reviewed ones.

    python -X utf8 tools/debug/retour.py [TOUR ..] [--iso build/seitokai2_en.iso] [--out work/qa/retour/run]
    python -X utf8 tools/debug/retour.py --list

A build change makes every manifest stale (qa_gate.py). Each tour here re-shoots the exact frames its manifest's
sheets were made from and compares them, pixel for pixel, with the copies kept beside the manifest
(work/qa/<manifest>/src/, or the manifest's own sheets where the tour writes them). For each manifest it prints
SAME (every shot identical: `touch` its sheets, then `qa_gate.py init MANIFEST SHEETS --build ISO` keeps the
verdicts) or CHANGED with the shots that differ (rebuild those sheets from OUT and review them again). Exit 0 only
if every tour ran and every shot is the same. Recipes (routes, waits, frames) are the ones in docs/status.md
session 47; keep them in step when a sheet is remade.
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from shotdiff import compare  # noqa: E402
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
Q = os.path.join(ROOT, "work", "qa")
# title -> Extras with a save on the card (2 downs, not 3) -> CG Album / Sound Mode
EXTRAS = "2000 -;10 start;290 -;10 start;200 -;10 down;20 -;10 down;30 -;10 circle;240 -"
SOUND = EXTRAS + ";10 down;30 -;10 circle;240 -" + ";10 down;30 -" * 16      # save snd_all2; shots 14 / 26 / 42
ALBUM = EXTRAS + ";10 circle;240 -" + ";10 down;20 -" * 13                   # save cg_all; shot 34 = union 0250 thumb
COMBO_KEYS = ("10 triangle;120 -;shot;10 up;40 -;shot;10 up;40 -;shot;10 down;40 -;shot;10 down;40 -;shot;10 down;"
              "40 -;shot;10 down;40 -;shot")                                 # keys_00 / 01 / 02 / 06 kept


def warp(out, iso, *scenes, every=0, extra=None):
    cmd = PY + [os.path.join(HERE, "warp.py"), *scenes, "--iso", iso, "--out", out, "--no-state"]
    if every:
        cmd += ["--shot-every", str(every)]
    if extra:
        cmd += ["--scenes", extra]
    return cmd


def tours(iso, out):
    """name -> (manifest, [commands], [(new shot, reference shot)] or (new dir, reference dir))."""
    o = lambda *p: os.path.join(out, *p)  # noqa: E731
    src = lambda m, *p: os.path.join(Q, m, "src", *p)  # noqa: E731
    menu = ["title_menu", "extras", "options", "options_voice", "extras_cg", "extras_deck"]
    t = {
        "menu": ("menuqa", [warp(o("menu"), iso, *menu)],
                 [(o("menu", f"{n}.png"), src("menuqa", f"{n}.png")) for n in menu]),
        "sound": ("menuqa", [PY + [os.path.join(HERE, "save.py"), "shot", os.path.join(ROOT, "work", "saves", "snd_all2"),
                                   SOUND, "--iso", iso, "--out", o("sound")]],
                  [(o("sound", f"{n}.png"), src("menuqa", f"snd_{n}.png")) for n in ("14", "26", "42")]),
        "album": ("albumqa", [PY + [os.path.join(HERE, "save.py"), "shot", os.path.join(ROOT, "work", "saves", "cg_all"),
                                    ALBUM, "--iso", iso, "--out", o("album")]],
                  [(o("album", "34.png"), src("albumqa", "album_34.png"))]),
        "cards": ("gfxqa", [PY + [os.path.join(HERE, "cardtour.py"), "--iso", iso, "--out", o("cards")]],
                  (o("cards"), src("gfxqa", "cardtour"))),
        "combolist": ("gfxqa", [PY + [os.path.join(HERE, "cardtour.py"), "--iso", iso, "--routes", str(r), "--out",
                                      o("combolist", f"r{r}"), "--keys", COMBO_KEYS] for r in range(1, 6)],
                      [(o("combolist", f"r{r}", os.path.basename(p)), p)
                       for r in range(1, 6) for p in sorted(glob.glob(src("gfxqa", "combolist", f"r{r}", "*.png")))]),
        "dialogs": ("gfxqa", [warp(o("dialogs"), iso, "load_empty", "install_dlg", "dlg_save", "dlg_overwrite",
                                   "dlg_title", every=10, extra=os.path.join(HERE, "dialog_scenes.tsv"))],
                    [(o("dialogs", os.path.basename(p)), p) for p in sorted(glob.glob(src("gfxqa", "dialogs", "*.png")))]),
        "combos": ("minigameqa", [PY + [os.path.join(HERE, "combotour.py"), "--iso", iso, "--out", o("combos")]],
                   (o("combos"), src("minigameqa", "combotour"))),
        "eye": ("minigameqa", [warp(o("eye"), iso, "eye_choice", every=60)], (o("eye"), src("minigameqa", "eye"))),
        "ride": ("rideqa", [warp(o("ride"), iso, "rideL", "rideR", every=10,
                                 extra=os.path.join(HERE, "ride_scenes.tsv"))], (o("ride"), src("rideqa"))),
        "notice": ("noticeqa2", [PY + [os.path.join(SKILL, "scripts", "emu.py"), iso, "--out", o("notice"),
                                       "--frames", "800", "--shots", "120,780"]], (o("notice"), src("noticeqa2"))),
        "cg": ("cgqa", [warp(o("cg"), iso, "cg_banner1", "cg_banner2", "cg_paper")], (o("cg"), src("cgqa"))),
        "routecards": ("rcqa", [warp(o("routecards"), iso, *(f"route_card{i}" for i in range(1, 6)))],
                       (o("routecards"), src("rcqa"))),
        "stress": ("stressqa", [PY + [os.path.join(HERE, "stresstour.py"), "--iso", iso, "--out", o("stress")]],
                   (o("stress", "sheets"), os.path.join(Q, "stressqa", "sheets"))),
        "captions": ("capqa", [PY + [os.path.join(HERE, "captour.py"), "--iso", iso, "--out", o("captions")]],
                     (o("captions", "sheets"), os.path.join(Q, "capqa", "sheets"))),
        "opening": ("opqa2", [PY + [os.path.join(HERE, "optour.py"), "--iso", iso, "--out", o("opening")]],
                    (o("opening", "sheets"), os.path.join(Q, "opqa2", "sheets"))),
        "credits": ("edcred", [PY + [os.path.join(HERE, "edtour.py"), "--iso", iso, "--out", o("credits")]],
                    (o("credits", "sheets"), os.path.join(Q, "edcred", "sheets"))),
    }
    return t


def diff(pairs):
    """[(reference, same|DIFF|missing, note)]: PAIRS is (new dir, reference dir) or [(new shot, reference shot)]."""
    if isinstance(pairs, tuple):
        new, ref = pairs
        return [(os.path.join(ref, n), s, why) for n, s, why in compare(Path(ref), Path(new))]
    rows = []
    for new, ref in pairs:
        if not os.path.exists(new):
            rows.append((ref, "missing", ""))
            continue
        a, b = Image.open(ref).convert("RGB"), Image.open(new).convert("RGB")
        box = ImageChops.difference(a, b).getbbox() if a.size == b.size else (0, 0) + b.size
        rows.append((ref, "same" if box is None else "DIFF", "" if box is None else f"bbox {box}"))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tour", nargs="*")
    ap.add_argument("--iso", default=os.path.join(ROOT, "build", "seitokai2_en.iso"))
    ap.add_argument("--out", default=os.path.join(Q, "retour", "run"))
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    t = tours(a.iso, a.out)
    if a.list:
        for k, (m, _, _) in t.items():
            print(f"{k}\t{m}")
        return 0
    names = a.tour or list(t)
    bad = 0
    for k in names:
        m, cmds, pairs = t[k]
        shutil.rmtree(os.path.join(a.out, k), ignore_errors=True)
        log = os.path.join(a.out, f"{k}.log")
        os.makedirs(a.out, exist_ok=True)
        with open(log, "w", encoding="utf-8") as f:
            rc = max(subprocess.run(c, stdout=f, stderr=subprocess.STDOUT).returncode for c in cmds)
        rows = diff(pairs)
        changed = [r for r in rows if r[1] != "same"]
        state = "FAILED (see log)" if rc else ("CHANGED" if changed or not rows else "SAME")
        print(f"{k:10} {m:11} {state}: {len(rows) - len(changed)}/{len(rows)} shots same  ({log})")
        for r in changed:
            print("   ", "\t".join(map(str, r)))
        bad += bool(rc or changed or not rows)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
