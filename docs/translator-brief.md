# Translator brief - Seitokai no Ichizon Lv. 2 Portable

Read first (in parts: files over ~4 KB come back as a stub, so use offset/limit): `glossary.md`,
`docs/style-reference.md`, `docs/synopsis.md`, and `work/tl/terms_<batch>.txt` for each batch.

## Input
`work/tl/bNNN.tsv`: `id<TAB>speaker<TAB>form<TAB>limit<TAB>JP`, in story order. ` / ` is a JP line break (ignore
it: English is one paragraph); `―` is the doubled dash (write `--`). `\n` in a `menu` row (PSP system dialogs) is a
real line break: keep `\n` in the English where the JP has one, and stay within the byte limit (`71b`).

## Output
`work/tl/bNNN.out.tsv`, written with the file-write tool: `id<TAB>English`, every id of the batch once. Plain ASCII.
- `dlg`: one paragraph; insert.py wraps it at 44 letters x 3 lines (132 letters a page). Keep to one page wherever
  the meaning allows; a second page is allowed (never abbreviate, D4) but costs the backlog for now.
  Dry run: `python -X utf8 tools/batches.py fit "text"`.
- `choice`: one line, at most 44 letters. The message after a choice often repeats it: keep the wording the same.

Validate until it prints OK: `python -X utf8 tools/batches.py check bNNN` (ids, charset, pages, glossary terms,
honorifics 先輩 -> senpai, 先生 -> sensei).

## Quality bar (mistakes seen before)
- Voice flattened: each character keeps the markers in the style reference (Mafuyu says "Mafuyu" for I; Kurimu
  whines and pouts; Minatsu is slangy; Chizuru is calm and teasing).
- Names off by a letter; honorifics dropped ("Akaba-senpai", "Chizuru-san", "Mafuyu-chan").
- A joke losing its punch (flubbed words, puns): adapt so it still lands; no translator notes.
- A choice and the line that repeats it worded differently.

## Report
`NEW TERM: jp -> en`, `UNSURE: id - note`, `CUT: id - what was dropped` (should be none).
