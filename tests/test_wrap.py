"""Message wrap (tools/insert.py): balanced lines, no stub last line, same line count as first-fit."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import insert  # noqa: E402

LONG = "I told you we'd be late, but nobody listens. Ugh!"     # first fit: 44 letters + "Ugh!"


def test_balanced_no_stub():
    greedy = insert.wrap_greedy(LONG, insert.WIDTH)
    assert len(greedy[-1]) < insert.STUB                     # first fit orphans "know?"
    lines = insert.wrap(LONG)
    assert len(lines) == len(greedy) == 2
    assert all(len(ln) <= insert.WIDTH for ln in lines)
    assert " ".join(lines) == LONG
    assert abs(len(lines[0]) - len(lines[1])) < 10
    assert insert.stubs(LONG) == []


def test_codes_and_short():
    assert insert.wrap("Hi.") == ["Hi."]
    assert insert.wrap("One.[n]Two.") == ["One.", "Two."]
    assert insert.wrap("A.[p]B.") == ["A.", None, "B."]
    assert insert.stubs("One.[n]Two.") == []                 # one-line paragraphs are no stubs


def test_three_lines_and_long_run():
    text = " ".join(["word"] * 25) + " end."                 # first fit: 3 lines
    lines = insert.wrap(text)
    assert len(lines) == len(insert.wrap_greedy(text, insert.WIDTH)) == 3
    assert min(map(len, lines)) >= insert.STUB
    dots = "." * 49                                          # one unbreakable run: cut, not linted
    assert insert.wrap(dots) == ["." * 44, "....."]
    assert insert.stubs(dots) == []
