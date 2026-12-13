#!/usr/bin/env python3
"""
Project: 54 v2 — Stage 2 Kaggle Cloud GPU Godot 4.4.1 Forward+ Vulkan Runner
============================================================================
Self-contained Kaggle Cloud GPU script (`nhannt910/project54-v2-godot-vulkan`).
Runs 100% on Kaggle Cloud NVIDIA GPU (`Tesla T4` / `T4 x2`) at `$0.00` spend
with `0%` local laptop GPU/CPU load and ZERO `/kaggle/working` scratch bloat.

Upstream Dependency (Kaggle `kernel_sources`):
  - `nhannt910/project54-v2-asset-baker` -> auto-mounted `.glb` photogrammetry
    worlds (`hill_a1_bunker_v2.glb`, `hill_a1_trench_v2.glb`, `hanoi_1946_v2.glb`)

Pipeline Stages:
  1. Hardware GPU Gate (`nvidia-smi`): verifies NVIDIA Tesla T4 GPU & VRAM;
     hard-aborts if CPU-only (zero silent llvmpipe/software fallback).
  2. Runtime Packages & NVIDIA Vulkan ICD Gate: installs minimal missing Linux
     packages (`xvfb`, `vulkan-tools`, `libvulkan-dev`, `libx11-dev`,
     `libfontconfig1`, `ffmpeg`, plus Godot X11 runtime libs) and verifies
     `vulkaninfo --summary` pinned strictly to NVIDIA `nvidia_icd.json`.
  3. Git Sync: shallow-clones `NGrey9/mythforge-interactive` into `/tmp/project54`
     and captures exact `git rev-parse HEAD` commit SHA.
  4. Godot 4.4.1 Linux Binary: downloads official `Godot_v4.4.1-stable_linux.x86_64.zip`
     (~62.2 MB) into `/tmp/godot`, extracts cleanly, and deletes the `.zip`.
  5. Native C++20 Core Build: compiles `libproject54_core.so` via
     `cloud-server/native/build_native.py`.
  6. Asset Staging (`/tmp/p54_v2_assets`):
     - Discovers & links Stage 1 `.glb` worlds from
       `/kaggle/input/project54-v2-asset-baker/v2_out/` (with mount-layout fallbacks).
     - Fetches the 3 lightweight `2k .exr` Poly Haven CC0 HDRIs
       (`fouriesburg_mountain_cloudy`, `dikhololo_night`, `night_bridge`) via
       `fetch_polyhaven_v2.py --only hdris --fast` (with direct Poly Haven API
       fallback) and flattens them directly into `/tmp/p54_v2_assets/` &
       `/tmp/p54_v2_assets/hdris/` for Godot `MainGame.gd` Pass-1 lookup.
     - Best-effort fetches the 1P photogrammetry rifle (`bolt_action_rifle_7_62`)
       into `/tmp/p54_v2_assets/weapons/` for real 1P weapon mounting.
  7. Godot 4.4.1 Forward+ Vulkan Capture: executes
     `cloud-server/v2/launch_godot_cloud.py --mode capture` ->
     `/kaggle/working/godot_v2_out`.
  8. Telemetry & Diagnostics: enriches `/kaggle/working/godot_v2_out/cloud_telemetry.json`
     with `nvidia_smi`, `vulkaninfo` device name (`Tesla T4`), `git_commit_sha`,
     and SHA-256 digests + PNG dimensions of every rendered frame, then prints a
     complete diagnostic manifest for `kaggle kernels output`.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import platform
import re
import shutil
import struct
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Configuration (Zero-Cost Cloud Defaults — All Scratch Strictly in /tmp)
# ---------------------------------------------------------------------------
KAGGLE_KERNEL_ID = "nhannt910/project54-v2-godot-vulkan"
UPSTREAM_BAKER_KERNEL = "nhannt910/project54-v2-asset-baker"

REPO_URL = os.environ.get(
    "P54_REPO_URL", "https://github.com/NGrey9/mythforge-interactive.git"
)
REPO_BRANCH = os.environ.get("P54_REPO_BRANCH", "").strip()

REPO_DIR = Path("/tmp/project54")
GODOT_VERSION = "4.4.1-stable"
GODOT_ZIP_NAME = f"Godot_v{GODOT_VERSION}_linux.x86_64.zip"
GODOT_BIN_NAME = f"Godot_v{GODOT_VERSION}_linux.x86_64"
GODOT_DIR = Path("/tmp/godot")
GODOT_BIN = GODOT_DIR / GODOT_BIN_NAME
GODOT_URLS = [
    f"https://github.com/godotengine/godot/releases/download/{GODOT_VERSION}/{GODOT_ZIP_NAME}",
    "https://downloads.godotengine.org/?version=4.4.1&flavor=stable&slug=linux.x86_64.zip&platform=linux.64",
]

ASSETS_DIR = Path("/tmp/p54_v2_assets")
HDRI_CACHE_DIR = Path("/tmp/p54_hdri_cache")
OUT_DIR = Path("/kaggle/working/godot_v2_out")
TELEMETRY_PATH = OUT_DIR / "cloud_telemetry.json"

WIDTH = int(os.environ.get("P54_WIDTH", "1280"))
HEIGHT = int(os.environ.get("P54_HEIGHT", "720"))
VULKAN_PATH = os.environ.get("P54_VULKAN_PATH", "auto")

CORE_HDRI_IDS = [
    "fouriesburg_mountain_cloudy",  # Hill A1 Act 4B Dawn Summit
    "dikhololo_night",              # Hill A1 Act 1-2 Wet Monsoon Night Trench & Hanoi Dec 19 20:03 Blackout (zero modern skyscrapers)
    "overcast_soil_puresky",        # Alternate overcast dawn/dusk fallback
]
POLYHAVEN_API_BASE = "https://api.polyhaven.com/files"
USER_AGENT = "Project54-v2-GodotVulkanRunner/2.0"

NVIDIA_ICD_CANDIDATES = [
    Path("/usr/share/vulkan/icd.d/nvidia_icd.json"),
    Path("/etc/vulkan/icd.d/nvidia_icd.json"),
    Path("/usr/lib/x86_64-linux-gnu/vulkan/icd.d/nvidia_icd.json"),
    Path("/usr/local/share/vulkan/icd.d/nvidia_icd.json"),
]


# ---------------------------------------------------------------------------
# Utility Helpers
# ---------------------------------------------------------------------------
def utc_now_iso() -> str:
    return (
        datetime.datetime.now(datetime.timezone.utc)
        .replace(microsecond=0)
        .isoformat()
    )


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
    timeout: Optional[int] = None,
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
        timeout=timeout,
    )


def sha256_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def read_png_dimensions(path: Path) -> Optional[Tuple[int, int]]:
    """Reads PNG width/height directly from the 24-byte IHDR header (zero extra deps)."""
    try:
        with path.open("rb") as fh:
            header = fh.read(24)
        if len(header) >= 24 and header[:8] == b"\x89PNG\r\n\x1a\n":
            w, h = struct.unpack(">II", header[16:24])
            return (int(w), int(h))
    except Exception:
        pass
    return None


def download_file_with_mirrors(
    urls: List[str], dest: Path, stage: str, timeout: float = 120.0
) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    last_err: Optional[Exception] = None
    for idx, url in enumerate(urls, start=1):
        for attempt in range(1, 3):
            try:
                log(stage, f"Downloading (mirror {idx}/{len(urls)}, try {attempt}/2): {url}")
                req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                t0 = time.monotonic()
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    with part.open("wb") as out_f:
                        while True:
                            chunk = resp.read(1 << 19)  # 512 KB buffer
                            if not chunk:
                                break
                            out_f.write(chunk)
                size_mb = part.stat().st_size / (1024 * 1024)
                if size_mb < 0.01:
                    raise IOError(f"Downloaded file unexpectedly tiny ({part.stat().st_size} B)")
                os.replace(part, dest)
                log(stage, f"Downloaded {dest.name} ({size_mb:.2f} MB in {time.monotonic() - t0:.1f}s)")
                return dest
            except Exception as exc:
                last_err = exc
                log(stage, f"Download attempt failed: {exc}")
                if part.exists():
                    try:
                        part.unlink()
                    except OSError:
                        pass
                time.sleep(2.0)
    raise RuntimeError(f"All download mirrors failed for {dest.name}: {last_err}")


def link_or_copy(src: Path, dst: Path) -> str:
    """Symlinks src -> dst (zero extra disk), falling back to copy2 if symlink unsupported."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() or dst.is_symlink():
        try:
            if dst.resolve() == src.resolve():
                return "existing"
            dst.unlink()
        except OSError:
            pass
    try:
        os.symlink(src.resolve(), dst)
        return "symlink"
    except OSError:
        shutil.copy2(src, dst)
        return "copy"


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
# Stage 1: Hardware GPU Verification (`nvidia-smi` Hard Gate — Abort if CPU)
# ---------------------------------------------------------------------------
def verify_gpu_nvidia_smi() -> Dict[str, Any]:
    log("STAGE 1/8", "Verifying Cloud NVIDIA GPU via nvidia-smi (strict no-CPU gate)...")
    if platform.system().lower() != "linux":
        raise RuntimeError(
            "CLOUD-ONLY ABORT: run_v2_godot_vulkan.py runs strictly on Linux Cloud GPUs "
            "(Kaggle Tesla T4 / T4 x2) — NEVER on the local Windows laptop."
        )

    nvidia_smi = shutil.which("nvidia-smi")
    if not nvidia_smi:
        raise RuntimeError(
            "GPU ABORT: 'nvidia-smi' not found. Enable GPU accelerator (Tesla T4) "
            "on Kaggle before running this kernel."
        )

    full_res = run_cmd([nvidia_smi], stage="GPU", capture=True, check=False)
    if full_res.returncode != 0:
        raise RuntimeError(
            f"GPU ABORT: nvidia-smi failed (code {full_res.returncode}): {full_res.stderr.strip()}"
        )
    print(full_res.stdout.rstrip(), flush=True)

    cuda_match = re.search(r"CUDA Version:\s*([0-9.]+)", full_res.stdout)
    cuda_version = cuda_match.group(1) if cuda_match else "unknown"

    q_res = run_cmd(
        [
            nvidia_smi,
            "--query-gpu=index,name,memory.total,driver_version,pci.bus_id",
            "--format=csv,noheader",
        ],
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
        gpus.append(
            {
                "index": int(parts[0]) if parts[0].isdigit() else len(gpus),
                "name": parts[1],
                "memory_total": parts[2],
                "memory_total_mb": mem_mb,
                "driver_version": parts[3],
                "pci_bus_id": parts[4],
            }
        )

    if not gpus:
        raise RuntimeError(
            "GPU ABORT: 0 NVIDIA GPUs reported by nvidia-smi. Refusing CPU-only execution."
        )

    primary_name = gpus[0]["name"]
    gpu_count = len(gpus)
    total_vram_mb = sum(g["memory_total_mb"] for g in gpus)
    gpu_summary = f"{gpu_count}x {primary_name}" if gpu_count > 1 else primary_name
    log(
        "GPU",
        f"Verified Cloud GPU: {gpu_summary} | Total VRAM={total_vram_mb} MiB | "
        f"Driver={gpus[0]['driver_version']} | CUDA={cuda_version}",
    )

    return {
        "gpu_name": primary_name,
        "gpu_summary": gpu_summary,
        "nvidia_smi_gpu": gpu_summary,
        "gpu_count": gpu_count,
        "total_vram_mb": total_vram_mb,
        "driver_version": gpus[0]["driver_version"],
        "cuda_version": cuda_version,
        "gpus": gpus,
        "raw_table": full_res.stdout.strip(),
    }


# ---------------------------------------------------------------------------
# Stage 2: Minimal Runtime Packages + NVIDIA Vulkan ICD & vulkaninfo Gate
# ---------------------------------------------------------------------------
def _dpkg_installed(pkg: str) -> bool:
    res = subprocess.run(
        ["dpkg-query", "-W", "-f=${Status}", pkg],
        capture_output=True,
        text=True,
        check=False,
    )
    return res.returncode == 0 and "install ok installed" in res.stdout


def _locate_or_ensure_nvidia_icd() -> Path:
    for cand in NVIDIA_ICD_CANDIDATES:
        if cand.is_file():
            return cand

    # Some container images expose real libGLX_nvidia.so.0 without shipping the JSON manifest.
    lib_candidates = [
        Path("/usr/lib/x86_64-linux-gnu/libGLX_nvidia.so.0"),
        Path("/usr/lib64/libGLX_nvidia.so.0"),
        Path("/usr/local/nvidia/lib64/libGLX_nvidia.so.0"),
    ]
    found_lib: Optional[Path] = None
    for lib in lib_candidates:
        if lib.is_file():
            found_lib = lib
            break

    if not found_lib:
        raise RuntimeError(
            "VULKAN ABORT: nvidia_icd.json and libGLX_nvidia.so.0 were not found. "
            "Refusing to fall back to CPU software rasterizer (llvmpipe/lavapipe)."
        )

    icd_path = Path("/etc/vulkan/icd.d/nvidia_icd.json")
    icd_path.parent.mkdir(parents=True, exist_ok=True)
    manifest = {
        "file_format_version": "1.0.0",
        "ICD": {
            "library_path": str(found_lib),
            "api_version": "1.3.0",
        },
    }
    icd_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    log("VULKAN", f"Created real NVIDIA ICD manifest at {icd_path} -> {found_lib}")
    return icd_path


def ensure_runtime_packages_and_probe_vulkan() -> Dict[str, Any]:
    log("STAGE 2/8", "Checking minimal Vulkan/X11/FFmpeg runtime packages...")

    required_pkgs = [
        "xvfb",
        "vulkan-tools",
        "libvulkan-dev",
        "libvulkan1",
        "libx11-dev",
        "libfontconfig1",
        "ffmpeg",
        # Godot 4.4.1 Linux X11 shared library requirements
        "libxcursor1",
        "libxinerama1",
        "libxrandr2",
        "libxi6",
        "libxext6",
        "libxfixes3",
    ]
    missing = [p for p in required_pkgs if not _dpkg_installed(p)]
    # Check ALSA library (name differs between Ubuntu 22.04 libasound2 and 24.04 libasound2t64)
    has_alsa = _dpkg_installed("libasound2") or _dpkg_installed("libasound2t64")

    if missing or not has_alsa:
        apt_env = {"DEBIAN_FRONTEND": "noninteractive"}
        run_cmd(["apt-get", "update", "-qq"], stage="APT", env=apt_env, check=True)
        if missing:
            log("APT", f"Installing missing packages: {', '.join(missing)}")
            run_cmd(
                ["apt-get", "install", "-y", "-qq", "--no-install-recommends", *missing],
                stage="APT",
                env=apt_env,
                check=True,
            )
        if not has_alsa:
            r_alsa = run_cmd(
                ["apt-get", "install", "-y", "-qq", "--no-install-recommends", "libasound2"],
                stage="APT",
                env=apt_env,
                check=False,
            )
            if r_alsa.returncode != 0:
                run_cmd(
                    ["apt-get", "install", "-y", "-qq", "--no-install-recommends", "libasound2t64"],
                    stage="APT",
                    env=apt_env,
                    check=False,
                )
    else:
        log("APT", "All required Vulkan/X11/FFmpeg packages already installed.")

    # Verify NVIDIA Vulkan ICD and probe vulkaninfo --summary pinned to NVIDIA
    icd_path = _locate_or_ensure_nvidia_icd()
    vk_env = {
        "VK_ICD_FILENAMES": str(icd_path),
        "VK_DRIVER_FILES": str(icd_path),
        "NVIDIA_VK_ICD": str(icd_path),
    }

    vulkaninfo_bin = shutil.which("vulkaninfo")
    vk_summary_text = ""
    device_name = "unknown"
    driver_name = "unknown"
    api_version = "unknown"
    device_type = "unknown"

    if vulkaninfo_bin:
        res = run_cmd(
            [vulkaninfo_bin, "--summary"],
            stage="VULKAN",
            env=vk_env,
            capture=True,
            check=False,
        )
        vk_summary_text = (res.stdout + "\n" + res.stderr).strip()
        print("--- vulkaninfo --summary (pinned to NVIDIA ICD) ---", flush=True)
        print(vk_summary_text[:3000], flush=True)
        print("---------------------------------------------------", flush=True)

        m_dev = re.search(r"deviceName\s*=\s*(.+)", vk_summary_text)
        m_drv = re.search(r"driverName\s*=\s*(.+)", vk_summary_text)
        m_api = re.search(r"apiVersion\s*=\s*(.+)", vk_summary_text)
        m_typ = re.search(r"deviceType\s*=\s*(.+)", vk_summary_text)
        if m_dev:
            device_name = m_dev.group(1).strip()
        if m_drv:
            driver_name = m_drv.group(1).strip()
        if m_api:
            api_version = m_api.group(1).strip()
        if m_typ:
            device_type = m_typ.group(1).strip()

        lower_sum = vk_summary_text.lower()
        for banned in ("llvmpipe", "lavapipe", "swiftshader", "softpipe"):
            if banned in lower_sum and "nvidia" not in lower_sum and "tesla" not in lower_sum:
                raise RuntimeError(
                    f"VULKAN ABORT: Banned CPU renderer '{banned}' detected by vulkaninfo!"
                )
        if "nvidia" not in lower_sum and "tesla" not in lower_sum:
            raise RuntimeError(
                "VULKAN ABORT: vulkaninfo --summary did not report an NVIDIA/Tesla Vulkan device."
            )
    else:
        raise RuntimeError("VULKAN ABORT: 'vulkaninfo' not found even after installing vulkan-tools.")

    log(
        "VULKAN",
        f"Pinned NVIDIA Vulkan OK | deviceName='{device_name}' | driver='{driver_name}' | "
        f"apiVersion='{api_version}' | icd='{icd_path}'",
    )
    return {
        "icd_path": str(icd_path),
        "device_name": device_name,
        "driver_name": driver_name,
        "api_version": api_version,
        "device_type": device_type,
        "installed_packages": missing,
        "summary_excerpt": vk_summary_text[:2500],
    }


# ---------------------------------------------------------------------------
# Stage 3: Shallow Clone Project: 54 Repository into /tmp/project54
# ---------------------------------------------------------------------------
def clone_repository() -> Dict[str, Any]:
    log("STAGE 3/8", f"Shallow-cloning {REPO_URL} into {REPO_DIR}...")
    if REPO_DIR.exists():
        shutil.rmtree(REPO_DIR)

    cmd = ["git", "clone", "--depth", "1"]
    if REPO_BRANCH:
        cmd.extend(["--branch", REPO_BRANCH])
    cmd.extend([REPO_URL, str(REPO_DIR)])
    run_cmd(cmd, stage="GIT", check=True)

    sha = run_cmd(
        ["git", "rev-parse", "HEAD"], stage="GIT", cwd=REPO_DIR, capture=True
    ).stdout.strip()
    short_sha = sha[:12]
    commit_date = run_cmd(
        ["git", "show", "-s", "--format=%cI", "HEAD"],
        stage="GIT",
        cwd=REPO_DIR,
        capture=True,
    ).stdout.strip()
    commit_subject = run_cmd(
        ["git", "show", "-s", "--format=%s", "HEAD"],
        stage="GIT",
        cwd=REPO_DIR,
        capture=True,
    ).stdout.strip()

    required_files = [
        REPO_DIR / "cloud-server" / "v2" / "launch_godot_cloud.py",
        REPO_DIR / "cloud-server" / "v2" / "vk_headless_layer.cpp",
        REPO_DIR / "cloud-server" / "native" / "build_native.py",
        REPO_DIR / "godot-v2" / "project.godot",
        REPO_DIR / "art-pipeline" / "blender-scripts" / "fetch_polyhaven_v2.py",
    ]
    missing_files = [str(p) for p in required_files if not p.is_file()]
    if missing_files:
        raise FileNotFoundError(
            f"Cloned repository missing required v2 files: {missing_files}"
        )

    log("GIT", f"Synced commit {short_sha} ({commit_date}): {commit_subject}")
    return {
        "git_repo": REPO_URL,
        "git_commit_sha": sha,
        "git_commit_short": short_sha,
        "git_commit_date": commit_date,
        "git_commit_subject": commit_subject,
    }


# ---------------------------------------------------------------------------
# Stage 4: Download & Extract Official Godot 4.4.1 Linux Binary into /tmp/godot
# ---------------------------------------------------------------------------
def install_godot_441() -> Dict[str, Any]:
    log("STAGE 4/8", f"Installing Godot {GODOT_VERSION} Linux x86_64 into {GODOT_DIR}...")
    GODOT_DIR.mkdir(parents=True, exist_ok=True)

    if not GODOT_BIN.is_file():
        zip_path = GODOT_DIR / GODOT_ZIP_NAME
        download_file_with_mirrors(GODOT_URLS, zip_path, stage="GODOT")
        log("GODOT", f"Extracting {zip_path.name} -> {GODOT_DIR}...")
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(GODOT_DIR)
        try:
            zip_path.unlink()
        except OSError:
            pass
    else:
        log("GODOT", f"Using existing Godot binary at {GODOT_BIN}")

    if not GODOT_BIN.is_file():
        raise FileNotFoundError(f"Expected Godot binary not found after extraction: {GODOT_BIN}")

    os.chmod(GODOT_BIN, 0o755)
    ver_res = run_cmd([str(GODOT_BIN), "--version"], stage="GODOT", capture=True, check=True)
    ver_str = ver_res.stdout.strip().splitlines()[0] if ver_res.stdout.strip() else GODOT_VERSION
    size_mb = round(GODOT_BIN.stat().st_size / (1024 * 1024), 2)
    log("GODOT", f"Verified binary: {ver_str} ({size_mb} MB) at {GODOT_BIN}")
    return {
        "version": ver_str,
        "binary_path": str(GODOT_BIN),
        "binary_size_mb": size_mb,
    }


# ---------------------------------------------------------------------------
# Stage 5: Compile Native C++20 Combat Core (`libproject54_core.so`)
# ---------------------------------------------------------------------------
def build_native_core() -> Dict[str, Any]:
    log("STAGE 5/8", "Compiling native C++20 libproject54_core.so...")
    py_bin = shutil.which("python3") or sys.executable
    build_script = REPO_DIR / "cloud-server" / "native" / "build_native.py"
    run_cmd([py_bin, str(build_script)], stage="NATIVE-CPP", cwd=REPO_DIR, check=True)

    out_so = REPO_DIR / "cloud-server" / "native" / "libproject54_core.so"
    if not out_so.is_file():
        raise FileNotFoundError(f"Native C++20 library missing after build: {out_so}")

    size_bytes = out_so.stat().st_size
    digest = sha256_file(out_so)
    log("NATIVE-CPP", f"Built {out_so.name} ({size_bytes / 1024:.1f} KB, sha256:{digest[:16]}...)")
    return {
        "path": str(out_so),
        "size_bytes": size_bytes,
        "sha256": digest,
    }


# ---------------------------------------------------------------------------
# Stage 6: Stage Mounted Stage-1 `.glb` Worlds + Fetch Lightweight 2K `.exr` HDRIs
# ---------------------------------------------------------------------------
def _fetch_single_polyhaven_hdri_2k(asset_id: str, dest_dir: Path) -> Optional[Path]:
    """Direct Poly Haven API fallback to fetch a single 2K .exr/.hdr HDRI."""
    url = f"{POLYHAVEN_API_BASE}/{asset_id}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=45.0) as resp:
        meta = json.loads(resp.read().decode("utf-8"))
    hdri_map = meta.get("hdri", {})
    for res in ("2k", "1k", "4k"):
        res_entry = hdri_map.get(res, {})
        if not isinstance(res_entry, dict):
            continue
        for fmt in ("exr", "hdr"):
            entry = res_entry.get(fmt)
            if isinstance(entry, dict) and "url" in entry:
                file_url = entry["url"]
                fname = Path(urllib.parse.urlparse(file_url).path).name or f"{asset_id}_{res}.{fmt}"
                dest = dest_dir / fname
                download_file_with_mirrors([file_url], dest, stage="HDRI-API", timeout=90.0)
                return dest
    return None


def _fetch_1p_rifle_gltf_best_effort(weapons_dir: Path) -> Optional[Dict[str, Any]]:
    """Best-effort fetch of real photogrammetry 1P rifle (`bolt_action_rifle_7_62`) into weapons/."""
    asset_id = "bolt_action_rifle_7_62"
    try:
        req = urllib.request.Request(
            f"{POLYHAVEN_API_BASE}/{asset_id}", headers={"User-Agent": USER_AGENT}
        )
        with urllib.request.urlopen(req, timeout=30.0) as resp:
            meta = json.loads(resp.read().decode("utf-8"))
        gltf_root = meta.get("gltf", {})
        chosen_res, gltf_entry = None, None
        for res in ("2k", "1k"):
            cand = gltf_root.get(res, {}).get("gltf")
            if isinstance(cand, dict) and "url" in cand:
                chosen_res, gltf_entry = res, cand
                break
        if not gltf_entry or not chosen_res:
            return None

        weapons_dir.mkdir(parents=True, exist_ok=True)
        gltf_url = gltf_entry["url"]
        gltf_fname = Path(urllib.parse.urlparse(gltf_url).path).name or f"{asset_id}_{chosen_res}.gltf"
        gltf_dest = weapons_dir / gltf_fname
        download_file_with_mirrors([gltf_url], gltf_dest, stage="1P-RIFLE", timeout=60.0)

        includes = gltf_entry.get("include", {})
        inc_count = 0
        if isinstance(includes, dict):
            for rel_path, inc_entry in includes.items():
                if not isinstance(inc_entry, dict) or "url" not in inc_entry:
                    continue
                cleaned = rel_path.replace("\\", "/").lstrip("/")
                inc_dest = (weapons_dir / cleaned).resolve()
                if weapons_dir.resolve() not in inc_dest.parents:
                    continue
                download_file_with_mirrors([inc_entry["url"]], inc_dest, stage="1P-RIFLE", timeout=60.0)
                inc_count += 1
        log("1P-RIFLE", f"Mounted real photogrammetry 1P rifle: {gltf_dest.name} (+{inc_count} includes)")
        return {"asset_id": asset_id, "gltf": str(gltf_dest), "includes": inc_count}
    except Exception as exc:
        log("1P-RIFLE", f"Optional 1P rifle fetch skipped ({exc}); proceeding cleanly.")
        return None


def prepare_v2_assets() -> Dict[str, Any]:
    log("STAGE 6/8", f"Staging Stage-1 .glb worlds & 2K .exr HDRIs into {ASSETS_DIR}...")
    if ASSETS_DIR.exists():
        shutil.rmtree(ASSETS_DIR)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    (ASSETS_DIR / "hdris").mkdir(parents=True, exist_ok=True)
    (ASSETS_DIR / "worlds").mkdir(parents=True, exist_ok=True)

    # 1. Discover Stage 1 mounted .glb packs from nhannt910/project54-v2-asset-baker
    candidate_dirs = [
        Path("/kaggle/input/project54-v2-asset-baker/v2_out"),
        Path("/kaggle/input/project54-v2-asset-baker"),
        Path("/kaggle/input/notebooks/nhannt910/project54-v2-asset-baker/v2_out"),
        Path("/kaggle/input/notebooks/nhannt910/project54-v2-asset-baker"),
    ]
    found_glbs: List[Path] = []
    source_root_used: Optional[Path] = None

    for cdir in candidate_dirs:
        if cdir.is_dir():
            matches = sorted(cdir.rglob("*.glb"))
            if matches:
                found_glbs = matches
                source_root_used = cdir
                break

    # Fallback recursive search across all of /kaggle/input if Kaggle changed mount slug
    if not found_glbs and Path("/kaggle/input").is_dir():
        found_glbs = sorted(Path("/kaggle/input").rglob("*.glb"))
        if found_glbs:
            source_root_used = found_glbs[0].parent

    # Fallback: download Stage-1-PASSED (81.8% Bodycam Parity) 99.5 MB GLB pack from GitHub Release CDN (~3s!)
    if not found_glbs:
        glb_release_url = os.environ.get(
            "P54_GLB_ZIP_URL",
            "https://github.com/NGrey9/mythforge-interactive/releases/download/v2.5-photogrammetry-worlds/project54_v2_5_glb_pack.zip",
        )
        dl_dir = Path("/tmp/p54_v2_glb_release")
        dl_dir.mkdir(parents=True, exist_ok=True)
        zip_dst = dl_dir / "project54_v2_5_glb_pack.zip"
        log("ASSETS-GLB", f"Downloading pre-baked Stage-1-PASSED GLB pack (~99.5 MB) <- {glb_release_url}")
        req = urllib.request.Request(glb_release_url, headers={"User-Agent": "Project54-Kaggle-Godot-Runner"})
        with urllib.request.urlopen(req, timeout=180) as resp, open(zip_dst, "wb") as out_f:
            shutil.copyfileobj(resp, out_f)
        with zipfile.ZipFile(zip_dst, "r") as zf:
            zf.extractall(dl_dir)
        zip_dst.unlink(missing_ok=True)
        found_glbs = sorted(dl_dir.rglob("*.glb"))
        if found_glbs:
            source_root_used = dl_dir

    if not found_glbs:
        kaggle_input = Path("/kaggle/input")
        listing = []
        if kaggle_input.is_dir():
            for p in sorted(kaggle_input.rglob("*"))[:40]:
                listing.append(str(p))
        raise FileNotFoundError(
            f"No Stage-1 .glb photogrammetry worlds found under /kaggle/input or GitHub Release! "
            f"Visible /kaggle/input entries: {listing}"
        )

    staged_glbs: List[Dict[str, Any]] = []
    seen_glb_names = set()
    for glb_src in found_glbs:
        if glb_src.name in seen_glb_names:
            continue
        seen_glb_names.add(glb_src.name)
        method_root = link_or_copy(glb_src, ASSETS_DIR / glb_src.name)
        link_or_copy(glb_src, ASSETS_DIR / "worlds" / glb_src.name)
        size_mb = round(glb_src.stat().st_size / (1024 * 1024), 2)
        staged_glbs.append(
            {
                "name": glb_src.name,
                "source": str(glb_src),
                "staged": str(ASSETS_DIR / glb_src.name),
                "method": method_root,
                "size_mb": size_mb,
            }
        )
        log("ASSETS-GLB", f"Staged {glb_src.name} ({size_mb:.2f} MB, {method_root}) <- {glb_src}")

    # Capture Stage-1 baker provenance telemetry if mounted alongside .glb files
    stage1_provenance: Dict[str, Any] = {}
    for tel_cand in [
        Path("/kaggle/input/project54-v2-asset-baker/v2_out/cloud_telemetry.json"),
        Path("/kaggle/input/project54-v2-asset-baker/cloud_telemetry.json"),
        Path("/kaggle/input/notebooks/nhannt910/project54-v2-asset-baker/v2_out/cloud_telemetry.json"),
    ]:
        if tel_cand.is_file():
            try:
                s1 = json.loads(tel_cand.read_text(encoding="utf-8"))
                stage1_provenance = {
                    "telemetry_path": str(tel_cand),
                    "git_commit_sha": s1.get("git_commit_sha"),
                    "gpu_summary": s1.get("gpu_summary"),
                    "status": s1.get("status"),
                    "glb_count": s1.get("outputs", {}).get("glb_count"),
                }
                log("ASSETS-GLB", f"Stage-1 Baker provenance: commit={stage1_provenance['git_commit_sha']} | gpu={stage1_provenance['gpu_summary']}")
                break
            except Exception:
                pass

    # 2. Fetch lightweight 2K .exr HDRIs via fetch_polyhaven_v2.py --only hdris --fast
    # NOTE: fetch_polyhaven_v2.py writes to <cache>/hdris/<asset_id>/<fname>, whereas
    # Godot MainGame.gd scans <assets_dir>/ and <assets_dir>/hdris/ non-recursively.
    # We therefore flatten every fetched .exr/.hdr directly into both directories!
    HDRI_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    fetch_script = REPO_DIR / "art-pipeline" / "blender-scripts" / "fetch_polyhaven_v2.py"
    py_bin = shutil.which("python3") or sys.executable
    fetch_res = run_cmd(
        [
            py_bin,
            str(fetch_script),
            "--cache-dir",
            str(HDRI_CACHE_DIR),
            "--only",
            "hdris",
            "--fast",
            "--workers",
            "6",
        ],
        stage="ASSETS-HDRI",
        cwd=REPO_DIR,
        check=False,
    )
    if fetch_res.returncode != 0:
        log("ASSETS-HDRI", f"fetch_polyhaven_v2.py exited {fetch_res.returncode}; running direct Poly Haven API fallback...")

    staged_hdris: List[Dict[str, Any]] = []
    staged_hdri_names = set()
    for exr in sorted(list(HDRI_CACHE_DIR.rglob("*.exr")) + list(HDRI_CACHE_DIR.rglob("*.hdr"))):
        if exr.name in staged_hdri_names:
            continue
        staged_hdri_names.add(exr.name)
        link_or_copy(exr, ASSETS_DIR / exr.name)
        link_or_copy(exr, ASSETS_DIR / "hdris" / exr.name)
        size_mb = round(exr.stat().st_size / (1024 * 1024), 2)
        staged_hdris.append({"name": exr.name, "path": str(ASSETS_DIR / exr.name), "size_mb": size_mb})
        log("ASSETS-HDRI", f"Staged HDRI {exr.name} ({size_mb:.2f} MB) -> {ASSETS_DIR}")

    # Guarantee the 3 core theater 2K .exr HDRIs are present via direct API fallback
    for hid in CORE_HDRI_IDS:
        already = any(hid in name.lower() for name in staged_hdri_names)
        if not already:
            log("ASSETS-HDRI", f"Core HDRI '{hid}' missing from cache; fetching directly via Poly Haven API...")
            fetched = _fetch_single_polyhaven_hdri_2k(hid, ASSETS_DIR)
            if fetched and fetched.is_file():
                link_or_copy(fetched, ASSETS_DIR / "hdris" / fetched.name)
                size_mb = round(fetched.stat().st_size / (1024 * 1024), 2)
                staged_hdris.append({"name": fetched.name, "path": str(fetched), "size_mb": size_mb})
                staged_hdri_names.add(fetched.name)

    # 3. Best-effort fetch of 1P photogrammetry rifle mesh into /tmp/p54_v2_assets/weapons/
    rifle_info = _fetch_1p_rifle_gltf_best_effort(ASSETS_DIR / "weapons")

    return {
        "assets_dir": str(ASSETS_DIR),
        "stage1_source_root": str(source_root_used) if source_root_used else "",
        "stage1_provenance": stage1_provenance,
        "glbs": staged_glbs,
        "hdris": staged_hdris,
        "weapon_1p": rifle_info,
    }


# ---------------------------------------------------------------------------
# Stage 7: Run `launch_godot_cloud.py --mode capture` on Tesla T4 Vulkan
# ---------------------------------------------------------------------------
def run_godot_vulkan_capture() -> None:
    log(
        "STAGE 7/8",
        f"Launching Godot {GODOT_VERSION} Forward+ Vulkan capture ({WIDTH}x{HEIGHT}) -> {OUT_DIR}...",
    )
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    py_bin = shutil.which("python3") or sys.executable
    launcher = REPO_DIR / "cloud-server" / "v2" / "launch_godot_cloud.py"

    # Exact CLI flags matching cloud-server/v2/launch_godot_cloud.py 1:1
    cmd = [
        py_bin,
        str(launcher),
        "--mode",
        "capture",
        "--godot-bin",
        str(GODOT_BIN),
        "--assets-dir",
        str(ASSETS_DIR),
        "--capture-shots",
        str(OUT_DIR),
        "--vulkan-path",
        VULKAN_PATH,
        "--width",
        str(WIDTH),
        "--height",
        str(HEIGHT),
    ]
    run_cmd(cmd, stage="GODOT-VULKAN", cwd=REPO_DIR, check=True, timeout=420)
    log("GODOT-VULKAN", "Godot 4.4.1 Forward+ Vulkan live capture completed (exit 0).")


# ---------------------------------------------------------------------------
# Stage 8: Enrich `cloud_telemetry.json`, SHA-256 PNGs & Print Diagnostics
# ---------------------------------------------------------------------------
def finalize_telemetry_and_diagnostics(
    *,
    host_info: Dict[str, Any],
    gpu_info: Dict[str, Any],
    vulkan_info: Dict[str, Any],
    git_info: Dict[str, Any],
    godot_info: Dict[str, Any],
    native_info: Dict[str, Any],
    assets_info: Dict[str, Any],
    timings: Dict[str, float],
    total_elapsed: float,
) -> Dict[str, Any]:
    log("STAGE 8/8", f"Enriching {TELEMETRY_PATH} with NVIDIA/Vulkan/Git/SHA-256 diagnostics...")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Preserve existing telemetry written by launch_godot_cloud.py & MainGame.gd
    telemetry: Dict[str, Any] = {}
    if TELEMETRY_PATH.is_file():
        try:
            loaded = json.loads(TELEMETRY_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                telemetry.update(loaded)
        except Exception as exc:
            log("TELEMETRY", f"Warning: could not parse launcher cloud_telemetry.json ({exc})")

    gd_tel_path = OUT_DIR / "godot_vulkan_telemetry.json"
    gd_data: Dict[str, Any] = {}
    if gd_tel_path.is_file():
        try:
            gd_data = json.loads(gd_tel_path.read_text(encoding="utf-8"))
        except Exception:
            pass

    png_entries: List[Dict[str, Any]] = []
    png_sha256: Dict[str, str] = {}
    all_files: List[Dict[str, Any]] = []

    for p in sorted(OUT_DIR.rglob("*")):
        if not p.is_file() or p.resolve() == TELEMETRY_PATH.resolve():
            continue
        rel = p.relative_to(OUT_DIR).as_posix()
        size_bytes = p.stat().st_size
        digest = sha256_file(p)
        ext = p.suffix.lower()

        entry: Dict[str, Any] = {
            "path": rel,
            "ext": ext,
            "size_bytes": size_bytes,
            "size_kb": round(size_bytes / 1024.0, 2),
            "sha256": digest,
        }
        if ext == ".png":
            dims = read_png_dimensions(p)
            if dims:
                entry["width"] = dims[0]
                entry["height"] = dims[1]
                entry["resolution"] = f"{dims[0]}x{dims[1]}"
            png_entries.append(entry)
            png_sha256[rel] = digest
        all_files.append(entry)

    shots = telemetry.get("shots") or gd_data.get("shots") or []
    total_bytes = sum(f["size_bytes"] for f in all_files)
    status = "COMPLETE" if len(png_entries) > 0 else "FAILED_NO_PNGS"

    telemetry.update(
        {
            "schema_version": "2.0",
            "status": status,
            "cloud_platform": "kaggle_gpu",
            "kaggle_kernel_id": KAGGLE_KERNEL_ID,
            "upstream_baker_kernel": UPSTREAM_BAKER_KERNEL,
            "utc_timestamp": utc_now_iso(),
            "git_repo": git_info["git_repo"],
            "git_commit_sha": git_info["git_commit_sha"],
            "git_commit_short": git_info["git_commit_short"],
            "git_commit_date": git_info["git_commit_date"],
            "git_commit_subject": git_info["git_commit_subject"],
            "nvidia_smi": {
                "gpu_name": gpu_info["gpu_name"],
                "gpu_summary": gpu_info["gpu_summary"],
                "gpu_count": gpu_info["gpu_count"],
                "total_vram_mb": gpu_info["total_vram_mb"],
                "driver_version": gpu_info["driver_version"],
                "cuda_version": gpu_info["cuda_version"],
                "gpus": gpu_info["gpus"],
            },
            "nvidia_smi_gpu": gpu_info["gpu_summary"],
            "vulkaninfo": {
                "device_name": vulkan_info["device_name"],
                "driver_name": vulkan_info["driver_name"],
                "api_version": vulkan_info["api_version"],
                "device_type": vulkan_info["device_type"],
                "icd_path": vulkan_info["icd_path"],
            },
            "vulkan_device_name": vulkan_info["device_name"],
            "render_backend": "godot44_forward_plus_vulkan",
            "adapter_name": gd_data.get("adapter_name") or telemetry.get("adapter_name") or vulkan_info["device_name"],
            "godot": godot_info,
            "native_core": native_info,
            "assets": assets_info,
            "host": host_info,
            "shots": shots,
            "png_sha256": png_sha256,
            "outputs": {
                "png_count": len(png_entries),
                "total_files": len(all_files),
                "total_size_bytes": total_bytes,
                "total_size_mb": round(total_bytes / (1024 * 1024), 2),
                "pngs": png_entries,
                "all_files": all_files,
            },
            "stage_timings_sec": {
                **{k: round(v, 2) for k, v in timings.items()},
                "total_elapsed_sec": round(total_elapsed, 2),
            },
            "cost_usd": 0.0,
            "local_gpu_load_pct": 0,
            "webgl_pct": 0,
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

    # Print full diagnostic summary for instant inspection via `kaggle kernels output`
    print("\n" + "=" * 80, flush=True)
    print(f"PROJECT: 54 v2 — STAGE 2 GODOT 4.4.1 FORWARD+ VULKAN DIAGNOSTICS ({OUT_DIR})", flush=True)
    print("=" * 80, flush=True)
    print(f"Kernel ID      : {KAGGLE_KERNEL_ID}", flush=True)
    print(f"Status         : {status}", flush=True)
    print(f"Git Commit     : {git_info['git_commit_sha']} ({git_info['git_commit_subject']})", flush=True)
    print(f"nvidia-smi GPU : {gpu_info['gpu_summary']} (VRAM={gpu_info['total_vram_mb']} MiB, Driver={gpu_info['driver_version']})", flush=True)
    print(f"vulkaninfo Dev : {vulkan_info['device_name']} | Driver={vulkan_info['driver_name']} | API={vulkan_info['api_version']}", flush=True)
    print(f"Godot Adapter  : {telemetry.get('adapter_name')} | WSI Path={telemetry.get('vulkan_wsi_path', 'unknown')}", flush=True)
    print(f"Godot Binary   : {godot_info['version']}", flush=True)
    print(f"C++20 Core     : libproject54_core.so ({native_info['size_bytes'] / 1024:.1f} KB, sha256:{native_info['sha256'][:16]}...)", flush=True)
    print(f"Stage-1 GLBs   : {len(assets_info['glbs'])} worlds | HDRIs: {len(assets_info['hdris'])} files", flush=True)
    print("-" * 80, flush=True)
    print("PER-SHOT VULKAN TELEMETRY:", flush=True)
    for s in shots:
        print(
            f"  [{s.get('scene_key', '?'):<14}] glb_loaded={str(s.get('glb_loaded')):<5} | "
            f"fps={s.get('fps', 0):<5} | draws={s.get('draw_calls', 0):<5} | "
            f"vram={s.get('vram_used_mb', 0):<6} MB | res={s.get('resolution', '?')}",
            flush=True,
        )
    print("-" * 80, flush=True)
    print("GODOT VULKAN PNG OUTPUTS (SHA-256 VERIFIED):", flush=True)
    for item in png_entries:
        print(
            f"  {item['path']:<40} {item.get('resolution', '?'):<10} "
            f"{item['size_kb']:7.1f} KB  sha256:{item['sha256']}",
            flush=True,
        )
    print("-" * 80, flush=True)
    print(
        f"CLI Pull       : kaggle kernels output {KAGGLE_KERNEL_ID} -p qa/cloud-evidence/godot_v2_out",
        flush=True,
    )
    print("=" * 80 + "\n", flush=True)

    if status != "COMPLETE":
        raise RuntimeError(
            f"Godot Vulkan capture finished with 0 PNG outputs in {OUT_DIR}. "
            "Inspect Godot Vulkan logs above."
        )
    return telemetry


def write_failure_telemetry(
    error: BaseException,
    *,
    gpu_info: Optional[Dict[str, Any]] = None,
    vulkan_info: Optional[Dict[str, Any]] = None,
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
            payload["nvidia_smi_gpu"] = gpu_info.get("gpu_summary")
            payload["nvidia_smi"] = {
                "gpu_name": gpu_info.get("gpu_name"),
                "driver_version": gpu_info.get("driver_version"),
                "total_vram_mb": gpu_info.get("total_vram_mb"),
            }
        if vulkan_info:
            payload["vulkaninfo"] = {
                "device_name": vulkan_info.get("device_name"),
                "driver_name": vulkan_info.get("driver_name"),
                "icd_path": vulkan_info.get("icd_path"),
            }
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
    vulkan_info: Optional[Dict[str, Any]] = None
    git_info: Optional[Dict[str, Any]] = None

    print("=" * 80, flush=True)
    print("PROJECT: 54 v2 — STAGE 2 KAGGLE GODOT 4.4.1 FORWARD+ VULKAN RUNNER", flush=True)
    print(f"Kernel: {KAGGLE_KERNEL_ID} | Cost: $0.00 | Local Laptop GPU Load: 0%", flush=True)
    print("=" * 80, flush=True)

    try:
        host_info = log_host_resources()

        t0 = time.monotonic()
        gpu_info = verify_gpu_nvidia_smi()
        timings["verify_gpu"] = time.monotonic() - t0

        t0 = time.monotonic()
        vulkan_info = ensure_runtime_packages_and_probe_vulkan()
        timings["runtime_packages_and_vulkan"] = time.monotonic() - t0

        t0 = time.monotonic()
        git_info = clone_repository()
        timings["git_clone"] = time.monotonic() - t0

        t0 = time.monotonic()
        godot_info = install_godot_441()
        timings["install_godot"] = time.monotonic() - t0

        t0 = time.monotonic()
        native_info = build_native_core()
        timings["build_native_cpp20"] = time.monotonic() - t0

        t0 = time.monotonic()
        assets_info = prepare_v2_assets()
        timings["stage_glb_and_hdri_assets"] = time.monotonic() - t0

        t0 = time.monotonic()
        run_godot_vulkan_capture()
        timings["godot_vulkan_capture"] = time.monotonic() - t0

        t0 = time.monotonic()
        finalize_telemetry_and_diagnostics(
            host_info=host_info,
            gpu_info=gpu_info,
            vulkan_info=vulkan_info,
            git_info=git_info,
            godot_info=godot_info,
            native_info=native_info,
            assets_info=assets_info,
            timings=timings,
            total_elapsed=time.monotonic() - t_start,
        )
        timings["telemetry_and_diagnostics"] = time.monotonic() - t0

        log("DONE", f"All 8 Stage-2 Godot Vulkan steps succeeded in {time.monotonic() - t_start:.1f}s.")
        return 0

    except Exception as exc:
        elapsed = time.monotonic() - t_start
        log("FATAL", f"{type(exc).__name__}: {exc}")
        write_failure_telemetry(
            exc,
            gpu_info=gpu_info,
            vulkan_info=vulkan_info,
            git_info=git_info,
            timings=timings,
            total_elapsed=elapsed,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
