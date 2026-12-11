# Text sources and the extraction (phase 4)

`python -X utf8 tools/extract.py` -> `script/sc/NNNN.json` (one per sc file) + `script/system.json`. Codec and
string finders in `tools/sctext.py`; tests `tests/test_extract.py`. 24,595 entries (2026-12-12).

| Source | Entries | Form | State |
|---|---|---|---|
| sc messages | 24,056 | `FFF0 msgno speaker FFFF <text> FFFB\|FFFD`; text = glyphs + FFFE only | verified: every message, no other op inside text |
| sc choices | 300 options in 150 blocks | `(<glyphs> FFFF 0000 label)* FFFF` at a label; 27 two-option, 123 three-option; record `{label, off1, off2, off3}` = option text starts; shown by `FF5F label 0` (1:1 with records) | verified |
| EBOOT save labels | 13 (`eboot:save.NN`) | FFFF-terminated glyph strings, pointer table vaddr 0x140028 | verified by xref + roundtrip |
| EBOOT card titles | 81 (`eboot:card.NN`, 13 empty) | same, pointer table vaddr 0x140110 (one lui/addiu ref at 0x439C0) | verified |
| EBOOT UTF-8 | 21 (`eboot:uOFFSET`) | NUL-terminated UTF-8, sceUtility save/install dialogs and save-data params; `max` = in-place room | verified roundtrip; which pointer reaches each: phase 7 |
| PARAM.SFO TITLE | 1 | XMB title (also `USRDIR/DATA` has image copies only) | - |

- **Codec**: one token per u16 word: the glyph's character, `[n]` = FFFE, `[XXXX]` = any other word (the two
  duplicated glyphs ― and 鎧 decode to their first code; 0x0DA6 has no table entry). Roundtrip is exact for all
  65,536 words.
- **Coverage** (`sctext.sc_coverage`, run against the original files): every glyph/FFFE word the bytecode walk meets
  is inside a message, a choice block or the trailing zero padding. EBOOT: the two tables reach their blocks end to
  end. A scan of the EBOOT for other glyph runs (kana-heavy runs of 4+) found only these two blocks; strings made
  only of kanji or built by code would not show there: the marker build (phase 5) is the check.
- **Speakers** (`tbl/speakers.tsv`): the FFF0 speaker word is the index in the pr 13 nameplate list (0-7 verified
  from the lines, the rest a guess from that order); 26 = no nameplate (narration, system prompts).
- **EBOOT addresses**: file offset = vaddr + 0xC0 (segment 0). Save labels are padded with fullwidth spaces to a
  fixed width (11 cells); keep the padding rule in mind for the save screen box (phase 5).
- **Not text, kept out**: choice-block framing (`FFFF 0000 label`), message headers, the savedata secure keys
  beside the UTF-8 strings (`VRD-...-INSTALL` at 0x128E38 etc.), the product codes NPJH50766 / ICHIZON2P and paths.
- **Graphics text** (nameplates, cards, menus, route titles) is not in the script: `graphics.md`.
