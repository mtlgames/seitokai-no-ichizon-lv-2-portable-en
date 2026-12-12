"""opmovie.py: op.pmf, the opening movie, with Kurimu's handwritten quote in English (D5).

    python -X utf8 tools/opmovie.py frames OUTDIR A B   # JP | EN frames A..B (A, B < EDIT) side by side, PNG
    python -X utf8 tools/opmovie.py build OUT.pmf       # the whole movie (what build.py calls, cached)
    python -X utf8 tools/opmovie.py check OUT.pmf       # parse a built movie: sizes, GOPs, index

The movie (graphics.md §op.pmf): the same PSMF layout as ed.pmf (tools/edmovie.py), 1,290 frames in 22 GOPs
(21 x 59 + 51). Japanese text in it: the quote 己を知りなさいね / それこそが、世界を知る第一歩となるのよね
(handwritten, frames 1-47) and the same writing on the whiteboard behind Kurimu (frames ~41-90); the game logo
at the end is kept (D5: no official English logo). Everything from frame EDIT on is the original's bytes: only
GOPs 0-1 are re-encoded (edmovie.mux keeps an untouched GOP's packs as they are).

The quote is one static layout (frames 27-40: gray ink 103 on white) shown under camera moves, measured on the
Japanese frames: shots A (1-5) and B (7-15) are separately drawn close-ups fading in 0.2 a frame, 17-18 a
blurred zoom out (scale 5.7 and 2.0 about the screen centre, horizontal motion blur), 19-26 a settling bounce
(QUOTE). The English layout (script/gfx/opening.tsv, Schoolbell) is drawn at 4x and replayed through the same
moves, blur and fade. Frames 41-47 are a block transition: pixels still equal to frame 40 are the quote layer
and become the English frame 40.

The whiteboard writing is that same layout mapped onto the board by a similarity (BOARD_SIM, correlation 0.95),
under a camera move that is linear in the frame number (CAM, fitted on frames 49-70 to 0.11 px). Per frame: the
Japanese writing is removed by a clean plate (frame 60 with the writing inpainted, moved by CAM), the English
drawn through BOARD_SIM and CAM, and both only on pixels that are whiteboard (grey, and within 14 levels of the
clean plate, or darker: ink), so Kurimu's hair, the white quote blocks and the next scene stay as they are.
"""
import hashlib
import os
import struct
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edmovie as em  # noqa: E402
import gfx  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TSV = os.path.join(ROOT, "script", "gfx", "opening.tsv")
FONT = os.path.join(ROOT, "fonts", "Schoolbell-Regular.ttf")
PATH = "/PSP_GAME/USRDIR/DATA/op.pmf"
W, H = em.W, em.H
NFRAMES = 1290
EDIT = 118                 # GOPs 0-1 (frames 0-117) are re-encoded; the rest keep the original's bytes
X264 = em.X264.split(":zones")[0]
SS = 4                     # the English layout is drawn at 4x

INK = 103.0                # the quote's ink grey (frames 27-40)
LAYOUT = {"line1": (40, 120, 24), "line2": (40, 161, 24)}     # left x, baseline y, size (static, 1x)
# Extra px (1x) before a closing "!": in Schoolbell the f of "thyself!" touches the ! (read "thyselfl"); the font has
# no thin space, so the ! is drawn on its own (polish: op.pmf frames 1-90)
BANG_GAP = {"line1": 2}
LINE2_W = 401              # line 2 is squeezed to the Japanese line's width
SHOTS = {"shotA": (235, 160, 424, 60), "shotB": (240, 155, 429, 60)}  # centre x, baseline y, max width, size
STROKE = {"layout": 1, "shot": 2}   # extra stroke (at 4x) to match the Japanese pen weight

# quote frames: ("A"|"B", alpha) close-ups; ("Z", s, tx, ty, kx, sigma, alpha): static layout through
# u = s X + t, horizontal box blur kx, Gaussian sigma, fade alpha
QUOTE = {i: ("A", 0.2 * i) for i in range(1, 6)}
QUOTE.update({i: ("B", min(1.0, 0.2 * (i - 6))) for i in range(7, 16)})
QUOTE.update({
    17: ("Z", 5.714, -1130.8, -640.6, 31, 2.5, 0.265),
    18: ("Z", 2.0, -240.0, -136.0, 11, 0.6, 0.509),
    19: ("Z", 0.9761, 5.708, 3.297, 0, 1.6, 0.83),
    20: ("Z", 1.0194, -4.752, -2.588, 0, 0.9, 0.92),
    21: ("Z", 1.0315, -7.631, -4.170, 0, 0.6, 0.88),
    22: ("Z", 1.0325, -8.002, -4.366, 0, 0.6, 0.88),
    23: ("Z", 1.0293, -7.101, -3.941, 0, 0.6, 0.89),
    24: ("Z", 1.0246, -5.975, -3.310, 0, 0.9, 0.91),
    25: ("Z", 1.0070, -1.673, -0.927, 0, 0.6, 0.97),
    26: ("Z", 1.0010, -0.312, -0.191, 0, 0.0, 1.0),
})
QUOTE.update({i: ("Z", 1.0, 0.0, 0.0, 0, 0.0, 1.0) for i in range(27, 41)})
BLOCKS = range(41, 48)     # quote -> whiteboard block transition
STATIC = 40                # the last clean static quote frame

