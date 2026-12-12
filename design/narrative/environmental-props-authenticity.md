# Project: 54 — Hill A1 (1954) Environmental Storytelling & Prop Authenticity Spec

> **Document Owner:** `historical-narrative-director`
> **Workspace Path:** `design/narrative/environmental-props-authenticity.md`
> **Primary Consumers:** `photoreal-tech-artist`, `battlefield-level-designer`, `gunplay-ballistics-designer`
> **Budget Mandate:** **100% Free ($0 Out-of-Pocket)** — Every asset below is strictly feasible using **Fab / Quixel Megascans Free**, **Blender 4.2+ procedural/kitbash modeling**, and **Kaggle Cloud GPU (T4 x2) Cycles baking**.

---

## 1. Environmental Storytelling Philosophy (Zero-HUD World Narrative)

On the night of May 6–7, 1954, **Hill A1 (*Eliane 2*)** had endured **38 days of continuous close-quarters siege**. Every meter of red-clay trench, shattered timber, and mud-caked equipment must tell the silent human story of exhaustion, mud, rain, and subterranean grit — **without a single UI popup or exposition scroll**:

- **The Sapper's Sacrifice (Beat 0 — Jump-Off Trench):** At the sealed mouth of the underground sap tunnel, players pass muddy hand-shovels, stacked bamboo earth-carrying baskets (*sọt đất*), splintered tunnel-shoring logs, and twisted blasting-wire spools — silently showing *how* 960 kg of TNT reached beneath the French hill.
- **38 Days of Siege (Beat 1 — Blast Crater & Shattered Banyan):** Torn white supply/flare parachute shrouds snagged in barbed wire, splintered bamboo stakes, burst wet sandbags, and rusted shrapnel tell the story of an artillery-stripped ridge supplied only from the air.
- **Desperation Underground (Beat 2 — *Hầm Ngầm* Brick Bunker):** Cracked French-colonial brick cellar walls propped up with raw jungle logs, crumpled *Ration de Combat* tin cans, flickering kerosene storm lanterns, a field phone with a severed wire, and muddy tactical charts convey a trapped garrison fighting in darkness.
- **First Light Over the Valley (Beat 3 — Western Crest):** Broken corrugated bunker roofs, scattered spent brass and bent 5-round clips, a battered canteen beside a shell crater, and drifting smoke over the valley floor punctuate the historic dawn of May 7, 1954.

---

## 2. Period Prop Catalog & Free ($0) Production Spec

### 2.1 Structural Trench & Fortification Props (High Reuse / Instanced)

