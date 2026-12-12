# Project: 54 — Battlefield Dialogue & Tactical Callout Script (VI / FR)

> **Document Owner:** `historical-narrative-director`
> **Workspace Path:** `design/narrative/battlefield-callouts-vi-fr.md`
> **Primary Consumers:** `spatial-audio-ux-director`, `tactical-ai-programmer`, `fps-gameplay-programmer`
> **IP Compliance:** 100% Original Script & Callouts created exclusively for **Project: 54** (Hill A1 / *Eliane 2*, May 6–7, 1954).

---

## 1. Voice Direction & Historical Authenticity Mandate

1. **Raw, Breathless, Short (`2–6 words` Under Fire):** Real soldiers crouched in knee-deep mud under shellfire do not deliver theatrical speeches. Lines must sound breathless, hoarse from cordite smoke, shouted over rain or whispered tightly behind wet clay walls.
2. **Strict 1954 Lexicon (Zero Modern Slang):**
   - **Vietnamese (PAVN 1954):** Use authentic First Indochina War terms (*bộc phá, thủ pháo, lỗ châu mai, lô cốt, hào, pháo sáng, áp chế, yểm trợ, nạp đạn, nằm xuống, xung kích*). **NEVER** use modern Anglicisms or 2000s gaming slang.
   - **French (CEFEO / 1er BPC 1954):** Use authentic 1954 French paratrooper trench terminology (*boyau* = sap/trench, *tranchée*, *abri* = bunker, *cratère*, *grenade*, *fusée éclairante*, *couvrez-moi*, *rechargement*, *à sec* = dry/empty). Keep vocabulary disciplined and commercially clean for Steam & Epic MegaGrants.
3. **Diegetic Gameplay Telegraphing (Zero-HUD Principle):**
   - Because there is **NO grenade indicator arrow**, **NO reload bar on enemies**, and **NO minimap**, **French tactical callouts double as critical gameplay telegraphs** through FMOD + Steam Audio 3D spatialization!
   - Example: Hearing `"À sec! Je recharge!"` muffled behind a timber partition tells an attentive player they have a **~3.0 second rush window** before the French rifleman finishes cycling a 5-round MAS-36 clip.

---

## 2. Scripted Vertical Slice Beats (Hill A1 — Night of May 6 to Dawn of May 7, 1954)

### Opening Minute & People's Resistance Continuity Cues (`LOC_VI_P0_*` — M2 Documentary Script Sync)
*Acoustic Profile: Intimate whispered proximity (`< 2.0 m`) under heavy monsoon rain and dim kerosene lamp glow in Act 1, transitioning to hushed pillbox reverb (Act 2) and mortar-shaken blast-hold urgency (Act 3). Registered 1:1 with `mission-script-hill-a1.md`.*

