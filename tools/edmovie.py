"""edmovie.py: ed.pmf, the staff-credits movie (D3: English credits), re-made with English cards.

    python -X utf8 tools/edmovie.py sheet OUTDIR        # per card: JP | EN at full opacity, and mid-fade
    python -X utf8 tools/edmovie.py frames OUTDIR A B   # English frames A..B as PNG
    python -X utf8 tools/edmovie.py build OUT.pmf       # the whole movie (what build.py calls, cached)
    python -X utf8 tools/edmovie.py check OUT.pmf       # parse a built movie: sizes, GOPs, index, decodes

The movie (graphics.md §ed.pmf): PSMF 0x800 header + an MPEG-PS of 8,100 packs of 2,048 bytes, H.264 Main@2.1
480 x 272 29.97 fps, 1,858 frames in 32 GOPs (31 x 59 + 29; every GOP opens with an I frame) and ATRAC3plus audio
(private stream 1). Picture: one maroon seal turning about a point right of the screen (CENTRE, -RATE deg a
frame: one full turn over the clip) on black; 25 credit cards fade in and out on a 60-frame cycle (card k = frames
31 + 60 k .. + 58), then three company logos (kept: logos, D5) and the copyright line (frames 1712-1827).

Steps: decode the original; model the background (the seal texture averaged in its own turning frame with the
text masked out; each frame's background = the texture turned to that frame's angle, times its brightness);
per card, replace the pixels under the Japanese text (the union of its ink over the card's frames, feathered)
with the model and draw script/gfx/credits.tsv's English on the Japanese lines' rows, centred on x 240, with
the Japanese card's own fade (the ink's mean brightness over the background, frame by frame). Encode with
libx264 at the original's settings (Main, level 2.1, 1 ref, no B frames, an I frame every 59 frames, AUD, HRD
and pic-timing SEI; x264's own version SEI stripped), then re-mux into the ORIGINAL pack layout: every pack keeps
its place and SCR, audio packs are copied untouched, GOP g's video fills the video packs of the original GOP g
(spare ones become padding packs), and each GOP's 0xBF index packet (frame count, frame sizes, the relative pack
numbers where frames 1-4 end) is rewritten. The file keeps its size, so the header needs no change.
"""
import hashlib
import os
import re
import struct
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TSV = os.path.join(ROOT, "script", "gfx", "credits.tsv")
PATH = "/PSP_GAME/USRDIR/DATA/ed.pmf"
HDR = 0x800
PACK = 2048
W, H = 480, 272
NFRAMES = 1858
FPS = "30000/1001"
GOP_FRAMES = 59

CENTRE = (431.63, 188.56)      # seal turning point (screen px; ECC fixed point over 44 frame pairs)
RATE = 0.19461                 # deg a frame, clockwise on screen (cv2 angle -RATE)
REF = 900                      # the texture is stored turned as in frame REF
CANVAS = 1024                  # texture canvas, CENTRE at its middle

CARD0, CARD_STEP, CARD_LEN, NCARDS = 31, 60, 59, 25
COPY = (1712, 1827)            # copyright line frames
LOGOS = ((1539, 1581), (1591, 1649), (1651, 1709))   # KADOKAWA GAMES, 富士見書房, 角川書店: kept
CX = 240                       # cards are centred on the screen centre
MAX_W = 452

SIZE = {"role": 13, "name": 17, "castl": 14, "castr": 17, "copy": 13}
INK = {"name": (255, 255, 255)}   # role / copy pink is sampled from the Japanese card (pink())
SHADOW = 0.55                     # black, 1 px down-right, under every letter (the JP has a dark fringe)

X264 = ("profile=main:level=2.1:ref=1:bframes=0:keyint=59:min-keyint=59:scenecut=0:aud=1:nal-hrd=vbr"
        ":pic-struct=1:no-8x8dct=1:weightp=0:colorprim=smpte170m:transfer=smpte170m:colormatrix=smpte170m"
        ":zones=1829,1857,b=0.45")   # the last GOP's packs are few (59 video packs for 29 frames): fewer bits
