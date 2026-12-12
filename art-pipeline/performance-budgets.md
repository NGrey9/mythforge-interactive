# Project: 54 — Strict Real-Time Performance, VRAM & Draw Call Budgets

| Contract Field | Hard Performance Gate (P0 Blocker) |
| :--- | :--- |
| **Document Owner** | `photoreal-tech-artist` (`art-pipeline/`) |
| **Target Reference Hardware** | **Mid-Range 8 GB VRAM PC** (RTX 3060 8GB / RX 6600 8GB, 16 GB RAM, 1920×1080) |
| **Frame Rate Target (Profile B)** | **`>= 60 FPS` (`<= 16.6 ms` total frame time)**, **`1% Low >= 45 FPS` (`<= 22.2 ms`)** |
| **VRAM Ceiling (Hard Cap)** | **`< 6.0 GB` Total Process VRAM** *(Target steady-state `<= 4.85 GB`, peak `<= 5.45 GB`)* |
| **Draw Call Ceiling (Hard Cap)** | **`<= 1,500 Draw Calls` per frame** *(Target steady-state `~1,120`, peak `<= 1,380`)* |
| **Bodycam Post-Process Cap** | **`<= 1.20 ms` @ 1080p** *(Measured `~0.94 ms`)* |
| **Zero Shader Stutter Rule** | **Mandatory Bundled PSO Precaching** (Eliminates micro-stutter that triggers Fisheye motion sickness) |

---

## 1. Asset Triangle & LOD0–LOD2 Strict Budgets

Every mesh exported from Kaggle Cloud Blender (`4.2.3+`) into UE5 MUST pass these exact polygon, LOD, material slot, and ORM channel-packing limits:

| Asset Category | LOD0 Max Triangles | LOD1 (`12 m`) | LOD2 (`28 m`) | Max Material Slots | Texture Resolution & Channel Packing |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1P Viewmodel Weapon + Arms** (`Mosin M44`, `MAT-49`, `PPSh-41`, `OF-37`) | **`25,000 – 40,000 tris`** *(Hard max `40K`)* | N/A (1P only) | N/A (1P only) | `2` (Weapon + Hands) | **`2048×2048` (2K) ORM** (`R=AO, G=Rough, B=Metal`) + BC5 Normal + BC7 Albedo |
| **Soldier Character** (PAVN Ally / French Enemy — max `9` active!) | **`45,000 – 65,000 tris`** *(Hard max `65K`)* | **`<= 20,000 tris`** | **`<= 8,000 tris`** | **`<= 3`** (Head, Body, Gear) | `2K` Body ORM + `1K` Head/Gear ORM (Shared across variants via Material Instances!) |
| **Hero Landmarks** (`HERO_BANYAN_STUMP`, `Pillbox` frame) | **`<= 15,000 tris`** | `<= 6,000 tris` | `<= 2,200 tris` | `<= 2` | `2K` Tileable Trim / Hero ORM + Vertex-Painted Mud/Moss |
| **Modular Architecture** (*Hầm Ngầm* Brick Walls, Trench Segments) | **`<= 15,000 tris/module`** *(Typical `2K–6K`)* | `<= 3,000 tris` | `<= 900 tris` | `1 – 2` | **`2K` Tileable PBR Trim Sheets** + `1K` Vertex-Blend Mask + DBuffer Decals *(ZERO unique 4K walls!)* |
| **Instanced Fortifications** (Sandbags, Timbers, Duckboards, Corrugated) | **`350 – 2,200 tris`** | `<= 800 tris` | `<= 250 tris` | `1` | Shared `2K` Environment Trim ORM (**100% HISM Instanced!**) |
| **Hero Interactive Props** (`HERO_STORM_LANTERN`, `HERO_FIELD_PHONE`, `FLARE_SHROUD`) | **`1,200 – 1,800 tris`** | `<= 700 tris` | `<= 300 tris` | `1 – 2` | `1K` ORM |
| **Storytelling Clutter** (`RATION_TIN`, `CANTEEN`, `CRATES`, `TOOLS`, `MED_PACK`) | **`250 – 900 tris`** | `<= 300 tris` | Culled `> 20 m` | `1` | **Single Shared `2K` ORM Clutter Atlas** (`< 12 MB` total!) |
| **Bodycam Lens Overlay Masks** (`RainDropNormal`, `MudEdgeMask`) | N/A | N/A | N/A | `1` (Post-Process) | **`512×512`** (`BC5` + `BC4`, `< 0.4 MB` VRAM!) |

