# Skill gotchas

One line per gotcha: the reference file it belongs in, then the fact.

- scripts/psp.py + emulator-qa.md (PPSSPP): `fetch_emu.py ppsspp-headless` now installs qa-3, which rejects `--ppge` ("Unknown parameter") so every run died with "debugger port never opened". Fixed in the marketplace copy: `--ppge` only with env `PPSSPP_PPGE=1` (qa-1).
- scripts/cpk.py + platform-psp.md (Containers): CPKs can be ITOC-only (files by numeric ID, no TOC/names) with @UTF tables masked by CRI's XOR keystream (m=0x655F, m*=0x4115; masked tables start 1F 9E F3 F5). cpk.py now unmasks (and re-masks in set()) and lists ITOC files (name = ID, laid out in ID order from ContentOffset, Align-padded). rebuild() still assumes a TOC.
- platform-psp.md (EBOOT dump): windowed PPSSPP v2.0 with a `memstick/` folder beside the exe is portable; `memstick/PSP/SYSTEM/ppsspp.ini` with `[General] DumpFileTypes = 7` dumped `<ID>_EBOOT.BIN` (decrypted ELF) after ~25 s of boot.
