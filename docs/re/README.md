# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `script.md` | sc.cpk layout, message table, choice records, label table, VM opcode lengths, checksum trailer, script buffer, text encoding, font lt.bin, EBOOT dump | verified (`tools/scvm.py`, `tests/test_recon.py`) |
| `font.md` | English engine: renderer (16 px advance, hidden left columns), pair font, sc sector table, EBOOT re-sign | verified in-game (marker build) |
| `text.md` | every text source (sc messages, choices, EBOOT glyph and UTF-8 strings, SFO), codec, coverage, speakers | verified (`tests/test_extract.py`) |
| `graphics.md` | union.cpk / pr.bin / movie formats and the graphics-text survey | formats verified by decode; pr.bin palettes unknown |
| this file, below | every file on the ISO and in the CPKs: what it holds; free space | verified unless marked |

Earlier patches: none found (web search 2026-12-12). Text table: `tbl/jp.tbl` (`tools/make_tbl.py`; glyphs
0x0D80-0x0DF5 hand-assigned in `tbl/font_tail.tsv`).

## Free space and growth

- **Script files** grow freely in the bytecode (jumps are label indices; rebuild the label table, message table
  and choice records, then reseal the checksum trailer), but the game loads each sc file into one fixed
  `alloc(0x120000)` buffer (EBOOT 0x1B3B8). sc/0001 is 0x11D000: 12 KB headroom. English needs that size
  raised in the EBOOT (and free heap checked at runtime) or the big story files split. Decide in phase 5.
- **CPKs**: files sit uncompressed in ID order, 0x800-aligned; a CPK can be rebuilt with larger files
  (`tools/cpk.py rebuild` regenerates the ITOC: DataL holds 16-bit sizes, DataH the rest, so a file that crosses
  64 KB moves from L to H; the ITOC must still fit below ContentOffset: sc 0x7E0 bytes free for 0x220 now, union
  0x2800 for 0x20F0. Verified: no-edit rebuild is byte-identical for both, `tests/test_build.py`). Every changed sc/union file needs its checksum trailer resealed.
- **ISO**: `iso9660.py put` keeps a file in place if it fits its sectors, else appends it at the end of the
  image; sc.cpk sits before union.cpk, so a larger sc.cpk is appended.
- **EBOOT**: the shipped EBOOT is encrypted; a patched one must be re-signed (AGENTS.md: ship a signed EBOOT).
- **pr.bin**: offsets come from an EBOOT table (0x12AAD0), so resources can move if that table is patched.

## ISO files

| File | Size | What | State |
|---|---|---|---|
| `SYSDIR/EBOOT.BIN` | 1.67 MB | `~PSP` encrypted main ELF (decrypted dump: `work/re/eboot/EBOOT.ELF`) | verified |
| `SYSDIR/BOOT.BIN` | 1.67 MB | all zeros (dummy) | verified |
| `SYSDIR/UPDATE/*` | | firmware update, untouched | - |
| `INSDIR/0000.DNS` | 92 MB | PGD-encrypted install data (the game's "install" option); probably a copy of union.cpk/vo data | guess |
| `USRDIR/DATA/sc.cpk` | 5 MB | script, 32 files (`script.md`) | verified |
| `USRDIR/DATA/union.cpk` | 90.6 MB | 1,232 files by ID, ITOC-only like sc.cpk. 0000-0228 HCA audio (masked header `C8 C3 C1 00`); 0229-1231 images: palette + optional MAP sprite header + gzip swizzled pixels (`graphics.md`) | verified |
| `USRDIR/DATA/lt.bin` | 588 KB | the text font (`script.md`) | verified |
| `USRDIR/DATA/pr.bin` | 2.4 MB | 200 UI resources (offset table in the EBOOT): system-text atlas, nameplates, menus, 77 cards, palettes (`graphics.md`) | verified layout; palettes unassigned |
| `USRDIR/DATA/op.pmf`, `ed.pmf` | 11 / 16.6 MB | opening / ending movies (PSMF); ED has Japanese staff credits burned in, OP a handwritten quote and the logo | verified (ffmpeg) |
| `USRDIR/DATA/se.awb`, `vo.awb` | | sound effects, voices | - |
| `PSP_GAME/PARAM.SFO`, `ICON0.PNG`, `PIC1.PNG` | | XMB title (Japanese) and images; also copies in `USRDIR/DATA/` | - |

Title screen menu: union 1219 atlas; boot notices: union 0492 / 0493 (`graphics.md`).
