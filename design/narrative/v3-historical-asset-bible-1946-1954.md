# Project: 54 — V3 Historical Asset & Set-Dressing Bible (1946–1954)

> **Document Owner:** `historical-narrative-director` (`design/narrative/v3-historical-asset-bible-1946-1954.md`)  
> **Primary Consumers:** `photoreal-tech-artist`, `ue5-animation-physics-architect`, `gunplay-ballistics-designer`, `hardcore-bodycam-player`  
> **Locked Scope:** **Phase 3A** (`Hill A1 Shot 1: Hầm Ngầm → Bình Minh 07/05/1954`) · **Phase 3B** (`Hill A1 Wet Trench & 960 kg TNT`) · **Chapter 2** (`Hanoi 1946 Phố Hàng Đào & Wall Breach`)  
> **Concept Parity Anchors:** `concept_01_hill_a1_bunker_dawn.jpg` · `concept_02_hill_a1_night_trench.jpg` · `concept_03_hanoi_1946_hang_dao.jpg` · `concept_04_hanoi_1946_wall_breach.jpg`  
> **Commercial IP & Legal Status:** **100% Original IP (MythForge Interactive)** grounded solely in public historical heritage of the First Indochina War (1946–1954). Zero names, lines, layouts, or trademarks borrowed from any prior commercial video game. Compliant with V3 Clean-Room (`$0.00` CC0 / CC-BY 4.0 / Fab Standard Free / MPFB2 / TripoSG MIT).

---

## 1. Historical Weapons Reference (1954 Hill A1 — Phase 3A & 3B)

### 1.1 Hero 1P Weapon — Mosin-Nagant M44 Carbine (1954 Phase 3A Primary)

Issued widely to regular PAVN divisions (*Đại đoàn 316 / 312*) by spring 1954 (Soviet M44 & Chinese Type 53 pattern). Must pass **100% ADS Iron-Sight Close-Up Gate** under a crisp **`6.4 mm` Bodycam sensor** (zero DSLR blur on receiver/hands).

| Inspection Feature | Museum-Grade Specification (Mandatory 1:1) | Instant `[VETO-WEAPON]` Fail Trap |
| :--- | :--- | :--- |
| **Overall & Barrel Dimensions** | **OAL: `1,016 mm`** (`101.6 cm`) · **Barrel: `514 mm`** (`51.4 cm`) · Caliber: **`7.62×54mmR`** (`820 m/s`, ~20 RPM). Compact carbine silhouette clearly shorter than an M91/30 rifle. | Oversized full-length 1,232 mm rifle or stubby toy proportions. |
| **Receiver & Bolt Assembly** | Round-top WWII-era steel receiver with milled stripper-clip guide bridge; **straight horizontal bolt handle** protruding perpendicular (`90°`) to the right side terminating in a **spherical round knob**; cylindrical striated **cocking piece** protruding cleanly at the rear tang. | Turned-down sniper bolt handle, modern cylindrical tube bolt, or welded static receiver missing bolt raceway seam. |
| **Magazine (CRITICAL)** | **Flush 5-round internal fixed box magazine** sitting neatly inside the wooden stock belly ahead of the trigger guard (subtle blued steel floorplate flush with wood line; top-loaded via 5-round steel stripper clips). | **ANY protruding detachable box magazine under the stock** (instant historical disqualification!). |
| **Iron Sights (ADS 1:1)** | **Front:** Circular **hooded globe protector** enclosing a vertical cylindrical post on a dovetailed base (`FrontSightSocket`). **Rear:** Sliding **tangent leaf sight** with graduated notch bar (`100–1,000 m`) mounted forward of the receiver on the barrel shank (`RearSightSocket`). | Missing front sight hood, modern Picatinny rail, generic U-block, or misaligned `RearSightSocket → FrontSightSocket` line of sight. |
| **Side-Folding Bayonet** | Permanently hinged **cruciform (4-flute) spike bayonet** mounted on a collared lug on the **right side of the barrel near the muzzle**. Folded rearward neatly into a carved stock groove along the right forend in `Shot 1` (optional deployed forward state in trench melee). | Missing right-side bayonet/hinge collar, flat knife-blade bayonet, or bayonet mounted underneath like an SKS. |
| **Stock, Bands & Sling** | One-piece oiled **birch or walnut** stock with twin finger grooves, separate full-length upper wooden handguard, **two pressed-steel spring-retained barrel bands**, oval stamped sling slots with steel escutcheons, and a dull olive-tan coarse **canvas sling** with dark leather dog-collar loops. | Glossy orange/plastic varnish, modern synthetic/polymer grip, or smooth wood lacking grain, scratches, and hand-oil darkening. |
| **PBR Surface & Rigging** | **Steel:** Worn cold-blued steel (`Linear Albedo 0.04–0.08`, `Metallic 0.85–0.95`, `Roughness 0.28–0.48`) with silvered high-wear edges on bolt knob/receiver, oil sheen, and micro-raindrops. **Wood:** Satin-matte oiled grain (`Roughness 0.42–0.65`, damp darkening near barrel bands). **Rig:** Separate `BoltBone`, `MagBone`, `TriggerBone` + all 8 sockets (`GripSocket_L/R`, `RearSightSocket`, `FrontSightSocket`, `MuzzleSocket`, `EjectSocket`, `BoltHandleSocket`, `MagWellSocket`). | Plastic uniform roughness, unrigged static bolt, or 1P fingers clipping forend/trigger guard. |

