# Script and text (sc.cpk)

Files: `PSP_GAME/USRDIR/DATA/sc.cpk` (4.99 MB), CRI CPK, **ITOC-only** (32 files by numeric ID, no names), @UTF
tables masked with CRI's XOR keystream (m=0x655F, m*=0x4115 per byte). `$SKILL/scripts/cpk.py` reads both since
this session (see docs/skill-gotchas.md). Files are stored uncompressed (FileSize == ExtractSize), laid out in ID
order from ContentOffset (0x1000), each padded to Align 0x800. **verified**: entry ends match the file size;
`tools/unpack.py` extracts them to `work/cpk/sc/NNNN.bin`.

## File layout (sc/NNNN.bin) - verified (`tools/scvm.py`, `tests/test_recon.py`)

All offsets below "rel" are relative to 0x8000.

| Offset | Content | State |
|---|---|---|
| 0x00 | u32 = global message-number base of this file (0001: 0x93, 0002: 0x12B2, ... 0031: 0x3F58; 0000: 0) | guess (monotonic, plausible) |
| 0x80 | header: u32 tableRel (=0x10), u32 msgCount, u32 recRel, u32 recCount | verified (all 32 files) |
| 0x80+tableRel (0x90) | msgCount x u32 **message offsets** (rel), each at an FFF0 | verified: all 24,056 land on an FFF0 instruction |
| 0x80+recRel | recCount x 32-byte **choice records** `{u32 label, u32 off, u32 off2, 0 x5}`: off = labels[label] = first choice text, off2 = second choice text | verified (all records) |
| 0x8000 | **label table**: u32 offsets (rel); labels[0] is both the table size and the code start | verified |
| 0x8000+labels[0] | bytecode, then the choice blocks, then zero padding to a 0x1000 multiple | verified |
| last 16 bytes | **checksum trailer** (`tools/datasum.py`), checked on load | verified (see below) |

**Checksum trailer** (every sc and union file except HCA audio): EBOOT 0x2E620, called from the CriFs load at
0x54B3C. Two 64-bit lanes seeded with 0x1111111111111111 (EBOOT 0x1280D0) sum the even / odd u64 words of
everything before the trailer. Verified: recomputed trailer matches all 1,035 such files; flipping the sc
trailers hangs New Game on a black screen; flipping all trailers blacks out the boot logos. Every edited file
must be resealed (`datasum.seal`).

**Script buffer**: one fixed `alloc(0x120000)` at boot (EBOOT 0x1B3B8: `lui $a0, 0x12`, pointer stored at
0x18A554; runtime 0x095D6000 in qa-3). sc/0001 is 0x11D000, so only 0x3000 bytes of headroom: any growth of
the big story files needs this size raised (and the heap checked for room) or the files split.

## Bytecode VM - verified

Main dispatch: EBOOT 0x1390 (`lhu op,(pc)`; ops 0xFEFF..0xFFFF index the table at 0x113FA8, anything below is a
glyph and is drawn). VM context at 0x188C18 (+4 = pc). Per-op lengths are in `tools/scvm.py` (`LEN`, `EXPR`),
read from the handlers (`pc += N`) where they are direct and from the data where a helper hides it; the proof
is the walk: every file walks from labels[0] exactly to its end, and every label, message offset and record
off2 lands on an instruction (`python -X utf8 tools/scvm.py work/cpk/sc`). ~70 ops are used.

- **Jumps never hold offsets.** Every jump operand is a label index resolved through the label table (EBOOT
  0x338/0x360): FF7F = goto label; FF7B-FF7E = `op x label` conditional; FF55, FF0C, FFE1-FFE4, FF4E, FF77/78,
  FF87, FF8A, FFEA/EB, FF40 jump through 0x360 too. FFDE `slot expr` / FFDD `slot expr` / FFDC `slot` / FFDB
  `slot` are if / elif / else / endif: a false branch scans forward for the matching slot, no offsets.
  So text can grow freely once the label table, message table and choice records are rebuilt.
- Expression (FFDE, FFDD, FF55; EBOOT 0xDB44): clauses `x cmp val` joined by connector words, ended by FFFF.
- Variable-length FF8C / FF42 (count from 0x8B5C) and FF79 / FF7A (EBOOT 0x874C) never occur in the data.
- **Messages**: `FFF0 msgno speaker  FFFF <glyphs> (FFFE <glyphs>)* FFFB|FFFD`. FFFE = line break, FFFB =
  wait for key and close, FFFD = end without wait (410 times). Message ids (msgno) are kept as they are.
