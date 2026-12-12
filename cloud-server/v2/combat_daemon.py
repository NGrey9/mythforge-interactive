#!/usr/bin/env python3
"""
Project: 54 v2 — Lightweight Native C++20 Combat Daemon (TCP JSON IPC :8056).
Wraps our existing unit-tested C++20 libproject54_core.so / project54_core.dll
(FreeAimController, SpringRecoilSolver, BallisticsSolver, WeaponStateMachine,
HealthSuppression & TrueFirstPersonIK) so Godot 4.4+ Forward+ Vulkan gets 100%
authoritative tactical gunplay with ZERO C++ rewrite!

IPC Protocol (NDJSON over TCP 127.0.0.1:8056 + optional Linux Unix socket):
  Godot -> Daemon: {"cmd":"tick", "dt":0.0166, "input":{...}, "gpu_metrics":{...}}
  Daemon -> Godot: {"sim_state":{...}, "remote_keys":{...}, "commands":[...]}
"""
from __future__ import annotations

import argparse
import json
import os
import queue
import socket
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

V2_DIR = Path(__file__).resolve().parent
CLOUD_SERVER_DIR = V2_DIR.parent
REPO_ROOT = CLOUD_SERVER_DIR.parent
if str(CLOUD_SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(CLOUD_SERVER_DIR))

from native_bridge import NativeProject54Core, P54InputPacket, P54SimState

WEAPON_ALIASES = {
    "mosin_m44": "WPN_MosinM44",
    "ppsh41": "WPN_PPSh41",
    "sten_mk2": "WPN_StenMkII",
    "mat49": "WPN_MAT49",
    "bom_ba_cang": "WPN_BomBaCang",
    "mas36": "WPN_MAS36",
}

WEAPON_DISPLAY = {
    "WPN_MosinM44": "Mosin-Nagant M44",
    "WPN_PPSh41": "PPSh-41 / K-50",
    "WPN_StenMkII": "Sten Mk II",
    "WPN_MAT49": "MAT-49",
    "WPN_BomBaCang": "Bom Ba Cang (1946)",
    "WPN_MAS36": "MAS-36",
}


def _sim_state_to_dict(st: P54SimState) -> Dict[str, Any]:
    return {
        "free_aim_yaw_deg": round(float(st.free_aim_yaw_deg), 4),
        "free_aim_pitch_deg": round(float(st.free_aim_pitch_deg), 4),
        "torso_turn_yaw_deg": round(float(st.torso_turn_yaw_deg), 4),
        "torso_turn_pitch_deg": round(float(st.torso_turn_pitch_deg), 4),
        "ads_alpha": round(float(st.ads_alpha), 4),
        "weapon_loc_x_cm": round(float(st.weapon_loc_x_cm), 4),
        "weapon_loc_y_cm": round(float(st.weapon_loc_y_cm), 4),
        "weapon_loc_z_cm": round(float(st.weapon_loc_z_cm), 4),
        "weapon_rot_pitch_deg": round(float(st.weapon_rot_pitch_deg), 4),
        "weapon_rot_yaw_deg": round(float(st.weapon_rot_yaw_deg), 4),
        "weapon_rot_roll_deg": round(float(st.weapon_rot_roll_deg), 4),
        "cam_bob_x_cm": round(float(st.cam_bob_x_cm), 4),
        "cam_bob_y_cm": round(float(st.cam_bob_y_cm), 4),
        "cam_bob_z_cm": round(float(st.cam_bob_z_cm), 4),
        "cam_rot_pitch_deg": round(float(st.cam_rot_pitch_deg), 4),
        "cam_rot_yaw_deg": round(float(st.cam_rot_yaw_deg), 4),
        "cam_rot_roll_deg": round(float(st.cam_rot_roll_deg), 4),
        "cordite_smoke": round(float(st.cordite_smoke), 4),
        "harness_height_cm": round(float(st.harness_height_cm), 3),
        "lean_lateral_cm": round(float(st.lean_lateral_cm), 3),
        "lean_roll_deg": round(float(st.lean_roll_deg), 3),
        "prone_alpha": round(float(st.prone_alpha), 4),
        "landing_dip_cm": round(float(st.landing_dip_cm), 3),
        "weapon_state": int(st.weapon_state),
        "ammo_in_mag": int(st.ammo_in_mag),
        "reserve_ammo": int(st.reserve_ammo),
        "mag_capacity": int(st.mag_capacity),
        "diegetic_tier": int(st.diegetic_tier),
        "is_exact_ammo": int(st.is_exact_ammo),
        "health": round(float(st.health), 2),
        "stamina": round(float(st.stamina), 2),
        "suppression": round(float(st.suppression), 2),
        "heart_rate_bpm": round(float(st.heart_rate_bpm), 1),
        "wound_desat": round(float(st.wound_desat), 4),
        "vignette_alpha": round(float(st.vignette_alpha), 4),
        "is_bleeding": int(st.is_bleeding),
        "is_alive": int(st.is_alive),
        "bandage_count": int(st.bandage_count),
        "fired_shot": int(st.fired_shot),
        "dry_fired": int(st.dry_fired),
        "reload_started": int(st.reload_started),
        "reload_completed": int(st.reload_completed),
        "mag_check_started": int(st.mag_check_started),
        "bolt_cycle_started": int(st.bolt_cycle_started),
        "grenade_released": int(st.grenade_released),
        "bandage_completed": int(st.bandage_completed),
        "muzzle_velocity_mps": round(float(st.muzzle_velocity_mps), 2),
    }