BOARD = range(41, 96)      # frames that can show the whiteboard
PLATE = 60                 # the whiteboard reference frame
BOARD_SIM = (0.9, 24.0, (106.0, 30.0), (165.0, 153.0))   # scale, deg, board point, static point
CAM0 = np.array([1.00049, -0.00063, -0.06523, -1e-05, 0.99986, -0.01857])     # frame i -> frame PLATE,
CAM1 = np.array([0.002415, -0.000243, -0.656745, 0.000201, 0.002228, -0.193335])  # CAM0 + (i - PLATE) CAM1
BOARD_TOL = 14             # a whiteboard pixel is within this of the clean plate (the quote's white is 25+ off)
BOARD_CHROMA = 12          # board and its ink are grey; Kurimu's light hair strands are not


# QA sheets (JP | EN rows): name, frames, crop box, zoom
SHEETS = [("quote", (3, 5, 9, 13, 17, 18, 19, 22, 30), (0, 90, 480, 185), 1),
          ("blocks", range(41, 48), (0, 95, 480, 175), 1),
          ("board", (48, 55, 60, 65, 70, 74), (0, 0, 240, 100), 2),
          ("board_out", (76, 78, 80, 82, 84, 86), (0, 0, 480, 140), 1)]


def texts():
    return {r["id"]: r["en"] for r in gfx.read_tsv(TSV)}


def _font(size):
    return ImageFont.truetype(FONT, size)


def layout_ink():
    """The English static layout's ink (float 0..1) at SS x."""
    t = texts()
    im = Image.new("L", (W * SS, H * SS), 0)
    d = ImageDraw.Draw(im)
    for key, (x, base, size) in LAYOUT.items():
        f = _font(size * SS)
        txt = t[key]
        if key == "line2":
            sq = LINE2_W * SS / d.textlength(txt, font=f)
            f = _font(int(size * SS * min(sq, 1.15)))
        gap = BANG_GAP.get(key, 0)
        parts = [txt[:-1], txt[-1]] if gap and txt.endswith("!") else [txt]
        px = x * SS
        for k, part in enumerate(parts):
            px += gap * SS if k else 0
            d.text((px, base * SS), part, font=f, fill=255, anchor="ls", stroke_width=STROKE["layout"],
                   stroke_fill=255)
            px += d.textlength(part, font=f)
    return np.asarray(im, np.float32) / 255.0


def shot_ink(key):
    """A close-up phrase (shots A / B) at 1x, float 0..1."""
    cx, base, maxw, size = SHOTS[key]
    txt = texts()[key]
    f = _font(size * SS)
    im = Image.new("L", (W * SS, H * SS), 0)
    d = ImageDraw.Draw(im)
    tw = d.textlength(txt, font=f)
    if tw > maxw * SS:
        f = _font(int(size * SS * maxw * SS / tw))
    d.text((cx * SS, base * SS), txt, font=f, fill=255, anchor="ms", stroke_width=STROKE["shot"], stroke_fill=255)
    a = np.asarray(im, np.float32) / 255.0
    return cv2.GaussianBlur(cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA), (0, 0), 0.6)


def warp_layout(hi, M, sig=0.0):
    """Layout ink (SS x, static coords) to the screen; M: 3x3 screen -> static (1x)."""
    Mh = np.diag([SS, SS, 1.0]) @ M
    scale = np.sqrt(abs(np.linalg.det(M[:2, :2])))          # static px per screen px
    pre = 0.5 * SS * scale                                   # anti-alias before sampling
    src = cv2.GaussianBlur(hi, (0, 0), pre) if pre > 0.6 else hi
    out = cv2.warpPerspective(src, Mh, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=0)
    if sig > 0:
        out = cv2.GaussianBlur(out, (0, 0), sig)
    return out


def zoom(s, tx, ty):
    """Screen -> static for u = s X + t."""
    return np.array([[1 / s, 0, -tx / s], [0, 1 / s, -ty / s], [0, 0, 1]])


