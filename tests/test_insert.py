"""Phase 5: sc re-layout (tools/sclayout.py). Runs against the original sc files (work/cpk/sc); skipped without them."""
import glob
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import datasum  # noqa: E402
import sclayout  # noqa: E402
import sctext  # noqa: E402
import scvm  # noqa: E402

SC = sorted(glob.glob(str(ROOT / "work/cpk/sc/*.bin")))
pytestmark = pytest.mark.skipif(not SC, reason="needs work/cpk/sc (tools/unpack.py)")


@pytest.mark.parametrize("path", SC, ids=[Path(p).stem for p in SC])
def test_identity(path):
    data = Path(path).read_bytes()
    s, msgs, choices = sctext.sc_strings(data)
    same_m = {m[1]: sctext.words(data, 0x8000 + m[2], (m[3] - m[2]) // 2) for m in msgs}
    same_c = {(c[1], c[2]): sctext.words(data, 0x8000 + c[3], (c[4] - c[3]) // 2) for c in choices}
    assert sclayout.relayout(data) == data
    assert sclayout.relayout(data, same_m, same_c) == data


@pytest.mark.parametrize("path", [SC[0], SC[1], SC[7]] if SC else [], ids=["0000", "0001", "0007"])
def test_growth(path):
    """Every message and choice grows by a different amount (some shrink): the file still walks, every table entry
    lands on its own run, and the runs hold the new text."""
    data = Path(path).read_bytes()
    s, msgs, choices = sctext.sc_strings(data)
    new_m = {m[1]: [0x10 + (m[1] % 7)] * (1 + m[1] % 40) + [sctext.LINE] for m in msgs}
    new_c = {(c[1], c[2]): [0x20 + c[2]] * (3 + c[1] % 30) for c in choices}
    out = sclayout.relayout(data, dict(new_m), dict(new_c))
    assert datasum.ok(out) and len(out) % 0x1000 == 0
    t, problems = scvm.check(out)
    assert problems == []
    t, msgs2, choices2 = sctext.sc_strings(out)
    assert len(msgs2) == len(msgs) and len(choices2) == len(choices)
    for m in msgs2:
        assert sctext.words(out, 0x8000 + m[2], (m[3] - m[2]) // 2) == new_m[m[1]]
    for c in choices2:
        assert sctext.words(out, 0x8000 + c[3], (c[4] - c[3]) // 2) == new_c[(c[1], c[2])]
    # everything that is not text is unchanged, in order
    def skeleton(d, ms, cs):
        runs = sorted([(m[2], m[3]) for m in ms] + [(c[3], c[4]) for c in cs])
        sc = scvm.Script(d)
        keep, pos = [], sc.code_start
        for a, e in runs:
            keep.append(d[0x8000 + pos:0x8000 + a])
            pos = e
        keep.append(d[0x8000 + pos:sclayout.code_end(d)])
        return keep
    assert skeleton(out, msgs2, choices2) == skeleton(data, msgs, choices)