| Prop ID | Prop Name (EN / VI) | Historical Details (Hill A1, May 1954) | Ballistic Material Tag | $0 Free Production Workflow (Megascans / Blender) |
| :--- | :--- | :--- | :--- | :--- |
| `PROP_TRENCH_SANDBAG` | **Rain-Soaked Burlap Sandbags** (*Bao cát rách ngập mưa*) | Coarsely woven wet jute burlap, dark mud-stained bottom halves, slumped/bulging weights; 20% variants torn open spilling Northwest red-ochre clay. | `Sandbag_Wet` *(Stops 9mm; heavy rifle penetrates torn edges only)* | **Free Quixel Megascans** burlap sandbag scan + Blender sculpting for burst-open clay leak variant; shared 2K ORM trim. |
| `PROP_TRENCH_TIMBER` | **Hand-Dug Tunnel Timbers & A-Frame Shoring** (*Cột kèo hầm gỗ rừng*) | Roughly bark-stripped wet tropical hardwood logs (`12–18 cm` dia), bound with hemp rope or bent iron spikes; splintered/charred ends near crater. | `Wood_Timber` *(Penetrable by 7.62×54R / 7.5×54 at close range)* | **Free Megascans** raw timber/log scans + Blender boolean splinter ends + Kaggle GPU bake into 1 modular trim kit (6 variants). |
| `PROP_TRENCH_BAMBOO` | **Shattered Bamboo Stakes & Trench Revetment** (*Chông tre & phên nứa gãy*) | Jagged, split-fiber yellow-brown wet bamboo stakes & woven bamboo mats holding back muddy clay trench walls; shredded by shrapnel. | `Wood_Thin` *(High penetration, violent splinter VFX)* | **Blender 4.2 Geometry Nodes** procedural segmented bamboo culms + fractured spline tips + Free Megascans organic wood bark/fiber texture. |
| `PROP_TRENCH_DUCKBOARD` | **Waterlogged Trench Duckboards** (*Vỉ tre / ván lát đáy hào*) | Slatted split-bamboo or crude plank walkways half-sunk in red clay puddles (`5–10 cm` water plane); cracked planks creak/splash underfoot. | `Wood_Thin` | **Blender** kitbash modular 1.5m×0.7m lattice using shared timber/bamboo ORM sheet (single draw call via HISM instancing). |
| `PROP_TRENCH_CORRUGATED` | **Rusted Corrugated Iron Bunker Sheets** (*Tôn lượn sóng bị đạn xé*) | Bent, rain-streaked galvanized iron sheets ripped off pillbox roofs by the 960 kg blast; ragged bullet holes & rust streaks. | `Corrugated_Steel` *(High penetration, bright metal spark + sharp ping!)* | **Blender** sinusoidal wave mesh + cloth/lattice dent deform + **Free Megascans** rusted galvanized metal PBR material. |
| `PROP_TRENCH_BARBWIRE` | **Twisted Barbed-Wire Entanglements** (*Dây thép gai bùng nhùng*) | Classic **1950s twisted twin-strand wire with 4-point barbs** (NEVER modern flat razor-blade concertina!) strung on crooked wooden stakes, snapped and tangled after blast. | `No_Block_Bullet` *(Slows movement; snag hazard)* | **Blender** procedural helical wire curve + instanced simple 4-point barbs baked to alpha card / thin LOD0 mesh + dark rusted iron shader. |
| `PROP_BUNKER_MASONRY` | **Cracked Colonial Brick & Plaster Walls** (*Tường gạch hầm ngầm*) | Pre-war French colonial red clay brick overlaid with flaking, mold-darkened ochre lime plaster (`#9E8254` faded/soot-stained) — authentic to Hill A1's subterranean foundation. | `Brick_Masonry` *(Blocks standard rounds; chips concrete dust decals!)* | **Free Quixel Megascans** damaged plaster/brick modular wall slabs + vertex-paint wet moss, mud splash, and soot grime. |

---

### 2.2 Signature Hill A1 Landmarks & Hero Environmental Setpieces

| Prop ID | Landmark / Hero Prop | Historical & Gameplay Function | Ballistic Material Tag | $0 Free Production Workflow |
| :--- | :--- | :--- | :--- | :--- |
| `HERO_BANYAN_STUMP` | **The Shattered Banyan Tree Stump** (*Gốc Cây Đa Cụt*) | Iconic real landmark on Hill A1: once a huge hill-crest tree, blasted by artillery into a `~2.4 m` jagged charred trunk with tangled surface roots. Serves as a **Zero-HUD spatial orientation anchor** in Beat 1 & Beat 3! | `Wood_Thick` *(Hard cover against all Year-1 rifles)* | **Free Megascans** massive gnarled tree stump/root scan + Blender sculpted splintered crown + wet charcoal shader. |
| `HERO_FLARE_SHROUD` | **Burnt Magnesium Parachute Flare Shrouds** (*Dù pháo sáng cháy dở*) | Spent aluminum flare canisters trailing tangled, soot-blackened white silk/nylon mini-parachutes draped across barbed wire and shattered stumps. Catches moonlight & dawn haze for haunting depth. | `Fabric_Foliage` *(Zero ballistic stop)* | **Blender** cloth simulation draped over stakes + alpha-torn translucent silk shader (reused across supply-drop parachute rags!). |
| `HERO_STORM_LANTERN` | **Colonial Kerosene Storm Lantern** (*Đèn bão dầu hỏa*) | Battered tin hurricane lantern with soot-streaked glass globe hanging from a bunker ceiling timber inside *Hầm Ngầm*. Swings physically when grenades/rifles fire nearby, casting frantic moving shadows! | `Glass_Thin` *(Shatterable — plunges bunker room into pitch darkness!)* | **Blender** clean low-poly (~1,200 tris) lantern mesh + UE5 Physics Constraint swing + flickering warm `2000K` point light. |
| `HERO_FIELD_PHONE` | **French EE-8 / TM-32 Field Telephone** (*Máy điện thoại hữu tuyến*) | Mud-splattered leather/metal crank field phone sitting on an overturned ammo crate inside the underground command room, handset dangling off a severed black braided cord. | `Metal_Thin` | **Blender** sub-D hard-surface model (~1,800 tris) baked on Kaggle GPU; weathered bakelite & scratched olive enamel PBR. |