def quote_frame(q, hi, shots):
    if q[0] in "AB":
        ink = shots["shot" + q[0]] * q[1]
    else:
        _, s, tx, ty, kx, sig, a = q
        ink = warp_layout(hi, zoom(s, tx, ty))
        if kx > 1:
            ink = cv2.blur(ink, (kx, 1))
        if sig > 0:
            ink = cv2.GaussianBlur(ink, (0, 0), sig)
        ink = ink * a
    g = 255.0 - (255.0 - INK) * np.clip(ink, 0, 1)
    return np.repeat(np.clip(g + 0.5, 0, 255).astype(np.uint8)[..., None], 3, 2)


def board_sim():
    """3x3 frame-PLATE (board) -> static."""
    sc, ang, b0, s0 = BOARD_SIM
    th = np.radians(ang)
    c, s = np.cos(th), np.sin(th)
    rinv = np.array([[c, s], [-s, c]]) / sc
    m = np.eye(3)
    m[:2, :2] = rinv
    m[:2, 2] = np.array(s0) - rinv @ np.array(b0)
    return m


def cam(i):
    """3x3 frame i -> frame PLATE."""
    m = np.eye(3)
    m[:2] = (CAM0 + (i - PLATE) * CAM1).reshape(2, 3)
    return m


def chroma(fr):
    f = fr.astype(np.float32)
    return (f.max(2) - f.min(2))


