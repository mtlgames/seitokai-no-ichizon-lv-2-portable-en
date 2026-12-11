# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build in progress (2026-12-12: msg, choice, card (= CG titles), utf8
  measured; `boxes.py` reports 2 problems: `save` and `sfo` rows still missing).
- **Done:**
  - Phase 5, session 3 (2026-12-12; notes `docs/re/font.md` §Measured/§Open):
    - `eboot:card.NN` are the **CG album titles** (title bar, 44 letters; row `card`). Backlog shows marker pages.
    - OS dialog shot (row `utf8`, `px`): truncated SAVE.BIN (work/saves/bad_size) -> Continue -> MsgDialog.
    - `sfo:TITLE` goes into PARAM.SFO (`tools/sfo.py`, copy of the skill's; insert `self.sfo`, build.py).
    - `tools/boxes_export.py` -> work/boxes_text.tsv (en pre-wrapped like insert.py); `tools/boxes.py` copied.
    - Debug tools: `pspdbg.run_until_bp` drops stale cpu.stepping events (the "bogus hit"); `bphit.py --save DIR`
      (cold boot with a save, STATE "-"); `save.py shot --iso`; `tools/debug/cardpoke.py` (deck table dump/poke on
      the card screen; ids there were all 0 with no cards owned, so it did not show titles).
    - Marker build smoke ok (sha1 24693bed...), check.py 116 passed.
  - Phase 5, session 2 (2026-12-12; notes `docs/re/font.md` §Measured, `docs/boxes.tsv`, shots
    `docs/screenshots/boxes/`):
    - `build.py --qa ID=TEXT` (repeatable; TEXT `TORTURE` = all ASCII, `FILL:N` = N letters) overrides any string;
      `build.py --debug` adds QA-only EBOOT patches (`eboot.DEBUG`: card titles always shown).
    - Page breaks verified in-game; torture line OK; m/w/M/W hand-drawn (`enfont.PIXEL`); markers now fit one page.
    - Choice bar measured: 44 letters, one line (`insert.CHOICE_WIDTH`).
    - `eboot.patch_strings`: save labels + card titles repacked inside each table's string pool, pointers rewritten
      (pool: save 0x120 bytes, card 0x4FA; markers fill the card pool exactly); UTF-8 dialog strings in place.
      `insert.Inserter.system()` encodes them before lt.bin is built. Test `test_strings_identity_and_repack`.
    - scenes.tsv: in-story menu scenes wait 600 frames (START is ignored while a full page types, ~300 frames).
    - `tools/debug/bphit.py`: breakpoint probe from a state (first run gave a bogus hit; see font.md §Open).
  - Phase 5 so far (2026-12-12; notes `docs/re/font.md`, decision D10):
    - `tools/sclayout.py` re-lays out an sc file with new text (label table, message table, choice records moved;
      resealed); `tests/test_insert.py`: identity on all 32 files, growth keeps every non-text instruction.
    - `tools/insert.py` (JSON -> sc files + lt.bin; `en` else marker `<id> The quick brown fox...` with `--marker`,
      else JP), word wrap 44 x 3, pages joined by `FFFB FFF0 no spk FFFF` (unverified in-game).
    - `tools/enfont.py`: two-letter pair glyphs (PT Sans Narrow Bold, `fonts/`), allocated from glyph 0x200 by use.
      In-game check: alphabet + digits + punctuation all readable with LEFT=3.
    - `tools/eboot.py` (pyeboot: `pip install pyeboot`): decrypt from the ISO, patch (script buffer size; **sc sector
      table 0x12AF98**, which the game reads sc files by), re-sign; `tests/test_eboot.py`.
    - `build.py --marker` -> build/seitokai2_en.iso (+ build/sc/ for warp); smoke ok. `warp.py --iso build/...`
      now reads build/sc and maps `pc` scenes to the built file. `scvm.Script.end` now stops before the trailer.
  - Phase 4 (2026-12-12): `tools/extract.py` (+ codec and string finders `tools/sctext.py`, speakers
    `tbl/speakers.tsv`) -> `script/sc/NNNN.json` x32 + `script/system.json`: 24,595 entries = 24,056 messages,
    300 choice options (150 blocks, placed in story order at their FF5F, `after` = preceding message), 13 EBOOT
    save labels + 81 card titles (two FFFF-string pointer tables, newly found: phase 1 missed them), 21 EBOOT UTF-8
    dialog strings (`max` = in-place room), PARAM.SFO TITLE. Merge never clobbers `en` (`jp-changed` status;
    vanished translated ids need `--force`). Tests `tests/test_extract.py`: codec roundtrip over all 65,536 words,
    per sc file the JSON's jp re-encoded over every run gives the identical file, coverage (no glyph word outside
    a run), EBOOT roundtrip and table contiguity, merge. Notes: `docs/re/text.md`. Gap the tests can't see:
    kanji-only or code-built strings elsewhere in the EBOOT (the marker build shows them).
  - Phase 3 (2026-12-12): `tools/build.py` (checks `rom.sha1`, rebuilds changed CPKs, swaps files into a copy of
    the ISO -> build/seitokai2_en.iso; `collect_edits()` is the hook for insertion). `--identity` rebuilds sc.cpk
    and union.cpk with no edits and puts them back: byte-identical to the dump (sha1 9ad4fbe5...), smoke ok.
    `tools/cpk.py` (repo copy of the skill's, + ITOC-only rebuild: regenerates the masked ITOC, moves a file
    between DataL/DataH when it crosses 64 KB) and `tools/iso9660.py` (copy). Tests `tests/test_build.py`: sc
    identity, growth (file moves to DataH, other files intact, stable re-rebuild), ISO append; slow: union and
    ISO identity.
  - Phase 2 (2026-12-12): `tools/debug/warp.py` (+ `pspdbg.py` debugger helpers, `scdis.py` sc disassembler,
    `scenes.tsv`). Cold boot -> any sc file:label by hijacking New Game's set-script call (EBOOT 0x1C40C) and
    poking the VM pc; 107 auto story sections (every route body and ending branch, all 32 files) + title, menus,
    options, extras (CG, sound, card deck), install, system menu, backlog, save, card screen, end mark, and
    `ending` (ed.pmf staff credits: VM op FFEC 0001 at sc/0005 0x4D6FA; `--shot-every 120` shoots the roll).
    `warp.py --all` regenerates every shot (work/qa/warp) and state (work/states/<scene>.ppst): 126/126 ok
    (2026-12-12; save_after_route re-run after a check fix). Story shots
    reviewed by the review agent (sheets in work/qa/warp_sheets): the 25 card events sc07-31 all open on the same
    line by design; two black sc02 shots fixed by a longer default wait (600 frames). Runtime map and game flow:
    `docs/re/script.md` §Runtime addresses.
  - Save editor `tools/debug/save.py` (+ `save_layout.tsv`, `tests/test_save.py`): plain saves through
    `--appendconfig` EncryptSave=False; checksums mapped (EBOOT 0x3F9E4) and fixed on every edit; resume file
    (+0x112), message id (+0x04) and play time (+0x08) edited and load-tested (`save.py test` asserts the VM lands
    on the saved file and message). `save.py stress` -> work/saves/stress_full (100 slots, 99:59) and
    stress_zero_time, both load. Notes: `docs/re/script.md` §Saves.
  - Step 0: tools, pre-commit hook (`core.hooksPath tools/hooks`, runs `tools/check.py`), guard hook from the
    plugin, `rom.sha1`, AGENTS.md, decisions D1-D9. Emulator: PPSSPPHeadless qa-3 (shared install); routes
    `tools/routes/boot.txt` (to title menu), `tools/routes/newgame.txt` (title -> New Game -> first lines).
  - Phase 1 recon (`docs/re/README.md` index):
    - Script VM fully walked (`tools/scvm.py`; every sc file walks to its end, all 24,056 messages, labels and
      choice records land on instructions; `tests/test_recon.py`). Jumps are label indices, never offsets.
      Messages `FFF0 id spk FFFF text (FFFE text)* FFFB|FFFD`; choices are `text FFFF 0000 label` blocks.
    - Every sc/union file ends in a 16-byte checksum the game checks (`tools/datasum.py`; verified by a
      corrupt-and-boot test). Reseal every edited file.
    - Script buffer is a fixed 0x120000 alloc (EBOOT 0x1B3B8); sc/0001 has 12 KB headroom. Must raise it (or
      split files) before English goes in: decide in phase 5. Free space notes in `docs/re/README.md`.
    - Text table `tbl/jp.tbl` (`tools/make_tbl.py`): JIS order to 0x0D7F, hand-mapped tail 0x0D80-0x0DF5
      (`tbl/font_tail.tsv`).
    - Graphics survey `docs/re/graphics.md`: union.cpk images decoded (`tools/unionimg.py`), pr.bin resources
      (`tools/primg.py`), movies (ED credits burned in). Biggest jobs: 77 cards (pr 20-96), nameplates (pr 13),
      system-text atlas (pr 0), menu atlases (union 1219-1231), ED credits.
  - RE helpers in `tools/re/` (VM handler summaries, PPSSPP breakpoint example `bp_tail.py`).
