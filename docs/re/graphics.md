# Graphics and graphics-text survey (phase 1)

Static sweep of every image on the disc (2026-12-12). Every file was decoded and contact-sheeted
(`tools/unionimg.py`, `tools/primg.py`, `tools/thumbs.py`, `tools/atlas_pages.py`; sheets in `work/gfx/`).
The marker-build tour (phase 5) adds whatever is drawn at runtime; nothing below is drawn with lt.bin.

## Formats

**union.cpk** (1,232 files by ID; `tools/unionimg.py`), all little-endian, every file ends with the checksum
trailer (`tools/datasum.py`, docs/re/script.md):
- 0x000: 256 x RGBA palette (8bpp indices). 0x400: `MAP\0` sprite header or zeros. 0x1800: `{u32 n, u32 hdr,
  ...}` then n gzip chunks (16-aligned). Pixels are PSP-swizzled (16 bytes x 8 rows), 512 px wide.
- Plain images (no MAP): 512 x 272 (backgrounds, CGs, cards). Verified by decode.
- MAP sprites: `MAP\0 u16 a, ntiles, tw=32, th=16, tile_rows, tiles_per_row(16), u32 texbytes, tilebytes(512)`;
  ntiles x (u16 x, u16 y) screen positions at 0x430; atlas = one 512-wide swizzled texture, tiles row-major.
  Verified for single-layer sprites (0495, 0597...). Sprites with extra layers (fields at 0x418 non-zero, e.g.
  0524, 0530, 0576: face/expression parts) don't compose yet; they are character art only, no text.
- 0000-0228 HCA audio (no trailer); 1220/1226/1228 are 2 KB empty files; 8 KB files are black placeholders.

**pr.bin** (199 resources at the offsets in the EBOOT table 0x12AAD0; `tools/primg.py list`): gzip images like
union's 0x1800 block (no palette in the resource), raw blocks, and palettes (0x100 / 0x400 bytes, resources
97-199). Indices here are `tools/primg.py list` indices. Which palette goes with which image is not known yet (renders are grey); find it before redrawing.

**pr.bin layouts (phase 8, measured; `tools/prgfx.py` LAYOUT):** pr 13 nameplates = raw 4bpp, 128 x 512, swizzled,
28 slots of 18 rows (slot = speaker id, `tbl/speakers.tsv`; slot 26 blank), text centred on x 49.5, <= ~100 px,
coloured with palette pr 97 (16 RGBA: 0 transparent, 1-4 black alpha shadow, 5-15 grey..white; pr 98 identical,
99/100/101 the same ramp in magenta/cyan/green). Redraw: `tools/gfx.py` (text in `script/gfx/*.tsv`, PT Sans
Narrow Bold 16 px, white + 1 px black shadow, quantised to the palette), build swaps pr.bin (same size, resealed),
romcheck allows only LAYOUT resources to change. Verified in game: work/qa/np/sc0_L0_005.png.

**gz resources** (`prgfx.is_gz/gz_parse/gz_pack`): `{u32 n, u32 hdr, u32 ends[n]}` padded to hdr (0x10 or 0x20);
chunk k = a 16-byte block `{u32 decompressed size, 0, 0, 0}` at S_k then the gzip stream (16-aligned); S_0 = hdr,
S_k+1 = ends[k]. Re-packed at level 9 they fit the same slot; the game takes Python's gzip header.

**pr 12** = 8bpp 512 x 272 swizzled (gz x4), palette pr 102 (found by matching SAVE red / help white). Items and
their rects (probed with `gfx.probe` blocks, GFX_PROBE=1 build, work/qa/probe12): help lines x 0-167 at rows
192 + 12k (white alpha 204, right-aligned, the engine adds the shadow; shown bottom right of the system menu);
copyright line 1 x 165-403 rows 213-231, line 2 x 165-347 rows 232-251 (S.SHOT mode joins them on one row at
~0.57 scale); the help-line and copyright rects overlap at x 165-167 (keep ink out of it). S.SHOT button bar
(rows 188-209, shown ~0.6 scale) is 4 pieces: [◎撮影 △ウインドウ] to x ~294, [消去] 294-324 (hide state),
[表示] 325-~354 (show state, drawn where 消去 was), [✕終了] from ~355. Deck help line デッキ画面に戻ります
x 217-335 rows 252-263 (not seen in game yet). Text in `script/gfx/sysmenu.tsv`; in game work/qa/sm12.

**Palettes**: `tools/palfind.py IDX BPP W H SHOT x,y,w,h sx,sy` matches an atlas crop against a screenshot under
every palette (pick an untinted element: the route title gave pr 6 -> pr 116 at error 0.0).

