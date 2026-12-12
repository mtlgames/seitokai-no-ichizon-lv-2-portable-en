"""ed.pmf (credits movie, tools/edmovie.py): the muxer, the GOP index and the credits table."""
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build  # noqa: E402
import edmovie  # noqa: E402
import gfx  # noqa: E402

needs_rom = pytest.mark.skipif(not build.ISO.exists(), reason="no dump")


@pytest.fixture(scope="module")
def orig():
    return build.read_iso_file(build.ISO, edmovie.PATH)


@needs_rom
def test_remux_of_the_original_video_is_byte_identical(orig):
    """The muxer's rules (GOP-start packs, PTS on frames 16/32/48, header stuffing, padding, the 0xBF index)
    reproduce the original file exactly from its own access units."""
    aus = edmovie.access_units(edmovie.video_es(orig))
    assert len(aus) == edmovie.NFRAMES
    assert edmovie.mux(orig, aus, verbatim=False) == orig
    assert edmovie.mux(orig, aus) == orig
    assert edmovie.check(orig, orig) == []


@needs_rom
def test_layout(orig):
    pk = edmovie.packs(orig)
    gp = edmovie.gops(pk)
    assert len(pk) == 8100 and len(gp) == 32
    counts = []
    for p0 in gp:
        idx = [pk[p0][0][pay:o + ln] for s, o, ln, pay in pk[p0][1] if s == 0xBF][0]
        counts.append(struct.unpack(">H", idx[16:18])[0])
    assert counts == [edmovie.GOP_FRAMES] * 31 + [29]


@needs_rom
def test_oversized_gop_is_refused(orig):
    aus = edmovie.access_units(edmovie.video_es(orig))
    aus[1] = aus[1] + b"\0" * 60000          # GOP 0 cannot hold this
    with pytest.raises(AssertionError, match="do not fit"):
        edmovie.mux(orig, aus, verbatim=False)


def test_timestamp_encoding():
    for v in (0, 90000, 5582487, (1 << 33) - 1):
        assert edmovie.pts_of(edmovie.ts(3, v)) == v


def test_credits_table():
    rows = gfx.read_tsv(edmovie.TSV)
    cards = {int(r["card"]) for r in rows}
    assert cards == set(range(edmovie.NCARDS + 1))
    for r in rows:
        assert r["style"] in ("role", "name", "cast", "copy"), r
        assert r["en"] and all(ord(c) < 0x3000 for c in r["en"]), r      # no Japanese left
        assert (r["style"] == "cast") == ("|" in r["en"]) == ("|" in r["jp"]), r
