"""Base checks: the pinned dump matches rom.sha1 (skipped without rom/)."""
import hashlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _pinned():
    for line in (ROOT / "rom.sha1").read_text().splitlines():
        if line and not line.startswith("#"):
            sha, name = line.split(None, 1)
            yield sha, ROOT / name.lstrip("*")


@pytest.mark.slow
@pytest.mark.parametrize("sha,path", list(_pinned()))
def test_dump_matches_sha1(sha, path):
    if not path.exists():
        pytest.skip("no dump")
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    assert h.hexdigest() == sha


def test_sha1_file_has_entry():
    assert list(_pinned())
