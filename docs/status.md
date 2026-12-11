# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool next (phase 1 recon done 2026-12-12). No build yet.
- **Done:**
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
- **Next (phase 2, debug tool):** a way to reach any scene from a cold boot without playing: likely poke the VM
  (context at EBOOT 0x188C18: +4 = pc; script buffer pointer, label table at +0x14A0) to jump to a chosen
  file/label, or set story flags; plus a save editor if the save format is simple. Write the scene list (each
  route 1-5 start, chapter cards, choices, card screens, minigames, ending/credits) in `tools/debug/`, one shot
  each from a cold boot. Then phase 3 (identity build) needs ITOC support in `cpk.py rebuild`.
- **Open questions (non-blocking):** pr.bin palette assignment (needed before redrawing pr images); MAP sprites
  with extra layers don't compose yet (character art only); logo (union 1219 / op.pmf) has no official English
  version: decide in phase 8 under D5.
- **Open bugs:** none (no build).
- **Waiting on the user:** nothing.
