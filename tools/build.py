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


def collect_edits():
    """-> ({cpk name: {file id str: bytes}}, {iso path: bytes}). Empty until insertion exists (phase 7)."""
    return {name: {} for name in CPKS}, {}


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


def sha1(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--identity", action="store_true", help="unpack and repack every CPK with no edits; must match the dump")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    check_rom.check()
    t = time.time()
    if a.identity:
        out = build(a.out, {name: {} for name in CPKS}, {}, force_cpks=CPKS)
    else:
        out = build(a.out, *collect_edits())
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
