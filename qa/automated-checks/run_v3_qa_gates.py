#!/usr/bin/env python3
"""
Project: 54 — Master 15-Gate V3 Automated QA & Anti-Inflation Validator
========================================================================
Owner: fps-qa-performance-auditor (MythForge Interactive)

Unifies Legacy CHECK_1..10 (via run_all_10_qa_gates.py) PLUS 5 V3 Hard Gates:
  [CHECK_1 .. CHECK_10] Master 10-Gate Contracts, UE5.5 C++, Campaign & Wave C.1
  [CHECK_11]            Zero Procedural Hero Asset Gate (AST bmesh/primitive ban +
                        art-pipeline/ASSET_PROVENANCE.json sha256 & origin_type)
  [CHECK_12]            Commercial License, $0 Budget & IP Clean-Room Gate (bans
                        Hunyuan3D, nvdiffrast, RMBG-1.4/2.0, CC-BY-NC/ND/SA,
                        MetaHuman/Quixel in godot-v2/, git-tracked .fbx, paid tools,
                        and 2011 trademark strings)
  [CHECK_13]            Live Cloud Tesla T4 Vulkan Telemetry Gate (FPS >= 60 or >= 55
                        in 3a_gate, 1% low >= 50, VRAM <= 4.8GB, DrawCalls <= 1500,
                        PCK <= 450MB, NVIDIA Vulkan, render_width >= 1280 — rejects 960x540!)
  [CHECK_14]            6-Crop 1:1 Contact Sheet & Pixel Sanity Gate (closeup_contact_sheet.png
                        + metrics.json exist, 0 DARK_CRUSH_FAIL, 0 WHITE_CLIP_FAIL)
  [CHECK_15]            Runtime Tactical Playability & Comfort Gate (zero_hud_clean=true
                        default, 0 arcade hitmarker active by default, TacticalAIKernel
                        wired into native core, 5 Comfort controls incl. FOV 75-110,
                        and h264_nvenc WebCodecs enabled on /ws)

Phases:
  --phase v3_0_foundation : Enforces CHECK_1..12 as P0/P1 blockers (Exit 0 when clean);
                            runs CHECK_13..15 in transparent readiness-audit mode (P2).
  --phase 3a_gate         : Enforces CHECK_1..14 as P0/P1 blockers (incl. all 12 Phase 3A
                            Hero IDs, Tesla T4 Vulkan telemetry >=55 FPS & >=1280px,
                            and 6-Crop contact sheet pixel sanity); CHECK_15 advisory.
  --phase 3b_gate         : Enforces ALL CHECK_1..15 as P0/P1 blockers (>=60 FPS, full
                            playable TacticalAIKernel, Zero-HUD, 5 Comfort, NVENC WebCodecs).

Exit Codes:
  0 -> VERDICT: PASS (0 P0 Blockers AND 0 P1 Major)
  1 -> VERDICT: HOLD (Fix P0/P1 Blockers First)
"""

from __future__ import annotations

import argparse
import ast
import json
import py_compile
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO_ROOT = Path(__file__).resolve().parents[2]

ALLOWED_ORIGIN_TYPES: Set[str] = {
    "photogrammetry_scan",
    "verified_3d_library",
    "ai_reconstructed_retopo_baked",
    "mpfb2_cc0_cloth_sim",
}

DISALLOWED_AI_3D_CATEGORIES: Set[str] = {
    "weapon_1p",
    "character_1p",
    "character_3p",
    "human_face_or_hands",
}

ALLOWED_PRIMITIVE_HELPER_PREFIXES: Tuple[str, ...] = (
    "build_collision_",
    "create_collision_",
    "make_collision_",
    "build_proxy_collider_",
    "build_navmesh_",
    "create_trigger_",
    "build_trigger_",
    "create_light_",
    "create_camera_",
    "build_occluder_",
    "create_reflection_probe_",
)

HERO_NAME_KEYWORDS: Tuple[str, ...] = (
    "hero",
    "weapon",
    "gun",
    "rifle",
    "smg",
    "mosin",
    "sten",
    "ppsh",
    "mat49",
    "mas36",
    "hand",
    "arm",
    "sleeve",
    "soldier",
    "human",
    "char",
    "body",
    "head",
    "face",
    "helmet",
    "uniform",
    "vehicle",
    "greyhound",
    "m8_",
    "sandbag",
    "bunker",
    "rubble",
    "stump",
    "banyan",
    "tree",
    "radio",
    "ee8",
    "lantern",
    "grenade",
    "crate",
    "flag",
    "prop",
    "barrel",
    "barricade",
    "breach",
)

SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


@dataclass
class Finding:
    gate: str
    severity: str  # P0, P1, P2
    title: str
    file_path: str
    detail: str
    owner: str


# =============================================================================
# AST Scanner for CHECK_11 (Zero Procedural Hero Asset Gate)
# =============================================================================
class ProceduralHeroASTVisitor(ast.NodeVisitor):
    """Detects bmesh.ops.create_* and bpy.ops.mesh.primitive_* calls inside V3 Python scripts."""

    def __init__(self, filename: str) -> None:
        self.filename = filename
        self.func_stack: List[str] = []
        self.bmesh_ops_aliases: Set[str] = set()
        self.bpy_mesh_ops_aliases: Set[str] = set()
        self.direct_banned_imports: Dict[str, str] = {}
        self.violations: List[Tuple[int, str, str]] = []  # (lineno, func_name, call_expr)

    def _current_scope(self) -> str:
        return self.func_stack[-1] if self.func_stack else "<module>"

    def _is_allowed_utility_scope(self, scope: str) -> bool:
        low = scope.lower()
        return any(low.startswith(pref) for pref in ALLOWED_PRIMITIVE_HELPER_PREFIXES)

    def _dotted_name(self, node: ast.AST) -> str:
        parts: List[str] = []
        cur: Optional[ast.AST] = node
        while isinstance(cur, ast.Attribute):
            parts.append(cur.attr)
            cur = cur.value
        if isinstance(cur, ast.Name):
            parts.append(cur.id)
        return ".".join(reversed(parts))

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        mod = node.module or ""
        for alias in node.names:
            asname = alias.asname or alias.name
            if mod == "bmesh" and alias.name == "ops":
                self.bmesh_ops_aliases.add(asname)
            elif mod == "bmesh.ops" and alias.name.startswith("create_"):
                self.direct_banned_imports[asname] = f"bmesh.ops.{alias.name}"
            elif mod == "bpy.ops" and alias.name == "mesh":
                self.bpy_mesh_ops_aliases.add(asname)
            elif mod == "bpy.ops.mesh" and alias.name.startswith("primitive_"):
                self.direct_banned_imports[asname] = f"bpy.ops.mesh.{alias.name}"
        self.generic_visit(node)

    def visit_Assign(self, node: ast.Assign) -> None:
        rhs = self._dotted_name(node.value)
        if rhs == "bmesh.ops":
            for tgt in node.targets:
                if isinstance(tgt, ast.Name):
                    self.bmesh_ops_aliases.add(tgt.id)
        elif rhs == "bpy.ops.mesh":
            for tgt in node.targets:
                if isinstance(tgt, ast.Name):
                    self.bpy_mesh_ops_aliases.add(tgt.id)
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.func_stack.append(node.name)
        self.generic_visit(node)
        self.func_stack.pop()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self.func_stack.append(node.name)
        self.generic_visit(node)
        self.func_stack.pop()

    def visit_Call(self, node: ast.Call) -> None:
        dotted = self._dotted_name(node.func)
        matched_expr: Optional[str] = None

        if dotted.startswith("bmesh.ops.create_"):
            matched_expr = dotted
        elif dotted.startswith("bpy.ops.mesh.primitive_"):
            matched_expr = dotted
        elif isinstance(node.func, ast.Name) and node.func.id in self.direct_banned_imports:
            matched_expr = self.direct_banned_imports[node.func.id]
        elif isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
            base = node.func.value.id
            attr = node.func.attr
            if base in self.bmesh_ops_aliases and attr.startswith("create_"):
                matched_expr = f"{base}.{attr} (alias of bmesh.ops.{attr})"
            elif base in self.bpy_mesh_ops_aliases and attr.startswith("primitive_"):
                matched_expr = f"{base}.{attr} (alias of bpy.ops.mesh.{attr})"
        elif dotted == "getattr" and len(node.args) >= 2:
            target = self._dotted_name(node.args[0])
            attr_node = node.args[1]
            if isinstance(attr_node, ast.Constant) and isinstance(attr_node.value, str):
                attr_val = attr_node.value
                if (target == "bmesh.ops" or target in self.bmesh_ops_aliases) and attr_val.startswith("create_"):
                    matched_expr = f"getattr({target}, '{attr_val}')"
                elif (target == "bpy.ops.mesh" or target in self.bpy_mesh_ops_aliases) and attr_val.startswith("primitive_"):
                    matched_expr = f"getattr({target}, '{attr_val}')"

        if matched_expr is not None:
            scope = self._current_scope()
            if not self._is_allowed_utility_scope(scope):
                self.violations.append((node.lineno, scope, matched_expr))

        self.generic_visit(node)


