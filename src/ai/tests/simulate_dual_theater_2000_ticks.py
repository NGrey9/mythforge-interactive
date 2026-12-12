#!/usr/bin/env python3
"""
Project: 54 — Dual-Theater 2,000-Tick Headless Tactical AI Simulation
======================================================================
Mirrors `TacticalAIKernel.h/.cpp` + UE5.5 `P54SquadCoordinatorSubsystem`,
`P54TacticalAICharacter`, and `P54EQSCoverGenerator` 1:1 against REAL contracts:

  THEATER 1 (1,000 Ticks = 50.0s): Hill A1 (Eliane 2, May 1954)
    - design/levels/blockout-coordinates.json        (36 grounded cover nodes COV_01..COV_36)
    - design/gunplay/data/weapons-1954-hill-a1.json  (Mosin M44, MAS-36, MAT-49, PPSh-41, OF-37)
    - design/audio-ui/callout-localization-vi-fr.json
    - Verifies trench flanking, 4x OF-37 grenade evasions, suppression >= 60,
      friendly +/-18 deg / 400cm barrel avoidance, and 110-140cm doorway etiquette.

  THEATER 2 (1,000 Ticks = 50.0s): Hanoi 1946 Colonial Street & Wall-Breach CQB
    - design/levels/hanoi-1946-blockout.json                  (24 grounded cover nodes COV_H01..COV_H24)
    - design/gunplay/data/weapons-full-campaign-1946-1954.json (Sten Mk II, MAS-36, FM 24/29 LMG,
                                                                Ruby Pistol, OF-37, Bom ba cang)
    - design/narrative/four-protagonists-1946-1954.md          (LOC_VI_HN46_* & LOC_FR_HN46_* callouts)
    - Verifies dynamic mid-combat NH_Breach_1F_01 & NH_Breach_2F_01 (14cm brick partition)
      NavMesh flanking unlocks, French M8 Greyhound armored-car suppression,
      OF-37 + Bom ba cang (700cm scatter) explosive evasion, and 120cm colonial doorway etiquette.

Runs in < 1.5s on $0 Python 3 (GitHub Codespaces / local CI). Exits 0 on 100% PASS.
"""

from __future__ import annotations

import json
import math
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# -----------------------------------------------------------------------------
# Upstream Contract Paths
# -----------------------------------------------------------------------------
REPO_ROOT = Path(__file__).resolve().parents[3]
HILL_A1_BLOCKOUT_JSON = REPO_ROOT / "design" / "levels" / "blockout-coordinates.json"
HILL_A1_WEAPONS_JSON = REPO_ROOT / "design" / "gunplay" / "data" / "weapons-1954-hill-a1.json"
HANOI_BLOCKOUT_JSON = REPO_ROOT / "design" / "levels" / "hanoi-1946-blockout.json"
CAMPAIGN_WEAPONS_JSON = REPO_ROOT / "design" / "gunplay" / "data" / "weapons-full-campaign-1946-1954.json"
CALLOUTS_JSON = REPO_ROOT / "design" / "audio-ui" / "callout-localization-vi-fr.json"
PROTAGS_NARRATIVE_MD = REPO_ROOT / "design" / "narrative" / "four-protagonists-1946-1954.md"

# -----------------------------------------------------------------------------
# Locked Constants (Exact 1:1 Mirror of TacticalAIConstants in TacticalAIKernel.h)
# -----------------------------------------------------------------------------
DT_SEC = 0.05
TICKS_PER_THEATER = 1000

FOCUS_CONE_HALF_DEG = 27.5         # 55 deg total focus cone
PERIPHERAL_CONE_HALF_DEG = 60.0    # 120 deg total peripheral cone
FOCUS_REACTION_MIN_SEC = 0.28      # 280 ms minimum human focus delay
FOCUS_REACTION_MAX_SEC = 0.45      # 450 ms maximum focus delay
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
W_SUPPRESSION_SAFETY = 0.18
W_BREACH_FLANK_BONUS = 0.24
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
SUPPRESSION_SAFETY_FLOOR = 40.0
GRENADE_REACTION_DELAY_SEC = 0.35
GRENADE_SAFE_ESCAPE_CM = 680.0
BOM_BA_CANG_SAFE_ESCAPE_CM = 780.0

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
# 3D Math Primitives (UE5 cm, Z-Up)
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
# Domain & World Structures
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
    sector: str = ""
    required_breach_wall_id: str = ""


@dataclass
class OccluderBox:
    id: str
    bmin: Vec3
    bmax: Vec3
    role: str
    material_tag: str
    act: int
    blocks_vision: bool
    is_breachable: bool = False
    is_breached: bool = False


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
    is_breach_opening: bool = False


@dataclass
class ActiveExplosive:
    explosive_id: int
    origin: Vec3
    thrower_faction: str
    landed_time_sec: float
    fuse_remaining_sec: float
    lethal_radius_cm: float
    scatter_radius_cm: float
    is_bom_ba_cang: bool = False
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
    archetype: str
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

    # Explosive evasion tracking (OF-37 + Bom ba cang)
    active_explosive_id: int = 0
    explosive_first_perceived_sec: float = -1.0
    explosive_telegraph_emitted: bool = False
    explosive_evading: bool = False
    explosive_escape_pos: Optional[Vec3] = None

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
# Dual-Theater Tactical World (Hill A1 1954 + Hanoi 1946 Wall-Breach Support)
# -----------------------------------------------------------------------------
class TacticalWorld:
    HANOI_BREACH_GATES: Dict[str, str] = {
        "COV_H13": "NH_Breach_1F_01",
        "COV_H14": "NH_Breach_1F_02",
        "COV_H15": "NH_Breach_1F_03",
        "COV_H17": "NH_Breach_2F_01",
        "COV_H18": "NH_Breach_2F_02",
        "COV_H21": "SH_Breach_1F_01",
        "COV_H23": "SH2_Breach_Alley_01",
    }

    def __init__(self, blockout_path: Path, is_hanoi: bool = False) -> None:
        raw = json.loads(blockout_path.read_text(encoding="utf-8"))
        self.map_name: str = raw["map_name"]
        self.is_hanoi: bool = is_hanoi
        self.cover_nodes: List[CoverNode] = []
        self.cover_by_id: Dict[str, CoverNode] = {}
        self.occluders: List[OccluderBox] = []
        self.occluder_by_id: Dict[str, OccluderBox] = {}
        self.lighting_zones: List[LightingZone] = []
        self.doorways: List[DoorwayPortal] = []
        self.spawns: Dict[str, Vec3] = {}
        self.breached_walls: Set[str] = set()

        for c in raw["cover_nodes"]:
            cid = c["id"]
            node = CoverNode(
                id=cid,
                pos=Vec3(*c["pos"]),
                facing_deg=float(c["facing_deg"]),
                height_type=c["height_type"],
                can_lean_left=bool(c["can_lean_left"]),
                can_lean_right=bool(c["can_lean_right"]),
                act=int(c.get("act", 1)),
                zone_id=c["zone_id"],
                sector=str(c.get("sector", "")),
                required_breach_wall_id=self.HANOI_BREACH_GATES.get(cid, "") if is_hanoi else "",
            )
            self.cover_nodes.append(node)
            self.cover_by_id[node.id] = node

        non_vision_roles = {
            "trench_floor",
            "firing_step",
            "trench_berm_base",
            "prop_crate_80cm",
            "street_floor",
            "interior_floor",
            "stair_step",
            "burning_ember_prop",
        }
        for p in raw["primitives"]:
            px, py, pz = p["pos"]
            sx, sy, sz = p["size"]
            rot_deg = float(p.get("rot_z", 0.0))
            if abs(rot_deg) < 1e-6:
                hx, hy = 0.5 * sx, 0.5 * sy
            else:
                rad = math.radians(rot_deg)
                ca, sa = abs(math.cos(rad)), abs(math.sin(rad))
                hx = 0.5 * (sx * ca + sy * sa)
                hy = 0.5 * (sx * sa + sy * ca)
            hz = 0.5 * sz

            is_breachable = bool(p.get("ChaosBreachable", False)) or (p["role"] == "breachable_brick_wall")
            box = OccluderBox(
                id=p["id"],
                bmin=Vec3(px - hx, py - hy, pz - hz),
                bmax=Vec3(px + hx, py + hy, pz + hz),
                role=p["role"],
                material_tag=p["material_tag"],
                act=int(p.get("act", 1)),
                blocks_vision=(p["role"] not in non_vision_roles),
                is_breachable=is_breachable,
                is_breached=False,
            )
            self.occluders.append(box)
            self.occluder_by_id[box.id] = box

        for lz in raw["lighting_zones"]:
            self.lighting_zones.append(
                LightingZone(
                    id=lz["id"],
                    bmin=Vec3(*lz["bounds_min"]),
                    bmax=Vec3(*lz["bounds_max"]),
                    target_ev100=float(lz["target_ev100"]),
                    is_dark_interior=(lz["type"] == "dark_interior"),
                    act=int(lz.get("act", 1)),
                )
            )

        for sp in raw["spawn_and_objectives"]:
            self.spawns[sp["id"]] = Vec3(*sp["pos"])

        self._auto_detect_doorways()

    def is_wall_breached(self, wall_id: str) -> bool:
        return (not wall_id) or (wall_id in self.breached_walls)

    def is_cover_unlocked(self, node: CoverNode) -> bool:
        return self.is_wall_breached(node.required_breach_wall_id)

    def breach_wall(self, wall_id: str) -> Optional[Vec3]:
        box = self.occluder_by_id.get(wall_id)
        if box is None or not box.is_breachable:
            return None
        center = Vec3(0.5 * (box.bmin.x + box.bmax.x), 0.5 * (box.bmin.y + box.bmax.y), box.bmin.z)
        if box.is_breached:
            return center

        box.is_breached = True
        box.blocks_vision = False
        self.breached_walls.add(wall_id)

        sx = box.bmax.x - box.bmin.x
        sy = box.bmax.y - box.bmin.y
        width_cm = max(sx, sy)
        normal = Vec3(1.0, 0.0, 0.0) if sx <= sy else Vec3(0.0, 1.0, 0.0)
        if not any(d.id == wall_id for d in self.doorways):
            self.doorways.append(
                DoorwayPortal(
                    id=wall_id,
                    center=center,
                    normal_2d=normal,
                    width_cm=width_cm,
                    act=box.act,
                    is_breach_opening=True,
                )
            )
        return center

    def _is_gap_blocked_by_sill_or_unbreached_wall(self, cx: float, cy: float, cz_mid: float) -> bool:
        for obj in self.occluders:
            is_unbreached = obj.is_breachable and (not obj.is_breached)
            is_sill = obj.role.startswith("low_cover")
            if not (is_unbreached or is_sill):
                continue
            if (obj.bmin.x - 8.0 <= cx <= obj.bmax.x + 8.0 and
                obj.bmin.y - 8.0 <= cy <= obj.bmax.y + 8.0 and
                obj.bmin.z - 10.0 <= cz_mid <= obj.bmax.z + 140.0):
                return True
        return False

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
                z_mid = 0.5 * (max(a.bmin.z, b.bmin.z) + min(a.bmax.z, b.bmax.z))

                bsx = b.bmax.x - b.bmin.x
                bsy = b.bmax.y - b.bmin.y
                bcx = 0.5 * (b.bmin.x + b.bmax.x)
                bcy = 0.5 * (b.bmin.y + b.bmax.y)

                cand: Optional[DoorwayPortal] = None
                if asx <= 80.0 and bsx <= 80.0 and abs(acx - bcx) <= 5.0:
                    gap_y = (b.bmin.y - a.bmax.y) if a.bmax.y < b.bmin.y else (a.bmin.y - b.bmax.y) if b.bmax.y < a.bmin.y else -1.0
                    if DOORWAY_MIN_WIDTH_CM <= gap_y <= DOORWAY_MAX_WIDTH_CM:
                        mid_y = 0.5 * (a.bmax.y + b.bmin.y) if a.bmax.y < b.bmin.y else 0.5 * (b.bmax.y + a.bmin.y)
                        wx = 0.5 * (acx + bcx)
                        if not self._is_gap_blocked_by_sill_or_unbreached_wall(wx, mid_y, z_mid):
                            cand = DoorwayPortal(
                                id=f"DOOR_{door_idx}",
                                center=Vec3(wx, mid_y, min(a.bmin.z, b.bmin.z)),
                                normal_2d=Vec3(1.0, 0.0, 0.0),
                                width_cm=gap_y,
                                act=a.act,
                            )
                elif asy <= 80.0 and bsy <= 80.0 and abs(acy - bcy) <= 5.0:
                    gap_x = (b.bmin.x - a.bmax.x) if a.bmax.x < b.bmin.x else (a.bmin.x - b.bmax.x) if b.bmax.x < a.bmin.x else -1.0
                    if DOORWAY_MIN_WIDTH_CM <= gap_x <= DOORWAY_MAX_WIDTH_CM:
                        mid_x = 0.5 * (a.bmax.x + b.bmin.x) if a.bmax.x < b.bmin.x else 0.5 * (b.bmax.x + a.bmin.x)
                        wy = 0.5 * (acy + bcy)
                        if not self._is_gap_blocked_by_sill_or_unbreached_wall(mid_x, wy, z_mid):
                            cand = DoorwayPortal(
                                id=f"DOOR_{door_idx}",
                                center=Vec3(mid_x, wy, min(a.bmin.z, b.bmin.z)),
                                normal_2d=Vec3(0.0, 1.0, 0.0),
                                width_cm=gap_x,
                                act=a.act,
                            )

                if cand is not None:
                    if not any(abs(d.center.z - cand.center.z) < 120.0 and Vec3.dist_2d(d.center, cand.center) < 50.0 for d in self.doorways):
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


