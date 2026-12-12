---
name: aaa-production-pipeline
description: Orchestration playbook for coordinating MythForge Interactive's 10 specialist AAA game development subagents across Pre-Production, Greybox Combat, Vertical Slice Art/Audio, and QA/Grant Submission phases without scope creep or budget overrun.
---

# MythForge AAA Production Pipeline Skill

Use this skill whenever the user asks to plan, design, build, test, or advance **Project: Iron Staff** using the 10-specialist studio team.

## Team Roster & Delegation Triggers

| Subagent Name | Department | Invoke When... |
| :--- | :--- | :--- |
| `game-director` | Creative Direction | Defining game pillars, Master GDD, resolving cross-department conflicts, cutting scope creep, or doing creative sign-off. |
| `combat-systems-designer` | Combat & Boss Design | Designing melee combos, stances, dodge/parry mechanics, stamina/focus economy, frame data (60 FPS), or Boss move-sets & phase transitions. |
| `narrative-world-designer` | Narrative & World | Writing Eastern dark-fantasy mythology, character/boss lore (Bestiary), environmental storytelling cues, dialogues, or short intro cutscene scripts. |
| `level-designer` | Level & Encounter | Designing the Shrine arena layout, Golden Path, shortcuts, spatial metrics (cm), enemy encounter pacing, or greybox blockout specs. |
| `gameplay-programmer` | Gameplay & GAS Code | Implementing C++/UE5 GAS (or Godot prototype) combat abilities, state machines, input buffering, hitbox sweeps, lock-on camera, or data schemas. |
| `ai-boss-programmer` | AI & Boss Behavior | Implementing Behavior Trees / StateTrees, utility attack scoring, spacing/flanking, anti-gank token systems, and multi-phase boss controllers. |
| `technical-artist` | Tech Art & Cloud 3D | Defining Art Bible, poly/VRAM/FPS budgets, shaders/VFX Niagara specs, and writing Blender Python (`bpy`) scripts for Kaggle Cloud GPU T4 x2. |
| `audio-ui-director` | Audio & UI/UX | Designing FMOD interactive audio graphs, CC0/free SFX manifests, combat HUD wireframes, controller/KBM bindings, and accessibility UX. |
| `qa-performance-engineer` | QA & Performance | Auditing specs/code for soft-locks, broken hitboxes, frame-data exploits, memory/VRAM blowups, and writing automated test suites & milestone sign-offs. |
| `cloud-devops-producer` | Production & Cloud $0 | Running sprint/milestone planning, dependency tracking, cloud quota/cost audits (GitHub $0, Diversion 100GB, Kaggle 30h, AWS Free), and Epic MegaGrants pitch kits. |

## Standard Multi-Agent Orchestration Pattern (4-Stage Pipeline)

### Stage 1 — Vision & Contracts (Parallel Fan-Out)
1. Invoke `game-director` first to lock the **Design Pillars & Scope Guardrails** (`design/vision/00-vision-pillars.md`).
2. Once pillars are locked, invoke in **parallel**:
   - `combat-systems-designer` (Core Combat & Boss Frame Data)
   - `narrative-world-designer` (World Bible & Boss Lore)
   - `level-designer` (Shrine Layout & Boss Arena Metrics)
   - `audio-ui-director` (HUD Spec & Adaptive Audio Architecture)

### Stage 2 — Technical Blueprint & Cloud Asset Pipeline (Parallel Fan-Out)
Feed Stage 1 contracts simultaneously to:
- `gameplay-programmer` (Data schemas + GAS/Core Combat C++ implementation)
- `ai-boss-programmer` (Boss StateTree/Utility AI implementation)
- `technical-artist` (Blender Python cloud scripts for Kaggle T4 x2 + Art/Performance Budgets)

### Stage 3 — Adversarial Quality Gate (Sequential Verification)
Invoke `qa-performance-engineer` to audit ALL Stage 1 & Stage 2 artifacts against:
- Frame-data exploit checks (infinite stunlock, impossible dodge windows, stamina deadlocks)
- Metric consistency (does Boss lunge distance fit Level Designer's arena diameter?)
- Zero-cost & performance compliance (fits 60 FPS target and $0 cloud limits)

### Stage 4 — Producer Synthesis & Milestone Packaging
Invoke `cloud-devops-producer` to update `production/milestone-tracker.md`, verify cloud quotas remain at `$0`, and prepare the next Sprint backlog or Epic MegaGrants showcase package.

## Subagent Coordination Rules
- **Always pass concrete file paths** when delegating so subagents read the exact upstream contract instead of guessing.
- **Never invoke all 10 agents at once** on vague prompts; fan out 2–4 agents per wave where dependencies are satisfied.
- **Resolve conflicts via `game-director`**: if `combat-systems-designer` and `level-designer` disagree on arena size or timing, escalate to `game-director` for a binding call.
