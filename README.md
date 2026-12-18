# Seitokai no Ichizon Lv. 2 Portable English translation

Unofficial English fan translation of **Seitokai no Ichizon Lv. 2 Portable** (生徒会の一存 Lv.2 PORTABLE; PSP,
Kadokawa Games, 2013): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Screenshots

<p>
  <img src="docs/screenshots/01-dialogue.png" alt="Dialogue" width="49%">
  <img src="docs/screenshots/02-card-deck.png" alt="Card deck" width="49%">
  <img src="docs/screenshots/03-sugisaki-eye.png" alt="Sugisaki eye" width="49%">
  <img src="docs/screenshots/04-title-menu.png" alt="Title menu" width="49%">
</p>

## Translation status

| Part | Status |
|---|---|
| Story: every scene, route, card event and ending | Translated |
| Menus, options, save/load, backlog, CG album, sound mode, card deck and card effects, system dialogs | Translated |
| Graphics with text: menu art, chapter and route cards, event banners and captions, cards, minigame screens | Redrawn in English |
| Opening movie quote, staff credits movie | Redrawn in English |
| Title logo; voice acting | Left in Japanese (the logo has no official English version) |

Names follow the official spellings where the game's own art gives them (Ken Sugisaki, Kurimu Sakurano, Chizuru Akaba,
Minatsu Shiina, Mafuyu Shiina), with honorifics kept, and match the
[DS game's translation](https://github.com/mtlgames/seitokai-no-ichizon-ds-suru-seitokai-en).

Known issues: see [Issues](../../issues). Tested in PPSSPP; untested on real PSP hardware (in particular the
re-encoded credits movie).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: unpack, extract, insert, graphics, movies, EBOOT patching, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md` | Rulings with their reasons; current progress and open bugs. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ISO

Needs Python 3.12+, `pip install pyeboot` (to re-sign the EBOOT), ffmpeg with libx264 on PATH (the English movies)
and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/seitokai-no-ichizon-lv-2-portable-en
cd seitokai-no-ichizon-lv-2-portable-en
# copy your dump to: rom/Seitokai no Ichizon Lv. 2 Portable (Japan).iso
#   (868,614,144 bytes, CRC32 6CF58A50, SHA-1 9ad4fbe55bdbf353cf9e96fb3133e6ff11ab7670;
#    Redump "Seitokai no Ichizon Lv. 2 Portable (Japan)", NPJH-50766; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/unpack.py                         # once: unpack the CPK archives into work/
python -X utf8 tools/build.py                          # -> build/seitokai2_en.iso
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Kadokawa Games' and is included only so
the translation can be checked against it. Seitokai no Ichizon Lv. 2 Portable is (c) Kadokawa Games and the rights
holders of Seitokai no Ichizon (Sekina Aoi, Fujimi Shobo); this project is not affiliated with them. Do not share
patched ISOs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
