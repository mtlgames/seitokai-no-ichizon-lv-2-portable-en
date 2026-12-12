"""cards_tl.py: transcribe + translate the collectible cards with the review agent (no subagents in an Orca worker).

    python -X utf8 tools/cards_tl.py run PR.. [--spec claude] [--tag g1]   # one agent run: rows to work/gfx/cards/<tag>.tsv
    python -X utf8 tools/cards_tl.py merge work/gfx/cards/<tag>.tsv..     # into script/gfx/cards.tsv (by pr, sorted)

The prompt carries the brief below, the glossary and the pilot row; each card goes in as two images
(tools/cards.py crops: the whole card x3 and the text strip x6). Check the result with `tools/cards.py check`.
"""
import argparse
import csv
import io
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cards  # noqa: E402
import gfx  # noqa: E402
from skill import SKILL  # noqa: E402

ROOT = gfx.ROOT
CROPS = os.path.join(ROOT, "work", "gfx", "cards")
COLS = ["pr", "no", "atk", "def", "name_jp", "name_en", "effect_jp", "effect_en"]

BRIEF = """You transcribe and translate collectible cards from the PSP visual novel Seitokai no Ichizon Lv. 2 Portable
(a comedy about a high-school student council) for its English fan translation.

Each card image (attached, in the order listed below) shows: an attribute label at the top (GOOD / NORMAL / EVIL,
already English), art, a Japanese effect text (1-3 lines, usually starting with a bracketed timing tag such as
【配置】), a name plate, and a black stats bar "NO.xx 攻撃力/ a 防御力/ d". For each card you get two images: the
whole card (x3) and its text strip (x6).

For every card, output one TSV row (tab-separated, no header, no quotes) with these columns:
pr, no, atk, def, name_jp, name_en, effect_jp, effect_en
- pr: the number given in the list below. no / atk / def: the digits on the stats bar (no without leading zeros).
- name_jp, effect_jp: exact transcription (full-width characters as printed; join the effect's lines with nothing).
- name_en: the card name in English. Keep it at most about 22 characters (it is drawn on a plate ~85 px wide in a
  condensed 11 px font). Character names exactly as in the glossary. Keep jokes and references punchy.
- effect_en: the effect in English card-game style. HARD LIMIT: it must fit 3 lines of ~126 px in a condensed 9 px
  font, i.e. at most about 105 characters (4 lines / ~140 characters only if there is no other way). Be terse but
  keep every rule detail (timing, target, numbers, duration). Use these terms consistently:
  【配置】 = [Deploy]; 【エンド】 = [End]; other bracket tags: translate tersely in the same [Tag] form, and
  「エンド・手札X」-style tags as [End: Hand X]; 手札 = hand; 捨てる = discard; 相手 = your opponent / opponent's;
  自分 = you / your; 場 = field; 山札 = deck; ターン = turn; 攻撃力 = ATK; 防御力 = DEF; G属性 / N属性 / E属性 =
  G / N / E (e.g. "one of your opponent's N cards"); 行動不能 = can't act; 〜を得る = gets (ATK -1 = "gets ATK -1").
  Numbers as digits.
Pilot row (already done; match its style):
21\t0\t0\t1\t無垢な衣\tGarment of Innocence\t【配置】手札にあるこのカードを捨てる。その場合、相手のN属性のカード1枚は、攻撃力－1を得る。\t[Deploy] Discard this card from your hand. If you do, one of your opponent's N cards gets ATK -1.

Output ONLY the TSV rows, one per card, in the listed order, nothing else (no code fences, no commentary). If a
character is unreadable, give your best reading and append " (?)" to name_jp or effect_jp.

Glossary of the translation (names and terms; follow it):
"""


def prompt(prs):
    g = open(os.path.join(ROOT, "glossary.md"), encoding="utf-8").read()
    lst = "\n".join(f"- pr {p}: images jp_{p}.png (whole card), jp_{p}_text.png (text strip)" for p in prs)
    return BRIEF + g + "\n\nCards, in order:\n" + lst + "\n"


def parse(text):
    rows = []
    for ln in text.splitlines():
        c = ln.strip("\r").split("\t")
        if len(c) != len(COLS) or not c[0].strip().isdigit():
            continue
        r = dict(zip(COLS, (x.strip() for x in c)))
        if r["no"].isdigit() and int(r["pr"]) != int(r["no"]) + 21:   # the bar's number wins (an agent mislabelled one)
            print(f"pr {r['pr']} -> {int(r['no']) + 21} (NO.{r['no']})")
            r["pr"] = str(int(r["no"]) + 21)
        rows.append(r)
    return rows


def write(path, rows):
    """Plain TSV (no quoting: gfx.read_tsv reads with QUOTE_NONE), every row with all COLS."""
    lines = ["\t".join(COLS)]
    for r in rows:
        assert all("\t" not in r[c] and "\n" not in r[c] for c in COLS), r
        lines.append("\t".join(r[c] for c in COLS))
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("\n".join(lines) + "\n")


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("run", "merge"))
    ap.add_argument("args", nargs="+")
    ap.add_argument("--spec", default="claude")
    ap.add_argument("--tag", default="group")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        prs = [int(x) for x in a.args]
        out = os.path.join(CROPS, a.tag + ".raw.txt")
        imgs = []
        for p in prs:
            imgs += ["--image", os.path.join(CROPS, f"jp_{p}.png"), "--image", os.path.join(CROPS, f"jp_{p}_text.png")]
        r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(SKILL, "scripts", "review_agent.py"), a.spec,
                            "--out", out] + imgs, input=prompt(prs), text=True, encoding="utf-8")
        if r.returncode:
            return r.returncode
        rows = parse(open(out, encoding="utf-8").read())
        got = {int(x["pr"]) for x in rows}
        write(os.path.join(CROPS, a.tag + ".tsv"), rows)
        print(f"{a.tag}: {len(rows)} rows; missing {sorted(set(prs) - got)}")
        return 0 if got >= set(prs) else 1
    byid = {int(r["pr"]): r for r in gfx.read_tsv(cards.TSV)}
    for p in a.args:   # a .tsv, or an agent's .raw.txt (parsed again)
        new = parse(open(p, encoding="utf-8").read()) if p.endswith(".raw.txt") else gfx.read_tsv(p)
        for r in new:
            byid[int(r["pr"])] = r
    write(cards.TSV, [byid[k] for k in sorted(byid)])
    print(f"{len(byid)} rows in {cards.TSV}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
