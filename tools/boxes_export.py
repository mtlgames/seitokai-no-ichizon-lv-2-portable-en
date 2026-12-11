"""boxes_export.py: script/ JSON -> the width gate's TEXT.tsv (id, group, jp, en), English pre-wrapped as insert.py
lays it out, so tools/boxes.py checks what the game draws.

    python -X utf8 tools/boxes_export.py [--out work/boxes_text.tsv]

Groups (docs/boxes.tsv): msg (message box, insert.wrap at 44 letters), choice, save (EBOOT save labels), card
(EBOOT card titles), utf8 (PSP OS dialogs and save PARAM.SFO strings, byte max checked by insert.py), sfo (XMB title).
Cells: boxes.py counts a full-width character as 2, anything else as 1; with the pair font an English letter is one
cell (two letters a 16 px glyph). A control code like [0D80] is one glyph, exported as a full-width placeholder.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import insert  # noqa: E402

CODE = re.compile(r"\[[0-9A-F]{4}\]")


def cells_jp(text):
    """JP as boxes.py should count it: [n] -> newline, glyph codes -> one full-width placeholder."""
    return CODE.sub("■", text.replace("[p]", "")).replace("[n]", "\n")


def en_lines(e):
    if not e.get("en"):
        return ""
    if e["kind"] == "msg":
        return "\n".join(ln for ln in insert.wrap(e["en"]) if ln is not None)
    return e["en"]


def group(e):
    k = e["kind"]
    if k == "eboot":
        return e["id"].split(":", 1)[1].split(".")[0]          # save / card
    return k                                                   # msg, choice, utf8, sfo


def rows():
    files = sorted((ROOT / "script" / "sc").glob("*.json")) + [ROOT / "script" / "system.json"]
    for f in files:
        for e in json.loads(f.read_text("utf-8"))["entries"]:
            jp = cells_jp(e["jp"]).rstrip("　")            # EBOOT labels pad with full-width spaces
            yield e["id"], group(e), jp, en_lines(e)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "work" / "boxes_text.tsv"))
    a = ap.parse_args()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with out.open("w", encoding="utf-8", newline="\n") as fh:
        for r in rows():
            fh.write("\t".join(c.replace("\t", " ").replace("\n", "\\n") for c in r) + "\n")
            n += 1
    print(f"{out}: {n} strings")


if __name__ == "__main__":
    main()
