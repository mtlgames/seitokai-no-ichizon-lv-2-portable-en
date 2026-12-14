# English text engine (phase 5)

## Renderer - verified in-game (marker build, warp sc01_L004)

- The VM draws each text word < 0xFEFF as one lt.bin glyph (0x2C10 -> 0x4E9A0). Layout state at static 0x140378:
  {u8 col, u8 row, u8 cols (=22 for the message box, set at 0x2D18), u8 rows (=3), u32 0x4800, ...}. The glyph goes
  to byte `col*8 + row*4608` of a 4bpp buffer (stride 0x200) through the blitter 0x30A0C: a fixed **16 px advance**.
  Per-cell attribute grid (row*32+col) at +0x1C of the line buffer.
- **Glyph rows are read skewed (solved, session 28).** The 18x18 path of the blitter (size 0x12, jump table at
  0x128698 entry 6 -> 0x30C30) copies 18 rows of 9 *contiguous* bytes starting at `lt + g*162 + 2`, OR-ing nibbles
  into the line buffer. So display row y = file bytes g*162+2+9y .. +10: file columns 0-3 of a row show as display
  columns 14-17 of the row above (the JP font is stored that way: file columns 3-4 never inked). `enfont.pack_cell`
  now writes display pixel (y, x) at byte SKEW(2) + 9y + x/2; row 17 columns 14-17 (would be the next glyph's bytes
  0-1) are dropped (only shadow there, test). Display columns map 1:1 (colprobe: every column 1 px apart, column 0
  visible), `enfont.LEFT = 1`. This was both the "first 3 columns hidden" of phase 5 and the marks bug below.
  Shots: work/qa/colprobe2/sc0_L0_005.png (probe), work/qa/marks2/sc0_L0_005.png (prologue text, no marks).
- (superseded) **The first ~3 columns of every glyph are not shown**: really the skew above. Pair cells were put at
  columns 3-9 and 11-17 (`LEFT = 3`). Shot: work/qa/marker/sc01_L004.png (alphabet line, 2026-12-12).
- (superseded by the skew) **Column mapping** (phase 8, session 27; `tools/debug/colprobe.py`, shot work/qa/colprobe/sc0_L0_005.png,
  prologue box, text starts near x 62, cell k base = 62 + 16k): a single-column probe at cell column c shows at
  base + c for c 1-8 and at base + c - 2 for c 9-17 (columns 9/10 land on 7/8's x: the 18 px row is squeezed into
  the 16 px advance). Normal letters agree: "e#" left letter at c 3 -> base+3, right letter c 11 -> base+9.
  Column 0 of the first cell was not seen (clip or hidden). **The marks bug:** in a pair whose LEFT half is blank
  and whose right letter has ink in its first column(s) (" w", " A", " b"; not " t"), a full-bright copy of that
  first ink column also shows at about base + 3 (6 px left of the letter); a lone probe line at c 11 or c 17 makes
  no such copy, so it depends on more than one column (next: probe pairs with ink at c 11 plus c 12-17, and with
  the left half blank vs not; then look at the blitter 0x30A0C for a "first ink column"/bearing computation).
  work/qa/marks/sc0_L0_005.png shows the marks with real pairs (`build.py --qa "0000:m00001=me wme w..."`).
- Blitter special cases (0x30A0C) for glyph ids < 0x2B and < 0x112, and 0xD80 in the glyph path: pairs avoid ids
  below 0x200 (`enfont.FIRST`), so the digits, symbols and fullwidth Latin there stay intact.

## Pair font (decision D10)

`tools/enfont.py`: two letters per 16 px cell (Spleen 8x16, BSD-2-Clause, rendered at its native 16 px without
anti-aliasing, decision D15; until D15 PT Sans Narrow Bold squeezed to 7 px), one glyph per distinct aligned pair actually used, allocated from 0x0200 (room: 0x0200-0x0E2B = 3,116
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

## Save labels and XMB title (session 4, closed)

- **Save labels** (`eboot:save.NN`, table 0x140028) are **never shown**. The save/load slot labels (第1ルート ..
  第5ルート, エピローグ, デッキ作成中, クリアデータ, 妄想中, プロローグ, NODATA) are pictures in **union 1222** (the
  save atlas; load uses its blue twin): phase-8 graphics. Proof: marker build with `--qa eboot:save.07=FILL:30`, card
  screen -> START -> SAVE (`warp.py card_save`): slot 001 still shows the デッキ作成中 picture
  (save_slot_graphic_label_marker.png). Read breakpoints on the table (`bphit.py --read 0x34`): 0 hits while saving
  from the card screen and the system menu, and on the load list with the stress_full and e_labels saves (CG titles
  as a control: the same probe hits 0x439F8). The table's only code reader is 0x3DAA8 in 0x3D9EC (a 2 x 5 window
  grid text builder at static 0x1721D0); its dispatcher 0x3DE5C is called from a static constructor (0x9828 sits in
  the ctor list at 0x13D8E8..), from 0x4BF14 and from the menu-dialog state machine 0x4C30C (state byte
  0x180818+0x34; the card screen's update 0x59910, state table 0x12B4B8, calls it every frame), but 0x3D9EC never
  ran on any screen: leftover code. Translated anyway within the JP budget (row `save`, 22 letters).
- RAM after a card-screen save holds デッキ作成中 only at the EBOOT copy (`tools/debug/ramfind.py`).
- `eboot.patch_strings` leaves the old JP bytes after the repacked strings in each pool (harmless; it misled this
  probe for a moment).
- XMB title (`sfo:TITLE`): the windowed PPSSPP shows it in its window title (`tools/debug/winshot.ps1 -Id PID`,
  shot sfo_window_title.png on the marker build); row `sfo` (`px`, byte max 127 enforced by insert).
