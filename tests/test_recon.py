"""Recon facts code depends on: script bytecode walk and the file checksum trailer (skipped without work/cpk/)."""
import glob
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import datasum  # noqa: E402
import scvm  # noqa: E402

SC = sorted(glob.glob(str(ROOT / 'work/cpk/sc/*.bin')))


def test_checksum_roundtrip():
    body = bytes(range(256)) * 4
    data = datasum.seal(body + bytes(16))
    assert datasum.ok(data)
    assert not datasum.ok(data[:-1] + bytes([data[-1] ^ 1]))


@pytest.mark.skipif(not SC, reason='sc.cpk not unpacked (tools/unpack.py)')
@pytest.mark.parametrize('path', SC, ids=lambda p: Path(p).name)
def test_sc_file(path):
    d = open(path, 'rb').read()
    assert datasum.ok(d)
    s, problems = scvm.check(d)
    assert problems == []
