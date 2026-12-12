"""
Project: 54 — Playable Dual-Theater Photorealistic PBR Game Upgrade Loop (LOOP 1)
Transforms docs/demo/ from a blocky WebGL prototype into a full playable 60 FPS Dual-Theater Tactical Bodycam FPS
(Theater 1: Hanoi 19/12/1946 CQB Wall-Breaching & Bom Ba Cang + Theater 2: Hill A1 06-07/05/1954 4-Act Battle)
using REAL downloaded Poly Haven CC0 1K Photogrammetry PBR scans (21 Diffuse/Normal/Roughness textures in docs/demo/assets/pbr/),
PMREM IBL reflections, InstancedMesh 3D sandbags/duckboards/timber/barbed-wire, articulated multi-part 3D soldiers & 5 detailed weapons,
Tactical AI flanking/cover/breaching, Chest-Mic Soft-Clipper WebAudio + Reverb, and Zero-HUD + 5 Motion Sickness comfort controls!
"""
import json

ROOT = r"d:\projects\game"
DEMO = r"d:\projects\game\docs\demo"

COMMON_RULES = """
STRICT STUDIO, IP, PERFORMANCE & COMPATIBILITY RULES:
1. 100% COMMERCIAL IP SAFETY: NEVER write the literal 4-digit trademark string '7' + '554' anywhere (not even in random seeds or comments!) and NEVER use copyrighted 2011 character names.
2. $0.00 ZERO-COST RULE: Use ONLY local `./vendor/three.module.min.js` (Three.js r169+ offline ES module) and local downloaded Poly Haven CC0 textures in `./assets/pbr/` — ZERO external CDN fetches so it works 100% reliably both offline (`localhost:8054`) and on GitHub Pages!
3. ZERO RUNTIME JS / WEBGL ERRORS: Every exported function, import path, DOM element ID, and GLSL uniform MUST match cleanly across `index.html`, `styles.css`, `textures.js`, `shaders.js`, `worldBuilder.js`, `audio.js`, `aiCombat.js`, and `main.js`!
4. 60 FPS OPTIMIZATION: Use `THREE.InstancedMesh` for repeated 3D sandbags, duckboards, shoring posts, barbed-wire stakes, and pooled decals (`Max 96`) so draw calls stay low and frame rate stays rock-solid 60 FPS on integrated GPU (Radeon 780M)!
5. COORDINATE SYSTEM CONTRACT (CRITICAL):
   - UE5 JSON (`pos: [X, Y, Z]` in cm, `size: [SX, SY, SZ]` in cm, `rot_z` in deg) -> Three.js meters:
     `uePosToThree([x,y,z]) = new THREE.Vector3(x/100, z/100, -y/100)`
     `size = (sx/100, sz/100, sy/100)`, `rotation.y = -THREE.MathUtils.degToRad(rot_z || 0)`.
"""

