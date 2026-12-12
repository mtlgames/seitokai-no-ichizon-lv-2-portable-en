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
                assert r["style"] in gfx.STYLE and r["align"] in "lrjc", r
                inside[int(r["y0"]):int(r["y1"]) + 1, int(r["x0"]):int(r["x1"]) + 1] = True
        assert not (old != prgfx.indices(new, idx))[~inside].any(), idx


def test_redraw_text_not_squeezed_much():
    for _, r in items():
        st = gfx.STYLE[r["style"]]
        f = gfx.ImageFont.truetype(gfx.FONT, st["size"])
        room = int(r["x1"]) - int(r["x0"]) + 1 - sum(st["pad"])
        assert f.getlength(r["en"]) <= room / 0.7, r   # copyright lines are squeezed; nothing below 70 %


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
