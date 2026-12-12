"""
Project: 54 — Interactive Kaggle Dual-NVIDIA-T4 Playable Controller
(Cycles OPTIX True Path-Tracing + Native C++20 libproject54_core.so + Official Jupyter ipywidgets).
Zero banned tunnels, $0.00 cost, 0% local laptop load!
"""
from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parent
REPO_DIR = SERVER_DIR.parent
sys.path.insert(0, str(SERVER_DIR))

BLENDER_VER = "4.2.3"
BLENDER_ROOT = Path("/tmp/blender-4.2.3-linux-x64")
BLENDER_BIN = BLENDER_ROOT / "blender"
IPC_DIR = Path("/tmp/p54_optix_ipc")


def ensure_blender_and_cpp() -> Path:
    """Installs portable Blender 4.2.3 LTS in /tmp (preserves /kaggle/working!) & compiles Native C++20 .so."""
    if not BLENDER_BIN.exists():
        tar_path = Path(f"/tmp/blender-{BLENDER_VER}.tar.xz")
        urls = [
            f"https://download.blender.org/release/Blender4.2/blender-{BLENDER_VER}-linux-x64.tar.xz",
            f"https://mirror.clarkson.edu/blender/release/Blender4.2/blender-{BLENDER_VER}-linux-x64.tar.xz",
        ]
        ok = False
        for u in urls:
            print(f"[SETUP] Downloading Blender {BLENDER_VER} LTS from {u} ...")
            r = subprocess.run(["wget", "-q", "--tries=2", "--timeout=45", u, "-O", str(tar_path)])
            if r.returncode == 0 and tar_path.exists() and tar_path.stat().st_size > 100_000_000:
                ok = True
                break
        if not ok:
            raise RuntimeError("Failed to download Blender 4.2.3 LTS on Cloud container.")
        print("[SETUP] Extracting Blender 4.2.3 LTS into /tmp ...")
        subprocess.run(["tar", "-xf", str(tar_path), "-C", "/tmp"], check=True)
        tar_path.unlink(missing_ok=True)

    # Compile Native C++20 libproject54_core.so directly from src/gameplay/core/*.cpp!
    subprocess.run([sys.executable, str(SERVER_DIR / "native" / "build_native.py")], check=True)
    return BLENDER_BIN


def run_benchmark_optix_renders(out_dir: str = "/kaggle/working/optix_renders", width: int = 1280, height: int = 720, samples: int = 48):
    """Renders all 3 hero 1946-1954 theaters with Dual-T4 Cycles OptiX True Path-Tracing."""
    blender = ensure_blender_and_cpp()
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    cmd = [
        str(blender), "-b", "--factory-startup", "-P", str(SERVER_DIR / "blender_optix_engine.py"),
        "--", "--benchmark", out_dir, "--width", str(width), "--height", str(height), "--samples", str(samples),
    ]
    print(f"[P54 OPTIX BENCHMARK] Rendering 3 theaters @ {width}x{height} ({samples} spp, Dual NVIDIA T4 OPTIX)...")
    subprocess.run(cmd, check=True)
    return sorted(Path(out_dir).glob("*.jpg"))