**pr 6** = 8bpp 512 x 256 swizzled (gz x4), palette pr 116: the card screen. Route titles x ~298-484 at rows
26k..26k+25 (white, 2 px pink outline, centred); bottom-bar hints x 293-337 at rows 130 + 12k (black; their rects
reach x ~340, so route-label ink starts at 342); 第Nルート labels x 336-394 rows 130 + 12k (white); 済 seal
x 385-429 rows 125-174, ink only at x >= 391 (the route-label sprites show atlas columns up to ~390: a ring
reaching x 385 showed as a red "(" after "Route 2" / "Route 3", session 47; `gfx.STAMP_MINX` asserts it)
(redrawn as a red DONE hanko, `gfx.stamp`, drawn after the route labels, whose boxes reach
into its columns). Text in `script/gfx/cardscreen.tsv`; in game work/qa/cs6 (route 1 title, Hold / Show List /
Exit). Not yet seen in game: titles 2-5, the other hints, the seal.

**Cards** (pr 21-95 = card no. 0-74; pr 96 = the "?" back, palette 199): 8bpp 256 x 256 swizzled (gz x2), card at
x 1-162 y 1-222, palette **pr N + 103** (found by palette smoothness, `prgfx.LAYOUT`). Japanese: effect text rows
161-183 x 19-147 (3 lines, pitch 7, dark over the card's light glow), name plate interior x 38-124 rows 197-206,
stats bar x 28-136 rows 211-217 (`NO.xx 攻撃力/ a 防御力/ d`, layout shifts per card: redrawn whole). Redraw:
`tools/cards.py` (inpaint the dark lettering, PT Sans Narrow 9 px effect / <= 11 px name / 9 px bar), text in
`script/gfx/cards.tsv` (transcribed and translated by the review agent, `tools/cards_tl.py`). Card no. = 15 *
(route - 1) + 5 * row + col on the card screen (G/N/E rows). Owned flags: u8[75] at static 0x18CDF8 (card screen
state 0x18CD30 + 0xC8, +0xB0 = its state machine; re-read on entry, so poke after the screen is up). In game:
`tools/debug/cardtour.py` (route poked at card screen state 0x18CD30 + 0x11D = static 0x18CE4D, u8 0-4: title,
grid and list page follow it), shots work/qa/cardtour (all 5 routes).

**Grid thumbnails** pr 16-20 (gz x2, 8bpp 256 x 176 swizzled, palette pr N + 103): atlas N holds cards
15 * (N - 16) .. +14 in a 5 x 3 grid of 44 x 58 cells (a 42 x 56 card with a 1 px white border, then a fixed
2 px shadow). The 40 x 54 interior = the card's box (2, 2, 162, 222) downscaled with LANCZOS (mean error ~7 over
all 75, palette noise). `cards.thumb_arrays` redraws only the pixels whose English and Japanese downscales differ.

**pr 15** card-combo names (Show List, TRIANGLE on the card screen): gz x4, 8bpp 512 x 360 swizzled, palette
pr 118. 25 names + ?????? (cell 25) in 3 columns of 134 x 9 rows of 20 px; rows 0-179 the highlighted style (pink
fill, white outline), 180-359 the plain one (white fill, grey (105,105,105) outline). The list shows route r's 5
combos; unseen ones draw ??????. Seen bits: u8[5] at static 0x18CE44 (state + 0x114 + route, bit = row; draw loop
EBOOT 0x5B590). The names are the CG album titles (eboot:card.NN, script/gfx/combos.tsv). In game
work/qa/list15/r1-r5.

