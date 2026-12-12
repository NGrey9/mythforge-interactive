# Project: 54 — Hill A1 (*Eliane 2*, 1954) Photorealistic Art Bible

| Contract Field | Locked Value (Wave 2 — Art Direction) |
| :--- | :--- |
| **Document Owner** | `photoreal-tech-artist` (`art-pipeline/`) |
| **Theater & Date** | **Hill A1 (*Eliane 2*) — Điện Biên Phủ (Night of May 6 – Dawn of May 7, 1954)** |
| **Visual Identity** | **1954 Combat-Correspondent Raw Lens** — Optical *Bodycam* photorealism, ZERO modern HUD/REC clutter, ZERO fake sepia/B&W filters |
| **Upstream Anchors** | [00-vision-pillars.md](file:///d:/projects/game/design/vision/00-vision-pillars.md), [squad-roster-original.md](file:///d:/projects/game/design/narrative/squad-roster-original.md), [environmental-props-authenticity.md](file:///d:/projects/game/design/narrative/environmental-props-authenticity.md), [blockout-coordinates.json](file:///d:/projects/game/design/levels/blockout-coordinates.json) |
| **Real-Time Target** | **`60 FPS (<= 16.6 ms)`**, **`< 6.0 GB VRAM`**, **`<= 1,500 Draw Calls`**, **`<= 1.2 ms`** Bodycam Post-Process |
| **Budget & Cloud Stack** | **`$0.00` Out-of-Pocket** — UE5 + Fab/Quixel Megascans Free + MetaHuman + Blender 4.2.3+ (Kaggle Cloud `GPU T4 x2`) + Material Maker |

---

## 1. Visual Philosophy: Why Hill A1 Looks Like Real 1954 Footage

Traditional historical shooters fail the *"is this real footage?"* test because they rely on dramatic cinema lighting, clean color-graded palettes, and readable video-game rim lights. **Project: 54** achieves visceral *Bodycam* photorealism through **four optical truths**:

1. **Extreme Dynamic Range Crushing (Sluggish Exposure, Not Cinema Lighting):** Real cameras cannot simultaneously expose a `2000K` storm lantern inside a pitch-black cellar (`EV -2.0`) and an overcast Northwest monsoon dawn (`EV +5.0`). Allowing highlights to clip violently white for `0.5s` and shadows to drop to wet charcoal black is 60% of the photorealism illusion.
2. **Specular Contrast on Wet Surfaces:** After 38 days of siege and monsoon rain, Hill A1 has **zero dry dust**. Rain-slicked red-ochre clay puddles (`Roughness 0.14–0.28`), wet French steel helmets (`Roughness 0.25–0.42`), and oiled rifle receivers catch razor-sharp flare highlights against ultra-matte mud-caked jute burlap (`Roughness 0.85–0.95`) and woven bamboo pith helmets (`Roughness 0.85–0.96`).
3. **Artillery-Stripped Desolation (No Lush Jungle on the Crest):** By May 6, 1954, tens of thousands of artillery rounds had stripped Hill A1's summit to raw churned Northwest red clay, splintered hardwood shoring timbers, twisted 4-point barbed wire, and the charred stump of **`HERO_BANYAN_STUMP` (*Gốc Cây Đa Cụt*)**. Distant valley ridges (*Mường Thanh* skybox vista) retain misty dark-green jungle mountains, anchoring geographic truth without breaking combat silhouette clarity.
4. **Honest Color — NEVER Sepia or Black-and-White:** Color saturation is muted naturally by wet clay, cordite smoke, and overcast scatter — never by an artificial vintage filter. Firelight, muzzle strobes, wet red laterite earth, and cold cyan-grey dawn mist carry full physical chromatic separation.

---

## 2. 4-Act Color Script & Atmospheric Lighting Progression

Every zone maps directly to the **10 `lighting_zones`** defined in [blockout-coordinates.json](file:///d:/projects/game/design/levels/blockout-coordinates.json) (`EV100` targets + `SpeedUp = 1.8` / `SpeedDown = 0.9`).

| Act & Time Compression | Lighting Zones (`blockout-coordinates.json`) | Key Light & Color Temp | Primary Palette (Hex Swatches) | Auto-Exposure (`EV100`) & Optical Mood |
| :--- | :--- | :--- | :--- | :--- |
| **Act 1: Staging Zigzag Trench** (`0:00–2:30`, Night Rain) | `LZ_Act1_StagingTrench`<br>`LZ_Act1_FlareZone` | Overcast storm moon (`7200K`, dim fill) + swaying overhead magnesium parachute flares (`3600K–4500K`) | Storm shadow `#12161D`<br>Wet red clay `#4A281A`<br>Damp clay `#6E3F2B`<br>Flare sodium-amber `#FFAE42` | **`-1.5` ↔ `+2.5`**<br>Deep claustrophobic shadow punctured by slow swaying warm amber-white flare arcs casting hard shifting trench shadows. |
| **Act 2: Outpost Pillbox Breach** (`2:30–6:30`, Storm Flare → Dark Interior) | `LZ_Act2_CraterSlope`<br>`LZ_Act2_PillboxInterior` | Magnesium flare rim (`4200K`) + tracer/muzzle strobe (`2400K`) → Pitch-black wood-sandbag enclosure | Muddy slope `#593221`<br>Wet burlap `#5B4B36`<br>Charred timber `#231E1A`<br>Muzzle orange `#FF7A1F` | **`+2.5` → `-2.0`** *(Bodycam Magic #1)*<br>Breaching the pillbox triggers `SpeedDown 0.9` (`~0.6s` near-blind adaptation) lit only by blinding orange muzzle strobes in cordite haze. |
| **Act 3: 960 kg TNT & Crater** (`6:30–9:00`, Seismic Detonation) | `LZ_Act3_BlastHoldTrench`<br>`LZ_Act3_DetonationFlash`<br>`LZ_Act3_CraterZone` | Deep trench shadow → Transient TNT fireball (`3000K`→`5500K`) → Ember glow + drifting flare smoke | Blast core `#FFF0C2`<br>Burning ember `#D94E1F`<br>Cordite smoke `#2B2A2C`<br>Charred Banyan `#1C1816`<br>Torn flare silk `#CFCAC0` | **`-1.5` → `+4.5`** (`SpeedUp 2.4`) **→ `+2.8`**<br>Blistering sodium-white shockwave blow-out + wet clay clod splash on outer lens rim → haunting orange-smoked crater silhouette of *Gốc Cây Đa Cụt*. |
| **Act 4A: *Hầm Ngầm* Brick Bunker** (`9:00–11:15`, Subterranean CQB) | `LZ_Act4_UndergroundBunker`<br>`LZ_Act4_DawnThreshold` | Single physics-swinging kerosene storm lantern (`HERO_STORM_LANTERN`, `2000K`) + muzzle flashes | Colonial ochre plaster `#9E8254` (soot-darkened `#4D3F2A`)<br>Red clay brick `#6E3526`<br>Lantern amber `#FF8C2B`<br>Deep cellar `#0B0B0D` | **`-2.0` / `-1.8`**<br>Extreme subterranean contrast; shattering the lantern drops the command room to near-zero ambient until dawn light leaks through the West doorway. |
| **Act 4B: Western Dawn Crest** (`11:15–13:30`, Pre-Dawn May 7) | `LZ_Act4_DawnCrest` | Overcast misty monsoon dawn sky (`6500K–7200K`) + low pale horizon break over Mường Thanh valley | Dawn haze `#9EB0B8`<br>Misty cyan-grey `#7C8F99`<br>Distant ridge `#3B494E`<br>Rain-washed clay `#5E3624`<br>Victory flag crimson `#A81E1E` | **`-1.8` → `+5.0`** *(Bodycam Magic #2)*<br>Stepping from `-1.8` cellar into `+5.0` overcast dawn produces **`0.5s` of blinding white-out glare** (`SpeedUp 1.8`), resolving into cold, stark misty cyan-grey realism. |

---

## 3. Zero-HUD Silhouette & Material IFF Calibration (`< 250 ms` Recognition)

Anchored strictly to [squad-roster-original.md](file:///d:/projects/game/design/narrative/squad-roster-original.md): **Project: 54** has **ZERO floating nameplates, ZERO green outlines, and ZERO minimap markers**. Under fisheye distortion, smoke, and dark adaptation, allied vs. enemy combatants MUST read cleanly at **`4–35 meters`** via **4 calibrated physical contrasts**:

### 3.1 Faction PBR Material Calibration Table

| Material Layer | Việt Minh Assault Squad (`ALLY-00`–`ALLY-03`) | French Union Garrison (`FR-01`–`FR-04`) | Technical Art Enforcement Rule |
| :--- | :--- | :--- | :--- |
| **Headgear Silhouette** | **Pith Helmet (*Mũ cối*):** Low conical crown + wide outward brim (`3.5–4.5 cm` overhang) + irregular woven bamboo net & wet fern twigs. | **Steel M1 / Modèle 51 Helmet:** Deep, smooth industrial rounded dome hugging ears/nape *(FR-04 NCO: asymmetric slanted beret)*. | Silhouette silhouette test MUST pass in pure unlit white-on-black alpha pass at `25 m`! |
| **Headgear PBR Specular** | **Ultra-Matte Organic:**<br>`BaseColor`: `#484734` (wet moss-olive)<br>`Roughness`: **`0.85 – 0.96`**<br>`Metallic`: **`0.00`**<br>`Specular`: **`0.25`** | **Rain-Slicked Painted Steel:**<br>`BaseColor`: `#3D4538` (wet steel olive-grey)<br>`Roughness`: **`0.25 – 0.42`** (wet dome!)<br>`Metallic`: **`0.15 – 0.30`** (chipped rim edges)<br>`Specular`: **`0.55`** | **Critical Night Cue:** Under flares/dawn, French steel helmets produce unmistakable curved specular crescents; PAVN pith helmets stay soft matte dark. |
| **Night-Assault IFF Marking** | **Authentic PAVN Night Cloth (*Dải vải trắng đánh đêm*):**<br>- `6 cm` off-white cotton armband on **left bicep**<br>- `10×14 cm` frayed parachute-silk square pinned to **upper back & rear helmet net**<br>- `BaseColor`: **`#C9C3B4`** (mud-speckled)<br>- `Roughness`: **`0.82 – 0.90`**, **`Emissive = 0.0` (STRICTLY NON-GLOWING!)** | **NONE.** Zero pale rear patches or armbands. Uninterrupted camo or dark wet webbing across shoulders and back. | Physically reflects `~3.5×` more ambient flare light than wet olive cloth (`#3D422E`) — instant Zero-HUD ally safety without breaking realism! |
| **Torso Uniform & Bulk** | Muted dark earthy monotone (*áo bông* / *áo trấn thủ* quilted cotton):<br>`BaseColor`: **`#3D422E` – `#4E4735`** (wet)<br>`Roughness`: **`0.80 – 0.92`**<br>Lean silhouette + soft diagonal cloth bandolier. | **TAP 47/53 "Lizard" Camo (*tenue léopard*)**:<br>Bold horizontal stripes (`#2A3B28` / `#69462C` / `#8E8466`) OR lighter wet *Mle 47* khaki (`#7D7259`), `Roughness: 0.72–0.85` + dark wet leather/canvas boxy pouches (`Roughness: 0.45–0.60`). | High-contrast camo striping + boxy Y-straps separate French profiles immediately from PAVN dark monotone. |
| **Lower Body & Footwear** | Narrow rolled muddy trousers / puttees (*xà cạp*) + dark rubber tire sandals (*dép cao su*, `Roughness 0.55`). | Heavy bloused paratrooper trousers tucked into chunky leather combat boots (*brodequins*, `Roughness 0.35–0.50` wet leather). | Clear low-angle identification beneath bunker gaps and duckboards. |

### 3.2 Weapon Viewmodel Material Standards (First-Person Close-Up Fidelity)
Because the Bodycam chest/collar mount (`Z = 142 cm`, `Right = +8 cm`) holds the weapon prominently in lower-right screen space, viewmodel shaders receive Hero Material attention (`2K` ORM + Detail Normal):
- **Oiled Hardwood Stocks (`WPN_MosinM44`, `WPN_PPSh41`, `WPN_MAS36`):** Deep lacquered/weathered birch & walnut (`#472A18`–`#5D3820`), `Roughness 0.38–0.62` (sweat-polished grip areas `0.34`, scratched stock heel `0.72`), subtle rain bead micro-normal.
- **Stamped & Blued Steel (`WPN_MAT49`, `WPN_PPSh41` shroud, `Mosin` receiver):** Dark gunmetal blued steel (`#24272B`, `Metallic 0.85–0.92`, `Roughness 0.28–0.48`), bright edge wear on bolt handles & charging slots (`#7D8288`, `Roughness 0.22`), matte black cordite muzzle soot mask (`Roughness 0.88`, `Metallic 0.15`).
- **Mud & Rain Wetness Accumulation:** Dynamic material parameter (`WeaponWetness [0–1]`, `WeaponMud [0–1]`) triggered when crawling prone in Act 3 crater or surviving the 960 kg blast!

---

## 4. Environment Master Material & World-Space Wetness Architecture

To unify **100% Free Fab/Quixel Megascans** with custom **Blender 4.2+** modular kits without breaking the `< 6.0 GB VRAM` and `<= 1,500 Draw Calls` budgets, ALL Hill A1 environment assets derive from a single parent Master Material: **`M_HillA1_EnvMaster`**.

### 4.1 Canonical Surface PBR Reference Matrix (Aligned with `blockout-coordinates.json`)

| `material_tag` (Blockout & Ballistics) | Albedo Range (Linear-Safe sRGB) | Roughness (Dry → Wet) | Metallic | Key Physical & Visual Traits |
| :--- | :--- | :--- | :--- | :--- |
| `Clay_Mud` | `#6E3F2B` (damp) → **`#4A281A`** (soaked) | `0.68` → **`0.18 – 0.32`** | `0.00` | Northwest Vietnam iron-rich red laterite clay; pooled puddles drop `Roughness` to **`0.06`** with flat Z-up water ripples. |
| `Sandbag_Wet` / `WetMudSandbag` | `#7A674C` (upper burlap) → `#432B1D` (mud base) | `0.92` → **`0.78`** | `0.00` | Coarse woven jute weave normal; bottom `35 cm` saturated with world-space red clay gradient; 20% burst variants leak `Clay_Mud`. |
| `Wood_Timber` / `Wood_Thick` / `Wood` | `#4E3B2B` (raw log) / `#231E1A` (charred Banyan) | `0.78` → **`0.42 – 0.55`** | `0.00` | Bark-stripped tropical hardwood logs; wet sheen along top horizontal grain; splintered bright-ochre inner fibers (`#8F6D48`) on fresh bullet impacts. |
| `Wood_Medium` / `Wood_Thin` | `#6B5439` (pine crate / split bamboo) | `0.75` → **`0.48`** | `0.00` | Stenciled French/PAVN markings (`7,5 MM`, `TNT 10 KG`) via deferred decal or alpha mask; split bamboo duckboards half-submerged in mud. |
| `Brick_Masonry` / `ColonialBrick` | Plaster `#9E8254` (soot `#4D3F2A`) + Brick `#6E3526` | `0.85` → **`0.55 – 0.70`** | `0.00` | Pre-war French colonial cellar walls inside *Hầm Ngầm*; vertex-painted moss, water seepage streaks (`Roughness 0.25` damp drips), and gunpowder scorch marks. |
| `BunkerConcrete` | `#636562` (damp `#3D403E`) | `0.82` → **`0.52`** | `0.00` | Rough board-formed concrete lintels & reinforcement slabs; chips pale concrete dust on 7.62mm ricochets. |
| `CorrugatedIron` / `Corrugated_Steel` | Galvanized `#64696C` + Rust `#5C3422` | `0.38` (zinc) / `0.78` (rust) | `0.82` (zinc) / `0.15` (rust) | Sinusoidal corrugated pillbox roof sheets ripped by blast; specular wet rain streaks + bright bullet-hole metallic rim. |

### 4.2 World-Space Wetness & Red-Clay Blending Rules (`M_HillA1_EnvMaster`)
- **Porosity Darkening Equation:** For porous materials (`Clay_Mud`, `Sandbag_Wet`, `Wood_Timber`, `Brick_Masonry`), increasing `GlobalRainWetness` (`0.0 → 1.0`, driven via `MPC_HillA1_Weather`) multiplies BaseColor by `lerp(1.0, 0.45, Wetness * Porosity)` and pulls Roughness toward `0.18–0.38`, creating immediate photorealistic dark rain soak without extra texture memory.
- **Triplanar / Z-Height Mud Splash Mask:** Every trench wall, sandbag, timber post, and crate automatically blends `Clay_Mud` upward from the local floor elevation (`0–45 cm`, modulated by world-space macro noise) so modular assets never look "pasted" onto the ground.
- **Zero-Cost Clutter via PBR Decals:** Spent brass casings (`7.5×54mm`, `7.62×54mmR`, `9×19mm`), bent 5-round clips, bootprints, blood/mud smears, and blast scorch rings are projected via **Deferred Mesh/DBuffer Decals** (`Roughness + Normal + Albedo`) at near-zero polygon cost.

---

## 5. Dual Lighting Profiles (Showcase vs. 60 FPS Playable)

To serve both **Epic MegaGrants trailer capture** and **rock-solid 60 FPS gameplay on mid-range 8 GB VRAM Steam PCs**, Project: 54 ships with two explicit, verified UE5 lighting profiles sharing the exact same art assets and Bodycam shader parameters:

| Subsystem | **Profile A: Lumen Showcase** *(MegaGrants Trailer / RTX 3070+)* | **Profile B: 60 FPS Baked Lightmass Hybrid** *(Steam Demo Default / 8 GB GPU)* |
| :--- | :--- | :--- |
| **Global Illumination (GI)** | **UE5 Lumen Dynamic GI** (Software Ray Tracing on Distance Fields, `FinalGatherQuality = 1.0`) | **GPU Lightmass Baked Indirect GI** (2 separate lighting scenarios or sub-level sky swap for Night vs. Dawn Crest) + **Static SkyLight Indirect** |
| **Reflections** | Lumen Reflections (`HitLighting = Surface Cache`) | **Screen-Space Reflections (SSR)** + **6 Box/Sphere Reflection Captures** (calibrated per trench/bunker/crest zone) |
| **Shadows** | **Virtual Shadow Maps (VSM)** (`r.Shadow.Virtual.Enable 1`) | **Cascaded Shadow Maps (CSM, 3 cascades)** + **Distance Field Shadows (DFS)** + **Capsule Shadows** on soldiers |
| **Ambient Occlusion** | Lumen Short-Range AO | **Distance Field AO (DFAO)** + **GTAO / SSAO** (half-res) |
| **Dynamic Combat Lights** | Movable Parachute Flare Point Lights (shadow-casting), Storm Lantern (`2000K`, shadow-casting), Muzzle Flash Lights (non-shadow-casting `0.06s` bursts) | Same Parachute Flare Lights (1 active shadow-caster max), Storm Lantern (`2000K`, 1 shadow-caster in *Hầm Ngầm*), non-shadow Muzzle Lights (`<= 2` active) |
| **Atmosphere & Fog** | Volumetric Fog (`GridPixelSize = 8`, `64` slices) + Local Niagara Cordite Smoke Volumes | Exponential Height Fog + Lightweight Volumetric Fog (`GridPixelSize = 16`, `48` slices) + Billboard/Flipbook Smoke Cards |
| **Upscaling & AA** | **TSR Quality** (`r.ScreenPercentage 75`) | **TSR Quality / AMD FSR 2.2 Quality** (`r.ScreenPercentage 67–75`) |
| **Target GPU Frame Time (1080p)** | `12.5 – 15.8 ms` on RTX 3070 / 4060 Ti | **`11.0 – 14.5 ms` (`65–90 FPS`, `1% low >= 50 FPS`)** on RTX 3060 / RX 6600 (8 GB) |
| **Visual Parity** | 100% Reference Photorealism | **~90–93% Visual Parity** — preserves the exact Auto-Exposure blowout, wet specular helmet glint, flare contrast, and Bodycam lens feel at **~1.8–2.0× frame rate!** |

### Seamless Night-to-Dawn Lighting Swap (Act 4 Bunker Trick)
Because *Hầm Ngầm* (`X: 9,550–11,450 cm`) is **100% light-sealed**, Profile B avoids expensive dynamic sky-relight cost by storing **two lightweight Baked Lightmass sub-levels**:
- `LVL_Lighting_NightFlare` (Acts 1–3 exterior night storm + flare ambient bounce).
- `LVL_Lighting_DawnCrest` (Act 4B overcast cyan-grey dawn `EV +5.0`).
When the player crosses `X = 10,400 cm` inside the dark Central Bunker Hallway, the engine silently unloads `NightFlare` and loads `DawnCrest` in `< 2 ms` — delivering a 100% continuous single-take dawn breach at 60 FPS!

---

## 6. Strict 1954 Historical Authenticity & Visual QA Gate

Any environment prop, material, or lighting pass violates the Art Bible and **MUST FAIL QA** if it contains:
1. **Modern Digital Overlays Enabled by Default:** `REC`, red blinking dot, battery icon, or 2024 digital timecode MUST be `OFF` by default (`1954 Raw Lens` standard; optional toggle only in Settings).
2. **Artificial Sepia / B&W / VHS Glitch Filters:** Strictly prohibited.
3. **Post-1954 Props or Synthetic Materials:** Zero blue plastic tarps, zero plastic jerrycans, zero razor-blade concertina wire (twisted 4-point barbed wire only!), zero Euro-pallets, zero modern aluminum soda pull-tab cans.
4. **Intact Lush Jungle Canopy on Hill A1 Combat Crest:** Upper Hill A1 (`X > 3,300 cm`) MUST read as artillery-stripped red clay, splintered timber, burst burlap sandbags, and shattered stumps.
5. **Broken Zero-HUD IFF Contrast:** If a PAVN pith helmet reflects sharp glossy specular (`Roughness < 0.80`) OR a French M51 steel helmet is too matte (`Roughness > 0.50`) OR the PAVN white night-IFF cloth uses `Emissive > 0.0`, fail the material immediately!
