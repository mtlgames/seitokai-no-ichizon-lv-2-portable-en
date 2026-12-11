"""Stage story-pass findings as a merge batch (work/tl/sNNN): review, edit, then `batches.py merge sNNN --overwrite`.

    python -X utf8 tools/story_fix.py stage s001 [--from 0 --to 20]

Reads work/qa/story/findings.tsv (story_review.py parse). Prints each finding (id, JP, current EN, the reviewer's
problem and suggestion) for the --from/--to slice, and writes work/tl/s001.tsv (ids of every finding whose
suggestion names one entry) and work/tl/s001.draft.tsv (`id<TAB>suggested EN`). Copy the draft to
s001.out.tsv, edit the lines you reject or rework (current EN keeps a line as is), then merge.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TL = ROOT / "work" / "tl"
FINDINGS = ROOT / "work" / "qa" / "story" / "findings.tsv"
ID = re.compile(r"\b\d{4}:[mc]\d+(?:\.\d+)?\b")


def index():
    idx = {}
    for p in sorted((ROOT / "script" / "sc").glob("*.json")):
        for e in json.loads(p.read_text(encoding="utf8"))["entries"]:
            idx[e["id"]] = e
    return idx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["stage"])
    ap.add_argument("batch")
    ap.add_argument("--from", dest="lo", type=int, default=0)
    ap.add_argument("--to", dest="hi", type=int, default=10 ** 6)
    a = ap.parse_args()
    idx = index()
    rows = [r.split("\t") for r in FINDINGS.read_text(encoding="utf8").splitlines()[1:] if r.strip()]
    ids, draft = [], []
    for n, (ch, sev, _fid, text) in enumerate(rows):
        head, _, sugg = text.partition("suggested:")
        sugg = sugg.strip().strip("`").strip()
        if len(sugg) > 1 and sugg[0] == sugg[-1] == '"':
            sugg = sugg[1:-1]
        found = list(dict.fromkeys(ID.findall(head)))
        if len(found) == 1 and found[0] in idx and sugg and found[0] not in ids:
            ids.append(found[0])
            draft.append(f"{found[0]}\t{sugg}")
        if a.lo <= n < a.hi:
            print(f"[{n}] {ch} {sev} {' '.join(found)}")
            for i in found[:4]:
                if i in idx:
                    print(f"  JP {i}: {idx[i]['jp'].replace('[n]', ' ')}")
                    print(f"  EN {i}: {idx[i].get('en', '')}")
            print(f"  NOTE: {head.strip()[:400]}")
            print(f"  SUGG: {sugg}")
    (TL / f"{a.batch}.tsv").write_text("".join(f"{i}\n" for i in ids), encoding="utf8", newline="\n")
    (TL / f"{a.batch}.draft.tsv").write_text("".join(d + "\n" for d in draft), encoding="utf8", newline="\n")
    print(f"{len(rows)} findings; {len(ids)} single-entry suggestions staged in work/tl/{a.batch}.draft.tsv")


if __name__ == "__main__":
    main()
