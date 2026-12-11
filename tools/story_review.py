"""Story pass driver (references/translation.md §Review), for harnesses without subagents.

    python -X utf8 tools/story_review.py run [CH ..] [--jobs 4] [--spec claude]   # review todo (or named) chapters
    python -X utf8 tools/story_review.py parse [CH ..]                            # reports -> verdicts, findings

run: builds each prompt (docs/story-reviewer-brief.md + synopsis + style reference + glossary + the chapter file),
runs $SKILL/scripts/review_agent.py SPEC --out work/qa/story/reports/<ch>.md, up to --jobs at once. With no
chapter names it takes the todo list from qa_gate.py.

parse: for each report writes work/qa/story/verdicts/<ch>.tsv (`ch<TAB>ok|issue<TAB>note`; `fixed` instead of ok
when --fixed), appends new Minors to docs/polish.md (`- [ ] id - note`, deduped by line), and writes every
Critical/Important finding to work/qa/story/findings.tsv (ch, severity, id, text) for fixing.
"""
import argparse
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
REPORTS = STORY / "reports"
VERDICTS = STORY / "verdicts"
MANIFEST = STORY / "manifest.tsv"
POLISH = ROOT / "docs" / "polish.md"
FINDINGS = STORY / "findings.tsv"


def todo():
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / "qa_gate.py"), "todo",
                        str(MANIFEST), str(VERDICTS), "--size", "1"], capture_output=True, text=True,
                       encoding="utf8")
    names = []
    for line in r.stdout.splitlines():
        for tok in re.findall(r"[\w-]+", line):
            if (CHAPTERS / f"{tok}.txt").exists() and tok not in names:
                names.append(tok)
    return names


REREVIEW = """
===== re-review =====
This chapter was reviewed before and its Critical/Important findings (listed below) were fixed in the script; the
chapter file above already has the fixes. Its Minors went to the polish pass. In this pass:
- Check each fix below reads right in context. Flag a fix only if it is still wrong or broke the lines around it.
- Report any other Critical/Important problem only if it is clear-cut; borderline taste calls are Minor.
- Under ### Minor write `- none` (Minors are collected once, in the first pass).
Previous findings:
"""


def prompt(ch, rereview=False):
    parts = [("docs/story-reviewer-brief.md", ROOT / "docs" / "story-reviewer-brief.md"),
             ("docs/synopsis.md", ROOT / "docs" / "synopsis.md"),
             ("docs/style-reference.md", ROOT / "docs" / "style-reference.md"),
             ("glossary.md", ROOT / "glossary.md"),
             (f"chapter file {ch}.txt", CHAPTERS / f"{ch}.txt")]
    out = []
    for title, p in parts:
        out.append(f"\n===== {title} =====\n" + p.read_text(encoding="utf8"))
    rep = REPORTS / f"{ch}.md"
    if not rep.exists():  # an interrupted run already moved it aside
        rep = REPORTS / f"{ch}.prev.md"
    if rereview and rep.exists():
        sec = sections(rep.read_text(encoding="utf8"))
        prev = [f"- [{s}] {b}" for s in ("Critical", "Important") for b in bullets(sec.get(s, []))]
        out.append(REREVIEW + ("\n".join(prev) or "- none (only other chapters' fixes touched this file)") + "\n")
    out.append("\n===== end of inputs =====\nWrite the report now, in the layout the brief gives.\n")
    return "".join(out)


def run_one(ch, spec, rereview=False):
    REPORTS.mkdir(parents=True, exist_ok=True)
    out = REPORTS / f"{ch}.md"
    text = prompt(ch, rereview)
    if out.exists():
        out.replace(REPORTS / f"{ch}.prev.md")  # prompt() above already read it
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / "review_agent.py"), spec,
                        "--out", str(out)], input=text.encode("utf8"), capture_output=True)
    ok = r.returncode == 0 and out.exists() and out.stat().st_size > 0
    print(f"{ch}: {'done' if ok else 'FAILED rc=%d' % r.returncode}", flush=True)
    return ch, ok


