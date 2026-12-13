#!/usr/bin/env python3
"""
Project: 54 — V3 Resumable Kernel 1: Clean-Room Asset Foundry (Kaggle NVIDIA GPU T4 x2)
========================================================================================
Owner: project54-cloud-producer (MythForge Interactive)
Budget: $0.00 Out-of-Pocket (Zero Card Risk · 0% Local Laptop GPU Strain)
Target: Kaggle Cloud Linux NVIDIA GPU (T4 x2, 30 hrs/week free, Internet On)
Kernel Slug: nhannt910/project54-v3-asset-foundry

Purpose:
  Produces and caches the complete Phase 3A Hill A1 1954 Hero Asset Bank so Kernel 2
  (nhannt910/project54-v3-shot1-gate) can mount `/kaggle/input/project54-v3-asset-foundry/v3_assets`
  and run rapid 3-5 minute Cycles + Real-Time Godot 4.4.1 Forward+ Vulkan look-dev loops!

Execution Graph:
  Step 0 : Hard NVIDIA GPU verification (`nvidia-smi`; exit 2 if absent) + fresh clone of
           NGrey9/mythforge-interactive -> /tmp/p54_repo.
  Step 1 : Install clean-room Python packages (trimesh, einops, huggingface_hub, diffusers,
           transformers, accelerate, opencv-python-headless, pillow, scipy) and enforce
           `"nvdiffrast" not in sys.modules`.
  Step 2 : Run `v3-cloud-pipeline/v3_asset_foundry_t4x2.py` (Zero-Auth Objaverse CC0/CC-BY 4.0
           museum GLBs + ambientCG 4K CC0 + Poly Haven 4K CC0 + TripoSG MIT bespoke props +
           MPFB2 CC0 Character Rig Factory).
  Step 3 : Run `/tmp/blender42/blender -b --factory-startup -P v3-cloud-pipeline/v3_mantaflow_vfx_baker.py`
           (--out /kaggle/working/v3_assets/vfx --samples 24).
  Step 4 : Compact `/kaggle/working/v3_assets/` strictly <= 2.5 GB, mirror hero close-up
           turntable PNGs (`3p_pavn_1954_v3_turntable.png`, `1p_hands_arms_v3_turntable.png`),
           `foundry_manifest_v3.json`, `ASSET_PROVENANCE.json`, and `THIRD_PARTY_LICENSES.md`
           directly to `/kaggle/working/` root for immediate inspection.
  Step 5 : Purge all `/tmp` caches so Kaggle container output remains spotless.

Usage:
  Local verification (0% GPU, 0 downloads):
      python v3-cloud-pipeline/kaggle-foundry-runner/run_v3_foundry_kaggle.py --dry-run

  Kaggle Cloud GPU T4 x2 (script kernel):
      python run_v3_foundry_kaggle.py
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import importlib.util
import json
import os
import platform
import py_compile
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

# Commercial Clean-Room Runtime Invariant
assert "nvdiffrast" not in sys.modules, "Commercial clean-room violation: restricted rasterizer loaded!"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# =============================================================================
# 1. CONSTANTS & APPROVED $0.00 CLEAN-ROOM TOOLING
# =============================================================================
KERNEL_SLUG_EXPECTED = "nhannt910/project-54-v3-asset-foundry"
REPO_URL_DEFAULT = "https://github.com/NGrey9/mythforge-interactive.git"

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
)

REQUIRED_REPO_SCRIPTS: Tuple[str, ...] = (
    "v3-cloud-pipeline/v3_asset_foundry_t4x2.py",
    "v3-cloud-pipeline/v3_mpfb2_character_rig_factory.py",
    "v3-cloud-pipeline/v3_mantaflow_vfx_baker.py",
)

MAX_V3_ASSETS_GB = 2.5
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


def dir_bytes(root: Path) -> int:
    if not root.exists():
        return 0
    total = 0
    for dirpath, _, filenames in os.walk(root):
        for fn in filenames:
            fp = Path(dirpath) / fn
            try:
                if not fp.is_symlink():
                    total += fp.stat().st_size
            except OSError:
                pass
    return total


def dir_gb(root: Path) -> float:
    return round(dir_bytes(root) / (1024.0**3), 3)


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
    """Optional token read from env or Kaggle Secrets (never required for Objaverse/CC0 pipeline)."""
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
# 2. INCREMENTAL FOUNDRY RUN REPORT
# =============================================================================
class FoundryRunReport:
    """Atomic incremental JSON report written to /kaggle/working/foundry_run_report.json."""

    def __init__(self, work_dir: Path, dry_run: bool) -> None:
        self.work_dir = work_dir
        self.logs_dir = work_dir / "logs"
        self.report_path = work_dir / "foundry_run_report.json"
        self.data: Dict[str, Any] = {
            "schema_version": "3.1.0",
            "project": "Project: 54",
            "studio": "MythForge Interactive",
            "kernel_role": "v3_asset_foundry",
            "kernel_slug": KERNEL_SLUG_EXPECTED,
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
) -> Tuple[int, str, Path]:
    """Stream subprocess output simultaneously to console and per-step log file."""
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
# 3. STEP 0 — HARD NVIDIA GPU CHECK & FRESH GIT CLONE
# =============================================================================
def step_0_verify_gpu_and_clone(
    args: argparse.Namespace,
    report: FoundryRunReport,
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
        err = f"HARD GPU ABORT (exit 2): nvidia-smi exited {smi.returncode} with 0 NVIDIA GPUs."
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

    rc, out_tail, log_path = run_logged_cmd("step_0_git_clone", clone_cmd, report.logs_dir, timeout_sec=180)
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
# 4. STEP 1 — CLEAN-ROOM PYTHON DEPENDENCIES
# =============================================================================
def step_1_install_cleanroom_deps(args: argparse.Namespace, report: FoundryRunReport) -> Dict[str, Any]:
    t0 = time.perf_counter()
    started = utc_now_iso()
    assert_cleanroom_modules()

    # Route HF/Torch download caches cleanly into /tmp so root/working partitions stay spotless
    hf_cache = args.cache_dir / "hf_home"
    torch_cache = args.cache_dir / "torch_home"
    hf_cache.mkdir(parents=True, exist_ok=True)
    torch_cache.mkdir(parents=True, exist_ok=True)
    os.environ["HF_HOME"] = str(hf_cache)
    os.environ["HUGGINGFACE_HUB_CACHE"] = str(hf_cache / "hub")
    os.environ["TORCH_HOME"] = str(torch_cache)

    pip_cmd = [sys.executable, "-m", "pip", "install", "--no-cache-dir", "-q", *CLEANROOM_PIP_PACKAGES]
    rc_pip, out_pip, pip_log = run_logged_cmd("step_1_pip_deps", pip_cmd, report.logs_dir, timeout_sec=600)
    if rc_pip != 0:
        raise RuntimeError(f"pip install failed (exit={rc_pip}): {out_pip[-800:]}")

    assert_cleanroom_modules()

    info = {
        "status": "PASS",
        "started_utc": started,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "pip_packages": list(CLEANROOM_PIP_PACKAGES),
        "hf_home": str(hf_cache),
        "cleanroom_invariant_verified": True,
        "log_file": str(pip_log),
    }
    report.record_step("step_1_cleanroom_deps", info)
    return info


# =============================================================================
# 5. PORTABLE BLENDER 4.2.3 LTS HELPER
# =============================================================================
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

    extract_tmp = Path("/tmp/blender42_foundry_extract")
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


# =============================================================================
# 6. STEP 2 — V3 CLEAN-ROOM ASSET FOUNDRY (OBJAVERSE + CC0 + TRIPOSG + MPFB2)
# =============================================================================
def step_2_asset_foundry(
    args: argparse.Namespace,
    repo_dir: Path,
    assets_dir: Path,
    report: FoundryRunReport,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    started = utc_now_iso()
    assets_dir.mkdir(parents=True, exist_ok=True)
    args.cache_dir.mkdir(parents=True, exist_ok=True)

    token, tok_source = resolve_optional_sketchfab_token()
    sub_env: Dict[str, str] = {
        "HF_HOME": str(args.cache_dir / "hf_home"),
        "HUGGINGFACE_HUB_CACHE": str(args.cache_dir / "hf_home" / "hub"),
        "TORCH_HOME": str(args.cache_dir / "torch_home"),
    }
    if token:
        sub_env["SKETCHFAB_API_TOKEN"] = token
        log("STEP_2", f"Optional SKETCHFAB_API_TOKEN loaded from {tok_source} (redacted).")
    else:
        log("STEP_2", "Zero-Auth mode active: using allenai/objaverse CC0/CC-BY 4.0 + ambientCG + Poly Haven + TripoSG MIT + MPFB2 CC0.")

    # Auto-detect optional pre-staged models in /kaggle/input without requiring them
    sf_local_dir: Optional[Path] = None
    kaggle_input = Path("/kaggle/input")
    if kaggle_input.is_dir():
        for cand in sorted(kaggle_input.iterdir()):
            if cand.is_dir() and any(k in cand.name.lower() for k in ("sketchfab", "mosin", "objaverse")):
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

    rc, out_tail, log_path = run_logged_cmd(
        "step_2_asset_foundry", cmd, report.logs_dir, cwd=repo_dir, env=sub_env, timeout_sec=7200
    )

    manifest_p = assets_dir / "foundry_manifest_v3.json"
    prov_p = assets_dir / "ASSET_PROVENANCE.json"
    lic_p = assets_dir / "THIRD_PARTY_LICENSES.md"

    hero_glbs = sorted((assets_dir / "heroes").glob("*.glb")) if (assets_dir / "heroes").is_dir() else []
    payload: Dict[str, Any] = {
        "status": "PASS" if rc == 0 else "FAIL",
        "started_utc": started,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "exit_code": rc,
        "token_mode": tok_source,
        "local_input_dir": str(sf_local_dir) if sf_local_dir else None,
        "manifest_exists": manifest_p.is_file(),
        "provenance_exists": prov_p.is_file(),
        "licenses_exists": lic_p.is_file(),
        "hero_glb_count": len(hero_glbs),
        "hero_glb_files": [{"name": p.name, "size_mb": file_mb(p)} for p in hero_glbs],
        "stdout_tail": out_tail,
        "log_file": str(log_path),
    }
    if rc != 0:
        payload["error"] = f"v3_asset_foundry_t4x2.py exited with code {rc}"
    report.record_step("step_2_asset_foundry", payload)
    return payload


# =============================================================================
# 7. STEP 3 — MANTAFLOW 8x8 VOLUMETRIC VFX FLIPBOOKS
# =============================================================================
def step_3_mantaflow_vfx(
    args: argparse.Namespace,
    repo_dir: Path,
    assets_dir: Path,
    report: FoundryRunReport,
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
    rc, out_tail, log_path = run_logged_cmd(
        "step_3_mantaflow_vfx", cmd, report.logs_dir, cwd=repo_dir, timeout_sec=3600
    )

    vfx_manifest = vfx_dir / "vfx_flipbook_manifest.json"
    vfx_pngs = sorted(vfx_dir.glob("fx_*_8x8*.png"))

    payload: Dict[str, Any] = {
        "status": "PASS" if rc == 0 else "FAIL",
        "started_utc": started,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "exit_code": rc,
        "samples": args.vfx_samples,
        "vfx_manifest_exists": vfx_manifest.is_file(),
        "flipbook_png_count": len(vfx_pngs),
        "flipbook_files": [p.name for p in vfx_pngs],
        "stdout_tail": out_tail,
        "log_file": str(log_path),
    }
    if rc != 0:
        payload["error"] = f"v3_mantaflow_vfx_baker.py exited with code {rc}"
    report.record_step("step_3_mantaflow_vfx", payload)
    return payload


# =============================================================================
# 8. STEP 4 — COMPACT /kaggle/working/v3_assets (<= 2.5 GB) & ROOT INSPECTION
# =============================================================================
def _collect_manifest_referenced_paths(manifest_path: Path) -> Set[Path]:
    """Collect all file paths referenced in foundry_manifest_v3.json so compaction never drops live assets."""
    refs: Set[Path] = set()
    if not manifest_path.is_file():
        return refs
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception:
        return refs

    def _walk(obj: Any) -> None:
        if isinstance(obj, dict):
            for v in obj.values():
                _walk(v)
        elif isinstance(obj, list):
            for v in obj:
                _walk(v)
        elif isinstance(obj, str) and ("/" in obj or "\\" in obj):
            p = Path(obj)
            if p.is_file():
                refs.add(p.resolve())

    _walk(data)
    return refs


def step_4_compact_and_stage_root_outputs(
    args: argparse.Namespace,
    assets_dir: Path,
    report: FoundryRunReport,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    started = utc_now_iso()
    work_dir = args.work_dir

    # 4A. Mirror hero close-up turntables & key ledgers right to /kaggle/working/ root FIRST
    #     (before any scratch pruning, while guaranteeing both root & v3_assets stay intact)
    mirrored: List[Dict[str, Any]] = []
    mirrored_names: Set[str] = set()

    priority_root_files: List[Tuple[str, List[Path]]] = [
        ("3p_pavn_1954_v3_turntable.png", [assets_dir / "heroes" / "3p_pavn_1954_v3_turntable.png", assets_dir / "3p_pavn_1954_v3_turntable.png"]),
        ("1p_hands_arms_v3_turntable.png", [assets_dir / "heroes" / "1p_hands_arms_v3_turntable.png", assets_dir / "1p_hands_arms_v3_turntable.png"]),
        ("foundry_manifest_v3.json", [assets_dir / "foundry_manifest_v3.json"]),
        ("ASSET_PROVENANCE.json", [assets_dir / "ASSET_PROVENANCE.json"]),
        ("THIRD_PARTY_LICENSES.md", [assets_dir / "THIRD_PARTY_LICENSES.md"]),
        ("vfx_flipbook_manifest.json", [assets_dir / "vfx" / "vfx_flipbook_manifest.json"]),
    ]

    for target_name, cands in priority_root_files:
        src = next((c for c in cands if c.is_file()), None)
        if src is None and target_name.endswith(".png"):
            hits = sorted(assets_dir.rglob(target_name))
            src = hits[0] if hits else None
        if src is not None:
            dst = work_dir / target_name
            if src.resolve() != dst.resolve():
                shutil.copy2(src, dst)
            mirrored.append({"name": target_name, "source": str(src), "size_mb": file_mb(dst)})
            mirrored_names.add(target_name)
            report.register_artifact(Path(target_name).stem, dst)
            log("STEP_4", f"Mirrored root inspection artifact -> {dst.name} ({file_mb(dst):.2f} MB)")

    # Mirror any extra *_turntable*.png hero previews discovered under v3_assets
    for extra_png in sorted(assets_dir.rglob("*turntable*.png")):
        if extra_png.name in mirrored_names:
            continue
        dst = work_dir / extra_png.name
        shutil.copy2(extra_png, dst)
        mirrored.append({"name": extra_png.name, "source": str(extra_png), "size_mb": file_mb(dst)})
        mirrored_names.add(extra_png.name)
        report.register_artifact(extra_png.stem, dst)

    # 4B. Clean purely temporary/intermediate scratch inside /kaggle/working/v3_assets/
    size_before_gb = dir_gb(assets_dir)
    pruned_items: List[str] = []

    scratch_dirs = [
        assets_dir / "_tmp",
        assets_dir / "heroes" / "_baked_textures",
        assets_dir / "vfx" / "_tmp",
    ]
    for sd in scratch_dirs:
        if sd.is_dir():
            mb = round(dir_bytes(sd) / (1024.0 * 1024.0), 2)
            shutil.rmtree(sd, ignore_errors=True)
            pruned_items.append(f"{sd.relative_to(assets_dir).as_posix()} ({mb} MB)")

    for pyc in sorted(assets_dir.rglob("__pycache__")):
        if pyc.is_dir():
            shutil.rmtree(pyc, ignore_errors=True)
            pruned_items.append(pyc.relative_to(assets_dir).as_posix())

    for pat in ("*.zip", "*.tar.xz", "*.part", "*.tmp", "*.blend1"):
        for fp in sorted(assets_dir.rglob(pat)):
            if fp.is_file():
                pruned_items.append(f"{fp.relative_to(assets_dir).as_posix()} ({file_mb(fp)} MB)")
                fp.unlink(missing_ok=True)

    # 4C. If still over 2.5 GB ceiling, safely prune non-runtime source files (.blend / *_raw.glb)
    #     while NEVER removing any file referenced by foundry_manifest_v3.json!
    size_mid_gb = dir_gb(assets_dir)
    if size_mid_gb > args.max_assets_gb:
        protected = _collect_manifest_referenced_paths(assets_dir / "foundry_manifest_v3.json")
        # Pass 1: unreferenced .blend files inside polyhaven/models/
        for blend_f in sorted((assets_dir / "polyhaven").rglob("*.blend")) if (assets_dir / "polyhaven").is_dir() else []:
            if blend_f.resolve() not in protected:
                pruned_items.append(f"{blend_f.relative_to(assets_dir).as_posix()} ({file_mb(blend_f)} MB)")
                blend_f.unlink(missing_ok=True)
        # Pass 2: unreferenced intermediate *_raw.glb in heroes/
        if dir_gb(assets_dir) > args.max_assets_gb:
            for raw_glb in sorted(assets_dir.rglob("*_raw.glb")):
                if raw_glb.resolve() not in protected:
                    pruned_items.append(f"{raw_glb.relative_to(assets_dir).as_posix()} ({file_mb(raw_glb)} MB)")
                    raw_glb.unlink(missing_ok=True)
        # Pass 3: duplicate turntable PNGs inside v3_assets/heroes (already mirrored at /kaggle/working/ root)
        if dir_gb(assets_dir) > args.max_assets_gb:
            for png in sorted(assets_dir.rglob("*turntable*.png")):
                if (work_dir / png.name).is_file() and png.resolve() not in protected:
                    pruned_items.append(f"{png.relative_to(assets_dir).as_posix()} ({file_mb(png)} MB)")
                    png.unlink(missing_ok=True)

    size_after_gb = dir_gb(assets_dir)
    within_budget = size_after_gb <= args.max_assets_gb

    subdir_breakdown: Dict[str, float] = {}
    if assets_dir.is_dir():
        for child in sorted(assets_dir.iterdir()):
            if child.is_dir():
                subdir_breakdown[child.name] = round(dir_bytes(child) / (1024.0 * 1024.0), 2)

    log(
        "STEP_4",
        f"v3_assets size: {size_before_gb:.3f} GB -> {size_after_gb:.3f} GB "
        f"(cap {args.max_assets_gb:.2f} GB, within_budget={within_budget}) | breakdown_mb={subdir_breakdown}",
    )

    payload: Dict[str, Any] = {
        "status": "PASS" if within_budget else "WARN",
        "started_utc": started,
        "ended_utc": utc_now_iso(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "size_before_gb": size_before_gb,
        "size_after_gb": size_after_gb,
        "max_assets_gb": args.max_assets_gb,
        "within_budget": within_budget,
        "subdir_breakdown_mb": subdir_breakdown,
        "pruned_count": len(pruned_items),
        "pruned_items": pruned_items[:40],
        "root_mirrored_files": mirrored,
    }
    if not within_budget:
        payload["warning"] = f"v3_assets size {size_after_gb:.3f} GB exceeds {args.max_assets_gb:.2f} GB target."
    report.record_step("step_4_compact_and_stage_root", payload)
    return payload


# =============================================================================
# 9. STEP 5 — PURGE /tmp CACHES
# =============================================================================
def purge_tmp_caches(args: argparse.Namespace, report: FoundryRunReport) -> None:
    targets = [
        args.cache_dir,
        Path("/tmp/p54_mantaflow_cache"),
        Path("/tmp/TripoSG"),
        args.blender_bin.parent,
        Path("/tmp/blender42_foundry_extract"),
        Path(f"/tmp/{BLENDER_ARCHIVE_NAME}"),
        args.repo_dir,
    ]
    removed: List[str] = []
    for t in targets:
        if not t.exists():
            continue
        t_posix = t.as_posix()
        if not t_posix.startswith("/tmp/"):
            continue
        try:
            if t.is_dir():
                shutil.rmtree(t, ignore_errors=True)
            else:
                t.unlink(missing_ok=True)
            removed.append(str(t))
        except OSError:
            pass

    report.record_step("step_5_purge_tmp_caches", {
        "status": "PASS",
        "ended_utc": utc_now_iso(),
        "removed_paths": removed,
        "disk_after_cleanup": disk_summary([Path("/"), Path("/tmp"), args.work_dir]),
    })
    log("CLEANUP", f"Purged {len(removed)} temporary /tmp cache path(s).")


# =============================================================================
# 10. LOCAL --dry-run VALIDATOR (0% GPU · 0 DOWNLOADS)
# =============================================================================
def run_dry_run(args: argparse.Namespace) -> int:
    t0 = time.perf_counter()
    assert_cleanroom_modules()

    repo_root = args.repo_dir
    if not (repo_root / "v3-cloud-pipeline").is_dir():
        repo_root = Path(__file__).resolve().parents[2]

    work_dir = args.work_dir
    if work_dir.as_posix() == "/kaggle/working" and platform.system().lower() != "linux":
        work_dir = Path(tempfile.mkdtemp(prefix="p54_foundry_dryrun_"))
    report = FoundryRunReport(work_dir=work_dir, dry_run=True)

    missing_files: List[str] = []
    compiled_ok: List[str] = []
    compile_errors: List[str] = []

    scripts_to_check = list(REQUIRED_REPO_SCRIPTS)
    for rel in scripts_to_check:
        p = repo_root / rel
        if not p.is_file():
            missing_files.append(rel)
            continue
        try:
            py_compile.compile(str(p), doraise=True)
            compiled_ok.append(rel)
        except py_compile.PyCompileError as exc:
            compile_errors.append(f"{rel}: {exc}")

    # Compile self as well
    try:
        py_compile.compile(str(Path(__file__).resolve()), doraise=True)
        compiled_ok.append(Path(__file__).name)
    except py_compile.PyCompileError as exc:
        compile_errors.append(f"{Path(__file__).name}: {exc}")

    # Downstream lightweight --dry-run checks
    sub_dryruns: Dict[str, Any] = {}
    for sid, rel_script in (
        ("foundry_dryrun", "v3-cloud-pipeline/v3_asset_foundry_t4x2.py"),
        ("vfx_dryrun", "v3-cloud-pipeline/v3_mantaflow_vfx_baker.py"),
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

    # Verify kernel-metadata.json
    meta_path = Path(__file__).resolve().parent / "kernel-metadata.json"
    meta_ok = False
    meta_data: Dict[str, Any] = {}
    if meta_path.is_file():
        meta_data = json.loads(meta_path.read_text(encoding="utf-8"))
        meta_ok = (
            meta_data.get("id") == KERNEL_SLUG_EXPECTED
            and meta_data.get("code_file") == "run_v3_foundry_kaggle.py"
            and meta_data.get("language") == "python"
            and meta_data.get("kernel_type") == "script"
            and meta_data.get("is_private") is True
            and meta_data.get("enable_gpu") is True
            and meta_data.get("enable_internet") is True
        )

    all_ok = (
        not missing_files
        and not compile_errors
        and meta_ok
        and all(v["ok"] for v in sub_dryruns.values())
    )

    plan = {
        "mode": "dry_run",
        "kernel_role": "v3_asset_foundry",
        "budget_usd": 0.0,
        "commercial_cleanroom_asserted": True,
        "repo_root": str(repo_root),
        "kernel_metadata_valid": meta_ok,
        "kernel_slug": meta_data.get("id", ""),
        "required_scripts_missing": missing_files,
        "scripts_py_compiled": len(compiled_ok),
        "compile_errors": compile_errors,
        "downstream_dryruns": sub_dryruns,
        "max_v3_assets_gb": args.max_assets_gb,
        "execution_steps": [
            "step_0: Hard nvidia-smi GPU check (exit 2 if absent) + git clone NGrey9/mythforge-interactive -> /tmp/p54_repo",
            f"step_1: Clean-room pip install ({', '.join(CLEANROOM_PIP_PACKAGES)}) + assert nvdiffrast absent",
            "step_2: v3_asset_foundry_t4x2.py --out-dir /kaggle/working/v3_assets --cache-dir /tmp/p54_v3_cache --repo-dir /tmp/p54_repo",
            f"step_3: /tmp/blender42/blender -b --factory-startup -P v3_mantaflow_vfx_baker.py -- --out /kaggle/working/v3_assets/vfx --samples {args.vfx_samples}",
            f"step_4: Compact /kaggle/working/v3_assets <= {args.max_assets_gb} GB + mirror turntables/manifests/provenance to /kaggle/working/",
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
# 11. CLI & MAIN ORCHESTRATOR
# =============================================================================
def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Project: 54 — V3 Kernel 1: Clean-Room Asset Foundry Runner for Kaggle T4 x2 ($0.00)"
    )
    parser.add_argument("--dry-run", action="store_true", help="Local syntax, metadata & contract check (0% GPU)")
    parser.add_argument("--repo-url", default=REPO_URL_DEFAULT)
    parser.add_argument("--repo-branch", default="")
    parser.add_argument("--repo-dir", type=Path, default=Path("/tmp/p54_repo"))
    parser.add_argument("--work-dir", type=Path, default=Path("/kaggle/working"))
    parser.add_argument("--cache-dir", type=Path, default=Path("/tmp/p54_v3_cache"))
    parser.add_argument("--blender-bin", type=Path, default=Path("/tmp/blender42/blender"))
    parser.add_argument("--vfx-samples", type=int, default=24)
    parser.add_argument("--max-assets-gb", type=float, default=MAX_V3_ASSETS_GB)
    parser.add_argument("--keep-tmp", action="store_true", help="Keep /tmp caches after run (debug only)")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    assert_cleanroom_modules()
    args = parse_args(argv)

    if args.dry_run:
        return run_dry_run(args)

    work_dir = args.work_dir
    assets_dir = work_dir / "v3_assets"
    report = FoundryRunReport(work_dir=work_dir, dry_run=False)

    had_fatal_error = False
    repo_dir = args.repo_dir

    try:
        # Step 0: Hard NVIDIA GPU verification (exit 2 if absent) + fresh Git clone
        _, repo_dir = step_0_verify_gpu_and_clone(args, report)

        # Step 1: Clean-Room pip deps + nvdiffrast guard
        step_1_install_cleanroom_deps(args, report)

        # Step 2: Asset Foundry (Objaverse CC0/CC-BY 4.0 + ambientCG + Poly Haven + TripoSG MIT + MPFB2 CC0)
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
                log("STEP_3", "WARN: Mantaflow VFX baker reported failure; continuing to compaction & staging.")
        except Exception as exc:
            log("STEP_3", f"ERROR: {exc}")
            report.record_step("step_3_mantaflow_vfx", {"status": "FAIL", "ended_utc": utc_now_iso(), "error": str(exc)})

        # Step 4: Compact v3_assets <= 2.5 GB & mirror turntables/manifests/provenance to /kaggle/working/ root
        try:
            step_4_compact_and_stage_root_outputs(args, assets_dir, report)
        except Exception as exc:
            had_fatal_error = True
            log("STEP_4", f"ERROR: {exc}")
            report.record_step("step_4_compact_and_stage_root", {"status": "FAIL", "ended_utc": utc_now_iso(), "error": str(exc)})

    except SystemExit:
        raise
    except Exception as exc:
        had_fatal_error = True
        log("FATAL", f"Unhandled Foundry exception: {exc}")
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
        log("DONE", f"Kernel 1 Foundry Runner finished ({final_status}) -> {report.report_path}")

    return 1 if had_fatal_error else 0


if __name__ == "__main__":
    sys.exit(main())
