"""Fit every multi-page message onto one page (the backlog bug: it shows page 1 for every continuation page).

    python -X utf8 tools/onepage.py list                 # messages that wrap past 3 lines of 44 letters
    python -X utf8 tools/onepage.py run [--spec claude]  # ask the review agent for one-page rewrites
    python -X utf8 tools/onepage.py apply NAME           # merge the rewrites that fit (work/tl/NAME), print the rest

run sends the style reference, glossary and each message (with 3 lines of context before and after) to
$SKILL/scripts/review_agent.py; the answer (work/qa/onepage/answer.md) is `id<TAB>English` rows. apply keeps only
rewrites that wrap to one page and pass the batch check; rerun `run` for what is left.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import batches  # noqa: E402
import insert  # noqa: E402
from skill import SKILL  # noqa: E402

OUT = ROOT / "work" / "qa" / "onepage"
TL = ROOT / "work" / "tl"

TASK = """
===== task =====
Each message below is too long for the game's text box: the box wraps at 44 letters per line (whole words), 3 lines
per page, so it spills onto a second page. Rewrite each one to fit ONE page: at most about 120 letters, and it must
word-wrap into 3 lines of at most 44 letters. Tighten the wording; keep the meaning, every joke, the speaker's voice,
names and glossary terms (no abbreviations of names or terms). Plain ASCII.
Answer with only TSV rows inside one ```tsv fenced block: id<TAB>new English
"""


def multipage():
    idx = batches.index()
    return [i for i, e in idx.items() if e["kind"] == "msg" and e.get("en")
            and len(insert.pages(insert.wrap(e["en"]))) > 1], idx


def context(idx, i, n=3):
    f, m = i.split(":m")
    k = int(m)
    out = []
    for j in range(k - n, k + n + 1):
        e = idx.get(f"{f}:m{j:05d}")
        if e:
            mark = ">>" if j == k else "  "
            out.append(f"{mark} {e['id']} | {e.get('speaker', '')} | {batches.show_jp(e['jp'])}\n     {e.get('en', '')}")
    return "\n".join(out)


def run(spec):
    ids, idx = multipage()
    parts = [("docs/style-reference.md", ROOT / "docs" / "style-reference.md"), ("glossary.md", ROOT / "glossary.md")]
    text = "".join(f"\n===== {t} =====\n" + p.read_text(encoding="utf8") for t, p in parts) + TASK
    text += "\n===== messages (rewrite the >> line of each block) =====\n"
    text += "\n\n".join(context(idx, i) for i in ids) + "\n"
    OUT.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / "review_agent.py"), spec,
                        "--out", str(OUT / "answer.md")], input=text.encode("utf8"))
    print(f"{len(ids)} messages sent")
    return r.returncode


def apply(name):
    ids, idx = multipage()
    rows = {}
    for ln in (OUT / "answer.md").read_text(encoding="utf8").splitlines():
        i, _, en = ln.partition("\t")
        if i in ids and en.strip():
            rows[i] = en.strip()
    fit = {i: en for i, en in rows.items() if len(insert.pages(insert.wrap(en))) == 1}
    terms = batches.glossary()
    fit = {i: en for i, en in fit.items() if not batches.problems(idx[i], en, terms)}
    (TL / f"{name}.tsv").write_text("".join(f"{i}\n" for i in fit), encoding="utf8", newline="\n")
    (TL / f"{name}.out.tsv").write_text("".join(f"{i}\t{en}\n" for i, en in fit.items()), encoding="utf8",
                                        newline="\n")
    rc = subprocess.call([sys.executable, "-X", "utf8", str(ROOT / "tools" / "batches.py"), "merge", name,
                          "--overwrite"])
    left = [i for i in ids if i not in fit]
    print(f"{len(fit)} merged; {len(left)} still multi-page: {' '.join(left)}")
    return rc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["list", "run", "apply"])
    ap.add_argument("name", nargs="?")
    ap.add_argument("--spec", default="claude")
    a = ap.parse_args()
    if a.cmd == "list":
        ids, _ = multipage()
        print(len(ids), " ".join(ids))
        return 0
    if a.cmd == "run":
        return run(a.spec)
    return apply(a.name)


if __name__ == "__main__":
    sys.exit(main())