**pr 0** system dialogs (save / load / install / memory stick): 4bpp 512 x 256 (raw 0x10000), palette pr 103
(0x67). Dialog function EBOOT 0x4EED8(msg < 43, ...): record table 0x12A294, 43 x 40 bytes = u16[20]: type 2, 0,
box x, y, w, h, 0 x4, [10] ?, [11] ? (0-6: buttons / lines?), [12..19] piece ids, 0x48 = end. Draw loop 0x504C0:
each piece via the generic sprite call 0x26B18 (sprite set 4), x advancing by the piece width (0x28284), the run
centred in the box (total width at state +0x68). Sprite sets: table 0x127700, 16 bytes a set {?, u32 sizes, u32
positions, u32 count}; set 4 = 72 pieces: sizes u16 (w, h, w, h) at 0x125648, positions u16 (x, y) at 0x1258C8
(all h 16, rows of 16 px). Load with no saves: msg 6 (memory-stick check) then msg 15 (piece 0x1C
ロードできるデータがありません). Static addresses read at run time without the +0x146CA8 data relocation here
(bphit --read on base + 0x12A504 hit 0x504C0). Dump / piece sheet: `tools/re/pr0dlg.py records|pieces|sheet`.
Pieces are Japanese grammar fragments (を / しますか? / データの ...) shared between messages, so English needs
whole lines per message (rewrite the records' piece lists and the piece rects, draw new pieces into the atlas).
Main line x = box x + 16 + [10] (+0x68, 0 at open), y = box y + 16: [10] is the line's indent, so JP boxes are
sized to their text. [11] = kind, handler table 0x14049C (0x50440, kinds 1-12): yes / no buttons = pieces 0x12 /
0x13 at (0xA6, y) via 0x4FD58; fixed lines of pieces at fixed x via helpers: 0x4FA20 (x+5: 0x27 0x10 0x2A / number
0x2C 0x2B 0x28: save needs 768 KB), 0x4FB08 (0x10 0x25 / 0x26: don't remove the media), 0x4FB90 (0x40 / 0x10 0x2A
number 0x2D 0x2E / 0x2F 0x28: install needs 88 MB), 0x4FC90 (0x43 0x3E 0x44 / 0x45 0x3F 0x16: reinstall). Kinds:
1 buttons; 2, 10 0x4FB08; 3 0x4FA20; 4 + buttons; 5 + 0x1F; 6 + 0x30 0x31 0x32 0x16; 7 0x4FB90 + buttons; 8
0x4FB90; 9 0x4FC90 + buttons; 11 0x33 / 0x35 + buttons; 12 0x38 0x39 / 0x3A 0x3B + buttons. Numbers (0x4F640):
digits 0-9 from piece 0x11's strip, fixed at atlas (248, 80), 10 px each. pr 0 is also bound to sprite set 3
(0x51720: sizes 0x1255C8, positions 0x125888: セーブ ロード オプション スクリーンショット タイトル おまけ in row 0,
に戻る at (376, 32)); no caller of set 3 found. **English** (`tools/pr0.py`, text `script/gfx/dialogs.tsv`): each
record's main line is one piece of its own (ids no helper uses), boxes re-centred on x 240 and widened to fit; a
helper line's whole text sits in its first piece, the rest 0 wide; set 3's rects stay, redrawn in English. In game
(work/qa/pr0*): no data, media check, Saving / Save complete, Overwrite yes / no, Return to title (kind 11), Stop
checking. The install question (kind 7) and the free-space kinds 3-8 were not reached in PPSSPP.

**Which code loads a pr resource:** accessors at EBOOT 0x5443C-0x547C0 take the index in a0 (u8); a scan of the
calls with a constant a0 found pr 15 at 0x5AC38 (card screen) and pr 1 at 0x3CF20 / 0x3CF68 (function 0x3CF0C,
called from 0x410FC when the title's Continue opens the load screen).

**pr 1** (8bpp 256 x 128 swizzled, raw; ◎決定 ✕終了 hint, USER / AUTO / Q.SAVE / DATA tabs, QUICKSAVE LOAD) is
loaded by the load screen (bphit: 0x3CF0C at frame 2603 of a Continue route) but **never drawn**: a stripe probe
(`GFX_PROBE=stripe:1`, every pixel recoloured; tools/gfx.py) changed nothing on the load list, its yes / no dialog,
or after L / R / TRIANGLE / SQUARE / SELECT (work/qa/load3). Leftover quick-save UI: not redrawn.
**pr 3** (8bpp 128 x 128: LOW ANGLE / CLOSE UP, vertical), **pr 4** (8bpp 256 x 256: text-box / backlog parts,
BACKLOG, a 3-px pixel font, arrows), **pr 14** (blank panels): no Japanese.

**Union atlases** (`tools/unionatlas.py`; 1219, 1221-1224, 1229-1231): k palettes of 0x400 at the file start
(palette i colours group i), then k gzip image groups (`prgfx.gz_parse` layout; header 8 + 4n bytes rounded up to
16: 0x10 / 0x20 / 0x30 / 0x40, 1230 g0 is n 8, hdr 0x30) at 0x400-aligned offsets, each
8bpp swizzled 512 wide. Re-packed in place at level 9 (zero-padded to the next group), so the file keeps its size
and offsets; build.py passes `gfx.union_edits()` to the union.cpk rebuild; romcheck lets only `gfx.UNION_ITEMS`
files change (same size, sealed). Sprite rects aren't in the EBOOT as u16 / float tables; measure them in game:
`GFX_PROBE=ucol:FID:K:Y0:Y1` paints the rows solid (screen boxes = sprite sizes, decode with `tools/re/ucol.py
--base` against an unprobed shot), then `tools/re/umatch.py` matches each sprite's ink on an original shot to
its atlas (x, y).
**1219** = title: g0 the background, g1 logo + menus. Menu rects 12 rows (ink +1..+10, plain anti-aliased, drawn
centred on x 240): selected style white, unselected pink (235, 104, 131). Row y 144: はじめから / つづきから /
オプション / エクストラ, 60 wide, white x 0 / 60 / 120 / 180, pink 240 / 300 / 360 / 420; row y 156 (extras):
CGアルバム 68, サウンドモード 84, カードデッキ 72, white x 0 / 68 / 152, pink 224 / 292 / 376; row y 168:
インストール 72, white 0, pink 72. Copyright: x 144-511 rows 0-15 plus its tail, x 504-511 rows 17-30 (cleared).
Logo kept (D5: no official English logo). Text `script/gfx/title.tsv`; in game work/qa/title_en.
**1221** = option screen: g0 the background, g1 text + parts (OPTION / VOICEOUT side art and min..max digits are
English already). Measured with the column probe; the 20-colour code period merges ucol.py's bands with the
probed bars, so `tools/re/urun.py` (1:1 runs on one screen row) gave each sprite's atlas x and width. Values
14-row rects, y 0-13 brown (111, 89, 81) / y 14-27 white (selected, on the pill): オン 40-65, オフ 66-91, 個別設定
92-139, 遅い 140-165, 普通 166-191, 速い 192-217, 瞬時 218-243, なし 244-269, 既読のみ 270-317, 既読／強制 318-373.
Voice-list names 12-row rects, y 28-39 / 40-51 orange (237, 111, 61), y 52-63 / 64-75 white (selected): x 40-101,
102-151, 152-201, 202-251, 252-313; 40-111, 112-173, その他 174-211 (not shown in the list). Setting labels 14-row
rects (screen x 64, ink from +2), y 116-157 orange / 158-199 white, three per row: BGM 0-96, SE 96-177, VOICE
178-285; システムSE 0-129, ボイスアウト 130-203, メッセージスピード 204-313; オートスピード 0-139, スキップ
140-249, インストールデータ 250-359. Text `script/gfx/options.tsv`; scenes `options`, `options_voice`; in game
work/qa/u1221en, visual QA work/qa/menuqa (title, extras, options, voice list: ok).
**1222 / 1223** = save / load list: g1 is the same image in both (other palettes): slot pills, ROUTE / PLAYTIME /
CLEAR (English), page tabs, digits, NODATA, LOADSAVE side art, and the slot's chapter label at x 84-153 (sprite
w 70, screen x 46 in slot 1), 14-row rects from y 132: 第1-第5ルート, エピローグ, デッキ作成中, クリアデータ,
妄想中, プロローグ (y 258), dark grey (79, 66, 66). Text `script/gfx/saveload.tsv` (both fids); in game only
プロローグ seen (work/qa/u1222e: the label variable is unmapped), the rest in the atlas preview.
**1224** = extras (sound mode, CG album): g0 the background (公認 crest art, kept), g1 sound mode, **256 wide** (the
group header has no width; decoded at 512 the title rows land on top of each other: `unionatlas.WIDTHS`), g2 CG
mode (CG MODE, gauge, digits, logo art kept). g1: SOUND MODE / MUSIC LIST / MUSIC side art English already; 17
track titles in 248 x 14 rects x 0-247 from y 90 (pitch 14, ink centred on x 124; single-row probes: y 89 not
sampled, y 90 is the top row), white, the game tints unselected rows black and scrolls the selected one as a marquee
clipped to the list window. Only 15 tracks are listed even with every bit set: 穏やかな時間 (row 15, redrawn anyway)
never shows, ？？？ (row 16, locked tracks) kept. Unlocks: SYSTEM.BIN 0x1400 u32 bits (`save.py set ... bgm=0xffffffff`;
stress_full has them). g2: CG収集率 at x 254-313 y 126-139 (sprite 60 x 14, screen x 188 on the bottom bar; the
probe colours are tinted, so the x came from the Japanese ink on screen vs the atlas). Text `script/gfx/sound.tsv`,
`cgmode.tsv`; visual QA work/qa/menuqa (sound_top / sound_long / sound_end, extras_cg, extras_deck: ok).
**1229** = the 乗る / 乗らない countdown choice: script ops FF0D (start, EBOOT 0xFEE8 -> 0x192FC) + FF0C L1 L2
(poll 0x1A438, a 7-state machine; jumps to L1 / L2), after a Ken thought ending ...乗るか乗らないか―― (FFFD). Two
rings at the screen sides, a 5..0 countdown; LEFT picks 乗る (pink), RIGHT 乗らない (blue); then the result art
slides in around Ken's portrait. g0: digits 0-5 (rows 8-75, kept), 乗らない = four 104 x 103 sprites (x 0 / 104 /
208 / 312, rows 77-179; shown top-left, top-right, bottom-left, bottom-right), 乗る = two sprites (x 0-155 /
156-295, rows 180-330; left / right of Ken); fill translucent (alpha 150) inside an opaque black outline; the game
draws g0 with other palettes too (乗らない blue). Rects from a column probe (`GFX_PROBE=ucol:1229:0:77:330`: the
probe colours came out black, each sprite a solid block; measured with a block finder). g1-g4: speed-line
backgrounds and Ken's portraits (no text). g5 / g6: the rings (centre 137.5, 137.5, band r 94-104), labels bent
round the outer edge (ink r 89.5-139, clockwise, tops outward; g5 -31.7..30.1 deg, g6 123..237 deg). Redrawn by
`tools/ride.py` (`gfx.UNION_CUSTOM`; text `script/gfx/ride.tsv`: I'M | IN!, NO / WAY / I'M / OUT, rings I'M IN /
I'M OUT; font M PLUS Rounded 1c Black; ring band under the old label restored from its mirror side; quantised only
to entries the piece used). Scene `ride_choice` (sc 1 0x328da); the first one is at sc 1 0x2fa0 (pc 0x2f42 +
"10 circle;150 -;10 circle;80 -;10 left|right;300 -;600 -"). In game work/qa/u1229en, visual QA work/qa/rideqa.
**1230** = the 杉崎EYE 発動 timed choice: script ops FF0B + FF0A (46 times in sc 1, also sc 0 0x37ce; no operands)
after a lecherous line of Ken's, then FFDE on var 0x1D (the pick). A "杉崎EYE / 発動" banner slides in, then a
5-second countdown (0:05:00) between two faint bands: 理 . 性 around CLOSE UP (top, cyan) and 本 . 能 around LOW
ANGLE (bottom, magenta), WHICH DO YOU CHOOSE? lines (English already). g0 (512 x 512, n 8, hdr 0x30): noise
textures, the four flank kanji at rows 169-233 (理 x 2-65, 性 181-245, 本 250-313, 能 433-491; fill translucent,
alpha 77, faint halo; drawn over CLOSE UP / LOW ANGLE, whose first / last letters they hide in the original too),
CLOSE UP / LOW ANGLE (rows 236-270), digits; its gzip slot is nearly full (0xF7E0 of 0xF800). g1: 杉崎EYE x 0-293
rows 0-72, 発動 x 0-159 rows 73-154 (sprite ~160 wide: wider ink is clipped on screen; the dash at x 160-191 rows
73-80 is kept), white with a soft black shadow ~4 px down-right. g2 noise, g3 Ken's eyes. English (`tools/eye.py`,
`script/gfx/eye.tsv`): the word split over the flanks as in Japanese, REA . SON / INST . INCT (PT Sans Narrow, the
piece's colour and halo); SUGISAKI EYE / ENGAGED! (M PLUS Rounded Black). Scene `eye_choice` (sc 1 0x543c); in game
work/qa/eye_en.
**1231** = the card-combo reveal: holding the three cards of a combo (one per G / N / E row; table EBOOT 0x12B3F0,
25 x u16[4] = card ids G, N, E, then the event) in a card screen and confirming the これでよろしいですか？ prompt
plays CHECKING... (g0, English) -> CHECK OK!! -> the combo's title on a white stripe and its katakana reading on a
thin black-edged stripe below -> the combo's daydream (sc 7-31: they start with FFEE, a wait). g1-g5 = routes 1-5's
5 titles each, 320 x 40 rows (ink centred on x 160), chunky lettering, black outline + drop shadow, some characters
red (two tones (255, 94, 120) / (255, 155, 175), split mid-height), the rest white; g6-g10 = their readings, 320 x 22
rows, white with a black outline. Title order = pr 15's names (combos.tsv). English (`tools/combo.py`,
`script/gfx/combo_banner.tsv`: {braced} = red; readings in Hepburn romaji, D12), quantised to the entries each group
already uses and masks cut to 8 alpha steps (free-form anti-aliasing overflowed the g2 / g5 gzip slots). In game:
`tools/debug/combotour.py` (Extras -> Card Deck, cards owned, holds each combo), work/qa/combotour.

