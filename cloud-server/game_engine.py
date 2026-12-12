"""
Project: 54 — Authoritative Cloud Game Server Session Engine (Full Dual-Theater Campaign).
Combines:
  1. Native compiled C++20 Core (libproject54_core.so / project54_core.dll)
     -> FreeAimController, SpringRecoilSolver, BallisticsSolver (8-material penetration),
        WeaponStateMachine, HealthSuppression (bleeding + bandage + 960kg TNT), TrueFirstPersonIK
  2. Complete Dual-Theater Historical Campaigns:
     - Theater 1: Hill A1 (Eliane 2, Dien Bien Phu 6-7/5/1954) — 4 Acts:
         Act 1 Wet Night Trench -> Act 2 Pillbox -> Act 3 960 kg TNT Blast -> Act 4 Dark Bunker -> Plant Victory Flag!
     - Theater 2: Hanoi 19/12/1946 Colonial Street CQB:
         Street Barricade Firefight -> [F] 14cm Brick Wall Breach -> [4] Bom Ba Cang vs M8 Armored Car!
  3. Tactical Enemy/Allied AI (cover peek, suppression duck, tracer bursts, incoming OF-37 grenades)
  4. Server-Side OpenGL Deferred PBR + Multi-Bounce SSGI + Shadowed Volumetric God-Rays + 12-Step POM + Bodycam Optics
"""
from __future__ import annotations

