# Project: 54 — Original Squad Roster & Zero-HUD Uniform IFF Guide

> **Document Owner:** `historical-narrative-director`
> **Workspace Path:** `design/narrative/squad-roster-original.md`
> **Primary Consumers:** `photoreal-tech-artist`, `tactical-ai-programmer`, `spatial-audio-ux-director`, `fps-qa-performance-auditor`
> **IP Compliance Certification:** **100% ORIGINAL IP.** Every character name, callsign, personal backstory, and fictionalized squad designation below was created exclusively for **Project: 54** by MythForge Interactive. Zero character names, nicknames, biographies, or dialogue elements are reused from any prior commercial First Indochina War video game.

---

## 1. Original 4-Man Việt Minh Assault Squad (*Tổ Xung Kích Số 3*)

**Fictionalized Unit Designation:** *Tổ Xung Kích Số 3, Tiểu đội 2, Đại đội 671* (operating within the historical **Đại đoàn 316** offensive sector on Hill A1, Night of May 6 – Dawn of May 7, 1954).

The squad operates on classic PAVN **"Tam Tam Chế"** (*3-man buddy-cell + pointman/commander integration*) close-quarters shock doctrine: tight mud-crawling movement, rapid suppression-and-breach rhythm, and relentless mutual cover in zero visibility.

### 1.1 Soldier Profiles

