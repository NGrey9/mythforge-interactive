"""
Project: 54 — Playable Game Loop 4: TRUE Reissad Bodycam Optical & Geometric Overhaul
Compares our Loop 3 live Chrome screenshots DIRECTLY side-by-side against Reissad Studio's official Bodycam
showcase screenshot (`reissad.com/bodycam`), then implements the 6 missing real-time WebGL2 photorealism breakthroughs:
  1. WebGL2 DepthTexture + 12-Tap Screen-Space Ambient Occlusion (SSAO) darkening every crevice & wall-floor joint!
  2. Multi-Pass Separable Optical Bloom & Halation Light-Wrap (`bloomRT_A`, `bloomRT_B`) bleeding doorway dawn/flare/fire light across dark bricks & weapon edges!
  3. Depth-Based Foreground 16mm Bokeh (DOF) + Depth Volumetric Ground Mist + True Desaturated Raw Bodycam Color Science + Stronger Wide-Angle Lens Curvature & Corner Vignette!
  4. Vertex-Displaced Organic Slumped Trench Walls (ZERO ruler-straight edges!) + 350+ Instanced War-Torn Rubble, Loose Bricks, Splinters, Mud Clods, Dead Grass Tufts, Overturned Furniture & Drifting Volumetric Smoke/Mist!
  5. Hunched Organic Multi-Segment Cloth Soldiers (ZERO stick-figure cylinder toys!) + Chunkier Backlit-Silhouette 1P Weapons & Sleeves!
  6. Strict 60 FPS optimization & 10/10 QA Gate Pass ($0.00, 0 CDN, 0 IP violations).
"""
import json

ROOT = r"d:\projects\game"
DEMO = r"d:\projects\game\docs\demo"

BODYCAM_REF = r"C:\Users\nguye\.gemini\antigravity\brain\84bbf6e0-9176-49a5-a21f-891f244c6eb7\browser_evidence\cc84fd62-9233-40cc-865a-6c81c3cfeeed\final_step_20.png"
OUR_SHOT_1 = r"C:\Users\nguye\.gemini\antigravity\brain\84bbf6e0-9176-49a5-a21f-891f244c6eb7\browser_evidence\d5b9c62a-5bb8-45cd-98c4-99a410753431\final_step_99.png"
OUR_SHOT_2 = r"C:\Users\nguye\.gemini\antigravity\brain\84bbf6e0-9176-49a5-a21f-891f244c6eb7\browser_evidence\d5b9c62a-5bb8-45cd-98c4-99a410753431\final_step_85.png"
OUR_SHOT_3 = r"C:\Users\nguye\.gemini\antigravity\brain\84bbf6e0-9176-49a5-a21f-891f244c6eb7\browser_evidence\d5b9c62a-5bb8-45cd-98c4-99a410753431\final_step_91.png"

COMMON_RULES = """
STRICT ENGINEERING & STUDIO RULES:
1. 100% COMMERCIAL IP SAFETY: Zero literal '7'+'554' strings, zero 2011 character names.
2. $0.00 ZERO-COST: Use ONLY local `./vendor/three.module.min.js` (r170) & local `./assets/pbr/*.jpg` — ZERO external CDN fetches.
3. ZERO WEBGL / GLSL / JS ERRORS: Verify EVERY shader uniform, WebGL2 DepthTexture format (`new THREE.DepthTexture(w, h)` with `THREE.UnsignedIntType` / `THREE.DepthFormat`), linear-depth reconstruction (`cameraNear`, `cameraFar`), bloom RT resize in `window.resize`, and 41 DOM IDs!
4. Keep Draw Calls `<= 320` and FPS smooth (`>= 45-60 FPS`) on integrated GPUs (`Radeon 780M`) by using `THREE.InstancedMesh` for all clutter/rubble/grass and running Bloom at `0.5x` (half resolution) and SSAO cleanly inside the single final composite pass!
"""

phase("Loop 4.1 - Unflinching Side-by-Side Visual Audit vs Reissad Bodycam Reference")
GAP_SCHEMA = {
    "type": "object",
    "properties": {
        "strict_bodycam_score": {"type": "number"},
        "webgl2_ceiling_score": {"type": "number"},
        "summary": {"type": "string"},
        "priority_upgrades": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "target_file": {"type": "string"},
                    "gap_vs_bodycam": {"type": "string"},
                    "exact_implementation": {"type": "string"},
                },
                "required": ["target_file", "gap_vs_bodycam", "exact_implementation"],
            },
        },
    },
    "required": ["strict_bodycam_score", "webgl2_ceiling_score", "summary", "priority_upgrades"],
}

