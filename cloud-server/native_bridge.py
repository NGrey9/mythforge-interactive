"""
Python ctypes bridge to the compiled Native C++20 Project: 54 V3 Engine Core
(libproject54_core.so on Kaggle/Colab/AWS Linux; project54_core.dll on Windows).
Drives BOTH verified C++20 simulation kernels at native speed:
  1. GameplayCore: FreeAimController, SpringRecoilSolver, BallisticsSolver,
     WeaponStateMachine, HealthSuppression & TrueFirstPersonIKSolver
  2. TacticalAIKernel (TacticalAIKernelCAPI): EQS Cover Reservation,
     Fire-and-Maneuver flanking, Humanized Perception, Suppression,
     Grenade Evasion, Hit-Stagger & Ragdoll Impulses.
"""
from __future__ import annotations

import ctypes
import platform
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
NATIVE_DIR = Path(__file__).resolve().parent / "native"

# ============================================================================
# TacticalAIKernelCAPI Flat Enumerations (1:1 with TacticalAIKernelCAPI.h)
# ============================================================================
P54_AI_FACTION_VIET_MINH = 0
P54_AI_FACTION_FRENCH_UNION = 1

P54_AI_ARCH_SQ_LEADER = 0
P54_AI_ARCH_SQ_SAPPER = 1
P54_AI_ARCH_SQ_SUPPORT = 2
P54_AI_ARCH_FR_TRENCH_RIFLEMAN = 3
P54_AI_ARCH_FR_TRENCH_SWEEPER = 4
P54_AI_ARCH_FR_BUNKER_SUPPRESSOR = 5
P54_AI_ARCH_FR_GARRISON_NCO = 6

P54_AI_STANCE_STANDING = 0
P54_AI_STANCE_CROUCHING = 1
P54_AI_STANCE_PRONE = 2

P54_AI_COVER_LOW_110CM = 0
P54_AI_COVER_FIRING_STEP_110CM = 1
P54_AI_COVER_HIGH_CORNER = 2
P54_AI_COVER_BUNKER_SLIT_130CM = 3
P54_AI_COVER_HIGH_LANDMARK_BANYAN = 4
P54_AI_COVER_WINDOW_SILL_110CM = 5
P54_AI_COVER_BALCONY_110CM = 6
P54_AI_COVER_BREACH_CORNER = 7

P54_AI_HITZONE_LIMB = 0
P54_AI_HITZONE_TORSO = 1
P54_AI_HITZONE_HEAD = 2

P54_AI_WEAPON_MOSIN_M44 = 0
P54_AI_WEAPON_MAS36 = 1
P54_AI_WEAPON_MAT49 = 2
P54_AI_WEAPON_PPSH41 = 3
P54_AI_WEAPON_STEN_MK2 = 4
P54_AI_WEAPON_FM2429_LMG = 5
P54_AI_WEAPON_RUBY_PISTOL = 6
P54_AI_WEAPON_OF37 = 7
P54_AI_WEAPON_BOM_BA_CANG = 8

WEAPON_ID_TO_AI_CODE = {
    "WPN_MosinM44": P54_AI_WEAPON_MOSIN_M44,
    "WPN_MAS36": P54_AI_WEAPON_MAS36,
    "WPN_MAT49": P54_AI_WEAPON_MAT49,
    "WPN_PPSh41": P54_AI_WEAPON_PPSH41,
    "WPN_StenMkII": P54_AI_WEAPON_STEN_MK2,
    "WPN_FM2429": P54_AI_WEAPON_FM2429_LMG,
    "WPN_RubyPistol": P54_AI_WEAPON_RUBY_PISTOL,
    "WPN_OF37": P54_AI_WEAPON_OF37,
    "WPN_BomBaCang": P54_AI_WEAPON_BOM_BA_CANG,
}


# ============================================================================
# Coordinate Conversion Helpers (Godot 4 Y-Up m <-> AI Kernel Z-Up cm)
# Matches TacticalAIKernelCAPI.h inline helpers 1:1
# ============================================================================
def godot_pos_to_ai_cm(gx: float, gy: float, gz: float) -> Tuple[float, float, float]:
    return (-gz * 100.0, gx * 100.0, gy * 100.0)