def sections(text):
    sec, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"#{2,4}\s*(Critical|Important|Minor|Assessment)\b", line.strip(), re.I)
        if m:
            cur = m.group(1).capitalize()
            sec.setdefault(cur, [])
            continue
        if cur:
            sec[cur].append(line)
    return sec


def bullets(lines):
    out, cur = [], None
    for line in lines:
        if re.match(r"\s*[-*]\s+", line):
            if cur:
                out.append(cur)
            cur = re.sub(r"^\s*[-*]\s+", "", line).strip()
        elif cur is not None and line.strip():
            cur += " " + line.strip()
    if cur:
        out.append(cur)
    return [b for b in out if b.lower().strip(" .`") not in ("none", "")]


def parse(chs, fixed):
    VERDICTS.mkdir(parents=True, exist_ok=True)
    polish = POLISH.read_text(encoding="utf8") if POLISH.exists() else (
        "# Polish pass\n\nMinor findings deferred to one pass before release (references/translation.md §Review).\n"
        "Tick each `[x]`, fixed or `waived: reason`.\n\n")
    have = set(polish.splitlines())
    rows = []
    if FINDINGS.exists():
        keep = {c for c in chs}
        rows = [r for r in FINDINGS.read_text(encoding="utf8").splitlines()[1:] if r.split("\t")[0] not in keep]
    added = 0
    for ch in chs:
        rep = REPORTS / f"{ch}.md"
        if not rep.exists():
            print(f"{ch}: no report")
            continue
        sec = sections(rep.read_text(encoding="utf8"))
        a = " ".join(l.strip() for l in sec.get("Assessment", []) if l.strip()).strip("`* ")
        m = re.match(r"(ok|issue)\b\W*(.*)", a, re.I)
        if not m:
            print(f"{ch}: assessment unreadable: {a[:80]!r}")
            continue
        word = m.group(1).lower()
        crit, imp = bullets(sec.get("Critical", [])), bullets(sec.get("Important", []))
        if word == "ok" and (crit or imp):
            word = "issue"
        if word == "ok" and fixed:
            word = "fixed"
        note = m.group(2).replace("\t", " ")[:300]
        (VERDICTS / f"{ch}.tsv").write_text(f"{ch}\t{word}\t{note}\n", encoding="utf8", newline="\n")
        for sev, items in (("Critical", crit), ("Important", imp)):
            for b in items:
                fid = b.split(" ")[0].strip("`")
                rows.append(f"{ch}\t{sev}\t{fid}\t{b.replace(chr(9), ' ')}")
        for b in bullets(sec.get("Minor", [])):
            line = f"- [ ] {b.replace(chr(10), ' ')}"
            if line not in have:
                polish += line + "\n"
                have.add(line)
                added += 1
        print(f"{ch}: {word} ({len(crit)} critical, {len(imp)} important)")
    POLISH.write_text(polish, encoding="utf8", newline="\n")
    FINDINGS.write_text("ch\tseverity\tid\ttext\n" + "".join(r + "\n" for r in rows), encoding="utf8", newline="\n")
    print(f"{added} minors added to docs/polish.md; {len(rows)} critical/important in {FINDINGS.relative_to(ROOT)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "parse", "todo"])
    ap.add_argument("chapters", nargs="*")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--spec", default="claude")
    ap.add_argument("--fixed", action="store_true",
                    help="run: re-review with the previous findings; parse: write `fixed` for an ok re-review")
    a = ap.parse_args()
    chs = a.chapters or (todo() if a.cmd != "parse" else
                         sorted(p.stem for p in REPORTS.glob("*.md") if not p.stem.endswith(".prev")))
    if a.cmd == "todo":
        print(" ".join(chs))
        return 0
    if a.cmd == "parse":
        parse(chs, a.fixed)
        return 0
    with ThreadPoolExecutor(a.jobs) as ex:
        res = list(ex.map(lambda c: run_one(c, a.spec, a.fixed), chs))
    bad = [c for c, ok in res if not ok]
    print(f"{len(res) - len(bad)} done, {len(bad)} failed: {' '.join(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