bench_audit = await agent(
    f"""You are bodycam-realism-evaluator conducting a BRUTALLY HONEST side-by-side comparison between Reissad Studio's REAL Bodycam showcase and our current Loop 3 live Chrome screenshots!
Use `read_file` on ALL 4 PNG images right now:
- REAL BODYCAM BENCHMARK (`reissad.com/bodycam`): `{BODYCAM_REF}`
- OUR SHOT 1 (Hill A1 Act 1): `{OUR_SHOT_1}`
- OUR SHOT 2 (Hanoi 1946 CQB): `{OUR_SHOT_2}`
- OUR SHOT 3 (Hill A1 Act 4 Dawn): `{OUR_SHOT_3}`

Be 100% honest and unflinching:
1. Give `strict_bodycam_score` (0–100 directly against UE5.5 Reissad Bodycam with zero curve!).
2. Give `webgl2_ceiling_score` (0–100 against the theoretical maximum achievable in real-time WebGL2 Three.js).
3. Pinpoint EVERY exact visual difference visible between `final_step_20.png` and our 3 shots:
   - Missing Screen-Space Ambient Occlusion (SSAO) contact crevices
   - Missing Optical Bloom & Doorway Halation Light-Wrap bleeding over brick jambs & flare
   - Missing Depth-based Foreground Bokeh (DOF) & atmospheric ground mist
   - Ruler-straight top edges on trench walls & shophouses + clean bare floors lacking rubble/debris/grass clutter
   - Stick-cylinder/sphere soldier silhouettes instead of organic hunched cloth-creased soldiers
   - Color science & lens distortion curvature (raw desaturated documentary tones, deep silhouette contrast on 1P hand/weapon, pronounced GoPro barrel curve + dark corner lens vignette).
Write `{ROOT}\\qa\\audit-reports\\LOOP-PLAYABLE-4-benchmark-gap.md` and return structured JSON.""",
    schema=GAP_SCHEMA,
    role="Bodycam Realism Evaluator: Side-by-Side Benchmark Audit",
    type_name="bodycam-realism-evaluator",
)
log("Strict Bodycam Score:", bench_audit["strict_bodycam_score"], "| WebGL2 Score:", bench_audit["webgl2_ceiling_score"], "|", bench_audit["summary"])

phase("Loop 4.2 - Parallel True-Bodycam Rendering Pipeline (SSAO + Bloom/Halation + DOF) & Organic 3D World Overhaul")
gaps_json = json.dumps(bench_audit["priority_upgrades"], indent=2, ensure_ascii=False)