**0319-0323** = the route title cards (session 38, `tools/routecard.py`, `script/gfx/routecard.tsv`): plain union
images (one gzip group at 0x1800, `unionatlas` reads and re-packs them; slot slack only 560-1776 bytes), screen x
0-479. Title one line, ink rows ~119-154 centred on x ~240: kanji in the route colour, kana grey (96, 96, 96), white
outline. Seal and "Nth route" watermark are identical on all five, only recoloured: the module rebuilds each card's
background under its title from the other cards (palette-index mapping learned on pixels bare in both; pairs of
source cards first, then single cards, since one card's index alone is ambiguous where the watermark crosses the
seal), then `stem_fill` carries watermark-dark pixels down the letters' slant (0.55 px right per row up) into what no
card shows (the "r" of "route" runs under every title: Telea alone left it a broken stub, session 45 visual QA), Telea
for the rest, then draws the English (cardscreen.tsv's names; {braced} = route colour). All five fit their slots.
**Shown by sc 0 itself** (session 45): `FF33 0001 005A`-`005E` (background slot, visual 0x5A + n - 1 = union 319 +
n - 1) just before each route's `FFEF n` at 0x954a / 0x6d4c / 0x8202 / 0x7e42 / 0x862e (scdis offsets); earlier
warps started after it. Warp scenes `route_card1`-`5`; visual QA work/qa/rcqa. The search: a byte search for FF33
missed them (scdis lists every op: `scdis.py FILE --ops FF33`). How to find any union's loader: break on the
sceIoLseek stub (EBOOT 0x1138B8; union.cpk is fd 5, a2 = offset, `tools/cpk.py` gives each file's offset); the
background slot loads through 0x1FD6C (a0 1 = category base 229, a2 = index), not 0x54C98.

**"MA" tile sprites** (union 1187, 1192-1198, 1205-1209 at least; session 39): not plain 512-wide images, so
`unionatlas show` decodes them as noise. 0x400: header `<h` 0x414D "MA", 80, table bytes (0x30 + 4 x tiles),
tiles, tile w 32, tile h 16, texture tile rows, 16 (tiles per texture row); 0x410: ..., texture w 512, h; 0x430:
tiles x (s16, s16) = each tile's screen position (1192: 81 tiles, x 96-352, y 16-144). Tile i is texture
(i % 16 * 32, i // 16 * 16). Compose the tiles onto a 480 x 272 canvas to see the caption; a redraw must keep to
the covered tiles or add tiles (texture room: 16 x rows, table room up to 0x1800).
**The caption layer** (session 40): every union 1184-1218 is an MA sprite, shown by script op `FF33 0000 n` = union
1184 + n (`FF33 0000 FFFF` hides it; slot 0 of FF33, the slots 5-9 hold character sprites). Text in: 1187, 1192-1198,
1205-1209 and the end stamps **1216 終 / 1217 続 / 1218 完** (+ 碧陽学園 / 生徒会; white, 16 alpha levels = palette
240 + k; ~44 + ~39 uses, the most-seen graphics text after the nameplates). 1184 / 1199 are one off-screen dummy
tile; the rest (1185-1191 item / roulette / card art, 1200-1204, 1210-1215 CG insets) hold no text. Warp offsets:
scenes cap_* in tools/debug/scenes.tsv (pc = the FF33 in the ORIGINAL sc file, warp.py maps it). The stamps cover
only x 416-479 on rows 176-223: `unionsprite.add_tiles` appends two tiles (x 384, rows 192-223; table count and size
at 0x404 / 0x406 grow, the engine draws them). **Gzip chunk split**: a texture over 0x8000 bytes is stored in chunks
of 0x8000 + the rest (1197: 0x8000 + 0x4000); re-packing as equal halves drew 1197 / 1198 as scattered blocks, so
`prgfx.gz_pack` keeps the original chunk sizes. Redrawn by `tools/caption.py` (script/gfx/caption.tsv), all 16 text
sprites: 1187, 1192-1198, 1205-1209, 1216-1218. The insets show only x 119-360, y 24-159 (2 px white frame); the rest
of their 288 x 144 tile area is transparent (caption.paint refuses ink there). Over-CG captions: the old text is found
by its edge colour (each file has its own palette, so siblings with the same CG differ by palette noise), grown past
its white edge, holes filled; the CG under it comes from a sibling where that one is bare (1192 <-> 1193, the
sibling's caption grown by 3 more px), else Telea inpaint. 1196 = 1195's English through a linear RGB map fitted
on the pixels both show bare (the sepia fade) + red English. Tour + sheets: `tools/debug/captour.py [--orig]`;
visual QA work/qa/capqa (7 sheets, review agent claude, all ok in round 3).

**Movies**: `op.pmf`, `ed.pmf` = PSMF (MPEG-PS after a 0x800 header); ffmpeg reads them after the header.

### ed.pmf (staff credits; done, session 42: `tools/edmovie.py`, `script/gfx/credits.tsv`)

- Header: `PSMF0015`, data at 0x800, data size u32 BE at 0x0C; presentation start 90000 / end at 0x50 / 0x5A;
  stream table at 0x80 (video E0: EP-map count 0, 0x1E x 0x11 macroblocks) and 0x90 (private BD audio). No EP map,
  so a re-mux of the same size needs no header change.
- Data: 8,100 packs of 2,048 bytes, one PES each (14-byte pack header with SCR, mux rate 0x61A8). Video:
  H.264 Main@2.1 480 x 272, 29.97 fps, 1,858 frames, no B frames, 1 ref, POC type 2; every AU = AUD + (at a GOP
  start SPS, PPS, SEI buffering period, pic timing, recovery point + IDR) or SEI pic timing + P slice. 32 GOPs
  (31 x 59 frames + 29). Audio: ATRAC3plus in stream BD (2,028-byte PES), never touched.
- A GOP opens a pack: system header (0xBB) + 0xBF index + video PES with PTS / DTS and 3 extension bytes
  (`81 c1 0d`). The 0xBF index: `01 e0`, four u16 = the GOP-relative pack numbers holding the last byte of
  frames 0-3, 4 zero bytes, u16 length (2 + 4 n), u16 n frames, n x (u16 0x0080, u16 frame bytes). Frames 16, 32
  and 48 of a GOP start in a video PES with PTS / DTS (`81 c0 0a`; PTS = 90000 + 3003 k, DTS = PTS - 3003); if
  such a frame would start in the last 10 bytes, PES-header stuffing (0xFF) pushes it to the next PES. A GOP's
  last video PES is followed by a padding packet (0xBE), or by header stuffing when the gap is under 6 bytes.
  `edmovie.mux` re-muxes the original's own access units byte for byte (tests/test_edmovie.py).
- Picture: a maroon seal turning clockwise 0.19461 deg a frame about (431.63, 188.56) (off screen right; ECC fixed
  point), on black; 25 cards on a 60-frame cycle (card k = frames 31 + 60 k .. + 58, fading in and out), the
  KADOKAWA GAMES / 富士見書房 / 角川書店 logos (1539-1709, kept: logos, D5), the copyright line 1712-1827.
- Redraw: background = the seal texture averaged in its own turning frame with the text masked out, turned to
  each frame; the pixels under each card's text (union over its frames, feathered) replaced by it; English on the
  Japanese rows (PT Sans Narrow Bold, roles in the card's pink, names white, cast as two columns) with the card's
  own fade. libx264 2-pass ~1750 kbps at the original's settings (zone b=0.45 on the short last GOP), x264's
  version SEI dropped; each GOP must fit the original GOP's video packs (spare packs become padding packs).
  Built once and cached in build/ed_en_<hash>.pmf (needs ffmpeg with libx264). Plays in PPSSPP (warp `ending`,
  work/qa/edqa); visual QA work/qa/edcred ok.

### op.pmf (opening; done, session 43: `tools/opmovie.py`, `script/gfx/opening.tsv`)

- Same PSMF layout as ed.pmf: 5,465 packs, 1,290 frames in 22 GOPs (21 x 59 + 51), same x264-compatible SPS.
  Its muxer differs in two ways: the mid-GOP PTS goes on the first PES whose first starting frame is at or past
  frame 16 / 32 / 48 (white frames are tiny, so several start in one PES and the PTS lands on 18, 34, 36, 50, 52;
  `edmovie.mux` now does this, ed.pmf still re-muxes byte for byte), and it stalls video in static stretches
  (a short video PES + padding mid-GOP), which mux does not model: `mux(verbatim=True)` keeps a GOP whose access
  units are unchanged as its original packs. Mixing x264 GOPs with original ones is legal H.264 (new SPS at an IDR).
- Text: Kurimu's quote 己を知りなさいね / それこそが、世界を知る第一歩となるのよね (the game's line 0001:m00000, "Know
  thyself! / That is the first step to knowing the world!"), frames 1-47, and the same writing on the whiteboard
  behind her, frames ~41-90: all in GOPs 0-1, so only those are re-encoded (frames 0-117). The logo (frames
  ~85-130 and the end) is kept (D5). Not done (docs/polish.md): a 3D-turning card 05 with Japanese text (~frames
  1010-1040) and the edge of the 本掌握 banner (~900-920).
- Quote model (measured on the Japanese frames): one static layout (frames 27-40, ink grey 103 on white); shots A
  (1-5) / B (7-15) are separately drawn close-ups fading in 0.2 a frame; 17-18 the static layout zoomed 5.7 / 2.0
  about the screen centre with horizontal motion blur; 19-26 a settling bounce (similarities, ECC); 41-47 a block
  transition (pixels still equal to frame 40 are the quote layer). Whiteboard: the static layout under a
  similarity onto the board (scale 0.90, 24 deg, correlation 0.95), camera move linear in the frame number
  (fitted on frames 49-70 to 0.11 px). Japanese removed on grey pixels darker than the local board colour
  (estimated from bright grey pixels only, so Kurimu's hair is untouched), English drawn on strict whiteboard
  pixels only. `opmovie.py sheet DIR` writes JP | EN sheets; font Schoolbell (docs/fonts.md).

## Japanese graphics text (to redraw; D5: all of it)

| Where | Content | Notes |
|---|---|---|
| union 0319-0323 | route title cards: 1st-5th route 自己紹介する生徒会 / RPGする生徒会 / 上を目指す生徒会 / 張り込みする生徒会 / 生徒会最後の一日 | over art (redrawn, §0319-0323; in game: warps route_card1-5, work/qa/rcqa ok) |
| union 0250, 0251 | CG text: 日本掌握, 通貨統一 (Mafuyu's paper banner, sc 3 `FF33 0001 0015` / `0016`) | done (session 41): `tools/banner.py`, `script/gfx/banner.tsv`; the two files differ only in the lettering, so their difference is the ink (sibling copy + Telea for the overlap); SEIZE / CONTROL / OF / JAPAN and ONE / WORLD / CURRENCY in Permanent Marker along the slant; warps cg_banner1 / cg_banner2; visual QA work/qa/cgqa ok |
| union 0307 | CG (sc 23 `FF33 0001 004E`): Ken signing a paper | no text: the paper holds only illegible grey scribbles and a signature, no red stamp; under the dialogue box in game (warp cg_paper; visual QA work/qa/cgqa ok) |
| union 0492, 0493 | boot notices (fiction disclaimer; piracy notice) | done (session 39): `tools/notice.py`, `script/gfx/notice.tsv`; plain union images, 16 greys; English centred, PT Sans Narrow Bold 16 px, pitch 18 |
| union 0490 | 角川書店 company logo | logo: keep (D5 exception) |
| union 1187 | ドラゴン美少女 (pixel RPG screen caption) | done (session 40): Dragon Pretty Girl |
| union 1192-1196 | variety-show style captions: 分かりました。/ じゃあ…リンゴで、次は会長の番です / (笑) / リンゴ？う〜ん、何にしようかな？えっと… / 勝負の行方はどうなってしまうのか!? | done (session 40), over CG; shiritori words as the dialogue's (igloo) |
| union 1197, 1198 | 続きはWEBで! (+ search box しりとりする生徒会 / 検索), しりとりする生徒会 | done (session 40, caption.py); in game work/qa/capqa |
| union 1205-1208 | RPG message bars: 杉崎は寒いギャグを飛ばした / ドラゴンはあまりの寒さに凍りついた / しかしすぐに回復した / 小骨が喉につまっていた | done (session 40, caption.py); in game work/qa/capqa |
| union 1216-1218 | end-of-episode stamps 終 / 続 / 完 + 碧陽学園 生徒会 | done (session 40, caption.py): END / TO BE CONTINUED / THE END + Hekiyou Academy Student Council |
| union 1209 | 笑っちゃいけない生徒会 logo | done (session 40): The No-Laughing / Student Council (the show inside the story, not a product logo; furigana badge dropped) |
| union 1219 | title atlas: logo 生徒会の一存 Lv.2 PORTABLE, はじめから / つづきから / オプション / エクストラ / インストール, CGアルバム / サウンドモード / カードデッキ, copyright line, Press START button | logo: decide in phase 8 (no official English logo) |
| union 1221-1224 | option / save / load / extra menu atlases: オン / オフ, 既読のみ / 既読 / 強制, BGM・SE・VOICEボリューム, メッセージスピード, オートスピード, システム SE, 個別設定, character names for per-voice volume, インストールデータ, LOAD / SAVE labels (English), NO DATA; **save/load slot labels** (1222: 第1ルート .. 第5ルート, エピローグ, デッキ作成中, クリアデータ, 妄想中, プロローグ; the EBOOT save-label strings are never drawn, docs/re/font.md) | many small labels |
| union 1225 | CG album thumbnails atlas (5 groups of 66 x 38 thumbs, 7 a row; each = the CG's 480 x 272 frame scaled bicubic) | no labels; the only text is 0250's banner thumb (g2 row 1 col 5): redrawn from the English CG (tools/banner.py `thumb`, session 44). Album unlocks: SYSTEM.BIN 0x00 bitfield (save_layout `cgseen`) |
| union 1227 | menu background with 公認 seal art | art |
| union 1229 | 乗る / 乗らない choice art (big and on a ring), numerals | choice graphics |
| union 1230 | 理性 / 本能 labels, 杉崎EYE 発動, CLOSE UP / LOW ANGLE (English) | 杉崎EYE timed choice (done, §1230) |
| union 1231 | the 25 card-combo titles with katakana readings (最後のひと押し ... 無人島にて), CHECK OK!! (English) | combo reveal banner (done, §1231) |
| pr 0 | system dialog text atlas: セーブ / ロード / オプション / スクリーンショット / タイトル / おまけ, はい / いいえ, save/load/install messages (データが存在します, 上書きしますか?, 空き容量が不足しています, ...), PSP™ / メモリースティック™ / UMD™ | text pieces composed at runtime: list each phrase in phase 8 |
| pr 1 | 決定 / 終了 button hints; USER / AUTO / Q.SAVE / DATA / NO DATA, QUICKSAVE / LOAD (English) | |
| pr 13 | **speaker nameplates**: 桜野くりむ, 紅葉知弦, 椎名深夏, 椎名真冬, 杉崎鍵, 真儀瑠紗鳥, 藤堂リリシア, 中目黒善樹, 杉崎達, くりむ達, みんな, アナウンサー, 魔物, ???, 校内放送, pairs (リリシア・紗鳥 ...), 知弦達, ナレーション, 杉崎鍵(偽) | shown on every line: high priority |
| pr 3, 14 | small vertical strips (labels?) | check with the right palette |
| pr 4 | backlog / text-box UI parts (BACKLOG in English, small JP hints) | check |
| pr 6 | route titles (自己紹介する生徒会 ... 生徒会最後の一日), CARD DETAILS, rank labels | |
| pr 12 | system menu: SAVE / LOAD / CARD / OPTION / S.SHOT / TITLE / EXIT (English) + Japanese help lines (データをセーブします ...), copyright | |
| pr 15 | card names list (24 names, two styles) | |
| pr 16-19 | card thumbnail atlases | check for text |
| pr 20-96 | **77 collectible cards** (256 x 256 8bpp): each has a name and a 3-line description in Japanese | biggest graphics job |
| pr 7 | 私立碧陽学園生徒会 公認 seal | art; Latin text already on it |
| ed.pmf | staff credits (原作 葵せきな, キャラクター原案 狗神煌, ... 富士見書房, copyright) | done (session 42, `tools/edmovie.py`): re-encoded with English cards, same size; company logos kept |
| op.pmf | handwritten whiteboard quote 己を知りなさい… (first frames), game logo at the end, a turning card's text (~0:34), 本掌握 banner edge (~0:30) | quote and whiteboard done (session 43, `tools/opmovie.py`); logo kept (D5); card / banner edge in docs/polish.md; names already English |
| PARAM.SFO / ICON0 / PIC1 | XMB title 生徒会の一存 Lv.2 PORTABLE and logo images (two copies: PSP_GAME and USRDIR/DATA) | |

Not text: backgrounds 0336-0486, event CGs 0229-0318 (except rows above), character sprites 0494-1183,
pr effects (2, 5, 8, 9: comic marks, speed lines, clouds), pr 10 / 11 (star, circle), union 0489 / 0491 (KADOKAWA GAMES, CRIWARE: English logos).
