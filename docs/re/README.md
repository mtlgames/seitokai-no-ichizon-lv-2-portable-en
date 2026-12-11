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
| `script.md` | sc.cpk layout, message table, text encoding and control codes, font lt.bin, EBOOT dump | encoding + message table verified; opcode lengths and jump operands not yet |
| this file, below | every file on the ISO and in the CPKs: what it holds | partly guessed |

## ISO files

| File | Size | What | State |
|---|---|---|---|
| `SYSDIR/EBOOT.BIN` | 1.67 MB | `~PSP` encrypted main ELF (decrypted dump: `work/re/eboot/EBOOT.ELF`) | verified |
| `SYSDIR/BOOT.BIN` | 1.67 MB | all zeros (dummy) | verified |
| `SYSDIR/UPDATE/*` | | firmware update, untouched | - |
| `INSDIR/0000.DNS` | 92 MB | PGD-encrypted install data (the game's "install" option); probably a copy of union.cpk/vo data | guess |
| `USRDIR/DATA/sc.cpk` | 5 MB | script, 32 files (`script.md`) | verified |
| `USRDIR/DATA/union.cpk` | 90.6 MB | 1,232 files by ID, ITOC-only like sc.cpk. 0000/0001 start `C8 C3 C1 00` = masked "HCA" audio header; others unknown (no GIM magic at offset 0: images likely in a custom format) | partly guessed |
| `USRDIR/DATA/lt.bin` | 588 KB | the text font (`script.md`) | verified |
| `USRDIR/DATA/pr.bin` | 2.4 MB | high entropy (7.56 bits/byte) after a sparse header: packed images? | unknown |
| `USRDIR/DATA/op.pmf`, `ed.pmf` | 11 / 16.6 MB | opening / ending movies (PSMF); burned-in text not yet checked | - |
| `USRDIR/DATA/se.awb`, `vo.awb` | | sound effects, voices | - |
| `PSP_GAME/PARAM.SFO`, `ICON0.PNG`, `PIC1.PNG` | | XMB title (Japanese) and images; also copies in `USRDIR/DATA/` | - |

Title screen menu (はじめから / つづきから / オプション / エクストラ / インストール) and the boot notices are
graphics or rendered text: not located yet (graphics survey is still to do).
