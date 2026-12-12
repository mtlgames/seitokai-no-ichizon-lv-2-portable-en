# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state.

Note: the 2026-12-12 playtest headings name sha1 dc8bed52 (the build when the reports were filed); the nine
sessions (work/playtest/<name>, tools/playtest.py) actually played build 154491ec.

## 2026-12-12 playtest - seitokai2_en.iso sha1 dc8bed523987
Evidence: `work/playtest/prologue-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in dc8bed52: eboot.patch_nameplates, every slot's backlog rect x 0 w 100) step 0023 - text - Backlog (triangle) - speaker name clipped on both sides: "Kurimu Sakurano" shows as "rimu Sakura" (first and last letters cut off, the name field is too narrow for the English name) - "rimu Sakura"
- [x] (ruled: the game's own behaviour, CLOSE UP / LOW ANGLE (pr 3) and the REASON / INSTINCT watermark are both the original's English art, no Japanese in pr 3) step 0047-0049 - text - "SUGISAKI EYE ENGAGED!" timed choice (REASON / INSTINCT bands) - an unselected option is drawn faint right on top of the REASON / INSTINCT watermark and merges into it, so before highlighting it the player reads "REALOSE USON" and "INSTW ANGINCT" (the options are "CLOSE UP" / "LOW ANGLE"); with a ~5 s timer the choices can't be read - "REALOSE USON" / "INSTW ANGINCT"
- [x] (fixed in dc8bed52: 選択画面へ "Selection" -> "Back"; "Hold" (HOLDする, the deck's hold action) and "Event" (イベントへ) kept; the list header "choice" is the original's English art) step 0014 - wording - Extras > Card Deck, list view (triangle) - footer reads "○ Hold / △ Event / × Selection": "× Selection" (back to the card grid) and "○ Hold" (also in the grid view, step 0013) don't say what the buttons do; list header "choice" is lower-case while the rest is title case - "○ Hold  △ Event  × Selection"
- [x] (fixed in 033a641e: 0000:m00162 "Right? Mafuyu's curious too.") step 0072 - wording - Route 1 opening, Mafuyu - reply to Ken's "has me seriously curious" is unclear on its own - "Right? Mafuyu too."

## 2026-12-12 playtest - seitokai2_en.iso sha1 dc8bed523987
Evidence: `work/playtest/ch1-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in dc8bed52) step 0008-0009 - text - backlog (triangle) - speaker names are clipped on both sides (first 1-2 letters and last letter cut off), every entry - "en Sugisa", "rimu Sakura", "afuyu Shiir", "natsu Shiii"
- [x] (ruled: the original's own English art, see the prologue line) step 0014-0016 - text - timed Reason/Instinct choice (Sugisaki Eye) - before you hold a direction, each bar shows its option word (CLOSE UP / LOW ANGLE) drawn over the split category label, so it reads as one garbled word - "REALOSE USON" (REA + LOSE U + SON), "INSTW ANGINCT" (INST + W ANG + INCT)
- [x] (fixed in 033a641e: 0001:m00511 "...that even real creeps would run for their lives!") step 0035 - wording - Kurimu's profile of Sugisaki - literal idiom (裸足で逃げ出す) reads oddly in English - "Such a hardcore pervert that actual creeps would run away barefoot!"
- [x] (fixed in 033a641e: 0001:m00533 "Don't just decide I'm a shota fan!!") step 0039 - wording - Ken to Mafuyu - "on your own" for 勝手に is unclear - "Don't go making me a shota fan on your own!!"

## 2026-12-12 playtest - seitokai2_en.iso sha1 dc8bed523987
Evidence: `work/playtest/ch2-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in dc8bed52) step 0011-0012 - text - backlog (triangle) - speaker names clipped on both sides, first and last letters cut off (the in-game name plate shows them whole); seen again step 0021 - "en Sugisa", "rimu Sakura", "afuyu Shiir"
- [x] (fixed in 033a641e: "Let's see..."; capitals ruled: glossary.md caps Wizard (the virgin-wizard joke) and Goof-Off, keeps warrior/priest lower case) step 0026 - wording - Ken dialogue, class list - class names capitalised inconsistently (Wizard / Goof-Off capped, warrior / priest not) and "Let's see?" takes a question mark - "Let's see? Mafuyu-chan's a Wizard, Minatsu's a warrior, Chizuru-san's a priest, and I'm a Goof-Off--"
- [x] (fixed in 033a641e: 0002:m00608 "Whoa, so it's a detonator switch...") step 0037 - wording - Ken dialogue, item shop - "this switch" comes out of nowhere: the pages before only say Kurimu's KABOOM item is "originally a spell" with "an item that lets you use it", never that it is a switch - "Whoa, this switch, huh... If it existed for real, I could probably resell it somewhere for a fortune."
- [x] (fixed in 033a641e: 0002:m00528 "What could people be up to that it'd be trouble if anyone found out who they are, I wonder?") step 0025 - wording - Chizuru dialogue - tangled clause, hard to parse (e.g. "What could anyone be up to that they'd be in trouble if people knew who they were, I wonder?") - "What would anyone be doing that they'd be in trouble if people knew who they were, I wonder?"
- [x] (fixed in 033a641e: 0002:m00008 どうしたもこうしたも = "\"What's the matter?\" she says... Mafuyu-chan!") step 0003 - wording - Kurimu dialogue - question mark then vocative reads as a typo (comma expected: "What's the matter, Mafuyu-chan?") - "What's the matter? Mafuyu-chan! No sleeping during meetings!"
- [x] (fixed in 033a641e: one comma each, 0002:m01032/m01033; the JP rant is itself unpunctuated, so no more) step 0061 - wording - Ken dialogue, bikini-armor CG - two unpunctuated run-on pages, hard to read even as a breathless rant (commas would help) - "Bikini armor normally means a hot body but the President's flat-chested bikini armor look flips that rule and is truly sublime" / "Faced with the President in bikini armor this realistic I'm so hooked I can't stop mashing the screenshot button!!!!!!!"
- [x] (fixed in 033a641e: 0002:m02728 "Huh? Prez, you actually saved up for real.") step 0065 - wording - Minatsu dialogue - "seriously" at the end reads oddly (sounds like "in a serious manner"); "Prez, you actually saved up? Seriously?" reads better - "Huh? Prez, you actually saved up seriously."

## 2026-12-12 playtest - seitokai2_en.iso sha1 dc8bed523987
Evidence: `work/playtest/ch3-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in dc8bed52) step 0007-0008 - text - backlog (triangle) - every speaker name is clipped on both sides, the first and last letters are cut off - "natsu Shii" (Minatsu Shiina), "rimu Sakura" (Kurimu Sakurano), "en Sugisa" (Ken Sugisaki)
- [x] (fixed in 033a641e: 0003:m00629 "We find people in that spot, see what items they want, and offer them a trade.") step 0041 - wording - Chizuru explains the trading plan - "people like that" reads as "people enjoy that"; hard to parse - "We find out what items people like that want, and offer them a trade."

