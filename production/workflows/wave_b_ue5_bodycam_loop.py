"""
Project: 54 — Automated Multi-Agent Development Loop: WAVE B (Full UE5.5 Bodycam C++, True-FP IK, Physics Control, Chaos, Niagara, AI & MetaSounds)
Orchestrates Studio Manager + 4 Engineering Specialists + Dual Independent Gatekeepers (QA Auditor & Realism Evaluator)
with REAL MSVC C++20 compilation, >= 3,000 unit-test assertions, 2,000-tick dual-theater AI simulation, and automatic remediation.
Strict $0.00 cost & 100% Commercial IP safety enforced on every iteration.
"""
import json

ROOT = r"d:\projects\game"

COMMON_RULES = """
STRICT ENGINEERING & STUDIO RULES (ZERO EXCEPTIONS):
1. 100% COMMERCIAL IP SAFETY: NEVER write the literal 4-digit trademark string '7' + '554' anywhere (not even in comments or disclaimers!) and NEVER use copyrighted 2011 character names.
2. $0.00 ZERO-COST RULE: NEVER recommend paid tools or AWS Paid Plan upgrades.
3. REAL PRODUCTION UE5.5 CODE: Every UE5.5 class under `ue5-project/Project54/Source/Project54/` MUST have BOTH `.h` and `.cpp`, valid `#include` order (`.generated.h` last in headers), `PROJECT54_API` export macro, zero empty TODO stubs, and exact module names declared in `Project54.Build.cs`.
4. DO NOT BREAK EXISTING CONTRACTS: `validate_project54_contracts.py` (CHECK_1..7) and `validate_wave_a_contracts.py` (WA_0..WA_5) MUST remain 100% PASS (0 P0/P1/P2).
5. Preserve clean pure-C++20 builds in `src/gameplay/` and `src/ai/` compiling with ZERO warnings under `MSVC /std:c++20 /W4 /WX /permissive-` and `GCC/Clang -std=c++20 -Wall -Wextra -Werror`.
"""

phase("Wave B.1 - Studio Manager Contract Sync")
mgr_b = await agent(
    f"""Read `{ROOT}\\production\\loop-state.json` and update it to set `wave_b.status = 'in_progress'` with explicit Wave B ownership contracts:
- `fps-gameplay-programmer`: `Project54.uproject`, `Project54.Build.cs`, `Config/DefaultEngine.ini` (UE5.5 Nanite/Lumen/VSM/TSR/FSR3), `Source/Project54/Core/` (pure-C++20 kernels + `P54GraphicsSettings.h/.cpp`), `Source/Project54/Character/P54BodycamCharacter.h/.cpp`, `Source/Project54/Weapons/` (`P54WeaponDataAsset`, `P54WeaponActor`, `P54BallisticProjectile` .h/.cpp).
- `ue5-animation-physics-architect`: `src/gameplay/core/TrueFirstPersonIK.h/.cpp` + `src/gameplay/tests/test_true_fp_ik.cpp` (registered in `src/gameplay/CMakeLists.txt`), `Source/Project54/Animation/P54BodycamAnimInstance.h/.cpp`, `Source/Project54/Physics/P54PhysicsControlBridge.h/.cpp`, `Source/Project54/Physics/P54DestructionAndVFXManager.h/.cpp`, `art-pipeline/vfx/niagara-chaos-specs.json`.
- `tactical-ai-programmer`: `Source/Project54/AI/` (`TacticalAIKernel.h/.cpp`, `P54TacticalAICharacter.h/.cpp`, `P54SquadCoordinatorSubsystem.h/.cpp`, `P54EQSCoverGenerator.h/.cpp`) + `src/ai/tests/simulate_dual_theater_2000_ticks.py`.
- `spatial-audio-ux-director`: `design/audio-ui/metasounds-chestmic-spec.md`, updated `design/audio-ui/callout-localization-vi-fr.json` (+24 Hanoi 1946 & AA 37mm LOC_IDs keeping all 69 Hill A1 IDs intact!), and `Source/Project54/Audio/P54AudioSubsystem.h/.cpp`.
{COMMON_RULES}
Return concise confirmation.""",
    schema={"type": "string"},
    role="Studio Manager Init (Wave B)",
    type_name="project54-cloud-producer",
)
log("Manager Wave B:", mgr_b)

