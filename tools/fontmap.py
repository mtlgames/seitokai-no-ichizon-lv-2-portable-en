"""fontmap.py: assign a character to every lt.bin glyph -> work/re/fontmap.tsv (index, char, score, flag)

    python -X utf8 tools/fontmap.py

The font follows JIS X 0208 order (then cp932 extensions) with cells left out: the game keeps a subset of the
level-2 kanji. So the glyph sequence is aligned to the cp932 character sequence by dynamic programming: glyph i maps
to reference j(i), strictly increasing, maximising the summed image similarity (normalised correlation of blurred
18x18 bitmaps, +-2 px shifts, best of several reference fonts and sizes) minus a penalty per skipped run. Rows
with a low score are flagged '?' for review. The reviewed result is tbl/font.tbl (tools/make_tbl.py)."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import font  # noqa: E402

FONTS = [("C:/Windows/Fonts/msgothic.ttc", 0), ("C:/Windows/Fonts/YuGothM.ttc", 0), ("C:/Windows/Fonts/YuGothB.ttc", 0)]
N = 18
SKIP_PEN = 0.15


def candidates():
    """cp932 double-byte characters in code order (JIS row order), plus the space first."""
    out = []
    for hi in list(range(0x81, 0xA0)) + list(range(0xE0, 0xF0)):
        for lo in list(range(0x40, 0x7F)) + list(range(0x80, 0xFD)):
            try:
                c = bytes([hi, lo]).decode("cp932")
            except UnicodeDecodeError:
                continue
            if c not in out:
                out.append(c)
    return out


def blur(a):
    k = np.array([1, 2, 1], np.float32)
    a = np.apply_along_axis(lambda r: np.convolve(r, k, "same"), -1, a)
    return np.apply_along_axis(lambda r: np.convolve(r, k, "same"), -2, a)


def norm(v):
    v = v - v.mean(axis=-1, keepdims=True)
    return (v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)).astype(np.float32)


def render(chars, path, idx, size):
    f = ImageFont.truetype(path, size, index=idx)
    arr = np.zeros((len(chars), N, N), np.float32)
    for i, c in enumerate(chars):
        im = Image.new("L", (N, N), 0)
        ImageDraw.Draw(im).text(((N - size) / 2, (N - size) / 2 - 1), c, font=f, fill=255)
        arr[i] = np.asarray(im, np.float32) / 255
    return arr


def similarity(gs, chars):
    G = norm(blur((gs >= 9).astype(np.float32)).reshape(len(gs), -1))
    S = np.full((len(gs), len(chars)), -1, np.float32)
    for path, idx in FONTS:
        for size in (15, 16, 17):
            ref = render(chars, path, idx, size)
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    sh = np.roll(np.roll(ref, dy, axis=1), dx, axis=2)
                    np.maximum(S, G @ norm(blur(sh).reshape(len(chars), -1)).T, out=S)
    return S


def align(S):
    """best[i, j] = S[i, j] + max(best[i-1, j-1], max_{k < j-1} best[i-1, k] - SKIP_PEN)."""
    n, m = S.shape
    best = np.full((n, m), -1e9, np.float32)
    back = np.zeros((n, m), np.int32)
    best[0] = S[0] - SKIP_PEN * (np.arange(m) > 0)
    for i in range(1, n):
        prev = best[i - 1]
        pm = np.maximum.accumulate(prev)                      # pm[k] = max prev[0..k]
        pa = np.zeros(m, np.int64)
        idx = np.where(prev == pm, np.arange(m), 0)
        pa = np.maximum.accumulate(idx)                        # argmax of prev[0..k]
        cont = np.full(m, -1e9, np.float32); cont[1:] = prev[:-1]
        jump = np.full(m, -1e9, np.float32); jump[2:] = pm[:-2] - SKIP_PEN
        jarg = np.zeros(m, np.int64); jarg[2:] = pa[:-2]
        take_c = cont >= jump
        best[i] = S[i] + np.where(take_c, cont, jump)
        back[i] = np.where(take_c, np.arange(m) - 1, jarg)
    path = [int(best[-1].argmax())]
    for i in range(n - 1, 0, -1):
        path.append(int(back[i, path[-1]]))
    return path[::-1]


def main():
    gs = np.array(font.glyphs(), np.float32)
    used = [i for i in range(len(gs)) if gs[i].any() or i == 0]
    last = max(used)
    gs = gs[:last + 1]
    chars = ["\u3000"] + [c for c in candidates() if c != "\u3000"]
    S = similarity(gs, chars)
    S[0] = -1; S[0, 0] = 1  # glyph 0 is the blank space
    path = align(S)
    out = ROOT / "work" / "re" / "fontmap.tsv"
    with open(out, "w", encoding="utf-8") as f:
        for i, j in enumerate(path):
            alt = int(S[i].argmax())
            flag = "" if S[i, j] >= 0.75 or alt == j else "?"
            f.write(f"{i:04x}\t{chars[j]}\t{S[i, j]:.3f}\t{flag}\t{chars[alt]}\t{S[i, alt]:.3f}\n")
    print(out, len(path), "glyphs; last ref", chars[path[-1]])


if __name__ == "__main__":
    main()
