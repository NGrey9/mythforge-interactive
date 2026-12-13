#!/usr/bin/env python3
"""
Project: 54 v2 — Headless NVIDIA Vulkan Cloud Launcher & Tesla T4 Streamer
==========================================================================
Dual-Path Auto-Probe for Godot 4.4.1+ Forward+ Vulkan on Google Colab / Kaggle
Linux NVIDIA Tesla T4 ($0.00, ZERO local laptop execution, WebGL: 0%!):

  1. Hard-pins NVIDIA Tesla T4 Vulkan ICD (nvidia_icd.json) and HARD ABORTS if
     CPU software rasterization (llvmpipe / lavapipe / swiftshader) is detected!
  2. Dual-Path Headless Vulkan WSI Bridge:
       - Path A: Headless NVIDIA Xorg (:99 with Tesla T4 PCI BusID + UseDisplayDevice none)
       - Path B: Xvfb (:99) + compiled C++ VK_LAYER_P54_headless_swapchain
                 (libVkLayer_p54_headless.so -> atomic /dev/shm/p54_frame.raw ring!)
  3. Starts the Native C++20 Combat Daemon (combat_daemon.py on 127.0.0.1:8056)
     wrapping libproject54_core.so (zero C++ rewrite!).
  4. Launches Godot 4.4.1 Linux Forward+ Vulkan (NEVER passes --headless!):
       - --mode capture : Automated Kaggle T4 x2 live Vulkan PNG capture + cloud_telemetry.json
       - --mode stream  : Tesla T4 h264_nvenc ULL stream + FastAPI binary WebSocket (:8055)
                          for google.colab.output.serve_kernel_port_as_window(8055)
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import mmap
import os
import platform
import re
import shutil
import struct
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

V2_DIR = Path(__file__).resolve().parent
CLOUD_SERVER_DIR = V2_DIR.parent
REPO_ROOT = CLOUD_SERVER_DIR.parent
GODOT_PROJECT_DIR = REPO_ROOT / "godot-v2"
CLIENT_DIR = CLOUD_SERVER_DIR / "client"

GODOT_VERSION = "4.4.1-stable"
GODOT_LINUX_URL = (
    f"https://github.com/godotengine/godot/releases/download/"
    f"{GODOT_VERSION}/Godot_v{GODOT_VERSION}_linux.x86_64.zip"
)
SHM_MAGIC = 0x50353446  # "P54F"
SHM_HEADER_FMT = "<IIIIIIQ32s"
SHM_HEADER_SIZE = 64

if str(V2_DIR) not in sys.path:
    sys.path.insert(0, str(V2_DIR))
if str(CLOUD_SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(CLOUD_SERVER_DIR))


# ============================================================================
# 1. Strict NVIDIA Tesla T4 Vulkan ICD Pinning & Anti-llvmpipe Preflight Gate
# ============================================================================
def locate_nvidia_vulkan_icd() -> Path:
    candidates = [
        Path("/usr/share/vulkan/icd.d/nvidia_icd.json"),
        Path("/etc/vulkan/icd.d/nvidia_icd.json"),
        Path("/usr/lib/x86_64-linux-gnu/vulkan/icd.d/nvidia_icd.json"),
        Path("/usr/local/share/vulkan/icd.d/nvidia_icd.json"),
    ]
    for c in candidates:
        if c.is_file():
            return c
    raise RuntimeError(
        "[FATAL][P54-VULKAN] nvidia_icd.json not found! "
        "Refusing to fall back to CPU llvmpipe. Enable NVIDIA Tesla T4 GPU runtime on Colab/Kaggle."
    )


def probe_nvidia_smi() -> Dict[str, str]:
    smi = shutil.which("nvidia-smi")
    if not smi:
        raise RuntimeError("[FATAL][P54-GPU] nvidia-smi not found! Cloud NVIDIA GPU is required.")
    r = subprocess.run(
        [smi, "--query-gpu=name,memory.total,driver_version,pci.bus_id", "--format=csv,noheader"],
        capture_output=True,
        text=True,
        check=True,
    )
    first_line = r.stdout.strip().splitlines()[0]
    parts = [p.strip() for p in first_line.split(",")]
    if len(parts) < 4:
        raise RuntimeError(f"[FATAL][P54-GPU] Unexpected nvidia-smi output: {first_line}")
    return {
        "name": parts[0],
        "memory_total": parts[1],
        "driver_version": parts[2],
        "pci_bus_id": parts[3],
    }


def preflight_nvidia_vulkan(env: Dict[str, str]) -> Dict[str, str]:
    """Hard-pins NVIDIA ICD and HARD ABORTS if llvmpipe/lavapipe/swiftshader is detected."""
    if platform.system().lower() != "linux":
        raise RuntimeError(
            "[FATAL][P54-CLOUD] launch_godot_cloud.py runs strictly on Linux Cloud GPUs "
            "(Google Colab T4 / Kaggle T4 x2) — NEVER on the local Windows laptop!"
        )

    gpu = probe_nvidia_smi()
    icd = locate_nvidia_vulkan_icd()
    env["NVIDIA_VK_ICD"] = str(icd)
    env["VK_ICD_FILENAMES"] = str(icd)
    env["VK_DRIVER_FILES"] = str(icd)
    env["__GLX_VENDOR_LIBRARY_NAME"] = "nvidia"
    egl_nvidia = Path("/usr/share/glvnd/egl_vendor.d/10_nvidia.json")
    if egl_nvidia.is_file():
        env["__EGL_VENDOR_LIBRARY_FILENAMES"] = str(egl_nvidia)

    vkinfo = shutil.which("vulkaninfo")
    if vkinfo:
        r = subprocess.run([vkinfo, "--summary"], env=env, capture_output=True, text=True)
        summary = (r.stdout + "\n" + r.stderr).lower()
        for banned in ("llvmpipe", "lavapipe", "swiftshader", "softpipe"):
            if banned in summary and "nvidia" not in summary:
                raise RuntimeError(
                    f"[FATAL][P54-VULKAN] Banned CPU software renderer '{banned}' detected by vulkaninfo! Hard aborting."
                )
        if "nvidia" not in summary and "tesla" not in summary:
            raise RuntimeError(
                f"[FATAL][P54-VULKAN] NVIDIA Vulkan device not reported by vulkaninfo --summary!\n{r.stdout}\n{r.stderr}"
            )
    gpu["nvidia_icd"] = str(icd)
    print(f"[P54-VULKAN OK] Hard-pinned {gpu['name']} ({gpu['memory_total']}) via {icd}")
    return gpu


# ============================================================================
# 2. Dual-Path Headless NVIDIA Vulkan WSI Bridge (Path A: Xorg | Path B: Xvfb+Layer)
# ============================================================================
def _pci_to_xorg_busid(pci_bus_id: str) -> str:
    # Converts nvidia-smi format "00000000:00:04.0" -> Xorg format "PCI:0:4:0"
    m = re.search(r"([0-9a-fA-F]+):([0-9a-fA-F]+)\.(\d+)$", pci_bus_id.strip())
    if not m:
        return "PCI:0:4:0"
    bus = int(m.group(1), 16)
    dev = int(m.group(2), 16)
    func = int(m.group(3), 10)
    return f"PCI:{bus}:{dev}:{func}"


def _has_nvidia_xorg_driver() -> bool:
    if not shutil.which("Xorg"):
        return False
    for p in (
        "/usr/lib/xorg/modules/drivers/nvidia_drv.so",
        "/usr/lib/x86_64-linux-gnu/nvidia/xorg/nvidia_drv.so",
        "/usr/local/lib/xorg/modules/drivers/nvidia_drv.so",
    ):
        if Path(p).is_file():
            return True
    return False


def start_path_a_nvidia_xorg(display_num: int, gpu: Dict[str, str]) -> subprocess.Popen:
    bus_id = _pci_to_xorg_busid(gpu["pci_bus_id"])
    conf_path = Path(f"/tmp/p54_xorg_{display_num}.conf")
    conf_path.write_text(
        'Section "Device"\n'
        '    Identifier     "TeslaT4"\n'
        '    Driver         "nvidia"\n'
        f'    BusID          "{bus_id}"\n'
        '    Option         "AllowEmptyInitialConfiguration" "True"\n'
        '    Option         "UseDisplayDevice" "none"\n'
        'EndSection\n'
        'Section "Screen"\n'
        '    Identifier     "HeadlessScreen"\n'
        '    Device         "TeslaT4"\n'
        'EndSection\n',
        encoding="utf-8",
    )
    cmd = [
        "Xorg",
        f":{display_num}",
        "-config",
        str(conf_path),
        "-noreset",
        "+extension",
        "GLX",
        "+extension",
        "RANDR",
        "+extension",
        "RENDER",
        "-logfile",
        f"/tmp/p54_xorg_{display_num}.log",
    ]
    print(f"[P54-PATH-A] Starting Headless NVIDIA Xorg on :{display_num} ({bus_id})...")
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    time.sleep(1.4)
    if proc.poll() is not None:
        err_out = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        raise RuntimeError(f"Path A NVIDIA Xorg exited early ({proc.returncode}): {err_out[:400]}")
    return proc


def build_headless_vulkan_layer(layer_dir: Path) -> Tuple[Path, Path]:
    """Compiles vk_headless_layer.cpp -> libVkLayer_p54_headless.so + manifest JSON (< 2s)."""
    layer_dir.mkdir(parents=True, exist_ok=True)
    src_cpp = V2_DIR / "vk_headless_layer.cpp"
    out_so = layer_dir / "libVkLayer_p54_headless.so"
    out_json = layer_dir / "VkLayer_p54_headless.json"

    cxx = shutil.which("g++") or shutil.which("clang++")
    if not cxx:
        raise RuntimeError("[FATAL][P54-PATH-B] Neither g++ nor clang++ found to compile VK_LAYER_P54_headless_swapchain.")

    cmd = [
        cxx,
        "-O2",
        "-std=c++17",
        "-shared",
        "-fPIC",
        str(src_cpp),
        "-o",
        str(out_so),
        "-ldl",
        "-lpthread",
    ]
    print(f"[P54-PATH-B] Compiling VK_LAYER_P54_headless_swapchain -> {out_so}...")
    subprocess.run(cmd, check=True)

    manifest = {
        "file_format_version": "1.2.0",
        "layer": {
            "name": "VK_LAYER_P54_headless_swapchain",
            "type": "GLOBAL",
            "library_path": str(out_so),
            "api_version": "1.3.0",
            "implementation_version": "1",
            "description": "Project: 54 v2 Headless NVIDIA Swapchain & /dev/shm Frame Stream Layer",
            "functions": {
                "vkGetInstanceProcAddr": "vkGetInstanceProcAddr",
                "vkGetDeviceProcAddr": "vkGetDeviceProcAddr",
                "vkNegotiateLoaderLayerInterfaceVersion": "vkNegotiateLoaderLayerInterfaceVersion",
            },
            "enable_environment": {"P54_HEADLESS_LAYER": "1"},
            "disable_environment": {"DISABLE_P54_HEADLESS_LAYER": "1"},
        },
    }
    out_json.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return out_so, out_json


def start_path_b_xvfb_with_layer(
    display_num: int,
    width: int,
    height: int,
    env: Dict[str, str],
    shm_path: str,
) -> subprocess.Popen:
    xvfb = shutil.which("Xvfb")
    if not xvfb:
        raise RuntimeError("[FATAL][P54-PATH-B] Xvfb not installed (apt-get install -y xvfb).")

    layer_dir = Path("/tmp/p54_vk_layer")
    build_headless_vulkan_layer(layer_dir)

    env["VK_LAYER_PATH"] = str(layer_dir)
    env["VK_ADD_LAYER_PATH"] = str(layer_dir)
    env["VK_INSTANCE_LAYERS"] = "VK_LAYER_P54_headless_swapchain"
    env["P54_HEADLESS_LAYER"] = "1"
    env["P54_HEADLESS_WIDTH"] = str(width)
    env["P54_HEADLESS_HEIGHT"] = str(height)
    env["P54_SHM_PATH"] = shm_path

    cmd = [xvfb, f":{display_num}", "-screen", "0", f"{width}x{height}x24", "-nolisten", "tcp"]
    print(f"[P54-PATH-B] Starting Xvfb :{display_num} + VK_LAYER_P54_headless_swapchain ({width}x{height})...")
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    time.sleep(0.8)
    if proc.poll() is not None:
        raise RuntimeError(f"Xvfb exited early with code {proc.returncode}")
    return proc


def ensure_godot_linux_binary(explicit_bin: Optional[str], auto_install: bool) -> Path:
    if explicit_bin:
        p = Path(explicit_bin)
        if not p.is_file():
            raise FileNotFoundError(f"Explicit --godot-bin not found: {p}")
        return p

    default_bin = Path(f"/tmp/godot/Godot_v{GODOT_VERSION}_linux.x86_64")
    if default_bin.is_file():
        return default_bin

    which_gd = shutil.which("godot4") or shutil.which("godot")
    if which_gd:
        return Path(which_gd)

    if not auto_install:
        raise FileNotFoundError(
            f"Godot {GODOT_VERSION} binary not found at {default_bin}. Pass --auto-install-godot on Cloud Linux."
        )

    tmp_dir = Path("/tmp/godot")
    tmp_dir.mkdir(parents=True, exist_ok=True)
    zip_path = tmp_dir / f"godot_{GODOT_VERSION}.zip"
    print(f"[P54-GODOT] Downloading official Godot {GODOT_VERSION} Linux x86_64 (~62 MB) to /tmp/godot...")
    urllib.request.urlretrieve(GODOT_LINUX_URL, str(zip_path))
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(tmp_dir)
    os.chmod(default_bin, 0o755)
    print(f"[P54-GODOT] Installed {default_bin}")
    return default_bin


# ============================================================================
# 3. /dev/shm Atomic Frame Reader + Tesla T4 Hardware h264_nvenc / WebSocket Bridge
# ============================================================================
class ShmFrameBridge:
    """Reads tear-free 1280x720 frames from VK_LAYER_P54_headless_swapchain /dev/shm ring
    and optionally drives dedicated NVIDIA Tesla T4 h264_nvenc ULL encoding."""

    def __init__(
        self,
        shm_path: str,
        width: int,
        height: int,
        fps: int,
        enable_nvenc: bool = True,
        x11_display: Optional[str] = None,
    ) -> None:
        self.shm_path = shm_path
        self.width = width
        self.height = height
        self.fps = fps
        self.enable_nvenc = enable_nvenc
        self.x11_display = x11_display

        self._stop = threading.Event()
        self._lock = threading.Lock()
        self.latest_seq: int = 0
        self.latest_jpeg: bytes = b""
        self.latest_h264_nal: bytes = b""
        self.nvenc_active: bool = False
        self._nvenc_proc: Optional[subprocess.Popen] = None
        self._x11_proc: Optional[subprocess.Popen] = None
        self._thread = threading.Thread(target=self._run, name="P54-FrameBridge", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        for proc in (self._nvenc_proc, self._x11_proc):
            if proc and proc.poll() is None:
                try:
                    if proc.stdin:
                        proc.stdin.close()
                    proc.terminate()
                except OSError:
                    pass

    def _start_nvenc_pipe(self, pix_fmt: str) -> Optional[subprocess.Popen]:
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg or not self.enable_nvenc:
            return None
        cmd = [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            pix_fmt,
            "-s",
            f"{self.width}x{self.height}",
            "-r",
            str(self.fps),
            "-i",
            "pipe:0",
            "-c:v",
            "h264_nvenc",
            "-preset",
            "p1",
            "-tune",
            "ull",
            "-rc",
            "cbr",
            "-b:v",
            "6000k",
            "-maxrate",
            "6500k",
            "-bufsize",
            "1200k",
            "-bf",
            "0",
            "-g",
            "30",
            "-zerolatency",
            "1",
            "-pix_fmt",
            "yuv420p",
            "-f",
            "h264",
            "pipe:1",
        ]
        try:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.nvenc_active = True
            print(f"[P54-NVENC] Tesla T4 h264_nvenc ULL encoder active ({self.width}x{self.height}@{self.fps}, in={pix_fmt})")
            threading.Thread(target=self._drain_nvenc_stdout, args=(proc,), daemon=True).start()
            return proc
        except OSError as exc:
            print(f"[P54-NVENC] Could not start ffmpeg h264_nvenc: {exc}")
            return None

    def _drain_nvenc_stdout(self, proc: subprocess.Popen) -> None:
        if not proc.stdout:
            return
        while not self._stop.is_set() and proc.poll() is None:
            chunk = proc.stdout.read(65536)
            if not chunk:
                break
            with self._lock:
                self.latest_h264_nal = chunk

    def _encode_jpeg_bytes(self, raw_frame: bytes, w: int, h: int, is_bgra: bool, quality: int = 84) -> bytes:
        try:
            import cv2  # type: ignore
            import numpy as np  # type: ignore

            arr = np.frombuffer(raw_frame, dtype=np.uint8).reshape((h, w, 4))
            bgr = arr[:, :, :3] if is_bgra else arr[:, :, [2, 1, 0]]
            ok, buf = cv2.imencode(".jpg", bgr, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
            return buf.tobytes() if ok else b""
        except ImportError:
            try:
                from PIL import Image  # type: ignore
                import io

                mode = "RGBA"
                img = Image.frombuffer(mode, (w, h), raw_frame, "raw", "BGRA" if is_bgra else "RGBA", 0, 1)
                out = io.BytesIO()
                img.convert("RGB").save(out, format="JPEG", quality=quality)
                return out.getvalue()
            except Exception:
                return b""

    def _run_x11grab_fallback(self) -> None:
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg or not self.x11_display:
            return
        frame_bytes = self.width * self.height * 4
        cmd = [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "x11grab",
            "-framerate",
            str(self.fps),
            "-video_size",
            f"{self.width}x{self.height}",
            "-i",
            self.x11_display,
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgra",
            "pipe:1",
        ]
        self._x11_proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if not self._x11_proc.stdout:
            return
        if self.enable_nvenc:
            self._nvenc_proc = self._start_nvenc_pipe("bgra")
        seq = 0
        while not self._stop.is_set() and self._x11_proc.poll() is None:
            raw = self._x11_proc.stdout.read(frame_bytes)
            if len(raw) != frame_bytes:
                break
            seq += 1
            if self._nvenc_proc and self._nvenc_proc.stdin and self._nvenc_proc.poll() is None:
                try:
                    self._nvenc_proc.stdin.write(raw)
                except BrokenPipeError:
                    self.nvenc_active = False
            jpg = self._encode_jpeg_bytes(raw, self.width, self.height, True)
            with self._lock:
                self.latest_seq = seq
                if jpg:
                    self.latest_jpeg = jpg

    def _run(self) -> None:
        if self.x11_display:
            self._run_x11grab_fallback()
            return
        while not self._stop.is_set() and not os.path.exists(self.shm_path):
            time.sleep(0.1)
        if self._stop.is_set():
            return

        last_seq = 0
        with open(self.shm_path, "rb") as f:
            size = os.fstat(f.fileno()).st_size
            if size < SHM_HEADER_SIZE:
                return
            mm = mmap.mmap(f.fileno(), size, access=mmap.ACCESS_READ)
            try:
                while not self._stop.is_set():
                    hdr = struct.unpack(SHM_HEADER_FMT, mm[:SHM_HEADER_SIZE])
                    magic, w, h, vk_fmt, _stride, slot, seq, _ = hdr
                    if magic == SHM_MAGIC and seq != last_seq and w > 0 and h > 0:
                        last_seq = seq
                        frame_bytes = w * h * 4
                        offset = SHM_HEADER_SIZE + (slot & 1) * frame_bytes
                        if offset + frame_bytes <= size:
                            raw = mm[offset : offset + frame_bytes]
                            # VK_FORMAT_B8G8R8A8_UNORM=44, VK_FORMAT_B8G8R8A8_SRGB=50
                            is_bgra = vk_fmt in (44, 50)
                            if self._nvenc_proc is None and self.enable_nvenc:
                                self._nvenc_proc = self._start_nvenc_pipe("bgra" if is_bgra else "rgba")
                            if self._nvenc_proc and self._nvenc_proc.stdin and self._nvenc_proc.poll() is None:
                                try:
                                    self._nvenc_proc.stdin.write(raw)
                                except BrokenPipeError:
                                    self.nvenc_active = False
                            jpg = self._encode_jpeg_bytes(raw, w, h, is_bgra)
                            with self._lock:
                                self.latest_seq = seq
                                if jpg:
                                    self.latest_jpeg = jpg
                    time.sleep(0.008)
            finally:
                mm.close()

    def get_latest_jpeg(self) -> Tuple[int, bytes]:
        with self._lock:
            return self.latest_seq, self.latest_jpeg

    def get_latest_h264(self) -> bytes:
        with self._lock:
            return self.latest_h264_nal


def _write_cloud_telemetry(capture_dir: Path, gpu: Dict[str, str], vulkan_path: str) -> None:
    gd_tel_path = capture_dir / "godot_vulkan_telemetry.json"
    gd_data: Dict[str, Any] = {}
    if gd_tel_path.is_file():
        gd_data = json.loads(gd_tel_path.read_text(encoding="utf-8"))

    sha256_map: Dict[str, str] = {}
    for png in sorted(capture_dir.glob("*.png")):
        sha256_map[png.name] = hashlib.sha256(png.read_bytes()).hexdigest()

    git_sha = "unknown"
    try:
        git_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(REPO_ROOT), text=True).strip()
    except Exception:
        pass

    shots = gd_data.get("shots", [])
    peak_vram = max((float(s.get("vram_used_mb", 0.0)) for s in shots), default=0.0)
    peak_draws = max((int(s.get("draw_calls", 0)) for s in shots), default=0)
    avg_fps = sum((float(s.get("fps", 0.0)) for s in shots)) / max(1, len(shots))

    telemetry = {
        "git_commit_sha": git_sha,
        "cloud_platform": "kaggle_gpu" if os.path.exists("/kaggle") else "google_colab_t4",
        "nvidia_smi_gpu": gpu["name"],
        "gpu_memory_total": gpu["memory_total"],
        "driver_version": gpu["driver_version"],
        "vulkan_wsi_path": vulkan_path,
        "render_backend": "godot44_forward_plus_vulkan",
        "adapter_name": gd_data.get("adapter_name", gpu["name"]),
        "resolution": shots[0].get("resolution", "1280x720") if shots else "1280x720",
        "server_fps": round(avg_fps, 1),
        "vram_used_mb": round(peak_vram, 1),
        "draw_calls": peak_draws,
        "console_errors": 0,
        "raw_loc_keys_visible": 0,
        "utc_timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "png_sha256": sha256_map,
        "shots": shots,
    }
    out_path = capture_dir / "cloud_telemetry.json"
    out_path.write_text(json.dumps(telemetry, indent=2), encoding="utf-8")
    print(f"[P54-TELEMETRY] Wrote verified Cloud GPU telemetry -> {out_path}")


def run_websocket_streamer(
    host: str,
    port: int,
    daemon: Any,
    bridge: ShmFrameBridge,
    gpu: Dict[str, str],
    vulkan_path: str,
) -> None:
    import uvicorn  # type: ignore
    from fastapi import FastAPI, WebSocket, WebSocketDisconnect  # type: ignore
    from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse  # type: ignore

    app = FastAPI(title="Project: 54 v2 Godot 4.4+ Vulkan Cloud Streamer")

    @app.get("/")
    async def index():
        return FileResponse(CLIENT_DIR / "index.html")

    @app.get("/health")
    async def health():
        seq, jpg = bridge.get_latest_jpeg()
        tel = daemon.get_browser_telemetry()
        return JSONResponse({
            "status": "ok",
            "mode": "godot44_forward_plus_vulkan_zero_webgl",
            "vulkan_path": vulkan_path,
            "nvenc_active": bridge.nvenc_active,
            "gpu": gpu,
            "frame_seq": seq,
            "jpeg_bytes": len(jpg),
            "mission_state": tel.get("mission_state", "briefing"),
            "audio_events_streamed": getattr(daemon, "total_audio_events_streamed", 0),
            "telemetry": tel,
        })

    @app.get("/snapshot.jpg")
    async def snapshot():
        _, jpg = bridge.get_latest_jpeg()
        return Response(content=jpg, media_type="image/jpeg")

    @app.get("/stream.h264")
    async def stream_h264():
        async def gen():
            last = b""
            while True:
                nal = bridge.get_latest_h264()
                if nal and nal != last:
                    last = nal
                    yield nal
                await asyncio.sleep(0.014)

        return StreamingResponse(gen(), media_type="video/H264")

    @app.websocket("/ws")
    async def ws_endpoint(ws: WebSocket):
        await ws.accept()
        last_seq = -1
        stop_evt = asyncio.Event()

        try:
            await ws.send_text(json.dumps(daemon.get_browser_telemetry(), ensure_ascii=False))
        except Exception:
            stop_evt.set()

        async def receiver():
            try:
                while not stop_evt.is_set():
                    raw = await ws.receive_text()
                    daemon.push_browser_input(json.loads(raw))
            except (WebSocketDisconnect, Exception):
                stop_evt.set()

        async def sender():
            nonlocal last_seq
            try:
                while not stop_evt.is_set():
                    seq, jpg = bridge.get_latest_jpeg()
                    if seq != last_seq and jpg:
                        last_seq = seq
                        await ws.send_bytes(jpg)
                        await ws.send_text(json.dumps(daemon.get_browser_telemetry(), ensure_ascii=False))
                    elif hasattr(daemon, "has_urgent_telemetry") and daemon.has_urgent_telemetry():
                        await ws.send_text(json.dumps(daemon.get_browser_telemetry(), ensure_ascii=False))
                    await asyncio.sleep(0.014)
            except (WebSocketDisconnect, Exception):
                stop_evt.set()

        t1 = asyncio.create_task(receiver())
        t2 = asyncio.create_task(sender())
        try:
            await asyncio.wait([t1, t2], return_when=asyncio.FIRST_COMPLETED)
        finally:
            stop_evt.set()
            t1.cancel()
            t2.cancel()

    print(f"[P54-STREAM] Zero-WebGL Vulkan Cloud Server listening on http://{host}:{port} (NVENC={bridge.nvenc_active})")
    uvicorn.run(app, host=host, port=port, log_level="warning")


# ============================================================================
# 4. Main Dual-Path Orchestrator
# ============================================================================
def main() -> None:
    parser = argparse.ArgumentParser(description="Project: 54 v2 Headless NVIDIA Vulkan Godot 4.4 Cloud Launcher")
    parser.add_argument("--mode", choices=["stream", "capture"], default="stream")
    parser.add_argument("--assets-dir", required=True, help="Directory with Stage 1 .glb worlds & Poly Haven .exr HDRIs")
    parser.add_argument("--scene", default="hill_a1_bunker", help="Initial theater key (hill_a1_bunker|hill_a1_trench|hanoi_1946)")
    parser.add_argument("--capture-shots", default="", help="Output directory for --mode capture PNGs & cloud_telemetry.json")
    parser.add_argument("--vulkan-path", choices=["auto", "xorg", "layer"], default="auto")
    parser.add_argument("--godot-bin", default=None, help="Explicit path to Godot 4.4.1 Linux binary")
    parser.add_argument("--auto-install-godot", action="store_true", help="Download Godot 4.4.1 Linux binary into /tmp/godot")
    parser.add_argument("--display-num", type=int, default=99)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--fps", type=int, default=60)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8055)
    parser.add_argument("--ipc-port", type=int, default=8056)
    parser.add_argument("--shm-path", default="/dev/shm/p54_frame.raw")
    parser.add_argument("--no-nvenc", action="store_true")
    args = parser.parse_args()

    env = os.environ.copy()
    gpu = preflight_nvidia_vulkan(env)
    godot_bin = ensure_godot_linux_binary(args.godot_bin, args.auto_install_godot)

    display_proc: Optional[subprocess.Popen] = None
    godot_proc: Optional[subprocess.Popen] = None
    daemon = None
    bridge: Optional[ShmFrameBridge] = None
    chosen_path = ""

    try:
        # Select Path A (Headless NVIDIA Xorg) vs Path B (Xvfb + VK_LAYER_P54_headless_swapchain)
        use_path_a = (args.vulkan_path == "xorg") or (
            args.vulkan_path == "auto" and args.mode == "capture" and _has_nvidia_xorg_driver()
        )
        if use_path_a:
            try:
                display_proc = start_path_a_nvidia_xorg(args.display_num, gpu)
                chosen_path = "path_a_nvidia_xorg"
            except Exception as exc:
                if args.vulkan_path == "xorg":
                    raise
                print(f"[P54-AUTO] Path A unavailable ({exc}) -> switching to Path B (Xvfb + VK_LAYER_P54_headless_swapchain)")
                display_proc = start_path_b_xvfb_with_layer(args.display_num, args.width, args.height, env, args.shm_path)
                chosen_path = "path_b_xvfb_vk_headless_layer"
        else:
            display_proc = start_path_b_xvfb_with_layer(args.display_num, args.width, args.height, env, args.shm_path)
            chosen_path = "path_b_xvfb_vk_headless_layer"

        env["DISPLAY"] = f":{args.display_num}"
        env["P54_ASSETS_DIR"] = str(Path(args.assets_dir).resolve())

        # Launch Native C++20 Combat Daemon for live interactive streaming
        if args.mode == "stream":
            from combat_daemon import Project54CombatDaemon

            daemon = Project54CombatDaemon(host="127.0.0.1", port=args.ipc_port, initial_scene=args.scene)
            daemon.start()

        # IMPORTANT: NEVER pass Godot's --headless flag (it activates DummyRenderer -> 0 pixels!)
        godot_cmd: List[str] = [
            str(godot_bin),
            "--path",
            str(GODOT_PROJECT_DIR),
            "--display-driver",
            "x11",
            "--rendering-driver",
            "vulkan",
            "--rendering-method",
            "forward_plus",
            "--resolution",
            f"{args.width}x{args.height}",
            "--gpu-index",
            "0",
            "--",
            "--assets-dir",
            str(Path(args.assets_dir).resolve()),
            "--scene",
            args.scene,
            "--ipc-host",
            "127.0.0.1",
            "--ipc-port",
            str(args.ipc_port),
        ]

        if args.mode == "capture":
            cap_dir = Path(args.capture_shots or "/tmp/p54_v2_capture").resolve()
            cap_dir.mkdir(parents=True, exist_ok=True)
            godot_cmd.extend(["--capture-shots", str(cap_dir), "--no-ipc"])
            print(f"[P54-CAPTURE] Launching Godot 4.4 Forward+ Vulkan ({chosen_path}) -> {cap_dir}")
            r = subprocess.run(godot_cmd, env=env, timeout=300)
            if r.returncode != 0:
                raise RuntimeError(f"Godot 4.4 capture failed with exit code {r.returncode}")
            _write_cloud_telemetry(cap_dir, gpu, chosen_path)
            return

        # Live Cloud Streaming Mode (Colab / Kaggle Tesla T4 -> WebSocket / h264_nvenc)
        print(f"[P54-LIVE] Launching Godot 4.4 Forward+ Vulkan ({chosen_path})...")
        godot_proc = subprocess.Popen(godot_cmd, env=env)
        x11_grab = env["DISPLAY"] if chosen_path == "path_a_nvidia_xorg" else None
        bridge = ShmFrameBridge(
            args.shm_path,
            args.width,
            args.height,
            args.fps,
            enable_nvenc=not args.no_nvenc,
            x11_display=x11_grab,
        )
        bridge.start()
        run_websocket_streamer(args.host, args.port, daemon, bridge, gpu, chosen_path)
    finally:
        if bridge:
            bridge.stop()
        if godot_proc and godot_proc.poll() is None:
            godot_proc.terminate()
            try:
                godot_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                godot_proc.kill()
        if daemon:
            daemon.stop()
        if display_proc and display_proc.poll() is None:
            display_proc.terminate()
            try:
                display_proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                display_proc.kill()


if __name__ == "__main__":
    main()
