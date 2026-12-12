---
name: ue5-fps-cpp-architecture
description: Data-driven Unreal Engine 5 C++ architecture for Project 54 Bodycam FPS. Defines decoupled pure-C++ combat/ballistics/recoil kernels unit-testable in GitHub Codespaces ($0), UWeaponDataAsset JSON loaders, Enhanced Input free-aim plumbing, pooled physical projectiles with wall penetration, and diegetic state machines.
---

# UE5 C++ Tactical Bodycam FPS Architecture

Use this skill whenever architecting or writing C++ code in `src/gameplay/`. The core engineering principle: **Decouple pure simulation math from Unreal UObjects** so 100% of ballistics, penetration, deadzone aiming, spring recoil, and injury logic compiles and passes automated unit tests inside **GitHub Codespaces (`$0` Linux g++/clang/Catch2 or CTest)** without needing a local UE5 editor build!

## 1. Two-Layer Module Architecture (`src/gameplay/`)
```text
src/gameplay/
├── core/                         # Pure Standard C++20 (ZERO UE headers! Builds & tests in Codespaces $0)
│   ├── FreeAimController.h/.cpp  # Elliptical deadzone, torso overflow, auto-centering math
│   ├── SpringRecoilSolver.h/.cpp # 2nd-order 6-DOF spring-damper solver + Perlin bob
│   ├── BallisticsSolver.h/.cpp   # Gravity drop, air drag, surface penetration & damage falloff
│   ├── WeaponStateMachine.h/.cpp # Idle/ADS/Fire/BoltCycle/MagCheck/Reload/Jam-safe FSM
│   └── HealthSuppression.h/.cpp  # High-lethality zones (Head/Torso/Limb), bleeding, suppression
├── ue5/                          # Thin Unreal Engine 5 C++ Adapters wrapping core/
│   ├── BodycamCharacter.h/.cpp   # Enhanced Input, Lean ±22°, Camera Mount, AnimBP bridge
│   ├── WeaponDataAsset.h         # UPrimaryDataAsset populated from design/gunplay/*.json
│   └── BallisticProjectile.h/.cpp# Pooled swept line-trace/substepped physical bullet actor
├── schemas/                      # JSON schemas matching design/gunplay/ contracts
└── tests/                        # Runnable C++ / Python automated test suite (CI-ready)
```

## 2. Critical Engineering Invariants (Zero-Bug Tactical Gunplay)
1. **No Hitscan Cheating — Substepped Physical Ballistics:**
   - Simulate real velocity (`365–820 m/s`), gravity (`-980 cm/s²`), and per-tick swept trace `PosPrev → PosNext` (zero tunneling even at 30 FPS!).
   - When hitting a penetrable surface (`Wood`, `Plaster`, `Metal`), run an exit-trace backward from `HitPoint + Dir * MaxPenetrationCm` to measure real wall thickness; if `Thickness <= RemainingPenetration`, spawn exit-decal/particles, subtract kinetic energy, add slight deflection jitter (`±0.8–2.0°`), and continue flying!
2. **Deterministic Weapon Finite State Machine (Zero Soft-Locks):**
   - States: `Ready`, `Firing`, `BoltCycling` (for MAS-36/Mosin!), `CheckingMag` (diegetic ammo inspect), `ReloadingClip`, `ReloadingMag`, `ThrowingGrenade`, `SprintingLowReady`, `Stunned`.
   - Every state MUST define explicit `InterruptibleBy` flags (e.g., `CheckingMag` cancels instantly on `Fire` or `Sprint`; `BoltCycling` finishes or cancels on `SwapWeapon`) and a safety timeout so weapons can NEVER freeze in a locked state!
3. **True Muzzle Alignment & Wall-Obstruction Pullback:**
   - Run a short sphere trace (`35–75 cm`) from chest to muzzle; if the player walks nose-first into a wall/doorframe, smoothly fold the rifle into **High-Ready / Low-Ready Compression** (just like *Bodycam* / *Ready or Not*) instead of clipping the barrel through brick walls!
4. **Event-Driven Hooks for AI & Spatial Audio:**
   - Broadcast clean delegates on every action:
     - `OnWeaponFired(WeaponId, MuzzleLoc, MuzzleDir, LoudnessDb, IsIndoor)` → triggers `spatial-audio-ux-director` 5-layer FMOD event AND `tactical-ai-programmer` hearing stimulus!
     - `OnBulletWhizNear(ListenerLoc, VelocityMPS, DistanceCm)` → triggers supersonic crack + Suppression meter spike!
     - `OnExplosiveDetonated(Origin, RadiusCm, YieldKg)` → triggers shockwave camera knock + Tinnitus audio filter!

## 3. Codespaces Verification Command
Every commit to `src/gameplay/core/` MUST compile cleanly with strict warnings (`-Wall -Wextra -Werror`) and pass all unit tests (`ctest` / direct test binary) verifying:
- Deadzone clamp & overflow conservation
- Spring recoil convergence without NaN/oscillation explosion at `dt = 0.008s` (120 FPS) AND `dt = 0.05s` (20 FPS spike!)
- Penetration thickness energy loss matches `design/gunplay/` table 1:1.
