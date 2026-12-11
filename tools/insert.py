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
CHOICE_WIDTH = 44             # one line, 22 cells; the 23rd is not drawn (measured: docs/boxes.tsv)
FILLER = ("The quick brown fox jumps over the lazy dog while five wizards box jolly kangaroos and "
          "pack my box with five dozen liquor jugs. ")


def balance(words, n, width):
    """-> `words` cut into exactly n lines of at most `width` letters with the least raggedness (sum of squared line
    lengths), or None when they don't fit. Greedy filling leaves a lone word on the last line ("...you[n]know?");
    for the same line count this spreads the words evenly instead."""
    k = len(words)
    INF = float("inf")
    # best[j][m]: least cost to lay words[:j] on m lines
    best = [[INF] * (n + 1) for _ in range(k + 1)]
    back = [[0] * (n + 1) for _ in range(k + 1)]
    best[0][0] = 0
    for j in range(1, k + 1):
        size = -1
        for i in range(j - 1, -1, -1):          # last line = words[i:j]
            size += len(words[i]) + 1
            if size > width:
                break
            for m in range(1, n + 1):
                c = best[i][m - 1] + size * size
                if c < best[j][m]:
                    best[j][m], back[j][m] = c, i
    if best[k][n] == INF:
        return None
    lines, j = [], k
    for m in range(n, 0, -1):
        i = back[j][m]
        lines.append(" ".join(words[i:j]))
        j = i
    return lines[::-1]


def wrap(text, width=WIDTH):
    """-> list of lines; '[n]' forces a break, '[p]' becomes an empty-string page marker None.
    Each paragraph takes as many lines as greedy filling needs, balanced so the last line is no stub."""
    out = []
    for para in text.replace("[p]", "\0[p]\0").split("\0"):
        if para == "[p]":
            out.append(None)
            continue
        for hard in para.split("[n]"):
            words = hard.split(" ")
            if all(0 < len(w) <= width for w in words):
                greedy = wrap_greedy(hard, width)
                if len(greedy) > 1 and (bal := balance(words, len(greedy), width)):
                    out += bal
                    continue
            out += wrap_greedy(hard, width)
    return out


STUB = 6      # a paragraph's last line shorter than this many letters is a stub (an orphaned word)


def stubs(text, width=WIDTH):
    """-> the stub last lines of the multi-line paragraphs of `text` as wrap() lays them out."""
    out = []
    for para in text.replace("[p]", "[n]").split("[n]"):
        lines = wrap(para, width)
        if len(lines) > 1 and len(lines[-1]) < STUB and " " in para.strip():   # one long run ("....") has no break
            out.append(lines[-1])
    return out


def wrap_greedy(hard, width):
    """-> one paragraph (no codes) cut at word breaks, first fit."""
    out, line = [], ""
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


def marker(eid, room, width=WIDTH, lines=LINES):
    """`<id> The quick brown fox...` filling one box (word-wrapped, so it never spills onto a second page)."""
    text = (eid.split(":", 1)[1] + " " + FILLER * 3)[:room]
    return " ".join(wrap(text, width)[:lines]).strip()


class Inserter:
    def __init__(self, marker_mode=False, qa=None):
        self.marker = marker_mode
        self.qa = dict(qa or {})      # id -> English that wins over `en` (build.py --qa: test lines in-game)
        self.pairs = enfont.PairTable()
        self.codec = sctext.Codec()

    def text_of(self, e, room):
        if e["id"] in self.qa:
            return self.qa[e["id"]], True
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

    def system(self):
        """script/system.json -> self.glyph {(table, index): words} (EBOOT save labels and card titles, one line of
        pairs), self.utf8 {EBOOT file offset: bytes} (PSP system dialogs) and self.sfo {PARAM.SFO key: text} (XMB).
        Run before lt(): it allocates pairs."""
        self.glyph, self.utf8, self.sfo = {}, {}, {}
        for e in json.loads((ROOT / "script" / "system.json").read_text("utf-8"))["entries"]:
            if e["kind"] == "eboot":
                cells = len(self.codec.encode(e["jp"]))
                if not cells:
                    continue                      # empty card slot: stays FFFF
                if not e["jp"].strip("　 ") and not self.marker:
                    name, idx = e["id"].split(":", 1)[1].split(".")
                    self.glyph[(name, int(idx))] = []   # all-blank (save.10, never drawn): FFFF only, frees room
                    continue
                text, english = self.text_of(e, 2 * cells)
                if english:
                    name, idx = e["id"].split(":", 1)[1].split(".")
                    self.glyph[(name, int(idx))] = self.pairs.encode(text)
            elif e["kind"] == "utf8":
                text, english = self.text_of(e, e["max"])
                if english:
                    data = text.encode("utf-8")
                    if len(data) > e["max"]:
                        raise ValueError(f"{e['id']}: {len(data)} bytes, max {e['max']}")
                    self.utf8[int(e["id"].split(":u", 1)[1], 16)] = data
            elif e["kind"] == "sfo":
                text, english = self.text_of(e, e["max"])
                if english:
                    if len(text.encode("utf-8")) > e["max"]:
                        raise ValueError(f"{e['id']}: {len(text.encode('utf-8'))} bytes, max {e['max']}")
                    self.sfo[e["id"].split(":", 1)[1]] = text

    def lt(self):
        return self.pairs.build(LT.read_bytes())


TORTURE = "".join(chr(c) for c in range(0x21, 0x7F)) + "  a  b"   # every printable ASCII + double spaces


def parse_qa(items):
    """['ID=text', ...] -> {id: text}; text TORTURE = the glyph torture line, FILL:N = N letters of filler."""
    out = {}
    for it in items or ():
        k, v = it.split("=", 1)
        if v == "TORTURE":
            v = TORTURE
        elif v.startswith("FILL:"):
            n = int(v[5:])
            v = (k.split(":", 1)[-1] + " " + FILLER * 20)[:n]
        out[k] = v
    return out


def insert(marker_mode=False, qa=None):
    """-> ({sc file id str: bytes}, lt.bin bytes)."""
    ins = Inserter(marker_mode, qa)
    files = {}
    for p in sorted(SC.glob("*.bin")):
        files[str(int(p.stem))] = ins.sc_file(p.stem)
    ins.system()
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
