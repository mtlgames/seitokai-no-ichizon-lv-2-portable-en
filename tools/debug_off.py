"""debug_off.py: exit 1 when a built ISO carries the QA-only EBOOT patches (eboot.DEBUG, `build.py --debug`).

    python -X utf8 tools/debug_off.py [build/seitokai2_en.iso]

Decrypts the ISO's signed EBOOT and checks every eboot.DEBUG word still holds its original value. The other debug
tools (tools/debug/warp.py, save.py, textsweep.py) work through the emulator's debugger and change nothing in the
build. release.py runs this as its debug_off step.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import eboot  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    iso = Path(argv[0]) if argv else build.OUT
    elf = eboot.decrypt(build.read_iso_file(iso, "/PSP_GAME/SYSDIR/EBOOT.BIN"))
    bad = [(va, why) for va, old, new, why in eboot.DEBUG if eboot.word(elf, va) != old]
    for va, why in bad:
        print(f"debug patch on at {va:#x}: {why}")
    print(f"{iso.name}: {'DEBUG PATCHES ON' if bad else 'debug off'} ({len(eboot.DEBUG)} checked)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
