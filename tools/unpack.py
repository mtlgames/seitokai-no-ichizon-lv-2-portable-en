"""unpack.py: extract the ISO and its CPKs for analysis (work/iso/, work/cpk/<cpk>/<id>.<ext>).

    python -X utf8 tools/unpack.py            # ISO (skips vo.awb and movies) + every CPK entry
    python -X utf8 tools/unpack.py --magic    # also print a magic histogram per CPK

CPKs here are ITOC-only (files by numeric ID, masked @UTF tables): $SKILL/scripts/cpk.py reads them."""
import collections
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

sys.path.insert(0, str(Path(SKILL) / "scripts"))
import cpk  # noqa: E402
import iso9660  # noqa: E402

ISO = ROOT / "rom" / "Seitokai no Ichizon Lv. 2 Portable (Japan).iso"
SKIP = {"vo.awb", "op.pmf", "ed.pmf", "0000.DNS"}


def ext_of(head):
    if head[:4] == b"MIG.":
        return "gim"
    if head[:4] in (b"@UTF", b"\x1f\x9e\xf3\xf5"):
        return "utf"
    if head[:4] == b"PSMF":
        return "pmf"
    if head[:4] == b"RIFF":
        return "riff"
    a = head[:4]
    if all(32 <= c < 127 for c in a):
        return a.decode().strip().lower() or "bin"
    return "bin"


def unpack_iso():
    out = ROOT / "work" / "iso"
    with open(ISO, "rb") as f:
        for path, lba, size, _ in iso9660.listing(f):
            if os.path.basename(path) in SKIP:
                continue
            dst = out / path.lstrip("/")
            if dst.exists() and dst.stat().st_size == size:
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            f.seek(lba * 2048)
            dst.write_bytes(f.read(size))


def unpack_cpk(name, magic=False):
    src = ROOT / "work" / "iso" / "PSP_GAME" / "USRDIR" / "DATA" / f"{name}.cpk"
    out = ROOT / "work" / "cpk" / name
    out.mkdir(parents=True, exist_ok=True)
    info, ents = cpk.open_cpk(src)
    hist = collections.Counter()
    with open(src, "rb") as f:
        for e in ents:
            f.seek(e.off)
            data = f.read(e.csize)
            ext = ext_of(data[:16])
            hist[ext] += 1
            (out / f"{int(e.name):04d}.{ext}").write_bytes(data)
    if magic:
        print(name, dict(hist))


def main():
    unpack_iso()
    for name in ("sc", "union"):
        unpack_cpk(name, "--magic" in sys.argv)


if __name__ == "__main__":
    main()
