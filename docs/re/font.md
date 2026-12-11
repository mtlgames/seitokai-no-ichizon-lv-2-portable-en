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

## Measured in-game (2026-12-12, `build.py --marker --qa ID=TEXT`; shots docs/screenshots/boxes/, docs/boxes.tsv)

- Page breaks `FFFB FFF0 msgno spk FFFF` work: page 2 shows after OK with the same nameplate (220-letter test on
  0001:m00000). Voice replay and backlog: not checked yet.
- Glyph torture line (all ASCII + double spaces): every glyph draws. m/w/M/W squeezed from the TTF read badly ("w"
  like "#"): they are hand-drawn 7 px bitmaps now (`enfont.PIXEL`).
- A full page (66 cells) types in ~300 frames, as a full JP box does; START/TRIANGLE are ignored while a page types
  (scenes.tsv waits 600 frames before START).
- Choice bar: one line of 22 cells (44 letters); the 23rd cell is not drawn. JP choices are centred.
- Save list slot label (プロローグ) and the save/overwrite dialogs (上書きしますか?, セーブが完了しました) are
  graphics (pr 0 / union atlases), not lt.bin text: phase 8.

- **"card" titles are CG titles** (session 3): table 0x140110 is read only at 0x439C0, in 0x43944 = state 5 of the
  CG-mode state table 0x129548 (dispatchers 0x45350/0x4539C hit only in `extras_cg`). The CG album's title bar draws
  the selected CG's title: one line, 44 letters, the 45th cut (shot card_cg_title_44.png). Unseen CGs give card.80
  (??????) unless `--debug` (eboot.DEBUG forces the title).
- Backlog (marker build): page text shows with the id marker, 3 lines (work/qa/p5/backlog.png).
- OS dialogs (`utf8`): PPSSPP draws sceUtility MsgDialog with a proportional font that wraps by itself; a truncated
  SAVE.BIN gives u129358 (shot utf8_msgdialog.png). The game's own save-check box (記録メディアをチェック...) is a
  graphic. The save PARAM.SFO strings (u1290B0/D8/F0) are only seen in the XMB save manager.

## Open (phase 5)

- **Save labels** (`eboot:save.NN`, table 0x140028): the only real reader is 0x3DAA8-0x3DB8C in 0x3D9EC, the text
  builder of a window grid (2 x 5 windows of 0xCA4 at static 0x1721D0; 0x3C764 -> 0x3D9EC; dispatcher 0x3DE5C
  called from 0x9828 (pointer at 0x13D8F4), 0x4BF14, 0x4C30C). It copies 22 cells per line (0x4DDF8, width 0x16)
  and adds play time / clear info: a save-slot detail panel of some screen. Other xrefs (0x3B88, 0x1899C, 0x255D0,
  0x29138, 0x3744) are other structs. bphit on 0x3DE5C/0x3D9EC: no hit on title, load (with saves), save, system
  menu, card screen, extras, options, install, backlog, end mark. Next: bp 0x3DE5C on the S.SHOT entry of the system
  menu and from a choice (FF5F calls 0x3C95C(1,0,1)), or find who calls 0x9828 via table 0x13D8F4.
- XMB title (`sfo:TITLE`): written into PARAM.SFO by build.py; no in-game shot is possible (PPSSPPHeadless has no
  XMB): needs a `px` row whose shot is the windowed PPSSPP game list, or a byte-max-only ruling.
