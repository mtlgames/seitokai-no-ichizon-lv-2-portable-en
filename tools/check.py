"""check.py: the repo's one-command check (tests + text lint). The pre-commit hook runs it.

    python -X utf8 tools/check.py            # fast tests (ROM tests skip when rom/ is absent)
    python -X utf8 tools/check.py --slow     # also the slow tests (full rebuilds) and a fresh build + romcheck.py

Exit code is pytest's, then each later gate's (lint, width gate, batch check) once it exists."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(args):
    return subprocess.call([sys.executable, "-X", "utf8", *args], cwd=ROOT)


def main():
    args = ["-m", "pytest", "-q", str(ROOT / "tests")]
    if "--slow" not in sys.argv:
        args += ["-m", "not slow"]
    rc = run(args)
    if rc:
        return rc
    # width gate: every text group has a measured box (docs/boxes.tsv) and no English runs past it
    rc = run([str(ROOT / "tools" / "boxes_export.py")])
    if rc:
        return rc
    rc = run([str(ROOT / "tools" / "boxes.py"), "work/boxes_text.tsv", "docs/boxes.tsv"])
    if rc:
        return rc
    for extra in ("lint.py", "batches.py"):
        tool = ROOT / "tools" / extra
        if tool.exists():
            rc = run([str(tool)] + (["check"] if extra == "batches.py" else []))
            if rc:
                return rc
    if "--slow" in sys.argv:
        # ROM-level gate on a fresh build: nothing changed outside the allowed files, leaves and EBOOT ranges
        out = ROOT / "build" / "check" / "seitokai2_en.iso"
        # then no message left Japanese in the sc files that build wrote (build/sc; jp_left.py is noise on the pair font)
        rc = (run([str(ROOT / "tools" / "build.py"), "--out", str(out)]) or run([str(ROOT / "tools" / "romcheck.py"), str(out)])
              or run([str(ROOT / "tools" / "markercheck.py"), "--built", str(ROOT / "build" / "sc")]))
        if rc:
            return rc
    return 0


if __name__ == "__main__":
    sys.exit(main())