### 1.2 Phase 3B Additional 1954 Weapons (Quick Ground-Truth Matrix)

| Weapon ID | Historical Hardware & Visual Identifiers | Ballistic Anchor | Anachronism Blacklist |
| :--- | :--- | :--- | :--- |
| **`WPN_PPSh41`** | Heavy perforated stamped-steel barrel jacket with slant-cut muzzle compensator, dark birch stock, **71-round circular steel drum mag** (or curved 35-rd stick), knurled top charging handle. | `7.62×25mm`, `488 m/s`, `900 RPM` | No smooth unperforated barrel tube; no modern polymer drum. |
| **`WPN_MAT49`** | Compact stamped sheet-metal French SMG, **telescoping twin-wire steel stock**, vertical **32-round box magazine** in hinged forward mag-well (serves as front grip), rear grip safety, matte parkerized steel. | `9×19mm`, `390 m/s`, `600 RPM` | No wooden rifle buttstock; no curved MP5-style magazine. |
| **`WPN_MAS36`** | French bolt-action rifle (`7.5×54mm`, `820 m/s`), **two-piece stock** split by slab-sided receiver, **distinctive forward-bent dog-leg bolt handle**, wide protective front sight ears, flush 5-rd internal mag, cruciform bayonet stored inside forend tube. | `7.5×54mm`, `820 m/s`, ~20 RPM | No side-folding Mosin bayonet; no protruding magazine. |
| **`WPN_OF37_ThuPhao`** | **PAVN *Thủ Pháo* / Stick Grenade:** Turned rough hardwood handle (`~20 cm`) with pull-cord cap + rusted cylindrical cast-iron/sheet-metal explosive head (or canvas-wrapped TNT cylinder). **French *OF-37*:** Smooth cylindrical olive-painted thin sheet-metal blast canister with alloy spoon-lever fuze (`3.5–4.5s`). | Thrown `18–25 m`, HE blast | No modern M67 spherical baseball grenade; no glowing fuse tips. |

---

## 2. Combatants, Physique & Zero-HUD IFF Bible (1954)

> **Zero-HUD Identification Law:** With **zero floating markers**, players MUST distinguish **PAVN Ally** vs. **French Union Defender** in **`< 250 ms`** at **`4–35 m`** purely from **headgear shape, specular roughness, physique, uniform value, and night-IFF white cloth**.

### 2.1 1954 PAVN Soldier (`Đại đoàn 316` — 100% Original *Tổ Xung Kích Số 3*)

