"""insert.py: script/ JSON -> the files the build swaps in (sc files, lt.bin, EBOOT patches).

    python -X utf8 tools/insert.py [--marker] [--out build/sc]    # write the sc files (build.py calls insert())

Text per entry: `en` when it is non-empty, else (with --marker) a marker `<id> The quick brown fox...` that fills the
box, else the original Japanese words. English is wrapped here (WIDTH letters a line, LINES lines a page, word
breaks; `[n]` in `en` forces a line break, `[p]` a page break) and encoded as letter pairs (tools/enfont.py).

Pages: a message longer than one page is cut into pages joined by PAGE_BREAK (decided in phase 5, docs/re/font.md).
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import enfont  # noqa: E402
import sclayout  # noqa: E402
import sctext  # noqa: E402

SC = ROOT / "work" / "cpk" / "sc"
LT = ROOT / "work" / "iso" / "PSP_GAME" / "USRDIR" / "DATA" / "lt.bin"
WIDTH, LINES = 44, 3          # message box: 22 cells x 2 letters, 3 lines (measured: docs/boxes.tsv)
CHOICE_WIDTH = 30             # guess until measured
FILLER = ("The quick brown fox jumps over the lazy dog while five wizards box jolly kangaroos and "
          "pack my box with five dozen liquor jugs. ")


def wrap(text, width=WIDTH):
    """-> list of lines; '[n]' forces a break, '[p]' becomes an empty-string page marker None."""
    out = []
    for para in text.replace("[p]", "\0[p]\0").split("\0"):
        if para == "[p]":
            out.append(None)
            continue
        for hard in para.split("[n]"):
            line = ""
            for word in hard.split(" "):
                while len(word) > width:                 # a word longer than a line: cut it
                    if line:
                        out.append(line)
                        line = ""
                    out.append(word[:width])
                    word = word[width:]
                cand = word if not line else line + " " + word
                if len(cand) <= width:
                    line = cand
                else:
                    out.append(line)
                    line = word
            out.append(line)
    return out


def pages(lines, per=LINES):
    res, cur = [], []
    for ln in lines:
        if ln is None:
            if cur:
                res.append(cur)
            cur = []
            continue
        if len(cur) == per:
            res.append(cur)
            cur = []
        cur.append(ln)
    if cur:
        res.append(cur)
    return res


def marker(eid, room):
    text = (eid.split(":", 1)[1] + " " + FILLER * 3)[:room]
    return text


class Inserter:
    def __init__(self, marker_mode=False):
        self.marker = marker_mode
        self.pairs = enfont.PairTable()
        self.codec = sctext.Codec()

    def text_of(self, e, room):
        if e.get("en"):
            return e["en"], True
        if self.marker:
            return marker(e["id"], room), True
        return e["jp"], False

    def msg_words(self, e, msgno, speaker):
        text, english = self.text_of(e, WIDTH * LINES)
        if not english:
            return self.codec.encode(e["jp"])
        out = []
        for i, page in enumerate(pages(wrap(text))):
            if i:
                out += [sctext.WAIT, sctext.MSG, msgno, speaker, sctext.TEXT]
            for ln in page:
                out += self.pairs.encode(ln) + [sctext.LINE]
        return out

    def choice_words(self, e):
        text, english = self.text_of(e, CHOICE_WIDTH)
        if not english:
            return self.codec.encode(e["jp"])
        return self.pairs.encode(text[:CHOICE_WIDTH])

    def sc_file(self, fid):
        data = (SC / f"{fid}.bin").read_bytes()
        s, mruns, cruns = sctext.sc_strings(data)
        ents = {e["id"]: e for e in json.loads((ROOT / "script" / "sc" / f"{fid}.json").read_text("utf-8"))["entries"]}
        msgs = {m[1]: self.msg_words(ents[f"{fid}:m{m[1]:05d}"], m[4], m[5]) for m in mruns}
        choices = {(c[1], c[2]): self.choice_words(ents[f"{fid}:c{c[1]:03d}.{c[2]}"]) for c in cruns}
        return sclayout.relayout(data, msgs, choices)

    def lt(self):
        return self.pairs.build(LT.read_bytes())


def insert(marker_mode=False):
    """-> ({sc file id str: bytes}, lt.bin bytes)."""
    ins = Inserter(marker_mode)
    files = {}
    for p in sorted(SC.glob("*.bin")):
        files[str(int(p.stem))] = ins.sc_file(p.stem)
    return files, ins.lt(), ins


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--marker", action="store_true")
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "sc")
    a = ap.parse_args()
    files, lt, ins = insert(a.marker)
    a.out.mkdir(parents=True, exist_ok=True)
    for k, v in files.items():
        (a.out / f"{int(k):04d}.bin").write_bytes(v)
    print(f"{len(files)} sc files, largest {max(len(v) for v in files.values()):#x}, {len(ins.pairs.ids)} letter pairs")


if __name__ == "__main__":
    main()
