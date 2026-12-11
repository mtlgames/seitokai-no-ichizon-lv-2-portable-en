"""Graphics text: pr.bin layouts round-trip, redraws stay inside their resources and slots."""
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


def test_sysmenu_changes_only_inside_item_boxes():
    p = pr()
    old, new = prgfx.indices(p, 12), prgfx.indices(prgfx.replace(p, gfx.pr_edits(p)), 12)
    inside = np.zeros(old.shape, bool)
    for r in gfx.read_tsv(gfx.SYSMENU):
        assert r["style"] in gfx.STYLE and r["align"] in "lrjc", r
        inside[int(r["y0"]):int(r["y1"]) + 1, int(r["x0"]):int(r["x1"]) + 1] = True
    assert not (old != new)[~inside].any()


def test_sysmenu_text_not_squeezed_much():
    for r in gfx.read_tsv(gfx.SYSMENU):
        st = gfx.STYLE[r["style"]]
        f = gfx.ImageFont.truetype(gfx.FONT, st["size"])
        room = int(r["x1"]) - int(r["x0"]) + 1 - st["pad"]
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
