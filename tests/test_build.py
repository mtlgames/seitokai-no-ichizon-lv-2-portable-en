"""Phase 3 identity build: CPK and ISO repack with no edits is byte-identical; ITOC rebuild handles growth."""
import hashlib
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import cpk  # noqa: E402

needs_rom = pytest.mark.skipif(not build.ISO.exists(), reason="no dump")


def _cpk(tmp_path, name):
    p = tmp_path / f"{name}.cpk"
    p.write_bytes(build.read_iso_file(build.ISO, f"{build.DATA}/{name}.cpk"))
    return p


def test_itoc_roundtrip_synthetic():
    sizes = {0: (0x800, 0x800), 1: (0xFFFF, 0xFFFF), 2: (0x10000, 0x10000), 5: (300, 300)}
    blk, nl, nh = cpk.build_itoc(sizes)
    assert blk[:4] == b"ITOC" and struct.unpack_from("<I", blk, 8)[0] == len(blk) - 16
    assert (nl, nh) == (3, 1)
    it = cpk.Utf(blk, 16)
    row = it.rows[0]
    assert (row["FilesL"], row["FilesH"]) == (3, 1)
    got = {}
    for k in ("DataL", "DataH"):
        for r in cpk.Utf(it.b, row[k][1]).rows:
            got[r["ID"]] = (r["FileSize"], r["ExtractSize"])
    assert got == sizes


@needs_rom
def test_sc_cpk_identity(tmp_path):
    p = _cpk(tmp_path, "sc")
    assert cpk.rebuild(str(p), {}) == p.read_bytes()


@needs_rom
def test_sc_cpk_growth_moves_file_to_datah(tmp_path):
    p = _cpk(tmp_path, "sc")
    _, ents = cpk.open_cpk(str(p))
    small = next(e for e in ents if e.csize < 0x10000)
    grown = bytes(range(256)) * 300 + b"x"  # 76801 bytes: crosses 64 KB, not Align-sized
    out = tmp_path / "out.cpk"
    out.write_bytes(cpk.rebuild(str(p), {small.name: grown}))
    info, ents2 = cpk.open_cpk(str(out))
    assert [e.id for e in ents2] == [e.id for e in ents]
    data = out.read_bytes()
    orig = p.read_bytes()
    for a, b in zip(ents, ents2):
        if a.name == small.name:
            assert data[b.off:b.off + b.csize] == grown
        else:
            assert data[b.off:b.off + b.csize] == orig[a.off:a.off + a.csize]
        assert b.off % info["Align"] == 0
    assert info["ContentSize"] == len(data) - info["ContentOffset"]
    # rebuilding the grown archive with no edits is stable
    assert cpk.rebuild(str(out), {}) == data


@pytest.mark.slow
@needs_rom
def test_union_cpk_identity(tmp_path):
    p = _cpk(tmp_path, "union")
    assert cpk.rebuild(str(p), {}) == p.read_bytes()


@pytest.mark.slow
@needs_rom
def test_iso_identity_build(tmp_path):
    out = build.build(tmp_path / "id.iso", {n: {} for n in build.CPKS}, {}, force_cpks=build.CPKS, work=tmp_path)
    assert build.sha1(out) == build.sha1(build.ISO)


@needs_rom
def test_grown_file_is_appended_to_iso(tmp_path):
    """A CPK that outgrows its sectors goes to the end of the image and the directory record follows it."""
    p = _cpk(tmp_path, "sc")
    _, ents = cpk.open_cpk(str(p))
    big = cpk.rebuild(str(p), {ents[0].name: b"\0" * (ents[0].csize + 0x10000)})
    out = build.build(tmp_path / "g.iso", {}, {f"{build.DATA}/sc.cpk": big}, work=tmp_path)
    assert build.read_iso_file(out, f"{build.DATA}/sc.cpk") == big
    assert build.read_iso_file(out, f"{build.DATA}/lt.bin") == build.read_iso_file(build.ISO, f"{build.DATA}/lt.bin")
    assert hashlib.sha1(build.read_iso_file(out, "/PSP_GAME/SYSDIR/EBOOT.BIN")).digest() == hashlib.sha1(
        build.read_iso_file(build.ISO, "/PSP_GAME/SYSDIR/EBOOT.BIN")).digest()
