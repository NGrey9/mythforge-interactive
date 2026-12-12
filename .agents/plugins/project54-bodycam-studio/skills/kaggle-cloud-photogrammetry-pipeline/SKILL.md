---
name: kaggle-cloud-photogrammetry-pipeline
description: Zero-cost photorealistic 3D art, Fab/Quixel Megascans integration, and headless Blender 4.2+ Python (bpy) automation pipeline running on Kaggle Cloud GPU T4 x2 (30 hrs/week free). Protects the founder's local laptop while enforcing 60 FPS, <6 GB VRAM, and <=1,500 Draw Calls.
---

# Photorealistic 3D & Kaggle Cloud GPU Pipeline ($0 Budget)

Use this skill whenever designing art direction, material shaders, free asset manifests, or writing Blender Python (`bpy`) scripts in `art-pipeline/`. **ALL heavy 3D baking, decimation, procedural blockout generation, and Cycles look-dev rendering MUST execute on Kaggle Cloud GPU (`GPU T4 x2`, `30 hrs/week`, `Internet On`)** — protecting the founder's laptop (`Ryzen 7 8845H / 16 GB soldered RAM / 780M iGPU`).

## 1. 100% Legal Zero-Cost Photorealistic Asset Stack (1946–1954 Indochina)
Never recommend paid packs. Source everything from verified free commercial-cleared ecosystems:
- **Architectural & Terrain Scans:** **Fab / Quixel Megascans (Free)** — weathered colonial plaster walls, cracked red brick, cobblestone, wet red clay mud, wood planks, corrugated metal sheets, sandbags, tropical ferns/bamboo foliage, shell-blasted debris decals.
- **Historical Weapons & Props:** Custom modular low/mid-poly weapon models generated/kitbashed in **Blender 4.2+** + **Material Maker (Free)** procedural wood-stock & blued-steel wear maps (scratches, oil sheen, gunpowder soot around muzzle).
- **Soldiers & Animation:** **MetaHuman Creator (Free)** + **Blender** custom historical cloth kitbash (*áo trấn thủ*, *mũ cối*, *mũ sắt M1*, bandoliers) + **Mixamo / UE5 Game Animation Sample (Motion Matching) / Cascadeur Free** for realistic tactical crouch, lean, bolt-cycle, and flinch animations.

## 2. Strict Real-Time Performance Budgets (60 FPS Target on Mid-Range PC)
Remember *Bodycam* gets criticized when maps stutter on 8 GB GPUs. Project 54 MUST look just as real while running **smoother**:

| Asset Category | LOD0 Triangle Budget | Texture Resolution | Channel Packing Rule |
| :--- | :--- | :--- | :--- |
| **First-Person Viewmodel Weapon + Hands** | `25,000 – 40,000 tris` | `2048×2048` (2K) | **ORM Packed** (`R=AO, G=Roughness, B=Metallic`) + Normal + Albedo |
| **Soldier Character (Ally / Enemy)** | `45,000 – 65,000 tris` (LOD1 `20K`, LOD2 `8K`) | `2048×2048` body, `1024×1024` helmet/gear | ORM Packed; max 2–3 material slots per soldier! |
| **Hero Architecture (Bắc Bộ Phủ / Bunker)** | Modular Trim Sheets (`<= 15K tris/module`) | `2048×2048` tileable PBR + `1024` vertex-blended mud/moss | Use **Vertex Painting + Decals** (bullet holes, soot, plaster chips) instead of unique 4K textures per wall! |
| **Frame / Scene Global Limits** | `<= 1,500 Draw Calls` | **`< 6.0 GB VRAM`** total streaming pool | **`< 16.6 ms` frame time (60 FPS)** with TSR / AMD FSR Quality |

## 3. Dual Lighting Architecture (Showcase vs. 60 FPS Playable)
1. **Profile A (Epic MegaGrants Trailer / RTX PC):** UE5 **Lumen Dynamic GI** + **Nanite** architectural rubble + volumetric dust/gunsmoke + sluggish Auto-Exposure (`Min EV -2.0`, `Max EV +5.5`).
2. **Profile B (60 FPS Broad PC / Steam Demo Default):** Hybrid **Baked GPU Lightmass** + Dynamic Sun/Muzzle Point Lights + Distance Field Shadows + Screen-Space Reflections + **TSR/FSR** — preserving 90% of the *Bodycam* contrast illusion at 2× the frame rate!

## 4. Kaggle Cloud GPU Headless Blender (`bpy`) Coding Standard
Every script in `art-pipeline/blender-scripts/` MUST follow these rules so it runs cleanly inside `/kaggle/working/` (`mythforge-cloud-gpu-blender`):
- Use Blender `4.2.3+` headless CLI: `blender -b -P script.py`.
- Configure Cycles CUDA across BOTH T4 GPUs automatically:
  ```python
  prefs = bpy.context.preferences.addons['cycles'].preferences
  prefs.compute_device_type = 'CUDA'
  prefs.get_devices()
  for dev in prefs.devices:
      dev.use = (dev.type == 'CUDA')
  bpy.context.scene.cycles.device = 'GPU'
  ```
- Read `design/levels/blockout-coordinates.json` directly (`cm → meters` by dividing by `100.0`) to auto-build clean UV-unwrapped greybox `.fbx` / `.glb` meshes ready for UE5 import + render `1920×1080` Bodycam-style look-dev frames (with `16mm` wide-angle lens!) right on Kaggle!
- Remind the user to click **Stop Session** on Kaggle after exporting outputs to conserve the `30 hrs/week` free GPU quota.