### Texture Compression & Channel Packing Law (Zero Exceptions)
1. **ORM Packing (`BC7` or `DXT1/BC1`, `sRGB = OFF`):** Pack Ambient Occlusion (`R`), Roughness (`G`), and Metallic (`B`) into ONE texture — cutting texture memory and sampler count by **66%**!
2. **Maximum Runtime Resolution = `2K` (`2048×2048`):** NEVER ship `4K` (`4096×4096`) textures in the Vertical Slice (`4K` consumes `4×` VRAM with virtually zero visible difference under 16mm grain + rain + TSR!).
3. **Mip Bias & Streaming:** Enable Virtual Texturing or strict Mip-level streaming with `LODGroup` caps so non-hero clutter never exceeds `1K` effective mips.

---

## 2. Exact VRAM Memory Budget (`< 6.0 GB` Hard Ceiling)

Designed specifically so **8 GB VRAM GPUs** retain **`> 2.5 GB` OS + Driver + Windows DWM safety margin**, preventing PCIe thrashing and micro-stutter:

| VRAM Subsystem | **Profile B (60 FPS Baked Hybrid — Default)** | **Profile A (Lumen Showcase — 8 GB+ RTX Tier)** | Enforcement Lever |
| :--- | :--- | :--- | :--- |
| **Texture Streaming Pool** (`r.Streaming.PoolSize`) | **`2,200 MB`** | **`2,200 MB`** | Hard-capped `2K` ORM + Clutter Atlas + Trim Sheets (`PoolSize=2200` locked in both profiles!) |
| **Render Targets, GBuffer & Post-Process** (1080p + TSR) | `880 MB` | `1,050 MB` | `r.ScreenPercentage 75`, half-res AO/Volumetrics |
| **Shadow Maps & Baked Lightmaps** | `460 MB` (3-cascade CSM + Lightmaps) | **`500 MB`** (VSM Page Pool tightened via `r.Shadow.Virtual.MaxPhysicalPages 1536`) | Max `1–2` shadow-casting local lights (Flare + Lantern); saves `280 MB` vs `2048`-page pool |
| **Lumen Scene / Surface Cache / Distance Fields** | `140 MB` (Distance Fields for DFAO/DFS only) | `620 MB` (Lumen Surface Cache + SDF) | Lumen completely disabled in Profile B! |
| **Static Meshes, HISM Buffers & Skeletal Characters** (`<= 9` AI) | `420 MB` | `460 MB` | Shared modular rigs (2 base bodies), aggressive LOD1/LOD2 |
| **Niagara VFX, Smoke Flipbooks & Decals** | `180 MB` | `220 MB` | Pooled bullet impacts, `2K` smoke flipbooks, capped decal count (`<= 128`) |
| **UE5 Engine, RHI, PSO Cache & Driver Overhead** | `520 MB` | `540 MB` | Pre-warmed PSO cache |
| **TOTAL PROJECTED PEAK VRAM** | **`4,800 MB` (`4.69 GB`)** | **`5,590 MB` (`5.46 GB`)** | **BOTH Profile B (`4.69 GB`) & Profile A (`5.46 GB`) PASS `< 6.0 GB` hard cap!** |

