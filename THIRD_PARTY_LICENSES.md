# Project: 54 — Third-Party Software, Asset & Audio Licenses

**Project:** Project: 54 (Original Historical Tactical Bodycam FPS — First Indochina War 1946–1954)  
**Studio:** MythForge Interactive  
**Commercial Compliance Status:** 100% Commercial Clean-Room · `$0.00` Out-of-Pocket Budget  
**Provenance Registry:** [`art-pipeline/ASSET_PROVENANCE.json`](art-pipeline/ASSET_PROVENANCE.json)

---

## 1. Commercial Clean-Room Policy

Every asset, texture, audio clip, model, shader, and third-party library packaged into **Project: 54** MUST satisfy ALL four studio compliance rules prior to inclusion in any Steam Demo, Next Fest build, or publisher submission:

1. **Commercially Cleared License Only:** Approved licenses are strictly limited to **`CC0 1.0` (Public Domain)**, **`CC-BY 4.0`** (with full author attribution recorded below), **`MIT`**, **`Apache-2.0`**, **`Fab Standard Free`**, **`Mixamo` (runtime-compiled inside packaged game binaries only — raw source files never committed to public repositories)**, **`Sonniss GDC Royalty-Free`**, and **`FMOD Indie Free` (`<$200k` revenue tier)**.
2. **Zero Restricted or Non-Commercial Dependencies:** No non-commercial research weights, no region-excluded AI licenses, no share-alike/no-derivatives asset licenses, no engine-locked assets imported into third-party runtimes, and no paid software or paid cloud plans.
3. **100% Original Historical IP:** Project: 54 portrays public-domain military history of the First Indochina War (1946–1954) with 100% original characters, original dialogue, original level geometry, and studio-verified historical research.
4. **Cryptographic Provenance Audit:** Every 3D Hero Asset, PBR surface scan, and audio asset is recorded with its `origin_type`, `author`, `source_url`, `license`, and `sha256` checksum in `art-pipeline/ASSET_PROVENANCE.json` and continuously verified by `qa/automated-checks/run_v3_qa_gates.py`.

---

## 2. Core Engine, Runtime & Open-Source Toolchain Licenses

| Component | Version / Tier | License | Commercial Use | Source / Notes |
| :--- | :--- | :--- | :---: | :--- |
| **Godot Engine (`Forward+` Vulkan)** | 4.4.1 LTS | MIT License | Cleared | Year 1 real-time cloud & playable build runtime (`https://godotengine.org/license/`). |
| **godot-cpp (GDExtension C++20)** | 4.4 | MIT License | Cleared | In-process native C++20 binding for `GameplayCore`, `TrueFirstPersonIK`, and `TacticalAIKernel`. |
| **Jolt Physics** | Built-in Godot 4.4 | MIT License | Cleared | Rigid-body physics, ragdoll, and swept ballistic/pullback collision. |
| **Blender LTS** | 4.2+ LTS | GNU GPL v3 (Tool Only) | Cleared | Authoring, retopology, Cycles lightmap baking, and `.glb` export; exported `.glb`/textures are 100% studio-owned. |
| **MPFB2 (MakeHuman Plugin for Blender)** | 2.x | AGPL Tool / **CC0 1.0 Output Meshes** | Cleared | Base anatomical human meshes exported under CC0 1.0 for 1P hands and 3P soldiers. |
| **TripoSG** | Open Weights | MIT License | Cleared | Used exclusively for static organic prop base geometry (`<= 4` props in Phase 3A, `<= 12` max overall); AI albedo discarded and re-textured with 4K CC0 PBR. |
| **u2net** | Background Matte | Apache-2.0 | Cleared | Ortho foreground segmentation for static prop reconstruction pipeline. |
| **Steam Audio** | Free SDK | Apache-2.0 | Cleared | HRTF binaural spatialization and acoustic occlusion math reference. |
| **FMOD Studio** | Indie Free | FMOD Indie Free License | Cleared | Permitted for commercial projects under `$200,000` gross revenue (`https://www.fmod.com/licensing`). |
| **FFmpeg / NVENC Runtime** | Linux System | LGPL / MIT Wrapper | Cleared | Server-side low-latency H.264 NVENC streaming into browser WebCodecs `VideoDecoder`. |

---

## 3. Verified 3D Hero Assets (Phase 3A & 3B Ledger)

*Populated automatically and verified against `art-pipeline/ASSET_PROVENANCE.json` during Phase 3A (`Hill A1 Shot 1`) and Phase 3B (`Full Hill A1 Vertical Slice`).*

| Asset ID | Title | Origin Type | Author | License | Source URL | Attribution Notice |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| *(Pending Phase 3A)* | — | — | — | — | — | — |

---

## 4. Environment PBR Material Scans & HDRIs (CC0 / Fab Standard Free)

| Material / HDRI ID | Provider | Author | License | Source URL | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| *(Pending Phase 3A lock — Poly Haven / ambientCG / Smithsonian CC0)* | — | — | CC0 1.0 | — | 2K/4K PBR ORM & EXR sky lighting |

---

## 5. Spatial Audio & Foley Banks (`.opus` 3D HRTF)

| Audio Pack / Clip ID | Provider | Author | License | Source URL | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| *(Pending Sprint V3.0 / Phase 3A — Sonniss GDC / Freesound CC0)* | — | — | CC0 1.0 / Sonniss Royalty-Free | — | 5-layer historical gunfire, cloth foley, footsteps, rain, reverb IRs |

---

## 6. CC-BY 4.0 Attribution Copy (In-Game Credits Block)

```text
Project: 54 uses select third-party 3D models and media licensed under Creative Commons Attribution 4.0 International (CC-BY 4.0).
Full license text: https://creativecommons.org/licenses/by/4.0/

[CC-BY 4.0 author credits will be appended here as each Phase 3A/3B CC-BY 4.0 asset is registered in art-pipeline/ASSET_PROVENANCE.json.]
```
