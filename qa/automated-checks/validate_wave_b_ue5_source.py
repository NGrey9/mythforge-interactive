#!/usr/bin/env python3
"""
Project: 54 — Wave B Automated UE5.5 Source & Contract Integrity Validator
==========================================================================
Owner: fps-qa-performance-auditor (MythForge Interactive)
Scope: Mechanically audits ALL Wave B deliverables under:
  - ue5-project/Project54/Project54.uproject
  - ue5-project/Project54/Source/Project54/** (.h, .cpp, Project54.Build.cs)
  - ue5-project/Project54/Config/DefaultEngine.ini & DefaultScalability.ini
  - art-pipeline/vfx/niagara-chaos-specs.json
  - design/audio-ui/callout-localization-vi-fr.json (93 entries: 69 Hill A1 + 24 Campaign)
  - design/audio-ui/sfx-manifest.json & metasounds-chestmic-spec.md
  - src/gameplay/core/* & src/ai/core/* kernel byte-sync parity

Checks Implemented:
  [WB_1_PAIRING_UHT]   Paired .h/.cpp, .generated.h strictly last, PROJECT54_API,
                       GENERATED_BODY(), first-include IWYU, pure-C++20 kernel byte-sync
  [WB_2_UE55_API_WIRE] Zero TODO/NotImplemented stubs, UE5.5 API compile traps
                       (e.g. FVector::GetSafeNormal arg1 FVector bug), runtime cross-wiring
                       (PhysicsControl recoil, Chaos wall-breach destruction + ECC_GameTraceChannel3
                       acoustic clearing, single authoritative 96-decal pool, zero per-frame
                       LoadSynchronous in Tick)
  [WB_3_BUILD_MODULES] Every included UE5.5 module header declared in Project54.Build.cs
                       + Project54.uproject EngineAssociation 5.5 & optional plugin safety
  [WB_4_INI_VRAM_VFX]  DefaultEngine.ini & DefaultScalability.ini strict r.Streaming.PoolSize=2200
                       across ALL profiles/tiers + Nanite/Lumen/VSM/TSR/PSO/8 PhysicalSurfaces
                       + niagara-chaos-specs.json <= 1.10 ms VFX budget & MaxActiveDecals=96
  [WB_5_AUDIO_COMFORT] callout-localization-vi-fr.json == 93 entries (69 Hill A1 + 24 Hanoi/AA),
                       full-campaign 12-weapon FMOD parity, Chest-Mic -3 dBFS soft-clipper,
                       TinnitusSafeFilter, 8-surface PhysicalMaterial mapping, 5 P0 comfort toggles
  [WB_6_IP_ZERO_COST]  100% Commercial IP safety & $0.00 zero-paid-tool compliance across Wave B

Exit Codes:
  0 -> VERDICT: PASS (0 P0 Blockers AND 0 P1 Major)
  1 -> VERDICT: HOLD (1+ P0/P1 detected)
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Set, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO_ROOT = Path(__file__).resolve().parents[2]
UE5_PROJECT_DIR = REPO_ROOT / "ue5-project/Project54"
UE5_SRC_DIR = UE5_PROJECT_DIR / "Source/Project54"

# Strictly allowlisted pure-POD / pure-interface headers without a .cpp partner
PURE_HEADER_ALLOWLIST = {
    "Core/GameplayTypes.h",
}

# UE5.5 header path prefix/exact -> required Build.cs module name
UE_HEADER_TO_MODULE: List[Tuple[re.Pattern[str], str]] = [
    (re.compile(r"^(?:EnhancedInputComponent|EnhancedInputSubsystems|InputAction|InputActionValue|InputMappingContext)\.h$"), "EnhancedInput"),
    (re.compile(r"^Niagara(?:Component|FunctionLibrary|System)\.h$"), "Niagara"),
    (re.compile(r"^PhysicsControl(?:Component|Data)\.h$"), "PhysicsControl"),
    (re.compile(r"^GeometryCollection/.*\.h$"), "GeometryCollectionEngine"),
    (re.compile(r"^Chaos/ChaosEngineInterface\.h$"), "PhysicsCore"),
    (re.compile(r"^PhysicalMaterials/.*\.h$"), "PhysicsCore"),
    (re.compile(r"^(?:AIController|GenericTeamAgentInterface)\.h$"), "AIModule"),
    (re.compile(r"^(?:EnvironmentQuery|Perception)/.*\.h$"), "AIModule"),
    (re.compile(r"^(?:NavigationSystem\.h|AI/Navigation/.*\.h)$"), "NavigationSystem"),
    (re.compile(r"^(?:Dom/Json|Serialization/Json).*\.h$"), "Json"),
    (re.compile(r"^RHI\.h$"), "RHI"),
    (re.compile(r"^(?:CoreMinimal|Tickable)\.h$"), "Core"),
    (re.compile(r"^(?:HAL|Misc|Modules)/.*\.h$"), "Core"),
    (re.compile(r"^UObject/.*\.h$"), "CoreUObject"),
    (re.compile(r"^(?:Animation|Camera|Components|Engine|GameFramework|Kismet|Materials|Sound|Subsystems)/.*\.h$"), "Engine"),
    (re.compile(r"^(?:CollisionQueryParams|CollisionShape)\.h$"), "Engine"),
]


@dataclass
class Finding:
    check_id: str
    severity: str  # P0, P1, P2
    title: str
    file_path: str
    detail: str
    owner: str


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _strip_comments(code: str) -> str:
    """Remove // and /* */ comments while preserving newlines for line numbering."""
    def _repl(m: re.Match[str]) -> str:
        s = m.group(0)
        return "\n" * s.count("\n")
    pattern = re.compile(r"//[^\n]*|/\*[\s\S]*?\*/")
    return pattern.sub(_repl, code)


def _owner_for_ue5_path(rel_under_src: str) -> str:
    if rel_under_src.startswith(("Animation/", "Physics/", "Core/TrueFirstPersonIK")):
        return "ue5-animation-physics-architect"
    if rel_under_src.startswith("AI/"):
        return "tactical-ai-programmer"
    if rel_under_src.startswith("Audio/"):
        return "spatial-audio-ux-director"
    return "fps-gameplay-programmer"


