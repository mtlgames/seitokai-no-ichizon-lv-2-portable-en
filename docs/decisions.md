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
| D9 | 2026-12-12 | Reference project | - | Sequel to the DS game; reuse `../seitokai-no-ichizon-ds-suru-seitokai-en` (glossary, style, names) as reference. |
