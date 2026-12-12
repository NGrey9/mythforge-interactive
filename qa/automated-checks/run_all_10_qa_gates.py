#!/usr/bin/env python3
"""
Project: 54 — Master 10-Gate Automated QA & Contract Validator (Wave C.1)
=========================================================================
Owner: fps-qa-performance-auditor (MythForge Interactive)

Unifies ALL 10 Studio QA Gates across the entire Project: 54 codebase:
  [CHECK_1 .. CHECK_7] Baseline Hill A1 1954 Contracts & Physics/Level/Audio/IP/Perf
                       -> qa/automated-checks/validate_project54_contracts.py (Exit 0)
  [CHECK_8]            Wave B UE5.5 Production C++ Modules, UHT, Build.cs, INI & VFX
                       -> qa/automated-checks/validate_wave_b_ue5_source.py (Exit 0)
  [CHECK_9]            Wave A 12-Chapter Campaign, 4 Protagonists, 12 Weapons & Hanoi 1946 CQB
                       -> qa/automated-checks/validate_wave_a_contracts.py (Exit 0)
  [CHECK_10]           Wave C.1 Photogrammetry, HLSL v2, UE5.5 Assembly, Kaggle Dual-T4 Batch,
                       GitHub Actions CI YAML & Global IP/$0.00 Compliance Gate

Exit Codes:
  0 -> VERDICT: PASS (0 P0 Blockers AND 0 P1 Major)
  1 -> VERDICT: HOLD (1+ P0/P1 detected)
"""

from __future__ import annotations

import ast
import contextlib
import importlib.util
import io
import json
import py_compile
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import yaml  # type: ignore
except ImportError:
    yaml = None

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO_ROOT = Path(__file__).resolve().parents[2]


@dataclass
class Finding:
    gate: str
    severity: str  # P0, P1, P2
    title: str
    file_path: str
    detail: str
    owner: str


def _strip_c_comments(code: str) -> str:
    """Remove // and /* */ comments while preserving newlines."""
    def _repl(m: re.Match[str]) -> str:
        s = m.group(0)
        return "\n" * s.count("\n")

    return re.sub(r"//[^\n]*|/\*[\s\S]*?\*/", _repl, code)