**Original Squad Roster (100% Original IP):** **Trần Minh Khải** (`ALLY-00`, Player Pointman), **Phạm Đình Tùng** (`ALLY-01`, Squad Leader, PPSh-41 + rolled *tấm tăng*), **Bùi Xuân Lợi** (`ALLY-02`, Sapper, MAT-49 + twin chest *thủ pháo*), **Đoàn Ngọc Tiến** (`ALLY-03`, Cover Rifleman, Mosin M44 + cloth bandolier).

- **Physique & Face (`MPFB2 CC0` Base):** Lean, wiry Vietnamese/Southeast Asian male build, **`164–168 cm`** height, sun-weathered skin with mud grime smudges, dark hair tucked cleanly under helmet, realistic eyes/brows/ear anatomy (NEVER bald glossy mannequin head!).
- **Uniform (`Blender Cloth Sim` — Zero Plastic Swelling):** Rain-damp olive-khaki cotton tunic (*áo ka-ki* / quilted *áo bông*, **wet `Linear Albedo 0.08–0.18`**, `#3D422E`–`#4E4735` sRGB, `Roughness 0.78–0.92`, cloth `Sheen/Fuzz`, `Coat = 0` — **NEVER crushed black `luma < 0.015`**). Fold-down shirt collar, twin buttoned chest pockets, leather/canvas waist belt creating organic bloused folds, mud-caked trousers rolled/bound at ankles.
- **Headgear (Primary IFF Anchor):** **Pith helmet (*mũ cối*)** with low-domed crown and **distinct `3.5–4.5 cm` outward brim**, wrapped in **coarse woven bamboo camouflage netting (*lưới tre ngụy trang*)** interlaced with **mud-stained wet fern/leaf sprigs** (`Roughness 0.85–0.96`, `Metallic 0.0` — absorbs flare/dawn light with ZERO steel glint).
- **Night-IFF Cloth (*Dải Vải Trắng Đánh Đêm* — MANDATORY IN SHOT 2 / PHASE 3B):** Weathered, mud-splattered **off-white cotton strip (`6 cm` wide)** knotted around the **left bicep** AND a frayed **`10×14 cm` off-white parachute-silk cloth patch** pinned to the upper *ba lô* / rear helmet net (`#C9C3B4` dirt-masked, **zero emissive glow**). *(Mandatory for night visibility in Shot 2 / Phase 3B; may appear mud-darkened or torn on dawn Shot 1 survivors.)*
- **Webbing, Pack & Footwear:** Compact olive-khaki canvas **ba lô con cóc** (soft-stuffed rectangular rucksack with twin buckled straps and rolled dark oilcloth *tấm tăng*), twin/quad **canvas cartridge pouches (*bao xe đạn*)** on waist belt or diagonal bandolier, battered oval aluminum canteen, and **black rubber tire sandals (*dép cao su*)** OR mud-caked low **canvas infantry boots (*giày vải bộ đội*)**.
- **Tactical Posture & Grounding Rule (`Shot 1` CRITICAL):** Ally kneels in a realistic low-ready firing/watching crouch **strictly BEHIND the `108–112 cm` burlap sandbag parapet** — NEVER perched on top of sandbags, NEVER floating above terrain, knee and boot soles visibly pressing into the wet red mud with crisp `SSAO` contact shadows.
- **1P Hero Hands & Sleeves (`ALLY-00` Trần Minh Khải):** Crisp under **`6.4 mm` Bodycam focus** (`0.35–0.45 m` from lens). Visible skin pores, dorsal hand veins, tendon ridges, knuckle creases, dirt-lined fingernails, faint mud smudges (`Screen-Space SSS` enabled for 1P hands ONLY `<= 0.35 ms`). Wet creased olive-khaki cuffed sleeve (`Cloth Sim`, `Linear 0.08–0.18` readable weave — never black silhouette blob).

### 2.2 1954 French Union Paratrooper (`1er BPC / CEFEO` — *Eliane 2* Defenders)