BITRATE = 1300                 # kbps target; every GOP must fit its original packs (mux checks, else lower);
#                                at 1400 the 59-frame GOPs filled ~70 % of their packs. 1750 made the release
#                                patch carry 20.6 MB (patchaudit cap 16): the movie is most of what it carries


# ---------------------------------------------------------------- container

def pts_of(b):
    return ((b[0] >> 1) & 7) << 30 | b[1] << 22 | (b[2] >> 1) << 15 | b[3] << 7 | b[4] >> 1


def packs(pmf):
    """[(pack bytes, [(stream id, offset, length incl. 6-byte start, header-data offset)])] of the PS data."""
    data = pmf[HDR:]
    assert len(data) % PACK == 0
    out = []
    for p in range(len(data) // PACK):
        pk = data[p * PACK:(p + 1) * PACK]
        assert pk[:4] == b"\x00\x00\x01\xba", p
        o = 14 + (pk[13] & 7)
        items = []
        while o < PACK:
            assert pk[o:o + 3] == b"\x00\x00\x01", (p, o)
            sid = pk[o + 3]
            ln = struct.unpack(">H", pk[o + 4:o + 6])[0]
            pay = o + 9 + pk[o + 8] if sid in (0xE0, 0xBD) else o + 6
            items.append((sid, o, 6 + ln, pay))
            o += 6 + ln
        assert o == PACK, p
        out.append((pk, items))
    return out


def video_es(pmf):
    return b"".join(pk[pay:o + ln] for pk, items in packs(pmf) for sid, o, ln, pay in items if sid == 0xE0)


def access_units(es):
    """Split an Annex-B stream at its access-unit delimiters (00 00 00 01 09)."""
    st = [m.start() for m in re.finditer(b"\x00\x00\x00\x01\x09", es)]
    assert st and st[0] == 0
    return [es[a:b] for a, b in zip(st, st[1:] + [len(es)])]


def gops(pk):
    """Pack indices that open a GOP (system header + 0xBF index + video PES with PTS)."""
    return [p for p, (_, items) in enumerate(pk) if any(s == 0xBF for s, *_ in items)]


def nav(frame_sizes, ends):
    """The 0xBF index payload of one GOP (18 + 4 n bytes: 254 for 59 frames)."""
    n = len(frame_sizes)
    body = struct.pack(">H", n) + b"".join(struct.pack(">HH", 0x80, s) for s in frame_sizes)
    return b"\x01\xe0" + struct.pack(">4H", *ends) + b"\0\0\0\0" + struct.pack(">H", len(body)) + body


def mux(orig, aus, verbatim=True):
    """Original pmf bytes + the new access units -> new pmf bytes of the same size (see the module doc).
    With `verbatim`, a GOP whose access units are the original's keeps its packs as they are (op.pmf's muxer
    also stalls video in static stretches, padding mid-GOP, which this re-mux does not model)."""
    pk = packs(orig)
    gp = gops(pk)
    bounds = gp + [len(pk)]
    old_counts = []
    for g, p0 in enumerate(gp):
        navb = [pk[p0][0][pay:o + ln] for s, o, ln, pay in pk[p0][1] if s == 0xBF][0]
        old_counts.append(struct.unpack(">H", navb[16:18])[0])
    assert sum(old_counts) == len(aus), (sum(old_counts), len(aus))
    orig_aus = access_units(video_es(orig))
    out = bytearray(orig[:HDR])
    fi = 0
    for g, p0 in enumerate(gp):
        g_aus = aus[fi:fi + old_counts[g]]
        same = verbatim and g_aus == orig_aus[fi:fi + old_counts[g]]
        fi += old_counts[g]
        if same:                                   # an untouched GOP keeps its packs byte for byte
            out += b"".join(bytes(pk[p][0]) for p in range(p0, bounds[g + 1]))
            continue
        assert all(len(a) < 0x10000 for a in g_aus), f"GOP {g}: a frame over 64 KB"
        es = b"".join(g_aus)
        cum = np.cumsum([len(a) for a in g_aus])
        pos = 0
        last_pts = 0       # the last frame of the GOP given a PTS
        built = []
        vbytes = []        # video bytes carried by each pack of the GOP (for the index)
        for p in range(p0, bounds[g + 1]):
            raw, items = pk[p]
            sids = [s for s, *_ in items]
            if 0xBD in sids:                       # audio: untouched
                built.append(bytes(raw))
                vbytes.append(0)
                continue
            head = raw[:14 + (raw[13] & 7)]
            hold = 0                               # bytes left empty so a frame starts in the next PES
            if p == p0:                            # system header + index (patched below) + PTS'd video PES
                s, o, ln, pay = items[[i for i, x in enumerate(sids) if x == 0xE0][0]]
                pre = raw[len(head):o]             # system header + 0xBF packet, as is
                pes_head = bytearray(raw[o:pay])
                first_pts = pts_of(raw[o + 9:o + 14])
            else:
                pre = b""
                pes_head = bytearray(b"\x00\x00\x01\xe0\x00\x00\x81\x00\x00")
                # PTS / DTS go on the first PES whose first starting frame is at or past the next of frames
                # 16, 32, 48 of the GOP (as the originals: ed.pmf always hits them, op.pmf's small white
                # frames share PES and push some to 18 / 34 / 36 / 50 / 52)
                full = PACK - len(head) - len(pes_head)
                here = [j for j in range(1, len(cum)) if pos <= cum[j - 1] < pos + full]
                tgt = next((t for t in PTS_FRAMES if t > last_pts), None)
                k = here[0] if here and tgt is not None and here[0] >= tgt else None
                if k is not None and cum[k - 1] < pos + full - 10:
                    pts = first_pts + 3003 * k
                    pes_head = bytearray(b"\x00\x00\x01\xe0\x00\x00\x81\xc0\x0a") + ts(3, pts) + ts(1, pts - 3003)
                    last_pts = k
                elif k is not None:                # it would start in the 10 bytes the PTS needs: header
                    n = pos + full - cum[k - 1]    # stuffing pushes it to the start of the next PES
                    pes_head = bytearray(b"\x00\x00\x01\xe0\x00\x00\x81\x00") + bytes([n]) + b"\xff" * n
            room = PACK - len(head) - len(pre) - len(pes_head) - hold
            take = min(room, len(es) - pos)
            if 0 < room - take < 6 and take > 0:   # a gap too small for a padding packet: header stuffing
                n = room - take
                pes_head[8] += n
                pes_head += b"\xff" * n
            if take <= 0:                          # GOP done: the rest of its video packs are padding
                built.append(bytes(head) + pad(PACK - len(head), raw))
                vbytes.append(0)
                continue
            chunk = es[pos:pos + take]
            pos += take
            struct.pack_into(">H", pes_head, 4, len(pes_head) - 6 + take)
            pkt = bytes(head) + pre + bytes(pes_head) + chunk
            if len(pkt) < PACK:
                pkt += pad(PACK - len(pkt), raw)
            built.append(pkt)
            vbytes.append(take)
        assert pos == len(es), f"GOP {g}: {len(es) - pos} bytes of video do not fit its packs"
        vc = np.cumsum(vbytes)
        ends = [int(np.searchsorted(vc, cum[k])) if k < len(cum) else 0 for k in range(4)]
        first = bytearray(built[0])
        o = first.index(b"\x00\x00\x01\xbf")
        idx = nav([len(a) for a in g_aus], ends)
        assert struct.unpack(">H", first[o + 4:o + 6])[0] == len(idx)
        first[o + 6:o + 6 + len(idx)] = idx
        built[0] = bytes(first)
        out += b"".join(built)
    assert len(out) == len(orig)
    return bytes(out)


PTS_FRAMES = (16, 32, 48)


def ts(prefix, v):
    """5-byte PES timestamp with the 4-bit prefix (3 = PTS of a PTS+DTS pair, 1 = its DTS)."""
    return bytes([prefix << 4 | ((v >> 30) & 7) << 1 | 1, (v >> 22) & 0xFF, ((v >> 15) & 0x7F) << 1 | 1,
                  (v >> 7) & 0xFF, (v & 0x7F) << 1 | 1])


def pad(n, raw=None):
    """A padding packet of n bytes. Given the original pack `raw` it fills the n bytes that end the pack, and its
    body keeps the original's bytes at those places: demuxers skip a padding packet by its length (ffmpeg's
    mpegps, PPSSPP), and the release patch then copies them from the player's own disc instead of carrying 0xFF
    (patchaudit counts every non-zero byte a patch writes itself)."""
    assert n >= 6, n
    body = bytes(raw[len(raw) - n + 6:]) if raw is not None else b"\xff" * (n - 6)
    return b"\x00\x00\x01\xbe" + struct.pack(">H", n - 6) + body


def nal_types(au):
    return [au[m.end()] & 0x1F for m in re.finditer(b"\x00\x00\x01", au) if m.end() < len(au)]


def idr(au):
    """True if the access unit carries SPS + PPS and an IDR slice."""
    t = nal_types(au)
    return 7 in t and 8 in t and 5 in t


def strip_x264_sei(au):
    """Drop SEI NAL units that carry only user_data_unregistered (x264's version string)."""
    starts = []                                  # (start of the start code, first byte of the NAL)
    for m in re.finditer(b"\x00\x00\x01", au):
        s = m.start() - 1 if m.start() and au[m.start() - 1] == 0 else m.start()
        starts.append((s, m.end()))
    keep = [au[:starts[0][0]]]
    for n, (s, h) in enumerate(starts):
        end = starts[n + 1][0] if n + 1 < len(starts) else len(au)
        if not (au[h] & 0x1F == 6 and au[h + 1] == 5):
            keep.append(au[s:end])
    return b"".join(keep)


# ---------------------------------------------------------------- pictures

def decode(pmf, nframes=NFRAMES, limit=None):
    """All frames (or the first `limit`), uint8 RGB (N, H, W, 3)."""
    lim = ["-frames:v", str(limit)] if limit else []
    p = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "mpeg", "-i", "-", "-an"] + lim +
                       ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"], input=pmf[HDR:], capture_output=True,
                       check=True)
    fr = np.frombuffer(p.stdout, np.uint8)
    n = len(fr) // (W * H * 3)
    assert n == (limit or nframes), n
    return fr.reshape(n, H, W, 3)


