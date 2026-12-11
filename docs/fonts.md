# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| fonts/PT_Sans-Narrow-Web-Bold.ttf + fonts/OFL-PTSans.txt | github.com/google/fonts `ofl/ptsansnarrow` (copied from the sibling project himiko-den-renge-en, 2026-12-12) | OFL 1.1 | yes, as rendered pixels | every in-game English letter: pair glyphs in lt.bin (`tools/enfont.py`, 17 px, squeezed to 7 px) | none |
