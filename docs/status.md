# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release done: `tools/release.py --version 1.0` exits 0 on build 58a100d3; verified zip in
  release/ (not published: the owner runs `gh release create`).
- **Done:**
  - Session 50 (2026-12-14): **dialog font -> Spleen 8x16 (D15)**, the owner found PT Sans squeezed to 7 px blurry.
    `tools/enfont.py`: native 16 px, no anti-aliasing, `T * …` and em dash hand-drawn; docs/fonts.md and
    release-readme.txt carry Spleen's BSD notice. Rebuilt (1692 pairs), check.py passes, warp shots of sc 1/2/3
    dialog + backlog look clean. Owner: ship it as v1.0 (unpublished, so replaced). retour.py: 11 tours SAME,
    5 CHANGED (only game-drawn text: menuqa extras_cg, albumqa album_screen, gfxqa dialogs dlg_title, rideqa
    ring_yes/ring_no/result_no, cgqa banners); new shots copied into each src/, sheets rebuilt (dialogs =
    `sheet.py load_empty dlg_save_087 dlg_save_103 dlg_save_111 dlg_overwrite_145 dlg_title --cols 2 --zoom 2`;
    banners = `sheet.py cg_banner1 cg_banner2 --crop 150,0,180,272 --zoom 2 --cols 2`; album_screen = EN shot 2x
    pasted over the left half; ride/extras_cg = raw shots); backlog re-shot (work/qa/bl_en4, `--compare
    work/qa/bl_jp/backlog.png --zoom 2`). Visual QA round_s50: 8/8 ok. gfxqa init now `--exclude dialogs_2.png`
    (never in the manifest). **`release.py --version 1.0 --force` exits 0** on build **139e2e57**
    (sha1 139e2e57248074312732ed0a37defd229788a171): xdelta 14,874,231 bytes, carry 14.7 MB, no original data;
    zip in release/ (not published). The PSP system dialogs (save/load) keep their own font (sceUtility / art).
  - Phase 9, session 49 (2026-12-12), end: **release.py --version 1.0 --force exits 0** (every step: build, tests,
    smoke, markercheck, all 13 manifests, textcover 24,555/24,595 + 40 waived, boxes, polish, readme, debug_off,
    xdelta, re-apply, patchaudit "no original data", zip). First run failed patchaudit: carry 20.6 MB > 16 (ed.pmf
    14.4 MB) -> **D14**: edmovie keeps untouched GOPs as original packs, padding bodies = disc bytes, 1300 kbps;
    carry now **14.7 MB**. Build **58a100d3** (sha1 58a100d374efd9ae9e749404e55fe66f73a9b601): retour SAME except
    opening (op.pmf re-muxed through edmovie.mux) and credits: both re-reviewed ok (verdicts round_s49), the rest
    touched + `init --build`; `qa_gate.py scope` 0 scenes on every manifest. release/
    Seitokai_no_Ichizon_Lv2_Portable_EN_v1.0.zip (xdelta 14,900,661 bytes + release-readme.txt).
  - Phase 9, session 49 (2026-12-12): **docs/bugs.md all closed**: 14 wording lines fixed in script/sc 0000-0006,
    2 ruled (m01837 renders whole; the "But" break is insert.wrap's balance). Build **033a641e** (sha1
    033a641e1618ffaa530ad5ebcefb9175331a354c). Text edits shift message offsets, so textcover keys for sc 0000-0005
    all moved (21,899 failing until `textsweep.py sc 0,1,2,3,4,5 --jobs 3` re-runs; ~30 jobs; old run dirs moved
    to work/qa/cover_old). Story pass: 11 parts re-reviewed `fixed`, 64/64 current. **Re-tour on 033a641e**: only
    combolist CHANGED ("Back" hint) -> gfxqa combos_r1..r5 rebuilt, new **backlog** sheet (warp backlog -> work/qa/
    bl_en3, `sheet.py ... --compare work/qa/bl_jp/backlog.png --zoom 2`, added with `init --glob backlog.png`),
    reviewed ok (verdicts round_s49; prompts prompt_s49/_s49b.md); SAME tours touched + `init --build`: all 12
    manifests pass. review_agent.py needs `--out FILE` (not a stdout redirect).
  - Phase 9, session 48 (2026-12-12): **`tools/release.py`** (skill template; GAME Seitokai_no_Ichizon_Lv2_Portable_EN,
    xdelta from tools/xdelta3 (fetch_emu.py, gitignored), tests = `check.py --slow`, jp_left = `markercheck.py
    --built build/sc` (jp_left.py is noise on the pair font), textcover/boxes as phase 8, debug_off = new
    `tools/debug_off.py` (decrypts the ISO's EBOOT, checks eboot.DEBUG words), story parts regenerated with
    tools/story.py instead of the template's `batches.py chapters`). Not run end to end yet. **README.md** filled
    (no placeholders) and the zip's **docs/release-readme.txt** ({VERSION}/{BASE}/{PATCHED}; known issues).
    **docs/polish.md all ticked** (D13): fixed cards pr 34 (box to row 190), pr 81 (`cards.INK_ONLY`), pr 62
    (先輩 -> "SENPAI", `cards.art_senpai`), op.pmf "thyself!" (`opmovie.BANG_GAP`); the rest waived with reasons.
    Build 154491ec: retour.py -> changed sheets rebuilt (gfxqa cards/combos r1/r3/r5: `sheet.py
    "src/cardtour/rN_*.png" --cols 4 --div 1`, combos `--cols 2 --div 1 --zoom 2`; minigameqa combos_rN = `sheet.py
    c<5(N-1)..>.png --crop 0,92,480,80 --cols 1`; opqa2 = optour sheets), re-reviewed ok (round_s48), all 12
    manifests pass. **Agent playtest**: `tools/playtest.py NAME --goal .. --state ..` runs `claude -p` limited to
    play.py + Read/Write (brief docs/playtester-brief.md); 9 sessions on 154491ec (work/playtest/prologue, ch1-ch5,
    finale, events, cards; states from `warp.py ... --iso build/seitokai2_en.iso`: **warp.py defaults to the
    Japanese ISO**). Reports filed in docs/bugs.md. Fixed: **backlog speaker names clipped** (every tester): the
    backlog draws each pr 13 slot through a per-slot source rect sized to the JP name (ELF 0x125DC0 {w,16,w,16},
    0x125EA4 {x,18*slot}); `eboot.patch_nameplates` sets x 0 w 100 for all 28 (romcheck range added; verified
    work/qa/bl_en2/backlog.png). Card-screen hint 選択画面へ "Selection" -> "Back". Ruled: Sugisaki Eye option over
    the REASON/INSTINCT watermark is the original's own English art. Build **dc8bed52** (smoke ok, romcheck OK).
  - Phase 8, session 47 (2026-12-12): **text coverage finished:** `textsweep.py sc 1,2,3,5 --resume --jobs 3` ran the
    6 unfinished jobs (0 misses, some auto-reboots); `textcover.py work/qa/cover work/qa/cover/strings.tsv --waive
    docs/text_unshown.tsv` exits 0: **24,555/24,595 shown, 40 waived, 0 failing**. **Every stale manifest re-toured
    on build e28487a4** (sha1 e28487a433dab71a8624dd060cb9c3c3ee1430e0): new `tools/debug/shotdiff.py OLD NEW` diffs
    a tour's raw shots; byte-identical re-tours (menu scenes, cardtour 75/75, combotour, captour 16/16 + sheets,
    cg_banner1/2 + cg_paper, optour 124/124 + sheets, ride rideL/rideR (`--scenes work/qa/u1229e/sc.tsv
    --shot-every 10`), eye_choice (`--shot-every 60`), boot notices f120/f780) kept their verdicts (sheet files
    touched so `init --build` retags them). Re-reviewed (review agent claude, all ok): **edcred** (ed.pmf was
    re-encoded in session 43 when edmovie.py changed: decoded frames differ from the reviewed movie; new
    `tools/debug/edtour.py` = warp ending + per-card JP | in-game rows, `--every 30`), **gfxqa** combos_r1-5 (card
    screen combo list, `cardtour.py --routes N --keys ...`) and dialogs (new `tools/debug/dialog_scenes.tsv`:
    dlg_save / dlg_overwrite / dlg_title, plus load_empty / install_dlg; the old sheet predated the English slot
    labels), **menuqa** sound_long / sound_end (fresh EN + JP shots: save snd_all2, extras_sound route + 16 x "10
    down;30 -", shots 26 / 42), **albumqa** (fresh shot; only the selection frame's pulse differed).
    **Two pr 6 (card screen) fixes found by that review:** the DONE seal's ring reached x 385 and the route-label
    sprites show atlas columns up to ~390, so a red "(" / "'" showed after "Route 2" / "Route 3" (`gfx.stamp` now
    keeps ink at x >= 391 and rows >= 130, `STAMP_MINX` / `STAMP_MINY` asserted; graphics.md §pr 6); a dot after
    "Back" on the deck screen's hint bar was the tail of 前の画面へ past the hint box (cardscreen.tsv
    `hint.back.tail` clear). **`tools/debug/retour.py`** now re-runs every tour (14 + routecards + stress) and
    diffs against the raw source shots kept in work/qa/<manifest>/src (or the sheets a tour writes); recipes in
    its source. Build 71e4c332..., smoke ok, check.py green.
  - Phase 8, session 46 (2026-12-12): **text coverage tool, `tools/debug/textsweep.py`** (PPSSPP has no Lua: logs
    `TEXT <key>` from debugger breakpoints; keys in work/qa/cover/strings.tsv, made by `textsweep.py strings` from
    build/sc + script/system.json). `sc`: per file, New Game hijacked into it, the VM pc forced to every FFF0 / FF5F
    in turn (bp on handlers 0x1700 / 0x2B3C), each message typed out in the real box, menus answered (cursor move,
    then OK), auto-reboot when a forced jump leaves a dead menu or the emulator hangs; big files split in 800-target
    jobs, `--resume` reruns unfinished ones. `album`: CG titles via an exec bp on the title load 0x4DF60 (70/70; the
    5 never-unlocked CGs forced through the load's base register, shots work/qa/cover/album/forced_*.png).
    `dialogs`: sceUtility strings at their copy sites (6/7 on boot / Install / save; delay-slot sites broken on the
    jal). Waivers with reasons: docs/text_unshown.tsv (save labels never read, SFO title, error dialogs, empty card
    slots, u128858). Result so far: **23,241/24,595 shown, 40 waived, 1,314 not yet swept** (all in unfinished sc
    jobs: sc01_04000, sc01_06400, sc03_03200, sc05_00000, sc05_01600, and sc02_00000 partial); every finished job
    0 misses. The full run was stopped by Claude Code for low system memory (6 emulators + other agents' runs).
    Gotchas in docs/skill-gotchas.md (delay-slot bp and memory bps kill PPSSPPHeadless). check.py green.
  - Phase 8, session 45 (2026-12-12): **route title cards union 0319-0323 seen in game.** sc 0 shows them itself:
    `FF33 0001 005A`-`005E` just before each route's `FFEF n` (graphics.md §0319-0323; earlier warps started after
    it, and a raw byte search for FF33 missed them). New warp scenes route_card1-5. Visual QA work/qa/rcqa (review
    agent claude): round 1 caught card 3's watermark "r" left a broken stub under the old title (no card shows
    that spot; Telea smeared it); fixed in routecard.py (paired-card palette mapping + `stem_fill` down the watermark
    slant); round 2 all ok, `qa_gate.py check work/qa/rcqa/manifest.tsv work/qa/rcqa/verdicts` exits 0. Loader
    tracing recipe in graphics.md (sceIoLseek stub 0x1138B8, union.cpk = fd 5). Build sha1 e28487a4..., check.py
    green, smoke ok. **inkbox done:** choices are left-aligned in the original (text starts 30 px into the bar in
    both builds); the three widest English options (warps choice_wide1-3, 44 cells) keep >= 16 px spare; centred
    text passes `inkbox.py` (title menu items + selected bar, card screen Quit? and its No pill; rects in this
    session's commit message). **Stress saves done:** load-list label field mapped (script.md §Saves: slot/dir
    +0x0C state, +0x13 chapter; save.py mirrors both), work/saves/e_chapters shows every label; new
    `tools/debug/stresstour.py` (stress_full 100 slots / 99:59 paged to 91-100, e_chapters on the load list, its
    confirm dialog and the pink save screen) -> work/qa/stressqa, review agent claude all ok, `qa_gate.py check
    work/qa/stressqa/manifest.tsv work/qa/stressqa/verdicts` exits 0. CG album / sound / deck stress are the
    albumqa / menuqa / gfxqa tours (re-tour below).
  - Phase 8, session 44 (2026-12-12): **union 1225 (CG album thumbnails) checked: no labels; 0250's banner thumbnail
    in English** (`tools/banner.py` `thumb`, union 1225 in `gfx.UNION_CUSTOM`; the thumb = the CG's 480 x 272
    frame scaled bicubic, so the English one is the redrawn CG rescaled where it changed, quantised to the group's
    palette). **CG album unlocks mapped:** SYSTEM.BIN 0x00 bitfield, bit i = visual i (save_layout `cgseen`);
    work/saves/cg_all = all bits (80/85 shown; 5 CGs not covered by bits 0-87, unexplained). Shot in game:
    `save.py shot work/saves/cg_all "<extras_cg route with a save: 2 downs to Extras, not 3> + 11 downs" --iso
    build/seitokai2_en.iso` (work/qa/thumb/cg_all/38.png). Visual QA work/qa/albumqa (review agent claude; round 1
    caught kanji residue from adding a difference to the original thumb, fixed; round 2 ok; `qa_gate.py check
    work/qa/albumqa/manifest.tsv work/qa/albumqa/verdicts` exits 0). 1 Minor in docs/polish.md. Note: `save.py shot`
    boots the original ISO unless `--iso build/seitokai2_en.iso`. Build sha1 7a689241..., check.py green, romcheck
    OK, smoke ok.
  - Phase 8, session 43 (2026-12-12): **opening movie op.pmf: Kurimu's quote and the whiteboard in English**
    (`tools/opmovie.py`, `script/gfx/opening.tsv` = the game's own line 0001:m00000, font fonts/Schoolbell-Regular.ttf,
    docs/fonts.md; tests/test_opmovie.py). The quote is one static layout under camera moves (fitted per frame:
    close-ups, blurred zoom, bounce, fades), the whiteboard the same layout under a similarity plus a linear camera
    move; the English replays both (graphics.md §op.pmf). Only GOPs 0-1 (frames 0-117) are re-encoded;
    `edmovie.mux(verbatim=True)` keeps untouched GOPs' packs byte for byte (op.pmf's muxer differs: PTS rule
    generalised in mux, ed.pmf still re-muxes byte-identically). build.py builds it (cached build/op_en_*.pmf),
    romcheck checks it (GOPs 2+ identical). Seen in game from a cold boot (attract loop, movie from ~frame 840):
    `tools/debug/optour.py` -> work/qa/opqa2, visual QA (review agent claude, 5 sheets all ok; `qa_gate.py check
    work/qa/opqa2/manifest.tsv work/qa/opqa2/verdicts` exits 0). Logo kept (D5). Not done, in docs/polish.md: a
    3D-turning card 05 with Japanese text (~0:34) and the 本掌握 banner edge (~0:30), plus QA Minors. Build sha1
    345b7a54..., check.py green, romcheck OK, smoke ok.
  - Phase 8, session 42 (2026-12-12): **staff-credits movie ed.pmf in English** (`tools/edmovie.py`,
    `script/gfx/credits.tsv`; tests/test_edmovie.py). Container fully mapped (graphics.md §ed.pmf: GOP-start packs,
    the 0xBF per-GOP index, PTS on frames 16/32/48, stuffing / padding rules): `edmovie.mux` re-muxes the original's
    own video byte for byte. The 26 text cards (roles, cast, staff, companies, copyright) redrawn over a rebuilt
    turning seal with each card's own fade; x264 at the original's settings, re-muxed into the original pack layout
    (same size, audio packs untouched, so in sync by construction). build.py builds it once (cached
    build/ed_en_<hash>.pmf, needs ffmpeg + libx264); romcheck checks it. Plays in PPSSPP start to end (warp
    `ending --shot-every 60`, work/qa/edqa: 60 shots, all English, no decode damage). Visual QA work/qa/edcred (7
    sheets, JP frame | in-game EN, review agent claude, all ok; `qa_gate.py check work/qa/edcred/manifest.tsv
    work/qa/edcred/verdicts` exits 0). 2 Minors in docs/polish.md (copyright line small; staff-name readings are
    best guesses). Build sha1 fd398632..., romcheck OK.
  - Phase 8, session 41 (2026-12-12): **event-CG banner union 0250 / 0251 in English** (`tools/banner.py`,
    `script/gfx/banner.tsv`, in `gfx.UNION_CUSTOM`; test_banner). Mafuyu's hand-lettered paper banner in sc 3
    (`FF33 0001 0015` / `0016`, slot 1 = background CG, union = visual + 229): 日本掌握 -> SEIZE / CONTROL / OF /
    JAPAN, 通貨統一 -> ONE / WORLD / CURRENCY (the dialogue's "Seize control of Japan!?" / "A single world
    currency!?"). The two files differ only in the lettering, so their pixel difference is the ink: sibling copy +
    Telea for the overlap; doodles (dots, cat) kept. New font fonts/PermanentMarker-Regular.ttf (Apache 2.0,
    docs/fonts.md). Union 0307 (sc 23 `FF33 0001 004E`) checked: no legible text, no red stamp (survey row closed).
    New warp scenes cg_banner1 / cg_banner2 / cg_paper. Visual QA work/qa/cgqa (review agent claude; round 1 asked
    for the paper unobscured, round 2 all ok; `qa_gate.py check work/qa/cgqa/manifest.tsv work/qa/cgqa/verdicts`
    exits 0). 1 Minor in docs/polish.md. Note: warp.py's default `--iso` is the ORIGINAL ISO; pass
    `--iso build/seitokai2_en.iso` for the English build.
  - Phase 8, session 40 (2026-12-12): **the caption layer in English** (`tools/caption.py`, `script/gfx/caption.tsv`,
    in `gfx.UNION_CUSTOM`; test_captions). Found: script op `FF33 0000 n` shows union 1184 + n; 1184-1218 are all MA
    sprites, text in 16: 1187, 1192-1198, 1205-1209 and the **end-of-episode stamps 1216 終 / 1217 続 / 1218 完**
    (~85 uses; missing from the survey) -> END / TO BE CONTINUED / THE END + Hekiyou Academy / Student Council
    (`unionsprite.add_tiles`: two extra tiles). RPG bars, しりとり title / WEB card, variety-show captions over CG
    (sibling copy + inpaint, igloo as the dialogue), the sepia 1196, the show logo 1209, the pixel name 1187. Fixed
    `prgfx.gz_pack`: it now keeps the original gzip chunk split (0x8000 + rest; equal halves drew 1197 garbled).
    New warp scenes cap_* (16), `tools/debug/captour.py [--orig]` (tour + sheets). Visual QA work/qa/capqa (7 sheets,
    review agent claude; round 1-2 caught a misaligned outline, smears and a lost bow, fixed; round 3 all ok;
    `qa_gate.py check work/qa/capqa/manifest.tsv work/qa/capqa/verdicts` exits 0) on build e4d5e74c. 3 Minors in
    docs/polish.md. check.py green, romcheck OK, smoke ok.
  - Phase 8, session 39 (2026-12-12): **boot notices union 0492 / 0493 in English** (`tools/notice.py`,
    `script/gfx/notice.tsv`, in `gfx.UNION_CUSTOM`; test_boot_notices). Seen in game on a cold boot (boot route,
    frames 120 / 780); visual QA work/qa/noticeqa2 (review agent claude, ok; `qa_gate.py check
    work/qa/noticeqa2/manifest.tsv work/qa/noticeqa2/verdicts` exits 0). Found: the CG captions 1187 / 1192-1198 /
    1205-1209 are "MA" tile sprites (32 x 16 tiles + a screen-position table; graphics.md §"MA" tile sprites), not
    plain images. `tools/unionsprite.py` (list / show; compose -> 480 x 272 canvas, decompose back into the same
    tiles; test_union_sprite_roundtrip) decodes all 13: each is a 288 x 144 inset at screen x 96-383, y 16-159
    (1205-1208: one 288 x 48 bar, y 64-111; 1187: 160 x 144). Redraw them next: 1205-1208 (white text on a blue
    bar) and 1197 / 1198 (on black) are the easy ones; 1192-1196 sit over a CG; 1209 is a logo. Each needs its
    scene found (scdis for the visual id; union = visual + 229 per graphics.md) for an in-game shot. check.py green.
  - Phase 8, session 38 (2026-12-12): **route title cards union 0319-0323 redrawn in English** (`tools/routecard.py`,
    `script/gfx/routecard.tsv`, names = cardscreen.tsv title.1-5; in `gfx.UNION_CUSTOM`, union_edits now calls each
    module once; test_route_cards). Background under each title rebuilt from the other four cards + inpaint
    (graphics.md §0319-0323); preview `routecard.py show DIR`. Built, all five fit their gzip slots. **Not yet seen
    in game**: where the game shows them is still unknown (graphics.md §0319-0323 lists what was ruled out and the
    leads: visual starter EBOOT 0x54C98). Also found: FFEF n stores the route number at static 0x187F8B, likely the
    save list's chapter label (script.md §FFEF).
  - Phase 8, session 37 (2026-12-12): **union 1230 (杉崎EYE timed choice) and 1231 (card-combo reveal) in English**.
    `unionatlas.groups` missed 1230's first group (gzip header 0x30 for n 8): fixed; 1230 now has 4 groups (the
    other atlases' indices unchanged). 1230 (`tools/eye.py`, `script/gfx/eye.tsv`): SUGISAKI EYE / ENGAGED! banner,
    flanks REA . SON / INST . INCT split as 理 . 性 / 本 . 能 are; script ops FF0B + FF0A, new scene `eye_choice`
    (sc 1 0x543c). 1231 (`tools/combo.py`, `script/gfx/combo_banner.tsv`): 25 combo titles ({braced} words red)
    and their readings as Hepburn romaji (D12); quantised to the entries each group uses with 8-step alpha masks
    (free anti-aliasing overflowed two gzip slots). Combos: EBOOT table 0x12B3F0 (G, N, E card ids + event); new
    `tools/debug/combotour.py` reaches all 25 reveals from a cold boot (Extras -> Card Deck), work/qa/combotour.
    Both in `gfx.UNION_CUSTOM`; test_combo_banner, test_eye_art. Visual QA work/qa/minigameqa (8 sheets: banner,
    countdown, one full combo reveal, 5 route sheets of 5 banners; review agent claude, all ok, one Minor noted:
    romaji without long vowels, by D2; `qa_gate.py check work/qa/minigameqa/manifest.tsv
    work/qa/minigameqa/verdicts` exits 0) on build 20c8e7d3. check.py green, smoke ok, romcheck OK.
  - Phase 8, session 36 (2026-12-12): **乗る / 乗らない countdown choice art (union 1229) in English**: rings "I'M IN"
    / "I'M OUT" bent round the ring edge, result art "I'M | IN!" and "NO / WAY / I'M / OUT" (one word per kanji
    sprite). `tools/ride.py` (+ `script/gfx/ride.tsv`; `gfx.UNION_CUSTOM` / `gfx.union_fids()` for union files
    redrawn by their own module; romcheck uses union_fids), new font fonts/MPLUSRounded1c-Black-latin.ttf (OFL,
    docs/fonts.md). Mechanics, rects and ring geometry in graphics.md §1229. Scene `ride_choice`; the first one in
    sc 1 is at 0x2fa0 (FF0D/FF0C). Visual QA work/qa/rideqa (4 shots, review agent claude, all ok; `qa_gate.py check
    work/qa/rideqa/manifest.tsv work/qa/rideqa/verdicts` exits 0). test_ride_choice_art. check.py green, smoke ok,
    romcheck OK. NB: menuqa and gfxqa manifests are now stale by build hash (re-run their tours before release).
  - Phase 8, session 35 (2026-12-12): **extras atlas union 1224 in English**: g1 sound-mode track list (15 titles,
    `script/gfx/sound.tsv`; g1 is 256 wide: `unionatlas.WIDTHS`, groups / pack take the file id), g2 CG album label
    CG収集率 -> "CGs Found" (`script/gfx/cgmode.tsv`). Rects and probes in graphics.md §1224. Sound-mode unlocks
    mapped: SYSTEM.BIN 0x1400 u32 (`save_layout.tsv` bgm; `save.py set base_sc1 OUT bgm=0xffffffff`, stress_full
    sets it). Visual QA work/qa/menuqa re-run on build 3feda121 (9 sheets: title, extras, options, voice list, CG
    album, card deck, sound mode top / long title / end; review agent claude, all ok; `qa_gate.py check` exits 0).
    tests/test_gfx.py checks rects lie inside their group image. check.py green.
  - Phase 8, session 34 (2026-12-12): **option screen in English** (union 1221 g1, `script/gfx/options.tsv`):
    setting labels, values (On / Off / Custom, Slow / Normal / Fast / Instant, Off / Read Only / All) and the
    Voice Output > Custom character list (full names, squeezed to ~80 %), each in its two styles. Rects in
    graphics.md §1221 (column probe + new `tools/re/urun.py`). New scene `options_voice`. Visual QA
    work/qa/menuqa (title_menu, extras, options, options_voice; review agent claude: all ok; `qa_gate.py check
    work/qa/menuqa/manifest.tsv work/qa/menuqa/verdicts` exits 0). Note: warp.py's default ISO is the original
    dump: pass `--iso build/seitokai2_en.iso`; route scenes ignore `--keys` (add a scenes.tsv row instead).
    **Save / load list labels** (union 1222 + 1223 g1, `script/gfx/saveload.tsv`): Route 1-5, Epilogue, Deck
    Building, Cleared, Daydreaming, Prologue (terms as script/system.json); Prologue seen in game
    (work/qa/u1222e, `save.py shot work/saves/e_labels "2000 -;10 start;290 -;10 start;200 -;10 circle;240 -"
    --iso build/seitokai2_en.iso`: with a save the title cursor starts on Continue); the other labels need the
    unmapped label variable (open question below) for an in-game shot and a visual-QA verdict.
  - Phase 8, session 33 (2026-12-12): **title menu in English** (union 1219 g1, bcff39c): `tools/unionatlas.py`
    (union multi-image atlases: palettes at the start, gz groups re-packed in place, same size, resealed;
    `list/show/roundtrip`), build.py passes `gfx.union_edits()` to the union.cpk rebuild, `gfx.draw_items` shared
    by pr and union redraws (`clear` style blanks a leftover piece), romcheck checks union.cpk (only
    gfx.UNION_ITEMS files change). Rects: `GFX_PROBE=ucol:...` column probe + `tools/re/ucol.py` (sprite boxes)
    + `tools/re/umatch.py` (atlas positions by ink IoU). New Game / Continue / Options / Extras / Install, CG
    Album / Sound Mode / Card Deck, copyright (12 px, squeezed to 73 %); in game work/qa/title_en (title_menu,
    extras). pr 1 is loaded by the load screen but never drawn (stripe probe `GFX_PROBE=stripe:1`); pr 3/4/14
    hold no Japanese. Tests: test_union_* in tests/test_gfx.py. check.py green, romcheck OK.
  - Phase 8, session 32 (2026-12-12): **system dialogs (pr 0) in English** (ab767e0): dialog kinds decoded
    (graphics.md §pr 0: yes/no buttons, fixed helper lines, digits strip, sprite set 3 shares the atlas);
    `tools/pr0.py` packs one piece per dialog line (text `script/gfx/dialogs.tsv`, `~` = an edge space) into the
    atlas, rewrites the 43 EBOOT records (box re-centred on x 240, indent [10]) and set 4's rects (romcheck ranges
    `pr0.RANGES`); `pr0.py check` / `sheet`; test_pr0_dialogs_fit. In game (work/qa/pr0, pr0l, pr0s): no data,
    media check, Saving, Save complete, Overwrite yes/no, Return to title (kind 11), Stop checking, Installing.
    Not reached: install question (kind 7) and the free-space kinds 3-8. New scene install_dlg. Visual QA:
    work/qa/gfxqa/manifest.tsv (11 sheets: cards_r1-5, combos_r1-5, dialogs), verdicts work/qa/gfxqa/verdicts:
    all ok after the card-name fix (cards.py: the name's ink box, descenders included, centred in plate rows
    197-207; was clipping g / p / y). Card tour re-run on the fixed build.
  - Phase 8, session 31 (2026-12-12): **card grid thumbnails pr 16-20 in English** (044dee2): LANCZOS of the card
    box (2,2,162,222) to the 40 x 54 cell interior matches the game's (mean error ~7, all 75); `cards.thumb_arrays`
    redraws only changed pixels; `cards.py thumbs`; test in tests/test_gfx.py. **pr 15 card-combo names** (Show
    List) in English (65a2a1f): palette pr 118, `script/gfx/combos.tsv` (names = the CG album titles), styles
    combo_hi / combo in gfx.STYLE. Mapped: card screen route = static 0x18CE4D (cardtour now tours all 5 routes:
    work/qa/cardtour, 75 shots), combo seen bits u8[5] at 0x18CE44; `cardtour.py --keys` (shots at ";shot").
    `tools/re/prcalls.py N`: EBOOT call sites loading pr N. pr 1 is loaded by the load screen (0x3CF0C from
    0x410FC). **pr 0 dialogs mapped** (graphics.md §pr 0, `tools/re/pr0dlg.py`): 43 records at 0x12A294, 72 piece
    rects (sprite set 4: sizes 0x125648, positions 0x1258C8). Seen on the English build: the load screen's
    ロードできるデータがありません dialog is still Japanese (pr 0, msg 15).
  - Phase 8, session 30 (2026-12-12): **all 75 collectible cards (pr 21-95) in English**. Palette = pr N + 103
    (`prgfx.LAYOUT`); `tools/cards.py` (inpaint the effect text, redraw effect / name plate / stats bar; `check`,
    `show`, `crops`, `qa`), text in `script/gfx/cards.tsv` transcribed + translated by the review agent
    (`tools/cards_tl.py run/merge`, 5 groups), card terms in glossary.md §Collectible cards. Visual + translation
    review (review agent claude, work/qa/cards_qa/verdicts.txt): 0 Critical/Important, 9 wording Minors applied, 2
    art Minors (pr 34, 81) in docs/polish.md. Card owned flags found (static 0x18CDF8, u8[75]); `warp.py
    --own-cards`, `tools/debug/cardtour.py` (route-1 grid in game, work/qa/cardtour: 15 cards checked at 1:1).
    tests/test_gfx.py covers fit, coverage, redraw-only-in-boxes. build/seitokai2_en.iso sha1 6c1673897af0..., smoke
    ok, check.py green.
  - Phase 8, session 29 (2026-12-12): **gz pr resources** re-pack (`prgfx.is_gz/gz_parse/gz_pack`, layout in
    graphics.md). **pr 12 system menu** in English (d0d8b68): help lines, S.SHOT bar (Shoot / Window Off|On /
    Exit, 4 sprite pieces), copyright (palette pr 102); in game work/qa/sm12. **pr 6 card screen** (3155f2b): 5
    route titles ("The Council Introduces Itself / Plays an RPG / Aims Higher / on a Stakeout / The Council's Last
    Day"), 7 bottom-bar hints, Route 1-5 labels, 済 seal -> red DONE hanko (palette pr 116); in game work/qa/cs6.
    Tools: `gfx.redraw` (item TSVs in script/gfx, `gfx.ITEMS`, layered STYLEs with per-side pad), `gfx.probe` +
    `GFX_PROBE=1 build.py --out build/probe.iso` (paints blocks to see which atlas pixels a sprite rect shows),
    `tools/palfind.py` (palette by screenshot match). NB: `warp.py` defaults to the original JP ISO: pass
    `--iso build/seitokai2_en.iso`. check.py green.
  - Phase 8, session 28 (2026-12-12): **pair-font marks fixed** (a38b09d): the 18x18 blitter path (0x30C30) reads
    glyph rows from byte g*162 + 2, 9 contiguous bytes a row, so file columns 0-3 showed as columns 14-17 of the
    row above (the JP font is stored that way). `enfont.pack_cell` writes at SKEW 2, LEFT 3 -> 1, display columns
    now map 1:1 (colprobe), prologue text clean (work/qa/marks2); `tests/test_enfont.py` models the blitter;
    docs/re/font.md §Renderer. **Speaker nameplates (pr 13) in English** (b95420d): `tools/prgfx.py` (pr.bin
    layouts: 4bpp 128x512 swizzled, palette pr 97; decode/encode/quantise, in-place replace + reseal),
    `tools/gfx.py` (text from `script/gfx/nameplates.tsv`, PT Sans Narrow Bold 16 px + 1 px shadow), build.py
    swaps pr.bin (not with --marker), romcheck allows only prgfx.LAYOUT resources to change; `tests/test_gfx.py`.
    In game: work/qa/np/sc0_L0_005.png. Smoke ok, check.py green.
  - Phase 8, session 27 (2026-12-12): phase-7 review fixed first. `insert.wrap` balances each paragraph's lines
    (same line count as first fit, least raggedness): the 943 messages that ended on an orphaned word now don't;
    `batches.py check` fails a stub last line (< `insert.STUB` = 6 letters; a single unbreakable run is exempt);
    `tests/test_wrap.py`. EBOOT writes go through `eboot.put` into `eboot.LOG`; build.py saves it beside the ISO
    (`<iso>.eboot-writes.txt`) and romcheck passes it to `romdiff.check` (116 writes, each inside an allowed
    range). romcheck checks lt.bin (glyphs below 0x200 and the tail unchanged, trailer sealed). `check.py --slow`
    runs `markercheck.py` after the build. Pair font: 1,692 letter pairs. build/seitokai2_en.iso at 60a43fb: smoke
    ok. Phase 8 started on the pair-font marks bug (Open bugs); nothing else of phase 8 done.
  - Phase 7, session 26 (2026-12-12): phase-6 review fixed first (commit 643f6fb): docs/polish.md settled
    (`tools/polish.py`: review agent fix/waive per line, 859 lines fixed, all 838 ticked); 85 recurring terms moved
    into glossary.md §Recurring terms (lint-enforced; drift fixed: King's Game, wizard in training, otokonoko,
    dogeza, "working as intended"); name+さん/くん/君/ちゃん honorific lint (batches.NAMES, HONORIFIC_OK);
    system.json reviewed (`tools/system_review.py`, report work/qa/system/report.md; 6 Important fixed, Minors
    applied where the EBOOT pool allows). Phase 7: `tools/romcheck.py` (ISO file set, only EBOOT/SFO/lt.bin/sc.cpk
    change; sc.cpk leaves; EBOOT diff inside its allowed ranges; SFO keys), wired into `check.py --slow`. Backlog
    bug closed by D11: all 69 two-page messages tightened to one page (`tools/onepage.py`), lint PAGES_MAX = 1.
    Card titles + save labels share 1,562 bytes of EBOOT pool (save.10 now FFFF only); test_shipped_strings_fit
    gates it. Pair font: 1,695 of 3,116 pairs (1,692 after session 27). Story pass re-run on every changed chapter: qa_gate 64/64.
    Smoke passes.
  - Phase 6, session 25 (2026-12-12): story pass rounds 3-4. 0003-p02, 0004-p09, 0005-p05 re-reviewed `fixed`;
    0001-p16's round-2 fix of m06028 was wrong (Ken's "LOL" mocks Kurimu's own argument, see m06034), so s003
    restored "Sugisaki, I'm being serious here!" and the re-review passed. `qa_gate.py check
    work/qa/story/manifest.tsv work/qa/story/verdicts` exits 0 (64/64); `tools/check.py` green.
  - Phase 6, session 24 (2026-12-12): story pass. `docs/story-reviewer-brief.md`; `tools/story_review.py run|parse`
    (prompt = brief + synopsis + style ref + glossary + chapter, review agent `claude`, 4 at a time; parse writes
    work/qa/story/verdicts, Minors to `docs/polish.md`, Critical/Important to work/qa/story/findings.tsv);
    `tools/story_fix.py stage sNNN` (findings -> a merge batch in work/tl, applied with `batches.py merge --overwrite`).
    Round 1: 64 reviewed, 825 Minors to docs/polish.md, 79 Critical/Important fixed (s001) plus a sweep: Ken's
    "Prez" -> "President" (Prez is Minatsu's 会長さん only), 運営 = "operators" everywhere, Mafuyu's self-reference
    "she" -> "Mafuyu" where flagged, Hentai Kamen named, 閃閃風神 = "Flashing Wind God". Round 2 (44 changed
    chapters, `--fixed`): 5 more fixed (s002), incl. the toy-letter jigsaw "S" -> "R" (toy no. 1 opens "RIGHT ON").
  - Phase 6, session 23 (2026-12-12): b194-b220 merged. sc/0006 finale (the TCG decks; Magiru's reveal:
    《企業》 = "the Corporation", 世界の中心 = "the Center of the World", 情報発信基地 = "the Information Broadcast
    Base", 情報操作 = "spin"; the hope that turned the meteorite; Ken "just the errand boy"; the "pink" fantasy
    decks named by their card titles from system.json; series closing line "The Private Hekiyou Academy Student
    Council. / There, every day, boring--but supremely happy--people carry on the most fun conversations.").
    sc/0007-0031 card events (each opens "(Th-This is... this combination is...)"; 手ぶら/手ブラ = "nothing in
    your hands -- and nothing on, either?!"; ホモが嫌いな女子なんていません = "There's no such thing as a girl who
    doesn't like boys' love!"; 夢魔 = "incubus"). All one page.
    `tools/story.py` writes the story-pass files (64: sc/0000, 0001-0005 in ~400-entry parts, 0006, events-p01..03)
    and `qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"` ran (64 sheets, none
    reviewed).
  - Phase 6, session 22 (2026-12-12): b186-b193 merged; sc/0005 finished (m01324-m02197, choices c013-c016:
    Kurimu's "treasure = time with everyone" answer and treasure hunt part two, the rules and Chizuru's insurance
    waiver, the broadcast "The Hekiyou Academy Legendary Treasure! Sorry, No Wardrobe Malfunctions Special!",
    the hint question (nearby things / where it isn't / bust sizes), Lilicia's SD-card game ("Where do you hide a
    leaf? In a forest"), the wish ticket ("Ticket for Whoever Finds It: Sugisaki Grants Your Wish Even If It Kills
    Him"; Zenki and the legendary tree, the girl who wants Minatsu as big sister), Kurimu's phone hide test, the
    meteorite, free time and the four confessions with "Hold it right therrre!" interruptions, the harem choice
    (bath / "Master" (Master-kun, Master-senpai, Magiru's "Mashter-tan") / shogun's-harem blindman's buff),
    the meteorite veering off, "HATE you!" and the memory wipe). ♪ is "~" (check rejects ♪). All one page.
    sc/0005 now needs its story pass (review_agent.py, D8) before release.
  - Phase 6, session 21, end: b185 merged (sc/0005 m01201-m01323, c011-c012: radio wrap-up, the treasure-hunt
    plan ("The Hekiyou Academy Legendary Treasure Murder Case"; ポロリ = "wardrobe malfunction, something popping
    out" / "Sugisaki's head popping off?"), the no-hint test run with Lilicia, who Ken helps). All one page.
  - Phase 6, session 21, cont.: b180-b184 merged (sc/0005 m00616-m01200, choices c005-c010: world-record branches
    (bikini / school swimsuit / naked parade with Lilicia, Ken's "world's best harem", cordless bungee, 60-hour
    kiss with a male couple's record), radio show "Kurimu Sakurano's All Night All-Space-Time" (Magiru's karaoke
    "I'll Magi-Magi You (For Reals)", vs Lilicia; Listen Up, Big Sis Kuri! advice corner, greeting
    "hey-hey-howdy"; confession corner; Chizuru Akaba's Nighttime Nurse's Office), 3-B Tadashi Murano read out,
    "Ken Sugisaki's Charmed Life!" (リア充 = charmed life / "lucky bastards, go explode"; 野獣 = "charmless
    beast"), the bomb threat, "If You're Gonna Hit Someone, Hit Me!"). All one page.
  - Phase 6, session 21 (2026-12-12): b176-b179 merged (sc/0005 m00111-m00615, choices c002-c004: Kurimu's
    broadcast ("Tasting, tasting"), "The No-Laughing Student Council" (Gaki no Tsukai parody: foam bat, Magiru
    says "Oh, goodie." / "Whee." aloud, Project X narration), rule-change choice (No retorting / No feeling moe /
    No breathing), Magiru's shiritori ending every word in "ya hear" so they always start with "r", mime "wall" =
    wharf roach, Skyrim guard impressions (arrow in the knee; 年越しだ -> "someone stole your sweetroll"), the
    edited shiritori show (starts on "i", Ken: "igloo"), radio idea, world-record skills (c004)). All one page.
  - Phase 6, session 20 (2026-12-12): b170-b174 merged; sc/0004 finished (m03034-m03548, choice c015: Lilicia in
    the locker and her fake murder for a scoop, Chizuru's cliffside talk, Kurimu's Toys / profiling, the mystery
    toys (jigsaw, 3D puzzle, crossword, King Game, "Sugisaki-senpai's Close Shave", iroha karuta) whose letters
    reveal Magiru ate the snacks). The toy-letter anagram was rebuilt in English (glossary.md §Decisions, sc/0004
    end). All kept to one page. sc/0004 now needs its story pass (review_agent.py, D8) before release.
    b175: sc/0005 begun (m00000-m00110, c000-c001: route 5, end-of-the-world rumours (Nostradamus, Mayan
    calendar, the 4.5-billion-year president), Magiru's meteorite news).
  - Phase 6, session 19 (2026-12-12): b160-b169 merged (sc/0004 m01810-m03033, choices c012-c014: the "Night
    Council" arc pitches (Deep Summer, post-apocalypse, glued lips), Mafuyu's Night Council doujinshi, mystery hot
    pot and the sugar curry, sleeping-face war (floozy pun, Kill Ken / Kill Akaba, Minatsu's dream story), Kurimu's
    five-yen hypnotism, Lilicia caught with the snacks (several endings: Elise ate them; Zenki's tomato-juice "murder"
    and the Lilicia-as-culprit ending), the detective branch (Toys, profiling, frisking). Names in glossary.md
    §Decisions (sc/0004 night council / culprit branches). All kept to one page.
  - Phase 6, session 18 (2026-12-12): b148-b159 merged (sc/0004 m00339-m01809, choices c005-c011: the stakeout
    branches: Minatsu's "Kurimu-chan's ghost", Categories game, test of courage (Magiru on night duty, Lilicia, the
    treasure book on the roof, the blackboard ghost/JoJo prophecy, Mafuyu's nurse's-office BL plot), chuunibyou
    conspiracies (Kadokawa, Academy City, Team Pocket), aliens / MIB vs MIW, the summoning ritual and sleep
    paralysis, expired snacks, Kurimu's hunger fantasies). Names in glossary.md §Decisions (sc/0004 stakeout
    branches). All kept to one page.
  - Phase 6, session 17 (2026-12-12): b139-b147 merged. sc/0003 finished (m03310-m03949, choices c033-c039: trend
    settings (band, idol unit, sentai), superpowers / another world / sex appeal, "underground but mainstream" and
    glasses / dark-tan / otokonoko traits, the world-is-ending letters (homework, tests, frozen RPG; dreams / money /
    love, the "stopping just short" maid scene)). sc/0004 started (m00000-m00338, c000-c004: the vanished snacks,
    night stakeout, ghost stories: Minatsu's ghost hunter, Mafuyu's Ken-kun/Yoshiki-kun story, Chizuru's
    Kokkuri-san, Kurimu's noppera-bo). Names in glossary.md §Decisions (sc/0003 end, sc/0004). All kept to one page.
    sc/0003 now needs its story pass (review_agent.py, D8) before release, like sc/0002.
  - Phase 6, session 16 (2026-12-12): b129-b138 merged (sc/0003 m02154-m03309, choices c022-c032: weeding and
    school-dog contests (the robot dog), "are we a council nobody needs?", reworked letters (cell-phone novel,
    lavish, light novel), the newsletter / quarterly booklet and its figure bonus, Mafuyu's BL/yuri doujinshi and
    seme/uke drill, Kurimu's own fan letter, role-play of each other, unusual letters (waifu, roof), Minatsu's
    ringer problem (Emperor, body double, Operation YASHIMA, popularity survey, hairstyle / girly talk / school
    swimsuit)). Names in glossary.md §Decisions (sc/0003, cont. b129-b138). All kept to one page.
    Gotcha: `check bNNN; if ok merge` merges even with lines over one page (check exits 0 then); shorten first.
  - Phase 6, session 15 (2026-12-12): b120-b128 merged (sc/0003 m01132-m02153, choices c011-c021: fortune-telling
    (Chizuru's money-luck interrogation, Minatsu's kick reading, Mafuyu's seme/uke compatibility), the joke clubs
    and the improv/one-person drama club, Ken's "pure gentleman" hostess club, Kurimu's death skit, the doujinshi and
    merch ideas, first-name day, gender swap, "Happy Family Planning", chores and repair contests, the world-peace /
    mastermind / unity letters (Ken wrote the last one)). Names in glossary.md §Decisions (sc/0003, cont.). All kept
    to one page.
  - Phase 6, session 14 (2026-12-12): b110-b119 merged (sc/0003 m00000-m01131, choices c000-c010: route 3 "The
    Council Aims Higher", Kurimu wants the whole school's trust: incentives and the money/EXP gag, wizards and the
    Such-and-Such Club, the council's fake Lost Hundred Years and Heroic Spirits, dark-to-bright histories, Ken's
    doujin game "The Student Council's Indiscretion" and yankee-dere Minatsu, Chizuru's thousand-year plan and
    real-money trading, the council-invented-civilization riff, saviors, prophets and masterminds, newsletter idea).
    Names in glossary.md §Decisions (sc/0003). All kept to one page. Note: sc/0003 branches jump back and forth;
    lines repeating a choice (e.g. m00294 = c003.0, m00334 = c003.1, m00855 = c002.0) keep its exact wording.
  - Phase 6, session 13 (2026-12-12): b101-b109 merged; sc/0002 (the MMO episode) finished (m05054-m06050,
    choices c024-c029: character-shuffle talk and the 5-7-5 haiku gag, NEET Goblin and the Mail-Order Catalog,
    bait-train plan, random-jump dungeon rescue, party names (Chizuru and Her Obedient Servants), the special
    quest's apathy movies and Chizuru's call to the operator's president). Names in glossary.md §Decisions (MMO arc,
    end b101-b109). All kept to one page. sc/0002 now needs its story pass (review_agent.py, D8) before release.
  - Phase 6, session 12 (2026-12-12): b092-b100 merged (sc/0002 m03922-m05053, choices c017-c023: Proof of Unity
    retries (revive, start over, dragon puppet), the castle queue and line-cutting PK, trap castle, Reversal Cube
    and the Underworlds (casino and debt, Warring States with Monkeysaki, Cthulhu SAN, Psycho-Pass, FPS with
    Zenki the medic, candy park), the debugger arc and Mafuyu's account reset). Names in glossary.md §Decisions
    (MMO arc, cont. b092-b100). All kept to one page.
  - Phase 6, session 11 (2026-12-12): b084-b091 merged (sc/0002 m02955-m03921, choices c015-c016: PK and the
    Captain Tsubasa "Morisaki" branch, operator-inflation theory, photo contest, Chizuru's stock trading and the
    rollback, rodeo-machine corner, mountain training (Momotaro, bananas, Benkei's sword hunt, typed special moves,
    acc-BAN, debugger mail), Ken vs Minatsu duel, dogeza choice, "Proof of Unity" Dragon Pretty Girl mission).
    Names in glossary.md §Decisions (MMO arc, cont. b084-b091). All kept to one page.
  - Phase 6, session 10 (2026-12-12): b074-b083 merged (sc/0002 m01769-m02954, choices c010-c014: skill movies,
    Kurimu's flat-chest weak point and character delete, Kaibutsu-kun boss, Burst Time, job changes, the
    Beast Tamer job-hunting quest and its fail branches, the inflation mystery, photo contest). Names in
    glossary.md §Decisions (MMO arc, cont. b074-b083). All kept to one page.
  - Phase 6, session 9 (2026-12-12): b065-b073 merged (sc/0002 m00682-m01768, choices c007-c009: custom armor
    materials, MPK rescue, bikini armor, swimming to the Demon Lord's island, the unfinished castle, Ken's all-night
    clicking, grinding baby dragons). Names in glossary.md §Decisions (MMO arc, cont.). All kept to one page.
    sc/0002 jumps between branches a lot: a line often answers one 30-100 ids away (e.g. m00713 answers m00681).
  - Phase 6, session 8 (2026-12-12): b055-b064 merged. sc/0001 finished (King of Terror, Kurimu's amnesia,
    dirty-words quiz adapted to English double entendres, Mafuyu's BL request, dream world). sc/0002 begun: the MMO
    episode (title, classes Hero/Goof-Off/Jobless, real-name play, shop, delivery quests). Names in glossary.md
    §Decisions. All kept to one page. sc/0001 now needs its story pass (review_agent.py, D8) before release.
  - Phase 6, session 7 (2026-12-12): b046-b054 merged (sc/0001 m05198-m06436, choices c036-c040: Avatar Minutes,
    Moshidora homage, erotica/baby-talk minutes, "games are harmful" debate, Ken's dating-sim fantasy, end of the
    world / King of Terror, ballpoint-pen death threats). Names in glossary.md §Decisions. All kept to one page.
    Gotcha: `batches.py merge` skips ids that already have different `en`; after re-editing a merged batch use
    `batches.py --overwrite merge bNNN`. Always `check` until 0 over one page before merging.
  - Phase 6, session 6 (2026-12-12): b040-b045 merged (sc/0001 m04412-m05197, choices c033-c035: Hekiyou Kingdom
    coup, Kurimu the God, Chizuru's maid/queen, party election, literary/anime parodies for the minutes, gyaru text).
    Names in glossary.md §Decisions (Hekiyou Kingdom arc). `batches.py check` now lists the ids that run to 2+ pages.
  - Phase 6, session 5 (2026-12-12): b031-b039 merged (sc/0001 m03422-m04411, choices c025-c032: Chizuru's safe and
    Ken's forged will, the council's personal stuff, Mutter/SNS/message board/GuffawTube, the micro-nation). Web and
    game parody names in glossary.md §Decisions. All batches kept to one page per message.
  - Phase 6, session 4 (2026-12-12): b021-b030 merged (sc/0001 m02106-m03421, choices c017-c024: King's Game maid
    disguise, days-off profiles, android President, impressions, personality quizzes). New gag rulings in
    glossary.md §Decisions (Peeko/Pooko, Usamaro, "Cream", Minatsu's chuuni names).
  - Phase 6, session 3 (2026-12-12): b011-b020 merged (sc/0001 m00829-m02105, choices c008-c016: profiles,
    wedding dress and rehearsals, King's Game). 0001:c000 is Ken's "go along with it or not" branch choice (reused
    across scenes), reworded. New gag rulings in glossary.md §Decisions (Aka-nyan/Chizu-nyan, Mutter, DQ narrator).
    Pages: a few lines run to 2 pages (`batches.py check` reports them); fine under D4 until the backlog fix.
  - Phase 6, session 2 (2026-12-12): b005-b010 merged (sc/0001 m00112-m00828, choices c004-c007). Gags adapted
    are listed in glossary.md §Decisions from earlier batches.
  - Phase 6, session 1 (2026-12-12):
    - `tools/batches.py` (split/check/merge/fit/stats; check.py runs `check` on all shipped English). Batches
      b001-b220 split in work/tl (gitignored; b-numbers are stable while work/ survives; `split` refuses to
      overwrite). `docs/translator-brief.md`, `docs/synopsis.md`, `docs/style-reference.md` (DS voices + this
      game's pilot pairs), `glossary.md` (seeded from the DS glossary).
    - b001 (system strings, CG titles, save labels), b002-b003 (sc/0000 prologue, all 217 entries) merged.
    - `eboot.patch_strings`: card titles that outgrow 0x4FA spill into the save labels' area (never drawn; labels
      kept short). Test added. English CG titles need ~1,560 of the 1,562 pooled bytes: keep any title edit short.
    - In-game pilot shot work/qa/pilot/sc0_L0.png (warp `--script 0:0`): English reads fine. Build sha1 88bd332e.
- **Translation workflow (this harness):** Orca workers may not start subagents, so one agent translates batches
  in order itself: `batches.py check bNNN` -> `merge bNNN` -> commit. `batches.py stats` shows progress. All batches
  are merged (b220 was the last). Guard hook blocks `check ... | tail && commit`: run check
  and merge without pipes. Batches are read in parts (Read offset/limit ~45 lines: files
  over ~4 KB come back as a stub); ~10 batches fit one worker context. Per-batch review / story pass: review_agent.py (D8) once a chapter is done.
  - Phase 5, session 4 (2026-12-12; notes `docs/re/font.md` §Save labels and XMB title):
    - `eboot:save.NN` are never drawn: save/load slot labels are pictures in union 1222 (graphics.md). Proved with a
      marker `--qa` save from the card screen (new warp scene `card_save`) and read watchpoints (`bphit.py --read N`,
      `pspdbg.wbp(read=True)`). Row `save` (22 letters, the JP budget).
    - Row `sfo`: windowed PPSSPP window title shows PARAM.SFO TITLE (`tools/debug/winshot.ps1`).
    - `boxes.py` exits 0; `check.py` now runs `boxes_export.py` + `boxes.py` (width gate in the pre-commit hook).
    - `tools/markercheck.py`: on a marker build, no message/choice run equals an original JP run and every message
      number survives (24,479 runs, 0 problems). jp_left.py on built sc files is noise (pair font reuses JP glyph
      numbers). `tools/debug/ramfind.py`: find bytes / `jp:` text in RAM after a route.
    - `warp.py --all --iso build/seitokai2_en.iso` (marker build, bigger script buffer): 127/127 ok, no blank shot
      (work/qa/warp_marker). Marker build sha1 24693bed..., smoke ok.
    - Backlog with a 2-page message (`--qa 0001:m00000=FILL:200`): both pages are listed, the voice icon only on
      page 1, but page 2's entry repeats page 1's text (shot docs/screenshots/boxes/backlog_page2_repeats_page1.png):
      see Open bugs.
  - Phase 5, session 3 (2026-12-12; notes `docs/re/font.md` §Measured/§Open):
    - `eboot:card.NN` are the **CG album titles** (title bar, 44 letters; row `card`). Backlog shows marker pages.
    - OS dialog shot (row `utf8`, `px`): truncated SAVE.BIN (work/saves/bad_size) -> Continue -> MsgDialog.
    - `sfo:TITLE` goes into PARAM.SFO (`tools/sfo.py`, copy of the skill's; insert `self.sfo`, build.py).
    - `tools/boxes_export.py` -> work/boxes_text.tsv (en pre-wrapped like insert.py); `tools/boxes.py` copied.
    - Debug tools: `pspdbg.run_until_bp` drops stale cpu.stepping events (the "bogus hit"); `bphit.py --save DIR`
      (cold boot with a save, STATE "-"); `save.py shot --iso`; `tools/debug/cardpoke.py` (deck table dump/poke on
      the card screen; ids there were all 0 with no cards owned, so it did not show titles).
    - Marker build smoke ok (sha1 24693bed...), check.py 116 passed.
  - Phase 5, session 2 (2026-12-12; notes `docs/re/font.md` §Measured, `docs/boxes.tsv`, shots
    `docs/screenshots/boxes/`):
    - `build.py --qa ID=TEXT` (repeatable; TEXT `TORTURE` = all ASCII, `FILL:N` = N letters) overrides any string;
      `build.py --debug` adds QA-only EBOOT patches (`eboot.DEBUG`: card titles always shown).
    - Page breaks verified in-game; torture line OK; m/w/M/W hand-drawn (`enfont.PIXEL`); markers now fit one page.
    - Choice bar measured: 44 letters, one line (`insert.CHOICE_WIDTH`).
    - `eboot.patch_strings`: save labels + card titles repacked inside each table's string pool, pointers rewritten
      (pool: save 0x120 bytes, card 0x4FA; markers fill the card pool exactly); UTF-8 dialog strings in place.
      `insert.Inserter.system()` encodes them before lt.bin is built. Test `test_strings_identity_and_repack`.
    - scenes.tsv: in-story menu scenes wait 600 frames (START is ignored while a full page types, ~300 frames).
    - `tools/debug/bphit.py`: breakpoint probe from a state (first run gave a bogus hit; see font.md §Open).
  - Phase 5 so far (2026-12-12; notes `docs/re/font.md`, decision D10):
    - `tools/sclayout.py` re-lays out an sc file with new text (label table, message table, choice records moved;
      resealed); `tests/test_insert.py`: identity on all 32 files, growth keeps every non-text instruction.
    - `tools/insert.py` (JSON -> sc files + lt.bin; `en` else marker `<id> The quick brown fox...` with `--marker`,
      else JP), word wrap 44 x 3, pages joined by `FFFB FFF0 no spk FFFF` (unverified in-game).
    - `tools/enfont.py`: two-letter pair glyphs (PT Sans Narrow Bold, `fonts/`), allocated from glyph 0x200 by use.
      In-game check: alphabet + digits + punctuation all readable with LEFT=3.
    - `tools/eboot.py` (pyeboot: `pip install pyeboot`): decrypt from the ISO, patch (script buffer size; **sc sector
      table 0x12AF98**, which the game reads sc files by), re-sign; `tests/test_eboot.py`.
    - `build.py --marker` -> build/seitokai2_en.iso (+ build/sc/ for warp); smoke ok. `warp.py --iso build/...`
      now reads build/sc and maps `pc` scenes to the built file. `scvm.Script.end` now stops before the trailer.
  - Phase 4 (2026-12-12): `tools/extract.py` (+ codec and string finders `tools/sctext.py`, speakers
    `tbl/speakers.tsv`) -> `script/sc/NNNN.json` x32 + `script/system.json`: 24,595 entries = 24,056 messages,
    300 choice options (150 blocks, placed in story order at their FF5F, `after` = preceding message), 13 EBOOT
    save labels + 81 card titles (two FFFF-string pointer tables, newly found: phase 1 missed them), 21 EBOOT UTF-8
    dialog strings (`max` = in-place room), PARAM.SFO TITLE. Merge never clobbers `en` (`jp-changed` status;
    vanished translated ids need `--force`). Tests `tests/test_extract.py`: codec roundtrip over all 65,536 words,
    per sc file the JSON's jp re-encoded over every run gives the identical file, coverage (no glyph word outside
    a run), EBOOT roundtrip and table contiguity, merge. Notes: `docs/re/text.md`. Gap the tests can't see:
    kanji-only or code-built strings elsewhere in the EBOOT (the marker build shows them).
  - Phase 3 (2026-12-12): `tools/build.py` (checks `rom.sha1`, rebuilds changed CPKs, swaps files into a copy of
    the ISO -> build/seitokai2_en.iso; `collect_edits()` is the hook for insertion). `--identity` rebuilds sc.cpk
    and union.cpk with no edits and puts them back: byte-identical to the dump (sha1 9ad4fbe5...), smoke ok.
    `tools/cpk.py` (repo copy of the skill's, + ITOC-only rebuild: regenerates the masked ITOC, moves a file
    between DataL/DataH when it crosses 64 KB) and `tools/iso9660.py` (copy). Tests `tests/test_build.py`: sc
    identity, growth (file moves to DataH, other files intact, stable re-rebuild), ISO append; slow: union and
    ISO identity.
  - Phase 2 (2026-12-12): `tools/debug/warp.py` (+ `pspdbg.py` debugger helpers, `scdis.py` sc disassembler,
    `scenes.tsv`). Cold boot -> any sc file:label by hijacking New Game's set-script call (EBOOT 0x1C40C) and
    poking the VM pc; 107 auto story sections (every route body and ending branch, all 32 files) + title, menus,
    options, extras (CG, sound, card deck), install, system menu, backlog, save, card screen, end mark, and
    `ending` (ed.pmf staff credits: VM op FFEC 0001 at sc/0005 0x4D6FA; `--shot-every 120` shoots the roll).
    `warp.py --all` regenerates every shot (work/qa/warp) and state (work/states/<scene>.ppst): 126/126 ok
    (2026-12-12; save_after_route re-run after a check fix). Story shots
    reviewed by the review agent (sheets in work/qa/warp_sheets): the 25 card events sc07-31 all open on the same
    line by design; two black sc02 shots fixed by a longer default wait (600 frames). Runtime map and game flow:
    `docs/re/script.md` §Runtime addresses.
  - Save editor `tools/debug/save.py` (+ `save_layout.tsv`, `tests/test_save.py`): plain saves through
    `--appendconfig` EncryptSave=False; checksums mapped (EBOOT 0x3F9E4) and fixed on every edit; resume file
    (+0x112), message id (+0x04) and play time (+0x08) edited and load-tested (`save.py test` asserts the VM lands
    on the saved file and message). `save.py stress` -> work/saves/stress_full (100 slots, 99:59) and
    stress_zero_time, both load. Notes: `docs/re/script.md` §Saves.
  - Step 0: tools, pre-commit hook (`core.hooksPath tools/hooks`, runs `tools/check.py`), guard hook from the
    plugin, `rom.sha1`, AGENTS.md, decisions D1-D9. Emulator: PPSSPPHeadless qa-3 (shared install); routes
    `tools/routes/boot.txt` (to title menu), `tools/routes/newgame.txt` (title -> New Game -> first lines).
  - Phase 1 recon (`docs/re/README.md` index):
    - Script VM fully walked (`tools/scvm.py`; every sc file walks to its end, all 24,056 messages, labels and
      choice records land on instructions; `tests/test_recon.py`). Jumps are label indices, never offsets.
      Messages `FFF0 id spk FFFF text (FFFE text)* FFFB|FFFD`; choices are `text FFFF 0000 label` blocks.
    - Every sc/union file ends in a 16-byte checksum the game checks (`tools/datasum.py`; verified by a
      corrupt-and-boot test). Reseal every edited file.
    - Script buffer is a fixed 0x120000 alloc (EBOOT 0x1B3B8); sc/0001 has 12 KB headroom. Must raise it (or
      split files) before English goes in: decide in phase 5. Free space notes in `docs/re/README.md`.
    - Text table `tbl/jp.tbl` (`tools/make_tbl.py`): JIS order to 0x0D7F, hand-mapped tail 0x0D80-0x0DF5
      (`tbl/font_tail.tsv`).
    - Graphics survey `docs/re/graphics.md`: union.cpk images decoded (`tools/unionimg.py`), pr.bin resources
      (`tools/primg.py`), movies (ED credits burned in). Biggest jobs: 77 cards (pr 20-96), nameplates (pr 13),
      system-text atlas (pr 0), menu atlases (union 1219-1231), ED credits.
  - RE helpers in `tools/re/` (VM handler summaries, PPSSPP breakpoint example `bp_tail.py`).
- **Published:** GitHub release v1.0 (2026-12-16, tag on 39b7ba4, build 139e2e57; zip + xdelta from release/),
  created by the agent on the owner's request. The repo stays PRIVATE (D16): only collaborators see the release.
- **Next:** players' bug reports (GitHub issues, AGENTS.md). Before any later release:
  1. Hardware: ed.pmf / op.pmf re-encodes (and now padding packets with non-0xFF bodies, D14) are verified in
     PPSSPP only; a real-PSP check is welcome if anyone has one.
  2. A new version: `release.py --version 1.x` (`--force` only to redo an unpublished one).
  3. **Re-tour after every build change:** `python -X utf8 tools/debug/retour.py` re-shoots every visual-QA
     manifest's source frames (raw copies in work/qa/<manifest>/src or its sheets) and diffs them; for SAME tours
     `touch` the manifest's sheets and `qa_gate.py init MANIFEST SHEETS --build build/seitokai2_en.iso` (keeps the
     verdicts), for CHANGED ones rebuild the sheets from the tour output and re-review (review_agent.py claude <
     work/qa/<m>/prompt.md). Text changes also cost the chapter its story verdict: rerun `tools/story.py` +
     `qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"`, then `story_review.py
     run --fixed CH` and `parse --fixed CH` (work/ is gitignored: if work/qa/story is gone, rerun the whole pass),
     and textcover (`textsweep.py strings`, `sc all --jobs 3`, `album`, `dialogs`) for the changed files.
  Messages must stay one page (D11, lint). Card-title Minors not applied for EBOOT pool room
  (card.20/24/30/35/43/45/54/58 kept short; work/qa/system/report.md). Finding where an image shows: rare ops in a
  scdis listing (FF0D = 1229, FF0B/FF0A = 1230), EBOOT tables (resource range table 0x13E8B0), the sceIoLseek
  trace (graphics.md), or the engine screen that owns it.
- **Translation notes (phase 6, done):** glossary from the DS game
  `../seitokai-no-ichizon-ds-suru-seitokai-en`. Box budgets in `docs/boxes.tsv`: msg 44 letters x 3 lines a page
  (insert.py wraps and pages; keep messages to one page where the meaning allows, see the backlog bug), choice 44,
  card (CG titles) 44 within the pool (0x4FA bytes for 81 titles), save 22 (never shown), utf8/sfo byte max. Font
  polish later (VWF in 0x4E9A0/0x30A0C is the upgrade path).
- **Open questions (non-blocking):** pr.bin palette assignment: found for pr 13 (pr 97), others open; MAP sprites
  with extra layers don't compose yet (character art only); logo (union 1219 / op.pmf) has no official English
  version: decide in phase 8 under D5. SYSTEM.BIN
  unlock flags: CG album mapped (0x00 bitfield, session 44; 5 of 85 still locked with all bits set); card deck
  full list not mapped yet: only +0x11C2 changed after a route
  clear (sound-mode tracks are mapped: 0x1400; candidates seen in an sc3 save: 0x80 = 8, 0x74A = 0x0C, 0x121B = 2). ed.pmf re-encode: verified in PPSSPP only; real-PSP playback of an x264 stream (x264's version SEI dropped,
  AUD / HRD / pic-timing SEI as the original) is untested (no hardware here).
- **Open bugs:**
  - (closed, session 28) Pair-font marks: glyph rows are read skewed by 2 bytes (docs/re/font.md §Renderer).
  - (closed) Pair budget: 1,692 of 3,116 for the full script. Backlog page-1 repeat: closed by D11 (one page each).
- **Waiting on the user:** nothing blocking. Note: the `claude` CLI sign-in used by review_agent.py expires
  between 2026-12-14 and 2026-12-17; run `claude auth login` (or `claude setup-token`) before then.