def angle(i):
    return -RATE * (i - REF)


def to_screen(i):
    """Affine map canvas -> screen for frame i."""
    off = np.array([[1, 0, CENTRE[0] - CANVAS / 2], [0, 1, CENTRE[1] - CANVAS / 2], [0, 0, 1]])
    r = np.vstack([cv2.getRotationMatrix2D(CENTRE, angle(i) , 1.0), [0, 0, 1]])
    return (r @ off)[:2]


def ink_guess(fr, grow=3):
    """Text / logo pixels by colour (the seal is ~(110, 46, 58), the rest black), grown by `grow` px."""
    g, b = fr[..., 1].astype(int), fr[..., 2].astype(int)
    m = ((g > 60) | (b > 80)).astype(np.uint8)
    return cv2.dilate(m, np.ones((2 * grow + 1, 2 * grow + 1), np.uint8)) > 0


def texture(frames):
    """Mean seal texture on the canvas, text masked out."""
    acc = np.zeros((CANVAS, CANVAS, 3), np.float64)
    cnt = np.zeros((CANVAS, CANVAS), np.float64)
    for i in range(CARD0, COPY[1] + 1, 2):
        fr = frames[i]
        ok = (~ink_guess(fr)).astype(np.float32)
        M = to_screen(i)
        flags = cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP
        acc += cv2.warpAffine(fr.astype(np.float32) * ok[..., None], M, (CANVAS, CANVAS), flags=flags)
        cnt += cv2.warpAffine(ok, M, (CANVAS, CANVAS), flags=flags)
    return (acc / np.maximum(cnt, 1e-6)[..., None]).astype(np.float32), cnt