- **Physique:** Broader European/Colonial regular build, **`175–180 cm`** height (distinctly taller and heavier-shouldered than `164–168 cm` PAVN shock troops).
- **Headgear (Primary Hostile IFF Anchor):** Deep, smooth rounded **M1 / Modèle 51 steel helmet** hugging ears/nape with minimal brim; rain-slicked olive-gray painted steel (**`Roughness 0.25–0.42`**, chipped-edge `Metallic 0.15–0.30`) producing unmistakable **wet specular crescent highlights** under flares and dawn sky! *(NCO `FR-04` variant: slanted dark maroon/green paratrooper beret or helmet with pushed-up dust goggles.)*
- **Uniform & Webbing:** High-contrast **TAP 47/53 *tenue léopard*** horizontal brush-stroke lizard camouflage smock (`#2A3B28` dark green + `#69462C` rust-ochre + `#8E8466` pale khaki) OR wet pale tan-khaki **Mle 47** colonial tunic (`#7D7259`), broken up by heavy dark canvas Y-straps, boxy leather/canvas triple MAT-49 mag pouches, and **ZERO white night-IFF cloth**.
- **Footwear & Arms:** Bloused paratrooper trousers tucked into heavy laced leather ***brodequins*** combat boots (or rugged canvas-rubber *pataugas*); armed with **MAT-49** (`FR-02/03/04`), **MAS-36** (`FR-01`), and **OF-37** blast grenades.

---

## 3. Phase 3A — Hill A1 Shot 1 Hero Landmarks & Set-Dressing (`Hầm Ngầm → Bình Minh`)

> **Direct 1:1 Reference:** `art-pipeline/concept-references/concept_01_hill_a1_bunker_dawn.jpg` (`15m × 15m` Proof-of-Realism Diorama & Combat PoC, `EV -2.0` interior → `EV +5.0` cold overcast dawn).

### 3.1 *Hầm Ngầm* Underground Bunker & Doorway Threshold
- **Architectural Authenticity:** Built into the pre-war French colonial residence's **brick-and-concrete cellar foundation** on Hill A1 — NOT a clean WWII Normandy concrete pillbox!
- **Wall Depth & Spalling:** **`35–40 cm` structural wall thickness** fully visible along the jagged doorway jambs (`120–140 cm` clear width × `230 cm` height). Heavily artillery-spalled concrete and chipped colonial brick revealing **coarse river aggregate, flaking lime mortar, and bent rusted steel rebar rods** (`TripoSG` + 4K CC0 PBR, zero flat 90° wallpaper edges!).
- **Interior Ceiling & Moisture:** Rough, bark-stripped **dark jungle timber ceiling beams** (`14–18 cm` thick) shoring up the pitted, cracked concrete ceiling slab; dark vertical **rainwater seepage streaks**, damp moss/soot gradients (`Vertex Color RGBA`: `R=Wet/Mud`, `G=PlasterPeel`, `B=Soot/AO`, `A=Puddle`).
- **Shattered Doorframe & Threshold Transition:** Blast-splintered dark timber jamb planks hanging askew with bent iron spikes; **mandatory Transition Skirt Mesh** blending cracked wet interior concrete seamlessly into exterior red laterite mud; **volumetric angular concrete rubble chunks (`10–35 cm`)** piled naturally against both lower doorway reveals; shallow reflective **rainwater puddles** (`Roughness 0.04–0.12`) mirroring the cold dawn sky; **4–8 spent dulled brass `7.62×54mmR` rimmed rifle casings** scattered across the wet floor.

### 3.2 *Gốc Cây Đa Cụt* (`HERO_BANYAN_STUMP` — Artillery-Shattered Banyan)
- **Form & Scale:** Iconic Hill A1 summit landmark (`~2.4 m` tall, `1.2–1.5 m` trunk girth) rising on the upper-left red-clay crest as a Zero-HUD spatial orientation anchor.
- **Organic Anatomy (ZERO Volcanic Cone Spikes!):** Thick, twisted, buttressed **flaring surface roots gripping deeply into the wet red laterite mud (`#4A281A`)**; charred, soot-blackened deeply fissured outer bark contrasting starkly with **jagged, splintered pale-brown inner tropical hardwood fibers** torn open by artillery shells at the shattered top crown.

