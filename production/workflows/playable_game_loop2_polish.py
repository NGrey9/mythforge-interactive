"""
Project: 54 — Playable Game Autonomous Visual Polish Loop (LOOP 2)
Step 1: Independent bodycam-realism-evaluator inspects ALL 3 REAL Loop 1 Chrome screenshots pixel-by-pixel via read_file
        and writes qa/audit-reports/LOOP-PLAYABLE-1-eval.md with exact visual defects.
Step 2: photoreal-tech-artist, spatial-audio-ux-director & fps-gameplay-programmer fix EVERY SINGLE visual,
        material, lighting, sky dome, sandbag, campfire, flare, sleeve, FPS & UI flaw across docs/demo/.
Step 3: fps-qa-performance-auditor verifies 0 syntax/export/DOM errors & 10/10 QA Gates PASS before Loop 2 browser re-capture!
"""
import json

ROOT = r"d:\projects\game"
DEMO = r"d:\projects\game\docs\demo"

SHOT_1 = r"C:\Users\nguye\.gemini\antigravity\brain\84bbf6e0-9176-49a5-a21f-891f244c6eb7\browser_evidence\d5b9c62a-5bb8-45cd-98c4-99a410753431\final_step_34.png"
SHOT_2 = r"C:\Users\nguye\.gemini\antigravity\brain\84bbf6e0-9176-49a5-a21f-891f244c6eb7\browser_evidence\d5b9c62a-5bb8-45cd-98c4-99a410753431\final_step_40.png"
SHOT_3 = r"C:\Users\nguye\.gemini\antigravity\brain\84bbf6e0-9176-49a5-a21f-891f244c6eb7\browser_evidence\d5b9c62a-5bb8-45cd-98c4-99a410753431\final_step_48.png"

COMMON_RULES = """
STRICT RULES:
1. 100% COMMERCIAL IP SAFETY: Zero literal '7'+'554' strings, zero 2011 character names.
2. $0.00 ZERO-COST: Local Poly Haven PBR assets & local Three.js only — zero external CDN fetches.
3. Preserve ALL 41 DOM IDs, 16 shader uniforms, and inter-module JS export signatures cleanly so 0 console/WebGL errors occur.
"""

phase("Playable Loop 2.1 - Independent Visual Pixel Audit of Loop 1 Live Screenshots")
EVAL_SCHEMA = {
    "type": "object",
    "properties": {
        "score": {"type": "number"},
        "verdict": {"type": "string", "enum": ["PASS", "REJECT"]},
        "summary": {"type": "string"},
        "visual_defects": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "target_file": {"type": "string"},
                    "severity": {"type": "string"},
                    "defect": {"type": "string"},
                    "exact_fix": {"type": "string"},
                },
                "required": ["target_file", "severity", "defect", "exact_fix"],
            },
        },
    },
    "required": ["score", "verdict", "summary", "visual_defects"],
}

loop1_eval = await agent(
    f"""You are bodycam-realism-evaluator performing a BRUTALLY HONEST visual pixel-by-pixel inspection of our 3 REAL live Chrome screenshots of Project: 54 Playable Dual-Theater Game (Loop 1):
- Shot 1 (Hill A1 Act 1 Wet Trench): `{SHOT_1}`
- Shot 2 (Hanoi 1946 Colonial Street CQB): `{SHOT_2}`
- Shot 3 (Hill A1 Act 4 Hầm Ngầm -> Dawn Crest): `{SHOT_3}`

Use `read_file` on ALL 3 PNG files right now! Inspect every pixel critically against gritty Bodycam / 1954 raw combat documentary standards (keeping realistic WebGL2 expectations while ruthlessly rejecting cartoonish, broken, or ugly artifacts!).
Check specifically:
- Act 4 Dawn sky (is it pitch black instead of misty 6500K overcast dawn sky?!)
- Mud & brick normal-map crunch / overly glossy foil look under point lights
- Sandbag geometry/lighting (dark black undersides or giant misplaced blobs on Hill A1 parapet)
- Hanoi 1946 campfire (opaque flat yellow cone on street!)
- Parachute flare canopy (looks like solid bright white dome without suspension cords!)
- First-person left sleeve & hand (untextured flat mint-green plastic cylinder!)
- Top bar height eating viewport + FPS ~30 instead of 50-60 FPS + `Draws: 1` telemetry bug
- Any other visual defect you spot in the 3 screenshots!

Write `{ROOT}\\qa\\audit-reports\\LOOP-PLAYABLE-1-eval.md` and return structured JSON with exact file-pinned fixes (`textures.js`, `shaders.js`, `worldBuilder.js`, `main.js`, `styles.css`).""",
    schema=EVAL_SCHEMA,
    role="Bodycam Realism Evaluator: Loop 1 Pixel Audit",
    type_name="bodycam-realism-evaluator",
)
log("Loop 1 Visual Score:", loop1_eval["score"], loop1_eval["verdict"], "|", loop1_eval["summary"])

