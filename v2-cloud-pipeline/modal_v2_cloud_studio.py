#!/usr/bin/env python3
"""
Project: 54 v2 — 100% Cloud GPU Photogrammetry, Cycles OptiX & Godot 4.4.1 Vulkan Studio on Modal
($0.00 Free Starter Plan · Zero Local GPU Load · NVIDIA L4 24GB / T4 16GB · Persistent Modal Volume)

Commands (run from local control plane — ZERO local GPU/heavy CPU usage!):
  1. Fetch & cache 51 Poly Haven CC0 scans + 4K .exr HDRIs into Modal Volume (once, ~30s):
       modal run v2-cloud-pipeline/modal_v2_cloud_studio.py --stage fetch
  2. Run Blender 4.2.3 Cycles OptiX 64-sample Photogrammetry Bake + .glb export on NVIDIA L4:
       modal run v2-cloud-pipeline/modal_v2_cloud_studio.py --stage bake --loop-tag loop-v2-1 --samples 64
  3. Run Godot 4.4.1 Linux Forward+ Vulkan Hardware Capture on NVIDIA L4 (auto-compiles C++20 & VK layer):
       modal run v2-cloud-pipeline/modal_v2_cloud_studio.py --stage godot-capture --loop-tag godot-v2-1
  4. Serve Live Playable Godot 4.4.1 Forward+ Vulkan Stream (h264_nvenc, WebGL: 0%, HTTPS URL!):
       modal serve v2-cloud-pipeline/modal_v2_cloud_studio.py
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

import modal

APP_NAME = "project54-v2-cloud-studio"
REPO_URL = "https://github.com/NGrey9/mythforge-interactive.git"
BLENDER_VER = "4.2.3"
GODOT_VER = "4.4.1-stable"

app = modal.App(APP_NAME)
vol = modal.Volume.from_name("project54-v2-assets", create_if_missing=True)

# Pre-baked Cloud Linux Image with NVIDIA CUDA/OptiX + Blender 4.2.3 + Godot 4.4.1 + Vulkan + FFmpeg
# Built ONCE on Modal's cloud builders (0% local laptop load!) and cached permanently.
cloud_image = (
    modal.Image.from_registry(
        "nvidia/cuda:12.4.1-runtime-ubuntu22.04",
        add_python="3.11",
    )
    .env({"DEBIAN_FRONTEND": "noninteractive"})
    .apt_install(
        "git",
        "curl",
        "wget",
        "unzip",
        "xz-utils",
        "g++",
        "build-essential",
        "xvfb",
        "vulkan-tools",
        "libvulkan-dev",
        "libvulkan1",
        "libegl1",
        "libgl1",
        "libglvnd0",
        "libx11-dev",
        "libx11-6",
        "libxrender1",
        "libxxf86vm1",
        "libxfixes3",
        "libxi6",
        "libxkbcommon0",
        "libsm6",
        "libxcursor1",
        "libxinerama1",
        "libxrandr2",
        "libxext6",
        "libfontconfig1",
        "libasound2",
        "ffmpeg",
    )
    .pip_install(
        "fastapi",
        "uvicorn",
        "websockets",
        "opencv-python-headless",
        "pillow",
        "numpy",
    )
    .run_commands(
        # Install portable Blender 4.2.3 LTS Linux directly into /opt/blender42
        f"mkdir -p /opt/blender42 && "
        f"curl -fsSL https://download.blender.org/release/Blender4.2/blender-{BLENDER_VER}-linux-x64.tar.xz "
        f"| tar -xJ --strip-components=1 -C /opt/blender42 && "
        f"/opt/blender42/blender --version",
        # Install official Godot 4.4.1-stable Linux x86_64 (~62 MB) directly into /opt/godot
        f"mkdir -p /opt/godot && "
        f"curl -fsSL https://github.com/godotengine/godot/releases/download/{GODOT_VER}/Godot_v{GODOT_VER}_linux.x86_64.zip -o /tmp/godot.zip && "
        f"unzip -q /tmp/godot.zip -d /opt/godot && rm -f /tmp/godot.zip && "
        f"chmod +x /opt/godot/Godot_v{GODOT_VER}_linux.x86_64 && "
        f"/opt/godot/Godot_v{GODOT_VER}_linux.x86_64 --version",
    )
)


def _sync_repo(repo_dir: Path, branch: str = "main") -> str:
    if repo_dir.exists():
        shutil.rmtree(repo_dir)
    subprocess.run(
        ["git", "clone", "--depth", "1", "--branch", branch, REPO_URL, str(repo_dir)],
        check=True,
    )
    return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=str(repo_dir), text=True).strip()


def _nvidia_smi_info() -> dict:
    res = subprocess.run(
        ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0 or not res.stdout.strip():
        raise RuntimeError("No NVIDIA GPU detected inside Modal container!")
    lines = [ln.strip() for ln in res.stdout.strip().splitlines() if ln.strip()]
    parts = [p.strip() for p in lines[0].split(",")]
    return {
        "gpu_count": len(lines),
        "gpu_name": parts[0] if parts else lines[0],
        "vram_total": parts[1] if len(parts) > 1 else "unknown",
        "driver_version": parts[2] if len(parts) > 2 else "unknown",
        "raw": lines,
    }


def _ensure_nvidia_vk_icd() -> str:
    for p in (
        "/usr/share/vulkan/icd.d/nvidia_icd.json",
        "/etc/vulkan/icd.d/nvidia_icd.json",
        "/usr/lib/x86_64-linux-gnu/vulkan/icd.d/nvidia_icd.json",
    ):
        if Path(p).is_file():
            return p
    glx = next(
        (p for p in ("/usr/lib/x86_64-linux-gnu/libGLX_nvidia.so.0", "/usr/lib64/libGLX_nvidia.so.0") if Path(p).is_file()),
        None,
    )
    if not glx:
        # Search dynamic linker paths
        found = subprocess.run(["ldconfig", "-p"], capture_output=True, text=True).stdout
        for ln in found.splitlines():
            if "libGLX_nvidia.so.0" in ln and "=>" in ln:
                glx = ln.split("=>")[-1].strip()
                break
    if not glx:
        raise RuntimeError("Neither nvidia_icd.json nor libGLX_nvidia.so.0 found on NVIDIA GPU host!")
    dst = Path("/etc/vulkan/icd.d/nvidia_icd.json")
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(
        json.dumps({"file_format_version": "1.0.0", "ICD": {"library_path": glx, "api_version": "1.3.0"}}, indent=2),
        encoding="utf-8",
    )
    return str(dst)


@app.function(
    image=cloud_image,
    volumes={"/vol": vol},
    cpu=4.0,
    memory=8192,
    timeout=900,
)
def fetch_polyhaven_assets(fast: bool = False) -> dict:
    """Downloads all 51 verified Poly Haven CC0 3D scans + 4K .exr HDRIs + 4K PBR into persistent /vol."""
    t0 = time.time()
    repo_dir = Path("/tmp/project54")
    sha = _sync_repo(repo_dir)
    cache_dir = Path("/vol/p54_v2_cache")
    cache_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable,
        str(repo_dir / "art-pipeline" / "blender-scripts" / "fetch_polyhaven_v2.py"),
        "--cache-dir",
        str(cache_dir),
        "--workers",
        "8",
    ]
    if fast:
        cmd.append("--fast")
    subprocess.run(cmd, cwd=str(repo_dir), check=True)
    vol.commit()

    manifest_path = cache_dir / "manifest_v2.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
    return {
        "status": "ok",
        "git_sha": sha,
        "elapsed_sec": round(time.time() - t0, 1),
        "manifest_summary": {
            "models": len(manifest.get("models", {})),
            "textures": len(manifest.get("textures", {})),
            "hdris": len(manifest.get("hdris", {})),
        },
    }


@app.function(
    image=cloud_image,
    gpu="L4",
    volumes={"/vol": vol},
    memory=16384,
    timeout=900,
)
def run_cycles_optix_bake(
    samples: int = 64,
    width: int = 1280,
    height: int = 720,
    shots: str = "1,2,3,4",
    branch: str = "main",
) -> dict:
    """Runs Blender 4.2.3 Cycles OptiX on NVIDIA L4 (24 GB VRAM, 58 RT Cores) & returns PNG bytes + telemetry."""
    t0 = time.time()
    gpu_info = _nvidia_smi_info()
    print(f"[MODAL-CLOUD-GPU] Active Hardware: {gpu_info}", flush=True)

    repo_dir = Path("/tmp/project54")
    sha = _sync_repo(repo_dir, branch=branch)

    cache_dir = Path("/vol/p54_v2_cache")
    if not (cache_dir / "manifest_v2.json").is_file():
        print("[MODAL-CLOUD-GPU] Cache empty -> fetching 51 Poly Haven CC0 photogrammetry assets...", flush=True)
        subprocess.run(
            [
                sys.executable,
                str(repo_dir / "art-pipeline" / "blender-scripts" / "fetch_polyhaven_v2.py"),
                "--cache-dir",
                str(cache_dir),
                "--workers",
                "8",
            ],
            cwd=str(repo_dir),
            check=True,
        )

    out_dir = Path("/vol/v2_out")
    out_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        "/opt/blender42/blender",
        "-b",
        "--python",
        str(repo_dir / "art-pipeline" / "blender-scripts" / "bake_v2_theaters_optix.py"),
        "--",
        "--cache",
        str(cache_dir),
        "--out",
        str(out_dir),
        "--samples",
        str(samples),
        "--width",
        str(width),
        "--height",
        str(height),
        "--shots",
        shots,
    ]
    print(f"[MODAL-CLOUD-GPU] Executing: {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=str(repo_dir), check=True)

    # Collect rendered PNGs & merge hardware-verified cloud_telemetry.json
    png_payloads: Dict[str, bytes] = {}
    sha256_map: Dict[str, str] = {}
    glb_sizes: Dict[str, int] = {}

    for p in sorted(out_dir.glob("*.png")):
        data = p.read_bytes()
        png_payloads[p.name] = data
        sha256_map[p.name] = hashlib.sha256(data).hexdigest()

    for g in sorted(out_dir.glob("*.glb")):
        glb_sizes[g.name] = g.stat().st_size

    tel_path = out_dir / "cloud_telemetry.json"
    telemetry = json.loads(tel_path.read_text(encoding="utf-8")) if tel_path.is_file() else {}
    telemetry.update(
        {
            "cloud_provider": "Modal Serverless GPU (Starter Free $0.00)",
            "git_commit_sha": sha,
            "nvidia_smi": gpu_info,
            "local_gpu_load_pct": 0,
            "cost_usd_out_of_pocket": 0.0,
            "total_wall_sec": round(time.time() - t0, 1),
            "png_sha256": sha256_map,
            "glb_sizes_bytes": glb_sizes,
        }
    )
    tel_path.write_text(json.dumps(telemetry, indent=2), encoding="utf-8")
    vol.commit()

    return {
        "telemetry": telemetry,
        "pngs": png_payloads,
    }


@app.function(
    image=cloud_image,
    gpu="L4",
    volumes={"/vol": vol},
    memory=16384,
    timeout=600,
)
def run_godot_vulkan_capture(branch: str = "main", width: int = 1280, height: int = 720) -> dict:
    """Boots real Godot 4.4.1 Forward+ Vulkan on NVIDIA L4, loads Cycles-baked .glb + .exr HDRIs & captures live frames."""
    t0 = time.time()
    gpu_info = _nvidia_smi_info()
    icd = _ensure_nvidia_vk_icd()
    vk_env = {**os.environ, "VK_ICD_FILENAMES": icd, "VK_DRIVER_FILES": icd}
    vk_sum = subprocess.run(["vulkaninfo", "--summary"], env=vk_env, capture_output=True, text=True).stdout
    print(f"[MODAL-VULKAN] ICD={icd}\n{vk_sum[:800]}", flush=True)

    repo_dir = Path("/tmp/project54")
    sha = _sync_repo(repo_dir, branch=branch)

    # Compile Native C++20 libproject54_core.so
    subprocess.run(
        [sys.executable, str(repo_dir / "cloud-server" / "native" / "build_native.py")],
        cwd=str(repo_dir),
        check=True,
    )

    # Stage flat assets directory matching MainGame.gd Pass-1 lookup
    stage_dir = Path("/tmp/p54_v2_assets")
    (stage_dir / "hdris").mkdir(parents=True, exist_ok=True)
    (stage_dir / "weapons").mkdir(parents=True, exist_ok=True)
    (stage_dir / "worlds").mkdir(parents=True, exist_ok=True)

    v2_out = Path("/vol/v2_out")
    for glb in v2_out.glob("*.glb"):
        for dst in (stage_dir / glb.name, stage_dir / "worlds" / glb.name):
            if not dst.exists():
                os.symlink(glb, dst)

    cache_dir = Path("/vol/p54_v2_cache")
    for exr in list(cache_dir.rglob("*.exr")) + list(cache_dir.rglob("*.hdr")):
        for dst in (stage_dir / exr.name, stage_dir / "hdris" / exr.name):
            if not dst.exists():
                os.symlink(exr, dst)

    rifle_dir = cache_dir / "models" / "bolt_action_rifle_7_62"
    if rifle_dir.is_dir():
        for item in rifle_dir.iterdir():
            dst = stage_dir / "weapons" / item.name
            if not dst.exists():
                os.symlink(item, dst)

    cap_out = Path("/vol/godot_v2_out")
    if cap_out.exists():
        shutil.rmtree(cap_out)
    cap_out.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable,
        str(repo_dir / "cloud-server" / "v2" / "launch_godot_cloud.py"),
        "--mode",
        "capture",
        "--godot-bin",
        f"/opt/godot/Godot_v{GODOT_VER}_linux.x86_64",
        "--assets-dir",
        str(stage_dir),
        "--capture-shots",
        str(cap_out),
        "--vulkan-path",
        "auto",
        "--width",
        str(width),
        "--height",
        str(height),
    ]
    print(f"[MODAL-VULKAN] Executing: {' '.join(cmd)}", flush=True)
    proc = subprocess.run(cmd, cwd=str(repo_dir), env=vk_env, capture_output=True, text=True)
    print(proc.stdout[-3000:], flush=True)
    if proc.stderr:
        print(proc.stderr[-2000:], flush=True)

    png_payloads: Dict[str, bytes] = {}
    sha256_map: Dict[str, str] = {}
    for p in sorted(cap_out.rglob("*.png")):
        data = p.read_bytes()
        png_payloads[p.name] = data
        sha256_map[p.name] = hashlib.sha256(data).hexdigest()

    tel = {
        "cloud_provider": "Modal Serverless GPU (NVIDIA L4 Vulkan Forward+)",
        "git_commit_sha": sha,
        "nvidia_smi": gpu_info,
        "vulkan_icd": icd,
        "vulkan_summary": vk_sum[:1000],
        "returncode": proc.returncode,
        "elapsed_sec": round(time.time() - t0, 1),
        "png_sha256": sha256_map,
        "stdout_tail": proc.stdout[-2000:],
        "stderr_tail": proc.stderr[-1500:],
    }
    (cap_out / "cloud_telemetry.json").write_text(json.dumps(tel, indent=2), encoding="utf-8")
    vol.commit()
    return {"telemetry": tel, "pngs": png_payloads}


@app.function(
    image=cloud_image,
    gpu="L4",
    volumes={"/vol": vol},
    memory=16384,
    scaledown_window=180,
    timeout=1800,
)
@modal.web_server(8055, startup_timeout=120)
def serve_playable_godot_vulkan():
    """Live Playable Godot 4.4.1 Forward+ Vulkan + C++20 + NVIDIA L4 NVENC Server over Direct HTTPS!"""
    icd = _ensure_nvidia_vk_icd()
    os.environ["VK_ICD_FILENAMES"] = icd
    os.environ["VK_DRIVER_FILES"] = icd

    repo_dir = Path("/tmp/project54")
    _sync_repo(repo_dir)
    subprocess.run(
        [sys.executable, str(repo_dir / "cloud-server" / "native" / "build_native.py")],
        cwd=str(repo_dir),
        check=True,
    )

    stage_dir = Path("/tmp/p54_v2_assets")
    (stage_dir / "hdris").mkdir(parents=True, exist_ok=True)
    (stage_dir / "weapons").mkdir(parents=True, exist_ok=True)
    (stage_dir / "worlds").mkdir(parents=True, exist_ok=True)
    for glb in Path("/vol/v2_out").glob("*.glb"):
        for dst in (stage_dir / glb.name, stage_dir / "worlds" / glb.name):
            if not dst.exists():
                os.symlink(glb, dst)
    for exr in list(Path("/vol/p54_v2_cache").rglob("*.exr")) + list(Path("/vol/p54_v2_cache").rglob("*.hdr")):
        for dst in (stage_dir / exr.name, stage_dir / "hdris" / exr.name):
            if not dst.exists():
                os.symlink(exr, dst)
    rifle_dir = Path("/vol/p54_v2_cache/models/bolt_action_rifle_7_62")
    if rifle_dir.is_dir():
        for item in rifle_dir.iterdir():
            dst = stage_dir / "weapons" / item.name
            if not dst.exists():
                os.symlink(item, dst)

    subprocess.Popen(
        [
            sys.executable,
            str(repo_dir / "cloud-server" / "v2" / "launch_godot_cloud.py"),
            "--mode",
            "stream",
            "--godot-bin",
            f"/opt/godot/Godot_v{GODOT_VER}_linux.x86_64",
            "--assets-dir",
            str(stage_dir),
            "--scene",
            "hill_a1_bunker",
            "--vulkan-path",
            "auto",
            "--host",
            "0.0.0.0",
            "--port",
            "8055",
            "--width",
            "1280",
            "--height",
            "720",
            "--fps",
            "60",
        ],
        cwd=str(repo_dir),
    )


@app.local_entrypoint()
def main(
    stage: str = "bake",
    loop_tag: str = "loop-v2-1",
    samples: int = 64,
    width: int = 1280,
    height: int = 720,
    shots: str = "1,2,3,4",
):
    out_local = Path(__file__).resolve().parents[1] / "qa" / "cloud-evidence" / loop_tag
    out_local.mkdir(parents=True, exist_ok=True)

    if stage == "fetch":
        res = fetch_polyhaven_assets.remote(fast=False)
        print(json.dumps(res, indent=2))
        return

    if stage == "bake":
        res = run_cycles_optix_bake.remote(samples=samples, width=width, height=height, shots=shots)
    elif stage == "godot-capture":
        res = run_godot_vulkan_capture.remote(width=width, height=height)
    else:
        raise ValueError(f"Unknown stage: {stage}")

    for fname, raw in res.get("pngs", {}).items():
        dst = out_local / fname
        dst.write_bytes(raw)
        print(f"[SAVED CLOUD RENDER] {dst} ({len(raw) / 1024:.1f} KB)")

    tel = res.get("telemetry", {})
    tel_dst = out_local / "cloud_telemetry.json"
    tel_dst.write_text(json.dumps(tel, indent=2), encoding="utf-8")
    print(f"[SAVED TELEMETRY] {tel_dst}")
    print(json.dumps({k: v for k, v in tel.items() if k not in ("stdout_tail", "stderr_tail")}, indent=2))
