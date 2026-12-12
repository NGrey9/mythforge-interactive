"""
Project: 54 — Automated Multi-Agent Development Loop: WAVE A (Campaign, History, Full Arsenal & Hanoi 1946 CQB)
Orchestrates Studio Manager + 4 Design Specialists + Dual Independent Gatekeepers (QA Auditor & Realism Evaluator)
with automatic self-correcting remediation loop until DUAL PASS (0 P0/P1 AND Realism Score >= 90/100).
Strict $0.00 cost & 100% Commercial IP safety enforced on every iteration.
"""
import json

ROOT = r"d:\projects\game"

COMMON_RULES = """
STRICT STUDIO RULES (ZERO EXCEPTIONS):
1. 100% COMMERCIAL IP SAFETY: NEVER write the literal trademark string '7' + '554' (not even in negative disclaimers!) and NEVER use copyrighted 2011 character names. Project: 54 uses 100% original characters and public historical heritage (First Indochina War 1946-1954).
2. $0.00 ZERO-COST RULE: NEVER recommend paid tools (e.g. Adobe Photoshop, Autodesk Maya, Substance, ZBrush, Boom Library) or upgrading AWS Free Plan to Paid Plan.
3. Preserve all existing validated Hill A1 contracts (design/gunplay/data/weapons-1954-hill-a1.json, design/levels/blockout-coordinates.json, design/audio-ui/callout-localization-vi-fr.json) intact — do NOT break CHECK_1..CHECK_7!
4. Write clear, production-grade files directly into your owned directory in d:\\projects\\game.
"""

phase("Wave A.1 - Studio Manager Contract Init")
mgr_init = await agent(
    f"""You are the Studio Manager (project54-cloud-producer).
Create or overwrite `{ROOT}\\production\\loop-state.json` initializing our 4-Wave Autonomous Loop tracker (Wave A, Wave B, Wave C, Wave D) with status='in_progress' for Wave A, $0.00 cloud budget verified, and explicit Wave A deliverables:
- design/vision/02-full-campaign-12-chapters.md (fps-game-director)
- design/narrative/four-protagonists-1946-1954.md (historical-narrative-director)
- design/gunplay/data/weapons-full-campaign-1946-1954.json + updated penetration-matrix.json (gunplay-ballistics-designer)
- design/levels/02-hanoi-1946-cqb-layout.md + design/levels/hanoi-1946-blockout.json (battlefield-level-designer)
{COMMON_RULES}
Return a short confirmation string.""",
    schema={"type": "string"},
    role="Studio Manager Init (Wave A)",
    type_name="project54-cloud-producer",
)
log("Manager Init:", mgr_init)

