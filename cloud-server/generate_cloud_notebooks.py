#!/usr/bin/env python3
"""Generates the two 100% sanctioned, zero-banned-tunnel $0.00 Cloud GPU playable notebooks:
  1. cloud-server/kaggle/project54_cloud_gpu_playable.ipynb (+ kernel-metadata.json)
     -> Official Kaggle GPU T4 x2 (32GB VRAM) interactive Jupyter ipywidgets + ipyevents viewport!
  2. cloud-server/colab/Project54_Colab_T4_Cloud_Playable.ipynb
     -> Official Google Colab Free T4 (16GB VRAM) FastAPI WebSocket + serve_kernel_port_as_iframe(8055)!
"""
import json
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parent


def _nb(cells):
    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.10.0"},
            "accelerator": "GPU",
        },
        "cells": cells,
    }


def _md(src):
    return {"cell_type": "markdown", "metadata": {}, "source": src if isinstance(src, list) else [src]}


def _code(src):
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": src if isinstance(src, list) else [src],
    }


def build_kaggle_notebook():
    out_dir = SERVER_DIR / "kaggle"
    out_dir.mkdir(parents=True, exist_ok=True)

    cells = [
        _md(
            "# Project: 54 — Cloud GPU Playable Server on Kaggle (`NVIDIA GPU T4 x2 · 32 GB VRAM · $0.00`)\n\n"
            "> **Zero Browser 3D / Zero Banned Tunnels / 100% Official Kaggle Interactive Notebook Protocol**\n"
            "> - **Native C++20 Simulation Core:** Compiled live from `src/gameplay/core/*.cpp` (`libproject54_core.so`)\n"
            "> - **Server GPU Renderer:** OpenGL Core via **NVIDIA EGL** (`4096x4096` PCSS Soft Shadows, `2K` Poly Haven CC0 Scans, 12-Step POM, Multi-Bounce SSGI, Wet-Mud SSR, 24-Step Shadowed Volumetric God-Rays, 4-Mip Dual-Kawase Optical Halation, Bodycam 1954 Raw Lens)\n"
            "> - **Interactive Play Inside Browser:** Streams live frames directly inside Kaggle's official Jupyter UI via `ipywidgets.Image` + `ipyevents` (100% compliant with Kaggle AUP — zero `ngrok`/`cloudflared` needed!).\n"
            "> - **Cost:** **`$0.00`** (`30 hrs/week` free GPU quota — remember to click **Stop Session** when done!).\n"
        ),
        _code(
            "# 1. Verify NVIDIA Tesla T4 x2 Cloud GPU & Clone Latest Project: 54 Repository\n"
            "import os, subprocess, pathlib\n"
            "os.environ['__EGL_VENDOR_LIBRARY_FILENAMES'] = '/usr/share/glvnd/egl_vendor.d/10_nvidia.json'\n"
            "print(subprocess.check_output(['nvidia-smi', '--query-gpu=name,memory.total,driver_version', '--format=csv'], text=True))\n\n"
            "REPO_DIR = pathlib.Path('/kaggle/working/project54')\n"
            "if not REPO_DIR.exists():\n"
            "    subprocess.run(['git', 'clone', '--depth', '1', 'https://github.com/NGrey9/mythforge-interactive.git', str(REPO_DIR)], check=True)\n"
            "else:\n"
            "    subprocess.run(['git', '-C', str(REPO_DIR), 'pull', '--ff-only'], check=True)\n"
            "print('[OK] Repo synced at', REPO_DIR)\n"
        ),
        _code(
            "# 2. Install Lightweight EGL/Widget Libraries & Compile Native C++20 libproject54_core.so\n"
            "import subprocess, sys, pathlib\n"
            "subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'moderngl', 'ipywidgets', 'ipyevents', 'opencv-python-headless'], check=True)\n"
            "subprocess.run([sys.executable, '/kaggle/working/project54/cloud-server/native/build_native.py'], check=True)\n"
            "print('[OK] Native C++20 libproject54_core.so compiled on Cloud Linux!')\n"
        ),
        _code(
            "# 3. Render Official High-Res 1920x1080 (4096 Shadow Map + 2K Poly Haven) Stills on NVIDIA T4\n"
            "# (Runs cleanly in BOTH Batch 'Save & Run All' and Interactive Notebook modes!)\n"
            "import sys, pathlib\n"
            "from PIL import Image\n"
            "from IPython.display import display\n"
            "sys.path.insert(0, '/kaggle/working/project54/cloud-server')\n"
            "from game_engine import Project54CloudSession\n\n"
            "OUT_DIR = pathlib.Path('/kaggle/working/project54_t4_renders')\n"
            "OUT_DIR.mkdir(parents=True, exist_ok=True)\n"
            "hd_sess = Project54CloudSession(width=1920, height=1080, cloud_high_res=True)\n"
            "print(f'CLOUD GPU ACTIVE: {hd_sess.renderer.gpu_renderer} | GL {hd_sess.renderer.gl_version} | Shadows {hd_sess.renderer.shadow_size}px')\n\n"
            "for fname, th, act in [\n"
            "    ('t4_1080p_hill_a1_act1_trench.png', 'hill_a1', 1),\n"
            "    ('t4_1080p_hanoi_1946_cqb.png', 'hanoi_1946', 1),\n"
            "    ('t4_1080p_hill_a1_act4_dawn.png', 'hill_a1', 4),\n"
            "]:\n"
            "    hd_sess.switch_theater(th, act)\n"
            "    for _ in range(18):\n"
            "        img, tel = hd_sess.step_and_render(0.033)\n"
            "    out_p = OUT_DIR / fname\n"
            "    Image.fromarray(img).save(out_p)\n"
            "    print(f'[SAVED 1080p T4] {fname} | {tel[\"render_ms\"]}ms ({tel[\"server_fps\"]} FPS) | EV100={tel[\"ev100\"]}')\n"
        ),
        _code(
            "# 4. INTERACTIVE LIVE CLOUD GPU PLAYABLE VIEWPORT (100% Official Kaggle Jupyter Stream!)\n"
            "# Run this cell interactively inside Kaggle -> click the viewport & play with WASD / Q / E / C / Z / R / H / B / Mouse!\n"
            "import os, threading, time\n"
            "import ipywidgets as widgets\n"
            "from ipyevents import Event\n"
            "from IPython.display import display\n\n"
            "IS_INTERACTIVE = (os.environ.get('KAGGLE_KERNEL_RUN_TYPE', 'Interactive') == 'Interactive')\n"
            "if not IS_INTERACTIVE:\n"
            "    print('[BATCH MODE] Skipping infinite interactive loop. Open this notebook in Kaggle Edit mode & Run Cell 4 to play live!')\n"
            "else:\n"
            "    play_sess = Project54CloudSession(width=960, height=540, cloud_high_res=True)\n"
            "    img_view = widgets.Image(format='jpeg', width=960, height=540)\n"
            "    hud_lbl = widgets.HTML('<b>Booting NVIDIA T4 Stream...</b>')\n"
            "    btn_hn = widgets.Button(description='1946 Ha Noi CQB', button_style='info')\n"
            "    btn_a1 = widgets.Button(description='A1 Hoi 1: Hao Dem')\n"
            "    btn_a4 = widgets.Button(description='A1 Hoi 4: Ham Ngam -> Binh Minh', button_style='warning')\n"
            "    btn_tnt = widgets.Button(description='No 960kg TNT [B]', button_style='danger')\n"
            "    btn_stop = widgets.Button(description='Stop Stream')\n"
            "    state = {'running': True, 'last_xy': None}\n\n"
            "    btn_hn.on_click(lambda _: play_sess.apply_input_message({'type': 'switch', 'theater': 'hanoi_1946', 'act': 1}))\n"
            "    btn_a1.on_click(lambda _: play_sess.apply_input_message({'type': 'switch', 'theater': 'hill_a1', 'act': 1}))\n"
            "    btn_a4.on_click(lambda _: play_sess.apply_input_message({'type': 'switch', 'theater': 'hill_a1', 'act': 4}))\n"
            "    btn_tnt.on_click(lambda _: play_sess.apply_input_message({'type': 'tnt'}))\n"
            "    btn_stop.on_click(lambda _: state.update(running=False))\n\n"
            "    controls = widgets.HBox([btn_hn, btn_a1, btn_a4, btn_tnt, btn_stop])\n"
            "    box = widgets.VBox([controls, img_view, hud_lbl])\n"
            "    display(box)\n\n"
            "    ev = Event(source=img_view, watched_events=['keydown', 'keyup', 'mousedown', 'mouseup', 'mousemove'])\n"
            "    def on_dom(e):\n"
            "        t = e.get('type')\n"
            "        if t in ('keydown', 'keyup'):\n"
            "            play_sess.apply_input_message({'type': 'key', 'code': e.get('code', ''), 'down': t == 'keydown'})\n"
            "        elif t in ('mousedown', 'mouseup'):\n"
            "            play_sess.apply_input_message({'type': 'mouse_btn', 'btn': e.get('button', 0), 'down': t == 'mousedown'})\n"
            "        elif t == 'mousemove':\n"
            "            xy = (e.get('offsetX', 0), e.get('offsetY', 0))\n"
            "            if state['last_xy'] is not None and e.get('buttons', 0) > 0:\n"
            "                dx = (xy[0] - state['last_xy'][0]) * 1.4\n"
            "                dy = (xy[1] - state['last_xy'][1]) * 1.4\n"
            "                play_sess.apply_input_message({'type': 'mouse_move', 'dx': dx, 'dy': dy})\n"
            "            state['last_xy'] = xy\n"
            "    ev.on_dom_event(on_dom)\n\n"
            "    def loop():\n"
            "        last = time.perf_counter()\n"
            "        while state['running']:\n"
            "            now = time.perf_counter()\n"
            "            dt = now - last\n"
            "            last = now\n"
            "            frame, tel = play_sess.step_and_render(dt)\n"
            "            img_view.value = play_sess.encode_jpeg(frame, quality=80)\n"
            "            hud_lbl.value = (\n"
            "                f\"<b>{tel['speaker']}:</b> {tel['callout']} | \"\n"
            "                f\"<code>GPU: {tel['gpu']} | {tel['render_ms']}ms ({tel['server_fps']} FPS) | \"\n"
            "                f\"Ammo {tel['ammo']}/{tel['mag_cap']} | EV100 {tel['ev100']}</code>\"\n"
            "            )\n"
            "            time.sleep(max(0.01, 0.045 - (time.perf_counter() - now)))\n"
            "    threading.Thread(target=loop, daemon=True).start()\n"
            "    print('[LIVE] Click viewport -> Drag mouse to aim & fire, WASD move, Q/E lean, C crouch, Z prone 360!')\n"
        ),
    ]

    nb_path = out_dir / "project54_cloud_gpu_playable.ipynb"
    nb_path.write_text(json.dumps(_nb(cells), indent=2, ensure_ascii=False), encoding="utf-8")

    meta = {
        "id": "nhannt910/project54-cloud-gpu-playable",
        "title": "Project 54 Cloud GPU Playable Server",
        "code_file": "project54_cloud_gpu_playable.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": True,
        "dataset_sources": [],
        "competition_sources": [],
        "kernel_sources": [],
        "model_sources": [],
    }
    (out_dir / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("[OK] Wrote Kaggle Playable Notebook & kernel-metadata.json ->", nb_path)


def build_colab_notebook():
    out_dir = SERVER_DIR / "colab"
    out_dir.mkdir(parents=True, exist_ok=True)

    cells = [
        _md(
            "# Project: 54 — Native Cloud GPU Streaming Server on Google Colab Free (`NVIDIA Tesla T4 16 GB · $0.00`)\n\n"
            "> **Full Pointer-Lock 1:1 FPS Controls + 60 FPS Binary WebSocket Stream + Zero Banned Tunnels!**\n"
            "> Uses Google's 100% official `google.colab.output.serve_kernel_port_as_iframe(8055)` to stream our native C++20 + OpenGL Deferred SSGI + Volumetric God-Rays Bodycam game directly from NVIDIA Tesla T4 to your Chrome browser with **0% WebGL / 0% local GPU load**.\n\n"
            "**Quick Start (2 Clicks):**\n"
            "1. Select **Runtime → Change runtime type → T4 GPU** (`$0.00`, no credit card).\n"
            "2. Click **Runtime → Run all** → wait ~25 seconds → click the embedded game screen and play!\n"
        ),
        _code(
            "# 1. Verify NVIDIA T4 GPU, Clone Project: 54 & Compile Native C++20 libproject54_core.so\n"
            "!nvidia-smi --query-gpu=name,memory.total --format=csv\n"
            "!rm -rf /content/project54 && git clone --depth 1 https://github.com/NGrey9/mythforge-interactive.git /content/project54\n"
            "!pip install -q moderngl fastapi uvicorn websockets opencv-python-headless pillow\n"
            "!python3 /content/project54/cloud-server/native/build_native.py\n"
        ),
        _code(
            "# 2. Launch Native C++20 + NVIDIA T4 EGL OpenGL Deferred SSGI Server & Open Live Browser Player\n"
            "import os, subprocess, time, urllib.request\n"
            "from google.colab import output\n\n"
            "env = os.environ.copy()\n"
            "env['__EGL_VENDOR_LIBRARY_FILENAMES'] = '/usr/share/glvnd/egl_vendor.d/10_nvidia.json'\n"
            "proc = subprocess.Popen(\n"
            "    ['python3', '/content/project54/cloud-server/server.py',\n"
            "     '--host', '127.0.0.1', '--port', '8055', '--width', '1280', '--height', '720', '--fps', '45', '--cloud-2k'],\n"
            "    env=env,\n"
            ")\n"
            "for _ in range(40):\n"
            "    try:\n"
            "        with urllib.request.urlopen('http://127.0.0.1:8055/health', timeout=1) as r:\n"
            "            print('[CLOUD SERVER READY]', r.read().decode())\n"
            "            break\n"
            "    except Exception:\n"
            "        time.sleep(0.5)\n\n"
            "# Official Google Colab Sanctioned Port Proxy (Full Pointer Lock + Binary WebSocket + WebAudio!)\n"
            "output.serve_kernel_port_as_iframe(8055, path='/', width='100%', height='720', cache_in_notebook=False)\n"
        ),
    ]

    nb_path = out_dir / "Project54_Colab_T4_Cloud_Playable.ipynb"
    nb_path.write_text(json.dumps(_nb(cells), indent=2, ensure_ascii=False), encoding="utf-8")
    print("[OK] Wrote Google Colab Free T4 Playable Notebook ->", nb_path)


if __name__ == "__main__":
    build_kaggle_notebook()
    build_colab_notebook()
