# Skill gotchas

One line per gotcha: the reference file it belongs in, then the fact.

- scripts/psp.py + emulator-qa.md (PPSSPP): `fetch_emu.py ppsspp-headless` now installs qa-3, which rejects `--ppge` ("Unknown parameter") so every run died with "debugger port never opened". Fixed in the marketplace copy: `--ppge` only with env `PPSSPP_PPGE=1` (qa-1).
