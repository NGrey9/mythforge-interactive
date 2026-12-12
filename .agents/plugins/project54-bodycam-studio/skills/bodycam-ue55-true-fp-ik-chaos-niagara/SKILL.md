---
name: bodycam-ue55-true-fp-ik-chaos-niagara
description: Exact Reissad Studio Bodycam (UE5.5) technical blueprint for True First-Person Full-Body IK, Control Rig, Physics Control Component, Chaos Destruction, Niagara VFX, MetaSounds Chest-Mic Acoustics, and TSR/FSR3/DLSS upscaling at $0 cost.
---

# Bodycam UE5.5 Full-Stack Realism Architecture (True-FP, IK, Physics, Chaos, Niagara, MetaSounds)

Use this skill whenever implementing or auditing **Project: 54** systems in `ue5-project/Project54/` or `src/gameplay/core/` to guarantee **100% technical parity with Reissad Studio's *Bodycam* (Unreal Engine 5.5)**.

## 1. True First-Person (`TFPP`) Full-Body Camera Socket
- **NEVER use floating FPS arms.** Render the full skeletal mesh (`OwnerNoSee = false`) with head bone hidden or separated into a shadow-only mesh (`bCastHiddenShadow = true`) so the camera never clips into teeth/eyeballs.
- Attach `USpringArmComponent` directly to socket `BodycamHarnessSocket` on `spine_03` (chest harness, standing `142 cm AGL`, crouch `105 cm AGL`, prone `38 cm AGL`).
- Configure organic lag:
  - `TargetArmLength = 0.0f`
  - `bEnableCameraLag = true`, `CameraLagSpeed = 16.0f`, `CameraLagMaxDistance = 8.0f` (cm)
  - `bEnableCameraRotationLag = true`, `CameraRotationLagSpeed = 14.0f`
  - Scaled cleanly by `CameraStabilityScale` (`0.15..1.0`) for Motion Sickness Comfort!

## 2. Procedural Control Rig (`FBIK` + `AimConstraint` + Gait/Breath/Prone)
- Solve deterministic 2-bone analytical IK + Spine Twist distribution (`spine_01: 20%`, `spine_02: 35%`, `spine_03: 45%`) in pure C++20 (`TrueFirstPersonIK.h/.cpp`) so it is 100% unit-testable in Codespaces/CI AND driven live by `UP54BodycamAnimInstance` in UE5.5.
- Lock left hand (`hand_l`) onto weapon `GripSocket_L` and right hand (`hand_r`) onto `GripSocket_R` across:
  - Standing hipfire (`Free-Aim Deadzone ±11° × ±8°`)
  - Iron-sight ADS (`±2.2° × ±1.8°`, eye aligned to `RearSightSocket`)
  - Tactical Leaning (`Q/E ±20°` roll + `28 cm` lateral shoulder offset)
  - **Prone Crawl (`38 cm` height, full 360° crawl velocity — solving the 2011 game's immobile-prone flaw!)**
  - **Parapet Blind-Fire / High-Ready** and **Diegetic Mag-Check** (`Hold R >= 0.35s`).
- Dual-harmonic procedural locomotion oscillator:
  - Footstep vertical heave + lateral sway + subtle roll driven by real ground speed (`0..480 cm/s`) + landing compression dip (`-12 cm` damped spring).

## 3. Physics Control Component & Physical Hit/Recoil Reactions
- Drive weapon recoil angular impulse directly into `spine_03`, `clavicle_r`, `upperarm_r` via UE5.5 `UPhysicsControlComponent` profiles (`AngularStrength`, `AngularDampingRatio`, `ExtraDamping`).
- On lethal ballistic impact: transition instantaneously from powered skeletal pose to **Chaos Ragdoll** preserving residual bullet momentum impulse (`Impulse = MassKg * VelocityMPS * 0.42`) at the exact hit bone (`head`, `spine_03`, `pelvis`, `thigh_l/r`).

## 4. Chaos Physics Destruction & Decal Pooling
- Every cover material in `penetration-matrix.json` maps to a **Chaos Geometry Collection** fracture profile + **Pooled Impact Decal** (`MaxActiveDecals = 96`, ring-buffered for `60 FPS`):
  - `Wood_Timber` / `Wood_Medium`: directional splinter fracture + wood-chip Niagara burst.
  - `Sandbag_Wet`: localized burlap tear + pouring wet red-clay stream + height slump.
  - `Brick_Masonry` (Hanoi 1946 & Hill A1 Hầm Ngầm): chunk spalling + lime-plaster dust cloud + breachable partition walls (`Bom ba càng` / `Bangalore` / `960 kg TNT`).
  - `Clay_Mud`: wet mud splash cone (triggers camera lens mud-droplet mask within `4.5 m`).

## 5. Niagara VFX & Pooled Physical Casings
- `NS_P54_MuzzleCordite`: 3-layer gas blast + lingering drifting white-grey 1954 cordite smoke catching Lumen flare/sky bounce.
- `NS_P54_BrassCasing`: physically colliding ejected brass shells (bolt-cycle for `Mosin-Nagant M44`, rapid side-eject for `MAT-49` / `PPSh-41`).
- `NS_P54_MonsoonRain`: GPU sprite rain streaks anchored to camera frustum + splash ripples on wet puddles.
- `NS_P54_960kgDetonation`: 3-stage subterranean shockwave (ground heave → 45m red-clay/timber debris dome → hanging ash/ember haze).

## 6. MetaSounds + Steam Audio Chest-Mic Acoustics
- Combine **Steam Audio** (ray-traced occlusion/transmission/reflection through brick & clay trenches) with **UE5.5 MetaSounds** procedural 5-layer gunshot synthesis + **Chest-Mic Soft-Clipper / Dynamic Limiter** (`-3 dBFS` ceiling with warm `tanh` transient saturation when SPL > `135 dB` within `2.5 m`), creating the unmistakable raw combat-recording crack of *Bodycam*.

## 7. UE5.5 Performance & Upscaling Guardrails (`60 FPS` / `<= 6 GB VRAM`)
- Enable **Nanite**, **Software/Hardware Lumen** (`r.Lumen.HardwareRayTracing=0` default for 6GB cards, toggleable `=1` for RTX), **Virtual Shadow Maps (`r.Shadow.Virtual.Enable=1`)**, **TSR** default + runtime plugin hooks for **AMD FSR 3** and **NVIDIA DLSS**.
- Strict Texture Streaming Pool: `r.Streaming.PoolSize=2200` (`<= 5.5 GB` total VRAM).
