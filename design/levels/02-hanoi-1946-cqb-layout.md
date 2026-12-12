# Project: 54 — Chapter 1: Hanoi (Dec 19–20, 1946) Colonial Street & Shophouse Wall-Breach CQB Layout

| Contract Field | Locked Specification (Second Playable Theater Proof-of-Concept) |
| :--- | :--- |
| **Document Owner** | `battlefield-level-designer` (`design/levels/`) |
| **Historical Setting** | **Hanoi — National Resistance Outbreak (*Toàn Quốc Kháng Chiến*): Dec 19 `20:03` Blackout Siege → Overcast Rain-Slicked Dec 20 Dawn, 1946** |
| **Canonical Protagonists** | **Trần Minh Khải (`PROTAG-01` — Player, *Tự vệ Thành* Rifleman)** & **Nguyễn Văn Hòa (`PROTAG-03` — *Bom ba càng* Anti-Armor Sapper)** |
| **Architectural Archetype** | Non-Linear Micro-Sandbox: **`14 m` French Colonial Boulevard** + **2 Flanking 2-Story Hanoi Tube-House Rows (*Nhà Ống*)** + **`14 cm` Breachable & Wall-Bangable Brick Party Walls (*Đục Tường Thông Nhà*)** + **Partitioned 2F Balconies** + **Narrow `2.4 m` Anti-Armor Ambush Alley** |
| **Playable Footprint** | **`76 m × 56 m`** (`7,600 cm × 5,600 cm`, strictly `<= 14,000 × 9,000 cm` high-density ceiling) |
| **Elevation Profile** | Boulevard Roadway `Z = 0 cm` → Sidewalk & 1F Shophouses `Z = 20 cm` → 2F Balconies `Z = 300 cm` → Roofline `Z = 580 cm` |
| **Coordinate Convention** | UE5 Centimeters (`cm`), Z-Up: **`+X` = East (Advance toward M8 Greyhound Armored Car)**, **`+Y` = North**, **`+Z` = Up**; `0° = +X (East)` |
| **Companion Contracts** | [hanoi-1946-blockout.json](file:///d:/projects/game/design/levels/hanoi-1946-blockout.json), [spatial-metrics.md](file:///d:/projects/game/design/levels/spatial-metrics.md), [penetration-matrix.json](file:///d:/projects/game/design/gunplay/data/penetration-matrix.json), [01-hill-a1-trench-layout.md](file:///d:/projects/game/design/levels/01-hill-a1-trench-layout.md) |
| **IP & Cloud Status** | **100% Original IP & Public Historical Heritage (1946–1954)** \| **`$0.00` Cloud-First** (UE5.5 + Blender 4.2+ on Kaggle `GPU T4 x2` + Fab/Quixel Megascans Free + FMOD Indie Free + Steam Audio) |

---

## 1. Strategic Design Concept — Blackout Siege to Rain-Slicked Dawn Urban Micro-Sandbox

Chapter 1 proves **Project: 54**'s second iconic historical theater: the freezing, rain-slicked colonial streets and narrow brick tube-houses (*nhà ống*) of **Hanoi across December 19–20, 1946**. At **`20:03` on December 19, 1946**, the Yên Phụ Power Plant shutoff plunged Hanoi into total blackout (*tắt điện Toàn quốc kháng chiến*) as *Tự vệ Thành* (Hanoi Self-Defense Militia) fighters — including young rifleman **Trần Minh Khải (`PROTAG-01`)** and demolition sapper **Nguyễn Văn Hòa (`PROTAG-03`)** — dragged mahogany armoires, timber carts, overturned streetcar frames, and wet sandbags across colonial boulevards and **punched passageways through `14 cm` interior brick party walls (*đục tường thông nhà*)**. As the overnight siege rolls seamlessly into an **overcast, rain-slicked December 20 dawn**, pitch-dark shuttered tube-house interiors (`EV -2.0`) open onto blinding wet boulevard glare (`EV +4.0`) slashed by `2200K` still-smoldering barricade fires.

Rather than a scripted single-corridor tunnel, this `76 m × 56 m` city block operates as a **3-Lane Vertical Micro-Sandbox** engineered specifically for *Bodycam* free-aim optics, `14 cm` wall-bang ballistics, UE5.5 Chaos Destruction, and Steam Audio slapback acoustics:

1. **Center Lane — The `14 m` Rain-Slicked Colonial Boulevard (`Y: 2,200–3,600 cm`, `EV +4.0`):**
   - A slick wet-cobblestone colonial avenue choked with staggered **`108–112 cm` `Barricade_Timber_Furniture` (stacked armoires/carts) and `Sandbag_Wet` barricades** (`BAR_W1_*` through `BAR_East_*`) glowing with **`2200K` burning timber embers** left over from the Dec 19 blackout firefights.
   - Dominated by an advancing **1946 French CEFEO M8 Greyhound `6×6` Armored Car (`VEH_French_ArmoredCar_Hull` + `_Turret`, `X = 5,880, Y = 2,780`)** — representing authentic Dec 1946 Hanoi French light armor (**M8 Greyhound armored car / M3 Half-Track / M5A1 Stuart light tank**; **never M24 Chaffee**, which entered Indochina years later!) — backed by a **2nd-floor French `MAS-36` marksman (`SH2` Balcony)**. Direct frontal sprinting is suicidal unless allied *Tự vệ* suppress from flanking cover or the player maneuvers through the tube-houses.
2. **North Lane — 4-House *Nhà Ống* `14 cm` Breach Chain + Dark Stairwell & Partitioned 2F Balconies (`NH1 → NH2 → NH3 → NH4`, `EV -2.0 ↔ +4.0`):**
   - Pitch-dark shuttered colonial ground-floor shops (`EV -2.0`) separated by **`14 cm` `Colonial_Plaster_Brick_1946` interior party walls** (allowing authentic `7.5×54mm` / `7.62×54mmR` rifle wall-bangs!) containing **3 ground-floor (`1F`) and 2 upstairs (`2F`) `125 cm` wide `ChaosBreachable=true` panels**.
   - Inside **`NH2`**, a pitch-dark **`155 cm` wide interior stairwell** (`8` solid timber steps rising **`35 cm`** each, strictly `<= 40 cm`) ascends to the **2nd-floor shuttered colonial balconies (`Z = 300 cm`)**. Two full-height **`30 cm Brick_Masonry` 2F balcony party-wall dividers (`NH_Balcony2F_Divider23` at `X = 3,600` and `NH_Balcony2F_Divider34` at `X = 5,000`)** partition the `42 m` overhang into three separate balconies — guaranteeing players cannot walk around `NH_Breach_2F_01` or `NH_Breach_2F_02` outdoors! Every 2F balcony doorway stays **`120 cm` clear** with outward-folded shutters pinned against the adjacent brick piers.
3. **South Lane — Shophouse Breach Chain → Narrow `2.4 m` Anti-Armor Ambush Alley (`SH1 → SH2 → Alley → M8 Greyhound`, `EV -2.0 → -0.8 → +4.0`):**
   - Join **Nguyễn Văn Hòa (`PROTAG-03`, `TV_SAPPER_SPAWN`)** inside **`SH1`**, breach **`SH_Breach_1F_01` (`125 × 14 cm`)** into the contested colonial printing house **`SH2`** (housing an 8-step stairwell up to the South 2F sniper nest and `Barricade_Timber_Furniture` printing-press cover), then blow through **`SH2_Breach_Alley_01` (`125 × 14 cm`)** straight into the **`240 cm` wide Anti-Armor Ambush Alley (*Ngõ Phục Kích*)**.
   - Stage the historic **`WPN_PICKUP_BOM_BA_CANG` (*Bom ba càng* lunge mine)** prepped by **Nguyễn Văn Hòa (`PROTAG-03`)** inside the rain-dripping brick canyon, take hard cover behind the East alley-mouth masonry corner (`COV_H23`), wait for **Trần Minh Khải (`PROTAG-01`)** or North-balcony suppression to pull the M8 Greyhound's turret away, burst out past `BAR_AlleyMouth_Cover` (`110 cm`) into blinding `EV +4.0` dawn glare, and thrust the shaped-charge lunge mine into the armored car's hull flank!

---

## 2. Top-Down Tactical Architecture & Micro-Sandbox Flow

### 2.1 Non-Linear Sandbox Connectivity Diagram (Mermaid)

```mermaid
flowchart LR
    SPAWN["WEST BARRICADE #1<br/>PROTAG-01 Tran Minh Khai<br/>X=1120, Y=2860, Z=0<br/>EV +4.0 Dawn + 2200K Embers"]

    subgraph NORTH["NORTH ROW: 2-Story Nha Ong (Y=3800..5000 | EV -2.0 <-> -1.5)"]
        NH1["NH1 Herbalist Shop (1F)<br/>Louvered Window Overwatch"] -->|"Chaos Breach 125x14cm<br/>(NH_Breach_1F_01)"| NH2["NH2 Stairwell House (1F)<br/>8x35cm Dark Stairs -> 2F"]
        NH2 -->|"Dark Stairwell (Z=20->300)"| NH2_2F["NH2 2F Shuttered Balcony<br/>120cm Clear Door | Divider23 @ X=3600"]
        NH2 -->|"Chaos Breach 125x14cm<br/>(NH_Breach_1F_02)"| NH3["NH3 French CQB Outpost (1F)"]
        NH2_2F -->|"Chaos Breach 125x14cm<br/>(NH_Breach_2F_01)"| NH3_2F["NH3 2F Balcony<br/>120cm Clear Door | Divider34 @ X=5000"]
        NH3 -->|"Chaos Breach 125x14cm<br/>(NH_Breach_1F_03)"| NH4["NH4 East Corner Pharmacy (1F)<br/>Armored Car North Flank"]
        NH3_2F -->|"Chaos Breach 125x14cm<br/>(NH_Breach_2F_02)"| NH4_2F["NH4 2F Corner Balcony<br/>Grenade / Suppression Overwatch"]
    end

    subgraph BLVD["CENTER: 14m Colonial Boulevard (Y=2200..3600 | EV +4.0 Overcast Wet Dawn)"]
        B1["Barricade #1 (110cm)<br/>Barricade_Timber_Furniture + Sandbags"] --> B2["Mid-Street Tram Barricade #2<br/>110cm + 2200K Embers"]
        B2 --> ARMOR["FRENCH M8 GREYHOUND ARMORED CAR<br/>X=5880, Y=2780 (BomBaCangTarget)<br/>+ East Sandbag Line"]
    end

    subgraph SOUTH["SOUTH ROW: Nha Ong + 2.4m Ambush Alley (Y=800..2000 | EV -2.0 -> -0.8)"]
        SH1["SH1 Timber Tailor (1F)<br/>PROTAG-03 Nguyen Van Hoa"] -->|"Chaos Breach 125x14cm<br/>(SH_Breach_1F_01)"| SH2["SH2 Printing House (1F + 2F)<br/>8x35cm Stairs -> French Sniper 2F"]
        SH2 -->|"Chaos Breach 125x14cm<br/>(SH2_Breach_Alley_01)"| ALLEY["240cm Anti-Armor Ambush Alley<br/>Pickup: Bom Ba Cang (PROTAG-03)<br/>COV_H23 Corner | EV -0.8 -> +4.0"]
        ALLEY -->|"120cm Side Door"| SH3["SH3 East Corner House<br/>Rear Flank Behind M8 Hull"]
    end

    SPAWN -->|"120cm Door"| NH1
    SPAWN -->|"Suppression Push"| B1
    SPAWN -->|"120cm Door"| SH1
    NH4 -->|"120cm Exit"| ARMOR
    NH4_2F -.->|"Overwatch / Grenade"| ARMOR
    ALLEY -->|"COV_H23 -> 110cm Alley Cover<br/>Bom Ba Cang Charge"| ARMOR
    SH3 -->|"120cm Rear Exit"| ARMOR
```

### 2.2 Centimeter-Accurate Top-Down Blueprint (`7,600 cm × 5,600 cm`)

```text
NORTH (+Y = 5,600 cm)
  ^
Y=5000  +==========+==============+==============+==============+   <-- Back North Brick Wall (30cm, Z: 20..540)
  |     |  NH1     | [STAIRS 8x35]|  NH3         |  NH4         |
  |     | Herbalist|  NH2 (1F+2F) | French CQB   | East Corner  |
Y=4400  |  EV -2.0 [B14]  EV -2.0 [B14]  EV -2.0 [B14]  EV -2.0 |   <-- [B14] = 125x14cm Colonial_Plaster_Brick_1946
  |     | (CAM 02) | [110 Furn.]  | [110 Sandbag]|  (1F & 2F)   |       ChaosBreachable + 7.5/7.62mm Wall-Bangable!
Y=3800  +--[D120]-[W]---[W]-[D120]----[W]-[D120]----[D120]-[W]--+   <-- North Facade (30cm Brick) + Outward 2F Shutters
Y=3620  .........  +===NH2 2F===|===NH3 2F=====|===NH4 2F=====+    <-- Z=300 Partitioned by Divider23(3600) & Divider34(5000)
Y=3600  ===========|============= NORTH CURB (Z=20->0) =========|===========================================
  |                |                                            |
  |   [110cm BAR1] |     [110cm BAR_Mid1]      [110cm BAR_Mid2] |       [110cm FrenchN]
  |    North Sand  |      (North)               +2200K Embers   |                        [110cm East]
Y=2900  (PROTAG01) [2200K]  14.0m RAIN-SLICKED BOULEVARD        |      +--------------+   [Blockade]
  |    (CAM 01)    |     (Dec 20 Overcast Dawn | EV +4.0)       |      | M8 GREYHOUND |   [X=6750]
  |   [110cm BAR1] |     [110cm BAR_Mid1]  [TRAM BARRICADE #2]  |      | [5880, 2780] |
  |    Timber Furn |      (Timber Cart)                         |      +--------------+
  |                |                                     [110cm AlleyCover]
Y=2200  ===========|============= SOUTH CURB (Z=0->20) =========|===========================================
Y=2180                       +====SH2 2F SNIPER BALCONY====+     [COV_H23 East Corner]
Y=2000  +---[D120]----[W]--------+---[D120]----[W]----+    |  +---[W]-[D120]---+ <-- South Facade (30cm Brick) + 120cm Doors
  |     |  SH1 Tailor            |  SH2 Printing Shop | 240|  |  SH3 East      |
  |     |  (PROTAG-03)           |  [110 Press Furn.] | cm |D |  Corner House  |
Y=1400  |  [110 Furn.]          [B14]   EV -2.0      [B14] |120 [108 Sandbag]  | <-- [B14] 125x14cm Breaches into 240cm
  |     |  EV -2.0               |  [STAIRS 8x35]     |ALL.|  |  EV -2.0       |     Anti-Armor Ambush Alley!
Y=800   +========================+====================+====+==+================+ <-- Back South Brick Wall (30cm)
  |                                                  (CAM 04 & Bom Ba Cang)
  +-------------------------------------------------------------------------------------------------------> +X (EAST)
  X=400    X=1000   X=1450    X=2200   X=2800    X=3600    X=4800 5070    X=5880    X=6400   X=7200
```

---

## 3. Spatial Metrics, Muzzle-Clearance & Grounding Proof (UE5 Centimeters)

Every single primitive in [hanoi-1946-blockout.json](file:///d:/projects/game/design/levels/hanoi-1946-blockout.json) strictly obeys [spatial-metrics.md](file:///d:/projects/game/design/levels/spatial-metrics.md) and the Bodycam physics invariants:

| Spatial Standard | Locked Requirement | Built Value in `hanoi-1946-blockout.json` | Verification Proof |
| :--- | :--- | :--- | :--- |
| **Bodycam Harness Height** | `142 cm` AGL (`+8 cm` right) | `142 cm` AGL (`Z = 142 / 162 / 442 cm`) | All 4 `lookdev_cameras` locked to exact `142 cm` above local `floor_top` (`0 / 20 / 300 cm`). |
| **Standing Muzzle (Hipfire / ADS)** | `132 cm` / `162 cm` AGL | Clears every low cover by **`+20 to +24 cm`** | `132 - [108..112] = [+20..+24 cm] > 0` → **Zero wall-shooting!** |
| **Low Cover (`low_cover_barricade`)** | Strictly **`108 – 112 cm`**, `gap = 0 cm` | **23 / 23 primitives** in `[108, 112] cm` | Every street barricade (`Z: 0..108/110/112`), 1F sill/counter (`Z: 20..128/130/132`), and 2F balcony parapet (`Z: 300..410`) verified at **`|z_bot - floor_top| == 0.0 cm`**. |
| **Forbidden Barrier Band** | ZERO barriers in `120 – 145 cm` | **0 primitives** | M8 Greyhound hull sits at `150 cm` + `65 cm` turret (`215 cm` full cover, lean-corner combat only). |
| **Boulevard Roadway Width** | `14.0 m` (`1,400 cm`) | **`1,400 cm`** (`Y: 2,200..3,600 cm`) | Plus `200 cm` North & South sidewalks (`Z = 20 cm`, `20 cm` curb step `<= 40 cm`). |
| **1F & 2F Walkable Doorways** | Strictly **`>= 115 cm`** clear (`>= 110 cm` NavMesh min) | All 1F & 2F doors **`120.0 cm`** unobstructed (`240 cm` tall) | All **5 2F balcony shutters** (`NH2_Balcony2F_ShutterL/R`, `NH3_Balcony2F_Shutter`, `NH4_Balcony2F_Shutter`, `SH2_Balcony2F_Shutter`) are folded **outward at `±8°` onto the adjacent solid brick piers** (`>= 3.26 cm` outside doorway jambs, `>= 2.52 cm` clear of exterior pier faces) → **ZERO doorway narrowing, ZERO wall clipping**, `120 / 34 = 3.53× AgentRadius`! |
| **2F Balcony Partition Dividers** | Enforce `NH_Breach_2F_01` & `NH_Breach_2F_02` | `NH_Balcony2F_Divider23` (`X=3600`) & `NH_Balcony2F_Divider34` (`X=5000`) | Solid `30 × 180 × 240 cm` `Brick_Masonry` wing walls spanning `Y = [3620, 3800]`, `Z = [300, 540]` (`gap = 0 cm`) — players cannot bypass either 2F interior breach along the exterior overhang! |
| **Wall-Breach Panels** | Strictly **`>= 115 cm`** wide | All 7 panels **`125 cm` wide × `14 cm` thick × `240 cm` tall** | `125 / 34 = 3.68× AgentRadius`; dynamic NavMesh opens within `0.15s` upon fracture. |
| **Anti-Armor Ambush Alley** | Narrow CQB alley (`220–320 cm`) | **`240 cm`** clear (`X: 4,815..5,055 cm`) | `240 / 34 = 7.06× AgentRadius`; `COV_H23` (`[5012, 1948, 20]`, `facing 48°`) hugs East corner masonry (`SH3_AlleyWall_1F_N` + `SH3_Facade1F_PierW`) with full at-rest cover and clean `+11 cm` lean-left sightline to the M8 Greyhound! |
| **2-Story Stairwells (`NH2`, `SH2`)** | Strictly **`<= 40 cm`** rise per step | **8 solid steps × `35 cm` rise** (`20 → 300 cm`) | `35 cm <= 40 cm` (`<= 46 cm NavMesh AgentMaxStepHeight`); `50 cm` run (`54 cm` overlapped solid slabs), `155 cm` width (`4.56× AgentRadius`), open 2F stair cutout (`>= 250 cm` headroom). |

### 3.1 Ballistic Material Matrix & `14 cm` Wall-Bang / Chaos Breach Contract

Every structural and cover tag in [hanoi-1946-blockout.json](file:///d:/projects/game/design/levels/hanoi-1946-blockout.json) maps **1:1** to [penetration-matrix.json](file:///d:/projects/game/design/gunplay/data/penetration-matrix.json) (`prop_material_tag_mapping`) with **zero unhandled tags**:

| `material_tag` (`hanoi-1946-blockout.json`) | Mapped `SurfaceId` & Thickness | Primitives Using Tag | `7.5×54mm` (`MAS-36`) / `7.62×54mmR` | `9×19mm` (`Sten` / `MAT-49`) | Gameplay & Chaos Destruction Behavior |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`Colonial_Plaster_Brick_1946`** | `ColonialPlasterBrick_1946` (**`14.0 cm`**) | **All 7 `breachable_brick_wall` panels** (`NH_Breach_1F_01..03`, `NH_Breach_2F_01..02`, `SH_Breach_1F_01`, `SH2_Breach_Alley_01`) **+ all 14 interior tube-house party wall segments** (`NH_Party12/23/34_*`, `SH_Party12_*`) | **PENETRATES (`16.0 cm > 14.0 cm`!)** — Authentic CQB wall-bangs! | **BLOCKED (`5.0 cm < 14.0 cm`)** — Blows blinding ochre plaster dust clouds! | **Pre-Breach:** Light-tight `14 cm` soft lime-mortar Hanoi brick marked diegetically with charcoal *Tự vệ* X-marks (`EV -2.0` sealed). **Post-Breach:** *Thủ pháo* / `OF-37` / sapper charge triggers UE5.5 Chaos Geometry Collection (`Chaos.Surface.ColonialPlasterBrick1946.ChunkSpall_WallBreach`), collapsing the `125 × 240 cm` breach panel into pooled rubble (`MaxActiveDecals = 96`), spawning `NS_P54_PlasterSpall` dust, and opening Recast NavMesh (`DynamicModifiersOnly`) in `<= 0.15s`! |
| **`Brick_Masonry`** | `ColonialBrick` (**`30.0 cm`**) | Exterior street facades (`NH_Facade*`, `SH_Facade*`), perimeter walls, alley exterior walls (`SH2/SH3_AlleyWall_*`), 2F balcony dividers (`NH_Balcony2F_Divider23/34`), window sills & balcony parapets | **BLOCKED (`14.0 cm < 30.0 cm`)** | **BLOCKED** | Heavy load-bearing French colonial exterior masonry — 100% reliable hard cover against all small arms and heavy Steam Audio acoustic occlusion (`0.08` transmission). |
| **`Barricade_Timber_Furniture`** | `BarricadeTimberFurniture` (**`18.0 cm`** nominal) | All **6 improvised furniture/cart/counter barricades** (`BAR_W1_FurnitureSouth`, `BAR_Mid1_SouthCart`, `BAR_Mid2_NorthFlank`, `NH2_Interior_CounterCover`, `SH1_Interior_ShopCounter`, `SH2_Interior_PressCover`) | **PENETRATES (`28.0 cm > 18.0 cm`)** & splinters planks! | **BLOCKED (`9.5 cm < 18.0 cm`)** | Authentic Hanoi 1946 mahogany armoires, timber carts, and shop counters — stops SMG fire (`9×19mm`) while full-power `MAS-36` / LMG bursts progressively splinter and chew through hollow cabinetry (`Chaos.Surface.BarricadeTimberFurniture.PlankShatter_Collapse`), forcing players to reposition to `Sandbag_Wet` hard cover! |
| **`Sandbag_Wet`** | `WetMudSandbag` (**`38–120 cm`**) | Boulevard & interior wet sandbag lines (`BAR_W1_SandbagNorth`, `BAR_Mid1_NorthSandbag`, `BAR_Mid2_TramBarricade`, `BAR_AlleyMouth_Cover`, `BAR_East_*`, `NH3_Interior_SandbagBaffle`, `SH3_Interior_SandbagCover`) | **BLOCKED (`>= 30 cm`)** | **BLOCKED** | 100% small-arms-proof hard cover (`WetSandbagMinStopThicknessCm = 30.0 cm`). |
| **`Wood_Thin` / `Wood_Timber`** | `Wood` (`2.0 cm` / `15.0 cm`) | Louvered green shutters (`Wood_Thin`), 2F floorboards & 8-step timber stairs (`Wood_Timber`) | **PENETRATES** | **PENETRATES shutters** (`2.0 cm < 8.0 cm`) | Louvered shutters provide visual concealment (`EV -2.0` silhouette mask) and Steam Audio partial transmission (`0.24`), NOT bulletproof armor! |
| **`Light_Tank_Armor_M24`** *(shared RHA ballistic contract key)* | `LightTankArmor_M24` (`2.5 cm` RHA, `ArmorSteel_BlocksAllSmallArms`) | **`VEH_French_ArmoredCar_Hull`** (`520×230×150 cm`) & **`VEH_French_ArmoredCar_Turret`** (`180×160×65 cm`) — **1946 French CEFEO M8 Greyhound `6×6` Armored Car** | **BLOCKED (`0.0 cm`)** — Sparks & ricochet whine! | **BLOCKED (`0.0 cm`)** | **Historical Armor Accuracy Lock:** Represents Dec 1946 Hanoi French CEFEO light armor (**M8 Greyhound armored car / M3 Half-Track / M5A1 Stuart light tank** — **NEVER M24 Chaffee**, which arrived years later). Uses `Light_Tank_Armor_M24` purely as the shared RHA surface tag in `penetration-matrix.json` so all small arms ricochet (`Impact.Metal.SparkPing`) and ONLY **`WPN_BomBaCang` (`HEAT_ShapedCharge`, `15.0 cm` RHA)** or close-range demolition charges penetrate and destroy the vehicle! |

---

## 4. Bodycam Auto-Exposure Choreography — Dec 19 `20:03` Blackout Siege → Overcast Dec 20 Dawn

### 4.1 Historical Lighting Narrative
Chapter 1 captures the exact 12-hour nocturnal-to-morning threshold of the Hanoi outbreak: the **Yên Phụ power plant blackout at `20:03` on December 19, 1946** plunged every tube-house interior behind latched green louvered shutters into absolute blackout (`EV -2.0`, lit only by `2200K–2400K` oil lamps and ember reflections), while the fighting outside stretches into a **cold, overcast, rain-slicked dawn on December 20, 1946** (`5600K` sky diffuse reflected off wet cobbles at `EV +4.0`, punctuated by still-smoldering `2200K` timber street barricades). Using the locked sluggish Auto-Exposure histogram (`Speed Up = 1.8`, `Speed Down = 0.9`), all **10 `lighting_zones`** in `hanoi-1946-blockout.json` weaponize this authentic `6.0-stop` dawn-after-blackout contrast:

| Zone ID | Sector & Floor | Type | Target `EV100` | Primary / Accent Temp | Signature Optical Choreography |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`LZ_Boulevard_West_Barricade`** | West Street (`X: 400–2400`) | `bright_exterior` | **`+4.0`** | `5600K` / `2200K` | Overcast Dec 20 dawn wet cobble specular reflection cut by warm `2200K` Barricade #1 smoldering timber embers. |
| **`LZ_Boulevard_Mid_Killzone`** | Mid Street (`X: 2400–4800`) | `bright_exterior` | **`+4.0`** | `5600K` / `2200K` | Rain-slicked dawn street glare across overturned tram barricade + burning debris firelight. |
| **`LZ_Boulevard_East_ArmoredCar`** | East Street (`X: 4800–7200`) | `bright_exterior` | **`+4.0`** | `5600K` / `2200K` | Cold dawn daylight silhouettes French M8 Greyhound & M1 steel helmets against wet ochre colonial facades. |
| **`LZ_NorthRow_1F_Shuttered`** | `NH1–NH4` Ground (`Z: 20–260`) | `dark_interior` | **`-2.0`** | `2400K` / `2200K` | **BODYCAM MAGIC #1 (6.0-Stop Louver Contrast):** Pitch-dark blackout shops pierced by razor-sharp `EV +4.0` dawn shafts through green `wooden_shutter` slats (`CAM_LD_02`). |
| **`LZ_NorthRow_Stairwell`** | `NH2` Stairs (`Z: 20–540`) | `dark_interior` | **`-2.0`** | `2200K` | Claustrophobic blackout timber stairwell priming iris wide open before stepping out to partitioned 2F balcony. |
| **`LZ_NorthRow_2F_Overwatch`** | `NH2–NH4` 2F (`Z: 300–540`) | `transition_threshold` | **`-1.5`** | `3200K` | Stepping through `120 cm` clear shuttered balcony doors triggers a **`0.45s` highlight bloom** over the wet street while keeping shooter masked in interior shadow. |
| **`LZ_SouthRow_1F_Shuttered`** | `SH1–SH2` Ground (`Z: 20–260`) | `dark_interior` | **`-2.0`** | `2400K` / `2200K` | Blackout CQB wall-breach rooms lit only by gunfire muzzle strobes, `14 cm` wall-bang plaster plumes & breach dust shafts. |
| **`LZ_SouthRow_2F_SniperNest`** | `SH2` 2F (`Z: 300–540`) | `transition_threshold` | **`-1.5`** | `3200K` | Dim French `MAS-36` marksman perch — muzzle flash betrays shooter inside dark balcony frame! |
| **`LZ_AmbushAlley_Canyon`** | Ambush Alley (`X: 4800–5070`) | `shaded_exterior_alley` | **`-0.8`** | `4800K` | **BODYCAM MAGIC #2 (4.8-Stop Charge Surge):** Sprinting out from `COV_H23` inside the shaded `240 cm` brick canyon onto the `EV +4.0` wet boulevard triggers a tense **`0.40s` dawn glare bloom** right behind `BAR_AlleyMouth_Cover`! |
| **`LZ_EastCorner_SH3_Interior`** | `SH3` Ground (`X: 5070–6400`) | `dark_interior` | **`-2.0`** | `2400K` / `2200K` | Dark corner ambush interior enabling point-blank rear flank behind the M8 Greyhound hull. |

> **Optical Anti-Frustration Guardrail (QA P0):** Stepping from `EV -2.0` interior or `EV -0.8` Ambush Alley into `EV +4.0` dawn street glare NEVER causes unfair blind deaths — `COV_H23` shields the player inside the East alley corner, `BAR_AlleyMouth_Cover` (`110 cm` `Sandbag_Wet`) sits immediately `350 cm` ahead outside the alley mouth, and French defenders enforce the `±3.5°` first-shot warning spread during the initial `1.0s` acquisition window while Auto-Exposure recovers.

---

## 5. Encounter Pacing, Canonical Cast & Tactical Callout Integration (`LOC_*_HN46_*`)

Strictly capped at **`<= 8` active enemy AI + `3` original *Tự vệ Thành* allies** (`11` total max, keeping CPU/NavMesh/draw calls comfortably below **`60 FPS / <= 1,500 Draw Calls / < 6 GB VRAM`**):

### 5.1 Sector Combat Breakdown (`>= 2` Tactical Solutions Per Killzone)

| Combat Sector / Phase | Active Enemies (Total = 8) | Authentic 1946 Loadouts & Silhouettes | Engagement Range | Tactical Solutions (`>= 2` Verified) |
| :--- | :--- | :--- | :--- | :--- |
| **Sector 1: West Barricade Skirmish** (`X: 1000–3850`) | `2` Boulevard Riflemen (`BAR_Mid2_TramBarricade`) + `1` South 2F Marksman (`SH2` Balcony) | French CEFEO `MAS-36` (`7.5×54mm`) + M1 steel helmets vs. *Tự vệ* *áo trấn thủ* / *mũ ca-lô* (`PROTAG-01` **Trần Minh Khải**) | `12 – 32 m` | **(1) North 2F Counter-Snipe:** Breach `NH_Breach_1F_01` (`NH1→NH2`), climb dark `NH2` stairs, step onto partitioned `NH2` 2F balcony (`120 cm` clear door) to eliminate the `SH2` marksman. **(2) South Breach Rush:** Join `PROTAG-03` **Nguyễn Văn Hòa** in `SH1`, breach `SH_Breach_1F_01` (`125×14 cm`), and storm up `SH2` stairs behind the sniper. |
| **Sector 2: Shophouse Breach CQB** (`X: 3600–5200`) | `2` North CQB SMG Guards (`NH3`) | French SMG / Carbine defending breached `14 cm` party-wall hallway | `3 – 11 m` | **(1) Explosive Wall Breach + Wall-Bang:** Blow `NH_Breach_1F_02` (or punch `7.5mm`/`7.62mm` rounds straight through the `14 cm Colonial_Plaster_Brick_1946` party wall!) to flush defenders behind `NH3_Interior_SandbagBaffle`. **(2) Partitioned 2F Breach Flank:** Blow `NH_Breach_2F_01` across the `NH2|NH3` partition (enforced by `NH_Balcony2F_Divider23`) and `NH_Breach_2F_02` (`NH_Balcony2F_Divider34`) to drop behind `NH4`. |
| **Sector 3: M8 Greyhound Anti-Armor Climax** (`X: 4800–6800`) | `3` Infantry Escorts (`BAR_East_FrenchLineN`, `SH3`, `BAR_East_BlockadeEnd`) + **French M8 Greyhound Armored Car** (`VEH_French_ArmoredCar_*`) | French CEFEO escort + M8 `37 mm` / coaxial MG suppression arc (`±40°` West); 1946 Hanoi armor archetype (**M8 Greyhound / M3 Half-Track / M5A1 Stuart**) | `4 – 24 m` | **(1) Historic *Bom Ba Càng* Ambush Alley Charge (`PROTAG-03` Route):** Breach `SH2_Breach_Alley_01`, equip `WPN_PICKUP_BOM_BA_CANG` staged by **Nguyễn Văn Hòa**, stack at East corner masonry (`COV_H23`), wait for `NH4` suppression, dash past `BAR_AlleyMouth_Cover` and thrust the lunge mine into the M8 Greyhound hull! **(2) North 2F Balcony / `SH3` Rear Flank (`PROTAG-01` Route):** Breach `NH_Breach_2F_02` to pin the escort from `NH4` 2F, or slip through `SH3`'s `120 cm` alley side door to bomb the M8 from behind. |

### 5.2 Direct Narrative & Spatial Audio Callout Hooks (`LOC_VI_HN46_01..08` & `LOC_FR_HN46_01..04`)

| Callout ID | Faction & Speaker | Spatial Anchor / Zone (`hanoi-1946-blockout.json`) | Trigger & Gameplay Role (Zero-HUD Diegetic Telegraph) | Steam Audio Acoustic Profile |
| :--- | :--- | :--- | :--- | :--- |
| **`LOC_VI_HN46_01`** | *Tự vệ* Squad Leader (`TV_LEADER_SPAWN`) | `OBJ_HANOI_PLAYER_SPAWN` (`LZ_Boulevard_West_Barricade`) | Opening jump-off after the Dec 19 `20:03` blackout into wet Dec 20 dawn: warns **Trần Minh Khải (`PROTAG-01`)** to keep low behind `110 cm` `BAR_W1_FurnitureSouth` as the French armored column advances. | Exterior wet street slapback (`5600K` dawn, `2200K` ember crackle). |
| **`LOC_VI_HN46_02`** | **Trần Minh Khải (`PROTAG-01`)** / *Tự vệ* Rifleman | `BAR_W1_*` → `NH1` 1F door (`LZ_Boulevard_West_Barricade`) | Spots the French `MAS-36` marksman on the `SH2` 2nd-floor balcony and calls the split into the North & South *nhà ống* tube-houses. | Direct street callout ducking gunfire tail. |
| **`LOC_VI_HN46_03`** | **Nguyễn Văn Hòa (`PROTAG-03`)** (`TV_SAPPER_SPAWN`) | `SH1` → `SH_Breach_1F_01` (`LZ_SouthRow_1F_Shuttered`) | Signals *đục tường thông nhà* sapper breach readiness on the `14 cm` `Colonial_Plaster_Brick_1946` party wall — diegetically directs player to the South anti-armor route. | Tight pitch-dark `EV -2.0` brick-and-plaster indoor slapback. |
| **`LOC_VI_HN46_04`** | *Tự vệ* Squad Leader (`TV_LEADER_SPAWN`) | `NH1` → `NH_Breach_1F_01` (`LZ_NorthRow_1F_Shuttered`) | Calls out the charcoal X-marked `14 cm` North party wall and reminds Khải that full-power rifles punch straight through thin interior brick (`7.5/7.62mm` wall-bang cue!). | Heavy brick wall occlusion (`0.10` transmission) + indoor reverb. |
| **`LOC_VI_HN46_05`** | *Tự vệ* Rifleman (`TV_RIFLEMAN_SPAWN`) | `NH2` Stairwell → `NH2` 2F Balcony (`LZ_NorthRow_2F_Overwatch`) | Confirms clear overwatch above the `14 m` boulevard from `COV_H16` and spots the French `NH3` CQB garrison behind the partitioned balcony divider (`NH_Balcony2F_Divider23`). | Transition threshold half-open shutter acoustics (`0.24` louver transmission). |
| **`LOC_VI_HN46_06`** | **Nguyễn Văn Hòa (`PROTAG-03`)** | `SH2_Breach_Alley_01` → `WPN_PICKUP_BOM_BA_CANG` (`LZ_AmbushAlley_Canyon`) | Guides **Trần Minh Khải** through the blown `SH2` rear breach into the `240 cm` Anti-Armor Ambush Alley and hands off/readies the *Bom ba càng* lunge mine. | Narrow `240 cm` brick canyon flutter echo (`EV -0.8`). |
| **`LOC_VI_HN46_07`** | **Nguyễn Văn Hòa (`PROTAG-03`)** / Squad Leader | `COV_H23` (`[5012, 1948, 20]`) → `BAR_AlleyMouth_Cover` | Final anti-armor synchronization cue: calls for North-side suppression to turn the M8 Greyhound turret away, opening the sprint window past `BAR_AlleyMouth_Cover`! | Canyon mouth → open street impulse transition. |
| **`LOC_VI_HN46_08`** | **Trần Minh Khải (`PROTAG-01`)** / **Nguyễn Văn Hòa (`PROTAG-03`)** | `OBJ_NEUTRALIZE_ARMORED_CAR` (`LZ_Boulevard_East_ArmoredCar`) | Post-detonation aftermath over the burning M8 Greyhound wreck — raw, grounded relief before withdrawing across the breached Old Quarter line. | Post-tinnitus recovery (`4.5s` low-pass ramp, `TinnitusSafeFilter` compliant) + crackling hull fire. |
| **`LOC_FR_HN46_01`** | French CEFEO Rifleman (`ENEMY_MID_BARRICADE_SQUAD`) | `BAR_Mid2_TramBarricade` (`LZ_Boulevard_Mid_Killzone`) | **Audio Telegraph:** Spots *Tự vệ* movement behind `BAR_W1_FurnitureSouth` and orders heavy rifle fire to splinter the `Barricade_Timber_Furniture` cover! | Open wet boulevard 3D spatial shout (`-16 dB` occlusion floor). |
| **`LOC_FR_HN46_02`** | French `MAS-36` Marksman (`ENEMY_SOUTH_2F_MARKSMAN`) | `SH2` 2F Balcony (`LZ_SouthRow_2F_SniperNest`) | **Audio Telegraph:** Elevated French callout from `SH2` 2F betraying the sniper's vertical position through the `120 cm` open shuttered doorway. | Elevated semi-occluded balcony projection (`+300 cm` Z HRTF cue). |
| **`LOC_FR_HN46_03`** | French CQB SMG Defender (`ENEMY_NORTH_NH3_GARRISON`) | `NH3` 1F Corridor (`LZ_NorthRow_1F_Shuttered`) | **Audio Telegraph:** Reacts to footsteps/breach charges behind `NH_Breach_1F_02` (`14 cm` brick) — warns player that `NH3` is pre-aimed and primes wall-bang / 2F flank counterplay! | Muffled through `14 cm Colonial_Plaster_Brick_1946` (`0.10` Steam Audio transmission). |
| **`LOC_FR_HN46_04`** | French Armored Car Escort NCO (`ENEMY_ARMORED_CAR_ESCORT`) | `VEH_French_ArmoredCar_Hull` (`LZ_Boulevard_East_ArmoredCar`) | **Audio Telegraph (CRITICAL):** Screams an anti-armor flank warning spotting *Bom ba càng* movement at the Ambush Alley mouth (`COV_H23`) — signals the narrow ~3-second sprint window before the M8 turret traverses south! | High-priority exterior threat telegraph (`-12 dB` minimum occlusion floor). |

---

## 6. Look-Dev Cameras (`142 cm` AGL) & Cross-Department Handoff

All **4 `lookdev_cameras`** in [hanoi-1946-blockout.json](file:///d:/projects/game/design/levels/hanoi-1946-blockout.json) are locked to exact **`142 cm` AGL** with ray-verified unobstructed sightlines for Kaggle Cloud GPU (`T4 x2`) headless Blender `4.2+` `16 mm` (`95° HFOV`, `±47.5°`) look-dev renders:

1. **`CAM_LD_01_BoulevardBarricade`** (`[1180, 2580, 142]` → `[5880, 2780, 130]`): Proves **`+32 cm`** camera (`142 - 110`) / **`+22 cm`** hipfire muzzle (`132 - 110`) clearance over `110 cm` `Barricade_Timber_Furniture` Barricade #1 while framing `2200K` burning embers, `14 m` rain-slicked Dec 20 dawn street reflections, and the French **M8 Greyhound armored car** downrange.
2. **`CAM_LD_02_ShophouseBreachLouver`** (`[1300, 4480, 162]` → `[2040, 4120, 140]`): Proves `EV -2.0` blackout interior darkness pierced by `EV +4.0` dawn louver shafts — framing BOTH **`NH1_Win1F_ShutterL`** (`34.1°` right of center) / **`NH1_Win1F_ShutterR`** (`27.3°` right of center) AND the **`14 cm Colonial_Plaster_Brick_1946`** Chaos-breachable wall **`NH_Breach_1F_01`** (`21.0°` left of center) cleanly inside the `95° HFOV` (`±47.5°`) with zero obstructions.
3. **`CAM_LD_03_Balcony2FOverwatch`** (`[2950, 3700, 442]` → `[5880, 2780, 150]`): Proves unobstructed 2nd-floor partitioned balcony overwatch over the `110 cm` balustrade (`Z_top = 410 cm`, passing `119.4 cm` clear south of `NH_Balcony2F_Divider23`) down across the entire boulevard killzone toward the M8 Greyhound flank.
4. **`CAM_LD_04_AmbushAlleyArmoredCar`** (`[4890, 1920, 162]` → `[5880, 2780, 120]`): Proves the `240 cm` narrow brick canyon framing (`55.6 cm` clear of the East corner masonry where `COV_H23` sits tucked at `[5012, 1948, 20]`) looking straight into the `EV +4.0` dawn glare surge and **Nguyễn Văn Hòa**'s *Bom ba càng* strike vector onto the M8 Greyhound hull.

### Cross-Department Contracts (`$0.00` Stack)
- **To `photoreal-tech-artist` (`art-pipeline/`):** Parse `hanoi-1946-blockout.json` (`cm / 100.0 → m`) inside Kaggle Cloud GPU (`T4 x2`) headless Blender `4.2+` using **Free Fab/Quixel Megascans** weathered French-colonial ochre plaster (`#B5945B` wet-stained), `14 cm` soft red-clay Hanoi party brick (`Colonial_Plaster_Brick_1946`), dark splintered hardwood furniture (`Barricade_Timber_Furniture`), green painted louvered wood shutters folded outward onto piers, wet cobblestones, and an authentic 1946 **M8 Greyhound** armored car silhouette (`<= 1,500 Draw Calls`, `< 6.0 GB VRAM`, `60 FPS`).
- **To `tactical-ai-programmer` (`src/ai/`):** Load all **24 grounded `cover_nodes` (`COV_H01–COV_H24`, including East-corner-aligned `COV_H23`)** into the EQS cover graph; verify unobstructed NavMesh traversal across all **`120 cm` clear 1F & 2F doorways** (`3.53× AgentRadius`), dynamic breach routing through all **7 `14 cm` `ChaosBreachable` walls** (enforced on 2F by `NH_Balcony2F_Divider23/34`), and zero-jam `35 cm` stair climbing.
- **To `spatial-audio-ux-director` (`design/audio-ui/`):** Map Steam Audio heavy brick occlusion (`0.08`) to `30 cm Brick_Masonry`, medium interior partition transmission (`0.10`) to `14 cm Colonial_Plaster_Brick_1946`, timber transmission (`0.28`) to `Barricade_Timber_Furniture`, louver transmission (`0.24`) to `wooden_shutter`, and bind **`LOC_VI_HN46_01..08` / `LOC_FR_HN46_01..04`** using FMOD Indie Free + Steam Audio.
- **To `ue5-animation-physics-architect` (`ue5-project/`):** Bind all 7 `14 cm` `breachable_brick_wall` primitives (`ChaosBreachable=true`) to `Chaos.Surface.ColonialPlasterBrick1946.ChunkSpall_WallBreach`, bind the 6 `Barricade_Timber_Furniture` covers to `Chaos.Surface.BarricadeTimberFurniture.PlankShatter_Collapse`, and wire `VEH_French_ArmoredCar_*` (`BomBaCangTarget=true`, `Light_Tank_Armor_M24`) to the shaped-charge armor penetration VFX/audio cascade.
