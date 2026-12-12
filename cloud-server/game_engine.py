"""
Project: 54 — Authoritative Cloud Game Server Session Engine.
Combines:
  1. Native compiled C++20 Core (libproject54_core.so / project54_core.dll)
     -> FreeAimController, SpringRecoilSolver, BallisticsSolver,
        WeaponStateMachine, HealthSuppression, TrueFirstPersonIKSolver
  2. Dual-Theater Historical Scenes (Hill A1 1954 Acts 1..4 & Hanoi 19/12/1946 CQB)
  3. Server-Side OpenGL Deferred PBR + Multi-Bounce SSGI + Volumetric God-Rays +
     12-Step POM + 4-Mip Dual-Kawase Halation + Bodycam Optics Renderer
"""
from __future__ import annotations

import math
import time
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from native_bridge import NativeProject54Core, P54InputPacket, P54SimState
from renderer_gl import CloudBodycamRenderer
from scene_builder import TheaterScene, build_hanoi_1946_theater, build_hill_a1_theater

CALLOUTS_VI_FR = {
    "hill_a1": [
        ("DÂN CÔNG HỎA TUYẾN", "Vác hòm đạn lên rồi! Anh em giữ vững cửa hào!"),
        ("TỔ XUNG KÍCH SỐ 3", "Pháo sáng vừa treo — cúi thấp đầu, đừng lộ bóng!"),
        ("ĐỒNG ĐỘI XUNG KÍCH", "Bắn áp chế lỗ châu mai! Tôi vòng sang sườn trái!"),
        ("PHÒNG THỦ ĐỒI A1 (FR)", "Tenez le boyau ! Grenade sur le parapet !"),
        ("ĐỒNG ĐỘI XUNG KÍCH", "Hầm ngầm phía trước! Bình minh lên rồi — cắm cờ lên đỉnh A1!"),
    ],
    "hanoi_1946": [
        ("TỰ VỆ THỦ ĐÔ (HÀ NỘI 1946)", "20 giờ 03 — Đèn thành phố tắt rồi! Quyết tử cho Tổ quốc quyết sinh!"),
        ("TỰ VỆ HÀNG ĐÀO", "Đục tường nhà số 14 thông sang cánh trái! Đừng băng giữa phố!"),
        ("CHIẾN SĨ CẢM TỬ", "Xe thiết giáp M8 đầu phố! Yểm trợ tôi ôm Bom Ba Càng lao lên!"),
        ("LÍNH VIỄN CHINH (FR)", "Ils percent les murs ! Couvrez la barricade !"),
    ],
}

WEAPON_ID_MAP = {
    "mosin_m44": "WPN_MosinM44",
    "ppsh41": "WPN_PPSh41",
    "sten_mk2": "WPN_StenMkII",
    "mat49": "WPN_MAT49",
    "bom_ba_cang": "WPN_BomBaCang",
}

WEAPON_CATALOG = [
    ("mosin_m44", "Mosin-Nagant M44 (7.62×54mmR)"),
    ("ppsh41", "PPSh-41 / K-50 (7.62×25mm)"),
    ("sten_mk2", "Sten Mk II (9×19mm)"),
    ("mat49", "MAT-49 (9×19mm)"),
    ("bom_ba_cang", "Bom Ba Càng (Chống Tăng 1946)"),
]


