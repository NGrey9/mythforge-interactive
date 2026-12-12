"""
Project: 54 — Automated Multi-Agent Development Loop: WAVE C.1 (Photogrammetry, Shaders, UE5.5 Scene Assembly, Dual-Theater Cycles v4, 10-Check QA & Kaggle CLI Batch Prep)
Prepares, audits, and self-corrects ALL Wave C art/shader/UE5-automation/CI/Kaggle artifacts until 10/10 QA PASS
before launching the real Kaggle GPU T4 x2 Path-Tracing batch render!
Strict $0.00 cost & 100% Commercial IP safety enforced.
"""
import json

ROOT = r"d:\projects\game"

COMMON_RULES = """
STRICT STUDIO & COST RULES (ZERO EXCEPTIONS):
1. 100% COMMERCIAL IP SAFETY: NEVER write the literal 4-digit trademark string '7' + '554' anywhere (not even in comments or disclaimers!) and NEVER use copyrighted 2011 character names.
2. $0.00 ZERO-COST RULE: NEVER recommend paid software (Adobe Photoshop, Autodesk Maya, Substance, ZBrush, Boom Library) or upgrading AWS Free Plan to Paid Plan.
3. All existing QA validators (`validate_project54_contracts.py` CHECK_1..7, `validate_wave_a_contracts.py` WA_0..5, `validate_wave_b_ue5_source.py` WB_1..6) MUST stay 100% PASS (0 P0/P1/P2)!
4. Double-check `bodycam-1954-raw-lens.hlsl` keeps `DistortionStrength` and `ChromaticAberrationScale` parameters intact and matches `MPC_BodycamOptics` parameters used by `P54BodycamCharacter.cpp`!
"""

phase("Wave C.1 - Studio Manager Init")
mgr_c = await agent(
    f"""Update `{ROOT}\\production\\loop-state.json` setting `wave_c.status = 'in_progress'` with explicit Wave C.1 deliverables and strict `$0.00` guardrails:
- `photoreal-tech-artist`: Upgraded `bodycam-1954-raw-lens.hlsl` (velocity vignette + heartbeat CA pulse + LUT + rain refraction), `megascans-import-manifest.json` + updated `free-megascans-manifest.md` (Hill A1 1954 + Hanoi 1946), upgraded UE5.5 `setup_bodycam_scene.py`, new `generate_hanoi_1946_photoreal.py` (Poly Haven CC0 2K Cycles + 2x 1080p Hanoi 1946 CQB renders), and verified `generate_hill_a1_photoreal.py`.
- `project54-cloud-producer`: `art-pipeline/kaggle-notebooks/kernel-metadata.json` (`nhannt910/mythforge-cloud-gpu-blender`, `enable_gpu: true`, `enable_internet: true`), updated `project54_kaggle_hill_a1_gpu.ipynb` running BOTH Hill A1 1954 (4 stills + 2 Bodycam MP4 videos) AND Hanoi 1946 CQB (2 stills) in 1 clean Dual-T4 GPU batch (~6-8 min total, auto-stops GPU on exit!), plus upgraded `.github/workflows/ci-project54.yml`.
- `fps-qa-performance-auditor`: Master 10-gate validator `qa/automated-checks/run_all_10_qa_gates.py` (CHECK_1..10) + `qa/audit-reports/M4-wave-c-prep-qa-audit.md`.
{COMMON_RULES}
Return concise confirmation.""",
    schema={"type": "string"},
    role="Studio Manager Init (Wave C.1)",
    type_name="project54-cloud-producer",
)
log("Manager C.1:", mgr_c)