phase("Wave A.2 - Parallel Specialist Production (4 Disjoint Domains)")
wave_a_jobs = [
    (
        "fps-game-director",
        "Game Director: 12-Chapter Master Campaign",
        f"""Read `{ROOT}\\design\\vision\\01-master-gdd.md` briefly to align tone and metrics.
Write `{ROOT}\\design\\vision\\02-full-campaign-12-chapters.md` defining the COMPLETE 4-Theater, 12-Chapter Historical Campaign Architecture for **Project: 54** (1946-1954 First Indochina War in Bodycam UE5.5 tactical photorealism):
- Theater I (12/1946-02/1947, Hanoi): Ch1 Capital Barricades & Colonial HQ Defense (Bom ba cang vs French armor), Ch2 60 Days House-to-House Wall-Breaching (Duc tuong thong nha).
- Theater II (1947-1950, Border Highlands): Ch3 Highway 4 Misty Ambush, Ch4 Dong Khe Frontier Outpost Night Assault (Bangalore torpedoes).
- Theater III (11/1953-03/1954, Dien Bien Phu Opening): Ch5 Muong Thanh Paratroop Drop Counter-Recon, Ch6 Hauling Artillery by Hand (Keo phao) & Him Lam Assault, Ch7 Doc Lap Ridge Breach, Ch8 Scorched Sky 37mm Anti-Aircraft Battery (Bodycam chest-cam AA gunnery).
- Theater IV (04-05/1954, Encirclement & Final Victory): Ch9 Nam Rom River Encirclement Trenches (Vay lan dao hao), Ch10 Eastern Hills C1/E1 Fire Support, Ch11 Hill A1 (Eliane 2) 960kg TNT Detonation [YEAR-1 HERO VERTICAL SLICE], Ch12 Muong Thanh Command Bunker Dawn Victory (07/05/1954).
- Include a crisp comparison matrix showing how EVERY classic 2011 linear shooter flaw (invisible walls, immobile prone, aimbot AI, arcade health regen, flat lighting) is solved by Reissad-style UE5.5 Bodycam engineering (True-FP Full-Body IK, Prone Crawl, Chaos wall-breaching, StateTree/EQS flanking, Zero-HUD Diegetic survival + 5 Motion Sickness comfort toggles).
- Clarify exact Year-1 Vertical Slice scope boundary (Ch11 Hill A1 Hero Slice + Ch1 Hanoi 1946 CQB Proof-of-Concept Theater) vs Expansion Roadmap.
{COMMON_RULES}
Return summary of file written.""",
    ),
    (
        "historical-narrative-director",
        "Narrative Director: 4 Original Protagonists & 1946-1954 Arc",
        f"""Read `{ROOT}\\design\\narrative\\squad-roster-original.md` to ensure full continuity with our existing Hill A1 squad (Tran Minh Khai, Pham Dinh Tung, Bui Xuan Loi, Doan Ngoc Tien).
Write `{ROOT}\\design\\narrative\\four-protagonists-1946-1954.md` creating 4 deeply human, 100% ORIGINAL playable soldier perspectives spanning 1946-1954 (with ZERO copyrighted character names!):
1. **Tran Minh Khai** (Assault Infantryman — Hanoi 1946 self-defense student turned veteran Hill A1 stormtrooper; core CQB/trench POV).
2. **Le Quoc Bao** (Recon & Sniper Scout — Highway 4 1950 & Nam Rom sniper duels; stealth, wind/ballistic drop, night infiltration).
3. **Nguyen Van Hoa** (Combat Sapper / Pioneer — Hanoi 1946 Bom ba cang, Dong Khe Bangalore torpedo, Hill A1 49m 960kg TNT tunnel).
4. **Vo Thanh Son** (37mm Anti-Aircraft & Artillery Crew — Hauling 105mm howitzers under rain & manning 37mm M1939 AA battery against B-26/C-47 raids).
- Weave the authentic **People's Resistance (Toan dan khang chien)** throughout: Hanoi civilians donating household furniture for street barricades, *Dan cong hoa tuyen* pack-bicycles carrying 200-350kg across mountain passes, warm sesame-salt rice balls (*nam com vat*) passed hand-to-hand in midnight trenches, white cloth night-IFF armbands, and dignified human dawn reflection.
- Include 24 new historically authentic Vietnamese & French battlefield callouts for Hanoi 1946 CQB, Highway 4, and 37mm AA combat (IDs `LOC_VI_HN46_01..12`, `LOC_FR_HN46_01..06`, `LOC_VI_AA54_01..06`).
{COMMON_RULES}
Return summary of file written.""",
    ),
    (
        "gunplay-ballistics-designer",
        "Gunplay Designer: Full 1946-1954 Arsenal & Penetration",
        f"""Read `{ROOT}\\design\\gunplay\\data\\weapons-1954-hill-a1.json` and `{ROOT}\\design\\gunplay\\data\\penetration-matrix.json` first.
1. Do NOT break or remove existing entries in `weapons-1954-hill-a1.json`!
2. Create `{ROOT}\\design\\gunplay\\data\\weapons-full-campaign-1946-1954.json` containing ALL 12 authentic 1946-1954 weapons & ordnance across the 4 theaters:
   - Existing 5 Hill A1 weapons (`WPN_MosinM44`, `WPN_MAT49`, `WPN_PPSh41`, `WPN_OF37_ThuPhao`, `WPN_MAS36`)
   - Plus 7 full-campaign additions: `WPN_StenMkII` (1946 Hanoi CQB), `WPN_FM2429_LMG` (French squad automatic), `WPN_M1Carbine` (captured light carbine), `WPN_RubyPistol` (sidearm), `WPN_BomBaCang` (1946 anti-armor lunge mine), `WPN_BangaloreTorpedo` (wire/barricade breacher), `WPN_AA37mm_M1939` (37mm anti-aircraft cannon).
   - Every firearm MUST have exact ballistic physics (`Caliber`, `MuzzleVelocityMPS`, `RPM`, `MagCapacity`, `PenetrationPower`, `DeadzoneHipDeg`, `DeadzoneAdsDeg`, `SpringStiffness`, `SpringDamping` with damping ratio zeta = c/(2*sqrt(k)) strictly in [0.60, 1.05] assuming mass=1.0, `ReloadSec`, `DiegeticCheckAction`, and `ChaosDestructionTag`).
3. Update `{ROOT}\\design\\gunplay\\data\\penetration-matrix.json` by ADDING 3 new surfaces (`ColonialPlasterBrick_1946`, `BarricadeTimberFurniture`, `LightTankArmor_M24`) while preserving ALL existing surfaces and material_tag mappings (`Clay_Mud`, `Sandbag_Wet`, `Wood_Timber`, `Wood_Medium`, `Wood_Thick`, `Brick_Masonry`) intact!
{COMMON_RULES}
Return summary with verified damping ratios.""",
    ),
    (
        "battlefield-level-designer",
        "Level Designer: Hanoi 1946 CQB Layout & Blockout JSON",
        f"""Read `{ROOT}\\design\\levels\\spatial-metrics.md` and the top 80 lines of `{ROOT}\\design\\levels\\blockout-coordinates.json` to follow exact JSON conventions.
Design our SECOND playable theater proof-of-concept (**Chapter 1: Dec 19, 1946 Hanoi Colonial Street & Shophouse Wall-Breach CQB**) in:
1. `{ROOT}\\design\\levels\\02-hanoi-1946-cqb-layout.md` — Detailed tactical CQB architecture featuring:
   - Micro-sandbox non-linear combat: French colonial boulevard (`14m` wide) blocked by `110cm` furniture/sandbag barricades + 2 flanking rows of 2-story Hanoi tube-houses (*nha ong*) connected via **breachable brick partition walls (*duc tuong thong nha*, `125cm` breach width)** + dark stairwell/balcony overwatch + narrow anti-armor ambush alley for *Bom ba cang* vs M24/armored car.
   - Bodycam Auto-Exposure contrast zones: Pitch-dark shuttered interiors (`EV -2.0`) looking out through wooden louvers into overcast rain-slicked colonial street (`EV +4.0`) + burning barricade embers (`2200K`).
   - Full spatial metrics strictly matching `ChestCam=142cm`, `LowCover=108..112cm` grounded at `gap=0cm`, `Doorways/Breaches >= 115cm`, `StairSteps <= 40cm`.
2. `{ROOT}\\design\\levels\\hanoi-1946-blockout.json` — Clean, complete centimeter-accurate JSON blockout with `>= 45` primitives (`street_floor`, `interior_floor`, `low_cover_barricade` strictly 108-112cm grounded at `z_bot == floor_top`, `high_cover_colonial_wall`, `breachable_brick_wall` tagged `ChaosBreachable=true`, `wooden_shutter`, `armored_car_wreck`), `>= 16` grounded EQS `cover_nodes`, `>= 6` `lighting_zones` (EV -2.0 to +4.0), and `>= 3` clear 142cm AGL `lookdev_cameras`.
{COMMON_RULES}
Return primitive/cover/zone counts.""",
    ),
]

