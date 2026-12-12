# Project: 54 — UE5.5 MetaSounds + Steam Audio Chest-Mic Acoustics Specification

| Contract Field | Locked Specification (Wave B — WB-04) |
| :--- | :--- |
| **Document Owner** | `spatial-audio-ux-director` (`design/audio-ui/`) |
| **Audio Tech Stack (`$0.00`)** | **UE5.5 MetaSounds (Included Free)** + **FMOD Studio 2.02+ (Indie Free `< $200K`)** + **Steam Audio SDK v4.5+ (Apache 2.0)** |
| **Legal Free Audio Sources** | **Sonniss GDC Free Audio Bundles** · **Freesound.org CC0 Public Domain** · **Audacity (GPL) / Vital Free / TDR Free** · **MythForge Original Dry Mono VO (`48 kHz / 24-bit`)** |
| **Target Audio Performance** | `<= 1.2 ms` Audio Thread CPU Avg (`<= 1.8 ms` Peak) · `48` Real Voices (`128` Virtual) · `<= 180 MB` Bank RAM · `<= 128` Steam Audio RT Rays/Frame · `-14 LUFS` / `-0.3 dBFS` True Peak |
| **Runtime UE5.5 Implementation** | [P54AudioSubsystem.h](file:///d:/projects/game/ue5-project/Project54/Source/Project54/Audio/P54AudioSubsystem.h) & [P54AudioSubsystem.cpp](file:///d:/projects/game/ue5-project/Project54/Source/Project54/Audio/P54AudioSubsystem.cpp) |
| **Synchronized Contracts** | [audio-architecture-fmod-steamaudio.md](file:///d:/projects/game/design/audio-ui/audio-architecture-fmod-steamaudio.md) · [sfx-manifest.json](file:///d:/projects/game/design/audio-ui/sfx-manifest.json) · [callout-localization-vi-fr.json](file:///d:/projects/game/design/audio-ui/callout-localization-vi-fr.json) · [diegetic-ux-and-accessibility.md](file:///d:/projects/game/design/audio-ui/diegetic-ux-and-accessibility.md) · [weapons-full-campaign-1946-1954.json](file:///d:/projects/game/design/gunplay/data/weapons-full-campaign-1946-1954.json) |
| **Commercial IP & Cloud Status** | **100% Original IP (MythForge Interactive)** · **`$0.00` Out-of-Pocket** (Zero paid plugins, zero paid libraries, zero copyrighted rips) |

---

## 1. Acoustic Parity Philosophy: Reissad-Style Bodycam Audio in UE5.5

In **Project: 54**'s Zero-HUD *Combat-Correspondent Raw Lens* (`Raw1954`), players have **no minimap, no crosshair, no hitmarkers, no grenade arrows, and no floating nametags**. Spatial audio supplies **50% of photorealistic presence and 100% of tactical awareness** across all four First Indochina War (1946–1954) theaters:

1. **Raw Body-Mounted Transducer Physics:** Unlike polished cinema shooters where rifles sound pristine inside concrete rooms, a real combat chest-mounted microphone saturates dynamically when acoustic pressure crosses **`135 dB SPL`** within **`2.5 m`**, compressing room ambience and snapping open again via electret AGC release.
2. **Physics-Driven Geometry Occlusion & Pathing:** **Steam Audio (Apache 2.0)** traces direct volumetric occlusion (`Source Radius = 35 cm`, `4–8` samples, `<= 128` rays/frame) and pre-baked static pathing probes (`400 cm` trenches/streets, `250 cm` shophouses/bunkers) so French boots scraping shattered plaster behind a `14 cm` Hanoi party wall or muffled *"Grenade!"* warnings around a Hill A1 zigzag corner localize naturally by ear alone.
3. **Dual-Engine `$0.00` Architecture:** Native **UE5.5 MetaSounds** drives procedural 5-layer gunshot synthesis, sample-accurate `tanh` Chest-Mic soft-clipping, and real-time Tinnitus-Safe filtering inside UE5.5 with zero licensing cost, while maintaining 1:1 event-path parity with **FMOD Studio Indie Free** (`sfx-manifest.json`) for hybrid or middleware-backed studio builds.

---

## 2. 5-Layer Historical Gunshot MetaSound Patch (`MSS_P54_Gunshot_5Layer`)

Every firearm and ordnance event in **Project: 54** rejects flat single-WAV playback. All 12 full-campaign weapons (plus the Chapter 9 `WPN_MosinM9130_PU` sniper variant) route through the modular UE5.5 MetaSound Source graph **`MSS_P54_Gunshot_5Layer`** parameterized directly by `UP54AudioSubsystem::PlayWeaponFire5Layer(...)`.

### 2.1. Signal Flow & Graph Topology

```mermaid
flowchart LR
    IN["MetaSound Inputs<br/>DistanceM | IsIndoor | WallOcclusion<br/>SurfaceType | MicClipDrive | RoomRT60<br/>FlutterEcho | TransmissionLow/Mid/High<br/>MuzzleVelocityMPS | bIsPlayerWeapon"]

    subgraph L5["5-LAYER PROCEDURAL GUNSHOT PATCH (MSS_P54_Gunshot_5Layer)"]
        L1["Layer 1: Transient Crack (0-45m)<br/>5-35ms Ballistic Shock + Air LPF<br/>(20kHz -> 2.4kHz past 60m)"]
        L2["Layer 2: Mechanical Bolt/Action (0-6m)<br/>Firing Pin / Open-Bolt Clack / Hopper<br/>+ SurfaceType Casing Drop Delay"]
        L3["Layer 3: Sub-Bass Chest Thump (25-130Hz)<br/>Synthesized Sine-Drop + Body Punch<br/>(Synced to KickBackCm & Clavicle Mount)"]
        L4["Layer 4: Tail Early/Late Convolution Reverb<br/>IsIndoor Crossfade: Steam Audio Hybrid IR<br/>(Flutter/Bunker) vs Valley/Street Tail"]
        L5N["Layer 5: Supersonic Whiz (<= 250cm)<br/>Separate CPA Emitter (MSS_P54_BulletPassby)<br/>Mach Crack (>343 m/s) vs Subsonic Whiz"]
    end

    SA["Steam Audio Spatializer<br/>HRTF + Volumetric Occlusion<br/>3-Band Frequency Transmission"]
    CM["Submix: MS_P54_Submix_ChestMicDSP<br/>28Hz HPF -> SPL > 135dB Trigger<br/>tanh Soft-Clip (-3.0 dBFS) + AGC Duck"]
    TIN["Submix: MS_P54_Submix_TinnitusGate<br/>Authentic (600Hz LPF + 4.2kHz <= -18dBFS)<br/>OR Safe Filter (180Hz Underwater LPF, 0Hz Ring)"]
    OUT["Master Limiter<br/>True Peak -0.3 dBFS | -14 LUFS"]

    IN --> L1
    IN --> L2
    IN --> L3
    IN --> L4
    IN --> L5N
    L1 --> SA
    L2 --> SA
    L3 --> CM
    L4 --> SA
    L5N --> SA
    SA --> CM
    CM --> TIN
    TIN --> OUT
```

### 2.2. Exact 5-Layer DSP Responsibilities & MetaSound Input Pins

| Layer | MetaSound Sub-Graph | Effective Range & Frequency Band | Dynamic Control Pins (`UAudioComponent`) | Historical Acoustic Authenticity Role |
| :--- | :--- | :--- | :--- | :--- |
| **Layer 1** | **`Transient Crack`** | `0 – 45 m` · `1.0 – 7.0 kHz` (`5 – 35 ms` attack) | `DistanceM`, `WallOcclusion`, `TransmissionHigh` | Short-barrel `Mosin M44` violent muzzle blast vs lean `MAS-36` whip-crack vs crisp `MAT-49`/`Sten` 9mm pop vs `37mm M1939` booming bark. Randomizes pitch `±1.8%` and transient start offset `0–4 ms` to prevent robotic repetition. |
| **Layer 2** | **`Mechanical Bolt / Action`** | `0 – 6 m` · `1.8 – 9.0 kHz` | `SurfaceType` (`0..7`), `DistanceM`, `bIsPlayerWeapon` | Distinct steel signature: heavy open-bolt clack (`MAT-49`, `Sten Mk II`, `FM 24/29`), blistering `900 RPM` drum buzz (`PPSh-41`), dog-leg rear bolt (`MAS-36`), 5-round steel hopper clang (`37mm AA`), plus delayed brass casing drop routed by `SurfaceType`. |
| **Layer 3** | **`Sub-Bass Chest Thump`** | `0 – 12 m` (peak at `0.55 m` chest harness) · `25 – 130 Hz` | `bIsPlayerWeapon`, `MicClipDrive`, `IsIndoor` | Physical recoil transmission through shoulder stock & chest strap directly into the clavicle microphone (bypasses far-field HRTF phase wash when `bIsPlayerWeapon == true`). |
| **Layer 4** | **`Tail Early/Late Convolution Reverb`** | `0 – 250 m` · `120 Hz – 8.0 kHz` | `IsIndoor`, `RoomRT60`, `FlutterEcho`, `DistanceM` | Smoothly crossfades Steam Audio Hybrid Convolution early reflections (`RT60 = 0.28s` trench / `0.65s` Hanoi brick / `1.15s` Hầm Ngầm bunker) against exterior rolling valley or wet colonial boulevard tails (`1.2 – 3.4 s`). |
| **Layer 5** | **`Supersonic Whiz`** *(CPA Emitter)* | `<= 250 cm` CPA radius (`<= 450 cm` for 37mm AA) · `2.0 – 12.0 kHz` | `MuzzleVelocityMPS`, `DistanceM`, `WallOcclusion` | Triggered at Closest Point of Approach (`CPA`) when a physical projectile flies past the listener. Strictly checks `BulletSpeedMPS > 343.0 m/s`: fires sharp Mach-cone whip-crack (`MSS_P54_BulletPassby_MachCrack`) phase-separated from distant muzzle boom by $\Delta t = \frac{d}{343} - \frac{d}{v}$, or switches to `MSS_P54_BulletPassby_SubsonicWhiz` for `WPN_RubyPistol` (`305 m/s`) and spent 9mm rounds. |

### 2.3. Full 12-Weapon + PU Sniper Acoustic Calibration Table (1946–1954)

Synchronized 1:1 with [weapons-full-campaign-1946-1954.json](file:///d:/projects/game/design/gunplay/data/weapons-full-campaign-1946-1954.json) and [sfx-manifest.json](file:///d:/projects/game/design/audio-ui/sfx-manifest.json):

| `WeaponId` | Caliber | `MuzzleVelocityMPS` | `LoudnessDb` (`1 m`) | Supersonic Snap | `MicClipDrive` (Out / In) | Tinnitus Radius (`cm`) | MetaSound Source Asset | FMOD Event Parity |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| **`WPN_MosinM44`** | `7.62x54mmR` | `820.0` | `164.0` | Yes | `0.65 / 0.90` | `0` | `MSS_WPN_MosinM44_Fire` | `event:/Weapons/WPN_MosinM44/Fire` |
| **`WPN_MosinM9130_PU`** | `7.62x54mmR` | `865.0` | `162.5` | Yes | `0.60 / 0.86` | `0` | `MSS_WPN_MosinM9130_PU_Fire` | `event:/Weapons/WPN_MosinM9130_PU/Fire` |
| **`WPN_MAT49`** | `9x19mm` | `390.0` | `154.0` | Yes (`<35m`) | `0.35 / 0.60` | `0` | `MSS_WPN_MAT49_Fire` | `event:/Weapons/WPN_MAT49/Fire` |
| **`WPN_PPSh41`** | `7.62x25mm` | `488.0` | `158.0` | Yes | `0.50 / 0.78` | `0` | `MSS_WPN_PPSh41_Fire` | `event:/Weapons/WPN_PPSh41/Fire` |
| **`WPN_MAS36`** | `7.5x54mm` | `820.0` | `162.0` | Yes | `0.45 / 0.72` | `0` | `MSS_WPN_MAS36_Fire` | `event:/Weapons/WPN_MAS36/Fire` |
| **`WPN_OF37_ThuPhao`** | `HE_TNT_Blast` | `0.0` | `178.0` | No | `0.80 / 0.95` | `800` | `MSS_WPN_OF37_ThuPhao_Detonate` | `event:/Weapons/WPN_OF37_ThuPhao/Detonate` |
| **`WPN_StenMkII`** | `9x19mm` | `365.0` | `153.0` | Yes (`<25m`) | `0.32 / 0.58` | `0` | `MSS_WPN_StenMkII_Fire` | `event:/Weapons/WPN_StenMkII/Fire` |
| **`WPN_FM2429_LMG`** | `7.5x54mm` | `820.0` | `165.0` | Yes | `0.68 / 0.92` | `0` | `MSS_WPN_FM2429_LMG_Fire` | `event:/Weapons/WPN_FM2429_LMG/Fire` |
| **`WPN_M1Carbine`** | `7.62x33mm` | `607.0` | `156.0` | Yes | `0.42 / 0.68` | `0` | `MSS_WPN_M1Carbine_Fire` | `event:/Weapons/WPN_M1Carbine/Fire` |
| **`WPN_RubyPistol`** | `7.65x17mm` | `305.0` | `148.0` | **No (Subsonic)** | `0.22 / 0.45` | `0` | `MSS_WPN_RubyPistol_Fire` | `event:/Weapons/WPN_RubyPistol/Fire` |
| **`WPN_BomBaCang`** | `HEAT_ShapedCharge` | `0.0` | `188.0` | No | `0.92 / 1.00` | `1200` | `MSS_WPN_BomBaCang_Detonate` | `event:/Weapons/WPN_BomBaCang/Detonate` |
| **`WPN_BangaloreTorpedo`** | `HE_Bangalore_Breach` | `0.0` | `190.0` | No | `0.94 / 1.00` | `1400` | `MSS_WPN_BangaloreTorpedo_Detonate` | `event:/Weapons/WPN_BangaloreTorpedo/Detonate` |
| **`WPN_AA37mm_M1939`** | `37x252mmSR` | `880.0` | `182.0` | Yes (`<=450cm`) | `0.88 / 1.00` | `550` | `MSS_WPN_AA37mm_M1939_Fire` | `event:/Weapons/WPN_AA37mm_M1939/Fire` |

---

## 3. Chest-Mic Dynamic Saturation & Soft-Clipper DSP (`MS_P54_Submix_ChestMicDSP`)

The unmistakable auditory trademark of *Bodycam* realism is **controlled capsule overload**: a tiny chest-harness microphone cannot linearly capture a `164 dB SPL` Mosin-Nagant M44 muzzle `55 cm` away inside a brick room. However, raw digital hard-clipping (`clamp(x, -1, 1)`) creates harsh aliasing fatigue and ear strain. **Project: 54** solves this with a calibrated **Soft-Clipper + Dynamic AGC Submix** implemented identically in MetaSounds DSP and `UP54AudioSubsystem`:

### 3.1. Exact Acoustic Pressure & Trigger Math

1. **Incident Pressure at Chest Microphone (`L_chest` in dB SPL):**
   $$L_{\text{chest}}(d) = L_{\text{source},1\text{m}} - 20 \log_{10}\!\big(\max(d,\ 0.35)\big) + 6.0 \cdot \text{IsIndoor} - 14.0 \cdot \text{WallOcclusion}$$
   - For the player firing their own weapon, chest-to-muzzle distance is clamped to **`d = 0.55 m`** (standing hipfire harness `142 cm` to muzzle `132 cm` / shoulder axis).
   - For ally or enemy fire / ordnance, $d$ is the 3D Euclidean distance from emitter to listener camera in meters.

2. **Near-Field Overpressure Trigger (`> 135.0 dB SPL` within `2.5 m`):**
   - **Hard Activation Threshold:** **`135.0 dB SPL`** (`SaturationThresholdSplDb = 135.0f`).
   - **Near-Field Proximity Weight (`NearFieldRadiusMeters = 2.5 m`):**
     $$W_{\text{near}}(d) = \begin{cases} 1.0, & d \le 2.5\text{ m} \\ \text{clamp}\!\left(\dfrac{8.0 - d}{5.5},\ 0.25,\ 1.0\right), & 2.5\text{ m} < d < 8.0\text{ m} \\ 0.25, & d \ge 8.0\text{ m} \end{cases}$$
     *(Guarantees full chest-mic grit for player gunfire, room-mate CQB fire inside `2.5 m`, and nearby `182–190 dB` 37mm AA / explosive shockwaves, while distant gunfire never artificially distorts the mix!)*
   - **Target Saturation Drive (`MicClipDrive` $\in [0.0, 1.0]$):**
     $$D_{\text{target}} = \text{clamp}\!\left(\frac{L_{\text{chest}} - 135.0}{35.0},\ 0.0,\ 1.0\right) \cdot W_{\text{near}}(d)$$
   - **Envelope Follower Ballistics (Ticked in `UP54AudioSubsystem`):**
     - **Attack Time Constant:** `1.5 ms` (`tau_attack = 0.0015 s`) — catches initial `5 ms` muzzle crack instantaneously.
     - **Release Time Constant:** `220 ms` (`tau_release = 0.220 s`) — mimics electret capsule diaphragm & analog AGC recovery.

3. **`tanh` Harmonic Soft-Clipper (`-3.0 dBFS` Ceiling):**
   - **Ceiling Constant:** **`-3.0 dBFS`** $\implies C = 10^{-3.0 / 20.0} \approx \mathbf{0.707946}$ linear amplitude.
   - **Dynamic Pre-Gain Drive:**
     $$g(D) = 1.0 + 4.5 \cdot D^{1.35} \quad \in [1.0,\ 5.5]$$
   - **Transfer Function:**
     $$y[n] = C \cdot \tanh\!\left(\frac{g(D) \cdot x[n]}{C}\right)$$
   - **Spectral & Perceptual Properties:**
     - Strictly bounded $|y[n]| < 0.707946$ (`-3.0 dBFS`) — **zero hard digital clipping**, zero square-wave ear fatigue.
     - Generates natural odd-order harmonic saturation (`3rd` & `5th` harmonics concentrated across `1.5–5.0 kHz` after a gentle `8.5 kHz` pre-clip air-rolloff shelf) that instantly reads as raw field-correspondent mic grit.
     - When `D == 0.0` (quiet stealth or distant dialogue), `g(0) = 1.0` and $\tanh(x/C) \approx x/C$ for normal speech levels (`-24` to `-14 dBFS`), preserving crystal-clear whispers and footsteps!

4. **Body-Mic AGC Pumping & Safety Chain:**
   - **Pre-Clip High-Pass Filter:** `28 Hz` (`12 dB/oct` Butterworth) removes DC subsonic thump while preserving `35–85 Hz` subterranean blast heave.
   - **AGC Ambient Ducking:** Computes `AGCDuckGainDb = -9.0f * D` (`-9.0 dB` max duck on `Ambience` & `Distant_Valley_War`, `3 ms` attack / `280 ms` release) — making rain and wind vanish for a split second after an indoor rifle shot, then rush back in!
   - **Final Broadcast Limiter:** `-0.3 dBFS` true-peak brickwall limiter (`1.5 ms` lookahead, `60 ms` release) targeting `-14 LUFS` integrated Steam loudness.

### 3.2. Example SPL & Drive Verification Across Combat Scenarios

| Combat Scenario | Source `L_1m` (`dB`) | Distance `d` (`m`) | `IsIndoor` | `L_chest` (`dB SPL`) | `MicClipDrive` | `PreGain g(D)` | Audible Result |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Quiet Trench Footsteps / Whisper** | `72.0` | `1.5` | `0.0` | `68.5` | `0.00` | `1.00×` | 100% clean, linear, zero saturation |
| **Player `WPN_RubyPistol` Outdoor** | `148.0` | `0.55` | `0.0` | `153.2` | `0.52` | `2.86×` | Light crisp pocket-pistol snap |
| **Player `WPN_MosinM44` Hill A1 Trench** | `164.0` | `0.55` | `0.15` | `170.1` | `1.00` | `5.50×` | Iconic raw body-mic crunch + `-9 dB` rain pump |
| **Player `WPN_StenMkII` Hanoi Brick Room** | `153.0` | `0.55` | `1.0` | `164.2` | `0.83` | `4.51×` | Tight flutter-echo grit slamming `-3 dBFS` ceiling |
| **Ally `WPN_FM2429_LMG` 2.0 m Away Indoor** | `165.0` | `2.0` | `1.0` | `165.0` | `0.86` | `4.66×` | Heavy adjacent LMG burst grit within `2.5 m` zone |
| **Enemy `WPN_MAS36` 18 m Away (Unoccluded)** | `162.0` | `18.0` | `0.0` | `136.9` | `0.01` | `1.01×` | Clean sharp directional crack, zero distortion |
| **`WPN_AA37mm_M1939` Gunner Seat (`1.2 m`)** | `182.0` | `1.2` | `0.2` | `181.6` | `1.00` | `5.50×` | Thundering autocannon saturation + chest thump |
| **960 kg TNT Blast (`15 m`, Prone in Hold Trench)** | `198.0` | `15.0` | `0.3` | `176.3` | `1.00` | `5.50×` | Seismic saturation into immediate `4.5 s` Tinnitus |

---

## 4. Room-Volume Steam Audio Acoustic Occlusion & Reverberation Profiles

To make every theater acoustically unmistakable the instant players cross a threshold (doorway, wall breach, trench bend, or bunker portal), **Steam Audio** combines **pre-baked static probe grids** (`250–400 cm` spacing) with **real-time geometry occlusion** (`ECC_GameTraceChannel3 = AcousticOcclusion`, max `128` rays/frame) and **zone-specific convolution profiles** registered in `UP54AudioSubsystem`:

### 4.1. Comparative Three-Core Environment Matrix (Hanoi 1946 vs Hill A1 Trench vs Hầm Ngầm)

| Acoustic Metric | **1. Hanoi 1946 Colonial Brick Shophouses** (*Nhà Ống*, Ch1–Ch2) | **2. Hill A1 1954 Wet Red-Clay Trenches** (*Chiến Hào Đất Đỏ*, Ch11) | **3. Hầm Ngầm Subterranean Bunker** (*Đồi A1 Act 4*, Ch11) |
| :--- | :--- | :--- | :--- |
| **UE5 Enum ID (`UP54AudioSubsystem`)** | `EP54AcousticEnvironmentProfile::Hanoi1946_ColonialBrickShophouse` | `EP54AcousticEnvironmentProfile::HillA1_WetRedClayTrench` | `EP54AcousticEnvironmentProfile::HamNgam_ResonantMasonryBunker` |
| **Broadband `RT60` Decay** | **`0.65 s`** *(Low `0.72s` / Mid `0.65s` / High `0.54s`)* | **`0.28 s`** *(Low `0.36s` / Mid `0.28s` / High `0.16s`)* | **`1.15 s`** *(Low `1.42s` / Mid `1.15s` / High `0.88s`)* |
| **Dominant Acoustic Signature** | **High Flutter Echo (`0.82`)** — hard parallel ochre-plaster brick walls `4.2 m` apart (`2.4 m` in Ambush Alley) bounce sharp metallic slapback (`7–14 ms` pre-delay) | **Heavy Mud & Wet Earth Absorption (`Flutter = 0.12`)** — rain-soaked red laterite clay & wet burlap sandbags swallow high frequencies immediately (`Absorption High = 0.78`) | **Resonant Masonry Chamber (`Flutter = 0.68`)** — dense 40 cm colonial brick + concrete slab ceiling creates oppressive modal boom (`140–320 Hz`) and lingering casing ring |
| **Primary Structural Materials** | `ColonialPlasterBrick_1946` (`14 cm` party walls), `ColonialBrick` (`30 cm` facades), `Wood` (louvered shutters, 2F planks), `BarricadeTimberFurniture` | `WetMudSandbag` (`38–120 cm` parapets & clay walls), `Wood` (duckboards, firing steps), `CorrugatedIron` (collapsed trench roofing) | `BunkerConcrete` (reinforced ceiling & thresholds), `ColonialBrick` (`40 cm` interior partitions), `Wood` (shoring timbers), `WetMudSandbag` (entry baffles) |
| **Steam Audio Absorption `(L/M/H)`** | `0.04 / 0.05 / 0.08` (`14 cm` plaster-brick) · `0.03 / 0.04 / 0.07` (`30 cm` facade) | `0.45 / 0.62 / 0.78` (`WetMudSandbag`, `Scattering = 0.75`) | `0.02 / 0.03 / 0.05` (`BunkerConcrete`) · `0.03 / 0.04 / 0.07` (`ColonialBrick`) |
| **Steam Audio Transmission `(L/M/H)`** | **`0.10 / 0.04 / 0.015`** (`14 cm` party wall — footsteps, bolt cycles & French shouts leak audibly to cue `7.5/7.62mm` wall-bangs & `125×240 cm` breaches!) | **`0.04 / 0.015 / 0.004`** (Direct transmission virtually blocked; sound wraps around `90°–120°` zigzag bends strictly via **Steam Audio Pathing**) | **`0.02 / 0.008 / 0.002`** (Rooms acoustically isolated except through `120–140 cm` doorways & collapsed North breach via baked pathing) |
| **Steam Audio Probe Grid Density** | `250 cm` (1F/2F interiors & `240 cm` Ambush Alley) · `400 cm` (Boulevard) | `400 cm` (zigzag trench floor & crater rim) | `250 cm` (3-chamber figure-8 bunker corridors & West exit ramp) |
| **Indoor Overpressure Mic Boost** | `+5.5 dB` (`WetReverbSend = 0.72`) | `+0.8 dB` (`WetReverbSend = 0.22`) | **`+6.0 dB`** (`WetReverbSend = 0.90`, maximum chest-mic crush!) |
| **Tactical Gameplay Consequence** | Hearing hobnailed French boots scraping plaster behind a `14 cm` wall lets players pre-aim wall-bangs or blow `ChaosBreachable=true` walls (`LOC_FR_HN46_03`). | Hearing muffled *"Grenade!"* or *"À droite, dans le boyau!"* curving around a zigzag clay corner reveals exact flanking direction before enemy sightline opens. | Deafening `PPSh-41` / `MAT-49` bursts inside pitch-black `EV -2.0` rooms collapse the chest mic while lingering `1.15 s` brick tail masks quiet flanking steps unless players pause fire. |

### 4.2. Supplementary Campaign Environment Profiles (Registered in `UP54AudioSubsystem`)

| Environment Profile | `RT60` | `FlutterEcho` | Acoustic Role |
| :--- | :---: | :---: | :--- |
| **`HillA1_TimberPillbox`** (`Act 2 Outpost`) | `0.48 s` | `0.55` | Boxed `Wood` (`Transmission 0.22/0.10/0.04`) embrasure resonance (`450–900 Hz`) — players hear `MAS-36` dog-leg bolt cycles right through the `20 cm` rear wooden door. |
| **`Hanoi1946_WetBoulevard`** (`14 m` Street) | `0.44 s` | `0.48` | Wet cobblestones (`BunkerConcrete` reflectivity) flanked by opposing 2-story colonial brick facades; amplifies diesel armor rumble (`M8 Greyhound`) & ember crackle (`2200K`). |
| **`AA37_OpenClayPit`** (`Ch8` 37mm Pit) | `0.34 s` | `0.15` | Sky-open wet clay ring pit with zero overhead occlusion (`IsIndoor = 0.15`), enabling crystal-clear **3D Doppler aircraft tracking** (`B-26`, `F8F`, `C-47`) above monsoon cloud decks before visual breakout (`EV +5.5`). |

### 4.3. Dynamic Breach & Doorway Acoustic Updating
- When a **`125 × 240 cm` `ChaosBreachable=true` brick wall** fractures in Hanoi 1946 (or the `20 cm` timber pillbox door shatters on Hill A1), `P54DestructionAndVFXManager` clears the mesh's `AcousticOcclusion` collision response (`ECC_GameTraceChannel3`).
- On the very next occlusion sample (`<= 16.6 ms`), `UP54AudioSubsystem::EvaluateSteamAudioOcclusion(...)` automatically drops `WallOcclusion01` from `~0.90` to `0.0`, shifting adjacent French defenders from muffled `-14 dB` low-passed shouts into sharp, bright, direct room acoustics with **zero manual scripting**.

---

## 5. Mandatory Tinnitus-Safe Accessibility Filter (`bTinnitusSafeFilter` — P0 Gate)

Exposure to piercing `4.0–4.5 kHz` sine tones can trigger painful flare-ups for players with chronic tinnitus or hyperacusis — and is a major driver of Steam accessibility refunds. **Project: 54** enforces an unconditional **P0 Ear-Safety Contract** across MetaSounds, FMOD, and `UP54AudioSubsystem`:

### 5.1. Side-by-Side DSP Comparison (`bTinnitusSafeFilter`)

| DSP Parameter | **Authentic Blast Mode** (`bTinnitusSafeFilter = false` / `TinnitusSafeMode = 0`) | **Tinnitus-Safe Accessibility Filter** (`bTinnitusSafeFilter = true` / `TinnitusSafeMode = 1`) |
| :--- | :--- | :--- |
| **MetaSound / FMOD Route** | `MS_P54_Submix_TinnitusGate` (`SafeMode = 0`) · `snapshot:/Audio/Tinnitus_Authentic` | `MS_P54_Submix_TinnitusGate` (`SafeMode = 1`) · `snapshot:/Audio/Tinnitus_SafeMuffled` |
| **`4.2 kHz` High-Pitch Ring Oscillator** | Active (`4,200 Hz ± 15 Hz` subtle organic drift), **hard RMS safety ceiling `-18.0 dBFS`** (never piercing or damaging), exponential fade over `4.5 s` | **COMPLETELY BYPASSED & MUTED (`0.0 Hz`, `-144.0 dBFS` / `-inf dB`)** — ZERO high-frequency tones emitted anywhere in the graph! |
| **Master Low-Pass Concussion Cutoff** | Instant drop to **`600 Hz`** (`12 dB/oct` Butterworth), exponential sweep back to `20,000 Hz` over **`4.5 s`** | Instant drop to **`180 Hz`** (**safe muffled underwater pressure**, `24 dB/oct` warm Butterworth LPF), exponential sweep `180 Hz → 20,000 Hz` over identical **`4.5 s`** |
| **Replacement Physical Shock Cue** | Breath gasp (`LOC_PLY_FOLEY_05`) + `-10 dB` master duck | **Warm underwater pressure sub-rumble (`55–95 Hz`, `-22 dBFS` RMS)** + muffled heartbeat pulse + breath gasp (`LOC_PLY_FOLEY_05`) |
| **Gameplay Fairness Parity** | Identical `4.5 s` situational muffling duration | Identical `4.5 s` situational muffling duration (zero competitive advantage or penalty) |
| **Live Hot-Switch Latency** | Instant update on toggle | **Hot-swaps mid-blast in `< 16 ms` (`1` tick)** — if a player pauses mid-explosion and enables `TinnitusSafeFilter`, the `4.2 kHz` tone kills immediately while recovery progress continues seamlessly! |

### 5.2. Recovery Curve Math (Implemented in `UP54AudioSubsystem::Tick`)

Let $u = \text{clamp}(\text{ElapsedSec} / \text{DurationSec},\ 0.0,\ 1.0)$ with default `DurationSec = 4.5f` and blast severity `Intensity01` $\in (0, 1]$:
- Effective envelope remaining: $e(u) = \text{Intensity01} \cdot (1.0 - u)^{1.65}$
- Logarithmic Low-Pass recovery (perceptually linear pitch opening):
  $$f_{\text{min}} = \begin{cases} 180.0\text{ Hz}, & \text{bTinnitusSafeFilter} = \text{true} \\ 600.0\text{ Hz}, & \text{bTinnitusSafeFilter} = \text{false} \end{cases}$$
  $$f_{\text{LPF}}(u) = f_{\text{min}} \cdot \left(\frac{20000.0}{f_{\text{min}}}\right)^{1.0 - e(u)}$$
- Trigger Radii (1:1 synced with `weapons-full-campaign-1946-1954.json` & `sfx-manifest.json`):
  - `WPN_OF37_ThuPhao` (Grenade / *Thủ pháo*): `800 cm` (`8.0 m`)
  - `WPN_AA37mm_M1939` (37mm HE airburst/impact): `550 cm` (`5.5 m`)
  - `Mortar_81mm_Incoming`: `1,000 cm` (`10.0 m`)
  - `WPN_BomBaCang` (3.0 kg HEAT lunge mine): `1,200 cm` (`12.0 m`)
  - `WPN_BangaloreTorpedo` (4.8 kg TNT tube): `1,400 cm` (`14.0 m`)
  - `TNT_960kg_Detonation` (Hill A1 Act 3 underground mine): `5,000 cm` (`50.0 m`)

---

## 6. Zero-HUD Directional Subtitle Pipeline & 93-Entry Callout Registry

To honor **Zero-HUD Pure Mode** while guaranteeing full deaf/hard-of-hearing accessibility across all 4 theaters:

1. **Unified 93-Entry Localization Registry (`callout-localization-vi-fr.json`):**
   - **`entries` (`69` Locked Year-1 Hill A1 entries):** Preserved **100% verbatim** (`LOC_VI_P0_01..07`, `LOC_VI_B0..B3`, `LOC_FR_B1..B3`, `LOC_VI_TAC_01..20`, `LOC_FR_TAC_01..18`, `LOC_PLY_FOLEY_01..05`) maintaining `69/69` baseline contract parity.
   - **`campaign_extension_entries` (`24` Campaign & Ch1 PoC entries):** `LOC_VI_HN46_01..12` (Hanoi 1946 CQB & Border Campaign), `LOC_FR_HN46_01..06` (CEFEO Armored/Breach/Counter-Sniper Telegraphs), and `LOC_VI_AA54_01..06` (Ch6 105mm Artillery Haul & Ch8 37mm AA Battery), routed to modular bank `VO_Campaign_Expansion.bank` + native MetaSound VO assets.
2. **Azimuth-to-Bracket Spatial Tagging (Computed Live in `UP54AudioSubsystem`):**
   - Projects speaker direction onto listener horizontal plane (`Forward`, `Right`):
     $$\theta = \text{atan2}\!\big(\vec{d}_{\text{horiz}} \cdot \vec{R}_{\text{listener}},\ \vec{d}_{\text{horiz}} \cdot \vec{F}_{\text{listener}}\big) \in (-180^\circ,\ +180^\circ]$$
   - Sector mapping:
     - `|θ| <= 45°` → **`[FRONT]`**
     - `+45° < θ < +135°` → **`[R]`**
     - `-135° < θ < -45°` → **`[L]`**
     - `|θ| >= 135°` → **`[REAR]`**
   - Faction tags: `PAVN` → **`[VI]`**, `CEFEO` → **`[FR]`**, `PlayerFoley` → **`[SFX]`**.
   - Example formatted output (`VI_EN` mode): `[FR] [R] Barricade devant! Grenade dedans! — Chiến lũy trước mặt! Ném lựu đạn vào! / Barricade ahead! Grenade inside!`
3. **Anti-Clutter & Telegraph Priority Rules:**
   - **Default Pure Mode (`Off`):** Zero subtitle widgets rendered; players rely on raw Vietnamese/French spatial voice acting.
   - **Max Simultaneous Lines:** Strictly **`2`** compact lines anchored to bottom-center safe margin (`bottom: 6%`, zero overlap with iron sights).
   - **Display Duration:** Auto-scaled by character count, strictly clamped to **`[2.2 s, 4.5 s]`**.
   - **Speaker Cooldown & Critical Preemption:** Regular AI lines enforce per-speaker cooldown `>= 4.0 s`; `CRITICAL` threat telegraphs (`LOC_FR_TAC_01/02`, `LOC_VI_TAC_01/02`, `LOC_VI_HN46_02/03/11`, `LOC_FR_HN46_01/02/06`, `LOC_VI_AA54_01/06`) bypass cooldown, preempt active `Normal` subtitles, and clamp Steam Audio occlusion at **`-12.0 dB` floor** so lethal warnings are never silently swallowed by walls.

---

## 7. DoD Self-Check & Wave B Verification Matrix

- [x] **100% `$0.00` Commercial-Safe Pipeline:** Native UE5.5 MetaSounds + FMOD Indie Free + Steam Audio (Apache 2.0) + Sonniss GDC Free / Freesound CC0 / Audacity / Vital Free / MythForge Original Dry VO.
- [x] **5-Layer Historical Gunshot MetaSound Patch:** `Transient Crack`, `Mechanical Bolt/Action`, `Sub-Bass Chest Thump`, `Tail Early/Late Convolution Reverb`, and `Supersonic Whiz` (`> 343 m/s` vs subsonic fallback) calibrated for all 12 campaign weapons + `WPN_MosinM9130_PU`.
- [x] **Chest-Mic Dynamic Saturation / Soft-Clipper DSP:** Exact `-3.0 dBFS` (`0.707946`) ceiling, `tanh` harmonic soft-clipping triggered above `135 dB SPL` within `2.5 m`, `1.5 ms` attack / `220 ms` release AGC pumping, and `-0.3 dBFS` true-peak limiter.
- [x] **Room-Volume Steam Audio Occlusion Profiles:** Explicit quantitative comparison across **Hanoi 1946 Colonial Brick (`RT60 = 0.65 s`, high flutter `0.82`)**, **Hill A1 1954 Wet Red-Clay Trenches (`RT60 = 0.28 s`, heavy mud absorption)**, and **Hầm Ngầm Masonry Bunker (`RT60 = 1.15 s`, resonant masonry)**.
- [x] **Mandatory Tinnitus-Safe Accessibility Filter:** Completely eliminates `4.2 kHz` ringing (`-144 dBFS`) and replaces it with safe `180 Hz` low-pass muffled underwater pressure + warm `55–95 Hz` sub-rumble recovering cleanly over `4.5 s`, hot-switchable in `< 16 ms`.
- [x] **1:1 UE5.5 C++ Parity:** Implemented directly in `UP54AudioSubsystem` (`ue5-project/Project54/Source/Project54/Audio/P54AudioSubsystem.h/.cpp`) with zero stubs and exact `Project54.Build.cs` module compliance.
