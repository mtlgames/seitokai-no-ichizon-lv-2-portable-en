# Script and text (sc.cpk)

Files: `PSP_GAME/USRDIR/DATA/sc.cpk` (4.99 MB), CRI CPK, **ITOC-only** (32 files by numeric ID, no names), @UTF
tables masked with CRI's XOR keystream (m=0x655F, m*=0x4115 per byte). `$SKILL/scripts/cpk.py` reads both since
this session (see docs/skill-gotchas.md). Files are stored uncompressed (FileSize == ExtractSize), laid out in ID
order from ContentOffset (0x1000), each padded to Align 0x800. **verified**: entry ends match the file size;
`tools/unpack.py` extracts them to `work/cpk/sc/NNNN.bin`.

## File layout (sc/NNNN.bin) - partly verified

| Offset | Content | State |
|---|---|---|
| 0x00 | u32 = global message-number base of this file (0001: 0x93, 0002: 0x12B2, ... 0031: 0x3F58; 0000: 0) | guess (monotonic, plausible) |
| 0x80 | header: u32 tableRel (=0x10), u32 msgCount, u32 recRel, u32 recCount | verified for 0001 |
| 0x80+tableRel (0x90) | msgCount x u32 **message offsets, relative to 0x8000** | verified: all 300 tested land 6 bytes before an FFFF (0001) |
| 0x80+recRel | recCount x 32-byte records `{u32 id, u32 off, u32 off2, 0...}` (offsets also relative to 0x8000, point near the end of the code) | guess |
| 0x8000 | another table of u32 offsets (relative to 0x8000?) then the bytecode | guess |
| 0x8000+... | bytecode stream: messages inline between opcodes, to the end of the file (files are full; last byte nonzero, size a multiple of 0x1000) | verified |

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
  0x4E9A0 for variable-length ones). This is only the text walker, not the main VM. **Next step**: find the main
  VM dispatch (same EBOOT; search for jump tables indexed by `op - 0xFFxx`) and write down every opcode's operand
  count and which operands are code offsets (jumps, choices, calls). Needed before text can grow (phase 3/4).

## Font: lt.bin - verified

`PSP_GAME/USRDIR/DATA/lt.bin`, 587,776 bytes, no header: 18x18 glyphs, 4 bpp (low nibble = left pixel), 162 bytes
each, 3,628 cells (glyphs 0x0000-0x0DFF used, the tail blank). Strokes use high values, a lower-right shadow low
values. Order = JIS X 0208 with no gaps (cp932 order: space, row 1 symbols, row 2, digits, Latin, kana, Greek,
Cyrillic, level-1 kanji, then a subset of level-2 kanji). `tools/fontmap.py` aligns glyphs to cp932 order by DP
over image similarity -> `work/re/fontmap.tsv` (index, char, score, flag; 398 low-score rows flagged '?' to review,
mostly level-2 kanji). Spot check: sc/0001 decodes to fluent Japanese ("青春はギャンブルだ、ということですかね！？").
`tools/font.py grid OUT.png FIRST COUNT` draws a labelled grid.

English plan (to decide in phase 5): the glyph cells are 18 px, fixed advance unless the renderer has widths.
Options: a VWF hack in the EBOOT renderer, or digraph glyphs (two 9 px letters per cell; ~1-1.5k bigrams fit in
the 3.6k cells). Either way English runs longer than the Japanese, so the bytecode must be re-laid-out with every
offset fixed (message table, record table, 0x8000 table, jump operands).

## EBOOT

Decrypted with PPSSPP (`DumpFileTypes = 7`), saved as `work/re/eboot/EBOOT.ELF` (1,671,968 bytes, relocatable,
segment 0 at file 0xC0 = vaddr 0; `work/re/eboot/text.bin` is segment 0 raw for `disasm.py --base 0`).
Japanese in it: ~20 UTF-8 strings at 0x128858-0x129588 (save/load/install system messages, `%dKB`). Nothing in
the game's 16-bit encoding found there yet.