spec_results = await parallel(
    wave_a_jobs,
    lambda job: agent(job[2], schema={"type": "string"}, role=job[1], type_name=job[0]),
)
for res in spec_results:
    log("Specialist:", res)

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
    f"You are fps-qa-performance-auditor for Project: 54 Wave A. Always run `python {ROOT}\\qa\\automated-checks\\validate_project54_contracts.py` AND programmatically verify all 4 new Wave A files (JSON validity, damping ratios [0.60..1.05], Hanoi 1946 low covers 105..115cm grounded gap<=5cm, breachable doorways>=110cm, zero IP/trademark strings, $0.00 compliance). Return score_or_p0 = total P0+P1 count (must be 0 to PASS).",
    schema=AUDIT_SCHEMA,
    role="QA Auditor (Wave A)",
    type_name="fps-qa-performance-auditor",
)

realism_eval = agent(
    f"You are bodycam-realism-evaluator for Project: 54 Wave A. Read all Wave A deliverables (`design/vision/02-full-campaign-12-chapters.md`, `design/narrative/four-protagonists-1946-1954.md`, `design/gunplay/data/weapons-full-campaign-1946-1954.json`, `design/levels/02-hanoi-1946-cqb-layout.md`, `design/levels/hanoi-1946-blockout.json`). Score Wave A 0-100 on Historical Depth, 1946-1954 Campaign Completeness, Solving 2011 Flaws, Bodycam CQB Spatial Authenticity & Zero-HUD/IP Hygiene. Write `{ROOT}\\qa\\audit-reports\\LOOP-A-realism-eval.md`. Return verdict='PASS' ONLY if score_or_p0 >= 90 and zero critical gaps.",
    schema=AUDIT_SCHEMA,
    role="Bodycam Realism Evaluator (Wave A)",
    type_name="bodycam-realism-evaluator",
)

