---
name: bodycam-fps-production-pipeline
description: Studio orchestration playbook for Project 54 (7554 x Bodycam Photorealistic Historical Tactical FPS). Coordinates 10 specialist subagents across 4 parallel production waves while enforcing 100% IP legal safety, 12-month Vertical Slice scope discipline, and $0 zero-card-risk cloud operations.
---

# Project 54 — Bodycam Historical FPS Production Pipeline

Use this playbook to coordinate the 10-specialist studio team efficiently across all 4 production phases without scope creep, IP infringement, or budget overrun.

## 1. Team Roster & Skill Bindings

| Subagent | Role | Primary Skills | Owned Directory |
| :--- | :--- | :--- | :--- |
| `fps-game-director` | Creative & Game Director | `bodycam-fps-production-pipeline`, `indochina-1946-1954-historical-accuracy` | `design/vision/` |
| `historical-narrative-director` | Historical Consultant & Narrative | `indochina-1946-1954-historical-accuracy` | `design/narrative/` |
| `gunplay-ballistics-designer` | Lead Gunplay & Ballistics | `bodycam-optics-and-freeaim-feel`, `indochina-1946-1954-historical-accuracy` | `design/gunplay/` |
| `battlefield-level-designer` | Tactical CQB & Trench Level | `tactical-cqb-trench-level-design` | `design/levels/` |
| `fps-gameplay-programmer` | Principal UE5 C++ FPS & Camera | `bodycam-optics-and-freeaim-feel`, `ue5-fps-cpp-architecture` | `src/gameplay/` |
| `tactical-ai-programmer` | Senior Tactical Squad AI | `tactical-squad-ai-and-cover` | `src/ai/` |
| `photoreal-tech-artist` | Bodycam Shaders & Cloud 3D | `bodycam-optics-and-freeaim-feel`, `kaggle-cloud-photogrammetry-pipeline` | `art-pipeline/` |
| `spatial-audio-ux-director` | FMOD/Steam Audio & Diegetic UX | `bodycam-spatial-audio-and-diegetic-ux` | `design/audio-ui/` |
| `fps-qa-performance-auditor` | FPS QA, Motion Sickness & Perf | `fps-qa-motion-sickness-and-perf-audit` | `qa/` |
| `project54-cloud-producer` | Technical Producer & $0 Cloud | `bodycam-fps-production-pipeline` | `production/` |

## 2. 4-Wave Parallel Execution Protocol

### Wave 1A — Creative, Historical & IP Lock (Sequential Gate)
1. Invoke `fps-game-director` + `historical-narrative-director` to lock:
   - Exact Year-1 Vertical Slice battleground (e.g., *Hà Nội 19/12/1946* OR *Đồi A1 – Điện Biên Phủ 1954*)
   - Exact Camera Philosophy (*Modern Bodycam 2024 Raw Lens* vs *1954 Combat-Correspondent Hybrid Optics*)
   - 100% original character roster (zero copyrighted names/dialogue from 2011 *7554*).

### Wave 1B — Contract-First Design Fan-Out (Parallel: 3–4 Agents)
Feed Wave 1A vision simultaneously to:
- `gunplay-ballistics-designer` → `design/gunplay/` (3–4 historical weapons JSON, Free-Aim Deadzone & Spring Recoil constants, Penetration table)
- `battlefield-level-designer` → `design/levels/` (CQB/Trench `cm` metrics, Cover/Sightline graph, `blockout-coordinates.json`)
- `spatial-audio-ux-director` → `design/audio-ui/` (FMOD + Steam Audio architecture, 5-layer gunshot SFX manifest, Zero-HUD & Motion Sickness UX spec)

### Wave 2 — Engineering & Kaggle Cloud 3D Fan-Out (Parallel: 3 Agents)
Feed Wave 1B JSON/cm contracts simultaneously to:
- `fps-gameplay-programmer` → `src/gameplay/` (C++ Free-Aim/Recoil/Ballistics/Penetration kernel + Codespaces unit tests)
- `tactical-ai-programmer` → `src/ai/` (EQS Cover Scoring + Fire-and-Maneuver Squad Coordinator + 1,000-tick headless sim)
- `photoreal-tech-artist` → `art-pipeline/` (HLSL Bodycam Fisheye/Auto-Exposure shader + Kaggle GPU T4 x2 Blender greybox/bake scripts + Free Megascans manifest)

### Wave 3 — Adversarial Quality Gate (Mandatory Independent Audit)
Invoke `fps-qa-performance-auditor` to run automated Python contract checks across ALL deliverables:
- Chest-cam height (`138 cm`) vs Cover height (`100–115 cm`) anti-wall-shoot check
- Ballistic TTK & wall penetration sanity
- Motion Sickness comfort toggles (Lens Distortion / Shake / FOV)
- 60 FPS (`16.6 ms`) & `< 6 GB VRAM` budget compliance
- `$0` Cloud & Commercial IP compliance -> Issue `PASS` or `HOLD (Fix P0s)`.

### Wave 4 — Producer Synthesis & Funding Packaging
Invoke `project54-cloud-producer` to update Sprint Boards, verify zero spend across GitHub (`$0`), Diversion (`100 GB`), Kaggle (`30h/wk T4 x2`), and AWS (`Free Plan $100`), and compile Epic MegaGrants (`$5K–$75K`) pitch assets.
