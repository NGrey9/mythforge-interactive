#!/usr/bin/env python3
"""
Project: 54 v2 — Zero-Queue Kaggle Cloud CPU Single-Shot Render (Loop V2-6b Shot 3 + hanoi_1946_v2.glb)
Runs 100% on Kaggle Cloud CPU (4 vCPU / 30 GB RAM, $0.00 unlimited, 0% local laptop load, 0 GPU queue!).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

t0 = time.time()
REPO_URL = "https://github.com/NGrey9/mythforge-interactive.git"
REPO_DIR = Path("/tmp/project54")
BLENDER_DIR = Path("/tmp/blender42")
BLENDER_BIN = BLENDER_DIR / "blender"
CACHE_DIR = Path("/tmp/p54_v2_cache")
OUT_DIR = Path("/kaggle/working/v2_out")
OUT_DIR.mkdir(parents=True, exist_ok=True)

print(f"[KAGGLE-CPU] Host CPU={os.cpu_count()} | Starting Loop V2-6b Shot 3 (96 spp + hanoi_1946_v2.glb)", flush=True)

# 1. Shallow clone latest commit (3c0f31b+)
if REPO_DIR.exists():
    shutil.rmtree(REPO_DIR)
subprocess.run(["git", "clone", "--depth", "1", REPO_URL, str(REPO_DIR)], check=True)
sha = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=str(REPO_DIR), text=True).strip()
print(f"[KAGGLE-CPU] Git HEAD: {sha}", flush=True)

# 2. Download portable Blender 4.2.3 LTS into /tmp (zero /kaggle/working bloat)
if not BLENDER_BIN.is_file():
    BLENDER_DIR.mkdir(parents=True, exist_ok=True)
    archive = Path("/tmp/blender42.tar.xz")
    url = "https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz"
    print(f"[KAGGLE-CPU] Downloading Blender 4.2.3 LTS...", flush=True)
    urllib.request.urlretrieve(url, str(archive))
    subprocess.run(["tar", "-xf", str(archive), "--strip-components=1", "-C", str(BLENDER_DIR)], check=True)
    archive.unlink(missing_ok=True)
subprocess.run([str(BLENDER_BIN), "--version"], check=True)

# 3. Fetch Poly Haven CC0 + Blender Studio CC0 Human Base Meshes into /tmp
subprocess.run(
    [
        sys.executable,
        str(REPO_DIR / "art-pipeline" / "blender-scripts" / "fetch_polyhaven_v2.py"),
        "--cache-dir",
        str(CACHE_DIR),
        "--workers",
        "8",
    ],
    cwd=str(REPO_DIR),
    check=True,
)

# 4. Render Shot 3 (96 spp, 1280x720) + export compressed hanoi_1946_v2.glb
cmd = [
    str(BLENDER_BIN),
    "-b",
    "-t",
    str(os.cpu_count() or 4),
    "--python",
    str(REPO_DIR / "art-pipeline" / "blender-scripts" / "bake_v2_theaters_optix.py"),
    "--",
    "--cache",
    str(CACHE_DIR),
    "--out",
    str(OUT_DIR),
    "--samples",
    "96",
    "--width",
    "1280",
    "--height",
    "720",
    "--shots",
    "3",
]
print(f"[KAGGLE-CPU] Executing: {' '.join(cmd)}", flush=True)
subprocess.run(cmd, cwd=str(REPO_DIR), check=True)

# 5. Summary & checksums
summary = {
    "git_commit_sha": sha,
    "cloud_provider": "Kaggle Cloud CPU (4 vCPU / 30 GB RAM · $0.00 Unlimited · Zero Queue)",
    "local_gpu_load_pct": 0,
    "elapsed_sec": round(time.time() - t0, 1),
    "files": {},
}
for p in sorted(OUT_DIR.glob("*")):
    if p.is_file():
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        summary["files"][p.name] = {"bytes": p.stat().st_size, "sha256": h}
print(json.dumps(summary, indent=2), flush=True)
