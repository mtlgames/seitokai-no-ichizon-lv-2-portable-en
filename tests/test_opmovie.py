"""op.pmf (opening movie, tools/opmovie.py): layout of the container, the re-mux, the quote table and model."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build  # noqa: E402
import edmovie  # noqa: E402
import gfx  # noqa: E402
import opmovie  # noqa: E402

needs_rom = pytest.mark.skipif(not build.ISO.exists(), reason="no dump")


@pytest.fixture(scope="module")
def orig():
    return build.read_iso_file(build.ISO, opmovie.PATH)


@needs_rom
def test_layout(orig):
    aus = edmovie.access_units(edmovie.video_es(orig))
    assert len(aus) == opmovie.NFRAMES
    gp = edmovie.gops(edmovie.packs(orig))
    assert len(gp) == 22
    assert sum(len(a) for a in aus[:opmovie.EDIT]) > 0 and edmovie.idr(aus[opmovie.EDIT])   # GOP 2 opens at EDIT


@needs_rom
def test_remux_keeps_untouched_gops_and_is_valid(orig):
    aus = edmovie.access_units(edmovie.video_es(orig))
    assert edmovie.mux(orig, aus) == orig
    assert opmovie.check(orig, orig) == []
    # the full re-mux (op.pmf's muxer also stalls video in static stretches, which mux does not model) still
    # gives a valid file: same packs / SCRs / audio, index sizes, every GOP on an I frame
    assert edmovie.check(orig, edmovie.mux(orig, aus, verbatim=False), opmovie.NFRAMES) == []


def test_text_table():
    t = opmovie.texts()
    assert set(t) == {"line1", "line2", "shotA", "shotB"}
    assert all(t.values())
    assert gfx.read_tsv(opmovie.TSV)[1]["en"] == "That is the first step to knowing the world!"


def test_quote_table_covers_the_quote():
    blank = {0, 6, 16}                       # pure white frames between the shots
    assert set(opmovie.QUOTE) | blank == set(range(opmovie.STATIC + 1))
    assert max(opmovie.BLOCKS) < opmovie.EDIT and max(opmovie.BOARD) < opmovie.EDIT


def test_english_layout_fits():
    ink = opmovie.layout_ink()
    ys, xs = np.nonzero(ink > 0.2)
    x0, x1 = xs.min() / opmovie.SS, xs.max() / opmovie.SS
    assert 35 <= x0 and x1 <= 445, (x0, x1)       # within the Japanese lines' span (x 39-441)
    for k in opmovie.SHOTS:
        s = opmovie.shot_ink(k)
        xs = np.nonzero(s.max(0) > 0.2)[0]
        assert xs.min() >= 4 and xs.max() <= opmovie.W - 4, k