def background(tex, i):
    return cv2.warpAffine(tex, to_screen(i), (W, H), flags=cv2.INTER_LINEAR)


def card_frames(k):
    if k < NCARDS:
        a = CARD0 + CARD_STEP * k
        return range(a, a + CARD_LEN)
    return range(COPY[0], COPY[1] + 1)


def lines():
    """{card: [(style, en)]} in order."""
    out = {}
    for r in gfx.read_tsv(TSV):
        out.setdefault(int(r["card"]), []).append((r["style"], r["en"]))
    return out


def ink_of(fr, bg):
    """Per-pixel ink strength: how far the frame is above the background (0..1)."""
    d = fr.astype(np.float32) - bg
    return np.clip(d.max(-1) / 255.0, 0, 1)


def bands(ink, thresh=0.25):
    rows = np.where((ink > thresh).sum(1) > 0)[0]
    out = []
    for y in rows:
        if out and y <= out[-1][1] + 2:
            out[-1][1] = y
        else:
            out.append([y, y])
    return [tuple(b) for b in out]


class Card:
    """One credit card: its frames, Japanese ink mask, fade profile, line rows, English layer."""

    def __init__(self, k, frames, tex):
        self.k = k
        self.idx = list(card_frames(k))
        self.bg = {i: background(tex, i) for i in self.idx}
        coloured = np.stack([ink_guess(frames[i], grow=1) for i in self.idx])   # text colour, never the seal
        inks = np.stack([ink_of(frames[i], self.bg[i]) for i in self.idx])
        strength = (inks * coloured > 0.15).sum((1, 2)).astype(float)
        n_peak = int(np.argmax(strength))
        self.peak = self.idx[n_peak]
        peak_ink = inks[n_peak] * coloured[n_peak]
        on = peak_ink > 0.25
        weight = peak_ink * on
        self.fade = {i: float((inks[n] * weight).sum() / max((peak_ink * weight).sum(), 1e-6))
                     for n, i in enumerate(self.idx)}
        union = cv2.dilate(coloured.any(0).astype(np.uint8), np.ones((5, 5), np.uint8))
        self.mask = cv2.GaussianBlur(union.astype(np.float32), (5, 5), 1.2)
        self.mask = np.clip(self.mask * 1.6, 0, 1)
        self.bands = bands(peak_ink)
        fr = frames[self.peak].astype(int)
        pinkish = on & (fr[..., 0] - fr[..., 1] > 60) & (fr[..., 0] > 200)
        self.pink = tuple(int(v) for v in np.median(fr[pinkish], 0)) if pinkish.any() else (255, 150, 230)
        self.layer = self.draw(lines()[k])

    def draw(self, ls):
        assert len(ls) == len(self.bands), f"card {self.k}: {len(ls)} lines, {len(self.bands)} JP rows"
        img = np.zeros((H, W, 4), np.float32)
        cast = [en.split("|") for st, en in ls if st == "cast"]
        if cast:
            fl, fr_ = ImageFont.truetype(gfx.FONT, SIZE["castl"]), ImageFont.truetype(gfx.FONT, SIZE["castr"])
            wl = max(fl.getlength(a) for a, _ in cast)
            wr = max(fr_.getlength(b) for _, b in cast)
            gap = 16
            xl = CX - (wl + gap + wr) / 2
            xr = xl + wl + gap
        for (style, en), (y0, y1) in zip(ls, self.bands):
            yc = (y0 + y1) / 2
            if style == "cast":
                a, b = en.split("|")
                self.put(img, a, SIZE["castl"], INK["name"], yc, left=xl)
                self.put(img, b, SIZE["castr"], INK["name"], yc, left=xr)
            else:
                col = INK.get(style, self.pink)
                self.put(img, en, SIZE[style], col, yc)
        return img

    @staticmethod
    def put(img, text, size, col, yc, left=None):
        f = ImageFont.truetype(gfx.FONT, size)
        cap = -f.getbbox("H", anchor="ls")[1]
        tw = f.getlength(text)
        sq = min(1.0, MAX_W / tw)
        cw = int(np.ceil(tw)) + 6
        ch = size * 2
        base = ch // 2 + cap / 2
        m = Image.new("L", (cw * 4, ch * 4), 0)
        ImageDraw.Draw(m).text((8, base * 4), text, fill=255, font=ImageFont.truetype(gfx.FONT, size * 4),
                               anchor="ls")
        m = m.resize((max(1, int(round(cw * sq))), ch), Image.LANCZOS)
        a = np.asarray(m, np.float32) / 255
        x0 = int(round(CX - tw * sq / 2)) if left is None else int(round(left))
        y0 = int(round(yc - ch / 2))
        h, w = a.shape
        sh = np.zeros_like(a)
        sh[1:, 1:] = a[:-1, :-1] * SHADOW
        for layer, colour in ((sh, (0, 0, 0)), (a, col)):
            ys, xs = slice(max(y0, 0), min(y0 + h, H)), slice(max(x0, 0), min(x0 + w, W))
            sub = layer[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
            dst = img[ys, xs]
            al = sub[..., None]
            dst[..., :3] = dst[..., :3] * (1 - al) + np.array(colour, np.float32) * al
            dst[..., 3] = dst[..., 3] * (1 - sub) + sub

    def render(self, i, fr):
        """English frame i from the original frame fr."""
        bg = self.bg[i]
        m = self.mask[..., None]
        out = fr.astype(np.float32) * (1 - m) + bg * m
        a = self.layer[..., 3:4] * self.fade[i]
        out = out * (1 - a) + self.layer[..., :3] * a
        return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def english_frames(frames):
    """Generator of English frames (uint8 RGB), all NFRAMES of them."""
    tex, _ = texture(frames)
    cards = {}
    owner = {}
    for k in range(NCARDS + 1):
        for i in card_frames(k):
            owner[i] = k
    for i in range(NFRAMES):
        k = owner.get(i)
        if k is None:
            yield frames[i]
            continue
        if k not in cards:
            cards.clear()
            cards[k] = Card(k, frames, tex)
        yield cards[k].render(i, frames[i])


def encode(frame_iter, kbps=BITRATE, nframes=NFRAMES, params=X264, tag="edmovie"):
    """x264 Annex-B stream of the frames (2-pass ABR), x264's version SEI stripped, split into access units."""
    tmp = os.path.join(ROOT, "build", "tmp", tag)
    os.makedirs(tmp, exist_ok=True)
    raw = os.path.join(tmp, "en.rgb")
    with open(raw, "wb") as f:
        for fr in frame_iter:
            f.write(np.ascontiguousarray(fr).tobytes())
    es = os.path.join(tmp, "en.264")
    for pas in (1, 2):
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                        "-s", f"{W}x{H}", "-r", FPS, "-i", raw, "-vf", "scale=out_color_matrix=bt601:out_range=tv",
                        "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "veryslow", "-tune", "animation",
                        "-b:v", f"{kbps}k", "-maxrate", "3000k", "-bufsize", "3000k", "-pass", str(pas),
                        "-passlogfile", os.path.join(tmp, "x264"), "-x264-params", params,
                        "-f", "h264", es if pas == 2 else os.devnull if os.name != "nt" else "NUL"],
                       check=True, cwd=tmp)
    with open(es, "rb") as f:
        aus = access_units(f.read())
    assert len(aus) == nframes, len(aus)
    return [strip_x264_sei(a) for a in aus]