overhaul_jobs = [
    (
        "photoreal-tech-artist",
        "Tech Artist: Depth SSAO, Multi-Pass Halation Bloom, 16mm DOF, Displaced Walls, Rubble & Organic Soldiers",
        f"""Read `{DEMO}\\shaders.js`, `{DEMO}\\worldBuilder.js`, and `{DEMO}\\textures.js` carefully before editing!
Here are the exact side-by-side Bodycam gaps identified from comparing our screenshots directly against `reissad.com/bodycam`:
{gaps_json}

Implement ALL 5 TRUE-BODYCAM PHOTOREALISM UPGRADES across `shaders.js`, `textures.js`, and `worldBuilder.js`:

### 1. `{DEMO}\\shaders.js` — Multi-Pass Optical Bloom/Halation + Depth-Buffer SSAO + Foreground 16mm Bokeh DOF + Raw Bodycam Color Science!
Export TWO additional clean post-process shader builders alongside `createBodycamPostMaterial`:
- `export function createBloomExtractMaterial(sceneTexture)`: extracts bright highlights (`luma > 0.68` soft-knee threshold) at `0.5x` resolution so dawn doorway sky, parachute flare, campfire, and muzzle flashes create genuine **Bodycam Optical Halation**!
- `export function createBloomBlurMaterial(inputTexture)`: separable 9-tap Gaussian blur (`uTexelSize`, `uDirection` `(1,0)` then `(0,1)`) for silky wide optical light-wrap!
- Upgrade `export function createBodycamPostMaterial(sceneTexture, lensMaskTexture, depthTexture = null, bloomTexture = null)` keeping ALL 16 existing uniforms (`tScene`..`uSuppressionBlur`) 100% backward-compatible AND adding:
  * `tDepth` (`depthTexture`), `tBloom` (`bloomTexture`), `uCameraNear` (`0.05`), `uCameraFar` (`180.0`), `uResolution` (`vec2`), `uUseDepthFX` (`1.0` when depth attached), `uBloomStrength` (`0.58`), `uMistColor` (`vec3`), `uMistDensity` (`0.015`).
  * **Real Linear-Depth Reconstruction (`readLinearDepth(uv)`)** from `tDepth` (`z_ndc = d * 2.0 - 1.0`, perspective inverse!).
  * **Real 10-Tap Screen-Space Ambient Occlusion (`SSAO`)** in world-view depth space (sampling radial Poisson offsets around `refractUV`, weighted by smooth range check `0.06m..1.15m`, NEVER occluding sky `depth > 140m` or foreground 1P weapon `depth < 0.72m`!) multiplying crisp contact shadows into every trench crevice, wall-floor corner, sandbag stack, duckboard gap, and brick doorframe (`ao = mix(1.0, aoFactor, 0.72)`)!!
  * **Real Depth-Based Foreground 16mm Bokeh (`DOF`):** For very close 1P sleeve/receiver pixels (`depth < 0.56m`), gently blend a 4-tap soft foreground blur (`dofMix = smoothstep(0.56, 0.24, linearD) * 0.58`), leaving iron sights (`> 0.62m`) & enemies razor sharp — **exact Reissad Bodycam optical focus falloff!**
  * **Real Optical Halation Light-Wrap (`tBloom`):** Sample blurred `tBloom` at `refractUV` and additively screen-blend (`color += bloomCol * uBloomStrength * (1.0 + uFlashWhiteout * 0.9)`) BEFORE ACES Filmic + `linearToSRGB()` — so the Act 4 Dawn doorway sky, parachute flare, and fire **physically bleed luminous white-warm glare over dark bricks & silhouettes just like `reissad.com/bodycam`!**
  * **Pronounced Authentic Bodycam Fisheye & Dark Lens-Hood Vignette:** Increase default barrel curve subtly (`k1 = 0.25 * S`, `k2 = 0.055 * S` with exact zero-black-corner zoom!) + stronger authentic lens-housing corner vignette (`uVignetteStrength = 0.42`, smooth elliptical corner darkening matching `final_step_20.png`!) + **Raw Documentary Desaturated Color Science** (`totalDesat = 0.24` baseline, crisp high dynamic contrast, cool-neutral shadows, slightly crushed near-blacks like real police/combat bodycams!).

### 2. `{DEMO}\\worldBuilder.js` — Destroy EVERY Straight Edge, Add War-Torn Rubble/Grass/Smoke Clutter & Sculpted Hunched Organic Soldiers!
- **A. Vertex-Displaced Organic Hill A1 Trench Walls (ZERO Ruler-Straight Silhouettes!):**
  * For `p.role === 'trench_wall_clay'`, instead of a flat 1-segment `BoxGeometry(sx, sy, sz)`, create a subdivided `BoxGeometry(sx, sy, sz, Math.min(18, Math.max(4, Math.round(sx * 1.4))), 5, Math.min(8, Math.max(2, Math.round(sz * 1.2))))` and apply deterministic 3D world-space multi-frequency vertex displacement (`±0.14 m` lateral undulation on faces + **`±0.18 m` organic slumped top-edge erosion** along `y > 0`, keeping bottom grounded cleanly!) + `geo.computeVertexNormals()`!
  * Immediately transforms the straight razor diagonal trench edges in Shot 1 into **raw, hand-dug, rain-slumped Northwest Vietnam red-clay earthworks**!!
- **B. Hyper-Dense War-Torn Battlefield Clutter (`THREE.InstancedMesh` — ONLY 4-5 Extra Draw Calls Total!):**
  * **320+ Scattered Mud Clods, Loose Broken Bricks & Masonry Rubble Chunks** clustered organically along trench wall bases, Hanoi 1946 colonial wall baseboards, breached doorway edges, and Act 4 Hầm Ngầm floor!
  * **160+ War-Torn Splintered Plank Scraps, Shrapnel Timber & Crumbled Roof Tiles** strewn across Hanoi 1946 street gutters, barricades & Hill A1 firing bays!
  * **140+ Sparse Muddy Dead Grass / Scrub Weed Tufts** (crossed alpha-tested dark damp olive grass blades) sprouting organically along Hill A1 trench top rims, berm edges, and Hanoi cobblestone sidewalk cracks!
  * **Drifting Low-Lying Volumetric Mist / Cordite Smoke Billboards** (`18–24` large soft ultra-low-opacity `0.07–0.14` `mats.smokeTex` sprites drifting gently through the Hill A1 trench, above Hanoi campfire, and across the Act 4 Dawn Hill A1 summit so light visibly catches smoky humid air!).
  * **Hanoi 1946 Barricade Storytelling Props:** Tilted broken wooden table, splintered shutters leaning against brick walls, dark grime/damp baseboard strips along colonial shophouse wall bases so wall-floor joints look 100% embedded in filth & rain!
- **C. Sculpted Hunched Organic 3D Infantry Soldiers (`createArticulatedSoldier` — ZERO Stick-Cylinder Mannequins!):**
  * Redesign `createArticulatedSoldier` with realistic military proportions & natural hunched combat posture:
    - Tapered sculpted military tunic torso (`LatheGeometry` or multi-segment flared tunic jacket with collar, buttoned placket, canvas belt, two front rectangular ammo pouches, rolled blanket/pack & knotted dusty-cream night-IFF muslin sash!).
    - Realistic wider military shoulders + bent elbow upper/lower arms gripping the rifle naturally across the chest!
    - Slightly bent-knee canvas trousers (thicker tapered thighs + wrapped ankle puttees + muddy boots — ZERO thin uniform sticks!) with `torso.rotation.x = 0.14` (natural combat hunch!)!
    - Realistic sculpted head with dark brow/eye shadow recess, sculpted chin, neck scarf/collar, and authentic detailed **Việt Minh pith helmet with cloth scrim strips & camouflage twigs** OR **French wet steel M1 helmet with dark chinstrap**!
- **D. Chunkier Rim-Lit First-Person Weapons (`buildDetailedWeapons`):**
  * Enrich `WPN_MosinM44` & `WPN_StenMkII` & `WPN_MAT49` & `WPN_PPSh41` with slightly chunkier physical silhouette, darker gritty backlit sleeve/hand contrast (with subtle wet cloth rim light), receiver rail/sight notches, sling swivels, and weathered barrel bands!

### 3. `{DEMO}\\textures.js` — Add Ground-Grime, Grass Tuft & Rubble PBR Materials!
- Export `grassTuftMat` (procedural weathered wet dark olive-brown dead scrub/weed blades alpha texture, `alphaTest: 0.35`, `DoubleSide`, `roughness: 0.92`), `rubbleBrickMat` (chipped dark wet brick rubble using `brick_wall_04`), and `grimeDecalMat` (soft dark wet mud/soot baseboard stain gradient) cleanly from `createPhotorealMaterials(renderer)`!
{COMMON_RULES}
Return exact summary of all shaders, geometry, clutter, soldier & material upgrades.""",
    ),
    (
        "fps-gameplay-programmer",
        "Gameplay Dev: Wire WebGL2 DepthTexture + Multi-Pass Optical Bloom/Halation Pipeline in main.js",
        f"""Read `{DEMO}\\main.js` around the WebGLRenderTarget creation (lines 150-240), `window.resize` handler, and the render loop (lines 2950-3250).
Upgrade `{DEMO}\\main.js` cleanly to drive the new TRUE-BODYCAM multi-pass rendering pipeline from `shaders.js`:
1. Import `createBodycamPostMaterial`, `createBloomExtractMaterial`, `createBloomBlurMaterial` from `./shaders.js`.
2. Attach a real **WebGL2 `THREE.DepthTexture`** to the primary scene RenderTarget `rt`:
   ```js
   function makeSceneRT(w, h) {{
     const depthTex = new THREE.DepthTexture(w, h);
     depthTex.format = THREE.DepthFormat;
     depthTex.type = THREE.UnsignedIntType;
     return new THREE.WebGLRenderTarget(w, h, {{
       minFilter: THREE.LinearFilter,
       magFilter: THREE.LinearFilter,
       format: THREE.RGBAFormat,
       depthTexture: depthTex,
       depthBuffer: true,
     }});
   }}
   ```
3. Create TWO lightweight **half-resolution (`0.5x`) Bloom RenderTargets (`bloomRT_A`, `bloomRT_B`)** + 3 fullscreen quad scenes (`bloomExtractScene`, `bloomBlurHScene`, `bloomBlurVScene`) using `createBloomExtractMaterial(rt.texture)` and `createBloomBlurMaterial(...)`!
   - Pass both `rt.depthTexture` AND `bloomRT_A.texture` (after H+V blur passes!) into `createBodycamPostMaterial(rt.texture, mats.lensMaskTex, rt.depthTexture, bloomRT_A.texture)`.
   - On `window.resize`, cleanly resize `rt` (rebuilding or resizing `rt` + `depthTexture` safely and rebinding `tScene`, `tDepth`, `uResolution`), `bloomRT_A`, `bloomRT_B`, and `uTexelSize` so resizing never breaks depth or bloom!
4. Per-frame render pipeline (still fast 45–60 FPS on integrated GPU!):
   - Pass 1: Render 3D `scene` → `rt` (record `sceneDraws = renderer.info.render.calls;` right here!).
   - Pass 2: Extract bright highlights (`rt.texture`) → `bloomRT_A` (`0.5x` res).
   - Pass 3: Horizontal Gaussian blur (`bloomRT_A`) → `bloomRT_B` (`0.5x` res).
   - Pass 4: Vertical Gaussian blur (`bloomRT_B`) → `bloomRT_A` (`0.5x` res).
   - Pass 5: Final Bodycam Composite (`tScene`, `tDepth` SSAO + Foreground 16mm DOF, `tBloom` Halation Light-Wrap, Fisheye, CA, ACES + `linearToSRGB`, Grain, Dark Corner Lens Vignette) → screen (`null`)!
   - Update `uResolution`, `uCameraNear`, `uCameraFar`, `uBloomStrength` (`0.72` in Act 4 Dawn doorway & explosions, `0.54` normal!), `uMistColor`, `uMistDensity` smoothly every frame, AND gently drift any `worldInfo.mistSprites` in the animate loop!
5. Verify `main.js` passes `node --check` cleanly with ZERO syntax errors and keeps ALL 41 DOM IDs & gameplay controls (`WASD`, `Z` Prone, `Q/E` Lean, `G`, `F`, `H`, `R`, `1-4`) intact!
{COMMON_RULES}
Return summary of multi-pass pipeline wiring.""",
    ),
]

