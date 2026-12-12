"""Graphics text: pr.bin layouts round-trip, redraws stay inside their resources and slots."""
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import datasum  # noqa: E402
import gfx  # noqa: E402
import prgfx  # noqa: E402


def pr():
    return open(prgfx.PR, "rb").read()


def test_layout_roundtrip():
    p = pr()
    for idx in prgfx.LAYOUT:
        old, new = prgfx.resource(p, idx), prgfx.pack(idx, prgfx.indices(p, idx), p)
        if prgfx.is_gz(old):   # re-compressed: same decoded chunks, same slot
            assert len(new) == len(old) and prgfx.gz_parse(new)[1] == prgfx.gz_parse(old)[1]
        else:
            assert new == old


def test_pr_edits_in_place_and_sealed():
    p = pr()
    new = prgfx.replace(p, gfx.pr_edits(p))
    assert len(new) == len(p) and datasum.ok(new)
    o = prgfx.offsets(p)
    changed = {i for i in range(len(o) - 1) if p[o[i]:o[i + 1]] != new[o[i]:o[i + 1]]}
    assert changed <= set(prgfx.LAYOUT)


def items():
    return [(idx, r) for idx, tsv in gfx.ITEMS.items() for r in gfx.read_tsv(os.path.join(gfx.GFX, tsv))]


def test_redraws_change_only_inside_item_boxes():
    p = pr()
    new = prgfx.replace(p, gfx.pr_edits(p))
    for idx in gfx.ITEMS:
        old = prgfx.indices(p, idx)
        inside = np.zeros(old.shape, bool)
        if idx == 6:
            x0, y0, x1, y1 = gfx.STAMP_BOX
            inside[y0:y1 + 1, x0:x1 + 1] = True
        for i, r in items():
            if i == idx:
                assert (r["style"] in gfx.STYLE or r["style"] == "clear") and r["align"] in "lrjc", r
                inside[int(r["y0"]):int(r["y1"]) + 1, int(r["x0"]):int(r["x1"]) + 1] = True
        assert not (old != prgfx.indices(new, idx))[~inside].any(), idx


def test_redraw_text_not_squeezed_much():
    for _, r in items():
        if r["style"] == "clear":
            continue
        st = gfx.STYLE[r["style"]]
        f = gfx.ImageFont.truetype(gfx.FONT, st["size"])
        room = int(r["x1"]) - int(r["x0"]) + 1 - sum(st["pad"])
        assert f.getlength(r["en"]) <= room / 0.7, r   # copyright lines are squeezed; nothing below 70 %


def union_items():
    return [(fid, k, r) for fid, gs in gfx.UNION_ITEMS.items() for k, tsv in gs.items()
            for r in gfx.read_tsv(os.path.join(gfx.GFX, tsv))]