class Project54CombatDaemon:
    """Authoritative Native C++20 combat & telemetry daemon bridged to Godot 4.4."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 8056,
        unix_socket_path: Optional[str] = None,
    ) -> None:
        self.host = host
        self.port = port
        self.unix_socket_path = unix_socket_path
        self.core = NativeProject54Core()

        # Load upstream gunplay metadata for acoustic loudness & zero hardcoded stats
        self.weapon_meta: Dict[str, Dict[str, Any]] = {}
        self._load_weapon_metadata()

        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._tcp_sock: Optional[socket.socket] = None
        self._unix_sock: Optional[socket.socket] = None
        self._threads: List[threading.Thread] = []

        self.active_weapon_id = "WPN_MosinM44"
        self.core.equip_weapon(self.active_weapon_id)
        self.active_theater = "hill_a1"
        self.active_act = 4
        self.stance = 0
        self.grenades_left = 3
        self.camera_stability = 1.0

        # Browser WebSocket -> Godot forwarded state & one-shot commands
        self.remote_keys: Dict[str, bool] = {}
        self.remote_mouse_dx: float = 0.0
        self.remote_mouse_dy: float = 0.0
        self.remote_mouse_left: bool = False
        self.remote_mouse_left_edge: bool = False
        self.remote_mouse_right: bool = False
        self.pending_godot_commands: "queue.Queue[Dict[str, Any]]" = queue.Queue(maxsize=128)
        self.pending_audio_events: List[Dict[str, Any]] = []
        self.event_listeners: List[Callable[[str, Dict[str, Any]], None]] = []

        self.latest_sim_dict: Dict[str, Any] = {}
        self.latest_gpu_metrics: Dict[str, Any] = {}
        self.last_tick_time = time.perf_counter()

    def _load_weapon_metadata(self) -> None:
        for rel in (
            "design/gunplay/data/weapons-full-campaign-1946-1954.json",
            "design/gunplay/data/weapons-1954-hill-a1.json",
        ):
            p = REPO_ROOT / rel
            if p.exists():
                data = json.loads(p.read_text(encoding="utf-8"))
                for w in data.get("weapons", []):
                    wid = w.get("WeaponId")
                    if wid:
                        self.weapon_meta[wid] = w
                return

    def _emit_delegate(self, event_name: str, payload: Dict[str, Any]) -> None:
        """Broadcasts clean delegates (OnWeaponFired, OnBulletWhizNear, OnExplosiveDetonated)."""
        for cb in self.event_listeners:
            try:
                cb(event_name, payload)
            except Exception:
                pass

    def push_browser_input(self, msg: Dict[str, Any]) -> None:
        """Accepts JSON messages from thin zero-WebGL browser WebSocket client."""
        mtype = str(msg.get("type", ""))
        with self._lock:
            if mtype == "key":
                code = str(msg.get("code", "")).lower()
                down = bool(msg.get("down", False))
                self.remote_keys[code] = down
                if down:
                    if code == "keyc":
                        self.stance = 0 if self.stance == 1 else 1
                    elif code == "keyz":
                        self.stance = 0 if self.stance == 2 else 2
                    elif code == "digit1":
                        self._equip_locked("WPN_MosinM44")
                    elif code == "digit2":
                        self._equip_locked("WPN_PPSh41")
                    elif code == "digit3":
                        self._equip_locked("WPN_StenMkII")
                    elif code == "digit4":
                        self._equip_locked("WPN_BomBaCang" if self.active_theater == "hanoi_1946" else "WPN_MAT49")
                    elif code == "keyb":
                        self._trigger_tnt_locked()
                    elif code == "space":
                        self.remote_mouse_left_edge = True
                        self.remote_mouse_left = True
                elif code == "space":
                    self.remote_mouse_left = False
            elif mtype == "mouse_move":
                self.remote_mouse_dx += float(msg.get("dx", 0.0))
                self.remote_mouse_dy += float(msg.get("dy", 0.0))
            elif mtype == "mouse_btn":
                btn = int(msg.get("btn", 0))
                down = bool(msg.get("down", False))
                if btn == 0:
                    if down and not self.remote_mouse_left:
                        self.remote_mouse_left_edge = True
                    self.remote_mouse_left = down
                elif btn == 2:
                    self.remote_mouse_right = down
            elif mtype == "weapon":
                wid = WEAPON_ALIASES.get(str(msg.get("id", "")), str(msg.get("id", "WPN_MosinM44")))
                self._equip_locked(wid)
            elif mtype == "switch":
                self.active_theater = str(msg.get("theater", "hill_a1"))
                self.active_act = int(msg.get("act", 4))
                self.core.reset_vitals()
                self._queue_godot_cmd({"type": "switch", "theater": self.active_theater, "act": self.active_act})
            elif mtype == "tnt":
                self._trigger_tnt_locked()
            elif mtype == "comfort":
                c_cmd: Dict[str, Any] = {"type": "comfort"}
                if "distortion" in msg:
                    c_cmd["distortion_strength"] = float(msg["distortion"])
                if "ca_scale" in msg:
                    c_cmd["ca_scale"] = float(msg["ca_scale"])
                if "grain" in msg:
                    c_cmd["grain_amount"] = min(0.03, float(msg["grain"]))
                if "vignette" in msg:
                    c_cmd["vignette_strength"] = float(msg["vignette"])
                if "camera_stability" in msg:
                    self.camera_stability = max(0.15, min(1.0, float(msg["camera_stability"])))
                    c_cmd["camera_stability"] = self.camera_stability
                self._queue_godot_cmd(c_cmd)
            elif mtype == "reset":
                self.core.reset_vitals()
                self._queue_godot_cmd({"type": "switch", "theater": self.active_theater, "act": self.active_act})

    def _queue_godot_cmd(self, cmd: Dict[str, Any]) -> None:
        try:
            self.pending_godot_commands.put_nowait(cmd)
        except queue.Full:
            pass

    def _equip_locked(self, weapon_id: str) -> None:
        if self.core.equip_weapon(weapon_id):
            self.active_weapon_id = weapon_id
            self._queue_godot_cmd({"type": "weapon", "weapon_id": weapon_id})

    def _trigger_tnt_locked(self) -> None:
        self.core.trigger_tnt960(self.stance)
        self.pending_audio_events.append({"type": "tnt960", "intensity": 1.0})
        self._emit_delegate("OnExplosiveDetonated", {"yield_kg": 960.0, "radius_cm": 1800.0, "stance": self.stance})
        self._queue_godot_cmd({"type": "tnt"})

    def handle_ipc_request(self, req: Dict[str, Any]) -> Dict[str, Any]:
        cmd = str(req.get("cmd", ""))
        with self._lock:
            if cmd == "hello":
                return {
                    "ok": True,
                    "native_lib": self.core.lib_path,
                    "active_weapon": self.active_weapon_id,
                }
            if cmd == "equip":
                wid = WEAPON_ALIASES.get(str(req.get("weapon_id", "")), str(req.get("weapon_id", "WPN_MosinM44")))
                ok = self.core.equip_weapon(wid)
                if ok:
                    self.active_weapon_id = wid
                return {"ok": ok, "active_weapon": self.active_weapon_id}
            if cmd == "tnt960":
                st_val = int(req.get("stance", self.stance))
                self.core.trigger_tnt960(st_val)
                self._emit_delegate("OnExplosiveDetonated", {"yield_kg": 960.0, "radius_cm": 1800.0, "stance": st_val})
                return {"ok": True}
            if cmd == "bullet_whiz":
                dist_cm = float(req.get("distance_cm", 120.0))
                vel_mps = float(req.get("velocity_mps", 780.0))
                impulse = max(8.0, min(35.0, (250.0 - dist_cm) * 0.14))
                self.core.add_suppression(impulse)
                self._emit_delegate("OnBulletWhizNear", {
                    "listener_pos": req.get("listener_pos", [0.0, 1.42, 0.0]),
                    "velocity_mps": vel_mps,
                    "distance_cm": dist_cm,
                })
                return {"ok": True, "suppression_impulse": round(impulse, 2)}
            if cmd == "eval_ballistic_hit":
                res = self.core.eval_ballistic_hit(
                    int(req.get("surface_type", 1)),
                    float(req.get("wall_thickness_cm", 14.0)),
                    float(req.get("distance_m", 25.0)),
                    int(req.get("hit_zone", 1)),
                )
                return {
                    "ballistic_result": {
                        "outcome": int(res.outcome),
                        "retained_energy": round(float(res.retained_energy), 4),
                        "damage_at_range": round(float(res.damage_at_range), 2),
                        "deflection_deg": round(float(res.deflection_deg), 3),
                    }
                }
            if cmd == "tick":
                dt = max(0.004, min(0.05, float(req.get("dt", 0.0166))))
                inp = req.get("input", {})
                sens = 0.09 if (int(inp.get("ads_held", 0)) or self.remote_mouse_right) else 0.16
                look_yaw = float(inp.get("look_delta_yaw_deg", 0.0)) + self.remote_mouse_dx * sens
                look_pitch = float(inp.get("look_delta_pitch_deg", 0.0)) - self.remote_mouse_dy * sens
                self.remote_mouse_dx = 0.0
                self.remote_mouse_dy = 0.0

                fire_pressed = 1 if (int(inp.get("fire_pressed", 0)) or self.remote_mouse_left_edge) else 0
                self.remote_mouse_left_edge = False

                pkt = P54InputPacket(
                    look_delta_yaw_deg=look_yaw,
                    look_delta_pitch_deg=look_pitch,
                    move_forward=float(inp.get("move_forward", 0.0)),
                    move_right=float(inp.get("move_right", 0.0)),
                    lean_target=float(inp.get("lean_target", 0.0)),
                    stance=int(inp.get("stance", self.stance)),
                    fire_pressed=fire_pressed,
                    fire_held=1 if (int(inp.get("fire_held", 0)) or self.remote_mouse_left) else 0,
                    ads_held=1 if (int(inp.get("ads_held", 0)) or self.remote_mouse_right) else 0,
                    reload_held=int(inp.get("reload_held", 0)),
                    sprint_held=int(inp.get("sprint_held", 0)),
                    bandage_held=int(inp.get("bandage_held", 0)),
                    grenade_pressed=int(inp.get("grenade_pressed", 0)),
                    grenade_held=int(inp.get("grenade_held", 0)),
                    hold_breath=int(inp.get("hold_breath", 0)),
                    is_indoor=int(inp.get("is_indoor", 0)),
                    wall_dist_cm=float(inp.get("wall_dist_cm", -1.0)),
                    camera_stability=float(inp.get("camera_stability", self.camera_stability)),
                )
                sim = self.core.tick(pkt, dt)
                sim_dict = _sim_state_to_dict(sim)
                self.latest_sim_dict = sim_dict
                if isinstance(req.get("gpu_metrics"), dict):
                    self.latest_gpu_metrics = req["gpu_metrics"]
                self.last_tick_time = time.perf_counter()

                if sim.fired_shot:
                    loud = float(self.weapon_meta.get(self.active_weapon_id, {}).get("Acoustics", {}).get("LoudnessDb", 160.0))
                    self.pending_audio_events.append({
                        "type": "gunshot",
                        "weapon": self.active_weapon_id.lower(),
                        "indoor": bool(pkt.is_indoor),
                    })
                    self._emit_delegate("OnWeaponFired", {
                        "weapon_id": self.active_weapon_id,
                        "muzzle_pos": req.get("muzzle_pos", [0.0, 1.32, 0.0]),
                        "muzzle_dir": req.get("muzzle_dir", [0.0, 0.0, -1.0]),
                        "loudness_db": loud,
                        "is_indoor": bool(pkt.is_indoor),
                    })
                if sim.reload_started:
                    self.pending_audio_events.append({"type": "reload"})
                if sim.bolt_cycle_started:
                    self.pending_audio_events.append({"type": "bolt_cycle"})
                if sim.dry_fired:
                    self.pending_audio_events.append({"type": "dry_fire"})

                cmds: List[Dict[str, Any]] = []
                while not self.pending_godot_commands.empty():
                    try:
                        cmds.append(self.pending_godot_commands.get_nowait())
                    except queue.Empty:
                        break

                return {
                    "sim_state": sim_dict,
                    "remote_keys": dict(self.remote_keys),
                    "remote_mouse_left": self.remote_mouse_left,
                    "remote_mouse_right": self.remote_mouse_right,
                    "commands": cmds,
                }
        return {"ok": False, "error": f"unknown cmd: {cmd}"}

    def get_browser_telemetry(self) -> Dict[str, Any]:
        with self._lock:
            st = self.latest_sim_dict
            gpu = self.latest_gpu_metrics
            events = list(self.pending_audio_events)
            self.pending_audio_events.clear()
            return {
                "theater": self.active_theater,
                "act": self.active_act,
                "weapon": self.active_weapon_id,
                "weapon_name": WEAPON_DISPLAY.get(self.active_weapon_id, self.active_weapon_id),
                "ammo": int(st.get("ammo_in_mag", 5)),
                "reserve": int(st.get("reserve_ammo", 45)),
                "mag_cap": int(st.get("mag_capacity", 5)),
                "grenades": self.grenades_left,
                "health": float(st.get("health", 100.0)),
                "stamina": float(st.get("stamina", 100.0)),
                "bleeding": bool(st.get("is_bleeding", 0)),
                "bandages": int(st.get("bandage_count", 3)),
                "bpm": int(round(float(st.get("heart_rate_bpm", 72.0)))),
                "stance": self.stance,
                "ev100": 0.0,
                "server_fps": float(gpu.get("fps", 60.0)),
                "draw_calls": int(gpu.get("draw_calls", 0)),
                "vram_used_mb": float(gpu.get("vram_used_mb", 0.0)),
                "gpu": str(gpu.get("adapter_name", "NVIDIA Tesla T4 Vulkan")),
                "status": "playing",
                "speaker": "PROJECT: 54 v2 · GODOT 4.4 VULKAN",
                "callout": "Native C++20 Combat Daemon + Forward+ Vulkan Active",
                "objective": "Godot 4.4+ Forward+ Vulkan Photogrammetry Runtime",
                "obj_dist": 0.0,
                "interact_prompt": "",
                "audio": events,
                "rain": 0.45,
            }

    def _serve_client(self, conn: socket.socket) -> None:
        buf = b""
        try:
            conn.settimeout(2.0)
            while not self._stop.is_set():
                try:
                    chunk = conn.recv(65536)
                except socket.timeout:
                    continue
                if not chunk:
                    break
                buf += chunk
                while b"\n" in buf:
                    raw_line, buf = buf.split(b"\n", 1)
                    line = raw_line.decode("utf-8", errors="replace").strip()
                    if not line:
                        continue
                    try:
                        req = json.loads(line)
                        resp = self.handle_ipc_request(req)
                    except Exception as exc:
                        resp = {"ok": False, "error": str(exc)}
                    conn.sendall((json.dumps(resp, separators=(",", ":")) + "\n").encode("utf-8"))
        except OSError:
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass

    def _accept_loop(self, srv: socket.socket) -> None:
        srv.settimeout(0.5)
        while not self._stop.is_set():
            try:
                conn, _ = srv.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            t = threading.Thread(target=self._serve_client, args=(conn,), daemon=True)
            t.start()

    def start(self) -> None:
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((self.host, self.port))
        srv.listen(8)
        self._tcp_sock = srv
        t = threading.Thread(target=self._accept_loop, args=(srv,), name="P54-CombatDaemon-TCP", daemon=True)
        t.start()
        self._threads.append(t)

        if self.unix_socket_path and hasattr(socket, "AF_UNIX"):
            try:
                if os.path.exists(self.unix_socket_path):
                    os.unlink(self.unix_socket_path)
                usrv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                usrv.bind(self.unix_socket_path)
                usrv.listen(8)
                self._unix_sock = usrv
                ut = threading.Thread(target=self._accept_loop, args=(usrv,), name="P54-CombatDaemon-Unix", daemon=True)
                ut.start()
                self._threads.append(ut)
            except OSError as exc:
                print(f"[P54-DAEMON] Optional Unix socket skipped: {exc}")

        print(f"[P54-DAEMON] Native C++20 Combat Daemon listening on tcp://{self.host}:{self.port} ({self.core.lib_path})")

    def stop(self) -> None:
        self._stop.set()
        for s in (self._tcp_sock, self._unix_sock):
            if s:
                try:
                    s.close()
                except OSError:
                    pass
        if self.unix_socket_path and os.path.exists(self.unix_socket_path):
            try:
                os.unlink(self.unix_socket_path)
            except OSError:
                pass
        self.core.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Project: 54 v2 Native C++20 Combat Daemon")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8056)
    parser.add_argument("--unix-socket", default=None)
    args = parser.parse_args()

    daemon = Project54CombatDaemon(host=args.host, port=args.port, unix_socket_path=args.unix_socket)
    daemon.start()
    try:
        while True:
            time.sleep(1.0)
    except KeyboardInterrupt:
        pass
    finally:
        daemon.stop()


if __name__ == "__main__":
    main()