---

### 2.3 Period Combat Clutter & Human-Scale Props (Micro-Storytelling)

| Prop ID | Prop Name (EN / VI) | Historical Authenticity Details | Ballistic Material Tag | $0 Free Production Workflow |
| :--- | :--- | :--- | :--- | :--- |
| `PROP_AMMO_CRATE_FR` | **French Wooden Ammunition Crates** (*Thùng đạn gỗ Pháp*) | Dark weathered pine crates with rope side-handles, metal clasp latches, and faded stenciled white markings (`7,5 MM MLE 1929C` / `9 MM PM` / `GRENADES OF 37`). Half-splintered lids revealing inner tin liners. | `Wood_Medium` *(Light cover; splinters cleanly under 7.62mm)* | **Blender** box plank geometry + free stenciled decal alpha generated in Python/PIL (baked on Kaggle) + Free Megascans wet pine wood. |
| `PROP_AMMO_CRATE_VM` | **PAVN Canvas/Wood Satchel & Sapper Cases** (*Hòm bộc phá & sọt tiếp đạn*) | Crude stenciled wooden TNT demolition boxes and woven bamboo carrying baskets (*sọt tre*) piled beside the jump-off sap tunnel mouth. | `Wood_Thin` | **Blender** modular crate + woven bamboo basket cylinder using Free Megascans wicker/basketweave texture. |
| `PROP_CANTEEN_MUD` | **Battered Aluminum Canteen** (*Bi-đông nước móp méo*) | Dented French *bidon* (1L–2L oval aluminum flask in torn felt/khaki wool cover with cork stopper) or Soviet/Chinese PAVN oval canteen, half-pressed into wet trench mud. | `Metal_Thin` *(Physics kickable / light clatter)* | **Blender** simple lathe/sculpt mesh (~600 tris) with dent sculpt + Free Megascans scratched aluminum & wet felt. |
| `PROP_RATION_TIN` | **Crumpled French Supply Ration Tins** (*Hộp khẩu phần Pháp*) | Period-accurate **1950s French *Ration de Combat Individuelle* (RIC)** olive-drab or unpainted tin-plate sardine/corned-beef/biscuit cans — peeled back with old key-opener strips, crumpled, rusted, scattered on bunker floors (ZERO modern pull-tabs or logos!). | `Metal_Tiny` *(Static clutter / subtle underfoot crunch)* | **Blender** 4 tiny cylinder/oval tin variants (~250 tris each) sharing a single 1K clutter atlas! |
| `PROP_HELMET_DISCARDED` | **Abandoned Dented M51 Steel Helmet & Muddy Pith Helmet** | A cracked, shrapnel-pierced French steel helmet half-filled with muddy rainwater in the crater; a torn bamboo-netted *mũ cối* beside a fallen sandbag — powerful silent anti-war imagery. | `Metal_Thin` / `Wood_Thin` | Directly reuses character headgear LOD1 meshes with battle-damage vertex warp — **zero extra modeling cost!** |
| `PROP_SAPPER_TOOLS` | **Infantry Trench Shovel & Pickaxe** (*Xẻng bộ binh & cuốc chim*) | Short wooden-handled folding/fixed entrenching shovel and hand-pick caked in thick red clay, leaning against the sap tunnel timber frame in Beat 0. | `Wood_Thin` | **Blender** simple tool kit (~700 tris) sharing rusted iron & wet wood trim sheet. |
| `PROP_MED_PACK` | **Waterproof Bandage Pouch & Gauze Wraps** (*Băng cá nhân*) | Torn waxed-olive cotton field-dressing wrappers and blood/mud-stained gauze strips discarded in bunker corner. | `Fabric_Foliage` | **Blender** crumpled plane/fold meshes baked to shared clutter atlas. |
| `PROP_CASINGS_CLIPS` | **Spent Brass Casings & Bent 5-Round Stripper Clips** (*Vỏ đạn đồng & kẹp đạn*) | Clustered near bunker embrasures and firing steps: dulled brass `7.5×54mm`, `7.62×54mmR`, `9×19mm`, and bent sheet-steel 5-round clips pressed into wet mud decals. | `Decal_Only` | Rendered as **zero-cost PBR Normal/Roughness Mud Decals** (saves thousands of triangles while looking ultra-photoreal at close Bodycam angles!). |

