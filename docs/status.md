# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool in progress (warp done; credits scene and save editor left). No build yet.
- **Done:**
  - Phase 2 (2026-12-12): `tools/debug/warp.py` (+ `pspdbg.py` debugger helpers, `scdis.py` sc disassembler,
    `scenes.tsv`). Cold boot -> any sc file:label by hijacking New Game's set-script call (EBOOT 0x1C40C) and
    poking the VM pc; 107 auto story sections (every route body and ending branch, all 32 files) + title, menus,
    options, extras (CG, sound, card deck), install, system menu, backlog, save, card screen, end mark.
    `warp.py --all` regenerates every shot (work/qa/warp) and state (work/states/<scene>.ppst). Runtime map and
    game flow: `docs/re/script.md` §Runtime addresses.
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
- **Next (finish phase 2):** (1) ending movie ed.pmf with burned-in credits: find what plays it (movie table
  static 0x12A9A0, entry 1; player near EBOOT 0x52980; try a bp there in normal play, or the true-end flag the
  card screen checks) and add an `ending` scene. (2) `tools/debug/save.py`: saves are sceSavedata-encrypted;
  try `EncryptSave = False` in the run's memstick `PSP/SYSTEM/ppsspp.ini`, map SAVE.BIN by diffing two saves,
  check any checksum, prove an edited save loads. (3) `warp.py --all` passed 125/125 RAM checks (2026-12-12); menu
  shots checked by eye, the 107 story shots only spot-checked: look over work/qa/warp, then phase 3 (identity build; ITOC in `cpk.py rebuild`).
- **Old phase 2 plan (done as above):** a way to reach any scene from a cold boot without playing: likely poke the VM
  (context at EBOOT 0x188C18: +4 = pc; script buffer pointer, label table at +0x14A0) to jump to a chosen
  file/label, or set story flags; plus a save editor if the save format is simple. Write the scene list (each
  route 1-5 start, chapter cards, choices, card screens, minigames, ending/credits) in `tools/debug/`, one shot
  each from a cold boot. Then phase 3 (identity build) needs ITOC support in `cpk.py rebuild`.
- **Open questions (non-blocking):** pr.bin palette assignment (needed before redrawing pr images); MAP sprites
  with extra layers don't compose yet (character art only); logo (union 1219 / op.pmf) has no official English
  version: decide in phase 8 under D5.
- **Open bugs:** none (no build).
- **Waiting on the user:** nothing.