def ai_cm_to_godot_pos(ax: float, ay: float, az: float) -> Tuple[float, float, float]:
    return (ay * 0.01, az * 0.01, -ax * 0.01)


def godot_dir_to_ai(dx: float, dy: float, dz: float) -> Tuple[float, float, float]:
    return (-dz, dx, dy)


def ai_dir_to_godot(ax: float, ay: float, az: float) -> Tuple[float, float, float]:
    return (ay, az, -ax)


def ai_yaw_to_godot_deg(ai_yaw_deg: float) -> float:
    return -ai_yaw_deg


def godot_yaw_to_ai_deg(godot_yaw_deg: float) -> float:
    return -godot_yaw_deg


# ============================================================================
# GameplayCore C-ABI Structures (project54_c_api.h)
# ============================================================================
class P54InputPacket(ctypes.Structure):
    _fields_ = [
        ("look_delta_yaw_deg", ctypes.c_float),
        ("look_delta_pitch_deg", ctypes.c_float),
        ("move_forward", ctypes.c_float),
        ("move_right", ctypes.c_float),
        ("lean_target", ctypes.c_float),
        ("stance", ctypes.c_int32),
        ("fire_pressed", ctypes.c_int32),
        ("fire_held", ctypes.c_int32),
        ("ads_held", ctypes.c_int32),
        ("reload_held", ctypes.c_int32),
        ("sprint_held", ctypes.c_int32),
        ("bandage_held", ctypes.c_int32),
        ("grenade_pressed", ctypes.c_int32),
        ("grenade_held", ctypes.c_int32),
        ("hold_breath", ctypes.c_int32),
        ("is_indoor", ctypes.c_int32),
        ("wall_dist_cm", ctypes.c_float),
        ("camera_stability", ctypes.c_float),
    ]


class P54SimState(ctypes.Structure):
    _fields_ = [
        ("free_aim_yaw_deg", ctypes.c_float),
        ("free_aim_pitch_deg", ctypes.c_float),
        ("torso_turn_yaw_deg", ctypes.c_float),
        ("torso_turn_pitch_deg", ctypes.c_float),
        ("ads_alpha", ctypes.c_float),
        ("weapon_loc_x_cm", ctypes.c_float),
        ("weapon_loc_y_cm", ctypes.c_float),
        ("weapon_loc_z_cm", ctypes.c_float),
        ("weapon_rot_pitch_deg", ctypes.c_float),
        ("weapon_rot_yaw_deg", ctypes.c_float),
        ("weapon_rot_roll_deg", ctypes.c_float),
        ("cam_bob_x_cm", ctypes.c_float),
        ("cam_bob_y_cm", ctypes.c_float),
        ("cam_bob_z_cm", ctypes.c_float),
        ("cam_rot_pitch_deg", ctypes.c_float),
        ("cam_rot_yaw_deg", ctypes.c_float),
        ("cam_rot_roll_deg", ctypes.c_float),
        ("cordite_smoke", ctypes.c_float),
        ("harness_height_cm", ctypes.c_float),
        ("lean_lateral_cm", ctypes.c_float),
        ("lean_roll_deg", ctypes.c_float),
        ("prone_alpha", ctypes.c_float),
        ("landing_dip_cm", ctypes.c_float),
        ("weapon_state", ctypes.c_int32),
        ("ammo_in_mag", ctypes.c_int32),
        ("reserve_ammo", ctypes.c_int32),
        ("mag_capacity", ctypes.c_int32),
        ("diegetic_tier", ctypes.c_int32),
        ("is_exact_ammo", ctypes.c_int32),
        ("health", ctypes.c_float),
        ("stamina", ctypes.c_float),
        ("suppression", ctypes.c_float),
        ("heart_rate_bpm", ctypes.c_float),
        ("wound_desat", ctypes.c_float),
        ("vignette_alpha", ctypes.c_float),
        ("is_bleeding", ctypes.c_int32),
        ("is_alive", ctypes.c_int32),
        ("bandage_count", ctypes.c_int32),
        ("fired_shot", ctypes.c_int32),
        ("dry_fired", ctypes.c_int32),
        ("reload_started", ctypes.c_int32),
        ("reload_completed", ctypes.c_int32),
        ("mag_check_started", ctypes.c_int32),
        ("bolt_cycle_started", ctypes.c_int32),
        ("grenade_released", ctypes.c_int32),
        ("bandage_completed", ctypes.c_int32),
        ("muzzle_velocity_mps", ctypes.c_float),
    ]