MODULE_CONTRACTS = """
LOCKED INTER-MODULE JS EXPORT CONTRACTS (ALL 4 SPECIALISTS MUST OBEY EXACT SIGNATURES!):

1. `textures.js` exports:
   - `createPhotorealMaterials(renderer)` -> returns `{
       byTag: { Clay_Mud, WetMudSandbag, Sandbag_Wet, Wood_Timber, Wood_Thick, Wood_Medium, Wood, Brick_Masonry, ColonialBrick, Colonial_Plaster_Brick_1946, Barricade_Timber_Furniture, Cobble_Wet, Colonial_Stone, Colonial_Tile, BunkerConcrete, CorrugatedIron, Light_Tank_Armor_M24, Armor_Steel },
       mudFloorMat, clayWallMat, cobbleFloorMat, sandbagMat,
       gunWalnut, gunSteel, gunBrass, gunCopper,
       vietMinhCloth, vietMinhPith, whiteNightBand, frenchUniform, frenchHelmetWet, skinMat,
       flagMat, lensMaskTex, flareGlowTex, emberGlowTex, smokeTex, decalBulletMat,
       envNight, envDawn
     }`
   - MUST load real Poly Haven 1K scans from `./assets/pbr/`:
     `brown_mud_02_{diff,nor,rough}.jpg`, `brown_mud_03_{diff,nor,rough}.jpg`,
     `hessian_230_{diff,nor,rough}.jpg`, `brown_planks_04_{diff,nor,rough}.jpg`,
     `bark_brown_02_{diff,nor,rough}.jpg`, `brick_wall_04_{diff,nor,rough}.jpg`,
     `cobblestone_floor_02_{diff,nor,rough}.jpg`!
   - MUST synthesize realistic `PMREMGenerator` night-storm & misty-dawn IBL environment maps (`envNight`, `envDawn`) so wet puddles, wet M1 helmets, and gun steel gleam photorealistically!

2. `shaders.js` exports:
   - `createBodycamPostMaterial(sceneTexture, lensMaskTexture)` -> ShaderMaterial with uniforms:
     `tScene`, `tLensMask`, `uAspect`, `uTime`, `uDistortionStrength` (0.65), `uChromaticScale` (1.0),
     `uGrainIntensity` (0.030), `uVignetteStrength` (0.30), `uVelocityVignette` (0.0),
     `uImpactPulse` (0.0), `uMudRainAmount` (0.36), `uMudSplashBoost` (0.0),
     `uExposureGain` (1.0), `uFlashWhiteout` (0.0), `uWoundDesat` (0.0), `uSuppressionBlur` (0.0).

3. `worldBuilder.js` exports:
   - `uePosToThree(pos)`
   - `createArticulatedSoldier(mats, faction, roleTag)` -> returns `{ group, head, torso, armL, armR, legL, legR, gun, muzzleLocal }` (multi-part realistic soldier, zero blocky rectangles!)
   - `buildDetailedWeapons(mats, weaponRig)` -> returns `{ meshes: { WPN_MosinM44, WPN_MAT49, WPN_PPSh41, WPN_StenMkII, WPN_BomBaCang }, mosinBoltGroup, muzzleOffsets }`
   - `buildTheaterWorld(scene, mats, theaterId, mapData)` -> builds complete 3D world inside a disposable `THREE.Group` `worldGroup` (so switching between `'hill_a1'` and `'hanoi_1946'` cleanly tears down & rebuilds!) and returns `{
       worldGroup, floorBoxes, wallColliders, breachableWalls, lightingZones,
       lights: { hemiLight, mainDirLight, flareLight, flareBulb, bunkerLantern, dawnExitFlood, emberLights },
       armoredCar, victoryFlagMesh, rainLines, coverNodes
     }`
     - `breachableWalls`: array of `{ id, mesh, colliderIndex, pos, size, hp, breached: false, linkedBreachId }` (for Hanoi `NH_Breach_*` walls!).
     - `armoredCar`: for `'hanoi_1946'`, `{ group, pos, turret, hp: 100, destroyed: false, fireTimer: 2.0 }` (null for `'hill_a1'`).

4. `audio.js` exports:
   - `class Project54AudioEngine` with methods:
     `ensureStarted()`, `setAcousticProfile(profile)` (`'trench' | 'cqb_brick' | 'bunker'`),
     `playGunshot(weaponId, isIndoor)`, `playBoltCycle()`, `playShellClink()`, `playMagCheck()`,
     `playReload()`, `playBandage()`, `playFootstep(surface, isProne)`,
     `playDetonation(isMassive960kg)`, `playWallBreach()`, `playSupersonicWhiz()`, `playHitConfirm(isKill)`,
     and property `tinnitusSafeFilter` (boolean).

5. `aiCombat.js` exports:
   - `class DualTheaterAIManager` with constructor `(scene, mats, audio, callbacks)` where `callbacks = { spawnTracer, spawnSmoke, spawnDebris, onPlayerDamaged, onCallout, onObjectiveEvent, onEnemyKilled }`:
     - `initTheater(theaterId, worldInfo, mapData)` -> spawns articulated allied Việt Minh squad (with authentic white night-ID back cross + pith helmets + Dân công hỏa tuyến in Hill A1!) and enemy French squads positioned cleanly on walkable floors/cover nodes!
     - `notifyWallBreached(breachId, worldPos)` -> unlocks flanking routes through breached brick walls!
     - `notifyGrenadeThrown(blastPos)` -> makes nearby enemies shout French grenade warning & scatter away from blast radius!
     - `notifyPlayerFired(muzzleWorld, aimDir, suppressionRadius)` -> applies tactical suppression making nearby enemies crouch/flinch!
     - `checkPlayerBulletHit(raycaster, damage, weaponId)` -> checks enemy soldiers + armored car + breachable walls and returns `{ hitType: 'enemy' | 'armor' | 'breach' | 'none', point, killed, targetId }`.
     - `damageNearExplosion(center, radius, maxDamage, isBomBaCang)` -> damages enemies, shatters nearby `breachableWalls`, and destroys `armoredCar` if `isBomBaCang` (or heavy explosive)!
     - `update(dt, t, playerPos, playerCamPos, playerProne, pointerLocked)` -> runs full living tactical movement, cover peeking, fire-and-maneuver flanking, allied squad support & callouts, armored car turret bursts in Hanoi 1946, and smooth hit/collapse animations!
     - `getStats()` -> returns `{ enemiesAlive, enemiesTotal, alliesAlive, armoredCarDestroyed, breachedCount }`.
     - `dispose()` -> cleanly removes AI meshes on theater switch.

6. `index.html` DOM Element IDs (MUST MATCH `main.js` 100%!):
   - Canvas: `#game-canvas`
   - Top showcase bar (`#showcase-bar`):
     - Theater tabs: `.theater-btn[data-theater="hanoi_1946"]`, `.theater-btn[data-theater="hill_a1"]`
     - Act jump buttons (for Hill A1): `#act-bar`, `.act-btn[data-act="1".."4"]`
     - Action buttons: `#btn-play-fps`, `#btn-trigger-special` (dynamically switches label between `💥 Phá Tường / Bom Ba Càng` in Hanoi 1946 and `💥 Kích Nổ 960kg TNT` in Hill A1!), `#btn-settings`
     - Indicators: `#theater-indicator`, `#objective-pill`, `#perf-readout`
   - Welcome overlay (`#welcome-card`):
     - `#btn-start-hanoi`, `#btn-start-hilla1`, `#btn-auto-tour`
   - Victory / Mission Debrief modal (`#victory-modal`):
     - `#victory-title`, `#victory-body`, `#btn-next-theater`, `#btn-replay-theater`
   - Diegetic Zero-HUD overlays:
     - `#bodycam-rec-overlay`, `#rec-timestamp`
     - `#bleed-vignette`, `#bandage-progress`, `#bandage-bar-fill`
     - `#subtitle-box`, `#subtitle-speaker`, `#subtitle-vi`, `#subtitle-en`
     - `#diegetic-hint`
   - Settings modal (`#settings-modal`):
     - `#opt-overlay`, `#opt-fisheye`, `#val-fisheye`, `#opt-stability`, `#val-stability`,
       `#opt-fov`, `#val-fov`, `#opt-ca`, `#opt-tinnitus-safe`, `#opt-subtitles`,
       `#btn-close-settings`, `#btn-resume-play`
"""