import math
import random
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
        ("ĐỒNG ĐỘI XUNG KÍCH", "Hầm ngầm phía trước! Bình minh lên rồi — hạ địch và cắm cờ [F] lên đỉnh A1!"),
    ],
    "hanoi_1946": [
        ("TỰ VỆ THỦ ĐÔ (HÀ NỘI 1946)", "20 giờ 03 — Đèn thành phố tắt rồi! Quyết tử cho Tổ quốc quyết sinh!"),
        ("TỰ VỆ HÀNG ĐÀO", "Lại gần tường gạch đánh dấu X bên trái, nhấn [F] đục tường thông nhà!"),
        ("CHIẾN SĨ CẢM TỬ", "Xe thiết giáp M8 đầu phố! Đổi [4] Bom Ba Càng lao sát phá hủy nó!"),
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

WEAPON_DISPLAY = {
    "mosin_m44": "Mosin-Nagant M44",
    "ppsh41": "PPSh-41 / K-50",
    "sten_mk2": "Sten Mk II",
    "mat49": "MAT-49",
    "bom_ba_cang": "Bom Ba Càng (1946)",
}


class Project54CloudSession:
    def __init__(self, width: int = 1280, height: int = 720, cloud_high_res: bool = False):
        self.width = width
        self.height = height
        self.core = NativeProject54Core()
        self.renderer = CloudBodycamRenderer(width=width, height=height, cloud_high_res=cloud_high_res)
        self.rng = random.Random(19540507)

        self.theater_id = "hill_a1"
        self.act = 4
        self.scene: TheaterScene = build_hill_a1_theater(act=4)
        self.renderer.load_scene(self.scene)

        self.weapon_id = "mosin_m44"
        self.equip_weapon(self.weapon_id)

        # Player spatial kinematics (Y-up meters)
        self.player_pos = self.scene.spawn_pos.copy()
        self.yaw = float(self.scene.spawn_yaw)
        self.pitch = float(self.scene.spawn_pitch)
        self.stance = 0  # 0=Stand, 1=Crouch, 2=Prone

        # Input state
        self.keys: Dict[str, bool] = {}
        self.mouse_dx = 0.0
        self.mouse_dy = 0.0
        self.mouse_left = False
        self.mouse_left_edge = False
        self.mouse_right = False
        self.interact_edge = False
        self.grenade_edge = False

        # Comfort & Optical tuning (5 P0 Motion Sickness toggles!)
        self.comfort = {
            "distortion": 0.44,
            "ca_scale": 0.62,
            "camera_stability": 1.0,
            "grain": 0.026,
            "vignette": 0.38,
        }

        # Campaign progression & combat telemetry (boot in 'briefing' pause so start modal NEVER kills player!)
        self._reset_campaign_state(initial_status="briefing")
        self.last_sim_state: Optional[P54SimState] = None
        self.last_render_ms = 0.0
        self.fps_ema = 35.0

    def _reset_campaign_state(self, initial_status: str = "playing"):
        self.sim_time = 0.0
        self.mission_elapsed = 0.0
        self.campaign_status = initial_status  # briefing | playing | victory | defeated
        self.spawn_grace_timer = 2.0
        self.victory_title = ""
        self.victory_summary = ""
        self.muzzle_flash = 0.0
        self.impact_pulse = 0.0
        self.mud_splash = 0.0
        self.damage_flash = 0.0
        self.hit_marker = 0.0
        self.hit_lethal = False
        self.hit_headshot = False
        self.is_reloading = False
        self.reload_ui_timer = 0.0
        self.tnt_detonated = False
        self.wall_breached = False
        self.m8_destroyed = False
        self.flag_planted = False
        self.flag_raise_alpha = 0.0
        self.grenades_left = 3
        self.shots_fired = 0
        self.shots_hit = 0
        self.kills = 0
        self.callout_idx = 0
        self.callout_timer = 0.0
        self.active_callout = CALLOUTS_VI_FR.get(self.theater_id, CALLOUTS_VI_FR["hill_a1"])[0]
        self.pending_audio_events: List[dict] = []
        self.tracer_lights: List[Tuple[np.ndarray, np.ndarray, float]] = []
        self.active_tracers: List[dict] = []
        self.active_grenades: List[dict] = []
        self.active_blasts: List[dict] = []

    def switch_theater(self, theater_id: str, act: int = 1):
        self.theater_id = theater_id
        self.act = act
        if theater_id == "hanoi_1946":
            self.scene = build_hanoi_1946_theater()
            self.equip_weapon("sten_mk2")
        else:
            self.scene = build_hill_a1_theater(act=act)
            self.equip_weapon("mosin_m44")
        self.renderer.load_scene(self.scene)
        self.player_pos = self.scene.spawn_pos.copy()
        self.yaw = float(self.scene.spawn_yaw)
        self.pitch = float(self.scene.spawn_pitch)
        self.stance = 0
        self.core.reset_vitals()
        self._reset_campaign_state(initial_status="playing")
        if theater_id == "hanoi_1946":
            self.active_callout = CALLOUTS_VI_FR["hanoi_1946"][0]
        else:
            idx = 4 if act == 4 else max(0, min(act - 1, 3))
            self.active_callout = CALLOUTS_VI_FR["hill_a1"][idx]
        self.pending_audio_events.append({"type": "theater_switch", "theater": theater_id, "act": act})

    def equip_weapon(self, weapon_id: str):
        self.weapon_id = weapon_id
        self.is_reloading = False
        self.reload_ui_timer = 0.0
        cpp_id = WEAPON_ID_MAP.get(weapon_id, weapon_id)
        self.core.equip_weapon(cpp_id)

    def _spawn_explosion(self, origin: np.ndarray, radius_m: float, power: float = 1.0, damage_enemies: bool = True, damage_player: bool = True):
        # Visual HDR Fireball + 4 expanding dark smoke clouds + point light shock
        self.active_blasts.append({"pos": origin.copy(), "scale": 0.8 * power, "max_scale": 3.2 * power, "age": 0.0, "life": 0.55, "is_fire": True, "rot": self.rng.uniform(0, 6.28)})
        for _ in range(4):
            off = np.array([self.rng.uniform(-1.1, 1.1), self.rng.uniform(0.3, 1.4), self.rng.uniform(-1.1, 1.1)], dtype=np.float32) * power
            self.active_blasts.append({"pos": origin + off, "scale": 0.9 * power, "max_scale": 3.8 * power, "age": 0.0, "life": 2.4, "is_fire": False, "rot": self.rng.uniform(0, 6.28)})

        pdist = float(np.linalg.norm(origin - self.player_pos))
        if pdist < radius_m * 1.8:
            shake = max(0.25, 1.0 - pdist / (radius_m * 1.8)) * power
            self.impact_pulse = max(self.impact_pulse, min(1.0, shake))
            if pdist < radius_m * 1.1:
                self.mud_splash = max(self.mud_splash, min(0.95, shake * 0.9))
            if damage_player and pdist < radius_m:
                dmg = (1.0 - pdist / radius_m) * 65.0 * (0.45 if self.stance == 2 else 1.0)
                if dmg > 8.0:
                    self.core.apply_damage(dmg)
                    self.damage_flash = 0.85

        if damage_enemies:
            for s in self.scene.soldiers:
                if s.faction == "FR" and s.alive:
                    edist = float(np.linalg.norm(s.pos - origin))
                    if edist < radius_m * 1.25:
                        s.hp = 0.0
                        s.alive = False
                        self.kills += 1
                        self.hit_marker = 0.45
                        self.hit_lethal = True

    def trigger_tnt960(self):
        if self.tnt_detonated or self.theater_id != "hill_a1":
            return
        self.tnt_detonated = True
        self.core.trigger_tnt960(self.stance)
        blast_pos = np.array([0.8, float(self.player_pos[1]) + 1.2, float(self.player_pos[2]) - 8.5], dtype=np.float32)
        self._spawn_explosion(blast_pos, radius_m=18.0, power=2.2, damage_enemies=True, damage_player=False)
        self.impact_pulse = 1.0
        self.mud_splash = 0.95
        self.active_callout = ("SỞ CHỈ HUY TRẬN ĐỊA", "960 kg bộc phá khối vừa nổ rung Đồi A1! Toàn tuyến XUNG PHONG!")
        self.pending_audio_events.append({"type": "tnt960", "intensity": 1.0})

    def trigger_interact(self):
        """Contextual [F] interaction: Breach 14cm wall in Hanoi 1946, Plant Victory Flag on Hill A1 Act 4, or Advance Act."""
        if self.campaign_status != "playing":
            return
        if self.theater_id == "hanoi_1946":
            if not self.wall_breached and self.scene.breach_walls:
                bw = self.scene.breach_walls[0]
                if float(np.linalg.norm(bw.center - self.player_pos)) < 7.5:
                    self.wall_breached = True
                    bw.breached = True
                    self._spawn_explosion(bw.center, radius_m=4.0, power=1.1, damage_enemies=True, damage_player=False)
                    self.pending_audio_events.append({"type": "grenade_blast", "intensity": 0.9})
                    self.active_callout = ("TỰ VỆ HÀNG ĐÀO", "Đục tường thông nhà thành công! Đổi [4] Bom Ba Càng lao lên đánh xe M8!")
                    return
            if not self.m8_destroyed and self.scene.m8_pos is not None:
                if float(np.linalg.norm(self.scene.m8_pos - self.player_pos)) < 7.5:
                    self._destroy_m8_armored_car()
                    return
        else:
            # Hill A1: Plant Flag on Summit in Act 4 OR Advance to Next Act when cleared!
            if self.act == 4 and self.scene.flag_pos is not None and not self.flag_planted:
                if float(np.linalg.norm(self.scene.flag_pos[[0, 2]] - self.player_pos[[0, 2]])) < 7.5:
                    self.flag_planted = True
                    self.pending_audio_events.append({"type": "victory"})
                    self.active_callout = ("CHIẾN THẮNG ĐIỆN BIÊN PHỦ — 7/5/1954", "Cờ Quyết Chiến Quyết Thắng đã tung bay trên đỉnh Đồi A1!")
                    self.campaign_status = "victory"
                    self.victory_title = "CHIẾN THẮNG ĐỒI A1 (7/5/1954)"
                    self.victory_summary = "Tổ Xung Kích đã vượt chiến hào đêm, kích nổ bộc phá 960 kg và cắm cờ chiến thắng trên đỉnh Đồi A1!"
                    return
            elif self.act < 4:
                # Enforce objective completion before advancing acts via [F]!
                act_enemies = [s for s in self.scene.soldiers if s.faction == "FR" and s.alive and s.act == self.act]
                if self.act in (1, 2) and act_enemies:
                    self.active_callout = ("SỞ CHỈ HUY", f"Còn {len(act_enemies)} lính địch chặn đường — hạ sạch trước khi xung phong!")
                    return
                if self.act == 3 and not self.tnt_detonated:
                    self.active_callout = ("CÔNG BINH ĐỒI A1", "Bò thấp [Z] và nhấn [B] kích nổ khối 960 kg TNT trước khi xung phong!")
                    return
                self.switch_theater("hill_a1", self.act + 1)

    def _destroy_m8_armored_car(self):
        if self.m8_destroyed or self.scene.m8_pos is None:
            return
        self.m8_destroyed = True
        self._spawn_explosion(self.scene.m8_pos + np.array([0.0, 1.2, 0.0], dtype=np.float32), radius_m=9.5, power=1.9, damage_enemies=True, damage_player=False)
        self.pending_audio_events.append({"type": "tnt960", "intensity": 0.95})
        self.pending_audio_events.append({"type": "victory"})
        self.active_callout = ("TỰ VỆ THỦ ĐÔ — HÀ NỘI 1946", "Xe thiết giáp M8 bốc cháy rồi! Giữ vững chiến lũy Hàng Đào!")
        self.campaign_status = "victory"
        self.victory_title = "GIỮ VỮNG PHỐ CỔ HÀNG ĐÀO (19/12/1946)"
        self.victory_summary = "Đội Tự Vệ Thủ Đô đã đục tường thông nhà, đánh tan tuần tra đối phương và dùng Bom Ba Càng phá hủy xe thiết giáp M8!"

    def _throw_player_grenade(self, cam_pos: np.ndarray, fwd: np.ndarray):
        if self.grenades_left <= 0:
            return
        self.grenades_left -= 1
        vel = fwd * 14.5 + np.array([0.0, 4.2, 0.0], dtype=np.float32)
        self.active_grenades.append({
            "pos": cam_pos + fwd * 0.6,
            "vel": vel,
            "fuse": 2.3,
            "enemy": False,
        })
        self.pending_audio_events.append({"type": "grenade_throw"})
        self.active_callout = ("TỔ XUNG KÍCH SỐ 3", f"Đã ném thủ pháo! (Còn {self.grenades_left} quả)")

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
                elif code == "keyf":
                    self.interact_edge = True
                elif code == "keyg":
                    self.grenade_edge = True
                elif code == "space":
                    self.mouse_left_edge = True
                    self.mouse_left = True
            else:
                if code == "space":
                    self.mouse_left = False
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
        elif mtype == "start":
            if self.campaign_status == "briefing":
                self.campaign_status = "playing"
                self.spawn_grace_timer = 2.0
        elif mtype == "switch":
            self.switch_theater(str(msg.get("theater", "hill_a1")), int(msg.get("act", 4)))
        elif mtype == "tnt":
            self.trigger_tnt960()
        elif mtype == "interact":
            self.interact_edge = True
        elif mtype == "grenade":
            self.grenade_edge = True
        elif mtype == "weapon":
            self.equip_weapon(str(msg.get("id", "mosin_m44")))
        elif mtype == "comfort":
            for k in self.comfort:
                if k in msg:
                    self.comfort[k] = float(msg[k])
        elif mtype == "reset":
            self.switch_theater(self.theater_id, self.act)

    @staticmethod
    def _ray_aabb_t(origin: np.ndarray, direction: np.ndarray, mn: np.ndarray, mx: np.ndarray, max_dist: float) -> Optional[float]:
        """Exact 3D slab ray-vs-AABB intersection returning hit distance t in [0.05, max_dist] or None."""
        tmin = 0.05
        tmax = max_dist
        for axis in range(3):
            o = float(origin[axis])
            d = float(direction[axis])
            bmin = float(mn[axis])
            bmax = float(mx[axis])
            if abs(d) < 1e-6:
                if o < bmin or o > bmax:
                    return None
            else:
                inv_d = 1.0 / d
                t1 = (bmin - o) * inv_d
                t2 = (bmax - o) * inv_d
                if t1 > t2:
                    t1, t2 = t2, t1
                if t1 > tmin:
                    tmin = t1
                if t2 < tmax:
                    tmax = t2
                if tmin > tmax:
                    return None
        return tmin

    def _raycast_world_t(self, origin: np.ndarray, direction: np.ndarray, max_dist: float) -> float:
        """Casts a 3D ray against ALL solid walls, sandbag cover colliders & unbreached brick walls."""
        best = max_dist
        for mn, mx, _ in self.scene.colliders:
            t = self._ray_aabb_t(origin, direction, mn, mx, best)
            if t is not None and t < best:
                best = t
        for bw in self.scene.breach_walls:
            if not bw.breached:
                half = bw.size * 0.5
                t = self._ray_aabb_t(origin, direction, bw.center - half, bw.center + half, best)
                if t is not None and t < best:
                    best = t
        return best

    def _has_line_of_sight(self, p0: np.ndarray, p1: np.ndarray) -> bool:
        delta = p1 - p0
        dist = float(np.linalg.norm(delta))
        if dist < 0.15:
            return True
        direction = delta / dist
        hit_t = self._raycast_world_t(p0, direction, dist - 0.15)
        return hit_t >= (dist - 0.18)

    def _move_with_collision(self, wish_dx: float, wish_dz: float):
        nx = float(self.player_pos[0]) + wish_dx
        nz = float(self.player_pos[2]) + wish_dz
        nx = max(-10.0, min(10.0, nx))
        nz = max(-42.0, min(8.0, nz))
        rad = 0.36
        py = float(self.player_pos[1]) + 0.55
        for mn, mx, _ in self.scene.colliders:
            if mn[1] <= py <= mx[1]:
                if (mn[0] - rad) < nx < (mx[0] + rad) and (mn[2] - rad) < nz < (mx[2] + rad):
                    ox, oz = float(self.player_pos[0]), float(self.player_pos[2])
                    if not ((mn[0] - rad) < ox < (mx[0] + rad) and (mn[2] - rad) < nz < (mx[2] + rad)):
                        nx = ox
                    elif not ((mn[0] - rad) < nx < (mx[0] + rad) and (mn[2] - rad) < oz < (mx[2] + rad)):
                        nz = oz
                    else:
                        nx, nz = ox, oz
        # Unbreached brick wall also blocks movement until blasted with [F]
        for bw in self.scene.breach_walls:
            if not bw.breached:
                mn = bw.center - bw.size * 0.5
                mx = bw.center + bw.size * 0.5
                if (mn[0] - rad) < nx < (mx[0] + rad) and (mn[2] - rad) < nz < (mx[2] + rad):
                    nx, nz = float(self.player_pos[0]), float(self.player_pos[2])
        self.player_pos[0] = nx
        self.player_pos[2] = nz
        # Smooth terrain height tracking so walking across slopes, trenches & sidewalks NEVER sinks into earth!
        if self.scene.ground_height_fn is not None:
            target_y = float(self.scene.ground_height_fn(nx, nz))
            cur_y = float(self.player_pos[1])
            self.player_pos[1] = cur_y + (target_y - cur_y) * 0.45

    def _spawn_tracer(self, start: np.ndarray, direction: np.ndarray, length_m: float = 28.0):
        yaw = math.atan2(-float(direction[0]), -float(direction[2]))
        pitch = math.asin(max(-0.98, min(0.98, float(direction[1]))))
        self.active_tracers.append({
            "pos": start + direction * 2.2,
            "dir": direction.copy(),
            "yaw": yaw,
            "pitch": pitch,
            "dist": 0.0,
            "max_dist": length_m,
            "speed": 95.0,
        })

    def _fire_ballistic_ray(self, cam_pos: np.ndarray, fwd: np.ndarray):
        self.shots_fired += 1

        # Special 1946 Bom Ba Cang Anti-Armor Lunge Mine melee charge!
        if self.weapon_id == "bom_ba_cang":
            if self.theater_id == "hanoi_1946" and self.scene.m8_pos is not None and not self.m8_destroyed:
                d_m8 = float(np.linalg.norm(self.scene.m8_pos - self.player_pos))
                if d_m8 < 7.8:
                    self._destroy_m8_armored_car()
                    return
            self._spawn_explosion(cam_pos + fwd * 2.4, radius_m=4.5, power=1.2, damage_enemies=True, damage_player=False)
            self.pending_audio_events.append({"type": "grenade_blast", "intensity": 0.85})
            return

        self.muzzle_flash = 1.0
        self.impact_pulse = max(self.impact_pulse, 0.30)
        is_indoor = bool(self.theater_id == "hill_a1" and self.act == 4 and self.player_pos[2] > -32.2)
        self.pending_audio_events.append({
            "type": "gunshot",
            "weapon": self.weapon_id,
            "indoor": is_indoor,
        })
        # Compute exact solid wall/sandbag obstruction distance so player shots NEVER shoot through walls!
        wall_t = self._raycast_world_t(cam_pos, fwd, 90.0)
        self._spawn_tracer(cam_pos + fwd * 0.7, fwd, min(32.0, wall_t))

        # Suppress & hit-check enemies strictly in front of solid cover (with real Headshot detection!)
        best_t = min(90.0, wall_t)
        hit_soldier = None
        hit_headshot = False
        for s in self.scene.soldiers:
            if not s.alive or s.faction == "VM":
                continue
            if self.theater_id == "hill_a1" and s.act != self.act:
                continue
            center = s.pos + np.array([0.0, 0.96, 0.0], dtype=np.float32)
            oc = center - cam_pos
            proj = float(np.dot(oc, fwd))
            if 0.4 < proj < best_t:
                perp2 = float(np.dot(oc, oc)) - proj * proj
                if perp2 < 2.2 * 2.2:
                    s.suppression = min(100.0, s.suppression + 36.0)
                # Check head hitbox (radius 0.24m around y + 1.38m) & torso hitbox (radius 0.50m)
                head_c = s.pos + np.array([0.0, 1.38, 0.0], dtype=np.float32)
                oc_h = head_c - cam_pos
                proj_h = float(np.dot(oc_h, fwd))
                perp2_h = float(np.dot(oc_h, oc_h)) - proj_h * proj_h
                if 0.4 < proj_h < best_t and perp2_h < 0.25 * 0.25:
                    best_t = proj_h
                    hit_soldier = s
                    hit_headshot = True
                elif perp2 < 0.50 * 0.50:
                    best_t = proj
                    hit_soldier = s
                    hit_headshot = False

        if hit_soldier is not None:
            self.shots_hit += 1
            hit_zone = 0 if hit_headshot else 1
            res = self.core.eval_ballistic_hit(1, 0.0, best_t, hit_zone)
            dmg = 150.0 if hit_headshot else max(55.0, float(res.damage_at_range))
            hit_soldier.hp -= dmg
            hit_soldier.hit_flinch = 1.0
            self.hit_marker = 0.30
            self.hit_headshot = hit_headshot
            self.hit_lethal = hit_soldier.hp <= 0.0
            self.pending_audio_events.append({"type": "hit_confirm", "lethal": self.hit_lethal, "headshot": hit_headshot})
            if self.hit_lethal:
                hit_soldier.alive = False
                self.kills += 1
                if hit_headshot:
                    self.active_callout = ("TỔ XUNG KÍCH", f"Bắn trúng đầu hạ gọn mục tiêu ({best_t:.0f}m)!")
                else:
                    self.active_callout = ("ĐỒNG ĐỘI XUNG KÍCH", f"Hạ mục tiêu địch cự ly {best_t:.0f}m! Tiếp tục áp sát!")

    def _compute_objective_and_prompt(self) -> Tuple[str, float, str]:
        if self.campaign_status == "victory":
            return self.victory_title, 0.0, ""
        if self.campaign_status == "defeated":
            return "BẠN ĐÃ HY SINH — NHẤN CHƠI LẠI", 0.0, ""

        fr_alive = [s for s in self.scene.soldiers if s.faction == "FR" and s.alive]
        if self.theater_id == "hanoi_1946":
            if not self.wall_breached and self.scene.breach_walls:
                bw = self.scene.breach_walls[0]
                d = float(np.linalg.norm(bw.center - self.player_pos))
                prompt = "[F] ĐẶT BỘC PHÁ ĐỤC TƯỜNG GẠCH 14cm" if d < 7.5 else ""
                return f"HÀ NỘI 1946: Đục tường thông nhà [F] & tiêu diệt địch ({len(fr_alive)} còn lại)", d, prompt
            if not self.m8_destroyed and self.scene.m8_pos is not None:
                d = float(np.linalg.norm(self.scene.m8_pos - self.player_pos))
                if self.weapon_id == "bom_ba_cang":
                    prompt = "[F] hoặc BẮN: ĐÂM BOM BA CÀNG PHÁ XE M8!" if d < 7.8 else "Đang cầm Bom Ba Càng — Áp sát xe M8 phía trước!"
                else:
                    prompt = "[F] hoặc [4]+BẮN: ĐÂM BOM BA CÀNG PHÁ XE M8!" if d < 7.8 else "Đổi [4] Bom Ba Càng & áp sát xe M8"
                return "HÀ NỘI 1946: Dùng Bom Ba Càng [4] phá hủy xe thiết giáp M8!", d, prompt
            return "GIỮ VỮNG HÀNG ĐÀO!", 0.0, ""

        # Hill A1 1954 4-Act Campaign Objectives
        act_enemies = [s for s in fr_alive if s.act == self.act]
        if self.act == 1:
            if act_enemies:
                d = min(float(np.linalg.norm(s.pos - self.player_pos)) for s in act_enemies)
                return f"HỒI 1/4 (HÀO ĐÊM): Hạ lính Pháp chặn cửa hào ({len(act_enemies)} tên)", d, ""
            return "HỒI 1 HOÀN TẤT — Tiến sang Hồi 2 (Lô Cốt Tiền Tiêu)", 0.0, "[F] CHUYỂN SANG HỒI 2 · LÔ CỐT"
        if self.act == 2:
            if act_enemies:
                d = min(float(np.linalg.norm(s.pos - self.player_pos)) for s in act_enemies)
                return f"HỒI 2/4 (LÔ CỐT): Tiêu diệt hỏa điểm Pháp ({len(act_enemies)} tên)", d, ""
            return "HỒI 2 HOÀN TẤT — Tiến vào Hồi 3 (Kích Nổ 960kg TNT)", 0.0, "[F] CHUYỂN SANG HỒI 3 · BỘC PHÁ 960KG"
        if self.act == 3:
            if not self.tnt_detonated:
                return "HỒI 3/4 (960KG TNT): Bò thấp [Z] trú ẩn & nhấn [B] kích nổ khối thuốc nổ!", 8.5, "[B] KÍCH NỔ 960 KG TNT ĐỒI A1"
            return "HỐ BỘC PHÁ ĐÃ MỞ! Xung phong vào Hồi 4 (Hầm Ngầm → Bình Minh)", 0.0, "[F] XUNG PHONG VÀO HỒI 4 · ĐỈNH A1"
        # Act 4: Underground Bunker -> Summit Victory Flag!
        if self.scene.flag_pos is not None:
            d = float(np.linalg.norm(self.scene.flag_pos[[0, 2]] - self.player_pos[[0, 2]]))
            if act_enemies and d > 7.5:
                return f"HỒI 4/4 (ĐỈNH A1): Vượt cửa Hầm Ngầm, hạ {len(act_enemies)} lính Pháp & cắm cờ!", d, ""
            prompt = "[F] CẮM CỜ CHIẾN THẮNG LÊN ĐỈNH ĐỒI A1!" if d < 7.5 else ""
            return "HỒI 4/4 (BÌNH MINH A1): Áp sát cột cờ đỉnh đồi & nhấn [F] cắm cờ!", d, prompt
        return "ĐỒI A1 1954", 0.0, ""

    def step_and_render(self, dt_sec: float) -> Tuple[np.ndarray, dict]:
        t0 = time.perf_counter()
        dt = max(0.005, min(0.08, float(dt_sec)))
        self.sim_time += dt
        if self.campaign_status == "playing":
            self.mission_elapsed += dt
            if self.spawn_grace_timer > 0.0:
                self.spawn_grace_timer = max(0.0, self.spawn_grace_timer - dt)

        # Keyboard directional + Colab-iframe-safe camera rotation (J/L/I/K or Arrow keys!)
        fwd_in = (1.0 if self.keys.get("keyw") else 0.0) - (1.0 if self.keys.get("keys") else 0.0)
        right_in = (1.0 if self.keys.get("keyd") else 0.0) - (1.0 if self.keys.get("keya") else 0.0)
        lean_in = (1.0 if self.keys.get("keye") else 0.0) - (1.0 if self.keys.get("keyq") else 0.0)

        key_turn_yaw = ((1.0 if (self.keys.get("arrowright") or self.keys.get("keyl")) else 0.0)
                        - (1.0 if (self.keys.get("arrowleft") or self.keys.get("keyj")) else 0.0)) * 95.0 * dt
        key_turn_pitch = ((1.0 if (self.keys.get("arrowup") or self.keys.get("keyi")) else 0.0)
                          - (1.0 if (self.keys.get("arrowdown") or self.keys.get("keyk")) else 0.0)) * 65.0 * dt

        sens = 0.16 if not self.mouse_right else 0.09
        look_yaw_deg = self.mouse_dx * sens + key_turn_yaw
        look_pitch_deg = -self.mouse_dy * sens + key_turn_pitch
        self.mouse_dx = 0.0
        self.mouse_dy = 0.0

        is_indoor = 1 if (self.theater_id == "hill_a1" and self.act == 4 and self.player_pos[2] > -32.0) else 0

        pkt = P54InputPacket(
            look_delta_yaw_deg=look_yaw_deg,
            look_delta_pitch_deg=look_pitch_deg,
            move_forward=fwd_in if self.campaign_status == "playing" else 0.0,
            move_right=right_in if self.campaign_status == "playing" else 0.0,
            lean_target=lean_in,
            stance=self.stance,
            fire_pressed=1 if (self.mouse_left_edge and self.campaign_status == "playing") else 0,
            fire_held=1 if (self.mouse_left and self.campaign_status == "playing") else 0,
            ads_held=1 if self.mouse_right else 0,
            reload_held=1 if self.keys.get("keyr") else 0,
            sprint_held=1 if self.keys.get("shiftleft") or self.keys.get("shift") else 0,
            bandage_held=1 if self.keys.get("keyh") else 0,
            grenade_pressed=0,
            grenade_held=0,
            hold_breath=1 if self.keys.get("shiftleft") and self.mouse_right else 0,
            is_indoor=is_indoor,
            wall_dist_cm=-1.0,
            camera_stability=float(self.comfort["camera_stability"]),
        )
        self.mouse_left_edge = False

        # Step REAL compiled Native C++20 Engine Core!
        st = self.core.tick(pkt, dt)
        self.last_sim_state = st

        if st.health <= 0.0 and self.campaign_status == "playing":
            self.campaign_status = "defeated"
            self.active_callout = ("TRẬN ĐỊA THẤT THỦ", "Bạn đã hy sinh! Nhấn 'Chơi Lại' để tiếp tục chiến dịch.")

        # Apply Free-Aim overflow torso turn
        self.yaw -= math.radians(st.torso_turn_yaw_deg)
        self.pitch = max(-1.18, min(1.18, self.pitch + math.radians(st.torso_turn_pitch_deg)))

        # Apply physical movement
        speed_m_s = 1.35 if self.stance == 2 else (2.45 if self.stance == 1 else (4.9 if pkt.sprint_held else 3.4))
        sy, cy = math.sin(self.yaw), math.cos(self.yaw)
        fwd_x, fwd_z = -sy, -cy
        rgt_x, rgt_z = cy, -sy
        mag = math.hypot(fwd_in, right_in)
        if mag > 0.01 and self.campaign_status == "playing":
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

        aim_yaw = eff_yaw - math.radians(st.free_aim_yaw_deg * 0.65)
        aim_pitch = eff_pitch + math.radians(st.free_aim_pitch_deg * 0.65)
        cp, sp = math.cos(aim_pitch), math.sin(aim_pitch)
        aim_fwd = np.array([-math.sin(aim_yaw) * cp, sp, -math.cos(aim_yaw) * cp], dtype=np.float32)

        # Process interactions & grenades
        if self.interact_edge:
            self.interact_edge = False
            self.trigger_interact()
        if self.grenade_edge:
            self.grenade_edge = False
            self._throw_player_grenade(cam_pos, aim_fwd)

        # Handle Native C++20 Weapon Events
        if st.fired_shot:
            self._fire_ballistic_ray(cam_pos, aim_fwd)
        if st.dry_fired:
            self.pending_audio_events.append({"type": "dry_fire"})
        if st.reload_started:
            self.is_reloading = True
            self.reload_ui_timer = 2.8
            self.pending_audio_events.append({"type": "reload"})
        if st.reload_completed:
            self.is_reloading = False
            self.reload_ui_timer = 0.0
        if self.is_reloading:
            self.reload_ui_timer -= dt
            if self.reload_ui_timer <= 0.0:
                self.is_reloading = False
        if st.bolt_cycle_started:
            self.pending_audio_events.append({"type": "bolt_cycle"})
        if st.bandage_completed:
            self.active_callout = ("SINH TỒN CHIẾN TRƯỜNG", "Đã quấn băng cầm máu thành công! Tiếp tục cơ động.")

        # Flag raising animation on victory
        if self.flag_planted:
            self.flag_raise_alpha = min(1.0, self.flag_raise_alpha + dt * 0.65)

        # Tick Tactical AI Soldiers (strict active-Act filter + REAL 3D Ray-vs-AABB Line-of-Sight!)
        self.tracer_lights.clear()
        player_eye = cam_pos.copy()
        for s in self.scene.soldiers:
            s.hit_flinch = max(0.0, s.hit_flinch - dt * 4.0)
            s.muzzle_flash = max(0.0, s.muzzle_flash - dt * 11.0)
            s.suppression = max(0.0, s.suppression - dt * 15.0)
            if not s.alive:
                continue
            # Only simulate combat for soldiers belonging to the current active theater Act!
            if self.theater_id == "hill_a1" and s.act != self.act:
                continue

            s.patrol_phase += dt * 0.85
            s.pos[0] = s.patrol_origin[0] + math.sin(s.patrol_phase) * 0.36

            if s.faction == "FR" and self.campaign_status == "playing" and self.spawn_grace_timer <= 0.0:
                enemy_eye = s.pos + np.array([0.0, 1.25, 0.0], dtype=np.float32)
                to_p = player_eye - enemy_eye
                dist = float(np.linalg.norm(to_p))
                if dist < 24.0 and s.suppression < 55.0:
                    has_los = self._has_line_of_sight(enemy_eye, player_eye)
                    if has_los:
                        s.yaw = math.atan2(float(to_p[0]), float(to_p[2]))
                        s.fire_timer -= dt
                        if s.fire_timer <= 0.0:
                            s.shots_burst += 1
                            s.fire_timer = 1.9 + self.rng.uniform(0.3, 1.3)
                            s.muzzle_flash = 1.0
                            # Fire visible tracer toward player (first 2 warning bursts spread wider per TacticalAIKernel!)
                            spread = 0.13 if s.shots_burst <= 2 else 0.055
                            fdir = (to_p + np.array([self.rng.uniform(-spread, spread) * dist, self.rng.uniform(-0.18, 0.15), self.rng.uniform(-spread, spread) * dist], dtype=np.float32))
                            fdir /= max(1e-4, float(np.linalg.norm(fdir)))
                            self._spawn_tracer(enemy_eye, fdir, min(dist + 2.5, 28.0))
                            self.core.add_suppression(14.0)
                            self.pending_audio_events.append({"type": "enemy_shot", "dist": dist})
                            # Fair tactical hit chance (reduced when player is crouched/prone!)
                            hit_prob = (0.14 if s.shots_burst > 2 else 0.03) * (0.45 if self.stance > 0 else 1.0) * (1.0 - min(0.6, dist / 28.0))
                            if self.rng.random() < hit_prob:
                                self.core.apply_damage(18.0)
                                self.damage_flash = 0.85
                                self.impact_pulse = max(self.impact_pulse, 0.55)
                                self.pending_audio_events.append({"type": "player_hit"})
                    # Periodic French OF-37 grenade throw only when engaged & unobstructed arc!
                    s.grenade_timer -= dt
                    if has_los and s.grenade_timer <= 0.0 and 6.5 < dist < 19.0:
                        s.grenade_timer = 16.0 + self.rng.uniform(2.0, 6.0)
                        gvel = (to_p / max(dist, 1.0)) * min(12.5, dist * 0.72) + np.array([0.0, 4.8, 0.0], dtype=np.float32)
                        self.active_grenades.append({"pos": s.pos + np.array([0.0, 1.4, 0.0], dtype=np.float32), "vel": gvel, "fuse": 2.8, "enemy": True})
                        self.active_callout = ("PHÒNG THỦ ĐỊCH (FR)", "Grenade ! — Lựu đạn địch ném tới, tránh ra!")
                        self.pending_audio_events.append({"type": "grenade_throw"})
            elif s.faction == "VM" and self.campaign_status == "playing":
                # Friendly squadmate fires suppressing tracers toward nearest living active-Act French enemy
                s.fire_timer -= dt
                if s.fire_timer <= 0.0:
                    s.fire_timer = 2.4 + self.rng.uniform(0.4, 1.5)
                    targets = [
                        e for e in self.scene.soldiers
                        if e.faction == "FR" and e.alive and (self.theater_id != "hill_a1" or e.act == self.act)
                    ]
                    if targets:
                        tgt = min(targets, key=lambda e: float(np.linalg.norm(e.pos - s.pos)))
                        fdir = (tgt.pos + np.array([0.0, 1.1, 0.0], dtype=np.float32)) - (s.pos + np.array([0.0, 1.15, 0.0], dtype=np.float32))
                        d = float(np.linalg.norm(fdir))
                        if d < 32.0:
                            fdir /= max(1e-4, d)
                            s.muzzle_flash = 1.0
                            self._spawn_tracer(s.pos + np.array([0.0, 1.15, 0.0], dtype=np.float32), fdir, d)
                            tgt.suppression = min(100.0, tgt.suppression + 25.0)

        # Tick 3D Tracers
        kept_tracers = []
        for tr in self.active_tracers:
            step = tr["speed"] * dt
            tr["pos"] = tr["pos"] + tr["dir"] * step
            tr["dist"] += step
            if tr["dist"] < tr["max_dist"]:
                kept_tracers.append(tr)
                if len(self.tracer_lights) < 3:
                    self.tracer_lights.append((tr["pos"], np.array([16.0, 10.0, 3.2], dtype=np.float32), 6.0))
        self.active_tracers = kept_tracers

        # Tick 3D Grenades (using real terrain ground height!) + compute live incoming danger warning
        kept_gr = []
        grenade_danger_dist = 99.0
        for gr in self.active_grenades:
            gr["vel"][1] -= 9.8 * dt
            gr["pos"] = gr["pos"] + gr["vel"] * dt
            gy = float(self.scene.ground_height_fn(float(gr["pos"][0]), float(gr["pos"][2]))) if self.scene.ground_height_fn else float(self.player_pos[1])
            if gr["pos"][1] < gy + 0.08:
                gr["pos"][1] = gy + 0.08
                gr["vel"][1] *= -0.35
                gr["vel"][0] *= 0.6
                gr["vel"][2] *= 0.6
            gr["fuse"] -= dt
            if gr["fuse"] <= 0.0:
                self._spawn_explosion(gr["pos"], radius_m=6.5, power=1.25, damage_enemies=not gr["enemy"], damage_player=gr["enemy"])
                self.pending_audio_events.append({"type": "grenade_blast", "intensity": 0.9})
            else:
                if gr["enemy"]:
                    gd = float(np.linalg.norm(gr["pos"] - self.player_pos))
                    if gd < grenade_danger_dist:
                        grenade_danger_dist = gd
                kept_gr.append(gr)
        self.active_grenades = kept_gr

        # Tick 3D Fireballs & Smoke Plumes
        kept_bl = []
        for bl in self.active_blasts:
            bl["age"] += dt
            if bl["age"] < bl["life"]:
                t_norm = bl["age"] / bl["life"]
                bl["scale"] = bl["scale"] + (bl["max_scale"] - bl["scale"]) * min(1.0, dt * 3.5)
                bl["alpha"] = max(0.0, 1.0 - t_norm)
                if not bl["is_fire"]:
                    bl["pos"][1] += dt * 1.4
                else:
                    self.tracer_lights.append((bl["pos"], np.array([42.0, 18.0, 4.5], dtype=np.float32) * bl["alpha"], 16.0))
                kept_bl.append(bl)
        self.active_blasts = kept_bl

        # Persistent burning smoke above destroyed M8 wreck!
        if self.m8_destroyed and self.scene.m8_pos is not None and len(self.active_blasts) < 6 and self.rng.random() < dt * 2.5:
            self.active_blasts.append({
                "pos": self.scene.m8_pos + np.array([self.rng.uniform(-0.6, 0.6), 1.6, self.rng.uniform(-0.8, 0.8)], dtype=np.float32),
                "scale": 0.85, "max_scale": 2.6, "age": 0.0, "life": 2.2, "is_fire": False, "rot": self.rng.uniform(0, 6.28), "alpha": 0.85,
            })

        # Decay transient optical FX
        self.muzzle_flash = max(0.0, self.muzzle_flash - dt * 13.0)
        self.impact_pulse = max(0.0, self.impact_pulse - dt * 3.5)
        self.mud_splash = max(0.0, self.mud_splash - dt * 0.10)
        self.damage_flash = max(0.0, self.damage_flash - dt * 2.2)
        self.hit_marker = max(0.0, self.hit_marker - dt)

        # Periodic historical callouts
        self.callout_timer += dt
        if self.callout_timer > 11.0 and self.campaign_status == "playing":
            self.callout_timer = 0.0
            bank = CALLOUTS_VI_FR.get(self.theater_id, CALLOUTS_VI_FR["hill_a1"])
            self.callout_idx = (self.callout_idx + 1) % len(bank)
            self.active_callout = bank[self.callout_idx]

        hb = max(0.0, math.sin(self.sim_time * (st.heart_rate_bpm / 60.0) * 6.283)) * (st.suppression * 0.01)
        optics = {
            "distortion": self.comfort["distortion"],
            "ca_scale": self.comfort["ca_scale"],
            "grain": self.comfort["grain"],
            "vignette": self.comfort["vignette"] + st.vignette_alpha * 0.25 + self.damage_flash * 0.35,
            "mud_splash": self.mud_splash,
            "wound_desat": st.wound_desat,
            "impact_pulse": self.impact_pulse,
            "heartbeat": hb,
        }
        dstate = {
            "wall_breached": self.wall_breached,
            "flag_raise_alpha": self.flag_raise_alpha,
            "m8_destroyed": self.m8_destroyed,
            "tracers": self.active_tracers,
            "grenades": self.active_grenades,
            "blasts": self.active_blasts,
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
            dynamic_state=dstate,
        )

        self.last_render_ms = (time.perf_counter() - t0) * 1000.0
        inst_fps = 1000.0 / max(1.0, self.last_render_ms)
        self.fps_ema = self.fps_ema * 0.85 + inst_fps * 0.15

        events = list(self.pending_audio_events)
        self.pending_audio_events.clear()
        obj_text, obj_dist, interact_prompt = self._compute_objective_and_prompt()
        acc_pct = int(round((self.shots_hit / max(1, self.shots_fired)) * 100.0))

        bandaging_now = bool(self.keys.get("keyh") and (st.is_bleeding or st.health < 99.0) and st.bandage_count > 0)
        telemetry = {
            "theater": self.theater_id,
            "act": self.act,
            "weapon": self.weapon_id,
            "weapon_name": WEAPON_DISPLAY.get(self.weapon_id, self.weapon_id),
            "ammo": int(st.ammo_in_mag),
            "reserve": int(st.reserve_ammo),
            "mag_cap": int(st.mag_capacity),
            "grenades": self.grenades_left,
            "health": round(float(st.health), 1),
            "stamina": round(float(st.stamina), 1),
            "bleeding": bool(st.is_bleeding),
            "bandages": int(st.bandage_count),
            "reloading": bool(self.is_reloading),
            "bandaging": bandaging_now,
            "grenade_danger": bool(grenade_danger_dist < 7.5),
            "grenade_dist": round(grenade_danger_dist, 1) if grenade_danger_dist < 7.5 else 0.0,
            "bpm": int(round(st.heart_rate_bpm)),
            "stance": self.stance,
            "ev100": round(float(self.renderer.current_ev), 2),
            "render_ms": round(self.last_render_ms, 1),
            "server_fps": round(self.fps_ema, 1),
            "gpu": self.renderer.gpu_renderer,
            "kills": self.kills,
            "accuracy": acc_pct,
            "elapsed": int(self.mission_elapsed),
            "hit_marker": self.hit_marker > 0.0,
            "hit_lethal": self.hit_lethal,
            "hit_headshot": self.hit_headshot,
            "damage_flash": round(self.damage_flash, 2),
            "objective": obj_text,
            "obj_dist": round(obj_dist, 1),
            "interact_prompt": interact_prompt,
            "status": self.campaign_status,
            "victory_title": self.victory_title,
            "victory_summary": self.victory_summary,
            "speaker": self.active_callout[0],
            "callout": self.active_callout[1],
            "audio": events,
            "rain": float(self.scene.rain_intensity),
        }
        return frame_rgb, telemetry

    def encode_jpeg(self, frame_rgb: np.ndarray, quality: int = 84) -> bytes:
        bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)
        ok, buf = cv2.imencode(".jpg", bgr, [int(cv2.IMWRITE_JPEG_QUALITY), int(quality)])
        return buf.tobytes() if ok else b""