| `LOC_ID` | Speaker | Trigger / Timing | Original Line (VI) | EN Subtitle | VI Subtitle | Vocal & Acoustic Direction |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `LOC_VI_P0_01` | **Dân Công 1** (`CIV-01` — Frontline Porter) | `00:22` (Act 1) — Handing wet *nắm cơm vắt* & 2 Mosin clips | *"Cơm còn ấm muối vừng... cầm thêm hai kẹp đạn đi em."* | Rice ball's still warm with sesame salt... take two more clips, brother. | Cơm còn ấm muối vừng... cầm thêm hai kẹp đạn đi em. | Soft, hoarse maternal whisper in heavy rain (`< 1.8 m`), mud-chilled breath. |
| `LOC_VI_P0_02` | **Dân Công 2** (`CIV-02` — Shoulder-Pole Porter) | `00:34` (Act 1) — Pressing past narrow trench bend with *đòn gánh* | *"Đường Pha Đin lầy lắm, nhưng gạo tới kịp rồi..."* | Pha Đin Pass was mud to the knees, but the rice made it... | Đường Pha Đin lầy lắm, nhưng gạo tới kịp rồi... | Quiet breathless murmur, wet rubber sandals squelching in clay. |
| `LOC_VI_P0_03` | **Công Binh Hầm Ngầm** (`SAP-01` — 49m Sap Engineer) | `00:46` (Act 1) — At `A1_SapTunnel_Frame` beside bamboo *sọt đất* | *"Chín trăm sáu mươi cân... mười sáu đêm rồi. Đợi lệnh là châm."* | Nine hundred sixty kilos... sixteen nights underground. Ready on signal. | Chín trăm sáu mươi cân... mười sáu đêm rồi. Đợi lệnh là châm. | Exhausted, husky whisper from stagnant clay tunnel air, dry cough. |
| `LOC_VI_P0_04` | **Tiến** (`ALLY-03`) | `01:08` (Act 1) — Player finishes knotting white night-IFF cloth | *"Được rồi. Sát nhau mà đi, đừng lạc trong khói."* | Tight enough. Stay close — don't lose each other in the smoke. | Được rồi. Sát nhau mà đi, đừng lạc trong khói. | Low, steady Nghệ An undertone; quiet solidarity before first flare. |
| `LOC_VI_P0_05` | **Lợi** (`ALLY-02`) | `07:10` (Act 3) — At `OBJ_ACT3_DETONATION_HOLD`, sapper signal arrives | *"Anh Tùng! Công binh báo thông dây rồi — năm giây nữa!"* | Tùng! Sappers confirm wire live — five seconds! | Anh Tùng! Công binh báo thông dây rồi — năm giây nữa! | Raw shouted warning over incoming mortar whistles. |
| `LOC_VI_P0_06` | **Tiến** (`ALLY-03`) | `06:12` (Act 2) — Inside cleared Outpost Pillbox at `WPN_PICKUP_MAT49` | *"Đạn mình sắp cạn... lấy khẩu tiểu liên Pháp đi, Khải!"* | We're running dry... grab that French SMG, Khải! | Đạn mình sắp cạn... lấy khẩu tiểu liên Pháp đi, Khải! | Tight indoor pillbox slapback reverb; diegetic weapon-scavenge cue. |
| `LOC_VI_P0_07` | **Tùng** (`ALLY-01`) | `09:50` (Act 3) — Fallen assault cache at `WPN_PICKUP_PPSH41` | *"Đại đội bạn mở đường tới đây... cầm lấy băng trống, vào hầm thôi."* | First wave got this far... take the drum gun, let's breach. | Đại đội bạn mở đường tới đây... cầm lấy băng trống, vào hầm thôi. | Quiet, solemn, throat-tight cadence after closing a fallen scout's eyes. |

### Beat 0: Jump-Off Trench & The 960 kg TNT Detonation (`20:25 – 20:30, May 6`)
*Acoustic Profile: Heavy monsoon rain on mud/canvas, close whispered proximity mic (`< 2.5 m`), interrupted by seismic sub-bass blast + tinnitus attenuation.*

