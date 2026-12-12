"""
Project: 54 — Playable Game Autonomous Visual Polish Loop (LOOP 3 — Push to >= 90/100 Photographic Polish!)
Step 1: Independent bodycam-realism-evaluator inspects ALL 3 Loop 2 Chrome screenshots pixel-by-pixel via read_file
        and writes qa/audit-reports/LOOP-PLAYABLE-2-eval.md.
Step 2: photoreal-tech-artist & fps-gameplay-programmer fix EVERY remaining visual/telemetry flaw:
        - Smooth multi-harmonic Northwest Vietnam mountain ridge silhouette (NO low-poly pyramid cones!)
        - Soft photographic storm clouds & mist gradients on SkyDome (NO cartoon oval cloud bands!)
        - Realistic weathered colonial ochre plaster on Hanoi 1946 facades (NO repetitive peanut/pawprint stamps!)
        - Per-instance color variation + crisp burlap weave UV tiling on InstancedMesh 3D sandbags!
        - Dramatic dark Hầm Ngầm interior contrast framing blinding 6500K Act 4 Dawn doorway!
        - Ultra-matte dug red-clay Act 1 trench walls (zero specular glare hotspots!)
        - Promise-safe requestPointerLock() -> 0 console errors even inside embedded webviews!
        - Draw-call reduction & shadow optimization across both theaters.
Step 3: fps-qa-performance-auditor runs node --check + 10/10 QA Gates check before Loop 3 Chrome capture!
"""
import json

ROOT = r"d:\projects\game"
DEMO = r"d:\projects\game\docs\demo"

SHOT_1 = r"C:\Users\nguye\.gemini\antigravity\brain\84bbf6e0-9176-49a5-a21f-891f244c6eb7\browser_evidence\d5b9c62a-5bb8-45cd-98c4-99a410753431\final_step_56.png"
SHOT_2 = r"C:\Users\nguye\.gemini\antigravity\brain\84bbf6e0-9176-49a5-a21f-891f244c6eb7\browser_evidence\d5b9c62a-5bb8-45cd-98c4-99a410753431\final_step_62.png"
SHOT_3 = r"C:\Users\nguye\.gemini\antigravity\brain\84bbf6e0-9176-49a5-a21f-891f244c6eb7\browser_evidence\d5b9c62a-5bb8-45cd-98c4-99a410753431\final_step_71.png"

COMMON_RULES = """
STRICT RULES:
1. 100% COMMERCIAL IP SAFETY: Zero literal '7'+'554' strings, zero 2011 character names.
2. $0.00 ZERO-COST: Local Poly Haven PBR assets & local Three.js only — zero external CDN fetches.
3. Preserve ALL 41 DOM IDs, 16 shader uniforms, and inter-module JS export signatures cleanly so 0 console/WebGL errors occur.
"""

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

phase("Playable Loop 3.1 - Independent Visual Pixel Audit of Loop 2 Live Screenshots")
loop2_eval = await agent(
    f"""You are bodycam-realism-evaluator auditing our 3 REAL Loop 2 Chrome screenshots of Project: 54 Playable Dual-Theater Game (comparing progress vs Loop 1's 55/100 REJECT):
- Shot 1 (Loop 2 Hill A1 Act 1 Wet Trench): `{SHOT_1}`
- Shot 2 (Loop 2 Hanoi 1946 Colonial Street CQB): `{SHOT_2}`
- Shot 3 (Loop 2 Hill A1 Act 4 Hầm Ngầm -> Dawn Crest): `{SHOT_3}`

Use `read_file` on ALL 3 PNG files right now! Score honestly 0-100 across our 5 WebGL2 Bodycam Playable axes and pinpoint EVERY remaining visual defect preventing >= 90/100 photographic polish (e.g., sharp low-poly pyramid mountains in Act 4 Dawn, banded oval sky clouds on SkyDome, repetitive brown plaster stamp blobs on Hanoi 1946 shophouses, uniform smooth bread-loaf sandbags without burlap variation, over-bright Act 4 bunker interior reducing dark-to-bright doorway contrast, bright yellow specular hotspots on closest Act 1 trench clay walls, high draw calls ~719-847, and unhandled WrongDocumentError on requestPointerLock in embedded webviews).
Write `{ROOT}\\qa\\audit-reports\\LOOP-PLAYABLE-2-eval.md` and return structured JSON.""",
    schema=EVAL_SCHEMA,
    role="Bodycam Realism Evaluator: Loop 2 Pixel Audit",
    type_name="bodycam-realism-evaluator",
)
log("Loop 2 Visual Score:", loop2_eval["score"], loop2_eval["verdict"], "|", loop2_eval["summary"])