phase("Wave B.2 - Parallel UE5.5 Bodycam Engineering (4 Disjoint Codebases)")
wave_b_jobs = [
    (
        "fps-gameplay-programmer",
        "Gameplay Dev: UE5.5 Character, Weapons, Ballistics & Graphics",
        f"""Inspect `{ROOT}\\ue5-project\\Project54\\Project54.uproject`, `Source\\Project54\\Project54.Build.cs`, `Config\\DefaultEngine.ini`, and your existing headers in `{ROOT}\\src\\gameplay\\ue5\\`.
Deliver full production UE5.5 C++ implementations inside `{ROOT}\\ue5-project\\Project54\\`:
1. Update `Project54.uproject` (EngineAssociation `"5.5"`, enabling `EnhancedInput`, `ControlRig`, `PhysicsControl`, `Niagara`, `StateTree`, `GameplayStateTree`, `Metasound`, `SteamAudio` optional-safe, `FSR3` optional-safe note) and `Source\\Project54\\Project54.Build.cs` declaring ALL modules needed across Character, Animation, Physics, AI, and Audio (`Core`, `CoreUObject`, `Engine`, `InputCore`, `EnhancedInput`, `PhysicsCore`, `Chaos`, `GeometryCollectionEngine`, `Niagara`, `ControlRig`, `PhysicsControl`, `AIModule`, `NavigationSystem`, `GameplayTasks`, `StateTreeModule`, `AudioMixer`, `MetasoundEngine`, `Json`, `JsonUtilities`).
2. Update `Config\\DefaultEngine.ini` & `Config\\DefaultScalability.ini` cleanly for UE5.5 Reissad-Bodycam stack: Nanite, Software Lumen default (`r.Lumen.HardwareRayTracing=0` toggleable for RTX), Virtual Shadow Maps (`r.Shadow.Virtual.Enable=1`), TSR default + FSR3/DLSS scaler hooks, Sluggish Auto-Exposure Histogram, ACES Filmic, while STRICTLY KEEPING `r.Streaming.PoolSize=2200` (all 3 scalability tiers = 2200 so CHECK_5 stays 100% PASS!).
3. Copy/sync the 6 pure-C++20 headers & `.cpp` files from `src\\gameplay\\core\\` into `ue5-project\\Project54\\Source\\Project54\\Core\\` (wrapping UE macros cleanly so they compile both standalone C++20 and inside UE5.5!).
4. Implement COMPLETE `.h` + `.cpp` pairs inside `ue5-project\\Project54\\Source\\Project54\\`:
   - `Character\\P54BodycamCharacter.h` & `.cpp`: True First-Person Full-Body mesh (`SetOwnerNoSee(false)`, head-only shadow separation), `USpringArmComponent` attached to `spine_03` (`BodycamHarnessSocket`, `142cm` stand / `105cm` crouch / `38cm` **Prone Crawl with full 360-degree movement speed**), `CameraLagSpeed=16`, `CameraRotationLagSpeed=14` scaled by `CameraStabilityScale`, Leaning `Q/E`, Blind-Fire, Free-Aim Deadzone (`FreeAimController`), 2nd-Order Spring Recoil (`SpringRecoilSolver`), Hold-R Diegetic Mag-Check, Hold-H Tourniquet Bandage, and all 5 P0 Motion Sickness comfort settings wired to Material Parameter Collection (`MPC_Bodycam1954`) + Audio!
   - `Weapons\\P54WeaponDataAsset.h` & `.cpp`, `Weapons\\P54WeaponActor.h` & `.cpp`, `Weapons\\P54BallisticProjectile.h` & `.cpp`: Data-driven loader for `weapons-full-campaign-1946-1954.json` + `weapons-1954-hill-a1.json`, physical substepped ballistics & wall penetration (`penetration-matrix.json`), pooled decal spawner hook, bolt-cycle & shell-eject hooks, and `WPN_BomBaCang` / `WPN_BangaloreTorpedo` / `WPN_AA37mm_M1939` support.
   - `Core\\P54GraphicsSettings.h` & `.cpp`: Runtime UE5.5 console-variable manager switching Profile A (60 FPS Lumen+VSM, 5.46 GB VRAM) vs Profile B (60 FPS TSR/FSR3, 4.69 GB VRAM), Hardware/Software Lumen toggle, and TSR/FSR3/DLSS upscaler selection.
5. Verify `src\\gameplay\\` STILL builds & passes all unit tests cleanly using CMake + MSVC!
{COMMON_RULES}
Return list of files created/updated and MSVC compile verification output.""",
    ),
    (
        "ue5-animation-physics-architect",
        "Anim/Physics Architect: True-FP IK, Physics Control, Chaos & Niagara",
        f"""Read `{ROOT}\\.agents\\plugins\\project54-bodycam-studio\\skills\\bodycam-ue55-true-fp-ik-chaos-niagara\\SKILL.md` and `{ROOT}\\src\\gameplay\\CMakeLists.txt` first.
Build the exact Reissad Studio Bodycam True-FP IK, Physics Control, Chaos Destruction & Niagara VFX layer:
1. Pure-C++20 deterministic kernel `{ROOT}\\src\\gameplay\\core\\TrueFirstPersonIK.h` & `.cpp` (AND mirror into `{ROOT}\\ue5-project\\Project54\\Source\\Project54\\Core\\TrueFirstPersonIK.h` & `.cpp`):
   - Analytical 2-bone arm IK solver (`SolveTwoBoneIK`) locking `hand_l` to `GripSocket_L` and `hand_r` to `GripSocket_R` with pole-vector elbow constraints (zero NaN, zero hyperextension).
   - 3-bone spine twist distribution (`spine_01=20%`, `spine_02=35%`, `spine_03=45%`) driven by Free-Aim yaw/pitch + Leaning (`Q/E ±20°`) + Prone Crawl (`38 cm` height, full 360° crawl pitch/roll).
   - Dual-harmonic procedural locomotion gait, breathing sway, and damped landing compression dip (`-12 cm`), all scaled cleanly by `CameraStabilityScale [0.15..1.0]`.
   - Physics Control angular recoil torque impulse solver (`ComputeSpineRecoilImpulse`) & lethal ballistic momentum transfer solver (`ComputeRagdollImpactImpulse`)!
2. Add `TrueFirstPersonIK.cpp` into `{ROOT}\\src\\gameplay\\CMakeLists.txt` AND write comprehensive unit tests `{ROOT}\\src\\gameplay\\tests\\test_true_fp_ik.cpp` (registering a CTest target `test_true_fp_ik` in `CMakeLists.txt`) with **`>= 1,200` deterministic assertions** covering 2-bone IK accuracy (`< 1e-3` tolerance), edge/singularity reach clamping, 3-bone spine twist conservation, prone 360° crawl, landing dip convergence at 120 FPS & 20 FPS, `CameraStabilityScale` comfort attenuation, and ragdoll momentum bounds!
3. Build & run BOTH `test_gameplay_core` and `test_true_fp_ik` with CMake + MSVC (`/std:c++20 /W4 /WX`) to confirm 0 warnings and 100% PASS!
4. Implement COMPLETE UE5.5 `.h` + `.cpp` classes inside `{ROOT}\\ue5-project\\Project54\\Source\\Project54\\`:
   - `Animation\\P54BodycamAnimInstance.h` & `.cpp`: Exposes IK targets, spine twist rotators, prone crawl blends, lean roll, and mag-check pose alphas directly to UE5.5 Control Rig (`FBIK` + `AimConstraint`).
   - `Physics\\P54PhysicsControlBridge.h` & `.cpp`: Drives UE5.5 `UPhysicsControlComponent` angular spring strengths on `spine_03`/`clavicle_r` during gunfire recoil and triggers instant Chaos Ragdoll with exact ballistic hit impulse on lethal hits.
   - `Physics\\P54DestructionAndVFXManager.h` & `.cpp`: Manages Chaos Geometry Collection fracture triggers (`Wood_Timber`, `Sandbag_Wet`, `Colonial_Plaster_Brick_1946` 14cm Hanoi wall-breach, `Brick_Masonry`), `MaxActiveDecals=96` ring-buffered impact decal pooling, and pooled Niagara VFX triggers (`NS_P54_MuzzleCordite`, `NS_P54_BrassCasing`, `NS_P54_MonsoonRain`, `NS_P54_MudSplash`, `NS_P54_BrickSpall`, `NS_P54_960kgDetonation`).
5. Create `{ROOT}\\art-pipeline\\vfx\\niagara-chaos-specs.json` defining exact GPU particle budgets, Chaos fracture strain thresholds, decal pool sizes, and frame-time budgets (`<= 1.1 ms` VFX ceiling within our `16.6 ms` 60 FPS target).
{COMMON_RULES}
Return files created, MSVC compile status, and exact assertion count from `test_true_fp_ik`.""",
    ),
    (
        "tactical-ai-programmer",
        "AI Programmer: UE5.5 AI Classes & Dual-Theater 2,000-Tick Sim",
        f"""Read `{ROOT}\\src\\ai\\ue5\\HillA1StateTreeAdapters.h` and `{ROOT}\\design\\levels\\hanoi-1946-blockout.json`.
1. Sync `TacticalAIKernel.h` & `.cpp` cleanly into `{ROOT}\\ue5-project\\Project54\\Source\\Project54\\AI\\` (preserving `src\\ai\\core\\TacticalAIKernel.*` compiling with `MSVC /W4 /WX` zero warnings).
2. Implement COMPLETE UE5.5 `.h` + `.cpp` AI classes inside `{ROOT}\\ue5-project\\Project54\\Source\\Project54\\AI\\`:
   - `P54TacticalAICharacter.h` & `.cpp` (humanized non-aimbot perception cone, reaction delay `280-450 ms`, suppression crouch/flinch, friendly line-of-fire awareness, Chaos ragdoll handoff on lethal hit).
   - `P54SquadCoordinatorSubsystem.h` & `.cpp` (Fire-and-Maneuver flank coordinator, cover slot reservation locking zero duplicate slots, grenade/Bom-ba-cang evasion scatter, AND dynamic **Hanoi 1946 Wall-Breach (`NH_Breach_*`) NavMesh flanking** when a 14cm brick partition is breached!).
   - `P54EQSCoverGenerator.h` & `.cpp` (loads grounded EQS `cover_nodes` from both `blockout-coordinates.json` and `hanoi-1946-blockout.json`, scores flank angle, exposure, distance, and suppression safety).
3. Create AND EXECUTE `{ROOT}\\src\\ai\\tests\\simulate_dual_theater_2000_ticks.py` running:
   - **Theater 1 (1,000 ticks):** Hill A1 1954 (`blockout-coordinates.json` — 36 cover nodes, trench flanking, grenade evasion, friendly line-of-fire).
   - **Theater 2 (1,000 ticks):** Hanoi 1946 CQB (`hanoi-1946-blockout.json` — 24 cover nodes, dynamic `NH_Breach_1F_01` & `NH_Breach_2F_01` wall breach unlock mid-combat, armored-car suppression & *Bom ba càng* flank ambush!).
   Verify BOTH `simulate_hill_a1_1000_ticks.py` AND `simulate_dual_theater_2000_ticks.py` exit `0` with `0` deadlocks, `0` duplicate cover reservations, `100%` explosive evasion, `0` wallhacks, and `0` friendly-fire doorway violations!
{COMMON_RULES}
Return files created and exact 2,000-tick simulation telemetry.""",
    ),
    (
        "spatial-audio-ux-director",
        "Audio/UX Director: MetaSounds Chest-Mic, Callouts Sync & UE5.5 Audio",
        f"""Read `{ROOT}\\design\\audio-ui\\callout-localization-vi-fr.json` (lines 1-60) and `{ROOT}\\design\\narrative\\four-protagonists-1946-1954.md` (the 24 new callouts `LOC_VI_HN46_01..12`, `LOC_FR_HN46_01..06`, `LOC_VI_AA54_01..06`).
1. Author `{ROOT}\\design\\audio-ui\\metasounds-chestmic-spec.md` detailing the Reissad-Bodycam UE5.5 **MetaSounds + Steam Audio** acoustic pipeline:
   - 5-layer historical gunshot MetaSound patch (`Transient Crack`, `Mechanical Bolt/Action`, `Sub-Bass Chest Thump`, `Tail Early/Late Convolution Reverb`, `Supersonic Whiz`).
   - **Chest-Mic Dynamic Saturation / Soft-Clipper DSP** (`-3.0 dBFS` ceiling, `tanh` harmonic saturation triggered above `135 dB SPL` within `2.5 m`) — giving authentic raw body-mounted mic grit without harsh digital clipping.
   - Room-volume Steam Audio acoustic occlusion profiles comparing **Hanoi 1946 narrow Colonial Brick shophouses (`RT60 = 0.65s`, high flutter echo)** vs **Hill A1 1954 wet red-clay trenches (`RT60 = 0.28s`, heavy mud absorption)** vs **Hầm Ngầm bunker (`RT60 = 1.15s`, resonant masonry)**.
   - Mandatory **Tinnitus-Safe Accessibility Filter** replacing `4.2 kHz` blast ringing with safe `180 Hz` low-pass muffled underwater pressure.
2. Update `{ROOT}\\design\\audio-ui\\callout-localization-vi-fr.json`:
   - **PRESERVE ALL 69 EXISTING HILL A1 LOC_IDs VERBATIM** (so `validate_project54_contracts.py` CHECK_4 stays 69/69 PASS!).
   - Append the **24 new Hanoi 1946 & 37mm AA callouts** (`LOC_VI_HN46_01..12`, `LOC_FR_HN46_01..06`, `LOC_VI_AA54_01..06`, total = 93 entries) with authentic Vietnamese, French, English translations, speaker tags, and MetaSound/FMOD event paths.
   - Also keep `design/audio-ui/sfx-manifest.json` 100% compliant with CHECK_4 (and add events for `WPN_StenMkII`, `WPN_FM2429_LMG`, `WPN_M1Carbine`, `WPN_RubyPistol`, `WPN_BomBaCang`, `WPN_BangaloreTorpedo`, `WPN_AA37mm_M1939`, `WPN_MosinM9130_PU`).
3. Implement COMPLETE UE5.5 `.h` + `.cpp` audio subsystem inside `{ROOT}\\ue5-project\\Project54\\Source\\Project54\\Audio\\`:
   - `P54AudioSubsystem.h` & `.cpp`: `UGameInstanceSubsystem` routing MetaSounds/FMOD + Steam Audio occlusion, Chest-Mic SPL saturation parameter updates, Blast Tinnitus & `bTinnitusSafeFilter` accessibility toggle, and Zero-HUD directional subtitle dispatch from `callout-localization-vi-fr.json`.
{COMMON_RULES}
Return summary of files created/updated and verified LOC_ID count.""",
    ),
]