phase("Wave C.2 - Parallel Art, Shader, UE5.5 Automation & Cloud DevOps Build")
wave_c_jobs = [
    (
        "photoreal-tech-artist",
        "Tech Artist: HLSL v2, Megascans, UE5.5 Python & Hanoi 1946 Cycles",
        f"""Read `{ROOT}\\art-pipeline\\shaders-and-vfx\\bodycam-1954-raw-lens.hlsl`, `{ROOT}\\ue5-project\\Project54\\Source\\Project54\\Character\\P54BodycamCharacter.cpp` (only the MPC_BodycamOptics parameter names section!), `{ROOT}\\art-pipeline\\free-megascans-manifest.md`, and `{ROOT}\\design\\levels\\hanoi-1946-blockout.json` (summary/cameras).
Deliver ALL 4 production art-pipeline upgrades:
1. Upgrade `{ROOT}\\art-pipeline\\shaders-and-vfx\\bodycam-1954-raw-lens.hlsl` to v2 (Reissad Bodycam UE5.5 parity):
   - Preserve ALL existing pins/inputs (`DistortionStrength`, `ChromaticAberrationScale`, `GrainIntensity`, `VignetteStrength`, `MudRainAmount`, `OverlayMode`, etc.) so CHECK_4/CHECK_5 stay 100% PASS!
   - Add **Velocity-Driven Dynamic Vignette**, **Camera Impact / Heartbeat Chromatic Pulse**, **1954 Documentary ACES/Filmic Color LUT Blend** (zero sepia/B&W — raw muted wet realism), and **Edge Raindrop / Condensation Refraction** while keeping GPU post-process cost `<= 0.96 ms` (verified in `art-pipeline/shaders-and-vfx/bodycam-postprocess-spec.md`).
2. Create `{ROOT}\\art-pipeline\\megascans-import-manifest.json` AND update `{ROOT}\\art-pipeline\\free-megascans-manifest.md` covering 100% FREE Quixel Megascans / Fab Free / Poly Haven CC0 2K/4K photogrammetry scans for **BOTH Hill A1 1954 AND Hanoi 1946 CQB** (`Colonial_Plaster_Brick_1946`, `Barricade_Timber_Furniture`, `Cobble_Wet`, `Colonial_Stone`, `Colonial_Tile`, `Clay_Mud`, `Sandbag_Wet`, `Wood_Timber`, `Brick_Masonry`) with strict VRAM ceiling (`<= 5.46 GB` Profile A / `<= 4.69 GB` Profile B, `r.Streaming.PoolSize=2200`).
3. Upgrade `{ROOT}\\art-pipeline\\ue5-scripts\\setup_bodycam_scene.py` for **UE5.5 1-Click Scene Assembly** supporting BOTH `--theater hill_a1` (default) AND `--theater hanoi_1946`: sets up Nanite static meshes, Software Lumen + HDRI SkyLight, VSM, Exponential Height Fog, Auto-Exposure Post-Process Volume, `MPC_BodycamOptics` Material Instance, Chaos Fracture collections, Niagara emitters (`niagara-chaos-specs.json`), MetaSounds/Steam Audio acoustic volumes, and EQS cover nodes. Verify `python -m py_compile` passes cleanly!
4. Create `{ROOT}\\art-pipeline\\blender-scripts\\generate_hanoi_1946_photoreal.py` (modeled cleanly on `generate_hill_a1_photoreal.py` v3 using verified Poly Haven CC0 2K scans `brick_wall_04`, `brown_planks_04`, `hessian_230`, `brown_mud_02` + `dikhololo_night_2k.exr` & `fouriesburg_mountain_cloudy_2k.exr`):
   - Reads `design/levels/hanoi-1946-blockout.json`, exports clean `exports/hanoi_1946_greybox.glb` & `.fbx`, then dresses the colonial street & 2-story shophouses with **real 3D beveled sandbag/timber street barricades, weathered colonial louvered shutters, jagged breached-brick rubble edges around `NH_Breach_1F_01`, burning ember glow, wet cobblestone puddle reflections, and our detailed 1st-person foreground Mosin-Nagant M44 / Sten viewmodel**!
   - Renders **2 photorealistic 1920x1080 16mm Bodycam frames** (`hanoi_cam01_street_barricade.png` & `hanoi_cam02_shutter_breach.png`, exact `142 cm AGL` using verified `lookdev_cameras` from `hanoi-1946-blockout.json`!).
   - Verify `python -m py_compile` passes cleanly on BOTH `generate_hill_a1_photoreal.py` and `generate_hanoi_1946_photoreal.py`!
{COMMON_RULES}
Return summary of files created/updated and py_compile exit codes.""",
    ),
    (
        "project54-cloud-producer",
        "Cloud Producer: Kaggle CLI Metadata, Dual-Theater Notebook & CI Upgrade",
        f"""Read `{ROOT}\\art-pipeline\\kaggle-notebooks\\project54_kaggle_hill_a1_gpu.ipynb` and `{ROOT}\\.github\\workflows\\ci-project54.yml`.
1. Create `{ROOT}\\art-pipeline\\kaggle-notebooks\\kernel-metadata.json` using the official Kaggle CLI schema so we can push & run batch GPU renders directly with `kaggle kernels push -p art-pipeline/kaggle-notebooks`:
   - `"id": "nhannt910/mythforge-cloud-gpu-blender"`
   - `"title": "mythforge-cloud-gpu-blender"`
   - `"code_file": "project54_kaggle_hill_a1_gpu.ipynb"`
   - `"language": "python"`
   - `"kernel_type": "notebook"`
   - `"is_private": true`
   - `"enable_gpu": true`
   - `"enable_tpu": false`
   - `"enable_internet": true`
   - `"dataset_sources": []`, `"competition_sources": []`, `"kernel_sources": []`, `"model_sources": []`
   - Note: Kaggle `enable_gpu: true` runs on NVIDIA T4 GPU automatically at `$0.00` and **auto-stops GPU the exact second the notebook finishes!**
2. Update `{ROOT}\\art-pipeline\\kaggle-notebooks\\project54_kaggle_hill_a1_gpu.ipynb` cleanly so a SINGLE automated Kaggle GPU batch run:
   - Cell 1: Prints `nvidia-smi` GPU telemetry.
   - Cell 2: Pulls `design/levels/blockout-coordinates.json`, `design/levels/hanoi-1946-blockout.json`, `art-pipeline/blender-scripts/generate_hill_a1_photoreal.py`, and `art-pipeline/blender-scripts/generate_hanoi_1946_photoreal.py` from `https://raw.githubusercontent.com/NGrey9/mythforge-interactive/main/...`.
   - Cell 3: Downloads/extracts portable Blender `4.2.3` LTS into `/kaggle/working/` (cached in `/tmp` cleanup).
   - Cell 4: Runs `generate_hill_a1_photoreal.py` (`--samples 64 --width 1920 --height 1080 --video-frames-act1 48 --video-frames-act4 40 --video-samples 20`) AND encodes `videos/act1_trench_bodycam.mp4` + `videos/act4_bunker_to_dawn_bodycam.mp4` via `ffmpeg` (`libx264`, `-crf 18`, `-pix_fmt yuv420p`)!
   - Cell 5: Runs `generate_hanoi_1946_photoreal.py` (`--samples 64 --width 1920 --height 1080`) reusing the already-downloaded `/kaggle/working/pbr_scans/` Poly Haven cache!
   - Cell 6: Generates a clean 2x3 contact sheet `renders/project54_dual_theater_contact_sheet.png` (all 6x 1080p renders!) AND copies ALL 6 PNGs + 2 MP4s + clean manifests directly into `/kaggle/working/` (AND packs `project54_dual_theater_photoreal_pack.zip`), while deleting extracted Blender binary `/kaggle/working/blender-4.2.3-linux-x64` & `/kaggle/working/pbr_scans` & `/kaggle/working/video_frames` at the end so Kaggle output stays lean (`< 120 MB`!) and fast to download via `kaggle kernels output`!
   - Verify `.ipynb` is 100% valid JSON!
3. Upgrade `{ROOT}\\.github\\workflows\\ci-project54.yml` (`$0.00` public Ubuntu runner) to build & test C++20 `src/gameplay` (`ctest` including `test_gameplay_core` + `test_true_fp_ik`), compile `src/ai/core/TacticalAIKernel.cpp` (`-Wall -Wextra -Werror`), run BOTH `simulate_hill_a1_1000_ticks.py` AND `simulate_dual_theater_2000_ticks.py`, run `qa/automated-checks/run_all_10_qa_gates.py`, and `py_compile` all Blender/UE5 Python scripts!
{COMMON_RULES}
Return summary of files created/updated.""",
    ),
]

