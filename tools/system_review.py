"""Reviewer pass for script/system.json (card/CG titles, save and install dialogs, save labels, SFO title).

    python -X utf8 tools/system_review.py [--spec claude]

Writes work/qa/system/pairs.txt (`>> id | kind | JP` / EN) and runs $SKILL/scripts/review_agent.py with the
reviewer brief ($SKILL/assets/reviewer-brief.md), glossary and style reference; the report goes to
work/qa/system/report.md. Fix its Critical/Important findings with a merge batch; Minors go to docs/polish.md.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

OUT = ROOT / "work" / "qa" / "system"
NOTE = """
===== about these strings =====
- eboot:card.NN: titles of the 69 cards/CGs. Players see them in the card deck, the CG album and the card events
  (each card event opens with the title). One line, 44 letters max.
- eboot:save.NN: save-file chapter labels; eboot:u128*/u129*: the PSP system save/load/install dialog text (UTF-8,
  real line breaks written as \\n). sfo:TITLE: the game's name in the PSP menu.
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", default="claude")
    a = ap.parse_args()
    doc = json.loads((ROOT / "script" / "system.json").read_text(encoding="utf8"))
    pairs = []
    for e in doc["entries"]:
        pairs.append(f">> {e['id']} | {e['kind']} | {e['jp']!s}".replace("\n", "\\n"))
        pairs.append("   " + e.get("en", "").replace("\n", "\\n"))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "pairs.txt").write_text("\n".join(pairs) + "\n", encoding="utf8", newline="\n")
    parts = [("reviewer brief", Path(SKILL) / "assets" / "reviewer-brief.md"),
             ("glossary.md", ROOT / "glossary.md"),
             ("docs/style-reference.md", ROOT / "docs" / "style-reference.md"),
             ("pairs file (script/system.json)", OUT / "pairs.txt")]
    text = "".join(f"\n===== {t} =====\n" + p.read_text(encoding="utf8") for t, p in parts)
    text += NOTE + "\n===== end of inputs =====\nWrite the report now, in the layout the brief gives.\n"
    out = OUT / "report.md"
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / "review_agent.py"), a.spec,
                        "--out", str(out)], input=text.encode("utf8"))
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