| `LOC_ID` | Speaker | Trigger / Timing | Original Line (VI / FR) | EN Subtitle | VI Subtitle | Vocal & Acoustic Direction |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `LOC_VI_B0_01` | **Tùng** (`ALLY-01`) | `T-00:40` — Trench crouch, rain heavy | *"Kiểm tra súng. Cố giữ khô đạn."* | Check rifles. Keep rounds dry. | Kiểm tra súng. Cố giữ khô đạn. | Low raspy whisper, close right ear, water dripping. |
| `LOC_VI_B0_02` | **Lợi** (`ALLY-02`) | `T-00:30` — Adjusting *thủ pháo* straps | *"Thủ pháo đủ hai quả rồi, anh Tùng."* | Got two charges ready, Tùng. | Thủ pháo đủ hai quả rồi, anh Tùng. | Breathless, tight whisper, slight Thanh Hóa cadence. |
| `LOC_VI_B0_03` | **Tiến** (`ALLY-03`) | `T-00:20` — Checking white cloth IFF strip | *"Khải, buộc chặt băng trắng vào tay."* | Khải, tie that white cloth tight. | Khải, buộc chặt băng trắng vào tay. | Calm low undertone; subtle diegetic tutorial on Zero-HUD ally IFF! |
| `LOC_VI_B0_04` | **Tùng** (`ALLY-01`) | `T-00:08` — Distant whistle / stillness | *"Sắp điểm hỏa! Bịt tai — há miệng ra!"* | Detonation coming! Cover ears — open mouths! | Sắp điểm hỏa! Bịt tai — há miệng ra! | Urgent harsh hiss (historically accurate blast-pressure drill!). |
| `LOC_VI_B0_05` | **Khải** (`PLAYER`) | `T+00:00` — **960 kg TNT BLAST** | *(Sharp choked exhale + mud impact grunt)* | *(Muffled gasp)* | *(Tiếng thở nghẹn)* | Heavy low-pass filter + tinnitus high-pitch ring ramp (`4.5s`). |
| `LOC_VI_B0_06` | **Tùng** (`ALLY-01`) | `T+00:05` — Debris stops falling; flare pops | *"Bộc phá nổ rồi! Tổ Ba — lên hào!"* | Charge blew! Squad Three — up and over! | Bộc phá nổ rồi! Tổ Ba — lên hào! | Screaming through fading tinnitus, raw urgency. |

### Beat 1: Blast Crater Rim & Outer Zigzag Trenches (*Hố Bộc Phá & Chiến Hào*)
*Acoustic Profile: Open wet mud exterior, long-tail rifle crack, wind-blown smoke, distant French shouts through crater mist.*

| `LOC_ID` | Speaker | Trigger / Timing | Original Line (VI / FR) | EN Subtitle | VI Subtitle | Vocal & Acoustic Direction |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `LOC_FR_B1_01` | **French NCO** (`FR-04`) | First flare illuminates crater edge | *"Le blockhaus a sauté! Aux créneaux!"* | The blockhouse is gone! Man the walls! | Lô cốt nổ rồi! Vào vị trí bắn! | Distant hoarse French shout across crater (`~22 m`), wind-cut. |
| `LOC_VI_B1_01` | **Tiến** (`ALLY-03`) | Spotting wet steel helmets over crater lip | *"Pháo sáng! Áp sát vách hào!"* | Parachute flare! Hug the trench wall! | Pháo sáng! Áp sát vách hào! | Tense half-shout, ducking behind red clay wall. |
| `LOC_VI_B1_02` | **Tùng** (`ALLY-01`) | Pillbox opens suppression fire | *"Lô cốt trước mặt! Đừng ngẩng đầu!"* | Pillbox dead ahead! Stay down! | Lô cốt trước mặt! Đừng ngẩng đầu! | Shouting over wood-splintering bullet impacts. |
| `LOC_VI_B1_03` | **Lợi** (`ALLY-02`) | Flanking left zigzag trench | *"Khải, bắn áp chế! Tôi vòng trái đánh thủ pháo!"* | Khải, suppress them! I'm flanking left with charges! | Khải, bắn áp chế! Tôi vòng trái đánh thủ pháo! | Breathless sprint-grunt, splashing mud footsteps. |
| `LOC_VI_B1_04` | **Lợi** (`ALLY-02`) | Throwing *thủ pháo* into pillbox slit | *"Thủ pháo! Nằm xuống!"* | Satchel out! Get down! | Thủ pháo! Nằm xuống! | Peak urgent scream before concussive detonation. |

### Beat 2: Subterranean Bunker Breach (*Đột Phá Hầm Ngầm Lô Cốt*)
*Acoustic Profile: Sudden intense Steam Audio brick-and-timber indoor reverb, dark Auto-Exposure transition, muffled gunfire through plaster partitions.*