spec_results = await parallel(
    wave_c_jobs,
    lambda job: agent(job[2], schema={"type": "string"}, role=job[1], type_name=job[0]),
)
for res in spec_results:
    log("Wave C.1 Specialist:", res)

AUDIT_SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["PASS", "REJECT"]},
        "score_or_p0": {"type": "number"},
        "summary": {"type": "string"},
        "remediation_tasks": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "owner_agent": {"type": "string"},
                    "file_path": {"type": "string"},
                    "issue": {"type": "string"},
                },
                "required": ["owner_agent", "file_path", "issue"],
            },
        },
    },
    "required": ["verdict", "score_or_p0", "summary", "remediation_tasks"],
}

qa_auditor = agent(
    f"""You are fps-qa-performance-auditor for Project: 54 Wave C.1.
1. Create AND EXECUTE `{ROOT}\\qa\\automated-checks\\run_all_10_qa_gates.py` unifying ALL 10 QA Gates:
   - CHECK_1..CHECK_7: Invokes `validate_project54_contracts.py` (Exit 0)
   - CHECK_8: Invokes `validate_wave_b_ue5_source.py` (Exit 0)
   - CHECK_9: Invokes `validate_wave_a_contracts.py` (Exit 0)
   - CHECK_10: Validates Wave C.1 artifacts:
     * `art-pipeline/shaders-and-vfx/bodycam-1954-raw-lens.hlsl` has `DistortionStrength`, `ChromaticAberrationScale`, velocity vignette, heartbeat/impact pulse, LUT blend, rain refraction, GPU cost <= 1.0 ms in spec.
     * `art-pipeline/megascans-import-manifest.json` valid JSON covering both Hill A1 and Hanoi 1946 material tags with $0 license tags only.
     * `py_compile` Exit 0 on `generate_hill_a1_greybox.py`, `generate_hill_a1_photoreal.py`, `generate_hanoi_1946_photoreal.py`, and `setup_bodycam_scene.py`.
     * `art-pipeline/kaggle-notebooks/kernel-metadata.json` & `project54_kaggle_hill_a1_gpu.ipynb` valid JSON (`enable_gpu: true`, `enable_internet: true`, `nhannt910/mythforge-cloud-gpu-blender`, cleanup of `/kaggle/working/blender-*` before output).
     * `.github/workflows/ci-project54.yml` valid YAML referencing `run_all_10_qa_gates.py` and `simulate_dual_theater_2000_ticks.py`.
     * Global IP & `$0.00` scan across all new Wave C files (0 hits!).
2. Run `python {ROOT}\\qa\\automated-checks\\run_all_10_qa_gates.py` and write `{ROOT}\\qa\\audit-reports\\M4-wave-c-prep-qa-audit.md`.
Return `score_or_p0` = total P0+P1 count (must be 0 to PASS).""",
    schema=AUDIT_SCHEMA,
    role="QA Auditor (10-Gate Master Validator)",
    type_name="fps-qa-performance-auditor",
)

