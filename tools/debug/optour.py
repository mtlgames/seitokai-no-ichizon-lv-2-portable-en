"""optour.py: the opening movie (op.pmf) in the English build, from a cold boot: in-game shots of the quote and
the whiteboard, each matched to its movie frame, and JP | in-game sheets for visual QA.

    python -X utf8 tools/debug/optour.py [--iso build/seitokai2_en.iso] [--out work/qa/opqa2]

Boots with no input (the attract loop plays the boot notices, logos, then op.pmf from about frame 840), shoots
every 2 frames over the opening's first ~130 movie frames, matches each shot to the English movie frame it shows
(least squares against tools/opmovie.py's frames), and writes OUT/sheets/op_N.png: rows of the ORIGINAL movie
frame | the in-game shot, 2x. Then: qa_gate.py init OUT/manifest.tsv OUT/sheets --build ISO, and the review.
"""
import argparse
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import edmovie as em  # noqa: E402
import opmovie  # noqa: E402
from skill import SKILL  # noqa: E402

FIRST, LAST = 836, 1080            # game frames shot (60 fps; the movie runs at 30)
# movie frames for the sheets: shot A, shot B, zoom, static, blocks, whiteboard, whiteboard -> logo
PICK = [(3, 5, 9, 13), (17, 18, 21, 30), (41, 43, 45, 47), (52, 60, 68, 74), (76, 80, 84, 88)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iso", default=os.path.join(ROOT, "build", "seitokai2_en.iso"))
    ap.add_argument("--out", default=os.path.join(ROOT, "work", "qa", "opqa2"))
    a = ap.parse_args()
    shots = os.path.join(a.out, "game")
    sel = ",".join(str(f) for f in range(FIRST, LAST + 1, 2))
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "emu.py"), a.iso, "--out", shots,
                        "--route-str", f"{LAST + 20} -", "--shots", sel])
    if r.returncode:
        return r.returncode
    orig = opmovie.read_orig()
    jp = em.decode(orig, opmovie.NFRAMES, limit=opmovie.EDIT)
    en = np.stack(opmovie.english_frames(jp)).astype(np.float32)
    best = {}                       # movie frame -> (error, game shot)
    for f in range(FIRST, LAST + 1, 2):
        p = os.path.join(shots, f"f{f:06d}.png")
        if not os.path.exists(p):
            continue
        g = np.asarray(Image.open(p).convert("RGB"), np.float32)
        err = np.abs(en - g).mean((1, 2, 3))
        k = int(err.argmin())
        if err[k] < 12 and (k not in best or err[k] < best[k][0]):
            best[k] = (float(err[k]), p)
    print("movie frames seen in game:", sorted(best))
    os.makedirs(os.path.join(a.out, "sheets"), exist_ok=True)
    missing = []
    for n, frames in enumerate(PICK):
        rows = []
        for k in frames:
            if k not in best:          # 60 fps shots every 2 frames: take the nearest frame shot
                near = min(best, key=lambda j: abs(j - k))
                missing.append((k, near))
                k = near
            g = np.asarray(Image.open(best[k][1]).convert("RGB"))
            rows.append(np.hstack([jp[k], np.full((272, 8, 3), 255, np.uint8), g]))
        im = Image.fromarray(np.vstack(rows))
        im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(os.path.join(a.out, "sheets", f"op_{n}.png"))
        print(f"op_{n}: movie frames", [k for k in frames])
    if missing:
        print("not shot, nearest used:", missing)
    return 0


if __name__ == "__main__":
    sys.exit(main())
