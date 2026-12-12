# Project: 54 — Spatial Metrics, Muzzle-Clearance & Auto-Exposure Contract (UE5 Centimeters)

| Contract Field | Locked Specification (Wave 1B — P0 QA Gate) |
| :--- | :--- |
| **Document Owner** | `battlefield-level-designer` (`design/levels/`) |
| **Unit & Coordinate System** | **UE5 Centimeters (`cm`)**, Z-Up (`100 cm = 1.0 m`). For Kaggle Blender import: `meters = cm / 100.0`. |
| **Camera Anchor Standard** | **1954 Combat-Correspondent Raw Lens** (`Harness Bodycam = 142 cm`, `ADS Eye = 165 cm`, `Standing Muzzle = 132 cm`) |
| **Primary Consumers** | `fps-gameplay-programmer`, `tactical-ai-programmer`, `photoreal-tech-artist`, `fps-qa-performance-auditor` |
| **Companion Files** | [01-hill-a1-trench-layout.md](file:///d:/projects/game/design/levels/01-hill-a1-trench-layout.md), [blockout-coordinates.json](file:///d:/projects/game/design/levels/blockout-coordinates.json) |

---

## 1. Bodycam Character, Camera & Muzzle Metrics (Binding Contract)

In **Project: 54**, every projectile spawns physically from the **3D weapon muzzle socket (`MuzzleSocket`)** — NEVER from camera center or eye center. Therefore, every vertical obstacle in the level MUST be mathematically calibrated against the exact character dimensions locked in [00-vision-pillars.md](file:///d:/projects/game/design/vision/00-vision-pillars.md) and `tactical-cqb-trench-level-design`:

| Character / Optical Metric | Locked Value (`cm`) | Lateral Offset (`cm`) | Engineering & Gameplay Reason |
| :--- | :--- | :--- | :--- |
| **Standing Character Height** | **`180 cm`** | `0` | True human proportion matching Quixel Megascans timber, crates, and colonial doorways. |
| **Standing True Eye Height (ADS)** | **`165 cm`** | `0` | Iron-sight alignment axis during ADS (`0.18–0.24s` smooth blend from harness camera). |
| **Harness Bodycam Mount (Default)** | **`142 cm`** | **`+8 cm` Right** | Upper-chest/clavicle combat-correspondent lens mount. Frames weapon receiver & hands authentically while staying well clear of `105–115 cm` low cover. *(Helmet-side reference: `158 cm` if ever tested).* |
| **Standing Muzzle Height (Hipfire)** | **`132 cm`** | `+8 cm` Right | **CRITICAL CLEARANCE FLOOR:** Every low cover obstacle MUST stay strictly `<= 115 cm` so hipfire bullets clear cover by **`+17 to +27 cm`**! |
| **Standing Muzzle Height (ADS)** | **`162 cm`** | `0` | Aligned directly beneath `165 cm` ADS eye along mechanical iron sights (`+47 to +57 cm` over `105–115 cm` cover). |
| **Crouch Total Height** | **`118 cm`** | `0` | Sits cleanly protected behind `110–115 cm` low cover (only `3–8 cm` helmet crown if upright, fully concealed when leaning/tucked). |
| **Crouch Eye Height** | **`105 cm`** | `+6 cm` Right | Completely below `110–115 cm` sandbag/berm crest — player MUST lean (`Q/E`), stand, or step onto a `45 cm` firing step to fire. |
| **Crouch Muzzle Height** | **`92 cm`** | `+6 cm` Right | Safely blocked by `105–115 cm` low cover (prevents crouch-camping head-glitches over solid walls!). |
| **Prone Total Height / Eye / Muzzle** | **`45 cm` / `32 cm` / `26 cm`** | `+4 cm` Right | Shell-crater crawl survival & interactive 960 kg TNT blast protection in Act 3. |
| **Tactical Lean Offset (`Q / E`)** | **`±28 cm` Lateral** | `±22°` Roll | Allows clean peek-firing around `>= 210 cm` high cover corners, doorways, and trench traverses. |
| **Character / AI Capsule** | **`Radius = 34 cm`** (`68 cm` dia) | `Half-Height = 90 cm` | Drives strict minimum NavMesh doorway (`>= 110 cm`) and trench (`>= 135 cm`) clearances. |

---

## 2. Cover, Trench & Fortification Metrics (Anti-Wall-Shoot Proof)

### 2.1 Strict Architectural Dimensions Table

| Structural Category | Locked Metric (`cm`) | JSON `role` Tag(s) | QA Audit Status (`P0` / `P1`) |
| :--- | :--- | :--- | :--- |
| **Low Cover (Sandbags / Mud Mounds / Timber Barricades / Interior Baffles)** | **Strictly `105 – 115 cm`** *(Target: `110 cm`)* | `low_cover_sandbag`, `low_cover_mud_mound`, `low_cover_timber_barricade` | **P0 BLOCKER** if any `low_cover` is `< 105` or `> 115`, or if any barrier sits in the forbidden **`120 – 145 cm`** wall-shoot zone! |
| **High Cover (Walls / Pillars / Bunker Masonry / Banyan Stump)** | **`>= 210 cm`** *(Built: `220 – 260 cm`)* | `high_cover_brick`, `high_cover_timber`, `high_cover_landmark_banyan` | Full standing concealment (`+30 to +80 cm` above `180 cm` head); supports `±28 cm` Lean Q/E. |
| **Main Assault & Branch Trenches (*Giao Thông Hào / Hào Nhánh*)** | **Width `>= 135 cm`** *(Built: `150 – 200 cm`)* × **Depth `195 cm`** | `trench_floor`, `trench_wall_clay` | **P0 BLOCKER** if width `< 135 cm` (`< 3.97× AgentRadius 34 cm`). Depth `195 cm` hides `180 cm` standing soldier by `+15 cm`. |
| **Trench Fire Bay (*Ụ Bắn*)** | **Width `190 – 200 cm`** (`50 cm` step + `140–150 cm` bypass) | `firing_step`, `trench_berm_base`, `low_cover_sandbag` | Guarantees AI squadmates pass smoothly behind a player shooting from the firing step without body-blocking! |
| **Firing Step (*Bậc Đứng Bắn*)** | **`45 cm` high × `50 cm` deep** | `firing_step` | Lifts standing soldier feet to `+45 cm` (`head = 225 cm`, `hipfire muzzle = 177 cm`, `ADS eye = 210 cm`). |
| **Fire-Bay Front Parapet (In Front of Firing Step)** | **`45 cm` berm base + `110 cm` sandbag crest = `155 cm` total** | `trench_berm_base` (`45 cm`) + `low_cover_sandbag` (`110 cm`) | **EXACT CLEARANCE PROOF:** Relative to feet on `+45 cm` firing step, crest height = **`110 cm`** → standing hipfire muzzle (`177 cm`) clears parapet by **`+22 cm`**! Zero dirt-shooting! |
| **Pillbox & Bunker Doorways** | **Width `>= 110 cm`** *(Built: `120 – 140 cm`)* × **Height `230 cm`** | Open void between `high_cover_*` walls (`penetrable_wood_door` at Pillbox rear) | **P0 BLOCKER** if width `< 110 cm`. `120 cm` = `3.53× AgentRadius 34 cm` → jam-free CQB & squad NavMesh. |
| **Underground Bunker Hallway (*Hầm Ngầm*)** | **Width `220 – 280 cm`**, **Ceiling `260 cm`** | `high_cover_brick`, `bunker_roof` | Tight CQB tension + harsh brick slapback acoustics while permitting 2-lane combat maneuver. |
| **Bunker Firing Slit (*Lỗ Châu Mai*)** | **`90 cm` wide × `35 cm` tall**, centered at **`~130 cm`** (`Z_local: 112 → 147 cm`) | `low_cover_sandbag` sill (`112 cm`) + open void (`35 cm`) + `bunker_slit_lintel` (`93 cm`) | Lower sill (`112 cm`) is strictly inside `[105, 115]`; standing muzzle (`132 cm`) sits dead-center (`+20 cm` over sill, `-15 cm` below lintel) so firing out NEVER clips timber! |

### 2.2 Mathematical Proof: Why `105 – 115 cm` Eliminates Wall-Shooting & Head-Glitching

```text
VERTICAL CLEARANCE DIAGRAM (UE5 cm — Standing on Flat Floor vs. Trench Firing Step)

  FLAT GROUND / CRATER / BUNKER FLOOR (Z_local = 0)        TRENCH FIRE BAY (Floor = 0, Step = +45 cm)
  --------------------------------------------------       --------------------------------------------------
  180 cm --- [Head Top]                                    225 cm --- [Head Top on Firing Step]
  165 cm --- (O) ADS Eye                                   210 cm --- (O) ADS Eye
  162 cm --- === ADS Muzzle (+52 cm over 110cm)            207 cm --- === ADS Muzzle (+52 cm over 155cm)
  142 cm --- [C] Harness Bodycam                           195 cm --- ### Main Traverse Wall (Adjacent) ###
  132 cm --- === Hipfire Muzzle (+22 cm CLEAR!)            187 cm --- [C] Harness Bodycam
  ---------- ~~~ FORBIDDEN ZONE: 120-145 cm ~~~            177 cm --- === Hipfire Muzzle (+22 cm CLEAR!)
  115 cm --- === MAX LOW COVER CEILING ===                 155 cm --- [=== 110 cm Sandbag Crest ===] (top)
  110 cm --- [=== TARGET LOW COVER ===]                    150 cm --- (crouch eye on step: PROTECTED)
  105 cm --- (o) Crouch Eye (PROTECTED!)                    45 cm --- [=== 45 cm Berm Base / Firing Step ===]
   92 cm --- === Crouch Muzzle (BLOCKED -> No Glitch!)       0 cm --- ================= Trench Floor =========
    0 cm --- ================= Ground =================
```

**Verification Formula (Automated QA Check):**
$$\text{MuzzleClearance}_{\text{hipfire}} = Z_{\text{muzzle,stand}} - H_{\text{cover,rel}} = 132\text{ cm} - [105..115]\text{ cm} = [+17\text{ cm} .. +27\text{ cm}] > 0$$
$$\text{CrouchProtection} = H_{\text{cover,rel}} - Z_{\text{eye,crouch}} = [105..115]\text{ cm} - 105\text{ cm} = [0\text{ cm} .. +10\text{ cm}] \ge 0$$

---

## 3. AI NavMesh, Movement & Ballistic Cover Alignment

### 3.1 UE5 Recast NavMesh Calibration (`tactical-ai-programmer`)
- **`AgentRadius`:** `34.0 cm` (`diameter = 68.0 cm`)
- **`AgentHeight`:** `180.0 cm` (crouch nav-link clearance `125 cm`, though all walkable portals in Hill A1 are `230 cm` tall!)
- **`AgentMaxStepHeight`:** `46.0 cm` (allows smooth seamless stepping onto `45 cm` firing steps without jump animation glitches; every adjacent terraced `trench_floor` transition in `blockout-coordinates.json` is strictly **`<= 40.0 cm`** rise (`20–40 cm` solid earth/masonry steps, `60 cm` thick slabs) so UE5 Recast NavMesh compiles into **1 continuous walkable surface** across all 4 Acts with zero cliffs or hollow stair slits!)
- **`AgentMaxSlope`:** `28.0°` (all uphill terraced climbs between Acts 1→4 average `<= 22°`).
- **Zero-Gap Cover Grounding Rule (`P0-01` Lock):** Every `low_cover*` primitive sits strictly flush on its supporting `trench_floor` or `trench_berm_base` (`|z_bot - floor_top| == 0.0 cm`), guaranteeing exact `[105, 115] cm` effective height above walkable terrain (zero buried or floating cover).
- **Zero-Gap Foundation Lock (`P0-02` Lock):** `A4_Bunker_WestS/N` sit flush atop the solid `200 cm` thick `A4_Bunker_Ramp_T06` masonry landing (`Z: 950..1150`), sealing the `100 cm` under-wall gap while keeping `DOOR_8` threshold elevation at `Z = 1150 cm`.
- **Minimum Passage Ratios Verified:**
  - Narrowest Doorway (`120 cm`) ÷ `AgentRadius (34 cm)` = **`3.53×`** (exceeds `3.0×` anti-jam standard; exceeds `110 cm` minimum by `+10 cm`).
  - Narrowest Trench (`150 cm`) ÷ `AgentRadius (34 cm)` = **`4.41×`** (exceeds `135 cm` minimum by `+15 cm`).
  - Fire Bay Bypass Behind Shooter (`140–150 cm`) ÷ `AgentRadius (34 cm)` = **`4.12–4.41×`** (zero squadmate traffic jams!).

### 3.2 Ballistic Wall-Thickness Contract (Aligned with Master GDD Section 6.1)
Every primitive in `blockout-coordinates.json` includes a `material_tag` mapped directly to `gunplay-ballistics-designer`'s penetration matrix and `environmental-props-authenticity.md`:

| `material_tag` | Physical Thickness in Map | `Mosin M44` (`7.62×54mmR`) | `MAT-49` (`9×19mm`) / `PPSh-41` (`7.62×25mm`) | Tactical Role on Hill A1 |
| :--- | :--- | :--- | :--- | :--- |
| **`Wood_Timber`** (`A2_Pillbox_WoodDoor`) | **`20 cm`** | **PENETRATES (`<= 25 cm`)** | Blocked (`> 8–12 cm`) | Rewards `Mosin M44` flankers in Act 2 Route B to wall-bang the pillbox rear door! |
| **`Wood_Thick`** (`HERO_BANYAN_STUMP`, Pillbox structural beams) | **`>= 50 cm` / `150 cm` dia** | **BLOCKED** | **BLOCKED** | 100% reliable hard cover & Zero-HUD landmark. |
| **`Sandbag_Wet`** (All `low_cover_sandbag` & Pillbox outer walls) | **`50 – 70 cm`** (`>= 30 cm`) | **BLOCKED** | **BLOCKED** | Guarantees zero unfair bullet-through-cover exploits (`P0` ballistic rule). |
| **`Clay_Mud`** (Trench walls & crater mud mounds) | **`40 – 150 cm`** | **BLOCKED** | **BLOCKED** | Reliable trench & crater cover with mud-spray impact VFX. |
| **`Brick_Masonry`** (*Hầm Ngầm* walls) | **`40 cm`** | **BLOCKED** | **BLOCKED** | Indestructible colonial bunker walls casting plaster/brick dust decals & heavy acoustic occlusion. |
| **`Corrugated_Steel`** (Crater decorative sheets) | **`2 – 4 cm`** | **PENETRATES** | **PENETRATES** | Visual concealment only — bright sparks & sharp metallic pings! |

---

## 4. Auto-Exposure Contrast Choreography (`EV -2.0/-1.8` ↔ `EV +5.0`)

Per [00-vision-pillars.md](file:///d:/projects/game/design/vision/00-vision-pillars.md), Project: 54's signature *Bodycam* visual realism is achieved through **Sluggish Auto-Exposure** (`PostProcessVolume` Histogram metering, `Min EV100 = -2.0`, `Max EV100 = +5.5`, **`Speed Up = 1.8`**, **`Speed Down = 0.9`**). Every zone below is explicitly bounded in `blockout-coordinates.json` under `lighting_zones`:

| Zone ID (`blockout-coordinates.json`) | Act & Location | Zone Type | Target `EV100` | `Speed Up` / `Speed Down` | Primary Light Source(s) | Optical Gameplay Effect |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`LZ_Act1_StagingTrench`** | Act 1 (`X: 400–3350`) | `dark_exterior_trench` | **`-1.5`** | `1.8 / 0.9` | Overcast night monsoon sky + distant artillery horizon flash | Wet red-clay specular sheen, moody silhouette framing of squadmates & sap tunnel. |
| **`LZ_Act1_FlareZone`** | Act 1–2 Slope Overhead (`X: 2000–5200`) | `flare_lit_exterior` | **`+2.5`** *(cycles `-1.0 ↔ +2.5`)* | `1.8 / 0.9` | Swaying French magnesium parachute flare (`6500K` cold glare) | Long swinging trench shadows; exposes player if standing above `195 cm` rim. |
| **`LZ_Act2_CraterSlope`** | Act 2 Route A & B (`X: 3200–6050`) | `flare_lit_exterior` | **`+2.5`** | `1.8 / 0.9` | Parachute flare + Pillbox muzzle tracers | High-contrast night exterior priming eyes before Pillbox breach. |
| **`LZ_Act2_PillboxInterior`** | Act 2 Pillbox (`X: 5200–6000`) | **`dark_interior`** | **`-2.0`** | `1.8 / 0.9` | Pitch-dark cordite smoke + slit backlight + gun flashes | **BODYCAM MAGIC #1:** `EV +2.5 → -2.0` (`Δ = 4.5 stops`) creates **`~0.6s` dark adaptation blindness** on entry! |
| **`LZ_Act3_BlastHoldTrench`** | Act 3 Holding Trench (`X: 6000–6950`) | `dark_exterior_trench` | **`-1.5`** | `1.8 / 0.9` | Dark deep trench rim + mortar horizon sparks | Intimate dread before 960 kg ignition. |
| **`LZ_Act3_DetonationFlash`** | Act 3 Blast Epicenter (`X: 6800–9200`) | `transient_flash` | **`+4.5`** *(1.2s decay)* | `2.4 / 0.9` | Subterranean 960 kg TNT eruption + rising embers | Seismic `0.45s` over-exposure surge synced with mud lens splatter & `Tinnitus`. |
| **`LZ_Act3_CraterZone`** | Act 3 Crater & Banyan (`X: 6950–9550`) | `flare_lit_exterior` | **`+2.8`** | `1.8 / 0.9` | Harsh overhead flare piercing wet cordite smoke | Silhouettes `HERO_BANYAN_STUMP` (*Gốc Cây Đa Cụt*) starkly against smoking mud. |
| **`LZ_Act4_UndergroundBunker`** | Act 4A *Hầm Ngầm* (`X: 9550–11450`) | **`dark_interior`** | **`-2.0` (halls) / `-1.8` (cmd)** | `1.8 / 0.9` | Single swinging `2000K` `HERO_STORM_LANTERN` + muzzle flashes | Extreme claustrophobic darkness priming the iris wide open for the Dawn Exit! |
| **`LZ_Act4_DawnThreshold`** | Act 4B West Exit Portal (`X: 11350–11650`) | **`transition_threshold`** | **`-1.8 → +5.0`** | **`1.8 / 0.9`** | Narrow `120 × 230 cm` portal opening onto overcast dawn sky | **BODYCAM MAGIC #2:** **`Δ = 6.8 stops`** (`EV -1.8 → +5.0`) triggers **`~0.50s` blinding white-out glare** on summit exit! |
| **`LZ_Act4_DawnCrest`** | Act 4C Western Summit (`X: 11450–13500`) | **`bright_exterior`** | **`+5.0`** | `1.8 / 0.9` | Cold desaturated May 7 overcast monsoon dawn mist (`5800K`) | Raw archival daylight photorealism overlooking Mường Thanh valley! |

### 4.1 Optical Safety & Anti-Frustration Guardrails (QA P0)
1. **Zero Unfair White-Out Deaths:** At `LZ_Act4_DawnThreshold`, enemy crest AI enforce `tactical-squad-ai-and-cover`'s **First-Shot Warning Spread (`±3.5°`)** during the first `1.0s` while the player's Auto-Exposure recovers (`0.50s`), AND `A4_Crest_ExitSandbag` (`110 cm` tall) sits directly `300 cm` ahead of the portal for immediate dive-to-cover reflex!
2. **Zero Pitch-Black Softlock:** Even if the player shoots out `HERO_STORM_LANTERN` inside *Hầm Ngầm*, subtle moonlight/dawn bounce shafts through the `120 cm` Western Exit and ceiling ventilation slits maintain a readable minimum `0.02 lux` ambient floor so geometry silhouettes remain navigable without a modern tactical flashlight (which would be anachronistic for 1954 regular infantry!).
3. **Photosensitivity & Motion-Sickness Guard:** No flickering lantern or muzzle-flash ambience oscillates at dangerous `3–30 Hz` full-screen strobe rates; lantern sway uses smooth damped harmonic oscillation (`~0.65 Hz`), and all lens distortion/head-bob remains governed by the P0 Comfort Menu (`0%–100%` Fisheye, `15%–100%` Camera Stability).

---

## 5. Automated QA Checklist (Self-Audit Summary)

- [x] **Playable Footprint:** `13,500 cm × 8,500 cm` (`<= 14,000 × 9,000 cm` verified).
- [x] **Standing / Bodycam / Muzzle Alignment:** `180 / 165 / 142 / 132 cm` locked across all specs.
- [x] **Low Cover Compliance:** 100% of `low_cover_*` primitives in `blockout-coordinates.json` strictly within **`[105, 115]` cm**; zero barriers in `[120, 145]` cm.
- [x] **Trench & Firing-Step Math:** `>= 150 cm` width (`>= 135 cm`), `195 cm` deep traverse walls, `45 cm × 50 cm` firing steps paired with `45 + 110 = 155 cm` front breastwork (`+22 cm` standing hipfire muzzle clearance!).
- [x] **Doorway Clearance:** 100% of doorways `120 – 140 cm` wide × `230 cm` tall (`>= 110 cm` verified).
- [x] **Bunker Firing Slit:** `90 × 35 cm` opening at `Z_local 112 – 147 cm` (center `129.5 ≈ 130 cm`, lower sill `112 cm`).
- [x] **Auto-Exposure Extremes:** Explicit `-2.0 / -1.8 EV` ↔ `+2.5 / +5.0 EV` portals mapped with exact `bounds_min`/`bounds_max`.
