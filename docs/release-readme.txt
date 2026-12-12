Seitokai no Ichizon Lv. 2 Portable - English translation v{VERSION}
=================================================================

Unofficial English fan translation of Seitokai no Ichizon Lv. 2 Portable (PSP, Kadokawa Games, 2013).
This zip holds only a patch. No game data is included: you need your own dump of the Japanese UMD.
Do not share patched ISOs.

How to patch
------------
1. Get the Japanese ISO (Redump: "Seitokai no Ichizon Lv. 2 Portable (Japan)", NPJH-50766). It must match:
     {BASE}
   A CSO or a modified ISO will not work: decompress a CSO back to ISO first and check the SHA-1.
2. Apply the .xdelta file with an xdelta3 patcher: Delta Patcher (https://github.com/marco-calautti/DeltaPatcher),
   xdelta UI, or on the command line:
     xdelta3 -d -s "Seitokai no Ichizon Lv. 2 Portable (Japan).iso" <patch>.xdelta seitokai2_en.iso
3. The patched ISO should be:
     {PATCHED}

Play it in PPSSPP (tested in PPSSPP 2.0 on Windows) or on a PSP / PS Vita with custom firmware.
Start from a cold boot of the patched ISO, not from a savestate made with the Japanese version: savestates carry the
old game code and text.

What is translated
------------------
- Every story scene, route, card event and ending: English.
- Menus, options, save and load, backlog, CG album, sound mode, the card deck and card effects, system dialogs:
  English.
- Graphics with text: menu art, chapter and route cards, event banners and captions, the cards, minigame screens,
  the opening movie's quote and the staff credits movie: redrawn in English.
- Left in Japanese: the voice acting, and the title logo (it has no official English version).
- Names follow the official spellings where the game's own art gives them, with honorifics kept, and match the
  English translation of the DS game (Seitokai no Ichizon DS: Suru Seitokai).

Changes
-------
v1.0  First release.

Known issues
------------
- Tested in PPSSPP only. The re-encoded staff credits movie has not been tried on real PSP hardware.
- The opening movie keeps a few Japanese details that fly past in about a second (a spinning card at 0:34,
  a banner edge at 0:30).
- Staff name readings in the credits are best-guess romanizations where no official one was found.
- Report bugs at https://github.com/mtlgames/seitokai-no-ichizon-lv-2-portable-en/issues (a savestate helps).

Credits
-------
Translation, hacking and tools: minhnhattonthat, with extensive AI assistance (Claude by Anthropic).
Corrections are very welcome.
Seitokai no Ichizon Lv. 2 Portable is (c) Kadokawa Games; Seitokai no Ichizon (c) Sekina Aoi / Fujimi Shobo.
This project is not affiliated with them.