> **QA Note:** BOTH profiles strictly obey the `< 6.0 GB` VRAM hard ceiling on 8 GB GPUs! **Profile B (Steam Demo Default)** peaks at **`4.69 GB` (`4,800 MB`)** (`1.31 GB` headroom), and **Profile A (Lumen Showcase)** locks `r.Streaming.PoolSize=2200` + `r.Shadow.Virtual.MaxPhysicalPages=1536` (saving `680 MB` total vs unconstrained VSM/streaming), holding peak VRAM at **`5.46 GB` (`5,590 MB`)** (`<= 5.85 GB` target, `554 MB` below the `6.0 GB` ceiling)!

---

## 3. Draw Call Budget (`<= 1,500 Draw Calls` Hard Ceiling)

Hill A1's `135 m × 85 m` battlefield stays dense without blowing the CPU Render Thread by enforcing **Hierarchical Instanced Static Mesh (HISM)** batching and **Act-based Visibility Culling**:

| Render Category | Instance Count in Level | Batched Draw Calls (Steady) | Peak Draw Calls (Act 3 Crater) | Optimization Technique |
| :--- | :--- | :--- | :--- | :--- |
| **HISM Fortifications** (Sandbags, Timbers, Bamboo Stakes, Duckboards, Barbed Wire) | `~1,800` placed props | **`45`** | **`65`** | `UHierarchicalInstancedStaticMeshComponent` grouped by material trim |
| **Terrain, Trench Walls & Modular Bunker Architecture** | `~140` modular slabs | `160` | `210` | Precomputed Visibility Volumes + sealed *Hầm Ngầm* portals (`Act 4` occludes `Act 1–3`!) |
| **Storytelling Clutter Atlas** (Crates, Tins, Canteens, Tools, Helmets) | `~220` props | **`35`** | **`50`** | Shared 2K Clutter Atlas + HISM + aggressive `MaxDrawDistance = 2,200 cm` |
| **Characters & Weapons** (1P Viewmodel + max `9` Active AI Soldiers) | `10` skeletal meshes | `180` | `240` | Max `3` material slots per soldier; distant AI drop to LOD1/LOD2 |
| **Shadow Pass Draw Calls** (CSM + 1 Flare / Lantern) | Dynamic casters only | `320` | `420` | Disable `CastDynamicShadow` on tiny clutter (`< 40 cm`) & non-shadow muzzle lights |
| **Decals, Rain/Smoke Niagara VFX & Translucency** | Pooled runtime | `140` | `190` | DBuffer Decal instancing, GPU Niagara rain particles (`1` draw call!) |
| **Lighting, Sky, Post-Process & UI** | Engine passes | `140` | `165` | Single merged `M_PP_Bodycam1954RawLens` pass |
| **TOTAL DRAW CALLS PER FRAME** | — | **`1,020`** | **`1,340`** | **PASS (`160` draw calls below `1,500` ceiling!)** |

---

## 4. `16.6 ms` (60 FPS) Frame Time Breakdown — Profile A vs. Profile B

Target resolution: `1920×1080` output (`TSR / AMD FSR 2.2 Quality` internal `1440×810` → `75%` screen percentage):

| Frame Pipeline Stage | **Profile B: 60 FPS Baked Hybrid (RTX 3060 / RX 6600)** | **Profile A: Lumen Showcase (RTX 3070 / 4060 Ti)** | Budget Notes |
| :--- | :--- | :--- | :--- |
| **CPU: Game Thread** (Free-Aim, Ballistics, `<= 9` AI StateTree, FMOD/Steam Audio) | `5.8 ms` | `6.0 ms` | Pooled projectiles; staggered AI EQS ticks (5 Hz) |
| **CPU: Render / RHI Thread** (`<= 1,340` Draw Calls) | `6.4 ms` | `7.8 ms` | HISM instancing keeps RHI thread well below GPU |
| **GPU: PrePass + BasePass** | `4.1 ms` | `4.3 ms` | ORM-packed shaders (`<= 140` shader instructions) |
| **GPU: Shadows** (CSM+DFS vs. VSM) | `1.9 ms` | `2.8 ms` | Only 1 active flare/lantern dynamic shadow caster |
| **GPU: Global Illumination & Reflections** (Baked+DFAO+SSR vs. Lumen) | **`1.4 ms`** | `4.2 ms` | Biggest 60 FPS win! Baked Lightmass + SSR preserves wet glare at 1/3 GPU cost |
| **GPU: Lighting, Fog & Niagara Cordite Smoke** | `2.1 ms` | `2.6 ms` | Half-res volumetric fog (`GridPixelSize 16` in Profile B) |
| **GPU: Bodycam 1954 Post-Process + Auto-Exposure** | **`0.94 ms`** | **`0.94 ms`** | Strictly `<= 1.20 ms` cap (`<= 0.96 ms` v2 target, `bodycam-1954-raw-lens.hlsl`) |
| **GPU: TSR / AMD FSR 2.2 Quality Upscale** | `1.3 ms` | `1.3 ms` | Sharp anti-aliasing for iron sights & thin barbed wire |
| **TOTAL GPU FRAME TIME** | **`11.74 ms` (~85 FPS avg, `1% low >= 58 FPS`)** | **`16.14 ms` (~62 FPS avg)** | **PASSES `<= 16.6 ms` (60 FPS) with ~4.86 ms combat-explosion headroom in Profile B!** |