phase("Playable Loop 1.1 - Parallel Photoreal PBR Engine, World, Audio, UI & AI Build")
jobs = [
    (
        "photoreal-tech-artist",
        "Tech Artist: Real Poly Haven PBR Textures, HLSL v2 Shader & 3D Dual-Theater World",
        f"""Inspect `{DEMO}\\textures.js` and `{DEMO}\\shaders.js`, plus inspect the JSON schema of `{DEMO}\\data\\hanoi-1946-blockout.json` (first 80 lines) and `{DEMO}\\data\\blockout-coordinates.json` (first 80 lines).
Build the photorealistic WebGL2 rendering & 3D world pipeline across 3 clean files:
1. `{DEMO}\\textures.js`:
   - Load ALL 21 REAL Poly Haven CC0 1K scans already downloaded in `./assets/pbr/` (`brown_mud_02`, `brown_mud_03`, `hessian_230`, `brown_planks_04`, `bark_brown_02`, `brick_wall_04`, `cobblestone_floor_02` — `_diff.jpg`, `_nor.jpg`, `_rough.jpg`) via `THREE.TextureLoader` with `RepeatWrapping`, `anisotropy = 8`, `SRGBColorSpace` for `_diff`, `NoColorSpace` for `_nor`/`_rough`!
   - Use `THREE.MeshPhysicalMaterial` for wet surfaces (`mudFloorMat` with `clearcoat: 0.85, clearcoatRoughness: 0.08`, `cobbleFloorMat` with `clearcoat: 0.72, clearcoatRoughness: 0.14`, `gunWalnut` with `brown_planks_04` warm walnut tint + `clearcoat: 0.35`, `frenchHelmetWet` with `clearcoat: 0.75, roughness: 0.25`) and `MeshStandardMaterial` for matte surfaces (`clayWallMat` using `brown_mud_03` tinted Northwest red laterite `#c88a6a` matte roughness `0.94`, `sandbagMat` using `hessian_230` tinted damp olive-khaki, `Brick_Masonry`/`Colonial_Plaster_Brick_1946` using `brick_wall_04`, `Wood_Timber`/`Barricade_Timber_Furniture` using `brown_planks_04`, `Wood_Thick` using `bark_brown_02`).
   - Synthesize TWO realistic `PMREMGenerator` environment maps (`envNight`: cold stormy moonlit sky with warm flare horizon bounce; `envDawn`: overcast misty 6500K Dien Bien Phu morning sky) so puddles, wet helmets, and gunmetal reflect genuine light!
   - Also generate crisp canvas textures for `flagMat` (1954 weathered crimson & gold star), `lensMaskTex` (subtle edge rain droplets & red clay specks), `flareGlowTex`, `emberGlowTex`, `smokeTex`, and `decalBulletMat`.
   - Zero `'7'+'554'` substring anywhere!
2. `{DEMO}\\shaders.js`:
   - Implement exact GLSL port of `bodycam-1954-raw-lens.hlsl` v2 matching the exact uniform contract above!
   - Include: Brown-Conrady 16mm barrel distortion + zero-black-corner zoom, edge raindrop refraction, R^3 Radial Chromatic Aberration boosted by `uImpactPulse`, optional suppression edge blur, sluggish auto-exposure + flash whiteout glare, ACES Filmic documentary tone-mapping (`acesFilm(color * 1.32)` — rich darks yet crisp readability!), velocity-driven dynamic vignette (`uVignetteStrength + uVelocityVignette * 0.22`), wound desaturation (`uWoundDesat`), mud splash rim, and ultra-clean subtle 16mm film grain (`uGrainIntensity = 0.030`).
3. `{DEMO}\\worldBuilder.js`:
   - Implement `uePosToThree`, `createArticulatedSoldier`, `buildDetailedWeapons`, and `buildTheaterWorld(scene, mats, theaterId, mapData)` matching EVERY export & field in the contract!
   - Make the 3D visuals look DRAMATICALLY realistic (ZERO blocky flat cubes in camera sightlines!):
     * Create 1 organically pillowed, beveled 3D sandbag BufferGeometry and scatter **hundreds of naturally staggered/tilted sandbags via `THREE.InstancedMesh`** atop Hill A1 trench parapets, firing bays, pillbox approach, dawn crest, AND Hanoi 1946 street barricades!
     * Scatter **instanced sunken wooden duckboards**, **round crooked bark shoring posts & overhead crossbeams**, **barbed-wire X-stakes & coils**, **glowing 2000K kerosene lanterns**, **ammo crates**, **wet reflective puddle planes on trench/cobblestone floors**, and a **splintered charred Banyan stump** (`A3_Hero_BanyanStump`)!
     * In `'hanoi_1946'`: render colonial 2-story brick shophouses (`brick_wall_04`), green-painted louvered wooden shutters, cluttered timber/sandbag street barricades with glowing orange fire embers, glowing colonial street firelight, tagged `breachableWalls` (`role === 'breachable_brick_wall'` or `id.includes('Breach')` — marked with subtle chalk/cracked mortar visual cues so players spot *đục tường thông nhà* breach points!), and a detailed **M8 Greyhound Armored Car** (sloped armored hull, 6 rubber wheels, rotating turret, 37mm cannon + coaxial MG muzzle flash)!
     * Build **articulated 12-part realistic 3D soldiers** (boots, legs, knees, belted torso, chest ammo pouches, white night-ID cloth cross + armband for Việt Minh, sculpted dome pith helmet with chinstrap & leaf garnish OR rounded glossy wet M1 steel helmet for French, upper/lower arms, hands, detailed rifle, plus bamboo baskets & shoulder pole for `dancong`!).
     * Build **5 hyper-detailed multi-part 1P viewmodels** (`WPN_MosinM44` with walnut stock, handguard, steel barrel, dual bands, cleaning rod, tangent rear sight, hooded front sight, animated bolt handle/knob, side-folded bayonet, olive sleeves & fingers; `WPN_MAT49`; `WPN_PPSh41` with ribbed drum mag; `WPN_StenMkII` with side mag; `WPN_BomBaCang` lunge mine with long wooden pole & 3-prong copper warhead!).
     * Tune lighting carefully for BOTH theaters so scenes have **cinematic high-contrast Bodycam readability** (never pitch-black mush, never flat cartoon light): cool stormy blue HDRI + moonlight directional shadows + golden-amber 2600K parachute flare w/ soft volumetric halo sprite + intimate warm 2000K lantern/ember fill + dedicated subtle camera-mounted 1P weapon rim light!
{COMMON_RULES}
{MODULE_CONTRACTS}
Return summary of files written.""",
    ),
    (
        "spatial-audio-ux-director",
        "Audio/UX Director: Chest-Mic Soft-Clipper WebAudio + Dual-Theater Zero-HUD UI",
        f"""Read `{DEMO}\\audio.js`, `{DEMO}\\index.html`, and `{DEMO}\\styles.css`.
Upgrade BOTH the WebAudio acoustic engine and the Dual-Theater Zero-HUD HTML/CSS interface:
1. `{DEMO}\\audio.js`:
   - Implement `Project54AudioEngine` matching EVERY method in the locked contract:
     * **Chest-Mic Dynamic Soft-Clipper (`WaveShaperNode` with smooth `tanh` curve)** in the master gunfire bus (recreating *Bodycam*'s visceral chest-mounted mic saturation on loud nearby shots without harsh digital distortion!).
     * **Procedural ConvolverNode Reverb** generating tailored Impulse Responses for `setAcousticProfile('trench' | 'cqb_brick' | 'bunker')` (crisp 0.65s colonial brick slapback echo in Hanoi 1946 vs damped 0.28s muddy trench in Hill A1 vs 1.15s resonant masonry in Hầm Ngầm!).
     * **5-Layer Historical Gunshots** tailored distinctly for `WPN_MosinM44` (thunderous 7.62×54mmR crack + chest thump), `WPN_MAT49` (punchy 9mm metallic clack), `WPN_PPSh41` (rapid 900 RPM rip), `WPN_StenMkII` (hollow tubular bolt slam), and `WPN_BomBaCang` (massive metallic armor-piercing detonation)!
     * Distinct tactile Foley: `playBoltCycle()`, `playShellClink()`, `playMagCheck()`, `playReload()`, `playBandage()`, `playFootstep(surface, isProne)` (wet mud squelch vs Hanoi wet cobblestone bootstep vs soft cloth prone crawl!), `playWallBreach()` (crumbling brick + timber collapse), `playDetonation(isMassive960kg)` (deep 35 Hz seismic shock + optional `4.2 kHz` tinnitus OR `180 Hz` muffled safe filter when `tinnitusSafeFilter=true`), `playSupersonicWhiz()`, `playHitConfirm(isKill)`.
     * Continuous gentle monsoon rain & distant rumbling artillery bed started cleanly on `ensureStarted()`.
2. `{DEMO}\\index.html` & `{DEMO}\\styles.css`:
   - Implement EVERY DOM element ID listed in the locked contract cleanly and responsively!
   - Clean, cinema-grade dark military interface (hidden automatically when PointerLock FPS mode is active so gameplay is **100% Zero-HUD**!):
     * Top compact bar (`#showcase-bar`): Theater Switcher (**`1946 · Hà Nội CQB`** | **`1954 · Đồi A1 Điện Biên Phủ`**), Hill A1 Act quick-jump pills (`1. Hào Đêm`, `2. Lô Cốt`, `3. Nổ 960kg`, `4. Bình Minh A1`), `▶ Chơi Trực Tiếp (FPS)`, dynamic special action button `#btn-trigger-special`, `⚙ Cài Đặt`, plus `#objective-pill` & `#perf-readout`.
     * Streamlined Welcome Card (`#welcome-card`): Choose **`Mặt Trận I: Hà Nội 19/12/1946 (CQB Đục Tường & Bom Ba Càng)`**, **`Mặt Trận II: Đồi A1 — Điện Biên Phủ 06–07/05/1954 (4 Hồi)`**, or **`🎥 Xem Tự Động (Auto-Tour)`**, with clear Vietnamese controls table (`WASD`, `Chuột Free-Aim`, `LMB/RMB`, `C` cúi, `Z` trườn bò 360°, `Q/E` nghiêng, `1-4` đổi vũ khí, `R / Giữ R`, `Giữ H` băng bó, `G` thủ pháo, `F` kích nổ/phá tường) + honest note that this WebGL2 PBR build uses real Poly Haven 1K scans & full tactical mechanics while the full UE5.5 Nanite/Lumen build lives in `ue5-project/Project54/`.
     * Diegetic overlays: `#bleed-vignette` (subtle crimson pulse on wound), `#bandage-progress` (bottom thin diegetic wrap bar only while holding `H`), `#subtitle-box`, `#diegetic-hint`, optional `#bodycam-rec-overlay` (`hidden` by default!), and `#victory-modal` (dignified historical mission completion debrief with button to play the other theater!).
     * Complete `#settings-modal` with all **5 P0 Motion Sickness & Accessibility controls** (`#opt-overlay`, `#opt-fisheye`, `#opt-stability`, `#opt-fov`, `#opt-ca`, `#opt-tinnitus-safe`, `#opt-subtitles`).
{COMMON_RULES}
{MODULE_CONTRACTS}
Return summary of files written.""",
    ),
    (
        "tactical-ai-programmer",
        "AI Programmer: Dual-Theater Tactical Squad AI, Flanking & Wall-Breach Module",
        f"""Inspect `{DEMO}\\data\\hanoi-1946-blockout.json` (cover_nodes & spawns) and `{DEMO}\\data\\blockout-coordinates.json` (cover_nodes & spawns).
Write `{DEMO}\\aiCombat.js` implementing `export class DualTheaterAIManager` matching EVERY method & signature in the locked contract:
- Uses the REAL grounded `cover_nodes` from `mapData` (converting UE5 cm -> Three.js meters via `uePosToThree` imported from `./worldBuilder.js`!).
- **Allied Việt Minh Squad** (`Tổ trưởng Tùng`, `Bùi Xuân Lợi`, `Đoàn Ngọc Tiến`, plus `Dân công hỏa tuyến` in Hill A1 Act 1):
  * Positioned cleanly inside walkable trench/room clearances (ZERO wall clipping!).
  * Dynamically follows/advances with the player along objectives, picks open cover nodes without duplicating slots, fires covering tracers toward visible French enemies, avoids blocking the player's line of fire, and triggers authentic Vietnamese callouts (`LOC_VI_*`) via `callbacks.onCallout`!
- **Enemy French Defenders** (glossy wet M1 steel helmets, MAS-36 / MAT-49 / FM 24-29):
  * Spawned across realistic tactical strongpoints:
    - **Hill A1 (`'hill_a1'`):** Act 2 Outpost Pillbox & firing slit (`3` defenders), Act 3 Crater & Banyan rim (`3` defenders), Act 4 Hầm Ngầm interior & Western Summit crest (`4` defenders) — total `10` smart defenders!
    - **Hanoi 1946 (`'hanoi_1946'`):** Street barricade patrol (`2`), Shophouse 1F/2F ambush rooms behind `NH_Breach_1F_01` & `NH_Breach_2F_01` (`4`), armored-car infantry escort (`2`) — total `8` smart defenders + the **M8 Greyhound Armored Car**!
  * **Real Tactical State Machine** per enemy (`COVER`, `PEEK_FIRE`, `SUPPRESSED`, `FLANK_MOVE`, `GRENADE_EVADE`, `DEAD`):
    - Humanized perception & reaction delay (`0.35s` before first shot, initial near-miss warning tracers triggering supersonic whiz & suppression rather than unfair aimbot insta-kill!).
    - When suppressed (`notifyPlayerFired`), ducks behind cover (`crouch` anim) and shouts French callouts (`LOC_FR_*`).
    - When grenade lands nearby (`notifyGrenadeThrown`), shouts warning and sprints away from blast center!
    - When a Hanoi 1946 brick wall is breached (`notifyWallBreached`), unlocks flank waypoints through the breach hole!
    - Smooth articulated leg stride when moving, arm recoil when firing, and dynamic falling collapse animation when eliminated (`DEAD`)!
- **Hanoi 1946 M8 Greyhound Armored Car Encounter:**
  * Turret smoothly tracks down the colonial boulevard firing dramatic MG tracer bursts (suppressing anyone who runs blindly down the open road — rewarding flanking through breached shophouses!).
  * Bulletproof against rifle/SMG rounds (sparks & ricochet hint: *"Đạn thường không xuyên giáp! Đục tường bọc sườn dùng Bom Ba Càng [Phím 4]!"*), destroyed in a massive dramatic fireball & debris burst when struck by **`WPN_BomBaCang`** (or heavy explosive charge within `5.5 m`)!
{COMMON_RULES}
{MODULE_CONTRACTS}
Return summary of `aiCombat.js` implementation.""",
    ),
    (
        "fps-gameplay-programmer",
        "Gameplay Programmer: Full Dual-Theater Playable Loop, Prone 360, Bandage, Breaching & Ballistics",
        f"""Read the locked module contracts carefully and write `{DEMO}\\main.js` wiring `textures.js`, `shaders.js`, `worldBuilder.js`, `audio.js`, `aiCombat.js`, and `index.html` into a rock-solid, zero-error, 60 FPS playable Dual-Theater Bodycam Tactical FPS!
Key features to implement cleanly in `{DEMO}\\main.js`:
1. **Seamless Dual-Theater Loader (`loadTheater(theaterId)`):**
   - Supports `'hanoi_1946'` (**Mặt Trận I: Hà Nội 19/12/1946 CQB**) and `'hill_a1'` (**Mặt Trận II: Đồi A1 — Điện Biên Phủ 06–07/05/1954**).
   - Loads real JSON contracts (`hanoi-1946-blockout.json`, `blockout-coordinates.json`, `weapons-full-campaign-1946-1954.json`, `penetration-matrix.json`, `callout-localization-vi-fr.json`).
   - Properly disposes previous `worldGroup` & `aiManager` on switch so zero memory leaks occur!
   - Sets theater-specific `scene.environment` (`mats.envNight` / `mats.envDawn`), acoustic profile (`'cqb_brick'` vs `'trench'` / `'bunker'`), and initial loadout:
     * `'hanoi_1946'`: `1: Mosin-Nagant M44`, `2: Sten Mk II`, `3: MAT-49`, `4: Bom Ba Càng` (anti-armor lunge mine!).
     * `'hill_a1'`: `1: Mosin-Nagant M44`, `2: MAT-49`, `3: PPSh-41` (+ `G` Thủ pháo OF-37 + `F` Kích nổ `960 kg TNT`!).
2. **True-FP Bodycam Locomotion & Survival (Solving EVERY 2011 Flaw!):**
   - Full movement: `WASD`, `Shift` sprint, `C` crouch (`105 cm`), **`Z` Prone Crawl (`38 cm` AGL — full 360° crawling speed `1.15 m/s`!)**, `Q/E` tactical lean (`±20°` roll + `28 cm` lateral peek!).
   - Smooth step-up grounding on `floorBoxes` (`<= 55 cm` step climb) + wall collision excluding any **breached `breachableWalls`** so the player can literally walk right through the jagged brick hole they just blew open (*đục tường thông nhà*)!
   - Exact **Free-Aim Deadzone** (`±11° × ±8°` hipfire, `±2.2° × ±1.8°` iron-sight ADS) + **2nd-Order Spring-Damper 6-DOF Recoil** (substepped `<= 8.33 ms`, tuned per weapon from `weapons-full-campaign-1946-1954.json`!).
   - **Physical Ejected Brass Shell Casings** (spinning golden brass cylinders arcing out of the chamber with gravity bounce + `playShellClink()`!), **Muzzle Flash Light + Cordite Smoke Plumes**, and **Ring-Buffered 96-Decal Impact Pool** (`decalBulletMat`) on walls/sandbags/floors!
   - **Zero-HUD Realistic Survival:** Taking enemy fire reduces health & triggers bleeding + wound desaturation (`uWoundDesat`) + `#bleed-vignette` + `uImpactPulse` (NO instant arcade health regen!). **Hold `H` for `1.6s`** to wrap a **Diegetic Tourniquet Bandage** (`playBandage()`, `#bandage-progress`), stopping bleeding and stabilizing vision! If health reaches 0, brief dramatic camera drop + instant tactical respawn at current checkpoint!
   - **Diegetic Hold-`R` Mag-Check** (`>= 0.35s`) + **Tap `R` Reload** + **Mosin-Nagant M44 animated bolt cycle** (`playBoltCycle()`).
3. **Interactive Breach & Special Combat Mechanics:**
   - **Grenade (`G`):** Throws a physical arcing 3D **OF-37 Thủ pháo** with `1.8s` fuse that bounces on floors/walls, alerts nearby AI (`notifyGrenadeThrown`), detonates with debris/smoke/shockwave, eliminates nearby enemies, AND **shatters nearby `breachableWalls` (`NH_Breach_*`)** into flying brick rubble + dust cloud (`playWallBreach()`)!
   - **Bom Ba Càng (`4` + Left Click in Hanoi 1946):** Lunge charge thrust forward — slamming within `4.2 m` of the **M8 Greyhound Armored Car** (or a breachable wall!) triggers a colossal directional anti-armor explosion (`playGunshot('WPN_BomBaCang')` + whiteout + debris + destroys the M8 Armored Car!).
   - **Special Action (`F` or `#btn-trigger-special`):** In Hill A1 triggers the iconic **`960 kg TNT` subterranean tunnel detonation** (seismic heave, 45m clay/timber debris plume, lens mud splash, tinnitus!); in Hanoi 1946 places & detonates a **Bangalore breach charge** on the nearest intact brick partition wall (`NH_Breach_*`)!
4. **Progressive Playable Objectives & Mission Victory:**
   - **Hanoi 1946 Objectives:** `1) Giữ chiến lũy phố cổ` → `2) Đục tường thông nhà (G hoặc F phá tường gạch nứt)` → `3) Bọc sườn diệt xe thiết giáp M8 bằng Bom Ba Càng [Phím 4]` → **Chiến thắng Mặt trận Hà Nội 1946** (`#victory-modal` allowing instant jump to Đồi A1 1954!).
   - **Hill A1 1954 Objectives (4 Acts):** `Hồi 1: Vượt hào đêm tiếp đạn Dân công` → `Hồi 2: Đột phá Lô cốt tiền tiêu` → `Hồi 3: Kích nổ 960 kg TNT (F) & chiếm Hố Pháo Cây Đa Cụt` → `Hồi 4: Vượt Hầm Ngầm tối đen ra Bình Minh & cắm cờ Đỉnh Đồi A1 (07/05/1954)` → **Toàn Thắng Điện Biên Phủ** (`#victory-modal`)!
   - Keep `window.__P54_DEBUG` lightweight read-only hook (e.g., `getState()`, `loadTheater()`, `jumpToAct()`, `setADS()`, `setProne()`, `triggerSpecial()`) so our automated Browser Playtest & Realism Evaluator can inspect every single theater, Act, ADS, Prone, and Breach state cleanly!
{COMMON_RULES}
{MODULE_CONTRACTS}
Return summary of `main.js` implementation and verify clean syntax.""",
    ),
]

