# Project: 54 — 100% Free ($0) Photogrammetry, Megascans & 3D Asset Manifest

| Contract Field | Locked Value (Wave 2 — Zero-Cost Asset Sourcing) |
| :--- | :--- |
| **Document Owner** | `photoreal-tech-artist` (`art-pipeline/`) |
| **Total Out-of-Pocket Budget** | **`$0.00` (HARD RULE — Zero Paid Packs, Zero Card Risk)** |
| **Commercial License Status** | **100% Cleared for Steam Release & Epic MegaGrants ($5,000–$75,000)** |
| **Upstream Prop Spec** | [environmental-props-authenticity.md](file:///d:/projects/game/design/narrative/environmental-props-authenticity.md), [squad-roster-original.md](file:///d:/projects/game/design/narrative/squad-roster-original.md), [weapons-1954-hill-a1.json](file:///d:/projects/game/design/gunplay/data/weapons-1954-hill-a1.json) |
| **Heavy 3D Compute Host** | **Kaggle Cloud GPU (`T4 x2`, 30 hrs/week free)** — `0 MB` heavy baking on local laptop |

---

## 1. Verified `$0` Software & Ecosystem Toolstack

| Tool / Platform | Cost | Commercial License Terms | Exact Role in Project: 54 (Hill A1 Vertical Slice) |
| :--- | :--- | :--- | :--- |
| **Unreal Engine 5 (5.4+)** | **`$0`** | Standard UE EULA (0% royalty below $1M gross) | Runtime engine, Lumen/Lightmass lighting, Bodycam Post-Process, Niagara VFX |
| **Fab / Quixel Megascans (Free)** | **`$0`** | Standard Fab / Quixel Free UE License | Photogrammetry terrain surfaces, mud, sandbags, brick, raw timber, charred stumps |
| **MetaHuman Creator** | **`$0`** | Free for UE5 commercial projects | Photorealistic Vietnamese & French Union soldier heads/skin bases (LOD0–LOD2 optimized) |
| **Blender 4.2.3+ LTS** | **`$0`** | GNU GPL (all exported `.fbx`/`.glb`/textures 100% studio-owned!) | Greybox automation on Kaggle GPU `T4 x2`, weapon modeling, uniform kitbash, UV & ORM baking |
| **Material Maker** | **`$0`** | MIT Open Source | Procedural 1954 blued-steel wear, oiled wood stocks, mud splatter masks, lens droplet normals |
| **Mixamo + UE5 Game Animation Sample + Cascadeur Free** | **`$0`** | Free Commercial Indie Usage | Tactical crouch/lean/sprint locomotion retargeting (Motion Matching) + custom bolt-action & reload polish |
| **Kaggle Notebooks (`GPU T4 x2`)** | **`$0`** | 30 hrs/week free cloud GPU | Headless Blender Cycles baking, greybox export, 16mm look-dev renders, texture atlas baking |
| **Diversion Free Indie Tier** | **`$0`** | `100 GB` Free cloud VCS for UE5 | Binary `.uasset` / `.fbx` / ORM texture syncing without Git LFS bills |

---

## 2. Fab / Quixel Megascans Free Sourcing Manifest (Hill A1 Environment)

Every environment surface and modular kit maps 1-to-1 to [environmental-props-authenticity.md](file:///d:/projects/game/design/narrative/environmental-props-authenticity.md) and the `material_tag` taxonomy in [blockout-coordinates.json](file:///d:/projects/game/design/levels/blockout-coordinates.json). **All downloads MUST use `2K` (`2048×2048`) resolution with `ORM` channel packing (`R=AO, G=Roughness, B=Metallic`).**

| Asset ID / Tag | Target Hill A1 Use | Exact Fab / Quixel Megascans Free Search Queries | Texture Packing & Budget | Customization in Blender 4.2+ (Kaggle Cloud) |
| :--- | :--- | :--- | :--- | :--- |
| `MAT_CLAY_MUD` (`Clay_Mud`) | All trench floors, crater bowls, vertical clay trench walls | `"Wet Red Clay Mud"`, `"Muddy Earth Ground"`, `"Puddled Dirt Track"` | `2K` Albedo + Normal + ORM (Tileable) | Hue-shift in UE5 material instance to Northwest Vietnam laterite red-ochre (`#4A281A` wet / `#6E3F2B` damp) + Z-puddle roughness mask |
| `PROP_TRENCH_SANDBAG` (`Sandbag_Wet`) | Fire Bay parapets, Pillbox walls, Crater & Dawn Crest cover arcs | `"Military Sandbags"`, `"Burlap Sack Pile"`, `"Woven Jute Fabric"` | `2K` Shared Sandbag Trim ORM (4 modular meshes → HISM!) | Sculpt 20% burst-open clay-spilling variants in Blender; bake onto shared 2K trim sheet |
| `PROP_TRENCH_TIMBER` (`Wood_Timber` / `Wood_Thick`) | Sap tunnel A-frame shoring, Pillbox roof beams, *Hầm Ngầm* ceiling props | `"Barkless Wet Log"`, `"Rough Timber Beam"`, `"Splintered Wood Log"` | `2K` Modular Timber Trim ORM (6 log variants → HISM) | Boolean jagged blast-splinter tips + rope wrap bands baked to 1 shared trim sheet |
| `PROP_TRENCH_BAMBOO` (`Wood_Thin`) | Trench wall revetment mats, shattered stakes, duckboard slats | `"Split Bamboo Surface"`, `"Woven Reed Mat"`, `"Wet Wood Planks"` | `2K` Bamboo & Duckboard Trim ORM | Blender Geometry Nodes procedural segmented bamboo culms + fractured tips (`<= 450 tris/module`) |
| `PROP_BUNKER_MASONRY` (`Brick_Masonry` / `ColonialBrick`) | *Hầm Ngầm* underground 3-room colonial brick bunker walls & floor | `"Damaged Plaster Brick Wall"`, `"Old Ochre Stucco Cracked"`, `"Mossy Red Brick"` | `2K` Base Plaster + `2K` Exposed Brick (Vertex-blended in UE5!) | Vertex-paint seepage wetness, black soot streaks, and spalled brick holes — **ZERO unique 4K walls!** |
| `PROP_TRENCH_CORRUGATED` (`CorrugatedIron`) | Shattered Pillbox & Summit bunker roofs | `"Rusted Corrugated Metal Sheet"`, `"Galvanized Iron Weathered"` | `1K` Tileable ORM + Bullet-Hole Alpha Mask | Blender sinusoidal sheet mesh + lattice dent distortion (`<= 350 tris/sheet`) |
| `HERO_BANYAN_STUMP` (`Wood_Thick`) | **Act 3 Landmark:** *Gốc Cây Đa Cụt* (`[8600, 5650, 900]`) | `"Massive Gnarled Tree Stump"`, `"Charred Tree Roots"`, `"Burnt Wood Bark"` | `2K` Hero Albedo + Normal + ORM (`<= 12K tris` LOD0) | Sculpt jagged artillery-sheared crown + tangled root buttresses + dark wet charcoal tint |
| `VISTA_MUONG_THANH` (Background Only) | Distant misty valley mountain skybox ridges beyond `X = 13,500 cm` | `"Tropical Mountain Ridge"`, `"Foggy Valley Terrain"` | `2K` Low-poly vista card / distant heightfield (`<= 8K tris`) | **NO dense jungle foliage on playable summit!** Distant mist silhouettes only. |
| `DECAL_BATTLEFIELD` (Decals) | Bullet holes, spent casings, blood/mud smears, blast scorch | `"Bullet Impact Decals"`, `"Mud Splatter Decal"`, `"Scorch Mark Decal"` | `1K` Shared Decal Atlas (`4×4` sub-UV flipbook) | Add custom `7.5mm`/`7.62mm`/`9mm` brass casing normal decals baked cleanly on Kaggle Blender |

---

## 3. Custom Zero-Cost Hero Props & Shared Clutter Atlas (`Blender 4.2+` + `Material Maker`)

Per [environmental-props-authenticity.md](file:///d:/projects/game/design/narrative/environmental-props-authenticity.md), all small storytelling props consolidate into **ONE shared `2K` ORM Clutter Atlas (`< 12 MB` VRAM total)** to keep draw calls low and prevent texture pool bloat:

| Prop ID | Historical Asset | LOD0 Tri Target | Texture Slot | Free Creation Workflow |
| :--- | :--- | :--- | :--- | :--- |
| `HERO_STORM_LANTERN` | Colonial Kerosene Storm Lantern (*Đèn bão* — shatterable!) | `<= 1,200 tris` | `1K` Hero Glass/Tin ORM | Blender hard-surface + UE5 Physics Constraint swing + `2000K` light |
| `HERO_FIELD_PHONE` | French EE-8 / TM-32 Crank Field Telephone | `<= 1,800 tris` | `1K` Hero Bakelite/Metal ORM | Blender Sub-D bake on Kaggle GPU; severed braided cord spline |
| `HERO_FLARE_SHROUD` | Burnt Magnesium Parachute Flare Canister + Torn White Silk | `<= 1,400 tris` | `1K` Translucent Torn Silk + Metal | Blender cloth sim draped over barbed wire & Banyan roots |
| `PROP_TRENCH_BARBWIRE` | **1950s Twisted 4-Point Barbed Wire** *(NO modern razor wire!)* | `<= 800 tris / 2m` | Shared Metal Alpha Card (`512px`) | Blender helical wire curve + 4-point barbs baked to dark rusted wire shader |
| `PROP_AMMO_CRATE_FR` / `_VM` | French Pine Ammo Crates (`7,5 MM` / `OF 37`) & PAVN Bamboo Baskets | `<= 900 tris` | Shared **2K Clutter Atlas** | Blender plank mesh + public-domain military stencils generated in Python/PIL |
| `PROP_CANTEEN_MUD` | Battered French *Bidon* & PAVN Aluminum Canteens | `<= 600 tris` | Shared **2K Clutter Atlas** | Blender lathe + dent sculpt |
| `PROP_RATION_TIN` | 1950s French *Ration de Combat* Key-Opened Tins (4 variants) | `<= 250 tris` | Shared **2K Clutter Atlas** | Blender low-poly crushed tins (**ZERO modern pull-tabs!**) |
| `PROP_SAPPER_TOOLS` | Clay-Caked Entrenching Shovel & Pickaxe | `<= 700 tris` | Shared **2K Clutter Atlas** | Blender simple kitbash sharing rusted iron & wet handle wood |
| `PROP_MED_PACK` | Torn Waxed Field-Dressing Pouches & Muddy Gauze | `<= 300 tris` | Shared **2K Clutter Atlas** | Blender folded planes |
| `PROP_HELMET_DISCARDED` | Shrapnel-Pierced M51 Steel Helmet & Torn *Mũ Cối* | `0 extra cost` | **Reuses Character Headgear LOD1** | Vertex-deformed copy of existing soldier headgear mesh! |

---

## 4. Weapons & Characters `$0` Production Manifest

### 4.1 Year-1 Locked Weapons (`weapons-1954-hill-a1.json`)
All weapons are built modularly in **Blender 4.2+** with procedural PBR wear maps authored in **Material Maker (Free)** and baked on **Kaggle Cloud GPU (`T4 x2`)**:

| Weapon ID | First-Person Viewmodel (`LOD0`) | World / 3P Mesh (`LOD0 / LOD1`) | Texture Budget | Historical Materials (Material Maker) |
| :--- | :--- | :--- | :--- | :--- |
| `WPN_MosinM44` *(Player + PAVN)* | **`32,000 tris`** *(incl. side-folding bayonet & hands)* | `8,500 / 3,200 tris` | `2K` ORM + Normal + Albedo | Lacquered red-brown birch stock + blued steel bolt wear + cordite muzzle soot |
| `WPN_MAT49` *(Player + French)* | **`28,500 tris`** *(incl. 32-rd mag, wire stock & hands)* | `7,200 / 2,800 tris` | `2K` ORM + Normal + Albedo | Parkerized stamped dark-grey steel + scratched magazine lip + rain sheen |
| `WPN_PPSh41` *(Player + PAVN)* | **`38,000 tris`** *(incl. 71-rd drum, perforated shroud & hands)* | `9,500 / 3,600 tris` | `2K` ORM + Normal + Albedo | Perforated blued shroud + dark oiled wood stock + brass drum edge wear |
| `WPN_OF37_ThuPhao` *(Thrown)* | **`16,000 tris`** *(incl. 1P hands + fuse cord/lever)* | `1,800 / 600 tris` | `1K` ORM (Shared Explosive Set) | Olive-drab thin tin canister (`OF-37`) + wrapped kraft-paper/bamboo *Thủ pháo* variant |
| `WPN_MAS36` *(Enemy AI Only)* | **N/A** *(Cut per Year-1 Scope!)* | `8,000 / 3,000 tris` | `1K` ORM + Normal + Albedo | French walnut stock + matte parkerized steel barrel band |

### 4.2 Modular Zero-HUD Character Roster (`MetaHuman Free` + `Blender 4.2+`)
Strictly **2 Base Modular Body Rigs** across the entire Vertical Slice (maximizes GPU instancing & keeps peak `9` active characters well within VRAM):

1. **Base Rig A — PAVN Assault Soldier (`ALLY-01` Tùng, `ALLY-02` Lợi, `ALLY-03` Tiến):**
   - **Head:** 3 MetaHuman Free Southeast Asian male heads (LOD0 baked down to `<= 14K tris`, hair cards removed under helmet!).
   - **Shared Body Mesh:** Quilted *áo bông* / *áo trấn thủ* + rolled trousers + *dép cao su* rubber sandals (`<= 32K tris`), **2K ORM Uniform Set** + **1K ORM Headgear/Gear Set** (pith helmet *mũ cối* `Roughness 0.85–0.96`, bamboo camo net, wet fern sprigs, off-white cotton night-IFF bicep band + rear silk patch `#C9C3B4` non-emissive).
   - **Per-Ally Modular Swaps (`<= 6K tris`):** *Tùng* (rolled oilcloth rain cape), *Lợi* (2× chest *thủ pháo* charges + wire cutters), *Tiến* (criss-cross khaki *bao xe đạn* bandolier + aluminum canteen).
   - **Total Per-Soldier Budget:** **`~52,000 tris` LOD0** (`<= 65K` cap), `<= 18K` LOD1, `<= 7.5K` LOD2, **max 3 material slots!**

2. **Base Rig B — French Union Garrison (`FR-01`–`FR-04`):**
   - **Head:** 2 MetaHuman Free European/North African veteran male heads (weathered mud/stubble masks).
   - **Shared Body Mesh:** Colonial *Mle 47* tunic / *TAP 47/53* paratrooper smock + bloused trousers + chunky *brodequins* leather boots (`<= 34K tris`), **2K ORM Uniform Set** (Material Instance switches *Mle 47* Khaki vs. *Tenue Léopard* Lizard Camo with ZERO extra meshes!) + **1K ORM Steel Helmet/Webbing Set** (rain-slicked M51 steel helmet `Roughness 0.25–0.42`, `Metallic 0.15–0.30` on chipped rim; `FR-04` swaps to slanted paratrooper beret).
   - **Total Per-Soldier Budget:** **`~55,000 tris` LOD0** (`<= 65K` cap), `<= 19K` LOD1, `<= 8K` LOD2, **max 3 material slots!**

---

## 5. Commercial IP & Anachronism Verification Sign-Off
- [x] **100% `$0.00` Legal Commercial Assets:** Zero paid Unreal Marketplace/Fab packs, zero paid plugins, zero cracked software, zero Creative Commons Non-Commercial (`CC-BY-NC`) assets.
- [x] **100% Original IP:** Zero textures, meshes, logos, or character likenesses copied from any 2011 First Indochina War commercial game.
- [x] **Zero 1954 Anachronisms:** Verified against `environmental-props-authenticity.md` Section 3 blacklist (coarse burlap, 4-point barbed wire, key-opened tins, no plastics/pull-tabs/Euro-pallets).
