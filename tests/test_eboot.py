"""Phase 5: EBOOT decrypt / patch / re-sign (tools/eboot.py). Needs the dump (rom/) and pyeboot."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import eboot  # noqa: E402

pytest.importorskip("pyeboot")
pytestmark = pytest.mark.skipif(not build.ISO.exists(), reason="needs the dump in rom/")
SC = sorted((ROOT / "work/cpk/sc").glob("*.bin"))


@pytest.fixture(scope="module")
def elf():
    return eboot.decrypt(build.read_iso_file(build.ISO, "/PSP_GAME/SYSDIR/EBOOT.BIN"))


def test_decrypt_matches_ppsspp_dump(elf):
    dump = ROOT / "work/re/eboot/EBOOT.ELF"
    if dump.exists():
        assert dump.read_bytes()[:len(elf)] == elf


def test_sc_table_matches_cpk_layout(elf):
    """The original table is the ID-order layout of the original files: patch() with their sizes changes nothing."""
    sizes = [p.stat().st_size for p in SC]
    assert len(sizes) == 32
    assert eboot.patch(elf, sizes) == elf


def test_sign_roundtrip(elf):
    patched = eboot.patch(elf, [0x1C2000] + [p.stat().st_size for p in SC[1:]])
    assert eboot.word(patched, eboot.SCRIPT_BUF) == eboot.LUI_A0 | 0x1D
    assert eboot.sc_table(patched)[1][0] == 0x1C2000 // 0x800
    signed = eboot.sign(patched)
    assert signed[:4] == b"~PSP"
    assert eboot.decrypt(signed) == patched


def test_shipped_strings_fit(elf):
    """The shipped system.json English fits the EBOOT string pool (card titles + save labels share 1562 bytes)."""
    import insert
    ins = insert.Inserter(False)
    ins.system()
    eboot.patch_strings(elf, ins.glyph, ins.utf8)   # raises ValueError past the pooled room


def test_strings_identity_and_repack(elf):
    """patch_strings with each string's own words changes nothing; new words repack the table, pointers follow."""
    import sctext
    items = sctext.eboot_glyph_strings(elf)
    same = {(nm, i): list(sctext.words(elf, o, n)) for nm, i, p, o, n in items}
    assert eboot.patch_strings(elf, same, {}) == elf
    new = eboot.patch_strings(elf, {("save", 0): [0x200, 0x201], ("card", 5): [0x202]}, {0x128DF0: b"Game data"})
    got = {(nm, i): list(sctext.words(new, o, n)) for nm, i, p, o, n in sctext.eboot_glyph_strings(new)}
    assert got[("save", 0)] == [0x200, 0x201] and got[("card", 5)] == [0x202]
    assert all(got[k] == v for k, v in same.items() if k not in (("save", 0), ("card", 5)))
    assert new[0x128DF0:0x128DF0 + 10] == b"Game data\0"
    with pytest.raises(ValueError):
        eboot.patch_strings(elf, {("save", 1): [0x200] * 2000})
    # card titles past their own 0x4FA bytes spill into the room the (never drawn) save labels leave
    short = {("save", i): [0x200] for i in range(13)}
    long = {("card", i): [0x201] * 8 for i in range(81)}            # 81 x 18 bytes > 0x4FA
    new = eboot.patch_strings(elf, {**short, **long}, {})
    got = {(nm, i): list(sctext.words(new, o, n)) for nm, i, p, o, n in sctext.eboot_glyph_strings(new)}
    assert all(got[k] == v for k, v in {**short, **long}.items())