spec_results = await parallel(
    wave_b_jobs,
    lambda job: agent(job[2], schema={"type": "string"}, role=job[1], type_name=job[0]),
)
for res in spec_results:
    log("Wave B Specialist:", res)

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
    f"""You are fps-qa-performance-auditor for Project: 54 Wave B.
Run ALL real executable verifications via `run_command`:
1. Configure & build `{ROOT}\\src\\gameplay` with CMake + MSVC (`/std:c++20 /W4 /WX`) and run `ctest --output-on-failure` (verify `test_gameplay_core` + `test_true_fp_ik` total >= 3,000 assertions, 0 warnings!).
2. Compile `{ROOT}\\src\\ai\\core\\TacticalAIKernel.cpp` with `MSVC /std:c++20 /W4 /WX` (0 warnings!).
3. Run `python {ROOT}\\src\\ai\\tests\\simulate_hill_a1_1000_ticks.py` AND `python {ROOT}\\src\\ai\\tests\\simulate_dual_theater_2000_ticks.py` (both Exit 0!).
4. Run `python {ROOT}\\qa\\automated-checks\\validate_project54_contracts.py` AND `python {ROOT}\\qa\\automated-checks\\validate_wave_a_contracts.py` (both Exit 0!).
5. Write and run a Python structural check verifying EVERY `.h` file under `{ROOT}\\ue5-project\\Project54\\Source\\Project54\\` (excluding pure interface/type headers) has a matching `.cpp` file, valid `#include "...generated.h"` last order for every `UCLASS`/`USTRUCT`/`UENUM`, `PROJECT54_API` macros, zero stub `TODO`/`NotImplemented`, and every referenced UE module exists in `Project54.Build.cs`, plus zero IP/paid-tool violations.
Write `{ROOT}\\qa\\audit-reports\\M3-wave-b-qa-audit.md`. Return `score_or_p0` = total P0+P1 count (must be 0 to PASS).""",
    schema=AUDIT_SCHEMA,
    role="QA Auditor (Wave B)",
    type_name="fps-qa-performance-auditor",
)