| `LOC_ID` | Speaker | Trigger / Timing | Original Line (VI / FR) | EN Subtitle | VI Subtitle | Vocal & Acoustic Direction |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `LOC_VI_B2_01` | **Tùng** (`ALLY-01`) | Reaching blown entrance to *Hầm Ngầm* | *"Cửa hầm ngầm đây! Đi sát lưng nhau!"* | Underground bunker entrance! Stay tight! | Cửa hầm ngầm đây! Đi sát lưng nhau! | Tight voice, echo shifting as entering concrete threshold. |
| `LOC_FR_B2_01` | **French Rifleman** (`FR-01`) | Inside dark corridor behind sandbags | *"Ils sont dans l'abri! Tenez le couloir!"* | They're in the bunker! Hold the corridor! | Chúng vào hầm rồi! Giữ hành lang! | Heavy indoor brick reverb + wall occlusion (`~12 m`). |
| `LOC_VI_B2_02` | **Tiến** (`ALLY-03`) | Pitch-black interior room, muzzle flash only | *"Tối lắm — bắn theo chớp lửa!"* | Pitch black — shoot the muzzle flash! | Tối lắm — bắn theo chớp lửa! | Breathless, ear-ringing indoor acoustic reflection. |
| `LOC_VI_B2_03` | **Tùng** (`ALLY-01`) | Clearing final inner chamber toward exit | *"Phòng này sạch! Lên cửa tây — trời hửng rồi!"* | Room clear! Push west exit — dawn's breaking! | Phòng này sạch! Lên cửa tây — trời hửng rồi! | Exhausted, panting, smoky throat. |

### Beat 3: Western Crest Counter-Attack & First Light Hold (*Giữ Mỏm Đồi Rạng Đông*)
*Acoustic Profile: Thinning drizzle, wind across shattered ridge, cold overcast morning visibility, reverberant valley artillery far below.*

| `LOC_ID` | Speaker | Trigger / Timing | Original Line (VI / FR) | EN Subtitle | VI Subtitle | Vocal & Acoustic Direction |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `LOC_FR_B3_01` | **French NCO** (`FR-04`) | Final counter-push through gray mist | *"En avant! Reprenez la crête!"* | Forward! Retake the crest! | Tiến lên! Chiếm lại mỏm đồi! | Desperate, cracking shout through thick fog (`~25 m`). |
| `LOC_VI_B3_01` | **Tiến** (`ALLY-03`) | Spotting figures emerging in dawn fog | *"Phản kích hướng tây! Ba tên trong sương!"* | Counter-attack west! Three in the mist! | Phản kích hướng tây! Ba tên trong sương! | Crisp urgent callout over wind. |
| `LOC_VI_B3_02` | **Lợi** (`ALLY-02`) | Low ammo during final hold | *"Gần hết đạn rồi! Giữ chặt hào!"* | Almost dry! Hold the trench! | Gần hết đạn rồi! Giữ chặt hào! | Strained, gritty, breathless. |
| `LOC_VI_B3_03` | **Tùng** (`ALLY-01`) | Final counter-attack broken; valley visible | *"Hết rồi... Đồi A1 của ta rồi. Nhìn xuống Mường Thanh kìa..."* | It's over... Hill A1 is ours. Look down at Mường Thanh... | Hết rồi... Đồi A1 của ta rồi. Nhìn xuống Mường Thanh kìa... | Quiet, utterly exhausted, profound human relief — zero grandstanding. |

---

## 3. Dynamic Tactical AI Callouts — Vietnamese Allies (`LOC_VI_TAC_*`)

Triggered dynamically by `tactical-ai-programmer` StateTree events. Keep cooldown `>= 4.0s` per speaker to prevent chatter spam.