res_overhaul = await parallel(
    overhaul_jobs,
    lambda job: agent(job[2], schema={"type": "string"}, role=job[1], type_name=job[0]),
)
for ro in res_overhaul:
    log("Loop 4 Specialist:", ro)

phase("Loop 4.3 - Syntax, Contract & 10-Gate QA Check Before Chrome Re-Capture")
qa_l4 = await agent(
    f"""Verify ALL modified files in `{DEMO}` (`shaders.js`, `textures.js`, `worldBuilder.js`, `main.js`):
1. Run `node --check` on ALL 7 `.js` files in `{DEMO}` (`0` syntax errors!).
2. Verify all ES module exports/imports match 1:1 (`createBloomExtractMaterial`, `createBloomBlurMaterial`, `createBodycamPostMaterial`, `grassTuftMat`, `rubbleBrickMat`, `grimeDecalMat`), all GLSL uniforms match JS, `DepthTexture` is properly attached, and all 41 DOM IDs & 21 PBR textures exist!
3. Run `python {ROOT}\\qa\\automated-checks\\run_all_10_qa_gates.py` confirming `10/10 PASS` (`0 P0 | 0 P1 | 0 P2`, `0` IP violations!).
Return concise PASS/FAIL report.""",
    schema={"type": "string"},
    role="QA Auditor: Loop 4 Pre-Flight Check",
    type_name="fps-qa-performance-auditor",
)
log("Loop 4 QA:", qa_l4)
print(json.dumps({"benchmark_gap": bench_audit, "loop4_qa": qa_l4}, indent=2, ensure_ascii=False))