def scan_python_source_for_procedural_heroes(src: str, filename: str) -> List[Tuple[int, str, str]]:
    tree = ast.parse(src, filename=filename)
    visitor = ProceduralHeroASTVisitor(filename)
    visitor.visit(tree)
    return visitor.violations


# =============================================================================
# Master 15-Gate V3 Auditor
# =============================================================================
class MasterV3QAAuditor:
    def __init__(
        self,
        root: Path,
        phase: str = "v3_0_foundation",
        telemetry_path: Optional[Path] = None,
        contact_sheet_path: Optional[Path] = None,
        crop_metrics_path: Optional[Path] = None,
        skip_legacy_10: bool = False,
        strict_all: bool = False,
    ) -> None:
        self.root = root
        self.phase = phase
        self.telemetry_path = telemetry_path
        self.contact_sheet_path = contact_sheet_path
        self.crop_metrics_path = crop_metrics_path
        self.skip_legacy_10 = skip_legacy_10
        self.strict_all = strict_all
        self.findings: List[Finding] = []
        self.gate_status: Dict[str, str] = {}
        self.metrics: Dict[str, Any] = {"phase": phase}

    def add(
        self,
        gate: str,
        severity: str,
        title: str,
        file_path: str,
        detail: str,
        owner: str,
    ) -> None:
        self.findings.append(
            Finding(
                gate=gate,
                severity=severity,
                title=title,
                file_path=file_path,
                detail=detail,
                owner=owner,
            )
        )

    def _gate_severity(self, min_blocking_phase: str, base_sev: str = "P0") -> str:
        """Return blocking severity (P0/P1) when active phase >= min_blocking_phase, else P2 advisory."""
        if self.strict_all:
            return base_sev
        order = {"v3_0_foundation": 0, "3a_gate": 1, "3b_gate": 2}
        if order.get(self.phase, 0) >= order.get(min_blocking_phase, 0):
            return base_sev
        return "P2"

    # -------------------------------------------------------------------------
    # CHECK_1 .. CHECK_10 (Delegate to Master 10-Gate Validator)
    # -------------------------------------------------------------------------
    def run_checks_1_to_10(self) -> None:
        if self.skip_legacy_10:
            for i in range(1, 11):
                self.gate_status[f"CHECK_{i}"] = "SKIPPED (--skip-legacy-10)"
            return

        rel = "qa/automated-checks/run_all_10_qa_gates.py"
        script_p = self.root / rel
        res = subprocess.run(
            [sys.executable, str(script_p)],
            cwd=str(self.root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        self.metrics["legacy_10_exit_code"] = res.returncode
        out = res.stdout or ""
        err = res.stderr or ""

        for i in range(1, 11):
            cid = f"CHECK_{i}"
            m = re.search(rf"\[{cid}\s*\]\s+(.+)", out)
            self.gate_status[cid] = m.group(1).strip() if m else ("FAIL" if res.returncode != 0 else "PASS")

        if res.returncode != 0:
            self.add(
                "CHECK_1..10",
                "P0",
                f"Legacy Master 10-Gate validator failed (exit={res.returncode})",
                rel,
                (err or out)[-600:].strip(),
                "fps-qa-performance-auditor",
            )

    # -------------------------------------------------------------------------
    # CHECK_11: Zero Procedural Hero Asset Gate (AST + ASSET_PROVENANCE.json)
    # -------------------------------------------------------------------------
    def run_check_11_zero_procedural_hero(self) -> None:
        gate = "CHECK_11"

        # 1. AST-scan all art-pipeline/v3*/**/*.py AND v3-cloud-pipeline/**/*.py scripts
        v3_py_files: List[Path] = []
        art_root = self.root / "art-pipeline"
        if art_root.is_dir():
            for child in sorted(art_root.iterdir()):
                if child.is_dir() and child.name.lower().startswith("v3"):
                    v3_py_files.extend(
                        sorted(
                            p
                            for p in child.rglob("*.py")
                            if "__pycache__" not in p.parts
                        )
                    )
        v3_cloud_root = self.root / "v3-cloud-pipeline"
        if v3_cloud_root.is_dir():
            v3_py_files.extend(
                sorted(
                    p
                    for p in v3_cloud_root.rglob("*.py")
                    if "__pycache__" not in p.parts
                )
            )

        ast_violations = 0
        for py_path in v3_py_files:
            rel = py_path.relative_to(self.root).as_posix()
            try:
                src = py_path.read_text(encoding="utf-8")
                viols = scan_python_source_for_procedural_heroes(src, rel)
                for lineno, scope, call_expr in viols:
                    ast_violations += 1
                    self.add(
                        gate,
                        "P0",
                        f"Procedural Hero Asset primitive ban violated in {rel}:{lineno}",
                        rel,
                        f"Scope '{scope}' calls forbidden primitive builder '{call_expr}'. "
                        "V3 Doctrine strictly bans bmesh.ops.create_* / bpy.ops.mesh.primitive_* for Hero Assets.",
                        "photoreal-tech-artist",
                    )
            except SyntaxError as exc:
                ast_violations += 1
                self.add(
                    gate,
                    "P0",
                    f"Python syntax error in V3 art script {rel}",
                    rel,
                    str(exc),
                    "photoreal-tech-artist",
                )

        # 2. Verify art-pipeline/ASSET_PROVENANCE.json
        prov_rel = "art-pipeline/ASSET_PROVENANCE.json"
        prov_p = self.root / prov_rel
        hero_entries_count = 0
        ai_prop_count = 0
        missing_phase3a_ids: List[str] = []

        if not prov_p.is_file():
            self.add(
                gate,
                "P0",
                "Missing mandatory V3 provenance registry art-pipeline/ASSET_PROVENANCE.json",
                prov_rel,
                "File does not exist",
                "photoreal-tech-artist",
            )
        else:
            try:
                prov = json.loads(prov_p.read_text(encoding="utf-8"))
            except Exception as exc:
                self.add(
                    gate,
                    "P0",
                    "Invalid JSON in art-pipeline/ASSET_PROVENANCE.json",
                    prov_rel,
                    str(exc),
                    "photoreal-tech-artist",
                )
                prov = None

            if isinstance(prov, dict):
                if float(prov.get("budget_usd", 99.0)) != 0.0 or prov.get("commercial_cleared") is not True:
                    self.add(
                        gate,
                        "P0",
                        "ASSET_PROVENANCE.json violates $0.00 / commercial_cleared contract",
                        prov_rel,
                        f"budget_usd={prov.get('budget_usd')}, commercial_cleared={prov.get('commercial_cleared')}",
                        "photoreal-tech-artist",
                    )

                reg_contract = prov.get("registry_contract", {})
                declared_origins = set(reg_contract.get("allowed_origin_types", []))
                if declared_origins != ALLOWED_ORIGIN_TYPES:
                    self.add(
                        gate,
                        "P0",
                        "ASSET_PROVENANCE.json allowed_origin_types drifted from V3 contract",
                        prov_rel,
                        f"Expected {sorted(ALLOWED_ORIGIN_TYPES)}, got {sorted(declared_origins)}",
                        "photoreal-tech-artist",
                    )

                req_3a_raw = prov.get("phase_3a_required_hero_ids", [])
                req_3a_ids = [
                    (item["asset_id"] if isinstance(item, dict) else str(item))
                    for item in req_3a_raw
                ]
                if not req_3a_ids:
                    self.add(
                        gate,
                        "P0",
                        "ASSET_PROVENANCE.json missing phase_3a_required_hero_ids checklist",
                        prov_rel,
                        "phase_3a_required_hero_ids is empty",
                        "photoreal-tech-artist",
                    )

                heroes = prov.get("hero_assets", [])
                if not isinstance(heroes, list):
                    self.add(
                        gate,
                        "P0",
                        "ASSET_PROVENANCE.json hero_assets must be a JSON array",
                        prov_rel,
                        f"type={type(heroes).__name__}",
                        "photoreal-tech-artist",
                    )
                    heroes = []

                hero_entries_count = len(heroes)
                registered_ids: Set[str] = set()
                banned_lic_re = re.compile(
                    r"(CC[- ]BY[- ](NC|ND|SA)|non[- ]commercial|Hunyuan3D|nvdiffrast|RMBG|MetaHuman|Quixel|UE[- ]Only|Paid)",
                    re.I,
                )

                for idx, entry in enumerate(heroes):
                    if not isinstance(entry, dict):
                        self.add(gate, "P0", f"hero_assets[{idx}] is not an object", prov_rel, repr(entry), "photoreal-tech-artist")
                        continue
                    aid = str(entry.get("asset_id", f"hero_assets[{idx}]"))
                    registered_ids.add(aid)

                    origin = str(entry.get("origin_type", ""))
                    if origin not in ALLOWED_ORIGIN_TYPES:
                        self.add(
                            gate,
                            "P0",
                            f"Hero '{aid}' has forbidden or missing origin_type '{origin}'",
                            prov_rel,
                            f"Allowed: {sorted(ALLOWED_ORIGIN_TYPES)}",
                            "photoreal-tech-artist",
                        )

                    sha = str(entry.get("sha256", ""))
                    if not SHA256_RE.match(sha):
                        self.add(
                            gate,
                            "P0",
                            f"Hero '{aid}' has missing or malformed SHA256 checksum",
                            prov_rel,
                            f"sha256='{sha}' (must be 64 hex chars)",
                            "photoreal-tech-artist",
                        )

                    lic = str(entry.get("license", ""))
                    if not lic or banned_lic_re.search(lic) or entry.get("commercial_cleared") is not True:
                        self.add(
                            gate,
                            "P0",
                            f"Hero '{aid}' failed commercial license validation",
                            prov_rel,
                            f"license='{lic}', commercial_cleared={entry.get('commercial_cleared')}",
                            "photoreal-tech-artist",
                        )

                    cat = str(entry.get("category", ""))
                    if origin == "ai_reconstructed_retopo_baked":
                        ai_prop_count += 1
                        if cat in DISALLOWED_AI_3D_CATEGORIES:
                            self.add(
                                gate,
                                "P0",
                                f"Hero '{aid}' illegally uses AI-3D for forbidden category '{cat}'",
                                prov_rel,
                                "V3 Doctrine hard-bans AI Image-to-3D for 1P weapons and human faces/hands/soldiers.",
                                "photoreal-tech-artist",
                            )
                        if entry.get("ai_albedo_discarded") is not True:
                            self.add(
                                gate,
                                "P0",
                                f"Hero '{aid}' (ai_reconstructed_retopo_baked) must set ai_albedo_discarded=true",
                                prov_rel,
                                "All TripoSG props MUST discard AI albedo and re-texture with 4K CC0 PBR.",
                                "photoreal-tech-artist",
                            )

                # Cap on AI-reconstructed organic props
                max_ai = 4 if self.phase == "3a_gate" else 12
                if ai_prop_count > max_ai:
                    self.add(
                        gate,
                        "P0",
                        f"Too many ai_reconstructed_retopo_baked hero props ({ai_prop_count} > max {max_ai})",
                        prov_rel,
                        "V3 Doctrine caps TripoSG props at <=4 in Phase 3A and <=12 across the vertical slice.",
                        "photoreal-tech-artist",
                    )

                missing_phase3a_ids = [hid for hid in req_3a_ids if hid not in registered_ids]
                if missing_phase3a_ids and self.phase in ("3a_gate", "3b_gate"):
                    self.add(
                        gate,
                        "P0",
                        f"Missing {len(missing_phase3a_ids)} mandatory Phase 3A Hero Asset(s) in ASSET_PROVENANCE.json",
                        prov_rel,
                        f"Missing IDs: {missing_phase3a_ids}",
                        "photoreal-tech-artist",
                    )

        self.metrics["c11_v3_ast_scripts_scanned"] = f"{len(v3_py_files)} script(s), {ast_violations} violation(s)"
        self.metrics["c11_provenance_heroes"] = (
            f"{hero_entries_count} registered ({ai_prop_count} AI-retopo), "
            f"{len(missing_phase3a_ids)} Phase-3A IDs pending"
        )

        has_p0 = any(f.gate == gate and f.severity == "P0" for f in self.findings)
        has_p1 = any(f.gate == gate and f.severity == "P1" for f in self.findings)
        if has_p0:
            self.gate_status[gate] = "FAIL (P0 BLOCKER)"
        elif has_p1:
            self.gate_status[gate] = "FAIL (P1 MAJOR)"
        elif self.phase == "v3_0_foundation" and missing_phase3a_ids:
            self.gate_status[gate] = f"PASS (v3_0_foundation: AST clean, {len(missing_phase3a_ids)} Phase-3A IDs queued)"
        else:
            self.gate_status[gate] = "PASS"

    # -------------------------------------------------------------------------
    # CHECK_12: Commercial License, $0 Budget & IP Clean-Room Gate
    # -------------------------------------------------------------------------
    def run_check_12_license_budget_ip_cleanroom(self) -> None:
        gate = "CHECK_12"

        # 1. Verify THIRD_PARTY_LICENSES.md exists
        lic_doc_rel = "THIRD_PARTY_LICENSES.md"
        lic_doc_p = self.root / lic_doc_rel
        if not lic_doc_p.is_file() or lic_doc_p.stat().st_size < 200:
            self.add(
                gate,
                "P0",
                "Missing or empty THIRD_PARTY_LICENSES.md at repository root",
                lic_doc_rel,
                "Commercial Steam clean-room requires THIRD_PARTY_LICENSES.md.",
                "fps-qa-performance-auditor",
            )

        # 2. Check git-tracked raw .fbx files (Mixamo raw .fbx MUST NEVER be in public Git!)
        fbx_files: List[str] = []
        try:
            git_res = subprocess.run(
                ["git", "ls-files"],
                cwd=str(self.root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if git_res.returncode == 0:
                fbx_files = [
                    ln.strip()
                    for ln in git_res.stdout.splitlines()
                    if ln.strip().lower().endswith(".fbx")
                ]
        except Exception:
            fbx_files = []

        for fbx in fbx_files:
            self.add(
                gate,
                "P0",
                f"Raw .fbx file tracked in Git violates Mixamo/V3 Clean-Room rule: {fbx}",
                fbx,
                "Mixamo raw .fbx files must remain strictly in Private Kaggle Dataset / Diversion; only compiled runtime .pck/.glb allowed.",
                "photoreal-tech-artist",
            )

        # 3. Scan art-pipeline/, godot-v2/, cloud-server/, src/, qa/, THIRD_PARTY_LICENSES.md
        # Dynamically assemble legacy 4-digit token so this script never embeds the literal string
        legacy_4digit_re = re.compile(r"\b" + "7" + "554" + r"\b")
        forbidden_chars_re = re.compile(
            r"(Ho[àa]ng\s+[ĐD][ăa]ng\s+B[ìi]nh|L[ưu]u\s+Tr[ọo]ng\s+H[àa]|"
            r"Nguy[ễe]n\s+Th[ếe]\s+Vinh|Ho[àa]ng\s+[ĐD][ăa]ng\s+An)",
            re.IGNORECASE,
        )
        banned_ai_tools_re = re.compile(r"\b(Hunyuan3D|nvdiffrast|RMBG[-_ ]?(1\.4|2\.0))\b", re.IGNORECASE)
        banned_lic_re = re.compile(r"\bCC[- ]BY[- ](NC|ND|SA)\b", re.IGNORECASE)
        epic_godot_re = re.compile(r"\b(MetaHuman|Quixel\s+Bridge|Quixel\s+Megascans)\b", re.IGNORECASE)
        paid_tools_re = re.compile(
            r"\b(Upgrade to Paid Plan|Substance Painter|Substance Designer|"
            r"Autodesk Maya|3ds Max|ZBrush|Marvelous Designer|Adobe Photoshop|"
            r"Boom Library|Pro Sound Effects|Soundly Pro)\b",
            re.IGNORECASE,
        )
        negative_ctx_re = re.compile(
            r"(prohibit|forbid|never|zero|no\s+|without|not\s+|c[ấa]m|kh[ôo]ng|"
            r"veto|ph[ủu]\s+quy[ếe]t|ban\b|banned|0\s+`?nvdiffrast|0\s+nvdiffrast|"
            r"không\s+dùng|từ\s+chối|reject|disallow|excluded)",
            re.IGNORECASE,
        )

        scan_exts = {
            ".py", ".gd", ".tscn", ".godot", ".gdshader", ".hlsl", ".cpp", ".h", ".hpp",
            ".c", ".json", ".md", ".yml", ".yaml", ".html", ".js", ".css", ".ipynb",
            ".txt", ".cmake", ".sh", ".bat",
        }
        skip_dirs = {"__pycache__", "build", "obj", ".git", ".pytest_cache", "node_modules"}
        # Legacy Wave-1 historical QA logs that recorded old prohibition text (flagged P2 housekeeping, not V3 P0)
        legacy_qa_m1_files = {
            "qa/audit-reports/M1-wave3-qa-audit.md",
            "qa/milestone-signoffs.md",
            "qa/automated-checks/validate_project54_contracts.py",
        }

        targets: List[Path] = []
        if lic_doc_p.is_file():
            targets.append(lic_doc_p)
        for d in ("art-pipeline", "godot-v2", "cloud-server", "src", "qa"):
            base = self.root / d
            if not base.is_dir():
                continue
            for p in sorted(base.rglob("*")):
                if not p.is_file():
                    continue
                if any(part in skip_dirs for part in p.parts):
                    continue
                if p.suffix.lower() not in scan_exts and p.name not in ("CMakeLists.txt", "Dockerfile.gpu"):
                    continue
                targets.append(p)

        files_scanned = 0
        p0_hits = 0

        def _owner_for(rel: str) -> str:
            if rel.startswith("art-pipeline/"):
                return "photoreal-tech-artist"
            if rel.startswith("godot-v2/"):
                return "fps-gameplay-programmer"
            if rel.startswith("cloud-server/"):
                return "project54-cloud-producer"
            if rel.startswith("src/ai/"):
                return "tactical-ai-programmer"
            if rel.startswith("src/"):
                return "fps-gameplay-programmer"
            return "fps-qa-performance-auditor"

        for p in targets:
            rel = p.relative_to(self.root).as_posix()
            files_scanned += 1
            is_qa_validator = rel.startswith("qa/automated-checks/") and rel.endswith(".py")
            is_md = p.suffix.lower() == ".md"
            is_godot_or_v3 = rel.startswith(("godot-v2/", "art-pipeline/v3"))
            owner = _owner_for(rel)

            text = p.read_text(encoding="utf-8", errors="replace")

            # Special structured check for JSON prohibited_licenses arrays (e.g. megascans-import-manifest.json)
            in_prohibited_json_block = False
            for lineno, line in enumerate(text.splitlines(), start=1):
                stripped = line.strip()
                if p.suffix.lower() == ".json":
                    if re.search(r'"(prohibited|banned|disallowed)_', stripped, re.I):
                        in_prohibited_json_block = True
                    elif in_prohibited_json_block and ("]" in stripped or "}" in stripped):
                        in_prohibited_json_block = False

                is_neg_md = is_md and bool(negative_ctx_re.search(line))

                # A. Banned AI / non-commercial graphics tools (Hunyuan3D, nvdiffrast, RMBG-1.4/2.0)
                if not is_qa_validator and not in_prohibited_json_block:
                    m_ai = banned_ai_tools_re.search(line)
                    if m_ai and not is_neg_md:
                        # Allow explicitly annotated ban-table rows in V3 master plan
                        if not (rel == "art-pipeline/V3-PHOTOREAL-REFORM-MASTER-PLAN.md" and stripped.startswith("|")):
                            p0_hits += 1
                            self.add(
                                gate,
                                "P0",
                                f"Banned non-commercial/region-restricted tool '{m_ai.group(0)}' in {rel}:{lineno}",
                                rel,
                                stripped[:200],
                                owner,
                            )

                # B. Banned non-commercial / viral licenses (CC-BY-NC, CC-BY-ND, CC-BY-SA)
                if not is_qa_validator and not in_prohibited_json_block:
                    m_lic = banned_lic_re.search(line)
                    if m_lic and not is_neg_md:
                        if not (rel == "art-pipeline/V3-PHOTOREAL-REFORM-MASTER-PLAN.md" and stripped.startswith("|")):
                            p0_hits += 1
                            self.add(
                                gate,
                                "P0",
                                f"Banned license '{m_lic.group(0)}' in {rel}:{lineno}",
                                rel,
                                stripped[:200],
                                owner,
                            )

                # C. Epic EULA Clean-Room inside godot-v2/ and art-pipeline/v3*/
                if is_godot_or_v3:
                    m_epic = epic_godot_re.search(line)
                    if m_epic and not is_neg_md:
                        p0_hits += 1
                        self.add(
                            gate,
                            "P0",
                            f"Epic EULA violation: '{m_epic.group(0)}' referenced inside Godot/V3 tree at {rel}:{lineno}",
                            rel,
                            stripped[:200],
                            owner,
                        )

                # D. Paid software / AWS Paid Plan upgrades
                if not is_qa_validator:
                    m_paid = paid_tools_re.search(line)
                    if m_paid and not is_neg_md:
                        p0_hits += 1
                        self.add(
                            gate,
                            "P0",
                            f"Paid software / plan violation '{m_paid.group(0)}' in {rel}:{lineno}",
                            rel,
                            stripped[:200],
                            owner,
                        )

                # E. Commercial IP Clean-Room (2011 copyrighted character names & literal 4-digit trademark)
                if not is_qa_validator:
                    m_char = forbidden_chars_re.search(line)
                    if m_char:
                        p0_hits += 1
                        self.add(
                            gate,
                            "P0",
                            f"Copyrighted 2011 character name '{m_char.group(0)}' in {rel}:{lineno}",
                            rel,
                            stripped[:200],
                            owner,
                        )

                if legacy_4digit_re.search(line):
                    if rel in legacy_qa_m1_files:
                        self.add(
                            gate,
                            "P2",
                            f"Legacy M1 QA note contains literal 4-digit token in {rel}:{lineno}",
                            rel,
                            "Historical M1 QA record only (outside shipping assets/code).",
                            "fps-qa-performance-auditor",
                        )
                    else:
                        p0_hits += 1
                        self.add(
                            gate,
                            "P0",
                            f"Forbidden literal 2011 trademark token in {rel}:{lineno}",
                            rel,
                            stripped[:200],
                            owner,
                        )

        self.metrics["c12_cleanroom_scan"] = f"{files_scanned} files scanned, {len(fbx_files)} git .fbx, {p0_hits} P0 hits"
        has_p0 = any(f.gate == gate and f.severity == "P0" for f in self.findings)
        self.gate_status[gate] = "FAIL (P0 BLOCKER)" if has_p0 else "PASS"

    # -------------------------------------------------------------------------
    # CHECK_13: Live Cloud Tesla T4 Vulkan Telemetry Gate
    # -------------------------------------------------------------------------
    def _parse_project_godot_render_res(self) -> Tuple[int, int, float, int, int]:
        pg_p = self.root / "godot-v2/project.godot"
        if not pg_p.is_file():
            return 0, 0, 0.0, 0, 0
        txt = pg_p.read_text(encoding="utf-8", errors="replace")
        m_w = re.search(r"window/size/viewport_width\s*=\s*(\d+)", txt)
        m_h = re.search(r"window/size/viewport_height\s*=\s*(\d+)", txt)
        m_s = re.search(r"scaling_3d/scale\s*=\s*([\d.]+)", txt)
        vw = int(m_w.group(1)) if m_w else 1280
        vh = int(m_h.group(1)) if m_h else 720
        sc = float(m_s.group(1)) if m_s else 1.0
        return vw, vh, sc, int(round(vw * sc)), int(round(vh * sc))

    def _discover_v3_telemetry(self) -> Optional[Path]:
        if self.telemetry_path is not None:
            return self.telemetry_path
        ev_root = self.root / "qa/cloud-evidence"
        if not ev_root.is_dir():
            return None
        candidates = sorted(
            [
                p
                for p in ev_root.rglob("*.json")
                if any(part.lower().startswith("v3") for part in p.relative_to(ev_root).parts)
                and any(k in p.name.lower() for k in ("vulkan", "telemetry"))
            ],
            reverse=True,
        )
        return candidates[0] if candidates else None

    def run_check_13_vulkan_telemetry(self) -> None:
        gate = "CHECK_13"
        sev = self._gate_severity("3a_gate", "P0")
        min_fps = 55.0 if self.phase == "3a_gate" else 60.0

        # 1. Inspect godot-v2/project.godot effective render resolution (catch 960x540 bug!)
        vw, vh, scale, eff_w, eff_h = self._parse_project_godot_render_res()
        self.metrics["c13_project_godot_render"] = f"viewport={vw}x{vh} * scale={scale:.2f} -> {eff_w}x{eff_h}"
        if eff_w < 1280:
            self.add(
                gate,
                sev,
                f"godot-v2/project.godot effective render_width={eff_w} ({eff_w}x{eff_h}) < 1280px minimum!",
                "godot-v2/project.godot",
                f"viewport={vw}x{vh}, scaling_3d/scale={scale}. V3 strictly rejects 960x540 downscaling; set scaling_3d/scale=1.0 at 1280x720 (or 1080p FSR2 >=0.77).",
                "photoreal-tech-artist",
            )

        # 2. Inspect Live Cloud Tesla T4 Vulkan Telemetry JSON
        tel_p = self._discover_v3_telemetry()
        if tel_p is None or not tel_p.is_file():
            self.metrics["c13_vulkan_telemetry"] = "PENDING (no V3 Tesla T4 Vulkan telemetry JSON yet)"
            self.add(
                gate,
                sev,
                "Missing Live Cloud Tesla T4 Vulkan telemetry JSON (qa/cloud-evidence/v3*/vulkan_telemetry.json)",
                str(tel_p) if tel_p else "qa/cloud-evidence/v3*/vulkan_telemetry.json",
                "Offline Cycles telemetry cannot substitute for real-time Godot 4.4.1 Forward+ Vulkan telemetry on NVIDIA Tesla T4.",
                "project54-cloud-producer",
            )
        else:
            rel = tel_p.relative_to(self.root).as_posix() if tel_p.is_relative_to(self.root) else str(tel_p)
            try:
                tel = json.loads(tel_p.read_text(encoding="utf-8"))
            except Exception as exc:
                self.add(gate, sev, f"Invalid JSON in Vulkan telemetry {rel}", rel, str(exc), "project54-cloud-producer")
                tel = None

            if isinstance(tel, dict):
                avg_fps = float(tel.get("avg_fps", tel.get("fps_avg", 0.0)))
                low_1pct = float(tel.get("fps_1pct_low", tel.get("low_1pct_fps", 0.0)))
                vram_gb = float(tel.get("peak_vram_gb", 99.0))
                draw_calls = int(tel.get("draw_calls", 99999))
                pck_mb = float(tel.get("pck_mb", 9999.0))
                gpu_vendor = str(tel.get("gpu_vendor", ""))
                backend = str(tel.get("backend", ""))
                render_w = int(tel.get("render_width", 0))
                render_h = int(tel.get("render_height", 0))

                self.metrics["c13_vulkan_telemetry"] = (
                    f"fps={avg_fps:.1f} (1%low={low_1pct:.1f}), vram={vram_gb:.2f}GB, "
                    f"dc={draw_calls}, pck={pck_mb:.1f}MB, {gpu_vendor}/{backend} @ {render_w}x{render_h}"
                )

                checks = [
                    (avg_fps >= min_fps, f"avg_fps={avg_fps:.1f} < {min_fps:.1f} ({self.phase})"),
                    (low_1pct >= 50.0, f"fps_1pct_low={low_1pct:.1f} < 50.0"),
                    (vram_gb <= 4.8, f"peak_vram_gb={vram_gb:.2f} > 4.8 GB hard ceiling"),
                    (draw_calls <= 1500, f"draw_calls={draw_calls} > 1500 ceiling"),
                    (pck_mb <= 450.0, f"pck_mb={pck_mb:.1f} > 450 MB Colab ceiling"),
                    ("nvidia" in gpu_vendor.lower(), f"gpu_vendor='{gpu_vendor}' != NVIDIA"),
                    ("vulkan" in backend.lower(), f"backend='{backend}' != Vulkan"),
                    (render_w >= 1280, f"render_width={render_w} ({render_w}x{render_h}) < 1280 (960x540 rejected!)"),
                ]
                for ok, msg in checks:
                    if not ok:
                        self.add(gate, sev, f"Vulkan telemetry violation: {msg}", rel, msg, "project54-cloud-producer")

                if self.phase == "3a_gate" and pck_mb > 180.0 and pck_mb <= 450.0:
                    self.add(
                        gate,
                        "P1",
                        f"Phase 3A diorama pck_mb={pck_mb:.1f} MB exceeds <=180 MB Phase 3A target",
                        rel,
                        "Keep Phase 3A diorama <=180 MB so Phase 3B vertical slice stays <=450 MB.",
                        "photoreal-tech-artist",
                    )

        has_p0 = any(f.gate == gate and f.severity == "P0" for f in self.findings)
        has_p1 = any(f.gate == gate and f.severity == "P1" for f in self.findings)
        has_p2 = any(f.gate == gate and f.severity == "P2" for f in self.findings)
        if has_p0:
            self.gate_status[gate] = "FAIL (P0 BLOCKER)"
        elif has_p1:
            self.gate_status[gate] = "FAIL (P1 MAJOR)"
        elif has_p2:
            self.gate_status[gate] = "PENDING (v3_0_foundation audit — P0 enforced at 3a_gate)"
        else:
            self.gate_status[gate] = "PASS"

    # -------------------------------------------------------------------------
    # CHECK_14: 6-Crop 1:1 Contact Sheet & Pixel Sanity Gate
    # -------------------------------------------------------------------------
    def _discover_v3_contact_sheet(self) -> Tuple[Optional[Path], Optional[Path]]:
        cs = self.contact_sheet_path
        mj = self.crop_metrics_path
        if cs is not None or mj is not None:
            return cs, mj
        crops_root = self.root / "qa/realism-eval/crops"
        if not crops_root.is_dir():
            return None, None
        v3_dirs = sorted(
            [d for d in crops_root.iterdir() if d.is_dir() and d.name.lower().startswith("v3")],
            reverse=True,
        )
        for d in v3_dirs:
            c_cand = d / "closeup_contact_sheet.png"
            m_cand = d / "metrics.json"
            if not c_cand.is_file():
                pngs = sorted(d.glob("*contact_sheet*.png"))
                c_cand = pngs[0] if pngs else c_cand
            if not m_cand.is_file():
                jsons = sorted(d.glob("*metrics*.json"))
                m_cand = jsons[0] if jsons else m_cand
            if c_cand.is_file() or m_cand.is_file():
                return c_cand, m_cand
        return None, None

    def run_check_14_contact_sheet_pixel_sanity(self) -> None:
        gate = "CHECK_14"

        # 1. Always verify generator script exists & compiles cleanly (P0 in ALL phases)
        gen_rel = "qa/realism-eval/generate_6crop_contact_sheet.py"
        gen_p = self.root / gen_rel
        if not gen_p.is_file():
            self.add(
                gate,
                "P0",
                "Missing mandatory 6-Crop Contact Sheet generator script",
                gen_rel,
                "File does not exist",
                "fps-qa-performance-auditor",
            )
        else:
            try:
                py_compile.compile(str(gen_p), doraise=True)
            except py_compile.PyCompileError as exc:
                self.add(
                    gate,
                    "P0",
                    "py_compile failed on generate_6crop_contact_sheet.py",
                    gen_rel,
                    str(exc),
                    "fps-qa-performance-auditor",
                )

        # Record baseline V2-6b proof if present
        base_m = self.root / "qa/realism-eval/crops/baseline-v2-6b/shot1_6crop_metrics.json"
        if base_m.is_file():
            try:
                bm = json.loads(base_m.read_text(encoding="utf-8"))
                bs = bm.get("summary", {})
                self.metrics["c14_baseline_v2_6b_proof"] = (
                    f"status={bs.get('overall_pixel_sanity')}, "
                    f"plastic_warn={bs.get('smooth_plastic_warn_count')}/6, "
                    f"severe_smear={bs.get('severe_blur_or_plastic_smear_count')}/6"
                )
            except Exception:
                pass

        # 2. Verify V3 closeup_contact_sheet.png + metrics.json
        explicit_override = self.contact_sheet_path is not None or self.crop_metrics_path is not None
        sev = "P0" if explicit_override else self._gate_severity("3a_gate", "P0")
        cs_p, mj_p = self._discover_v3_contact_sheet()

        if cs_p is None or not cs_p.is_file() or mj_p is None or not mj_p.is_file():
            self.metrics["c14_v3_contact_sheet"] = "PENDING (no V3 closeup_contact_sheet.png + metrics.json yet)"
            self.add(
                gate,
                sev,
                "Missing V3 6-Crop closeup_contact_sheet.png and/or metrics.json",
                "qa/realism-eval/crops/v3*/{closeup_contact_sheet.png,metrics.json}",
                "Run generate_6crop_contact_sheet.py on Phase 3A Vulkan capture before Gate 3A.",
                "photoreal-tech-artist",
            )
        else:
            cs_rel = cs_p.relative_to(self.root).as_posix() if cs_p.is_relative_to(self.root) else str(cs_p)
            mj_rel = mj_p.relative_to(self.root).as_posix() if mj_p.is_relative_to(self.root) else str(mj_p)
            if cs_p.stat().st_size < 16384:
                self.add(gate, sev, "Contact sheet PNG is suspiciously tiny/corrupt", cs_rel, f"bytes={cs_p.stat().st_size}", "photoreal-tech-artist")
            try:
                data = json.loads(mj_p.read_text(encoding="utf-8"))
                summary = data.get("summary", {})
                crops = data.get("crops", [])
                dark_fail = int(summary.get("dark_crush_fail_count", 0))
                white_fail = int(summary.get("white_clip_fail_count", 0))
                plastic_warn = int(summary.get("smooth_plastic_warn_count", 0))
                severe_smear = int(summary.get("severe_blur_or_plastic_smear_count", 0))

                self.metrics["c14_v3_contact_sheet"] = (
                    f"crops={len(crops)}, DARK_CRUSH_FAIL={dark_fail}, "
                    f"WHITE_CLIP_FAIL={white_fail}, PLASTIC_WARN={plastic_warn}, SEVERE_SMEAR={severe_smear}"
                )

                if len(crops) != 6:
                    self.add(gate, sev, f"Contact sheet metrics must contain exactly 6 crops (got {len(crops)})", mj_rel, "Incomplete 6-crop contact sheet.", "photoreal-tech-artist")
                if dark_fail > 0:
                    self.add(gate, sev, f"Pixel sanity DARK_CRUSH_FAIL on {dark_fail} crop(s)", mj_rel, f"Failed crops: {summary.get('failed_crops')}", "photoreal-tech-artist")
                if white_fail > 0:
                    self.add(gate, sev, f"Pixel sanity WHITE_CLIP_FAIL on {white_fail} crop(s)", mj_rel, f"Failed crops: {summary.get('failed_crops')}", "photoreal-tech-artist")
                if severe_smear > 0 and (self.phase in ("3a_gate", "3b_gate") or explicit_override):
                    self.add(
                        gate,
                        "P1",
                        f"Severe blur / plastic smear detected on {severe_smear} crop(s) (laplacian < 120 & <0.12x concept)",
                        mj_rel,
                        "Check Bodycam 6.4mm sensor (disable 36mm DoF blur) and micro-normal sharpness.",
                        "photoreal-tech-artist",
                    )
            except Exception as exc:
                self.add(gate, sev, f"Invalid JSON in 6-crop metrics {mj_rel}", mj_rel, str(exc), "photoreal-tech-artist")

        has_p0 = any(f.gate == gate and f.severity == "P0" for f in self.findings)
        has_p1 = any(f.gate == gate and f.severity == "P1" for f in self.findings)
        has_p2 = any(f.gate == gate and f.severity == "P2" for f in self.findings)
        if has_p0:
            self.gate_status[gate] = "FAIL (P0 BLOCKER)"
        elif has_p1:
            self.gate_status[gate] = "FAIL (P1 MAJOR)"
        elif has_p2:
            self.gate_status[gate] = "PENDING (v3_0_foundation: generator verified, Phase-3A capture queued)"
        else:
            self.gate_status[gate] = "PASS"

    # -------------------------------------------------------------------------
    # CHECK_15: Runtime Tactical Playability & Comfort Gate
    # -------------------------------------------------------------------------
    def run_check_15_runtime_playability_and_comfort(self) -> None:
        gate = "CHECK_15"
        sev = self._gate_severity("3b_gate", "P0")

        main_gd_rel = "godot-v2/scripts/MainGame.gd"
        launcher_rel = "cloud-server/v2/launch_godot_cloud.py"
        client_rel = "cloud-server/client/index.html"

        main_gd = (self.root / main_gd_rel).read_text(encoding="utf-8", errors="replace") if (self.root / main_gd_rel).is_file() else ""
        launcher = (self.root / launcher_rel).read_text(encoding="utf-8", errors="replace") if (self.root / launcher_rel).is_file() else ""
        client_html = (self.root / client_rel).read_text(encoding="utf-8", errors="replace") if (self.root / client_rel).is_file() else ""

        passed_subchecks = 0
        total_subchecks = 5

        # 1. zero_hud_clean defaults to true
        has_zero_hud_default = bool(re.search(r"var\s+zero_hud_clean\s*:\s*bool\s*=\s*true\b", main_gd))
        if has_zero_hud_default:
            passed_subchecks += 1
        else:
            self.add(
                gate,
                sev,
                "zero_hud_clean does not default to true in MainGame.gd",
                main_gd_rel,
                "V3 Doctrine requires `var zero_hud_clean: bool = true` (true Diegetic Zero-HUD default).",
                "spatial-audio-ux-director",
            )

        # 2. Zero arcade hitmarker active by default
        arcade_hitmarker_in_client = bool(
            re.search(r"id\s*=\s*['\"]hitmarker['\"]", client_html, re.I)
            and not re.search(r"hitmarker_enabled\s*=\s*false|arcade_hitmarker\s*=\s*false", main_gd + "\n" + client_html, re.I)
        )
        hitmarker_forced_on_gd = bool(
            re.search(r"hit_marker_timer\s*=\s*0\.[1-9]", main_gd)
            and not re.search(r"arcade_hitmarker_enabled\s*:\s*bool\s*=\s*false", main_gd)
        )
        if not arcade_hitmarker_in_client and not hitmarker_forced_on_gd:
            passed_subchecks += 1
        else:
            self.add(
                gate,
                sev,
                "Arcade hitmarker is still active by default in runtime/client",
                f"{main_gd_rel} <-> {client_rel}",
                "Remove arcade hitmarker flash by default (Zero-HUD Diegetic V3 standard).",
                "spatial-audio-ux-director",
            )

        # 3. TacticalAIKernel wired into native core / GDExtension (not isolated in src/ai/core/)
        wired_ai_roots = [
            self.root / "src/gdextension",
            self.root / "cloud-server/native",
            self.root / "godot-v2",
        ]
        ai_wired_hits: List[str] = []
        for wroot in wired_ai_roots:
            if not wroot.is_dir():
                continue
            for p in wroot.rglob("*"):
                if not p.is_file() or p.suffix.lower() not in (".cpp", ".h", ".hpp", ".gd", ".py", ".cmake") and p.name != "CMakeLists.txt":
                    continue
                if "obj" in p.parts or "build" in p.parts:
                    continue
                txt = p.read_text(encoding="utf-8", errors="replace")
                if "TacticalAIKernel" in txt:
                    ai_wired_hits.append(p.relative_to(self.root).as_posix())

        if ai_wired_hits:
            passed_subchecks += 1
        else:
            self.add(
                gate,
                sev,
                "TacticalAIKernel is NOT wired into native core / GDExtension / Godot runtime",
                "src/ai/core/TacticalAIKernel.cpp",
                "Expected TacticalAIKernel binding inside src/gdextension/, cloud-server/native/, or godot-v2/.",
                "tactical-ai-programmer",
            )

        # 4. All 5 Comfort controls present (incl. FOV 75-110 in BOTH GDScript and browser UI)
        gd_comfort_ok = all(
            tok in main_gd
            for tok in ("distortion_strength", "camera_stability", "tinnitus_safe", "fov_deg", "subtitles_enabled")
        )
        client_has_fov_75_110 = bool(
            re.search(r'id\s*=\s*["\']sl-fov["\']', client_html, re.I)
            or (
                re.search(r'type\s*=\s*["\']range["\'][^>]*fov', client_html, re.I)
                and "75" in client_html
                and "110" in client_html
            )
        )
        client_has_subtitles = "sel-subtitles" in client_html or "chk-subtitles" in client_html
        client_comfort_ok = (
            "sl-dist" in client_html
            and "sl-stab" in client_html
            and "chk-tinnitus-safe" in client_html
            and client_has_subtitles
            and client_has_fov_75_110
        )
        if gd_comfort_ok and client_comfort_ok:
            passed_subchecks += 1
        else:
            missing_parts = []
            if not gd_comfort_ok:
                missing_parts.append("MainGame.gd missing 1+ of 5 comfort keys")
            if not client_has_fov_75_110:
                missing_parts.append("index.html missing FOV 75-110 range slider")
            if not client_comfort_ok and client_has_fov_75_110:
                missing_parts.append("index.html missing 1+ comfort slider/toggle")
            self.add(
                gate,
                sev,
                "Missing mandatory Motion-Sickness / Comfort control(s) (5 required incl. FOV 75-110)",
                f"{main_gd_rel} <-> {client_rel}",
                "; ".join(missing_parts),
                "spatial-audio-ux-director",
            )

        # 5. h264_nvenc WebCodecs enabled on /ws + browser VideoDecoder
        ws_section_m = re.search(r"@app\.websocket\([\"']/ws[\"']\)([\s\S]{0,2500})", launcher)
        ws_block = ws_section_m.group(1) if ws_section_m else ""
        ws_uses_h264 = "get_latest_h264" in ws_block or "h264" in ws_block.lower()
        client_uses_webcodecs = "VideoDecoder" in client_html and "EncodedVideoChunk" in client_html
        if "h264_nvenc" in launcher and ws_uses_h264 and client_uses_webcodecs:
            passed_subchecks += 1
        else:
            missing_vc = []
            if "h264_nvenc" not in launcher:
                missing_vc.append("launch_godot_cloud.py missing h264_nvenc")
            if not ws_uses_h264:
                missing_vc.append("launch_godot_cloud.py /ws still pushes JPEG instead of h264_nvenc Annex-B")
            if not client_uses_webcodecs:
                missing_vc.append("cloud-server/client/index.html missing WebCodecs VideoDecoder + EncodedVideoChunk")
            self.add(
                gate,
                sev,
                "h264_nvenc WebCodecs streaming not yet active end-to-end on /ws",
                f"{launcher_rel} <-> {client_rel}",
                "; ".join(missing_vc),
                "project54-cloud-producer",
            )

        self.metrics["c15_runtime_playability"] = f"{passed_subchecks}/{total_subchecks} runtime contracts satisfied"

        has_p0 = any(f.gate == gate and f.severity == "P0" for f in self.findings)
        has_p1 = any(f.gate == gate and f.severity == "P1" for f in self.findings)
        has_p2 = any(f.gate == gate and f.severity == "P2" for f in self.findings)
        if has_p0:
            self.gate_status[gate] = "FAIL (P0 BLOCKER)"
        elif has_p1:
            self.gate_status[gate] = "FAIL (P1 MAJOR)"
        elif has_p2:
            self.gate_status[gate] = f"PENDING ({passed_subchecks}/{total_subchecks} ready — P0 enforced at 3b_gate)"
        else:
            self.gate_status[gate] = "PASS"

    # -------------------------------------------------------------------------
    # Runner & Console/JSON Report
    # -------------------------------------------------------------------------
    def run_all(self, json_out: Optional[Path] = None) -> int:
        self.run_checks_1_to_10()
        self.run_check_11_zero_procedural_hero()
        self.run_check_12_license_budget_ip_cleanroom()
        self.run_check_13_vulkan_telemetry()
        self.run_check_14_contact_sheet_pixel_sanity()
        self.run_check_15_runtime_playability_and_comfort()

        p0s = [f for f in self.findings if f.severity == "P0"]
        p1s = [f for f in self.findings if f.severity == "P1"]
        p2s = [f for f in self.findings if f.severity == "P2"]

        print("=" * 96)
        print(f"PROJECT: 54 — V3 MASTER 15-GATE AUTOMATED QA VALIDATOR [PHASE: {self.phase}]")
        print("=" * 96)
        for i in range(1, 16):
            cid = f"CHECK_{i}"
            print(f"  [{cid:8s}] {self.gate_status.get(cid, 'UNKNOWN')}")
        print("-" * 96)
        for k, v in self.metrics.items():
            print(f"  {k:32s}: {v}")
        print("-" * 96)
        print(
            f"  Findings -> P0: {len(p0s)} | P1: {len(p1s)} | P2 (Advisory/Pending): {len(p2s)} | "
            f"Blocking (P0+P1): {len(p0s) + len(p1s)}"
        )
        print("-" * 96)

        for label, bucket in (
            ("P0 BLOCKERS", p0s),
            ("P1 MAJOR", p1s),
            ("P2 ADVISORY / UPCOMING PHASE READINESS", p2s),
        ):
            if not bucket:
                continue
            print(f"\n### {label} ({len(bucket)})")
            for idx, f in enumerate(bucket, start=1):
                print(f"  {idx}. [{f.gate}] {f.title}")
                print(f"     File  : {f.file_path}")
                print(f"     Owner : {f.owner}")
                print(f"     Detail: {f.detail}")

        verdict = "HOLD (Fix P0/P1 Blockers First)" if (p0s or p1s) else "PASS"
        print("\n" + "=" * 96)
        print(f"VERDICT: {verdict}")
        print("=" * 96)

        if json_out is not None:
            payload = {
                "schema_version": "3.0.0",
                "phase": self.phase,
                "verdict": verdict,
                "gate_status": self.gate_status,
                "metrics": self.metrics,
                "counts": {"p0": len(p0s), "p1": len(p1s), "p2": len(p2s)},
                "findings": [f.__dict__ for f in self.findings],
            }
            json_out.parent.mkdir(parents=True, exist_ok=True)
            json_out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        return 1 if (p0s or p1s) else 0


# =============================================================================
# Built-in Adversarial Self-Test (--self-test)
# =============================================================================
def run_self_test() -> int:
    print("Running V3 QA Harness Adversarial Self-Tests...")

    bad_hero_code = """
import bmesh
import bpy
from bmesh.ops import create_cone

def build_hero_mosin_rifle():
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    create_cone(bm, segments=12)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16)

def build_collision_bunker_proxy():
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)  # allowed collision utility
"""
    viols = scan_python_source_for_procedural_heroes(bad_hero_code, "test_hero.py")
    assert len(viols) == 3, f"Expected 3 hero AST violations, got {len(viols)}: {viols}"
    assert all(scope == "build_hero_mosin_rifle" for _, scope, _ in viols), f"Unexpected scope leak: {viols}"
    print(f"  [OK] CHECK_11 AST detector caught 3/3 forbidden hero primitives and allowed collision proxy.")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Project: 54 — Master 15-Gate V3 Automated QA & Anti-Inflation Validator"
    )
    parser.add_argument(
        "--phase",
        choices=["v3_0_foundation", "3a_gate", "3b_gate"],
        default="v3_0_foundation",
        help="Active milestone gate phase (default: v3_0_foundation)",
    )
    parser.add_argument("--telemetry", default=None, help="Explicit path to Cloud Tesla T4 Vulkan telemetry JSON")
    parser.add_argument("--contact-sheet", default=None, help="Explicit path to 6-Crop Contact Sheet PNG")
    parser.add_argument("--crop-metrics", default=None, help="Explicit path to 6-Crop pixel metrics JSON")
    parser.add_argument("--json-out", default=None, help="Optional JSON summary output path")
    parser.add_argument("--skip-legacy-10", action="store_true", help="Skip CHECK_1..10 subprocess for fast V3-only dev iteration")
    parser.add_argument("--strict-all", action="store_true", help="Treat ALL CHECK_1..15 findings as P0 blockers regardless of phase")
    parser.add_argument("--self-test", action="store_true", help="Run built-in adversarial self-test on V3 AST detector")
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()

    auditor = MasterV3QAAuditor(
        root=REPO_ROOT,
        phase=args.phase,
        telemetry_path=Path(args.telemetry) if args.telemetry else None,
        contact_sheet_path=Path(args.contact_sheet) if args.contact_sheet else None,
        crop_metrics_path=Path(args.crop_metrics) if args.crop_metrics else None,
        skip_legacy_10=args.skip_legacy_10,
        strict_all=args.strict_all,
    )
    return auditor.run_all(json_out=Path(args.json_out) if args.json_out else None)


if __name__ == "__main__":
    sys.exit(main())