| `LOC_ID` | Gameplay Trigger / AI State | Original Vietnamese Line | EN Subtitle | VI Subtitle | Vocal Direction |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `LOC_VI_TAC_01` | Enemy grenade lands near squad (`<= 6m`) | *"Lựu đạn! Nằm xuống!"* | Grenade! Hit the dirt! | Lựu đạn! Nằm xuống! | Instant panic bark, peak volume. |
| `LOC_VI_TAC_02` | Enemy grenade thrown into trench | *"Né góc hào! Lựu đạn địch!"* | Clear the corner! Enemy grenade! | Né góc hào! Lựu đạn địch! | Sharp urgent shout. |
| `LOC_VI_TAC_03` | Ally throws *thủ pháo* | *"Ném thủ pháo! Che mặt!"* | Throwing satchel! Cover up! | Ném thủ pháo! Che mặt! | Strained throw exhale + warning. |
| `LOC_VI_TAC_04` | Ally reloading (`PPSh / M44 / MAT-49`) | *"Thay đạn! Yểm trợ!"* | Reloading! Cover me! | Thay đạn! Yểm trợ! | Tight, fast, crouched behind mud. |
| `LOC_VI_TAC_05` | Ally magazine empty | *"Hết đạn — lùi xuống nạp!"* | Dry — ducking to reload! | Hết đạn — lùi xuống nạp! | Breathless scramble. |
| `LOC_VI_TAC_06` | Ally pins enemy / suppressing | *"Tôi bắn áp chế! Tiến đi!"* | Suppressing them! Move up! | Tôi bắn áp chế! Tiến đi! | Shouting over gunfire bursts. |
| `LOC_VI_TAC_07` | Enemy spotted left flank | *"Địch bên trái hào!"* | Hostiles left trench! | Địch bên trái hào! | Crisp directional bark. |
| `LOC_VI_TAC_08` | Enemy spotted right flank | *"Bên phải! Trong hố pháo!"* | Right side! In the shell hole! | Bên phải! Trong hố pháo! | Crisp directional bark. |
| `LOC_VI_TAC_09` | Enemy firing from bunker slit | *"Lỗ châu mai trên cao!"* | Firing slit up high! | Lỗ châu mai trên cao! | Crouched, muffled by impact dirt. |
| `LOC_VI_TAC_10` | Enemy suppressed / ducking | *"Chúng thụt đầu rồi! Xông lên!"* | Heads are down! Push! | Chúng thụt đầu rồi! Xông lên! | Raspy surge command. |
| `LOC_VI_TAC_11` | Enemy confirmed down | *"Hạ một tên!"* | One down! | Hạ một tên! | Short relieved exhale. |
| `LOC_VI_TAC_12` | Enemy confirmed down (variant) | *"Xong góc phải!"* | Right corner clear! | Xong góc phải! | Short clipped status. |
| `LOC_VI_TAC_13` | Parachute flare overhead | *"Pháo sáng lên! Đừng cử động!"* | Flare's up! Freeze! | Pháo sáng lên! Đừng cử động! | Low intense hiss. |
| `LOC_VI_TAC_14` | Heavy incoming artillery / blast | *"Pháo tới! Sát đất!"* | Artillery incoming! Hug the dirt! | Pháo tới! Sát đất! | Screamed over incoming shell whistle. |
| `LOC_VI_TAC_15` | Ally hit / bleeding | *"Trúng đạn rồi... băng nhanh!"* | Hit... need a bandage! | Trúng đạn rồi... băng nhanh! | Gritted teeth, painful groan. |
| `LOC_VI_TAC_16` | Ally suppressed heavily | *"Bắn rát quá — không ngẩng được!"* | Heavy fire — pinned down! | Bắn rát quá — không ngẩng được! | Shaking breath, mud slapping wall. |
| `LOC_VI_TAC_17` | Friendly fire warning (muzzle sweep) | *"Cẩn thận! Quân ta!"* | Watch it! Friendly! | Cẩn thận! Quân ta! | Sharp angry reflex bark. |
| `LOC_VI_TAC_18` | Friendly fire warning (variant) | *"Băng trắng đây! Đừng bắn!"* | White band here! Hold fire! | Băng trắng đây! Đừng bắn! | Reinforces Zero-HUD cloth IFF! |
| `LOC_VI_TAC_19` | Player reloads near ally | *"Nạp đi, tôi giữ góc này!"* | Reload, I've got this angle! | Nạp đi, tôi giữ góc này! | Reassuring squadmate solidarity. |
| `LOC_VI_TAC_20` | Sector clear / regroup | *"Tạm êm. Kiểm tra đạn đi."* | Quiet for now. Check your ammo. | Tạm êm. Kiểm tra đạn đi. | Heavy breathing, low calm murmur. |

