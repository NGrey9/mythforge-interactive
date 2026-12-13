#!/usr/bin/env python3
"""
Project: 54 — V3 Phase 3A End-to-End Cloud Gate Runner (Kaggle NVIDIA GPU T4 x2)
================================================================================
Owner: project54-cloud-producer (MythForge Interactive)
Budget: $0.00 Out-of-Pocket (Zero Card Risk · 0% Local Laptop GPU Strain)
Target: Kaggle Cloud Linux NVIDIA GPU (T4 x2, 30 hrs/week free, Internet On)

End-to-End Phase 3A Execution Graph (Hill A1 1954 Shot 1 — Bunker -> Dawn PoC):
  Step 0 : Hard NVIDIA GPU verification (nvidia-smi; hard-abort exit 2 if missing),
           GPU/VRAM/disk audit, fresh clone of NGrey9/mythforge-interactive -> /tmp/p54_repo.
  Step 1 : Clean-room Python & Xvfb/Vulkan runtime dependencies (strictly $0.00,
           commercial clean-room invariant asserted before & after installation).
  Step 2 : Stage 1-4 V3 Clean-Room Asset Foundry (v3_asset_foundry_t4x2.py), auto-injecting
           SKETCHFAB_API_TOKEN from Kaggle User Secrets if configured.
  Step 3 : Headless Blender 4.2.3 LTS Mantaflow 8x8 Volumetric VFX Flipbooks
           (v3_mantaflow_vfx_baker.py @ 24 samples).
  Step 4 : Shot 1 Diorama Assembly + Cycles OptiX 256 spp Asset-Gate + 4K UV2 Lightmap
           + clean glTF PBR Parity export (v3_assemble_shot1_diorama.py).
  Step 5 : Real-Time Godot 4.4.1 Forward+ Vulkan Gate 3A Capture on Real NVIDIA GPU:
           - Download official Godot 4.4.1-stable Linux x86_64 -> /tmp/godot/
           - Compile unified C++20 libproject54_core.so (build_native.py)
           - Build CC0 .opus 3D Spatial Audio Bank (fetch_cc0_audio_bank.py)
           - Launch Godot 4.4.1 Forward+ Vulkan headless (--mode capture) against
             /kaggle/working/v3_shot1_out -> shot1_v3_vulkan_720p.png + 5-frame slow-pan
             strip (shot1_v3_vulkan_pan_01..05.png) + realtime_vulkan_telemetry.json
           - Generate BOTH Cycles & Real-Time Vulkan 6-Crop 1:1 Contact Sheets via
             qa/realism-eval/generate_6crop_contact_sheet.py
           - Execute qa/automated-checks/run_v3_qa_gates.py --phase 3a_gate
           - Package project54_v3_phase3a_assets.zip (<= 180 MB) & purge /tmp caches.

Every step writes structured status, timings, artifact hashes, and stdout/stderr tails
incrementally into /kaggle/working/phase3a_run_report.json so prior outputs and logs
survive even if a downstream stage encounters an error.

Usage:
  Local verification (0% GPU, 0 downloads):
      python v3-cloud-pipeline/kaggle-phase3a-runner/run_v3_phase3a_kaggle.py --dry-run

  Kaggle Cloud GPU T4 x2 (script kernel):
      python run_v3_phase3a_kaggle.py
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
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

# Commercial Clean-Room Runtime Invariant (asserted at startup and after dependency setup)
assert "nvdiffrast" not in sys.modules, "Commercial clean-room violation: restricted rasterizer loaded!"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# =============================================================================
# 1. CONSTANTS & APPROVED $0.00 CLEAN-ROOM TOOLING
# =============================================================================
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

CLEANROOM_PIP_PACKAGES: Tuple[str, ...] = (
    "trimesh",
    "einops",
    "huggingface_hub",
    "diffusers",
    "transformers",
    "accelerate",
    "opencv-python-headless",
    "pillow",
    "scipy",
    "fastapi",
    "uvicorn",
    "websockets",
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
    "v3-cloud-pipeline/v3_asset_foundry_t4x2.py",
    "v3-cloud-pipeline/v3_mpfb2_character_rig_factory.py",
    "v3-cloud-pipeline/v3_mantaflow_vfx_baker.py",
    "v3-cloud-pipeline/v3_assemble_shot1_diorama.py",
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


def resolve_kaggle_sketchfab_token() -> Tuple[Optional[str], str]:
    """Read SKETCHFAB_API_TOKEN from env or Kaggle User Secrets without ever printing its value."""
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
    return None, "absent"


# =============================================================================
# 2. STRUCTURED INCREMENTAL RUN REPORT RECORDER
# =============================================================================
class Phase3ARunReport:
    """Writes incremental JSON reports after every step so partial Kaggle runs stay diagnostic."""

    def __init__(self, work_dir: Path, dry_run: bool) -> None:
        self.work_dir = work_dir
        self.logs_dir = work_dir / "logs"
        self.report_path = work_dir / "phase3a_run_report.json"
        self.data: Dict[str, Any] = {
            "schema_version": "3.0.0",
            "project": "Project: 54",
            "studio": "MythForge Interactive",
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
) -> Tuple[int, str, str, Path]:
    """Execute a subprocess while streaming output to both console and per-step log file."""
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

    combined = "".join(chunks)
    return rc, combined[-TAIL_LIMIT:], "", log_path


# =============================================================================
# 3. STEP 0 — HARD NVIDIA GPU VERIFICATION & FRESH REPOSITORY CLONE
# =============================================================================
def step_0_verify_gpu_and_clone(
    args: argparse.Namespace,
    report: Phase3ARunReport,
) -> Tuple[Dict[str, Any], Path]:
    t0 = time.perf_counter()
    started = utc_now_iso()

    nvidia_smi = shutil.which("nvidia-smi")
    if not nvidia_smi:
        err = "HARD GPU ABORT (exit 2): 'nvidia-smi' not found. Enable Kaggle Accelerator -> GPU T4 x2."
        log("STEP_0", err)
        report.record_step("step_0_gpu_and_repo", {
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
        report.record_step("step_0_gpu_and_repo", {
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
    gpu_summary = {"gpu_count": len(gpus), "gpus": gpus, "disks": disks}
    report.data["gpu_hardware"] = gpu_summary
    log("STEP_0", f"Verified {len(gpus)} NVIDIA GPU(s): " + " | ".join(f"{g.get('name', g.get('raw'))} ({g.get('memory_total', '?')})" for g in gpus))
    log("STEP_0", f"Disk Free: {json.dumps(disks)}")

    repo_dir = args.repo_dir
    if repo_dir.exists():
        shutil.rmtree(repo_dir, ignore_errors=True)
    repo_dir.parent.mkdir(parents=True, exist_ok=True)

    clone_cmd = ["git", "clone", "--depth", "1"]
    if args.repo_branch:
        clone_cmd.extend(["--branch", args.repo_branch])
    clone_cmd.extend([args.repo_url, str(repo_dir)])

    rc, out_tail, _, log_path = run_logged_cmd("step_0_git_clone", clone_cmd, report.logs_dir, timeout_sec=180)
    if rc != 0:
        raise RuntimeError(f"git clone failed (exit={rc}): {out_tail[-600:]}")

    git_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(repo_dir), text=True).strip()
    report.data["git_commit_sha"] = git_sha
    log("STEP_0", f"Cloned {args.repo_url} @ {git_sha[:12]} -> {repo_dir}")

    report.record_step("step_0_gpu_and_repo", {
        "status": "PASS",
        "started_utc": started,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "gpu_count": len(gpus),
        "gpus": gpus,
        "disks": disks,
        "repo_dir": str(repo_dir),
        "git_commit_sha": git_sha,
        "log_file": str(log_path),
    })
    return gpu_summary, repo_dir


# =============================================================================
# 4. STEP 1 — CLEAN-ROOM DEPENDENCIES + NVIDIA VULKAN ICD PINNING
# =============================================================================
def ensure_nvidia_vulkan_icd() -> Dict[str, Any]:
    """Ensure hardware NVIDIA Vulkan ICD JSON exists and verify vulkaninfo reports NVIDIA."""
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
    if icd is not None and shutil.which("vulkaninfo"):
        probe_env = os.environ.copy()
        probe_env["VK_ICD_FILENAMES"] = str(icd)
        probe_env["VK_DRIVER_FILES"] = str(icd)
        res = subprocess.run(["vulkaninfo", "--summary"], env=probe_env, capture_output=True, text=True, check=False)
        m = re.search(r"deviceName\s*=\s*(.+)", res.stdout or "")
        if m:
            vk_device = m.group(1).strip()

    return {"nvidia_icd": str(icd) if icd else None, "icd_created": created, "vulkan_device": vk_device}


def step_1_install_cleanroom_deps(report: Phase3ARunReport) -> Dict[str, Any]:
    t0 = time.perf_counter()
    started = utc_now_iso()
    assert_cleanroom_modules()

    # 1A. Install clean-room Python packages (preserving Kaggle's pre-installed CUDA PyTorch)
    pip_cmd = [sys.executable, "-m", "pip", "install", "--no-cache-dir", "-q", *CLEANROOM_PIP_PACKAGES]
    rc_pip, out_pip, _, pip_log = run_logged_cmd("step_1a_pip_deps", pip_cmd, report.logs_dir, timeout_sec=600)
    if rc_pip != 0:
        raise RuntimeError(f"pip install failed (exit={rc_pip}): {out_pip[-800:]}")

    # 1B. Install missing Xvfb / Vulkan / X11 / FFmpeg runtime libs on Linux
    apt_status = "skipped_non_linux"
    if platform.system().lower() == "linux" and shutil.which("apt-get"):
        apt_env = {"DEBIAN_FRONTEND": "noninteractive"}
        need_apt = any(shutil.which(bin_name) is None for bin_name in ("Xvfb", "vulkaninfo", "ffmpeg"))
        if not Path("/usr/include/vulkan/vulkan.h").is_file() or not Path("/usr/include/X11/Xlib.h").is_file():
            need_apt = True
        if need_apt:
            run_logged_cmd("step_1b_apt_update", ["apt-get", "-qq", "update"], report.logs_dir, env=apt_env, timeout_sec=180)
            rc_apt, out_apt, _, _ = run_logged_cmd(
                "step_1b_apt_install",
                ["apt-get", "-qq", "install", "-y", "--no-install-recommends", *APT_VULKAN_PACKAGES],
                report.logs_dir,
                env=apt_env,
                timeout_sec=300,
            )
            # Ubuntu 22.04 uses libasound2; Ubuntu 24.04 uses libasound2t64 — try both non-fatally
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
                log("STEP_1", f"WARN: apt-get install exited {rc_apt}: {out_apt[-400:]}")
        else:
            apt_status = "already_present"

    vk_info = ensure_nvidia_vulkan_icd()
    assert_cleanroom_modules()

    info = {
        "status": "PASS",
        "started_utc": started,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "pip_packages": list(CLEANROOM_PIP_PACKAGES),
        "apt_status": apt_status,
        "vulkan_probe": vk_info,
        "cleanroom_invariant_verified": True,
        "log_file": str(pip_log),
    }
    report.record_step("step_1_cleanroom_deps", info)
    return info


# =============================================================================
# 5. BLENDER 4.2.3 LTS HELPER (SAFETY FALLBACK IF STEP 2 WAS SKIPPED/PARTIAL)
# =============================================================================
def ensure_blender_42_binary(blender_bin: Path) -> Path:
    if blender_bin.is_file():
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

    blender_dir.mkdir(parents=True, exist_ok=True)
    extract_tmp = Path("/tmp/blender42_runner_extract")
    if extract_tmp.exists():
        shutil.rmtree(extract_tmp, ignore_errors=True)
    extract_tmp.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive_path, "r:xz") as tf:
        tf.extractall(path=extract_tmp)
    top_dirs = [d for d in extract_tmp.iterdir() if d.is_dir()]
    src_dir = top_dirs[0] if top_dirs else extract_tmp
    if blender_dir.exists():
        shutil.rmtree(blender_dir, ignore_errors=True)
    shutil.move(str(src_dir), str(blender_dir))
    archive_path.unlink(missing_ok=True)
    shutil.rmtree(extract_tmp, ignore_errors=True)
    os.chmod(blender_bin, 0o755)
    return blender_bin


# =============================================================================
# 6. STEP 2 — STAGE 1-4 CLEAN-ROOM ASSET FOUNDRY
# =============================================================================
def step_2_asset_foundry(
    args: argparse.Namespace,
    repo_dir: Path,
    assets_dir: Path,
    report: Phase3ARunReport,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    started = utc_now_iso()
    assets_dir.mkdir(parents=True, exist_ok=True)

    token, tok_source = resolve_kaggle_sketchfab_token()
    sub_env: Dict[str, str] = {}
    if token:
        sub_env["SKETCHFAB_API_TOKEN"] = token
        log("STEP_2", f"SKETCHFAB_API_TOKEN injected securely from {tok_source} (value redacted).")
    else:
        log("STEP_2", "SKETCHFAB_API_TOKEN absent in env/Kaggle Secrets -> checking local Kaggle inputs & CC0/TripoSG stages.")

    # Auto-detect optional pre-staged Sketchfab models in /kaggle/input
    sf_local_dir: Optional[Path] = None
    kaggle_input = Path("/kaggle/input")
    if kaggle_input.is_dir():
        for cand in sorted(kaggle_input.iterdir()):
            if cand.is_dir() and any(k in cand.name.lower() for k in ("sketchfab", "mosin", "project54-v3")):
                sf_local_dir = cand
                break

    foundry_script = repo_dir / "v3-cloud-pipeline" / "v3_asset_foundry_t4x2.py"
    cmd: List[str] = [
        sys.executable,
        str(foundry_script),
        "--out-dir",
        str(assets_dir),
        "--cache-dir",
        str(args.cache_dir),
        "--repo-dir",
        str(repo_dir),
        "--update-repo-provenance",
    ]
    if sf_local_dir is not None:
        cmd.extend(["--sketchfab-local-dir", str(sf_local_dir)])

    rc, out_tail, _, log_path = run_logged_cmd(
        "step_2_asset_foundry", cmd, report.logs_dir, cwd=repo_dir, env=sub_env, timeout_sec=7200
    )

    manifest_p = assets_dir / "foundry_manifest_v3.json"
    prov_p = assets_dir / "ASSET_PROVENANCE.json"
    lic_p = assets_dir / "THIRD_PARTY_LICENSES.md"
    for key, p in (
        ("foundry_manifest_v3", manifest_p),
        ("asset_provenance_json", prov_p),
        ("third_party_licenses_md", lic_p),
    ):
        report.register_artifact(key, p)

    # Mirror provenance to working root for immediate Kaggle output inspection
    for src in (prov_p, lic_p):
        if src.is_file():
            shutil.copy2(src, args.work_dir / src.name)

    step_payload: Dict[str, Any] = {
        "status": "PASS" if rc == 0 else "FAIL",
        "started_utc": started,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "exit_code": rc,
        "sketchfab_token_source": tok_source,
        "sketchfab_local_dir": str(sf_local_dir) if sf_local_dir else None,
        "manifest_exists": manifest_p.is_file(),
        "stdout_tail": out_tail,
        "log_file": str(log_path),
    }
    if rc != 0:
        step_payload["error"] = f"v3_asset_foundry_t4x2.py exited with code {rc}"
    report.record_step("step_2_asset_foundry", step_payload)
    return step_payload


# =============================================================================
# 7. STEP 3 — MANTAFLOW 8x8 VOLUMETRIC VFX FLIPBOOKS
# =============================================================================
def step_3_mantaflow_vfx(
    args: argparse.Namespace,
    repo_dir: Path,
    assets_dir: Path,
    report: Phase3ARunReport,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    started = utc_now_iso()
    vfx_dir = assets_dir / "vfx"
    vfx_dir.mkdir(parents=True, exist_ok=True)

    blender_bin = ensure_blender_42_binary(args.blender_bin)
    vfx_script = repo_dir / "v3-cloud-pipeline" / "v3_mantaflow_vfx_baker.py"
    cmd = [
        str(blender_bin),
        "-b",
        "--factory-startup",
        "-P",
        str(vfx_script),
        "--",
        "--out",
        str(vfx_dir),
        "--samples",
        str(args.vfx_samples),
    ]
    rc, out_tail, _, log_path = run_logged_cmd(
        "step_3_mantaflow_vfx", cmd, report.logs_dir, cwd=repo_dir, timeout_sec=3600
    )

    vfx_manifest = vfx_dir / "vfx_flipbook_manifest.json"
    report.register_artifact("vfx_flipbook_manifest", vfx_manifest)
    vfx_pngs = sorted(vfx_dir.glob("fx_*_8x8*.png"))

    step_payload: Dict[str, Any] = {
        "status": "PASS" if rc == 0 else "FAIL",
        "started_utc": started,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "exit_code": rc,
        "samples": args.vfx_samples,
        "flipbook_png_count": len(vfx_pngs),
        "flipbook_files": [p.name for p in vfx_pngs],
        "stdout_tail": out_tail,
        "log_file": str(log_path),
    }
    if rc != 0:
        step_payload["error"] = f"v3_mantaflow_vfx_baker.py exited with code {rc}"
    report.record_step("step_3_mantaflow_vfx", step_payload)
    return step_payload


# =============================================================================
# 8. STEP 4 — SHOT 1 DIORAMA ASSEMBLY + CYCLES 256 SPP + 4K LIGHTMAP BAKE
# =============================================================================
def step_4_assemble_shot1(
    args: argparse.Namespace,
    repo_dir: Path,
    assets_dir: Path,
    shot1_out: Path,
    report: Phase3ARunReport,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    started = utc_now_iso()
    shot1_out.mkdir(parents=True, exist_ok=True)

    blender_bin = ensure_blender_42_binary(args.blender_bin)
    asm_script = repo_dir / "v3-cloud-pipeline" / "v3_assemble_shot1_diorama.py"

    mosin_glb = assets_dir / "heroes" / "1p_mosin_m44_rigged_v3.glb"
    partial_mode = args.allow_partial_heroes or (not mosin_glb.is_file() and not args.strict_heroes)
    if partial_mode and not args.allow_partial_heroes:
        log(
            "STEP_4",
            "WARN: 1p_mosin_m44_rigged_v3.glb absent (SKETCHFAB_API_TOKEN not configured). "
            "Passing --allow-partial-heroes so diorama, 4K lightmap & Vulkan captures complete "
            "(CHECK_11 will still transparently report missing Mosin M44).",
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

    rc, out_tail, _, log_path = run_logged_cmd(
        "step_4_diorama_cycles_lightmap",
        cmd,
        report.logs_dir,
        cwd=repo_dir,
        env={"CYCLES_OPTIX_USE_DENOISER": "1"},
        timeout_sec=5400,
    )

    # Mirror primary Cycles Asset-Gate stills to top-level /kaggle/working for instant UI preview
    key_outputs = {
        "shot1_cycles_1080p": shot1_out / "shot1_v3_cycles_1080p.png",
        "shot1_ads_closeup": shot1_out / "shot1_v3_ads_closeup.png",
        "shot1_static_glb": shot1_out / "hill_a1_shot1_static_v3.glb",
        "shot1_lightmap_4k_exr": shot1_out / "hill_a1_shot1_lightmap_4k.exr",
        "shot1_v3_telemetry": shot1_out / "shot1_v3_telemetry.json",
    }
    for k, p in key_outputs.items():
        report.register_artifact(k, p)
        if p.is_file() and p.suffix == ".png":
            shutil.copy2(p, args.work_dir / p.name)

    step_payload: Dict[str, Any] = {
        "status": "PASS" if rc == 0 else "FAIL",
        "started_utc": started,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "exit_code": rc,
        "samples": args.cycles_samples,
        "partial_heroes_flag": partial_mode,
        "static_glb_mb": file_mb(key_outputs["shot1_static_glb"]),
        "lightmap_exr_mb": file_mb(key_outputs["shot1_lightmap_4k_exr"]),
        "stdout_tail": out_tail,
        "log_file": str(log_path),
    }
    if partial_mode and rc == 0:
        step_payload["status"] = "WARN"
        step_payload["warning"] = "Assembled with --allow-partial-heroes (add SKETCHFAB_API_TOKEN for full 1P Mosin M44)."
    if rc != 0:
        step_payload["error"] = f"v3_assemble_shot1_diorama.py exited with code {rc}"
    report.record_step("step_4_diorama_cycles_lightmap", step_payload)
    return step_payload


# =============================================================================
# 9. STEP 5 — REAL-TIME GODOT 4.4.1 FORWARD+ VULKAN GATE 3A CAPTURE & QA
# =============================================================================
def ensure_godot_441_linux(godot_bin: Path) -> Path:
    if godot_bin.is_file():
        os.chmod(godot_bin, 0o755)
        return godot_bin
    godot_dir = godot_bin.parent
    godot_dir.mkdir(parents=True, exist_ok=True)
    zip_path = godot_dir / f"Godot_v{GODOT_VERSION}_linux.x86_64.zip"
    log("STEP_5A", f"Downloading Godot {GODOT_VERSION} Linux x86_64 -> {godot_dir}...")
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


def stage_shot1_runtime_assets(
    repo_dir: Path,
    assets_dir: Path,
    shot1_out: Path,
) -> Path:
    """
    Ensure /kaggle/working/v3_shot1_out contains HDRI + VFX flipbooks alongside
    hill_a1_shot1_static_v3.glb, lightmap, and prefabs without double-counting .glb sizes.
    """
    hdris_dst = shot1_out / "hdris"
    hdris_dst.mkdir(parents=True, exist_ok=True)
    for exr in sorted(list(assets_dir.rglob("*.exr")) + list(assets_dir.rglob("*.hdr"))):
        if "lightmap" in exr.name.lower():
            continue
        dst = hdris_dst / exr.name
        if not dst.is_file():
            shutil.copy2(exr, dst)

    vfx_src = assets_dir / "vfx"
    vfx_dst = shot1_out / "vfx"
    if vfx_src.is_dir():
        vfx_dst.mkdir(parents=True, exist_ok=True)
        for item in vfx_src.iterdir():
            if item.is_file():
                dst = vfx_dst / item.name
                if not dst.is_file():
                    shutil.copy2(item, dst)

    # Check whether MainGame.gd already searches for hill_a1_shot1_static_v3.glb directly.
    # If older MainGame.gd only knows hill_a1_bunker_v2.glb, stage a lightweight /tmp symlink
    # directory so we never duplicate bytes inside /kaggle/working/v3_shot1_out!
    main_gd = repo_dir / "godot-v2" / "scripts" / "MainGame.gd"
    main_txt = main_gd.read_text(encoding="utf-8", errors="replace") if main_gd.is_file() else ""
    static_v3 = shot1_out / "hill_a1_shot1_static_v3.glb"
    if static_v3.is_file() and "hill_a1_shot1_static_v3.glb" not in main_txt:
        stage_dir = Path("/tmp/p54_godot_stage")
        if stage_dir.exists():
            shutil.rmtree(stage_dir, ignore_errors=True)
        stage_dir.mkdir(parents=True, exist_ok=True)
        os.symlink(static_v3.resolve(), stage_dir / "hill_a1_bunker_v2.glb")
        for sub in ("hdris", "prefabs", "vfx"):
            s = shot1_out / sub
            if s.is_dir():
                os.symlink(s.resolve(), stage_dir / sub)
        lm = shot1_out / "hill_a1_shot1_lightmap_4k.exr"
        if lm.is_file():
            os.symlink(lm.resolve(), stage_dir / lm.name)
        log("STEP_5B", f"MainGame.gd uses legacy GLB naming -> staged clean symlink dir {stage_dir}")
        return stage_dir

    return shot1_out


async def _capture_pan_via_live_stream(
    repo_dir: Path,
    godot_bin: Path,
    godot_assets_dir: Path,
    pan_out_dir: Path,
    logs_dir: Path,
    port: int = 8059,
) -> Dict[str, Any]:
    """
    If Godot --mode capture did not already emit 5 slow-pan frames, capture 5 real GPU Vulkan
    slow-pan frames (shot1_v3_vulkan_pan_01..05.png) from launch_godot_cloud.py --mode stream
    by driving authentic yaw mouse deltas over /ws and fetching /snapshot.jpg.
    """
    from PIL import Image  # type: ignore
    import websockets  # type: ignore

    pan_out_dir.mkdir(parents=True, exist_ok=True)
    stream_log = logs_dir / "step_5b_pan_stream.log"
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
    log_fh = stream_log.open("w", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(cmd, cwd=str(repo_dir), stdout=log_fh, stderr=subprocess.STDOUT)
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
            raise RuntimeError(f"Stream pan server did not become ready on :{port} (exit={proc.poll()}).")

        async with websockets.connect(f"ws://127.0.0.1:{port}/ws", max_size=8 * 1024 * 1024) as ws:
            # Dismiss briefing & ensure Zero-HUD clean Bodycam view
            await ws.send(json.dumps({"type": "client_caps", "webcodecs_h264": False}))
            await ws.send(json.dumps({"type": "key", "code": "Enter", "down": True}))
            await asyncio.sleep(0.1)
            await ws.send(json.dumps({"type": "key", "code": "Enter", "down": False}))
            await asyncio.sleep(0.8)

            # Slow 5-step horizontal pan (-24 deg -> +24 deg across bunker doorway & dawn slope)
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
                log("STEP_5B", f"Captured live Vulkan slow-pan frame {idx}/5 -> {out_png.name}")

        # Refresh live telemetry after pan sequence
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


def step_5_godot_vulkan_qa_and_package(
    args: argparse.Namespace,
    repo_dir: Path,
    assets_dir: Path,
    shot1_out: Path,
    report: Phase3ARunReport,
) -> Dict[str, Any]:
    results: Dict[str, Any] = {}

    # -------------------------------------------------------------------------
    # Step 5A: Godot 4.4.1 Linux + Native C++20 Core + CC0 .opus Audio Bank
    # -------------------------------------------------------------------------
    t_5a = time.perf_counter()
    s_5a = utc_now_iso()
    godot_bin = ensure_godot_441_linux(args.godot_bin)
    gd_ver = subprocess.check_output([str(godot_bin), "--version"], text=True).strip()
    log("STEP_5A", f"Godot 4.4.1 Linux ready: {gd_ver} ({godot_bin})")

    rc_nat, tail_nat, _, log_nat = run_logged_cmd(
        "step_5a_build_native",
        [sys.executable, str(repo_dir / "cloud-server" / "native" / "build_native.py")],
        report.logs_dir,
        cwd=repo_dir,
        timeout_sec=300,
    )
    if rc_nat != 0:
        raise RuntimeError(f"build_native.py failed (exit={rc_nat}): {tail_nat[-600:]}")

    audio_out = repo_dir / "cloud-server" / "client" / "audio"
    rc_aud, tail_aud, _, log_aud = run_logged_cmd(
        "step_5a_build_audio",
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

    step_5a = {
        "status": "PASS",
        "started_utc": s_5a,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t_5a, 2),
        "godot_version": gd_ver,
        "godot_bin": str(godot_bin),
        "native_lib_exists": (repo_dir / "cloud-server" / "native" / "libproject54_core.so").is_file(),
        "audio_bank_index_exists": (audio_out / "bank_index.json").is_file(),
        "logs": [str(log_nat), str(log_aud)],
    }
    report.record_step("step_5a_godot_native_audio_setup", step_5a)
    results["step_5a"] = step_5a

    # -------------------------------------------------------------------------
    # Step 5B: Godot 4.4.1 Forward+ Vulkan --mode capture + 5-Frame Slow-Pan
    # -------------------------------------------------------------------------
    t_5b = time.perf_counter()
    s_5b = utc_now_iso()
    vulkan_cap_dir = args.work_dir / "v3_vulkan_capture"
    vulkan_cap_dir.mkdir(parents=True, exist_ok=True)
    godot_assets_dir = stage_shot1_runtime_assets(repo_dir, assets_dir, shot1_out)

    cap_cmd = [
        sys.executable,
        str(repo_dir / "cloud-server" / "v2" / "launch_godot_cloud.py"),
        "--mode",
        "capture",
        "--godot-bin",
        str(godot_bin),
        "--assets-dir",
        str(godot_assets_dir),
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
    rc_cap, tail_cap, _, log_cap = run_logged_cmd(
        "step_5b_vulkan_capture", cap_cmd, report.logs_dir, cwd=repo_dir, timeout_sec=360
    )

    # Locate primary real-time Vulkan 720p frame and standardize filename -> shot1_v3_vulkan_720p.png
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

    # Check if native capture already emitted 5-frame slow-pan; otherwise capture live via --mode stream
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
        log("STEP_5B", "Capturing 5-frame live Vulkan slow-pan strip via launch_godot_cloud.py --mode stream...")
        try:
            pan_res = asyncio.run(
                _capture_pan_via_live_stream(
                    repo_dir=repo_dir,
                    godot_bin=godot_bin,
                    godot_assets_dir=godot_assets_dir,
                    pan_out_dir=args.work_dir,
                    logs_dir=report.logs_dir,
                )
            )
            pan_frames = [Path(p) for p in pan_res["saved_paths"] if Path(p).is_file()]
            for pf in pan_frames:
                shutil.copy2(pf, shot1_out / pf.name)
            pan_meta = {"source": "live_stream_pan", "nvenc_active": pan_res["nvenc_active"]}
        except Exception as exc:
            log("STEP_5B", f"WARN: Live slow-pan capture failed (primary capture preserved): {exc}")
            pan_meta = {"source": "failed", "error": str(exc)}

    strip_png = stitch_pan_strip(pan_frames, args.work_dir / "shot1_v3_vulkan_pan_strip.png")
    if strip_png:
        report.register_artifact("shot1_v3_vulkan_pan_strip", strip_png)
    for pf in pan_frames:
        report.register_artifact(pf.stem, pf)

    # Assemble canonical realtime_vulkan_telemetry.json (CHECK_13 schema compliant)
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

    step_5b = {
        "status": "PASS" if (rc_cap == 0 and vulkan_png.is_file()) else "FAIL",
        "started_utc": s_5b,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t_5b, 2),
        "exit_code": rc_cap,
        "vulkan_png_captured": vulkan_png.is_file(),
        "pan_frame_count": len(pan_frames),
        "pan_meta": pan_meta,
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
    if step_5b["status"] != "PASS":
        step_5b["error"] = f"Godot Vulkan capture failed (rc={rc_cap}, png_exists={vulkan_png.is_file()})"
    report.record_step("step_5b_vulkan_capture_and_pan", step_5b)
    results["step_5b"] = step_5b

    # -------------------------------------------------------------------------
    # Step 5C: Generate BOTH 6-Crop 1:1 Contact Sheets (Cycles + Real-Time Vulkan)
    # -------------------------------------------------------------------------
    t_5c = time.perf_counter()
    s_5c = utc_now_iso()
    crop_script = repo_dir / "qa" / "realism-eval" / "generate_6crop_contact_sheet.py"
    concept_img = repo_dir / "art-pipeline" / "concept-references" / "concept_01_hill_a1_bunker_dawn.jpg"

    cycles_render = shot1_out / "shot1_v3_cycles_1080p.png"
    cycles_cs = args.work_dir / "shot1_v3_cycles_6crop_contact_sheet.png"
    cycles_mj = args.work_dir / "shot1_v3_cycles_6crop_metrics.json"
    vulkan_cs = args.work_dir / "shot1_v3_vulkan_6crop_contact_sheet.png"
    vulkan_mj = args.work_dir / "shot1_v3_vulkan_6crop_metrics.json"

    crop_runs: Dict[str, Any] = {}
    for tag, src_img, out_cs, out_mj in (
        ("cycles", cycles_render, cycles_cs, cycles_mj),
        ("vulkan", vulkan_png, vulkan_cs, vulkan_mj),
    ):
        if not src_img.is_file():
            crop_runs[tag] = {"status": "SKIPPED", "reason": f"missing render {src_img}"}
            continue
        rc_c, tail_c, _, log_c = run_logged_cmd(
            f"step_5c_6crop_{tag}",
            [
                sys.executable,
                str(crop_script),
                "--concept",
                str(concept_img),
                "--render",
                str(src_img),
                "--out",
                str(out_cs),
                "--metrics-out",
                str(out_mj),
                "--preset",
                "hill_a1_shot1",
            ],
            report.logs_dir,
            cwd=repo_dir,
            timeout_sec=120,
        )
        if out_cs.is_file():
            shutil.copy2(out_cs, shot1_out / out_cs.name)
            report.register_artifact(f"six_crop_sheet_{tag}", out_cs)
        if out_mj.is_file():
            shutil.copy2(out_mj, shot1_out / out_mj.name)
            report.register_artifact(f"six_crop_metrics_{tag}", out_mj)
            summary = json.loads(out_mj.read_text(encoding="utf-8")).get("summary", {})
        else:
            summary = {}
        crop_runs[tag] = {
            "status": "PASS" if rc_c == 0 and out_cs.is_file() else "FAIL",
            "exit_code": rc_c,
            "summary": summary,
            "log_file": str(log_c),
            "stdout_tail": tail_c[-1000:],
        }

    step_5c = {
        "status": "PASS" if (cycles_cs.is_file() or vulkan_cs.is_file()) else "FAIL",
        "started_utc": s_5c,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t_5c, 2),
        "runs": crop_runs,
    }
    report.record_step("step_5c_6crop_contact_sheets", step_5c)
    results["step_5c"] = step_5c

    # -------------------------------------------------------------------------
    # Step 5D: Package project54_v3_phase3a_assets.zip (<= 180 MB) BEFORE QA
    #          so realtime_vulkan_telemetry.json reflects exact packaged pck_mb!
    # -------------------------------------------------------------------------
    t_5d = time.perf_counter()
    s_5d = utc_now_iso()
    zip_path = args.work_dir / "project54_v3_phase3a_assets.zip"
    pkg_info = package_phase3a_zip(
        assets_dir=assets_dir,
        shot1_out=shot1_out,
        realtime_tel_path=realtime_tel_path,
        zip_path=zip_path,
        max_mb=args.max_zip_mb,
    )
    report.register_artifact("project54_v3_phase3a_assets_zip", zip_path)

    # Update pck_mb in realtime_vulkan_telemetry.json with exact packaged archive size
    if realtime_tel_path.is_file() and pkg_info.get("zip_mb", 0.0) > 0:
        vk_tel = json.loads(realtime_tel_path.read_text(encoding="utf-8"))
        vk_tel["pck_mb"] = pkg_info["zip_mb"]
        realtime_tel_path.write_text(json.dumps(vk_tel, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        shutil.copy2(realtime_tel_path, shot1_out / "realtime_vulkan_telemetry.json")

    step_5d = {
        "status": "PASS" if pkg_info["within_budget"] else "WARN",
        "started_utc": s_5d,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t_5d, 2),
        **pkg_info,
    }
    if not pkg_info["within_budget"]:
        step_5d["warning"] = f"Packaged zip {pkg_info['zip_mb']} MB > {args.max_zip_mb} MB ceiling."
    report.record_step("step_5d_package_assets_zip", step_5d)
    results["step_5d"] = step_5d

    # -------------------------------------------------------------------------
    # Step 5E: Execute Master 15-Gate V3 Automated QA (--phase 3a_gate)
    # -------------------------------------------------------------------------
    t_5e = time.perf_counter()
    s_5e = utc_now_iso()
    # Ensure repo provenance reflects Step 2 outputs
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
    if vulkan_cs.is_file() and vulkan_mj.is_file():
        qa_cmd.extend(["--contact-sheet", str(vulkan_cs), "--crop-metrics", str(vulkan_mj)])
    elif cycles_cs.is_file() and cycles_mj.is_file():
        qa_cmd.extend(["--contact-sheet", str(cycles_cs), "--crop-metrics", str(cycles_mj)])

    rc_qa, tail_qa, _, log_qa = run_logged_cmd(
        "step_5e_v3_qa_gates", qa_cmd, report.logs_dir, cwd=repo_dir, timeout_sec=300
    )
    report.register_artifact("v3_phase3a_qa_report", qa_json_out)

    qa_verdict = "UNKNOWN"
    qa_counts: Dict[str, Any] = {}
    if qa_json_out.is_file():
        qa_data = json.loads(qa_json_out.read_text(encoding="utf-8"))
        qa_verdict = str(qa_data.get("verdict", "UNKNOWN"))
        qa_counts = qa_data.get("counts", {})

    step_5e = {
        "status": "PASS" if rc_qa == 0 else "WARN",
        "started_utc": s_5e,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t_5e, 2),
        "exit_code": rc_qa,
        "qa_verdict": qa_verdict,
        "qa_counts": qa_counts,
        "stdout_tail": tail_qa,
        "log_file": str(log_qa),
    }
    if rc_qa != 0:
        step_5e["warning"] = f"QA 3a_gate returned {qa_verdict} (counts={qa_counts}); artifacts preserved for review."
    report.record_step("step_5e_v3_qa_gates", step_5e)
    results["step_5e"] = step_5e

    return results


def package_phase3a_zip(
    assets_dir: Path,
    shot1_out: Path,
    realtime_tel_path: Path,
    zip_path: Path,
    max_mb: float,
) -> Dict[str, Any]:
    """
    Package runtime-ready Phase 3A assets into project54_v3_phase3a_assets.zip strictly
    enforcing the <= 180 MB budget ceiling by ordering essential runtime assets first.
    """
    candidates: List[Tuple[str, Path, bool]] = []  # (arcname, src_path, required)

    # Priority 1: Core runtime static diorama + dynamic rigged prefabs + provenance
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

    # Priority 3: 4K UV2 Cycles Lightmap EXR + Dawn EXR HDRI
    lm_exr = shot1_out / "hill_a1_shot1_lightmap_4k.exr"
    if lm_exr.is_file():
        candidates.append(("hill_a1_shot1_lightmap_4k.exr", lm_exr, False))

    hdris_dir = shot1_out / "hdris"
    if hdris_dir.is_dir():
        for exr in sorted(list(hdris_dir.glob("*.exr")) + list(hdris_dir.glob("*.hdr"))):
            candidates.append((f"hdris/{exr.name}", exr, False))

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


def purge_tmp_caches(args: argparse.Namespace, report: Phase3ARunReport) -> None:
    """Purge all temporary /tmp build/download caches so Kaggle container & output stay clean."""
    targets = [
        args.cache_dir,
        Path("/tmp/p54_mantaflow_cache"),
        Path("/tmp/TripoSG"),
        Path("/tmp/p54_godot_stage"),
        Path("/tmp/p54_vk_layer"),
        args.blender_bin.parent,
        args.godot_bin.parent,
        args.repo_dir,
        Path("/dev/shm/p54_frame.raw"),
        Path("/dev/shm/p54_pan_frame.raw"),
    ]
    removed: List[str] = []
    for t in targets:
        if not t.exists():
            continue
        # Safety guard: only purge paths under /tmp or /dev/shm!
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

    # Also prune raw downloaded PBR zip caches inside /kaggle/working/v3_assets if present
    work_scratch = [
        args.work_dir / "v3_shot1_out" / "_generated_textures",
        args.work_dir / "v3_assets" / "_tmp",
    ]
    for ws in work_scratch:
        if ws.is_dir():
            shutil.rmtree(ws, ignore_errors=True)
            removed.append(str(ws))

    report.record_step("step_5f_cleanup_tmp_caches", {
        "status": "PASS",
        "ended_utc": utc_now_iso(),
        "removed_paths": removed,
        "disk_after_cleanup": disk_summary([Path("/"), Path("/tmp"), args.work_dir]),
    })
    log("CLEANUP", f"Purged {len(removed)} temporary /tmp & scratch cache path(s).")


# =============================================================================
# 10. LOCAL --dry-run CONTRACT & SYNTAX VALIDATOR (0% GPU · 0 DOWNLOADS)
# =============================================================================
def run_dry_run(args: argparse.Namespace) -> int:
    t0 = time.perf_counter()
    assert_cleanroom_modules()

    # Locate local repository root relative to this script
    repo_root = args.repo_dir
    if not (repo_root / "v3-cloud-pipeline").is_dir():
        repo_root = Path(__file__).resolve().parents[2]

    work_dir = args.work_dir
    if work_dir.as_posix() == "/kaggle/working" and platform.system().lower() != "linux":
        work_dir = Path(tempfile.mkdtemp(prefix="p54_phase3a_dryrun_"))
    report = Phase3ARunReport(work_dir=work_dir, dry_run=True)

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

    # Run lightweight --dry-run checks on our V3 Foundry, VFX Baker, and Shot 1 Assembler
    sub_dryruns: Dict[str, Any] = {}
    for sid, rel_script in (
        ("foundry_dryrun", "v3-cloud-pipeline/v3_asset_foundry_t4x2.py"),
        ("vfx_dryrun", "v3-cloud-pipeline/v3_mantaflow_vfx_baker.py"),
        ("diorama_dryrun", "v3-cloud-pipeline/v3_assemble_shot1_diorama.py"),
    ):
        sp = repo_root / rel_script
        if not sp.is_file():
            continue
        r = subprocess.run(
            [sys.executable, str(sp), "--dry-run"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        sub_dryruns[sid] = {
            "exit_code": r.returncode,
            "ok": r.returncode == 0,
            "tail": (r.stdout or r.stderr or "")[-300:].strip(),
        }

    # Verify kernel-metadata.json next to this runner script
    meta_path = Path(__file__).resolve().parent / "kernel-metadata.json"
    meta_ok = False
    meta_slug = ""
    if meta_path.is_file():
        md = json.loads(meta_path.read_text(encoding="utf-8"))
        meta_slug = str(md.get("id", ""))
        meta_ok = (
            meta_slug == "nhannt910/project54-v3-phase3a-gate"
            and md.get("enable_gpu") is True
            and md.get("enable_internet") is True
            and md.get("language") == "python"
            and md.get("kernel_type") == "script"
            and md.get("is_private") is True
        )

    all_ok = (
        not missing_files
        and not compile_errors
        and meta_ok
        and all(v["ok"] for v in sub_dryruns.values())
    )

    plan = {
        "mode": "dry_run",
        "budget_usd": 0.0,
        "commercial_cleanroom_asserted": True,
        "repo_root": str(repo_root),
        "kernel_metadata_valid": meta_ok,
        "kernel_slug": meta_slug,
        "required_scripts_missing": missing_files,
        "scripts_py_compiled": len(compiled_ok),
        "compile_errors": compile_errors,
        "downstream_dryruns": sub_dryruns,
        "execution_steps": [
            "step_0: Hard nvidia-smi GPU check (exit 2 if absent) + git clone NGrey9/mythforge-interactive -> /tmp/p54_repo",
            "step_1: Clean-room pip + Xvfb/Vulkan runtime libs + nvidia_icd.json + assert nvdiffrast absent",
            "step_2: v3_asset_foundry_t4x2.py --out-dir /kaggle/working/v3_assets --cache-dir /tmp/p54_v3_cache (+ Kaggle Secret SKETCHFAB_API_TOKEN)",
            f"step_3: /tmp/blender42/blender -b --factory-startup -P v3_mantaflow_vfx_baker.py -- --out /kaggle/working/v3_assets/vfx --samples {args.vfx_samples}",
            f"step_4: /tmp/blender42/blender -b --factory-startup -P v3_assemble_shot1_diorama.py -- --assets-dir /kaggle/working/v3_assets --out-dir /kaggle/working/v3_shot1_out --samples {args.cycles_samples}",
            "step_5: Godot 4.4.1 Linux + build_native.py + fetch_cc0_audio_bank.py + launch_godot_cloud.py --mode capture + 5-frame pan + 6-Crop Cycles/Vulkan sheets + run_v3_qa_gates.py --phase 3a_gate + <=180 MB ZIP + /tmp purge",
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
# 11. CLI & MAIN ORCHESTRATOR
# =============================================================================
def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Project: 54 — V3 Phase 3A End-to-End Kaggle T4 x2 Gate Runner ($0.00)"
    )
    parser.add_argument("--dry-run", action="store_true", help="Local syntax, metadata & contract check (0% GPU)")
    parser.add_argument("--repo-url", default=REPO_URL_DEFAULT)
    parser.add_argument("--repo-branch", default="")
    parser.add_argument("--repo-dir", type=Path, default=Path("/tmp/p54_repo"))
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
    parser.add_argument("--strict-heroes", action="store_true", help="Fail Step 4 immediately if any Hero is absent")
    parser.add_argument("--keep-tmp", action="store_true", help="Keep /tmp caches after run (debug only)")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    assert_cleanroom_modules()
    args = parse_args(argv)

    if args.dry_run:
        return run_dry_run(args)

    work_dir = args.work_dir
    assets_dir = work_dir / "v3_assets"
    shot1_out = work_dir / "v3_shot1_out"
    report = Phase3ARunReport(work_dir=work_dir, dry_run=False)

    had_fatal_error = False
    repo_dir = args.repo_dir

    try:
        # Step 0: Hard NVIDIA GPU verification (exits 2 immediately if missing) + Git clone
        _, repo_dir = step_0_verify_gpu_and_clone(args, report)

        # Step 1: Clean-Room Dependencies & NVIDIA Vulkan ICD
        step_1_install_cleanroom_deps(report)

        # Step 2: Stage 1-4 Asset Foundry
        try:
            s2 = step_2_asset_foundry(args, repo_dir, assets_dir, report)
            if s2["status"] == "FAIL":
                had_fatal_error = True
        except Exception as exc:
            had_fatal_error = True
            log("STEP_2", f"ERROR: {exc}")
            report.record_step("step_2_asset_foundry", {"status": "FAIL", "ended_utc": utc_now_iso(), "error": str(exc)})

        # Step 3: Mantaflow 8x8 Volumetric VFX Flipbooks
        try:
            s3 = step_3_mantaflow_vfx(args, repo_dir, assets_dir, report)
            if s3["status"] == "FAIL":
                log("STEP_3", "WARN: Mantaflow VFX baker reported failure; continuing to diorama assembly.")
        except Exception as exc:
            log("STEP_3", f"ERROR: {exc}")
            report.record_step("step_3_mantaflow_vfx", {"status": "FAIL", "ended_utc": utc_now_iso(), "error": str(exc)})

        # Step 4: Shot 1 Diorama Assembly + Cycles 256 spp + 4K Lightmap Bake
        try:
            s4 = step_4_assemble_shot1(args, repo_dir, assets_dir, shot1_out, report)
            if s4["status"] == "FAIL":
                had_fatal_error = True
        except Exception as exc:
            had_fatal_error = True
            log("STEP_4", f"ERROR: {exc}")
            report.record_step(
                "step_4_diorama_cycles_lightmap", {"status": "FAIL", "ended_utc": utc_now_iso(), "error": str(exc)}
            )

        # Step 5: Real-Time Godot 4.4.1 Forward+ Vulkan Capture, 6-Crop Sheets, QA & Packaging
        try:
            step_5_godot_vulkan_qa_and_package(args, repo_dir, assets_dir, shot1_out, report)
        except Exception as exc:
            had_fatal_error = True
            log("STEP_5", f"ERROR: {exc}")
            report.record_step("step_5_vulkan_gate", {"status": "FAIL", "ended_utc": utc_now_iso(), "error": str(exc)})

    except SystemExit:
        raise
    except Exception as exc:
        had_fatal_error = True
        log("FATAL", f"Unhandled pipeline exception: {exc}")
        report.record_step("unhandled_exception", {"status": "FAIL", "ended_utc": utc_now_iso(), "error": str(exc)})
    finally:
        if not args.keep_tmp:
            try:
                purge_tmp_caches(args, report)
            except Exception as exc:
                log("CLEANUP", f"WARN: /tmp purge encountered error: {exc}")
        assert_cleanroom_modules()
        final_status = "COMPLETED_WITH_ERRORS" if had_fatal_error else "COMPLETED_CLEAN"
        report.finalize(final_status)
        log("DONE", f"Phase 3A Runner finished ({final_status}) -> {report.report_path}")

    return 1 if had_fatal_error else 0


if __name__ == "__main__":
    sys.exit(main())