### 3.3 1954 National Flag (*Cờ Tổ Quốc — 1945–1955 Plump-Star Pattern*)
- **Exact Historical Design:** Authentic **1945–1955 *sao vàng cánh bầu* (plump-star)** emblem — five golden-yellow star arms with slightly fuller, rounded/convex inner junctions (historically predating the November 1955 straight-point standardization).
- **Material & Mounting:** Heavy rain-soaked, mud-speckled crimson cotton (`#8B1E1E` damp crimson, `Roughness 0.80–0.92`, subtle cloth translucency against overcast dawn sky, **zero neon red emissive**), **shrapnel-torn & frayed along the fly edge**, lashed with weathered twine to a crooked, segmented **raw bamboo pole** planted firmly into the red clay slope.

### 3.4 Hero Close-Up Props, Fortifications & Vista (Phase 3A Complete Checklist)

| Asset / Landmark | Museum-Grade Visual & Material Spec | Historical & Gameplay Notes (`V3 Clean Stack`) |
| :--- | :--- | :--- |
| **`HERO_FIELD_PHONE`**<br/>*(EE-8 / TM-32 Field Phone)* | Scratched olive-drab painted metal/canvas rectangular case (`~24×19×10 cm`), top brass binding posts & bakelite terminal panel, folding side hand-crank, **severed coiled black braided handset cord** trailing off crate edge. | Placed on left foreground ammo crate. **Audio Hook:** Faint crackling static + muffled French radio/line voice (*"Eliane 2 à PC... ils sont dans l'abri!"*). Source: Poly Haven/Sketchfab `CC0/CC-BY` or CAD. |
| **`HERO_STORM_LANTERN`**<br/>*(Colonial Kerosene Lantern)* | Battered rusted galvanized tin body, twin side air tubes, raised wire bail, **soot-streaked translucent glass globe** enclosing a calm warm **`2000K`** amber wick flame. | Sits beside EE-8 on ammo crate (and hangs in bunker/trench). **ZERO white-out `#FFFFFF` neon bloom** — glass and metal cage stay crisp! Shatterable in Phase 3B. |
| **`WPN_OF37_ThuPhao`**<br/>*(Stick Grenade / Thủ Pháo)* | Turned rough weathered hardwood handle (`~20 cm`, chipped grain) with metal bottom cap + rusted dark cast-iron/steel cylindrical explosive head resting diagonally across crate lid. | Iconic foreground storytelling prop beside lantern & field phone; visually pre-teaches player's CQB explosive tool. |
| **`PROP_AMMO_CRATE`**<br/>*(Weathered Pine Ammo Crate)* | Dark rain-soaked pine planks (`~72×34×26 cm`), end cleats, **rusted iron corner brackets & flip latches**, rope side-handles, subtle faded period military stencil (`7,5 MM MLE 1929C` / `9 MM PM`). | Supports lantern, EE-8, and stick grenade in foreground left of *Hầm Ngầm* entrance; damp bottom edge blending into concrete grit. |
| **`PROP_TRENCH_SANDBAG`**<br/>*(Wet Jute Burlap Sandbags)* | **Coarse natural woven jute burlap** (`Roughness 0.85–0.95`, visible weave micro-normal, stitched seams, slumped gravity-bulging bags) stacked **`108–112 cm` high** (`[105, 115] cm` low-cover lock!). Dark mud-wicked bottom courses; **torn corners spilling wet red laterite clay**. | **NEVER modern white/green woven polypropylene plastic bags!** Provides genuine waist/crouch cover behind which the 3P PAVN ally kneels. (`TripoSG` + 4K CC0 jute PBR). |
| **`PROP_TRENCH_BARBWIRE`**<br/>*(1950s 4-Point Barbed Wire)* | Rusty dark-brown **twisted twin-strand steel wire with 4-point twisted barbs** strung erratically across crooked bark-stripped timber stakes behind the sandbag line. | **ZERO modern flat concertina razor wire!** Avoid chunky low-poly zigzags (`[VETO-FAKEVFX]`). |
| **Terrain & Mường Thanh Vista** | Playable Hill A1 crest = **artillery-denuded churned wet red laterite mud (`#4A281A` wet / `#6E3F2B` damp)**, rainwater ruts, boot prints, scattered broken twigs. Distant background = **cold `5800K` overcast monsoon dawn mist** veiling far Northwest Mường Thanh mountain ridges. | **ZERO lush intact jungle canopy on Hill A1 summit!** Weeks of tens of thousands of shells stripped A1 bare; only distant valley mountains retain misty dark-green slopes. |