---

## 4. Dynamic French Union Defender Callouts — Gameplay Audio Telegraphs (`LOC_FR_TAC_*`)

> **DESIGN PRIORITY FOR `spatial-audio-ux-director` & `tactical-ai-programmer`:**
> French lines are **primary non-HUD tactical telegraphs**. Players who listen carefully through Steam Audio 3D occlusion gain decisive survival and flanking advantages!

| `LOC_ID` | Tactical Telegraph / AI State | Original French Line | EN Subtitle | VI Subtitle | Gameplay Window / Audio Cue |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `LOC_FR_TAC_01` | **TELEGRAPH: Throwing OF-37 Grenade** | *"Grenade!"* | Grenade! | Lựu đạn! | **CRITICAL:** Triggers `0.4s` before release -> player has ~3.5s to clear trench segment! |
| `LOC_FR_TAC_02` | **TELEGRAPH: Throwing Grenade (variant)** | *"Prenez ça! Grenade!"* | Take this! Grenade! | Này thì lựu đạn! | High priority audio ducking; never occluded below `-12 dB`. |
| `LOC_FR_TAC_03` | **TELEGRAPH: Reloading (Exposed!)** | *"Je recharge! Couvrez!"* | Reloading! Cover me! | Đang nạp đạn! Yểm trợ! | **PUSH WINDOW:** Enemy unarmed for `2.8–3.5s`! |
| `LOC_FR_TAC_04` | **TELEGRAPH: Magazine Dry (Exposed!)** | *"À sec! Chargeur vide!"* | Dry! Empty mag! | Hết đạn rồi! | **PUSH WINDOW:** Signals MAT-49 / MAS-36 reload vulnerability! |
| `LOC_FR_TAC_05` | **TELEGRAPH: Firing Flare Pistol** | *"Fusée éclairante!"* | Illumination flare! | Pháo sáng! | Warns player Auto-Exposure bloom is coming in `1.5s` -> duck into shadow! |
| `LOC_FR_TAC_06` | **TELEGRAPH: Flanking Left** | *"Par la gauche! Contournez!"* | Left side! Flank them! | Bên trái! Vòng đánh sườn! | Spatialized shout reveals flanking AI path before they turn corner. |
| `LOC_FR_TAC_07` | **TELEGRAPH: Flanking Right** | *"À droite, dans le boyau!"* | Right, inside the sap trench! | Bên phải, trong giao thông hào! | Alerts player to check right trench junction. |
| `LOC_FR_TAC_08` | **TELEGRAPH: Spotting Player in Crater** | *"Dans le cratère! Feu!"* | In the crater! Fire! | Trong hố bộc phá! Bắn! | Signals player silhouette was caught in flare light. |
| `LOC_FR_TAC_09` | **TELEGRAPH: Spotting Player at Doorway** | *"À l'entrée! Ne passez pas!"* | At the entrance! Hold them! | Ngay cửa hầm! Chặn lại! | Warns player bunker choke point is pre-aimed. |
| `LOC_FR_TAC_10` | **TELEGRAPH: Suppressing Fire Order** | *"Clouez-les! Feu soutenu!"* | Pin them down! Sustained fire! | Áp chế chúng! Bắn liên tục! | Precedes `FR-03` bunker suppression burst. |
| `LOC_FR_TAC_11` | **TELEGRAPH: Enemy Suppressed / Pinned** | *"Baissez la tête! Trop de feu!"* | Keep down! Too much fire! | Cúi xuống! Đạn rát quá! | Confirms player suppression worked — safe to bound forward! |
| `LOC_FR_TAC_12` | **TELEGRAPH: Reacting to Player *Thủ Pháo*** | *"Explosif! À couvert!"* | Satchel charge! Take cover! | Bộc phá! Nấp mau! | Confirms player's *thủ pháo* landed near enemies & broke their cover! |
| `LOC_FR_TAC_13` | **TELEGRAPH: Falling Back to Next Cover** | *"Repli sur l'abri!"* | Fall back to the bunker! | Rút về hầm ngầm! | Tells player outer trench is breaking. |
| `LOC_FR_TAC_14` | **TELEGRAPH: Casualty Confirmation** | *"Un homme à terre!"* | Man down! | Có người ngã rồi! | Diegetic kill confirmation without hitmarker popups! |
| `LOC_FR_TAC_15` | **TELEGRAPH: Wounded / Bleeding** | *"Touché... merde, l'épaule!"* | Hit... damn, my shoulder! | Trúng rồi... vai tôi! | Diegetic non-lethal hit confirmation (zero HUD hitmarker!). |
| `LOC_FR_TAC_16` | **TELEGRAPH: Bunker Counter-Push** | *"Contre-attaque! En avant!"* | Counter-attack! Forward! | Phản kích! Tiến lên! | Signals aggressive AI push from `FR-02` / `FR-04`. |
| `LOC_FR_TAC_17` | **TELEGRAPH: Blind Firing in Smoke** | *"Je vois rien! Tirez dans la fumée!"* | Can't see! Shoot into the smoke! | Không thấy gì! Bắn vào khói! | Confirms smoke/darkness broke AI sightline cleanly (no aimbot!). |
| `LOC_FR_TAC_18` | **TELEGRAPH: Desperate Last Stand** | *"Tenez bon! Jusqu'au bout!"* | Hold fast! To the end! | Giữ vững! Đến cùng! | Grounded human grit during Beat 3 final ridge defense. |

