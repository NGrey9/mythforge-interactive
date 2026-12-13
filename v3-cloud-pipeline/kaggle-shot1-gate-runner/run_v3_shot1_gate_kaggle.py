#!/usr/bin/env python3
"""
Project: 54 — V3 Resumable Kernel 2: Rapid Shot 1 Cycles + Real-Time Vulkan Gate
=================================================================================
Owner: project54-cloud-producer (MythForge Interactive)
Budget: $0.00 Out-of-Pocket (Zero Card Risk · 0% Local Laptop GPU Strain)
Target: Kaggle Cloud Linux NVIDIA GPU (T4 x2, 30 hrs/week free, Internet On)
Kernel Slug: nhannt910/project54-v3-shot1-gate
Upstream Kernel Source: nhannt910/project54-v3-asset-foundry

Purpose:
  Executes a ~3-5 minute look-dev & real-time Vulkan iteration loop by mounting the
  pre-built Hero Asset Bank from Kernel 1 (`/kaggle/input/project54-v3-asset-foundry/v3_assets`)
  and cloning the latest GitHub commit of `NGrey9/mythforge-interactive` into `/tmp/p54_repo`.
  Every lighting, shader, camera, or GDScript tweak pushed to GitHub takes effect immediately
  without re-running Kernel 1!

Execution Graph:
  Step 0 : Hard NVIDIA GPU verification (`nvidia-smi`; exit 2 if absent), fresh clone of
           `NGrey9/mythforge-interactive` -> `/tmp/p54_repo`, and zero-copy mount/remap of
           `/kaggle/input/project54-v3-asset-foundry/v3_assets` (with graceful inline
           Foundry fallback if mounted input is missing).
  Step 1 : Fast runtime setup: clean-room Python deps (`nvdiffrast` banned), Vulkan/Xvfb/FFmpeg
           libs + `nvidia_icd.json` pinning, parallel Blender 4.2.3 LTS + Godot 4.4.1 Linux
           install, C++20 `libproject54_core.so` build, and 0.90 MB CC0 `.opus` audio bank.
  Step 2 : Shot 1 Diorama Assembly + Cycles OptiX 256 spp + 4K UV2 Lightmap + glTF PBR Parity
           (`v3_assemble_shot1_diorama.py`) -> `shot1_v3_cycles_1080p.png`,
           `shot1_v3_ads_closeup.png`, `shot1_v3_cycles_6crop_contact_sheet.png`,
           `hill_a1_shot1_static_v3.glb`, `hill_a1_shot1_lightmap_4k.exr`, `prefabs/*.glb`.
  Step 3 : Real-Time Godot 4.4.1 Forward+ Vulkan Headless Capture on NVIDIA GPU via
           `launch_godot_cloud.py --mode capture` -> `shot1_v3_vulkan_720p.png`, 5-frame
           slow-pan (`shot1_v3_vulkan_pan_01..05.png` + `shot1_v3_vulkan_pan_strip.png`),
           `shot1_v3_vulkan_6crop_contact_sheet.png` + `shot1_v3_vulkan_6crop_metrics.json`,
           and `realtime_vulkan_telemetry.json`.
  Step 4 : Package `project54_v3_phase3a_assets.zip` (<= 180 MB) right at `/kaggle/working/`,
           sync exact `pck_mb` into `realtime_vulkan_telemetry.json`, run
           `qa/automated-checks/run_v3_qa_gates.py --phase 3a_gate`, and mirror ALL key
           inspection PNGs & JSONs cleanly to `/kaggle/working/` root.
  Step 5 : Purge all `/tmp` caches & redundant scratch dirs for 5-second `kaggle kernels output`.

Usage:
  Local verification (0% GPU, 0 downloads):
      python v3-cloud-pipeline/kaggle-shot1-gate-runner/run_v3_shot1_gate_kaggle.py --dry-run

  Kaggle Cloud GPU T4 x2 (script kernel):
      python run_v3_shot1_gate_kaggle.py
"""
from __future__ import annotations

import argparse
import asyncio
import datetime
import hashlib
import importlib.util
import json
import os
import platform
import py_compile
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

# Commercial Clean-Room Runtime Invariant
assert "nvdiffrast" not in sys.modules, "Commercial clean-room violation: restricted rasterizer loaded!"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# =============================================================================
# 1. CONSTANTS & APPROVED $0.00 CLEAN-ROOM TOOLING
# =============================================================================
KERNEL_SLUG_EXPECTED = "nhannt910/project-54-v3-shot1-gate"
UPSTREAM_FOUNDRY_SLUG = "nhannt910/project-54-v3-asset-foundry"
REPO_URL_DEFAULT = "https://github.com/NGrey9/mythforge-interactive.git"

GODOT_VERSION = "4.4.1-stable"
GODOT_LINUX_URL = (
    f"https://github.com/godotengine/godot/releases/download/"
    f"{GODOT_VERSION}/Godot_v{GODOT_VERSION}_linux.x86_64.zip"
)

BLENDER_VERSION = "4.2.3"
BLENDER_ARCHIVE_NAME = f"blender-{BLENDER_VERSION}-linux-x64.tar.xz"
BLENDER_MIRRORS: Tuple[str, ...] = (
    f"https://download.blender.org/release/Blender4.2/{BLENDER_ARCHIVE_NAME}",
    f"https://mirror.clarkson.edu/blender/release/Blender4.2/{BLENDER_ARCHIVE_NAME}",
    f"https://mirrors.ocf.berkeley.edu/blender/release/Blender4.2/{BLENDER_ARCHIVE_NAME}",
    f"https://ftp.nluug.nl/pub/graphics/blender/release/Blender4.2/{BLENDER_ARCHIVE_NAME}",
)

# Lightweight fast-loop runtime deps (normal mounted Kernel 1 mode -> installs in ~10s)
FAST_LOOP_PIP_PACKAGES: Tuple[str, ...] = (
    "opencv-python-headless",
    "pillow",
    "fastapi",
    "uvicorn",
    "websockets",
)

# Extra packages installed ONLY if mounted Foundry input is missing and inline fallback runs
INLINE_FOUNDRY_EXTRA_PIP: Tuple[str, ...] = (
    "trimesh",
    "einops",
    "huggingface_hub",
    "diffusers",
    "transformers",
    "accelerate",
    "scipy",
)

APT_VULKAN_PACKAGES: Tuple[str, ...] = (
    "xvfb",
    "vulkan-tools",
    "libvulkan-dev",
    "libvulkan1",
    "libx11-dev",
    "libxcursor1",
    "libxinerama1",
    "libxrandr2",
    "libxi6",
    "libxext6",
    "libxfixes3",
    "libfontconfig1",
    "ffmpeg",
)

REQUIRED_REPO_SCRIPTS: Tuple[str, ...] = (
    "v3-cloud-pipeline/v3_assemble_shot1_diorama.py",
    "v3-cloud-pipeline/v3_asset_foundry_t4x2.py",
    "v3-cloud-pipeline/v3_mantaflow_vfx_baker.py",
    "cloud-server/native/build_native.py",
    "cloud-server/v2/fetch_cc0_audio_bank.py",
    "cloud-server/v2/launch_godot_cloud.py",
    "qa/realism-eval/generate_6crop_contact_sheet.py",
    "qa/automated-checks/run_v3_qa_gates.py",
    "art-pipeline/concept-references/concept_01_hill_a1_bunker_dawn.jpg",
)

MAX_PHASE3A_ZIP_MB = 180.0
TAIL_LIMIT = 4000


def utc_now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