- **Choices** (records): each choice is `<glyphs> FFFF 0000 <label>`; FFEF / the story ops point at the block by
  label. Text outside messages = only these choice blocks (0000: 15 runs, story files 61-162 runs each).

Message count over all 32 files: 24,056 (sum of msgCount). sc/0000 is small (system/menu?), 0001-0005 the big
story files, 0006 mid, 0007-0031 ~0x9000 each (25 near-identical sizes: per-character or per-episode extras?).

## Message record and text encoding - verified (decoded readable Japanese)

```
FFF0 <msgno> <speaker/voice?>  FFFF <text words...> FFFE (line end) <text> FFFE  FFFB (end / wait for key)
```
e.g. sc/0001 msg 0 @0x8686: `fff0 0 0 FFFF 己を知りなさい！ FFFE それこそが、世界を知る第一歩となるのよ！ FFFE FFFB`.
After FFFB the bytecode continues (`fffa 0 0 fff8 8 fff4 f ff34 ...`, `ff34 ff33 63 5b ff33 63 ...`).

- Text = u16 LE **glyph indices into lt.bin** (see font below). Opcodes are u16 >= ~0xFF2F; operands are plain u16s
  and may themselves be 0xFFFF (`ff33 63 ffff`), so never scan for FFFF blindly: walk opcodes.
- Message-skip walker in the EBOOT at 0x4EB80-0x4EED4 (dispatch tables at 0x12A088 for FF5E.., 0x12A0D0 for
  FFF0..FFFF; the walker steps FF2F-FF31 by 4 bytes, FF6F-FF94 range by 8, FFF0-type by 6, and calls 0x4E53C /
  0x4E9A0 for variable-length ones). This is only the backlog/skip text walker; the main VM is above.

## Font: lt.bin - verified

`PSP_GAME/USRDIR/DATA/lt.bin`, 587,776 bytes, no header: 18x18 glyphs, 4 bpp (low nibble = left pixel), 162 bytes
each, 3,628 cells (glyphs 0x0000-0x0DFF used, the tail blank). Strokes use high values, a lower-right shadow low
values. Order = JIS X 0208 with no gaps (cp932 order: space, row 1 symbols, row 2, digits, Latin, kana, Greek,
Cyrillic, level-1 kanji, then a subset of level-2 kanji). `tools/fontmap.py` aligns glyphs to cp932 order by DP
over image similarity -> `work/re/fontmap.tsv`. Reviewed: the 398 low-score flags below 0x0D80 are false
positives (common kana in a heavy font style; every used one reads right in context), because 0x0000-0x0D7F is
exactly JIS rows 1-8 + level-1 kanji (last = 腕 0x0D7F). **0x0D80-0x0DF5 is a custom tail** (― ┌ ┐ ㎝ ㎜ ㎏ and
level-2 kanji such as 囮 痺 拗 傲 墟 in no standard order): DP got all of it wrong; assigned by hand from shape
and context in `tbl/font_tail.tsv`. `tbl/jp.tbl` = both (`tools/make_tbl.py`). Random messages from 4 files
decode fluently with it.
`tools/font.py grid OUT.png FIRST COUNT` draws a labelled grid.

English plan (to decide in phase 5): the glyph cells are 18 px, fixed advance unless the renderer has widths.
Options: a VWF hack in the EBOOT renderer, or digraph glyphs (two 9 px letters per cell; ~1-1.5k bigrams fit in
the 3.6k cells). Either way English runs longer than the Japanese, so the bytecode must be re-laid-out with every
offset fixed (message table, record table, 0x8000 table, jump operands).

## Runtime addresses and warping (phase 2) - verified in PPSSPP qa-3

- Module base 0x08804000. **Static data addresses (lui/addiu immediates into segment 1) are relative to the data
  segment's vaddr 0x146CA8**: runtime = 0x08804000 + 0x146CA8 + static. So the VM context 0x188C18 is at
  0x08AD38C0 (code addresses are plain base + offset). Found by searching RAM for pointers to the script buffer.
- VM context: +0 label-table pointer (buffer + 0x8000), +4 pc (absolute), +0x1486/+0x1488 the two FFEF operands
  (route number for the card screen, 0), +0x1498 buffer, +0x14A0 label table, +0x14E4 u16 loaded sc file id
  (0xFFFF outside the script mode).
- **Poking pc works**: write `labels[L] + labeltable` to ctx+4 while the VM waits at a message; the next OK press
  runs from there (`tools/debug/warp.py`).