def unchanged_gops(orig):
    """[(first frame, frame count)] of the GOPs no card touches (logos): they keep the original's access units, so
    mux copies their packs byte for byte (every GOP opens with its own SPS, PPS and IDR, in both streams)."""
    pk = packs(orig)
    touched = {i for k in range(NCARDS + 1) for i in card_frames(k)}
    out, fi = [], 0
    for p0 in gops(pk):
        navb = [pk[p0][0][pay:o + ln] for s, o, ln, pay in pk[p0][1] if s == 0xBF][0]
        n = struct.unpack(">H", navb[16:18])[0]
        if not touched & set(range(fi, fi + n)):
            out.append((fi, n))
        fi += n
    return out


def make(orig, kbps=BITRATE):
    frames = decode(orig)
    orig_aus = access_units(video_es(orig))
    keep = unchanged_gops(orig)
    while True:
        aus = encode(english_frames(frames), kbps)
        for fi, n in keep:
            aus[fi:fi + n] = orig_aus[fi:fi + n]
        try:
            return mux(orig, aus)
        except AssertionError as e:
            if "do not fit" not in str(e) or kbps < 900:
                raise
            print(f"edmovie: {e}; re-encoding at {kbps - 150} kbps", file=sys.stderr)
            kbps -= 150


def key(orig):
    h = hashlib.sha1(orig)
    for p in (__file__, TSV, gfx.FONT):
        with open(p, "rb") as f:
            h.update(f.read())
    return h.hexdigest()[:16]