def test_union_atlases_roundtrip_and_edits_in_place():
    import unionatlas
    edits = gfx.union_edits()
    assert set(edits) == {str(f) for f in gfx.union_fids()}
    for fid in gfx.union_fids():
        d = unionatlas.read(fid)
        gs = unionatlas.groups(d, fid)
        same = unionatlas.pack(d, {k: unionatlas.indices(d, g) for k, g in enumerate(gs)}, fid)
        assert len(same) == len(d) and datasum.ok(same)
        new = edits[str(fid)]
        assert len(new) == len(d) and datasum.ok(new)
        assert [g.off for g in unionatlas.groups(new, fid)] == [g.off for g in gs]   # every group stays put
        assert new[:0x400 * len(gs)] == d[:0x400 * len(gs)]                          # palettes untouched
        for k, g in enumerate(gs):
            inside = np.zeros((g.size // g.w, g.w), bool)
            for f, kk, r in union_items():
                if (f, kk) == (fid, k):
                    assert r["style"] in gfx.STYLE or r["style"] == "clear", r
                    assert r["align"] in "lrjc", r
                    assert int(r["x1"]) < g.w and int(r["y1"]) < g.size // g.w, r   # inside the group image
                    inside[int(r["y0"]):int(r["y1"]) + 1, int(r["x0"]):int(r["x1"]) + 1] = True
            if fid in gfx.UNION_CUSTOM:
                import importlib
                import inspect
                mod = importlib.import_module(gfx.UNION_CUSTOM[fid])
                per_file = "fid" in inspect.signature(mod.rects).parameters
                for kk, x0, y0, x1, y1 in (mod.rects(fid) if per_file else mod.rects()):
                    if kk == k:
                        assert x1 < g.w and y1 < g.size // g.w
                        inside[y0:y1 + 1, x0:x1 + 1] = True
            g_new = unionatlas.groups(new, fid)[k]     # same offset; its stream may end elsewhere
            assert not (unionatlas.indices(d, g) != unionatlas.indices(new, g_new))[~inside].any(), (fid, k)


def test_union_text_not_squeezed_much():
    for _, _, r in union_items():
        if r["style"] == "clear":
            continue
        st = gfx.STYLE[r["style"]]
        f = gfx.ImageFont.truetype(gfx.FONT, st["size"])
        room = int(r["x1"]) - int(r["x0"]) + 1 - sum(st["pad"])
        assert f.getlength(r["en"]) <= room / (0.7 if r["align"] == "j" else 0.95), r


def test_nameplates_fit():
    p = pr()
    arr = prgfx.indices(prgfx.replace(p, gfx.pr_edits(p)), 13)
    rows = gfx.read_tsv(gfx.NAMEPLATES)
    assert len({r["slot"] for r in rows}) == len(rows)
    for r in rows:
        y = int(r["slot"]) * gfx.NP_SLOT_H
        slot = arr[y:y + gfx.NP_SLOT_H]
        cols = np.where(slot.any(0))[0]
        assert len(cols), r
        assert cols.max() - cols.min() <= gfx.NP_MAXW + 1, r   # +1: shadow column


def test_cards_fit_and_cover():
    """Every card row fits its boxes (tools/cards.py check), and every card no. 0-74 has a translated row."""
    import cards
    assert cards.check() == 0
    rows = cards.rows()
    assert sorted(int(r["pr"]) for r in rows) == list(cards.CARDS)
    for r in rows:
        assert int(r["pr"]) - 21 == int(r["no"]), r["pr"]


def test_card_redraw_only_touches_text():
    """The redraw changes card pixels only inside the effect / name / bar boxes."""
    import cards
    p = pr()
    for r in cards.rows()[:6]:   # pr 21-26: 26 has the tall effect box
        idx = int(r["pr"])
        old = prgfx.palette(p, idx)[prgfx.indices(p, idx)]
        new = cards.render(p, idx, r)
        diff = np.any(old != new, -1)
        eb = cards.effect_box(idx)
        fx = (cards.FRAME[0], eb[1], cards.FRAME[1], eb[3])
        for x0, y0, x1, y1 in (eb, cards.NAME, cards.BAR, fx):
            diff[y0:y1 + 1, x0:x1 + 1] = False
        assert not diff.any(), idx


def test_thumbs_match_cards_and_change_only_text_rows():
    """Each grid thumbnail is its card downscaled (cell mapping and scaling right for all 75), and the English redraw
    touches only the interior's lower part (the text), never the border, shadow or art."""
    import cards
    from PIL import Image
    p = pr()
    for idx in cards.CARDS:
        t, x, y = cards.thumb_cell(idx)
        th = prgfx.palette(p, t)[prgfx.indices(p, t)][y:y + 54, x:x + 40, :3]
        jp = cards.downscale(prgfx.palette(p, idx)[prgfx.indices(p, idx)].astype(np.uint8))
        assert np.abs(jp - th).mean() < 12, idx
    en = {int(r["pr"]): cards.render(p, int(r["pr"]), r) for r in cards.rows()[:15]}
    new = cards.thumb_arrays(p, en)[16]
    diff = new != prgfx.indices(p, 16)
    assert diff.any()
    for k in range(15):
        x, y = 44 * (k % 5) + 1, 58 * (k // 5) + 1
        diff[y + 37:y + 54, x:x + 40] = False   # text rows: the effect starts at card row ~159 -> thumb row ~39
    assert not diff.any()


def test_pr0_dialogs_fit():
    """System dialogs: every record has one English piece, boxes stay on screen and hold their lines, the atlas
    keeps the digits and set 3's rects, and no two drawn pieces overlap."""
    import pr0
    e = open(prgfx.EBOOT, "rb").read()
    lay = pr0.layout(e)
    assert not lay["problems"]
    for v in lay["records"]:
        assert v[12] < pr0.N_PIECES and v[13:20] == [pr0.END] * 7
        assert lay["show"][v[12]], v
        assert 8 <= v[2] and v[2] + v[4] <= 472 and v[2] + 16 + v[10] + lay["rects"][v[12]][2] <= v[2] + v[4] - 16
    assert lay["rects"][0x11][:2] == pr0.DIGITS[:2]
    spans = sorted({(x, y, w) for x, y, w, _h in lay["rects"].values() if w} | set(lay["set3"]), key=lambda s: s[1::-1])
    for (x0, y0, w0), (x1, y1, _w1) in zip(spans, spans[1:]):
        assert y0 != y1 or x0 + w0 <= x1, (x0, y0, w0, x1)
    p = pr()
    arr = pr0.atlas(p, lay)
    x, y, w, h = pr0.DIGITS
    assert (arr[y:y + h, x:x + w] == prgfx.indices(p, 0)[y:y + h, x:x + w]).all()


def test_ride_choice_art():
    """union 1229: every piece has English ink clear of its sprite edges (2 px), drawn only with palette entries
    the Japanese piece used; ring labels stay inside the old label's radius, and the ring band is whole."""
    import ride
    import unionatlas
    d = unionatlas.read(ride.FID)
    gs = unionatlas.groups(d, ride.FID)
    arrs = ride.group_edits(d)
    for r in ride.rows():
        assert r["en"], r
        k = int(r["group"])
        x0, y0, x1, y1 = (int(r[c]) for c in ("x0", "y0", "x1", "y1"))
        pal = unionatlas.palette(d, gs[k])
        old, new = unionatlas.indices(d, gs[k])[y0:y1 + 1, x0:x1 + 1], arrs[k][y0:y1 + 1, x0:x1 + 1]
        src = unionatlas.indices(d, gs[k]) if k in ride.RING_C else old   # rings: + the mirrored band's entries
        assert set(np.unique(new)) <= set(np.unique(src)) | {int(np.argmin(pal[:, 3]))}, r
        ink = pal[new][..., 3] > 0
        if k in ride.RING_C:
            cx, cy, _ = ride.RING_C[k]
            yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
            rr = np.hypot(xx - cx, yy - cy)
            assert rr[ink].max() <= 139.5, r                       # the old label's ink reached r 139.4
            band = (rr >= 95) & (rr <= 103)
            assert ink[band].mean() > 0.99, r                      # the white band is drawn all round
        else:
            assert ink.any() and not ink[:2].any() and not ink[-2:].any() and not ink[:, :2].any() \
                and not ink[:, -2:].any(), r


def _ink(arr, pal, x0, y0, x1, y1):
    return pal[arr[y0:y1 + 1, x0:x1 + 1]][..., 3] > 0


def test_combo_banner():
    """union 1231: 25 titles + readings, the same combos and order as pr 15's names (combos.tsv), each piece has
    ink clear of its sprite's sides (2 px), and the titles' braces pair up."""
    import combo
    import unionatlas
    rows = combo.rows()
    plain = [r for r in gfx.read_tsv(os.path.join(gfx.GFX, "combos.tsv")) if r["id"].endswith(".plain")]
    assert [r["id"] for r in rows] == [r["id"].rsplit(".", 1)[0] for r in plain]
    for r, p in zip(rows, plain):
        assert r["jp"] == p["jp"] and r["en"].replace("{", "").replace("}", "") == p["en"], r
        assert r["en"].count("{") == r["en"].count("}") and r["reading_en"], r
    d = unionatlas.read(combo.FID)
    gs = unionatlas.groups(d, combo.FID)
    arrs = combo.group_edits(d)
    for k, x0, y0, x1, y1, text, kind in combo.items():
        ink = _ink(arrs[k], unionatlas.palette(d, gs[k]), x0, y0, x1, y1)
        assert ink.any() and not ink[:, :2].any() and not ink[:, -2:].any(), (k, text)


def test_eye_art():
    """union 1230: every piece has English ink clear of its sprite edges (2 px); 'clear' pieces are blank."""
    import eye
    import unionatlas
    d = unionatlas.read(eye.FID)
    gs = unionatlas.groups(d, eye.FID)
    arrs = eye.group_edits(d)
    for r in eye.rows():
        k = int(r["group"])
        ink = _ink(arrs[k], unionatlas.palette(d, gs[k]), *(int(r[c]) for c in ("x0", "y0", "x1", "y1")))
        if r["style"] == "clear":
            assert not ink.any(), r
        else:
            assert ink.any() and not ink[:2].any() and not ink[-2:].any() and not ink[:, :2].any() \
                and not ink[:, -2:].any(), r


def test_route_cards():
    """union 319-323: titles = the card screen's route names; the English stays on screen (x < 480) and no
    old-title ink (route colour or grey kana) is left outside the new text."""
    import routecard
    import unionatlas
    names = {r["id"]: r["en"] for r in gfx.read_tsv(os.path.join(gfx.GFX, "cardscreen.tsv"))}
    bgs = routecard.backgrounds()
    for n, fid in enumerate(routecard.FIDS, 1):
        r = routecard.rows()[fid]
        assert r["en"].replace("{", "").replace("}", "") == names[f"title.{n}"], r
        d = unionatlas.read(fid)
        g = unionatlas.groups(d, fid)[0]
        pal = unionatlas.palette(d, g)
        new = routecard.redraw(fid, bgs[fid])
        hi, lo = routecard.text_masks(r["en"], 512, 272)
        text = routecard.down(gfx.Image.fromarray(np.maximum(np.asarray(hi), np.asarray(lo)))) > 0
        xs = np.where(text.any(0))[0]
        assert xs.min() >= 8 and xs.max() < routecard.SCREEN_W - 8, (fid, xs.min(), xs.max())
        import cv2
        old_rgb = pal[unionatlas.indices(d, g)][..., :3]
        colour = routecard.theme(old_rgb)
        left = routecard.title_mask(pal[new][..., :3], colour)          # title-coloured ink in the new card
        pad = cv2.dilate(text.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
        assert (left & ~pad).sum() == 0, (fid, int((left & ~pad).sum()))


def test_union_sprite_roundtrip():
    """MA tile sprites: compose -> decompose gives the texture back wherever a tile sits."""
    import unionatlas
    import unionsprite
    for fid in (1187, 1192, 1197, 1205, 1209):
        d = unionatlas.read(fid)
        h = unionsprite.header(d)
        canvas, cover = unionsprite.compose(d, fid)
        assert cover.sum() == h.tiles * h.tw * h.th, fid   # tiles never overlap
        tex = unionsprite.texture(d, fid)[2]
        assert (unionsprite.decompose(d, canvas, fid) == tex).all(), fid


def test_captions():
    """caption layer (tools/caption.py): same size, sealed, the gzip chunk split kept (1197 drew garbled when it
    moved), every TSV fid redrawn, stamps' extra tiles placed and inked, nothing drawn off the tiles."""
    import caption
    import datasum
    import prgfx
    import unionatlas
    import unionsprite
    assert {int(r["fid"]) for r in caption.rows()} == set(caption.FIDS)
    assert all(gfx.UNION_CUSTOM.get(f) == "caption" for f in caption.FIDS)
    for fid in caption.FIDS:
        d = unionatlas.read(fid)
        new, canvas = caption.redraw(fid)
        assert len(new) == len(d) and datasum.ok(new), fid
        g, g2 = unionatlas.groups(d, fid)[0], unionatlas.groups(new, fid)[0]
        assert [len(c) for c in prgfx.gz_parse(d[g.off:g.end])[1]] == \
               [len(c) for c in prgfx.gz_parse(new[g2.off:g2.end])[1]], fid
        assert (unionsprite.compose(new, fid)[0] == canvas).all(), fid
        old = unionsprite.compose(d, fid)[0]
        assert (canvas != old).sum() > 200, fid                       # something was redrawn
        if fid in caption.STAMPS:
            h = unionsprite.header(new)
            assert h.tiles == 16 and h.pos[-2:] == caption.STAMP_TILES
            assert (canvas[192:224, 384:416] != 0).any(), fid          # the big word uses the new tiles


def test_banner():
    """union 250 / 251: no kanji ink left (every dark pixel where the kanji were is English), changes only inside
    the banner box, the doodles kept, the file size kept."""
    import banner
    import unionatlas
    for fid in banner.FIDS:
        _, pal, old = banner.load(fid)
        new = banner.redraw(fid)
        own, both = banner.inks(fid)
        text = banner.text_alpha(fid, new.shape) > 0.02
        dark = pal[new][..., :3].mean(-1) < banner.DARK
        assert not ((own | both) & dark & ~text).any(), fid
        assert (dark & text).sum() > 500, fid                  # the English is there
        x0, y0, x1, y1 = banner.RECT
        out = np.ones(new.shape, bool)
        out[y0:y1 + 1, x0:x1 + 1] = False
        assert (new[out] == old[out]).all(), fid
        kx0, ky0, kx1, ky1 = banner.KEEP[fid]
        assert (new[ky0:ky1 + 1, kx0:kx1 + 1] == old[ky0:ky1 + 1, kx0:kx1 + 1]).mean() > 0.6, fid
        assert len(banner.edits()[str(fid)]) == len(unionatlas.read(fid))


def test_boot_notices():
    """union 492 / 493: one English line per Japanese line or more, no Japanese ink left, text on screen."""
    import notice
    import unionatlas
    for fid in notice.FIDS:
        _, pal, old = notice.load(fid)
        new = notice.redraw(fid)
        ink = pal[new][..., :3].min(-1) < 250
        ink[:, notice.SCREEN_W:] = False
        m = notice.mask(fid, *new.shape) > 0
        assert ink.any() and not (ink & ~m).any(), fid      # every dark pixel is English ink
        xs = np.where(ink.any(0))[0]
        assert xs.min() >= 20 and xs.max() < notice.SCREEN_W - 20, (fid, xs.min(), xs.max())
        assert (new[:, notice.SCREEN_W:] == old[:, notice.SCREEN_W:]).all()
        assert len(notice.edits()[str(fid)]) == len(unionatlas.read(fid))
