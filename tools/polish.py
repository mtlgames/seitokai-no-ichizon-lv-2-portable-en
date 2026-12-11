"""Polish pass driver: settle docs/polish.md's unticked lines chapter by chapter with the review agent.

    python -X utf8 tools/polish.py run [CH ..] [--jobs 4] [--spec claude]   # ask for a fix/waive per line
    python -X utf8 tools/polish.py apply NAME [CH ..]                        # stage work/tl/NAME, merge, tick

run: for each story chapter file (work/qa/story/chapters/CH.txt) holding unticked polish lines, sends the
style reference, synopsis, glossary, the chapter file and its polish lines to $SKILL/scripts/review_agent.py and
saves the answer to work/qa/polish/CH.md. The answer is TSV rows `id<TAB>fix<TAB>full English line` or
`id<TAB>waive<TAB>reason`.

apply: reads those answers, writes work/tl/NAME.tsv + NAME.out.tsv with every fix, runs `batches.py merge NAME
--overwrite`, then ticks each settled polish line (`[x]` + ` - fixed` or ` - waived: reason`). Lines a fix fails
the batch check on stay unticked and are printed. Re-review the changed chapters afterwards (story_review.py).
"""
import argparse
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

STORY = ROOT / "work" / "qa" / "story"
CHAPTERS = STORY / "chapters"
OUT = ROOT / "work" / "qa" / "polish"
TL = ROOT / "work" / "tl"
POLISH = ROOT / "docs" / "polish.md"
ID = re.compile(r"\b\d{4}:[mc]\d+(?:\.\d+)?\b")
ROW = re.compile(r"^(\d{4}:[mc]\d+(?:\.\d+)?)\t(fix|waive)\t(.+)$")

INSTRUCTIONS = """
===== task =====
You are the project's translation editor. Below are the open "polish" notes a story reviewer left on this chapter
(each: `id - note - suggested: ...`). Settle every one of them, judging against the JP, the chapter context, the
glossary and the style reference:

- fix: write the COMPLETE new English for that id (the whole message, not a fragment). Prefer fixing: voice,
  quirks (Mafuyu says "Mafuyu" for herself, Chizuru's "Ufufu", Kurimu's childish bossiness, Minatsu's tomboy
  slang), jokes, puns and glossary drift must be fixed. Use the suggestion when it is right; improve it when not.
- waive: only when the note is wrong or the current line is already better; give a short reason.

Hard rules for every English line you write:
- Plain ASCII only. No line breaks. `[n]` only where the current English already has it.
- Keep a message to one page: at most ~125 letters (it wraps at 44 letters x 3 lines), unless the current English
  is already longer; never make a long line longer than ~260 letters.
- Choice ids (cNNN.N) hold at most 44 letters. If you change a choice, also fix the message that echoes it (and
  vice versa) so the two match word for word: give both ids.
- Keep glossary spellings exactly; keep honorifics (-senpai, -sensei, -san, -kun, -chan).
- You may add fix rows for other ids of this chapter when a fix needs a matching change there.

Answer with only TSV rows inside one ```tsv fenced block, one row per polish id (plus any extra fixes):
id<TAB>fix<TAB>English
id<TAB>waive<TAB>reason
"""


def unticked():
    """[(line_no, line, first id)] of open polish lines."""
    out = []
    for n, ln in enumerate(POLISH.read_text(encoding="utf8").splitlines()):
        if ln.startswith("- [ ] "):
            ids = ID.findall(ln.split(" - ")[0])
            if ids:
                out.append((n, ln, ids[0]))
    return out


def chapter_of():
    owner = {}
    for p in sorted(CHAPTERS.glob("*.txt")):
        for ln in p.read_text(encoding="utf8").splitlines():
            if ln.startswith(">> "):
                owner[ln[3:].split(" | ")[0].strip()] = p.stem
    return owner


def groups():
    owner, g = chapter_of(), {}
    for n, ln, i in unticked():
        g.setdefault(owner.get(i, "?"), []).append(ln[6:])
    return g