def english_pmf(orig):
    """The English ed.pmf for build.py, cached in build/ by the hash of its inputs."""
    cache = os.path.join(ROOT, "build", f"ed_en_{key(orig)}.pmf")
    if os.path.exists(cache):
        with open(cache, "rb") as f:
            return f.read()
    out = make(orig)
    for old in os.listdir(os.path.dirname(cache)):
        if old.startswith("ed_en_") and old.endswith(".pmf"):
            os.remove(os.path.join(os.path.dirname(cache), old))
    with open(cache, "wb") as f:
        f.write(out)
    return out


def check(orig, new, nframes=NFRAMES):
    """Problems (list of str) of a built movie against the original's layout."""
    bad = []
    if len(new) != len(orig) or new[:HDR] != orig[:HDR]:
        bad.append("size or header differs")
    po, pn = packs(orig), packs(new)
    if gops(po) != gops(pn):
        bad.append("GOP packs moved")
    for (a, ia), (b, ib) in zip(po, pn):
        if a[:14] != b[:14]:
            bad.append("pack header / SCR changed")
            break
        if any(s == 0xBD for s, *_ in ia) and a != b:
            bad.append("audio pack changed")
            break
    aus = access_units(video_es(new))
    if len(aus) != nframes:
        bad.append(f"{len(aus)} frames")
    gp = gops(pn)
    fi = 0
    for g, p0 in enumerate(gp):
        navb = [pn[p0][0][pay:o + ln] for s, o, ln, pay in pn[p0][1] if s == 0xBF][0]
        n = struct.unpack(">H", navb[16:18])[0]
        sizes = [struct.unpack(">HH", navb[18 + 4 * j:22 + 4 * j])[1] for j in range(n)]
        if sizes != [len(a) for a in aus[fi:fi + n]]:
            bad.append(f"GOP {g}: index sizes differ")
        if not idr(aus[fi]):
            bad.append(f"GOP {g}: does not open on an I frame")
        fi += n
    return bad


def read_orig():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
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
            new = f.read()
        bad = check(orig, new)
        print("problems:", bad or "none")
        return 1 if bad else 0
    elif cmd in ("sheet", "frames"):
        os.makedirs(argv[1], exist_ok=True)
        frames = decode(orig)
        tex, _ = texture(frames)
        if cmd == "frames":
            a, b = int(argv[2]), int(argv[3])
            it = english_frames(frames)
            for i, fr in enumerate(it):
                if a <= i <= b:
                    Image.fromarray(fr).save(os.path.join(argv[1], f"en_{i:04d}.png"))
                if i >= b:
                    break
            return 0
        for k in range(NCARDS + 1):
            c = Card(k, frames, tex)
            mid = [i for i in c.idx if 0.4 < c.fade[i] < 0.7]
            shots = [frames[c.peak], c.render(c.peak, frames[c.peak])]
            if mid:
                shots.append(c.render(mid[0], frames[mid[0]]))
            im = np.hstack(shots)
            Image.fromarray(im).resize((im.shape[1] * 2, im.shape[0] * 2), Image.NEAREST).save(
                os.path.join(argv[1], f"card{k:02d}.png"))
            print(k, "peak", c.peak, "rows", c.bands, "pink", c.pink)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
