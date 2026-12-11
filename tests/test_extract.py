"""Phase 4: every extracted string re-encodes to the original bytes, and the strings cover all text in the files.

Runs against the ORIGINAL data (work/cpk/sc from tools/unpack.py, the decrypted EBOOT dump); skipped without it.
"""
import glob
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import sctext  # noqa: E402

SC = sorted(glob.glob(str(ROOT / "work/cpk/sc/*.bin")))
ELF = ROOT / "work/re/eboot/EBOOT.ELF"
CODEC = sctext.Codec()


def entries(name):
    return {e["id"]: e for e in json.loads((ROOT / "script" / name).read_text(encoding="utf-8"))["entries"]}


def test_merge_keeps_english(tmp_path):
    import extract
    old = tmp_path / "x.json"
    old.write_text(json.dumps({"entries": [
        {"id": "a", "jp": "あ", "en": "A", "status": "done"},
        {"id": "b", "jp": "い", "en": "B", "status": "done"},
        {"id": "gone", "jp": "う", "en": "C", "status": "done"}]}), encoding="utf-8")
    new = {"entries": [{"id": "a", "jp": "あ"}, {"id": "b", "jp": "え"}, {"id": "n", "jp": "お"}]}
    doc, probs = extract.merge(new, old, force=False)
    got = {e["id"]: (e["en"], e["status"]) for e in doc["entries"]}
    assert got == {"a": ("A", "done"), "b": ("B", "jp-changed"), "n": ("", "todo")}
    assert probs and "vanish" in probs[0]
    assert extract.merge(json.loads(json.dumps(new)), old, force=True)[1] == []


def test_codec_roundtrip_all_words():
    ws = list(range(0, 0x10000))
    assert CODEC.encode(CODEC.decode(ws)) == ws


@pytest.mark.skipif(not SC, reason="sc.cpk not unpacked (tools/unpack.py)")
@pytest.mark.parametrize("path", SC, ids=lambda p: Path(p).name)
def test_sc_roundtrip_and_coverage(path):
    """Write the JSON's jp back over each run's bytes: the file must come out identical (and every run decodes from
    the JSON on disk, so a stale script/ fails too). Then no glyph word may sit outside an extracted run."""
    data = open(path, "rb").read()
    ents = entries(f"sc/{Path(path).stem}.json")
    s, msgs, choices = sctext.sc_strings(data)
    out = bytearray(data)
    fid = Path(path).stem
    runs = [(f"{fid}:m{m[1]:05d}", m[2], m[3]) for m in msgs] + \
           [(f"{fid}:c{c[1]:03d}.{c[2]}", c[3], c[4]) for c in choices]
    assert len(runs) == len(ents)
    for rid, a, e in runs:
        ws = CODEC.encode(ents[rid]["jp"])
        assert len(ws) == (e - a) // 2, rid
        out[0x8000 + a:0x8000 + e] = sctext.pack(ws)
    assert bytes(out) == data
    assert sctext.sc_coverage(data) == []


@pytest.mark.skipif(not ELF.exists(), reason="no decrypted EBOOT dump")
def test_eboot_roundtrip():
    elf = ELF.read_bytes()
    ents = entries("system.json")
    for name, i, p, o, n in sctext.eboot_glyph_strings(elf):
        ws = CODEC.encode(ents[f"eboot:{name}.{i:02d}"]["jp"]) + [0xFFFF]
        assert sctext.pack(ws) == elf[o:o + 2 * n + 2]
    for o, text, room in sctext.eboot_utf8_strings(elf):
        e = ents[f"eboot:u{o:06X}"]
        assert e["jp"].encode("utf-8") + b"\0" == elf[o:o + len(text.encode()) + 1]
        assert e["max"] == room - 1


@pytest.mark.skipif(not ELF.exists(), reason="no decrypted EBOOT dump")
def test_eboot_glyph_blocks_covered():
    """The two pointer tables reach every FFFF-terminated string in their blocks, end to end, with no gap."""
    elf = ELF.read_bytes()
    for name in ("save", "card"):
        strs = sorted((o, n) for t, i, p, o, n in sctext.eboot_glyph_strings(elf) if t == name)
        pos = strs[0][0]
        for o, n in strs:
            assert o == pos, (name, hex(o))
            pos = o + 2 * n + 2
