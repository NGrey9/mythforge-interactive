#!/usr/bin/env python3
"""
Project: 54 V3 — Authoritative Native C++20 Combat & Tactical AI Daemon (TCP JSON IPC :8056).
Wraps our unified unit-tested C++20 libproject54_core.so / project54_core.dll:
  - GameplayCore: FreeAimController, SpringRecoilSolver, BallisticsSolver,
    WeaponStateMachine, HealthSuppression & TrueFirstPersonIK
  - TacticalAIKernel (TacticalAIKernelCAPI): EQS Cover Reservation,
    Fire-and-Maneuver flanking, Humanized Perception, Suppression,
    Grenade Evasion, Hit-Stagger & Ragdoll Impulses.

IPC Protocol (NDJSON over TCP 127.0.0.1:8056 with TCP_NODELAY + optional Linux Unix socket):
  Godot -> Daemon: {"cmd":"tick", "dt":0.0166, "input":{...}, "player_pos":[...], "player_vel":[...],
                    "muzzle_pos":[...], "muzzle_dir":[...], "listener":{...}, "indoor_factor":0.5,
                    "mission":{...}, "audio_events":[...], "gpu_metrics":{...}}
  Daemon -> Godot: {"sim_state":{...}, "ai_agents":[...], "remote_keys":{...}, "commands":[...]}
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

from native_bridge import (
    NativeProject54Core,
    P54AIAgentOutC,
    P54AIPlayerStateC,
    P54InputPacket,
    P54SimState,
    P54_AI_ARCH_FR_BUNKER_SUPPRESSOR,
    P54_AI_ARCH_FR_GARRISON_NCO,
    P54_AI_ARCH_FR_TRENCH_RIFLEMAN,
    P54_AI_ARCH_FR_TRENCH_SWEEPER,
    P54_AI_ARCH_SQ_LEADER,
    P54_AI_ARCH_SQ_SUPPORT,
    P54_AI_COVER_HIGH_CORNER,
    P54_AI_COVER_LOW_110CM,
    P54_AI_FACTION_FRENCH_UNION,
    P54_AI_FACTION_VIET_MINH,
    WEAPON_ID_TO_AI_CODE,
    ai_agent_to_dict,
    godot_dir_to_ai,
    godot_pos_to_ai_cm,
)

WEAPON_ALIASES = {
    "mosin_m44": "WPN_MosinM44",
    "ppsh41": "WPN_PPSh41",
    "sten_mk2": "WPN_StenMkII",
    "mat49": "WPN_MAT49",
    "bom_ba_cang": "WPN_BomBaCang",
    "mas36": "WPN_MAS36",
}

WEAPON_CANONICAL_TO_ALIAS = {v: k for k, v in WEAPON_ALIASES.items()}

WEAPON_DISPLAY = {
    "WPN_MosinM44": "Mosin-Nagant M44",
    "WPN_PPSh41": "PPSh-41 / K-50",
    "WPN_StenMkII": "Sten Mk II",
    "WPN_MAT49": "MAT-49",
    "WPN_BomBaCang": "Bom Ba Cang (1946)",
    "WPN_MAS36": "MAS-36",
}

# Strict Historical Era-Lock weapon rosters (1946 Hanoi vs 1954 Hill A1)
ERA_ALLOWED_WEAPONS = {
    "hanoi_1946": {"WPN_MAS36", "WPN_StenMkII", "WPN_BomBaCang"},
    "hill_a1": {"WPN_MosinM44", "WPN_PPSh41", "WPN_MAT49", "WPN_MAS36"},
}

# Translate Godot MainGame.gd 7-material surface_type -> C++20 GameplayTypes.h SurfaceType enum
GODOT_SURFACE_TO_CPP = {
    0: 0,
    1: 5,
    2: 2,
    3: 2,
    4: 3,
    5: 7,
    6: 0,
}

# Translate Godot MainGame.gd hit_zone (2=Head, 1=Torso, 0=Limb) -> C++20 ParseZone (0=Head, 1=UpperTorso, 3=Limb)
GODOT_HITZONE_TO_CPP = {
    2: 0,
    1: 1,
    0: 3,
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
    """Authoritative Native C++20 combat, TacticalAIKernel & telemetry daemon bridged to Godot 4.4."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 8056,
        unix_socket_path: Optional[str] = None,
        initial_scene: str = "hill_a1_bunker",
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

        self.active_world_key = initial_scene
        if initial_scene == "hanoi_1946":
            self.active_theater = "hanoi_1946"
            self.active_act = 1
            self.active_weapon_id = "WPN_StenMkII"
        elif initial_scene == "hill_a1_trench":
            self.active_theater = "hill_a1"
            self.active_act = 1
            self.active_weapon_id = "WPN_MosinM44"
        else:
            self.active_world_key = "hill_a1_bunker"
            self.active_theater = "hill_a1"
            self.active_act = 4
            self.active_weapon_id = "WPN_MosinM44"

        self.core.equip_weapon(self.active_weapon_id)
        self.stance = 0
        self.grenades_left = 3
        self.camera_stability = 1.0
        self.zero_hud_clean = True  # V3 Doctrine: True Default Zero-HUD!
        self.mission_state = "briefing"
        self.comfort_state: Dict[str, Any] = {
            "distortion_strength": 0.55,
            "ca_scale": 0.60,
            "grain_amount": 0.020,
            "vignette_strength": 0.42,
            "camera_stability": 1.0,
            "tinnitus_safe": False,
            "subtitles_enabled": False,
            "subtitle_mode": "Off",
            "camera_overlay_mode": "Raw1954",
            "fov_deg": 95.0,
        }
        self.client_caps: Dict[str, Any] = {
            "webcodecs_h264": True,
            "audio_hrtf_v3": True,
        }

        # Browser WebSocket -> Godot forwarded state & one-shot commands
        self.remote_keys: Dict[str, bool] = {}
        self.remote_mouse_dx: float = 0.0
        self.remote_mouse_dy: float = 0.0
        self.remote_mouse_left: bool = False
        self.remote_mouse_left_edge: bool = False
        self.remote_mouse_right: bool = False
        self.pending_godot_commands: "queue.Queue[Dict[str, Any]]" = queue.Queue(maxsize=128)
        self.pending_audio_events: List[Dict[str, Any]] = []
        self.total_audio_events_streamed: int = 0
        self._last_gunshot_audio_ts: float = 0.0
        self._last_tnt_audio_ts: float = 0.0
        self.event_listeners: List[Callable[[str, Dict[str, Any]], None]] = []

        # 3D Spatial Audio Listener Pose & Continuous Indoor Enclosure Factor (0..1)
        self.latest_listener: Dict[str, Any] = {
            "pos": [0.0, 1.42, 2.6],
            "fwd": [0.0, 0.0, -1.0],
            "up": [0.0, 1.0, 0.0],
        }
        self.latest_indoor_factor: float = 0.85 if self.active_world_key == "hill_a1_bunker" else 0.0

        self.latest_sim_dict: Dict[str, Any] = {}
        self.latest_ai_agents: List[Dict[str, Any]] = []
        self.latest_gpu_metrics: Dict[str, Any] = {}
        self.latest_mission: Dict[str, Any] = {
            "world_key": self.active_world_key,
            "theater": self.active_theater,
            "act": self.active_act,
            "mission_state": "briefing",
            "objective_text": "Sẵn sàng xuất kích — Nhấn [Enter] hoặc Bắn để bắt đầu nhiệm vụ",
            "obj_dist": 0.0,
            "interact_prompt": "[Enter] / Click Bắn — Bắt Đầu Nhiệm Vụ",
            "enemies_remaining": 4,
            "enemies_total": 4,
            "kills": 0,
            "shots_fired": 0,
            "shots_hit": 0,
            "elapsed": 0,
            "active_weapon_id": self.active_weapon_id,
            "zero_hud_clean": True,
            "speaker": "PROJECT: 54 V3 · GODOT 4.4 VULKAN",
            "callout": "",
            "callout_en": "",
            "callout_pos": None,
            "grenade_danger": False,
            "grenade_dist": 0.0,
            "damage_flash": 0.0,
            "hit_marker": False,
            "hit_lethal": False,
            "hit_headshot": False,
            "victory_title": "",
            "victory_summary": "",
            "ev100": -1.8 if self.active_world_key == "hill_a1_bunker" else -0.6,
            "rain": 0.35,
        }
        self._telemetry_dirty = True
        self.last_tick_time = time.perf_counter()

        # Initialize native C++20 TacticalAIKernel world (4 enemies + 2 allies!)
        self._init_ai_world_locked(self.active_world_key)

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

    def _init_ai_world_locked(self, world_key: str) -> None:
        """Initializes C++20 TacticalAIKernel cover graph, occluders & 4-enemy + 2-ally squads."""
        if not self.core.has_tactical_ai:
            self.latest_ai_agents = []
            return

        if world_key == "hill_a1_bunker":
            # Authentic Phase 3A Hill A1 Shot 1 diorama (Bunker -> 120cm doorway -> Dawn Slope -> Crest)
            self.core.ai_reset_hill_a1_shot1()
            # 4 French Union Defenders (EQS Cover Reservation + Suppressor/Flanker split)
            self.core.ai_spawn_agent(101, P54_AI_FACTION_FRENCH_UNION, P54_AI_ARCH_FR_TRENCH_RIFLEMAN, 780.0, -240.0, 60.0)
            self.core.ai_spawn_agent(102, P54_AI_FACTION_FRENCH_UNION, P54_AI_ARCH_FR_TRENCH_SWEEPER, 920.0, 245.0, 75.0)
            self.core.ai_spawn_agent(103, P54_AI_FACTION_FRENCH_UNION, P54_AI_ARCH_FR_BUNKER_SUPPRESSOR, 1080.0, -85.0, 90.0)
            self.core.ai_spawn_agent(104, P54_AI_FACTION_FRENCH_UNION, P54_AI_ARCH_FR_GARRISON_NCO, 860.0, -520.0, 70.0)
            # 2 Allied Viet Minh Squadmates (with anti-doorway-jam & player barrel-yield etiquette)
            self.core.ai_spawn_agent(201, P54_AI_FACTION_VIET_MINH, P54_AI_ARCH_SQ_LEADER, 480.0, 72.0, 25.0)
            self.core.ai_spawn_agent(202, P54_AI_FACTION_VIET_MINH, P54_AI_ARCH_SQ_SUPPORT, 220.0, -280.0, 10.0)
        elif world_key == "hill_a1_trench":
            self.core.ai_create_world()
            trench_covers = [
                (1, 220.0, -90.0, 0.0, 0.0, P54_AI_COVER_LOW_110CM),
                (2, 420.0, 95.0, 0.0, 0.0, P54_AI_COVER_LOW_110CM),
                (3, 680.0, -110.0, 0.0, 180.0, P54_AI_COVER_LOW_110CM),
                (4, 920.0, 85.0, 0.0, 180.0, P54_AI_COVER_LOW_110CM),
                (5, 1180.0, -95.0, 15.0, 175.0, P54_AI_COVER_LOW_110CM),
                (6, 1340.0, 90.0, 20.0, -175.0, P54_AI_COVER_LOW_110CM),
                (7, 1580.0, -140.0, 30.0, 170.0, P54_AI_COVER_HIGH_CORNER),
                (8, 1650.0, 150.0, 35.0, -170.0, P54_AI_COVER_HIGH_CORNER),
            ]
            for cid, cx, cy, cz, yaw, htype in trench_covers:
                self.core.ai_register_cover_node(cid, cx, cy, cz, yaw, htype, 1, 1, 1)
            self.core.ai_spawn_agent(101, P54_AI_FACTION_FRENCH_UNION, P54_AI_ARCH_FR_TRENCH_RIFLEMAN, 920.0, 55.0, 0.0)
            self.core.ai_spawn_agent(102, P54_AI_FACTION_FRENCH_UNION, P54_AI_ARCH_FR_TRENCH_SWEEPER, 1180.0, -95.0, 15.0)
            self.core.ai_spawn_agent(103, P54_AI_FACTION_FRENCH_UNION, P54_AI_ARCH_FR_BUNKER_SUPPRESSOR, 1340.0, 65.0, 20.0)
            self.core.ai_spawn_agent(104, P54_AI_FACTION_FRENCH_UNION, P54_AI_ARCH_FR_GARRISON_NCO, 1580.0, -120.0, 30.0)
            self.core.ai_spawn_agent(201, P54_AI_FACTION_VIET_MINH, P54_AI_ARCH_SQ_LEADER, 445.0, -4.0, 0.0)
            self.core.ai_spawn_agent(202, P54_AI_FACTION_VIET_MINH, P54_AI_ARCH_SQ_SUPPORT, 220.0, -90.0, 0.0)
        else:
            # hanoi_1946 (Hang Dao CQB street + 14cm brick shophouses)
            self.core.ai_create_world()
            hanoi_covers = [
                (1, 88.0, -222.0, 0.0, 0.0, P54_AI_COVER_LOW_110CM),
                (2, 160.0, 240.0, 0.0, 0.0, P54_AI_COVER_LOW_110CM),
                (3, 520.0, -340.0, 0.0, 15.0, P54_AI_COVER_HIGH_CORNER),
                (4, 540.0, 340.0, 0.0, -15.0, P54_AI_COVER_HIGH_CORNER),
                (5, 980.0, -210.0, 0.0, 170.0, P54_AI_COVER_LOW_110CM),
                (6, 1085.0, -145.0, 0.0, 175.0, P54_AI_COVER_LOW_110CM),
                (7, 1195.0, 210.0, 0.0, -170.0, P54_AI_COVER_LOW_110CM),
                (8, 1360.0, 280.0, 0.0, -165.0, P54_AI_COVER_HIGH_CORNER),
            ]
            for cid, cx, cy, cz, yaw, htype in hanoi_covers:
                self.core.ai_register_cover_node(cid, cx, cy, cz, yaw, htype, 1, 1, 1)
            self.core.ai_spawn_agent(101, P54_AI_FACTION_FRENCH_UNION, P54_AI_ARCH_FR_TRENCH_RIFLEMAN, 1085.0, -145.0, 0.0)
            self.core.ai_spawn_agent(102, P54_AI_FACTION_FRENCH_UNION, P54_AI_ARCH_FR_TRENCH_SWEEPER, 1195.0, 210.0, 0.0)
            self.core.ai_spawn_agent(103, P54_AI_FACTION_FRENCH_UNION, P54_AI_ARCH_FR_BUNKER_SUPPRESSOR, 1360.0, 280.0, 0.0)
            self.core.ai_spawn_agent(104, P54_AI_FACTION_FRENCH_UNION, P54_AI_ARCH_FR_GARRISON_NCO, 980.0, -210.0, 0.0)
            self.core.ai_spawn_agent(201, P54_AI_FACTION_VIET_MINH, P54_AI_ARCH_SQ_LEADER, 88.0, -222.0, 0.0)
            self.core.ai_spawn_agent(202, P54_AI_FACTION_VIET_MINH, P54_AI_ARCH_SQ_SUPPORT, 160.0, 240.0, 0.0)

        # Snapshot initial agent poses with dt=0.0
        p0 = P54AIPlayerStateC()
        p0.pos_cm = (-260.0, 0.0, 0.0)
        p0.aim_forward_cm = (1.0, 0.0, 0.0)
        p0.velocity_cm_s = (0.0, 0.0, 0.0)
        p0.stance = 0
        p0.is_firing = 0
        p0.is_indoor = 1 if world_key == "hill_a1_bunker" else 0
        p0.active_weapon_code = WEAPON_ID_TO_AI_CODE.get(self.active_weapon_id, 0)
        p0.active_act = self.active_act
        self.latest_ai_agents = [ai_agent_to_dict(a) for a in self.core.ai_tick(0.0, p0)]

    def _emit_delegate(self, event_name: str, payload: Dict[str, Any]) -> None:
        """Broadcasts clean delegates (OnWeaponFired, OnBulletWhizNear, OnExplosiveDetonated)."""
        for cb in self.event_listeners:
            try:
                cb(event_name, payload)
            except Exception:
                pass

    def _is_weapon_allowed_in_era(self, weapon_id: str) -> bool:
        allowed = ERA_ALLOWED_WEAPONS.get(self.active_theater, ERA_ALLOWED_WEAPONS["hill_a1"])
        return weapon_id in allowed

    def _append_audio_event(self, ev: Dict[str, Any]) -> None:
        if len(self.pending_audio_events) < 40:
            self.pending_audio_events.append(ev)
            self.total_audio_events_streamed += 1
            self._telemetry_dirty = True

    def push_browser_input(self, msg: Dict[str, Any]) -> None:
        """Accepts JSON messages from thin zero-WebGL browser WebSocket client."""
        mtype = str(msg.get("type", ""))
        with self._lock:
            if mtype == "client_caps":
                if "webcodecs_h264" in msg:
                    self.client_caps["webcodecs_h264"] = bool(msg["webcodecs_h264"])
                if "audio_hrtf_v3" in msg:
                    self.client_caps["audio_hrtf_v3"] = bool(msg["audio_hrtf_v3"])
                return
            if mtype == "key":
                code = str(msg.get("code", "")).lower()
                down = bool(msg.get("down", False))
                self.remote_keys[code] = down
                if down:
                    if code in ("enter", "numpadenter"):
                        self._queue_godot_cmd({"type": "enter"})
                        self._telemetry_dirty = True
                    elif code == "keyf":
                        self._queue_godot_cmd({"type": "interact"})
                    elif code == "keyg":
                        self._queue_godot_cmd({"type": "grenade"})
                    elif code == "keyc":
                        self.stance = 0 if self.stance == 1 else 1
                        self._queue_godot_cmd({"type": "stance", "stance": self.stance})
                    elif code == "keyz":
                        self.stance = 0 if self.stance == 2 else 2
                        self._queue_godot_cmd({"type": "stance", "stance": self.stance})
                    elif code == "digit1":
                        self._equip_locked("WPN_MAS36" if self.active_theater == "hanoi_1946" else "WPN_MosinM44")
                    elif code == "digit2":
                        self._equip_locked("WPN_StenMkII" if self.active_theater == "hanoi_1946" else "WPN_PPSh41")
                    elif code == "digit3":
                        self._equip_locked("WPN_StenMkII" if self.active_theater == "hanoi_1946" else "WPN_MAT49")
                    elif code == "digit4":
                        self._equip_locked("WPN_BomBaCang" if self.active_theater == "hanoi_1946" else "WPN_MAS36")
                    elif code == "keyb":
                        self._trigger_tnt_locked()
                    elif code == "f9":
                        self.zero_hud_clean = not self.zero_hud_clean
                        self._queue_godot_cmd({"type": "zero_hud", "enabled": self.zero_hud_clean})
                        self._telemetry_dirty = True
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
            elif mtype == "start":
                self._queue_godot_cmd({"type": "start"})
                self._telemetry_dirty = True
            elif mtype == "interact":
                self._queue_godot_cmd({"type": "interact"})
            elif mtype == "zero_hud":
                if "enabled" in msg:
                    self.zero_hud_clean = bool(msg["enabled"])
                else:
                    self.zero_hud_clean = not self.zero_hud_clean
                self._queue_godot_cmd({"type": "zero_hud", "enabled": self.zero_hud_clean})
                self._telemetry_dirty = True
            elif mtype == "weapon":
                wid = WEAPON_ALIASES.get(str(msg.get("id", "")), str(msg.get("id", "WPN_MosinM44")))
                self._equip_locked(wid)
            elif mtype == "switch":
                self.active_theater = str(msg.get("theater", "hill_a1"))
                self.active_act = int(msg.get("act", 4))
                if self.active_theater == "hanoi_1946":
                    self.active_world_key = "hanoi_1946"
                elif self.active_act == 4:
                    self.active_world_key = "hill_a1_bunker"
                else:
                    self.active_world_key = "hill_a1_trench"
                self.stance = 0
                self.grenades_left = 3
                self.core.reset_vitals()
                default_wpn = "WPN_StenMkII" if self.active_theater == "hanoi_1946" else "WPN_MosinM44"
                self.core.equip_weapon(default_wpn)
                self.active_weapon_id = default_wpn
                self._init_ai_world_locked(self.active_world_key)
                auto_start = bool(msg.get("auto_start", False))
                self._queue_godot_cmd({
                    "type": "switch",
                    "theater": self.active_theater,
                    "act": self.active_act,
                    "auto_start": auto_start,
                })
                self._telemetry_dirty = True
            elif mtype == "tnt":
                self._trigger_tnt_locked()
            elif mtype == "comfort":
                c_cmd: Dict[str, Any] = {"type": "comfort"}
                if "distortion" in msg:
                    val = max(0.0, min(1.0, float(msg["distortion"])))
                    self.comfort_state["distortion_strength"] = val
                    c_cmd["distortion_strength"] = val
                if "ca_scale" in msg:
                    val = max(0.0, min(1.0, float(msg["ca_scale"])))
                    self.comfort_state["ca_scale"] = val
                    c_cmd["ca_scale"] = val
                if "grain" in msg:
                    val = max(0.0, min(0.03, float(msg["grain"])))
                    self.comfort_state["grain_amount"] = val
                    c_cmd["grain_amount"] = val
                if "vignette" in msg:
                    val = max(0.0, min(0.75, float(msg["vignette"])))
                    self.comfort_state["vignette_strength"] = val
                    c_cmd["vignette_strength"] = val
                if "camera_stability" in msg:
                    self.camera_stability = max(0.15, min(1.0, float(msg["camera_stability"])))
                    self.comfort_state["camera_stability"] = self.camera_stability
                    c_cmd["camera_stability"] = self.camera_stability
                if "tinnitus_safe" in msg:
                    val_b = bool(msg["tinnitus_safe"])
                    self.comfort_state["tinnitus_safe"] = val_b
                    c_cmd["tinnitus_safe"] = val_b
                if "subtitles_enabled" in msg:
                    val_b = bool(msg["subtitles_enabled"])
                    self.comfort_state["subtitles_enabled"] = val_b
                    c_cmd["subtitles_enabled"] = val_b
                if "subtitle_mode" in msg:
                    sm = str(msg["subtitle_mode"])
                    self.comfort_state["subtitle_mode"] = sm
                    c_cmd["subtitle_mode"] = sm
                if "camera_overlay_mode" in msg:
                    om = str(msg["camera_overlay_mode"])
                    self.comfort_state["camera_overlay_mode"] = om
                    c_cmd["camera_overlay_mode"] = om
                if "fov_deg" in msg:
                    val = max(75.0, min(110.0, float(msg["fov_deg"])))
                    self.comfort_state["fov_deg"] = val
                    c_cmd["fov_deg"] = val
                self._queue_godot_cmd(c_cmd)
                self._telemetry_dirty = True
            elif mtype == "reset":
                self.stance = 0
                self.grenades_left = 3
                self.core.reset_vitals()
                default_wpn = "WPN_StenMkII" if self.active_theater == "hanoi_1946" else "WPN_MosinM44"
                self.core.equip_weapon(default_wpn)
                self.active_weapon_id = default_wpn
                self._init_ai_world_locked(self.active_world_key)
                self._queue_godot_cmd({"type": "restart"})
                self._telemetry_dirty = True

    def _queue_godot_cmd(self, cmd: Dict[str, Any]) -> None:
        try:
            self.pending_godot_commands.put_nowait(cmd)
        except queue.Full:
            pass

    def _equip_locked(self, weapon_id: str) -> bool:
        if not self._is_weapon_allowed_in_era(weapon_id):
            return False
        if self.core.equip_weapon(weapon_id):
            self.active_weapon_id = weapon_id
            self._queue_godot_cmd({"type": "weapon", "weapon_id": weapon_id})
            self._telemetry_dirty = True
            return True
        return False

    def _trigger_tnt_locked(self) -> bool:
        if self.active_theater == "hanoi_1946":
            return False
        self.core.trigger_tnt960(self.stance)
        self._last_tnt_audio_ts = time.perf_counter()
        self._append_audio_event({
            "type": "explosion_960kg_tnt",
            "intensity": 1.0,
            "tinnitus_safe": bool(self.comfort_state.get("tinnitus_safe", False)),
            "indoor_factor": self.latest_indoor_factor,
        })
        self._emit_delegate("OnExplosiveDetonated", {"yield_kg": 960.0, "radius_cm": 1800.0, "stance": self.stance})
        self._queue_godot_cmd({"type": "tnt"})
        return True

    def _eval_direct_flesh_damage(self, hit_zone: int, distance_m: float) -> float:
        cpp_zone = GODOT_HITZONE_TO_CPP.get(hit_zone, 1)
        res = self.core.eval_ballistic_hit(0, 0.1, distance_m, cpp_zone)
        if float(res.retained_energy) > 0.05 and float(res.damage_at_range) > 0.0:
            return float(res.damage_at_range) / float(res.retained_energy)
        meta = self.weapon_meta.get(self.active_weapon_id, {})
        dz = meta.get("DamageZones", {})
        if hit_zone == 2:
            return float(dz.get("Head", 200.0))
        if hit_zone == 0:
            return float(dz.get("Limb", 28.0))
        return float(dz.get("Torso", 60.0))

    @staticmethod
    def _extract_ai_pos_cm(req: Dict[str, Any]) -> tuple[float, float, float]:
        if isinstance(req.get("pos_cm"), (list, tuple)) and len(req["pos_cm"]) >= 3:
            p = req["pos_cm"]
            return (float(p[0]), float(p[1]), float(p[2]))
        p = req.get("pos_m", req.get("pos", [0.0, 0.0, 0.0]))
        if isinstance(p, (list, tuple)) and len(p) >= 3:
            return godot_pos_to_ai_cm(float(p[0]), float(p[1]), float(p[2]))
        return (0.0, 0.0, 0.0)

    def handle_ipc_request(self, req: Dict[str, Any]) -> Dict[str, Any]:
        cmd = str(req.get("cmd", ""))
        with self._lock:
            if cmd == "hello":
                world_key = str(req.get("world", ""))
                if world_key == "hanoi_1946":
                    self.active_world_key = "hanoi_1946"
                    self.active_theater = "hanoi_1946"
                    self.active_act = 1
                elif world_key == "hill_a1_trench":
                    self.active_world_key = "hill_a1_trench"
                    self.active_theater = "hill_a1"
                    self.active_act = 1
                elif world_key == "hill_a1_bunker":
                    self.active_world_key = "hill_a1_bunker"
                    self.active_theater = "hill_a1"
                    self.active_act = 4
                wid = str(req.get("weapon", self.active_weapon_id))
                if self.core.equip_weapon(wid):
                    self.active_weapon_id = wid
                if "mission_state" in req:
                    self.mission_state = str(req["mission_state"])
                self._init_ai_world_locked(self.active_world_key)
                self._telemetry_dirty = True
                return {
                    "ok": True,
                    "native_lib": self.core.lib_path,
                    "tactical_ai_ready": self.core.has_tactical_ai,
                    "gdext_api_version": self.core.gdext_api_version(),
                    "active_weapon": self.active_weapon_id,
                    "mission_state": self.mission_state,
                    "ai_agents": self.latest_ai_agents,
                }
            if cmd == "equip":
                wid = WEAPON_ALIASES.get(str(req.get("weapon_id", "")), str(req.get("weapon_id", "WPN_MosinM44")))
                if not self._is_weapon_allowed_in_era(wid):
                    return {"ok": False, "error": "era_locked", "active_weapon": self.active_weapon_id}
                ok = self.core.equip_weapon(wid)
                if ok:
                    self.active_weapon_id = wid
                    self._telemetry_dirty = True
                return {"ok": ok, "active_weapon": self.active_weapon_id}
            if cmd == "reset_vitals":
                self.core.reset_vitals()
                self.stance = 0
                self.grenades_left = 3
                wid = str(req.get("weapon_id", self.active_weapon_id))
                if wid:
                    wid = WEAPON_ALIASES.get(wid, wid)
                    if self.core.equip_weapon(wid):
                        self.active_weapon_id = wid
                wkey = str(req.get("world_key", self.active_world_key))
                self.active_world_key = wkey
                self._init_ai_world_locked(self.active_world_key)
                self._telemetry_dirty = True
                return {"ok": True, "active_weapon": self.active_weapon_id, "ai_agents": self.latest_ai_agents}
            if cmd == "ai_reset_world":
                wkey = str(req.get("world_key", self.active_world_key))
                self.active_world_key = wkey
                self._init_ai_world_locked(wkey)
                return {"ok": True, "ai_agents": self.latest_ai_agents}
            if cmd == "ai_notify_sound":
                ax, ay, az = self._extract_ai_pos_cm(req)
                loud = float(req.get("loudness_db", 158.0))
                src_fac = int(req.get("source_faction", P54_AI_FACTION_VIET_MINH))
                self.core.ai_notify_sound(ax, ay, az, loud, src_fac)
                return {"ok": True}
            if cmd == "ai_notify_bullet_whiz":
                agent_id = int(req.get("agent_id", 0))
                dist_cm = float(req.get("closest_dist_cm", 120.0))
                self.core.ai_notify_bullet_whiz(agent_id, dist_cm)
                return {"ok": True}
            if cmd == "ai_notify_grenade":
                ax, ay, az = self._extract_ai_pos_cm(req)
                fuse = float(req.get("fuse_sec", 3.2))
                self.core.ai_notify_grenade(ax, ay, az, fuse)
                return {"ok": True}
            if cmd == "ai_apply_damage":
                agent_id = int(req.get("agent_id", 0))
                dmg = max(0.0, float(req.get("damage", 0.0)))
                hzone = int(req.get("hit_zone", 1))
                if isinstance(req.get("impulse_cm_s"), (list, tuple)) and len(req["impulse_cm_s"]) >= 3:
                    imp = req["impulse_cm_s"]
                    ix, iy, iz = float(imp[0]), float(imp[1]), float(imp[2])
                elif isinstance(req.get("impulse_m_s"), (list, tuple)) and len(req["impulse_m_s"]) >= 3:
                    imp = req["impulse_m_s"]
                    ix, iy, iz = godot_pos_to_ai_cm(float(imp[0]), float(imp[1]), float(imp[2]))
                else:
                    ix, iy, iz = (220.0, 0.0, 45.0)
                res_code = self.core.ai_apply_damage(agent_id, dmg, hzone, ix, iy, iz)
                return {"ok": True, "agent_id": agent_id, "result": res_code}
            if cmd == "apply_damage":
                dmg = max(0.0, float(req.get("damage", 0.0)))
                if self.mission_state == "active" and dmg > 0.0:
                    self.core.apply_damage(dmg)
                    self._telemetry_dirty = True
                return {"ok": True, "applied_damage": round(dmg, 2)}
            if cmd == "tnt960":
                if self.active_theater == "hanoi_1946":
                    return {"ok": False, "error": "tnt_locked_in_1946"}
                st_val = int(req.get("stance", self.stance))
                self.core.trigger_tnt960(st_val)
                ax, ay, az = self._extract_ai_pos_cm(req)
                self.core.ai_notify_sound(ax, ay, az, 192.0, -1)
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
                godot_surface = int(req.get("surface_type", 1))
                thickness_cm = float(req.get("wall_thickness_cm", 14.0))
                distance_m = float(req.get("distance_m", 25.0))
                godot_zone = int(req.get("hit_zone", 1))
                cpp_zone = GODOT_HITZONE_TO_CPP.get(godot_zone, 1)

                if godot_surface == 6:
                    dmg_flesh = self._eval_direct_flesh_damage(godot_zone, distance_m)
                    return {
                        "ballistic_result": {
                            "outcome": 3,
                            "retained_energy": 1.0,
                            "damage_at_range": round(dmg_flesh, 2),
                            "deflection_deg": 0.0,
                            "surface_type": godot_surface,
                            "hit_zone": godot_zone,
                            "wall_thickness_cm": thickness_cm,
                            "target_enemy_id": str(req.get("target_enemy_id", "")),
                            "target_agent_id": int(req.get("target_agent_id", 0)),
                            "hit_pos": req.get("hit_pos", [0.0, 0.0, 0.0]),
                            "muzzle_dir": req.get("muzzle_dir", [0.0, 0.0, -1.0]),
                        }
                    }

                cpp_surface = GODOT_SURFACE_TO_CPP.get(godot_surface, 1)
                res = self.core.eval_ballistic_hit(
                    cpp_surface,
                    thickness_cm,
                    distance_m,
                    cpp_zone,
                )
                return {
                    "ballistic_result": {
                        "outcome": int(res.outcome),
                        "retained_energy": round(float(res.retained_energy), 4),
                        "damage_at_range": round(float(res.damage_at_range), 2),
                        "deflection_deg": round(float(res.deflection_deg), 3),
                        "surface_type": godot_surface,
                        "hit_zone": godot_zone,
                        "wall_thickness_cm": thickness_cm,
                        "target_enemy_id": str(req.get("target_enemy_id", "")),
                        "target_agent_id": int(req.get("target_agent_id", 0)),
                        "hit_pos": req.get("hit_pos", [0.0, 0.0, 0.0]),
                        "muzzle_dir": req.get("muzzle_dir", [0.0, 0.0, -1.0]),
                    }
                }
            if cmd == "tick":
                dt = max(0.004, min(0.05, float(req.get("dt", 0.0166))))
                inp = req.get("input", {})

                # Update 3D spatial audio listener pose & continuous 6-ray indoor_factor
                if isinstance(req.get("listener"), dict):
                    self.latest_listener = req["listener"]
                if "indoor_factor" in req:
                    try:
                        self.latest_indoor_factor = max(0.0, min(1.0, float(req["indoor_factor"])))
                    except (TypeError, ValueError):
                        pass

                # Absorb authoritative mission telemetry from Godot
                mission_in = req.get("mission")
                if isinstance(mission_in, dict):
                    prev_state = self.mission_state
                    self.latest_mission.update(mission_in)
                    self.mission_state = str(mission_in.get("mission_state", self.mission_state))
                    if self.mission_state != prev_state:
                        self._telemetry_dirty = True
                    if "world_key" in mission_in:
                        self.active_world_key = str(mission_in["world_key"])
                    if "theater" in mission_in:
                        self.active_theater = str(mission_in["theater"])
                    if "act" in mission_in:
                        self.active_act = int(mission_in["act"])
                    if "active_weapon_id" in mission_in:
                        self.active_weapon_id = str(mission_in["active_weapon_id"])
                    if "zero_hud_clean" in mission_in:
                        self.zero_hud_clean = bool(mission_in["zero_hud_clean"])
                    if "stance" in mission_in:
                        self.stance = int(mission_in["stance"])
                    if "grenades_left" in mission_in:
                        self.grenades_left = int(mission_in["grenades_left"])
                    if isinstance(mission_in.get("comfort"), dict):
                        self.comfort_state.update(mission_in["comfort"])

                # Absorb 3D spatial audio events emitted by Godot
                now_ts = time.perf_counter()
                godot_had_gunshot = False
                incoming_audio = req.get("audio_events")
                if isinstance(incoming_audio, list):
                    for ev in incoming_audio:
                        if isinstance(ev, dict):
                            etype = str(ev.get("type", ""))
                            if etype == "hit_confirm":
                                # V3 Zero-Arcade Hitmarker policy: never forward hit_confirm beeps!
                                continue
                            if etype == "gunshot":
                                godot_had_gunshot = True
                                if now_ts - self._last_gunshot_audio_ts < 0.06:
                                    continue
                                self._last_gunshot_audio_ts = now_ts
                            elif etype in ("tnt960", "tnt960_tinnitus", "explosion_960kg_tnt"):
                                if now_ts - self._last_tnt_audio_ts < 0.25:
                                    continue
                                self._last_tnt_audio_ts = now_ts
                            if "indoor_factor" not in ev:
                                ev["indoor_factor"] = self.latest_indoor_factor
                            self._append_audio_event(ev)

                is_active = (self.mission_state == "active")
                sens = 0.09 if (int(inp.get("ads_held", 0)) or self.remote_mouse_right) else 0.16
                look_yaw = float(inp.get("look_delta_yaw_deg", 0.0)) + self.remote_mouse_dx * sens
                look_pitch = float(inp.get("look_delta_pitch_deg", 0.0)) - self.remote_mouse_dy * sens
                self.remote_mouse_dx = 0.0
                self.remote_mouse_dy = 0.0

                fire_pressed = 1 if (is_active and (int(inp.get("fire_pressed", 0)) or self.remote_mouse_left_edge)) else 0
                if self.remote_mouse_left_edge and self.mission_state == "briefing":
                    self._queue_godot_cmd({"type": "start"})
                self.remote_mouse_left_edge = False

                pkt = P54InputPacket(
                    look_delta_yaw_deg=look_yaw,
                    look_delta_pitch_deg=look_pitch,
                    move_forward=float(inp.get("move_forward", 0.0)) if is_active else 0.0,
                    move_right=float(inp.get("move_right", 0.0)) if is_active else 0.0,
                    lean_target=float(inp.get("lean_target", 0.0)) if is_active else 0.0,
                    stance=int(inp.get("stance", self.stance)),
                    fire_pressed=fire_pressed,
                    fire_held=1 if (is_active and (int(inp.get("fire_held", 0)) or self.remote_mouse_left)) else 0,
                    ads_held=1 if (is_active and (int(inp.get("ads_held", 0)) or self.remote_mouse_right)) else 0,
                    reload_held=int(inp.get("reload_held", 0)) if is_active else 0,
                    sprint_held=int(inp.get("sprint_held", 0)) if is_active else 0,
                    bandage_held=int(inp.get("bandage_held", 0)) if is_active else 0,
                    grenade_pressed=int(inp.get("grenade_pressed", 0)) if is_active else 0,
                    grenade_held=int(inp.get("grenade_held", 0)) if is_active else 0,
                    hold_breath=int(inp.get("hold_breath", 0)) if is_active else 0,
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

                # Forward player gunshot acoustic stimulus to C++20 TacticalAIKernel + WebAudio
                muzzle_pos = req.get("muzzle_pos", [0.0, 1.32, 0.0])
                muzzle_dir = req.get("muzzle_dir", [0.0, 0.0, -1.0])
                if sim.fired_shot:
                    loud = float(self.weapon_meta.get(self.active_weapon_id, {}).get("Acoustics", {}).get("LoudnessDb", 160.0))
                    if isinstance(muzzle_pos, (list, tuple)) and len(muzzle_pos) >= 3:
                        mx_cm, my_cm, mz_cm = godot_pos_to_ai_cm(float(muzzle_pos[0]), float(muzzle_pos[1]), float(muzzle_pos[2]))
                        self.core.ai_notify_sound(mx_cm, my_cm, mz_cm, loud, P54_AI_FACTION_VIET_MINH)
                    if not godot_had_gunshot:
                        self._last_gunshot_audio_ts = time.perf_counter()
                        self._append_audio_event({
                            "type": "gunshot",
                            "weapon_id": self.active_weapon_id,
                            "weapon": WEAPON_CANONICAL_TO_ALIAS.get(self.active_weapon_id, self.active_weapon_id.lower()),
                            "is_player": True,
                            "indoor": bool(pkt.is_indoor),
                            "indoor_factor": self.latest_indoor_factor,
                            "loudness_db": loud,
                            "pos": list(muzzle_pos) if isinstance(muzzle_pos, (list, tuple)) else None,
                        })
                    self._emit_delegate("OnWeaponFired", {
                        "weapon_id": self.active_weapon_id,
                        "muzzle_pos": muzzle_pos,
                        "muzzle_dir": muzzle_dir,
                        "loudness_db": loud,
                        "is_indoor": bool(pkt.is_indoor),
                    })
                if sim.reload_started:
                    self._append_audio_event({"type": "reload", "indoor_factor": self.latest_indoor_factor})
                if sim.mag_check_started:
                    self._append_audio_event({"type": "mag_check", "indoor_factor": self.latest_indoor_factor})
                if sim.bolt_cycle_started:
                    self._append_audio_event({"type": "bolt_cycle", "indoor_factor": self.latest_indoor_factor})
                if sim.dry_fired:
                    self._append_audio_event({"type": "dry_fire", "indoor_factor": self.latest_indoor_factor})

                # Tick Native C++20 TacticalAIKernel (Zero-allocation POD bridge!)
                p_pos = req.get("player_pos", [0.0, 0.0, 2.6])
                p_vel = req.get("player_vel", [0.0, 0.0, 0.0])
                ai_p = P54AIPlayerStateC()
                if isinstance(p_pos, (list, tuple)) and len(p_pos) >= 3:
                    ai_p.pos_cm = godot_pos_to_ai_cm(float(p_pos[0]), float(p_pos[1]), float(p_pos[2]))
                if isinstance(muzzle_dir, (list, tuple)) and len(muzzle_dir) >= 3:
                    ai_p.aim_forward_cm = godot_dir_to_ai(float(muzzle_dir[0]), float(muzzle_dir[1]), float(muzzle_dir[2]))
                else:
                    ai_p.aim_forward_cm = (1.0, 0.0, 0.0)
                if isinstance(p_vel, (list, tuple)) and len(p_vel) >= 3:
                    ai_p.velocity_cm_s = godot_pos_to_ai_cm(float(p_vel[0]), float(p_vel[1]), float(p_vel[2]))
                ai_p.stance = pkt.stance
                ai_p.is_firing = int(sim.fired_shot)
                ai_p.is_indoor = int(pkt.is_indoor)
                ai_p.active_weapon_code = WEAPON_ID_TO_AI_CODE.get(self.active_weapon_id, 0)
                ai_p.active_act = self.active_act

                raw_agents = self.core.ai_tick(dt if is_active else 0.0, ai_p)
                ai_agents = [ai_agent_to_dict(a) for a in raw_agents]
                self.latest_ai_agents = ai_agents

                cmds: List[Dict[str, Any]] = []
                while not self.pending_godot_commands.empty():
                    try:
                        cmds.append(self.pending_godot_commands.get_nowait())
                    except queue.Empty:
                        break

                return {
                    "sim_state": sim_dict,
                    "ai_agents": ai_agents,
                    "remote_keys": dict(self.remote_keys),
                    "remote_mouse_left": self.remote_mouse_left,
                    "remote_mouse_right": self.remote_mouse_right,
                    "commands": cmds,
                }
        return {"ok": False, "error": f"unknown cmd: {cmd}"}

    def has_urgent_telemetry(self) -> bool:
        with self._lock:
            return self._telemetry_dirty or bool(self.pending_audio_events)

    def get_browser_telemetry(self) -> Dict[str, Any]:
        with self._lock:
            st = self.latest_sim_dict
            gpu = self.latest_gpu_metrics
            m = self.latest_mission
            events = list(self.pending_audio_events)
            self.pending_audio_events.clear()
            self._telemetry_dirty = False

            m_state = str(m.get("mission_state", self.mission_state))
            compat_status = "playing" if m_state == "active" else ("defeated" if m_state == "defeat" else m_state)
            shots_fired = int(m.get("shots_fired", 0))
            shots_hit = int(m.get("shots_hit", 0))
            acc_pct = int(round((shots_hit / max(1, shots_fired)) * 100.0)) if shots_fired > 0 else 0
            wpn_state = int(st.get("weapon_state", 0))
            active_wid = str(m.get("active_weapon_id", self.active_weapon_id))
            wpn_alias = WEAPON_CANONICAL_TO_ALIAS.get(active_wid, active_wid.lower())
            obj_text = str(m.get("objective_text", "Godot 4.4.1 Forward+ Vulkan Photogrammetry Runtime"))

            fps_val = float(gpu.get("fps", 60.0))
            fps_1pct = float(gpu.get("fps_1pct_low", fps_val))
            vram_mb = float(gpu.get("vram_used_mb", 0.0))
            render_w = int(gpu.get("render_width", 1280))
            render_h = int(gpu.get("render_height", 720))

            return {
                "theater": self.active_theater,
                "act": self.active_act,
                "world_key": str(m.get("world_key", self.active_world_key)),
                "mission_state": m_state,
                "status": compat_status,
                "active_weapon_id": active_wid,
                "weapon": wpn_alias,
                "weapon_name": WEAPON_DISPLAY.get(active_wid, active_wid),
                "ammo": int(st.get("ammo_in_mag", 5)),
                "reserve": int(st.get("reserve_ammo", 45)),
                "mag_cap": int(st.get("mag_capacity", 5)),
                "grenades": int(m.get("grenades_left", self.grenades_left)),
                "health": round(float(st.get("health", 100.0)), 1),
                "stamina": round(float(st.get("stamina", 100.0)), 1),
                "bleeding": bool(st.get("is_bleeding", 0)),
                "bandages": int(st.get("bandage_count", 3)),
                "reloading": wpn_state in (4, 5, 6),
                "bandaging": wpn_state == 10,
                "bpm": int(round(float(st.get("heart_rate_bpm", 72.0)))),
                "stance": int(m.get("stance", self.stance)),
                "ev100": float(m.get("ev100", 0.0)),
                "server_fps": fps_val,
                "fps_1pct_low": fps_1pct,
                "render_width": render_w,
                "render_height": render_h,
                "draw_calls": int(gpu.get("draw_calls", 0)),
                "vram_used_mb": vram_mb,
                "peak_vram_gb": round(vram_mb / 1024.0, 3),
                "gpu": str(gpu.get("adapter_name", "NVIDIA Tesla T4 Vulkan")),
                "gpu_vendor": str(gpu.get("adapter_vendor", "NVIDIA")),
                "backend": "godot44_forward_plus_vulkan",
                "enemies_remaining": int(m.get("enemies_remaining", 0)),
                "enemies_total": int(m.get("enemies_total", 4)),
                "ai_agent_count": len(self.latest_ai_agents),
                "kills": int(m.get("kills", 0)),
                "accuracy": acc_pct,
                "elapsed": int(m.get("elapsed", 0)),
                "objective_text": obj_text,
                "objective": obj_text,
                "obj_dist": float(m.get("obj_dist", 0.0)),
                "interact_prompt": str(m.get("interact_prompt", "")),
                "speaker": str(m.get("speaker", "PROJECT: 54 V3 · GODOT 4.4 VULKAN")),
                "callout": str(m.get("callout", "")),
                "callout_en": str(m.get("callout_en", "")),
                "callout_pos": m.get("callout_pos", None),
                "grenade_danger": bool(m.get("grenade_danger", False)),
                "grenade_dist": float(m.get("grenade_dist", 0.0)),
                "damage_flash": float(m.get("damage_flash", 0.0)),
                "hit_marker": False,
                "hit_lethal": False,
                "hit_headshot": False,
                "victory_title": str(m.get("victory_title", "")),
                "victory_summary": str(m.get("victory_summary", "")),
                "zero_hud_clean": bool(self.zero_hud_clean),
                "comfort": dict(self.comfort_state),
                "listener": dict(self.latest_listener),
                "indoor_factor": round(float(self.latest_indoor_factor), 3),
                "is_indoor": bool(self.latest_indoor_factor >= 0.45),
                "audio_events": events,
                "audio": events,
                "rain": float(m.get("rain", 0.35)),
            }

    def _serve_client(self, conn: socket.socket) -> None:
        buf = b""
        try:
            if conn.family in (socket.AF_INET, socket.AF_INET6):
                try:
                    conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                except OSError:
                    pass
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
        try:
            srv.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except OSError:
            pass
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

        print(
            f"[P54-DAEMON] Native C++20 Combat + TacticalAIKernel Daemon listening on "
            f"tcp://{self.host}:{self.port} (TCP_NODELAY=1, {self.core.lib_path})"
        )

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
    parser = argparse.ArgumentParser(description="Project: 54 V3 Native C++20 Combat + TacticalAIKernel Daemon")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8056)
    parser.add_argument("--unix-socket", default=None)
    parser.add_argument("--scene", default="hill_a1_bunker")
    args = parser.parse_args()

    daemon = Project54CombatDaemon(
        host=args.host,
        port=args.port,
        unix_socket_path=args.unix_socket,
        initial_scene=args.scene,
    )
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