def prompt(ch, items):
    out = []
    for title, p in [("docs/style-reference.md", ROOT / "docs" / "style-reference.md"),
                     ("docs/synopsis.md", ROOT / "docs" / "synopsis.md"),
                     ("glossary.md", ROOT / "glossary.md"),
                     (f"chapter file {ch}.txt (`>> id | speaker | JP` then the current English)", CHAPTERS / f"{ch}.txt")]:
        out.append(f"\n===== {title} =====\n" + p.read_text(encoding="utf8"))
    out.append(INSTRUCTIONS)
    out.append("\n===== polish notes =====\n" + "\n".join(f"- {x}" for x in items) + "\n")
    return "".join(out)


def run_one(ch, items, spec):
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{ch}.md"
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / "review_agent.py"), spec,
                        "--out", str(out)], input=prompt(ch, items).encode("utf8"), capture_output=True)
    ok = r.returncode == 0 and out.exists() and out.stat().st_size > 0
    print(f"{ch}: {len(items)} notes, {'done' if ok else 'FAILED rc=%d' % r.returncode}", flush=True)
    return ok


def answers(chs):
    fixes, waives = {}, {}
    for p in sorted(OUT.glob("*.md")):
        if chs and p.stem not in chs:
            continue
        for ln in p.read_text(encoding="utf8").splitlines():
            m = ROW.match(ln.strip("\r"))
            if m:
                (fixes if m[2] == "fix" else waives)[m[1]] = m[3].strip()
    return fixes, waives


def apply(name, chs):
    fixes, waives = answers(chs)
    idx = {}
    for p in [ROOT / "script" / "system.json"] + sorted((ROOT / "script" / "sc").glob("*.json")):
        for e in json.loads(p.read_text(encoding="utf8"))["entries"]:
            idx[e["id"]] = e
    fixes = {i: en for i, en in fixes.items() if i in idx}
    (TL / f"{name}.tsv").write_text("".join(f"{i}\n" for i in fixes), encoding="utf8", newline="\n")
    (TL / f"{name}.out.tsv").write_text("".join(f"{i}\t{en}\n" for i, en in fixes.items()), encoding="utf8",
                                        newline="\n")
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools" / "batches.py"), "check", name],
                       capture_output=True, text=True, encoding="utf8")
    bad = {ln.split(":")[0] + ":" + ln.split(":")[1] for ln in r.stdout.splitlines() if ID.match(ln)}
    if bad:
        print(r.stdout)
        keep = {i: en for i, en in fixes.items() if i not in bad}
        (TL / f"{name}.tsv").write_text("".join(f"{i}\n" for i in keep), encoding="utf8", newline="\n")
        (TL / f"{name}.out.tsv").write_text("".join(f"{i}\t{en}\n" for i, en in keep.items()), encoding="utf8",
                                            newline="\n")
        fixes = keep
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools" / "batches.py"), "merge", name,
                        "--overwrite"], capture_output=True, text=True, encoding="utf8")
    print(r.stdout.strip())
    if r.returncode:
        return 1
    lines = POLISH.read_text(encoding="utf8").splitlines()
    owner = chapter_of()
    ticked = 0
    for n, ln, i in unticked():
        if chs and owner.get(i) not in chs:
            continue
        if i in fixes:
            lines[n] = "- [x] " + ln[6:] + " - fixed"
        elif i in waives and i not in bad:
            lines[n] = "- [x] " + ln[6:] + f" - waived: {waives[i]}"
        else:
            continue
        ticked += 1
    POLISH.write_text("\n".join(lines) + "\n", encoding="utf8", newline="\n")
    left = len(unticked())
    print(f"{len(fixes)} lines merged, {ticked} polish lines ticked, {left} open; check failures: {sorted(bad)}")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "apply", "todo"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--spec", default="claude")
    a = ap.parse_args()
    g = groups()
    if a.cmd == "todo":
        for ch, items in sorted(g.items()):
            print(ch, len(items))
        return 0
    if a.cmd == "apply":
        return apply(a.args[0], set(a.args[1:]))
    chs = a.args or sorted(c for c in g if c != "?")
    with ThreadPoolExecutor(a.jobs) as ex:
        res = list(ex.map(lambda c: run_one(c, g.get(c, []), a.spec), [c for c in chs if g.get(c)]))
    return 0 if all(res) else 1


if __name__ == "__main__":
    sys.exit(main())