def log(stage: str, msg: str) -> None:
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%S")
    print(f"[{ts} UTC] [{stage}] {msg}", flush=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def file_mb(path: Path) -> float:
    return round(path.stat().st_size / (1024.0 * 1024.0), 3) if path.is_file() else 0.0


def disk_summary(paths: Sequence[Path]) -> Dict[str, Any]:
    info: Dict[str, Any] = {}
    for p in paths:
        probe = p
        while not probe.exists() and probe.parent != probe:
            probe = probe.parent
        try:
            du = shutil.disk_usage(probe)
            info[str(p)] = {
                "total_gb": round(du.total / (1024.0**3), 2),
                "used_gb": round(du.used / (1024.0**3), 2),
                "free_gb": round(du.free / (1024.0**3), 2),
            }
        except OSError as exc:
            info[str(p)] = {"error": str(exc)}
    return info


def assert_cleanroom_modules() -> None:
    """Enforce zero banned non-commercial rasterizer modules in active interpreter."""
    assert "nvdiffrast" not in sys.modules, "CLEAN-ROOM ABORT: restricted rasterizer module loaded!"
    if importlib.util.find_spec("nvdiffrast") is not None:
        raise RuntimeError("CLEAN-ROOM ABORT: restricted rasterizer package detected on sys.path!")


def resolve_optional_sketchfab_token() -> Tuple[Optional[str], str]:
    env_tok = os.environ.get("SKETCHFAB_API_TOKEN", "").strip()
    if env_tok:
        return env_tok, "env"
    try:
        from kaggle_secrets import UserSecretsClient  # type: ignore

        sec_val = UserSecretsClient().get_secret("SKETCHFAB_API_TOKEN")
        if sec_val and str(sec_val).strip():
            return str(sec_val).strip(), "kaggle_secrets"
    except Exception:
        pass
    return None, "absent_zero_auth_mode"


# =============================================================================
# 2. INCREMENTAL RUN REPORT RECORDER
# =============================================================================
class Shot1GateRunReport:
    """Writes incremental JSON reports to /kaggle/working/shot1_gate_run_report.json."""

    def __init__(self, work_dir: Path, dry_run: bool) -> None:
        self.work_dir = work_dir
        self.logs_dir = work_dir / "logs"
        self.report_path = work_dir / "shot1_gate_run_report.json"
        self.data: Dict[str, Any] = {
            "schema_version": "3.1.0",
            "project": "Project: 54",
            "studio": "MythForge Interactive",
            "kernel_role": "v3_shot1_gate",
            "kernel_slug": KERNEL_SLUG_EXPECTED,
            "upstream_foundry_slug": UPSTREAM_FOUNDRY_SLUG,
            "phase": "3a_gate",
            "theater": "hill_a1_shot1_1954",
            "mode": "dry_run" if dry_run else "kaggle_cloud_gpu",
            "budget_usd": 0.0,
            "commercial_cleanroom": True,
            "started_utc": utc_now_iso(),
            "finished_utc": None,
            "overall_status": "RUNNING",
            "host_platform": platform.platform(),
            "python_version": platform.python_version(),
            "gpu_hardware": None,
            "git_commit_sha": None,
            "foundry_mount": None,
            "steps": {},
            "artifacts": {},
            "warnings": [],
            "errors": [],
        }
        self._flush()

    def _flush(self) -> None:
        try:
            self.work_dir.mkdir(parents=True, exist_ok=True)
            tmp_path = self.report_path.with_suffix(".json.tmp")
            tmp_path.write_text(json.dumps(self.data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            os.replace(tmp_path, self.report_path)
        except OSError as exc:
            log("REPORT", f"WARN: Could not flush report {self.report_path}: {exc}")

    def record_step(self, step_id: str, payload: Dict[str, Any]) -> None:
        self.data["steps"][step_id] = payload
        if payload.get("status") == "FAIL":
            self.data["errors"].append({"step": step_id, "error": payload.get("error", "unknown error")})
        elif payload.get("status") == "WARN" and payload.get("warning"):
            self.data["warnings"].append({"step": step_id, "warning": payload["warning"]})
        self._flush()

    def register_artifact(self, key: str, path: Path) -> None:
        if path.is_file():
            self.data["artifacts"][key] = {
                "path": str(path),
                "size_mb": file_mb(path),
                "sha256": sha256_file(path),
            }
            self._flush()

    def finalize(self, overall_status: str) -> None:
        self.data["overall_status"] = overall_status
        self.data["finished_utc"] = utc_now_iso()
        self._flush()


def run_logged_cmd(
    step_id: str,
    cmd: Sequence[str],
    logs_dir: Path,
    cwd: Optional[Path] = None,
    env: Optional[Dict[str, str]] = None,
    timeout_sec: Optional[int] = None,
) -> Tuple[int, str, Path]:
    """Stream subprocess output to both stdout and per-step log file."""
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_path = logs_dir / f"{step_id}.log"
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)

    cmd_str = " ".join(str(c) for c in cmd)
    log(step_id, f"$ {cmd_str}")

    proc = subprocess.Popen(
        [str(c) for c in cmd],
        cwd=str(cwd) if cwd else None,
        env=merged_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )

    chunks: List[str] = []
    t_start = time.monotonic()
    with log_path.open("w", encoding="utf-8", errors="replace") as lf:
        lf.write(f"# CMD: {cmd_str}\n# CWD: {cwd}\n# START: {utc_now_iso()}\n\n")
        assert proc.stdout is not None
        for line in proc.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()
            lf.write(line)
            chunks.append(line)
            if timeout_sec and (time.monotonic() - t_start) > timeout_sec:
                proc.kill()
                lf.write(f"\n[TIMEOUT] Exceeded {timeout_sec}s limit.\n")
                break
        rc = proc.wait(timeout=30)
        lf.write(f"\n# EXIT: {rc} | END: {utc_now_iso()}\n")

    return rc, "".join(chunks)[-TAIL_LIMIT:], log_path


# =============================================================================
# 3. MOUNTED KERNEL 1 FOUNDRY AUTO-DISCOVERY & ZERO-COPY MANIFEST PATH REMAPPER
# =============================================================================
def _looks_like_v3_assets_dir(d: Path) -> bool:
    if not d.is_dir():
        return False
    return (
        (d / "foundry_manifest_v3.json").is_file()
        or (d / "heroes").is_dir()
        or (d / "pbr_ambientcg").is_dir()
        or (d / "polyhaven").is_dir()
    )


def discover_mounted_v3_assets(explicit_dir: Optional[Path] = None) -> Optional[Path]:
    """
    Auto-discover Kernel 1 mounted output `/kaggle/input/project54-v3-asset-foundry/v3_assets`
    across all Kaggle mount path conventions.
    """
    if explicit_dir is not None and _looks_like_v3_assets_dir(explicit_dir):
        return explicit_dir.resolve()

    priority_candidates = [
        Path("/kaggle/input/project-54-v3-asset-foundry/v3_assets"),
        Path("/kaggle/input/notebooks/nhannt910/project-54-v3-asset-foundry/v3_assets"),
        Path("/kaggle/input/project-54-v3-asset-foundry"),
        Path("/kaggle/input/notebooks/nhannt910/project-54-v3-asset-foundry"),
        Path("/kaggle/input/project54-v3-asset-foundry/v3_assets"),
        Path("/kaggle/input/notebooks/nhannt910/project54-v3-asset-foundry/v3_assets"),
        Path("/kaggle/input/project54-v3-asset-foundry"),
        Path("/kaggle/input/notebooks/nhannt910/project54-v3-asset-foundry"),
    ]
    for cand in priority_candidates:
        if _looks_like_v3_assets_dir(cand):
            return cand.resolve()

    kaggle_input = Path("/kaggle/input")
    if kaggle_input.is_dir():
        # Bounded recursive search up to depth 4
        for root, dirs, files in os.walk(kaggle_input):
            rp = Path(root)
            rel_depth = len(rp.relative_to(kaggle_input).parts)
            if rel_depth > 4:
                dirs[:] = []
                continue
            if rp.name == "v3_assets" and _looks_like_v3_assets_dir(rp):
                return rp.resolve()
            if "foundry_manifest_v3.json" in files:
                sub = rp / "v3_assets"
                if _looks_like_v3_assets_dir(sub):
                    return sub.resolve()
                if _looks_like_v3_assets_dir(rp):
                    return rp.resolve()
    return None


def _remap_single_path_str(val: str, mounted_root: Path, old_prefixes: Sequence[str]) -> Tuple[str, bool]:
    """Remap an absolute path recorded during Kernel 1 (/kaggle/working/v3_assets/...) onto mounted_root."""
    norm = val.replace("\\", "/")
    if "/" not in norm:
        return val, False
    # Fast check: already exists as-is
    if Path(val).exists():
        return val, False

    for pref in old_prefixes:
        if not pref:
            continue
        pref_clean = pref.replace("\\", "/").rstrip("/")
        if norm == pref_clean:
            return str(mounted_root), True
        if norm.startswith(pref_clean + "/"):
            rel = norm[len(pref_clean) + 1 :]
            cand = mounted_root / rel
            if cand.exists():
                return str(cand), True

    # Generic fallback: slice after '/v3_assets/' token
    marker = "/v3_assets/"
    if marker in norm:
        rel = norm.split(marker, 1)[1]
        cand = mounted_root / rel
        if cand.exists():
            return str(cand), True

    return val, False


def remap_manifest_paths(
    manifest_data: Any,
    mounted_root: Path,
    extra_old_prefixes: Sequence[str] = (),
) -> Tuple[Any, Dict[str, int]]:
    """Recursively rewrite stale Kernel 1 /kaggle/working/v3_assets paths inside foundry_manifest_v3.json."""
    old_prefixes: List[str] = ["/kaggle/working/v3_assets"]
    if isinstance(manifest_data, dict):
        rec_out = manifest_data.get("out_dir")
        if isinstance(rec_out, str) and rec_out.strip():
            old_prefixes.append(rec_out.strip())
    for ep in extra_old_prefixes:
        if ep and ep not in old_prefixes:
            old_prefixes.append(ep)

    stats = {"remapped": 0, "existing_untouched": 0}

    def _walk(node: Any) -> Any:
        if isinstance(node, dict):
            return {k: _walk(v) for k, v in node.items()}
        if isinstance(node, list):
            return [_walk(v) for v in node]
        if isinstance(node, str) and ("/" in node or "\\" in node):
            new_val, changed = _remap_single_path_str(node, mounted_root, old_prefixes)
            if changed:
                stats["remapped"] += 1
            elif Path(node).exists():
                stats["existing_untouched"] += 1
            return new_val
        return node

    rewritten = _walk(manifest_data)
    return rewritten, stats


def stage_mounted_v3_assets(mounted_dir: Path, stage_dir: Path) -> Tuple[Path, Dict[str, Any]]:
    """
    Create a zero-copy symlink staging directory in /tmp/p54_mounted_v3_assets pointing to
    read-only Kernel 1 mounted assets, with a freshly rewritten `foundry_manifest_v3.json`
    so every PBR/HDRI/hero path resolves 100% cleanly on Kernel 2 with 0 duplicate disk bytes!
    """
    if stage_dir.exists():
        shutil.rmtree(stage_dir, ignore_errors=True)
    stage_dir.mkdir(parents=True, exist_ok=True)

    linked_entries: List[str] = []
    for item in sorted(mounted_dir.iterdir()):
        if item.name == "foundry_manifest_v3.json":
            continue
        dst = stage_dir / item.name
        try:
            os.symlink(item.resolve(), dst, target_is_directory=item.is_dir())
        except OSError:
            # Windows dry-run fallback without symlink privilege
            if item.is_dir():
                shutil.copytree(item, dst)
            else:
                shutil.copy2(item, dst)
        linked_entries.append(item.name)

    # Pull provenance/licenses from mount parent if Kernel 1 stored them at mount root
    parent_mount = mounted_dir.parent
    for aux_name in ("ASSET_PROVENANCE.json", "THIRD_PARTY_LICENSES.md", "foundry_manifest_v3.json"):
        if not (stage_dir / aux_name).exists() and aux_name != "foundry_manifest_v3.json":
            cand = parent_mount / aux_name
            if cand.is_file():
                shutil.copy2(cand, stage_dir / aux_name)
                linked_entries.append(f"parent:{aux_name}")

    # Rewrite foundry_manifest_v3.json paths -> mounted_dir
    manifest_src = mounted_dir / "foundry_manifest_v3.json"
    if not manifest_src.is_file() and (parent_mount / "foundry_manifest_v3.json").is_file():
        manifest_src = parent_mount / "foundry_manifest_v3.json"

    remap_stats: Dict[str, int] = {"remapped": 0, "existing_untouched": 0}
    manifest_present = False
    if manifest_src.is_file():
        manifest_present = True
        raw_manifest = json.loads(manifest_src.read_text(encoding="utf-8"))
        rewritten, remap_stats = remap_manifest_paths(raw_manifest, mounted_dir)
        (stage_dir / "foundry_manifest_v3.json").write_text(
            json.dumps(rewritten, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    hero_glbs = sorted((stage_dir / "heroes").glob("*.glb")) if (stage_dir / "heroes").is_dir() else []
    vfx_pngs = sorted((stage_dir / "vfx").glob("fx_*_8x8*.png")) if (stage_dir / "vfx").is_dir() else []

    return stage_dir, {
        "mounted_source": str(mounted_dir),
        "staged_dir": str(stage_dir),
        "manifest_present": manifest_present,
        "manifest_remap_stats": remap_stats,
        "linked_entries": linked_entries,
        "hero_glb_count": len(hero_glbs),
        "hero_glbs": [p.name for p in hero_glbs],
        "vfx_flipbook_count": len(vfx_pngs),
    }


# =============================================================================
# 4. STEP 0 — HARD GPU CHECK, FRESH GIT CLONE & MOUNTED FOUNDRY DISCOVERY
# =============================================================================
def step_0_verify_gpu_clone_and_mount(
    args: argparse.Namespace,
    report: Shot1GateRunReport,
) -> Tuple[Path, Optional[Path], Dict[str, Any]]:
    t0 = time.perf_counter()
    started = utc_now_iso()

    nvidia_smi = shutil.which("nvidia-smi")
    if not nvidia_smi:
        err = "HARD GPU ABORT (exit 2): 'nvidia-smi' not found. Enable Kaggle Accelerator -> GPU T4 x2."
        log("STEP_0", err)
        report.record_step("step_0_gpu_repo_mount", {
            "status": "FAIL",
            "started_utc": started,
            "ended_utc": utc_now_iso(),
            "elapsed_sec": round(time.perf_counter() - t0, 2),
            "error": err,
        })
        report.finalize("ABORTED_NO_NVIDIA_GPU")
        sys.exit(2)

    smi = subprocess.run(
        [
            nvidia_smi,
            "--query-gpu=index,name,memory.total,memory.free,driver_version,pci.bus_id",
            "--format=csv,noheader",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    gpu_lines = [ln.strip() for ln in (smi.stdout or "").splitlines() if ln.strip()]
    if smi.returncode != 0 or not gpu_lines:
        err = f"HARD GPU ABORT (exit 2): nvidia-smi returned exit={smi.returncode} with 0 NVIDIA GPUs."
        log("STEP_0", err)
        report.record_step("step_0_gpu_repo_mount", {
            "status": "FAIL",
            "started_utc": started,
            "ended_utc": utc_now_iso(),
            "elapsed_sec": round(time.perf_counter() - t0, 2),
            "error": err,
        })
        report.finalize("ABORTED_NO_NVIDIA_GPU")
        sys.exit(2)

    gpus: List[Dict[str, str]] = []
    for ln in gpu_lines:
        parts = [p.strip() for p in ln.split(",")]
        if len(parts) >= 6:
            gpus.append({
                "index": parts[0],
                "name": parts[1],
                "memory_total": parts[2],
                "memory_free": parts[3],
                "driver_version": parts[4],
                "pci_bus_id": parts[5],
            })
        else:
            gpus.append({"raw": ln})

    disks = disk_summary([Path("/"), Path("/tmp"), args.work_dir])
    report.data["gpu_hardware"] = {"gpu_count": len(gpus), "gpus": gpus, "disks": disks}
    log("STEP_0", f"Verified {len(gpus)} NVIDIA GPU(s): " + " | ".join(f"{g.get('name', g.get('raw'))} ({g.get('memory_total', '?')})" for g in gpus))

    # Fresh shallow clone of latest GitHub commit so every look-dev/shader tweak takes effect immediately!
    repo_dir = args.repo_dir
    if repo_dir.exists():
        shutil.rmtree(repo_dir, ignore_errors=True)
    repo_dir.parent.mkdir(parents=True, exist_ok=True)

    clone_cmd = ["git", "clone", "--depth", "1"]
    if args.repo_branch:
        clone_cmd.extend(["--branch", args.repo_branch])
    clone_cmd.extend([args.repo_url, str(repo_dir)])

    rc, out_tail, log_path = run_logged_cmd("step_0_git_clone", clone_cmd, report.logs_dir, timeout_sec=180)
    if rc != 0:
        raise RuntimeError(f"git clone failed (exit={rc}): {out_tail[-600:]}")

    git_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(repo_dir), text=True).strip()
    report.data["git_commit_sha"] = git_sha
    log("STEP_0", f"Cloned {args.repo_url} @ {git_sha[:12]} -> {repo_dir}")

    # Auto-discover mounted Kernel 1 Foundry output
    mounted_dir = discover_mounted_v3_assets(args.assets_dir)
    staged_assets_dir: Optional[Path] = None
    mount_info: Dict[str, Any]

    if mounted_dir is not None:
        staged_assets_dir, mount_info = stage_mounted_v3_assets(mounted_dir, Path("/tmp/p54_mounted_v3_assets"))
        mount_info["mode"] = "mounted_kernel1_input"
        log(
            "STEP_0",
            f"Mounted Kernel 1 Foundry assets: {mounted_dir} -> {staged_assets_dir} "
            f"({mount_info['hero_glb_count']} hero GLBs, {mount_info['vfx_flipbook_count']} VFX flipbooks, "
            f"{mount_info['manifest_remap_stats']['remapped']} manifest paths remapped!)",
        )
        # Mirror Kernel 1 provenance ledger into both /kaggle/working/ root and /tmp/p54_repo
        for fname, repo_rel in (
            ("ASSET_PROVENANCE.json", "art-pipeline/ASSET_PROVENANCE.json"),
            ("THIRD_PARTY_LICENSES.md", "THIRD_PARTY_LICENSES.md"),
            ("foundry_manifest_v3.json", ""),
        ):
            src_f = staged_assets_dir / fname
            if src_f.is_file():
                shutil.copy2(src_f, args.work_dir / fname)
                if repo_rel:
                    shutil.copy2(src_f, repo_dir / repo_rel)
    else:
        mount_info = {
            "mode": "inline_fallback_needed",
            "mounted_source": None,
            "reason": "No mounted /kaggle/input/project54-v3-asset-foundry/v3_assets found; will run Foundry inline.",
        }
        log("STEP_0", f"WARN: {mount_info['reason']}")

    report.data["foundry_mount"] = mount_info
    report.record_step("step_0_gpu_repo_mount", {
        "status": "PASS",
        "started_utc": started,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "gpu_count": len(gpus),
        "gpus": gpus,
        "disks": disks,
        "repo_dir": str(repo_dir),
        "git_commit_sha": git_sha,
        "foundry_mount": mount_info,
        "log_file": str(log_path),
    })
    return repo_dir, staged_assets_dir, mount_info


# =============================================================================
# 5. STEP 1 — FAST RUNTIME SETUP (DEPS + VULKAN ICD + BLENDER + GODOT + C++ + AUDIO)
# =============================================================================
def ensure_nvidia_vulkan_icd() -> Dict[str, Any]:
    """Ensure hardware NVIDIA Vulkan ICD JSON exists and verify vulkaninfo detects NVIDIA."""
    candidates = [
        Path("/usr/share/vulkan/icd.d/nvidia_icd.json"),
        Path("/etc/vulkan/icd.d/nvidia_icd.json"),
        Path("/usr/lib/x86_64-linux-gnu/vulkan/icd.d/nvidia_icd.json"),
        Path("/usr/local/share/vulkan/icd.d/nvidia_icd.json"),
    ]
    icd = next((p for p in candidates if p.is_file()), None)
    created = False
    if icd is None:
        glx_candidates = [
            Path("/usr/lib/x86_64-linux-gnu/libGLX_nvidia.so.0"),
            Path("/usr/lib64/libGLX_nvidia.so.0"),
            Path("/usr/local/nvidia/lib64/libGLX_nvidia.so.0"),
        ]
        glx_lib = next((p for p in glx_candidates if p.is_file()), None)
        if glx_lib is not None:
            icd = Path("/etc/vulkan/icd.d/nvidia_icd.json")
            icd.parent.mkdir(parents=True, exist_ok=True)
            icd.write_text(
                json.dumps(
                    {
                        "file_format_version": "1.0.0",
                        "ICD": {"library_path": str(glx_lib), "api_version": "1.3.0"},
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
            created = True

    vk_device = "unknown"
    if icd is not None:
        os.environ["VK_ICD_FILENAMES"] = str(icd)
        os.environ["VK_DRIVER_FILES"] = str(icd)
        if shutil.which("vulkaninfo"):
            res = subprocess.run(["vulkaninfo", "--summary"], capture_output=True, text=True, check=False)
            m = re.search(r"deviceName\s*=\s*(.+)", res.stdout or "")
            if m:
                vk_device = m.group(1).strip()

    return {"nvidia_icd": str(icd) if icd else None, "icd_created": created, "vulkan_device": vk_device}


def ensure_blender_42_binary(blender_bin: Path) -> Path:
    if blender_bin.is_file():
        os.chmod(blender_bin, 0o755)
        return blender_bin
    which_b = shutil.which("blender")
    if which_b:
        return Path(which_b)

    blender_dir = blender_bin.parent
    archive_path = Path(f"/tmp/{BLENDER_ARCHIVE_NAME}")
    downloaded = False
    for mirror in BLENDER_MIRRORS:
        try:
            log("BLENDER", f"Downloading portable Blender {BLENDER_VERSION} LTS from {mirror}...")
            urllib.request.urlretrieve(mirror, str(archive_path))
            downloaded = True
            break
        except Exception as exc:
            log("BLENDER", f"Mirror failed ({mirror}): {exc}")
    if not downloaded:
        raise RuntimeError(f"Could not download Blender {BLENDER_VERSION} from any official mirror.")

    extract_tmp = Path("/tmp/blender42_shot1_extract")
    if extract_tmp.exists():
        shutil.rmtree(extract_tmp, ignore_errors=True)
    extract_tmp.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive_path, "r:xz") as tf:
        tf.extractall(path=extract_tmp)
    top_dirs = [d for d in extract_tmp.iterdir() if d.is_dir()]
    src_dir = top_dirs[0] if top_dirs else extract_tmp
    if blender_dir.exists():
        shutil.rmtree(blender_dir, ignore_errors=True)
    blender_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src_dir), str(blender_dir))
    archive_path.unlink(missing_ok=True)
    shutil.rmtree(extract_tmp, ignore_errors=True)
    os.chmod(blender_bin, 0o755)
    return blender_bin


def ensure_godot_441_linux(godot_bin: Path) -> Path:
    if godot_bin.is_file():
        os.chmod(godot_bin, 0o755)
        return godot_bin
    godot_dir = godot_bin.parent
    godot_dir.mkdir(parents=True, exist_ok=True)
    zip_path = godot_dir / f"Godot_v{GODOT_VERSION}_linux.x86_64.zip"
    log("GODOT", f"Downloading Godot {GODOT_VERSION} Linux x86_64 -> {godot_dir}...")
    urllib.request.urlretrieve(GODOT_LINUX_URL, str(zip_path))
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(godot_dir)
    zip_path.unlink(missing_ok=True)
    if not godot_bin.is_file():
        cands = sorted(godot_dir.glob("Godot_v*_linux.x86_64"))
        if cands:
            godot_bin = cands[0]
    os.chmod(godot_bin, 0o755)
    return godot_bin


def step_1_setup_fast_runtime(
    args: argparse.Namespace,
    repo_dir: Path,
    need_inline_foundry: bool,
    report: Shot1GateRunReport,
) -> Tuple[Path, Path, Dict[str, Any]]:
    t0 = time.perf_counter()
    started = utc_now_iso()
    assert_cleanroom_modules()

    # 1A. Clean-room pip packages (fast subset when mounted; full Foundry set only on inline fallback)
    pip_pkgs = list(FAST_LOOP_PIP_PACKAGES)
    if need_inline_foundry:
        pip_pkgs.extend(INLINE_FOUNDRY_EXTRA_PIP)

    rc_pip, out_pip, pip_log = run_logged_cmd(
        "step_1a_pip_deps",
        [sys.executable, "-m", "pip", "install", "--no-cache-dir", "-q", *pip_pkgs],
        report.logs_dir,
        timeout_sec=600,
    )
    if rc_pip != 0:
        raise RuntimeError(f"pip install failed (exit={rc_pip}): {out_pip[-800:]}")
    assert_cleanroom_modules()

    # 1B. Vulkan / Xvfb / X11 / FFmpeg runtime libs + NVIDIA ICD pinning
    apt_status = "skipped_non_linux"
    if platform.system().lower() == "linux" and shutil.which("apt-get"):
        apt_env = {"DEBIAN_FRONTEND": "noninteractive"}
        need_apt = any(shutil.which(b) is None for b in ("Xvfb", "vulkaninfo", "ffmpeg"))
        if not Path("/usr/include/vulkan/vulkan.h").is_file() or not Path("/usr/include/X11/Xlib.h").is_file():
            need_apt = True
        if need_apt:
            run_logged_cmd("step_1b_apt_update", ["apt-get", "-qq", "update"], report.logs_dir, env=apt_env, timeout_sec=180)
            rc_apt, out_apt, _ = run_logged_cmd(
                "step_1b_apt_install",
                ["apt-get", "-qq", "install", "-y", "--no-install-recommends", *APT_VULKAN_PACKAGES],
                report.logs_dir,
                env=apt_env,
                timeout_sec=300,
            )
            for alsa_pkg in ("libasound2", "libasound2t64"):
                r_alsa = subprocess.run(
                    ["apt-get", "-qq", "install", "-y", "--no-install-recommends", alsa_pkg],
                    env={**os.environ, **apt_env},
                    capture_output=True,
                    check=False,
                )
                if r_alsa.returncode == 0:
                    break
            apt_status = "installed" if rc_apt == 0 else f"warn_exit_{rc_apt}"
            if rc_apt != 0:
                log("STEP_1", f"WARN: apt-get exited {rc_apt}: {out_apt[-400:]}")
        else:
            apt_status = "already_present"

    vk_info = ensure_nvidia_vulkan_icd()
    log("STEP_1", f"NVIDIA Vulkan ICD pinned: {vk_info}")

    # 1C. Concurrently fetch Blender 4.2.3 LTS + Godot 4.4.1 Linux (saves ~25s per loop!)
    with ThreadPoolExecutor(max_workers=2) as pool:
        fut_blender = pool.submit(ensure_blender_42_binary, args.blender_bin)
        fut_godot = pool.submit(ensure_godot_441_linux, args.godot_bin)
        blender_bin = fut_blender.result()
        godot_bin = fut_godot.result()

    gd_ver = subprocess.check_output([str(godot_bin), "--version"], text=True).strip()
    log("STEP_1", f"Toolchain ready: Blender={blender_bin} | Godot={gd_ver}")

    # 1D. Compile unified C++20 libproject54_core.so + build 0.90 MB CC0 .opus audio bank
    rc_nat, tail_nat, log_nat = run_logged_cmd(
        "step_1d_build_native",
        [sys.executable, str(repo_dir / "cloud-server" / "native" / "build_native.py")],
        report.logs_dir,
        cwd=repo_dir,
        timeout_sec=300,
    )
    if rc_nat != 0:
        raise RuntimeError(f"build_native.py failed (exit={rc_nat}): {tail_nat[-600:]}")

    audio_out = repo_dir / "cloud-server" / "client" / "audio"
    rc_aud, tail_aud, log_aud = run_logged_cmd(
        "step_1d_build_audio",
        [
            sys.executable,
            str(repo_dir / "cloud-server" / "v2" / "fetch_cc0_audio_bank.py"),
            "--output-dir",
            str(audio_out),
            "--offline-synth-only",
        ],
        report.logs_dir,
        cwd=repo_dir,
        timeout_sec=180,
    )
    if rc_aud != 0:
        raise RuntimeError(f"fetch_cc0_audio_bank.py failed (exit={rc_aud}): {tail_aud[-600:]}")

    info = {
        "status": "PASS",
        "started_utc": started,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "pip_packages": pip_pkgs,
        "apt_status": apt_status,
        "vulkan_probe": vk_info,
        "blender_bin": str(blender_bin),
        "godot_bin": str(godot_bin),
        "godot_version": gd_ver,
        "native_lib_exists": (repo_dir / "cloud-server" / "native" / "libproject54_core.so").is_file(),
        "audio_bank_index_exists": (audio_out / "bank_index.json").is_file(),
        "cleanroom_invariant_verified": True,
        "logs": [str(pip_log), str(log_nat), str(log_aud)],
    }
    report.record_step("step_1_fast_runtime_setup", info)
    return blender_bin, godot_bin, vk_info


# =============================================================================
# 6. OPTIONAL INLINE FOUNDRY FALLBACK (ONLY IF MOUNTED KERNEL 1 DIR ABSENT)
# =============================================================================
def step_1b_inline_foundry_fallback(
    args: argparse.Namespace,
    repo_dir: Path,
    blender_bin: Path,
    report: Shot1GateRunReport,
) -> Path:
    t0 = time.perf_counter()
    started = utc_now_iso()
    inline_dir = Path("/tmp/p54_inline_v3_assets")
    inline_dir.mkdir(parents=True, exist_ok=True)
    args.cache_dir.mkdir(parents=True, exist_ok=True)

    token, tok_source = resolve_optional_sketchfab_token()
    sub_env: Dict[str, str] = {
        "HF_HOME": str(args.cache_dir / "hf_home"),
        "HUGGINGFACE_HUB_CACHE": str(args.cache_dir / "hf_home" / "hub"),
        "TORCH_HOME": str(args.cache_dir / "torch_home"),
    }
    if token:
        sub_env["SKETCHFAB_API_TOKEN"] = token

    log("STEP_1B", "Running graceful inline Asset Foundry fallback -> /tmp/p54_inline_v3_assets ...")
    rc_f, tail_f, log_f = run_logged_cmd(
        "step_1b_inline_foundry",
        [
            sys.executable,
            str(repo_dir / "v3-cloud-pipeline" / "v3_asset_foundry_t4x2.py"),
            "--out-dir",
            str(inline_dir),
            "--cache-dir",
            str(args.cache_dir),
            "--repo-dir",
            str(repo_dir),
            "--update-repo-provenance",
        ],
        report.logs_dir,
        cwd=repo_dir,
        env=sub_env,
        timeout_sec=7200,
    )

    # Bake Mantaflow VFX flipbooks into inline_dir/vfx
    vfx_dir = inline_dir / "vfx"
    vfx_dir.mkdir(parents=True, exist_ok=True)
    rc_vfx, tail_vfx, log_vfx = run_logged_cmd(
        "step_1b_inline_vfx",
        [
            str(blender_bin),
            "-b",
            "--factory-startup",
            "-P",
            str(repo_dir / "v3-cloud-pipeline" / "v3_mantaflow_vfx_baker.py"),
            "--",
            "--out",
            str(vfx_dir),
            "--samples",
            str(args.vfx_samples),
        ],
        report.logs_dir,
        cwd=repo_dir,
        timeout_sec=3600,
    )

    for fname, repo_rel in (
        ("ASSET_PROVENANCE.json", "art-pipeline/ASSET_PROVENANCE.json"),
        ("THIRD_PARTY_LICENSES.md", "THIRD_PARTY_LICENSES.md"),
        ("foundry_manifest_v3.json", ""),
    ):
        src = inline_dir / fname
        if src.is_file():
            shutil.copy2(src, args.work_dir / fname)
            if repo_rel:
                shutil.copy2(src, repo_dir / repo_rel)

    payload: Dict[str, Any] = {
        "status": "PASS" if rc_f == 0 else "FAIL",
        "started_utc": started,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "token_mode": tok_source,
        "foundry_exit_code": rc_f,
        "vfx_exit_code": rc_vfx,
        "inline_assets_dir": str(inline_dir),
        "stdout_tail": tail_f[-2000:],
        "logs": [str(log_f), str(log_vfx)],
    }
    if rc_f != 0:
        payload["error"] = f"Inline fallback v3_asset_foundry_t4x2.py failed (exit={rc_f})"
    report.record_step("step_1b_inline_foundry_fallback", payload)
    if rc_f != 0:
        raise RuntimeError(payload["error"])
    return inline_dir


# =============================================================================
# 7. STEP 2 — SHOT 1 DIORAMA ASSEMBLY + CYCLES 256 SPP + 4K LIGHTMAP BAKE
# =============================================================================
def step_2_assemble_shot1(
    args: argparse.Namespace,
    repo_dir: Path,
    blender_bin: Path,
    assets_dir: Path,
    shot1_out: Path,
    report: Shot1GateRunReport,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    started = utc_now_iso()
    shot1_out.mkdir(parents=True, exist_ok=True)

    asm_script = repo_dir / "v3-cloud-pipeline" / "v3_assemble_shot1_diorama.py"
    mosin_glb = assets_dir / "heroes" / "1p_mosin_m44_rigged_v3.glb"
    partial_mode = args.allow_partial_heroes or (not mosin_glb.is_file() and not args.strict_heroes)
    if partial_mode and not args.allow_partial_heroes:
        log(
            "STEP_2",
            "WARN: 1p_mosin_m44_rigged_v3.glb absent in mounted Foundry dir -> passing --allow-partial-heroes "
            "so Cycles, 4K lightmap & Vulkan captures complete transparently.",
        )

    cmd = [
        str(blender_bin),
        "-b",
        "--factory-startup",
        "-P",
        str(asm_script),
        "--",
        "--assets-dir",
        str(assets_dir),
        "--out-dir",
        str(shot1_out),
        "--repo-dir",
        str(repo_dir),
        "--samples",
        str(args.cycles_samples),
        "--ads-samples",
        str(args.ads_samples),
        "--lightmap-samples",
        str(args.lightmap_samples),
    ]
    if partial_mode:
        cmd.append("--allow-partial-heroes")

    rc, out_tail, log_path = run_logged_cmd(
        "step_2_diorama_cycles_lightmap",
        cmd,
        report.logs_dir,
        cwd=repo_dir,
        env={"CYCLES_OPTIX_USE_DENOISER": "1"},
        timeout_sec=3600,
    )

    # Standardize Cycles 6-Crop Contact Sheet filename (`shot1_v3_cycles_6crop_contact_sheet.png`)
    cycles_png = shot1_out / "shot1_v3_cycles_1080p.png"
    ads_png = shot1_out / "shot1_v3_ads_closeup.png"
    cycles_cs_out = shot1_out / "shot1_v3_cycles_6crop_contact_sheet.png"
    cycles_mj_out = shot1_out / "shot1_v3_cycles_6crop_metrics.json"
    asm_cs = shot1_out / "shot1_v3_6crop_contact_sheet.png"
    asm_mj = shot1_out / "shot1_v3_6crop_metrics.json"

    if asm_cs.is_file() and not cycles_cs_out.is_file():
        shutil.copy2(asm_cs, cycles_cs_out)
    if asm_mj.is_file() and not cycles_mj_out.is_file():
        shutil.copy2(asm_mj, cycles_mj_out)

    # Generate Cycles 6-crop sheet if assembler skipped it
    if cycles_png.is_file() and not cycles_cs_out.is_file():
        crop_script = repo_dir / "qa" / "realism-eval" / "generate_6crop_contact_sheet.py"
        concept_img = repo_dir / "art-pipeline" / "concept-references" / "concept_01_hill_a1_bunker_dawn.jpg"
        if crop_script.is_file() and concept_img.is_file():
            run_logged_cmd(
                "step_2_cycles_6crop",
                [
                    sys.executable,
                    str(crop_script),
                    "--concept",
                    str(concept_img),
                    "--render",
                    str(cycles_png),
                    "--out",
                    str(cycles_cs_out),
                    "--metrics-out",
                    str(cycles_mj_out),
                    "--preset",
                    "hill_a1_shot1",
                ],
                report.logs_dir,
                cwd=repo_dir,
                timeout_sec=120,
            )

    # Mirror ALL primary Cycles inspection artifacts right to /kaggle/working/ root!
    root_mirrors = {
        "shot1_v3_cycles_1080p": cycles_png,
        "shot1_v3_ads_closeup": ads_png,
        "shot1_v3_cycles_6crop_contact_sheet": cycles_cs_out,
        "shot1_v3_cycles_6crop_metrics": cycles_mj_out,
        "shot1_v3_telemetry": shot1_out / "shot1_v3_telemetry.json",
    }
    for key, src_p in root_mirrors.items():
        if src_p.is_file():
            dst_p = args.work_dir / src_p.name
            shutil.copy2(src_p, dst_p)
            report.register_artifact(key, dst_p)

    static_glb = shot1_out / "hill_a1_shot1_static_v3.glb"
    lm_exr = shot1_out / "hill_a1_shot1_lightmap_4k.exr"
    report.register_artifact("hill_a1_shot1_static_v3", static_glb)
    report.register_artifact("hill_a1_shot1_lightmap_4k", lm_exr)
    prefab_glbs = sorted((shot1_out / "prefabs").glob("*.glb")) if (shot1_out / "prefabs").is_dir() else []

    payload: Dict[str, Any] = {
        "status": "PASS" if rc == 0 else "FAIL",
        "started_utc": started,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "exit_code": rc,
        "samples": args.cycles_samples,
        "partial_heroes_flag": partial_mode,
        "cycles_1080p_exists": cycles_png.is_file(),
        "ads_closeup_exists": ads_png.is_file(),
        "cycles_6crop_exists": cycles_cs_out.is_file(),
        "static_glb_mb": file_mb(static_glb),
        "lightmap_exr_mb": file_mb(lm_exr),
        "prefab_glbs": [p.name for p in prefab_glbs],
        "stdout_tail": out_tail,
        "log_file": str(log_path),
    }
    if partial_mode and rc == 0:
        payload["status"] = "WARN"
        payload["warning"] = "Assembled with --allow-partial-heroes (1p_mosin_m44_rigged_v3.glb missing)."
    if rc != 0:
        payload["error"] = f"v3_assemble_shot1_diorama.py exited with code {rc}"
    report.record_step("step_2_diorama_cycles_lightmap", payload)
    return payload


# =============================================================================
# 8. STEP 3 — REAL-TIME GODOT 4.4.1 FORWARD+ VULKAN CAPTURE & 5-FRAME SLOW-PAN
# =============================================================================
def stage_godot_runtime_dir(
    repo_dir: Path,
    assets_dir: Path,
    shot1_out: Path,
) -> Path:
    """
    Build a lightweight zero-copy /tmp/p54_godot_stage runtime directory containing file-level
    symlinks to hill_a1_shot1_static_v3.glb, 4K lightmap EXR, prefabs/*.glb, Dawn EXR HDRIs,
    and Mantaflow VFX flipbooks so /kaggle/working/v3_shot1_out never stores duplicate copies!
    """
    stage_dir = Path("/tmp/p54_godot_stage")
    if stage_dir.exists():
        shutil.rmtree(stage_dir, ignore_errors=True)
    stage_dir.mkdir(parents=True, exist_ok=True)

    def _link_file(src: Path, dst: Path) -> None:
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists() or dst.is_symlink():
            dst.unlink()
        os.symlink(src.resolve(), dst)

    static_v3 = shot1_out / "hill_a1_shot1_static_v3.glb"
    if static_v3.is_file():
        _link_file(static_v3, stage_dir / static_v3.name)
        main_gd = repo_dir / "godot-v2" / "scripts" / "MainGame.gd"
        main_txt = main_gd.read_text(encoding="utf-8", errors="replace") if main_gd.is_file() else ""
        if "hill_a1_shot1_static_v3.glb" not in main_txt:
            _link_file(static_v3, stage_dir / "hill_a1_bunker_v2.glb")

    lm_exr = shot1_out / "hill_a1_shot1_lightmap_4k.exr"
    if lm_exr.is_file():
        _link_file(lm_exr, stage_dir / lm_exr.name)

    prefabs_src = shot1_out / "prefabs"
    if prefabs_src.is_dir():
        for glb in sorted(prefabs_src.glob("*.glb")):
            _link_file(glb, stage_dir / "prefabs" / glb.name)

    # Link HDRIs directly from mounted Foundry assets_dir (zero copy!)
    hdri_roots = [assets_dir / "polyhaven" / "hdris", assets_dir / "hdris"]
    seen_hdris: set[str] = set()
    for hr in hdri_roots:
        if not hr.is_dir():
            continue
        for exr in sorted(list(hr.rglob("*.exr")) + list(hr.rglob("*.hdr"))):
            if "lightmap" in exr.name.lower() or exr.name in seen_hdris:
                continue
            _link_file(exr, stage_dir / "hdris" / exr.name)
            seen_hdris.add(exr.name)

    # Link Mantaflow VFX flipbooks directly from mounted Foundry assets_dir
    vfx_src = assets_dir / "vfx"
    if vfx_src.is_dir():
        for f in sorted(vfx_src.iterdir()):
            if f.is_file():
                _link_file(f, stage_dir / "vfx" / f.name)

    return stage_dir


async def _capture_pan_via_live_stream(
    repo_dir: Path,
    godot_bin: Path,
    godot_assets_dir: Path,
    pan_out_dir: Path,
    logs_dir: Path,
    vk_env: Dict[str, str],
    port: int = 8059,
) -> Dict[str, Any]:
    """Capture 5 live Vulkan slow-pan frames via launch_godot_cloud.py --mode stream if capture emitted <5."""
    from PIL import Image  # type: ignore
    import websockets  # type: ignore

    pan_out_dir.mkdir(parents=True, exist_ok=True)
    stream_log = logs_dir / "step_3_pan_stream.log"
    cmd = [
        sys.executable,
        str(repo_dir / "cloud-server" / "v2" / "launch_godot_cloud.py"),
        "--mode",
        "stream",
        "--godot-bin",
        str(godot_bin),
        "--assets-dir",
        str(godot_assets_dir),
        "--scene",
        "hill_a1_bunker",
        "--vulkan-path",
        "auto",
        "--display-num",
        "98",
        "--host",
        "127.0.0.1",
        "--port",
        str(port),
        "--ipc-port",
        str(port + 1),
        "--shm-path",
        "/dev/shm/p54_pan_frame.raw",
        "--width",
        "1280",
        "--height",
        "720",
        "--fps",
        "60",
    ]
    merged_env = {**os.environ, **vk_env}
    log_fh = stream_log.open("w", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(cmd, cwd=str(repo_dir), env=merged_env, stdout=log_fh, stderr=subprocess.STDOUT)
    saved_paths: List[Path] = []
    health_snapshot: Dict[str, Any] = {}

    try:
        ready = False
        for _ in range(120):
            if proc.poll() is not None:
                break
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1.5) as resp:
                    health_snapshot = json.loads(resp.read().decode("utf-8"))
                    if health_snapshot.get("status") == "ok" and int(health_snapshot.get("frame_seq", 0)) > 2:
                        ready = True
                        break
            except Exception:
                pass
            await asyncio.sleep(0.5)

        if not ready:
            raise RuntimeError(f"Live pan stream server did not become ready on :{port} (exit={proc.poll()}).")

        async with websockets.connect(f"ws://127.0.0.1:{port}/ws", max_size=8 * 1024 * 1024) as ws:
            await ws.send(json.dumps({"type": "client_caps", "webcodecs_h264": False}))
            await ws.send(json.dumps({"type": "key", "code": "Enter", "down": True}))
            await asyncio.sleep(0.1)
            await ws.send(json.dumps({"type": "key", "code": "Enter", "down": False}))
            await asyncio.sleep(0.8)

            pan_deltas = [-120.0, 60.0, 60.0, 60.0, 60.0]
            for idx, dx in enumerate(pan_deltas, start=1):
                for _sub in range(6):
                    await ws.send(json.dumps({"type": "mouse_move", "dx": dx / 6.0, "dy": 0.0}))
                    await asyncio.sleep(0.05)
                await asyncio.sleep(0.35)

                with urllib.request.urlopen(f"http://127.0.0.1:{port}/snapshot.jpg", timeout=5.0) as resp:
                    jpg_bytes = resp.read()
                tmp_jpg = Path(f"/tmp/p54_pan_{idx:02d}.jpg")
                tmp_jpg.write_bytes(jpg_bytes)
                out_png = pan_out_dir / f"shot1_v3_vulkan_pan_{idx:02d}.png"
                with Image.open(tmp_jpg) as im:
                    im.convert("RGB").save(out_png, format="PNG", compress_level=1)
                tmp_jpg.unlink(missing_ok=True)
                saved_paths.append(out_png)
                log("STEP_3", f"Captured live Vulkan slow-pan frame {idx}/5 -> {out_png.name}")

        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2.0) as resp:
                health_snapshot = json.loads(resp.read().decode("utf-8"))
        except Exception:
            pass
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        log_fh.close()
        Path("/dev/shm/p54_pan_frame.raw").unlink(missing_ok=True)

    return {
        "saved_paths": [str(p) for p in saved_paths],
        "nvenc_active": bool(health_snapshot.get("nvenc_active", False)),
        "stream_health": health_snapshot,
    }


def stitch_pan_strip(pan_frames: Sequence[Path], out_strip: Path) -> Optional[Path]:
    if not pan_frames:
        return None
    from PIL import Image  # type: ignore

    imgs = [Image.open(p).convert("RGB") for p in pan_frames if p.is_file()]
    if not imgs:
        return None
    tw, th = 640, 360
    strip = Image.new("RGB", (tw * len(imgs), th), (12, 14, 18))
    for i, im in enumerate(imgs):
        strip.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (i * tw, 0))
        im.close()
    strip.save(out_strip, format="PNG", compress_level=2)
    return out_strip


def step_3_vulkan_capture_and_6crop(
    args: argparse.Namespace,
    repo_dir: Path,
    godot_bin: Path,
    vk_info: Dict[str, Any],
    assets_dir: Path,
    shot1_out: Path,
    report: Shot1GateRunReport,
) -> Tuple[Path, Path, Path, Path]:
    t0 = time.perf_counter()
    started = utc_now_iso()

    vulkan_cap_dir = args.work_dir / "v3_vulkan_capture"
    vulkan_cap_dir.mkdir(parents=True, exist_ok=True)
    godot_stage_dir = stage_godot_runtime_dir(repo_dir, assets_dir, shot1_out)

    vk_env: Dict[str, str] = {}
    if vk_info.get("nvidia_icd"):
        vk_env["VK_ICD_FILENAMES"] = str(vk_info["nvidia_icd"])
        vk_env["VK_DRIVER_FILES"] = str(vk_info["nvidia_icd"])

    cap_cmd = [
        sys.executable,
        str(repo_dir / "cloud-server" / "v2" / "launch_godot_cloud.py"),
        "--mode",
        "capture",
        "--godot-bin",
        str(godot_bin),
        "--assets-dir",
        str(godot_stage_dir),
        "--scene",
        "hill_a1_bunker",
        "--capture-shots",
        str(vulkan_cap_dir),
        "--vulkan-path",
        "auto",
        "--width",
        "1280",
        "--height",
        "720",
        "--fps",
        "60",
    ]
    rc_cap, tail_cap, log_cap = run_logged_cmd(
        "step_3_vulkan_capture", cap_cmd, report.logs_dir, cwd=repo_dir, env=vk_env, timeout_sec=360
    )

    vulkan_png = args.work_dir / "shot1_v3_vulkan_720p.png"
    vk_candidates = [
        vulkan_cap_dir / "shot1_v3_vulkan_720p.png",
        vulkan_cap_dir / "05_hill_a1_act4_bunker_to_dawn.png",
        *sorted(vulkan_cap_dir.glob("*hill_a1*.png")),
        *sorted(vulkan_cap_dir.glob("*.png")),
    ]
    found_vk_png = next((p for p in vk_candidates if p.is_file()), None)
    if found_vk_png is not None:
        shutil.copy2(found_vk_png, vulkan_png)
        shutil.copy2(found_vk_png, shot1_out / "shot1_v3_vulkan_720p.png")
        report.register_artifact("shot1_v3_vulkan_720p", vulkan_png)

    # Collect or capture 5 slow-pan frames
    pan_frames: List[Path] = []
    for i in range(1, 6):
        cand = vulkan_cap_dir / f"shot1_v3_vulkan_pan_{i:02d}.png"
        if cand.is_file():
            dst = args.work_dir / cand.name
            shutil.copy2(cand, dst)
            shutil.copy2(cand, shot1_out / cand.name)
            pan_frames.append(dst)

    pan_meta: Dict[str, Any] = {"source": "godot_capture_mode", "nvenc_active": False}
    if len(pan_frames) < 5 and rc_cap == 0:
        log("STEP_3", "Capturing 5-frame live Vulkan slow-pan strip via launch_godot_cloud.py --mode stream...")
        try:
            pan_res = asyncio.run(
                _capture_pan_via_live_stream(
                    repo_dir=repo_dir,
                    godot_bin=godot_bin,
                    godot_assets_dir=godot_stage_dir,
                    pan_out_dir=args.work_dir,
                    logs_dir=report.logs_dir,
                    vk_env=vk_env,
                )
            )
            pan_frames = [Path(p) for p in pan_res["saved_paths"] if Path(p).is_file()]
            for pf in pan_frames:
                shutil.copy2(pf, shot1_out / pf.name)
            pan_meta = {"source": "live_stream_pan", "nvenc_active": pan_res["nvenc_active"]}
        except Exception as exc:
            log("STEP_3", f"WARN: Live slow-pan capture failed (primary capture preserved): {exc}")
            pan_meta = {"source": "failed", "error": str(exc)}

    strip_png = stitch_pan_strip(pan_frames, args.work_dir / "shot1_v3_vulkan_pan_strip.png")
    if strip_png:
        report.register_artifact("shot1_v3_vulkan_pan_strip", strip_png)
    for pf in pan_frames:
        report.register_artifact(pf.stem, pf)

    # Generate Real-Time Vulkan 6-Crop 1:1 Contact Sheet & Pixel Sanity Metrics
    vulkan_cs = args.work_dir / "shot1_v3_vulkan_6crop_contact_sheet.png"
    vulkan_mj = args.work_dir / "shot1_v3_vulkan_6crop_metrics.json"
    crop_script = repo_dir / "qa" / "realism-eval" / "generate_6crop_contact_sheet.py"
    concept_img = repo_dir / "art-pipeline" / "concept-references" / "concept_01_hill_a1_bunker_dawn.jpg"
    vk_crop_summary: Dict[str, Any] = {}

    if vulkan_png.is_file() and crop_script.is_file() and concept_img.is_file():
        rc_c, tail_c, _ = run_logged_cmd(
            "step_3_vulkan_6crop",
            [
                sys.executable,
                str(crop_script),
                "--concept",
                str(concept_img),
                "--render",
                str(vulkan_png),
                "--out",
                str(vulkan_cs),
                "--metrics-out",
                str(vulkan_mj),
                "--preset",
                "hill_a1_shot1",
            ],
            report.logs_dir,
            cwd=repo_dir,
            timeout_sec=120,
        )
        if vulkan_cs.is_file():
            shutil.copy2(vulkan_cs, shot1_out / vulkan_cs.name)
            report.register_artifact("shot1_v3_vulkan_6crop_contact_sheet", vulkan_cs)
        if vulkan_mj.is_file():
            shutil.copy2(vulkan_mj, shot1_out / vulkan_mj.name)
            report.register_artifact("shot1_v3_vulkan_6crop_metrics", vulkan_mj)
            vk_crop_summary = json.loads(vulkan_mj.read_text(encoding="utf-8")).get("summary", {})
        if rc_c != 0:
            log("STEP_3", f"WARN: Vulkan 6-crop generator exited {rc_c}: {tail_c[-400:]}")

    # Write canonical realtime_vulkan_telemetry.json (CHECK_13 schema compliant)
    raw_cloud_tel_path = vulkan_cap_dir / "cloud_telemetry.json"
    vk_tel: Dict[str, Any] = {}
    if raw_cloud_tel_path.is_file():
        vk_tel = json.loads(raw_cloud_tel_path.read_text(encoding="utf-8"))
    vk_tel["pan_frames"] = [p.name for p in pan_frames]
    vk_tel["pan_source"] = pan_meta.get("source")
    vk_tel["nvenc_probe_active"] = pan_meta.get("nvenc_active", False)
    vk_tel["primary_vulkan_png"] = str(vulkan_png) if vulkan_png.is_file() else ""
    vk_tel["primary_vulkan_sha256"] = sha256_file(vulkan_png) if vulkan_png.is_file() else ""
    realtime_tel_path = args.work_dir / "realtime_vulkan_telemetry.json"
    realtime_tel_path.write_text(json.dumps(vk_tel, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    shutil.copy2(realtime_tel_path, shot1_out / "realtime_vulkan_telemetry.json")
    report.register_artifact("realtime_vulkan_telemetry", realtime_tel_path)

    payload: Dict[str, Any] = {
        "status": "PASS" if (rc_cap == 0 and vulkan_png.is_file()) else "FAIL",
        "started_utc": started,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "exit_code": rc_cap,
        "vulkan_png_captured": vulkan_png.is_file(),
        "pan_frame_count": len(pan_frames),
        "pan_meta": pan_meta,
        "vulkan_6crop_summary": vk_crop_summary,
        "telemetry_summary": {
            "avg_fps": vk_tel.get("avg_fps"),
            "fps_1pct_low": vk_tel.get("fps_1pct_low"),
            "peak_vram_gb": vk_tel.get("peak_vram_gb"),
            "draw_calls": vk_tel.get("draw_calls"),
            "pck_mb": vk_tel.get("pck_mb"),
            "render_width": vk_tel.get("render_width"),
            "render_height": vk_tel.get("render_height"),
            "gpu_vendor": vk_tel.get("gpu_vendor"),
        },
        "stdout_tail": tail_cap,
        "log_file": str(log_cap),
    }
    if payload["status"] != "PASS":
        payload["error"] = f"Godot Vulkan capture failed (rc={rc_cap}, png_exists={vulkan_png.is_file()})"
    report.record_step("step_3_vulkan_capture_pan_6crop", payload)
    return vulkan_png, vulkan_cs, vulkan_mj, realtime_tel_path


# =============================================================================
# 9. STEP 4 — PACKAGE <= 180 MB ZIP & EXECUTE MASTER 15-GATE QA (--phase 3a_gate)
# =============================================================================
def package_phase3a_zip(
    assets_dir: Path,
    shot1_out: Path,
    realtime_tel_path: Path,
    zip_path: Path,
    max_mb: float,
) -> Dict[str, Any]:
    """
    Package runtime-ready Phase 3A assets into /kaggle/working/project54_v3_phase3a_assets.zip
    strictly enforcing <= 180 MB ceiling (ordering required runtime assets first).
    """
    candidates: List[Tuple[str, Path, bool]] = []

    static_glb = shot1_out / "hill_a1_shot1_static_v3.glb"
    if static_glb.is_file():
        candidates.append(("hill_a1_shot1_static_v3.glb", static_glb, True))

    prefabs_dir = shot1_out / "prefabs"
    if prefabs_dir.is_dir():
        for glb in sorted(prefabs_dir.glob("*.glb")):
            candidates.append((f"prefabs/{glb.name}", glb, True))

    for fname in ("ASSET_PROVENANCE.json", "THIRD_PARTY_LICENSES.md", "foundry_manifest_v3.json"):
        p = assets_dir / fname
        if p.is_file():
            candidates.append((fname, p, True))

    for fname, p in (
        ("shot1_v3_telemetry.json", shot1_out / "shot1_v3_telemetry.json"),
        ("realtime_vulkan_telemetry.json", realtime_tel_path),
    ):
        if p.is_file():
            candidates.append((fname, p, True))

    # Priority 2: Mantaflow 8x8 VFX flipbooks
    vfx_dir = assets_dir / "vfx"
    if vfx_dir.is_dir():
        for f in sorted(vfx_dir.iterdir()):
            if f.is_file() and f.suffix.lower() in (".png", ".json"):
                candidates.append((f"vfx/{f.name}", f, False))

    # Priority 3: 4K UV2 Cycles Lightmap EXR + Dawn EXR HDRIs
    lm_exr = shot1_out / "hill_a1_shot1_lightmap_4k.exr"
    if lm_exr.is_file():
        candidates.append(("hill_a1_shot1_lightmap_4k.exr", lm_exr, False))

    seen_hdris: set[str] = set()
    for hr in (assets_dir / "polyhaven" / "hdris", assets_dir / "hdris", shot1_out / "hdris"):
        if not hr.is_dir():
            continue
        for exr in sorted(list(hr.rglob("*.exr")) + list(hr.rglob("*.hdr"))):
            if "lightmap" in exr.name.lower() or exr.name in seen_hdris:
                continue
            candidates.append((f"hdris/{exr.name}", exr, False))
            seen_hdris.add(exr.name)

    max_bytes = int(max_mb * 1024 * 1024)
    included: List[Dict[str, Any]] = []
    skipped_for_budget: List[str] = []

    zip_path.parent.mkdir(parents=True, exist_ok=True)
    if zip_path.exists():
        zip_path.unlink()

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for arcname, src, required in candidates:
            cur_size = zip_path.stat().st_size if zip_path.is_file() else 0
            est_add = int(src.stat().st_size * (0.95 if src.suffix.lower() in (".png", ".glb") else 0.72))
            if not required and (cur_size + est_add) > max_bytes:
                skipped_for_budget.append(f"{arcname} ({file_mb(src):.1f} MB)")
                continue
            zf.write(src, arcname=arcname)
            included.append({"arcname": arcname, "src_mb": file_mb(src)})

    final_mb = file_mb(zip_path)
    log("PACKAGE", f"Wrote {zip_path} ({final_mb:.2f} MB / {max_mb:.1f} MB cap, {len(included)} files)")
    return {
        "zip_path": str(zip_path),
        "zip_mb": final_mb,
        "max_mb": max_mb,
        "within_budget": final_mb <= max_mb,
        "included_count": len(included),
        "included_files": included,
        "skipped_for_budget": skipped_for_budget,
    }


def step_4_package_and_qa(
    args: argparse.Namespace,
    repo_dir: Path,
    assets_dir: Path,
    shot1_out: Path,
    vulkan_cs: Path,
    vulkan_mj: Path,
    realtime_tel_path: Path,
    report: Shot1GateRunReport,
) -> Dict[str, Any]:
    # 4A. Package <= 180 MB ZIP right at /kaggle/working/project54_v3_phase3a_assets.zip
    t_pkg = time.perf_counter()
    s_pkg = utc_now_iso()
    zip_path = args.work_dir / "project54_v3_phase3a_assets.zip"
    pkg_info = package_phase3a_zip(
        assets_dir=assets_dir,
        shot1_out=shot1_out,
        realtime_tel_path=realtime_tel_path,
        zip_path=zip_path,
        max_mb=args.max_zip_mb,
    )
    report.register_artifact("project54_v3_phase3a_assets_zip", zip_path)

    # Sync exact packaged zip size into realtime_vulkan_telemetry.json BEFORE CHECK_13 runs
    if realtime_tel_path.is_file() and pkg_info.get("zip_mb", 0.0) > 0:
        vk_tel = json.loads(realtime_tel_path.read_text(encoding="utf-8"))
        vk_tel["pck_mb"] = pkg_info["zip_mb"]
        realtime_tel_path.write_text(json.dumps(vk_tel, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        shutil.copy2(realtime_tel_path, shot1_out / "realtime_vulkan_telemetry.json")

    step_4a = {
        "status": "PASS" if pkg_info["within_budget"] else "WARN",
        "started_utc": s_pkg,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t_pkg, 2),
        **pkg_info,
    }
    if not pkg_info["within_budget"]:
        step_4a["warning"] = f"Packaged zip {pkg_info['zip_mb']} MB > {args.max_zip_mb} MB ceiling."
    report.record_step("step_4a_package_assets_zip", step_4a)

    # 4B. Execute Master 15-Gate V3 QA (--phase 3a_gate)
    t_qa = time.perf_counter()
    s_qa = utc_now_iso()
    for fname, rel_dst in (
        ("ASSET_PROVENANCE.json", "art-pipeline/ASSET_PROVENANCE.json"),
        ("THIRD_PARTY_LICENSES.md", "THIRD_PARTY_LICENSES.md"),
    ):
        src_p = assets_dir / fname
        if src_p.is_file():
            shutil.copy2(src_p, repo_dir / rel_dst)

    qa_json_out = args.work_dir / "v3_phase3a_qa_report.json"
    qa_cmd = [
        sys.executable,
        str(repo_dir / "qa" / "automated-checks" / "run_v3_qa_gates.py"),
        "--phase",
        "3a_gate",
        "--telemetry",
        str(realtime_tel_path),
        "--json-out",
        str(qa_json_out),
    ]
    cycles_cs = args.work_dir / "shot1_v3_cycles_6crop_contact_sheet.png"
    cycles_mj = args.work_dir / "shot1_v3_cycles_6crop_metrics.json"
    if vulkan_cs.is_file() and vulkan_mj.is_file():
        qa_cmd.extend(["--contact-sheet", str(vulkan_cs), "--crop-metrics", str(vulkan_mj)])
    elif cycles_cs.is_file() and cycles_mj.is_file():
        qa_cmd.extend(["--contact-sheet", str(cycles_cs), "--crop-metrics", str(cycles_mj)])

    rc_qa, tail_qa, log_qa = run_logged_cmd(
        "step_4b_v3_qa_gates", qa_cmd, report.logs_dir, cwd=repo_dir, timeout_sec=300
    )
    report.register_artifact("v3_phase3a_qa_report", qa_json_out)

    qa_verdict = "UNKNOWN"
    qa_counts: Dict[str, Any] = {}
    if qa_json_out.is_file():
        qa_data = json.loads(qa_json_out.read_text(encoding="utf-8"))
        qa_verdict = str(qa_data.get("verdict", "UNKNOWN"))
        qa_counts = qa_data.get("counts", {})

    step_4b = {
        "status": "PASS" if rc_qa == 0 else "WARN",
        "started_utc": s_qa,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t_qa, 2),
        "exit_code": rc_qa,
        "qa_verdict": qa_verdict,
        "qa_counts": qa_counts,
        "stdout_tail": tail_qa,
        "log_file": str(log_qa),
    }
    if rc_qa != 0:
        step_4b["warning"] = f"QA 3a_gate returned {qa_verdict} (counts={qa_counts}); artifacts preserved for inspection."
    report.record_step("step_4b_v3_qa_gates", step_4b)
    return {"package": step_4a, "qa": step_4b}


# =============================================================================
# 10. STEP 5 — CLEANUP /tmp CACHES & ROOT INVENTORY
# =============================================================================
def purge_tmp_caches(args: argparse.Namespace, report: Shot1GateRunReport) -> None:
    targets = [
        Path("/tmp/p54_mounted_v3_assets"),
        Path("/tmp/p54_inline_v3_assets"),
        Path("/tmp/p54_godot_stage"),
        args.cache_dir,
        Path("/tmp/p54_mantaflow_cache"),
        Path("/tmp/TripoSG"),
        Path("/tmp/p54_vk_layer"),
        args.blender_bin.parent,
        Path("/tmp/blender42_shot1_extract"),
        Path(f"/tmp/{BLENDER_ARCHIVE_NAME}"),
        args.godot_bin.parent,
        args.repo_dir,
        Path("/dev/shm/p54_frame.raw"),
        Path("/dev/shm/p54_pan_frame.raw"),
    ]
    removed: List[str] = []
    for t in targets:
        if not t.exists():
            continue
        t_posix = t.as_posix()
        if not (t_posix.startswith("/tmp/") or t_posix.startswith("/dev/shm/")):
            continue
        try:
            if t.is_dir():
                shutil.rmtree(t, ignore_errors=True)
            else:
                t.unlink(missing_ok=True)
            removed.append(str(t))
        except OSError:
            pass

    gen_tex = args.work_dir / "v3_shot1_out" / "_generated_textures"
    if gen_tex.is_dir():
        shutil.rmtree(gen_tex, ignore_errors=True)
        removed.append(str(gen_tex))

    root_files = [
        {"name": p.name, "size_mb": file_mb(p)}
        for p in sorted(args.work_dir.iterdir())
        if p.is_file()
    ]
    report.record_step("step_5_cleanup_tmp_caches", {
        "status": "PASS",
        "ended_utc": utc_now_iso(),
        "removed_paths": removed,
        "root_inspection_files": root_files,
        "disk_after_cleanup": disk_summary([Path("/"), Path("/tmp"), args.work_dir]),
    })
    log("CLEANUP", f"Purged {len(removed)} /tmp cache path(s). Root inspection files ready: {len(root_files)}")


# =============================================================================
# 11. LOCAL --dry-run VALIDATOR (0% GPU · 0 DOWNLOADS · TESTS MOUNT REMAPPER)
# =============================================================================
def _self_test_mount_remapper() -> Dict[str, Any]:
    """Verify mounted Kernel 1 manifest path remapping using an isolated temp directory."""
    tmp_root = Path(tempfile.mkdtemp(prefix="p54_shot1_remap_test_"))
    try:
        fake_mount = tmp_root / "mounted_foundry" / "v3_assets"
        pbr_tex = fake_mount / "pbr_ambientcg" / "Concrete034" / "Concrete034_4K_Color.jpg"
        hero_glb = fake_mount / "heroes" / "1p_mosin_m44_rigged_v3.glb"
        vfx_png = fake_mount / "vfx" / "fx_muzzle_8x8_color.png"
        for f in (pbr_tex, hero_glb, vfx_png):
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(b"TEST")

        mock_manifest = {
            "out_dir": "/kaggle/working/v3_assets",
            "stage1_cc0": {
                "ambientcg": {
                    "Concrete034": {
                        "maps": {"color": "/kaggle/working/v3_assets/pbr_ambientcg/Concrete034/Concrete034_4K_Color.jpg"}
                    }
                }
            },
            "stage4_rigging": {
                "mosin_m44": {"file_path": "/kaggle/working/v3_assets/heroes/1p_mosin_m44_rigged_v3.glb"}
            },
        }
        (fake_mount / "foundry_manifest_v3.json").write_text(json.dumps(mock_manifest), encoding="utf-8")

        stage_out = tmp_root / "staged"
        _, info = stage_mounted_v3_assets(fake_mount, stage_out)
        remapped_doc = json.loads((stage_out / "foundry_manifest_v3.json").read_text(encoding="utf-8"))
        remapped_tex = Path(remapped_doc["stage1_cc0"]["ambientcg"]["Concrete034"]["maps"]["color"])
        remapped_glb = Path(remapped_doc["stage4_rigging"]["mosin_m44"]["file_path"])
        ok = (
            remapped_tex.is_file()
            and remapped_glb.is_file()
            and info["manifest_remap_stats"]["remapped"] >= 2
            and info["hero_glb_count"] == 1
            and info["vfx_flipbook_count"] == 1
        )
        return {
            "ok": ok,
            "remapped_count": info["manifest_remap_stats"]["remapped"],
            "remapped_tex_exists": remapped_tex.is_file(),
            "remapped_glb_exists": remapped_glb.is_file(),
        }
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


def run_dry_run(args: argparse.Namespace) -> int:
    t0 = time.perf_counter()
    assert_cleanroom_modules()

    repo_root = args.repo_dir
    if not (repo_root / "v3-cloud-pipeline").is_dir():
        repo_root = Path(__file__).resolve().parents[2]

    work_dir = args.work_dir
    if work_dir.as_posix() == "/kaggle/working" and platform.system().lower() != "linux":
        work_dir = Path(tempfile.mkdtemp(prefix="p54_shot1_gate_dryrun_"))
    report = Shot1GateRunReport(work_dir=work_dir, dry_run=True)

    missing_files: List[str] = []
    compiled_ok: List[str] = []
    compile_errors: List[str] = []

    for rel in REQUIRED_REPO_SCRIPTS:
        p = repo_root / rel
        if not p.is_file():
            missing_files.append(rel)
            continue
        if p.suffix == ".py":
            try:
                py_compile.compile(str(p), doraise=True)
                compiled_ok.append(rel)
            except py_compile.PyCompileError as exc:
                compile_errors.append(f"{rel}: {exc}")

    try:
        py_compile.compile(str(Path(__file__).resolve()), doraise=True)
        compiled_ok.append(Path(__file__).name)
    except py_compile.PyCompileError as exc:
        compile_errors.append(f"{Path(__file__).name}: {exc}")

    # Verify v3_assemble_shot1_diorama.py --dry-run
    sub_dryruns: Dict[str, Any] = {}
    diorama_sp = repo_root / "v3-cloud-pipeline" / "v3_assemble_shot1_diorama.py"
    if diorama_sp.is_file():
        r = subprocess.run(
            [sys.executable, str(diorama_sp), "--dry-run"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        sub_dryruns["diorama_dryrun"] = {
            "exit_code": r.returncode,
            "ok": r.returncode == 0,
            "tail": (r.stdout or r.stderr or "")[-300:].strip(),
        }

    # Verify mount remapper self-test
    remap_test = _self_test_mount_remapper()

    # Verify kernel-metadata.json including kernel_sources!
    meta_path = Path(__file__).resolve().parent / "kernel-metadata.json"
    meta_ok = False
    meta_data: Dict[str, Any] = {}
    if meta_path.is_file():
        meta_data = json.loads(meta_path.read_text(encoding="utf-8"))
        ksources = meta_data.get("kernel_sources", [])
        meta_ok = (
            meta_data.get("id") == KERNEL_SLUG_EXPECTED
            and meta_data.get("code_file") == "run_v3_shot1_gate_kaggle.py"
            and meta_data.get("language") == "python"
            and meta_data.get("kernel_type") == "script"
            and meta_data.get("is_private") is True
            and meta_data.get("enable_gpu") is True
            and meta_data.get("enable_internet") is True
            and isinstance(ksources, list)
            and UPSTREAM_FOUNDRY_SLUG in ksources
        )

    all_ok = (
        not missing_files
        and not compile_errors
        and meta_ok
        and remap_test["ok"]
        and all(v["ok"] for v in sub_dryruns.values())
    )

    plan = {
        "mode": "dry_run",
        "kernel_role": "v3_shot1_gate",
        "budget_usd": 0.0,
        "commercial_cleanroom_asserted": True,
        "repo_root": str(repo_root),
        "kernel_metadata_valid": meta_ok,
        "kernel_slug": meta_data.get("id", ""),
        "kernel_sources": meta_data.get("kernel_sources", []),
        "required_scripts_missing": missing_files,
        "scripts_py_compiled": len(compiled_ok),
        "compile_errors": compile_errors,
        "downstream_dryruns": sub_dryruns,
        "mount_remapper_self_test": remap_test,
        "execution_steps": [
            "step_0: Hard nvidia-smi GPU check (exit 2 if absent) + fresh git clone -> /tmp/p54_repo + mount/remap /kaggle/input/project54-v3-asset-foundry/v3_assets",
            "step_1: Fast clean-room pip + Vulkan/Xvfb/FFmpeg + nvidia_icd.json + parallel Blender 4.2.3 & Godot 4.4.1 Linux + build_native.py + 0.90 MB CC0 audio bank",
            f"step_2: v3_assemble_shot1_diorama.py --samples {args.cycles_samples} -> shot1_v3_cycles_1080p.png, ads_closeup, cycles_6crop, static GLB, 4K EXR lightmap, prefabs",
            "step_3: launch_godot_cloud.py --mode capture (NVIDIA Forward+ Vulkan) -> shot1_v3_vulkan_720p.png + 5-frame slow-pan + vulkan 6-crop + realtime_vulkan_telemetry.json",
            f"step_4: Package <= {args.max_zip_mb:.0f} MB project54_v3_phase3a_assets.zip + run_v3_qa_gates.py --phase 3a_gate + mirror all inspection PNGs/JSONs to /kaggle/working/",
            "step_5: Purge all /tmp caches cleanly",
        ],
        "report_path": str(report.report_path),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "verdict": "PASS" if all_ok else "FAIL",
    }
    report.record_step("dry_run_validation", {"status": plan["verdict"], **plan})
    report.finalize("DRY_RUN_PASS" if all_ok else "DRY_RUN_FAIL")

    print(json.dumps(plan, indent=2, ensure_ascii=False))
    log("DRY-RUN", f"VERDICT: {plan['verdict']} ({plan['elapsed_sec']}s)")
    return 0 if all_ok else 1


# =============================================================================
# 12. CLI & MAIN ORCHESTRATOR
# =============================================================================
def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Project: 54 — V3 Kernel 2: Rapid Shot 1 Cycles + Real-Time Vulkan Gate Runner ($0.00)"
    )
    parser.add_argument("--dry-run", action="store_true", help="Local syntax, metadata & mount-remap check (0% GPU)")
    parser.add_argument("--repo-url", default=REPO_URL_DEFAULT)
    parser.add_argument("--repo-branch", default="")
    parser.add_argument("--repo-dir", type=Path, default=Path("/tmp/p54_repo"))
    parser.add_argument("--assets-dir", type=Path, default=None, help="Optional explicit mounted v3_assets directory")
    parser.add_argument("--work-dir", type=Path, default=Path("/kaggle/working"))
    parser.add_argument("--cache-dir", type=Path, default=Path("/tmp/p54_v3_cache"))
    parser.add_argument("--blender-bin", type=Path, default=Path("/tmp/blender42/blender"))
    parser.add_argument("--godot-bin", type=Path, default=Path(f"/tmp/godot/Godot_v{GODOT_VERSION}_linux.x86_64"))
    parser.add_argument("--vfx-samples", type=int, default=24)
    parser.add_argument("--cycles-samples", type=int, default=256)
    parser.add_argument("--ads-samples", type=int, default=128)
    parser.add_argument("--lightmap-samples", type=int, default=64)
    parser.add_argument("--max-zip-mb", type=float, default=MAX_PHASE3A_ZIP_MB)
    parser.add_argument("--allow-partial-heroes", action="store_true")
    parser.add_argument("--strict-heroes", action="store_true", help="Fail Step 2 immediately if any Hero is absent")
    parser.add_argument("--keep-tmp", action="store_true", help="Keep /tmp caches after run (debug only)")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    assert_cleanroom_modules()
    args = parse_args(argv)

    if args.dry_run:
        return run_dry_run(args)

    work_dir = args.work_dir
    shot1_out = work_dir / "v3_shot1_out"
    report = Shot1GateRunReport(work_dir=work_dir, dry_run=False)

    had_fatal_error = False
    repo_dir = args.repo_dir

    try:
        # Step 0: Hard NVIDIA GPU check (exit 2 if absent) + fresh Git clone + discover mounted Kernel 1 assets
        repo_dir, staged_assets_dir, mount_info = step_0_verify_gpu_clone_and_mount(args, report)
        need_inline_foundry = staged_assets_dir is None

        # Step 1: Fast runtime setup (clean-room deps + Vulkan ICD + parallel Blender/Godot + C++20 + CC0 audio)
        blender_bin, godot_bin, vk_info = step_1_setup_fast_runtime(args, repo_dir, need_inline_foundry, report)

        # Step 1B: Graceful fallback ONLY if mounted Kernel 1 input was absent
        if staged_assets_dir is None:
            staged_assets_dir = step_1b_inline_foundry_fallback(args, repo_dir, blender_bin, report)
        else:
            # Ensure VFX flipbooks exist even if Kernel 1 skipped Step 3
            vfx_check = staged_assets_dir / "vfx"
            has_vfx = vfx_check.is_dir() and any(vfx_check.glob("fx_*_8x8*.png"))
            if not has_vfx:
                log("STEP_1B", "Mounted v3_assets has 0 VFX flipbooks -> baking Mantaflow VFX into /tmp staging...")
                if vfx_check.is_symlink():
                    vfx_check.unlink()
                vfx_check.mkdir(parents=True, exist_ok=True)
                run_logged_cmd(
                    "step_1b_missing_vfx_bake",
                    [
                        str(blender_bin),
                        "-b",
                        "--factory-startup",
                        "-P",
                        str(repo_dir / "v3-cloud-pipeline" / "v3_mantaflow_vfx_baker.py"),
                        "--",
                        "--out",
                        str(vfx_check),
                        "--samples",
                        str(args.vfx_samples),
                    ],
                    report.logs_dir,
                    cwd=repo_dir,
                    timeout_sec=3600,
                )

        # Step 2: Shot 1 Diorama Assembly + Cycles 256 spp + 4K Lightmap Bake
        try:
            s2 = step_2_assemble_shot1(args, repo_dir, blender_bin, staged_assets_dir, shot1_out, report)
            if s2["status"] == "FAIL":
                had_fatal_error = True
        except Exception as exc:
            had_fatal_error = True
            log("STEP_2", f"ERROR: {exc}")
            report.record_step("step_2_diorama_cycles_lightmap", {"status": "FAIL", "ended_utc": utc_now_iso(), "error": str(exc)})

        # Step 3: Real-Time Godot 4.4.1 Forward+ Vulkan Capture + 5-Frame Slow-Pan + 6-Crop Contact Sheet
        vulkan_cs = work_dir / "shot1_v3_vulkan_6crop_contact_sheet.png"
        vulkan_mj = work_dir / "shot1_v3_vulkan_6crop_metrics.json"
        realtime_tel = work_dir / "realtime_vulkan_telemetry.json"
        try:
            _, vulkan_cs, vulkan_mj, realtime_tel = step_3_vulkan_capture_and_6crop(
                args, repo_dir, godot_bin, vk_info, staged_assets_dir, shot1_out, report
            )
            if report.data["steps"].get("step_3_vulkan_capture_pan_6crop", {}).get("status") == "FAIL":
                had_fatal_error = True
        except Exception as exc:
            had_fatal_error = True
            log("STEP_3", f"ERROR: {exc}")
            report.record_step("step_3_vulkan_capture_pan_6crop", {"status": "FAIL", "ended_utc": utc_now_iso(), "error": str(exc)})

        # Step 4: Package <= 180 MB ZIP + Master 15-Gate QA (--phase 3a_gate)
        try:
            step_4_package_and_qa(args, repo_dir, staged_assets_dir, shot1_out, vulkan_cs, vulkan_mj, realtime_tel, report)
        except Exception as exc:
            had_fatal_error = True
            log("STEP_4", f"ERROR: {exc}")
            report.record_step("step_4_package_and_qa", {"status": "FAIL", "ended_utc": utc_now_iso(), "error": str(exc)})

    except SystemExit:
        raise
    except Exception as exc:
        had_fatal_error = True
        log("FATAL", f"Unhandled Shot 1 Gate exception: {exc}")
        report.record_step("unhandled_exception", {"status": "FAIL", "ended_utc": utc_now_iso(), "error": str(exc)})
    finally:
        if not args.keep_tmp:
            try:
                purge_tmp_caches(args, report)
            except Exception as exc:
                log("CLEANUP", f"WARN: /tmp purge error: {exc}")
        assert_cleanroom_modules()
        final_status = "COMPLETED_WITH_ERRORS" if had_fatal_error else "COMPLETED_CLEAN"
        report.finalize(final_status)
        log("DONE", f"Kernel 2 Shot 1 Gate Runner finished ({final_status}) -> {report.report_path}")

    return 1 if had_fatal_error else 0


if __name__ == "__main__":
    sys.exit(main())