results = await parallel(
    jobs,
    lambda job: agent(job[2], schema={"type": "string"}, role=job[1], type_name=job[0]),
)
for r in results:
    log("Playable Loop 1 Specialist:", r)

phase("Playable Loop 1.2 - Syntax, Contract & QA Hygiene Verification")
qa_check = await agent(
    f"""Verify ALL files in `{DEMO}` (`index.html`, `styles.css`, `textures.js`, `shaders.js`, `worldBuilder.js`, `audio.js`, `aiCombat.js`, `main.js`):
1. Run `node --check` (or Python AST/regex import-export cross-checker if node unavailable) verifying EVERY ES module import/export name across all 6 `.js` files matches 1:1 with ZERO missing symbols or syntax errors!
2. Verify EVERY `document.getElementById(...)` in `main.js` exists in `index.html`!
3. Verify ALL 21 `./assets/pbr/*.jpg` referenced in `textures.js` exist on disk in `{DEMO}\\assets\\pbr\\`!
4. Run `python {ROOT}\\qa\\automated-checks\\run_all_10_qa_gates.py` confirming `10/10 PASS` (`0 P0 | 0 P1 | 0 P2`, ZERO IP violations!).
If you find ANY tiny import/ID/path mismatch, report the exact file and line cleanly so we can fix it immediately before opening Chrome!""",
    schema={"type": "string"},
    role="QA Auditor: Playable Demo Pre-Flight Check",
    type_name="fps-qa-performance-auditor",
)
log("Pre-Flight QA:", qa_check)
print(qa_check)
