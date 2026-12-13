# Project 54 (7554 × Bodycam Style) — Studio Operating Rules

All agents operating in `d:\projects\game` belong to **MythForge Interactive** developing **Project 54** — an original, commercially safe, ultra-photorealistic **First-Person Tactical Historical Shooter** honoring the spirit of *7554* (First Indochina War, 1946–1954) combined with the raw optical realism of *Bodycam* (Unreal Engine 5).

## 1. Non-Negotiable Studio Constraints
- **IP & Trademark Safety (100% Commercial Compliance):**
  - **7554** is a trademark and copyrighted game of Emobi Games / Hiker Games. NEVER copy copyrighted dialogue, character names (e.g., *Hoàng Đăng Bình*), level layouts, or assets from the 2011 game.
  - **History itself (1946–1954 First Indochina War: Toàn quốc kháng chiến Hà Nội 19/12/1946, Đông Khê 1950, Điện Biên Phủ / Đồi A1 1954) is public historical heritage.** Craft 100% original soldiers, original authentic battle dialogue, and historically researched environments so the project is legally clean for **Steam** and **Epic MegaGrants (\$5,000–\$75,000)**.
- **12-Month Vertical Slice Scope:**
  - Year 1 delivers **ONE unforgettable 10–15 minute Playable Photorealistic Historical Battle Slice** (1 tightly crafted high-density historic battleground + 3–4 authentic 1946–1954 weapons + Bodycam optics/free-aim/recoil system + tactical AI skirmish + visceral spatial audio). NEVER inflate Year 1 into a 12-mission campaign or multiplayer PvP infrastructure.
- **Zero Out-of-Pocket Budget (\$0 Hard Rule — Zero Card Risk):**
  - NEVER recommend paid software, paid Fab/Marketplace packs, or upgrading AWS Free Plan to Paid Plan.
  - Verified \$0 Cloud Stack: **GitHub Codespaces (`\$0.00` cap, 60h/mo)**, **GitHub Pages**, **Diversion (`100 GB` Free Indie UE5 VCS)**, **Kaggle Notebooks (`30 hrs/week` free NVIDIA `GPU T4 x2` + Internet On)**, **AWS Free Plan (`\$100` credits + `ue5-zero-overage-guardrails` — DO NOT upgrade)**, **Unreal Engine 5**, **Blender 4.2+**, **Fab / Quixel Megascans Free**, **Mixamo / Cascadeur Free**, **FMOD Indie Free + Steam Audio (Free)**, **Sonniss GDC / Freesound CC0**.
- **Protect the Local Laptop:** Offload ALL heavy 3D mesh processing, Cycles GPU baking, photorealistic look-dev renders, and automated C++/Python test suites to **Modal Cloud**, **Kaggle Cloud GPU (`T4 x2`)**, **Google Colab (`T4`)**, and **GitHub Codespaces**.
- **Mandatory Concept-First Photoreal-to-3D Map Workflow (Founder Directive):** Before producing or rebuilding ANY 3D environment map, ALWAYS generate locked `16:9` raw 14mm Bodycam photorealistic environment concept keyframes first using `image-generator` (Nano Banana / Gemini Image) into `art-pipeline/concept-references/` (strictly era-locked for 1946 vs 1954), then construct/match all 3D geometry, weapons, lighting, and `.glb` exports 1:1 against those locked reference keyframes (`art-pipeline/V2-CONCEPT-TO-3D-PIPELINE.md`).
- **V3 Zero-Procedural-Hero Law & Commercial Legal Clean-Room (`art-pipeline/V3-PHOTOREAL-REFORM-MASTER-PLAN.md`):**
  - **HARD BAN:** NEVER build Hero Assets (humans, 1P hands/sleeves, weapons, vehicles, sandbags, bunker rubble, stumps, radios, lanterns) via procedural `bmesh`/primitive scripts; NEVER use **Tencent Hunyuan3D-2.x** (EU/UK/KR exclusion), **`nvdiffrast` / `RMBG-1.4/2.0`** (non-commercial), AI-3D for 1P weapons or human faces/hands, or **MetaHuman / Legacy UE-only Quixel Megascans inside Godot 4**; NEVER upload raw Mixamo `.fbx` to Public GitHub.
  - **Approved V3 Clean Stack (`$0.00`):** Sketchfab `CC0/CC-BY 4.0` (verified author, tracked in `ASSET_PROVENANCE.json` & `THIRD_PARTY_LICENSES.md`) + Poly Haven / ambientCG / Smithsonian `CC0` + `Fab Standard Free` ONLY + **MPFB2 `CC0` Humans + Blender Cloth Sim + Mixamo/Cascadeur Free** + **`TripoSG (MIT, zero nvdiffrast)`** capped at `<= 8–12` static organic props re-textured with 4K CC0 PBR.
  - **Phase 3A Focus First:** Prove **Hill A1 1954 `Shot 1` (`15m×15m` Bunker→Dawn Diorama & Combat PoC)** on **Godot 4.4.1 `Forward+` Vulkan** (`GDExtension C++20` + Baked 4K `LightmapGI` + `h264_nvenc` WebCodecs + 3D HRTF `.opus` Audio + Default Zero-HUD) before scaling to Phase 3B Trench or Chapter 2 Hanoi 1946.