| Slot | Full Name (100% Original) | Callsign / Address | Age & Hometown | Combat Role | Year-1 Loadout | Personality & Voice Cadence |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **ALLY-00 (Player)** | **Trần Minh Khải** | *"Khải"* | 22 — Nam Định (former cotton-mill apprentice) | **Pointman / Breacher** (*Mũi nhọn*) | **Mosin-Nagant M44** (primary) + scavenged **MAT-49** option + 2× **Thủ pháo** | Focused, taciturn under fire. Player experiences battle via chest/collar Bodycam framing; only minimal breathless grunts, reload whispers, and short 2-word acknowledgments (zero immersion-breaking monologues). |
| **ALLY-01 (Squad Leader)** | **Phạm Đình Tùng** | *"Anh Tùng"* / *"Tổ trưởng"* | 27 — Thái Bình (veteran of 1950 Border Campaign) | **Assault Leader / Trench Sweeper** (*Tổ trưởng*) | **PPSh-41** (35-rd stick / 71-rd drum) + wooden whistle + flare pouch | Raspy, low Northern delta voice; fiercely calm in chaos. Never shouts speeches—gives crisp 3–5 word sector orders and leads the push into the blast crater. |
| **ALLY-02 (Sapper / Breacher)** | **Bùi Xuân Lợi** | *"Lợi"* | 20 — Thanh Hóa (carpenter's son) | **Demolition / Bunker Breacher** (*Đánh bộc phá*) | Captured **MAT-49** + 2× **Thủ pháo / Bộc phá ống** (canvas chest harness) + wire cutters | Quick-breathing, agile, intense North-Central accent. Moves low along trench walls to neutralize pillbox slits (*lỗ châu mai*) and clear barbed wire. |
| **ALLY-03 (Cover Rifleman)** | **Đoàn Ngọc Tiến** | *"Tiến"* | 24 — Nghệ An (rural ferryman) | **Flank Security / Marksman Cover** (*Yểm trợ*) | **Mosin-Nagant M44** (or captured **MAS-36**) + cloth bandolier (*bao xe đạn*) | Deep, steady Nghệ An inflection. Watches upper crater rims, calls out enemy reloads and bunker flashes, covers squadmates during reloads and retreats. |

### 1.2 Squad Visual Distinctions (Identifying Allies at a Glance Without HUD)
- **Phạm Đình Tùng (Leader):** Distinct curved **PPSh-41 perforated barrel shroud**, rolled dark oilcloth rain cape (*tấm tăng*) strapped diagonally across back, slightly taller silhouette, prominent **white night-IFF cloth strip** tied cleanly around both left bicep and upper back of pith helmet net.
- **Bùi Xuân Lợi (Sapper):** Compact, hunched forward posture; **two cylindrical wrapped *thủ pháo* charges** strapped visibly across chest/hip webbing; wire cutters hanging off waist belt; dense fern twigs tucked into pith helmet netting.
- **Đoàn Ngọc Tiến (Cover):** Long **Mosin-Nagant M44** silhouette with side-folded bayonet; prominent **khaki cloth ammunition bandolier (*bao xe đạn*)** worn criss-cross over dark olive *áo bông* (quilted jacket); battered aluminum canteen slung on left hip.

---

## 2. French Union Defending Garrison Archetypes (*Eliane 2 / Hill A1*)

**Historical Backdrop:** Exhausted, battle-hardened garrison detachments of the **1er BPC (1er Bataillon de Parachutistes Coloniaux)** alongside mixed remnants of **6e BPC / 1er BEP** holding the mud-choked trenches, timber pillboxes, and brick *Hầm Ngầm* bunker on the night of May 6–7, 1954. All enemy combatants are unnamed tactical archetypes (zero caricature, disciplined military behavior).

| Archetype ID | Tactical Role | Weapon & Munitions | Visual Silhouette & Gear | AI Combat Behavior (`tactical-ai-programmer`) |
| :--- | :--- | :--- | :--- | :--- |
| **FR-01** | **Trench Rifleman** (*Parachutiste Fusilier*) | **MAS-36** (`7.5×54mm`, 5-rd clip) | Wet **steel M1 / Modèle 51 rounded helmet** (specular sheen), mud-stained tan/khaki *Mle 47* colonial tunic, dark canvas web belt + twin leather cartridge pouches, tall dark *pataugas / brodequins* boots. | Holds trench firing steps and crater sandbags; lethal torso accuracy if player stands exposed; audible bolt-cycle and **French reload callout** create clear push windows. |
| **FR-02** | **Trench Sweeper** (*Parachutiste PM*) | **MAT-49** (`9×19mm`, 32-rd mag) + **OF-37** blast grenades | Distinct **TAP 47/53 "Lizard" camouflage smock (*tenue léopard*)**, steel M51 helmet with rubber scrim band, triple vertical MAT-49 chest magazine pouch, rolled sleeves or scarred canvas harness. | Aggressive close-quarters flanker inside zigzag trenches and bunker hallways; flushes player cover using OF-37 grenades preceded by sharp `"Grenade!"` audio telegraph. |
| **FR-03** | **Bunker Suppressor** (*Tireur d'Appui — Lô Cốt*) | **MAT-49** (sustained burst) / Bunker embrasure fire lane | Rain-slicked heavy olive/ochre canvas poncho over *Mle 47* jacket, crouched behind sandbagged timber firing slits (*lỗ châu mai*), wet steel helmet rim peeking in muzzle flash. | Pins narrow trench corridors and crater slopes with rhythmic bursts; forces player/squad to flank or breach via *thủ pháo* rather than trading frontal headshots. |
| **FR-04** | **Garrison NCO** (*Sergent / Chef de Section*) | **MAT-49** + **Flare Pistol** (*Pistolet lance-fusées*) + **OF-37** | **Lizard camo smock (*tenue léopard*)**, dark maroon/green **paratrooper beret** *(or helmet with pushed-up dust goggles)*, leather pistol holster, canvas map case, pale neck scarf. | Coordinates French squad flanking (`"À gauche!"`, `"Couvrez-moi!"`); pops overhead magnesium parachute flares during dark phases, shifting Bodycam Auto-Exposure dramatically. |

---

## 3. Zero-HUD Silhouette & Uniform IFF Guide (For `photoreal-tech-artist`)

> **CRITICAL GAMEPLAY RULE:** **Project: 54** has **ZERO floating friend/foe nameplates, ZERO green outlines, and ZERO minimap arrows.** Under fisheye lens distortion, heavy rain, swirling cordite smoke, and sluggish Bodycam Auto-Exposure, the player MUST distinguish **Việt Minh Ally** vs. **French Union Enemy** in **`< 250 ms`** at **`4–35 meters`** purely through **shape, specular roughness, historical night-IFF cloth, and silhouette contrast**.

### 3.1 Master Visual Contrast Matrix

| Visual Dimension | Việt Minh Assault Squad (ALLY) | French Union Garrison (ENEMY) | Why It Guarantees `< 250 ms` Zero-HUD IFF |
| :--- | :--- | :--- | :--- |
| **1. Headgear Geometry (Most Visible Over Cover!)** | **Pith Helmet (*Mũ cối*):** Conical/low-domed crown with **distinct wider outward brim (`3.5–4.5 cm` overhang)** + broken, fuzzy organic silhouette from **woven bamboo camouflage netting (*lưới ngụy trang*)** and small wet fern/leaf sprigs. | **Steel M1 / Modèle 51 Helmet:** Deep, steep-sided **smooth rounded dome** hugging close to ears/nape with minimal flare; sharp hard-edged industrial curve. *(NCO variant: slanted asymmetric paratrooper beret).* | Even in pure silhouette against a bright parachute flare or misty dawn skyline, **wide organic fuzzy pith brim** vs. **smooth round steel dome** reads instantaneously! |
| **2. Helmet PBR Specular & Wetness Response** | **Ultra-Matte Organic (`Roughness: 0.85–0.96`, `Metallic: 0.0`):** Wet cloth, mud-caked cork/pith, and woven bamboo absorb light — **never produces a sharp rim glint**. | **Rain-Slicked Painted Steel (`Roughness: 0.25–0.42`, `Metallic: 0.15–0.30` on chipped edges):** Wet olive-gray steel catches **bright specular crescent highlights** under parachute flares, lanterns, and dawn sky! | In pitch-dark trenches lit only by a flickering flare, a moving **wet specular dome highlight** immediately screams *"French steel helmet — hostile!"*. |
| **3. Historical Night-Assault IFF Marking (Rear & Side)** | **Authentic PAVN Night-Assault White Cloth (*Dải vải trắng đánh đêm*):** Weathered, mud-splattered **off-white cotton strip (`6 cm` wide)** tied around the **left bicep** PLUS a frayed **`10×14 cm` white parachute-silk identification patch** pinned to the upper back & rear helmet net (`Albedo: #C9C3B4`, dirt-masked, **NO emissive glow!**). | **NONE.** Zero white cloth bands or rear patches. Uniform back is uninterrupted lizard camo or dark wet khaki/webbing straps. | **Historically documented Điện Biên Phủ night-raid practice!** Because allies move ahead or beside the player in dark trenches, their mud-stained pale cloth strips catch faint ambient flare light without breaking realism or adding UI clutter. |
| **4. Torso Color, Pattern & Bulk** | **Uniform Muted Earthy Monotone:** Dark olive-brown / faded moss-khaki quilted cotton vest/jacket (*áo bông* / *áo trấn thủ* / *áo ka-ki*, `Albedo: #3D422E` to `#4E4735` when wet). Diagonal soft cloth bandolier; leaner shoulder silhouette. | **High-Contrast Pattern OR Lighter Tan + Heavy Leather/Webbing:** **TAP 47/53 "Lizard" horizontal stripe camo** (bold dark green `#2A3B28` + rust-ochre `#69462C` + pale khaki `#8E8466`) OR paler wet sand-khaki *Mle 47* tunic (`#7D7259`) broken by wide dark Y-straps & boxy leather pouches. | Breaks torso silhouette via value and pattern: darker uniform matte olive vs. striped camo / lighter colonial tan + boxy webbing. |
| **5. Lower Body & Footwear** | Rolled muddy trousers / woven puttees (*xà cạp*) + **dark rubber tire sandals (*dép cao su*)** — lighter, narrower ankle profile. | Heavy bloused paratrooper trousers tucked into **chunky dark leather combat boots (*brodequins*)** or canvas-rubber *pataugas* — thick, heavy ankle silhouette. | Distinct low-angle crawl/peek readability beneath bunker gaps and shattered duckboards. |
| **6. Audio-Visual Posture & Weapon Signature** | Crouched forward low-ready push, moving *with* player's direction along trenches; wooden Mosin stock / curved PPSh shroud; raw Vietnamese callouts (`LOC_VI_*`). | Snap-peeking over sandbags or holding defensive angles *facing* player; angular MAT-49 vertical mag / long steel MAS-36 nose; sharp French callouts (`LOC_FR_*`). | Reinforces visual IFF through spatial behavior and FMOD directional speech. |

---

## 4. Technical Art & Animation Constraints ($0 Free Pipeline)

- **100% Free Character Pipeline Compatibility:**
  - Base rigs & locomotion animations compatible with **UE5 Mannequin / Mixamo Free / Cascadeur Free** retargeting.
  - **Shared Mesh Modularity (Draw Call & VRAM Discipline):** Build **1 base PAVN modular body** (swapping headgear foliage, bandolier/thủ pháo chest rig, and backpack props across *Tùng*, *Lợi*, *Tiến*) and **1 base French Union modular body** (swapping Mle 47 khaki vs. Lizard camo material instances, M51 steel helmet vs. NCO beret, and pouch attachments across `FR-01`–`FR-04`).
  - **Texture Budget Anchor (Handoff to `photoreal-tech-artist`):** Keep each character archetype to `<= 2× 2K ORM-packed texture sets` (Headgear/Gear + Uniform/Body) with vertex/mask wetness driven dynamically by rain intensity — guaranteeing `< 6 GB VRAM` and `<= 1,500 Draw Calls` across the Hill A1 slice.
- **Friendly-Fire Protection Design Note (For `fps-gameplay-programmer` & `tactical-ai-programmer`):**
  - Allies proactively avoid crossing directly in front of the player's muzzle (`Line-of-Fire Avoidance` cone) and bark short sharp warnings (`LOC_VI_TAC_17: "Cẩn thận! Quân ta!"` / `LOC_VI_TAC_18: "Băng trắng đây! Đừng bắn!"`) if the player's free-aim muzzle sweeps across them — reinforcing Zero-HUD tactical discipline without pop-up warnings.
