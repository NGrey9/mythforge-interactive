---
name: bodycam-optics-and-freeaim-feel
description: Exact mathematical formulas, UE5 HLSL Post-Process shader blueprints, Free-Aim Deadzone controller math, 2nd-order Spring-Damper Procedural Recoil, sluggish Auto-Exposure, and physical ballistics penetration specs to achieve hyper-realistic Bodycam/Unrecord visual and gunplay feel at 60 FPS.
---

# Bodycam Optics, Free-Aim Deadzone & Procedural Gunplay Spec

Use this skill whenever designing or implementing the **camera, post-process shaders, weapon handling, recoil, or ballistic physics** of **Project 54**. This is the technical core that sells the *"is this real footage?!"* illusion.

## 1. Bodycam Optical Post-Process Pipeline (UE5 HLSL)

### A. Barrel / Fisheye Lens Distortion
Apply in a Post-Process Material (`Blendable Location: After Tonemapping` or `Replacing Tonemapper` for UI-clean warp) with a configurable `DistortionStrength` (`0.0` = Comfort/Off, `0.65` = Authentic Bodycam default, `1.0` = Wide Fisheye):
```hlsl
// Centered normalized UV in [-1, 1] adjusted by AspectRatio
float2 centered = (UV - 0.5) * float2(AspectRatio, 1.0) * 2.0;
float r2 = dot(centered, centered);
float r4 = r2 * r2;
// Brown-Conrady radial barrel distortion
float k1 = 0.18 * DistortionStrength;
float k2 = 0.04 * DistortionStrength;
float scale = 1.0 + k1 * r2 + k2 * r4;
// Zoom compensation so corners never sample black outside [0,1]
float zoom = 1.0 / (1.0 + k1 * 1.15 + k2 * 1.32);
float2 warpedUV = ((centered * scale * zoom) / (float2(AspectRatio, 1.0) * 2.0)) + 0.5;
```

### B. Radial Chromatic Aberration (Cheap Rugged Lens Look)
Scale RGB channel separation by $r^3$ so the center remains sharp for iron-sight aiming while edges split subtly:
```hlsl
float caOffset = 0.0045 * DistortionStrength * pow(sqrt(r2), 3.0);
float2 dir = normalize(centered + 1e-5);
float R = SceneTexture(warpedUV + dir * caOffset).r;
float G = SceneTexture(warpedUV).g;
float B = SceneTexture(warpedUV - dir * caOffset).b;
```

### C. Sluggish Auto-Exposure (Eye Adaptation Blowout)
Configure UE5 Post-Process Volume (`Metering Mode: Auto Exposure Histogram`):
- `Min EV100`: `-2.0` (deep dark colonial hallway / trench dugout)
- `Max EV100`: `+5.5` (blinding misty street / monsoon break)
- `Speed Up` (dark → bright): `1.8` (creates a brief **0.4–0.7s realistic white-out glare** when breaching into daylight!)
- `Speed Down` (bright → dark): `0.9` (brief tense blindness stepping into a dark bunker!)
- Add subtle dynamic film/sensor grain (`Intensity: 0.12–0.22` scaled higher in dark areas), rain/mud droplet normal mask on lens edge, and physical soft vignette (`0.35–0.55`).

## 2. Decoupled Free-Aim Deadzone Controller (No Glued Gun!)

Unlike arcade FPS games where the barrel is welded to screen center, the weapon aims freely within an elliptical chest-harness deadzone before turning the torso/camera:

### Algorithm Constants
- `DeadzoneMaxYawDeg`: `±11.0°` (hipfire), `±2.5°` (ADS / Iron Sights)
- `DeadzoneMaxPitchDeg`: `±8.0°` (hipfire), `±2.0°` (ADS / Iron Sights)
- `CameraTurnLagSpeed`: `7.5` (torso follows weapon naturally with inertia)
- `WeaponInterpSpeed`: `18.0` (snappy wrist response inside deadzone)
- `AutoCenterRate`: `1.8` (gentle elastic pull back toward chest center when mouse is still)