## 2026-12-12 playtest - seitokai2_en.iso sha1 dc8bed523987
Evidence: `work/playtest/ch4-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in dc8bed52) step 0006-0007 - text - backlog (triangle) - every full speaker name is clipped at both ends in the backlog name field (looks centred in a fixed-width window too narrow for it; still the same at step 0054) - "natsu Shii" (Minatsu Shiina), "en Sugisa" (Ken Sugisaki), "iizuru Akat" (Chizuru Akaba), "afuyu Shiir" (Mafuyu Shiina)
- [x] (fixed in 033a641e: 0004:m00075 "She needs to get home", m00807 "if Mafuyu had to pick") step 0022, 0029 - wording - Mafuyu, council room (stakeout planning) - Mafuyu switches from third person to "I" within one page, twice - "Um... Mafuyu's not big on stakeouts either. I need to get home early and level up." / "Mafuyu's fine with either too. Oh, if I had to pick, the one without Sugisaki-senpai."
- [x] (ruled: 0004:m01837 ends "...special organization..." and insert.wrap gives 3 lines with the ellipsis on line 3; the shot was taken mid-typing) step 0049 - wording - Mafuyu, council room at night ("Night Council" arc) - a full 3-line page ends with no final punctuation, so it reads as cut off (the next page is Minatsu's) - "In light novels and manga, there's often a twist where the student council is secretly a special organization"

## 2026-12-12 playtest - seitokai2_en.iso sha1 dc8bed523987
Evidence: `work/playtest/ch5-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in dc8bed52) step 0005-0006 - text - backlog (triangle) - speaker names cut off at both ends on every entry: first and last letters missing (name field too narrow or placed off the left edge) - "en Sugisa", "natsu Shiii", "afuyu Shiir", "rimu Sakurai"
- [x] (fixed in 033a641e: 0005 c001.2 and m00033 "Some world leader's prophecy, maybe.") step 0010 - wording - first choice (0005 m00012, "The most famous one was...") - "president" here means a country's president (大統領), but in this game "President" is Kurimu's title; a player may read it as the council President. Suggest "Some world leader's prophecy, maybe." - "Some president's prophecy, maybe."
- [x] (fixed in 033a641e: 0005:m00195 "how to swing one for maximum force.") step 0064 - wording - Magiru, foam-bat line - "get the most force across" is not idiomatic; suggest "how to swing one with the most force" - "nobody in Japan knows better than me how to swing one to get the most force across."

## 2026-12-12 playtest - seitokai2_en.iso sha1 dc8bed523987
Evidence: `work/playtest/finale-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in dc8bed52) step 0011-0012 - text - backlog (triangle) - every speaker name is cut off on both sides, so the first and last letters fall outside the name area - "izuru Akat" (Chizuru Akaba), "rimu Sakura" (Kurimu Sakurano), "natsu Shii" (Minatsu Shiina), "en Sugisa" (Ken Sugisaki)
- [x] (fixed in 033a641e: 0006:m00084 "How does spreading a rumor that the world will end turn a profit for the Corporation?") step 0021 - wording - Ken, hallway with Magiru - the sentence is hard to parse because "catch on" sits in the middle of the clause - "How does making an end-of-the-world rumor catch on turn a profit for the Corporation?"

## 2026-12-12 playtest - seitokai2_en.iso sha1 dc8bed523987
Evidence: `work/playtest/events-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in dc8bed52) step 0003-0005 - text - backlog (triangle) - speaker names clipped on both left and right edges of their name field - "izuru Akat" (Chizuru Akaba), "en Sugisa" (Ken Sugisaki)
- [x] (ruled: insert.wrap balances a 2-line message so the last line is no stub, house style for every message; the break is after "But" by design) step 0025 - wording - dialogue (Ken) - line broken early: "something's" would fit on line 1, so line 1 ends short after "But" - "I-It's the best. But / something's a little missing."

## 2026-12-12 playtest - seitokai2_en.iso sha1 dc8bed523987
Evidence: `work/playtest/cards-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in dc8bed52: "Back") step 0003 - wording - card screen, combo list open - the cross hint at the bottom reads "Selection". Pressing cross closes the list and goes back to the card grid, so a label like "Back" or "Cards" would say what it does. Next to "Event" for triangle, both hints are vague - "◯ Hold  △ Event  ✕ Selection"