class WaveBUE5Auditor:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.findings: List[Finding] = []
        self.metrics: Dict[str, object] = {}
        self.check_status: Dict[str, str] = {}

    def add(self, check_id: str, severity: str, title: str, file_path: str, detail: str, owner: str) -> None:
        self.findings.append(Finding(check_id, severity, title, file_path, detail, owner))

    def _finalize(self, check_id: str) -> None:
        has_p0 = any(f.check_id == check_id and f.severity == "P0" for f in self.findings)
        has_p1 = any(f.check_id == check_id and f.severity == "P1" for f in self.findings)
        if has_p0:
            self.check_status[check_id] = "FAIL (P0 BLOCKER)"
        elif has_p1:
            self.check_status[check_id] = "FAIL (P1 MAJOR)"
        else:
            self.check_status[check_id] = "PASS"

    # -------------------------------------------------------------------------
    # WB_1: Paired .h/.cpp, UHT .generated.h Ordering, PROJECT54_API & Kernel Sync
    # -------------------------------------------------------------------------
    def run_wb1_pairing_and_uht(self) -> None:
        cid = "WB_1_PAIRING_UHT"
        headers = sorted(UE5_SRC_DIR.rglob("*.h"))
        cpps = sorted(UE5_SRC_DIR.rglob("*.cpp"))

        paired_ok = 0
        uht_headers = 0
        uht_ok = 0

        for h_path in headers:
            rel_src = h_path.relative_to(UE5_SRC_DIR).as_posix()
            rel_repo = h_path.relative_to(self.root).as_posix()
            owner = _owner_for_ue5_path(rel_src)
            text = h_path.read_text(encoding="utf-8")
            clean = _strip_comments(text)

            # 1A. Paired .cpp verification (except strictly allowlisted pure POD headers)
            cpp_partner = h_path.with_suffix(".cpp")
            if rel_src in PURE_HEADER_ALLOWLIST:
                if re.search(r"\b(UCLASS|USTRUCT|UENUM)\s*\(", clean):
                    self.add(
                        cid, "P0", f"Allowlisted pure POD header contains UHT macros: {rel_src}",
                        rel_repo, "Pure POD headers cannot declare UCLASS/USTRUCT/UENUM without pairing.", owner,
                    )
                else:
                    paired_ok += 1
            else:
                if not cpp_partner.is_file():
                    self.add(
                        cid, "P0", f"Missing matching .cpp implementation for header {rel_src}",
                        rel_repo, f"Expected sibling file: {cpp_partner.relative_to(self.root).as_posix()}", owner,
                    )
                else:
                    paired_ok += 1
                    # Verify UE5 IWYU first-include rule in matching .cpp
                    cpp_clean = _strip_comments(cpp_partner.read_text(encoding="utf-8"))
                    cpp_includes = re.findall(r'^\s*#include\s+"([^"]+)"', cpp_clean, re.MULTILINE)
                    expected_stem = h_path.name
                    if not cpp_includes or not cpp_includes[0].endswith(expected_stem):
                        self.add(
                            cid, "P1", f"First #include in {cpp_partner.name} is not matching header {expected_stem}",
                            cpp_partner.relative_to(self.root).as_posix(),
                            f"First include was: {cpp_includes[0] if cpp_includes else 'NONE'}", owner,
                        )

            # 1B. UHT reflection rules: .generated.h strictly last, PROJECT54_API, GENERATED_BODY()
            has_uht = bool(re.search(r"\b(UCLASS|USTRUCT|UENUM|DECLARE_DYNAMIC_MULTICAST_DELEGATE)\b", clean))
            if has_uht:
                uht_headers += 1
                header_ok = True
                includes = re.findall(r'^\s*#include\s+[<"]([^>"]+)[>"]', clean, re.MULTILINE)
                expected_gen = f"{h_path.stem}.generated.h"
                if expected_gen not in includes:
                    header_ok = False
                    self.add(
                        cid, "P0", f"Missing UHT #include \"{expected_gen}\" in {rel_src}",
                        rel_repo, f"Includes found: {includes}", owner,
                    )
                elif includes[-1] != expected_gen:
                    header_ok = False
                    self.add(
                        cid, "P0", f"UHT #include \"{expected_gen}\" is NOT the last #include in {rel_src}",
                        rel_repo, f"Last include is '{includes[-1]}'; UHT requires '{expected_gen}' strictly last.", owner,
                    )

                # Check every UCLASS and USTRUCT declaration has PROJECT54_API and GENERATED_BODY()
                for m in re.finditer(r"\b(UCLASS|USTRUCT)\s*\([^)]*\)\s*(class|struct)\s+([A-Za-z0-9_]+)(?:\s+([A-Za-z0-9_]+))?", clean):
                    macro_kind, kw, tok1, tok2 = m.group(1), m.group(2), m.group(3), m.group(4)
                    if tok1 != "PROJECT54_API":
                        header_ok = False
                        self.add(
                            cid, "P0", f"{macro_kind} {kw} {tok1} missing PROJECT54_API export macro in {rel_src}",
                            rel_repo, f"Found '{macro_kind}(...) {kw} {tok1}' without PROJECT54_API", owner,
                        )
                    # Check GENERATED_BODY() appears within next 400 chars of declaration
                    window = clean[m.end():m.end() + 400]
                    if "GENERATED_BODY()" not in window and "GENERATED_UCLASS_BODY()" not in window:
                        header_ok = False
                        self.add(
                            cid, "P0", f"{macro_kind} {tok2 or tok1} missing GENERATED_BODY() in {rel_src}",
                            rel_repo, "UHT requires GENERATED_BODY() inside every UCLASS/USTRUCT body.", owner,
                        )

                if header_ok:
                    uht_ok += 1

        # 1C. Pure-C++20 Kernel Byte-Sync Parity (src/gameplay/core <-> UE5 Core, src/ai/core <-> UE5 AI)
        sync_pairs = [
            ("src/gameplay/core/BallisticsSolver.h", "ue5-project/Project54/Source/Project54/Core/BallisticsSolver.h", "fps-gameplay-programmer"),
            ("src/gameplay/core/BallisticsSolver.cpp", "ue5-project/Project54/Source/Project54/Core/BallisticsSolver.cpp", "fps-gameplay-programmer"),
            ("src/gameplay/core/FreeAimController.h", "ue5-project/Project54/Source/Project54/Core/FreeAimController.h", "fps-gameplay-programmer"),
            ("src/gameplay/core/FreeAimController.cpp", "ue5-project/Project54/Source/Project54/Core/FreeAimController.cpp", "fps-gameplay-programmer"),
            ("src/gameplay/core/GameplayTypes.h", "ue5-project/Project54/Source/Project54/Core/GameplayTypes.h", "fps-gameplay-programmer"),
            ("src/gameplay/core/HealthSuppression.h", "ue5-project/Project54/Source/Project54/Core/HealthSuppression.h", "fps-gameplay-programmer"),
            ("src/gameplay/core/HealthSuppression.cpp", "ue5-project/Project54/Source/Project54/Core/HealthSuppression.cpp", "fps-gameplay-programmer"),
            ("src/gameplay/core/JsonDataLoader.h", "ue5-project/Project54/Source/Project54/Core/JsonDataLoader.h", "fps-gameplay-programmer"),
            ("src/gameplay/core/JsonDataLoader.cpp", "ue5-project/Project54/Source/Project54/Core/JsonDataLoader.cpp", "fps-gameplay-programmer"),
            ("src/gameplay/core/SpringRecoilSolver.h", "ue5-project/Project54/Source/Project54/Core/SpringRecoilSolver.h", "fps-gameplay-programmer"),
            ("src/gameplay/core/SpringRecoilSolver.cpp", "ue5-project/Project54/Source/Project54/Core/SpringRecoilSolver.cpp", "fps-gameplay-programmer"),
            ("src/gameplay/core/WeaponStateMachine.h", "ue5-project/Project54/Source/Project54/Core/WeaponStateMachine.h", "fps-gameplay-programmer"),
            ("src/gameplay/core/WeaponStateMachine.cpp", "ue5-project/Project54/Source/Project54/Core/WeaponStateMachine.cpp", "fps-gameplay-programmer"),
            ("src/gameplay/core/TrueFirstPersonIK.h", "ue5-project/Project54/Source/Project54/Core/TrueFirstPersonIK.h", "ue5-animation-physics-architect"),
            ("src/gameplay/core/TrueFirstPersonIK.cpp", "ue5-project/Project54/Source/Project54/Core/TrueFirstPersonIK.cpp", "ue5-animation-physics-architect"),
            ("src/ai/core/TacticalAIKernel.h", "ue5-project/Project54/Source/Project54/AI/TacticalAIKernel.h", "tactical-ai-programmer"),
            ("src/ai/core/TacticalAIKernel.cpp", "ue5-project/Project54/Source/Project54/AI/TacticalAIKernel.cpp", "tactical-ai-programmer"),
        ]
        synced = 0
        for src_rel, ue_rel, owner in sync_pairs:
            p1, p2 = self.root / src_rel, self.root / ue_rel
            if not p1.is_file() or not p2.is_file():
                self.add(cid, "P0", f"Missing kernel sync pair: {src_rel} <-> {ue_rel}", ue_rel, "File missing", owner)
            elif _sha256(p1) != _sha256(p2):
                self.add(cid, "P0", f"Pure-C++20 kernel drift detected: {src_rel} != {ue_rel}", ue_rel, "SHA-256 mismatch between src/ and UE5 module copy.", owner)
            else:
                synced += 1

        self.metrics["ue5_headers_total"] = len(headers)
        self.metrics["ue5_cpps_total"] = len(cpps)
        self.metrics["ue5_paired_pass"] = f"{paired_ok}/{len(headers)}"
        self.metrics["ue5_uht_headers_pass"] = f"{uht_ok}/{uht_headers}"
        self.metrics["kernel_byte_sync"] = f"{synced}/{len(sync_pairs)}"
        self._finalize(cid)

    # -------------------------------------------------------------------------
    # WB_2: Zero Stubs, Real UE5.5 C++ API Compile Safety & Cross-Module Wiring
    # -------------------------------------------------------------------------
    def run_wb2_no_stubs_and_ue55_api(self) -> None:
        cid = "WB_2_UE55_API_WIRE"
        src_files = sorted(list(UE5_SRC_DIR.rglob("*.h")) + list(UE5_SRC_DIR.rglob("*.cpp")))

        stub_re = re.compile(r"\b(TODO|FIXME|XXX|NotImplemented|unimplemented\s*\(|STUB_ONLY)\b", re.IGNORECASE)
        bad_safe_normal_re = re.compile(r"\.GetSafeNormal\s*\(\s*FVector\s*::")
        deprecated_set_mesh_re = re.compile(r"->SetSkeletalMesh\s*\(")

        stub_hits = 0
        compile_trap_hits = 0

        for path in src_files:
            rel_src = path.relative_to(UE5_SRC_DIR).as_posix()
            rel_repo = path.relative_to(self.root).as_posix()
            owner = _owner_for_ue5_path(rel_src)
            text = path.read_text(encoding="utf-8")

            for lineno, line in enumerate(text.splitlines(), start=1):
                if stub_re.search(line):
                    stub_hits += 1
                    self.add(
                        cid, "P0", f"Forbidden stub/TODO marker in {rel_src}:{lineno}",
                        rel_repo, line.strip(), owner,
                    )
                if bad_safe_normal_re.search(line):
                    compile_trap_hits += 1
                    self.add(
                        cid, "P0", f"UE5.5 C++ Compile Failure: FVector::GetSafeNormal(FVector) wrong arg1 type in {rel_src}:{lineno}",
                        rel_repo,
                        f"Line {lineno}: `{line.strip()}` — TVector::GetSafeNormal expects `(double Tolerance, const FVector& ResultIfZero)`. Use `GetSafeNormal(UE_SMALL_NUMBER, FVector::...)`!",
                        owner,
                    )
                if deprecated_set_mesh_re.search(line):
                    self.add(
                        cid, "P2", f"UE5.1+ deprecated SetSkeletalMesh() call in {rel_src}:{lineno}",
                        rel_repo, f"Line {lineno}: `{line.strip()}` — prefer SetSkeletalMeshAsset() for zero deprecation warnings in UE5.5.",
                        owner,
                    )

        # Cross-subsystem runtime wiring verification (adversarial integration audit!)
        char_cpp_p = UE5_SRC_DIR / "Character/P54BodycamCharacter.cpp"
        wpn_cpp_p = UE5_SRC_DIR / "Weapons/P54WeaponActor.cpp"
        proj_cpp_p = UE5_SRC_DIR / "Weapons/P54BallisticProjectile.cpp"
        vfx_cpp_p = UE5_SRC_DIR / "Physics/P54DestructionAndVFXManager.cpp"
        bus_cpp_p = UE5_SRC_DIR / "Core/P54CombatEventBus.cpp"

        if char_cpp_p.is_file():
            char_txt = char_cpp_p.read_text(encoding="utf-8")
            # 2A. Verify AP54BodycamCharacter::OnApplyUpperBodyRecoilImpulse_Implementation is wired to UP54PhysicsControlBridge (not empty (void) no-op)
            if "UP54PhysicsControlBridge" not in char_txt:
                self.add(
                    cid, "P1", "AP54BodycamCharacter recoil/ragdoll hook is an unwired (void) stub — never invokes UP54PhysicsControlBridge",
                    char_cpp_p.relative_to(self.root).as_posix(),
                    "OnApplyUpperBodyRecoilImpulse_Implementation discards Spine03/ClavicleR/UpperArmR vectors via (void) and never connects UpperBodyPhysicsControl to UP54PhysicsControlBridge.",
                    "fps-gameplay-programmer",
                )
            # 2B. Verify PushOpticsParametersToMPC does NOT call LoadSynchronous() inside Tick() every frame!
            m_mpc_fn = re.search(r"void\s+AP54BodycamCharacter::PushOpticsParametersToMPC[\s\S]*?\n\}", char_txt)
            if m_mpc_fn and "LoadSynchronous()" in m_mpc_fn.group(0):
                self.add(
                    cid, "P1", "Per-frame LoadSynchronous() inside Tick -> PushOpticsParametersToMPC risks 60 FPS hitching",
                    char_cpp_p.relative_to(self.root).as_posix(),
                    "PushOpticsParametersToMPC() is invoked every Tick (line 877) and calls BodycamOpticsMPC.LoadSynchronous(). Cache resolved UMaterialParameterCollection* once in BeginPlay() to prevent frame-pacing stutter under fisheye optics.",
                    "fps-gameplay-programmer",
                )

        if wpn_cpp_p.is_file() and proj_cpp_p.is_file():
            wpn_txt = wpn_cpp_p.read_text(encoding="utf-8")
            proj_txt = proj_cpp_p.read_text(encoding="utf-8")
            # 2C. Verify explosive breach & ballistic impacts invoke UP54DestructionAndVFXManager (Chaos fracture + pooled VFX + single 96-decal pool)
            if "UP54DestructionAndVFXManager" not in wpn_txt or "TriggerExplosiveDestruction" not in wpn_txt:
                self.add(
                    cid, "P1", "AP54WeaponActor explosive detonation notifies AI wall-breach WITHOUT calling UP54DestructionAndVFXManager::TriggerExplosiveDestruction",
                    wpn_cpp_p.relative_to(self.root).as_posix(),
                    "ExecuteExplosiveDetonation calls SquadCoord->NotifyWallBreached(...) while never triggering Chaos fracture/CrumbleCluster or pooled muzzle/casing VFX on UP54DestructionAndVFXManager.",
                    "fps-gameplay-programmer",
                )
            if "UP54DestructionAndVFXManager" not in proj_txt or "TriggerBallisticSurfaceImpact" not in proj_txt:
                self.add(
                    cid, "P1", "AP54BallisticProjectile environment hits bypass UP54DestructionAndVFXManager Chaos fracture & VFX budget manager",
                    proj_cpp_p.relative_to(self.root).as_posix(),
                    "HandleEnvironmentHit spawns unpooled Niagara & separate CombatEventBus decals (risking 96+96=192 concurrent decals > 128 ceiling) without invoking UP54DestructionAndVFXManager::TriggerBallisticSurfaceImpact.",
                    "fps-gameplay-programmer",
                )

        if vfx_cpp_p.is_file():
            vfx_txt = vfx_cpp_p.read_text(encoding="utf-8")
            # 2D. Verify metasounds-chestmic-spec.md Sec 4.3 contract: wall breach clears ECC_GameTraceChannel3 (AcousticOcclusion)
            if "ECC_GameTraceChannel3" not in vfx_txt:
                self.add(
                    cid, "P1", "UP54DestructionAndVFXManager wall breach does not clear AcousticOcclusion (ECC_GameTraceChannel3)",
                    vfx_cpp_p.relative_to(self.root).as_posix(),
                    "metasounds-chestmic-spec.md Sec 4.3 requires clearing ECC_GameTraceChannel3 (AcousticOcclusion) on fractured Chaos breach walls so Steam Audio immediately opens direct sound path through the 125x240cm hole.",
                    "ue5-animation-physics-architect",
                )

        if bus_cpp_p.is_file():
            bus_txt = bus_cpp_p.read_text(encoding="utf-8")
            if "UP54DestructionAndVFXManager" not in bus_txt and proj_cpp_p.is_file() and "UP54DestructionAndVFXManager" not in proj_cpp_p.read_text(encoding="utf-8"):
                # Already surfaced via P1 on projectile wiring; keep metric clean
                self.metrics["single_96_decal_pool_unified"] = False
            else:
                self.metrics["single_96_decal_pool_unified"] = True

        self.metrics["stub_markers_found"] = stub_hits
        self.metrics["ue55_compile_traps_found"] = compile_trap_hits
        self._finalize(cid)

    # -------------------------------------------------------------------------
    # WB_3: Project54.Build.cs & Project54.uproject Module Dependency Parity
    # -------------------------------------------------------------------------
    def run_wb3_build_cs_and_uproject(self) -> None:
        cid = "WB_3_BUILD_MODULES"
        build_cs = UE5_SRC_DIR / "Project54.Build.cs"
        uproject_path = UE5_PROJECT_DIR / "Project54.uproject"

        build_txt = build_cs.read_text(encoding="utf-8")
        declared_modules: Set[str] = set()
        for blk in re.findall(r"(?:Public|Private)DependencyModuleNames\.AddRange\s*\(\s*new\s+string\[\]\s*\{([^}]*)\}", build_txt, re.S):
            for mod in re.findall(r'"([A-Za-z0-9_]+)"', blk):
                declared_modules.add(mod)

        # Scan all UE headers included in Source/Project54/**
        referenced_modules: Dict[str, List[str]] = {}
        unknown_external: List[str] = []
        local_headers = {p.relative_to(UE5_SRC_DIR).as_posix() for p in UE5_SRC_DIR.rglob("*.h")}
        local_basenames = {p.name for p in UE5_SRC_DIR.rglob("*.h")}

        for path in sorted(list(UE5_SRC_DIR.rglob("*.h")) + list(UE5_SRC_DIR.rglob("*.cpp"))):
            clean = _strip_comments(path.read_text(encoding="utf-8"))
            for inc in re.findall(r'^\s*#include\s+"([^"]+)"', clean, re.MULTILINE):
                if inc.endswith(".generated.h") or inc in local_headers or inc in local_basenames:
                    continue
                matched_mod = None
                for pat, mod in UE_HEADER_TO_MODULE:
                    if pat.match(inc):
                        matched_mod = mod
                        break
                if matched_mod:
                    referenced_modules.setdefault(matched_mod, []).append(f"{path.name}:{inc}")
                else:
                    unknown_external.append(f"{path.name}:{inc}")

        missing_mods = sorted(m for m in referenced_modules if m not in declared_modules)
        if missing_mods:
            self.add(
                cid, "P0", "UE5.5 modules referenced by C++ #includes are missing from Project54.Build.cs",
                build_cs.relative_to(self.root).as_posix(),
                f"Missing modules: {missing_mods}", "fps-gameplay-programmer",
            )
        if unknown_external:
            self.add(
                cid, "P1", "Unclassified external #include headers in UE5.5 source",
                build_cs.relative_to(self.root).as_posix(),
                f"Review module ownership for: {unknown_external}", "fps-gameplay-programmer",
            )

        # Validate Project54.uproject
        uproj = json.loads(uproject_path.read_text(encoding="utf-8"))
        if uproj.get("EngineAssociation") != "5.5":
            self.add(
                cid, "P0", "Project54.uproject EngineAssociation is not '5.5'",
                uproject_path.relative_to(self.root).as_posix(),
                f"EngineAssociation={uproj.get('EngineAssociation')}", "fps-gameplay-programmer",
            )
        plugins_by_name = {p.get("Name"): p for p in uproj.get("Plugins", [])}
        for req_enabled in ("EnhancedInput", "ControlRig", "PhysicsControl", "Niagara", "StateTree", "GameplayStateTree", "Metasound"):
            if not plugins_by_name.get(req_enabled, {}).get("Enabled", False):
                self.add(
                    cid, "P0", f"Required UE5.5 plugin '{req_enabled}' not enabled in Project54.uproject",
                    uproject_path.relative_to(self.root).as_posix(),
                    f"Plugin entry: {plugins_by_name.get(req_enabled)}", "fps-gameplay-programmer",
                )
        for opt_plug in ("SteamAudio", "FSR3"):
            if opt_plug in plugins_by_name and not plugins_by_name[opt_plug].get("Optional", False):
                self.add(
                    cid, "P1", f"Third-party plugin '{opt_plug}' is not marked Optional=true in Project54.uproject",
                    uproject_path.relative_to(self.root).as_posix(),
                    "Third-party plugins must be Optional=true so clean UE5.5 installs open without errors.",
                    "fps-gameplay-programmer",
                )

        self.metrics["build_cs_declared_modules"] = sorted(declared_modules)
        self.metrics["referenced_ue_modules"] = sorted(referenced_modules.keys())
        self.metrics["missing_build_cs_modules"] = missing_mods
        self._finalize(cid)

    # -------------------------------------------------------------------------
    # WB_4: DefaultEngine.ini, DefaultScalability.ini & niagara-chaos-specs.json
    # -------------------------------------------------------------------------
    def run_wb4_ini_and_vfx_budgets(self) -> None:
        cid = "WB_4_INI_VRAM_VFX"
        eng_ini = UE5_PROJECT_DIR / "Config/DefaultEngine.ini"
        scal_ini = UE5_PROJECT_DIR / "Config/DefaultScalability.ini"
        vfx_json = self.root / "art-pipeline/vfx/niagara-chaos-specs.json"

        eng_txt = eng_ini.read_text(encoding="utf-8")
        scal_txt = scal_ini.read_text(encoding="utf-8")

        eng_pools = [int(x) for x in re.findall(r"^\s*r\.Streaming\.PoolSize\s*=\s*(\d+)", eng_txt, re.M)]
        scal_pools = [int(x) for x in re.findall(r"^\s*r\.Streaming\.PoolSize\s*=\s*(\d+)", scal_txt, re.M)]

        if not eng_pools or any(v != 2200 for v in eng_pools):
            self.add(
                cid, "P0", "DefaultEngine.ini violates strict r.Streaming.PoolSize=2200 lock",
                eng_ini.relative_to(self.root).as_posix(),
                f"Detected values: {eng_pools}", "fps-gameplay-programmer",
            )
        if len(scal_pools) < 4 or any(v != 2200 for v in scal_pools):
            self.add(
                cid, "P0", "DefaultScalability.ini violates strict r.Streaming.PoolSize=2200 lock across tiers",
                scal_ini.relative_to(self.root).as_posix(),
                f"Detected values ({len(scal_pools)}): {scal_pools}", "fps-gameplay-programmer",
            )

        required_eng_keys = [
            ("r.Nanite=True", r"^\s*r\.Nanite\s*=\s*True\b"),
            ("r.DynamicGlobalIlluminationMethod=1", r"^\s*r\.DynamicGlobalIlluminationMethod\s*=\s*1\b"),
            ("r.Lumen.HardwareRayTracing=0", r"^\s*r\.Lumen\.HardwareRayTracing\s*=\s*0\b"),
            ("r.Shadow.Virtual.Enable=1", r"^\s*r\.Shadow\.Virtual\.Enable\s*=\s*1\b"),
            ("r.Shadow.Virtual.MaxPhysicalPages=1536", r"^\s*r\.Shadow\.Virtual\.MaxPhysicalPages\s*=\s*1536\b"),
            ("r.AntiAliasingMethod=4", r"^\s*r\.AntiAliasingMethod\s*=\s*4\b"),
            ("r.ScreenPercentage=75", r"^\s*r\.ScreenPercentage\s*=\s*75\b"),
            ("r.TonemapperFilm=1", r"^\s*r\.TonemapperFilm\s*=\s*1\b"),
            ("r.PSOPrecaching=1", r"^\s*r\.PSOPrecaching\s*=\s*1\b"),
        ]
        missing_eng = [lbl for lbl, pat in required_eng_keys if not re.search(pat, eng_txt, re.M)]
        if missing_eng:
            self.add(
                cid, "P0", "DefaultEngine.ini missing locked UE5.5 Bodycam renderer settings",
                eng_ini.relative_to(self.root).as_posix(),
                f"Missing: {missing_eng}", "fps-gameplay-programmer",
            )

        phys_surfs = re.findall(r"^\s*\+PhysicalSurfaces=\(Type=(SurfaceType\d+),Name=\"([^\"]+)\"\)", eng_txt, re.M)
        if len(phys_surfs) != 8:
            self.add(
                cid, "P0", "DefaultEngine.ini must define all 8 PhysicalSurfaces (SurfaceType1..8)",
                eng_ini.relative_to(self.root).as_posix(),
                f"Found {len(phys_surfs)}: {phys_surfs}", "fps-gameplay-programmer",
            )

        # Validate niagara-chaos-specs.json
        vfx = json.loads(vfx_json.read_text(encoding="utf-8"))
        fb = vfx.get("frame_time_budgets_ms", {})
        ceil_ms = float(fb.get("vfx_and_destruction_ceiling_ms", 99.0))
        steady_ms = float(fb.get("steady_state_combat_breakdown_ms", {}).get("total_ms", 99.0))
        peak_ms = float(fb.get("peak_960kg_detonation_breakdown_ms", {}).get("total_ms", 99.0))
        max_decals = int(vfx.get("decal_pooling_spec", {}).get("MaxActiveDecals", -1))
        if ceil_ms > 1.10 or steady_ms > 1.10 or peak_ms > 1.10:
            self.add(
                cid, "P0", "niagara-chaos-specs.json VFX frame-time exceeds 1.10 ms ceiling",
                vfx_json.relative_to(self.root).as_posix(),
                f"ceiling={ceil_ms}, steady={steady_ms}, peak={peak_ms}", "ue5-animation-physics-architect",
            )
        if max_decals != 96:
            self.add(
                cid, "P0", "niagara-chaos-specs.json MaxActiveDecals != 96",
                vfx_json.relative_to(self.root).as_posix(),
                f"MaxActiveDecals={max_decals}", "ue5-animation-physics-architect",
            )
        req_ns = {
            "NS_P54_MuzzleCordite", "NS_P54_BrassCasing", "NS_P54_MonsoonRain",
            "NS_P54_MudSplash", "NS_P54_BrickSpall", "NS_P54_960kgDetonation",
        }
        missing_ns = sorted(req_ns - set(vfx.get("niagara_systems", {}).keys()))
        if missing_ns:
            self.add(
                cid, "P0", "Missing required Niagara system spec(s) in niagara-chaos-specs.json",
                vfx_json.relative_to(self.root).as_posix(),
                f"Missing: {missing_ns}", "ue5-animation-physics-architect",
            )

        self.metrics["ini_pool_sizes_default_engine"] = eng_pools
        self.metrics["ini_pool_sizes_scalability"] = scal_pools
        self.metrics["physical_surfaces_count"] = len(phys_surfs)
        self.metrics["vfx_budget_ms"] = f"steady={steady_ms:.3f}ms, peak={peak_ms:.3f}ms <= {ceil_ms:.2f}ms (decals={max_decals})"
        self._finalize(cid)

    # -------------------------------------------------------------------------
    # WB_5: Callouts (93 = 69 Hill A1 + 24 Hanoi/AA), Audio Parity & Comfort Gate
    # -------------------------------------------------------------------------
    def run_wb5_audio_callouts_and_comfort(self) -> None:
        cid = "WB_5_AUDIO_COMFORT"
        callouts_p = self.root / "design/audio-ui/callout-localization-vi-fr.json"
        sfx_p = self.root / "design/audio-ui/sfx-manifest.json"
        wf_p = self.root / "design/gunplay/data/weapons-full-campaign-1946-1954.json"
        audio_cpp = UE5_SRC_DIR / "Audio/P54AudioSubsystem.cpp"
        char_h = UE5_SRC_DIR / "Character/P54BodycamCharacter.h"

        # 5A. Callouts 93 = 69 Hill A1 + 24 Campaign Extension
        cdata = json.loads(callouts_p.read_text(encoding="utf-8"))
        base_entries = cdata.get("entries", [])
        ext_entries = cdata.get("campaign_extension_entries", [])
        base_ids = [e.get("loc_id") for e in base_entries]
        ext_ids = [e.get("loc_id") for e in ext_entries]
        all_ids = base_ids + ext_ids

        expected_ext = (
            [f"LOC_VI_HN46_{i:02d}" for i in range(1, 13)]
            + [f"LOC_FR_HN46_{i:02d}" for i in range(1, 7)]
            + [f"LOC_VI_AA54_{i:02d}" for i in range(1, 7)]
        )
        missing_ext = sorted(set(expected_ext) - set(ext_ids))

        if len(base_entries) != 69 or len(ext_entries) != 24 or len(set(all_ids)) != 93 or missing_ext:
            self.add(
                cid, "P0", "callout-localization-vi-fr.json does not contain exactly 93 unique entries (69 Hill A1 + 24 Hanoi/AA)",
                callouts_p.relative_to(self.root).as_posix(),
                f"base={len(base_entries)}, ext={len(ext_entries)}, unique_combined={len(set(all_ids))}, missing_ext={missing_ext}",
                "spatial-audio-ux-director",
            )
        if int(cdata.get("total_combined_entries", -1)) != 93:
            self.add(
                cid, "P1", "callout-localization-vi-fr.json total_combined_entries metadata != 93",
                callouts_p.relative_to(self.root).as_posix(),
                f"total_combined_entries={cdata.get('total_combined_entries')}", "spatial-audio-ux-director",
            )

        # 5B. Full-campaign 12-weapon FMOD event parity in sfx-manifest.json
        sfx = json.loads(sfx_p.read_text(encoding="utf-8"))
        wf = json.loads(wf_p.read_text(encoding="utf-8"))
        manifest_events: Set[str] = set()
        for w in sfx.get("weapon_events", []):
            manifest_events.add(w.get("primary_event", ""))
            manifest_events.update(w.get("secondary_events", {}).values())
        for t in sfx.get("threat_and_explosion_events", []):
            manifest_events.add(t.get("event_id", ""))
        for s in sfx.get("snapshots", []):
            manifest_events.add(s.get("snapshot_id", ""))
        for a in sfx.get("ambience_and_ui_events", []):
            manifest_events.add(a.get("event_id", ""))
        for sa in sfx.get("surface_acoustics", {}).values():
            manifest_events.update(sa.get("events", {}).values())

        missing_fc_audio = []
        for w in wf.get("weapons", []):
            wid = w["WeaponId"]
            if w.get("FMODFireEvent", "") not in manifest_events:
                missing_fc_audio.append(f"{wid}.Fire:{w.get('FMODFireEvent')}")
            for k, v in w.get("FMODEvents", {}).items():
                if v not in manifest_events:
                    missing_fc_audio.append(f"{wid}.{k}:{v}")
        if missing_fc_audio:
            self.add(
                cid, "P1", f"{len(missing_fc_audio)} full-campaign weapon FMOD event(s) missing in sfx-manifest.json",
                sfx_p.relative_to(self.root).as_posix(),
                "; ".join(missing_fc_audio), "spatial-audio-ux-director",
            )

        # 5C. Verify P54AudioSubsystem maps ALL 8 PhysicalSurfaces (SurfaceType1..SurfaceType8)
        audio_txt = audio_cpp.read_text(encoding="utf-8")
        m_surf_fn = re.search(
            r"EP54AcousticSurfaceType\s+UP54AudioSubsystem::ResolveSurfaceFromPhysicalMaterial[\s\S]*?\n\}",
            audio_txt,
        )
        if m_surf_fn:
            fn_body = m_surf_fn.group(0)
            missing_surfs = [f"SurfaceType{i}" for i in range(1, 9) if f"SurfaceType{i}" not in fn_body]
            if missing_surfs:
                self.add(
                    cid, "P1", "UP54AudioSubsystem::ResolveSurfaceFromPhysicalMaterial omits PhysicalSurfaces defined in DefaultEngine.ini",
                    audio_cpp.relative_to(self.root).as_posix(),
                    f"Missing switch cases: {missing_surfs} (ColonialPlasterBrick_1946, BarricadeTimberFurniture, LightTankArmor_M24 fall through to default WetMudSandbag!).",
                    "spatial-audio-ux-director",
                )

        # 5D. Verify UE5.5 P54BodycamCharacter.h exposes ALL 5 P0 Motion-Sickness & Ear-Safety Toggles
        char_h_txt = char_h.read_text(encoding="utf-8")
        comfort_req = {
            "CameraStabilityMode": r"\bCameraStabilityMode\b",
            "FisheyeDistortionStrength": r"\bFisheyeDistortionStrength\b",
            "FieldOfViewDeg": r"\bFieldOfViewDeg\b",
            "bTinnitusSafeFilter": r"\bbTinnitusSafeFilter\b",
            "DirectionalSubtitles": r"\bDirectionalSubtitles\b",
        }
        missing_comfort = [k for k, pat in comfort_req.items() if not re.search(pat, char_h_txt)]
        if missing_comfort:
            self.add(
                cid, "P0", "UE5.5 P54BodycamCharacter.h missing mandatory P0 Motion Sickness / Ear-Safety toggle(s)",
                char_h.relative_to(self.root).as_posix(),
                f"Missing: {missing_comfort}", "fps-gameplay-programmer",
            )

        self.metrics["callouts_total"] = f"{len(base_entries)} Hill A1 + {len(ext_entries)} Campaign = {len(set(all_ids))} unique"
        self.metrics["full_campaign_fmod_missing"] = len(missing_fc_audio)
        self.metrics["ue5_character_comfort_toggles"] = f"{len(comfort_req) - len(missing_comfort)}/{len(comfort_req)}"
        self._finalize(cid)

    # -------------------------------------------------------------------------
    # WB_6: Commercial IP Cleanliness & $0.00 Zero-Paid-Tool Compliance
    # -------------------------------------------------------------------------
    def run_wb6_ip_and_zero_cost(self) -> None:
        cid = "WB_6_IP_ZERO_COST"
        scan_targets = [
            UE5_PROJECT_DIR,
            self.root / "art-pipeline/vfx",
            self.root / "design/audio-ui",
            self.root / "src/gameplay/core/TrueFirstPersonIK.h",
            self.root / "src/gameplay/core/TrueFirstPersonIK.cpp",
            self.root / "src/gameplay/tests/test_true_fp_ik.cpp",
            self.root / "src/ai/tests/simulate_dual_theater_2000_ticks.py",
        ]

        # Dynamically construct legacy 4-digit token so this script never embeds the literal string
        legacy_4digit_re = re.compile(r"\b" + "7" + "554" + r"\b")
        forbidden_chars_re = re.compile(
            r"(Ho[àa]ng\s+[ĐD][ăa]ng\s+B[ìi]nh|L[ưu]u\s+Tr[ọo]ng\s+H[àa]|Nguy[ễe]n\s+Th[ếe]\s+Vinh|"
            r"Ho[àa]ng\s+[ĐD][ăa]ng\s+An)",
            re.IGNORECASE,
        )
        third_party_studio_re = re.compile(r"(\bEmobi\b|Hiker\s+Games)", re.IGNORECASE)
        paid_tool_re = re.compile(
            r"\b(Boom Library|Pro Sound Effects|Soundly Pro|Substance Painter|Substance Designer|"
            r"Autodesk Maya|3ds Max|ZBrush|Marvelous Designer|Adobe Photoshop|Upgrade to Paid Plan)\b",
            re.IGNORECASE,
        )
        negative_ctx_re = re.compile(
            r"(prohibit|forbid|never|zero|no\s+|without|not\s+|c[ấa]m|kh[ôo]ng|veto|ph[ủu]\s+quy[ếe]t)",
            re.IGNORECASE,
        )

        def owner_for_rel(rel_path: str) -> str:
            if rel_path.startswith("design/audio-ui/"):
                return "spatial-audio-ux-director"
            if rel_path.startswith(("art-pipeline/vfx/", "src/gameplay/core/TrueFirstPersonIK", "src/gameplay/tests/test_true_fp_ik")):
                return "ue5-animation-physics-architect"
            if rel_path.startswith("src/ai/"):
                return "tactical-ai-programmer"
            if rel_path.startswith("ue5-project/Project54/Source/Project54/"):
                return _owner_for_ue5_path(rel_path.removeprefix("ue5-project/Project54/Source/Project54/"))
            return "fps-gameplay-programmer"

        scanned = 0
        for target in scan_targets:
            files = [target] if target.is_file() else [p for p in target.rglob("*") if p.is_file()]
            for p in files:
                if p.suffix.lower() in {".png", ".jpg", ".pyc", ".obj", ".lib", ".exe", ".zip"}:
                    continue
                scanned += 1
                rel = p.relative_to(self.root).as_posix()
                owner = owner_for_rel(rel)
                text = p.read_text(encoding="utf-8", errors="replace")
                for lineno, line in enumerate(text.splitlines(), start=1):
                    if legacy_4digit_re.search(line):
                        self.add(
                            cid, "P0", f"Forbidden 4-digit legacy trademark string in {rel}:{lineno}",
                            rel, line.strip(), owner,
                        )
                    if forbidden_chars_re.search(line):
                        self.add(
                            cid, "P0", f"Forbidden 2011 copyrighted character name in {rel}:{lineno}",
                            rel, line.strip(), owner,
                        )
                    if third_party_studio_re.search(line) and not negative_ctx_re.search(line):
                        self.add(
                            cid, "P0", f"Unjustified third-party studio trademark reference in {rel}:{lineno}",
                            rel, line.strip(), owner,
                        )
                    m_paid = paid_tool_re.search(line)
                    if m_paid:
                        is_neg = bool(negative_ctx_re.search(line)) or ("prohibited_sources" in text and "Paid Commercial Libraries" in line)
                        if not is_neg:
                            self.add(
                                cid, "P0", f"Paid software/library recommendation in {rel}:{lineno}",
                                rel, f"Matched '{m_paid.group(0)}' -> {line.strip()}",
                                owner,
                            )

        self.metrics["wave_b_ip_cost_files_scanned"] = scanned
        self._finalize(cid)

    # -------------------------------------------------------------------------
    # Runner & Console Summary
    # -------------------------------------------------------------------------
    def run_all(self) -> int:
        self.run_wb1_pairing_and_uht()
        self.run_wb2_no_stubs_and_ue55_api()
        self.run_wb3_build_cs_and_uproject()
        self.run_wb4_ini_and_vfx_budgets()
        self.run_wb5_audio_callouts_and_comfort()
        self.run_wb6_ip_and_zero_cost()

        p0s = [f for f in self.findings if f.severity == "P0"]
        p1s = [f for f in self.findings if f.severity == "P1"]
        p2s = [f for f in self.findings if f.severity == "P2"]

        print("=" * 92)
        print("PROJECT: 54 — WAVE B AUTOMATED UE5.5 SOURCE & CONTRACT VALIDATOR")
        print("=" * 92)
        for k, status in self.check_status.items():
            print(f"  [{k:18s}] {status}")
        print("-" * 92)
        for k, v in self.metrics.items():
            print(f"  {k:32s}: {v}")
        print("-" * 92)
        print(f"  Findings -> P0: {len(p0s)} | P1: {len(p1s)} | P2: {len(p2s)} | Total P0+P1: {len(p0s) + len(p1s)}")
        print("-" * 92)

        for label, bucket in (("P0 BLOCKERS", p0s), ("P1 MAJOR", p1s), ("P2 MINOR", p2s)):
            if not bucket:
                continue
            print(f"\n### {label} ({len(bucket)})")
            for idx, f in enumerate(bucket, start=1):
                print(f"  {idx}. [{f.check_id}] {f.title}")
                print(f"     File  : {f.file_path}")
                print(f"     Owner : {f.owner}")
                print(f"     Detail: {f.detail}")

        print("\n" + "=" * 92)
        if p0s or p1s:
            print("VERDICT: HOLD — FIX P0/P1 BLOCKERS BEFORE ADVANCING")
            print("=" * 92)
            return 1
        print("VERDICT: PASS")
        print("=" * 92)
        return 0


def main() -> int:
    auditor = WaveBUE5Auditor(REPO_ROOT)
    return auditor.run_all()


if __name__ == "__main__":
    sys.exit(main())
