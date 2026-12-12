"""build.py: build the English ISO from the pinned dump.

    python -X utf8 tools/build.py                 # -> build/seitokai2_en.iso
    python -X utf8 tools/build.py --identity      # no edits; exit 1 unless the output is byte-identical to the dump

Steps: check rom.sha1, read the CPKs from the ISO, rebuild each CPK that has replaced files (tools/cpk.py, ITOC
layout regenerated), swap the changed files into a copy of the ISO (tools/iso9660.py: in place if they fit their
sectors, else appended). Later phases fill collect_edits() (script insertion, graphics, EBOOT)."""
import argparse
import hashlib
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_rom  # noqa: E402
import cpk  # noqa: E402
import iso9660  # noqa: E402

ISO = ROOT / "rom" / "Seitokai no Ichizon Lv. 2 Portable (Japan).iso"
OUT = ROOT / "build" / "seitokai2_en.iso"
DATA = "/PSP_GAME/USRDIR/DATA"
CPKS = ("sc", "union")


def read_iso_file(iso, path):
    with open(iso, "rb") as f:
        for p, lba, size, _ in iso9660.listing(f):
            if p == path:
                f.seek(lba * 2048)
                return f.read(size)
    raise KeyError(path)


def collect_edits(marker=False, qa=None, debug=False):
    """-> ({cpk name: {file id str: bytes}}, {iso path: bytes}): sc files and lt.bin from tools/insert.py, the
    EBOOT patched (tools/eboot.py) and re-signed. The built sc files also go to build/sc (tools/debug/warp.py)."""
    import eboot
    import insert
    sc, lt, ins = insert.insert(marker, insert.parse_qa(qa))
    scdir = ROOT / "build" / "sc"
    scdir.mkdir(parents=True, exist_ok=True)
    for k, v in sc.items():
        (scdir / f"{int(k):04d}.bin").write_bytes(v)
    elf = eboot.decrypt(read_iso_file(ISO, "/PSP_GAME/SYSDIR/EBOOT.BIN"))
    eboot.LOG.clear()
    elf = eboot.patch(elf, [len(sc[str(i)]) for i in range(32)])
    elf = eboot.patch_strings(elf, ins.glyph, ins.utf8)
    elf = eboot.patch_nameplates(elf)   # backlog: whole English speaker names
    if not marker:   # the system dialogs: records + piece rects that go with gfx.pr_edits' pr 0 atlas
        import pr0
        elf = pr0.patch(elf)
    if debug:
        elf = eboot.patch_debug(elf)
    print(f"{len(sc)} sc files (largest {max(len(v) for v in sc.values()):#x}), {len(ins.pairs.ids)} letter pairs")
    iso = {f"{DATA}/lt.bin": lt, "/PSP_GAME/SYSDIR/EBOOT.BIN": eboot.sign(elf)}
    if not marker:   # graphics text (tools/gfx.py): pr.bin images replaced in place, resealed
        import gfx
        import prgfx
        pr = read_iso_file(ISO, f"{DATA}/pr.bin")
        iso[f"{DATA}/pr.bin"] = prgfx.replace(pr, gfx.pr_edits(pr))
        import edmovie   # the staff-credits movie in English (ffmpeg + libx264; cached in build/ed_en_*.pmf)
        iso[f"{DATA}/ed.pmf"] = edmovie.english_pmf(read_iso_file(ISO, edmovie.PATH))
        import opmovie   # the opening movie's handwritten quote in English (cached in build/op_en_*.pmf)
        iso[f"{DATA}/op.pmf"] = opmovie.english_pmf(read_iso_file(ISO, opmovie.PATH))
    if ins.sfo:
        import sfo
        param = read_iso_file(ISO, "/PSP_GAME/PARAM.SFO")
        for key, text in ins.sfo.items():
            param = sfo.set_str(param, key, text)
        iso["/PSP_GAME/PARAM.SFO"] = param
    union = {}
    if not marker:   # union.cpk menu atlases (tools/unionatlas.py), re-packed in place
        import gfx
        union = gfx.union_edits()
    return {"sc": sc, "union": union}, iso


def build(out, cpk_edits, iso_edits, force_cpks=(), work=ROOT / "build" / "tmp"):
    """force_cpks: rebuild these CPKs and put them back even with no edits (the identity build)."""
    repl = dict(iso_edits)
    work.mkdir(parents=True, exist_ok=True)
    for name, files in cpk_edits.items():
        if not files and name not in force_cpks:
            continue
        src = work / f"{name}.cpk"
        src.write_bytes(read_iso_file(ISO, f"{DATA}/{name}.cpk"))
        repl[f"{DATA}/{name}.cpk"] = cpk.rebuild(str(src), files)
    out.parent.mkdir(parents=True, exist_ok=True)
    iso9660.patch(str(ISO), str(out), repl)
    return out


def writes_log(iso):
    """The EBOOT write log saved beside a built ISO (romdiff format: OFFSET ORIG_HEX NEW_HEX writer)."""
    return iso.with_name(iso.stem + ".eboot-writes.txt")


def sha1(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--identity", action="store_true", help="unpack and repack every CPK with no edits; must match the dump")
    ap.add_argument("--marker", action="store_true", help="untranslated lines become `<id> The quick brown fox...`")
    ap.add_argument("--qa", action="append", metavar="ID=TEXT",
                    help="test override for one string (TEXT = literal, TORTURE = all ASCII, FILL:N = N letters)")
    ap.add_argument("--debug", action="store_true", help="QA-only EBOOT patches (eboot.DEBUG): never release this")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    check_rom.check()
    t = time.time()
    if a.identity:
        out = build(a.out, {name: {} for name in CPKS}, {}, force_cpks=CPKS)
    else:
        out = build(a.out, *collect_edits(a.marker, a.qa, a.debug))
    import eboot
    writes_log(out).write_text(eboot.log_text() if not a.identity else "", encoding="utf-8")
    got = sha1(out)
    print(f"{out.relative_to(ROOT)}  {out.stat().st_size} bytes  sha1 {got}  ({time.time() - t:.1f}s)")
    if a.identity:
        want = sha1(ISO)
        if got != want:
            sys.exit(f"identity build differs from the dump ({want})")
        print("identity: byte-identical to the dump")
    return 0


if __name__ == "__main__":
    sys.exit(main())