final_qa = None
final_eval = None

for attempt in range(1, 3):
    phase(f"Wave A.3 - Dual Independent Audit (Iteration {attempt})")
    final_qa, final_eval = await parallel(
        [
            (qa_auditor, f"Execute Iteration {attempt} full QA + contract validation on Wave A deliverables plus `validate_project54_contracts.py`."),
            (realism_eval, f"Execute Iteration {attempt} adversarial Realism & Historical Depth evaluation on Wave A deliverables and update `qa/audit-reports/LOOP-A-realism-eval.md`."),
        ],
        lambda pair: pair[0](pair[1], AUDIT_SCHEMA),
    )
    log(f"Iter {attempt} QA:", final_qa["verdict"], "P0+P1=", final_qa["score_or_p0"], "|", final_qa["summary"])
    log(f"Iter {attempt} Realism:", final_eval["verdict"], "Score=", final_eval["score_or_p0"], "|", final_eval["summary"])

    if final_qa["verdict"] == "PASS" and final_eval["verdict"] == "PASS":
        log("WAVE A DUAL GATE PASSED!")
        break

    # Collect remediation tasks grouped by owner_agent
    by_owner = {}
    for task in (final_qa.get("remediation_tasks", []) + final_eval.get("remediation_tasks", [])):
        owner = task["owner_agent"]
        if owner in ("fps-game-director", "historical-narrative-director", "gunplay-ballistics-designer", "battlefield-level-designer"):
            by_owner.setdefault(owner, []).append(task)

    if not by_owner:
        break

    phase(f"Wave A.4 - Autonomous Self-Correction (Iteration {attempt})")
    fix_results = await parallel(
        list(by_owner.items()),
        lambda item: agent(
            f"""Autonomous Remediation Loop (Wave A, Attempt {attempt}).
Fix ALL of these gatekeeper findings in your owned files right now:
{json.dumps(item[1], indent=2, ensure_ascii=False)}
{COMMON_RULES}
Return exact summary of fixes applied.""",
            schema={"type": "string"},
            role=f"Fix ({item[0]})",
            type_name=item[0],
        ),
    )
    for fr in fix_results:
        log("Fix applied:", fr)

del qa_auditor
del realism_eval

phase("Wave A.5 - Studio Manager Gate Closure")
mgr_close = await agent(
    f"""Update `{ROOT}\\production\\loop-state.json` recording Wave A completion:
- QA Verdict: {final_qa['verdict']} (P0+P1={final_qa['score_or_p0']})
- Realism Evaluator Verdict: {final_eval['verdict']} (Score={final_eval['score_or_p0']}/100)
- Mark Wave A status='done' if both PASS else 'needs_attention', and set Wave B='ready'.
Return concise JSON status string.""",
    schema={"type": "string"},
    role="Studio Manager Closeout (Wave A)",
    type_name="project54-cloud-producer",
)
log("Wave A Closed:", mgr_close)
print(json.dumps({"qa": final_qa, "realism": final_eval}, indent=2, ensure_ascii=False))