class Project54CloudSession:
    def __init__(self, width: int = 960, height: int = 540, cloud_high_res: bool = False):
        self.width = width
        self.height = height
        self.core = NativeProject54Core()
        self.renderer = CloudBodycamRenderer(width=width, height=height, cloud_high_res=cloud_high_res)

        self.theater_id = "hill_a1"
        self.act = 4
        self.scene: TheaterScene = build_hill_a1_theater(act=4)
        self.renderer.load_scene(self.scene)

        self.weapon_id = "mosin_m44"
        self.core.equip_weapon(self.weapon_id)

        # Player spatial kinematics (Y-up meters)
        self.player_pos = self.scene.spawn_pos.copy()
        self.yaw = float(self.scene.spawn_yaw)
        self.pitch = float(self.scene.spawn_pitch)
        self.stance = 0  # 0=Stand, 1=Crouch, 2=Prone

        # Held input state received from thin browser client / Kaggle ipyevents
        self.keys: Dict[str, bool] = {}
        self.mouse_dx = 0.0
        self.mouse_dy = 0.0
        self.mouse_left = False
        self.mouse_left_edge = False
        self.mouse_right = False

        # Comfort & Optical tuning (5 P0 Motion Sickness toggles!)
        self.comfort = {
            "distortion": 0.48,
            "ca_scale": 0.72,
            "camera_stability": 1.0,
            "grain": 0.052,
            "vignette": 0.42,
        }

        # Combat runtime FX & telemetry
        self.sim_time = 0.0
        self.muzzle_flash = 0.0
        self.impact_pulse = 0.0
        self.mud_splash = 0.0
        self.tnt_detonated = False
        self.kills = 0
        self.callout_idx = 0
        self.callout_timer = 0.0
        self.active_callout = CALLOUTS_VI_FR["hill_a1"][4]
        self.pending_audio_events: List[dict] = []
        self.tracer_lights: List[Tuple[np.ndarray, np.ndarray, float]] = []
        self.last_sim_state: Optional[P54SimState] = None
        self.last_render_ms = 0.0
        self.fps_ema = 30.0

    def switch_theater(self, theater_id: str, act: int = 1):
        self.theater_id = theater_id
        self.act = act
        if theater_id == "hanoi_1946":
            self.scene = build_hanoi_1946_theater()
            self.equip_weapon("sten_mk2")
            self.active_callout = CALLOUTS_VI_FR["hanoi_1946"][0]
        else:
            self.scene = build_hill_a1_theater(act=act)
            self.equip_weapon("mosin_m44")
            idx = min(act, len(CALLOUTS_VI_FR["hill_a1"]) - 1)
            self.active_callout = CALLOUTS_VI_FR["hill_a1"][idx if act == 4 else max(0, act - 1)]
        self.renderer.load_scene(self.scene)
        self.player_pos = self.scene.spawn_pos.copy()
        self.yaw = float(self.scene.spawn_yaw)
        self.pitch = float(self.scene.spawn_pitch)
        self.stance = 0
        self.core.reset_vitals()
        self.pending_audio_events.append({"type": "theater_switch", "theater": theater_id, "act": act})

    def equip_weapon(self, weapon_id: str):
        self.weapon_id = weapon_id
        cpp_id = WEAPON_ID_MAP.get(weapon_id, weapon_id)
        self.core.equip_weapon(cpp_id)

    def trigger_tnt960(self):
        self.tnt_detonated = True
        self.core.trigger_tnt960(self.stance)
        self.impact_pulse = 1.0
        self.mud_splash = 0.95
        self.active_callout = ("SỞ CHỈ HUY TRẬN ĐỊA", "960 kg bộc phá khối vừa nổ rung Đồi A1! Toàn tuyến XUNG PHONG!")
        self.pending_audio_events.append({"type": "tnt960", "intensity": 1.0})
        # Blast nearby French defenders
        for s in self.scene.soldiers:
            if s.faction == "FR" and s.alive and float(np.linalg.norm(s.pos - self.player_pos)) < 24.0:
                s.hp = 0.0
                s.alive = False
                self.kills += 1

    def apply_input_message(self, msg: dict):
        mtype = msg.get("type", "")
        if mtype == "key":
            code = str(msg.get("code", "")).lower()
            down = bool(msg.get("down", False))
            self.keys[code] = down
            if down:
                if code == "keyc":
                    self.stance = 0 if self.stance == 1 else 1
                elif code == "keyz":
                    self.stance = 0 if self.stance == 2 else 2
                elif code == "digit1":
                    self.equip_weapon("mosin_m44")
                elif code == "digit2":
                    self.equip_weapon("ppsh41")
                elif code == "digit3":
                    self.equip_weapon("sten_mk2")
                elif code == "digit4":
                    self.equip_weapon("bom_ba_cang" if self.theater_id == "hanoi_1946" else "mat49")
                elif code == "keyb":
                    self.trigger_tnt960()
        elif mtype == "mouse_move":
            self.mouse_dx += float(msg.get("dx", 0.0))
            self.mouse_dy += float(msg.get("dy", 0.0))
        elif mtype == "mouse_btn":
            btn = int(msg.get("btn", 0))
            down = bool(msg.get("down", False))
            if btn == 0:
                if down and not self.mouse_left:
                    self.mouse_left_edge = True
                self.mouse_left = down
            elif btn == 2:
                self.mouse_right = down
        elif mtype == "switch":
            self.switch_theater(str(msg.get("theater", "hill_a1")), int(msg.get("act", 4)))
        elif mtype == "tnt":
            self.trigger_tnt960()
        elif mtype == "comfort":
            for k in self.comfort:
                if k in msg:
                    self.comfort[k] = float(msg[k])
        elif mtype == "reset":
            self.switch_theater(self.theater_id, self.act)

    def _move_with_collision(self, wish_dx: float, wish_dz: float):
        nx = float(self.player_pos[0]) + wish_dx
        nz = float(self.player_pos[2]) + wish_dz
        # Theater boundary clamps
        nx = max(-10.0, min(10.0, nx))
        nz = max(-42.0, min(8.0, nz))
        # AABB pushout vs thick concrete/brick walls
        rad = 0.36
        py = float(self.player_pos[1]) + 0.9
        for mn, mx, _ in self.scene.colliders:
            if mn[1] <= py <= mx[1]:
                if (mn[0] - rad) < nx < (mx[0] + rad) and (mn[2] - rad) < nz < (mx[2] + rad):
                    # Try sliding X only or Z only
                    ox = float(self.player_pos[0])
                    oz = float(self.player_pos[2])
                    if not ((mn[0] - rad) < ox < (mx[0] + rad) and (mn[2] - rad) < nz < (mx[2] + rad)):
                        nx = ox
                    elif not ((mn[0] - rad) < nx < (mx[0] + rad) and (mn[2] - rad) < oz < (mx[2] + rad)):
                        nz = oz
                    else:
                        nx, nz = ox, oz
        self.player_pos[0] = nx
        self.player_pos[2] = nz

    def _fire_ballistic_ray(self, cam_pos: np.ndarray, fwd: np.ndarray):
        self.muzzle_flash = 1.0
        self.impact_pulse = max(self.impact_pulse, 0.35)
        self.pending_audio_events.append({
            "type": "gunshot",
            "weapon": self.weapon_id,
            "indoor": bool(self.theater_id == "hill_a1" and self.act == 4 and self.player_pos[2] > -32.2),
        })
        # Tracer flash light along barrel path
        self.tracer_lights.append((cam_pos + fwd * 8.5, np.array([18.0, 12.0, 4.5], dtype=np.float32), 7.5))

        # Ray-sphere check against living enemy soldiers using C++20 BallisticsSolver damage!
        best_t = 90.0
        hit_soldier = None
        for s in self.scene.soldiers:
            if not s.alive or s.faction == "VM":
                continue
            center = s.pos + np.array([0.0, 1.08, 0.0], dtype=np.float32)
            oc = center - cam_pos
            proj = float(np.dot(oc, fwd))
            if 0.4 < proj < best_t:
                perp2 = float(np.dot(oc, oc)) - proj * proj
                if perp2 < 0.42 * 0.42:
                    best_t = proj
                    hit_soldier = s

        if hit_soldier is not None:
            res = self.core.eval_ballistic_hit(1, 0.0, best_t, 1)
            dmg = max(55.0, float(res.damage_at_range))
            hit_soldier.hp -= dmg
            hit_soldier.hit_flinch = 1.0
            self.pending_audio_events.append({"type": "hit_confirm", "lethal": hit_soldier.hp <= 0.0})
            if hit_soldier.hp <= 0.0:
                hit_soldier.alive = False
                self.kills += 1
                self.active_callout = ("ĐỒNG ĐỘI XUNG KÍCH", f"Hạ mục tiêu địch cự ly {best_t:.0f}m! Tiếp tục tiến!")

    def step_and_render(self, dt_sec: float) -> Tuple[np.ndarray, dict]:
        t0 = time.perf_counter()
        dt = max(0.005, min(0.08, float(dt_sec)))
        self.sim_time += dt

        # Gather directional inputs
        fwd_in = (1.0 if self.keys.get("keyw") or self.keys.get("arrowup") else 0.0) - (1.0 if self.keys.get("keys") or self.keys.get("arrowdown") else 0.0)
        right_in = (1.0 if self.keys.get("keyd") or self.keys.get("arrowright") else 0.0) - (1.0 if self.keys.get("keya") or self.keys.get("arrowleft") else 0.0)
        lean_in = (1.0 if self.keys.get("keye") else 0.0) - (1.0 if self.keys.get("keyq") else 0.0)

        # Mouse sensitivity -> degrees for Native C++20 FreeAimController!
        sens = 0.16 if not self.mouse_right else 0.09
        look_yaw_deg = self.mouse_dx * sens
        look_pitch_deg = -self.mouse_dy * sens
        self.mouse_dx = 0.0
        self.mouse_dy = 0.0

        is_indoor = 1 if (self.theater_id == "hill_a1" and self.act == 4 and self.player_pos[2] > -32.0) else 0

        pkt = P54InputPacket(
            look_delta_yaw_deg=look_yaw_deg,
            look_delta_pitch_deg=look_pitch_deg,
            move_forward=fwd_in,
            move_right=right_in,
            lean_target=lean_in,
            stance=self.stance,
            fire_pressed=1 if self.mouse_left_edge else 0,
            fire_held=1 if self.mouse_left else 0,
            ads_held=1 if self.mouse_right else 0,
            reload_held=1 if self.keys.get("keyr") else 0,
            sprint_held=1 if self.keys.get("shiftleft") or self.keys.get("shift") else 0,
            bandage_held=1 if self.keys.get("keyh") else 0,
            grenade_pressed=1 if self.keys.get("keyg") else 0,
            grenade_held=1 if self.keys.get("keyg") else 0,
            hold_breath=1 if self.keys.get("shiftleft") and self.mouse_right else 0,
            is_indoor=is_indoor,
            wall_dist_cm=-1.0,
            camera_stability=float(self.comfort["camera_stability"]),
        )
        self.mouse_left_edge = False

        # Step the REAL compiled C++20 Project: 54 Engine!
        st = self.core.tick(pkt, dt)
        self.last_sim_state = st

        # Apply Free-Aim overflow torso turn directly from C++20 FreeAimController!
        self.yaw -= math.radians(st.torso_turn_yaw_deg)
        self.pitch = max(-1.18, min(1.18, self.pitch + math.radians(st.torso_turn_pitch_deg)))

        # Apply physical movement
        speed_m_s = 1.15 if self.stance == 2 else (2.25 if self.stance == 1 else (4.6 if pkt.sprint_held else 3.1))
        sy, cy = math.sin(self.yaw), math.cos(self.yaw)
        fwd_x, fwd_z = -sy, -cy
        rgt_x, rgt_z = cy, -sy
        mag = math.hypot(fwd_in, right_in)
        if mag > 0.01:
            fn, rn = fwd_in / mag, right_in / mag
            self._move_with_collision((fwd_x * fn + rgt_x * rn) * speed_m_s * dt, (fwd_z * fn + rgt_z * rn) * speed_m_s * dt)

        # Compute authoritative True-FP Bodycam camera pose from C++20 IK + Spring Recoil
        harness_m = st.harness_height_cm * 0.01 + st.landing_dip_cm * 0.01 + st.cam_bob_z_cm * 0.01
        lean_lat_m = st.lean_lateral_cm * 0.01 + st.cam_bob_y_cm * 0.01
        cam_pos = np.array([
            float(self.player_pos[0]) + rgt_x * lean_lat_m,
            float(self.player_pos[1]) + harness_m,
            float(self.player_pos[2]) + rgt_z * lean_lat_m,
        ], dtype=np.float32)

        eff_pitch = self.pitch + math.radians(st.cam_rot_pitch_deg * 0.45)
        eff_yaw = self.yaw - math.radians(st.cam_rot_yaw_deg * 0.45)
        eff_roll = math.radians(st.cam_rot_roll_deg * 0.65)

        # Forward aim vector (including Free-Aim Deadzone wrist offset!)
        aim_yaw = eff_yaw - math.radians(st.free_aim_yaw_deg * 0.65)
        aim_pitch = eff_pitch + math.radians(st.free_aim_pitch_deg * 0.65)
        cp, sp = math.cos(aim_pitch), math.sin(aim_pitch)
        aim_fwd = np.array([-math.sin(aim_yaw) * cp, sp, -math.cos(aim_yaw) * cp], dtype=np.float32)

        # Handle Native C++20 Weapon Events
        if st.fired_shot:
            self._fire_ballistic_ray(cam_pos, aim_fwd)
        if st.dry_fired:
            self.pending_audio_events.append({"type": "dry_fire"})
        if st.reload_started:
            self.pending_audio_events.append({"type": "reload"})
        if st.bolt_cycle_started:
            self.pending_audio_events.append({"type": "bolt_cycle"})
        if st.bandage_completed:
            self.active_callout = ("SINH TỒN CHIẾN TRƯỜNG", "Đã cầm máu thành công! Tiếp tục cơ động bám địa hình.")

        # Tick dynamic soldiers (ambient combat, suppression bursts & muzzle flashes)
        self.tracer_lights.clear()
        for s in self.scene.soldiers:
            s.hit_flinch = max(0.0, s.hit_flinch - dt * 4.0)
            s.muzzle_flash = max(0.0, s.muzzle_flash - dt * 11.0)
            if not s.alive:
                continue
            s.patrol_phase += dt * 0.75
            s.pos[0] = s.patrol_origin[0] + math.sin(s.patrol_phase) * 0.35
            s.fire_timer -= dt
            if s.fire_timer <= 0.0:
                s.fire_timer = 1.8 + (hash(s.agent_id) % 100) * 0.025
                s.muzzle_flash = 1.0
                if s.faction == "FR":
                    dist = float(np.linalg.norm(s.pos - self.player_pos))
                    if dist < 24.0:
                        self.core.add_suppression(14.0)
                        self.tracer_lights.append((s.pos + np.array([0.0, 1.35, 0.5], dtype=np.float32), np.array([15.0, 8.5, 3.0], dtype=np.float32), 7.0))
                        self.pending_audio_events.append({"type": "enemy_shot", "dist": dist})

        # Decay transient optical FX
        self.muzzle_flash = max(0.0, self.muzzle_flash - dt * 14.0)
        self.impact_pulse = max(0.0, self.impact_pulse - dt * 3.8)
        self.mud_splash = max(0.0, self.mud_splash - dt * 0.12)

        # Periodic historical callouts
        self.callout_timer += dt
        if self.callout_timer > 9.5:
            self.callout_timer = 0.0
            bank = CALLOUTS_VI_FR.get(self.theater_id, CALLOUTS_VI_FR["hill_a1"])
            self.callout_idx = (self.callout_idx + 1) % len(bank)
            self.active_callout = bank[self.callout_idx]

        # Heartbeat lub-dub pulse from C++20 vitals
        hb = max(0.0, math.sin(self.sim_time * (st.heart_rate_bpm / 60.0) * 6.283)) * (st.suppression * 0.01)

        optics = {
            "distortion": self.comfort["distortion"],
            "ca_scale": self.comfort["ca_scale"],
            "grain": self.comfort["grain"],
            "vignette": self.comfort["vignette"] + st.vignette_alpha * 0.25,
            "mud_splash": self.mud_splash,
            "wound_desat": st.wound_desat,
            "impact_pulse": self.impact_pulse,
            "heartbeat": hb,
        }

        frame_rgb = self.renderer.render_frame(
            scene=self.scene,
            cam_pos=cam_pos,
            cam_yaw=eff_yaw,
            cam_pitch=eff_pitch,
            cam_roll=eff_roll,
            weapon_id=self.weapon_id,
            weapon_offset_cm=(st.weapon_loc_x_cm, st.weapon_loc_y_cm, st.weapon_loc_z_cm),
            weapon_rot_deg=(st.weapon_rot_pitch_deg, st.weapon_rot_yaw_deg, st.weapon_rot_roll_deg),
            free_aim_deg=(st.free_aim_yaw_deg, st.free_aim_pitch_deg),
            ads_alpha=st.ads_alpha,
            optics=optics,
            dt_sec=dt,
            sim_time=self.sim_time,
            muzzle_flash_alpha=self.muzzle_flash,
            tracer_lights=self.tracer_lights,
        )

        self.last_render_ms = (time.perf_counter() - t0) * 1000.0
        inst_fps = 1000.0 / max(1.0, self.last_render_ms)
        self.fps_ema = self.fps_ema * 0.85 + inst_fps * 0.15

        events = list(self.pending_audio_events)
        self.pending_audio_events.clear()

        telemetry = {
            "theater": self.theater_id,
            "act": self.act,
            "weapon": self.weapon_id,
            "ammo": int(st.ammo_in_mag),
            "reserve": int(st.reserve_ammo),
            "mag_cap": int(st.mag_capacity),
            "health": round(float(st.health), 1),
            "stamina": round(float(st.stamina), 1),
            "bleeding": bool(st.is_bleeding),
            "bandages": int(st.bandage_count),
            "bpm": int(round(st.heart_rate_bpm)),
            "stance": self.stance,
            "ev100": round(float(self.renderer.current_ev), 2),
            "render_ms": round(self.last_render_ms, 1),
            "server_fps": round(self.fps_ema, 1),
            "gpu": self.renderer.gpu_renderer,
            "kills": self.kills,
            "speaker": self.active_callout[0],
            "callout": self.active_callout[1],
            "audio": events,
        }
        return frame_rgb, telemetry

    def encode_jpeg(self, frame_rgb: np.ndarray, quality: int = 84) -> bytes:
        bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)
        ok, buf = cv2.imencode(".jpg", bgr, [int(cv2.IMWRITE_JPEG_QUALITY), int(quality)])
        return buf.tobytes() if ok else b""