if loop2_eval["score"] < 90 or loop2_eval["verdict"] != "PASS":
    phase("Playable Loop 3.2 - Final Photographic Polish & Draw-Call Optimization")
    defects_json = json.dumps(loop2_eval["visual_defects"], indent=2, ensure_ascii=False)

    fix_jobs = [
        (
            "photoreal-tech-artist",
            "Tech Artist: Smooth Ridges, Soft Photographic Sky, Organic Plaster, Unique Sandbags & Contrast",
            f"""Read `{DEMO}\\textures.js` and `{DEMO}\\worldBuilder.js` carefully.
Apply EVERY final photographic polish item from `bodycam-realism-evaluator` Loop 2 below PLUS these exact surgical fixes:
{defects_json}

MANDATORY LOOP 3 PHOTOGRAPHIC UPGRADES:
1. **`textures.js` — Photographic Soft Clouds & Organic Hanoi Ochre Plaster (ZERO Cartoon Stamps/Bands!):**
   - **Sky Domes (`skyDomeNightMat`, `skyDomeDawnMat`):** Replace any sharp-edged oval cloud strokes with **ultra-soft multi-octave value-noise / heavily blurred translucent radial mist gradients** (`ctx.filter = 'blur(18px)'` or soft 4-stop alpha `0.06..0.14` overlapping atmospheric haze layers) so both the stormy night sky AND the misty 6500K May 7 dawn sky look 100% natural, silky, and photographic with ZERO hard oval cloud bands!
   - **Hanoi 1946 Colonial Facade (`colonialPlasterBrickMat`):** Replace the repetitive dark peanut/pawprint spall blobs with **authentic Vietnamese colonial lime-plaster weathering**: fine horizontal/vertical rain stains, subtle damp moss discoloration near the base, thin hairline plaster cracks, and delicate irregular exposed-brick streaks blended naturally with `brick_wall_04_nor.jpg` (`normalScale: 0.44`)!
   - **Ultra-Matte Dug Red-Clay Trench Walls (`clayWallMat`):** Set `roughness: 0.98`, `envMapIntensity: 0.14`, `normalScale: (0.42, 0.42)` and rich deep moist laterite tone (`#6a4432`) so close point lights NEVER create harsh bright yellow specular glare hotspots on the mud walls!
   - **Crisp Burlap Sandbag Weave (`sandbagMat`):** Increase `hessian_230` texture repeat (`2.5, 1.5`), `normalScale: (0.85, 0.85)`, `roughness: 0.94`, slightly cooler weathered damp khaki (`0x8f7e63`) so every sandbag shows tactile woven burlap grain up close!
2. **`worldBuilder.js` — Smooth Mountain Silhouettes, Unique Per-Instance Sandbags & Dark-to-Bright Act 4 Contrast:**
   - **Replace ALL 16 Low-Poly Pyramid `ConeGeometry` Mountains** with a **continuous smooth high-segment Northwest Vietnam Muong Thanh Mountain Ridge Ring** (`CylinderGeometry(128, 136, 32, 96, 8, true)` open-ended inverted/back-visible distant silhouette ring whose top rim vertices are displaced organically by 5 layered sine/cosine mountain harmonics `h(theta) = 14 + 9*sin(3t) + 5*cos(7t+1) + 3*sin(13t) + 1.8*cos(21t)` with soft vertical atmospheric mist vertex-color fade!) — ZERO sharp geometric triangles/pyramids on the horizon!!
   - **Per-Instance Sandbag Variation (`InstancedMesh.setColorAt`):** Give EVERY individual instanced sandbag subtle organic color/mud-stain variation (dirty red-clay bottom rows, damp olive-khaki middle rows, weathered dusty top rows) + slight organic random scale `(0.94..1.06)` and slight yaw/roll jitter so sandbag walls look 100% hand-stacked in battle instead of identical smooth loaves!
   - **Act 4 Hầm Ngầm Dark-to-Bright Bodycam Contrast (`cam04`):** Slightly darken the interior Hầm Ngầm brick bounce & move `bunkerLantern` slightly further inside/softer (`intensity = 10`, warm `0xff8f34`) while boosting the misty exterior dawn horizon & sunlight pouring onto the summit Victory Flag & distant ridges — creating that iconic *Bodycam* dark doorway silhouette framing a blazing bright misty morning!
   - **Act 1 Trench Soft Lighting Balance:** Move the Act 1 kerosene lamp gently further down the trench (`X = 15.8 m`, softer `intensity = 10`, wider radius) and soften `flareLight` direct wall specular bounce so Act 1 looks moody, filmic, and balanced!
   - **Draw-Call Optimization (`847 -> <= 260` Draws!):** Avoid setting `castShadow = true` on tiny decorative props or floor slabs, and reuse shared materials for primitives with identical role/scale buckets instead of cloning a brand-new `Material` instance for every single one of the 155 primitives! (Sharing a small cache of scale-bucketed materials drops WebGL program/uniform state switches dramatically and boosts FPS straight toward `55-60 FPS`!)
{COMMON_RULES}
Return exact summary of all Loop 3 photographic upgrades & draw-call reductions.""",
        ),
        (
            "fps-gameplay-programmer",
            "Gameplay Dev: Fix Embedded PointerLock Promise Error & Sync Sky/Lighting Polish",
            f"""Read `{DEMO}\\main.js` around `requestPointerLock` (near `enterFPSPlay` / `#btn-start-hilla1` / `#btn-start-hanoi`) and Act 4 lighting setup.
1. Wrap EVERY `canvas.requestPointerLock?.()` call safely so embedded preview webviews NEVER emit an unhandled `WrongDocumentError` promise rejection:
   ```js
   try {{
     const p = canvas.requestPointerLock?.();
     if (p && typeof p.catch === 'function') p.catch(() => {{}});
   }} catch (_e) {{}}
   ```
   Also allow clicking/dragging mouse OR keyboard movement cleanly if pointer lock is blocked by an embedded iframe, while full PointerLock works identically in normal Chrome tabs!
2. Ensure Act 4 Dawn (`jumpToAct(4)`) sets crisp dark-to-bright contrast (interior bunker EV `-1.9`, exterior dawn sun bright `2.4`, `hemiLight` `1.35`, bright misty dawn fog `0xb8cbd6`, `density: 0.013`) and Act 1 keeps smooth warm-cool balance without wall glare hotspots.
3. Verify `main.js` passes `node --check` cleanly with 0 errors.
{COMMON_RULES}
Return concise summary of fixes.""",
        ),
    ]

    fixes = await parallel(
        fix_jobs,
        lambda job: agent(job[2], schema={"type": "string"}, role=job[1], type_name=job[0]),
    )
    for fx in fixes:
        log("Loop 3 Fix:", fx)

    phase("Playable Loop 3.3 - Pre-Flight Syntax & 10-Gate QA Check")
    qa_v3 = await agent(
        f"""Run `node --check` on ALL `.js` files in `{DEMO}` (`0` syntax errors), verify all 41 DOM IDs & 21 PBR textures & ES exports, AND run `python {ROOT}\\qa\\automated-checks\\run_all_10_qa_gates.py` confirming `10/10 PASS` (`0 P0 | 0 P1 | 0 P2`)!""",
        schema={"type": "string"},
        role="QA Auditor: Loop 3 Pre-Flight Check",
        type_name="fps-qa-performance-auditor",
    )
    log("Loop 3 QA:", qa_v3)
    print(json.dumps({"loop2_eval": loop2_eval, "loop3_qa": qa_v3}, indent=2, ensure_ascii=False))
else:
    print(json.dumps({"loop2_eval": loop2_eval, "status": "ALREADY_PASSED"}, indent=2, ensure_ascii=False))