def load_weapon_profiles(weapons_path: Path) -> Tuple[Dict[str, WeaponProfile], Dict[str, Tuple[float, float]]]:
    raw = json.loads(weapons_path.read_text(encoding="utf-8"))
    profiles: Dict[str, WeaponProfile] = {}
    explosive_radii: Dict[str, Tuple[float, float]] = {}

    for w in raw["weapons"]:
        wid = w["WeaponId"]
        cat = w["WeaponCategory"]
        if cat == "BoltActionRifle":
            opt_min, opt_max, max_r = 1400.0, 3500.0, 4500.0
        elif cat == "SubmachineGun":
            opt_min, opt_max, max_r = 400.0, 1900.0, 2900.0
        elif cat == "LightMachineGun":
            opt_min, opt_max, max_r = 1000.0, 3200.0, 4500.0
        elif cat == "PistolSidearm":
            opt_min, opt_max, max_r = 200.0, 1100.0, 1800.0
        elif cat == "AntiArmorLungeMine":
            opt_min, opt_max, max_r = 120.0, 300.0, 450.0
        else:
            opt_min, opt_max, max_r = 600.0, 2200.0, 2500.0

        if "ExplosiveProfile" in w:
            exp = w["ExplosiveProfile"]
            explosive_radii[wid] = (float(exp["AIScatterDetectRadiusCm"]), float(exp["LethalBlastRadiusCm"]))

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
            min_shot_interval_sec=max(float(w["MinTimeBetweenShotsSec"]), 0.05),
            mag_capacity=int(w["MagCapacity"]),
        )
    return profiles, explosive_radii


# -----------------------------------------------------------------------------
# Squad Blackboard (Exclusive Reservations & Anti-Oscillation Cooldowns)
# -----------------------------------------------------------------------------
class SquadBlackboard:
    def __init__(self) -> None:
        self.cover_to_agent: Dict[str, str] = {}
        self.agent_to_cover: Dict[str, str] = {}
        self.agent_last_switch_sec: Dict[str, float] = {}
        self.agent_recent_taboo: Dict[str, Tuple[str, float]] = {}
        self.speaker_last_callout_sec: Dict[str, float] = {}
        self.active_explosives: List[ActiveExplosive] = []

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

    def clear_reservations(self) -> None:
        self.cover_to_agent.clear()
        self.agent_to_cover.clear()
        self.agent_last_switch_sec.clear()
        self.agent_recent_taboo.clear()

    def count_duplicates(self, squad: List[Agent]) -> int:
        seen: Dict[str, int] = {}
        for a in squad:
            if a.alive and a.reserved_cover_id:
                seen[a.reserved_cover_id] = seen.get(a.reserved_cover_id, 0) + 1
        dups = sum(c - 1 for c in seen.values() if c > 1)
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
# Friendly Etiquette, Perception & EQS Cover Scoring (Mirrors Kernel 1:1)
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
        # ZERO WALLHACK: Never touch LastKnownPos when solid wall/trench occludes LOS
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