realism_eval = agent(
    f"""You are bodycam-realism-evaluator for Project: 54 Wave B.
Inspect all Wave B UE5.5 C++ modules (`Source/Project54/{{Core,Character,Weapons,Animation,Physics,AI,Audio}}`), `TrueFirstPersonIK.*`, `niagara-chaos-specs.json`, `metasounds-chestmic-spec.md`, `DefaultEngine.ini`, and `simulate_dual_theater_2000_ticks.py`.
Audit harshly against Reissad Studio's Bodycam UE5.5 architecture:
- Axis 1 (25 pts): True-FP Full-Body socket (`spine_03`), Control Rig FBIK, Physics Control recoil/ragdoll, Prone 360° crawl, Chaos fracture, Niagara cordite/casing/rain/960kg, MetaSounds Chest-Mic `-3 dBFS` soft-clipper, UE5.5 Nanite/Lumen/VSM/TSR/FSR3.
- Axis 2 (25 pts): Real production `.h`+`.cpp` completeness (no hollow stubs!), Decal pooling (`96`), Auto-Exposure/MPC comfort wiring, visual/audio material responsiveness.
- Axis 3 (20 pts): 1946 Hanoi CQB + 1954 Hill A1 authenticity, 93 VI/FR callouts, Bom ba cang/Bangalore/37mm AA & Mosin M44 physics accuracy, 0 IP issues.
- Axis 4 (15 pts): Dual-theater AI tactical realism (wall-breach flanking, suppression, grenade evasion, zero wallhacks, non-linear combat).
- Axis 5 (15 pts): Real C++20 compilation (`0` warnings), `>= 3,000` passing assertions, 2,000-tick AI pass, strict `$0.00` compliance.
Write `{ROOT}\\qa\\audit-reports\\LOOP-B-realism-eval.md`. Return `verdict='PASS'` ONLY if `score_or_p0 >= 90` AND every axis `>= 80%`.""",
    schema=AUDIT_SCHEMA,
    role="Bodycam Realism Evaluator (Wave B)",
    type_name="bodycam-realism-evaluator",
)