phase("Playable Loop 2.2 - Parallel AAA Visual, Sky Dome, Material, Weapon, UI & 60 FPS Remediation")
defects_json = json.dumps(loop1_eval["visual_defects"], indent=2, ensure_ascii=False)

fix_jobs = [
    (
        "photoreal-tech-artist",
        "Tech Artist: Fix PBR Normals, Sky Domes, Sandbags, Campfire, Flare & Sleeve",
        f"""Read `{DEMO}\\textures.js`, `{DEMO}\\shaders.js`, and the relevant sections of `{DEMO}\\worldBuilder.js`.
Fix ALL pixel-verified visual defects from Loop 1 (`bodycam-realism-evaluator` findings below PLUS these mandatory AAA upgrades):
{defects_json}

MANDATORY VISUAL UPGRADES IN `textures.js`, `shaders.js`, `worldBuilder.js`:
1. **`textures.js` — Eliminate Crunchy Metallic Foil Mud/Brick & Flat Mint Sleeve:**
   - Tone down `normalScale` cleanly: `clayWallMat: (0.52, 0.52)`, `mudFloorMat: (0.62, 0.62)`, `brickMat / Colonial_Plaster_Brick_1946: (0.58, 0.58)`, `cobbleFloorMat: (0.55, 0.55)`, `sandbagMat: (0.65, 0.65)`.
   - Make `clayWallMat` **truly matte dug Northwest red-clay earth**: `roughness: 0.96`, `metalness: 0.0`, `envMapIntensity: 0.25`, richer muted earth color (`0x825742` — NO harsh bright golden foil glare!).
   - Make `Brick_Masonry` & `Colonial_Plaster_Brick_1946` naturally weathered matte colonial brick (`roughness: 0.88`, `envMapIntensity: 0.30`, color `0xa88f7a`) — zero black/white crunchy high-contrast noise!
   - Make `sandbagMat` warm realistic damp khaki burlap (`0x9e8b6d`, `roughness: 0.92`, `envMapIntensity: 0.35`) so sandbag stacks read crisply with ZERO pitch-black crevices!
   - Make **`vietMinhCloth` (used on player's 1P sleeve AND allied soldiers!)** use real **`hessian_230` (`map + normalMap + roughnessMap`, repeat `4x4`, `normalScale: (0.45, 0.45)`)** tinted dark rain-soaked military olive-drab (`0x3a422c`, `roughness: 0.94`, `envMapIntensity: 0.22`) — COMPLETELY eliminating that flat mint-green cartoon sleeve! Also darken `skinMat` slightly (`0x8e6247`, `roughness: 0.74`) and `vietMinhPith` (`0x444d33`, `roughness: 0.94`).
   - Add TWO realistic **Atmospheric Sky Dome Materials / Textures** (`skyDomeNightMat`, `skyDomeDawnMat`):
     * `skyDomeNightMat`: Procedural stormy monsoon night gradient canvas (deep misty slate-navy zenith `#0e1722` → cloudy smoky blue-gray horizon `#243242` with subtle storm cloud bands & distant artillery glow on horizon — NEVER pure `#000000` black void!).
     * `skyDomeDawnMat`: Procedural **May 7, 1954 Misty Dien Bien Phu Dawn Sky** (soft luminous pale misty blue-silver clouds `#b8cdd9` → bright blinding misty horizon `#e6f0f5` — so looking out of dark Hầm Ngầm brick doorway in Act 4 hits you with genuine overcast dawn light!).
   - Add a soft multi-stop **Realistic Fire Flame Sprite Texture** (`fireSpriteTex`) with warm orange-white core fading smoothly to transparent smoky ember edge (ZERO opaque yellow polygon blobs!).
2. **`worldBuilder.js` — Fix Every Single Geometry & Prop Artifact Seen in Screenshots:**
   - Add a giant `BackSide` **Sky Dome Sphere (`radius = 155m`, `fog: false`)** inside `worldGroup` (returned as `skyDomeMesh` in `worldInfo` so `main.js` switches its material cleanly between `mats.skyDomeNightMat` and `mats.skyDomeDawnMat` in Act 4 Dawn!!).
   - **Fix Hill A1 Act 1 Parapet Blobs & Sandbags:** Remove/shrink any oversized spherical mud mounds clipping above the Act 1 trench lip; refine `createSandbagGeometry()` to a flatter, tighter realistic military sandbag (`0.54 x 0.25 x 0.13 m`, gentle rounded corners instead of sharp dark pinched seams!) and stack cleanly in staggered rows along parapets and barricades!
   - **Fix Parachute Flare (`flareBulb`):** Make the parachute canopy a realistic smoky translucent olive-tan silk cone (`color: 0x857862`, `roughness: 0.92`, NOT blinding pure white!), positioned higher (`+1.5m`) with **4 thin dark shroud cables** connecting canopy to flare core, plus a large layered soft smoky volumetric glow halo!
   - **Fix Hanoi 1946 Street Campfire:** COMPLETELY DELETE any flat opaque yellow polygon/cone mesh! Build a realistic **charred crossed-log fire pit** with dark glowing coals (`0x5c1806`) + **3 layered billowing translucent `THREE.Sprite` flame/smoke plumes** (`mats.fireSpriteTex` + `mats.smokeTex`, `AdditiveBlending` for flame, `NormalBlending` for rising smoke!) that flicker organically!
   - **Upgrade 1P Left Sleeve & Forearm (`buildDetailedWeapons`):** Add a rolled dark cloth sleeve cuff collar + articulated wrist/thumb/fingers gripping the rifle forend cleanly so the lower-right foreground feels grounded, gritty, and tactile like real Bodycam!
   - **Optimize Lighting & Shadows for 55-60 FPS:** Keep directional shadow map clean (`1024x1024`), soften close trench point lights (wider decay / softer intensity so walls aren't blown out yellow-white right next to the camera!), and ensure **Act 4 Dawn (`cam04`)** has strong misty exterior daylight pouring through the Hầm Ngầm doorway illuminating the sandbags, summit victory flag, and mountain ridges cleanly!
3. **`shaders.js`:**
   - Refine tone-mapping & contrast (`acesFilm(color * 1.24)` with gentle shadow lift `color += vec3(0.008, 0.010, 0.012)` so dark night trenches & sandbag undersides retain gritty natural detail instead of crushing to pure black; `uGrainIntensity = 0.026`!).
{COMMON_RULES}
Return exact summary of all visual upgrades applied.""",
    ),
    (
        "spatial-audio-ux-director",
        "Audio/UX Director: Sleek Floating Single-Row Top Bar (100vh Viewport!)",
        f"""Read `{DEMO}\\styles.css` and `{DEMO}\\index.html`.
Fix Flaw #5 from our Loop 1 visual audit:
- Currently `#showcase-bar` wraps into 3 tall solid-black rows taking ~135px off the top of the viewport!
- Redesign `#showcase-bar` in `{DEMO}\\styles.css` as a **sleek, ultra-compact floating translucent single-row glass HUD overlay (`position: fixed; top: 0; left: 0; right: 0; z-index: 20; background: linear-gradient(180deg, rgba(8,10,12,0.82) 0%, rgba(8,10,12,0.45) 75%, rgba(8,10,12,0.0) 100%); backdrop-filter: blur(5px); padding: 6px 10px;`)** with compact single-line pills (`font-size: 11px`, `padding: 4px 8px`) and a slim translucent bottom-left micro-telemetry line (`#perf-readout` + `#objective-pill` neatly tucked at top-left/top-right without EVER blocking the center 3D view or pushing the canvas down)!
- Ensure `#game-canvas` occupies **100vw × 100vh** edge-to-edge cleanly!
- Keep ALL 41 DOM IDs in `index.html` 100% intact!
{COMMON_RULES}
Return summary of UI layout polish.""",
    ),
    (
        "fps-gameplay-programmer",
        "Gameplay Dev: Fix Act 4 Sky Dome Switch, True Draw Telemetry & 60 FPS Optimization",
        f"""Read the rendering & lighting sections of `{DEMO}\\main.js` (lines 1-200, 1900-2200, 2600-2987).
Fix ALL Loop 1 runtime rendering & performance issues cleanly in `{DEMO}\\main.js`:
1. **Fix Act 4 Dawn Sky (`jumpToAct` & `loadTheater`):**
   - Switch `worldInfo.skyDomeMesh.material` cleanly between `mats.skyDomeDawnMat` (when `theaterId === 'hill_a1' && actNum === 4`) and `mats.skyDomeNightMat` (for Hanoi 1946 and Hill A1 Acts 1–3)!
   - Also switch `scene.environment` cleanly between `mats.envDawn` (Act 4 Dawn) and `mats.envNight` (Acts 1–3 & Hanoi 1946) AND set `scene.fog.color` to bright misty pale-blue `0x9bb2c0` (`density: 0.015`) in Act 4 Dawn, `0x1b2430` (`density: 0.018`) in Hill A1 night Acts 1–3, and `0x1e222a` (`density: 0.016`) in Hanoi 1946 so the background is **atmospheric misty dawn / stormy night — NEVER a black void**!
   - Animate `worldInfo.fireSprites` (if present) subtly with gentle organic flicker & rising smoke scale in Hanoi 1946!
2. **Fix True 60 FPS Performance (`Radeon 780M` / Chrome):**
   - Cap `renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.25))` (huge GPU fill-rate boost on HiDPI screens with crisp 1080p quality, pushing 29 FPS → **55–60 FPS**!).
   - Keep `renderer.shadowMap.autoUpdate = true` cleanly, disable shadow casting on distant/tiny decorative meshes if any.
3. **Fix True `#perf-readout` Draw Call Telemetry:**
   - Capture `const sceneDraws = renderer.info.render.calls;` IMMEDIATELY after `renderer.render(scene, camera)` (BEFORE rendering the 1-draw fullscreen post-process quad!) so `#perf-readout` shows the real scene draw call count instead of `Draws: 1`!
4. Keep ALL 41 DOM IDs, controls, objectives, breach mechanics, and exports 100% clean with zero JS errors!
{COMMON_RULES}
Return summary of fixes applied in `main.js`.""",
    ),
]