class P54PenetrationResult(ctypes.Structure):
    _fields_ = [
        ("outcome", ctypes.c_int32),
        ("retained_energy", ctypes.c_float),
        ("damage_at_range", ctypes.c_float),
        ("deflection_deg", ctypes.c_float),
    ]


# ============================================================================
# TacticalAIKernelCAPI Structures (TacticalAIKernelCAPI.h)
# ============================================================================
class P54AIPlayerStateC(ctypes.Structure):
    _fields_ = [
        ("pos_cm", ctypes.c_float * 3),
        ("aim_forward_cm", ctypes.c_float * 3),
        ("velocity_cm_s", ctypes.c_float * 3),
        ("stance", ctypes.c_int32),
        ("is_firing", ctypes.c_int32),
        ("is_indoor", ctypes.c_int32),
        ("active_weapon_code", ctypes.c_int32),
        ("active_act", ctypes.c_int32),
    ]


class P54AIAgentOutC(ctypes.Structure):
    _fields_ = [
        ("agent_id", ctypes.c_int32),
        ("faction", ctypes.c_int32),
        ("archetype", ctypes.c_int32),
        ("role_enum", ctypes.c_int32),
        ("state_enum", ctypes.c_int32),
        ("stance_enum", ctypes.c_int32),
        ("pos_cm", ctypes.c_float * 3),
        ("move_target_cm", ctypes.c_float * 3),
        ("aim_target_cm", ctypes.c_float * 3),
        ("yaw_deg", ctypes.c_float),
        ("crouch_alpha", ctypes.c_float),
        ("peek_side", ctypes.c_int32),
        ("suppression_0_100", ctypes.c_float),
        ("health", ctypes.c_float),
        ("alive", ctypes.c_int32),
        ("has_direct_los", ctypes.c_int32),
        ("wants_fire", ctypes.c_int32),
        ("fire_spread_deg", ctypes.c_float),
        ("wants_reload", ctypes.c_int32),
        ("wants_grenade", ctypes.c_int32),
        ("hit_stagger_sec", ctypes.c_float),
        ("ragdoll_active", ctypes.c_int32),
        ("ragdoll_impulse_cm_s", ctypes.c_float * 3),
        ("callout_code", ctypes.c_int32),
        ("reserved_cover_id", ctypes.c_int32),
    ]


