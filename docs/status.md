# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build next (phase 2 debug tool done 2026-12-12). No build yet.
- **Done:**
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
- **Next (phase 3, identity build):** unpack -> repack the ISO with no edits, byte-identical, as a test. Needs
  ITOC-only support in `cpk.py rebuild` (skill gotcha: rebuild() assumes a TOC; copy the fixed cpk.py into
  `tools/`), `iso9660.py` patch/rebuild, and a `tools/build.py` that checks `rom.sha1` first. Then phase 4
  (extract: scvm walk -> script/ TSVs, roundtrip test).
- **Open questions (non-blocking):** pr.bin palette assignment (needed before redrawing pr images); MAP sprites
  with extra layers don't compose yet (character art only); logo (union 1219 / op.pmf) has no official English
  version: decide in phase 8 under D5. Save list chapter label (プロローグ / route titles) not mapped: a story
  variable warps never set; needed for phase 8's load-list stress save (`docs/re/script.md` §Saves). SYSTEM.BIN
  unlock flags (CG album / card deck full lists for stress) not mapped yet: only +0x11C2 changed after a route
  clear. Also: ed.pmf credits are a movie (re-encoding a PMF with English credits is a phase-8 graphics job).
- **Open bugs:** none (no build).
- **Waiting on the user:** nothing.
