# Project: 54 — Hill A1 (*Eliane 2*) 4-Act Tactical Trench & CQB Level Layout

| Contract Field | Locked Value (Wave 1B) |
| :--- | :--- |
| **Document Owner** | `battlefield-level-designer` (`design/levels/`) |
| **Vertical Slice Setting** | **Hill A1 (*Eliane 2*) — Điện Biên Phủ (Night of May 6 – Dawn of May 7, 1954)** |
| **Playable Footprint** | **`135 m × 85 m`** (`13,500 cm × 8,500 cm`, strictly `<= 14,000 × 9,000 cm`) |
| **Elevation Profile** | East Jump-Off Trench `Z = 100 cm` → West Summit Crest `Z = 1,400 cm` (parapet/roof envelope `<= 1,850 cm`) |
| **Coordinate Convention** | UE5 Centimeters (`cm`), Z-Up: **`+X` = West (Uphill Assault)**, **`+Y` = North**, **`+Z` = Up**; `0° = +X (West)` |
| **Target Playtime** | **10 – 15 Minutes** (100% Continuous First-Person Perspective, zero cutscenes/loading screens) |
| **Upstream Anchors** | [00-vision-pillars.md](file:///d:/projects/game/design/vision/00-vision-pillars.md), [01-master-gdd.md](file:///d:/projects/game/design/vision/01-master-gdd.md), [historical-brief.md](file:///d:/projects/game/design/narrative/historical-brief.md), [environmental-props-authenticity.md](file:///d:/projects/game/design/narrative/environmental-props-authenticity.md) |
| **Companion Contracts** | [spatial-metrics.md](file:///d:/projects/game/design/levels/spatial-metrics.md), [blockout-coordinates.json](file:///d:/projects/game/design/levels/blockout-coordinates.json) |
| **IP & Cloud Status** | **100% Original Layout & Public Historical Heritage** \| **$0 Cloud-First** (Kaggle Blender `T4 x2` + UE5 + Diversion) |

---

## 1. Strategic Layout Overview & Spatial Philosophy

Hill A1 (*Eliane 2*) is engineered as a **high-density, uphill claustrophobic gauntlet** progressing continuously from **East (`X = 400 cm`)** up to the **Western Summit Crest (`X = 13,400 cm`)** overlooking the Mường Thanh valley and Nậm Rốm River. Rather than sprawling empty hills that destroy `$0` art density and VRAM budgets, every 10 meters of this `135 m × 85 m` battlefield forces real 1954 infantry decisions:

1. **Compact Lethal Sightlines (`4 m – 35 m`):** Zigzag assault trenches (`90°–120°` traverses), artillery-churned mud craters, and pre-war colonial brick cellar walls clamp combat inside the exact optical sweet spot of *Bodycam* free-aim gunplay and `Mosin M44 / MAT-49 / PPSh-41` iron sights.
2. **Mandatory `>= 2` Tactical Solutions Per Killzone:** Every fortified choke point provides at least one **Suppression / Explosive Push** and one **Zigzag Flanking / Penetration Breach**, eliminating frustrating arcade funnel deaths.
3. **Zero-HUD Natural Landmarks (*Silent Wayfinding*):** Because Project: 54 has **zero minimap or objective arrows**, players orient instantaneously through unmistakable silhouette anchors:
   - **Act 1:** Sealed **49 m Sap Tunnel Mouth** (*Cửa Đường Hầm Đào Ngầm*) + uphill French flare arc.
   - **Act 2:** **Outpost Pillbox** (*Lô Cốt Tiền Tiêu*) firing slit tracers & corrugated roof silhouette.
   - **Act 3:** Smoking **960 kg Blast Crater** (*Hố Bộc Phá*) + the charred **`HERO_BANYAN_STUMP` (*Gốc Cây Đa Cụt*)** draped in torn white flare silk.
   - **Act 4:** Pitch-black **Underground Colonial Brick Bunker** (*Hầm Ngầm*) → **Blinding Pre-Dawn Exit Light Shaft (`EV +5.0`)** → **Western Crest Mound** overlooking the misty valley.
4. **Seamless Night-to-Dawn Time Compression:** Historically, the assault spanned ~20:30 (May 6) to ~04:30 (May 7). Entering the fully light-sealed subterranean *Hầm Ngầm* at the end of Act 3 allows the exterior skybox to transition organically from stormy flare-lit night into blinding overcast monsoon dawn (`EV +5.0`) by the time the player fights out the western bunker exit — **zero cutscenes, zero loading screens, 100% continuous Bodycam immersion**.

---

## 2. Top-Down Tactical Map & Encounter Flow Diagrams

### 2.1 Macro Encounter Flow & Multi-Route Architecture (Mermaid)

```mermaid
flowchart LR
    subgraph ACT1["ACT 1: Staging Trench (0:00-2:30)<br/>X: 400-3300 | Z: 100-200 | EV -1.5 / +2.5"]
        S1["Jump-Off Bay & Sap Mouth<br/>(Player + 3 Squadmates)"] --> FB1["Fire Bay 1 (45cm Step)<br/>28m Sightline to Pillbox"]
        FB1 --> FORK1{"Tactical Fork<br/>X=3300, Y=4525"}
    end

    subgraph ACT2["ACT 2: Outpost Pillbox Breach (2:30-6:30)<br/>X: 3300-6000 | Z: 200-500 | EV +2.5 -> -2.0"]
        FORK1 -->|"Route A: Suppress + OF-37"| R2A["Crater Slope Cover Chain<br/>(5x 110cm Mud/Sandbag)"]
        FORK1 -->|"Route B: Flank CQB"| R2B["South Branch Trench<br/>(Hao Nhanh 150cm Wide)"]
        R2A -->|"Slit/Vent Grenade"| PB["Outpost Pillbox Interior<br/>EV -2.0 (Bodycam Magic #1)<br/>Capture MAT-49"]
        R2B -->|"20cm Wood Door Breach"| PB
    end

    subgraph ACT3["ACT 3: 960 kg TNT & Crater (6:30-9:00)<br/>X: 6000-9550 | Z: 600-950 | EV -1.5 -> +4.5 -> +2.8"]
        PB --> HOLD["Blast-Hold Deep Trench (195cm)<br/>5s Interactive Prone/Crouch"]
        HOLD -->|"960 kg TNT Detonation<br/>Sub-Bass + Tinnitus"| CRAT{"Smoking Crater Bowl<br/>X=8100, Y=4400"}
        CRAT -->|"Route A: North Rim"| R3A["Shattered Banyan Stump<br/>(Goc Cay Da Cut) -> North Breach"]
        CRAT -->|"Route B: Low-Crawl Flank"| R3B["Crater Berm -> South Trench<br/>-> East Main Bunker Door"]
        R3A --> PPSH["Resupply Cache: PPSh-41"]
        R3B --> PPSH
    end

    subgraph ACT4["ACT 4: Ham Ngam -> Dawn Crest (9:00-13:30)<br/>X: 9550-13400 | Z: 950-1400 | EV -2.0 -> +5.0"]
        PPSH --> BNK["Underground Brick Bunker<br/>(Ham Ngam, EV -2.0/-1.8)<br/>3-Room CQB + Storm Lantern"]
        BNK -->|"Bodycam Magic #2<br/>0.5s White-Out (EV +5.0)"| EXIT{"West Dawn Exit<br/>X=11450, Y=4300"}
        EXIT -->|"Route A: Ridge Overwatch"| R4A["North Summit Trench<br/>(150cm Wide + Fire Bay)"]
        EXIT -->|"Route B: Direct Sandbags"| R4B["Center-South Dugout<br/>(110cm Sandbag Arcs)"]
        R4A --> FLAG["Summit Crest Redoubt<br/>Repel Counter-Rush & Hoist Flag"]
        R4B --> FLAG
    end
```

### 2.2 Top-Down Coordinate Blueprint (`13,500 cm × 8,500 cm`, East → West Uphill)

```text
NORTH (+Y = 8,500 cm)
  ^
  |   [ACT 1: X=400..3300]    [ACT 2: X=3300..6000]       [ACT 3: X=6000..9550]         [ACT 4: X=9550..13400]
  |   Z = 100 -> 200 cm       Z = 200 -> 500 cm           Z = 600 -> 950 cm             Z = 950 -> 1,400 cm
  |
Y=6500 ..........................................................................................................
  |                                                                                 +---[ROUTE A: N. RIDGE]---+
  |                                                    (HERO_BANYAN_STUMP)          |   150cm Trench + Step   |
Y=5600                                                   [*] Goc Cay Da Cut         |   X=11800..13100        |
  |                         [ROUTE A: CRATER SLOPE]      [X=8600,Y=5650]            |   Z=1250->1350          v
  |     [Sap Tunnel Mouth]    o(110cm)   o(110cm)         \  (Route A Rim)     +----+----+               +---------+
Y=4800    [X=900,Y=4800]     /       o(108cm)  [N.Vent]    \->[N.Breach 140cm] | HAM NGAM|  DAWN EXIT    | SUMMIT  |
  |       +----+          (FORK)------>     +------------+                     |  DARK   | [120x230cm]   | REDOUBT |
Y=4300    |SPAWN==>=[Leg2]==[FB1]===[Leg3]==|PILLBOX     |==[Hold]==(960kg)====| BUNKER  |===>[EV +5.0]==> [FLAG]  |
  |       |Bay |  (150cm)  (Step)   (150cm) |90x35 Slit  |  (195cm)  CRATER    |EV -2.0  |   o(110cm)    |[13100,  |
  |       +----+             |              |EV -2.0     |          [8100,4400]|3-Rooms  |   Exit Cover  | 4300]   |
Y=3800                       |              +-----[Door]-+           /  o(110) |Lantern  |     \         +---------+
  |                          |                    [120cm            /  o(108)  +----+----+      \ (Route B)   ^
Y=3400                       |                     Wood]     [E.Door 120cm]<-------/             o(110cm)     |
  |                          |                      ^             ^                              o(110cm)-----+
  |                          v                      |             |                         [Center-South Dugout]
Y=2600                       |                      |    [ROUTE B: SOUTH TRENCH 150cm]
  |                          |                      |     X=6850..9550, Y=2625
  |                          |                      |
Y=1900                       +====[ROUTE B: HAO NHANH 150cm]======+
  |                               (Flooded Zigzag Flank Trench)
  |                                X=3300..5950, Y=1875 (CQB Baffle 110cm)
Y=1000 ..........................................................................................................
  |
  +-------------------------------------------------------------------------------------------------------------->
  X=0     X=1000   X=2300  X=3300      X=4600     X=5600  X=6500     X=8100    X=9550   X=10500  X=11450  X=13400
  EAST (PAVN Jump-Off)                                                                 WEST (Overlooking Muong Thanh)
```

---

## 3. Detailed 4-Act Spatial & Tactical Breakdown

### Act 1: Staging Zigzag Trench (*Hào Xuất Phát*) — `0:00 – 2:30`
- **Bounds:** `X: 400 – 3,350 cm`, `Y: 3,400 – 5,050 cm`, `Floor Z: 100 → 200 cm`.
- **Lighting Zones:** `LZ_Act1_StagingTrench` (`EV -1.5`, overcast storm rain) + periodic swaying magnesium flare wash (`LZ_Act1_FlareZone`, `EV +2.5`).
- **Spatial Flow & Zero-HUD Onboarding:**
  1. **Jump-Off Bay (`X: 500–700`, `Y: 3,400–5,000`, `200 cm` wide, `195 cm` deep):** Player (`OBJ_ACT1_PLAYER_SPAWN` at `[600, 4200, 100]`) starts shoulder-to-shoulder with `SQ_LEADER`, `SQ_SUPPORT`, and `SQ_SAPPER`. The `200 cm` bay width guarantees squadmates stand naturally without colliding with the player capsule (`Radius = 34 cm`).
  2. **Silent Storytelling Anchor:** Immediately North-East at `[900, 4800, 100]`, the timber-shored **49 m Sap Tunnel Mouth** (`PROP_TRENCH_TIMBER`, `PROP_AMMO_CRATE_VM` woven earth baskets, `PROP_SAPPER_TOOLS` clay-caked shovels, blasting wire spool) silently reveals the subterranean 960 kg TNT plot before a single shot is fired.
  3. **Zigzag Approach (`Leg 2`, `150 cm` wide, `Z: 100 → 150 cm`):** Rain-slicked bamboo duckboards (`PROP_TRENCH_DUCKBOARD`) over `8 cm` mud puddles teach wet movement acoustics and weapon sway.
  4. **Fire Bay 1 (`X: 2,100–2,300`, `Y: 3,800–4,600`, `200 cm` wide bay, `Z_floor = 160`):** Features a **`45 cm × 50 cm` firing step** (`A1_FireBay1_Step`, top `205 cm`) paired with a `45 cm` berm base (`A1_FireBay1_BermBase`) + **`110 cm` sandbag parapet** (`A1_FireBay1_Sandbag`, top `315 cm`), leaving **`150 cm` clear bypass width** behind the player so AI teammates smoothly move past. Stepping up gives a crisp **`28 m` (`2,800 cm`) uphill sightline** straight toward tracer bursts from the **Act 2 Outpost Pillbox** firing slit (`X = 5,200`) — letting players practice `Hold R` ammo check, `Lean Q/E`, and `ADS` iron-sight alignment naturally.
  5. **Tactical Fork (`X = 3,300, Y = 4,525, Z = 200`):** Red signal flare / whistle triggers squad push; path splits visibly into **Route A** (North-West crater exit ramp) and **Route B** (Southbound flooded *Hào Nhánh* trench).

### Act 2: Outpost Pillbox Breach (*Đột Phá Lô Cốt Tiền Tiêu*) — `2:30 – 6:30`
- **Bounds:** `X: 3,200 – 6,100 cm`, `Y: 1,600 – 6,000 cm`, `Floor Z: 200 → 500 cm`.
- **Killzone Threat Geometry:**
  - The **Outpost Pillbox** (`X: 5,200–6,000`, `Y: 3,800–4,800`, `Z_floor = 500 cm`) sits `300 cm` (`3 m`) higher than the Tactical Fork. Its East-facing **Firing Slit (*Lỗ Châu Mai*)** (`90 cm` wide × `35 cm` tall, `Z_local 112–147 cm`, center `129.5 ≈ 130 cm`) commands a `60°` frontal killzone across the open red-mud slope (`12–28 m` range).
  - Outer walls are `50 cm` timber + double wet sandbags (`Sandbag_Wet` — **100% bulletproof** against all 1954 rifles per GDD Section 6.1).
- **Mandatory Two Tactical Solutions (`>= 2` Routes):**
  - **Route A — Frontal Crater Suppression & Explosive Breach (`X: 3,400 → 5,200`, `Y: 3,900 → 5,600`):**
    - `SQ_SUPPORT` and `SQ_LEADER` pin the firing slit from Fire Bay 1 and `COV_04`/`COV_05`.
    - Player bounds cover-to-cover across **5 staggered `108–112 cm` shell-crater mounds & burst sandbag clusters** (`A2_CraterCover_01` to `_05`) separated by `4–6 m` sprint gaps (`1.0–1.5s` exposure windows timed between enemy reload/suppression dips).
    - Reaches the North-East blind spot (`X = 4,950, Y = 5,350`, `COV_10`) to pitch an **`OF-37 / Thủ pháo`** directly into the firing slit or North roof ventilation chute (`12 m` throw range).
  - **Route B — South Flooded Branch Trench Flank (*Hào Nhánh*, `X: 3,225 → 5,950`, `Y: 1,800 → 3,800`):**
    - `150 cm` wide × `195 cm` deep zigzag trench completely shielded beneath the pillbox slit's depression angle.
    - Forces raw **`6–12 m` CQB trench duels** around a `110 cm` collapsed mud baffle (`A2_Branch_Baffle_01`) against `2×` French shock paratroopers (`MAT-49`) shouting *"À gauche, dans la tranchée!"*.
    - Terminates directly behind the Pillbox's **`120 × 230 cm` South Rear Doorway** fitted with a **`20 cm` timber plank door** (`A2_Pillbox_WoodDoor`, `Wood_Timber`). Players can either **shoot straight through the wood with `Mosin M44` (`7.62×54mmR` penetrates `<= 25 cm` timber!)**, kick/breach the latch, or bounce a grenade off the doorframe!
- **Signature Bodycam Moment #1 (`LZ_Act2_PillboxInterior`, `EV +2.5 → -2.0`):**
  - Stepping from flare-lit mud into the sealed wooden pillbox triggers `Speed Down = 0.9` (`~0.6s` near-blind dark adaptation) while close-range gunshots trigger deafening indoor slapback reverb + microphone compression!
  - Clearing the interior secures `OBJ_ACT2_CAPTURE_PILLBOX` (`[5600, 4300, 500]`) and unlocks a captured **`WPN_MAT49`** resting on `PROP_AMMO_CRATE_FR`.

### Act 3: 960 kg TNT Detonation & Shattered Banyan Crater (*Hố Bộc Phá & Gốc Cây Đa Cụt*) — `6:30 – 9:00`
- **Bounds:** `X: 6,000 – 9,550 cm`, `Y: 2,000 – 6,400 cm`, `Floor Z: 600 → 950 cm`.
- **Interactive 960 kg TNT Survival Sequence (`X: 6,000–6,850`, `Y: 4,200–4,400`, `Z_floor = 600`):**
  - Passing through the Pillbox's West `120 × 230 cm` exit into the **`160 cm` wide × `195 cm` deep Blast-Hold Trench**, mortar shells rock the trench walls as `SQ_SAPPER` confirms fuse ignition (`OBJ_ACT3_DETONATION_HOLD` at `[6550, 4300, 600]`).
  - **Interactive 5-Second Countdown (Zero Cutscene Camera Lock):** `SQ_LEADER` yells *"Nằm xuống! Bộc phá nổ!"* Player must manually `Crouch` (`118 cm`) or `Prone` (`45 cm`) below the `195 cm` trench rim. Standing exposed above the rim results in heavy shockwave stagger + severe vision blur (non-instant-fail, intensely visceral).
  - **Detonation (`[8100, 4400, 750]`):** Deep seismic sub-bass (`40–120 Hz`) → transient `EV +4.5` flash (`LZ_Act3_DetonationFlash`) → falling red-clay clods splashing camera lens → `4.5s` tinnitus recovery (respecting `TinnitusSafeFilter`). The upper French outer blockhouse collapses into the smoking **`24 m × 22 m` Blast Crater** (`bowl floor Z = 700 cm`, rim `Z = 900–950 cm`).
- **Mandatory Two Tactical Solutions Across the Crater (`X: 7,000 → 9,550`):**
  - **Route A — North Rim via *Gốc Cây Đa Cụt* (`Y: 4,800–6,000`, `Z: 800 → 950 cm`):**
    - Climb the fractured North rim using `110 cm` churned mud mounds toward the iconic **`HERO_BANYAN_STUMP` (`[8600, 5650, 900]`, `240 cm` tall `Wood_Thick` hard cover)**.
    - Offers high-angle sightlines (`15–22 m`) to suppress French defenders emerging from *Hầm Ngầm* and opens straight into the **North Collapsed Cellar Breach** (`X = 9,550, Y = 5,400`, **`140 cm` wide**).
  - **Route B — Smoking Crater Bowl & South Connecting Trench (`Y: 2,550–4,500`, `Z: 650 → 950 cm`):**
    - Drop low through wet cordite smoke behind `108–112 cm` mud berms and jagged corrugated iron sheets (`PROP_TRENCH_CORRUGATED`) inside the crater bowl, then slip into the intact **South Connecting Trench** (`150 cm` wide, `195 cm` deep, `Y = 2,625`) leading cleanly to *Hầm Ngầm*'s **East Main Fortified Entrance** (`X = 9,550, Y = 3,400`, **`120 cm` wide**).
  - **Tactical Weapon Escalation:** A fallen squad resupply crate (`WPN_PICKUP_PPSH41` at `[9060, 4350, 950]`) behind a `114 cm` crater lip berm (`A3_BunkerApproach_Berm`) offers **`WPN_PPSh41`** (`71-rd drum`) immediately prior to entering the pitch-black bunker.

### Act 4: Dark Underground Bunker (*Hầm Ngầm*) → Blinding Dawn Crest Assault (*Đỉnh A1*) — `9:00 – 13:30`
- **Bounds:** `X: 9,550 – 13,450 cm`, `Y: 1,600 – 7,000 cm`, `Floor Z: 950 → 1,400 cm`.
- **Sub-Zone 4A — *Hầm Ngầm* Underground Colonial Brick Bunker (`X: 9,550–11,450`, `Y: 2,900–5,700`, `Z_floor = 950 → 1,150 cm`):**
  - `LZ_Act4_UndergroundBunker` (`EV -2.0` corridors / `EV -1.8` command room): Built from `40 cm` cracked pre-war colonial brick/plaster (`PROP_BUNKER_MASONRY`, `260 cm` tall, bulletproof) shored with wet timber beams (`PROP_TRENCH_TIMBER`).
  - **3-Chamber Figure-8 CQB Layout (`3 m – 12 m` lethal ranges):**
    1. *East Entry Vestibules (`X: 9,550–10,250`):* Both East Main Entrance (`120 cm`) and North Breach (`140 cm`) enter past **`110 cm` interior sandbag baffles**, preventing cheap doorway camping while forcing lean-peek clearing.
    2. *Central Garrison Hallway & Alcove (`X: 10,250–10,850`):* Two parallel `120 cm × 230 cm` partition doors connect into a `240 cm` wide brick hallway (`slapback acoustic chamber`). Muzzle flashes from `Mosin M44` / `PPSh-41` strobe the soaking plaster walls in split-second orange bursts.
    3. *West Command Room (`X: 10,850–11,450`):* Entered through a `130 cm × 230 cm` archway; lit by a single physics-swinging **`HERO_STORM_LANTERN`** (`2000K`, shatterable!) hanging above `HERO_FIELD_PHONE` (dangling severed cord) and scattered `PROP_RATION_TIN`. Broad `200 cm` concrete/timber ramp rises smoothly from `Z = 950` to `Z = 1,150 cm` toward the Western Exit.
  - **Invisible Exterior Time Shift:** Once the player crosses `X = 10,400` inside the sealed bunker, the outdoor sky controller smoothly shifts from night to cold, glaring overcast pre-dawn (`EV +5.0`).
- **Sub-Zone 4B — Signature Bodycam Moment #2: Blinding Dawn Exit (`X = 11,450, Y = 4,300, Z = 1,150`):**
  - Stepping through the `120 × 230 cm` Western Exit crosses `LZ_Act4_DawnThreshold` (`EV -1.8 → +5.0`, `Speed Up = 1.8`), creating **`0.5s` of blinding overcast white-out glare**!
  - Audio & Safety Design: As the screen blooms white, a scripted warning burst from the crest snaps overhead (`Supersonic Bullet Snap <= 250 cm`, intentionally widened first-shot spread `±3.5°` per AI perception spec — NEVER an unfair blind headshot!), guiding the player to dive immediately behind the **`110 cm` Exit Blast-Lip Sandbag Wall** (`A4_Crest_ExitSandbag`, `300 cm` ahead at `[11750, 4300, 1180]`).
- **Sub-Zone 4C — Western Summit Crest Counter-Push & Victory (`X: 11,500–13,450`, `Y: 1,600–7,000`, `Z_floor: 1,180 → 1,400 cm`):**
  - `LZ_Act4_DawnCrest` (`EV +5.0`): Artillery-denuded red clay summit bathed in cold misty gray dawn overlooking the distant Mường Thanh valley (unplayable vista skybox beyond `X = 13,500`).
  - **Two Tactical Summit Routes:**
    - **Route A (North Ridge Trench, `X: 11,800–13,100`, `Y: 5,500–5,650`, `150 cm` wide):** Sheltered zigzag trench with Fire Bay (`45 cm` step + `110 cm` sandbag parapet) enabling high-angle flanking fire into the French counter-attacking paratroopers.
    - **Route B (Center-South Ruined Summit Dugout, `X: 11,850–13,200`, `Y: 2,800–4,800`):** Tight network of `108–112 cm` curved sandbag arcs (`A4_Crest_Sandbag_01..05`) ideal for aggressive `PPSh-41` / `MAT-49` clearing and a final `OF-37 / Thủ pháo` toss into the western counter-attack staging rim.
  - **Final Objective (`OBJ_ACT4_SUMMIT_FLAG`, `[13100, 4300, 1400]`):** Repel the final French NCO-led counter-rush (`4` paratroopers); `SQ_SAPPER` and `SQ_LEADER` plant the red flag atop the smoking summit mound -> `4.0s` raw breathing & valley wind -> cut to **`PROJECT: 54`**.

---

## 4. Encounter Pacing, AI Budget & Sightline Cadence

To lock **`60 FPS (<= 16.6 ms)`**, **`<= 1,500 Draw Calls`**, and crisp tactical clarity, total enemy defenders are capped at **15 AI across the 10–15 minute Vertical Slice**, with **NEVER more than `6` enemy AI active simultaneously** (`+ 3` allied squadmates = max `9` total AI characters in memory/NavMesh at peak!).

| Act / Beat | Duration | Active Enemies (Total = 15) | Enemy Archetypes & Loadouts | Engagement Range | Auto-Exposure State (`EV100`) | Pacing Intensity | Checkpoint |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Act 1: Staging Trench** | `0:00 – 2:30` | `0` active (`2` distant pillbox harassers firing scripted tracers only) | Pillbox Gunner (distant overwatch) | `28 – 35 m` | `-1.5` ↔ `+2.5` (flare) | **Low → Rising** (Dread, Zero-HUD onboarding) | `CHK_ACT1_START` |
| **Act 2: Pillbox Breach** | `2:30 – 6:30` | **`5`** (`1` Pillbox Gunner + `2` Crater/Perimeter Sentinels + `2` *Hào Nhánh* Paratroopers) | `MAS-36` / `MAT-49` (Suppressor + Flanker split) | `4 – 25 m` | `+2.5` → **`-2.0`** (Magic #1) | **High Tactical** (Multi-route breach & dark adaptation) | `CHK_ACT2_FORK` |
| **Act 3: 960 kg Blast & Crater** | `6:30 – 9:00` | **`3`** (`1` Banyan Rim Sentinel + `2` Crater Disoriented Survivors emerging post-blast) | `MAS-36` / `MAT-49` (Staggered recovery -> suppress) | `10 – 24 m` | `-1.5` → **`+4.5`** → `+2.8` | **Climax Peak → Scramble** (Shockwave, tinnitus, crater dash) | `CHK_ACT3_HOLD` |
| **Act 4A: *Hầm Ngầm* Bunker** | `9:00 – 11:15` | **`3`** (`2` Corridor Paratroopers + `1` Command Room Officer/NCO) | `MAT-49` + `OF-37` grenades (Tight CQB flankers) | `3 – 12 m` | **`-2.0` / `-1.8`** (Lantern + muzzle strobes) | **Extreme Claustrophobia** (Dark brick CQB, slapback audio) | `CHK_ACT4_BUNKER` |
| **Act 4B: Dawn Crest Assault** | `11:15 – 13:30` | **`4`** (`2` Ridge Suppressors + `2` Counter-Rush Paratroopers) | `MAT-49` + `MAS-36` + `OF-37` (Final counter-attack) | `6 – 22 m` | **`-1.8` → `+5.0`** (Magic #2) | **Climactic Finale → Quietude** (White-out glare -> summit flag) | *(Seamless from Act 4)* |

### Allied Squad Navigation Discipline (`SQ_LEADER`, `SQ_SUPPORT`, `SQ_SAPPER`)
- **Zero Doorway Blocking:** Allied cover nodes are deliberately positioned **`>= 180 cm` lateral/behind** every `120–140 cm` doorway and Fire Bay step, reinforcing `tactical-squad-ai-and-cover`'s `AvoidPlayerBarrel` (`±18°`, `400 cm`) EQS exclusion rule.
- **Role Choreography:**
  - `SQ_SUPPORT` anchors Fire Bay 1 (`COV_02`) and Crater Suppression nodes (`COV_04`, `COV_18`) so the player always has credible covering fire when choosing flanking routes.
  - `SQ_LEADER` advances dynamically parallel to the player's chosen route (`Route A` or `Route B`) without overtaking into the player's muzzle cone.
  - `SQ_SAPPER` holds the East Sap Tunnel / Blast-Hold Trench cue in Acts 1–3, then rejoins for the *Hầm Ngầm* push and Summit Flag sequence in Act 4.

---

## 5. Historical Storytelling Prop & Environmental Density Placement

Directly anchored to [environmental-props-authenticity.md](file:///d:/projects/game/design/narrative/environmental-props-authenticity.md) (100% Free Megascans / Blender `$0` clutter atlas, strictly zero post-1954 anachronisms):

| Zone | Primary Hero / Storytelling Props Placed | Silent Narrative Purpose |
| :--- | :--- | :--- |
| **Act 1 (`X: 400–3300`)** | `PROP_TRENCH_TIMBER` (sap mouth), `PROP_AMMO_CRATE_VM` (earth baskets), `PROP_SAPPER_TOOLS`, `PROP_TRENCH_DUCKBOARD`, `PROP_TRENCH_BAMBOO` | Shows the 2-week hand-dug 49 m sap effort and monsoon trench mud without UI exposition. |
| **Act 2 (`X: 3300–6000`)** | `PROP_TRENCH_SANDBAG` (burst clay variants), `PROP_TRENCH_BARBWIRE` (4-point twisted wire), `PROP_TRENCH_CORRUGATED`, `PROP_AMMO_CRATE_FR`, `PROP_CASINGS_CLIPS` (mud decals) | Conveys 38 days of artillery attrition and marks the captured `MAT-49` resupply table inside the pillbox. |
| **Act 3 (`X: 6000–9550`)** | **`HERO_BANYAN_STUMP`** (*Gốc Cây Đa Cụt* at `[8600, 5650, 900]`), **`HERO_FLARE_SHROUD`** (burnt white silk snagged on roots), `PROP_HELMET_DISCARDED`, shattered `PROP_TRENCH_TIMBER` | Immediate Zero-HUD compass landmark across the smoking 960 kg crater + raw human cost of the blast. |
| **Act 4A (*Hầm Ngầm*)** | `PROP_BUNKER_MASONRY` (cracked colonial ochre plaster/brick), **`HERO_STORM_LANTERN`** (`2000K` swinging/breakable), **`HERO_FIELD_PHONE`**, `PROP_RATION_TIN`, `PROP_MED_PACK` | Authenticates the pre-war colonial cellar foundation and desperation of the cut-off garrison. |
| **Act 4B (Dawn Crest)** | Ripped `PROP_TRENCH_CORRUGATED`, `PROP_CANTEEN_MUD`, `PROP_CASINGS_CLIPS` decals, battered sandbag arcs, misty Mường Thanh valley backdrop | Grounds the stark pre-dawn silence and earned victory overlooking the valley floor. |

---

## 6. Cross-Department Handoff Matrix

- **To `photoreal-tech-artist` (`art-pipeline/`):** Consume [blockout-coordinates.json](file:///d:/projects/game/design/levels/blockout-coordinates.json) directly inside Kaggle Cloud GPU (`T4 x2`) headless Blender `4.2+` Python (`cm / 100.0 → meters`) to auto-generate the UV-unwrapped UE5 greybox `.fbx`/`.glb` and render `16 mm` Bodycam look-dev frames at the 3 Auto-Exposure gates. Keep all scene geometry `<= 1,500 Draw Calls` via HISM instancing of sandbags, duckboards, and timber frames.
- **To `tactical-ai-programmer` (`src/ai/`):** Load all **36 `cover_nodes` (`COV_01`–`COV_36`)** and **`spawn_and_objectives`** from `blockout-coordinates.json` into the EQS cover graph and 1,000-tick headless Codespaces simulation test. Verify Suppressor/Flanker role split at Act 2 (Pillbox), Act 3 (Crater), and Act 4 (*Hầm Ngầm* figure-8 & Dawn Crest).
- **To `spatial-audio-ux-director` (`design/audio-ui/`):** Align Steam Audio geometry occlusion portals to the exact Pillbox walls (`X = 5,200–6,000`), Branch Trench walls (`Y = 1,800–1,950`), and *Hầm Ngầm* `40 cm` brick chambers (`X = 9,550–11,450`); anchor the 960 kg seismic detonation sound emitter at `[8100, 4400, 750]`.
- **To `fps-qa-performance-auditor` (`qa/`):** Run automated contract validation against [blockout-coordinates.json](file:///d:/projects/game/design/levels/blockout-coordinates.json) and [spatial-metrics.md](file:///d:/projects/game/design/levels/spatial-metrics.md) confirming zero `low_cover` outside `[105, 115]` cm, zero trenches `< 135 cm`, zero doorways `< 110 cm`, and map bounds `<= 14,000 × 9,000 cm`.