class Board:
    def __init__(self, frames, hi):
        self.hi = hi
        self.sim = board_sim()
        jp = (255.0 - frames[STATIC].astype(np.float32).mean(2)) / (255.0 - INK)     # the JP layout's ink
        self.jp = cv2.resize(np.clip(jp, 0, 1), (W * SS, H * SS), interpolation=cv2.INTER_LINEAR)
        plate = frames[PLATE]
        m = (warp_layout(self.jp, self.sim) > 0.05).astype(np.uint8)
        m &= (chroma(plate) < 30).astype(np.uint8)
        m = cv2.dilate(m, np.ones((5, 5), np.uint8))
        self.clean = cv2.inpaint(plate, m, 4, cv2.INPAINT_TELEA).astype(np.float32)
        wb = (self.clean.mean(2) > 190) & (chroma(self.clean) < BOARD_CHROMA)    # the plate is whiteboard here
        self.wb = cv2.erode(wb.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32)
        on = warp_layout(self.jp, self.sim) > 0.5                                  # sample the board's ink
        self.ink = np.percentile(plate[on & (chroma(plate) < 20)].astype(np.float32), 25, axis=0)

    def render(self, i, fr):
        c = cam(i)
        clean = cv2.warpPerspective(self.clean, c, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                                    borderMode=cv2.BORDER_REPLICATE)
        m = self.sim @ c
        en = np.clip(warp_layout(self.hi, m, 0.6), 0, 1)
        jp = warp_layout(self.jp, m)
        region = cv2.dilate(((jp > 0.03) | (en > 0.03)).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
        flags = cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP
        wb = cv2.warpPerspective(self.wb, c, (W, H), flags=flags) > 0.5
        f = fr.astype(np.float32)
        lf, lc = f.mean(2), clean.mean(2)
        cf = chroma(fr)
        # 1. the Japanese writing goes: grey pixels darker than the board around them (the board colour from
        #    bright grey pixels only, so hair strands next to the writing do not tint it)
        jpr = cv2.dilate((jp > 0.03).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        bp = ((cf < BOARD_CHROMA) & (lf > 195)).astype(np.float32)
        den = cv2.GaussianBlur(bp, (0, 0), 3)
        bg = cv2.GaussianBlur(f * bp[..., None], (0, 0), 3) / np.maximum(den, 1e-3)[..., None]
        bg = np.where((den > 0.05)[..., None], bg, clean)
        grey = (f[..., 0] - f[..., 1] < 8) & (f[..., 0] - f[..., 2] < 10)          # not Kurimu's red hair
        rem = jpr & grey & (cf < 12) & (lf < bg.mean(2) - 8) & (lf < lc + BOARD_TOL)
        rem = cv2.dilate(rem.astype(np.uint8), np.ones((3, 3), np.uint8)) & (cf < 18) & grey & jpr
        ar = cv2.GaussianBlur(rem.astype(np.float32), (0, 0), 0.5)[..., None] * jpr[..., None]
        f = f * (1 - ar) + bg * ar
        # 2. the English goes on whiteboard only (not on hair, quote blocks or the next scene)
        board = region & wb & (cf < BOARD_CHROMA) & ((np.abs(lf - lc) < BOARD_TOL) | (lf < lc - 10))
        board = cv2.morphologyEx(board.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        a = cv2.GaussianBlur(board.astype(np.float32), (0, 0), 0.7)[..., None] * region[..., None]
        k = en[..., None]
        new = clean * (1 - k) + self.ink * k
        return np.clip(f * (1 - a) + new * a + 0.5, 0, 255).astype(np.uint8)


def english_frames(frames):
    """The first EDIT frames, English (uint8 RGB)."""
    hi = layout_ink()
    shots = {k: shot_ink(k) for k in SHOTS}
    static_en = quote_frame(QUOTE[STATIC], hi, shots)
    board = Board(frames, hi)
    out = []
    for i in range(EDIT):
        fr = frames[i]
        if i in QUOTE:
            fr = quote_frame(QUOTE[i], hi, shots)
        elif i in BLOCKS:
            d = np.abs(fr.astype(np.int16) - frames[STATIC].astype(np.int16)).max(2)
            q = ((d <= 6) & (chroma(fr) < 4)).astype(np.uint8)        # still the quote layer: whole blocks,
            q = cv2.morphologyEx(q, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))   # not lone near-white pixels
            q = q.astype(np.float32)[..., None]
            fr = np.clip(fr * (1 - q) + static_en * q + 0.5, 0, 255).astype(np.uint8)
        if i in BOARD:
            fr = board.render(i, fr)
        out.append(fr)
    return out


def edit_kbps(orig):
    """The video bit rate of the original's GOPs 0-1, 90 % (kbps)."""
    pk = em.packs(orig)
    gp = em.gops(pk)
    n = sum(ln - (pay - o) for raw, items in pk[:gp[2]] for s, o, ln, pay in items if s == 0xE0)
    return int(n * 8 / (EDIT * 1001 / 30000) / 1000 * 0.9)


def make(orig):
    frames = em.decode(orig, NFRAMES, limit=EDIT)
    rest = em.access_units(em.video_es(orig))[EDIT:]
    kbps = edit_kbps(orig)
    en = english_frames(frames)
    while True:
        aus = em.encode(iter(en), kbps, nframes=EDIT, params=X264, tag="opmovie")
        try:
            return em.mux(orig, aus + rest)
        except AssertionError as e:
            if "do not fit" not in str(e) or kbps < 600:
                raise
            print(f"opmovie: {e}; re-encoding at {kbps - 150} kbps", file=sys.stderr)
            kbps -= 150


def key(orig):
    h = hashlib.sha1(orig)
    for p in (__file__, em.__file__, TSV, FONT):
        with open(p, "rb") as f:
            h.update(f.read())
    return h.hexdigest()[:16]


def english_pmf(orig):
    """The English op.pmf for build.py, cached in build/ by the hash of its inputs."""
    cache = os.path.join(ROOT, "build", f"op_en_{key(orig)}.pmf")
    if os.path.exists(cache):
        with open(cache, "rb") as f:
            return f.read()
    out = make(orig)
    for old in os.listdir(os.path.dirname(cache)):
        if old.startswith("op_en_") and old.endswith(".pmf"):
            os.remove(os.path.join(os.path.dirname(cache), old))
    with open(cache, "wb") as f:
        f.write(out)
    return out


def check(orig, new):
    """Problems (list of str): edmovie.check, and every GOP from 2 on byte-identical to the original."""
    bad = em.check(orig, new, NFRAMES)
    pk = em.packs(orig)
    start = em.HDR + em.gops(pk)[2] * em.PACK
    if new[start:] != orig[start:]:
        bad.append("GOPs 2+ differ from the original")
    return bad


def read_orig():
    import build
    return build.read_iso_file(build.ISO, PATH)


def main(argv):
    cmd = argv[0]
    orig = read_orig()
    if cmd == "build":
        out = make(orig)
        with open(argv[1], "wb") as f:
            f.write(out)
        print("problems:", check(orig, out) or "none")
    elif cmd == "check":
        with open(argv[1], "rb") as f:
            bad = check(orig, f.read())
        print("problems:", bad or "none")
        return 1 if bad else 0
    elif cmd in ("frames", "sheet"):
        os.makedirs(argv[1], exist_ok=True)
        frames = em.decode(orig, NFRAMES, limit=EDIT)
        en = english_frames(frames)
        if cmd == "frames":
            for i in range(int(argv[2]), int(argv[3]) + 1):
                Image.fromarray(np.hstack([frames[i], en[i]])).save(os.path.join(argv[1], f"op_{i:04d}.png"))
            return 0
        for name, sel, box, z in SHEETS:
            rows = []
            for i in sel:
                x0, y0, x1, y1 = box
                rows.append(np.hstack([frames[i][y0:y1, x0:x1], en[i][y0:y1, x0:x1]]))
            im = Image.fromarray(np.vstack(rows))
            im.resize((im.width * z, im.height * z), Image.LANCZOS).save(os.path.join(argv[1], f"{name}.png"))
            print(name, "frames", list(sel))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
