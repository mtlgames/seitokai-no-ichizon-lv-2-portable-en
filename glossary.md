# Glossary - Seitokai no Ichizon Lv. 2 Portable

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
`tools/batches.py check` enforces the tables: when a JP term is in a line, one of its EN forms (separated by `/`) must
be in the English (case ignored); spellings in the Avoid column fail. Terms match whole kanji/kana runs only.
Seeded from the DS prequel's glossary (`../seitokai-no-ichizon-ds-suru-seitokai-en/glossary.md`, D9): keep its
spellings when a term from that game comes up here.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (Kurimu-senpai, Magiru-sensei, Chizuru-san). Name order: Western (Ken Sugisaki) (D1).
- Romanisation source: official English names (the game's art, the Sentai anime "The Student Council's
  Discretion"), else the DS prequel patch, else Hepburn without macrons (D2).
- Credits: English (D3).
- Register / flavour: light JP flavour (senpai, sensei, -san, -kun, -chan stay; bento stays). Casual, quick, modern
  English comedy; meta jokes about games, anime, light novels and the fourth wall stay meta.
- Sound effects and laughs: romanised-English interjections ("Hehe", "Ufufu" for Chizuru's フフッ, "Ugh", "Whoa").
- Abbreviations: full names and terms everywhere; long lines go to a second page, never abbreviated (D4, D10).

## Style rules
- Punctuation map: 「」 -> "...", 『』 -> "...", ……/・・・ -> `...`, ――(the doubled dash) -> `--`, ！？ -> `!?`,
  ～ (stretched vowel) -> repeat the letter or `~`. ASCII only (the pair font also has … — ’ “ ” ‘, but write ASCII).
- Thoughts: the JP marks Ken's inner voice with （ ）. English: keep the parentheses `( ... )`.
- Layout: write one paragraph per message; `tools/insert.py` wraps at 44 letters x 3 lines a page. Keep a message to
  one page (132 letters) wherever the meaning allows (`tools/batches.py fit "text"`); a second page is allowed (D4)
  but the backlog shows page 1 twice for now. `[n]` only where a break must fall (lists, poems).
- Voices: see `docs/style-reference.md`.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 杉崎鍵 | Ken Sugisaki / Ken / Sugisaki | | the player character, vice president (2nd year); self-declared harem king | Kei |
| 杉崎 | Sugisaki | | what Kurimu, Magiru, Lilicia call him; Mafuyu: "Sugisaki-senpai" / "Senpai" | |
| キー君 | Key-kun | | Chizuru's pet name for Ken (鍵 = key) | |
| 桜野くりむ | Kurimu Sakurano / Kurimu / Sakurano | | student council president (3rd year), tiny and childish, quotes "something she read in a book" | Sakuragi |
| くりむ | Kurimu | | | |
| アカちゃん | Aka-chan | | Chizuru's pet name for Kurimu | |
| 紅葉知弦 | Chizuru Akaba / Chizuru / Akaba | | secretary (3rd year), cool, sadistic, teases | Momiji |
| 知弦 | Chizuru | | Ken calls her 知弦さん "Chizuru-san" | |
| 椎名深夏 | Minatsu Shiina / Minatsu | | vice president (2nd year, Ken's class), tomboy, shonen-manga talk | |
| 深夏 | Minatsu | | | |
| 椎名真冬 | Mafuyu Shiina / Mafuyu | | treasurer (1st year), Minatsu's little sister, gamer, BL fan, says "Mafuyu" for "I"; お姉ちゃん = "Big Sis" | Onee-chan |
| 真冬 | Mafuyu | | | |
| 椎名 | Shiina | | | |
| 真儀瑠紗鳥 | Satori Magiru / Magiru | | the council's adviser, a teacher; blunt, lazy, bossy | |
| 真儀瑠 | Magiru | | | |
| 藤堂リリシア | Lilicia Todo / Lilicia | | head of the newspaper club, haughty ojou-sama | Lilycia / Lilisia |
| リリシア | Lilicia | | | Lilycia / Lilisia |
| エリス | Elise | | Lilicia's little sister | Eris |
| 中目黒善樹 | Zenki Nakameguro / Zenki / Nakameguro | | Ken's classmate, a pretty boy | |
| 中目黒 | Nakameguro | | | |
| 善樹 | Zenki | | | |
| 宇宙巡 | Meguru Uchu / Meguru | | idol, Ken's classmate | Uchuu |
| 宇宙守 | Mamoru Uchu / Mamoru | | Meguru's twin | Uchuu |
| 林檎 | Ringo | | Ken's little sister | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 碧陽学園 | Hekiyou Academy | | the school | Hekiyo |
| 生徒会室 | student council room / council room | | | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 生徒会の一存 | The Student Council's Discretion / Seitokai no Ichizon | | the series title (meta jokes); "Seitokai no Ichizon" only in the PSP system dialogs' 35-byte title slots | |
| 生徒会 | council | | "student council" / "the council" | |
| 生徒会長 | president | | | |
| 会長 | President / Prez | | how Ken and the others address Kurimu; Minatsu's 会長さん = "Prez" | |
| 副会長 | vice president | | | |
| 書記 | secretary / minutes | | 書記をお願い (do the note-taking) = "take the minutes" | |
| 会計 | treasurer | | | |
| 顧問 | adviser | | | |
| 議事録 | minutes | | the council's meeting minutes | |
| 議題 | topic / agenda | | | |
| ハーレム | harem | | | |
| ハーレム王 | Harem King | | | |
| 新聞部 | newspaper club | | | |
| ストーリーミッション | Story Mission | | the RPG route's online game | |
| バーストタイム | Burst Time | | | |
| ビーストテイマー | Beast Tamer | | | |
| ジョブレス | Jobless | | Chizuru's "class" pun on 無職 | |
| 蕩れ | tore | | Ken's buzzword, "beyond moe" | |
| 萌え | moe | | | |
| ツンデレ | tsundere | | | |
| エロゲ | eroge | | | |
| ネトゲ | online game / MMO | | | |
| ラノベ | light novel | | | |
| 腐女子 | fujoshi | | | |
| 中二病 | chuunibyou | | | |
| ギャルゲ | dating sim / galge | | | |
| 最終兵器 | Ultimate Weapon | | Minatsu's nickname | |
| 鍵盤連合 | Keyboard Alliance | | Ken's old gang | |

## Recurring terms from the batches (lint-enforced)
Rulings first made in §Decisions below, for terms that come back. The prose keeps the why and the one-off gags.
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 王様ゲーム | King's Game | | | King Game |
| 廃人 | game addict / internet addict / addict / vegetable | | Mafuyu's online-game habit; "vegetable" only for a person broken by torture (0001:m06531) | |
| カップリング | shipping / ship / pairing / coupling | | | |
| 土下座 | dogeza | | | |
| 裏世界 | Underworld | | the RPG route | |
| 運営 | operators / running / operating | | the game's operators; 運営する = run (an SNS) | |
| 薄い本 | doujinshi / thin book / thinner book | | | |
| 黒歴史 | dark histor / dark past | | dark history / dark histories | |
| 白歴史 | bright | | | |
| 魔法使い予備軍 | wizard in training | | the running virgin-wizard gag | wizard in the making |
| 男の娘 | otokonoko | | | |
| 隕石 | meteor | | "meteorite" in the finale | |
| 閃閃風神 | Flashing Wind God | | | |
| 褐色 | tan / dark skin | | | |
| 眼鏡っ娘 | glasses | | glasses girl | |
| 助っ人 | ringer / help out / helped out | | Minatsu's club work | |
| 官能 | erotic | | erotica / erotic novel | |
| オマージュ | homage / original | | | |
| チラリズム | peek | | the art of the 'peek' | |
| リア充 | charmed / couples / lucky bastard / lucky-bastard / fun and romance | | "Ken Sugisaki's Charmed Life!" | |
| ロリ巨乳 | loli | | | |
| 株 | stock | | the stock-trading game | |
| カンスト | max | | | |
| アカにゃん | Aka-nyan | | | |
| ツブヤイター | Mutter | | Twitter parody | |
| パー子 | Pooko | | | |
| 死拘束地獄魔咆 | Death-Bind Inferno Roar | | | |
| 最強の盾 | Ultimate Shield | | | |
| 最強の眼 | Ultimate Eye | | | |
| ゲラゲラ動画 / ゲラ動 | GuffawTube | | | |
| ニクシィ | Nixi | | | |
| フェーズブック | Phasebook | | | |
| 狐面の暗音 | Fox-Mask Anne | | | |
| 碧陽国 | Hekiyou Kingdom | | | |
| 牢名主 | cell boss | | | |
| 自宅警備員 | home security guard | | | |
| 中二将軍 | chuuni general | | | |
| 奴隷崎 | Slavezaki | | | |
| キー公 | Keychiko | | | |
| アバター議事録 | Avatar Minutes | | | |
| 恐怖の大魔王 / 恐怖の大王 | King of Terror | | | |
| クソゲー | crap game | | | |
| ビキニアーマー | bikini armor | | | |
| お使いクエスト | errand quest | | | |
| 妖精の竪琴 | Fairy Harp | | | |
| 金の針 | Gold Needle | | | |
| パンストタイム | Bust Time | | | |
| 上位職 | advanced class | | | |
| 就活クエスト | job-hunting quest | | | |
| 職業斡旋所 | job center | | | |
| 反転のキューブ | Reversal Cube | | | |
| アイスソード | Ice Sword | | | |
| ヘタレ | wimp | | | |
| 垢ＢＡＮ | acc-BAN | | | |
| 団結の証 | Proof of Unity | | | |
| ドラゴン美少女 | Dragon Pretty Girl | | | |
| 本アカ | main account | | | |
| ＳＡＮ値 | SAN | | | |
| 邪神 | Evil God | | | |
| サル崎 | Monkeysaki | | | |
| 犯罪係数 | Crime Coefficient | | | |
| 死亡フラグ | death flag | | | |
| テストサーバー | test server | | | |
| ニートゴブリン | NEET Goblin | | | |
| 通販カタログ | Mail-Order Catalog | | | |
| デスペナ | death penalty | | | |
| モブキャラ | background character | | | |
| ホニャララ部 | Such-and-Such Club | | | |
| 英霊 | Heroic Spirit | | | |
| 会報 | newsletter | | | |
| ピュア紳士 | pure gentleman | | | |
| 影武者 | body double | | | |
| こっくりさん | Kokkuri-san | | | |
| 合宿 | training camp | | | |
| 宝本 | treasure book | | | |
| 公安 | Public Security | | | |
| アサシン教団 | Assassin Order | | | |
| 情報生命体 | information life-form | | | |
| 萌え兵器 | moe weapon | | | |
| ゲロイン | barf-heroine | | | |
| 美少女探偵 | beautiful girl detective | | | |
| トイズ | Toys | | | |
| 夢魔 | incubus | | | |
| ご主人様 | Master | | | |
| 仕様です | working as intended | | | It's a feature |

## Collectible cards (pr 21-95, script/gfx/cards.tsv)

Tags: 配置 [Deploy], 防御 [Defense], 攻撃 [Attack], 戦闘 [Battle], 交戦 [Engage], 自動 [Auto], エンド [End], ドロー
[Draw]; 手札N / 手札X / 手札全て = Hand N / Hand X / Hand All ("[Deploy: Hand 1]", alone "[Hand 2]"). 攻撃力 ATK,
防御力 DEF; G属性 / N属性 / E属性 = G / N / E cards (labels GOOD / NEUTRAL / EVIL); 手札 hand; 山札 deck; 捨て山
discard pile; 場 field; 交戦エリア battle area; 撃破 destroy(ed); 行動不能 can't act; ドローフェイズ Draw Phase,
バトルフェイズ Battle Phase; レア度 rarity, R3以上 "R3 or higher"; card names in effects in quotes ("Kurimu Sakurano");
生徒会役員 = Council Members.

Card combos (union 1231 banner, script/gfx/combo_banner.tsv): the titles are the CG album / pr 15 names; the
reading line under each is its Hepburn romaji (D12). 杉崎EYE 発動 (union 1230) = SUGISAKI EYE / ENGAGED!; 理性 =
reason, 本能 = instinct (split over the flanks: REA . SON, INST . INCT).

## Decisions from earlier batches
- (added as batches merge)
- 廃人 (Mafuyu's online-game habit) = "game addict" / "internet addict"; ホモォ = "Homooo."; カップリング = "shipping".
- 気を練る = "focus my ki"; Minatsu's umbrella special move = "STRAAAASH!!" (b007).
- sc/0001 四字熟語 gag (Chizuru's profile): "fair and lovely / Cool and collected / Prim and proper / Surf and turf",
  Kurimu explains it as "this and that" phrases (b009); keep if the gag returns.
- 0001:c000 乗る/乗らない = "Go along with it" / "Don't go along with it"; Ken's lead-in thought matches ("go along with
  it or not") (b014-b015). The countdown choice art (union 1229, script/gfx/ride.tsv): rings "I'M IN" / "I'M OUT",
  result "I'M IN!" / "NO WAY, I'M OUT" (one word per kanji sprite).
- King's Game: アカにゃん = "Aka-nyan", ちづにゃん = "Chizu-nyan", にゃんにゃん = "nyan-nyan", すぎしゃき = "Shugishaki"
  (b018). ツブヤイター (Twitter parody) = "Mutter" (b017). Wedding priest おまえ/あなた = "Honey"/"darling" (b014).
- RPG-narrator lines (＊...＊ in hiragana) = one line starting "* ", Dragon Quest English style (b016-b017).
- Ken's maid disguise 杉宮ピー子 = "Peeko Sugimiya" ("Pee-chan"); Minatsu's パー子 = "Pooko" ("they're both bathroom
  words") (b021). うさまろ (Kurimu's bunny marshmallows, in a bag) = "Usamaro" (b028).
- Kurimu as 苦離無 (impression gag) = she thought her name was spelled "Cream" -> "smooth, sweet, and whipped" /
  "leaves you pretty whipped" (b029). Minatsu's chuuni attack 死拘束地獄魔咆 = "Death-Bind Inferno Roar", 死魂魔犬 =
  "Death-Soul Hellhound"; her sniper alias イレイザーキャット = "Eraser Cat" (b029-b030).
- 最強の盾/最強の眼 = "Ultimate Shield"/"Ultimate Eye"; Kurimu's android gear: ロケットパンチ "Rocket Punch",
  加速装置 "accelerator" (b022, b027). Mafuyu imitating Chizuru keeps her polite tail as ", desu" (b029).
- Ken's forged will (b031-b032): ポートアイランド連続殺人事件 = "The Port Island Serial Murder Case", culprit ヤスシ =
  "Yasushi"; ホネ筋マン = "Bonemuscle Man"; テラワロス = "L-O-L-Z"; chapters "The Room, the Shirt, and Yasushi",
  "101 Yasushis". Ken's eroge (b034): 萌え萌え大作戦 "Moe-Moe Grand Operation", "Doki-Doki Panty Operation: The
  Sniff-Sniff Lick-Lick Nom-Nom Story". Mutter posts ツイート = "mutters" (verb "mutter").
- Web parodies (b035-b036): ゲラゲラ動画/ゲラ動 = "GuffawTube", ニクシィ = "Nixi", ムリー = "Muree", フェーズブック =
  "Phasebook", えすえぬけー (SNK gag) = "S-N-K" / "100 Mega Shock"; くりちゃん (innuendo) = "Cream Pie" (ties to
  "Cream"); プチプチアイドル・マイスター = "Petit-Petit Idol Meister", 狐面の暗音 = "Fox-Mask Anne".
- Micro-nation (b039): バカチン市国 = "Dumbatican City"; 八十禁 = "Rated 80+" (vs 18+); 王妃 = "queen", 第二王妃 =
  "second queen"; Mafuyu's いいとも gag = Ken asks "Can I get a 'You bet!'?".
- Hekiyou Kingdom arc (b040-b044): 碧陽国 = "Hekiyou Kingdom"; 牢名主 = "cell boss"; 自宅警備員 = "home security guard";
  中二将軍 = "chuuni general", 劫火の超銀河神将軍 = "Hellfire Super-Galactic Divine General"; エンシェント・ケン・スギサキ =
  "Ancient Ken Sugisaki"; 聖王の鎧 = "Holy King's Armor"; くりむ神様 = "Kurimu the God"; 奴隷崎 = "Slavezaki"; Chizuru's
  dog name キー公 = "Keychiko" (Hachiko); ☆ = "*twinkle*" (as b031). Parties: 美少女党 "Pretty Girl Party", 自由恋愛党
  "Free Love Party", 少年バトル党 "Shonen Battle Party", 甘党 "Sweet Tooth Party", ＦＸ党 "Forex Party".
- Minutes makeover arc (b046-b048): アバター議事録 = "Avatar Minutes"; パク……オマージュ = "rip-o... homage"; the
  Moshidora parody title = "What If the Student Council Members Became Managers of the Baseball Team"; 官能 =
  "erotica"; チラリズム = "the art of the 'peek'"; 八十禁版 = "Rated 80+ edition" (as b039), 戦前 option = "Prewar
  Style" (text shown reversed); 赤ちゃん言葉 = baby talk ("wate", "widdle"), Aka-chan = the baby pun.
- Games debate (b049-b053): ペロ/ｐｒ = "lick", ペロリスト = "lick-terrorism"; ルイズ copypasta = "fluff fluff / sniff
  sniff / inhale, exhale"; 閃閃風神 = "Flashing Wind God" (DS glossary); 恐怖の大魔王 = "King of Terror"; クソゲー =
  "crap game", 神ゲー = "god-tier game"; ハメ技 = "infinite combo"; BL titles "Dance on Top of Me", "If There's a
  Hole, I'll Fill It", "Male Etude". Ken's dating-sim fantasy (b050-b051): Mafuyu = stepsister, お義兄ちゃん "big
  brother"; Chizuru = homeroom teacher "Chizuru-sensei".
- King of Terror / dirty-words quiz (b055-b058): Kurimu's hypnotised quiz answers adapted to English double
  entendres (Uranus, sextant, great tit, moist, woodpecker, erection); her robot voice = ALL CAPS; ┌（┌ ＾○＾）┐ホモォ
  = "/(/ ^o^)\ Homooo...", upside-down = "\(\ .A. )/ Bridge Homooo..."; ブタさん piggy bank = "Mister Piggy".
- sc/0002 MMO arc (b059-): 魔女っ子に萌えたら俺の負け！オンライン = "Magical-girl Moe Means I Lose! Online" (MMO for
  short); 職業 = "class"; ＳＤ = "SD" (chibi). Classes: 勇者 "Hero", 魔王 "Demon Lord", 遊び人 "Goof-Off" (DQ),
  賢者 "Sage", 魔法使い "Wizard" (the 30-year-old-virgin joke), 僧侶 "priest", 戦士 "warrior", ジョブレス/無職
  "Jobless"/"unemployed". Goof-Off skills くすぐり "Tickle", 寒いギャグ "Lame Joke"; 悟りの書 "Book of
  Enlightenment". Doraemon items: 四次元ポケット "4D pocket", どこでしょドア "Wherever Door", トベコプター
  "Fly-Copter". Kurimu's デイトレーダー mix-up トラ = "Trader Tiger". Currency "500G".
- MMO arc, cont. (b065-b073): オーダーメイド/織田のメイド = "made to order"/"Maid to Oda?" (-> Mori Ranmaru, page boy);
  説教部屋 = "the Lecture Room"; 野球拳 = "strip rock-paper-scissors" ("Out! Safe! Rock, paper, scissors!");
  ネカマ = "net okama" (a guy playing a girl online); ビキニアーマー = "bikini armor"; 重甲拳士くりむ = "Kurimu, the
  Heavy-Armor Fist Fighter"; お使いクエスト = "errand quest"; 子龍 = "baby dragon"; ＭＰＫ = "MPK" (Monster Player
  Killing); ＧＭ = "GM"; 妖精の竪琴 = "Fairy Harp"; Ken's DQ-ish list: "Sun Staff, Rain Cloud Pot, Hero's Crest,
  Rainbow Shard"; Kurimu's flipped 百聞は一見にしかず = "a word is worth a thousand pictures" (choice c008.0 "It's
  backwards! Backwards!"); カチカチ = "click click"; オナ…オナラ = "your b... your butt... farting".
- MMO arc, cont. (b074-b083): ぺったんこ = "flat as a board"; 貧乳はステータス = "a flat chest is a status symbol";
  （棒） = "(monotone)"; 金の針 = "Gold Needle"; ポロリン落とし = "Wardrobe-Malfunction Drop"; 邪王凍殺白龍波 = "Wicked King
  Frost-Slaying White Dragon Wave"; 怪獣ランドの王子様 = "the Prince of Monster Land" (Kaibutsu-kun: "zamasu", "gansu",
  "Fungaaa"); マッスル/シャインスパーク = "Muscle Spark"/"Shine Spark"; 僕と契約して = "Make a contract with me";
  辻回復 = "drive-by heal"; ケモナー = "furries"; ゲラ動 = "GuffawTube" (as b035); BOSS-coffee boss; パンストタイム =
  "Bust Time" (vs Burst Time); カンスト = "max out"; 転職 = "changing jobs", 上位職 = "advanced class"; 就活クエスト =
  "job-hunting quest", 職業斡旋所 = "job center"; 反転のキューブ = "Reversal Cube"; emotes 【喜ぶ】 "[Happy]",
  【スリスリ】 "[Snuggle]", 【服従する】 "[Submit]"; ざわ…ざわ… = "zawa... zawa..."; インフラ/インフレ = "infrastructure"/
  "inflation" ("Infra, infla, what's the difference!"); 白湯 = "white water" (Kurimu thinks it's sweet and milky);
  アイスソード = "Ice Sword" ("I'll kill him and take it"); 腐った杖 = "Rotten Staff", 棘の鞭 = "Thorn Whip"; ♪ = "~".
- MMO arc, cont. (b084-b091): ＰＫ = "PK" / "player killing" (Kurimu hears penalty kick: Captain Tsubasa's
  Morisaki-kun, Hyuga-kun, Wakashimazu, Wakabayashi-kun kept); ヘタレ = "wimp", ３大ヘタレ主人公 = "Big Three Wimpy
  Protagonists"; 株 = "stocks" (Kurimu: "Stock?" -> soup-stock gag); 巻き戻し = "rollback"; 買い占め = "corner the
  market"; ロデオマシン = "rodeo machine"; 弁慶の刀狩り = "Benkei's sword hunt"; 追いはぎ/おはぎ = "highway robbery"/
  "highway raspberry"; typed moves: まどうけん "M-A-D-O-K-E-N", ちちゆらし "B-O-O-B-J-I-G-G-L-E", わきくすぐり
  "T-I-C-K-L-E-A-R-M-P-I-T-S", ぜんはかい "F-U-L-L-B-R-E-A-K", じゅうまんボルト "T-H-U-N-D-E-R-B-O-L-T",
  エターナルフォースブリザード "Eternal Force Blizzard"; 垢ＢＡＮ = "acc-BAN" ("Akaba"/"acc-ban"); 爆乳ハイパーバトル =
  "Busty Hyper Battle"; 土下座 = "dogeza" (Jumping/Sliding/Back-Rolling Dogeza, c016); 団結の証 = "Proof of Unity";
  ドラゴン美少女 = "Dragon Pretty Girl"; skills 下手なダンス "Bad Dancing", 剣の舞 "Sword Dance", 魔法の歌 "Magic
  Song", 祈る "Pray", 応援 "Cheer", ど根性 "Endure"; 本アカ = "main account"; 車破壊 = "Car Smash".
- MMO arc, cont. (b092-b100): もうひと狩りいこうぜ = "Let's go for one more hunt!" (c017.2); 四天王の面汚し = "the
  weakest of the Dragon Four Heavenly Kings", １３使徒 "13 Apostles", １０８式 "108 Forms"; 杉崎が鍵 = "Sugisaki is the
  KEY!"; 裏世界 = "the Underworld" (Ken: "'Under'... a naughty, pink world of underwear"); casino world: カウカウファイナンス
  = "Cow Cow Finance", 倍プッシュ = "double or nothing", 金は命より重い = "Money is heavier than life!"; Cthulhu world: ＳＡＮ値
  = "SAN" ("sanity points"), 邪神 = "Evil God", 這い寄る混沌 = "the Crawling Chaos"; Warring States world: 戦国時代 =
  "Warring States period", 歴女 = "rekijo, a history girl", "Let's paaarty!!", サル崎 = "Monkeysaki" (サル = "Monkey"),
  人間五十年 = "Fifty years of man's life~ set against the world below~ are but a dream and an illusion~"; Psycho-Pass
  world: 犯罪係数 = "Crime Coefficient" (Kurimu's "Sex Crime Coefficient"), 潜在犯 = "latent criminal"; FPS world:
  "Medic!", 死亡フラグ = "death flag"; アッーー = "AHHHHHHHHHHH--!!"; デバッガー = "debugger", 運営 = "the operators",
  テストサーバー = "test server", 買い逃した嫁 = "the wife I missed buying".
- MMO arc, end (b101-b109): character shuffle: Minatsu-as-Kurimu's ってばよ = "believe it!" (Naruto); 五七五縛り =
  "only talk in five-seven-five" (Ken's haiku keep 5-7-5 English syllables), 字余り = "Extra syllables!";
  ニートゴブリン = "NEET Goblin", 通販カタログ = "Mail-Order Catalog"; 薄い本 = "doujinshi"; しゅせんど (Kurimu's 守銭奴) =
  "money-grubbler"; party names 僕のエクスカリバー "My Excalibur", 好色☆草食男子 "Lusty *twinkle* Herbivore Boys", 淫らな過激
  ＢＯＹＳ "Naughty Extreme BOYS", 桜野くりむとその他４名 "Kurimu Sakurano and 4 Others", 血盟戦士団 "Blood Pact Warriors",
  知弦と従順な下僕達 "Chizuru and Her Obedient Servants", 生徒会の愉快な仲間達 "The Council's Merry Band"; 仕様です =
  "it's working as intended"; デスペナ = "death penalty"; ＮＩＮＪＡ装備 = "NINJA gear"; エロ崎 = "Pervzaki"; ラグ/らくだ
  = "lag"/"leg"; Brontes memes 確定的に明らか "that is a decisive fact", 怒りが有頂天 "anger has reached the pinnacle of
  bliss"; 阿修羅をも凌駕 / 道理を無理で = "surpasses even the Asura" / "kick reason aside with sheer will"; 攻め/受け =
  "seme"/"uke"; モブキャラ = "background character".
- sc/0003 "winning the school's trust" (b110-b119): 黒歴史/白歴史 = "dark history"/"bright history"; 魔法使い (30+
  virgin) = "wizard", 魔法使い予備軍 = "wizard in training"; ホニャララ部 = "Such-and-Such Club"; 学債 = "school bonds";
  百年の孤独 = "One Hundred Years of Solitude", 遺失した百年 = "the Lost Hundred Years"; 英霊 = "Heroic Spirit" (Crimson
  = Kurimu, Carmine = Chizuru, Lapis Lazuli = Mafuyu, Water Lily = Minatsu); Ken's ＤＤ/ＤＴ = "Double-D"/"Double-V ...
  Very Virgin"; 生徒会の一噂 (Ken's game) = "The Student Council's Indiscretion"; 瑠璃色の堕天使 (Mafuyu's MMO title) =
  "Lapis Fallen Angel"; わらしべ長者 = "trading one red paperclip up to a house"; 盗人猛々しい = "the pot calling the
  kettle black" (Kurimu: "back? Like, on the phone?"); 情弱乙 = "Clueless noob, lol."; ヤンキーデレ = "yankee-dere";
  月の目計画 = "Moon's Eye Plan", 万華鏡紗輪眼 = "Mangekyou Sharingun"; 会報 = "newsletter"; 小さなことからコツコツと =
  "start small and work your way up".
- sc/0003, cont. (b120-b128): club-name puns セレ部 "Celeb Club", 鈴木部 "Suzuki Club", 田中部 "Tanaka Club", 空をと部
  "Up, Up and Away Club", そげ部 "Imagine Breaker Club", ひで部 "You're Already Dead Club", クリスマス・イ部 "Christmas Eve
  Club"; 文殊 = "Manjusri"; 根掘り葉掘り (JoJo/Ghiaccio gag) = "nook and cranny" ("what's a cranny?"), スタンド使い = "Stand
  user"; ピュア紳士 = "pure gentleman", イエスドリーム、ノータッチ = "Yes dreams, no touching"; 小芝居 = "skit"; エチュード =
  "etude"; Death Crimson 緑のドア = "Since I'm here anyway, I'll open this green door!"; 演劇ひとり = "One-Man Troupe Club";
  薄い本 = "thin book(s)" beside "doujinshi" (the thin/thick gag); 真っ赤に燃える (G Gundam) = "make this hand of mine burn
  bright red", 愛と勇気の爆熱 = "burning finger of love and courage"; ダークネス = "Darkness" (To Love-Ru steam letter);
  明るい家族計画 = "Happy Family Planning"; 逆刃刀 = "reverse-blade sword"; 燃える/萌える = "burnable trash" / "burn with
  moe"; 宝具 = "Noble Phantasm", インビジブル・エア = "Invisible Air"; 三階級特進 = "a jump of three ranks"; 一存 alone =
  "Discretion"; 修繕ファイト = "Repair Fight-- Readyyyy, GOOOOOOO!".
- sc/0003, cont. (b129-b138): 草刈りファイト = "Weeding Fight"; お父さん犬 = "the dad dog from the phone commercials";
  ドカンときてバーンとして、ズギューーーン！ = "KABOOM, then BANG, then ZWOOOOOOONG!" (repeat verbatim); ケータイ小説 =
  "cell-phone novel" (the text-speak sample in lowercase txt spelling); キマシタワー = "The Kimashi Tower has risen!";
  時刊 = "hourly"; キャストオフ = "cast-off" ("I am justice"); ロリ巨乳 = "loli with big boobs"; ヘタレ攻め/強気受け = "wimpy
  seme"/"assertive uke"; チヅえもん = "Chizu-emon", 人体溶解光線銃 = "the Human-Melting Ray Gun"; 投書/当初 pun = "letter
  down" / "let down"; 有名税 = "fame tax" (Kurimu: pay the clubs money; 5% like sales tax); リア充爆発しろ = "Happy
  couples, go explode"; くりむは俺の嫁 = "Kurimu is my waifu"; マカンコウサッポウ = "Special Beam Cannon"; 助っ人 =
  "ringer"; 帝王 = "the Emperor" (Frieza lines); 影武者 = "body double"; ヤシマ作戦 = "Operation YASHIMA" (= "You Always
  Secretly Help, Invisibly, Minatsu, Absolutely"); メタルヒーロー = "Metal Hero"; 可愛がり (sumo) = "tough love";
  コレジャナイ感 = "a total 'No, not like that' feeling"; スク水じゃないから恥ずかしくないもん = "It's not a swimsuit, so
  it's not embarrassing!".
- sc/0003, end (b139-b144): マイナーメジャー = "underground but mainstream"; 放課後のお茶会バンド = "After-School Tea Party
  Band"; 桃黒Ｚ = "Momokuro Z"; パルスのファルシのルシがパージでコクーン = "the Pulse fal'Cie's l'Cie gets Purged to
  Cocoon"; 孤独のハーレム = "the Solitary Harem"; 眼鏡っ娘 = "glasses girl"; 褐色 = "dark tan(ned skin)"; 男の娘 =
  "otokonoko" (Ken glosses it: "cross-dressing pretty boy"); ネ申 = "god"; 強いられているんだ = "We are being forced!";
  小学生は最高だぜ = "Man, elementary schoolers are the best!"; リトルでトラブルでバスター = "Little Trouble Busters"; 復活の
  呪文 = "spell of resurrection"; 寸止め = "stopping just short".
- sc/0004 "the snack thief / night stakeout" (b145-b147): ワト崎君 = "my dear Watsonzaki"; 密室の生徒会室、消えたお菓子
  事件 = "The Case of the Locked Council Room and the Vanishing Snacks"; 張り込み = "stakeout"; 斬魔絢爛＜グリント・ブラ
  スト＞ = Ghost Hunter "Glint Blast"; Mafuyu's story uses "Ken-kun" and "Yoshiki-kun" (a thin disguise for Zenki);
  こっくりさん = "Kokkuri-san" (ten-yen coin; し・ん・だ = "D-E-A-D"; Ａ子/Ｃ君 = "Girl A"/"C"); のっぺらぼう =
  "noppera-bo"; Kurimu's cat-stutter い、にゃい = "n-nyo such thing", 噛んでにゃい = "didn't nyot".
- sc/0004, stakeout branches (b148-b159): 古今東西ゲーム = "the Categories game" (chant ハイハイ = "Hey, hey!"); 肝試し =
  "test of courage"; 合宿 = "training camp"; 宝本 (橘さん) = "treasure book" ("the gentleman Tachibana-san"); ロンパ =
  "Rebuttal Showdown"; 公安(９課) = "Public Security" ("the one with the number 9"); アサシン教団 = "the Assassin Order";
  所見/食券 pun = "hypothesis"/"hippo-thesis"; いんぼー = "con-spi-ra-cy" (Kurimu can't spell it); 閃閃風神 = "Flashing Wind
  God"; 団 list = "A Certain Scientific Clearance Sale" / Doctors Without Borders / "the Antiques Roadshow crew" / Boxer
  Rebellion / "Team Pocket" (Team Rock--); 今でしょ meme = Chizuru's "Never, obviously." / "..., obviously."; オーガ =
  "Ogre"; 情報生命体 = "information life-form"; メン・イン・ブラック/ホワイト = "Men in Black (MIB)" / "Men in White (MIW)";
  萌え兵器 = "moe weapon"; ゲロイン = "barf-heroine"; 情弱乙 = "info-noob, lol"; 備えあれば嬉しいな = "better snacked than
  sorry"; 腐っていても純粋 = "Even rotten girls are pure!"; 少し嘘な嘘 + ラー油 = "a slightly lying lie" / "some chili oil
  ad"; 幻想殺し = "Imagine Breaker"; おねむの時間 = "beddy-bye time".
- sc/0004, night council / culprit branches (b160-b169): 「夜の生徒会」編 = the "Night Council" arc; 生徒会の一存・真伝！
  超武闘派霊媒師・ディープサマー = "The Student Council's Discretion: True Legend! Ultra-Militant Medium, Deep Summer";
  もふもふ = "fluffy, floofy"; 鍋やるべー = "Hot pot time, y'all!"; 闇鍋 = "mystery hot pot"; 足軽女/尻軽 pun = "fusilier
  girl" / "foot-sole-ier" / "floozy"; 「杉崎鍵のテンション殺し」ころけん = "Kill Ken Sugisaki's Hype", "Kill Ken!" (Kurimu:
  "I've heard that somewhere" = Kill Bill); ころあか = "Kill Akaba!"; Ｌ５ = "Level 5 of the syndrome"; 出目金 = "pop-eyed
  goldfish"; 円環の理 = "the Law of Cycles"; 碧陽学園生徒会連続殺人事件 = "The Hekiyou Academy Council Serial Murders";
  視界ジャック / 赤い水 = "sightjack" / "the red water"; 美少女探偵 = "beautiful girl detective"; トイズ = "Toys" ("What
  kind of Holmes are you?!"); お前の罪を数えろ = "Now, count up your sins!"; しごこーちょこ = "rigor mor-tella"
  ("Mortella").
- sc/0004 end, Lilicia culprit / mystery toys (b170-b174): 杉崎先輩危機一髪 = "Sugisaki-senpai's Close Shave"; いろはかるた
  = "iroha karuta", cards named by English letter (犬も歩けば = "D... A dog that goes walking will run into a stick",
  芸は身を助く = "T... Talent is a lifesaver"); ボキャブラリー / ホニャララリー = "vocabulary" / "whatchamacallary".
  Toy letters (anagram): JP 18 kana 議題は楽しい世界崩壊 (+た left) / 正解 菓子の方はいただいた 真儀瑠 became 26 letters (26
  games): found order "THE CUTEST RAGNAROK IS NIGH" + I, A, M left over; number order "RIGHT ON. I ATE THE SNACKS.
  MAGIRU". Per-game letters: jigsaw R (toy no. 1 opens the number order), 3D puzzle I, crossword centre U, karuta extra card H. Crossword Q1 = 14 squares,
  only "Kurimu Sakurano" fits.
- sc/0005, route 5 (b175-): 恐怖の大王 = "King of Terror" (as sc/0001); ハーレムキング = "Harem King"; 空気を読め = "read
  the room" (Magiru: "A room has no words"); アンパン = "bean-paste bun"; 心頭滅却すれば火もまた涼し = "Clear your mind,
  and even fire feels cool"; 隕石 = "meteorite".
- sc/0006 finale + card events (b194-b220): 《企業》 = "the Corporation"; 世界の中心 = "the Center of the World";
  情報発信基地 = "the Information Broadcast Base"; 情報操作 = "spin"; 雑用 = "errand boy"; 椎名（妹）/（姉） = "Shiina
  (younger)/(older)"; closing line 私立碧陽学園生徒会。 = "The Private Hekiyou Academy Student Council."; card events
  open "(Th-This is... this combination is...)"; fantasy decks use the system.json card titles ("A Healing Space",
  "A Dizzying Night", "Body Warmth", "Merry Christmas"); 夢魔 = "incubus"; 攻め/受け = "seme"/"uke"; ご主人様 =
  "Master"; お嬢様 = "milady".
