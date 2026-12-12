#!/usr/bin/env python3
"""
Project: 54 — Hill A1 (Eliane 2, 1954) 1,000-Tick Headless Tactical AI Simulation
================================================================================
Mirrors `src/ai/core/TacticalAIKernel.h/.cpp` 1:1 against REAL upstream contracts:
  - design/levels/blockout-coordinates.json     (all 36 COV_01..COV_36, occluders, EV100 zones, 110-140 cm doorways)
  - design/gunplay/data/weapons-1954-hill-a1.json (Mosin M44, MAS-36, MAT-49, PPSh-41, OF-37)
  - design/audio-ui/callout-localization-vi-fr.json (audio LOC_ID validation)

Verifies:
  1. 0 cover-oscillation deadlocks (CoverSwitchCooldown >= 2.5s + hysteresis)
  2. 0 duplicate cover reservations across all 1,000 ticks
  3. 100% grenade evasions triggered with 0.35s human delay & "LOC_FR_TAC_GRENADE" telegraph
  4. 0 friendly muzzle-cone violations lasting > 0.5s (±18 deg / 400 cm) & 0 doorway jams
  5. Dynamic French Fire-and-Maneuver split (Suppressor + Flanker) & Suppression >= 60 ducking
  6. Humanized anti-aimbot perception (EV -2.0 dark slowdown >= 2.0x, 0 wallhack precision shots,
     ±3.5 deg initial acquisition burst tightening to ±1.0 deg)

Runs in < 1s on $0 Python 3 (GitHub Codespaces / local CI) with exit code 0 on 100% PASS.
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

# -----------------------------------------------------------------------------
# Upstream Contract Paths
# -----------------------------------------------------------------------------
REPO_ROOT = Path(__file__).resolve().parents[3]
BLOCKOUT_JSON = REPO_ROOT / "design" / "levels" / "blockout-coordinates.json"
WEAPONS_JSON = REPO_ROOT / "design" / "gunplay" / "data" / "weapons-1954-hill-a1.json"
CALLOUTS_JSON = REPO_ROOT / "design" / "audio-ui" / "callout-localization-vi-fr.json"

# -----------------------------------------------------------------------------
# Locked Constants (Exact 1:1 Mirror of TacticalAIConstants in TacticalAIKernel.h)
# -----------------------------------------------------------------------------
DT_SEC = 0.05
TOTAL_TICKS = 1000

FOCUS_CONE_HALF_DEG = 27.5         # 55 deg total focus cone
PERIPHERAL_CONE_HALF_DEG = 60.0    # 120 deg total peripheral cone
FOCUS_REACTION_MIN_SEC = 0.25
FOCUS_REACTION_MAX_SEC = 0.45
PERIPHERAL_REACTION_MIN_SEC = 0.70
PERIPHERAL_REACTION_MAX_SEC = 1.20
PRONE_DARK_DETECT_MULT = 2.20
CROUCH_DETECT_MULT = 1.38
DARK_INTERIOR_DETECT_MULT = 1.65
BRIGHT_FLARE_DETECT_MULT = 0.80
MAX_VISUAL_RANGE_CM = 4500.0

LKP_MAX_EXTRAP_SEC = 0.60
LKP_MAX_EXTRAP_CM = 150.0
MEMORY_EXPIRATION_SEC = 14.0
INITIAL_ACQ_SPREAD_DEG = 3.50
SUSTAINED_SPREAD_DEG = 1.00
LKP_SUPPRESS_SPREAD_DEG = 4.50
PINNED_BLIND_SPREAD_DEG = 6.50
INITIAL_WARNING_SHOTS = 2
INITIAL_WARNING_WINDOW_SEC = 1.00

W_BLOCKS_LOS = 0.40
W_OPT_RANGE = 0.25
W_FLANK_GAIN = 0.20
W_DIST_PENALTY = 0.15
W_EXPOSED_FLANK = 0.50
DIST_PENALTY_NORM_CM = 2500.0

PENALTY_RESERVED = -10000.0
PENALTY_AVOID_BARREL = -1000.0
PENALTY_AVOID_DOORWAY = -1000.0
PENALTY_AVOID_GRENADE = -1000.0
COVER_SWITCH_COOLDOWN_SEC = 2.50
PREVIOUS_COVER_TABOO_SEC = 6.50
PENALTY_RECENT_COVER_TABOO = -0.65
MIN_SCORE_GAIN_SWITCH = 0.20
FLANKER_MIN_ANGLE_DEG = 45.0

SUPPRESSION_DECAY_PER_SEC = 15.0
SUPPRESSION_DUCK_THRESHOLD = 60.0
SUPPRESSION_RECOVER_THRESHOLD = 35.0
GRENADE_REACTION_DELAY_SEC = 0.35
GRENADE_SAFE_ESCAPE_CM = 680.0

PLAYER_CONE_HALF_DEG = 18.0
PLAYER_CONE_RANGE_CM = 400.0
FRIENDLY_MAX_CONE_SEC = 0.50
DOORWAY_MIN_WIDTH_CM = 110.0
DOORWAY_MAX_WIDTH_CM = 145.0
DOORWAY_HOLD_EXCLUSION_CM = 180.0
DOORWAY_JAM_HALF_DEPTH_CM = 75.0
DOORWAY_MAX_TRANSIT_SEC = 0.70

STANDARD_CALLOUT_COOLDOWN_SEC = 4.0
FF_CALLOUT_COOLDOWN_SEC = 1.5


# -----------------------------------------------------------------------------
# 3D Math Helpers (UE5 cm, Z-Up)
# -----------------------------------------------------------------------------
@dataclass
class Vec3:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

    def __add__(self, o: "Vec3") -> "Vec3":
        return Vec3(self.x + o.x, self.y + o.y, self.z + o.z)

    def __sub__(self, o: "Vec3") -> "Vec3":
        return Vec3(self.x - o.x, self.y - o.y, self.z - o.z)

    def __mul__(self, s: float) -> "Vec3":
        return Vec3(self.x * s, self.y * s, self.z * s)

    def length(self) -> float:
        return math.sqrt(self.x * self.x + self.y * self.y + self.z * self.z)

    def length_2d(self) -> float:
        return math.hypot(self.x, self.y)

    def norm_2d(self) -> "Vec3":
        l = self.length_2d()
        return Vec3(self.x / l, self.y / l, 0.0) if l > 1e-4 else Vec3(1.0, 0.0, 0.0)

    @staticmethod
    def dot_2d(a: "Vec3", b: "Vec3") -> float:
        return a.x * b.x + a.y * b.y

    @staticmethod
    def dist(a: "Vec3", b: "Vec3") -> float:
        return (a - b).length()

    @staticmethod
    def dist_2d(a: "Vec3", b: "Vec3") -> float:
        return (a - b).length_2d()

    @staticmethod
    def from_yaw_deg(yaw_deg: float) -> "Vec3":
        r = math.radians(yaw_deg)
        return Vec3(math.cos(r), math.sin(r), 0.0)


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(v, hi))


def angle_between_2d_deg(a: Vec3, b: Vec3) -> float:
    na = a.norm_2d()
    nb = b.norm_2d()
    return math.degrees(math.acos(clamp(Vec3.dot_2d(na, nb), -1.0, 1.0)))


def yaw_from_dir_2d(d: Vec3) -> float:
    if d.length_2d() < 1e-4:
        return 0.0
    return math.degrees(math.atan2(d.y, d.x))


# -----------------------------------------------------------------------------
# World & Contract Structures
# -----------------------------------------------------------------------------
@dataclass
class WeaponProfile:
    weapon_id: str
    opt_min_cm: float
    opt_max_cm: float
    max_range_cm: float
    hearing_radius_cm: float
    muzzle_flash_mult: float
    near_miss_suppression: float
    whiz_radius_cm: float
    reload_sec: float
    min_shot_interval_sec: float
    mag_capacity: int


@dataclass
class CoverNode:
    id: str
    pos: Vec3
    facing_deg: float
    height_type: str
    can_lean_left: bool
    can_lean_right: bool
    act: int
    zone_id: str


@dataclass
class OccluderBox:
    id: str
    bmin: Vec3
    bmax: Vec3
    role: str
    material_tag: str
    act: int
    blocks_vision: bool


@dataclass
class LightingZone:
    id: str
    bmin: Vec3
    bmax: Vec3
    target_ev100: float
    is_dark_interior: bool
    act: int


@dataclass
class DoorwayPortal:
    id: str
    center: Vec3
    normal_2d: Vec3
    width_cm: float
    act: int


@dataclass
class ActiveGrenade:
    grenade_id: int
    origin: Vec3
    thrower_faction: str
    landed_time_sec: float
    fuse_remaining_sec: float
    lethal_radius_cm: float
    scatter_radius_cm: float
    detonated: bool = False
    affected_enemies: Set[str] = field(default_factory=set)
    evaded_enemies: Set[str] = field(default_factory=set)
    telegraph_enemies: Set[str] = field(default_factory=set)
    reaction_delays_sec: Dict[str, float] = field(default_factory=dict)


@dataclass
class CalloutEvent:
    speaker_id: str
    faction: str
    telegraph_id: str
    audio_loc_id: str
    line_text: str
    world_pos: Vec3
    timestamp_sec: float
    is_critical: bool = False


@dataclass
class PlayerState:
    pos: Vec3
    aim_fwd_2d: Vec3
    vel: Vec3
    stance: str = "Standing"
    is_firing: bool = False
    active_weapon_id: str = "WPN_MosinM44"


@dataclass
class TargetMemory:
    has_direct_los: bool = False
    target_locked: bool = False
    awareness: float = 0.0
    last_known_pos: Vec3 = field(default_factory=Vec3)
    last_known_vel: Vec3 = field(default_factory=Vec3)
    last_seen_sec: float = -100.0
    first_lock_sec: float = -100.0
    acquisition_shots_fired: int = 0
    has_valid_lkp: bool = False
    is_audio_only_lkp: bool = False

    def get_bounded_suppress_target(self, now_sec: float) -> Vec3:
        if self.has_direct_los or not self.has_valid_lkp:
            return self.last_known_pos
        elapsed = clamp(now_sec - self.last_seen_sec, 0.0, LKP_MAX_EXTRAP_SEC)
        drift = self.last_known_vel * elapsed
        dlen = drift.length()
        if dlen > LKP_MAX_EXTRAP_CM:
            drift = drift * (LKP_MAX_EXTRAP_CM / dlen)
        return self.last_known_pos + drift


@dataclass
class Agent:
    agent_id: str
    faction: str          # "FR" or "VI"
    archetype: str        # FR-01..FR-04 or SQ_LEADER/SQ_SUPPORT/SQ_SAPPER
    weapon: WeaponProfile
    pos: Vec3
    facing_deg: float = 180.0
    vel: Vec3 = field(default_factory=Vec3)
    move_speed: float = 360.0
    sprint_speed: float = 540.0
    stance: str = "Standing"
    alive: bool = True

    role: str = "Unassigned"
    state: str = "IdleHold"
    reserved_cover_id: str = ""
    move_goal: Optional[Vec3] = None

    suppression: float = 0.0
    ammo_in_mag: int = 5
    reload_remaining_sec: float = 0.0
    fire_cooldown_sec: float = 0.0
    last_shot_spread_deg: float = INITIAL_ACQ_SPREAD_DEG
    fired_this_tick: bool = False

    memory: TargetMemory = field(default_factory=TargetMemory)

    # Grenade reaction tracking
    active_grenade_id: int = 0
    grenade_first_perceived_sec: float = -1.0
    grenade_telegraph_emitted: bool = False
    grenade_evading: bool = False
    grenade_escape_pos: Optional[Vec3] = None

    # Telemetry
    continuous_cone_sec: float = 0.0
    max_continuous_cone_sec: float = 0.0
    cone_entries: int = 0
    continuous_doorway_sec: float = 0.0
    max_continuous_doorway_sec: float = 0.0
    cover_switch_history: List[Tuple[int, float, str, str, bool]] = field(default_factory=list)

    def eye_height_cm(self) -> float:
        return {"Standing": 165.0, "Crouching": 105.0, "Prone": 32.0}[self.stance]

    def eye_pos(self) -> Vec3:
        return Vec3(self.pos.x, self.pos.y, self.pos.z + self.eye_height_cm())

    def is_pinned(self) -> bool:
        return self.suppression >= SUPPRESSION_DUCK_THRESHOLD


# -----------------------------------------------------------------------------
# Tactical World Loader (Real blockout-coordinates.json + weapons JSON)
# -----------------------------------------------------------------------------
class TacticalWorld:
    def __init__(self, blockout_path: Path) -> None:
        raw = json.loads(blockout_path.read_text(encoding="utf-8"))
        self.map_name: str = raw["map_name"]
        self.cover_nodes: List[CoverNode] = []
        self.cover_by_id: Dict[str, CoverNode] = {}
        self.occluders: List[OccluderBox] = []
        self.lighting_zones: List[LightingZone] = []
        self.doorways: List[DoorwayPortal] = []
        self.spawns: Dict[str, Vec3] = {}

        for c in raw["cover_nodes"]:
            node = CoverNode(
                id=c["id"],
                pos=Vec3(*c["pos"]),
                facing_deg=float(c["facing_deg"]),
                height_type=c["height_type"],
                can_lean_left=bool(c["can_lean_left"]),
                can_lean_right=bool(c["can_lean_right"]),
                act=int(c["act"]),
                zone_id=c["zone_id"],
            )
            self.cover_nodes.append(node)
            self.cover_by_id[node.id] = node

        non_vision_roles = {"trench_floor", "firing_step", "trench_berm_base", "prop_crate_80cm"}
        for p in raw["primitives"]:
            px, py, pz = p["pos"]
            sx, sy, sz = p["size"]
            bmin = Vec3(px - 0.5 * sx, py - 0.5 * sy, pz - 0.5 * sz)
            bmax = Vec3(px + 0.5 * sx, py + 0.5 * sy, pz + 0.5 * sz)
            self.occluders.append(
                OccluderBox(
                    id=p["id"],
                    bmin=bmin,
                    bmax=bmax,
                    role=p["role"],
                    material_tag=p["material_tag"],
                    act=int(p["act"]),
                    blocks_vision=(p["role"] not in non_vision_roles),
                )
            )

        for lz in raw["lighting_zones"]:
            self.lighting_zones.append(
                LightingZone(
                    id=lz["id"],
                    bmin=Vec3(*lz["bounds_min"]),
                    bmax=Vec3(*lz["bounds_max"]),
                    target_ev100=float(lz["target_ev100"]),
                    is_dark_interior=(lz["type"] == "dark_interior"),
                    act=int(lz["act"]),
                )
            )

        for sp in raw["spawn_and_objectives"]:
            self.spawns[sp["id"]] = Vec3(*sp["pos"])

        self._auto_detect_doorways()

    def _auto_detect_doorways(self) -> None:
        def is_high_wall(box: OccluderBox) -> bool:
            return box.role.startswith("high_cover_") and (box.bmax.z - box.bmin.z) >= 200.0

        door_idx = 1
        n = len(self.occluders)
        for i in range(n):
            a = self.occluders[i]
            if not is_high_wall(a):
                continue
            asx = a.bmax.x - a.bmin.x
            asy = a.bmax.y - a.bmin.y
            acx = 0.5 * (a.bmin.x + a.bmax.x)
            acy = 0.5 * (a.bmin.y + a.bmax.y)

            for j in range(i + 1, n):
                b = self.occluders[j]
                if not is_high_wall(b) or a.act != b.act:
                    continue
                overlap_z = min(a.bmax.z, b.bmax.z) - max(a.bmin.z, b.bmin.z)
                if overlap_z < 180.0:
                    continue

                bsx = b.bmax.x - b.bmin.x
                bsy = b.bmax.y - b.bmin.y
                bcx = 0.5 * (b.bmin.x + b.bmax.x)
                bcy = 0.5 * (b.bmin.y + b.bmax.y)

                cand: Optional[DoorwayPortal] = None
                if asx <= 80.0 and bsx <= 80.0 and abs(acx - bcx) <= 5.0:
                    gap_y = (b.bmin.y - a.bmax.y) if a.bmax.y < b.bmin.y else (a.bmin.y - b.bmax.y) if b.bmax.y < a.bmin.y else -1.0
                    if DOORWAY_MIN_WIDTH_CM <= gap_y <= DOORWAY_MAX_WIDTH_CM:
                        mid_y = 0.5 * (a.bmax.y + b.bmin.y) if a.bmax.y < b.bmin.y else 0.5 * (b.bmax.y + a.bmin.y)
                        cand = DoorwayPortal(
                            id=f"DOOR_{door_idx}",
                            center=Vec3(0.5 * (acx + bcx), mid_y, min(a.bmin.z, b.bmin.z)),
                            normal_2d=Vec3(1.0, 0.0, 0.0),
                            width_cm=gap_y,
                            act=a.act,
                        )
                elif asy <= 80.0 and bsy <= 80.0 and abs(acy - bcy) <= 5.0:
                    gap_x = (b.bmin.x - a.bmax.x) if a.bmax.x < b.bmin.x else (a.bmin.x - b.bmax.x) if b.bmax.x < a.bmin.x else -1.0
                    if DOORWAY_MIN_WIDTH_CM <= gap_x <= DOORWAY_MAX_WIDTH_CM:
                        mid_x = 0.5 * (a.bmax.x + b.bmin.x) if a.bmax.x < b.bmin.x else 0.5 * (b.bmax.x + a.bmin.x)
                        cand = DoorwayPortal(
                            id=f"DOOR_{door_idx}",
                            center=Vec3(mid_x, 0.5 * (acy + bcy), min(a.bmin.z, b.bmin.z)),
                            normal_2d=Vec3(0.0, 1.0, 0.0),
                            width_cm=gap_x,
                            act=a.act,
                        )

                if cand is not None:
                    if not any(Vec3.dist_2d(d.center, cand.center) < 50.0 for d in self.doorways):
                        self.doorways.append(cand)
                        door_idx += 1

    @staticmethod
    def segment_intersects_aabb(start: Vec3, end: Vec3, bmin: Vec3, bmax: Vec3) -> bool:
        d = end - start
        tmin, tmax = 0.0, 1.0
        for orig, dc, lo, hi in (
            (start.x, d.x, bmin.x, bmax.x),
            (start.y, d.y, bmin.y, bmax.y),
            (start.z, d.z, bmin.z, bmax.z),
        ):
            if abs(dc) < 1e-6:
                if orig < lo or orig > hi:
                    return False
            else:
                inv = 1.0 / dc
                t1 = (lo - orig) * inv
                t2 = (hi - orig) * inv
                if t1 > t2:
                    t1, t2 = t2, t1
                tmin = max(tmin, t1)
                tmax = min(tmax, t2)
                if tmin > tmax:
                    return False
        return tmax >= 0.01 and tmin <= 0.99

    def has_visual_los(self, start: Vec3, end: Vec3) -> bool:
        for box in self.occluders:
            if not box.blocks_vision:
                continue
            if self.segment_intersects_aabb(start, end, box.bmin, box.bmax):
                return False
        return True

    def get_lighting_at(self, pos: Vec3) -> Tuple[float, bool]:
        best_ev = 0.0
        dark_interior = False
        found = False
        for lz in self.lighting_zones:
            if (lz.bmin.x <= pos.x <= lz.bmax.x and
                lz.bmin.y <= pos.y <= lz.bmax.y and
                lz.bmin.z <= pos.z <= lz.bmax.z):
                if not found or lz.is_dark_interior:
                    best_ev = lz.target_ev100
                    dark_interior = lz.is_dark_interior
                    found = True
                    if lz.is_dark_interior:
                        break
        return best_ev, dark_interior


def load_weapon_profiles(weapons_path: Path) -> Tuple[Dict[str, WeaponProfile], float, float]:
    raw = json.loads(weapons_path.read_text(encoding="utf-8"))
    profiles: Dict[str, WeaponProfile] = {}
    of37_scatter = 600.0
    of37_lethal = 380.0

    for w in raw["weapons"]:
        wid = w["WeaponId"]
        cat = w["WeaponCategory"]
        if cat == "BoltActionRifle":
            opt_min, opt_max, max_r = 1400.0, 3500.0, 4500.0
        elif cat == "SubmachineGun":
            opt_min, opt_max, max_r = 400.0, 1900.0, 2900.0
        else:
            opt_min, opt_max, max_r = 600.0, 2200.0, 2500.0
            exp = w["ExplosiveProfile"]
            of37_scatter = float(exp["AIScatterDetectRadiusCm"])
            of37_lethal = float(exp["LethalBlastRadiusCm"])

        profiles[wid] = WeaponProfile(
            weapon_id=wid,
            opt_min_cm=opt_min,
            opt_max_cm=opt_max,
            max_range_cm=max_r,
            hearing_radius_cm=float(w["Acoustics"]["AIHearingRadiusM"]) * 100.0,
            muzzle_flash_mult=float(w["Acoustics"]["MuzzleFlashDetectMultiplier"]),
            near_miss_suppression=float(w["Suppression"]["NearMissImpulseAI"]),
            whiz_radius_cm=float(w["Suppression"]["WhizRadiusAICm"]),
            reload_sec=float(w["ReloadEmptySec"]),
            min_shot_interval_sec=float(w["MinTimeBetweenShotsSec"]),
            mag_capacity=int(w["MagCapacity"]),
        )
    return profiles, of37_scatter, of37_lethal


# -----------------------------------------------------------------------------
# Squad Blackboard (Exclusive Cover Reservations & Anti-Oscillation Cooldowns)
# -----------------------------------------------------------------------------
class SquadBlackboard:
    def __init__(self) -> None:
        self.cover_to_agent: Dict[str, str] = {}
        self.agent_to_cover: Dict[str, str] = {}
        self.agent_last_switch_sec: Dict[str, float] = {}
        self.agent_recent_taboo: Dict[str, Tuple[str, float]] = {}
        self.speaker_last_callout_sec: Dict[str, float] = {}
        self.active_grenades: List[ActiveGrenade] = []

    def is_reserved_by_other(self, cover_id: str, agent_id: str) -> bool:
        owner = self.cover_to_agent.get(cover_id)
        return owner is not None and owner != agent_id

    def can_switch_cover(self, agent_id: str, now_sec: float, emergency: bool = False) -> bool:
        if emergency or agent_id not in self.agent_to_cover:
            return True
        last_t = self.agent_last_switch_sec.get(agent_id, -1e9)
        return (now_sec - last_t) >= COVER_SWITCH_COOLDOWN_SEC - 1e-9

    def is_cover_in_recent_taboo(self, agent_id: str, cover_id: str, now_sec: float) -> bool:
        rec = self.agent_recent_taboo.get(agent_id)
        if rec is None:
            return False
        prev_cov, vacated_sec = rec
        return prev_cov == cover_id and (now_sec - vacated_sec) < PREVIOUS_COVER_TABOO_SEC

    def try_reserve_cover(self, agent_id: str, cover_id: str, now_sec: float, emergency: bool = False) -> bool:
        if not cover_id or self.is_reserved_by_other(cover_id, agent_id):
            return False
        curr = self.agent_to_cover.get(agent_id)
        if curr == cover_id:
            return True
        if curr is not None:
            if not self.can_switch_cover(agent_id, now_sec, emergency):
                return False
            self.agent_recent_taboo[agent_id] = (curr, now_sec)
            self.cover_to_agent.pop(curr, None)
        self.cover_to_agent[cover_id] = agent_id
        self.agent_to_cover[agent_id] = cover_id
        self.agent_last_switch_sec[agent_id] = now_sec
        return True

    def release_cover(self, agent_id: str) -> None:
        curr = self.agent_to_cover.pop(agent_id, None)
        if curr is not None:
            self.cover_to_agent.pop(curr, None)

    def count_duplicates(self, squad: List[Agent]) -> int:
        seen: Dict[str, int] = {}
        for a in squad:
            if a.alive and a.reserved_cover_id:
                seen[a.reserved_cover_id] = seen.get(a.reserved_cover_id, 0) + 1
        dups = sum(c - 1 for c in seen.values() if c > 1)
        # Also verify blackboard map consistency
        bb_seen: Dict[str, int] = {}
        for cov in self.agent_to_cover.values():
            bb_seen[cov] = bb_seen.get(cov, 0) + 1
        dups += sum(c - 1 for c in bb_seen.values() if c > 1)
        return dups

    def try_emit_callout(self, ev: CalloutEvent, min_cooldown: float, out_log: List[CalloutEvent]) -> bool:
        if not ev.is_critical:
            last = self.speaker_last_callout_sec.get(ev.speaker_id, -1e9)
            if (ev.timestamp_sec - last) < min_cooldown:
                return False
        self.speaker_last_callout_sec[ev.speaker_id] = ev.timestamp_sec
        out_log.append(ev)
        return True


# -----------------------------------------------------------------------------
# Friendly Safety Avoidance (Player ±18 deg / 400 cm Barrel & 110-140 cm Doors)
# -----------------------------------------------------------------------------
def is_in_player_muzzle_cone(point: Vec3, player: PlayerState) -> bool:
    rel = point - player.pos
    dist2d = rel.length_2d()
    if dist2d < 1.0 or dist2d > PLAYER_CONE_RANGE_CM:
        return False
    if abs(rel.z) > 220.0:
        return False
    return angle_between_2d_deg(player.aim_fwd_2d, rel) <= PLAYER_CONE_HALF_DEG


def compute_barrel_escape_dir(agent_pos: Vec3, player: PlayerState) -> Vec3:
    fwd = player.aim_fwd_2d.norm_2d()
    right = Vec3(-fwd.y, fwd.x, 0.0)
    side = 1.0 if Vec3.dot_2d(agent_pos - player.pos, right) >= 0.0 else -1.0
    return (right * (side * 0.94) - fwd * 0.34).norm_2d()


def is_near_doorway_hold(point: Vec3, world: TacticalWorld) -> bool:
    for d in world.doorways:
        if abs(point.z - d.center.z) <= 180.0 and Vec3.dist_2d(point, d.center) <= DOORWAY_HOLD_EXCLUSION_CM:
            return True
    return False


def find_blocking_doorway(point: Vec3, world: TacticalWorld) -> Optional[DoorwayPortal]:
    for d in world.doorways:
        if abs(point.z - d.center.z) > 180.0:
            continue
        rel = point - d.center
        n = d.normal_2d.norm_2d()
        t = Vec3(-n.y, n.x, 0.0)
        depth = abs(Vec3.dot_2d(rel, n))
        lat = abs(Vec3.dot_2d(rel, t))
        if depth <= DOORWAY_JAM_HALF_DEPTH_CM and lat <= (0.5 * d.width_cm + 15.0):
            return d
    return None


def compute_doorway_yield_pos(agent_pos: Vec3, door: DoorwayPortal, player: PlayerState, side_sign: float) -> Vec3:
    n = door.normal_2d.norm_2d()
    t = Vec3(-n.y, n.x, 0.0)
    normal_side = 1.0 if Vec3.dot_2d(agent_pos - door.center, n) >= 0.0 else -1.0
    cand_a = door.center + n * (normal_side * 165.0) + t * (side_sign * 135.0)
    cand_a.z = agent_pos.z
    if not is_in_player_muzzle_cone(cand_a, player):
        return cand_a
    cand_b = door.center + n * (normal_side * 165.0) - t * (side_sign * 135.0)
    cand_b.z = agent_pos.z
    return cand_b


# -----------------------------------------------------------------------------
# Humanized Perception (Zero Aimbot)
# -----------------------------------------------------------------------------
def compute_detection_multiplier(ev100: float, is_dark: bool, stance: str, firing_flash: bool, flash_mult: float) -> float:
    if firing_flash:
        return clamp(1.0 / max(flash_mult, 1.0), 0.15, 0.55)
    stance_mult = {"Standing": 1.0, "Crouching": CROUCH_DETECT_MULT, "Prone": 1.75}[stance]
    if is_dark or ev100 <= -1.5:
        light_mult = DARK_INTERIOR_DETECT_MULT
    elif ev100 >= 2.5:
        light_mult = BRIGHT_FLARE_DETECT_MULT
    else:
        light_mult = 1.0
    if stance == "Prone" and (is_dark or ev100 <= -1.0):
        return max(stance_mult * light_mult, PRONE_DARK_DETECT_MULT)
    return clamp(stance_mult * light_mult, 0.70, 2.85)


def update_visual_perception(
    agent: Agent,
    player: PlayerState,
    player_weapon: WeaponProfile,
    world: TacticalWorld,
    dt_sec: float,
    now_sec: float,
) -> None:
    obs_eye = agent.eye_pos()
    tgt_eye_z = {"Standing": 160.0, "Crouching": 105.0, "Prone": 32.0}[player.stance]
    tgt_vis = Vec3(player.pos.x, player.pos.y, player.pos.z + tgt_eye_z)
    to_tgt = tgt_vis - obs_eye
    dist = to_tgt.length()

    cone = "Outside"
    if dist <= MAX_VISUAL_RANGE_CM:
        ang = angle_between_2d_deg(Vec3.from_yaw_deg(agent.facing_deg), to_tgt)
        if ang <= FOCUS_CONE_HALF_DEG:
            cone = "Focus55"
        elif ang <= PERIPHERAL_CONE_HALF_DEG:
            cone = "Peripheral120"

    has_los = (cone != "Outside") and world.has_visual_los(obs_eye, tgt_vis)
    if not has_los:
        # STRICT ANTI-WALLHACK: Never touch LastKnownPos when occluded!
        agent.memory.has_direct_los = False
        agent.memory.awareness = max(0.0, agent.memory.awareness - 0.22 * dt_sec)
        if agent.memory.has_valid_lkp and (now_sec - agent.memory.last_seen_sec) > MEMORY_EXPIRATION_SEC:
            agent.memory.target_locked = False
            agent.memory.has_valid_lkp = False
            agent.memory.acquisition_shots_fired = 0
        return

    dist_ratio = clamp(dist / MAX_VISUAL_RANGE_CM, 0.0, 1.0)
    if cone == "Focus55":
        base_react = FOCUS_REACTION_MIN_SEC + dist_ratio * (FOCUS_REACTION_MAX_SEC - FOCUS_REACTION_MIN_SEC)
    else:
        base_react = PERIPHERAL_REACTION_MIN_SEC + dist_ratio * (PERIPHERAL_REACTION_MAX_SEC - PERIPHERAL_REACTION_MIN_SEC)

    ev100, is_dark = world.get_lighting_at(player.pos)
    mult = compute_detection_multiplier(ev100, is_dark, player.stance, player.is_firing, player_weapon.muzzle_flash_mult)
    eff_react = max(0.05, base_react * mult)

    if player.is_firing:
        agent.memory.awareness = 1.0
    else:
        agent.memory.awareness = clamp(agent.memory.awareness + dt_sec / eff_react, 0.0, 1.0)

    agent.memory.has_direct_los = True
    if agent.memory.awareness >= 1.0:
        if not agent.memory.target_locked:
            agent.memory.target_locked = True
            agent.memory.first_lock_sec = now_sec
            agent.memory.acquisition_shots_fired = 0
        agent.memory.last_known_pos = Vec3(player.pos.x, player.pos.y, player.pos.z)
        agent.memory.last_known_vel = Vec3(player.vel.x, player.vel.y, player.vel.z)
        agent.memory.last_seen_sec = now_sec
        agent.memory.has_valid_lkp = True
        agent.memory.is_audio_only_lkp = False


def process_weapon_fired_audio(
    agent: Agent,
    weapon: WeaponProfile,
    muzzle_pos: Vec3,
    world: TacticalWorld,
    now_sec: float,
) -> None:
    if Vec3.dist(agent.pos, muzzle_pos) > weapon.hearing_radius_cm:
        return
    vis_flash = world.has_visual_los(agent.eye_pos(), muzzle_pos)
    if vis_flash:
        if not agent.memory.target_locked:
            agent.memory.first_lock_sec = now_sec
            agent.memory.acquisition_shots_fired = 0
        agent.memory.target_locked = True
        agent.memory.has_direct_los = True
        agent.memory.awareness = 1.0
        agent.memory.last_known_pos = Vec3(muzzle_pos.x, muzzle_pos.y, muzzle_pos.z)
        agent.memory.last_seen_sec = now_sec
        agent.memory.has_valid_lkp = True
        agent.memory.is_audio_only_lkp = False
    else:
        agent.memory.has_direct_los = False
        agent.memory.last_known_pos = Vec3(muzzle_pos.x, muzzle_pos.y, muzzle_pos.z)
        agent.memory.last_known_vel = Vec3(0.0, 0.0, 0.0)
        agent.memory.last_seen_sec = now_sec
        agent.memory.has_valid_lkp = True
        agent.memory.is_audio_only_lkp = True
        agent.memory.awareness = max(agent.memory.awareness, 0.65)
    agent.facing_deg = yaw_from_dir_2d(muzzle_pos - agent.pos)


def compute_aim_spread_deg(agent: Agent, now_sec: float) -> float:
    if agent.is_pinned():
        return PINNED_BLIND_SPREAD_DEG
    if not agent.memory.has_direct_los:
        return LKP_SUPPRESS_SPREAD_DEG
    time_since_lock = now_sec - agent.memory.first_lock_sec
    if agent.memory.acquisition_shots_fired < INITIAL_WARNING_SHOTS or time_since_lock < INITIAL_WARNING_WINDOW_SEC:
        return INITIAL_ACQ_SPREAD_DEG
    alpha = clamp((agent.memory.acquisition_shots_fired - INITIAL_WARNING_SHOTS + 1) / 3.0, 0.0, 1.0)
    return INITIAL_ACQ_SPREAD_DEG + alpha * (SUSTAINED_SPREAD_DEG - INITIAL_ACQ_SPREAD_DEG)


# -----------------------------------------------------------------------------
# EQS Cover Scorer (Exact Formula)
# -----------------------------------------------------------------------------
def score_cover_node(
    agent: Agent,
    node: CoverNode,
    threat_pos: Vec3,
    squad_anchor: Vec3,
    world: TacticalWorld,
    bb: SquadBlackboard,
    player_for_allies: Optional[PlayerState],
) -> Tuple[float, float, bool]:
    if bb.is_reserved_by_other(node.id, agent.agent_id):
        return PENALTY_RESERVED, 0.0, False

    hard_pen = 0.0
    for g in bb.active_grenades:
        if not g.detonated and Vec3.dist(node.pos, g.origin) <= g.scatter_radius_cm:
            hard_pen += PENALTY_AVOID_GRENADE

    if agent.faction == "VI" and player_for_allies is not None:
        if is_in_player_muzzle_cone(node.pos, player_for_allies):
            hard_pen += PENALTY_AVOID_BARREL
        if is_near_doorway_hold(node.pos, world):
            hard_pen += PENALTY_AVOID_DOORWAY

    cover_fwd = Vec3.from_yaw_deg(node.facing_deg)
    to_threat = (threat_pos - node.pos).norm_2d()
    align = Vec3.dot_2d(cover_fwd, to_threat)
    occluded = not world.has_visual_los(
        Vec3(threat_pos.x, threat_pos.y, threat_pos.z + 160.0),
        Vec3(node.pos.x, node.pos.y, node.pos.z + 100.0),
    )

    if align >= 0.35:
        blocks_los = 1.0 if occluded else 0.85
    elif occluded:
        blocks_los = 0.65
    else:
        blocks_los = 0.0

    tdist = Vec3.dist_2d(node.pos, threat_pos)
    if agent.weapon.opt_min_cm <= tdist <= agent.weapon.opt_max_cm:
        opt_range = 1.0
    elif tdist < agent.weapon.opt_min_cm:
        opt_range = clamp(tdist / max(agent.weapon.opt_min_cm, 1.0), 0.1, 1.0)
    else:
        span = max(agent.weapon.max_range_cm - agent.weapon.opt_max_cm, 600.0)
        opt_range = clamp(1.0 - (tdist - agent.weapon.opt_max_cm) / span, 0.0, 1.0)

    flank_deg = angle_between_2d_deg(threat_pos - squad_anchor, threat_pos - node.pos)
    if agent.role == "Flanker":
        if flank_deg >= FLANKER_MIN_ANGLE_DEG:
            flank_gain = clamp(1.0 - abs(flank_deg - 85.0) / 95.0, 0.45, 1.0)
        else:
            flank_gain = 0.30 * (flank_deg / FLANKER_MIN_ANGLE_DEG)
    else:
        flank_gain = clamp(1.0 - abs(flank_deg - 22.0) / 90.0, 0.15, 0.85)

    dist_pen = clamp(Vec3.dist_2d(agent.pos, node.pos) / DIST_PENALTY_NORM_CM, 0.0, 1.0)
    if align < 0.10 and not occluded:
        exposed = 1.0
    elif align < 0.35 and not occluded:
        exposed = 0.55
    else:
        exposed = 0.0

    total = (
        W_BLOCKS_LOS * blocks_los
        + W_OPT_RANGE * opt_range
        + W_FLANK_GAIN * flank_gain
        - W_DIST_PENALTY * dist_pen
        - W_EXPOSED_FLANK * exposed
        + hard_pen
    )
    return total, flank_deg, (hard_pen > -500.0)


def select_best_cover(
    agent: Agent,
    threat_pos: Vec3,
    squad_anchor: Vec3,
    allowed_cover_ids: Set[str],
    world: TacticalWorld,
    bb: SquadBlackboard,
    player_for_allies: Optional[PlayerState],
    now_sec: float,
) -> Tuple[Optional[str], float, bool]:
    curr_node = world.cover_by_id.get(agent.reserved_cover_id) if agent.reserved_cover_id else None
    curr_score: Optional[float] = None
    curr_valid = False
    curr_flank = 0.0
    if curr_node is not None and curr_node.id in allowed_cover_ids:
        curr_score, curr_flank, curr_valid = score_cover_node(
            agent, curr_node, threat_pos, squad_anchor, world, bb, player_for_allies
        )

    curr_unsafe = (curr_node is None) or (not curr_valid) or (curr_node.id not in allowed_cover_ids)
    if not curr_unsafe and not bb.can_switch_cover(agent.agent_id, now_sec, emergency=False):
        return curr_node.id, curr_flank, False

    best_id: Optional[str] = None
    best_score = -1e9
    best_flank = 0.0

    for node in world.cover_nodes:
        if node.id not in allowed_cover_ids:
            continue
        sc, flk, valid = score_cover_node(agent, node, threat_pos, squad_anchor, world, bb, player_for_allies)
        if not valid:
            continue
        if node.id != agent.reserved_cover_id and bb.is_cover_in_recent_taboo(agent.agent_id, node.id, now_sec):
            sc += PENALTY_RECENT_COVER_TABOO
        if sc > best_score:
            best_score = sc
            best_id = node.id
            best_flank = flk

    if best_id is None:
        return (curr_node.id if curr_node and curr_valid else None), curr_flank, False

    if (not curr_unsafe) and (curr_score is not None) and best_id != curr_node.id:
        if best_score < (curr_score + MIN_SCORE_GAIN_SWITCH):
            return curr_node.id, curr_flank, False

    return best_id, best_flank, curr_unsafe


# -----------------------------------------------------------------------------
# Movement & Squad Coordinator Helpers
# -----------------------------------------------------------------------------
def move_toward(agent: Agent, target: Vec3, speed: float, dt_sec: float) -> None:
    delta = target - agent.pos
    dist = delta.length()
    if dist <= 1.0 or dt_sec <= 0.0:
        agent.vel = Vec3(0.0, 0.0, 0.0)
        return
    step = min(dist, speed * dt_sec)
    direction = delta * (1.0 / dist)
    agent.pos = agent.pos + direction * step
    agent.vel = direction * (step / dt_sec)


def assign_fire_and_maneuver_roles(enemies: List[Agent], threat_lkp: Vec3) -> None:
    active = [a for a in enemies if a.alive and a.state != "EvadingGrenade"]
    if not active:
        return

    def suppressor_score(a: Agent) -> float:
        s = {"FR-03": 3.0, "FR-01": 2.2, "FR-04": 1.0, "FR-02": 0.5}.get(a.archetype, 1.0)
        if a.is_pinned():
            s -= 2.0
        elif a.role == "Suppressor":
            s += 0.45
        s -= clamp(Vec3.dist_2d(a.pos, threat_lkp) / 6000.0, 0.0, 0.8)
        return s

    active.sort(key=suppressor_score, reverse=True)
    num_suppressors = 1 if len(active) <= 1 else len(active) // 2
    for idx, a in enumerate(active):
        a.role = "Suppressor" if idx < num_suppressors else "Flanker"


def update_grenade_evasion(
    agent: Agent,
    world: TacticalWorld,
    bb: SquadBlackboard,
    now_sec: float,
    allowed_covers: Set[str],
    out_callouts: List[CalloutEvent],
) -> bool:
    nearest: Optional[ActiveGrenade] = None
    nearest_dist = 1e9
    for g in bb.active_grenades:
        if g.detonated:
            continue
        d = Vec3.dist(agent.pos, g.origin)
        if d <= g.scatter_radius_cm and d < nearest_dist:
            nearest_dist = d
            nearest = g

    if nearest is None:
        if agent.grenade_evading:
            agent.grenade_evading = False
            agent.active_grenade_id = 0
            agent.grenade_telegraph_emitted = False
            agent.grenade_escape_pos = None
            if agent.state == "EvadingGrenade":
                agent.state = "IdleHold"
        return False

    if agent.active_grenade_id != nearest.grenade_id:
        agent.active_grenade_id = nearest.grenade_id
        agent.grenade_first_perceived_sec = now_sec
        agent.grenade_telegraph_emitted = False
        agent.grenade_evading = False
        if agent.faction == "FR":
            nearest.affected_enemies.add(agent.agent_id)

    elapsed = now_sec - agent.grenade_first_perceived_sec
    if elapsed < GRENADE_REACTION_DELAY_SEC - 1e-9:
        return False

    if not agent.grenade_telegraph_emitted:
        if agent.faction == "FR":
            ev = CalloutEvent(
                speaker_id=agent.agent_id,
                faction="FR",
                telegraph_id="LOC_FR_TAC_GRENADE",
                audio_loc_id="LOC_FR_TAC_01",
                line_text="Grenade!",
                world_pos=agent.pos,
                timestamp_sec=now_sec,
                is_critical=True,
            )
            nearest.telegraph_enemies.add(agent.agent_id)
            nearest.evaded_enemies.add(agent.agent_id)
            nearest.reaction_delays_sec[agent.agent_id] = elapsed
        else:
            ev = CalloutEvent(
                speaker_id=agent.agent_id,
                faction="VI",
                telegraph_id="LOC_VI_TAC_GRENADE",
                audio_loc_id="LOC_VI_TAC_01",
                line_text="Luu dan! Nam xuong!",
                world_pos=agent.pos,
                timestamp_sec=now_sec,
                is_critical=True,
            )
        bb.try_emit_callout(ev, 0.0, out_callouts)
        agent.grenade_telegraph_emitted = True

        bb.release_cover(agent.agent_id)
        agent.reserved_cover_id = ""

        # Choose safe unreserved cover outside 680 cm or sprint directly away from blast
        safe_cov: Optional[CoverNode] = None
        best_dist = 1e9
        for node in world.cover_nodes:
            if node.id not in allowed_covers:
                continue
            if bb.is_reserved_by_other(node.id, agent.agent_id):
                continue
            if Vec3.dist(node.pos, nearest.origin) >= GRENADE_SAFE_ESCAPE_CM:
                da = Vec3.dist(node.pos, agent.pos)
                if da <= 1600.0 and da < best_dist:
                    best_dist = da
                    safe_cov = node

        if safe_cov is not None and bb.try_reserve_cover(agent.agent_id, safe_cov.id, now_sec, emergency=True):
            agent.reserved_cover_id = safe_cov.id
            agent.grenade_escape_pos = safe_cov.pos
        else:
            away = (agent.pos - nearest.origin).norm_2d()
            esc = nearest.origin + away * GRENADE_SAFE_ESCAPE_CM
            esc.z = agent.pos.z
            agent.grenade_escape_pos = esc

    agent.grenade_evading = True
    agent.role = "EvadingGrenade"
    agent.state = "EvadingGrenade"
    agent.move_goal = agent.grenade_escape_pos
    agent.stance = "Prone" if (nearest.fuse_remaining_sec <= 0.45 and nearest_dist <= nearest.lethal_radius_cm) else "Standing"
    return True


# -----------------------------------------------------------------------------
# Main 1,000-Tick Headless Multi-Act Simulation
# -----------------------------------------------------------------------------
def run_simulation() -> int:
    world = TacticalWorld(BLOCKOUT_JSON)
    weapons, of37_scatter_cm, of37_lethal_cm = load_weapon_profiles(WEAPONS_JSON)
    callouts_manifest = json.loads(CALLOUTS_JSON.read_text(encoding="utf-8"))
    valid_audio_loc_ids = {entry["loc_id"] for entry in callouts_manifest["entries"]}

    assert len(world.cover_nodes) == 36, f"Expected 36 cover nodes, got {len(world.cover_nodes)}"
    assert len(world.doorways) >= 7, f"Expected >= 7 auto-detected doorways, got {len(world.doorways)}"

    # Partition real cover nodes by tactical combat zone for clean Act progression
    act2_covers = {f"COV_{i:02d}" for i in range(4, 15)}
    act3_covers = {f"COV_{i:02d}" for i in range(15, 25)}
    act4_bunker_covers = {f"COV_{i:02d}" for i in range(25, 30)}
    act4_crest_covers = {f"COV_{i:02d}" for i in range(30, 37)}

    # Build French Union 4-man defending squad (FR-01..FR-04)
    enemies: List[Agent] = [
        Agent("FR-01", "FR", "FR-01", weapons["WPN_MAS36"], Vec3(5300, 4300, 500), 180.0, ammo_in_mag=5),
        Agent("FR-02", "FR", "FR-02", weapons["WPN_MAT49"], Vec3(4950, 5350, 500), 180.0, ammo_in_mag=32),
        Agent("FR-03", "FR", "FR-03", weapons["WPN_MAT49"], Vec3(5600, 4290, 500), 180.0, ammo_in_mag=32),
        Agent("FR-04", "FR", "FR-04", weapons["WPN_MAT49"], Vec3(5600, 4150, 500), 180.0, ammo_in_mag=32),
    ]

    # Build Allied Viet Minh 3-man squadmates (To Xung Kich So 3)
    allies: List[Agent] = [
        Agent("SQ_LEADER", "VI", "SQ_LEADER", weapons["WPN_PPSh41"], Vec3(3520, 4900, 300), 0.0, ammo_in_mag=71),
        Agent("SQ_SUPPORT", "VI", "SQ_SUPPORT", weapons["WPN_MosinM44"], Vec3(3480, 4300, 300), 0.0, ammo_in_mag=5),
        Agent("SQ_SAPPER", "VI", "SQ_SAPPER", weapons["WPN_MAT49"], Vec3(3580, 5050, 300), 0.0, ammo_in_mag=32),
    ]

    enemy_bb = SquadBlackboard()
    ally_bb = SquadBlackboard()
    callout_log: List[CalloutEvent] = []
    all_grenades: List[ActiveGrenade] = []

    # Verification counters & telemetry
    duplicate_reservation_ticks = 0
    cooldown_violations = 0
    oscillation_deadlocks = 0
    friendly_cone_violations_over_0_5s = 0
    doorway_jams = 0
    wallhack_precision_shots = 0
    fire_and_maneuver_split_ticks = 0
    flanker_lateral_cover_selections = 0
    suppression_pinned_events = 0
    initial_warning_shots_observed: List[float] = []
    sustained_shots_observed: List[float] = []
    phase_transition_ticks = {0, 250, 500, 750}

    # Isolated perception sanity test: Dark Interior (-2.0 EV) Prone vs Dawn (+5.0 EV) Standing
    dark_ev, dark_flag = world.get_lighting_at(Vec3(10550, 4300, 950))
    dawn_ev, dawn_flag = world.get_lighting_at(Vec3(12450, 4300, 1300))
    dark_prone_mult = compute_detection_multiplier(dark_ev, dark_flag, "Prone", False, 1.0)
    dawn_stand_mult = compute_detection_multiplier(dawn_ev, dawn_flag, "Standing", False, 1.0)
    lighting_detection_ratio = dark_prone_mult / dawn_stand_mult

    # Player initial state
    player = PlayerState(pos=Vec3(3500, 4600, 300), aim_fwd_2d=Vec3(1.0, 0.0, 0.0), vel=Vec3(0.0, 0.0, 0.0))

    # Helper to smoothly stage squads at each Act boundary (simulating continuous assault progression)
    def stage_phase(tick: int) -> Tuple[Set[str], Set[str]]:
        if tick == 0:
            return act2_covers, act2_covers
        if tick == 250:
            # Transition into Act 3 Crater & Banyan Rim
            for bb in (enemy_bb, ally_bb):
                bb.cover_to_agent.clear()
                bb.agent_to_cover.clear()
                bb.agent_last_switch_sec.clear()
                bb.agent_recent_taboo.clear()
            starts_e = [Vec3(8720, 5650, 900), Vec3(8540, 3500, 800), Vec3(9280, 4450, 950), Vec3(8380, 4850, 800)]
            for a, p in zip(enemies, starts_e):
                a.pos = p
                a.reserved_cover_id = ""
                a.move_goal = None
                a.memory = TargetMemory()
            starts_a = [Vec3(7300, 4950, 700), Vec3(7250, 4400, 700), Vec3(7350, 5150, 700)]
            for a, p in zip(allies, starts_a):
                a.pos = p
                a.reserved_cover_id = ""
                a.move_goal = None
        elif tick == 500:
            # Transition into Act 4A Underground Brick Bunker (Ham Ngam, EV -2.0)
            for bb in (enemy_bb, ally_bb):
                bb.cover_to_agent.clear()
                bb.agent_to_cover.clear()
                bb.agent_last_switch_sec.clear()
                bb.agent_recent_taboo.clear()
            starts_e = [Vec3(10630, 4300, 950), Vec3(11080, 4740, 1000), Vec3(9980, 3450, 950), Vec3(10470, 4300, 950)]
            for a, p in zip(enemies, starts_e):
                a.pos = p
                a.reserved_cover_id = ""
                a.move_goal = None
                a.memory = TargetMemory()
            starts_a = [Vec3(9380, 3200, 950), Vec3(9350, 3650, 950), Vec3(9380, 5150, 950)]
            for a, p in zip(allies, starts_a):
                a.pos = p
                a.reserved_cover_id = ""
                a.move_goal = None
        elif tick == 750:
            # Transition into Act 4B Blinding Dawn Crest (EV +5.0)
            for bb in (enemy_bb, ally_bb):
                bb.cover_to_agent.clear()
                bb.agent_to_cover.clear()
                bb.agent_last_switch_sec.clear()
                bb.agent_recent_taboo.clear()
            starts_e = [Vec3(13040, 4150, 1400), Vec3(12740, 3300, 1300), Vec3(13240, 4700, 1400), Vec3(12450, 5475, 1345)]
            for a, p in zip(enemies, starts_e):
                a.pos = p
                a.reserved_cover_id = ""
                a.move_goal = None
                a.memory = TargetMemory()
            starts_a = [Vec3(11680, 4600, 1180), Vec3(11640, 3950, 1180), Vec3(11720, 4800, 1180)]
            for a, p in zip(allies, starts_a):
                a.pos = p
                a.reserved_cover_id = ""
                a.move_goal = None

        if tick < 250:
            return act2_covers, act2_covers
        if tick < 500:
            return act3_covers, act3_covers
        if tick < 750:
            return act4_bunker_covers, act4_bunker_covers
        return act4_crest_covers, act4_crest_covers

    # -------------------------------------------------------------------------
    # Execute 1,000 Tactical Ticks (50.0 simulated combat seconds)
    # -------------------------------------------------------------------------
    grenade_seq = 0
    for tick in range(TOTAL_TICKS):
        now_sec = tick * DT_SEC
        enemy_allowed_covers, ally_allowed_covers = stage_phase(tick)

        # Drive realistic Player trajectory across all 4 combat zones + doorway transits + deliberate barrel sweeps
        prev_player_pos = player.pos
        if tick < 250:
            t = tick / 250.0
            if tick < 150:
                px = 3500.0 + (5200.0 - 3500.0) * (tick / 150.0)
                py = 4600.0 - 500.0 * math.sin(t * math.pi)
                pz = 300.0 + 200.0 * (tick / 150.0)
            else:
                # Breach Pillbox South Doorway (5600, 3825, 500) -> Interior -> West Exit (5975, 4300, 500)
                sub = (tick - 150) / 100.0
                px = 5600.0 + 375.0 * sub
                py = 3760.0 + 540.0 * sub
                pz = 500.0
            player.pos = Vec3(px, py, pz)
            player.active_weapon_id = "WPN_MosinM44"
            player.stance = "Crouching" if (60 <= tick <= 95) else "Standing"
            player.is_firing = (tick in (30, 55, 62, 69, 90, 175, 210))
            aim_yaw = 0.0
            # Deliberate muzzle sweep across SQ_LEADER to test FriendlySafetyAvoidance!
            if tick == 195:
                # Force SQ_LEADER briefly near doorway & player barrel to prove active escape!
                allies[0].pos = player.pos + Vec3(180.0, 10.0, 0.0)
                aim_yaw = 0.0
            elif 195 < tick <= 205:
                aim_yaw = 0.0
        elif tick < 500:
            sub = (tick - 250) / 250.0
            player.pos = Vec3(7300.0 + 1800.0 * sub, 4600.0 + 350.0 * math.sin(sub * 2.0 * math.pi), 700.0 + 250.0 * sub)
            player.active_weapon_id = "WPN_MAT49"
            player.stance = "Standing"
            player.is_firing = (tick % 18 == 0)
            aim_yaw = 10.0 * math.sin(sub * 4.0 * math.pi)
            # Deliberate muzzle sweep directly onto SQ_SUPPORT at tick 415
            if tick == 415:
                to_ally = allies[1].pos - player.pos
                if to_ally.length_2d() > 350.0:
                    allies[1].pos = player.pos + Vec3(220.0, 15.0, 0.0)
                aim_yaw = yaw_from_dir_2d(allies[1].pos - player.pos)
            elif 415 < tick <= 425:
                aim_yaw = yaw_from_dir_2d(Vec3(1.0, 0.05, 0.0))
        elif tick < 750:
            # Act 4A Underground Brick Bunker (4 consecutive 120-130cm doorways!)
            sub = (tick - 500) / 250.0
            if sub < 0.35:
                # Cross East Main Entrance (9570, 3400, 950) -> Part1 South (10250, 3400, 950)
                u = sub / 0.35
                player.pos = Vec3(9420.0 + 930.0 * u, 3400.0, 950.0)
            elif sub < 0.70:
                # Move through Central Hall -> Part2 Archway (10850, 4300, 950)
                u = (sub - 0.35) / 0.35
                player.pos = Vec3(10350.0 + 620.0 * u, 3400.0 + 900.0 * u, 950.0)
            else:
                # Push Command Room -> West Dawn Exit (11430, 4300, 1150)
                u = (sub - 0.70) / 0.30
                player.pos = Vec3(10970.0 + 510.0 * u, 4300.0, 950.0 + 200.0 * u)
            player.active_weapon_id = "WPN_PPSh41"
            player.stance = "Crouching" if (520 <= tick <= 560) else "Standing"
            player.is_firing = (tick % 22 == 0)
            aim_yaw = 0.0
            # Deliberate doorway transit stress: place SQ_SAPPER inside Part2 doorway corridor at tick 665
            if tick == 665:
                allies[2].pos = Vec3(10850.0, 4300.0, 950.0)
        else:
            # Act 4B Blinding Dawn Crest (EV +5.0)
            sub = (tick - 750) / 250.0
            player.pos = Vec3(11600.0 + 1450.0 * sub, 4300.0 + 260.0 * math.sin(sub * 2.0 * math.pi), 1180.0 + 220.0 * sub)
            player.active_weapon_id = "WPN_PPSh41"
            player.stance = "Standing"
            player.is_firing = (tick % 16 == 0)
            aim_yaw = 0.0
            # Deliberate barrel sweep onto SQ_LEADER at tick 915
            if tick == 915:
                allies[0].pos = player.pos + Vec3(240.0, -12.0, 0.0)
                aim_yaw = 0.0

        player.vel = (player.pos - prev_player_pos) * (1.0 / DT_SEC)
        player.aim_fwd_2d = Vec3.from_yaw_deg(aim_yaw)
        player_wpn = weapons[player.active_weapon_id]

        # Apply near-miss bullet suppression bursts to French defenders (testing Suppression >= 60 duck/callout)
        if tick in (55, 62, 69, 310, 315, 320, 790, 795, 800):
            target_enemy = enemies[2]  # FR-03 Bunker Suppressor
            was_pinned = target_enemy.is_pinned()
            target_enemy.suppression = clamp(target_enemy.suppression + player_wpn.near_miss_suppression, 0.0, 100.0)
            if target_enemy.is_pinned():
                target_enemy.stance = "Crouching"
                if target_enemy.state != "EvadingGrenade":
                    target_enemy.state = "PinnedDucking"
                if not was_pinned:
                    suppression_pinned_events += 1
                    enemy_bb.try_emit_callout(
                        CalloutEvent(
                            speaker_id=target_enemy.agent_id,
                            faction="FR",
                            telegraph_id="LOC_FR_TAC_11",
                            audio_loc_id="LOC_FR_TAC_11",
                            line_text="Baissez la tete! Trop de feu!",
                            world_pos=target_enemy.pos,
                            timestamp_sec=now_sec,
                            is_critical=False,
                        ),
                        STANDARD_CALLOUT_COOLDOWN_SEC,
                        callout_log,
                    )

        # Throw 4 OF-37 / Thu Phao Grenades (1 per combat act!) right near French defenders
        if tick in (120, 350, 620, 860):
            grenade_seq += 1
            anchor_enemy = enemies[(grenade_seq - 1) % len(enemies)]
            g_pos = anchor_enemy.pos + Vec3(-90.0, 60.0, 0.0)
            grenade = ActiveGrenade(
                grenade_id=grenade_seq,
                origin=g_pos,
                thrower_faction="VI",
                landed_time_sec=now_sec,
                fuse_remaining_sec=3.5,
                lethal_radius_cm=of37_lethal_cm,
                scatter_radius_cm=of37_scatter_cm,
            )
            enemy_bb.active_grenades.append(grenade)
            all_grenades.append(grenade)

        # Tick grenades
        for g in enemy_bb.active_grenades:
            if not g.detonated:
                g.fuse_remaining_sec -= DT_SEC
                if g.fuse_remaining_sec <= 0.0:
                    g.detonated = True

        # ---------------------------------------------------------------------
        # Tick Enemy French Union Squad (FR-01..FR-04)
        # ---------------------------------------------------------------------
        alive_enemies = [e for e in enemies if e.alive]
        squad_anchor = Vec3(
            sum(e.pos.x for e in alive_enemies) / len(alive_enemies),
            sum(e.pos.y for e in alive_enemies) / len(alive_enemies),
            sum(e.pos.z for e in alive_enemies) / len(alive_enemies),
        )
        shared_lkp = player.pos
        best_lkp_t = -1e9
        for e in alive_enemies:
            if e.memory.has_valid_lkp and e.memory.last_seen_sec > best_lkp_t:
                best_lkp_t = e.memory.last_seen_sec
                shared_lkp = e.memory.get_bounded_suppress_target(now_sec)

        assign_fire_and_maneuver_roles(enemies, shared_lkp)
        roles_now = [e.role for e in alive_enemies]
        if "Suppressor" in roles_now and "Flanker" in roles_now:
            fire_and_maneuver_split_ticks += 1

        has_active_suppression = any(
            e.role == "Suppressor" and not e.is_pinned() and e.state != "EvadingGrenade"
            for e in alive_enemies
        )

        for e in alive_enemies:
            e.fired_this_tick = False
            e.suppression = max(0.0, e.suppression - SUPPRESSION_DECAY_PER_SEC * DT_SEC)
            if e.state == "PinnedDucking" and e.suppression <= SUPPRESSION_RECOVER_THRESHOLD:
                e.state = "InCoverPeeking"

            update_visual_perception(e, player, player_wpn, world, DT_SEC, now_sec)
            if player.is_firing:
                process_weapon_fired_audio(e, player_wpn, player.pos, world, now_sec)

            # Grenade Evasion (0.35s reaction delay + "LOC_FR_TAC_GRENADE")
            if update_grenade_evasion(e, world, enemy_bb, now_sec, enemy_allowed_covers, callout_log):
                if e.move_goal is not None:
                    move_toward(e, e.move_goal, e.sprint_speed, DT_SEC)
                continue

            # Reloading
            if e.reload_remaining_sec > 0.0:
                e.reload_remaining_sec = max(0.0, e.reload_remaining_sec - DT_SEC)
                e.state = "Reloading"
                e.stance = "Crouching"
                if e.reload_remaining_sec <= 0.0:
                    e.ammo_in_mag = e.weapon.mag_capacity
                    e.state = "InCoverPeeking"
                continue

            threat_target = e.memory.get_bounded_suppress_target(now_sec) if e.memory.has_valid_lkp else shared_lkp
            best_cov, best_flank, is_emerg = select_best_cover(
                e, threat_target, squad_anchor, enemy_allowed_covers, world, enemy_bb, None, now_sec
            )
            if best_cov is not None and best_cov != e.reserved_cover_id:
                old_cov = e.reserved_cover_id
                was_assigned = bool(old_cov)
                last_switch = enemy_bb.agent_last_switch_sec.get(e.agent_id, -1e9)
                if enemy_bb.try_reserve_cover(e.agent_id, best_cov, now_sec, emergency=is_emerg):
                    if was_assigned and not is_emerg and (now_sec - last_switch) < (COVER_SWITCH_COOLDOWN_SEC - 1e-6):
                        cooldown_violations += 1
                    e.cover_switch_history.append((tick, now_sec, old_cov, best_cov, is_emerg))
                    e.reserved_cover_id = best_cov
                    e.move_goal = world.cover_by_id[best_cov].pos
                    e.state = "FlankingBound" if e.role == "Flanker" else "MovingToCover"
                    if e.role == "Flanker" and best_flank >= FLANKER_MIN_ANGLE_DEG:
                        flanker_lateral_cover_selections += 1
                        loc = "LOC_FR_TAC_06" if e.move_goal.y >= squad_anchor.y else "LOC_FR_TAC_07"
                        enemy_bb.try_emit_callout(
                            CalloutEvent(
                                speaker_id=e.agent_id,
                                faction="FR",
                                telegraph_id=loc,
                                audio_loc_id=loc,
                                line_text="Par la gauche! Contournez!" if loc == "LOC_FR_TAC_06" else "A droite, dans le boyau!",
                                world_pos=e.pos,
                                timestamp_sec=now_sec,
                            ),
                            STANDARD_CALLOUT_COOLDOWN_SEC,
                            callout_log,
                        )

            if e.move_goal is not None:
                if Vec3.dist_2d(e.pos, e.move_goal) > 18.0:
                    spd = e.sprint_speed if (e.role == "Flanker" and has_active_suppression) else e.move_speed
                    move_toward(e, e.move_goal, spd, DT_SEC)
                    e.facing_deg = yaw_from_dir_2d(threat_target - e.pos)
                    continue
                e.move_goal = None
                e.vel = Vec3()

            e.facing_deg = yaw_from_dir_2d(threat_target - e.pos)
            e.fire_cooldown_sec = max(0.0, e.fire_cooldown_sec - DT_SEC)
            if e.is_pinned():
                e.state = "PinnedDucking"
                e.stance = "Crouching"
                continue

            e.state = "SuppressingLKP" if e.role == "Suppressor" else "InCoverPeeking"
            e.stance = "Standing"

            if e.fire_cooldown_sec <= 0.0 and (e.memory.target_locked or e.memory.has_valid_lkp):
                spread = compute_aim_spread_deg(e, now_sec)
                e.last_shot_spread_deg = spread
                e.fired_this_tick = True
                e.fire_cooldown_sec = e.weapon.min_shot_interval_sec

                # Anti-wallhack assertion check: never fire precision (< 2.0 deg) shots while LOS is occluded!
                if not e.memory.has_direct_los and spread < 2.0:
                    wallhack_precision_shots += 1

                if e.memory.has_direct_los:
                    if e.memory.acquisition_shots_fired < INITIAL_WARNING_SHOTS:
                        initial_warning_shots_observed.append(spread)
                    elif e.memory.acquisition_shots_fired >= INITIAL_WARNING_SHOTS + 2 and (now_sec - e.memory.first_lock_sec) >= INITIAL_WARNING_WINDOW_SEC:
                        sustained_shots_observed.append(spread)
                    e.memory.acquisition_shots_fired += 1

                e.ammo_in_mag -= 1
                if e.ammo_in_mag <= 0:
                    e.reload_remaining_sec = e.weapon.reload_sec
                    e.state = "Reloading"
                    e.stance = "Crouching"
                    enemy_bb.try_emit_callout(
                        CalloutEvent(
                            speaker_id=e.agent_id,
                            faction="FR",
                            telegraph_id="LOC_FR_TAC_03",
                            audio_loc_id="LOC_FR_TAC_03",
                            line_text="Je recharge! Couvrez!",
                            world_pos=e.pos,
                            timestamp_sec=now_sec,
                        ),
                        STANDARD_CALLOUT_COOLDOWN_SEC,
                        callout_log,
                    )

        # ---------------------------------------------------------------------
        # Tick Allied Viet Minh Squad (SQ_LEADER, SQ_SUPPORT, SQ_SAPPER)
        # ---------------------------------------------------------------------
        primary_threat = enemies[0].pos
        for idx, ally in enumerate(allies):
            if not ally.alive:
                continue
            ally.suppression = max(0.0, ally.suppression - SUPPRESSION_DECAY_PER_SEC * DT_SEC)

            # 1. Player Muzzle Cone Avoidance (±18 deg / 400 cm)
            if is_in_player_muzzle_cone(ally.pos, player):
                if ally.continuous_cone_sec == 0.0:
                    ally.cone_entries += 1
                ally.continuous_cone_sec += DT_SEC
                ally.max_continuous_cone_sec = max(ally.max_continuous_cone_sec, ally.continuous_cone_sec)
                if ally.continuous_cone_sec > FRIENDLY_MAX_CONE_SEC + 1e-6:
                    friendly_cone_violations_over_0_5s += 1

                ally.state = "YieldingPlayerBarrel"
                ally.stance = "Crouching"
                esc_dir = compute_barrel_escape_dir(ally.pos, player)
                move_toward(ally, ally.pos + esc_dir * 180.0, ally.sprint_speed, DT_SEC)

                if ally.reserved_cover_id:
                    node = world.cover_by_id[ally.reserved_cover_id]
                    if is_in_player_muzzle_cone(node.pos, player):
                        ally_bb.release_cover(ally.agent_id)
                        ally.reserved_cover_id = ""

                if angle_between_2d_deg(player.aim_fwd_2d, ally.pos - player.pos) <= 8.0:
                    ally_bb.try_emit_callout(
                        CalloutEvent(
                            speaker_id=ally.agent_id,
                            faction="VI",
                            telegraph_id="LOC_VI_TAC_17",
                            audio_loc_id="LOC_VI_TAC_17",
                            line_text="Can than! Quan ta!",
                            world_pos=ally.pos,
                            timestamp_sec=now_sec,
                        ),
                        FF_CALLOUT_COOLDOWN_SEC,
                        callout_log,
                    )
                continue
            else:
                ally.continuous_cone_sec = 0.0

            # 2. Narrow Doorway Anti-Jam Yield (110-140 cm colonial/bunker portals)
            blocking_door = find_blocking_doorway(ally.pos, world)
            if blocking_door is not None:
                ally.continuous_doorway_sec += DT_SEC
                ally.max_continuous_doorway_sec = max(ally.max_continuous_doorway_sec, ally.continuous_doorway_sec)
                if ally.continuous_doorway_sec > DOORWAY_MAX_TRANSIT_SEC + 1e-6:
                    doorway_jams += 1
                side_sign = 1.0 if (idx % 2 == 0) else -1.0
                yield_pos = compute_doorway_yield_pos(ally.pos, blocking_door, player, side_sign)
                ally.state = "YieldingDoorway"
                move_toward(ally, yield_pos, ally.sprint_speed, DT_SEC)
                continue
            else:
                ally.continuous_doorway_sec = 0.0

            # 3. Allied EQS Cover Selection (with -1000 barrel & doorway hold penalties)
            best_cov, _, is_emerg = select_best_cover(
                ally, primary_threat, player.pos, ally_allowed_covers, world, ally_bb, player, now_sec
            )
            if best_cov is not None and best_cov != ally.reserved_cover_id:
                old_cov = ally.reserved_cover_id
                was_assigned = bool(old_cov)
                last_switch = ally_bb.agent_last_switch_sec.get(ally.agent_id, -1e9)
                if ally_bb.try_reserve_cover(ally.agent_id, best_cov, now_sec, emergency=is_emerg):
                    if was_assigned and not is_emerg and (now_sec - last_switch) < (COVER_SWITCH_COOLDOWN_SEC - 1e-6):
                        cooldown_violations += 1
                    ally.cover_switch_history.append((tick, now_sec, old_cov, best_cov, is_emerg))
                    ally.reserved_cover_id = best_cov
                    ally.move_goal = world.cover_by_id[best_cov].pos
                    ally.state = "MovingToCover"

            if ally.move_goal is not None:
                if Vec3.dist_2d(ally.pos, ally.move_goal) > 18.0:
                    step_dir = (ally.move_goal - ally.pos).norm_2d()
                    look_ahead = ally.pos + step_dir * 95.0
                    if is_in_player_muzzle_cone(look_ahead, player):
                        avoid_dir = compute_barrel_escape_dir(look_ahead, player)
                        move_toward(ally, ally.pos + avoid_dir * 140.0, ally.move_speed, DT_SEC)
                    else:
                        move_toward(ally, ally.move_goal, ally.move_speed, DT_SEC)
                    continue
                ally.move_goal = None
                ally.vel = Vec3()

            ally.facing_deg = yaw_from_dir_2d(primary_threat - ally.pos)
            ally.state = "SuppressingLKP"

        # Per-tick duplicate cover reservation check across BOTH squads
        if enemy_bb.count_duplicates(enemies) > 0 or ally_bb.count_duplicates(allies) > 0:
            duplicate_reservation_ticks += 1

    # -------------------------------------------------------------------------
    # Post-Simulation Oscillation Deadlock & Grenade Audit
    # -------------------------------------------------------------------------
    for agent in enemies + allies:
        hist = agent.cover_switch_history
        for i in range(1, len(hist)):
            t_prev, sec_prev, old_prev, new_prev, emerg_prev = hist[i - 1]
            t_curr, sec_curr, old_curr, new_curr, emerg_curr = hist[i]
            # A -> B -> A oscillation within 6.0s (ignoring Act boundary resets)
            if not emerg_curr and old_prev and new_curr == old_prev and (sec_curr - sec_prev) < 6.0:
                if not any(t_prev < pt <= t_curr for pt in phase_transition_ticks):
                    oscillation_deadlocks += 1

    total_grenade_affected = sum(len(g.affected_enemies) for g in all_grenades)
    total_grenade_evaded = sum(len(g.evaded_enemies) for g in all_grenades)
    total_grenade_telegraphed = sum(len(g.telegraph_enemies) for g in all_grenades)
    all_reaction_delays = [d for g in all_grenades for d in g.reaction_delays_sec.values()]
    min_grenade_delay = min(all_reaction_delays) if all_reaction_delays else 0.0
    grenade_evasion_pct = (100.0 * total_grenade_evaded / total_grenade_affected) if total_grenade_affected > 0 else 0.0
    grenade_telegraph_pct = (100.0 * total_grenade_telegraphed / total_grenade_affected) if total_grenade_affected > 0 else 0.0

    # Verify every emitted audio_loc_id exists in design/audio-ui/callout-localization-vi-fr.json
    invalid_audio_loc_ids = [c.audio_loc_id for c in callout_log if c.audio_loc_id not in valid_audio_loc_ids]
    grenade_telegraphs_emitted = [c for c in callout_log if c.telegraph_id == "LOC_FR_TAC_GRENADE"]

    max_ally_cone_sec = max(a.max_continuous_cone_sec for a in allies)
    total_ally_cone_escapes = sum(a.cone_entries for a in allies)
    max_ally_doorway_sec = max(a.max_continuous_doorway_sec for a in allies)

    avg_initial_spread = (
        sum(initial_warning_shots_observed) / len(initial_warning_shots_observed)
        if initial_warning_shots_observed else 0.0
    )
    avg_sustained_spread = (
        sum(sustained_shots_observed) / len(sustained_shots_observed)
        if sustained_shots_observed else 0.0
    )

    # -------------------------------------------------------------------------
    # Structured Verification Report
    # -------------------------------------------------------------------------
    print("=" * 78)
    print("PROJECT: 54 — HILL A1 (ELIANE 2) 1,000-TICK HEADLESS TACTICAL AI SIMULATION")
    print("=" * 78)
    print(f"Map Loaded                 : {world.map_name}")
    print(f"Cover Nodes Loaded         : {len(world.cover_nodes)} (COV_01..COV_36)")
    print(f"Auto-Detected Doorways     : {len(world.doorways)} ({', '.join(f'{d.id}:{int(d.width_cm)}cm' for d in world.doorways)})")
    print(f"Simulated Horizon          : {TOTAL_TICKS} ticks @ {DT_SEC:.2f}s = {TOTAL_TICKS * DT_SEC:.1f}s")
    print("-" * 78)
    print(f"[CHECK 1] Cover-Oscillation Deadlocks        : {oscillation_deadlocks} (cooldown violations: {cooldown_violations})")
    print(f"[CHECK 2] Duplicate Cover Reservation Ticks  : {duplicate_reservation_ticks} / {TOTAL_TICKS}")
    print(f"[CHECK 3] Grenade Evasions Triggered         : {total_grenade_evaded}/{total_grenade_affected} ({grenade_evasion_pct:.1f}%)")
    print(f"          LOC_FR_TAC_GRENADE Telegraphs      : {len(grenade_telegraphs_emitted)} ({grenade_telegraph_pct:.1f}%, min delay={min_grenade_delay:.2f}s >= 0.35s)")
    print(f"[CHECK 4] Friendly Barrel Cone Violations    : {friendly_cone_violations_over_0_5s} (escapes={total_ally_cone_escapes}, max_exposure={max_ally_cone_sec:.2f}s <= 0.50s)")
    print(f"          Friendly Narrow Doorway Jams       : {doorway_jams} (max_corridor_time={max_ally_doorway_sec:.2f}s <= {DOORWAY_MAX_TRANSIT_SEC:.2f}s)")
    print(f"[CHECK 5] Fire-and-Maneuver Role Split Ticks : {fire_and_maneuver_split_ticks} / {TOTAL_TICKS} (flanker lateral selections={flanker_lateral_cover_selections})")
    print(f"          Suppression >= 60 Pinned Events    : {suppression_pinned_events}")
    print(f"[CHECK 6] Anti-Aimbot Perception Audit       :")
    print(f"          Dark Bunker Prone / Dawn Stand     : {dark_prone_mult:.2f}x / {dawn_stand_mult:.2f}x = {lighting_detection_ratio:.2f}x slowdown")
    print(f"          Wallhack Precision Shots (LOS=No)  : {wallhack_precision_shots}")
    print(f"          Initial Warning Spread -> Settled  : +/-{avg_initial_spread:.2f} deg -> +/-{avg_sustained_spread:.2f} deg")
    print(f"[CHECK 7] Audio LOC_ID Contract Integrity    : {len(callout_log)} callouts emitted, {len(invalid_audio_loc_ids)} invalid IDs")
    print("=" * 78)

    # Hard Assertions (Exit Code 0 ONLY on 100% PASS)
    assert len(world.cover_nodes) == 36
    assert oscillation_deadlocks == 0, f"Cover oscillation deadlocks detected: {oscillation_deadlocks}"
    assert cooldown_violations == 0, f"CoverSwitchCooldown < 2.5s violations: {cooldown_violations}"
    assert duplicate_reservation_ticks == 0, f"Duplicate cover reservation ticks: {duplicate_reservation_ticks}"
    assert total_grenade_affected >= 4, f"Expected >= 4 grenade-affected French defenders, got {total_grenade_affected}"
    assert grenade_evasion_pct == 100.0, f"Expected 100% grenade evasions, got {grenade_evasion_pct:.1f}%"
    assert grenade_telegraph_pct == 100.0, f"Expected 100% LOC_FR_TAC_GRENADE telegraphs, got {grenade_telegraph_pct:.1f}%"
    assert min_grenade_delay >= GRENADE_REACTION_DELAY_SEC - 1e-6, f"Grenade delay < 0.35s: {min_grenade_delay}"
    assert total_ally_cone_escapes >= 2, f"Expected active muzzle-cone escape stress triggers, got {total_ally_cone_escapes}"
    assert friendly_cone_violations_over_0_5s == 0, f"Friendly muzzle-cone violations > 0.5s: {friendly_cone_violations_over_0_5s}"
    assert max_ally_cone_sec <= FRIENDLY_MAX_CONE_SEC + 1e-6, f"Max ally cone exposure > 0.5s: {max_ally_cone_sec:.2f}s"
    assert doorway_jams == 0, f"Friendly doorway jams detected: {doorway_jams}"
    assert fire_and_maneuver_split_ticks >= 700, f"Insufficient Fire-and-Maneuver split ticks: {fire_and_maneuver_split_ticks}"
    assert suppression_pinned_events >= 1, "Expected >= 1 Suppression >= 60 pinned ducking event"
    assert lighting_detection_ratio >= 2.2, f"Expected >= 2.2x dark-prone slowdown, got {lighting_detection_ratio:.2f}x"
    assert wallhack_precision_shots == 0, f"Wallhack shots detected: {wallhack_precision_shots}"
    assert avg_initial_spread >= 3.4, f"Initial warning spread too tight: {avg_initial_spread:.2f}"
    assert avg_sustained_spread <= 1.2 and avg_sustained_spread > 0.5, f"Sustained spread unexpected: {avg_sustained_spread:.2f}"
    assert len(invalid_audio_loc_ids) == 0, f"Invalid audio LOC IDs: {invalid_audio_loc_ids}"

    print("RESULT: 100% PASS — ALL PROJECT: 54 TACTICAL AI INVARIANTS VERIFIED!")
    return 0


if __name__ == "__main__":
    sys.exit(run_simulation())
