# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build next (phase 4 extract done 2026-12-12).
- **Done:**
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
- **Next (phase 5, engine spike + marker build):** (1) insertion: re-lay out each sc file from the JSON (rebuild
  message table, label table, choice records; every jump is a label index, so only those three tables move),
  reseal (`tools/datasum.py`), feed `build.collect_edits()`; EBOOT strings via their pointer tables (needs a
  re-signed EBOOT). (2) Raise the 0x120000 script buffer (EBOOT 0x1B3B8) or split files. (3) Font: English glyphs
  in lt.bin + VWF or digraphs (`docs/re/script.md` §Font). (4) Marker build: every line `[id] marker`, boot it,
  measure every box (message, choice, save label, card title, system dialog) for `docs/boxes.tsv`, `boxes.py`.
- **Open questions (non-blocking):** pr.bin palette assignment (needed before redrawing pr images); MAP sprites
  with extra layers don't compose yet (character art only); logo (union 1219 / op.pmf) has no official English
  version: decide in phase 8 under D5. Save list chapter label (プロローグ / route titles) not mapped: a story
  variable warps never set; needed for phase 8's load-list stress save (`docs/re/script.md` §Saves). SYSTEM.BIN
  unlock flags (CG album / card deck full lists for stress) not mapped yet: only +0x11C2 changed after a route
  clear. Also: ed.pmf credits are a movie (re-encoding a PMF with English credits is a phase-8 graphics job).
- **Open bugs:** none (no build).
- **Waiting on the user:** nothing.