---

## 3. Strict Historical Anachronism Blacklist (QA Verification Rule)

> **For `photoreal-tech-artist`, `battlefield-level-designer`, & `fps-qa-performance-auditor`:**
> Any asset containing items below **MUST FAIL QA** for breaking 1954 First Indochina War authenticity:

1. **NO Modern Plastics:** Zero blue plastic tarps, zero plastic jerrycans/buckets, zero nylon zip-ties, zero modern synthetic sandbags (must be coarse natural woven jute burlap!).
2. **NO Post-1954 Military Gear:** Zero modern NATO olive ammo cans with late-Cold-War stencils, zero aluminum soda pop-top cans, zero modern shipping pallets (Euro-pallets), zero razor-blade concertina wire (use twisted 4-point barbed wire only!).
3. **NO Lush Intact Jungle Canopy on Hill A1 Summit:** By May 6, 1954, tens of thousands of artillery shells had stripped Hill A1's upper ridge to **bare churned red-brown mud, shattered tree stumps, and torn bamboo**. Distant valley hills (*background vista skybox*) retain misty dark-green mountain ridges, but the playable combat hill is raw mud, clay, and shattered debris.
4. **NO Modern Brand Trademarks or Copyrighted Game Logos:** All wooden stencil markings (`7,5 MM`, `TNT 10 KG`, `RATION`) use generic public-domain historical military stencil typography.

---

## 4. VRAM & Draw-Call Optimization Handoff (`photoreal-tech-artist`)

- **Clutter Atlas Consolidation:** Pack all small human-scale storytelling props (`PROP_CANTEEN_MUD`, `PROP_RATION_TIN`, `PROP_SAPPER_TOOLS`, `PROP_MED_PACK`, `PROP_AMMO_CRATE_*` metal latches) into **ONE shared `2K` ORM-packed Prop Atlas** so 40+ storytelling clutter meshes render with minimal VRAM impact (`< 12 MB`).
- **Mud & Rain Wetness Shader Anchor:** Drive unified Northwest red-clay mud blending (`BaseColor: #4A281A` wet / `#6E3F2B` damp, `Roughness: 0.18–0.35` in puddles) via world-space Z-height mask across all trench walls, sandbags, crates, and timber bases — visually unifying Free Megascans assets and custom Blender props into a single cohesive photorealistic UE5 scene at **60 FPS (`<= 1,500 Draw Calls`, `< 6 GB VRAM`)**.
