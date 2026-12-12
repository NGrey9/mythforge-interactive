---
name: bodycam-spatial-audio-and-diegetic-ux
description: FMOD Indie Free + Steam Audio (100% free) spatial acoustics architecture for Project 54 Bodycam FPS. Covers 5-layer historical gunshot design, brick/trench Acoustic Occlusion, explosion Tinnitus, raw Vietnamese/French callouts, Zero-HUD Diegetic UX, and Motion Sickness accessibility.
---

# Bodycam Spatial Audio & Diegetic UX Spec ($0 Pipeline)

Use this skill whenever designing audio architecture, SFX manifests, voice callouts, HUD/menus, or accessibility specs in `design/audio-ui/`. In a *Bodycam*-style FPS with **Zero-HUD**, **audio IS your radar, your threat indicator, and 50% of photorealism**.

## 1. 100% Free Commercial-Safe Audio Tech Stack
- **Middleware:** **FMOD Studio (Indie Free License — \$0 for projects with dev budget < \$200K)** OR native **UE5 MetaSounds**.
- **3D Acoustics & Occlusion:** **Steam Audio (Apache 2.0 — 100% Free)** integrated as an FMOD/UE5 spatializer for physics-based **HRTF**, **Real-Time Geometry Occlusion**, **Transmission through brick/wood walls**, and **Convolution Reverb**.
- **Free Legal Sound Libraries:** **Sonniss GDC Free Audio Bundles** (hundreds of GB of pro Foley/explosions/impacts), **Freesound CC0**, procedural synthesis/layering in **Audacity / Reaper Eval / Vital Free**.

## 2. The 5-Layer Realistic Gunshot Formula (FMOD Event Spec)
Never use a single flat `.wav` file for a 1946–1954 rifle! Every weapon event (`event:/Weapons/<WeaponId>/Fire`) MUST layer 5 dynamic stems driven by FMOD parameters (`DistanceM`, `IsIndoor`, `WallOcclusion`):
1. **Mechanical Core (`0–5 m`):** Crisp steel bolt slap, firing pin click, brass casing bounce on brick vs. mud (`SurfaceType` parameter!).
2. **Muzzle Transient Crack (`0–40 m`):** Violent high-SPL pressure crack (especially deafening indoors with MAS-36 / Mosin-Nagant M44!).
3. **Indoor Slapback Reverb (`IsIndoor = 1.0`):** Tight, harsh `0.35–0.9s` plaster/brick hallway reflections that slam the camera microphone limiter (slight analog clipping/compression = instant *Bodycam* authenticity!).
4. **Exterior Valley / Street Tail (`IsIndoor = 0.0`):** Rolling `1.5–3.2s` rolling echo off Hanoi colonial facades or Điện Biên Phủ valley hills.
5. **Sub-Bass Body Thump (`40–120 Hz`):** Physical chest-mounted mic thud when firing or when enemy rounds strike nearby cover.

### Tactical Threat & Shockwave Audio
- **Supersonic Bullet Snap + Whiz:** Triggered when a round passes within `250 cm` of player — sharp whip-crack (`> 343 m/s` rifle rounds) followed by delayed distant muzzle boom!
- **Explosion Tinnitus & Ear Recovery:** On grenade/artillery blast within `800 cm`: trigger FMOD Snapshot `snapshot:/Audio/Tinnitus` (drops master low-pass to `600 Hz`, adds subtle `4.2 kHz` ring — **with mandatory Accessibility Toggle to replace high-pitch ring with muffled bass rumble!** — smoothly recovering over `4.5s`).
- **Acoustic Wall Occlusion:** Steam Audio automatically low-passes footsteps, French callouts, and gunfire behind brick/earth walls so players can track enemies moving in the next room by ear alone!

## 3. Zero-HUD Diegetic UX & Motion-Sickness Accessibility
- **During Active Combat (Default Authentic Mode):**
  - **NO crosshair, NO minimap, NO floating ammo number, NO damage arrows, NO floating enemy nametags.**
  - **Diegetic Ammo Check (`Hold R` / `Gamepad X`):** Soldier tilts rifle/pulls mag slightly to visually inspect remaining rounds/stripper clip + quiet whispered mental count or tactile visual glance.
  - **Diegetic Health & Stamina:** Heavy ragged breathing, heartbeat pulse, slight desaturation + subtle vignette edge darkening (never ugly full-screen red jam!).
  - **Optional Subtle Camera Overlay (Toggleable):** Minimalist corner archival/bodycam stamp (configurable per Director's choice: modern `CAM-54 // REC` OR ultra-clean raw 1954 lens with zero digital text).
- **Mandatory Accessibility & Comfort Menu (Prevents Refunds on Steam!):**
  - `Camera Shake Intensity`: `100% Authentic` / `50% Balanced` / `15% Comfort`
  - `Fisheye Lens Distortion`: `0% – 100%` slider
  - `Field of View (FOV)`: `75° – 110°` slider
  - `Tinnitus High-Pitch Replacement`: `On / Off` (replaces piercing 4 kHz tone with warm muffled underwater filter)
  - `Directional Subtitles`: Optional compact EN/VI subtitles for tactical French/Vietnamese callouts (`[FR] "Grenade!"`).
