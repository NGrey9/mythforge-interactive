"""
Python ctypes bridge to the compiled Native C++20 Project: 54 Engine Core
(libproject54_core.so on Kaggle/Colab/AWS Linux; project54_core.dll on Windows).
Drives exact FreeAimController, SpringRecoilSolver, BallisticsSolver,
WeaponStateMachine, HealthSuppression & TrueFirstPersonIKSolver at native C++20 speed!
"""
from __future__ import annotations

import ctypes
import platform
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NATIVE_DIR = Path(__file__).resolve().parent / "native"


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


class NativeProject54Core:
    def __init__(self, weapons_json: Path | None = None, penetration_json: Path | None = None):
        lib_name = "project54_core.dll" if platform.system().lower() == "windows" else "libproject54_core.so"
        lib_path = NATIVE_DIR / lib_name
        if not lib_path.exists():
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

    def eval_ballistic_hit(self, surface_type: int, wall_thickness_cm: float, distance_m: float, hit_zone: int = 1) -> P54PenetrationResult:
        return self._lib.p54_eval_ballistic_hit(
            self._handle,
            ctypes.c_int32(surface_type),
            ctypes.c_float(wall_thickness_cm),
            ctypes.c_float(distance_m),
            ctypes.c_int32(hit_zone),
        )

    def close(self):
        if getattr(self, "_handle", None):
            self._lib.p54_destroy(self._handle)
            self._handle = None

    def __del__(self):
        self.close()