---

## 5. Production UE5 `.ini` Profiles & Zero-Stutter PSO Rules

### 5.1 Profile B — 60 FPS Baked Lightmass Hybrid (`DefaultScalability.ini` / `ConsoleVariables`)
```ini
[Project54.LightingProfileB_60FPS]
r.DynamicGlobalIlluminationMethod=0          ; Baked GPU Lightmass GI (Zero Lumen overhead)
r.ReflectionMethod=2                         ; Screen Space Reflections (SSR) + Reflection Captures
r.Shadow.Virtual.Enable=0                    ; Classic CSM + Distance Field Shadows
r.DistanceFieldAO=1                          ; Grounded dark trench crevices
r.VolumetricFog.GridPixelSize=16
r.VolumetricFog.GridSizeZ=48
r.AntiAliasingMethod=4                       ; TSR (or AMD FSR 2.2 plugin toggle)
r.ScreenPercentage=75
r.Streaming.PoolSize=2200                    ; Hard VRAM cap (< 6.0 GB total!)
r.Streaming.LimitPoolSizeToVRAM=1
r.BloomQuality=3                             ; Standard Gaussian (NO expensive Convolution Bloom)
r.EyeAdaptation.LensAttenuation=0.78
```

### 5.2 Profile A — Epic MegaGrants Lumen Showcase (`RTX 3060/3070+ 8 GB+ / Trailer Capture`)
```ini
[Project54.LightingProfileA_LumenShowcase]
r.DynamicGlobalIlluminationMethod=1          ; UE5 Lumen Dynamic GI
r.ReflectionMethod=1                         ; Lumen Reflections
r.Lumen.TraceMeshSDFs=1
r.Lumen.HardwareRayTracing=0                 ; Software RT default (1 on RTX 4070+)
r.Shadow.Virtual.Enable=1                    ; Virtual Shadow Maps
r.Shadow.Virtual.MaxPhysicalPages=1536       ; Saves 280 MB VSM VRAM -> 5.46 GB Peak (< 6.0 GB!)
r.VolumetricFog.GridPixelSize=8
r.VolumetricFog.GridSizeZ=64
r.ScreenPercentage=75
r.Streaming.PoolSize=2200                    ; Parity with Table & QA Note (5.46 GB Peak VRAM!)
r.Streaming.LimitPoolSizeToVRAM=1
```

### 5.3 Mandatory Zero-Stutter PSO Precaching (`DefaultEngine.ini`)
Because a single 80 ms shader-compilation hitch while looking through a 16mm Fisheye lens can trigger instant motion sickness, **Project: 54** enables UE5 PSO Precaching from Milestone 1:
```ini
[/Script/Engine.RendererSettings]
r.ShaderPipelineCache.Enabled=1
r.ShaderPipelineCache.StartupMode=3
r.PSOPrecaching=1
r.PSOPrecache.ProxyCreationWhenPSOReady=1
```
