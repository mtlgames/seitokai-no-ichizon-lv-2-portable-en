# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon in progress (Step 0 done 2026-12-12). No build yet.
- **Done:**
  - Step 0: tools copied (`tools/skill.py`, `tbl.py`, `bps.py`, `romdiff.py`), pre-commit hook (`core.hooksPath
    tools/hooks`, runs `tools/check.py`; a failing test blocks the commit: checked), guard hook comes from the plugin
    (canary `sed -i` blocked: checked), `rom.sha1` pinned, AGENTS.md filled, decisions D1-D9 recorded.
    Emulator: PPSSPPHeadless qa-3 (shared install) boots the ISO; scripted input works (`tools/routes/boot.txt`:
    START skips the attract loop, START again opens the title menu, circle = OK). Windowed PPSSPP v2.0 in
    `tools/ppsspp/` (portable memstick there) was used for the EBOOT dump.
  - Skill fixes this session (marketplace copy, see `docs/skill-gotchas.md`): `psp.py` no longer passes `--ppge`
    (qa-3 rejects it); `cpk.py` reads masked @UTF tables and ITOC-only CPKs.
  - Recon (`docs/re/README.md`, `docs/re/script.md`): sc.cpk = 32 script files, 24,056 messages; message table at
    0x90 (offsets rel. 0x8000) verified; text = u16 glyph indices into lt.bin (18x18 4bpp font, JIS X 0208 order);
    control codes FFF0 (msg header), FFFF (text start), FFFE (line end), FFFB (end); `tools/fontmap.py` maps glyphs
    to characters (`work/re/fontmap.tsv`, 398 flagged rows). EBOOT decrypted (`work/re/eboot/EBOOT.ELF`); the
    message-text walker is at 0x4EB80.
- **Next (phase 1, to meet its done-when):**
  1. Find the main script VM in the EBOOT and record every opcode's operand count and which operands are offsets
     (jumps/choices/calls), plus what the 0x8000 table and the 32-byte records at 0x80+recRel are. Write it in
     `docs/re/script.md`. Check by walking every sc file opcode-by-opcode from 0x8000 to its end with no unknown op.
  2. Free space: files are padded per CPK entry (0x800) and the CPK can be rebuilt larger (cpk.py rebuild; needs
     ITOC support in `rebuild`, not written yet); the ISO can grow (iso9660 appends). Record it.
  3. Graphics-text survey (`references/graphics.md` §Survey): union.cpk (1,232 files; find the image format: no
     GIM magic at offset 0, maybe wrapped/compressed), pr.bin, the title menu, boot notices, op/ed movies,
     PARAM.SFO/ICON0/PIC1. List every tile-drawn Japanese element.
  4. Review the 398 flagged font rows (render them beside their guess) before building `tbl/`.
- **Open bugs:** none (no build).
- **Waiting on the user:** nothing.
