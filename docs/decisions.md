# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

All of D1-D9 came with the one-shot harness's dispatch (2026-12-12), answered by the owner for every game.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-12 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). Owner default. |
| D2 | 2026-12-12 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist (the game's own art spells e.g. "Chizuru Akaba", "Mafuyu Shiina"), else an earlier fan patch (our DS prequel `seitokai-no-ichizon-ds-suru-seitokai-en`, whose glossary we reuse), else Hepburn without macrons. |
| D3 | 2026-12-12 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-12 | Abbreviations | engine work first (default), abbreviate | Engine work first; abbreviate only as a flagged last resort (skill default, pre-approved run). |
| D5 | 2026-12-12 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the Japanese logo only if it has no official English version. |
| D6 | 2026-12-12 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through checkpoints, report at the end. |
| D7 | 2026-12-12 | Existing saves / savestates | user's, none | None provided; build the debug tool as usual. |
| D8 | 2026-12-12 | Review agent | agent[:model[:effort]] | `claude` (the harness's setting, which wins over any other). |
| D10 | 2026-12-12 | English font engine (pre-approved run, agent's call under D4/D6) | VWF hack in the EBOOT renderer; two-letter pair glyphs in lt.bin; half-width | Pair glyphs: no renderer code, works in every path that draws lt.bin glyphs (box, backlog, choices, EBOOT strings), 44 letters x 3 lines a box; long lines go to extra pages, never abbreviated. VWF stays the upgrade path (`docs/re/font.md`). |
| D11 | 2026-12-12 | Backlog repeats page 1 for a 2-page message (pre-approved run, agent's call under D4/D6) | (a) new message numbers for continuation pages; (b) patch the backlog to keep the page's pc; (c) join pages in a wider entry; (d) tighten every message to one page | (d): only 69 messages spilled (121-172 letters, from word-wrap), all tightenable without abbreviating names or terms; no engine RE, no read-flag/voice risk. `tools/onepage.py`; a second page stays possible in the engine (insert.py) if a line ever needs it. |
| D12 | 2026-12-12 | Card-combo banner reading line and the 杉崎EYE flank words (pre-approved run, agent's call under D5/D6) | reading line: blank, the English again, romaji of the reading; flanks: whole word in one flank, a word per flank, the word split over both | Reading line = the katakana reading in Hepburn romaji (D2), e.g. "SAIGO NO HITOOSHI" under "One Last Push": it is what the line says (a pronunciation guide), fills the stripe the game draws anyway, and a blank stripe looks broken. Flanks: the word split over both as the Japanese splits 理 . 性 / 本 . 能 around CLOSE UP / LOW ANGLE: REA . SON, INST . INCT. Non-blocking: the user may prefer a blank reading line. |
| D13 | 2026-12-12 | Last docs/polish.md lines before v1.0 (pre-approved run, agent's call under D5/D6) | fix each; waive with a reason | Fixed: cards pr 34 / 81 / 62 (先輩 redrawn "SENPAI"), the op.pmf "thyself!" spacing. Waived as cosmetic and already passed by visual QA: faint inpaint patches (union 1205, 1192, 0250/0251 specks), small but readable text (1187, 0251 "CURRENCY", ed.pmf copyright line, album thumb 0250). Waived and listed as known issues in the release README: op.pmf Japanese fly-pasts (card 05 at 0:34, banner edge at 0:30; per-frame tracking for ~1 s), best-guess staff romanizations in the credits (no official spellings found offline). |
| D14 | 2026-12-12 | v1.0 xdelta carried 20.6 MB, over patchaudit's 16 MB cap (14.4 MB of it the re-encoded ed.pmf) (pre-approved run, agent's call under D3/D6) | raise MAX_CARRY_MB (needs the owner: ships more re-encoded original footage); carry less | Carry less, cap kept at 16: tools/edmovie.py keeps the 4 GOPs no card touches (logos) as the original's packs, padding packets keep the disc's own bytes as their body (skipped by length), video 1750 -> 1300 kbps (no visible loss, credits re-reviewed ok). Patch now carries 14.7 MB. |
| D9 | 2026-12-12 | Reference project | - | Sequel to the DS game; reuse `../seitokai-no-ichizon-ds-suru-seitokai-en` (glossary, style, names) as reference. |
