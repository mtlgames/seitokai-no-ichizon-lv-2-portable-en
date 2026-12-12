"""edtour.py: the staff-credits movie (ed.pmf) in a build, in game, as JP | in-game sheets for visual QA.

    python -X utf8 tools/debug/edtour.py [--iso build/seitokai2_en.iso] [--out work/qa/edcred] [--every 30]

Warps to the ending (warp.py scene `ending`) and shoots every EVERY game frames while the credits roll (OUT/game),
matches each shot to the movie frame it shows (least squares, 1/4 scale grey, against the build's own ed.pmf
decoded), then per credit card (tools/edmovie.py card_frames: cards 0-24, 25 = the copyright line) takes the shot
nearest the card's middle frame and writes rows of ORIGINAL movie frame | in-game shot, 2x, four cards a sheet:
OUT/sheets/credits_0.png .. credits_6.png (the ids of work/qa/edcred). Then:
qa_gate.py init OUT/manifest.tsv OUT/sheets --build ISO, and the review (prompt: OUT/prompt.md).
"""
import argparse
import os
import shutil
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build  # noqa: E402
import edmovie as em  # noqa: E402


def small(frames):
    """(N, 68, 120) float32 grey, for matching."""
    return np.stack([cv2.resize(cv2.cvtColor(f, cv2.COLOR_RGB2GRAY), (em.W // 4, em.H // 4),
                                interpolation=cv2.INTER_AREA) for f in frames]).astype(np.float32)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--iso", default=os.path.join(ROOT, "build", "seitokai2_en.iso"))
    ap.add_argument("--out", default=os.path.join(ROOT, "work", "qa", "edcred"))
    ap.add_argument("--every", type=int, default=30, help="game frames between shots (6 and 15 time out in warp.py)")
    ap.add_argument("--no-tour", action="store_true", help="reuse OUT/game")
    a = ap.parse_args()
    game = os.path.join(a.out, "game")
    if not a.no_tour:
        shutil.rmtree(game, ignore_errors=True)
        r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "warp.py"), "ending", "--iso", a.iso,
                            "--out", game, "--no-state", "--shot-every", str(a.every)])
        if r.returncode:
            return r.returncode
    en_small = small(em.decode(build.read_iso_file(a.iso, em.PATH)))
    jp = em.decode(em.read_orig())
    shots = sorted(f for f in os.listdir(game) if f.startswith("ending_"))
    seen = {}                       # movie frame -> (error, shot path)
    for f in shots:
        p = os.path.join(game, f)
        g = small([np.asarray(Image.open(p).convert("RGB"))])[0]
        err = np.abs(en_small - g).mean((1, 2))
        k = int(err.argmin())
        if err[k] < 6 and (k not in seen or err[k] < seen[k][0]):
            seen[k] = (float(err[k]), p)
    print(f"{len(shots)} shots, {len(seen)} matched to movie frames {min(seen)}-{max(seen)}")
    rows, miss = [], []
    for k in range(em.NCARDS + 1):
        fr = em.card_frames(k)
        mid = fr.start + len(fr) // 2
        inside = [m for m in seen if fr.start + 6 <= m < fr.stop - 6]
        if not inside:
            miss.append(k)
            continue
        m = min(inside, key=lambda j: abs(j - mid))
        g = np.asarray(Image.open(seen[m][1]).convert("RGB"))
        rows.append(np.hstack([jp[m], np.full((em.H, 8, 3), 255, np.uint8), g]))
        print(f"card {k}: movie frame {m} (card {fr.start}-{fr.stop - 1}), {os.path.basename(seen[m][1])}")
    if miss:
        print("cards with no shot inside:", miss)
        return 1
    out = os.path.join(a.out, "sheets")
    os.makedirs(out, exist_ok=True)
    for n in range(0, len(rows), 4):
        sep = np.full((8, rows[0].shape[1], 3), 255, np.uint8)
        parts = []
        for r in rows[n:n + 4]:
            parts += [r, sep]
        im = Image.fromarray(np.vstack(parts[:-1]))
        im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(os.path.join(out, f"credits_{n // 4}.png"))
    print(f"{(len(rows) + 3) // 4} sheets in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
