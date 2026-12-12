"""playtest.py: run one agent playtester (docs/playtester-brief.md) as a `claude -p` process, for harnesses with no
subagents (an Orca worker). The agent may only run $SKILL/scripts/play.py, read and write files; it plays from a cold
boot or a start state and appends issues to SESSION/report.md (its final message is saved there too).

    python -X utf8 tools/playtest.py NAME --goal "..." [--state work/states/X.ppst] [--budget 80]
        [--iso build/seitokai2_en.iso] [--model claude-opus-5-5]

SESSION = work/playtest/NAME (must not exist yet). File the report afterwards with
`play.py SESSION --export SESSION/report.md --bugs docs/bugs.md`.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name")
    ap.add_argument("--goal", required=True)
    ap.add_argument("--state")
    ap.add_argument("--budget", type=int, default=80)
    ap.add_argument("--iso", default="build/seitokai2_en.iso")
    ap.add_argument("--model", default="claude-opus-5-5")
    a = ap.parse_args(argv)
    skill = str(SKILL).replace("\\", "/")
    play = f"{skill}/scripts/play.py"
    sess = (ROOT / "work" / "playtest" / a.name)
    if sess.exists():
        sys.exit(f"{sess} exists: pick a new name")
    sess.parent.mkdir(parents=True, exist_ok=True)
    s = sess.relative_to(ROOT).as_posix()
    start = f"python -X utf8 {play} {s} --rom {a.iso}" + (f" --state {a.state}" if a.state else " --wait 2000")
    brief = (ROOT / "docs" / "playtester-brief.md").read_text(encoding="utf-8").replace("$SKILL", skill)
    prompt = f"""{brief}

## Your dispatch
- Working directory: the game repo ({ROOT.as_posix()}). Run play.py exactly as `python -X utf8 {play} ...`
  (other commands are refused).
- ROM: {a.iso}. SESSION: {s}. Start the session with:
    {start}
  {"(a savestate made on this same build: its first screens are current)" if a.state else "(a cold boot)"}
- Goal: {a.goal}
- Turn budget: {a.budget} play.py calls.
- glossary.md has the names; docs/bugs.md, if it exists, lists known bugs.
- Images and files over ~4 KB: read text files in parts (offset/limit); PNGs read fine.
- Append each issue line to {s}/report.md as you find it, and end with the whole report (Route / Issues / Notes).
"""
    cmd = ["claude", "-p", "--model", a.model, "--permission-mode", "dontAsk", "--allowedTools", "Read", "Write",
           f"Bash(python -X utf8 {play}:*)"]
    exe = shutil.which(cmd[0]) or cmd[0]
    r = subprocess.run([exe] + cmd[1:], input=prompt, capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    sess.mkdir(parents=True, exist_ok=True)
    (sess / "final.md").write_text(r.stdout, encoding="utf-8")
    rep = sess / "report.md"
    if not rep.exists() or not rep.read_text(encoding="utf-8").strip():
        rep.write_text(r.stdout, encoding="utf-8")
    print(f"{s}: exit {r.returncode}, {len(r.stdout)} chars; report {rep.relative_to(ROOT).as_posix()}")
    if r.stderr.strip():
        print(r.stderr[-2000:], file=sys.stderr)
    return 0 if r.returncode == 0 and r.stdout.strip() else 1


if __name__ == "__main__":
    sys.exit(main())
