# English text engine (phase 5)

## Renderer - verified in-game (marker build, warp sc01_L004)

- The VM draws each text word < 0xFEFF as one lt.bin glyph (0x2C10 -> 0x4E9A0). Layout state at static 0x140378:
  {u8 col, u8 row, u8 cols (=22 for the message box, set at 0x2D18), u8 rows (=3), u32 0x4800, ...}. The glyph goes
  to byte `col*8 + row*4608` of a 4bpp buffer (stride 0x200) through the blitter 0x30A0C: a fixed **16 px advance**.
  Per-cell attribute grid (row*32+col) at +0x1C of the line buffer.
- **The first ~3 columns of every glyph are not shown** (the JP glyphs keep that margin). Pair cells put ink at
  columns 3-9 and 11-17 (`enfont.LEFT = 3`); with LEFT 0 the left letter of each pair lost its left half, with 2 one
  column. Shot: work/qa/marker/sc01_L004.png (alphabet line, 2026-12-12).
- Blitter special cases (0x30A0C) for glyph ids < 0x2B and < 0x112, and 0xD80 in the glyph path: pairs avoid ids
  below 0x200 (`enfont.FIRST`), so the digits, symbols and fullwidth Latin there stay intact.

## Pair font (decision D10)

`tools/enfont.py`: two letters per 16 px cell (PT Sans Narrow Bold, OFL, rendered at 17 px, letters squeezed to
7 px), one glyph per distinct aligned pair actually used, allocated from 0x0200 (room: 0x0200-0x0E2B = 3,116
pairs). lt.bin ends in the checksum trailer like sc/union files: rebuilt lt.bin must be resealed (an unsealed one
gave a black screen right at boot). Box: 44 letters x 3 lines.

## Script loading - verified

- sc files are read **by sector** through an EBOOT table at 0x12AF98: 32 x {u16 start sector, u16 count} relative to
  sc.cpk's ContentOffset (0x54B84), not through the CPK's ITOC. A resized file with the old table = black screen
  after New Game. `tools/eboot.py` rewrites the table from the built sizes (cpk.py's 0x800-aligned ID-order layout).
- Script buffer alloc(0x120000) at 0x1B3BC raised to fit the largest file (marker build: sc/0001 0x1C2000, buffer
  0x1D0000): boots, New Game and script warps work. Heap headroom not measured yet: run `warp.py --all` on a full
  build (CG album, card deck) before trusting the size.
- EBOOT: `pyeboot` decrypts the ISO's EBOOT (= PPSSPP dump minus 351 trailing bytes) and re-signs (tag D91605F0);
  the signed file boots in PPSSPP and decrypts back to the patched ELF (tests/test_eboot.py).

## Open (phase 5)

- Page breaks: insert.py joins pages with `FFFB FFF0 msgno spk FFFF` (same msgno). Not yet seen in-game: check the
  second page shows, the voice is not replayed, the backlog shows both pages. Alternative: `FFFB` then text.
- Choice box, backlog, save labels, card titles, system dialogs: not measured.
