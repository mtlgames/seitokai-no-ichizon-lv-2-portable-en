# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| fonts/PT_Sans-Narrow-Web-Bold.ttf + fonts/OFL-PTSans.txt | github.com/google/fonts `ofl/ptsansnarrow` (copied from the sibling project himiko-den-renge-en, 2026-12-12) | OFL 1.1 | yes, as rendered pixels | every in-game English letter: pair glyphs in lt.bin (`tools/enfont.py`, 17 px, squeezed to 7 px) | none |
| fonts/MPLUSRounded1c-Black-latin.ttf + fonts/OFL-MPLUSRounded1c.txt | github.com/google/fonts `ofl/mplusrounded1c/MPLUSRounded1c-Black.ttf` (main, 2026-12-12; METADATA.pb: OFL, "Copyright 2016 The Rounded M+ Project Authors.", no Reserved Font Name) | OFL 1.1 | yes, as rendered pixels | chunky display lettering: union 1229 I'M IN / NO WAY, I'M OUT choice art (`tools/ride.py`), union 1230 SUGISAKI EYE / ENGAGED! (`tools/eye.py`), union 1231 combo titles and readings (`tools/combo.py`) | subset to U+0020-007E (`python -m fontTools.subset ... --unicodes=U+0020-007E`) |
| fonts/PermanentMarker-Regular.ttf + fonts/LICENSE-PermanentMarker.txt | github.com/google/fonts `apache/permanentmarker/PermanentMarker-Regular.ttf` (main, 2026-12-12; METADATA.pb: APACHE2, "Copyright (c) 2010 by Font Diner, Inc.", upstream github.com/googlefonts/permanentmarker) | Apache 2.0 | yes, as rendered pixels | hand-lettered marker text: union 0250 / 0251 banner in sc 3's event CG (`tools/banner.py`) | none |
| fonts/Schoolbell-Regular.ttf + fonts/LICENSE-Schoolbell.txt | github.com/google/fonts `apache/schoolbell/Schoolbell-Regular.ttf` (main, 2026-12-12; Font Diner) | Apache 2.0 | yes, as rendered pixels | handwritten quote in the opening movie op.pmf and on its whiteboard (`tools/opmovie.py`) | none |