---

## 4. Phase 3B Addendum — Hill A1 Wet Trench & 960 kg TNT (`Night of 06/05/1954`)

> **Direct 1:1 Reference:** `art-pipeline/concept-references/concept_02_hill_a1_night_trench.jpg` (`35m+` Zigzag Trench Assault → 960 kg Sap Blast → Summit).

- **Zigzag Trench Geometry:** Hand-dug narrow assault trenches **`195 cm` deep × `>= 150 cm` wide** (`90°–120°` traverses), steep rain-slicked red-ochre clay walls showing pick/shovel gouges, shored with **vertical bark-stripped jungle timber posts**, rough plank revetments, and woven bamboo mats (*phên nứa*).
- **Trench Floor & Water:** Half-sunk slatted timber/split-bamboo **duckboards (*vỉ tre / ván gỗ*)** submerged in **`5–10 cm` muddy rainwater puddles** producing bright flare reflections and wet sandal/boot splash foley.
- **Timber Dugout & Sapper Storytelling:** Recessed timber-framed **hốc hầm / sap tunnel mouth (`A1_SapTunnel_Frame`)** lit by a single hanging rusted storm lantern or **shaded tin oil lamp (*đèn dầu che ống bơ*)** (top shielded against reconnaissance aircraft), flanked by green wooden ammo crates, mud-caked **infantry entrenching shovel (*xẻng bộ binh*)**, pickaxe, woven bamboo earth baskets (*sọt đất*), and black firing wire.
- **Night Lighting & Mandatory Ally IFF:** Swaying French **magnesium parachute flare (`6500K`)** descending on a small white silk canopy trailing thick white smoke through dense monsoon rain streaks. Every PAVN ally ahead in the trench MUST display the **mud-splattered white cloth night-IFF strip (*dải vải trắng đánh đêm*)** on upper backpack and left bicep.
- **960 kg TNT Sap Detonation (`20:30, 06/05/1954`):** Deep underground burial (`~49 m` sap tunnel) produces a **muffled seismic sub-bass heave (`40–120 Hz` *"Ục!"*)**, brief blinding transient flash (`EV +4.5`), towering **dark plume of churned red earth, cordite black smoke, and shattered bunker timbers** (NOT a clean bright-orange Hollywood gasoline fireball!), followed by `4.5s` of heavy falling mud clods, subtle lens mud flecks, and `Tinnitus`.

---

## 5. Chapter 2 Addendum — Hanoi 1946 (*Phố Hàng Đào & Đục Tường 14 cm*)

> **Post-Vertical-Slice Expansion (`20:03 · 19/12/1946`)** — Anchored to `concept_03_hanoi_1946_hang_dao.jpg` & `concept_04_hanoi_1946_wall_breach.jpg` (strictly deferred until Hill A1 passes Gate 3B!).