def ai_agent_to_dict(ag: P54AIAgentOutC) -> Dict[str, Any]:
    px, py, pz = float(ag.pos_cm[0]), float(ag.pos_cm[1]), float(ag.pos_cm[2])
    mx, my, mz = float(ag.move_target_cm[0]), float(ag.move_target_cm[1]), float(ag.move_target_cm[2])
    ax, ay, az = float(ag.aim_target_cm[0]), float(ag.aim_target_cm[1]), float(ag.aim_target_cm[2])
    rx, ry, rz = (
        float(ag.ragdoll_impulse_cm_s[0]),
        float(ag.ragdoll_impulse_cm_s[1]),
        float(ag.ragdoll_impulse_cm_s[2]),
    )
    gp = ai_cm_to_godot_pos(px, py, pz)
    gm = ai_cm_to_godot_pos(mx, my, mz)
    ga = ai_cm_to_godot_pos(ax, ay, az)
    gr = ai_cm_to_godot_pos(rx, ry, rz)
    yaw_ai = float(ag.yaw_deg)
    return {
        "agent_id": int(ag.agent_id),
        "faction": int(ag.faction),
        "archetype": int(ag.archetype),
        "role_enum": int(ag.role_enum),
        "state_enum": int(ag.state_enum),
        "stance_enum": int(ag.stance_enum),
        "pos_cm": [round(px, 2), round(py, 2), round(pz, 2)],
        "move_target_cm": [round(mx, 2), round(my, 2), round(mz, 2)],
        "aim_target_cm": [round(ax, 2), round(ay, 2), round(az, 2)],
        "pos_m": [round(gp[0], 3), round(gp[1], 3), round(gp[2], 3)],
        "move_target_m": [round(gm[0], 3), round(gm[1], 3), round(gm[2], 3)],
        "aim_target_m": [round(ga[0], 3), round(ga[1], 3), round(ga[2], 3)],
        "yaw_deg": round(yaw_ai, 2),
        "godot_yaw_deg": round(ai_yaw_to_godot_deg(yaw_ai), 2),
        "crouch_alpha": round(float(ag.crouch_alpha), 3),
        "peek_side": int(ag.peek_side),
        "suppression_0_100": round(float(ag.suppression_0_100), 2),
        "health": round(float(ag.health), 2),
        "alive": int(ag.alive),
        "has_direct_los": int(ag.has_direct_los),
        "wants_fire": int(ag.wants_fire),
        "fire_spread_deg": round(float(ag.fire_spread_deg), 2),
        "wants_reload": int(ag.wants_reload),
        "wants_grenade": int(ag.wants_grenade),
        "hit_stagger_sec": round(float(ag.hit_stagger_sec), 3),
        "ragdoll_active": int(ag.ragdoll_active),
        "ragdoll_impulse_cm_s": [round(rx, 2), round(ry, 2), round(rz, 2)],
        "ragdoll_impulse_m_s": [round(gr[0], 3), round(gr[1], 3), round(gr[2], 3)],
        "callout_code": int(ag.callout_code),
        "reserved_cover_id": int(ag.reserved_cover_id),
    }