class Master10GateAuditor:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.findings: List[Finding] = []
        self.gate_status: Dict[str, str] = {}
        self.metrics: Dict[str, Any] = {}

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

    def _run_subprocess_validator(self, rel_script: str) -> Tuple[int, str, str]:
        script_path = self.root / rel_script
        res = subprocess.run(
            [sys.executable, str(script_path)],
            cwd=str(self.root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        return res.returncode, res.stdout, res.stderr

    # -------------------------------------------------------------------------
    # CHECK_1 .. CHECK_7: Baseline Hill A1 Validator
    # -------------------------------------------------------------------------
    def run_checks_1_to_7_baseline(self) -> None:
        rel = "qa/automated-checks/validate_project54_contracts.py"
        rc, out, err = self._run_subprocess_validator(rel)
        self.metrics["baseline_exit_code"] = rc

        for i in range(1, 8):
            cid = f"CHECK_{i}"
            m = re.search(rf"\[{cid}\s*\]\s+(.+)", out)
            self.gate_status[cid] = m.group(1).strip() if m else ("FAIL" if rc != 0 else "PASS")

        m_cnt = re.search(r"P0 Blockers:\s*(\d+)\s*\|\s*P1 Major:\s*(\d+)\s*\|\s*P2 Minor:\s*(\d+)", out)
        p0 = int(m_cnt.group(1)) if m_cnt else (1 if rc != 0 else 0)
        p1 = int(m_cnt.group(2)) if m_cnt else 0
        p2 = int(m_cnt.group(3)) if m_cnt else 0
        self.metrics["baseline_findings"] = {"p0": p0, "p1": p1, "p2": p2}

        if rc != 0 or p0 > 0 or p1 > 0:
            self.add(
                "CHECK_1..7",
                "P0" if (rc != 0 or p0 > 0) else "P1",
                f"Baseline validator reported failure (exit={rc}, P0={p0}, P1={p1})",
                rel,
                (err or out)[-600:].strip(),
                "project54-cloud-producer",
            )

    # -------------------------------------------------------------------------
    # CHECK_8: Wave B UE5.5 Source & Contract Validator
    # -------------------------------------------------------------------------
    def run_check_8_wave_b(self) -> None:
        rel = "qa/automated-checks/validate_wave_b_ue5_source.py"
        rc, out, err = self._run_subprocess_validator(rel)
        self.metrics["wave_b_exit_code"] = rc

        m_cnt = re.search(r"Findings -> P0:\s*(\d+)\s*\|\s*P1:\s*(\d+)\s*\|\s*P2:\s*(\d+)", out)
        p0 = int(m_cnt.group(1)) if m_cnt else (1 if rc != 0 else 0)
        p1 = int(m_cnt.group(2)) if m_cnt else 0
        p2 = int(m_cnt.group(3)) if m_cnt else 0
        self.metrics["wave_b_findings"] = {"p0": p0, "p1": p1, "p2": p2}

        wb_passes = len(re.findall(r"\[WB_\d+[^\]]*\]\s+PASS", out))
        self.metrics["wave_b_subchecks"] = f"{wb_passes}/6 PASS"

        if rc != 0 or p0 > 0 or p1 > 0:
            self.gate_status["CHECK_8"] = "FAIL"
            self.add(
                "CHECK_8",
                "P0" if (rc != 0 or p0 > 0) else "P1",
                f"Wave B UE5.5 validator failed (exit={rc}, P0={p0}, P1={p1})",
                rel,
                (err or out)[-600:].strip(),
                "fps-gameplay-programmer",
            )
        else:
            self.gate_status["CHECK_8"] = "PASS"

    # -------------------------------------------------------------------------
    # CHECK_9: Wave A Full-Campaign & Hanoi 1946 Validator
    # -------------------------------------------------------------------------
    def run_check_9_wave_a(self) -> None:
        rel = "qa/automated-checks/validate_wave_a_contracts.py"
        rc, out, err = self._run_subprocess_validator(rel)
        self.metrics["wave_a_exit_code"] = rc

        m_cnt = re.search(r"Findings -> P0:\s*(\d+)\s*\|\s*P1:\s*(\d+)\s*\|\s*P2:\s*(\d+)", out)
        p0 = int(m_cnt.group(1)) if m_cnt else (1 if rc != 0 else 0)
        p1 = int(m_cnt.group(2)) if m_cnt else 0
        p2 = int(m_cnt.group(3)) if m_cnt else 0
        self.metrics["wave_a_findings"] = {"p0": p0, "p1": p1, "p2": p2}

        wa_passes = len(re.findall(r"\[WA_\d+[^\]]*\]\s+PASS", out))
        self.metrics["wave_a_subchecks"] = f"{wa_passes}/6 PASS"

        if rc != 0 or p0 > 0 or p1 > 0:
            self.gate_status["CHECK_9"] = "FAIL"
            self.add(
                "CHECK_9",
                "P0" if (rc != 0 or p0 > 0) else "P1",
                f"Wave A campaign/Hanoi validator failed (exit={rc}, P0={p0}, P1={p1})",
                rel,
                (err or out)[-600:].strip(),
                "battlefield-level-designer",
            )
        else:
            self.gate_status["CHECK_9"] = "PASS"

    # -------------------------------------------------------------------------
    # CHECK_10: Wave C.1 Photogrammetry, HLSL v2, UE5.5 Assembly, Kaggle & CI
    # -------------------------------------------------------------------------
    def run_check_10_wave_c1(self) -> None:
        gate = "CHECK_10"
        self._check_10a_hlsl_and_ue5_binding(gate)
        self._check_10b_megascans_manifest(gate)
        self._check_10c_python_compile_and_dryrun(gate)
        self._check_10d_kaggle_metadata_and_notebook(gate)
        self._check_10e_ci_workflow_yaml(gate)
        self._check_10f_wave_c_ip_and_zero_cost(gate)

        has_p0 = any(f.gate == gate and f.severity == "P0" for f in self.findings)
        has_p1 = any(f.gate == gate and f.severity == "P1" for f in self.findings)
        if has_p0:
            self.gate_status[gate] = "FAIL (P0 BLOCKER)"
        elif has_p1:
            self.gate_status[gate] = "FAIL (P1 MAJOR)"
        else:
            self.gate_status[gate] = "PASS"

    def _check_10a_hlsl_and_ue5_binding(self, gate: str) -> None:
        hlsl_rel = "art-pipeline/shaders-and-vfx/bodycam-1954-raw-lens.hlsl"
        spec_rel = "art-pipeline/shaders-and-vfx/bodycam-postprocess-spec.md"
        setup_rel = "art-pipeline/ue5-scripts/setup_bodycam_scene.py"
        perf_rel = "art-pipeline/performance-budgets.md"

        hlsl_p = self.root / hlsl_rel
        spec_p = self.root / spec_rel
        setup_p = self.root / setup_rel

        if not hlsl_p.is_file() or not spec_p.is_file() or not setup_p.is_file():
            self.add(
                gate, "P0", "Missing Wave C.1 HLSL shader, post-process spec, or UE5 setup script",
                hlsl_rel, f"hlsl={hlsl_p.is_file()}, spec={spec_p.is_file()}, setup={setup_p.is_file()}",
                "photoreal-tech-artist",
            )
            return

        hlsl_raw = hlsl_p.read_text(encoding="utf-8")
        hlsl_exec = _strip_c_comments(hlsl_raw)
        spec_txt = spec_p.read_text(encoding="utf-8")
        setup_txt = setup_p.read_text(encoding="utf-8")

        # 1. Mandatory P0 comfort pins & Wave C.1 v2 optical features in executable HLSL
        required_hlsl_features: Dict[str, List[str]] = {
            "DistortionStrength": [r"\bDistortionStrength\b"],
            "ChromaticAberrationScale": [r"\bChromaticAberrationScale\b"],
            "VelocityDynamicVignette": [r"\bSprintVelocityAlpha\b", r"\bvelocityVig\b", r"\bVignetteStrength\b"],
            "HeartbeatImpactPulse": [r"\bHeartbeatPulseAlpha\b", r"\bImpactPulseIntensity\b", r"\bhbWave\b", r"\bimpactCA\b"],
            "DocumentaryLUTBlend": [r"\bDocumentaryLUTBlend\b", r"\blerp\s*\([^;]*\blutBlend\b"],
            "RainCondensationRefraction": [r"\bRainDropNormalTex\b", r"\bCondensationAmount\b", r"\brefractionOffset\b", r"\bcondRipple\b"],
        }
        missing_hlsl = [
            feat
            for feat, pats in required_hlsl_features.items()
            if not all(re.search(pat, hlsl_exec) for pat in pats)
        ]
        if missing_hlsl:
            self.add(
                gate, "P0", "bodycam-1954-raw-lens.hlsl missing mandatory v2 optical/comfort feature(s)",
                hlsl_rel, f"Missing in executable HLSL: {missing_hlsl}",
                "photoreal-tech-artist",
            )

        # 2. Exact parity with all 8 MPC_BodycamOptics parameters driven by P54BodycamCharacter.cpp
        cpp_mpc_params = [
            "DistortionStrength",
            "ChromaticAberrationScale",
            "GrainIntensity",
            "VignetteStrength",
            "MudSplashAmount",
            "WoundDesaturation",
            "CameraStabilityScale",
            "OverlayMode",
        ]
        missing_in_hlsl_mpc = [p for p in cpp_mpc_params if not re.search(rf"\b{p}\b", hlsl_exec)]
        missing_in_setup_mpc = [p for p in cpp_mpc_params if f'"{p}"' not in setup_txt]
        if missing_in_hlsl_mpc or missing_in_setup_mpc:
            self.add(
                gate, "P0", "MPC_BodycamOptics parameter parity broken against P54BodycamCharacter.cpp",
                f"{hlsl_rel} <-> {setup_rel}",
                f"missing_in_hlsl={missing_in_hlsl_mpc}, missing_in_setup_py={missing_in_setup_mpc}",
                "photoreal-tech-artist",
            )

        # 3. Verify GPU post-process cost <= 1.0 ms in bodycam-postprocess-spec.md
        m_pp_ms = re.search(r"TOTAL BODYCAM OPTICS PIPELINE.*?`~?([\d.]+)\s*ms`", spec_txt)
        if not m_pp_ms:
            self.add(
                gate, "P0", "Cannot parse GPU post-process pass cost in bodycam-postprocess-spec.md",
                spec_rel, "Missing 'TOTAL BODYCAM OPTICS PIPELINE' numeric ms row.",
                "photoreal-tech-artist",
            )
            pp_ms = 99.0
        else:
            pp_ms = float(m_pp_ms.group(1))
            if pp_ms > 1.0:
                self.add(
                    gate, "P0", f"HLSL v2 Bodycam Post-Process GPU cost ({pp_ms:.2f} ms) exceeds <= 1.0 ms Wave C.1 lock",
                    spec_rel, f"Parsed TOTAL BODYCAM OPTICS PIPELINE = {pp_ms:.2f} ms > 1.00 ms",
                    "photoreal-tech-artist",
                )

        # 4. Adversarial UE5.5 Custom Node pin audit: verify EVERY wired pin in setup_bodycam_scene.py
        #    is referenced in EXECUTABLE HLSL (comments stripped!) returned by load_hlsl_source()!
        m_pins = re.search(r"pin_wiring:[\s\S]*?=\s*\[([\s\S]*?)\]", setup_txt)
        wired_pins = re.findall(r'\(\s*"([^"]+)"', m_pins.group(1)) if m_pins else []

        loaded_hlsl = hlsl_raw
        try:
            spec = importlib.util.spec_from_file_location("p54_setup_bodycam_scene", str(setup_p))
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                with contextlib.redirect_stdout(io.StringIO()):
                    spec.loader.exec_module(mod)
                    if hasattr(mod, "load_hlsl_source"):
                        loaded_hlsl = str(mod.load_hlsl_source())
        except Exception as exc:
            self.add(
                gate, "P1", "Failed to import setup_bodycam_scene.py to audit load_hlsl_source()",
                setup_rel, str(exc), "photoreal-tech-artist",
            )

        loaded_exec = _strip_c_comments(loaded_hlsl)
        unreferenced_pins = [p for p in wired_pins if not re.search(rf"\b{re.escape(p)}\b", loaded_exec)]
        if unreferenced_pins:
            self.add(
                gate,
                "P1",
                f"UE5.5 Material Custom Node pin(s) {unreferenced_pins} NOT referenced in executable HLSL returned by load_hlsl_source()",
                f"{setup_rel} <-> {hlsl_rel}",
                "setup_bodycam_scene.py checks `if \"SceneTexRef\" not in code:` against raw file text, "
                "which is defeated by the `// ... SceneTexRef ...` comment on line 37 of bodycam-1954-raw-lens.hlsl! "
                "As a result `sceneColor += SceneTexRef.rgb * 0.0;` is never injected and UE5.5's material translator "
                "can prune SceneTexture:PostProcessInput0, breaking SceneTextureLookup(uvR, 14, false) compilation. "
                "Fix by stripping comments before checking SceneTexRef in load_hlsl_source() AND referencing SceneTexRef in executable HLSL.",
                "photoreal-tech-artist",
            )

        # 5. Non-blocking doc sync check against performance-budgets.md (P2)
        perf_p = self.root / perf_rel
        if perf_p.is_file():
            perf_txt = perf_p.read_text(encoding="utf-8")
            m_perf_pp = re.search(r"GPU: Bodycam 1954 Post-Process \+ Auto-Exposure\*\*\s*\|\s*\*\*`([\d.]+)\s*ms`", perf_txt)
            if m_perf_pp and abs(float(m_perf_pp.group(1)) - pp_ms) > 0.02:
                self.add(
                    gate,
                    "P2",
                    f"performance-budgets.md still cites v1 post-process cost ({m_perf_pp.group(1)} ms) vs v2 spec ({pp_ms:.2f} ms)",
                    perf_rel,
                    f"Sync lines 10 & 85 in {perf_rel} from {m_perf_pp.group(1)} ms to {pp_ms:.2f} ms (Profile A remains <= 16.14 ms <= 16.6 ms).",
                    "photoreal-tech-artist",
                )

        self.metrics["c1_hlsl_features"] = f"{len(required_hlsl_features) - len(missing_hlsl)}/{len(required_hlsl_features)}"
        self.metrics["c1_hlsl_gpu_ms"] = pp_ms
        self.metrics["c1_ue5_custom_pins_verified"] = f"{len(wired_pins) - len(unreferenced_pins)}/{len(wired_pins)}"

    def _check_10b_megascans_manifest(self, gate: str) -> None:
        ms_rel = "art-pipeline/megascans-import-manifest.json"
        ms_p = self.root / ms_rel
        if not ms_p.is_file():
            self.add(gate, "P0", "Missing megascans-import-manifest.json", ms_rel, "File does not exist", "photoreal-tech-artist")
            return

        try:
            ms = json.loads(ms_p.read_text(encoding="utf-8"))
        except Exception as exc:
            self.add(gate, "P0", "Invalid JSON in megascans-import-manifest.json", ms_rel, str(exc), "photoreal-tech-artist")
            return

        cc = ms.get("commercial_compliance", {})
        if float(cc.get("budget_usd", 99.0)) != 0.0 or cc.get("commercial_cleared") is not True:
            self.add(
                gate, "P0", "megascans-import-manifest.json violates $0.00 / commercial_cleared contract",
                ms_rel, f"commercial_compliance={cc}", "photoreal-tech-artist",
            )

        allowed_lic = cc.get("allowed_licenses", [])
        if not allowed_lic:
            self.add(gate, "P0", "megascans-import-manifest.json has empty allowed_licenses", ms_rel, "No licenses declared", "photoreal-tech-artist")
        bad_lic = [
            lic for lic in allowed_lic
            if re.search(r"(paid|non-commercial|cc-by-nc|editorial|subscription|commercial\s+pack)", str(lic), re.I)
            or not re.search(r"(free|cc0|mit|gpl|public\s+domain)", str(lic), re.I)
        ]
        if bad_lic:
            self.add(
                gate, "P0", "Non-$0 or restricted license found in megascans-import-manifest.json allowed_licenses",
                ms_rel, f"Offending licenses: {bad_lic}", "photoreal-tech-artist",
            )

        # Cross-check material_tags from BOTH Hill A1 and Hanoi 1946 blockouts
        hill = json.loads((self.root / "design/levels/blockout-coordinates.json").read_text(encoding="utf-8"))
        hanoi = json.loads((self.root / "design/levels/hanoi-1946-blockout.json").read_text(encoding="utf-8"))
        hill_tags = sorted({p["material_tag"] for p in hill.get("primitives", [])})
        hanoi_tags = sorted({p["material_tag"] for p in hanoi.get("primitives", [])})

        materials = ms.get("materials", [])
        ms_by_tag = {m.get("material_tag"): m for m in materials}

        miss_hill = [t for t in hill_tags if t not in ms_by_tag or "hill_a1" not in ms_by_tag[t].get("theaters", [])]
        miss_hanoi = [t for t in hanoi_tags if t not in ms_by_tag or "hanoi_1946" not in ms_by_tag[t].get("theaters", [])]
        if miss_hill or miss_hanoi:
            self.add(
                gate, "P0", "megascans-import-manifest.json missing theater material_tag coverage",
                ms_rel, f"missing_hill_a1={miss_hill}, missing_hanoi_1946={miss_hanoi}",
                "photoreal-tech-artist",
            )

        # Verify VRAM & 2K runtime resolution locks
        vram = ms.get("vram_and_streaming_contract", {})
        if (
            int(vram.get("r_streaming_pool_size_mb", 0)) != 2200
            or float(vram.get("profile_a_lumen_peak_vram_gb", 99.0)) > 6.0
            or float(vram.get("profile_b_baked_peak_vram_gb", 99.0)) > 6.0
            or int(vram.get("runtime_ue5_max_texture_resolution", 9999)) > 2048
        ):
            self.add(
                gate, "P0", "megascans-import-manifest.json violates VRAM (<6GB), PoolSize=2200, or 2K runtime cap",
                ms_rel, f"vram_and_streaming_contract={vram}", "photoreal-tech-artist",
            )

        oversized_mats = [
            m.get("material_tag")
            for m in materials
            if int(m.get("polyhaven_cc0_fallback", {}).get("runtime_resolution", 0)) > 2048
        ]
        if oversized_mats:
            self.add(
                gate, "P0", "Runtime texture resolution exceeds 2048px in megascans-import-manifest.json",
                ms_rel, f"Oversized materials: {oversized_mats}", "photoreal-tech-artist",
            )

        # PhysicalSurface parity vs DefaultEngine.ini
        eng_txt = (self.root / "ue5-project/Project54/Config/DefaultEngine.ini").read_text(encoding="utf-8")
        phys_map = dict(re.findall(r'^\s*\+PhysicalSurfaces=\(Type=(SurfaceType\d+),Name="([^"]+)"\)', eng_txt, re.M))
        phys_mismatch = [
            f"{m.get('material_tag')}({m.get('physical_surface')}={m.get('physical_surface_name')} vs ini={phys_map.get(m.get('physical_surface'))})"
            for m in materials
            if phys_map.get(m.get("physical_surface")) != m.get("physical_surface_name")
        ]
        if phys_mismatch:
            self.add(
                gate, "P1", "PhysicalSurface mismatch between megascans-import-manifest.json and DefaultEngine.ini",
                ms_rel, "; ".join(phys_mismatch), "photoreal-tech-artist",
            )

        self.metrics["c1_megascans_materials"] = f"{len(materials)} (Hill A1 {len(hill_tags) - len(miss_hill)}/{len(hill_tags)}, Hanoi {len(hanoi_tags) - len(miss_hanoi)}/{len(hanoi_tags)})"

    def _check_10c_python_compile_and_dryrun(self, gate: str) -> None:
        scripts = [
            "art-pipeline/blender-scripts/generate_hill_a1_greybox.py",
            "art-pipeline/blender-scripts/generate_hill_a1_photoreal.py",
            "art-pipeline/blender-scripts/generate_hanoi_1946_photoreal.py",
            "art-pipeline/ue5-scripts/setup_bodycam_scene.py",
        ]
        ok_count = 0
        for rel in scripts:
            p = self.root / rel
            if not p.is_file():
                self.add(gate, "P0", f"Missing required Python automation script: {rel}", rel, "File not found", "photoreal-tech-artist")
                continue
            try:
                py_compile.compile(str(p), doraise=True)
                ok_count += 1
            except py_compile.PyCompileError as exc:
                self.add(gate, "P0", f"py_compile failed on {rel}", rel, str(exc), "photoreal-tech-artist")

        # Also run setup_bodycam_scene.py --dry-run on BOTH theaters
        setup_script = self.root / "art-pipeline/ue5-scripts/setup_bodycam_scene.py"
        dry_ok = 0
        for theater in ("hill_a1", "hanoi_1946"):
            res = subprocess.run(
                [sys.executable, str(setup_script), "--theater", theater, "--dry-run"],
                cwd=str(self.root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if res.returncode != 0:
                self.add(
                    gate, "P0", f"setup_bodycam_scene.py --theater {theater} --dry-run failed",
                    "art-pipeline/ue5-scripts/setup_bodycam_scene.py",
                    (res.stderr or res.stdout)[-400:].strip(),
                    "photoreal-tech-artist",
                )
            else:
                dry_ok += 1

        self.metrics["c1_py_compile"] = f"{ok_count}/{len(scripts)} Exit 0"
        self.metrics["c1_ue5_dry_run"] = f"{dry_ok}/2 theaters PASS"

    def _check_10d_kaggle_metadata_and_notebook(self, gate: str) -> None:
        meta_rel = "art-pipeline/kaggle-notebooks/kernel-metadata.json"
        nb_rel = "art-pipeline/kaggle-notebooks/project54_kaggle_hill_a1_gpu.ipynb"
        meta_p = self.root / meta_rel
        nb_p = self.root / nb_rel

        if not meta_p.is_file():
            self.add(gate, "P0", "Missing Kaggle CLI kernel-metadata.json", meta_rel, "File missing", "project54-cloud-producer")
            return
        if not nb_p.is_file():
            self.add(gate, "P0", "Missing Kaggle Dual-Theater notebook", nb_rel, "File missing", "project54-cloud-producer")
            return

        try:
            meta = json.loads(meta_p.read_text(encoding="utf-8"))
        except Exception as exc:
            self.add(gate, "P0", "Invalid JSON in kernel-metadata.json", meta_rel, str(exc), "project54-cloud-producer")
            return

        if meta.get("id") != "nhannt910/mythforge-cloud-gpu-blender":
            self.add(gate, "P0", "Kaggle kernel-metadata.json id mismatch", meta_rel, f"id={meta.get('id')}", "project54-cloud-producer")
        if meta.get("enable_gpu") is not True:
            self.add(gate, "P0", "Kaggle kernel-metadata.json enable_gpu is not true", meta_rel, f"enable_gpu={meta.get('enable_gpu')}", "project54-cloud-producer")
        if meta.get("enable_internet") is not True:
            self.add(gate, "P0", "Kaggle kernel-metadata.json enable_internet is not true", meta_rel, f"enable_internet={meta.get('enable_internet')}", "project54-cloud-producer")
        if meta.get("enable_tpu") is not False:
            self.add(gate, "P0", "Kaggle kernel-metadata.json enable_tpu must be false", meta_rel, f"enable_tpu={meta.get('enable_tpu')}", "project54-cloud-producer")
        if meta.get("code_file") != "project54_kaggle_hill_a1_gpu.ipynb":
            self.add(gate, "P0", "Kaggle kernel-metadata.json code_file mismatch", meta_rel, f"code_file={meta.get('code_file')}", "project54-cloud-producer")
        if meta.get("is_private") is not True:
            self.add(gate, "P1", "Kaggle kernel-metadata.json should remain is_private=true", meta_rel, f"is_private={meta.get('is_private')}", "project54-cloud-producer")

        try:
            nb = json.loads(nb_p.read_text(encoding="utf-8"))
        except Exception as exc:
            self.add(gate, "P0", "Invalid JSON in project54_kaggle_hill_a1_gpu.ipynb", nb_rel, str(exc), "project54-cloud-producer")
            return

        code_cells = [c for c in nb.get("cells", []) if c.get("cell_type") == "code"]
        all_code = ""
        for idx, cell in enumerate(code_cells, start=1):
            src = "".join(cell.get("source", []))
            all_code += "\n" + src
            try:
                ast.parse(src, filename=f"{nb_p.name}:cell_{idx}")
            except SyntaxError as exc:
                self.add(gate, "P0", f"Python syntax error in Kaggle notebook cell {idx}", nb_rel, str(exc), "project54-cloud-producer")

        required_nb_tokens = [
            ("generate_hill_a1_photoreal.py", "Hill A1 photoreal script execution"),
            ("generate_hanoi_1946_photoreal.py", "Hanoi 1946 photoreal script execution"),
            ("blockout-coordinates.json", "Hill A1 blockout input"),
            ("hanoi-1946-blockout.json", "Hanoi 1946 blockout input"),
            ("blender-*", "Cleanup glob for /kaggle/working/blender-*"),
            ("shutil.rmtree", "Directory cleanup before final output"),
            ("pbr_scans", "Poly Haven scan cache reuse & cleanup"),
            ("video_frames", "Raw video frame cleanup"),
        ]
        missing_nb = [desc for tok, desc in required_nb_tokens if tok not in all_code]
        if missing_nb:
            self.add(
                gate, "P0", "Kaggle Dual-Theater notebook missing required pipeline/cleanup step(s)",
                nb_rel, f"Missing: {missing_nb}", "project54-cloud-producer",
            )

        self.metrics["c1_kaggle_batch"] = f"id={meta.get('id')}, gpu={meta.get('enable_gpu')}, net={meta.get('enable_internet')}, cells={len(code_cells)}"

    def _check_10e_ci_workflow_yaml(self, gate: str) -> None:
        ci_rel = ".github/workflows/ci-project54.yml"
        ci_p = self.root / ci_rel
        if not ci_p.is_file():
            self.add(gate, "P0", "Missing GitHub Actions CI workflow", ci_rel, "File does not exist", "project54-cloud-producer")
            return

        ci_txt = ci_p.read_text(encoding="utf-8")
        yaml_ok = False
        if yaml is not None:
            try:
                parsed = yaml.safe_load(ci_txt)
                if not isinstance(parsed, dict) or "jobs" not in parsed:
                    self.add(gate, "P0", "CI YAML missing top-level 'jobs' mapping", ci_rel, f"keys={list(parsed.keys()) if isinstance(parsed, dict) else type(parsed)}", "project54-cloud-producer")
                else:
                    yaml_ok = True
                    for jname, jdef in parsed["jobs"].items():
                        runner = str(jdef.get("runs-on", ""))
                        if "ubuntu-latest" not in runner:
                            self.add(gate, "P0", f"CI job '{jname}' does not use $0 free-tier ubuntu-latest runner", ci_rel, f"runs-on={runner}", "project54-cloud-producer")
            except Exception as exc:
                self.add(gate, "P0", "Invalid YAML syntax in .github/workflows/ci-project54.yml", ci_rel, str(exc), "project54-cloud-producer")
        else:
            # Minimal fallback check when PyYAML is absent
            if "jobs:" in ci_txt and "runs-on: ubuntu-latest" in ci_txt:
                yaml_ok = True
            else:
                self.add(gate, "P0", "CI workflow missing jobs/ubuntu-latest structure (PyYAML unavailable)", ci_rel, "Structural check failed", "project54-cloud-producer")

        required_ci_refs = [
            "run_all_10_qa_gates.py",
            "simulate_dual_theater_2000_ticks.py",
            "simulate_hill_a1_1000_ticks.py",
            "test_gameplay_core",
            "test_true_fp_ik",
            "TacticalAIKernel.cpp",
            "py_compile",
        ]
        missing_ci = [tok for tok in required_ci_refs if tok not in ci_txt]
        if missing_ci:
            self.add(
                gate, "P0", "CI workflow missing required verification command(s)",
                ci_rel, f"Missing references: {missing_ci}", "project54-cloud-producer",
            )

        self.metrics["c1_ci_yaml"] = f"valid_yaml={yaml_ok}, refs={len(required_ci_refs) - len(missing_ci)}/{len(required_ci_refs)}"

    def _check_10f_wave_c_ip_and_zero_cost(self, gate: str) -> None:
        wave_c_files = [
            "art-pipeline/shaders-and-vfx/bodycam-1954-raw-lens.hlsl",
            "art-pipeline/shaders-and-vfx/bodycam-postprocess-spec.md",
            "art-pipeline/megascans-import-manifest.json",
            "art-pipeline/free-megascans-manifest.md",
            "art-pipeline/ue5-scripts/setup_bodycam_scene.py",
            "art-pipeline/blender-scripts/generate_hanoi_1946_photoreal.py",
            "art-pipeline/blender-scripts/generate_hill_a1_photoreal.py",
            "art-pipeline/blender-scripts/generate_hill_a1_greybox.py",
            "art-pipeline/kaggle-notebooks/kernel-metadata.json",
            "art-pipeline/kaggle-notebooks/project54_kaggle_hill_a1_gpu.ipynb",
            ".github/workflows/ci-project54.yml",
            "production/loop-state.json",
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

        def owner_for(rel: str) -> str:
            if rel.startswith((".github/", "production/", "art-pipeline/kaggle-notebooks/")):
                return "project54-cloud-producer"
            return "photoreal-tech-artist"

        scanned = 0
        hits = 0
        for rel in wave_c_files:
            p = self.root / rel
            if not p.is_file():
                continue
            scanned += 1
            owner = owner_for(rel)
            text = p.read_text(encoding="utf-8", errors="replace")
            for lineno, line in enumerate(text.splitlines(), start=1):
                if legacy_4digit_re.search(line):
                    hits += 1
                    self.add(gate, "P0", f"Forbidden 4-digit legacy trademark string in {rel}:{lineno}", rel, line.strip(), owner)
                if forbidden_chars_re.search(line):
                    hits += 1
                    self.add(gate, "P0", f"Forbidden 2011 copyrighted character name in {rel}:{lineno}", rel, line.strip(), owner)
                if third_party_studio_re.search(line) and not negative_ctx_re.search(line):
                    hits += 1
                    self.add(gate, "P0", f"Third-party studio trademark reference in {rel}:{lineno}", rel, line.strip(), owner)
                m_paid = paid_tool_re.search(line)
                if m_paid and not negative_ctx_re.search(line):
                    hits += 1
                    self.add(gate, "P0", f"Paid tool/plan recommendation in {rel}:{lineno}", rel, f"Matched '{m_paid.group(0)}' -> {line.strip()}", owner)

        self.metrics["c1_ip_zero_cost_scan"] = f"{scanned} Wave C files scanned, {hits} hits"

    # -------------------------------------------------------------------------
    # Runner & Console Report
    # -------------------------------------------------------------------------
    def run_all(self) -> int:
        self.run_checks_1_to_7_baseline()
        self.run_check_8_wave_b()
        self.run_check_9_wave_a()
        self.run_check_10_wave_c1()

        p0s = [f for f in self.findings if f.severity == "P0"]
        p1s = [f for f in self.findings if f.severity == "P1"]
        p2s = [f for f in self.findings if f.severity == "P2"]

        print("=" * 94)
        print("PROJECT: 54 — MASTER 10-GATE AUTOMATED QA VALIDATOR (CHECK_1 .. CHECK_10)")
        print("=" * 94)
        for i in range(1, 11):
            cid = f"CHECK_{i}"
            print(f"  [{cid:8s}] {self.gate_status.get(cid, 'UNKNOWN')}")
        print("-" * 94)
        for k, v in self.metrics.items():
            print(f"  {k:32s}: {v}")
        print("-" * 94)
        print(f"  Findings -> P0: {len(p0s)} | P1: {len(p1s)} | P2: {len(p2s)} | Total P0+P1: {len(p0s) + len(p1s)}")
        print("-" * 94)

        for label, bucket in (("P0 BLOCKERS", p0s), ("P1 MAJOR", p1s), ("P2 MINOR", p2s)):
            if not bucket:
                continue
            print(f"\n### {label} ({len(bucket)})")
            for idx, f in enumerate(bucket, start=1):
                print(f"  {idx}. [{f.gate}] {f.title}")
                print(f"     File  : {f.file_path}")
                print(f"     Owner : {f.owner}")
                print(f"     Detail: {f.detail}")

        print("\n" + "=" * 94)
        if p0s or p1s:
            print("VERDICT: HOLD (Fix P0/P1 Blockers First)")
            print("=" * 94)
            return 1
        print("VERDICT: PASS")
        print("=" * 94)
        return 0


def main() -> int:
    return Master10GateAuditor(REPO_ROOT).run_all()


if __name__ == "__main__":
    sys.exit(main())
