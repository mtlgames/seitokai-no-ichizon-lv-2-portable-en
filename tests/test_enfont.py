"""The pair font as the game's blitter reads it (EBOOT 0x30C30, docs/re/font.md §Renderer)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import enfont  # noqa: E402


def blit(lt, g):
    """Model of the 18x18 path at 0x30C30: 18 rows of 9 contiguous bytes from g*CELL + 2."""
    src = g * enfont.CELL + 2
    rows = []
    for y in range(18):
        row = []
        for j in range(9):
            b = lt[src + 9 * y + j]
            row += [b & 15, b >> 4]
        rows.append(row)
    return rows


def test_blitter_shows_the_cell():
    f = enfont.Font()
    for a, b in [(" ", "w"), ("e", " "), ("m", "W"), ("g", "y")]:
        px = f.cell(a, b)
        lt = enfont.pack_cell(px) + bytes(enfont.CELL)
        shown = blit(lt, 0)
        for y in range(18):
            for x in range(18):
                if y == 17 and x >= 14:
                    continue
                assert shown[y][x] == px[y][x], (a, b, y, x)


def test_blank_half_stays_blank():
    """The old unskewed packing moved a letter's first columns into the row above (the 'marks' bug)."""
    f = enfont.Font()
    shown = blit(enfont.pack_cell(f.cell(" ", "A")) + bytes(enfont.CELL), 0)
    assert all(v == 0 for row in shown for v in row[:enfont.LEFT + 8])


def test_cell_edges():
    f = enfont.Font()
    for a in enfont.PRINTABLE:
        px = f.cell(a, a)
        assert all(row[0] == 0 for row in px), a
        # pack_cell drops row 17 columns 14-17: only shadow may be there, never ink
        assert all(px[17][x] <= enfont.SHADOW for x in range(14, 18)), a