def score_cover_node(
    agent: Agent,
    node: CoverNode,
    threat_pos: Vec3,
    squad_anchor: Vec3,
    world: TacticalWorld,
    bb: SquadBlackboard,
    player_for_allies: Optional[PlayerState],
) -> Tuple[float, float, bool]:
    if bb.is_reserved_by_other(node.id, agent.agent_id) or not world.is_cover_unlocked(node):
        return PENALTY_RESERVED, 0.0, False

    hard_pen = 0.0
    for g in bb.active_explosives:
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

    supp_safety = 0.0
    if agent.suppression >= SUPPRESSION_SAFETY_FLOOR:
        alpha = clamp((agent.suppression - SUPPRESSION_SAFETY_FLOOR) / (100.0 - SUPPRESSION_SAFETY_FLOOR), 0.0, 1.0)
        hard_factor = 1.0 if (node.height_type in ("high_corner", "breach_corner", "high_landmark_banyan") or occluded) else 0.45
        supp_safety = W_SUPPRESSION_SAFETY * alpha * (hard_factor * blocks_los - exposed)

    breach_bonus = 0.0
    if node.required_breach_wall_id and world.is_wall_breached(node.required_breach_wall_id):
        breach_bonus = W_BREACH_FLANK_BONUS * (1.0 if agent.role == "Flanker" else 0.45)

    total = (
        W_BLOCKS_LOS * blocks_los
        + W_OPT_RANGE * opt_range
        + W_FLANK_GAIN * flank_gain
        - W_DIST_PENALTY * dist_pen
        - W_EXPOSED_FLANK * exposed
        + supp_safety
        + breach_bonus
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


def update_explosive_evasion(
    agent: Agent,
    world: TacticalWorld,
    bb: SquadBlackboard,
    now_sec: float,
    allowed_covers: Set[str],
    out_callouts: List[CalloutEvent],
) -> bool:
    nearest: Optional[ActiveExplosive] = None
    nearest_dist = 1e9
    for g in bb.active_explosives:
        if g.detonated:
            continue
        d = Vec3.dist(agent.pos, g.origin)
        if d <= g.scatter_radius_cm and d < nearest_dist:
            nearest_dist = d
            nearest = g

    if nearest is None:
        if agent.explosive_evading:
            agent.explosive_evading = False
            agent.active_explosive_id = 0
            agent.explosive_telegraph_emitted = False
            agent.explosive_escape_pos = None
            if agent.state == "EvadingGrenade":
                agent.state = "IdleHold"
        return False

    if agent.active_explosive_id != nearest.explosive_id:
        agent.active_explosive_id = nearest.explosive_id
        agent.explosive_first_perceived_sec = now_sec
        agent.explosive_telegraph_emitted = False
        agent.explosive_evading = False
        if agent.faction == "FR":
            nearest.affected_enemies.add(agent.agent_id)

    elapsed = now_sec - agent.explosive_first_perceived_sec
    if elapsed < GRENADE_REACTION_DELAY_SEC - 1e-9:
        return False

    if not agent.explosive_telegraph_emitted:
        if agent.faction == "FR":
            if nearest.is_bom_ba_cang:
                ev = CalloutEvent(
                    speaker_id=agent.agent_id,
                    faction="FR",
                    telegraph_id="LOC_FR_HN46_01",
                    audio_loc_id="LOC_FR_HN46_01",
                    line_text="Mine antichar! Feu sur le coureur!",
                    world_pos=agent.pos,
                    timestamp_sec=now_sec,
                    is_critical=True,
                )
            else:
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
        agent.explosive_telegraph_emitted = True
        bb.release_cover(agent.agent_id)
        agent.reserved_cover_id = ""

        safe_radius = BOM_BA_CANG_SAFE_ESCAPE_CM if nearest.is_bom_ba_cang else GRENADE_SAFE_ESCAPE_CM
        safe_cov: Optional[CoverNode] = None
        best_dist = 1e9
        for node in world.cover_nodes:
            if node.id not in allowed_covers:
                continue
            if not world.is_cover_unlocked(node):
                continue
            if bb.is_reserved_by_other(node.id, agent.agent_id):
                continue
            if Vec3.dist(node.pos, nearest.origin) >= safe_radius:
                da = Vec3.dist(node.pos, agent.pos)
                if da <= 1800.0 and da < best_dist:
                    best_dist = da
                    safe_cov = node

        if safe_cov is not None and bb.try_reserve_cover(agent.agent_id, safe_cov.id, now_sec, emergency=True):
            agent.reserved_cover_id = safe_cov.id
            agent.explosive_escape_pos = safe_cov.pos
        else:
            away = (agent.pos - nearest.origin).norm_2d()
            esc = nearest.origin + away * safe_radius
            esc.z = agent.pos.z
            agent.explosive_escape_pos = esc

    agent.explosive_evading = True
    agent.role = "EvadingGrenade"
    agent.state = "EvadingGrenade"
    agent.move_goal = agent.explosive_escape_pos
    agent.stance = "Prone" if (nearest.fuse_remaining_sec <= 0.45 and nearest_dist <= nearest.lethal_radius_cm) else "Standing"
    return True


def tick_allied_squad(
    allies: List[Agent],
    player: PlayerState,
    primary_threat: Vec3,
    ally_allowed_covers: Set[str],
    world: TacticalWorld,
    ally_bb: SquadBlackboard,
    tick: int,
    now_sec: float,
    callout_log: List[CalloutEvent],
    counters: Dict[str, int],
) -> None:
    for idx, ally in enumerate(allies):
        if not ally.alive:
            continue
        ally.suppression = max(0.0, ally.suppression - SUPPRESSION_DECAY_PER_SEC * DT_SEC)

        # 1. Player Muzzle Cone Avoidance (+/-18 deg / 400 cm)
        if is_in_player_muzzle_cone(ally.pos, player):
            if ally.continuous_cone_sec == 0.0:
                ally.cone_entries += 1
            ally.continuous_cone_sec += DT_SEC
            ally.max_continuous_cone_sec = max(ally.max_continuous_cone_sec, ally.continuous_cone_sec)
            if ally.continuous_cone_sec > FRIENDLY_MAX_CONE_SEC + 1e-6:
                counters["friendly_cone_violations"] += 1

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

        # 2. Narrow Doorway / Breach Corridor Anti-Jam Yield (110-145 cm)
        blocking_door = find_blocking_doorway(ally.pos, world)
        if blocking_door is not None:
            ally.continuous_doorway_sec += DT_SEC
            ally.max_continuous_doorway_sec = max(ally.max_continuous_doorway_sec, ally.continuous_doorway_sec)
            if ally.continuous_doorway_sec > DOORWAY_MAX_TRANSIT_SEC + 1e-6:
                counters["doorway_jams"] += 1
            side_sign = 1.0 if (idx % 2 == 0) else -1.0
            yield_pos = compute_doorway_yield_pos(ally.pos, blocking_door, player, side_sign)
            ally.state = "YieldingDoorway"
            move_toward(ally, yield_pos, ally.sprint_speed, DT_SEC)
            continue
        else:
            ally.continuous_doorway_sec = 0.0

        # 3. Allied EQS Cover Selection
        best_cov, _, is_emerg = select_best_cover(
            ally, primary_threat, player.pos, ally_allowed_covers, world, ally_bb, player, now_sec
        )
        if best_cov is not None and best_cov != ally.reserved_cover_id:
            old_cov = ally.reserved_cover_id
            was_assigned = bool(old_cov)
            last_switch = ally_bb.agent_last_switch_sec.get(ally.agent_id, -1e9)
            if ally_bb.try_reserve_cover(ally.agent_id, best_cov, now_sec, emergency=is_emerg):
                if was_assigned and not is_emerg and (now_sec - last_switch) < (COVER_SWITCH_COOLDOWN_SEC - 1e-6):
                    counters["cooldown_violations"] += 1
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


def count_oscillation_deadlocks(agents: List[Agent], phase_transition_ticks: Set[int]) -> int:
    deadlocks = 0
    for agent in agents:
        hist = agent.cover_switch_history
        for i in range(1, len(hist)):
            t_prev, sec_prev, old_prev, _, _ = hist[i - 1]
            t_curr, sec_curr, _, new_curr, emerg_curr = hist[i]
            if not emerg_curr and old_prev and new_curr == old_prev and (sec_curr - sec_prev) < 6.0:
                if not any(t_prev < pt <= t_curr for pt in phase_transition_ticks):
                    deadlocks += 1
    return deadlocks


# -----------------------------------------------------------------------------
# THEATER 1 (1,000 Ticks): Hill A1 (Eliane 2, May 1954)
# -----------------------------------------------------------------------------
def run_theater_1_hill_a1(valid_loc_ids: Set[str]) -> Dict[str, object]:
    world = TacticalWorld(HILL_A1_BLOCKOUT_JSON, is_hanoi=False)
    weapons, exp_radii = load_weapon_profiles(HILL_A1_WEAPONS_JSON)
    of37_scatter, of37_lethal = exp_radii["WPN_OF37_ThuPhao"]

    assert len(world.cover_nodes) == 36, f"Hill A1 expected 36 cover nodes, got {len(world.cover_nodes)}"
    assert len(world.doorways) >= 7, f"Hill A1 expected >= 7 doorways, got {len(world.doorways)}"

    act2_covers = {f"COV_{i:02d}" for i in range(4, 15)}
    act3_covers = {f"COV_{i:02d}" for i in range(15, 25)}
    act4_bunker_covers = {f"COV_{i:02d}" for i in range(25, 30)}
    act4_crest_covers = {f"COV_{i:02d}" for i in range(30, 37)}

    enemies: List[Agent] = [
        Agent("FR-01", "FR", "FR-01", weapons["WPN_MAS36"], Vec3(5300, 4300, 500), 180.0, ammo_in_mag=5),
        Agent("FR-02", "FR", "FR-02", weapons["WPN_MAT49"], Vec3(4950, 5350, 500), 180.0, ammo_in_mag=32),
        Agent("FR-03", "FR", "FR-03", weapons["WPN_MAT49"], Vec3(5600, 4290, 500), 180.0, ammo_in_mag=32),
        Agent("FR-04", "FR", "FR-04", weapons["WPN_MAT49"], Vec3(5600, 4150, 500), 180.0, ammo_in_mag=32),
    ]
    allies: List[Agent] = [
        Agent("SQ_LEADER", "VI", "SQ_LEADER", weapons["WPN_PPSh41"], Vec3(3520, 4900, 300), 0.0, ammo_in_mag=71),
        Agent("SQ_SUPPORT", "VI", "SQ_SUPPORT", weapons["WPN_MosinM44"], Vec3(3480, 4300, 300), 0.0, ammo_in_mag=5),
        Agent("SQ_SAPPER", "VI", "SQ_SAPPER", weapons["WPN_MAT49"], Vec3(3580, 5050, 300), 0.0, ammo_in_mag=32),
    ]

    enemy_bb = SquadBlackboard()
    ally_bb = SquadBlackboard()
    callout_log: List[CalloutEvent] = []
    all_explosives: List[ActiveExplosive] = []

    counters: Dict[str, int] = {
        "duplicate_reservation_ticks": 0,
        "cooldown_violations": 0,
        "friendly_cone_violations": 0,
        "doorway_jams": 0,
        "wallhack_precision_shots": 0,
        "fire_and_maneuver_split_ticks": 0,
        "flanker_lateral_selections": 0,
        "suppression_pinned_events": 0,
    }
    initial_spreads: List[float] = []
    sustained_spreads: List[float] = []
    phase_ticks = {0, 250, 500, 750}

    dark_ev, dark_flag = world.get_lighting_at(Vec3(10550, 4300, 950))
    dawn_ev, dawn_flag = world.get_lighting_at(Vec3(12450, 4300, 1300))
    lighting_ratio = (
        compute_detection_multiplier(dark_ev, dark_flag, "Prone", False, 1.0)
        / compute_detection_multiplier(dawn_ev, dawn_flag, "Standing", False, 1.0)
    )

    player = PlayerState(pos=Vec3(3500, 4600, 300), aim_fwd_2d=Vec3(1.0, 0.0, 0.0), vel=Vec3())

    def stage_phase(tick: int) -> Set[str]:
        if tick == 250:
            enemy_bb.clear_reservations()
            ally_bb.clear_reservations()
            for a, p in zip(enemies, [Vec3(8720, 5650, 900), Vec3(8540, 3500, 800), Vec3(9280, 4450, 950), Vec3(8380, 4850, 800)]):
                a.pos, a.reserved_cover_id, a.move_goal, a.memory = p, "", None, TargetMemory()
            for a, p in zip(allies, [Vec3(7300, 4950, 700), Vec3(7250, 4400, 700), Vec3(7350, 5150, 700)]):
                a.pos, a.reserved_cover_id, a.move_goal = p, "", None
        elif tick == 500:
            enemy_bb.clear_reservations()
            ally_bb.clear_reservations()
            for a, p in zip(enemies, [Vec3(10630, 4300, 950), Vec3(11080, 4740, 1000), Vec3(9980, 3450, 950), Vec3(10470, 4300, 950)]):
                a.pos, a.reserved_cover_id, a.move_goal, a.memory = p, "", None, TargetMemory()
            for a, p in zip(allies, [Vec3(9380, 3200, 950), Vec3(9350, 3650, 950), Vec3(9380, 5150, 950)]):
                a.pos, a.reserved_cover_id, a.move_goal = p, "", None
        elif tick == 750:
            enemy_bb.clear_reservations()
            ally_bb.clear_reservations()
            for a, p in zip(enemies, [Vec3(13040, 4150, 1400), Vec3(12740, 3300, 1300), Vec3(13240, 4700, 1400), Vec3(12450, 5475, 1345)]):
                a.pos, a.reserved_cover_id, a.move_goal, a.memory = p, "", None, TargetMemory()
            for a, p in zip(allies, [Vec3(11680, 4600, 1180), Vec3(11640, 3950, 1180), Vec3(11720, 4800, 1180)]):
                a.pos, a.reserved_cover_id, a.move_goal = p, "", None

        if tick < 250:
            return act2_covers
        if tick < 500:
            return act3_covers
        if tick < 750:
            return act4_bunker_covers
        return act4_crest_covers

    grenade_seq = 0
    for tick in range(TICKS_PER_THEATER):
        now_sec = tick * DT_SEC
        allowed_covers = stage_phase(tick)
        prev_pos = player.pos

        if tick < 250:
            t = tick / 250.0
            if tick < 150:
                player.pos = Vec3(3500.0 + 1700.0 * (tick / 150.0), 4600.0 - 500.0 * math.sin(t * math.pi), 300.0 + 200.0 * (tick / 150.0))
            else:
                sub = (tick - 150) / 100.0
                player.pos = Vec3(5600.0 + 375.0 * sub, 3760.0 + 540.0 * sub, 500.0)
            player.active_weapon_id = "WPN_MosinM44"
            player.stance = "Crouching" if (60 <= tick <= 95) else "Standing"
            player.is_firing = tick in (30, 55, 62, 69, 90, 175, 210)
            aim_yaw = 0.0
            if tick == 195:
                allies[0].pos = player.pos + Vec3(180.0, 10.0, 0.0)
        elif tick < 500:
            sub = (tick - 250) / 250.0
            player.pos = Vec3(7300.0 + 1800.0 * sub, 4600.0 + 350.0 * math.sin(sub * 2.0 * math.pi), 700.0 + 250.0 * sub)
            player.active_weapon_id = "WPN_MAT49"
            player.stance = "Standing"
            player.is_firing = (tick % 18 == 0)
            aim_yaw = 10.0 * math.sin(sub * 4.0 * math.pi)
            if tick == 415:
                if (allies[1].pos - player.pos).length_2d() > 350.0:
                    allies[1].pos = player.pos + Vec3(220.0, 15.0, 0.0)
                aim_yaw = yaw_from_dir_2d(allies[1].pos - player.pos)
        elif tick < 750:
            sub = (tick - 500) / 250.0
            if sub < 0.35:
                u = sub / 0.35
                player.pos = Vec3(9420.0 + 930.0 * u, 3400.0, 950.0)
            elif sub < 0.70:
                u = (sub - 0.35) / 0.35
                player.pos = Vec3(10350.0 + 620.0 * u, 3400.0 + 900.0 * u, 950.0)
            else:
                u = (sub - 0.70) / 0.30
                player.pos = Vec3(10970.0 + 510.0 * u, 4300.0, 950.0 + 200.0 * u)
            player.active_weapon_id = "WPN_PPSh41"
            player.stance = "Crouching" if (520 <= tick <= 560) else "Standing"
            player.is_firing = (tick % 22 == 0)
            aim_yaw = 0.0
            if tick == 665:
                allies[2].pos = Vec3(10850.0, 4300.0, 950.0)
        else:
            sub = (tick - 750) / 250.0
            player.pos = Vec3(11600.0 + 1450.0 * sub, 4300.0 + 260.0 * math.sin(sub * 2.0 * math.pi), 1180.0 + 220.0 * sub)
            player.active_weapon_id = "WPN_PPSh41"
            player.stance = "Standing"
            player.is_firing = (tick % 16 == 0)
            aim_yaw = 0.0
            if tick == 915:
                allies[0].pos = player.pos + Vec3(240.0, -12.0, 0.0)

        player.vel = (player.pos - prev_pos) * (1.0 / DT_SEC)
        player.aim_fwd_2d = Vec3.from_yaw_deg(aim_yaw)
        player_wpn = weapons[player.active_weapon_id]

        # Near-miss suppression bursts
        if tick in (55, 62, 69, 310, 315, 320, 790, 795, 800):
            tgt = enemies[2]
            was_pinned = tgt.is_pinned()
            tgt.suppression = clamp(tgt.suppression + player_wpn.near_miss_suppression, 0.0, 100.0)
            if tgt.is_pinned():
                tgt.stance = "Crouching"
                if tgt.state != "EvadingGrenade":
                    tgt.state = "PinnedDucking"
                if not was_pinned:
                    counters["suppression_pinned_events"] += 1
                    enemy_bb.try_emit_callout(
                        CalloutEvent(tgt.agent_id, "FR", "LOC_FR_TAC_11", "LOC_FR_TAC_11", "Baissez la tete! Trop de feu!", tgt.pos, now_sec),
                        STANDARD_CALLOUT_COOLDOWN_SEC,
                        callout_log,
                    )

        # Throw 4 OF-37 / Thu Phao grenades
        if tick in (120, 350, 620, 860):
            grenade_seq += 1
            anchor_e = enemies[(grenade_seq - 1) % len(enemies)]
            g = ActiveExplosive(
                explosive_id=grenade_seq,
                origin=anchor_e.pos + Vec3(-90.0, 60.0, 0.0),
                thrower_faction="VI",
                landed_time_sec=now_sec,
                fuse_remaining_sec=3.5,
                lethal_radius_cm=of37_lethal,
                scatter_radius_cm=of37_scatter,
                is_bom_ba_cang=False,
            )
            enemy_bb.active_explosives.append(g)
            all_explosives.append(g)

        for g in enemy_bb.active_explosives:
            if not g.detonated:
                g.fuse_remaining_sec -= DT_SEC
                if g.fuse_remaining_sec <= 0.0:
                    g.detonated = True

        # Tick Enemy French Squad
        alive_e = [e for e in enemies if e.alive]
        squad_anchor = Vec3(
            sum(e.pos.x for e in alive_e) / len(alive_e),
            sum(e.pos.y for e in alive_e) / len(alive_e),
            sum(e.pos.z for e in alive_e) / len(alive_e),
        )
        shared_lkp = player.pos
        best_lkp_t = -1e9
        for e in alive_e:
            if e.memory.has_valid_lkp and e.memory.last_seen_sec > best_lkp_t:
                best_lkp_t = e.memory.last_seen_sec
                shared_lkp = e.memory.get_bounded_suppress_target(now_sec)

        assign_fire_and_maneuver_roles(enemies, shared_lkp)
        roles_now = [e.role for e in alive_e]
        if "Suppressor" in roles_now and "Flanker" in roles_now:
            counters["fire_and_maneuver_split_ticks"] += 1

        has_active_supp = any(e.role == "Suppressor" and not e.is_pinned() and e.state != "EvadingGrenade" for e in alive_e)

        for e in alive_e:
            e.fired_this_tick = False
            e.suppression = max(0.0, e.suppression - SUPPRESSION_DECAY_PER_SEC * DT_SEC)
            if e.state == "PinnedDucking" and e.suppression <= SUPPRESSION_RECOVER_THRESHOLD:
                e.state = "InCoverPeeking"

            update_visual_perception(e, player, player_wpn, world, DT_SEC, now_sec)
            if player.is_firing:
                process_weapon_fired_audio(e, player_wpn, player.pos, world, now_sec)

            if update_explosive_evasion(e, world, enemy_bb, now_sec, allowed_covers, callout_log):
                if e.move_goal is not None:
                    move_toward(e, e.move_goal, e.sprint_speed, DT_SEC)
                continue

            if e.reload_remaining_sec > 0.0:
                e.reload_remaining_sec = max(0.0, e.reload_remaining_sec - DT_SEC)
                e.state, e.stance = "Reloading", "Crouching"
                if e.reload_remaining_sec <= 0.0:
                    e.ammo_in_mag = e.weapon.mag_capacity
                    e.state = "InCoverPeeking"
                continue

            threat_target = e.memory.get_bounded_suppress_target(now_sec) if e.memory.has_valid_lkp else shared_lkp
            best_cov, best_flank, is_emerg = select_best_cover(e, threat_target, squad_anchor, allowed_covers, world, enemy_bb, None, now_sec)
            if best_cov is not None and best_cov != e.reserved_cover_id:
                old_cov = e.reserved_cover_id
                was_assigned = bool(old_cov)
                last_switch = enemy_bb.agent_last_switch_sec.get(e.agent_id, -1e9)
                if enemy_bb.try_reserve_cover(e.agent_id, best_cov, now_sec, emergency=is_emerg):
                    if was_assigned and not is_emerg and (now_sec - last_switch) < (COVER_SWITCH_COOLDOWN_SEC - 1e-6):
                        counters["cooldown_violations"] += 1
                    e.cover_switch_history.append((tick, now_sec, old_cov, best_cov, is_emerg))
                    e.reserved_cover_id = best_cov
                    e.move_goal = world.cover_by_id[best_cov].pos
                    e.state = "FlankingBound" if e.role == "Flanker" else "MovingToCover"
                    if e.role == "Flanker" and best_flank >= FLANKER_MIN_ANGLE_DEG:
                        counters["flanker_lateral_selections"] += 1
                        loc = "LOC_FR_TAC_06" if e.move_goal.y >= squad_anchor.y else "LOC_FR_TAC_07"
                        enemy_bb.try_emit_callout(
                            CalloutEvent(e.agent_id, "FR", loc, loc, "Par la gauche! Contournez!" if loc == "LOC_FR_TAC_06" else "A droite, dans le boyau!", e.pos, now_sec),
                            STANDARD_CALLOUT_COOLDOWN_SEC,
                            callout_log,
                        )

            if e.move_goal is not None:
                if Vec3.dist_2d(e.pos, e.move_goal) > 18.0:
                    spd = e.sprint_speed if (e.role == "Flanker" and has_active_supp) else e.move_speed
                    move_toward(e, e.move_goal, spd, DT_SEC)
                    e.facing_deg = yaw_from_dir_2d(threat_target - e.pos)
                    continue
                e.move_goal, e.vel = None, Vec3()

            e.facing_deg = yaw_from_dir_2d(threat_target - e.pos)
            e.fire_cooldown_sec = max(0.0, e.fire_cooldown_sec - DT_SEC)
            if e.is_pinned():
                e.state, e.stance = "PinnedDucking", "Crouching"
                continue

            e.state = "SuppressingLKP" if e.role == "Suppressor" else "InCoverPeeking"
            e.stance = "Standing"
            if e.fire_cooldown_sec <= 0.0 and (e.memory.target_locked or e.memory.has_valid_lkp):
                spread = compute_aim_spread_deg(e, now_sec)
                e.last_shot_spread_deg = spread
                e.fired_this_tick = True
                e.fire_cooldown_sec = e.weapon.min_shot_interval_sec
                if not e.memory.has_direct_los and spread < 2.0:
                    counters["wallhack_precision_shots"] += 1
                if e.memory.has_direct_los:
                    if e.memory.acquisition_shots_fired < INITIAL_WARNING_SHOTS:
                        initial_spreads.append(spread)
                    elif e.memory.acquisition_shots_fired >= INITIAL_WARNING_SHOTS + 2 and (now_sec - e.memory.first_lock_sec) >= INITIAL_WARNING_WINDOW_SEC:
                        sustained_spreads.append(spread)
                    e.memory.acquisition_shots_fired += 1
                e.ammo_in_mag -= 1
                if e.ammo_in_mag <= 0:
                    e.reload_remaining_sec = e.weapon.reload_sec
                    e.state, e.stance = "Reloading", "Crouching"
                    enemy_bb.try_emit_callout(
                        CalloutEvent(e.agent_id, "FR", "LOC_FR_TAC_03", "LOC_FR_TAC_03", "Je recharge! Couvrez!", e.pos, now_sec),
                        STANDARD_CALLOUT_COOLDOWN_SEC,
                        callout_log,
                    )

        # Tick Allied Squad
        tick_allied_squad(allies, player, enemies[0].pos, allowed_covers, world, ally_bb, tick, now_sec, callout_log, counters)

        if enemy_bb.count_duplicates(enemies) > 0 or ally_bb.count_duplicates(allies) > 0:
            counters["duplicate_reservation_ticks"] += 1

    deadlocks = count_oscillation_deadlocks(enemies + allies, phase_ticks)
    aff = sum(len(g.affected_enemies) for g in all_explosives)
    eva = sum(len(g.evaded_enemies) for g in all_explosives)
    tel = sum(len(g.telegraph_enemies) for g in all_explosives)
    delays = [d for g in all_explosives for d in g.reaction_delays_sec.values()]
    invalid_locs = [c.audio_loc_id for c in callout_log if c.audio_loc_id not in valid_loc_ids]

    return {
        "theater_name": "Hill A1 (Eliane 2, May 1954)",
        "map_name": world.map_name,
        "ticks": TICKS_PER_THEATER,
        "cover_nodes": len(world.cover_nodes),
        "doorways": len(world.doorways),
        "deadlocks": deadlocks,
        "cooldown_violations": counters["cooldown_violations"],
        "duplicate_reservation_ticks": counters["duplicate_reservation_ticks"],
        "explosive_affected": aff,
        "explosive_evaded": eva,
        "explosive_telegraphed": tel,
        "explosive_evasion_pct": (100.0 * eva / aff) if aff > 0 else 0.0,
        "min_explosive_delay_sec": min(delays) if delays else 0.0,
        "friendly_cone_violations": counters["friendly_cone_violations"],
        "friendly_cone_escapes": sum(a.cone_entries for a in allies),
        "max_ally_cone_sec": max(a.max_continuous_cone_sec for a in allies),
        "doorway_jams": counters["doorway_jams"],
        "max_ally_doorway_sec": max(a.max_continuous_doorway_sec for a in allies),
        "fire_and_maneuver_split_ticks": counters["fire_and_maneuver_split_ticks"],
        "flanker_lateral_selections": counters["flanker_lateral_selections"],
        "suppression_pinned_events": counters["suppression_pinned_events"],
        "lighting_slowdown_ratio": lighting_ratio,
        "wallhack_precision_shots": counters["wallhack_precision_shots"],
        "avg_initial_spread_deg": (sum(initial_spreads) / len(initial_spreads)) if initial_spreads else 0.0,
        "avg_sustained_spread_deg": (sum(sustained_spreads) / len(sustained_spreads)) if sustained_spreads else 0.0,
        "callouts_emitted": len(callout_log),
        "invalid_loc_ids": invalid_locs,
    }


# -----------------------------------------------------------------------------
# THEATER 2 (1,000 Ticks): Hanoi 1946 Colonial Street & Wall-Breach CQB
# -----------------------------------------------------------------------------
def run_theater_2_hanoi_1946(valid_loc_ids: Set[str]) -> Dict[str, object]:
    world = TacticalWorld(HANOI_BLOCKOUT_JSON, is_hanoi=True)
    weapons, exp_radii = load_weapon_profiles(CAMPAIGN_WEAPONS_JSON)
    of37_scatter, of37_lethal = exp_radii["WPN_OF37_ThuPhao"]
    bbc_scatter, bbc_lethal = exp_radii["WPN_BomBaCang"]

    assert len(world.cover_nodes) == 24, f"Hanoi 1946 expected 24 cover nodes, got {len(world.cover_nodes)}"
    assert "NH_Breach_1F_01" in world.occluder_by_id, "Missing NH_Breach_1F_01 in hanoi-1946-blockout.json"
    assert "NH_Breach_2F_01" in world.occluder_by_id, "Missing NH_Breach_2F_01 in hanoi-1946-blockout.json"
    assert "VEH_French_ArmoredCar_Hull" in world.occluder_by_id, "Missing M8 Greyhound hull in hanoi-1946-blockout.json"
    initial_doorway_count = len(world.doorways)
    assert initial_doorway_count >= 10, f"Hanoi 1946 expected >= 10 colonial 120cm doorways, got {initial_doorway_count}"

    # Verify pre-breach lock integrity: NH_Breach_1F_01 & NH_Breach_2F_01 are solid before detonation!
    assert not world.is_wall_breached("NH_Breach_1F_01")
    assert not world.is_wall_breached("NH_Breach_2F_01")
    assert not world.is_cover_unlocked(world.cover_by_id["COV_H13"])
    assert not world.is_cover_unlocked(world.cover_by_id["COV_H17"])

    # Verify 14cm brick wall blocks vision strictly pre-breach (zero wallhack!)
    pre_breach_1f_los = world.has_visual_los(Vec3(1950, 4402, 160), Vec3(2450, 4402, 160))
    pre_breach_2f_los = world.has_visual_los(Vec3(3350, 4402, 440), Vec3(3850, 4402, 440))
    assert not pre_breach_1f_los, "NH_Breach_1F_01 must block LOS before wall breach!"
    assert not pre_breach_2f_los, "NH_Breach_2F_01 must block LOS before wall breach!"

    # Cover pools by tactical combat sector
    phase1_covers = {"COV_H01", "COV_H02", "COV_H03", "COV_H04", "COV_H05", "COV_H06", "COV_H11", "COV_H12", "COV_H13", "COV_H19", "COV_H20"}
    phase2_covers = {"COV_H03", "COV_H04", "COV_H05", "COV_H06", "COV_H07", "COV_H11", "COV_H12", "COV_H13", "COV_H14", "COV_H16"}
    phase3_covers = {"COV_H06", "COV_H07", "COV_H13", "COV_H14", "COV_H16", "COV_H17", "COV_H18", "COV_H22"}
    phase4_covers = {"COV_H06", "COV_H07", "COV_H08", "COV_H09", "COV_H10", "COV_H15", "COV_H17", "COV_H18", "COV_H23", "COV_H24"}

    # 4 French CEFEO Urban Defenders + Armored Car M8 Greyhound Overwatch
    enemies: List[Agent] = [
        Agent("FR-HN-01", "FR", "FR-01", weapons["WPN_MAS36"], Vec3(4050, 2940, 0), 180.0, ammo_in_mag=5),
        Agent("FR-HN-02", "FR", "FR-02", weapons["WPN_MAT49"], Vec3(4480, 3380, 0), 180.0, ammo_in_mag=32),
        Agent("FR-HN-03", "FR", "FR-03", weapons["WPN_FM2429_LMG"], Vec3(3980, 2900, 0), 180.0, ammo_in_mag=25),
        Agent("FR-HN-04", "FR", "FR-04", weapons["WPN_MAS36"], Vec3(3800, 2085, 300), 90.0, ammo_in_mag=5),
    ]
    # 3 Original Hanoi 1946 Tu Ve Thanh Allies (including PROTAG-03 Nguyen Van Hoa Sapper!)
    allies: List[Agent] = [
        Agent("TV_LEADER", "VI", "SQ_LEADER", weapons["WPN_StenMkII"], Vec3(1160, 3140, 0), 0.0, ammo_in_mag=32),
        Agent("TV_RIFLEMAN", "VI", "SQ_SUPPORT", weapons["WPN_MAS36"], Vec3(1160, 2560, 0), 0.0, ammo_in_mag=5),
        Agent("TV_SAPPER", "VI", "SQ_SAPPER", weapons["WPN_RubyPistol"], Vec3(1240, 1780, 20), 0.0, ammo_in_mag=9),
    ]

    enemy_bb = SquadBlackboard()
    ally_bb = SquadBlackboard()
    callout_log: List[CalloutEvent] = []
    all_explosives: List[ActiveExplosive] = []
    armored_car_pos = Vec3(5880.0, 2780.0, 75.0)
    armored_car_active = True

    counters: Dict[str, int] = {
        "duplicate_reservation_ticks": 0,
        "cooldown_violations": 0,
        "friendly_cone_violations": 0,
        "doorway_jams": 0,
        "wallhack_precision_shots": 0,
        "fire_and_maneuver_split_ticks": 0,
        "flanker_lateral_selections": 0,
        "suppression_pinned_events": 0,
        "armored_car_suppression_events": 0,
        "breach_flank_cover_claims": 0,
    }
    initial_spreads: List[float] = []
    sustained_spreads: List[float] = []
    phase_ticks = {0, 250, 500, 750}
    breached_events: List[str] = []
    breach_covers_claimed: Set[str] = set()
    bom_ba_cang_triggered = False
    armored_car_neutralized = False

    # Hanoi EV -2.0 Shuttered NH1 Prone vs EV +4.0 Wet Dawn Boulevard Standing perception audit
    dark_ev, dark_flag = world.get_lighting_at(Vec3(1760, 4200, 20))
    bright_ev, bright_flag = world.get_lighting_at(Vec3(2700, 2900, 0))
    lighting_ratio = (
        compute_detection_multiplier(dark_ev, dark_flag, "Prone", False, 1.0)
        / compute_detection_multiplier(bright_ev, bright_flag, "Standing", False, 1.0)
    )

    player = PlayerState(pos=Vec3(1120, 2860, 0), aim_fwd_2d=Vec3(1.0, 0.0, 0.0), vel=Vec3(), active_weapon_id="WPN_StenMkII")

    def stage_hanoi_phase(tick: int) -> Set[str]:
        if tick == 250:
            # Phase 2: North Shophouse Wall-Breach CQB (NH1 -> NH2 -> NH3)
            enemy_bb.clear_reservations()
            ally_bb.clear_reservations()
            for a, p in zip(enemies, [Vec3(4020, 2920, 0), Vec3(4460, 3360, 0), Vec3(3960, 3020, 0), Vec3(3100, 4250, 20)]):
                a.pos, a.reserved_cover_id, a.move_goal, a.memory = p, "", None, TargetMemory()
            for a, p in zip(allies, [Vec3(1760, 4250, 20), Vec3(1420, 3220, 0), Vec3(1860, 4120, 20)]):
                a.pos, a.reserved_cover_id, a.move_goal = p, "", None
        elif tick == 500:
            # Phase 3: 2nd-Floor Partitioned Balcony Overwatch (NH2 2F -> NH_Breach_2F_01 -> NH3 2F)
            enemy_bb.clear_reservations()
            ally_bb.clear_reservations()
            for a, p in zip(enemies, [Vec3(4450, 4250, 20), Vec3(4520, 3350, 0), Vec3(3800, 2085, 300), Vec3(4050, 4250, 300)]):
                a.pos, a.reserved_cover_id, a.move_goal, a.memory = p, "", None, TargetMemory()
            for a, p in zip(allies, [Vec3(2950, 4120, 300), Vec3(2900, 3850, 300), Vec3(2860, 4250, 20)]):
                a.pos, a.reserved_cover_id, a.move_goal = p, "", None
        elif tick == 750:
            # Phase 4: Armored-Car Suppression & Bom ba cang Ambush Alley Climax
            enemy_bb.clear_reservations()
            ally_bb.clear_reservations()
            for a, p in zip(enemies, [Vec3(5680, 3300, 0), Vec3(5750, 2550, 0), Vec3(5800, 3150, 0), Vec3(5740, 1520, 20)]):
                a.pos, a.reserved_cover_id, a.move_goal, a.memory = p, "", None, TargetMemory()
            for a, p in zip(allies, [Vec3(4300, 3715, 300), Vec3(4470, 3360, 0), Vec3(4720, 1402, 20)]):
                a.pos, a.reserved_cover_id, a.move_goal = p, "", None

        if tick < 250:
            return phase1_covers
        if tick < 500:
            return phase2_covers
        if tick < 750:
            return phase3_covers
        return phase4_covers

    explosive_seq = 0
    for tick in range(TICKS_PER_THEATER):
        now_sec = tick * DT_SEC
        allowed_covers = stage_hanoi_phase(tick)
        prev_pos = player.pos

        # ---------------------------------------------------------------------
        # Dynamic Hanoi 1946 Mid-Combat Wall Breaches (14cm Brick Partitions)
        # ---------------------------------------------------------------------
        if tick == 260:
            bpos = world.breach_wall("NH_Breach_1F_01")
            assert bpos is not None and world.is_wall_breached("NH_Breach_1F_01")
            assert world.is_cover_unlocked(world.cover_by_id["COV_H13"])
            assert world.has_visual_los(Vec3(1950, 4402, 160), Vec3(2450, 4402, 160))
            breached_events.append("NH_Breach_1F_01")
            ally_bb.try_emit_callout(
                CalloutEvent("TV_LEADER", "VI", "LOC_VI_HN46_01", "LOC_VI_HN46_01", "Duc tuong xong roi! Luon sang!", bpos, now_sec, is_critical=True),
                0.0,
                callout_log,
            )
            enemy_bb.try_emit_callout(
                CalloutEvent("FR-HN-04", "FR", "LOC_FR_HN46_03", "LOC_FR_HN46_03", "Ils passent par les murs! Repli!", enemies[3].pos, now_sec, is_critical=True),
                0.0,
                callout_log,
            )
        elif tick == 420:
            bpos = world.breach_wall("NH_Breach_1F_02")
            assert bpos is not None and world.is_wall_breached("NH_Breach_1F_02")
            breached_events.append("NH_Breach_1F_02")
        elif tick == 520:
            bpos = world.breach_wall("NH_Breach_2F_01")
            assert bpos is not None and world.is_wall_breached("NH_Breach_2F_01")
            assert world.is_cover_unlocked(world.cover_by_id["COV_H17"])
            assert world.has_visual_los(Vec3(3350, 4402, 440), Vec3(3850, 4402, 440))
            breached_events.append("NH_Breach_2F_01")
            ally_bb.try_emit_callout(
                CalloutEvent("TV_LEADER", "VI", "LOC_VI_HN46_01", "LOC_VI_HN46_01", "Duc tuong xong roi! Luon sang!", bpos, now_sec, is_critical=True),
                0.0,
                callout_log,
            )
            enemy_bb.try_emit_callout(
                CalloutEvent("FR-HN-02", "FR", "LOC_FR_HN46_03", "LOC_FR_HN46_03", "Ils passent par les murs! Repli!", enemies[1].pos, now_sec, is_critical=True),
                0.0,
                callout_log,
            )
        elif tick == 760:
            bpos = world.breach_wall("SH2_Breach_Alley_01")
            assert bpos is not None and world.is_wall_breached("SH2_Breach_Alley_01")
            assert world.is_cover_unlocked(world.cover_by_id["COV_H23"])
            breached_events.append("SH2_Breach_Alley_01")

        # ---------------------------------------------------------------------
        # Player Trajectory (Tran Minh Khai PROTAG-01 across 3-lane Hanoi CQB)
        # ---------------------------------------------------------------------
        if tick < 250:
            sub = tick / 250.0
            if tick < 140:
                player.pos = Vec3(1120.0 + 900.0 * (tick / 140.0), 2860.0 + 300.0 * math.sin(sub * math.pi), 0.0)
            else:
                u = (tick - 140) / 110.0
                # Enter NH1 120cm front door (X=1300, Y=3800) into EV -2.0 dark room toward NH_Breach_1F_01
                player.pos = Vec3(1300.0 + 780.0 * u, 3720.0 + 680.0 * u, 20.0)
            player.active_weapon_id = "WPN_StenMkII"
            player.stance = "Crouching" if (45 <= tick <= 85) else "Standing"
            player.is_firing = tick in (30, 50, 56, 62, 160, 205)
            aim_yaw = 0.0
            if tick == 175:
                # Deliberate barrel sweep across TV_LEADER near NH1 doorway
                allies[0].pos = player.pos + Vec3(185.0, 12.0, 0.0)
        elif tick < 500:
            sub = (tick - 250) / 250.0
            # Push through newly breached NH_Breach_1F_01 (X=2200, Y=4402) into NH2 & NH3
            player.pos = Vec3(2050.0 + 1850.0 * sub, 4360.0 - 110.0 * math.sin(sub * math.pi), 20.0)
            player.active_weapon_id = "WPN_MAS36"
            player.stance = "Standing"
            player.is_firing = (tick % 20 == 0)
            aim_yaw = 0.0
            if tick == 380:
                # Deliberate 125cm breach doorway transit stress on TV_LEADER
                allies[0].pos = Vec3(2200.0, 4402.0, 20.0)
        elif tick < 750:
            sub = (tick - 500) / 250.0
            # 2F push through NH_Breach_2F_01 (X=3600, Y=4402, Z=300) onto partitioned NH3 2F balcony
            player.pos = Vec3(2950.0 + 1450.0 * sub, 4350.0 - 520.0 * max(0.0, sub - 0.35), 300.0)
            player.active_weapon_id = "WPN_MAS36"
            player.stance = "Standing"
            player.is_firing = (tick % 18 == 0)
            aim_yaw = -25.0 if sub > 0.55 else 0.0
            if tick == 655:
                # Deliberate barrel sweep on TV_RIFLEMAN on 2F
                allies[1].pos = player.pos + Vec3.from_yaw_deg(aim_yaw) * 210.0 + Vec3(0.0, 8.0, 0.0)
        else:
            sub = (tick - 750) / 250.0
            # Overwatch boulevard & support Nguyen Van Hoa's Bom ba cang alley flank
            player.pos = Vec3(4850.0 + 750.0 * sub, 2320.0 + 460.0 * sub, 20.0 if sub < 0.25 else 0.0)
            player.active_weapon_id = "WPN_StenMkII"
            player.stance = "Standing"
            player.is_firing = (tick % 15 == 0)
            aim_yaw = 12.0
            if tick == 920:
                # Deliberate barrel sweep on TV_SAPPER post-ambush
                allies[2].pos = player.pos + Vec3.from_yaw_deg(aim_yaw) * 200.0

        player.vel = (player.pos - prev_pos) * (1.0 / DT_SEC)
        player.aim_fwd_2d = Vec3.from_yaw_deg(aim_yaw)
        player_wpn = weapons[player.active_weapon_id]

        # ---------------------------------------------------------------------
        # French M8 Greyhound Armored Car Boulevard Suppression & Player Bursts
        # ---------------------------------------------------------------------
        if armored_car_active and tick in (40, 44, 48, 775, 779, 783):
            # Armored Car coaxial MG sweeps boulevard -> suppresses exposed units (>= 60 duck!)
            for ally in allies[:2]:
                was_p = ally.is_pinned()
                ally.suppression = clamp(ally.suppression + weapons["WPN_FM2429_LMG"].near_miss_suppression, 0.0, 100.0)
                if ally.is_pinned() and not was_p:
                    counters["armored_car_suppression_events"] += 1
                    counters["suppression_pinned_events"] += 1
                    ally_bb.try_emit_callout(
                        CalloutEvent(ally.agent_id, "VI", "LOC_VI_HN46_04", "LOC_VI_HN46_04", "Nap sau tau dien! Sung may quet!", ally.pos, now_sec),
                        STANDARD_CALLOUT_COOLDOWN_SEC,
                        callout_log,
                    )

        if tick in (50, 56, 62, 300, 306, 312, 780, 786, 792):
            tgt = enemies[2]
            was_p = tgt.is_pinned()
            tgt.suppression = clamp(tgt.suppression + player_wpn.near_miss_suppression, 0.0, 100.0)
            if tgt.is_pinned():
                tgt.stance = "Crouching"
                if tgt.state != "EvadingGrenade":
                    tgt.state = "PinnedDucking"
                if not was_p:
                    counters["suppression_pinned_events"] += 1
                    enemy_bb.try_emit_callout(
                        CalloutEvent(tgt.agent_id, "FR", "LOC_FR_TAC_11", "LOC_FR_TAC_11", "Baissez la tete! Trop de feu!", tgt.pos, now_sec),
                        STANDARD_CALLOUT_COOLDOWN_SEC,
                        callout_log,
                    )

        # ---------------------------------------------------------------------
        # Explosives: 2x OF-37 CQB Grenades + 1x Historic Bom Ba Cang Ambush!
        # ---------------------------------------------------------------------
        if tick in (340, 610):
            explosive_seq += 1
            anchor_e = enemies[(explosive_seq - 1) % len(enemies)]
            g = ActiveExplosive(
                explosive_id=explosive_seq,
                origin=anchor_e.pos + Vec3(-80.0, 50.0, 0.0),
                thrower_faction="VI",
                landed_time_sec=now_sec,
                fuse_remaining_sec=3.5,
                lethal_radius_cm=of37_lethal,
                scatter_radius_cm=of37_scatter,
                is_bom_ba_cang=False,
            )
            enemy_bb.active_explosives.append(g)
            all_explosives.append(g)

        if tick == 830:
            # Nguyen Van Hoa (TV_SAPPER / PROTAG-03) launches Bom ba cang flank ambush on M8 Greyhound!
            explosive_seq += 1
            bom_ba_cang_triggered = True
            ally_bb.try_emit_callout(
                CalloutEvent("TV_SAPPER", "VI", "LOC_VI_HN46_03", "LOC_VI_HN46_03", "Yem tro! Toi om ba cang len!", allies[2].pos, now_sec, is_critical=True),
                0.0,
                callout_log,
            )
            bbc = ActiveExplosive(
                explosive_id=explosive_seq,
                origin=armored_car_pos,
                thrower_faction="VI",
                landed_time_sec=now_sec,
                fuse_remaining_sec=1.8,
                lethal_radius_cm=bbc_lethal,
                scatter_radius_cm=bbc_scatter,
                is_bom_ba_cang=True,
            )
            enemy_bb.active_explosives.append(bbc)
            all_explosives.append(bbc)

        for g in enemy_bb.active_explosives:
            if not g.detonated:
                g.fuse_remaining_sec -= DT_SEC
                if g.fuse_remaining_sec <= 0.0:
                    g.detonated = True
                    if g.is_bom_ba_cang:
                        armored_car_active = False
                        armored_car_neutralized = True

        # ---------------------------------------------------------------------
        # Tick Enemy French CEFEO Urban Squad
        # ---------------------------------------------------------------------
        alive_e = [e for e in enemies if e.alive]
        squad_anchor = Vec3(
            sum(e.pos.x for e in alive_e) / len(alive_e),
            sum(e.pos.y for e in alive_e) / len(alive_e),
            sum(e.pos.z for e in alive_e) / len(alive_e),
        )
        shared_lkp = player.pos
        best_lkp_t = -1e9
        for e in alive_e:
            if e.memory.has_valid_lkp and e.memory.last_seen_sec > best_lkp_t:
                best_lkp_t = e.memory.last_seen_sec
                shared_lkp = e.memory.get_bounded_suppress_target(now_sec)

        assign_fire_and_maneuver_roles(enemies, shared_lkp)
        roles_now = [e.role for e in alive_e]
        if "Suppressor" in roles_now and "Flanker" in roles_now:
            counters["fire_and_maneuver_split_ticks"] += 1

        has_active_supp = any(e.role == "Suppressor" and not e.is_pinned() and e.state != "EvadingGrenade" for e in alive_e)

        for e in alive_e:
            e.fired_this_tick = False
            e.suppression = max(0.0, e.suppression - SUPPRESSION_DECAY_PER_SEC * DT_SEC)
            if e.state == "PinnedDucking" and e.suppression <= SUPPRESSION_RECOVER_THRESHOLD:
                e.state = "InCoverPeeking"

            update_visual_perception(e, player, player_wpn, world, DT_SEC, now_sec)
            if player.is_firing:
                process_weapon_fired_audio(e, player_wpn, player.pos, world, now_sec)

            if update_explosive_evasion(e, world, enemy_bb, now_sec, allowed_covers, callout_log):
                if e.move_goal is not None:
                    move_toward(e, e.move_goal, e.sprint_speed, DT_SEC)
                continue

            if e.reload_remaining_sec > 0.0:
                e.reload_remaining_sec = max(0.0, e.reload_remaining_sec - DT_SEC)
                e.state, e.stance = "Reloading", "Crouching"
                if e.reload_remaining_sec <= 0.0:
                    e.ammo_in_mag = e.weapon.mag_capacity
                    e.state = "InCoverPeeking"
                continue

            threat_target = e.memory.get_bounded_suppress_target(now_sec) if e.memory.has_valid_lkp else shared_lkp
            best_cov, best_flank, is_emerg = select_best_cover(e, threat_target, squad_anchor, allowed_covers, world, enemy_bb, None, now_sec)
            if best_cov is not None and best_cov != e.reserved_cover_id:
                old_cov = e.reserved_cover_id
                was_assigned = bool(old_cov)
                last_switch = enemy_bb.agent_last_switch_sec.get(e.agent_id, -1e9)
                if enemy_bb.try_reserve_cover(e.agent_id, best_cov, now_sec, emergency=is_emerg):
                    if was_assigned and not is_emerg and (now_sec - last_switch) < (COVER_SWITCH_COOLDOWN_SEC - 1e-6):
                        counters["cooldown_violations"] += 1
                    e.cover_switch_history.append((tick, now_sec, old_cov, best_cov, is_emerg))
                    e.reserved_cover_id = best_cov
                    cov_node = world.cover_by_id[best_cov]
                    e.move_goal = cov_node.pos
                    e.state = "FlankingBound" if e.role == "Flanker" else "MovingToCover"
                    if cov_node.required_breach_wall_id:
                        counters["breach_flank_cover_claims"] += 1
                        breach_covers_claimed.add(cov_node.id)
                    if e.role == "Flanker" and best_flank >= FLANKER_MIN_ANGLE_DEG:
                        counters["flanker_lateral_selections"] += 1

            if e.move_goal is not None:
                if Vec3.dist_2d(e.pos, e.move_goal) > 18.0:
                    spd = e.sprint_speed if (e.role == "Flanker" and has_active_supp) else e.move_speed
                    move_toward(e, e.move_goal, spd, DT_SEC)
                    e.facing_deg = yaw_from_dir_2d(threat_target - e.pos)
                    continue
                e.move_goal, e.vel = None, Vec3()

            e.facing_deg = yaw_from_dir_2d(threat_target - e.pos)
            e.fire_cooldown_sec = max(0.0, e.fire_cooldown_sec - DT_SEC)
            if e.is_pinned():
                e.state, e.stance = "PinnedDucking", "Crouching"
                continue

            e.state = "SuppressingLKP" if e.role == "Suppressor" else "InCoverPeeking"
            e.stance = "Standing"
            if e.fire_cooldown_sec <= 0.0 and (e.memory.target_locked or e.memory.has_valid_lkp):
                spread = compute_aim_spread_deg(e, now_sec)
                e.last_shot_spread_deg = spread
                e.fired_this_tick = True
                e.fire_cooldown_sec = e.weapon.min_shot_interval_sec
                if not e.memory.has_direct_los and spread < 2.0:
                    counters["wallhack_precision_shots"] += 1
                if e.memory.has_direct_los:
                    if e.memory.acquisition_shots_fired < INITIAL_WARNING_SHOTS:
                        initial_spreads.append(spread)
                    elif e.memory.acquisition_shots_fired >= INITIAL_WARNING_SHOTS + 2 and (now_sec - e.memory.first_lock_sec) >= INITIAL_WARNING_WINDOW_SEC:
                        sustained_spreads.append(spread)
                    e.memory.acquisition_shots_fired += 1
                e.ammo_in_mag -= 1
                if e.ammo_in_mag <= 0:
                    e.reload_remaining_sec = e.weapon.reload_sec
                    e.state, e.stance = "Reloading", "Crouching"
                    enemy_bb.try_emit_callout(
                        CalloutEvent(e.agent_id, "FR", "LOC_FR_HN46_04", "LOC_FR_HN46_04", "Chargeur vide! Tenez la rue!", e.pos, now_sec),
                        STANDARD_CALLOUT_COOLDOWN_SEC,
                        callout_log,
                    )

        # Track allied breach cover claims as well
        prev_ally_covers = [a.reserved_cover_id for a in allies]
        tick_allied_squad(allies, player, enemies[0].pos, allowed_covers, world, ally_bb, tick, now_sec, callout_log, counters)
        for prev_id, ally in zip(prev_ally_covers, allies):
            if ally.reserved_cover_id and ally.reserved_cover_id != prev_id:
                if world.cover_by_id[ally.reserved_cover_id].required_breach_wall_id:
                    counters["breach_flank_cover_claims"] += 1
                    breach_covers_claimed.add(ally.reserved_cover_id)

        if enemy_bb.count_duplicates(enemies) > 0 or ally_bb.count_duplicates(allies) > 0:
            counters["duplicate_reservation_ticks"] += 1

    deadlocks = count_oscillation_deadlocks(enemies + allies, phase_ticks)
    aff = sum(len(g.affected_enemies) for g in all_explosives)
    eva = sum(len(g.evaded_enemies) for g in all_explosives)
    tel = sum(len(g.telegraph_enemies) for g in all_explosives)
    delays = [d for g in all_explosives for d in g.reaction_delays_sec.values()]
    bbc_evaded = sum(len(g.evaded_enemies) for g in all_explosives if g.is_bom_ba_cang)
    bbc_affected = sum(len(g.affected_enemies) for g in all_explosives if g.is_bom_ba_cang)
    invalid_locs = [c.audio_loc_id for c in callout_log if c.audio_loc_id not in valid_loc_ids]

    return {
        "theater_name": "Hanoi 1946 Colonial Street & Wall-Breach CQB",
        "map_name": world.map_name,
        "ticks": TICKS_PER_THEATER,
        "cover_nodes": len(world.cover_nodes),
        "doorways_initial": initial_doorway_count,
        "doorways_post_breach": len(world.doorways),
        "breached_walls": breached_events,
        "breach_flank_cover_claims": counters["breach_flank_cover_claims"],
        "breach_covers_claimed": sorted(breach_covers_claimed),
        "armored_car_suppression_events": counters["armored_car_suppression_events"],
        "bom_ba_cang_triggered": bom_ba_cang_triggered,
        "bom_ba_cang_evasion": f"{bbc_evaded}/{bbc_affected}",
        "armored_car_neutralized": armored_car_neutralized,
        "deadlocks": deadlocks,
        "cooldown_violations": counters["cooldown_violations"],
        "duplicate_reservation_ticks": counters["duplicate_reservation_ticks"],
        "explosive_affected": aff,
        "explosive_evaded": eva,
        "explosive_telegraphed": tel,
        "explosive_evasion_pct": (100.0 * eva / aff) if aff > 0 else 0.0,
        "min_explosive_delay_sec": min(delays) if delays else 0.0,
        "friendly_cone_violations": counters["friendly_cone_violations"],
        "friendly_cone_escapes": sum(a.cone_entries for a in allies),
        "max_ally_cone_sec": max(a.max_continuous_cone_sec for a in allies),
        "doorway_jams": counters["doorway_jams"],
        "max_ally_doorway_sec": max(a.max_continuous_doorway_sec for a in allies),
        "fire_and_maneuver_split_ticks": counters["fire_and_maneuver_split_ticks"],
        "flanker_lateral_selections": counters["flanker_lateral_selections"],
        "suppression_pinned_events": counters["suppression_pinned_events"],
        "lighting_slowdown_ratio": lighting_ratio,
        "wallhack_precision_shots": counters["wallhack_precision_shots"],
        "avg_initial_spread_deg": (sum(initial_spreads) / len(initial_spreads)) if initial_spreads else 0.0,
        "avg_sustained_spread_deg": (sum(sustained_spreads) / len(sustained_spreads)) if sustained_spreads else 0.0,
        "callouts_emitted": len(callout_log),
        "invalid_loc_ids": invalid_locs,
    }


def main() -> int:
    # Build canonical audio LOC_ID set from Hill A1 JSON + Hanoi 1946 Narrative Contract
    callouts_manifest = json.loads(CALLOUTS_JSON.read_text(encoding="utf-8"))
    valid_hill_a1_locs = {entry["loc_id"] for entry in callouts_manifest["entries"]}
    protags_text = PROTAGS_NARRATIVE_MD.read_text(encoding="utf-8")
    valid_hanoi_locs = valid_hill_a1_locs | set(re.findall(r"\b(LOC_(?:VI|FR)_HN46_\d{2})\b", protags_text))

    t1 = run_theater_1_hill_a1(valid_hill_a1_locs)
    t2 = run_theater_2_hanoi_1946(valid_hanoi_locs)

    total_ticks = int(t1["ticks"]) + int(t2["ticks"])
    total_deadlocks = int(t1["deadlocks"]) + int(t2["deadlocks"])
    total_cooldown_viol = int(t1["cooldown_violations"]) + int(t2["cooldown_violations"])
    total_dups = int(t1["duplicate_reservation_ticks"]) + int(t2["duplicate_reservation_ticks"])
    total_exp_aff = int(t1["explosive_affected"]) + int(t2["explosive_affected"])
    total_exp_eva = int(t1["explosive_evaded"]) + int(t2["explosive_evaded"])
    total_exp_tel = int(t1["explosive_telegraphed"]) + int(t2["explosive_telegraphed"])
    total_exp_pct = (100.0 * total_exp_eva / total_exp_aff) if total_exp_aff > 0 else 0.0
    total_wallhacks = int(t1["wallhack_precision_shots"]) + int(t2["wallhack_precision_shots"])
    total_cone_viol = int(t1["friendly_cone_violations"]) + int(t2["friendly_cone_violations"])
    total_door_jams = int(t1["doorway_jams"]) + int(t2["doorway_jams"])
    total_invalid_locs = list(t1["invalid_loc_ids"]) + list(t2["invalid_loc_ids"])

    print("=" * 84)
    print("PROJECT: 54 — DUAL-THEATER 2,000-TICK HEADLESS TACTICAL AI SIMULATION")
    print("=" * 84)
    print(f"Total Simulated Horizon        : {total_ticks} ticks @ {DT_SEC:.2f}s = {total_ticks * DT_SEC:.1f}s")
    print(f"Human Focus Reaction Delay     : {FOCUS_REACTION_MIN_SEC*1000:.0f}-{FOCUS_REACTION_MAX_SEC*1000:.0f} ms (Zero Aimbot)")
    print("-" * 84)
    print(f"[THEATER 1] {t1['theater_name']} ({t1['map_name']})")
    print(f"  Cover Nodes / Doorways       : {t1['cover_nodes']} cover nodes | {t1['doorways']} doorways")
    print(f"  Deadlocks / Cooldown Viol.   : {t1['deadlocks']} deadlocks | {t1['cooldown_violations']} cooldown violations")
    print(f"  Duplicate Cover Ticks        : {t1['duplicate_reservation_ticks']} / {t1['ticks']}")
    print(f"  OF-37 Grenade Evasion        : {t1['explosive_evaded']}/{t1['explosive_affected']} ({t1['explosive_evasion_pct']:.1f}%, min_delay={t1['min_explosive_delay_sec']:.2f}s)")
    print(f"  Friendly Barrel / Doorway    : {t1['friendly_cone_violations']} cone viol (max={t1['max_ally_cone_sec']:.2f}s, escapes={t1['friendly_cone_escapes']}) | {t1['doorway_jams']} door jams (max={t1['max_ally_doorway_sec']:.2f}s)")
    print(f"  Fire-and-Maneuver / Pinned   : {t1['fire_and_maneuver_split_ticks']}/{t1['ticks']} split ticks (flank={t1['flanker_lateral_selections']}) | pinned={t1['suppression_pinned_events']}")
    print(f"  Perception & Wallhack Audit  : dark/dawn={t1['lighting_slowdown_ratio']:.2f}x | wallhacks={t1['wallhack_precision_shots']} | spread=+/-{t1['avg_initial_spread_deg']:.2f} -> +/-{t1['avg_sustained_spread_deg']:.2f} deg")
    print(f"  Audio Callouts Validated     : {t1['callouts_emitted']} emitted | {len(t1['invalid_loc_ids'])} invalid")
    print("-" * 84)
    print(f"[THEATER 2] {t2['theater_name']} ({t2['map_name']})")
    print(f"  Cover Nodes / Doorways       : {t2['cover_nodes']} cover nodes | {t2['doorways_initial']} -> {t2['doorways_post_breach']} doorways (+breaches)")
    print(f"  Dynamic Wall Breaches        : {', '.join(t2['breached_walls'])} (claims={t2['breach_flank_cover_claims']}: {', '.join(t2['breach_covers_claimed'])})")
    print(f"  Armored Car & Bom Ba Cang    : M8 suppression={t2['armored_car_suppression_events']} | BomBaCang={t2['bom_ba_cang_triggered']} (scatter={t2['bom_ba_cang_evasion']}) | M8 neutralized={t2['armored_car_neutralized']}")
    print(f"  Deadlocks / Cooldown Viol.   : {t2['deadlocks']} deadlocks | {t2['cooldown_violations']} cooldown violations")
    print(f"  Duplicate Cover Ticks        : {t2['duplicate_reservation_ticks']} / {t2['ticks']}")
    print(f"  Explosive Evasion (OF37+BBC) : {t2['explosive_evaded']}/{t2['explosive_affected']} ({t2['explosive_evasion_pct']:.1f}%, min_delay={t2['min_explosive_delay_sec']:.2f}s)")
    print(f"  Friendly Barrel / Doorway    : {t2['friendly_cone_violations']} cone viol (max={t2['max_ally_cone_sec']:.2f}s, escapes={t2['friendly_cone_escapes']}) | {t2['doorway_jams']} door jams (max={t2['max_ally_doorway_sec']:.2f}s)")
    print(f"  Fire-and-Maneuver / Pinned   : {t2['fire_and_maneuver_split_ticks']}/{t2['ticks']} split ticks (flank={t2['flanker_lateral_selections']}) | pinned={t2['suppression_pinned_events']}")
    print(f"  Perception & Wallhack Audit  : dark/dawn={t2['lighting_slowdown_ratio']:.2f}x | wallhacks={t2['wallhack_precision_shots']} | spread=+/-{t2['avg_initial_spread_deg']:.2f} -> +/-{t2['avg_sustained_spread_deg']:.2f} deg")
    print(f"  Audio Callouts Validated     : {t2['callouts_emitted']} emitted | {len(t2['invalid_loc_ids'])} invalid")
    print("-" * 84)
    print(f"[COMBINED 2,000-TICK GATE]")
    print(f"  Total Deadlocks              : {total_deadlocks} (cooldown violations: {total_cooldown_viol})")
    print(f"  Total Duplicate Cover Ticks  : {total_dups} / {total_ticks}")
    print(f"  Total Explosive Evasions     : {total_exp_eva}/{total_exp_aff} ({total_exp_pct:.1f}%, telegraphs={total_exp_tel}/{total_exp_aff})")
    print(f"  Total Wallhack Shots         : {total_wallhacks}")
    print(f"  Total Friendly Violations    : {total_cone_viol} barrel cone | {total_door_jams} doorway jams")
    print("=" * 84)

    failures: List[str] = []
    if total_ticks != 2000:
        failures.append(f"Expected 2,000 ticks, ran {total_ticks}")
    if total_deadlocks != 0:
        failures.append(f"Cover-oscillation deadlocks detected: {total_deadlocks}")
    if total_cooldown_viol != 0:
        failures.append(f"CoverSwitchCooldown < 2.5s violations: {total_cooldown_viol}")
    if total_dups != 0:
        failures.append(f"Duplicate cover reservation ticks: {total_dups}")
    if total_exp_aff == 0 or total_exp_eva != total_exp_aff or total_exp_tel != total_exp_aff:
        failures.append(f"Explosive evasion/telegraph incomplete: evaded={total_exp_eva}/{total_exp_aff}, tel={total_exp_tel}/{total_exp_aff}")
    if float(t1["min_explosive_delay_sec"]) < GRENADE_REACTION_DELAY_SEC - 1e-6 or float(t2["min_explosive_delay_sec"]) < GRENADE_REACTION_DELAY_SEC - 1e-6:
        failures.append("Explosive reaction delay dropped below 0.35s human minimum")
    if total_wallhacks != 0:
        failures.append(f"Wallhack precision shots detected: {total_wallhacks}")
    if total_cone_viol != 0:
        failures.append(f"Friendly muzzle cone (>0.50s) violations: {total_cone_viol}")
    if total_door_jams != 0:
        failures.append(f"Friendly doorway jams: {total_door_jams}")
    if "NH_Breach_1F_01" not in t2["breached_walls"] or "NH_Breach_2F_01" not in t2["breached_walls"]:
        failures.append(f"Required Hanoi 1946 wall breaches missing: {t2['breached_walls']}")
    if int(t2["breach_flank_cover_claims"]) < 2:
        failures.append(f"Dynamic Hanoi breach flanking did not claim unlocked covers: {t2['breach_flank_cover_claims']}")
    if int(t2["armored_car_suppression_events"]) < 1 or not bool(t2["bom_ba_cang_triggered"]) or not bool(t2["armored_car_neutralized"]):
        failures.append("Hanoi 1946 armored-car suppression or Bom ba cang ambush incomplete")
    if float(t1["lighting_slowdown_ratio"]) < 2.2 or float(t2["lighting_slowdown_ratio"]) < 2.2:
        failures.append("Dark interior perception slowdown below 2.2x threshold")
    if total_invalid_locs:
        failures.append(f"Invalid audio LOC_IDs emitted: {total_invalid_locs}")

    if failures:
        print("RESULT: FAIL")
        for f in failures:
            print(f"  - {f}")
        return 1

    print("RESULT: 100% PASS — DUAL-THEATER (HILL A1 1954 + HANOI 1946 CQB) 2,000-TICK VERIFIED!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