---

## 5. Non-Verbal Foley & Player Bodycam Breath Vocals (`LOC_PLY_FOLEY_*`)

Player (**Trần Minh Khải**) stays **nearly silent** to preserve raw Bodycam immersion, communicating physical state entirely through diegetic breathing and mechanical weapon foley:

| `LOC_ID` | Physical / Diegetic State | Audio Description |
| :--- | :--- | :--- |
| `LOC_PLY_FOLEY_01` | Sprint / Heavy mud exertion (`Stamina < 40%`) | Labored damp nasal breathing close to collar mic, squelching rubber sandals in deep clay. |
| `LOC_PLY_FOLEY_02` | Heavy Suppression (`Bullets < 1.5m`) | Sharp involuntary flinch inhale + muffled heart thump low-pass ramp. |
| `LOC_PLY_FOLEY_03` | Wounded / Bandaging (`Health < 50%`) | Gritted silent hiss + tearing cotton gauze (`băng cá nhân`) + taut cloth knot sound. |
| `LOC_PLY_FOLEY_04` | Magazine / Clip Weight Check (Diegetic Ammo Check) | Soft metallic click/tap of steel clip or wooden stock + brief breath hold (zero numeric HUD!). |
| `LOC_PLY_FOLEY_05` | Post-960 kg Blast / Nearby Grenade Concussion | Choked cough from cordite dust + ear-pressure swallow pop as tinnitus fades. |

---

## 6. Subtitle & FMOD Integration Handoff (`spatial-audio-ux-director`)

- **Default Experience (Pure Bodycam):** Subtitles **OFF** (players read tone, spatial direction, and iconic universal cues like `"Grenade!"` naturally).
- **Accessibility Subtitle Mode (Toggleable in Menu):** Clean, non-intrusive bottom captions displaying **translated subtitles (EN or VI)** plus minimal directional brackets (`[L]` / `[R]` / `[Behind]`) for deaf/hard-of-hearing players — strictly preserving Zero-HUD minimalism during gameplay.
- **Voice Casting / $0 Asset Compliance:** Prototype milestone uses clean, authentic volunteer/community Vietnamese & French voice recordings (or CC0 / internally recorded dry mono 48kHz WAV tracks processed via FMOD occlusion & vintage field-mic EQ — **$0 out-of-pocket**).
