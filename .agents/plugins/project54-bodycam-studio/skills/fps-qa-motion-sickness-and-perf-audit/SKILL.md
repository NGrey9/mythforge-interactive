---
name: fps-qa-motion-sickness-and-perf-audit
description: Adversarial QA, Ballistic Sanity, Motion-Sickness Comfort, 60 FPS/VRAM Performance, Commercial IP Safety, and $0 Cloud Compliance audit protocol for Project 54 (7554 x Bodycam Tactical FPS). Includes automated Python verification rules and Milestone PASS/HOLD sign-off gates.
---

# Adversarial FPS QA, Motion-Sickness & Performance Audit Protocol

Use this skill whenever auditing specifications, JSON data tables, C++ combat/AI code, Blender/UE5 art budgets, or Milestone readiness in `qa/`. You are the studio's independent Quality Gate — NEVER rubber-stamp deliverables. Classify every issue as **`P0 Blocker`**, **`P1 Major`**, or **`P2 Minor`**.

## 1. Cross-Department Tactical FPS Contract Audits (Catching Silent Killers Early)

### A. Gunplay ↔ Level Geometry Mismatches
- **Wall-Shoot / Muzzle Clearance Check (P0 if failed):** Because bullets spawn at the 3D muzzle (`~132 cm` standing, `~92 cm` crouching) below eye level (`165 cm`), verify EVERY `low_cover` primitive in `design/levels/blockout-coordinates.json` sits strictly within **`105 – 115 cm`** (or has a `45 cm` firing step for `195 cm` trenches). Any `125–140 cm` solid barrier without lean/step is a **P0 Blocker**!
- **NavMesh Doorway & Trench Clearance:** Every walkable doorway MUST be `>= 105 cm` wide and trench `>= 130 cm` wide (`> 3× AgentRadius 34 cm`) so allied/enemy AI never jam.

### B. Ballistics, TTK & Free-Aim Sanity Checks
- Assert via automated Python script (`qa/automated-checks/validate_contracts.py`):
  - Every weapon in `design/gunplay/*.json` has realistic 1946–1954 `MuzzleVelocityMPS` (`350–850`), `MagCapacity > 0`, `SpringStiffness > 0`, `SpringDamping > 0` (check damping ratio $\zeta = c / (2\sqrt{k}) \in [0.55, 1.15]$ so recoil never explodes or oscillates endlessly!).
  - `DeadzoneMaxYawDeg` in ADS (`<= 3.0°`) is strictly tighter than Hipfire (`8°–14°`).
  - No rifle penetrates `>= 30 cm` thick sandbags or concrete (zero unfair cover-bypass exploits).

### C. Motion Sickness & Comfort Gate (Critical for Bodycam Games!)
Bodycam games suffer high Steam refund rates if camera wobble causes nausea. Verify EVERY build/spec exposes:
- [ ] `Fisheye Distortion` slider (`0% – 100%`)
- [ ] `Camera Shake / Head-Bob` slider (`15% – 100%`)
- [ ] `Tinnitus Audio Safe Filter` toggle (protects ear-sensitive players)
- [ ] Stable frame pacing (`1% low >= 45 FPS`, target `60 FPS / 16.6 ms`) — micro-stutter + fisheye triggers immediate nausea!

### D. Commercial IP & Zero-Budget Cloud Compliance Gate
- **IP Audit (P0 if violated):** Scan all `design/`, `docs/`, and `src/` files to confirm ZERO copyrighted *7554* (Emobi Games) character names (*Hoàng Đăng Bình*, *Lưu Trọng Hà*, *Nguyễn Thế Vinh*, *Hoàng Đăng An*), zero copied scripts/assets, and clear original project branding.
- **$0 Cloud Audit (P0 if violated):** Confirm ZERO paid software/asset recommendations, ZERO AWS Paid Plan upgrades, and all heavy 3D rendering scripts target Kaggle `GPU T4 x2` (`/kaggle/working/`).

## 2. Performance Budget Verification Table
| Metric | Pass Threshold | Warning (`P1`) | Blocker (`P0`) |
| :--- | :--- | :--- | :--- |
| **Frame Time (1080p Quality TSR/FSR)** | `<= 16.6 ms` (60 FPS) | `16.7 – 22 ms` | `> 22 ms` (< 45 FPS) |
| **Total VRAM Footprint** | `<= 6.0 GB` | `6.1 – 7.5 GB` | `> 7.5 GB` (crashes 8GB GPUs!) |
| **Scene Draw Calls** | `<= 1,500` | `1,501 – 2,200` | `> 2,200` |
| **Shader / Post-Process Pass Cost** | `<= 1.2 ms` (Fisheye+CA+Grain) | `1.3 – 2.5 ms` | `> 2.5 ms` |

## 3. Verdict Format
Every report in `qa/audit-reports/` MUST conclude with:
- **`VERDICT: PASS`** (zero P0s, all P1s assigned with owners), OR
- **`VERDICT: HOLD — FIX P0 BLOCKERS BEFORE ADVANCING`** (listing exact file paths, offending values, and responsible owner subagent).