final_qa = None
final_eval = None
valid_owners = {
    "fps-gameplay-programmer",
    "ue5-animation-physics-architect",
    "tactical-ai-programmer",
    "spatial-audio-ux-director",
}

for attempt in range(1, 3):
    phase(f"Wave B.3 - Dual Independent Build, Simulation & Realism Audit (Iteration {attempt})")
    final_qa, final_eval = await parallel(
        [
            (qa_auditor, f"Run Wave B Iteration {attempt} full MSVC C++20 build, ctest, dual-theater 2000-tick AI sim, UE5.5 source integrity check, and contract validators."),
            (realism_eval, f"Run Wave B Iteration {attempt} full Bodycam UE5.5 Realism & Architecture evaluation and write `qa/audit-reports/LOOP-B-realism-eval.md`."),
        ],
        lambda pair: pair[0](pair[1], AUDIT_SCHEMA),
    )
    log(f"Wave B Iter {attempt} QA:", final_qa["verdict"], "P0+P1=", final_qa["score_or_p0"], "|", final_qa["summary"])
    log(f"Wave B Iter {attempt} Realism:", final_eval["verdict"], "Score=", final_eval["score_or_p0"], "|", final_eval["summary"])

    if final_qa["verdict"] == "PASS" and final_eval["verdict"] == "PASS":
        log("WAVE B DUAL GATE PASSED!")
        break

    by_owner = {}
    for task in (final_qa.get("remediation_tasks", []) + final_eval.get("remediation_tasks", [])):
        owner = task["owner_agent"]
        if owner in valid_owners:
            by_owner.setdefault(owner, []).append(task)

    if not by_owner:
        break

    phase(f"Wave B.4 - Autonomous Self-Correction (Iteration {attempt})")
    fix_results = await parallel(
        list(by_owner.items()),
        lambda item: agent(
            f"""Autonomous Remediation Loop (Wave B, Attempt {attempt}).
Fix ALL of these gatekeeper findings cleanly right now:
{json.dumps(item[1], indent=2, ensure_ascii=False)}
{COMMON_RULES}
Return exact summary of fixes verified.""",
            schema={"type": "string"},
            role=f"Fix ({item[0]})",
            type_name=item[0],
        ),
    )
    for fr in fix_results:
        log("Wave B Fix applied:", fr)

del qa_auditor
del realism_eval

phase("Wave B.5 - Studio Manager Gate Closure")
mgr_close = await agent(
    f"""Update `{ROOT}\\production\\loop-state.json` recording Wave B completion:
- QA Verdict: {final_qa['verdict']} (P0+P1={final_qa['score_or_p0']})
- Realism Evaluator Verdict: {final_eval['verdict']} (Score={final_eval['score_or_p0']}/100)
- Mark Wave B status='done' if both PASS else 'needs_attention', and set Wave C='ready'.
Return concise JSON status string.""",
    schema={"type": "string"},
    role="Studio Manager Closeout (Wave B)",
    type_name="project54-cloud-producer",
)
log("Wave B Closed:", mgr_close)
print(json.dumps({"qa": final_qa, "realism": final_eval}, indent=2, ensure_ascii=False))
