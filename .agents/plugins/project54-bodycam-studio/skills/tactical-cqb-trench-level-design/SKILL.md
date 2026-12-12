---
name: tactical-cqb-trench-level-design
description: Spatial metrics (cm), cover height calibration against chest/helmet Bodycam mounts, anti-head-glitching sightline rules, dark-to-bright Auto-Exposure choke points, and JSON blockout schema for 1946 Hanoi CQB and 1954 Dien Bien Phu trench battlefields.
---

# Tactical CQB & Trench Level Design (Bodycam FPS Metrics)

Use this skill whenever designing battlefield layouts, cover geometry, lighting contrast zones, or `blockout-coordinates.json` for **Project 54**. Bodycam FPS levels live or die on **millimeter-honest spatial proportions** and **light-to-dark tension**.

## 1. Exact Bodycam Character & Cover Metrics (UE5 Centimeters)

| Metric | Exact Value (`cm`) | Engineering Reason |
| :--- | :--- | :--- |
| **Standing Character Height** | `180 cm` | True human scale for Megascans doorways & furniture |
| **True Eye Height (Standing)** | `165 cm` | Line-of-sight reference for ADS iron sights |
| **Bodycam Mount Height** | `142 cm` (chest-upper) or `158 cm` (helmet-side) | **CRITICAL:** Barrel/muzzle height in hipfire is `~132 cm`! |
| **Crouch Height / Eye / Muzzle** | `118 cm` / `105 cm` / `92 cm` | Must sit cleanly behind low cover without exposing head |
| **Prone Height / Eye** | `45 cm` / `32 cm` | Trench crawl & shell-crater survival |
| **Low Cover (Barricade / Sandbag / Sill)** | **`105 – 115 cm`** | Protects crouching player (`105 cm`), clears standing muzzle (`132 cm`) so player **NEVER shoots into their own cover wall!** |
| **High Cover (Doorframe / Pillar / Wall)** | `>= 210 cm` | Allows tactical Lean Left / Lean Right (`±22°` roll + `±28 cm` lateral shift) |
| **Colonial Interior Doorway** | `110 cm` wide × `230 cm` tall | Tight CQB framing; wide enough for 1 soldier + clean AI NavMesh (`AgentRadius = 34 cm`) |
| **Colonial Hallway / Alley Width** | `220 – 320 cm` | Forces lethal close-range tension + loud slapback audio reverb |
| **Assault Trench (1954 Đồi A1)** | `135 cm` wide × `195 cm` deep | Standing soldier (`180 cm`) safely below parapet; **Firing Step (`45 cm` high × `50 cm` deep)** lifts soldier to `225 cm` to shoot cleanly over rim! |
| **Bunker Firing Slit (Lô cốt)** | `90 cm` wide × `35 cm` tall at `130 cm` height | Authentic narrow machine-gun killzone forcing smoke/flank/grenade tactics |

## 2. The 4 Pillars of Photorealistic Bodycam Map Design
1. **Lighting Contrast Transitions (Auto-Exposure Choreography):**
   - Deliberately alternate **Dark Interior / Covered Dugout** (`EV -1.5`) ↔ **Blinding Exterior Street / Monsoon Ridge** (`EV +5.0`) at key combat thresholds. That 0.5-second blinding glare when kicking open a shuttered door or exiting a bunker is *pure Bodycam magic*!
2. **Every Killzone Must Have ≥ 2 Tactical Solutions:**
   - Never design an unfair sniper corridor with only 1 frontal charge path. Always provide:
     - **Route 1 (Direct Suppression + Smoke):** Pin enemy MG with squad rifle fire while advancing cover-to-cover.
     - **Route 2 (Flank / Breach):** Blown-out brick wall hole (*đục tường thông nhà* in 1946) or secondary zigzag trench sap (*hào nhánh* in 1954) to flank behind enemy cover.
3. **Zero Head-Glitching & Clean Muzzle Clearance:**
   - Because bullets spawn from the **real 3D muzzle** (not eye center), NEVER build waist-high cover taller than `118 cm` unless it has a clear lean corner or firing step — otherwise players will shoot dirt/brick directly in front of their own barrel!
4. **Compact, Hyper-Detailed Footprint (`10–15 Minute Vertical Slice`):**
   - Keep total playable footprint tightly bounded (`~140 m × 90 m` max = `14,000 × 9,000 cm`). A small, hyper-detailed historic block or trench hill beats a barren 2 km map every single time on a `$0` budget!

## 3. Required `blockout-coordinates.json` Schema (Contract for Kaggle Blender Automation)
Every level spec MUST output `design/levels/blockout-coordinates.json` following this schema so `photoreal-tech-artist` can auto-generate the 3D greybox mesh in Blender on Kaggle GPU T4 x2:
```json
{
  "unit": "cm",
  "origin": [0, 0, 0],
  "map_name": "VerticalSlice_Map",
  "lighting_zones": [
    {"id": "LZ_Hallway", "type": "dark_interior", "target_ev100": -1.5, "bounds_min": [0,0,0], "bounds_max": [1200,300,340]}
  ],
  "primitives": [
    {"id": "Wall_North_01", "shape": "box", "role": "high_cover_brick", "pos": [600, 0, 170], "size": [1200, 30, 340], "rot_z": 0}
  ],
  "cover_nodes": [
    {"id": "COV_01", "pos": [450, 120, 0], "facing_deg": 90, "height_type": "low_110cm", "can_lean_left": true, "can_lean_right": false}
  ],
  "spawn_and_objectives": [
    {"id": "OBJ_01", "type": "player_spawn", "pos": [100, 150, 0]}
  ]
}
```
