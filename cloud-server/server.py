#!/usr/bin/env python3
"""
Project: 54 — Native Cloud GPU Game Streaming Server (FastAPI + Binary WebSocket).
Runs 100% of C++20 simulation (libproject54_core.so/.dll) and OpenGL Deferred PBR +
Multi-Bounce SSGI + Volumetric God-Rays rendering SERVER-SIDE, streaming live video
frames to a thin ZERO-WebGL Chrome client!

Sanctioned Serving Modes ($0.00):
  1. Local / AWS GPU / Docker:  python cloud-server/server.py --port 8055
  2. Google Colab Free T4:      google.colab.output.serve_kernel_port_as_iframe(8055)
  3. Kaggle GPU T4 x2:          Official Jupyter ipywidgets/ipyevents bridge (zero banned tunnels!)
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import queue
import sys
import threading
import time
from pathlib import Path
from typing import Optional, Set

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse

SERVER_DIR = Path(__file__).resolve().parent
CLIENT_DIR = SERVER_DIR / "client"
sys.path.insert(0, str(SERVER_DIR))

from game_engine import Project54CloudSession


class GPURenderWorker:
    """Dedicated single-thread owner of the OpenGL context + Native C++20 engine."""

    def __init__(self, width: int, height: int, target_fps: int, jpeg_quality: int, cloud_high_res: bool):
        self.width = width
        self.height = height
        self.target_fps = max(10, min(60, target_fps))
        self.jpeg_quality = max(45, min(95, jpeg_quality))
        self.cloud_high_res = cloud_high_res

        self.input_queue: queue.Queue[dict] = queue.Queue(maxsize=256)
        self._lock = threading.Lock()
        self._ready = threading.Event()
        self._stop = threading.Event()

        self.latest_frame_id: int = 0
        self.latest_jpeg: bytes = b""
        self.latest_telemetry: dict = {}
        self.gpu_info: dict = {}
        self.error_msg: Optional[str] = None
        self.active_clients: int = 0

        self._thread = threading.Thread(target=self._run, name="P54-GPU-RenderWorker", daemon=True)
        self._thread.start()
        self._ready.wait(timeout=30.0)
        if self.error_msg:
            raise RuntimeError(self.error_msg)

    def _run(self):
        try:
            sess = Project54CloudSession(
                width=self.width,
                height=self.height,
                cloud_high_res=self.cloud_high_res,
            )
            self.gpu_info = {
                "vendor": sess.renderer.gpu_vendor,
                "renderer": sess.renderer.gpu_renderer,
                "gl_version": sess.renderer.gl_version,
                "native_cpp_lib": sess.core.lib_path,
                "resolution": f"{self.width}x{self.height}",
                "shadow_map": f"{sess.renderer.shadow_size}x{sess.renderer.shadow_size}",
            }
            # Warm-up 6 frames so sluggish Auto-Exposure settles cleanly before first client connects
            for _ in range(6):
                img, tel = sess.step_and_render(0.033)
            jpg = sess.encode_jpeg(img, self.jpeg_quality)
            with self._lock:
                self.latest_frame_id = 1
                self.latest_jpeg = jpg
                self.latest_telemetry = tel
            self._ready.set()

            frame_period = 1.0 / float(self.target_fps)
            last_t = time.perf_counter()

            while not self._stop.is_set():
                # Drain all queued input packets immediately
                drained = 0
                while drained < 64:
                    try:
                        msg = self.input_queue.get_nowait()
                        sess.apply_input_message(msg)
                        drained += 1
                    except queue.Empty:
                        break

                now = time.perf_counter()
                dt = now - last_t
                last_t = now

                # Idle power-saving when 0 browsers connected (renders at 2 FPS keepalive -> protects laptop/quota!)
                if self.active_clients <= 0 and drained == 0:
                    time.sleep(0.15)
                    continue

                img, tel = sess.step_and_render(dt)
                jpg = sess.encode_jpeg(img, self.jpeg_quality)
                with self._lock:
                    self.latest_frame_id += 1
                    self.latest_jpeg = jpg
                    self.latest_telemetry = tel

                elapsed = time.perf_counter() - now
                sleep_s = frame_period - elapsed
                if sleep_s > 0.001:
                    time.sleep(sleep_s)
        except Exception as exc:
            self.error_msg = f"GPU RenderWorker failed: {exc}"
            self._ready.set()

    def push_input(self, msg: dict):
        try:
            self.input_queue.put_nowait(msg)
        except queue.Full:
            pass

    def get_latest(self):
        with self._lock:
            return self.latest_frame_id, self.latest_jpeg, self.latest_telemetry

    def stop(self):
        self._stop.set()


def create_app(worker: GPURenderWorker) -> FastAPI:
    app = FastAPI(title="Project: 54 Cloud GPU Streaming Server")

    @app.get("/")
    async def index():
        return FileResponse(CLIENT_DIR / "index.html")

    @app.get("/health")
    async def health():
        fid, jpg, tel = worker.get_latest()
        return JSONResponse({
            "status": "ok",
            "mode": "native_server_gpu_streaming_zero_webgl",
            "gpu": worker.gpu_info,
            "frame_id": fid,
            "jpeg_bytes": len(jpg),
            "telemetry": tel,
        })

    @app.get("/snapshot.jpg")
    async def snapshot():
        from fastapi.responses import Response
        _, jpg, _ = worker.get_latest()
        return Response(content=jpg, media_type="image/jpeg")

    @app.websocket("/ws")
    async def ws_stream(ws: WebSocket):
        await ws.accept()
        worker.active_clients += 1
        last_sent_id = -1
        stop_evt = asyncio.Event()

        async def receiver():
            try:
                while not stop_evt.is_set():
                    raw = await ws.receive_text()
                    msg = json.loads(raw)
                    worker.push_input(msg)
            except (WebSocketDisconnect, Exception):
                stop_evt.set()

        async def sender():
            nonlocal last_sent_id
            try:
                while not stop_evt.is_set():
                    fid, jpg, tel = worker.get_latest()
                    if fid != last_sent_id and jpg:
                        last_sent_id = fid
                        await ws.send_bytes(jpg)
                        await ws.send_text(json.dumps(tel, ensure_ascii=False))
                    await asyncio.sleep(0.012)
            except (WebSocketDisconnect, Exception):
                stop_evt.set()

        recv_task = asyncio.create_task(receiver())
        send_task = asyncio.create_task(sender())
        try:
            await asyncio.wait([recv_task, send_task], return_when=asyncio.FIRST_COMPLETED)
        finally:
            stop_evt.set()
            recv_task.cancel()
            send_task.cancel()
            worker.active_clients = max(0, worker.active_clients - 1)

    return app


def main():
    parser = argparse.ArgumentParser(description="Project: 54 Native Cloud GPU Streaming Server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8055)
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--height", type=int, default=540)
    parser.add_argument("--fps", type=int, default=35)
    parser.add_argument("--quality", type=int, default=78)
    parser.add_argument("--cloud-2k", action="store_true", help="Enable 2K Poly Haven + 4096 Shadow Map (for NVIDIA T4/RTX Cloud)")
    args = parser.parse_args()

    print(f"[PROJECT: 54 CLOUD SERVER] Booting Native C++20 + OpenGL Deferred SSGI Engine ({args.width}x{args.height})...")
    worker = GPURenderWorker(
        width=args.width,
        height=args.height,
        target_fps=args.fps,
        jpeg_quality=args.quality,
        cloud_high_res=args.cloud_2k,
    )
    print(f"[GPU READY] {worker.gpu_info}")
    app = create_app(worker)
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
