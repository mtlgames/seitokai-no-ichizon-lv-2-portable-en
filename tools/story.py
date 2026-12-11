"""Story-pass chapter files (references/translation.md §Review): script/ -> work/qa/story/chapters/*.txt.

    python -X utf8 tools/story.py [--size 400]

One file per reviewer run, in story order: each sc file is a chapter (docs/synopsis.md); a chapter longer than
--size entries is cut into parts (NNNN-pKK.txt, cut at a speaker change near the size), and the short card events
(sc/0007-0031) are grouped into parts of about --size entries (events-pKK.txt). system.json is left out (menus, CG
titles, save dialogs: reviewed by tools/system_review.py). Entry format:
    >> id | speaker | JP
       EN
Choices are marked [choice] and sit after the message they follow. Rerun after every script edit, then
`qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"`.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from batches import SPEAKERS  # noqa: E402

OUT = ROOT / "work" / "qa" / "story" / "chapters"
EVENTS_FROM = 7


def entries(path):
    out = []
    for e in json.loads(path.read_text(encoding="utf8"))["entries"]:
        jp = e["jp"].replace("[n]", " / ").strip(" /")
        if not jp.strip():
            continue
        spk = "[choice]" if e["kind"] == "choice" else SPEAKERS.get(e.get("speaker") or "(none)", e.get("speaker"))
        out.append((e["id"], spk, jp, e.get("en", "")))
    return out


def fmt(rows):
    return "".join(f">> {i} | {s} | {jp}\n   {en}\n" for i, s, jp, en in rows)


def cut(rows, size):
    """Parts of about size rows, each cut where the speaker changes."""
    parts, cur = [], []
    for r in rows:
        if len(cur) >= size and r[1] != cur[-1][1] and len(rows) - sum(map(len, parts)) - len(cur) > size // 4:
            parts.append(cur)
            cur = []
        cur.append(r)
    if cur:
        parts.append(cur)
    return parts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=int, default=400)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.txt"):
        old.unlink()
    files = sorted((ROOT / "script" / "sc").glob("*.json"))
    written = 0
    events = []
    for f in files:
        rows = entries(f)
        if int(f.stem) >= EVENTS_FROM:
            events.append((f.stem, rows))
            continue
        parts = cut(rows, a.size)
        for k, p in enumerate(parts, 1):
            name = f"{f.stem}-p{k:02d}.txt" if len(parts) > 1 else f"{f.stem}.txt"
            head = f"# sc/{f.stem} part {k} of {len(parts)}\n" if len(parts) > 1 else f"# sc/{f.stem}\n"
            (OUT / name).write_text(head + fmt(p), encoding="utf8", newline="\n")
            written += 1
    group, k = [], 1
    for i, (stem, rows) in enumerate(events):
        group.append((stem, rows))
        if sum(len(r) for _, r in group) >= a.size or i == len(events) - 1:
            text = "".join(f"# sc/{s} (card event, self-contained)\n" + fmt(r) for s, r in group)
            (OUT / f"events-p{k:02d}.txt").write_text(text, encoding="utf8", newline="\n")
            written += 1
            group, k = [], k + 1
    print(f"{written} chapter files in {OUT}")


if __name__ == "__main__":
    main()
