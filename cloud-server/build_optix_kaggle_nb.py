#!/usr/bin/env python3
"""Generates the self-reporting Dual-T4 Cycles OptiX Benchmark + Live Interactive Playable Notebook
for Kaggle Interactive GPU T4 x2 (32 GB VRAM, 80 RT Cores, $0.00)."""
import json
import shutil
from pathlib import Path

OUT_REPO = Path(__file__).resolve().parent / "kaggle" / "project54_optix_cloud_playable.ipynb"
OUT_UPLOAD = Path(r"C:\Users\nguye\.gemini\antigravity\brain\84bbf6e0-9176-49a5-a21f-891f244c6eb7\browser_sandbox\uploads\project54_optix_cloud_playable.ipynb")

CELL_1 = """# CELL 1: Sync Latest Project: 54 Cycles OptiX Engine + Compile Native C++20 + Render 3x 1280x720 Dual-T4 OptiX Hero Shots!
import json, pathlib, subprocess, sys, time, traceback
from IPython.display import display, Image as IPyImage

OUT_DIR = pathlib.Path('/kaggle/working/optix_renders')
OUT_DIR.mkdir(parents=True, exist_ok=True)
report = {'status': 'running', 'started_at': time.strftime('%Y-%m-%d %H:%M:%S')}

try:
    report['nvidia_smi'] = subprocess.check_output(
        ['nvidia-smi', '--query-gpu=name,memory.total,driver_version', '--format=csv'], text=True
    ).strip()
    print(report['nvidia_smi'])

    REPO = pathlib.Path('/kaggle/working/project54')
    if not REPO.exists():
        subprocess.run(['git', 'clone', '--depth', '1', 'https://github.com/NGrey9/mythforge-interactive.git', str(REPO)], check=True)
    else:
        subprocess.run(['git', '-C', str(REPO), 'pull', '--ff-only'], check=True)

    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'ipywidgets', 'ipyevents'], check=False)
    sys.path.insert(0, str(REPO / 'cloud-server'))
    import kaggle_optix_playable as kop

    t0 = time.perf_counter()
    imgs = kop.run_benchmark_optix_renders(str(OUT_DIR), width=1280, height=720, samples=48)
    report['benchmark_sec'] = round(time.perf_counter() - t0, 2)
    report['rendered_files'] = [p.name for p in imgs]
    report['status'] = 'ok'
    for p in imgs:
        print('=== DUAL-T4 CYCLES OPTIX RENDER:', p.name, '===')
        display(IPyImage(filename=str(p), width=900))
except Exception as exc:
    report['status'] = 'error'
    report['error'] = traceback.format_exc()
    print(report['error'])
finally:
    (OUT_DIR / 'render_report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('[DONE] Wrote', OUT_DIR / 'render_report.json')
"""

CELL_2 = """# CELL 2: LIVE INTERACTIVE PLAYABLE CLOUD GPU GAME (Dual NVIDIA T4 Cycles OptiX + Native C++20 Core!)
# Click buttons below OR click the game screen & use W/A/S/D, Arrow Keys, Q/E Lean, C Crouch, Z Prone, Space Fire, V ADS, B 960kg TNT, P 64-spp Refine!
import sys, pathlib
sys.path.insert(0, '/kaggle/working/project54/cloud-server')
import kaggle_optix_playable as kop

p54_session = kop.KaggleOptiXInteractiveSession(width=960, height=540, move_samples=14)
p54_session.launch_jupyter_ui()
"""

nb = {
    "nbformat": 4,
    "nbformat_minor": 5,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.10.0"},
        "accelerator": "GPU",
    },
    "cells": [
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "# Project: 54 — Dual NVIDIA T4 Cycles OptiX Ray-Traced Playable Cloud Server (`$0.00`)\n\n"
                "- **Engine:** Blender 4.2.3 LTS **Cycles OPTIX** (80 Hardware RT Cores + OptiX AI Denoiser + 2K Poly Haven Micro-Displacement + Volumetric Dawn/Flare God-Rays + Physical 16mm Bodycam Optics) + **Native C++20 `libproject54_core.so`**\n"
                "- **Playable Directly in Kaggle Browser Tab:** Zero local GPU load, zero banned tunnels, `$0.00`!\n"
            ],
        },
        {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": [CELL_1]},
        {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": [CELL_2]},
    ],
}

OUT_REPO.parent.mkdir(parents=True, exist_ok=True)
OUT_REPO.write_text(json.dumps(nb, indent=2, ensure_ascii=False), encoding="utf-8")
OUT_UPLOAD.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(OUT_REPO, OUT_UPLOAD)
print("[OK] Generated & staged upload:", OUT_UPLOAD)
