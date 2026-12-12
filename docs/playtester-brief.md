# Playtester brief - Seitokai no Ichizon Lv. 2 Portable (PSP)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test), a session dir of your own, and a goal ("play until the first battle ends"). Optional:
  `--sav` (a stage save; preferred, it survives rebuilds) or `--state` to start near the scene. A savestate from an
  older build can show stale or garbled text: when the first screens of a `--state` start look wrong, say so
  instead of filing them.
- Turn budget (default 80 calls). Stop at the goal or the budget, whichever comes first.
- Genre notes from this file's last section, and `glossary.md` for names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 $SKILL/scripts/play.py SESSION --rom ROM --wait 900          # once: cold boot, step 0000 (PS1: + --bios FILE)
python -X utf8 $SKILL/scripts/play.py SESSION a                             # press A, wait 60 frames
python -X utf8 $SKILL/scripts/play.py SESSION "right*45"                    # hold right 45 frames (walk)
python -X utf8 $SKILL/scripts/play.py SESSION a a a --gap 200 --every 60    # cutscene: several pages, sheets
python -X utf8 $SKILL/scripts/play.py SESSION --back 2                      # undo 2 steps (wrong choice, stuck)
```
Each call prints one PNG path. Read that PNG, then decide the next press. Never read a PNG in the same batch of tool
calls as the command that makes it. Buttons per system: `play.py --help`.
- Japanese PS1/PSP games usually confirm with circle, not cross; SNES RPGs often open the field menu with X or Y.
  Find the confirm and menu buttons on the first screens and write them in Notes.
- NDS: tap with `T<X>,<Y>`, the pixel straight off the 512x768 shot (bottom screen is the lower half); hold with
  `"T80,724*30"`.
- One to four presses per call. Batch presses only on a screen you understand (the 3rd item in a known menu); on a
  new screen, press once and look.
- Typed text: if a box is still filling, call again with `--wait 60`. A press while text types often completes
  the page instead of advancing; check the next shot before pressing again.
- Long dialogue and cutscenes: batch A presses with a `--gap` long enough for a page to type out, plus `--every`
  so no page goes unread (sheets of 12 frames each; read all of them). Size the batch to end inside the scene:
  extra presses run on into the next menu and pick its default. Every page must be read in some shot; when one
  fell between shots, `--back 1` and replay with a smaller `--every`.
- Some games mix pages that advance on their own with pages that wait for A; there a batch of A presses skips the
  auto pages. Press once and wait first to learn which kind a scene uses; when batching, keep `--every` at most
  a quarter of `--gap`.
- Walking: hold a direction with `*FRAMES` and measure the speed on the first walk (pixels moved per frame), then
  size later walks from it.
- `--back` then a replay reuses the step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try B, start, then `--back` and take another path.
  Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut
  mid-word, a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from the glossary, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes
- Once per new menu, open each entry and back out; read every dialogue page. In action games, check menus,
  cutscenes and pause screens rather than spending the budget on hard sections.
- **Touch-driven (many NDS games):** A may do nothing; try A and a tap on the first text box. Every extra tap
  after the last page is a walk or a menu tap, so batch exactly as many taps as there are pages, or tap the hero.
  Tap-to-walk: short legs (a far tap past an obstacle does nothing), tap an NPC twice (walk there, then talk),
  rooms can scroll past the screen edge, and exits are often marked with arrows.
- **This game:** a visual novel (no walking, no fights). PSP buttons: circle = OK / next page, cross = cancel,
  start = the in-story system menu (save, load, options; ignored while a page types), triangle = the backlog;
  start also skips the attract loop at boot. Cold boot: about
  2000 frames of logos and the opening movie, `start`, wait ~290, `start` for the main menu (New Game / Continue /
  Options / Extras / Install). The text box holds up to 3 lines per page, 44 letters a line; a speaker name plate sits
  above it. Voiced lines play in Japanese: that is intended, not a bug. The title logo stays Japanese on purpose.
- Dialogue: a full English page types out in up to ~300 frames (a circle press while it types completes the page);
  batch 3-4 `circle` presses with `--gap 320 --every 80` so every finished page is shot. Choices appear as a list of up to 3 options (cursor with up / down, circle picks). Every route ends on the
  card screen (rows of cards G / N / E): open a card's details once and back out with cross.
- Names: glossary.md (Ken Sugisaki, Kurimu Sakurano, Chizuru Akaba, Minatsu Shiina, Mafuyu Shiina; honorifics kept:
  Kurimu-senpai, Chizuru-san). Some speech is deliberately silly (Kurimu quotes "something she read in a book").

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.<state>`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned (which button confirms, how to end a turn), for the next playtester.