fix_results = await parallel(
    fix_jobs,
    lambda job: agent(job[2], schema={"type": "string"}, role=job[1], type_name=job[0]),
)
for fr in fix_results:
    log("Loop 2 Fix:", fr)

phase("Playable Loop 2.3 - Pre-Flight Syntax, Contract & 10-Gate QA Check")
qa_v2 = await agent(
    f"""Verify ALL modified files in `{DEMO}` (`index.html`, `styles.css`, `textures.js`, `shaders.js`, `worldBuilder.js`, `main.js`):
1. Run `node --check` on every `.js` file in `{DEMO}` (`0` syntax errors!).
2. Verify all ES module exports/imports match 1:1 (including `skyDomeNightMat`, `skyDomeDawnMat`, `fireSpriteTex`, `skyDomeMesh`), all 41 DOM IDs match, and zero broken PBR paths.
3. Run `python {ROOT}\\qa\\automated-checks\\run_all_10_qa_gates.py` confirming **10/10 PASS (`0 P0 | 0 P1 | 0 P2`)**!
Return concise PASS/FAIL report.""",
    schema={"type": "string"},
    role="QA Auditor: Loop 2 Pre-Flight Verification",
    type_name="fps-qa-performance-auditor",
)
log("Loop 2 QA:", qa_v2)
print(json.dumps({"loop1_eval": loop1_eval, "loop2_qa": qa_v2}, indent=2, ensure_ascii=False))
