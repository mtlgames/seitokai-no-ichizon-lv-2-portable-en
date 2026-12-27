# Seitokai no Ichizon Lv. 2 Portable (PSP) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `<SKILL_DIR>/SKILL.md`; `$SKILL` = the directory holding its SKILL.md, printed by `python tools/skill.py`). Read it before ROM, text or QA work.
Sequel to the DS game: `../seitokai-no-ichizon-ds-suru-seitokai-en` (glossary, names, style) is the reference.

## Commands (run from repo root)
- Extract:  `python -X utf8 tools/extract.py [--check]` -> script/sc/NNNN.json + script/system.json (merges, never clobbers `en`; needs `tools/unpack.py` output and the EBOOT dump)
- Build:    `python -X utf8 tools/build.py [--marker]` -> build/seitokai2_en.iso + build/sc (checks `rom.sha1` first; needs `pip install pyeboot` to re-sign the EBOOT, and ffmpeg with libx264 for the English credits movie, `tools/edmovie.py`, cached in build/ed_en_*.pmf)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this; `--slow` adds ISO hashing and rebuilds)
- Smoke:    `python -X utf8 $SKILL/scripts/emu.py build/seitokai2_en.iso --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Warp:     `python -X utf8 tools/debug/warp.py SCENE|--all|--list|--script FILE:LABEL` (cold boot -> shot in work/qa/warp, state in work/states; scenes in `tools/debug/scenes.tsv` + every story section; never ask the user to play to a scene)
- Saves:    `python -X utf8 tools/debug/save.py make NAME --at FILE:LABEL|show|set|test|stress` (plain saves via `--appendconfig` EncryptSave=False; work/saves; layout `tools/debug/save_layout.tsv`)
- Cover:    `python -X utf8 tools/debug/textsweep.py strings|sc all|album|dialogs` (work/qa/cover), then `$SKILL/scripts/textcover.py work/qa/cover work/qa/cover/strings.tsv --waive docs/text_unshown.tsv`
- Release:  `python -X utf8 tools/release.py` (xdelta patch + verify; never publish without the user)
- Clean:    `python -X utf8 "$(python tools/skill.py)/scripts/clean.py"` (published projects: lists rebuildable/downloadable files; `--yes` deletes)
- Hooks:    `git config core.hooksPath tools/hooks` (once per clone)

## Paths
- Original ISO: `rom/Seitokai no Ichizon Lv. 2 Portable (Japan).iso` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: PPSSPPHeadless QA build `qa-3` (one per machine, `%LOCALAPPDATA%\translate-retro-game\ppsspp-headless\`, via `$SKILL/scripts/fetch_emu.py ppsspp-headless`); the windowed PPSSPP v2.0 for people and the EBOOT dump in `tools/ppsspp/` (gitignored). Savestates: `work/states/`.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- PSP: OK = circle, cancel = cross. The attract loop needs START to skip to the title (`tools/routes/boot.txt`). Ship a signed EBOOT, never the decrypted dump.

## Status
`docs/status.md`: done, next, open bugs. Update it at the end of every session.