class NativeProject54Core:
    def __init__(self, weapons_json: Path | None = None, penetration_json: Path | None = None):
        lib_name = "project54_core.dll" if platform.system().lower() == "windows" else "libproject54_core.so"
        lib_path = NATIVE_DIR / lib_name
        if not lib_path.exists():
            from native.build_native import build
            lib_path = build()

        self._lib = ctypes.CDLL(str(lib_path))
        # Auto-rebuild stale pre-V3 binary if TacticalAIKernelCAPI symbols are missing
        if not hasattr(self._lib, "p54_ai_create_world"):
            from native.build_native import build
            lib_path = build()
            self._lib = ctypes.CDLL(str(lib_path))

        self._bind_signatures()

        w_path = weapons_json or (ROOT / "design" / "gunplay" / "data" / "weapons-full-campaign-1946-1954.json")
        if not w_path.exists():
            w_path = ROOT / "design" / "gunplay" / "data" / "weapons-1954-hill-a1.json"
        p_path = penetration_json or (ROOT / "design" / "gunplay" / "data" / "penetration-matrix.json")

        self._handle = self._lib.p54_create(str(w_path).encode("utf-8"), str(p_path).encode("utf-8"))
        if not self._handle:
            raise RuntimeError(f"Failed to initialize Native C++20 Project54Core from {w_path}")

        self._ai_world: Optional[int] = None
        self.has_tactical_ai: bool = hasattr(self._lib, "p54_ai_create_world")
        if self.has_tactical_ai:
            self._ai_world = self._lib.p54_ai_create_world()

        self._ai_out_buf = (P54AIAgentOutC * 32)()
        self.lib_path = str(lib_path)

    def _bind_signatures(self):
        L = self._lib
        L.p54_create.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
        L.p54_create.restype = ctypes.c_void_p
        L.p54_destroy.argtypes = [ctypes.c_void_p]
        L.p54_destroy.restype = None
        L.p54_equip_weapon.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        L.p54_equip_weapon.restype = ctypes.c_int32
        L.p54_tick.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(P54InputPacket),
            ctypes.c_float,
            ctypes.POINTER(P54SimState),
        ]
        L.p54_tick.restype = None
        L.p54_apply_damage.argtypes = [ctypes.c_void_p, ctypes.c_float]
        L.p54_add_suppression.argtypes = [ctypes.c_void_p, ctypes.c_float]
        L.p54_trigger_tnt960.argtypes = [ctypes.c_void_p, ctypes.c_int32]
        L.p54_trigger_landing.argtypes = [ctypes.c_void_p, ctypes.c_float]
        L.p54_reset_vitals.argtypes = [ctypes.c_void_p]
        L.p54_eval_ballistic_hit.argtypes = [
            ctypes.c_void_p,
            ctypes.c_int32,
            ctypes.c_float,
            ctypes.c_float,
            ctypes.c_int32,
        ]
        L.p54_eval_ballistic_hit.restype = P54PenetrationResult

        # Bind TacticalAIKernelCAPI symbols
        if hasattr(L, "p54_ai_create_world"):
            L.p54_ai_create_world.argtypes = []
            L.p54_ai_create_world.restype = ctypes.c_void_p
            L.p54_ai_destroy_world.argtypes = [ctypes.c_void_p]
            L.p54_ai_destroy_world.restype = None
            L.p54_ai_reset_hill_a1_shot1.argtypes = [ctypes.c_void_p]
            L.p54_ai_reset_hill_a1_shot1.restype = None
            L.p54_ai_register_cover_node.argtypes = [
                ctypes.c_void_p,
                ctypes.c_int32,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_int32,
                ctypes.c_int32,
                ctypes.c_int32,
                ctypes.c_int32,
            ]
            L.p54_ai_register_cover_node.restype = ctypes.c_int32
            L.p54_ai_register_occluder_box.argtypes = [
                ctypes.c_void_p,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_int32,
                ctypes.c_int32,
                ctypes.c_int32,
                ctypes.c_int32,
            ]
            L.p54_ai_register_occluder_box.restype = ctypes.c_int32
            L.p54_ai_register_doorway.argtypes = [
                ctypes.c_void_p,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_int32,
            ]
            L.p54_ai_register_doorway.restype = ctypes.c_int32
            L.p54_ai_spawn_agent.argtypes = [
                ctypes.c_void_p,
                ctypes.c_int32,
                ctypes.c_int32,
                ctypes.c_int32,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_float,
            ]
            L.p54_ai_spawn_agent.restype = ctypes.c_int32
            L.p54_ai_notify_sound.argtypes = [
                ctypes.c_void_p,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_int32,
            ]
            L.p54_ai_notify_sound.restype = None
            L.p54_ai_notify_bullet_whiz.argtypes = [
                ctypes.c_void_p,
                ctypes.c_int32,
                ctypes.c_float,
            ]
            L.p54_ai_notify_bullet_whiz.restype = None
            L.p54_ai_notify_grenade.argtypes = [
                ctypes.c_void_p,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_float,
            ]
            L.p54_ai_notify_grenade.restype = None
            L.p54_ai_apply_damage.argtypes = [
                ctypes.c_void_p,
                ctypes.c_int32,
                ctypes.c_float,
                ctypes.c_int32,
                ctypes.c_float,
                ctypes.c_float,
                ctypes.c_float,
            ]
            L.p54_ai_apply_damage.restype = ctypes.c_int32
            L.p54_ai_tick.argtypes = [
                ctypes.c_void_p,
                ctypes.c_float,
                ctypes.POINTER(P54AIPlayerStateC),
                ctypes.POINTER(P54AIAgentOutC),
                ctypes.c_int32,
            ]
            L.p54_ai_tick.restype = ctypes.c_int32

        if hasattr(L, "p54_gdext_get_api_version"):
            L.p54_gdext_get_api_version.argtypes = []
            L.p54_gdext_get_api_version.restype = ctypes.c_int32

    # --- GameplayCore Methods ---
    def equip_weapon(self, weapon_id: str) -> bool:
        return bool(self._lib.p54_equip_weapon(self._handle, weapon_id.encode("utf-8")))

    def tick(self, pkt: P54InputPacket, dt_sec: float) -> P54SimState:
        out = P54SimState()
        self._lib.p54_tick(self._handle, ctypes.byref(pkt), ctypes.c_float(dt_sec), ctypes.byref(out))
        return out

    def apply_damage(self, raw_damage: float):
        self._lib.p54_apply_damage(self._handle, ctypes.c_float(raw_damage))

    def add_suppression(self, impulse: float):
        self._lib.p54_add_suppression(self._handle, ctypes.c_float(impulse))

    def trigger_tnt960(self, stance: int):
        self._lib.p54_trigger_tnt960(self._handle, ctypes.c_int32(stance))

    def trigger_landing(self, down_speed_cm_s: float):
        self._lib.p54_trigger_landing(self._handle, ctypes.c_float(down_speed_cm_s))

    def reset_vitals(self):
        self._lib.p54_reset_vitals(self._handle)

    def eval_ballistic_hit(
        self,
        surface_type: int,
        wall_thickness_cm: float,
        distance_m: float,
        hit_zone: int = 1,
    ) -> P54PenetrationResult:
        return self._lib.p54_eval_ballistic_hit(
            self._handle,
            ctypes.c_int32(surface_type),
            ctypes.c_float(wall_thickness_cm),
            ctypes.c_float(distance_m),
            ctypes.c_int32(hit_zone),
        )

    # --- TacticalAIKernelCAPI Methods ---
    def ai_create_world(self) -> int:
        if not self.has_tactical_ai:
            return 0
        if self._ai_world:
            self._lib.p54_ai_destroy_world(self._ai_world)
        self._ai_world = self._lib.p54_ai_create_world()
        return int(self._ai_world or 0)

    def ai_reset_hill_a1_shot1(self) -> None:
        if self.has_tactical_ai and self._ai_world:
            self._lib.p54_ai_reset_hill_a1_shot1(self._ai_world)

    def ai_register_cover_node(
        self,
        cover_id: int,
        x_cm: float,
        y_cm: float,
        z_cm: float,
        facing_deg: float,
        height_type: int = P54_AI_COVER_LOW_110CM,
        can_lean_left: int = 1,
        can_lean_right: int = 1,
        act: int = 4,
    ) -> int:
        if not (self.has_tactical_ai and self._ai_world):
            return -1
        return int(
            self._lib.p54_ai_register_cover_node(
                self._ai_world,
                ctypes.c_int32(cover_id),
                ctypes.c_float(x_cm),
                ctypes.c_float(y_cm),
                ctypes.c_float(z_cm),
                ctypes.c_float(facing_deg),
                ctypes.c_int32(height_type),
                ctypes.c_int32(can_lean_left),
                ctypes.c_int32(can_lean_right),
                ctypes.c_int32(act),
            )
        )

    def ai_register_occluder_box(
        self,
        min_x_cm: float,
        min_y_cm: float,
        min_z_cm: float,
        max_x_cm: float,
        max_y_cm: float,
        max_z_cm: float,
        blocks_vision: int = 1,
        blocks_bullets: int = 1,
        is_high_wall: int = 1,
        act: int = 4,
    ) -> bool:
        if not (self.has_tactical_ai and self._ai_world):
            return False
        return bool(
            self._lib.p54_ai_register_occluder_box(
                self._ai_world,
                ctypes.c_float(min_x_cm),
                ctypes.c_float(min_y_cm),
                ctypes.c_float(min_z_cm),
                ctypes.c_float(max_x_cm),
                ctypes.c_float(max_y_cm),
                ctypes.c_float(max_z_cm),
                ctypes.c_int32(blocks_vision),
                ctypes.c_int32(blocks_bullets),
                ctypes.c_int32(is_high_wall),
                ctypes.c_int32(act),
            )
        )

    def ai_register_doorway(
        self,
        cx_cm: float,
        cy_cm: float,
        cz_cm: float,
        nx: float,
        ny: float,
        width_cm: float = 120.0,
        height_cm: float = 230.0,
        act: int = 4,
    ) -> bool:
        if not (self.has_tactical_ai and self._ai_world):
            return False
        return bool(
            self._lib.p54_ai_register_doorway(
                self._ai_world,
                ctypes.c_float(cx_cm),
                ctypes.c_float(cy_cm),
                ctypes.c_float(cz_cm),
                ctypes.c_float(nx),
                ctypes.c_float(ny),
                ctypes.c_float(width_cm),
                ctypes.c_float(height_cm),
                ctypes.c_int32(act),
            )
        )

    def ai_spawn_agent(
        self,
        agent_id: int,
        faction: int,
        archetype: int,
        x_cm: float,
        y_cm: float,
        z_cm: float,
    ) -> bool:
        if not (self.has_tactical_ai and self._ai_world):
            return False
        return bool(
            self._lib.p54_ai_spawn_agent(
                self._ai_world,
                ctypes.c_int32(agent_id),
                ctypes.c_int32(faction),
                ctypes.c_int32(archetype),
                ctypes.c_float(x_cm),
                ctypes.c_float(y_cm),
                ctypes.c_float(z_cm),
            )
        )

    def ai_notify_sound(
        self,
        x_cm: float,
        y_cm: float,
        z_cm: float,
        loudness_db: float,
        source_faction: int = P54_AI_FACTION_VIET_MINH,
    ) -> None:
        if self.has_tactical_ai and self._ai_world:
            self._lib.p54_ai_notify_sound(
                self._ai_world,
                ctypes.c_float(x_cm),
                ctypes.c_float(y_cm),
                ctypes.c_float(z_cm),
                ctypes.c_float(loudness_db),
                ctypes.c_int32(source_faction),
            )

    def ai_notify_bullet_whiz(self, agent_id: int, closest_dist_cm: float) -> None:
        if self.has_tactical_ai and self._ai_world:
            self._lib.p54_ai_notify_bullet_whiz(
                self._ai_world,
                ctypes.c_int32(agent_id),
                ctypes.c_float(closest_dist_cm),
            )

    def ai_notify_grenade(self, x_cm: float, y_cm: float, z_cm: float, fuse_sec: float = 3.2) -> None:
        if self.has_tactical_ai and self._ai_world:
            self._lib.p54_ai_notify_grenade(
                self._ai_world,
                ctypes.c_float(x_cm),
                ctypes.c_float(y_cm),
                ctypes.c_float(z_cm),
                ctypes.c_float(fuse_sec),
            )

    def ai_apply_damage(
        self,
        agent_id: int,
        damage: float,
        hit_zone: int = P54_AI_HITZONE_TORSO,
        impulse_x_cm_s: float = 0.0,
        impulse_y_cm_s: float = 0.0,
        impulse_z_cm_s: float = 0.0,
    ) -> int:
        if not (self.has_tactical_ai and self._ai_world):
            return 0
        return int(
            self._lib.p54_ai_apply_damage(
                self._ai_world,
                ctypes.c_int32(agent_id),
                ctypes.c_float(damage),
                ctypes.c_int32(hit_zone),
                ctypes.c_float(impulse_x_cm_s),
                ctypes.c_float(impulse_y_cm_s),
                ctypes.c_float(impulse_z_cm_s),
            )
        )

    def ai_tick(self, dt_sec: float, player_state: P54AIPlayerStateC) -> List[P54AIAgentOutC]:
        if not (self.has_tactical_ai and self._ai_world):
            return []
        written = int(
            self._lib.p54_ai_tick(
                self._ai_world,
                ctypes.c_float(dt_sec),
                ctypes.byref(player_state),
                self._ai_out_buf,
                ctypes.c_int32(len(self._ai_out_buf)),
            )
        )
        return [self._ai_out_buf[i] for i in range(max(0, min(written, len(self._ai_out_buf))))]

    def gdext_api_version(self) -> int:
        if hasattr(self._lib, "p54_gdext_get_api_version"):
            return int(self._lib.p54_gdext_get_api_version())
        return 0

    def close(self):
        if getattr(self, "_ai_world", None):
            try:
                self._lib.p54_ai_destroy_world(self._ai_world)
            except Exception:
                pass
            self._ai_world = None
        if getattr(self, "_handle", None):
            try:
                self._lib.p54_destroy(self._handle)
            except Exception:
                pass
            self._handle = None

    def __del__(self):
        self.close()