### Per-Tick Logic (Frame-Rate Independent)
1. Read raw `LookDelta (dX, dY)` from Enhanced Input.
2. Add `LookDelta` to `WeaponAimOffset (Yaw, Pitch)`.
3. Compute elliptical overflow outside `(DeadzoneMaxYaw, DeadzoneMaxPitch)`:
   - Any overflow `(OverflowX, OverflowY)` is immediately forwarded to `AddControllerYawInput` / `AddControllerPitchInput` (rotating the body!).
   - Also apply soft proportional pull (`0.18 * WeaponAimOffset * DeltaTime`) when near the outer 35% rim of the deadzone so turning feels organic and never "hits a brick wall".
4. Clamp `WeaponAimOffset` strictly inside the ellipse.
5. **CRITICAL AIMING RULE:** Bullets ALWAYS fire along the **actual 3D barrel muzzle socket forward vector** — NEVER from camera center! (This makes iron sights, barrel alignment, and CQB hipfire instinctively realistic!).

## 3. 2nd-Order Spring-Damper Procedural Recoil & Locomotion Inertia

Drive 6-DOF weapon offset (`Location X,Y,Z` + `Rotation Pitch,Yaw,Roll`) in C++ / AnimBP via damped harmonic oscillator:
$$\vec{a} = k \cdot (\vec{x}_{\text{target}} - \vec{x}) - c \cdot \vec{v}$$
- **On Fire Impulse:** Add backward kick `Location.X -= KickBackCm` (`3.5–6.5 cm` for 7.5mm/7.62mm bolt-action; `1.4–2.4 cm` for 9mm MAT-49), upward pitch kick `+PitchDeg`, randomized slight horizontal yaw & roll snap (`±1.2°`), and brief rotational camera punch!
- **Recommended Spring Constants:**
  - Heavy Rifle (MAS-36 / Mosin): `Stiffness k = 140`, `Damping c = 16` (sharp kick, weighty recovery)
  - SMG (MAT-49 / Sten / PPSh): `Stiffness k = 220`, `Damping c = 21` (snappy cyclic rattle)
- **Torso-Mounted Camera Physics:**
  - Camera mounted on upper chest (`Z = 138 cm`, `Right = +8 cm`) OR shoulder/helmet mount (`Z = 158 cm`, `Right = +10 cm` — slightly cleaner for ADS sight alignment!).
  - Blend 2 octaves of Perlin Noise scaled by `Velocity / MaxSprintSpeed` + heart-rate multiplier when suppressed/wounded.
  - **MANDATORY COMFORT SLIDER:** Expose `CameraStabilityMode` (`Authentic 100%` / `Reduced Shake 45%` / `Minimal Motion 15%`) so motion-sensitive players never get nauseous!

## 4. Physical Ballistics & Surface Penetration Matrix

| Surface Material | Max Penetration (9mm SMG) | Max Penetration (7.5mm / 7.62mm Rifle) | Energy Loss per `10 cm` | Impact VFX / Audio Tag |
| :--- | :--- | :--- | :--- | :--- |
| **Wooden Door / Shutter** | `8 cm` (penetrates!) | `25 cm` (clean through!) | `-25%` | `Impact.Wood.Splinter` |
| **Colonial Plaster / Thin Brick** | `4 cm` (chips only) | `14 cm` (penetrates thin partition!) | `-55%` | `Impact.Plaster.DustCloud` |
| **Wet Mud / Sandbag Parapet** | `0 cm` (stopped) | `18 cm` (stopped by thick `>= 30 cm` sandbag) | `-75%` | `Impact.Dirt.MudSpray` |
| **Concrete / Thick Masonry** | `0 cm` (ricochet) | `0 cm` (spall + ricochet) | `-100%` | `Impact.Concrete.Spall` |
| **Corrugated Iron / Car Door** | `0.3 cm` (penetrates) | `1.0 cm` (clean through!) | `-20%` | `Impact.Metal.SparkPing` |