class KaggleOptiXInteractiveSession:
    """Persistent Dual-T4 Cycles OptiX + Native C++20 interactive playable server inside Kaggle Jupyter."""

    THEATER_SPAWNS = {
        "hill_a1_act4": ([0.08, 0.18, 1.42], 0.0, 0.02, "mosin_m44", "WPN_MosinM44",
                         "ĐỒNG ĐỘI XUNG KÍCH", "Hầm ngầm phía trước! Bình minh lên rồi — cắm cờ lên đỉnh A1!"),
        "hanoi_1946": ([-0.15, 0.20, 1.42], 0.0, 0.03, "sten_mk2", "WPN_StenMkII",
                       "TỰ VỆ THỦ ĐÔ (HÀ NỘI 1946)", "20 giờ 03 — Đèn thành phố tắt rồi! Quyết tử cho Tổ quốc quyết sinh!"),
        "hill_a1_act1": ([0.05, 0.25, 1.42], -0.14, 0.05, "mosin_m44", "WPN_MosinM44",
                         "DÂN CÔNG HỎA TUYẾN", "Pháo sáng vừa treo — cúi thấp bám thành hào bùn đỏ!"),
    }

    def __init__(self, width: int = 960, height: int = 540, move_samples: int = 14):
        from native_bridge import NativeProject54Core, P54InputPacket
        self.P54InputPacket = P54InputPacket
        self.blender = ensure_blender_and_cpp()
        self.core = NativeProject54Core()

        self.width = width
        self.height = height
        self.move_samples = move_samples

        self.theater = "hill_a1_act4"
        sp = self.THEATER_SPAWNS[self.theater]
        self.pos = list(sp[0])
        self.yaw = sp[1]
        self.pitch = sp[2]
        self.weapon = sp[3]
        self.core.equip_weapon(sp[4])
        self.speaker, self.callout = sp[5], sp[6]
        self.stance = 0
        self.lean = 0.0
        self.ads = 0.0
        self.muzzle_flash = 0.0
        self.seq = 0
        self._lock = threading.Lock()

        # Start persistent Blender Cycles OptiX Daemon (keeps BVH & 2K textures HOT in 32GB VRAM!)
        if IPC_DIR.exists():
            shutil.rmtree(IPC_DIR, ignore_errors=True)
        IPC_DIR.mkdir(parents=True, exist_ok=True)
        self._log_file = open("/tmp/p54_optix_daemon.log", "w")
        self._proc = subprocess.Popen(
            [
                str(self.blender), "-b", "--factory-startup",
                "-P", str(SERVER_DIR / "blender_optix_engine.py"),
                "--", "--daemon", str(IPC_DIR), "--width", str(width), "--height", str(height), "--samples", str(move_samples),
            ],
            stdout=self._log_file,
            stderr=subprocess.STDOUT,
        )
        print("[P54 CLOUD SERVER] Booting persistent Blender 4.2 Cycles OptiX daemon on Dual NVIDIA T4...")
        ready_f = IPC_DIR / "ready.txt"
        for _ in range(180):
            if ready_f.exists():
                print("[OPTIX DAEMON ONLINE]", ready_f.read_text())
                break
            if self._proc.poll() is not None:
                self._log_file.flush()
                err = Path("/tmp/p54_optix_daemon.log").read_text()[-2000:]
                raise RuntimeError(f"OptiX daemon exited early:\n{err}")
            time.sleep(0.5)
        else:
            raise TimeoutError("Timed out waiting for Blender Cycles OptiX daemon.")

    def step_action(self, fwd=0.0, right=0.0, dyaw=0.0, dpitch=0.0, fire=False, toggle_ads=False,
                    toggle_lean=None, stance=None, theater=None, hq_refine=False, tnt960=False):
        with self._lock:
            if theater and theater in self.THEATER_SPAWNS:
                self.theater = theater
                sp = self.THEATER_SPAWNS[theater]
                self.pos = list(sp[0])
                self.yaw, self.pitch, self.weapon = sp[1], sp[2], sp[3]
                self.core.equip_weapon(sp[4])
                self.speaker, self.callout = sp[5], sp[6]
                self.stance, self.lean, self.ads = 0, 0.0, 0.0

            if toggle_ads:
                self.ads = 0.0 if self.ads > 0.5 else 1.0
            if toggle_lean is not None:
                self.lean = 0.0 if abs(self.lean - toggle_lean) < 0.2 else float(toggle_lean)
            if stance is not None:
                self.stance = stance
            if tnt960:
                self.core.trigger_tnt960(self.stance)
                self.speaker = "SỞ CHỈ HUY TRẬN ĐỊA"
                self.callout = "960 kg bộc phá khối vừa nổ rung Đồi A1! Toàn tuyến XUNG PHONG!"
                self.muzzle_flash = 1.0

            # Step REAL compiled Native C++20 Core!
            pkt = self.P54InputPacket(
                look_delta_yaw_deg=float(dyaw),
                look_delta_pitch_deg=float(dpitch),
                move_forward=float(fwd),
                move_right=float(right),
                lean_target=float(self.lean),
                stance=int(self.stance),
                fire_pressed=1 if fire else 0,
                fire_held=1 if fire else 0,
                ads_held=1 if self.ads > 0.5 else 0,
                reload_held=0,
                sprint_held=0,
                bandage_held=0,
                grenade_pressed=0,
                grenade_held=0,
                hold_breath=0,
                is_indoor=1 if self.theater == "hill_a1_act4" else 0,
                wall_dist_cm=-1.0,
                camera_stability=1.0,
            )
            st = self.core.tick(pkt, 0.08)

            # Update spatial coordinates (Blender Z-up, +Y forward at yaw=0)
            self.yaw -= math.radians(dyaw * 0.85)
            self.pitch = max(-0.65, min(0.65, self.pitch + math.radians(dpitch * 0.65)))
            step_m = 0.65 if self.stance == 0 else (0.42 if self.stance == 1 else 0.25)
            fx, fy = -math.sin(self.yaw), math.cos(self.yaw)
            rx, ry = math.cos(self.yaw), math.sin(self.yaw)
            self.pos[0] = max(-3.8, min(3.8, self.pos[0] + (fx * fwd + rx * right) * step_m))
            self.pos[1] = max(-1.2, min(18.0, self.pos[1] + (fy * fwd + ry * right) * step_m))
            self.pos[2] = st.harness_height_cm * 0.01

            flash = 1.0 if (st.fired_shot or tnt960) else 0.0
            self.seq += 1
            cmd = {
                "seq": self.seq,
                "theater": self.theater,
                "width": 1280 if hq_refine else self.width,
                "height": 720 if hq_refine else self.height,
                "samples": 64 if hq_refine else self.move_samples,
                "pos": [self.pos[0] + rx * (st.lean_lateral_cm * 0.01), self.pos[1] + ry * (st.lean_lateral_cm * 0.01), self.pos[2]],
                "yaw": self.yaw,
                "pitch": self.pitch + math.radians(st.cam_rot_pitch_deg * 0.35),
                "roll": math.radians(st.lean_roll_deg * 0.55 + st.cam_rot_roll_deg * 0.35),
                "ads": self.ads,
                "free_aim_yaw": st.free_aim_yaw_deg,
                "free_aim_pitch": st.free_aim_pitch_deg,
                "recoil_pitch": st.weapon_rot_pitch_deg,
                "recoil_yaw": st.weapon_rot_yaw_deg,
                "recoil_kick_cm": st.weapon_loc_x_cm,
                "weapon": self.weapon,
                "muzzle_flash": flash,
            }
            (IPC_DIR / "cmd.json").write_text(json.dumps(cmd), encoding="utf-8")

            done_f = IPC_DIR / "done.json"
            for _ in range(240):
                if done_f.exists():
                    try:
                        d = json.loads(done_f.read_text(encoding="utf-8"))
                        if int(d.get("seq", -1)) == self.seq:
                            jpg = (IPC_DIR / "frame.jpg").read_bytes()
                            tel = {
                                "render_ms": d["render_ms"],
                                "samples": d["samples"],
                                "ammo": int(st.ammo_in_mag),
                                "mag_cap": int(st.mag_capacity),
                                "reserve": int(st.reserve_ammo),
                                "bpm": int(round(st.heart_rate_bpm)),
                                "stance": self.stance,
                                "weapon": self.weapon.upper(),
                                "speaker": self.speaker,
                                "callout": self.callout,
                                "theater": self.theater,
                            }
                            return jpg, tel
                    except Exception:
                        pass
                time.sleep(0.03)
            raise TimeoutError("OptiX frame render timed out.")

    def launch_jupyter_ui(self):
        """Renders the live interactive Cloud GPU Path-Traced Game UI directly inside Kaggle's browser tab!"""
        import ipywidgets as widgets
        from IPython.display import display

        img_w = widgets.Image(format="jpeg", width=960, height=540)
        img_w.value = (IPC_DIR / "frame.jpg").read_bytes()
        hud = widgets.HTML(
            f"<div style='background:#101214;color:#ece9df;padding:8px 12px;border-radius:8px;font-family:monospace'>"
            f"<b style='color:#e2b857'>PROJECT: 54 · DUAL NVIDIA T4 CYCLES OPTIX RAY-TRACED CLOUD SERVER ($0.00)</b><br>"
            f"<b>{self.speaker}:</b> {self.callout} | <code>WebGL: 0% · Native C++20 Core · 80 RT Cores ACTIVE</code></div>"
        )

        def run_act(**kw):
            hud.value = "<div style='background:#16191d;color:#e2b857;padding:8px 12px;border-radius:8px;font-family:monospace'>⚡ Dual NVIDIA Tesla T4 đang Ray-Tracing Path-Trace khung hình mới...</div>"
            jpg, tel = self.step_action(**kw)
            img_w.value = jpg
            st_lbl = ["Đứng 142cm", "Ngồi 105cm", "Bò 360° 38cm"][tel["stance"]]
            hud.value = (
                f"<div style='background:#101214;color:#ece9df;padding:8px 12px;border-radius:8px;font-family:monospace'>"
                f"<b style='color:#8ef2b1'>[CLOUD GPU OPTIX LIVE · {tel['samples']} spp · {tel['render_ms']} ms]</b> "
                f"<b>{tel['weapon']}</b> Đạn: <b>{tel['ammo']}/{tel['mag_cap']}</b> ({tel['reserve']}) · {st_lbl} · {tel['bpm']} BPM<br>"
                f"<b style='color:#e2b857'>{tel['speaker']}:</b> {tel['callout']}</div>"
            )

        def mk(label, style="", **kw):
            b = widgets.Button(description=label, button_style=style, layout=widgets.Layout(width="auto"))
            b.on_click(lambda _: run_act(**kw))
            return b

        row_theaters = widgets.HBox([
            mk("1. Đồi A1 Hồi 4: Hầm Ngầm → Bình Minh", "warning", theater="hill_a1_act4"),
            mk("2. Hà Nội 1946: Phố Cổ CQB", "info", theater="hanoi_1946"),
            mk("3. Đồi A1 Hồi 1: Chiến Hào Đêm", "", theater="hill_a1_act1"),
            mk("✦ ULTRA 64-SPP BODYCAM REFINE (1280×720)", "success", hq_refine=True),
        ])
        row_move = widgets.HBox([
            mk("⬆ Tiến [W]", "", fwd=1.0),
            mk("⬇ Lùi [S]", "", fwd=-1.0),
            mk("⬅ Trái [A]", "", right=-1.0),
            mk("➡ Phải [D]", "", right=1.0),
            mk("⟲ Xoay Trái", "", dyaw=-18.0),
            mk("⟳ Xoay Phải", "", dyaw=18.0),
            mk("▲ Nhìn Lên", "", dpitch=12.0),
            mk("▼ Nhìn Xuống", "", dpitch=-12.0),
        ])
        row_combat = widgets.HBox([
            mk("🔥 BẮN SÚNG (C++20 Recoil)", "danger", fire=True),
            mk("🎯 Ngắm Đầu Ruồi (ADS)", "primary", toggle_ads=True),
            mk("↙ Nghiêng Trái [Q]", "", toggle_lean=-1.0),
            mk("↘ Nghiêng Phải [E]", "", toggle_lean=1.0),
            mk("Ngồi 105cm [C]", "", stance=1),
            mk("Bò 38cm [Z]", "", stance=2),
            mk("Đứng 142cm", "", stance=0),
            mk("💥 Nổ 960kg TNT [B]", "danger", tnt960=True),
        ])

        ui = widgets.VBox([row_theaters, img_w, hud, row_move, row_combat])
        display(ui)
        try:
            from ipyevents import Event
            ev = Event(source=ui, watched_events=["keydown"])
            def _on_key(e):
                k = (e.get("key") or "").lower()
                keymap = {
                    "w": {"fwd": 1.0}, "s": {"fwd": -1.0}, "a": {"right": -1.0}, "d": {"right": 1.0},
                    "arrowleft": {"dyaw": -16.0}, "arrowright": {"dyaw": 16.0},
                    "arrowup": {"dpitch": 10.0}, "arrowdown": {"dpitch": -10.0},
                    "q": {"toggle_lean": -1.0}, "e": {"toggle_lean": 1.0},
                    "c": {"stance": 1}, "z": {"stance": 2}, " ": {"fire": True}, "f": {"fire": True},
                    "v": {"toggle_ads": True}, "b": {"tnt960": True}, "p": {"hq_refine": True},
                }
                if k in keymap:
                    run_act(**keymap[k])
            ev.on_dom_event(_on_key)
        except Exception:
            pass
        return ui