- **Loading another file**: EBOOT 0x1C40C `set_script(file, mode, ?, ?)` fills the struct at static 0x18A0F8
  (+4 file id), then 0x1C314 switches the game mode; the loader (0x17AEC -> 0x17634) loads sc `file` and the VM
  starts at labels[0]. New Game calls it from 0x18FA4 (ra 0x18FAC) with file 0; the warp breaks there and swaps
  a0. A save load restores file id and pc (Continue on a clear-data save resumed sc/0000 at 0x32E).
- Game flow: sc/0000 = prologue + common trunk (starts with a skip-prologue choice); sc/0001-0005 = the five
  routes; sc/0006 = finale (L0 ends on the 終 end mark); sc/0007-0031 = one short "card combination" event each.
  Every route body and every ending branch ends `FFF7 0008` = the route-end card screen (G/N/E rows of 5 cards);
  then end -> save screen -> back to title. FF5F = show a choice, FF7C/FF7D/FF7E = jump on its result.
- Buttons in story: START = system menu (save, load, title, card, s.shot, option), TRIANGLE = backlog.
- **Saves** (`NPJH50766ICHIZON2P_DATA/SAVE.BIN` 417,808 bytes, SYSTEM.BIN 8,208) are sceSavedata-encrypted.
  PPSSPPHeadless ignores `memstick/PSP/SYSTEM/ppsspp.ini`; pass `--appendconfig=<ini>` with `[SystemParam]
  EncryptSave = False` and it writes and reads plain files (0x66000 / 0x2000, 16 bytes shorter). Editor:
  `tools/debug/save.py` (make / show / set / test / stress), fields in `tools/debug/save_layout.tsv`.
  - SAVE.BIN = 100 directory entries of 0x40 (what the load list reads) + 100 slots of 0x1000 from 0x2000. Checksum
    (EBOOT 0x3F9E4) = rol4((0x5555 + byte sum) & 0xFFFF): slot +0xFFE over +0..+0xFFD, copied to its directory
    entry +0x3C; directory entry +0x3E over its +0..+0x3D; SYSTEM.BIN +0x1FFE over +0..+0x1FFD (checked by
    0x3FA1C). The save builder is the loop at 0x3FAD4.
  - Slot: +0x04 resume **message id** (FFF0 operand, not a pc: saves survive bytecode re-layout), +0x08 play time
    in frames, +0x112 resume sc file. Verified by editing both and loading (`save.py test`).
  - The load list's label (session 45, from its drawer EBOOT 0x40970): directory entry byte +0x0C = kind (<0
    NODATA, 0 クリアデータ, 1 chapter, 2 デッキ作成中, 3 妄想中) and +0x13 = chapter when +0x0C is 1 (0 プロローグ,
    1-5 第Nルート, 6 エピローグ; = static 0x187F8B, which FFEF sets: warps skip FFEF, so their saves say プロローグ).
    Both mirrored in the slot (`save_layout.tsv` state / chapter; `save.py set` writes both). Verified in game:
    work/saves/e_chapters (`tools/debug/stresstour.py`, work/qa/stressqa).
- **FFEF n m** (handler 0x18BC; session 38): unless ctx+0xC is set, stores n at ctx+0x1486, m at +0x1488 and
  n (clamped to 6) at static **0x187F8B** (0x187F78 + 0x13), then the game moves to sc n. 0x187F8B is the
  route / chapter number the save code reads (0x40990: 0 / 1-5 / 7-10 = the load list's chapter label, guess:
  likely the unmapped label variable above; it is also the route the random card picker 0xEE20 uses). sc 0 uses
  FFEF 1-5 at the ends of its route branches, sc 5 FFEF 0006 after the true end.
- The VM opcode **FFEC n** shows visual n through the player at 0x5278C (n < 4: movie table entries op/ed.pmf at
  static 0x12A9A0; else an image id). Jump table at static 0x113FA8, indexed by opcode - 0xFEFF. `FFEC 0001`
  (ed.pmf, the staff credits) occurs once: sc/0005 0x4D6FA, route 5's true end, before `FFEF 0006` (the route-6
  card screen); the game then moves on to sc/0006 by itself. Warp scene `ending` (`--shot-every 120` for the roll).

## EBOOT

Decrypted with PPSSPP (`DumpFileTypes = 7`), saved as `work/re/eboot/EBOOT.ELF` (1,671,968 bytes, relocatable,
segment 0 at file 0xC0 = vaddr 0; `work/re/eboot/text.bin` is segment 0 raw for `disasm.py --base 0`).
Japanese in it: 21 UTF-8 strings at 0x128858-0x129588 (save/load/install system messages, `%dKB`) and two
pointer tables of glyph strings (save labels, card titles): `text.md`.
