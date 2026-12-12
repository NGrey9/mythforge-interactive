---
name: tactical-squad-ai-and-cover
description: Military-grade tactical squad and enemy AI blueprint for Project 54 Bodycam FPS. Defines UE5 StateTree/EQS Cover Scoring, Fire-and-Maneuver flanking coordinator, Suppression & Grenade evasion, realistic Sight/Hearing perception without aimbot cheating, and friendly squad line-of-fire avoidance.
---

# Tactical Squad & Enemy AI Blueprint (1946–1954 Combat)

Use this skill whenever designing or programming enemy soldiers (French Union defenders / patrols) and allied Việt Minh squadmates in `src/ai/`. Nothing breaks Bodycam realism faster than brain-dead enemies standing in open fire OR psychic aimbots shooting through fog.

## 1. Realistic Human Perception (Anti-Aimbot Rules)
- **Visual Cone + Lighting Factor:**
  - Primary focus cone `55°` (fast spot: `0.25–0.45s` reaction time), peripheral `120°` (slower spot: `0.7–1.2s`).
  - Multiply detection time by **Target Illumination & Stance** (`Prone/Dark Interior` = `2.2×` slower detection; `Firing Muzzle Flash` = instant sound+sight lock!).
- **No Psychic Tracking Through Walls:** When line-of-sight breaks, AI stores **Last Known Position (LKP)** + velocity vector and shoots suppressively at LKP or flanks — NEVER tracks player silently through brick walls!
- **Humanized Aim Spread & First-Shot Warning Rule:**
  - First 1–2 shots upon spotting the player at mid/long range intentionally carry wider initial acquisition spread (`±3.5°`) before tightening (`±1.0°`) — creating intense bullet-whiz near misses (signature *Bodycam* terror!) instead of unfair instant off-screen death.

## 2. EQS Cover Scoring Formula (Using `design/levels/blockout-coordinates.json`)
Score candidate cover nodes `COV_xx` dynamically on threat change:
$$\text{CoverScore} = 0.40 \cdot \text{BlocksThreatLOS} + 0.25 \cdot \text{OptimalWeaponRange} + 0.20 \cdot \text{FlankAngleGain} - 0.15 \cdot \text{DistancePenalty} - 0.50 \cdot \text{ExposedToFlank}$$
- **Strict Reservation:** Once an AI claims `COV_04`, lock it in `SquadBlackboard` so two soldiers never stack inside the exact same sandbag.
- **Suppression Response:** Each bullet passing within `180 cm` adds `+25` Suppression (0–100 scale, decays `15/sec`).
  - `Suppression >= 60`: Soldier ducks hard behind cover, stops peeking, shouts *"Couvrez-moi!"* / *"Bắn áp chế!"*, and fires blind/inaccurate bursts if forced.

## 3. Fire-and-Maneuver Squad Coordinator
Never let 4 enemies charge single-file into a hallway! Run a lightweight `SquadTacticsCoordinator`:
- **Role Assignment (Dynamic per 4-man squad):**
  - `1–2× Suppressor` (SMG / BAR / Rifle): Holds high-visibility cover, fires disciplined bursts toward player's LKP.
  - `1–2× Flanker` (SMG / Rifle): Requests lateral cover nodes with `FlankAngle >= 45°`, sprints cover-to-cover while Suppressor fires!
- **Grenade & Explosive Reaction:**
  - On `OnGrenadeLanded(Pos)` within `600 cm`: `0.35s` human reaction delay → shout *"Grenade!"* (audio telegraph for player!) → sprint away from blast vector or dive prone behind hard cover.
- **Allied Squadmates (Việt Minh Teammates — Zero Frustration Rule):**
  - **Line-of-Fire Exclusion Cone:** Allies dynamically avoid pathing inside a `±18°`, `400 cm` cone in front of the player's muzzle (`AvoidPlayerBarrel` EQS penalty = `-1000`), and never block narrow `110 cm` colonial doorways!

## 4. Headless Verification (GitHub Codespaces `$0`)
Write pure C++20 / Python headless simulation tests in `src/ai/tests/` running **1,000 tactical ticks** against `blockout-coordinates.json` to assert:
- Zero AI stuck/oscillating between two cover nodes (`CoverSwitchCooldown >= 2.5s`)
- Squad properly splits into Suppressor + Flanker roles
- Allied AI never occupies player's doorway or muzzle cone for `> 0.5s`.