- **Next (phase 5, rest):** (1) Find where `eboot:save.NN` draws (font.md §Open has the window-grid leads and every
  screen already ruled out); measure -> row `save` (copy width is 22 cells = 44 letters, like `card`). (2) `sfo`
  row: shot the title in the windowed PPSSPP game list (tools/ppsspp) or rule it byte-max-only (`px`). (3) Then
  `python -X utf8 tools/boxes_export.py && python -X utf8 tools/boxes.py work/boxes_text.tsv docs/boxes.tsv`
  exits 0: add both to check.py (not before: the pre-commit hook would block). (4) Backlog with a 2-page message
  (both pages listed? voice replay on page 2?). (5) `warp.py --all` on the marker build (heap headroom with the
  bigger script buffer) and `jp_left.py` on it. Font polish later (VWF in 0x4E9A0/0x30A0C is the upgrade path).
- **Open questions (non-blocking):** pr.bin palette assignment (needed before redrawing pr images); MAP sprites
  with extra layers don't compose yet (character art only); logo (union 1219 / op.pmf) has no official English
  version: decide in phase 8 under D5. Save list chapter label (プロローグ / route titles) not mapped: a story
  variable warps never set; needed for phase 8's load-list stress save (`docs/re/script.md` §Saves). SYSTEM.BIN
  unlock flags (CG album / card deck full lists for stress) not mapped yet: only +0x11C2 changed after a route
  clear. Also: ed.pmf credits are a movie (re-encoding a PMF with English credits is a phase-8 graphics job).
- **Open bugs:** none (no build).
- **Waiting on the user:** nothing.