final_qa = None
for attempt in range(1, 3):
    phase(f"Wave C.3 - 10-Check Unified QA Gate (Iteration {attempt})")
    final_qa = await qa_auditor(
        f"Run Wave C.1 Iteration {attempt}: build/run `run_all_10_qa_gates.py` across all 10 QA checks and report exact P0/P1 counts.",
        AUDIT_SCHEMA,
    )
    log(f"Wave C.1 Iter {attempt} QA:", final_qa["verdict"], "P0+P1=", final_qa["score_or_p0"], "|", final_qa["summary"])
    if final_qa["verdict"] == "PASS":
        break

    by_owner = {}
    for task in final_qa.get("remediation_tasks", []):
        owner = task["owner_agent"]
        if owner in ("photoreal-tech-artist", "project54-cloud-producer"):
            by_owner.setdefault(owner, []).append(task)
    if not by_owner:
        break

    phase(f"Wave C.4 - Autonomous Self-Correction (Iteration {attempt})")
    fixes = await parallel(
        list(by_owner.items()),
        lambda item: agent(
            f"""Fix ALL of these Wave C.1 QA findings right now:
{json.dumps(item[1], indent=2, ensure_ascii=False)}
{COMMON_RULES}
Return summary of fixes.""",
            schema={"type": "string"},
            role=f"Fix ({item[0]})",
            type_name=item[0],
        ),
    )
    for fx in fixes:
        log("Wave C.1 Fix:", fx)

del qa_auditor
print(json.dumps({"wave_c_prep_qa": final_qa}, indent=2, ensure_ascii=False))