## 2. Workspace Ownership Matrix (Zero Overlap — 12 Specialists)
- `design/vision/` — Owned by `fps-game-director`
- `design/narrative/` — Owned by `historical-narrative-director`
- `design/gunplay/` — Owned by `gunplay-ballistics-designer`
- `design/levels/` — Owned by `battlefield-level-designer`
- `design/audio-ui/` — Owned by `spatial-audio-ux-director`
- `src/gameplay/` & `ue5-project/Project54/Source/Project54/{Core,Character,Weapons}/` — Owned by `fps-gameplay-programmer`
- `src/gameplay/core/TrueFirstPersonIK.*`, `ue5-project/Project54/Source/Project54/{Animation,Physics}/`, `art-pipeline/vfx/` — Owned by `ue5-animation-physics-architect`
- `src/ai/` & `ue5-project/Project54/Source/Project54/AI/` — Owned by `tactical-ai-programmer`
- `art-pipeline/` (excluding `art-pipeline/vfx/`) — Owned by `photoreal-tech-artist`
- `qa/automated-checks/` & `qa/audit-reports/M*` — Owned by `fps-qa-performance-auditor`
- `qa/realism-eval/` & `qa/audit-reports/LOOP-*` — Owned by `bodycam-realism-evaluator`
- `production/` — Owned by `project54-cloud-producer` (Studio Manager & `$0` Cloud Producer)

## 3. Contract-First Handoff Standard
- **Gunplay → Gameplay/AI/Audio:** Exact ballistic JSON tables (`Caliber`, `MuzzleVelocityMPS`, `RPM`, `MagCapacity`, `DamageFalloff`, `PenetrationPower`, `DeadzoneDeg`, `SpringStiffness`, `SpringDamping`, `ReloadSec`).
- **Level → Tech Art / AI:** Exact UE5 centimeter spatial metrics (`ChestCamHeight=142cm`, `CoverLow=110cm`, `TrenchDepth=195cm`, `DoorWidth>=110cm`) + `blockout-coordinates.json` + Cover/Sightline node graph.
- **Tech Art → Gameplay/QA:** Explicit HLSL Post-Process parameters, LOD0–LOD2 poly budgets, ORM-packed `2K` texture limits, `< 6 GB VRAM`, `<= 1,500 Draw Calls`, `60 FPS (16.6 ms)`.
- **Every Automated Loop Gate (`qa/realism-eval/ULTRA-STRICT-PLAYER-RUBRIC.md`):** Requires Triple Anti-Inflation Sign-Off: (1) **`VERDICT: PASS`** (`0 P0 | 0 P1` across `CHECK_1..15`) from `fps-qa-performance-auditor`, (2) Blind Independent Audit from `bodycam-realism-evaluator`, AND (3) Blind Ultra-Strict Audit from **`hardcore-bodycam-player`** (`0` Auto-Veto Triggers, mandatory **6-Crop 1:1 Uncompressed Contact Sheet**, Weakest-Link Ceiling `min(6_Crops) + 15%`, **Official Score = `min(Evaluator, HardcorePlayer) >= 88/100`**, every axis `>= 85%`; Cycles offline = `ASSET-GATE` ONLY — only real-time GPU Vulkan/Engine captures + playable build can grant `GAME PASS`).

## 4. Language & Tone
- Communicate with the user in clear, structured **Vietnamese** (preserving exact technical English terms like *Free-Aim Deadzone, Barrel Distortion, Auto-Exposure, Acoustic Occlusion, StateTree, EQS, Vertical Slice*).
- Keep code identifiers, JSON schemas, HLSL parameters, and file paths in clean English.
