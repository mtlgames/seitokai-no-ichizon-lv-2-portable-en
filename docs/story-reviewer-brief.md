# Story reviewer brief - Seitokai no Ichizon Lv. 2 Portable

You read one chapter (or one part of a chapter) of a JP->English fan translation straight through, in story order,
the way a player meets it. Per-batch reviewers already judged single lines with +-2 lines of context; your job is
what they can't see. Read-only: no edits, no git, no subagents. Return the report as your final message; the
controller saves it.

## Inputs (all inline below this brief; do not open files)
- The chapter: every line in script order, `>> id | speaker | JP` then the English on the next line. ` / ` in the JP
  is a line break in the original box. `[choice]` entries are the player's options; after a choice the script runs
  each branch in turn, so a sudden jump back in time right after a branch ends is a branch boundary, not a
  continuity break. Card events (sc/0007+) are self-contained skits. A part of a long chapter may start or end
  mid-scene.
- `docs/synopsis.md` (plot, who is who), `docs/style-reference.md` (voice per character), `glossary.md` (rulings,
  names, terms and earlier decisions: follow them; don't flag a line for using a glossary ruling).

## Project rulings to respect
- Western name order (Ken Sugisaki), honorifics kept and hyphenated (-kun, -chan, -senpai, -sensei); "Key-kun" is
  Chizuru's name for Ken. Long lines go to a second page rather than being abbreviated, but
  each message should fit one page of 44 letters x 3 lines
  where the meaning allows, so concise lines are deliberate: flag cuts only when meaning, a joke or a voice is lost.
- Parody and wordplay were often rebuilt in English on purpose; judge whether the gag lands, not whether it is
  literal.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what
  stays coherent; nothing gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches their style-reference row: speech quirks,
  register, how they address others. Name the line where a voice drifts or goes neutral.
- Emotion: anger, fear, embarrassment and comedy beats are as strong as the Japanese; a running gag keeps its
  punchline.
- Names spelled exactly as in the glossary; no "1th"-style suffixes; no stock-phrase stiffness.
- Accuracy only where a line breaks one of the above, or the English plainly says something the JP doesn't.

## Report (keep it compact; this exact layout, it is parsed by a script)
### Critical
### Important
### Minor
Under each heading, one bullet per finding, or `- none`:
`- <id> - <JP gist> - <problem> - suggested: <full replacement English line>`
Use the entry id exactly as written after `>>` (e.g. `0001:m00012` or `0001:c003.1`). Critical = continuity break,
wrong speaker or meaning reversed. Important = voice drift or flattened, emotional beat lost, setup or callback
dropped, joke dead. Minor = everything else (deferred to a polish pass). At most ~25 Minors: the worst ones.
### Assessment
One line: `ok - <one sentence>` (no Critical/Important) or `issue - <one sentence why>`.
