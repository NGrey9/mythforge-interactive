# Project: 54 — 100% Free ($0) Photogrammetry, Megascans & 3D Asset Manifest (Dual-Theater: Hill A1 1954 & Hanoi 1946 CQB)

| Contract Field | Locked Value (Dual-Theater Zero-Cost Asset Sourcing) |
| :--- | :--- |
| **Document Owner** | `photoreal-tech-artist` (`art-pipeline/`) |
| **Machine-Readable Contract** | [megascans-import-manifest.json](file:///d:/projects/game/art-pipeline/megascans-import-manifest.json) *(Consumed directly by `setup_bodycam_scene.py`)* |
| **Total Out-of-Pocket Budget** | **`$0.00` (HARD RULE — Zero Paid Packs, Zero Card Risk)** |
| **Commercial License Status** | **100% Cleared for Steam Release & Epic MegaGrants ($5,000–$75,000)** |
| **VRAM Ceiling (Hard Lock)** | **Profile A (Lumen + VSM): `<= 5.46 GB` (`5,590 MB`)** \| **Profile B (60 FPS Hybrid): `<= 4.69 GB` (`4,800 MB`)** \| **`r.Streaming.PoolSize=2200`** |
| **Upstream Level & Prop Specs** | [blockout-coordinates.json](file:///d:/projects/game/design/levels/blockout-coordinates.json), [hanoi-1946-blockout.json](file:///d:/projects/game/design/levels/hanoi-1946-blockout.json), [environmental-props-authenticity.md](file:///d:/projects/game/design/narrative/environmental-props-authenticity.md), [weapons-full-campaign-1946-1954.json](file:///d:/projects/game/design/gunplay/data/weapons-full-campaign-1946-1954.json) |
| **Heavy 3D Compute Host** | **Kaggle Cloud GPU (`T4 x2`, 30 hrs/week free)** — `0 MB` heavy baking on local laptop |

---

## 1. Verified `$0` Software & Ecosystem Toolstack

| Tool / Platform | Cost | Commercial License Terms | Exact Role in Project: 54 (Hill A1 1954 & Hanoi 1946 CQB) |
| :--- | :--- | :--- | :--- |
| **Unreal Engine 5.5** | **`$0`** | Standard UE EULA (0% royalty below $1M gross) | Runtime engine, Nanite, Software Lumen/Lightmass, VSM, Chaos Destruction, Niagara VFX, MetaSounds |
| **Fab / Quixel Megascans (Free)** | **`$0`** | Standard Fab / Quixel Free UE License | 2K/4K photogrammetry scans for colonial plaster, wet cobbles, clay mud, sandbags, timber, masonry |
| **Poly Haven CC0** | **`$0`** | CC0 1.0 Public Domain (Zero Attribution Required) | Automated Kaggle headless 2K/4K PBR scan fallbacks (`brick_wall_04`, `brown_planks_04`, `hessian_230`, `brown_mud_02`, `brown_mud_03`, `bark_brown_02`) & 32-bit EXR HDRIs |
| **MetaHuman Creator** | **`$0`** | Free for UE5 commercial projects | Photorealistic Vietnamese & French Union soldier heads/skin bases (LOD0–LOD2 optimized) |
| **Blender 4.2.3+ LTS** | **`$0`** | GNU GPL (all exported `.fbx`/`.glb`/textures 100% studio-owned!) | Headless greybox & photoreal look-dev on Kaggle GPU `T4 x2`, weapon modeling, uniform kitbash, UV & ORM baking |
| **Material Maker** | **`$0`** | MIT Open Source | Procedural blued-steel wear, oiled wood stocks, RHA olive armor steel, corrugated iron, mud/lens masks |
| **Mixamo + UE5 Game Animation Sample + Cascadeur Free** | **`$0`** | Free Commercial Indie Usage | Tactical crouch/lean/prone-360 locomotion retargeting (Motion Matching) + custom bolt-action & breach polish |
| **Kaggle Notebooks (`GPU T4 x2`)** | **`$0`** | 30 hrs/week free cloud GPU | Headless Cycles baking, greybox export, 16mm look-dev renders, 4K→2K ORM texture atlas down-baking |
| **Diversion Free Indie Tier** | **`$0`** | `100 GB` Free cloud VCS for UE5 | Binary `.uasset` / `.fbx` / ORM texture syncing without Git LFS bills |

---

## 2. Dual-Theater Fab / Quixel Megascans Free & Poly Haven CC0 Manifest

Every environment surface maps **1:1** to [megascans-import-manifest.json](file:///d:/projects/game/art-pipeline/megascans-import-manifest.json), `DefaultEngine.ini` (`SurfaceType1..8`), [blockout-coordinates.json](file:///d:/projects/game/design/levels/blockout-coordinates.json) (Hill A1 1954), and [hanoi-1946-blockout.json](file:///d:/projects/game/design/levels/hanoi-1946-blockout.json) (Hanoi 1946 CQB).

> **4K Source → 2K Runtime Streaming Law (Strict `r.Streaming.PoolSize=2200`):**
> High-detail `4K` Fab Free / Poly Haven CC0 scans may be ingested offline on Kaggle Cloud Blender for crisp normal/displacement baking, but **every runtime UE5 texture asset is strictly capped at `2048×2048` (`2K`) with `ORM` packing (`R=AO, G=Roughness, B=Metallic`, `sRGB=OFF`) + `BC5` Normal + `BC7` Albedo**, keeping resident texture pool strictly `<= 2,130 MB < 2,200 MB` in BOTH theaters (`<= 5.46 GB` Profile A / `<= 4.69 GB` Profile B)!

### 2.1 Theater 1 (Hill A1 1954) & Shared Dual-Theater Photogrammetry Materials

| `material_tag` | Theaters | Target Use | Fab / Quixel Megascans Free Queries | Poly Haven CC0 Fallback | Runtime Packing & PhysMat |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`Clay_Mud`** | Hill A1 | Trench floors, vertical dug trench walls, 960 kg blast crater bowls | `"Wet Red Clay Mud"`, `"Muddy Earth Trench Ground"`, `"Puddled Red Laterite Dirt"` | `brown_mud_02` (floor) / `brown_mud_03` (wall) | `2K` ORM (`16 MB`), `SurfaceType3` (`WetMudSandbag`), Z-puddle mirror roughness `0.025` |
| **`Sandbag_Wet`** | **Hill A1 + Hanoi 1946** | Trench fire-bay parapets, pillbox arcs, Hanoi boulevard barricades & interior baffles | `"Military Sandbags"`, `"Burlap Sack Pile"`, `"Coarse Woven Jute Fabric"` | `hessian_230` (`2K/4K CC0`) | `2K` Shared Trim ORM (`16 MB`), `SurfaceType3`, 100% HISM instanced! |
| **`Wood_Timber`** | **Hill A1 + Hanoi 1946** | Trench A-frame shoring, pillbox roof beams, Hanoi 2F floorboards & 8-step stairs | `"Rough Timber Beam"`, `"Wet Weathered Wood Planks"`, `"Splintered Trench Log"` | `brown_planks_04` (`2K/4K CC0`) | `2K` Modular Trim ORM (`16 MB`), `SurfaceType1` (`Wood`), HISM instanced |
| **`Brick_Masonry`** | **Hill A1 + Hanoi 1946** | *Hầm Ngầm* brick bunker, Hanoi 30 cm exterior colonial facades, 2F balcony dividers, terracotta roofs | `"Damaged Plaster Brick Wall"`, `"Old Ochre Stucco Cracked"`, `"Mossy Colonial Red Brick"` | `brick_wall_04` (`2K/4K CC0`) | `2K` Vertex-blended Ochre Plaster/Red Brick ORM (`16 MB`), `SurfaceType2` (`ColonialBrick`) |
| **`Wood_Thick`** | Hill A1 | **Act 3 Hero Landmark:** *Gốc Cây Đa Cụt* (`[8600, 5650, 900]`) & charred log beams | `"Massive Gnarled Tree Stump"`, `"Charred Tree Roots"`, `"Burnt Wet Bark"` | `bark_brown_02` (`2K/4K CC0`) | `2K` Hero ORM (`16 MB`, `<= 12K tris` LOD0), `SurfaceType1` |
| **`Wood_Thin`** | **Hill A1 + Hanoi 1946** | Hill A1 bamboo revetments & duckboards; **Hanoi 1946 colonial green louvered shutters** | `"Peeling Green Painted Wood"`, `"Old Colonial Wooden Louver"`, `"Split Bamboo Revetment"` | `brown_planks_04` (shared trim + verdigris `#1F3B2C` tint) | Shares `Wood_Timber` `2K` Trim ORM (`0 MB` extra!), `SurfaceType1` |
| **`Wood_Medium`** | **Hill A1 + Hanoi 1946** | Ammo crates, charred timber ember piles (`BAR_W1_EmberPile`, `BAR_Mid2_EmberPile`) | `"Charred Timber Crate Planks"`, `"Burnt Wood Ember Beams"` | `brown_planks_04` (shared trim + charcoal tint) | Shares `Wood_Timber` `2K` Trim ORM (`0 MB` extra!), `SurfaceType1` |
| **`BunkerConcrete`** | Hill A1 | Outpost Pillbox reinforced concrete lintels & firing slit cheek blocks | `"Damaged Military Bunker Concrete"`, `"Spalled Wet Reinforced Concrete"` | `brick_wall_04` + Material Maker concrete overlay | `2K` ORM (`12 MB`), `SurfaceType4` (`BunkerConcrete`) |
| **`CorrugatedIron`** | **Hill A1 + Hanoi 1946** | Shattered pillbox/bunker roofs & Hanoi alleyway awning sheets | `"Rusted Corrugated Metal Sheet"`, `"Galvanized Iron Weathered"` | Material Maker MIT procedural `1K` ORM | `1K` Tileable ORM + Bullet-Hole Alpha (`4 MB`), `SurfaceType5` |

### 2.2 Theater 2 — Hanoi 1946 Colonial Street & Shophouse Wall-Breach CQB Materials

| `material_tag` | Target Hanoi 1946 CQB Use | Fab / Quixel Megascans Free Queries | Poly Haven CC0 Fallback | Runtime Packing, Chaos & PhysMat |
| :--- | :--- | :--- | :--- | :--- |
| **`Colonial_Plaster_Brick_1946`** | All **7 `ChaosBreachable=true` `125×14 cm` party-wall breach panels** (`NH_Breach_1F_01..03`, `NH_Breach_2F_01..02`, `SH_Breach_1F_01`, `SH2_Breach_Alley_01`) + **14 interior tube-house party walls** | `"Damaged Ochre Plaster Over Brick"`, `"Peeling Colonial Stucco Red Brick"`, `"Cracked Lime Plaster Wall"` | `brick_wall_04` (`2K/4K CC0` + `#B5945B` ochre plaster blend) | `2K` Vertex-Painted Plaster/Brick ORM (`16 MB`), `SurfaceType6` (`ColonialPlasterBrick_1946`), `Chaos.Surface.ColonialPlasterBrick1946.ChunkSpall_WallBreach` |
| **`Barricade_Timber_Furniture`** | All **6 improvised Hanoi 1946 mahogany armoire, timber cart & shop-counter barricades** (`BAR_W1_FurnitureSouth`, `BAR_Mid1_SouthCart`, `BAR_Mid2_NorthFlank`, `NH2`/`SH1`/`SH2` interior counters) | `"Weathered Dark Mahogany Wood"`, `"Broken Antique Wood Planks"`, `"Damaged Timber Cabinet Wood"` | `brown_planks_04` (`2K/4K CC0` + dark mahogany `#4A2C1D` lacquer coat) | `2K` Furniture Trim ORM (`16 MB`), `SurfaceType7` (`BarricadeTimberFurniture`), Chaos plank-shatter under rifle bursts |
| **`Cobble_Wet`** | **`14 m` Rain-Slicked Colonial Boulevard (`HN_Boulevard_Roadway`)** & **`2.4 m` Anti-Armor Ambush Alley (`HN_AmbushAlley_Floor`)** | `"Wet Cobblestone Street"`, `"Rainy Granite Cobble Road"`, `"Old French Cobblestone Puddles"` | `brown_mud_02` (`2K/4K CC0` + procedural paver normal & `0.025` mirror puddles) | `2K` Wet Cobble ORM (`16 MB`), `SurfaceType2`, sharp dawn HDRI & `2200K` ember reflections |
| **`Colonial_Stone`** | Raised `20 cm` North/South colonial sidewalks (`HN_Sidewalk_*`) & 2F cantilevered balcony slabs (`NH_Balcony_2F_Overwatch`, `SH_Balcony_2F_SH2`) | `"Weathered Wet Sidewalk Stone"`, `"Mossy Colonial Limestone Slab"`, `"Cracked Stone Curb Paving"` | `brick_wall_04` (desaturated damp limestone `#5E5C56`) | `2K` Stone Trim ORM (`16 MB`), `SurfaceType4` (`BunkerConcrete`) |
| **`Colonial_Tile`** | Ground-floor `NH1–NH4` & `SH1–SH3` Hanoi *nhà ống* patterned cement/terracotta interior floors | `"Old Indochina Cement Floor Tile"`, `"Dusty Terracotta Interior Tile"`, `"Cracked Vintage Checkered Tile"` | `brown_mud_02` (plaster dust/grout roughness over procedural checkerboard tile) | `2K` Tile ORM (`16 MB`), `SurfaceType2`, zero unique floor textures |
| **`Light_Tank_Armor_M24`** *(shared RHA ballistic contract key)* | **1946 French CEFEO M8 Greyhound `6×6` Armored Car** (`VEH_French_ArmoredCar_Hull` + `_Turret`, `BomBaCangTarget=true`) | `"Painted Olive Military Steel"`, `"Scratched Armored Metal Plate"` | Material Maker MIT procedural `2K` olive RHA steel (`#3B4232`) | `2K` Hero Vehicle ORM (`16 MB`), `SurfaceType8` (`LightTankArmor_M24`), deflects all small arms |

### 2.3 Verified Poly Haven CC0 32-Bit EXR Sky HDRIs (`$0`)
- **`dikhololo_night_2k.exr`** (`16 MB`): Hill A1 night monsoon sky & Hanoi Dec 19 `20:03` blackout reference bounce.
- **`fouriesburg_mountain_cloudy_2k.exr`** (`16 MB`): Hill A1 Act 4 overcast dawn crest & Hanoi Dec 20 rain-slicked overcast colonial dawn (`5600K`).

---

## 3. Dual-Theater VRAM Pool Audit (`r.Streaming.PoolSize=2200` Locked)

| VRAM Subsystem | **Profile B (60 FPS Baked Hybrid)** | **Profile A (UE5.5 Software Lumen + VSM)** | Enforcement Mechanism |
| :--- | :--- | :--- | :--- |
| **Texture Streaming Pool** (`r.Streaming.PoolSize=2200`) | `2,200 MB` *(Peak resident: `2,020 MB` Hill A1 / `2,130 MB` Hanoi 1946)* | `2,200 MB` *(Peak resident: `2,020 MB` Hill A1 / `2,130 MB` Hanoi 1946)* | Hard `2K` ORM cap + Shared Trim Sheets + Single `2K` Clutter Atlas (`< 12 MB`) |
| **Render Targets, GBuffer & Post-Process v2** | `880 MB` | `1,050 MB` | `r.ScreenPercentage=75` TSR Quality + `512×512` lens masks (`< 0.4 MB`) |
| **Shadow Maps / VSM Physical Pages** | `460 MB` (3-cascade CSM + Lightmaps) | `500 MB` (`r.Shadow.Virtual.MaxPhysicalPages=1536`) | Max `1–2` dynamic shadow casters per combat zone |
| **Lumen Surface Cache / SDF** | `140 MB` (SDF only; Lumen OFF) | `620 MB` (`r.Lumen.HardwareRayTracing=0`) | Software Lumen only in default Profile A |
| **Meshes, Nanite, HISM & Characters** (`<= 9` active) | `420 MB` | `460 MB` | 2 shared modular soldier body rigs + HISM fortifications |
| **Niagara VFX, Chaos Debris & 96-Decal Pool** | `180 MB` | `220 MB` | `MaxActiveDecals=96` ring buffer, `2K` smoke flipbooks |
| **UE5.5 Engine, RHI, PSO Cache & Overhead** | `520 MB` | `540 MB` | Pre-warmed PSO cache (`r.PSOPrecaching=1`) |
| **TOTAL PEAK VRAM (BOTH THEATERS)** | **`4,800 MB` (`4.69 GB`) — PASS** | **`5,590 MB` (`5.46 GB`) — PASS** | **Strictly `< 6.0 GB` hard ceiling on 8 GB GPUs!** |

---

## 4. Custom Zero-Cost Hero Props, Weapons & Characters (`Blender 4.2+` + `Material Maker` + `MetaHuman Free`)

### 4.1 Shared Clutter Atlas & Storytelling Props (`< 12 MB` VRAM Total)
- **Hill A1 1954:** `HERO_STORM_LANTERN` (`<= 1.2K tris`), `HERO_FIELD_PHONE` (`<= 1.8K tris`), `HERO_FLARE_SHROUD` (`<= 1.4K tris`), 1950s 4-point barbed wire (`<= 800 tris/2m`), French/PAVN ammo crates, battered canteens, key-opened ration tins (**ZERO modern pull-tabs!**), entrenching tools, discarded helmets (reuses character LOD1).
- **Hanoi 1946 CQB:** Stacked colonial mahogany armoires & wooden handcarts (`Barricade_Timber_Furniture`), shuttered brass latches & louver frames (`Wood_Thin`), burnt tram rail sections (`BAR_Mid2_TramBarricade`), `2200K` charred timber ember piles, clay oil lamps (*đèn dầu*), charcoal wall-breach X-marks (Decal Atlas), vintage 1946 printing-press table (`SH2`), and `WPN_PICKUP_BOM_BA_CANG` lunge-mine bamboo pole & hollow-charge cone (`<= 2,400 tris`, `1K` ORM).

### 4.2 Weapons & Characters `$0` Production Manifest
- **First-Person Viewmodels (`25K–40K tris` LOD0, `2K` ORM):** `WPN_MosinM44` (`32K tris`), `WPN_MAT49` (`28.5K tris`), `WPN_PPSh41` (`38K tris`), `WPN_StenMkII` (`26.5K tris` — Hanoi 1946 CQB open-bolt stamped steel tube + side mag!), `WPN_OF37_ThuPhao` (`16K tris`), `WPN_BomBaCang` (`18K tris` incl. 1P hands & 1.5 m thrust pole), plus AI-only `WPN_MAS36` (`8K` 3P LOD0).
- **Modular Zero-HUD Soldier Rigs (`<= 65K tris` LOD0, max 3 material slots, `MetaHuman Free`):**
  1. **Base Rig A — PAVN / *Tự vệ Thành* Fighter:** Quilted *áo trấn thủ* / *áo bông* (Hill A1) or dark cotton civilian tunic + *ca-lô* / bare-head cloth band (*Tự vệ Thành* Hanoi 1946) via Material Instance & headgear swap — `~52K tris` LOD0.
  2. **Base Rig B — French Union / CEFEO Garrison:** *Mle 47* Khaki / *TAP 47/53* Lizard Camo smock + rain-slicked steel M1/M51 helmet (`Roughness 0.25–0.42`) — `~55K tris` LOD0.

---

## 5. Commercial IP & Anachronism Verification Sign-Off
- [x] **100% `$0.00` Legal Commercial Assets:** Zero paid Unreal Marketplace/Fab packs, zero paid plugins, zero Creative Commons Non-Commercial (`CC-BY-NC`) assets.
- [x] **100% Original IP:** Zero textures, meshes, logos, or character likenesses copied from any legacy 2011 commercial game.
- [x] **Historical Accuracy Lock:** 1946 Hanoi French light armor uses the **M8 Greyhound `6×6` Armored Car** (never later-war vehicles); all props obey 1946–1954 material & manufacturing authenticity.