- **1P Hero Weapon (1946 Era-Lock — Sten Mk II):** `9×19mm`, `365 m/s`, `500 RPM`. Stamped and spot-welded **tubular steel receiver** (`Roughness 0.35–0.50` wet matte blued/Parkerized — **NEVER glossy black PVC!**), perforated circular barrel jacket, **horizontal left-side 32-round box magazine** (authentic `~20 cm` stick proportions, never oversized), fixed front blade + simple rear aperture peep, skeletal tubular steel loop/T-stock. *(Strict Era-Lock: ZERO PPSh-41, ZERO MAT-49, ZERO Mosin M44 foliage camo in 1946 Hanoi!)*
- **Hostile Armor — French M8 Greyhound (`6×6` Armored Car):** Authentic sloped faceted welded-steel hull (`45°` front glacis), **six pneumatic mud-tread rubber tires** across 3 axles (NEVER hexagonal low-poly boxes!), open-top octagonal turret mounting a `37 mm M6` main gun + coaxial `.30 cal` + rear ring-mounted `.50 cal` M2HB, olive-drab weathered CEFEO paint, illuminated by **twin warm `3200K` armored incandescent headlights** cutting through cold winter rain mist.
- **1946 Fighters (*Tự Vệ Thành / Trung Đoàn Thủ Đô*):** Quilted padded cotton ***áo trấn thủ*** (dark indigo-brown or faded olive stitched vest over winter cotton shirt), cloth garrison side-cap ***mũ ca-lô*** with small red/gold star badge (or plain unwrapped dark pith helmet), cloth bandolier, rubber sandals or canvas shoes. French CEFEO infantry wear `Mle 45/47` khaki wool/cotton + rounded M1/Adrian steel helmets (NO 1954 lizard camo!).
- **Old Quarter Streetscape & STRICT 20:00 BLACKOUT LAW:**
  - Colonial yellow-ochre peeling lime-plaster **tube-houses (*nhà ống*)**, dark green louvered wooden shutters (*cửa chớp gỗ*), wrought-iron 2nd-floor balconies, weathered hand-painted Vietnamese wood signboards (**`HÀNG ĐÀO · TƠ LỤA`**, **`HIỆU THUỐC BẮC`**).
  - Rain-slicked **cobblestone street** bisected by embedded **dual steel tramway rails (*đường ray tàu điện*)**; street barricades piled from overturned hardwood tables/chairs, rusted oil drums, burlap sandbags, and burning timber wreckage.
  - **BINDING HISTORICAL LIGHTING LAW (`20:00` Power Cut):** At `20:00` on `19/12/1946`, workers cut power at Yên Phụ Power Plant as the signal for the National Resistance. Therefore, **ZERO active electric streetlights or lit electric windows may appear anywhere in Hanoi 1946!** *(Corrects any faint stray streetlamp artifact in concept art.)* Street and interior lighting comes strictly from **M8 Greyhound headlights (`3200K`)**, **burning barricade fires (`1900K`)**, **muzzle flashes**, and **interior kerosene hurricane lanterns (`2000K`)**.
- **14 cm Wall Breach (*Đục Tường Thông Nhà*):** Jagged, hand-smashed `~1.1–1.2 m` irregular breach through a **`14–22 cm` colonial brick-and-plaster interior wall** displaying **3 genuine physical layers**: *(1)* flaking ochre lime plaster, *(2)* staggered chipped red clay bricks & gritty mortar joints across full wall depth, *(3)* volumetric 3D rubble mound of whole/half bricks, mortar dust, and plaster chunks spilled onto hardwood floorboards. Set-dressed with a heavy wooden-handled **sledgehammer (*búa tạ*)** / iron prybar and hand-scrawled **white chalk passage arrows (`→ TỔ 2`)** on the adjacent plaster wall.

---

## 6. Museum-Grade QA & 6-Crop Auto-Veto Verification Matrix

Direct checklist for **`hardcore-bodycam-player`** and **`fps-qa-performance-auditor`** (`ULTRA-STRICT-PLAYER-RUBRIC.md`) during **Gate 3A** & **Gate 3B**:

| Contact Sheet Crop | Mandatory Historical Ground-Truth (`PASS >= 82/100`) | Instant Fail / Auto-Veto Trigger |
| :--- | :--- | :--- |
| **Crop 1 — 1P Hands & Mosin M44 (+ ADS 100%)** | Sharp `6.4 mm` focus; veins/pores/knuckles/dirt on hands; creased olive-khaki sleeve (`Linear 0.08–0.18`); **straight `90°` bolt + round knob**, **flush 5-rd internal mag**, **hooded globe front sight**, **folded right-side cruciform bayonet**, oiled grain & rain beads. | `[VETO-WEAPON]` Protruding detachable mag, sniper bent bolt, missing bayonet/sights, plastic wood, or `[VETO-HUMAN]` clay fingers / crushed-black sleeve (`luma < 0.015`). |
| **Crop 2 — 3P Soldier & Zero-HUD IFF** | Realistic `164–168 cm` PAVN face/hair/ears; wide-brim matte `mũ cối` + bamboo net + mud foliage (`Roughness >= 0.85`); collared bloused tunic + *ba lô con cóc*; **kneeling BEHIND `108–112 cm` sandbags**, boots grounded in mud; *(Shot 2: white cloth IFF band)*. French `175–180 cm` wet specular M51 dome (`Roughness 0.25–0.42`). | `[VETO-HUMAN]` Bald mannequin head, perched ON TOP of sandbags, floating/clipping feet, missing foliage netting, or indistinguishable silhouette. |
| **Crop 3 — Bunker Doorway / Wall Breach Thickness** | True **`35–40 cm`** concrete-brick wall reveal (Hill A1) or **`14–22 cm` 3-layer brick** (Hanoi Ch.2); exposed aggregate & rusted rebar; splintered timber jambs; 3D volumetric concrete/brick rubble + transition skirt into mud/floor. | `[VETO-FLATWALL]` Paper-thin 90° doorway edge, repeating flat texture, zero rebar/brick depth, or hovering rubble. |
| **Crop 4 — Sandbags & *Gốc Cây Đa Cụt*** | Slumped `108–112 cm` **coarse woven jute burlap** sandbags with torn red-clay spills; `~2.4 m` charred banyan stump with **flaring roots gripping `#4A281A` mud** & pale shredded inner hardwood. *(Ch.2: 6-wheeled faceted M8 Greyhound).* | `[VETO-PRIMITIVE]` Smooth cement-bag pillows, modern plastic sandbags, volcanic black cone tree spikes, or hexagonal-wheel M8. |
| **Crop 5 — Hero Close-Up Props** | Weathered olive **EE-8/TM-32** w/ crank & severed braided cord; rusted tin **hurricane lantern** (`2000K` calm flame, soot-streaked glass, **0 neon bloom**); wood-handled **stick grenade**; bracketed pine ammo crate; **1945–1955 plump-star wet frayed cotton flag** on bamboo pole. | `[VETO-PRIMITIVE]` / `[VETO-FAKEVFX]` Blown-out `#FFFFFF` lantern glow, primitive cylinder phone/grenade, sharp post-1955 neon flag, or modern pull-tab cans / plastic tarps. |
| **Crop 6 — Mud, Puddles, Barbed Wire & VFX** | Wet red laterite mud (`#4A281A`) + sky-reflecting concrete puddles + `7.62×54mmR` brass casings; **1950s twisted 4-point barbed wire**; bare mud summit → misty Mường Thanh hills; *(Ch.2: `0` active streetlights after 20:00 blackout)*. | `[VETO-FAKEVFX]` Razor concertina wire, lush intact summit jungle on A1, pink/white cone fire, blocky smoke, or active electric streetlights in Hanoi 1946. |

### Absolute Historical & Commercial Blacklist (`P0 QA Reject`)
1. **ZERO Commercial IP Infringement:** Zero references to prior commercial game titles, character names, or scripts.
2. **ZERO Anachronisms:** Zero modern polypropylene sandbags, blue plastic tarps, Euro-pallets, pull-tab aluminum cans, modern razor concertina wire, tactical flashlights, modern red-dot rails, or cross-era weapon mixing (no 1954 gear in 1946 Hanoi; no 1946 Sten/M8 on 1954 Hill A1).
3. **ZERO Procedural Hero Shortcuts:** Every hero weapon, human, stump, sandbag cluster, bunker spall reveal, and close-up prop adheres strictly to the V3 Commercial Clean-Room stack (`ASSET_PROVENANCE.json` & `THIRD_PARTY_LICENSES.md`).
