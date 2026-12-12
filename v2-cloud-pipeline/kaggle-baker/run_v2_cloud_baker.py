#!/usr/bin/env python3
"""
Project: 54 v2 — Kaggle Cloud GPU Photogrammetry & Cycles OptiX Asset Baker
===========================================================================
Self-contained Kaggle Cloud GPU script (`nhannt910/project54-v2-asset-baker`).
Runs 100% on Kaggle Cloud NVIDIA GPU (`Tesla T4 x2` / `T4` / `P100`) at `$0.00`
cost with `0%` local laptop GPU/CPU load and zero `/kaggle/working` scratch bloat.

Pipeline Stages:
  1. Hardware GPU Guard (`nvidia-smi`): verifies NVIDIA GPU, VRAM, driver & CUDA
     version; aborts cleanly if no GPU is attached (no silent CPU fallback).
  2. Git Sync: shallow-clones latest `NGrey9/mythforge-interactive` into `/tmp/project54`
     and captures exact `git rev-parse HEAD` commit SHA for provenance.
  3. Portable Blender 4.2.3 LTS: downloads & extracts into `/tmp/blender42`
     (`~18 sec`, deleted archive immediately, zero `/kaggle/working` bloat).
  4. CC0 Photogrammetry Fetch: executes `fetch_polyhaven_v2.py --cache-dir /tmp/p54_v2_cache`.
  5. Cycles OptiX/CUDA Bake & Render: executes `bake_v2_theaters_optix.py` outputting
     renders & `.glb` asset packs to `/kaggle/working/v2_out`.
  6. Telemetry & Checksums: computes SHA-256 digests + byte sizes of all generated
     PNGs, `.glb` packs, and auxiliary artifacts, writes/merges
     `/kaggle/working/v2_out/cloud_telemetry.json`, and prints a clean pull manifest
     for `kaggle kernels output nhannt910/project54-v2-asset-baker`.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Configuration (Zero-Cost Cloud Defaults — All Scratch Strictly in /tmp)
# ---------------------------------------------------------------------------
KAGGLE_KERNEL_ID = "nhannt910/project54-v2-asset-baker"
REPO_URL = os.environ.get(
    "P54_REPO_URL", "https://github.com/NGrey9/mythforge-interactive.git"
)
REPO_BRANCH = os.environ.get("P54_REPO_BRANCH", "").strip()

REPO_DIR = Path("/tmp/project54")
BLENDER_VERSION = "4.2.3"
BLENDER_ARCHIVE_NAME = f"blender-{BLENDER_VERSION}-linux-x64.tar.xz"
BLENDER_DIR = Path("/tmp/blender42")
BLENDER_BIN = BLENDER_DIR / "blender"
BLENDER_MIRRORS = [
    f"https://download.blender.org/release/Blender4.2/{BLENDER_ARCHIVE_NAME}",
    f"https://mirror.clarkson.edu/blender/release/Blender4.2/{BLENDER_ARCHIVE_NAME}",
    f"https://mirrors.ocf.berkeley.edu/blender/release/Blender4.2/{BLENDER_ARCHIVE_NAME}",
    f"https://ftp.nluug.nl/pub/graphics/blender/release/Blender4.2/{BLENDER_ARCHIVE_NAME}",
]

CACHE_DIR = Path("/tmp/p54_v2_cache")
OUT_DIR = Path("/kaggle/working/v2_out")
TELEMETRY_PATH = OUT_DIR / "cloud_telemetry.json"

SAMPLES = int(os.environ.get("P54_SAMPLES", "64"))
WIDTH = int(os.environ.get("P54_WIDTH", "1280"))
HEIGHT = int(os.environ.get("P54_HEIGHT", "720"))


# ---------------------------------------------------------------------------
# Utility Helpers
# ---------------------------------------------------------------------------
def utc_now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


def log(stage: str, message: str) -> None:
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%S")
    print(f"[{ts} UTC] [{stage}] {message}", flush=True)


def run_cmd(
    cmd: List[str],
    *,
    stage: str,
    cwd: Optional[Path] = None,
    env: Optional[Dict[str, str]] = None,
    capture: bool = False,
    check: bool = True,
) -> subprocess.CompletedProcess:
    cmd_str = " ".join(str(c) for c in cmd)
    log(stage, f"$ {cmd_str}")
    merged_env = os.environ.copy()
    merged_env["PYTHONUNBUFFERED"] = "1"
    if env:
        merged_env.update(env)
    return subprocess.run(
        [str(c) for c in cmd],
        cwd=str(cwd) if cwd else None,
        env=merged_env,
        capture_output=capture,
        text=True,
        check=check,
    )


def sha256_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def dir_stats(root: Path) -> Dict[str, Any]:
    if not root.exists():
        return {"path": str(root), "file_count": 0, "total_bytes": 0, "total_mb": 0.0}
    count = 0
    total_bytes = 0
    for p in root.rglob("*"):
        if p.is_file():
            count += 1
            total_bytes += p.stat().st_size
    return {
        "path": str(root),
        "file_count": count,
        "total_bytes": total_bytes,
        "total_mb": round(total_bytes / (1024 * 1024), 2),
    }


def log_host_resources() -> Dict[str, Any]:
    info: Dict[str, Any] = {
        "hostname": platform.node(),
        "platform": platform.platform(),
        "python_version": platform.python_version(),
        "cpu_count": os.cpu_count() or 0,
    }
    meminfo = Path("/proc/meminfo")
    if meminfo.exists():
        try:
            text = meminfo.read_text(encoding="utf-8", errors="ignore")
            m_tot = re.search(r"MemTotal:\s+(\d+)\s+kB", text)
            m_avail = re.search(r"MemAvailable:\s+(\d+)\s+kB", text)
            if m_tot:
                info["ram_total_gb"] = round(int(m_tot.group(1)) / (1024 * 1024), 2)
            if m_avail:
                info["ram_available_gb"] = round(int(m_avail.group(1)) / (1024 * 1024), 2)
        except Exception:
            pass
    for label, path in [("tmp", Path("/tmp")), ("working", Path("/kaggle/working"))]:
        target = path if path.exists() else Path(".")
        try:
            du = shutil.disk_usage(target)
            info[f"disk_{label}_free_gb"] = round(du.free / (1024**3), 2)
        except Exception:
            pass
    log(
        "HOST",
        f"CPU={info.get('cpu_count')} | RAM={info.get('ram_total_gb', '?')} GB | "
        f"/tmp free={info.get('disk_tmp_free_gb', '?')} GB | "
        f"/kaggle/working free={info.get('disk_working_free_gb', '?')} GB",
    )
    return info


# ---------------------------------------------------------------------------
# Stage 1: Hardware GPU Verification (`nvidia-smi` Hard Gate)
# ---------------------------------------------------------------------------
def verify_gpu_nvidia_smi() -> Dict[str, Any]:
    log("STAGE 1/6", "Verifying attached Cloud NVIDIA GPU via nvidia-smi...")
    nvidia_smi = shutil.which("nvidia-smi")
    if not nvidia_smi:
        raise RuntimeError(
            "GPU ABORT: 'nvidia-smi' not found. Enable GPU accelerator "
            "(NVIDIA Tesla T4 x2 / T4) on Kaggle before running this kernel."
        )

    # Full output for CUDA version and transparent Kaggle log audit
    full_res = run_cmd([nvidia_smi], stage="GPU", capture=True, check=False)
    if full_res.returncode != 0:
        raise RuntimeError(
            f"GPU ABORT: nvidia-smi exited with code {full_res.returncode}.\n"
            f"stderr: {full_res.stderr.strip()}"
        )
    print(full_res.stdout.rstrip(), flush=True)

    cuda_match = re.search(r"CUDA Version:\s*([0-9.]+)", full_res.stdout)
    cuda_version = cuda_match.group(1) if cuda_match else "unknown"

    # Structured CSV query (with fallback if older driver lacks compute_cap)
    csv_fields = "index,name,memory.total,driver_version,pci.bus_id,compute_cap"
    q_res = run_cmd(
        [nvidia_smi, f"--query-gpu={csv_fields}", "--format=csv,noheader"],
        stage="GPU",
        capture=True,
        check=False,
    )
    has_compute_cap = q_res.returncode == 0
    if not has_compute_cap:
        csv_fields = "index,name,memory.total,driver_version,pci.bus_id"
        q_res = run_cmd(
            [nvidia_smi, f"--query-gpu={csv_fields}", "--format=csv,noheader"],
            stage="GPU",
            capture=True,
            check=True,
        )

    gpus: List[Dict[str, Any]] = []
    for raw_line in q_res.stdout.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 5:
            continue
        mem_match = re.search(r"(\d+)", parts[2])
        mem_mb = int(mem_match.group(1)) if mem_match else 0
        compute_cap = parts[5] if has_compute_cap and len(parts) > 5 else "unknown"
        gpus.append(
            {
                "index": int(parts[0]) if parts[0].isdigit() else len(gpus),
                "name": parts[1],
                "memory_total_mb": mem_mb,
                "driver_version": parts[3],
                "pci_bus_id": parts[4],
                "compute_cap": compute_cap,
            }
        )

    if not gpus:
        raise RuntimeError(
            "GPU ABORT: No NVIDIA GPU devices reported by nvidia-smi. "
            "Refusing to fall back to CPU rendering."
        )

    primary_name = gpus[0]["name"]
    gpu_count = len(gpus)
    total_vram_mb = sum(g["memory_total_mb"] for g in gpus)
    driver_version = gpus[0]["driver_version"]
    gpu_summary = f"{gpu_count}x {primary_name}" if gpu_count > 1 else primary_name

    # Turing (sm_75 / Tesla T4) and newer support hardware-accelerated OptiX RT Cores
    optix_capable = False
    for g in gpus:
        cc = g.get("compute_cap", "")
        try:
            if float(cc) >= 7.5:
                optix_capable = True
                break
        except ValueError:
            pass
        upper_name = g["name"].upper()
        if any(tok in upper_name for tok in ("T4", "RTX", "L4", "A10", "A100", "H100", "L40")):
            optix_capable = True
            break

    accelerator_note = (
        "OptiX RT-Core hardware acceleration available."
        if optix_capable
        else "Non-OptiX GPU detected (e.g. P100 sm_60): Cycles will use CUDA + OIDN fallback. "
        "Switch Kaggle Accelerator to GPU T4 x2 for 80 RT Cores."
    )

    log(
        "GPU",
        f"VERIFIED: {gpu_summary} | Total VRAM={total_vram_mb} MiB | "
        f"Driver={driver_version} | CUDA={cuda_version} | OptiX={optix_capable}",
    )
    log("GPU", accelerator_note)

    return {
        "gpu_name": primary_name,
        "gpu_summary": gpu_summary,
        "nvidia_smi_gpu": gpu_summary,
        "gpu_count": gpu_count,
        "total_vram_mb": total_vram_mb,
        "driver_version": driver_version,
        "cuda_version": cuda_version,
        "optix_capable": optix_capable,
        "accelerator_note": accelerator_note,
        "gpus": gpus,
    }


# ---------------------------------------------------------------------------
# Stage 2: Shallow-Clone Latest Repository into /tmp/project54
# ---------------------------------------------------------------------------
def clone_repository() -> Dict[str, Any]:
    log("STAGE 2/6", f"Cloning latest repository ({REPO_URL}) into {REPO_DIR}...")
    if REPO_DIR.exists():
        log("GIT", f"Cleaning stale {REPO_DIR}...")
        shutil.rmtree(REPO_DIR, ignore_errors=True)

    clone_cmd = ["git", "clone", "--depth", "1"]
    if REPO_BRANCH:
        clone_cmd.extend(["--branch", REPO_BRANCH])
    clone_cmd.extend([REPO_URL, str(REPO_DIR)])
    run_cmd(clone_cmd, stage="GIT", check=True)

    sha = run_cmd(
        ["git", "rev-parse", "HEAD"], stage="GIT", cwd=REPO_DIR, capture=True, check=True
    ).stdout.strip()
    commit_date = run_cmd(
        ["git", "log", "-1", "--format=%cI"],
        stage="GIT",
        cwd=REPO_DIR,
        capture=True,
        check=True,
    ).stdout.strip()
    commit_subject = run_cmd(
        ["git", "log", "-1", "--format=%s"],
        stage="GIT",
        cwd=REPO_DIR,
        capture=True,
        check=True,
    ).stdout.strip()

    log("GIT", f"HEAD = {sha} ({commit_date}) — {commit_subject}")

    fetch_script = REPO_DIR / "art-pipeline" / "blender-scripts" / "fetch_polyhaven_v2.py"
    bake_script = REPO_DIR / "art-pipeline" / "blender-scripts" / "bake_v2_theaters_optix.py"
    scripts_dir = REPO_DIR / "art-pipeline" / "blender-scripts"
    missing = [str(p) for p in (fetch_script, bake_script) if not p.is_file()]
    if missing:
        existing = (
            sorted(p.name for p in scripts_dir.iterdir()) if scripts_dir.is_dir() else []
        )
        raise FileNotFoundError(
            f"Required v2 baker script(s) missing from commit {sha[:8]}: {missing}. "
            f"Available in {scripts_dir}: {existing}"
        )

    return {
        "git_repo": REPO_URL,
        "git_branch": REPO_BRANCH or "default",
        "git_commit_sha": sha,
        "git_commit_short": sha[:8],
        "git_commit_date": commit_date,
        "git_commit_subject": commit_subject,
        "fetch_script": str(fetch_script),
        "bake_script": str(bake_script),
    }


# ---------------------------------------------------------------------------
# Stage 3: Portable Blender 4.2.3 LTS Linux in /tmp/blender42
# ---------------------------------------------------------------------------
def _download_file(url: str, dest: Path) -> bool:
    if shutil.which("wget"):
        res = subprocess.run(
            ["wget", "-q", "--tries=2", "--timeout=60", url, "-O", str(dest)],
            check=False,
        )
        return res.returncode == 0
    if shutil.which("curl"):
        res = subprocess.run(
            ["curl", "-fsSL", "--retry", "2", "--max-time", "180", url, "-o", str(dest)],
            check=False,
        )
        return res.returncode == 0
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": "Project54-v2-Kaggle-Baker/2.0"}
        )
        with urllib.request.urlopen(req, timeout=120) as resp, dest.open("wb") as fh:
            shutil.copyfileobj(resp, fh, length=1024 * 1024)
        return True
    except Exception as exc:
        log("BLENDER", f"urllib download error from {url}: {exc}")
        return False


def _verify_blender_binary() -> Tuple[bool, str]:
    res = subprocess.run(
        [str(BLENDER_BIN), "--version"],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode == 0:
        first_line = (res.stdout.strip().splitlines() or ["Blender 4.2.3"])[0]
        return True, first_line
    return False, (res.stderr or res.stdout).strip()


def install_blender_423() -> str:
    log("STAGE 3/6", f"Installing portable Blender {BLENDER_VERSION} LTS into {BLENDER_DIR}...")

    if not BLENDER_BIN.is_file():
        tar_path = Path("/tmp") / BLENDER_ARCHIVE_NAME
        downloaded = False
        for url in BLENDER_MIRRORS:
            log("BLENDER", f"Downloading {BLENDER_ARCHIVE_NAME} from {url} ...")
            t0 = time.monotonic()
            if _download_file(url, tar_path) and tar_path.is_file():
                size_bytes = tar_path.stat().st_size
                if size_bytes > 100_000_000:
                    log(
                        "BLENDER",
                        f"Downloaded {size_bytes / (1024 * 1024):.1f} MB in "
                        f"{time.monotonic() - t0:.1f}s.",
                    )
                    downloaded = True
                    break
                log("BLENDER", f"Incomplete download ({size_bytes} bytes), trying next mirror...")
            tar_path.unlink(missing_ok=True)

        if not downloaded:
            raise RuntimeError(
                f"Failed to download {BLENDER_ARCHIVE_NAME} from all mirrors. "
                "Verify Kaggle kernel 'enable_internet': true."
            )

        if BLENDER_DIR.exists():
            shutil.rmtree(BLENDER_DIR, ignore_errors=True)
        BLENDER_DIR.mkdir(parents=True, exist_ok=True)

        log("BLENDER", f"Extracting into {BLENDER_DIR} (--strip-components=1)...")
        t_ext = time.monotonic()
        run_cmd(
            ["tar", "-xJf", str(tar_path), "-C", str(BLENDER_DIR), "--strip-components=1"],
            stage="BLENDER",
            check=True,
        )
        tar_path.unlink(missing_ok=True)
        log("BLENDER", f"Extraction complete in {time.monotonic() - t_ext:.1f}s.")
    else:
        log("BLENDER", f"Reusing existing portable Blender at {BLENDER_BIN}.")

    if not BLENDER_BIN.is_file():
        raise FileNotFoundError(
            f"Expected Blender executable at {BLENDER_BIN} after extraction, but not found."
        )

    ok, ver_or_err = _verify_blender_binary()
    if not ok and "shared libraries" in ver_or_err and shutil.which("apt-get"):
        log("BLENDER", f"Missing Linux runtime libs ({ver_or_err}); installing minimal X11/GL libs...")
        run_cmd(["apt-get", "update", "-qq"], stage="BLENDER", check=False)
        run_cmd(
            [
                "apt-get",
                "install",
                "-y",
                "-qq",
                "libxi6",
                "libxxf86vm1",
                "libxfixes3",
                "libxrender1",
                "libgl1",
                "libxkbcommon0",
            ],
            stage="BLENDER",
            check=False,
        )
        ok, ver_or_err = _verify_blender_binary()

    if not ok:
        raise RuntimeError(f"Blender binary failed self-check: {ver_or_err}")

    log("BLENDER", f"Verified binary: {ver_or_err} ({BLENDER_BIN})")
    return ver_or_err


# ---------------------------------------------------------------------------
# Stage 4: Download Live-Verified CC0 Poly Haven Photogrammetry Kit
# ---------------------------------------------------------------------------
def run_fetch_polyhaven(fetch_script: str) -> Dict[str, Any]:
    log("STAGE 4/6", f"Fetching live-verified CC0 Poly Haven v2 assets into {CACHE_DIR}...")
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    py_bin = shutil.which("python3") or sys.executable
    run_cmd(
        [py_bin, fetch_script, "--cache-dir", str(CACHE_DIR)],
        stage="POLYHAVEN",
        cwd=REPO_DIR,
        check=True,
    )
    stats = dir_stats(CACHE_DIR)
    log(
        "POLYHAVEN",
        f"Cache ready in /tmp (0 MB /kaggle/working bloat): "
        f"{stats['file_count']} files, {stats['total_mb']:.2f} MB.",
    )
    return stats


# ---------------------------------------------------------------------------
# Stage 5: Execute Blender 4.2.3 Cycles OptiX Theater Baker & Renderer
# ---------------------------------------------------------------------------
def run_blender_optix_bake(bake_script: str) -> None:
    log(
        "STAGE 5/6",
        f"Running Cycles OptiX Baker ({WIDTH}x{HEIGHT} @ {SAMPLES} spp) -> {OUT_DIR}...",
    )
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(BLENDER_BIN),
        "-b",
        "--python",
        bake_script,
        "--",
        "--cache",
        str(CACHE_DIR),
        "--out",
        str(OUT_DIR),
        "--samples",
        str(SAMPLES),
        "--width",
        str(WIDTH),
        "--height",
        str(HEIGHT),
    ]
    run_cmd(
        cmd,
        stage="OPTIX-BAKE",
        cwd=REPO_DIR,
        env={"CYCLES_OPTIX_USE_DENOISER": "1"},
        check=True,
    )
    log("OPTIX-BAKE", "Blender headless bake & render completed cleanly (exit 0).")


# ---------------------------------------------------------------------------
# Stage 6: SHA-256 Checksums, Cloud Telemetry Merge & Output Manifest
# ---------------------------------------------------------------------------
def collect_outputs_and_update_telemetry(
    *,
    gpu_info: Dict[str, Any],
    git_info: Dict[str, Any],
    host_info: Dict[str, Any],
    blender_version: str,
    cache_stats: Dict[str, Any],
    timings: Dict[str, float],
    total_elapsed: float,
) -> Dict[str, Any]:
    log("STAGE 6/6", f"Computing SHA-256 checksums and updating {TELEMETRY_PATH}...")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Preserve any telemetry fields already emitted by bake_v2_theaters_optix.py
    telemetry: Dict[str, Any] = {}
    if TELEMETRY_PATH.is_file():
        try:
            loaded = json.loads(TELEMETRY_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                telemetry.update(loaded)
        except Exception as exc:
            log("TELEMETRY", f"Warning: could not parse existing telemetry JSON ({exc}); recreating.")

    pngs: List[Dict[str, Any]] = []
    glbs: List[Dict[str, Any]] = []
    other_artifacts: List[Dict[str, Any]] = []
    all_files: List[Dict[str, Any]] = []
    sha256_map: Dict[str, str] = {}

    for p in sorted(OUT_DIR.rglob("*")):
        if not p.is_file():
            continue
        if p.resolve() == TELEMETRY_PATH.resolve():
            continue
        rel = p.relative_to(OUT_DIR).as_posix()
        size_bytes = p.stat().st_size
        digest = sha256_file(p)
        ext = p.suffix.lower()

        entry = {
            "path": rel,
            "ext": ext,
            "size_bytes": size_bytes,
            "size_mb": round(size_bytes / (1024 * 1024), 4),
            "sha256": digest,
        }
        all_files.append(entry)
        sha256_map[rel] = digest

        if ext == ".png":
            pngs.append(entry)
        elif ext in (".glb", ".gltf"):
            glbs.append(entry)
        else:
            other_artifacts.append(entry)

    total_bytes = sum(f["size_bytes"] for f in all_files)
    status = "COMPLETE" if (pngs or glbs) else "FAILED_NO_OUTPUTS"

    default_backend = (
        "blender42_cycles_optix"
        if gpu_info.get("optix_capable")
        else "blender42_cycles_cuda"
    )

    telemetry.update(
        {
            "schema_version": "2.0",
            "status": status,
            "cloud_platform": "kaggle_gpu",
            "kaggle_kernel_id": KAGGLE_KERNEL_ID,
            "utc_timestamp": utc_now_iso(),
            "git_repo": git_info["git_repo"],
            "git_commit_sha": git_info["git_commit_sha"],
            "git_commit_short": git_info["git_commit_short"],
            "git_commit_date": git_info["git_commit_date"],
            "git_commit_subject": git_info["git_commit_subject"],
            "gpu_name": gpu_info["gpu_name"],
            "gpu_summary": gpu_info["gpu_summary"],
            "nvidia_smi_gpu": gpu_info["nvidia_smi_gpu"],
            "gpu_count": gpu_info["gpu_count"],
            "total_vram_mb": gpu_info["total_vram_mb"],
            "driver_version": gpu_info["driver_version"],
            "cuda_version": gpu_info["cuda_version"],
            "optix_capable": gpu_info["optix_capable"],
            "accelerator_note": gpu_info["accelerator_note"],
            "gpus": gpu_info["gpus"],
            "render_backend": telemetry.get("render_backend") or default_backend,
            "blender_version": blender_version,
            "render_config": {
                "samples": SAMPLES,
                "width": WIDTH,
                "height": HEIGHT,
            },
            "resolution": f"{WIDTH}x{HEIGHT}",
            "host": host_info,
            "cache_summary": cache_stats,
            "stage_timings_sec": {
                **{k: round(v, 2) for k, v in timings.items()},
                "total_elapsed_sec": round(total_elapsed, 2),
            },
            "outputs": {
                "png_count": len(pngs),
                "glb_count": len(glbs),
                "other_count": len(other_artifacts),
                "total_files": len(all_files),
                "total_size_bytes": total_bytes,
                "total_size_mb": round(total_bytes / (1024 * 1024), 2),
                "pngs": pngs,
                "glbs": glbs,
                "other_artifacts": other_artifacts,
                "all_files": all_files,
            },
            "sha256": sha256_map,
            "console_errors": int(telemetry.get("console_errors", 0)),
            "raw_loc_keys_visible": int(telemetry.get("raw_loc_keys_visible", 0)),
            "cost_usd": 0.0,
            "local_gpu_load_pct": 0,
            "quota_note": (
                "Batch Kaggle script auto-terminates upon completion "
                "($0.00 spend, 0 idle burn against 30 hrs/week free GPU quota)."
            ),
        }
    )

    TELEMETRY_PATH.write_text(
        json.dumps(telemetry, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    # Print clean output manifest for Kaggle logs & CLI pull verification
    print("\n" + "=" * 78, flush=True)
    print(f"PROJECT 54 v2 CLOUD BAKER OUTPUT MANIFEST ({OUT_DIR})", flush=True)
    print("=" * 78, flush=True)
    print(f"Kernel ID   : {KAGGLE_KERNEL_ID}", flush=True)
    print(f"Git Commit  : {git_info['git_commit_sha']}", flush=True)
    print(
        f"Cloud GPU   : {gpu_info['gpu_summary']} "
        f"(VRAM={gpu_info['total_vram_mb']} MiB, CUDA={gpu_info['cuda_version']}, "
        f"OptiX={gpu_info['optix_capable']})",
        flush=True,
    )
    print(f"Blender     : {blender_version}", flush=True)
    print(
        f"Artifacts   : {len(pngs)} PNG(s), {len(glbs)} GLB/GLTF(s), "
        f"{len(other_artifacts)} other | Total={total_bytes / (1024 * 1024):.2f} MB",
        flush=True,
    )
    print("-" * 78, flush=True)
    for item in all_files:
        size_kb = item["size_bytes"] / 1024.0
        size_str = f"{size_kb / 1024.0:7.2f} MB" if size_kb >= 1024.0 else f"{size_kb:7.1f} KB"
        print(f"  {item['path']:<44} {size_str}  sha256:{item['sha256'][:16]}...", flush=True)
    tel_kb = TELEMETRY_PATH.stat().st_size / 1024.0
    print(f"  {'cloud_telemetry.json':<44} {tel_kb:7.1f} KB  (updated)", flush=True)
    print("-" * 78, flush=True)
    print(
        f"CLI Pull    : kaggle kernels output {KAGGLE_KERNEL_ID} -p qa/cloud-evidence/v2_out",
        flush=True,
    )
    print("=" * 78 + "\n", flush=True)

    if status != "COMPLETE":
        raise RuntimeError(
            f"Baker finished with 0 PNG and 0 GLB files in {OUT_DIR}. "
            "Check Blender stdout above for scene/export errors."
        )

    return telemetry


def write_failure_telemetry(
    error: BaseException,
    *,
    gpu_info: Optional[Dict[str, Any]] = None,
    git_info: Optional[Dict[str, Any]] = None,
    timings: Optional[Dict[str, float]] = None,
    total_elapsed: float = 0.0,
) -> None:
    try:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        payload: Dict[str, Any] = {
            "schema_version": "2.0",
            "status": "FAILED",
            "cloud_platform": "kaggle_gpu",
            "kaggle_kernel_id": KAGGLE_KERNEL_ID,
            "utc_timestamp": utc_now_iso(),
            "error_type": type(error).__name__,
            "error_message": str(error),
            "cost_usd": 0.0,
            "local_gpu_load_pct": 0,
            "total_elapsed_sec": round(total_elapsed, 2),
        }
        if gpu_info:
            payload["gpu_name"] = gpu_info.get("gpu_name")
            payload["gpu_summary"] = gpu_info.get("gpu_summary")
            payload["nvidia_smi_gpu"] = gpu_info.get("nvidia_smi_gpu")
            payload["cuda_version"] = gpu_info.get("cuda_version")
        if git_info:
            payload["git_commit_sha"] = git_info.get("git_commit_sha")
        if timings:
            payload["stage_timings_sec"] = {k: round(v, 2) for k, v in timings.items()}
        TELEMETRY_PATH.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------
def main() -> int:
    t_start = time.monotonic()
    timings: Dict[str, float] = {}
    gpu_info: Optional[Dict[str, Any]] = None
    git_info: Optional[Dict[str, Any]] = None

    print("=" * 78, flush=True)
    print("PROJECT: 54 v2 — KAGGLE DUAL-T4 CLOUD PHOTOGRAMMETRY & CYCLES OPTIX BAKER", flush=True)
    print(f"Kernel: {KAGGLE_KERNEL_ID} | Cost: $0.00 | Local Laptop GPU Load: 0%", flush=True)
    print("=" * 78, flush=True)

    try:
        host_info = log_host_resources()

        t0 = time.monotonic()
        gpu_info = verify_gpu_nvidia_smi()
        timings["verify_gpu"] = time.monotonic() - t0

        t0 = time.monotonic()
        git_info = clone_repository()
        timings["git_clone"] = time.monotonic() - t0

        t0 = time.monotonic()
        blender_version = install_blender_423()
        timings["install_blender"] = time.monotonic() - t0

        t0 = time.monotonic()
        cache_stats = run_fetch_polyhaven(git_info["fetch_script"])
        timings["fetch_polyhaven_v2"] = time.monotonic() - t0

        t0 = time.monotonic()
        run_blender_optix_bake(git_info["bake_script"])
        timings["blender_cycles_optix_bake"] = time.monotonic() - t0

        t0 = time.monotonic()
        total_elapsed = time.monotonic() - t_start
        collect_outputs_and_update_telemetry(
            gpu_info=gpu_info,
            git_info=git_info,
            host_info=host_info,
            blender_version=blender_version,
            cache_stats=cache_stats,
            timings=timings,
            total_elapsed=total_elapsed,
        )
        timings["telemetry_and_sha256"] = time.monotonic() - t0

        log("DONE", f"All 6 Cloud GPU stages succeeded in {time.monotonic() - t_start:.1f}s.")
        return 0

    except Exception as exc:
        elapsed = time.monotonic() - t_start
        log("FATAL", f"{type(exc).__name__}: {exc}")
        write_failure_telemetry(
            exc,
            gpu_info=gpu_info,
            git_info=git_info,
            timings=timings,
            total_elapsed=elapsed,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
